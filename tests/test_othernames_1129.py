# SPDX-License-Identifier: LGPL-2.1-or-later
"""Other CAD software's names for a tool: a recorded table with a source (owner, 29 Nov)."""
import json
import os
import unittest

from agentlink import othernames, toolindex
from agentlink.protocol import other_name_words

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Server:
    def __init__(self, names):
        self.tools = {n: object() for n in names}


class OtherNames(unittest.TestCase):
    def test_every_name_has_its_software_and_a_source_url(self):
        from agentlink import datafiles

        p = os.path.join(ROOT, "agentlink", "data", "othernames.json")
        self.assertEqual(datafiles.check(p), [])
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        for tool, e in d["entries"].items():
            for r in e["names"]:
                self.assertTrue(r["name"] and r["software"] and r["url"].startswith("https://"), tool)

    def test_named_by_words(self):
        for text in ("Shell", "shell", "SHELL"):
            self.assertEqual([t for t, _ in othernames.named(text)], ["pd_thickness"], text)
        for text in ("Extruded Cut", "extruded_cut", "ExtrudedCut", "extruded-cut"):
            self.assertEqual([t for t, _ in othernames.named(text)], ["pd_pocket"], text)
        self.assertEqual(othernames.named("Extruded"), [])
        self.assertEqual(othernames.named("Shell", ["pd_pad"]), [])

    def test_refusal_words(self):
        self.assertEqual(other_name_words(Server(["pd_thickness"]), "Shell"), "SOLIDWORKS's Shell is pd_thickness")
        self.assertEqual(other_name_words(Server(["pd_pad"]), "Shell"), "")
        self.assertEqual(other_name_words(Server(["pd_pad"]), "nonsense"), "")

    def test_search_by_the_other_name_ranks_the_tool(self):
        e = {"commands": ["PartDesign_Thickness"], "words": []}
        m, with_name = toolindex.score(["shell"], "pd_thickness", e, "Hollow a solid.")
        self.assertEqual(m, 1)
        m2, without = toolindex.score(["shell"], "pd_other", {"commands": []}, "Hollow a solid.")
        self.assertGreater(with_name, without + toolindex.COMMAND_BONUS - 1)

    def test_card_shows_it_on_request_only(self):
        from agentlink import cards

        class T:
            name, group, changes, schema, fields, entry = "pd_thickness", "feature", True, {"type": "object", "properties": {}}, {"does": "Hollow a solid"}, None

        self.assertNotIn("otherNames", cards.serve(T()))
        got = cards.serve(T(), want=["otherNames"])
        self.assertEqual(got["otherNames"][0]["name"], "Shell")
        self.assertTrue(got["otherNames"][0]["source"].startswith("https://help.solidworks.com/"))


if __name__ == "__main__":
    unittest.main()
