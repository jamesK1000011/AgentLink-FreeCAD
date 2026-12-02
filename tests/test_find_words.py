# SPDX-License-Identifier: LGPL-2.1-or-later
"""tool_find with words and another form field, and a guessed tool name that is not here (targeted eval, 2 Dec 2026).

1. words (or queries) with listing, groups or returns: the words are searched; the other field is named in readAs as not used.
2. A search written as a tool name that is not here: its words are searched without a first word that many tool names share.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))


def run_find(cases):
    from test_hubfix2 import in_a_process
    from test_hubfix4 import SETUP

    out = tempfile.mkdtemp(prefix="agentlink-find-")
    try:
        return in_a_process(SETUP + '''
    from agentlink import tools
    s = tools.Session(out_dir=%r)
    srv = tools.build_server(s, lean=False)
    def call(args):
        r = srv.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "tool_find", "arguments": args}})["result"]
        return [r.get("isError", False), json.loads(r["content"][0]["text"])]
    print(json.dumps([call(a) for a in json.loads(%r)]))
''' % (out, json.dumps(cases)))
    finally:
        shutil.rmtree(out, True)


def names(answer):
    return [t["tool"] for t in answer.get("tools") or []]


class WordsWithAnotherField(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.got = run_find([
            {"words": "fence"},
            {"words": "fence", "returns": "json", "limit": 5},
            {"words": "wall BIM", "limit": 5, "listing": True},
            {"words": "stair", "groups": True},
            {"listing": True},
            {"returns": "volume"},
            {"card": "pd_wall"},
            {"card": "bim_level_new"},
            {"words": "pd_box"},
        ])

    def test_returns_with_words_searches_the_words(self):
        err, plain = self.got[0]
        err2, mixed = self.got[1]
        self.assertFalse(err2, mixed)
        self.assertIn("bim_fence", names(mixed))
        self.assertEqual(names(mixed)[0], names(plain)[0])
        notes = [r for r in mixed.get("readAs", []) if r.get("given") == "returns"]
        self.assertEqual(len(notes), 1, mixed)
        self.assertIn("not used", notes[0]["as"])

    def test_listing_with_words_searches_the_words(self):
        err, got = self.got[2]
        self.assertFalse(err, got)
        self.assertIn("bim_wall", names(got))
        self.assertNotIn("names", got)
        self.assertTrue(any(r.get("given") == "listing" for r in got.get("readAs", [])))

    def test_groups_with_words_searches_the_words(self):
        err, got = self.got[3]
        self.assertIn("bim_stairs", names(got))
        self.assertTrue(any(r.get("given") == "groups" for r in got.get("readAs", [])))

    def test_each_field_alone_is_as_before(self):
        self.assertIn("names", self.got[4][1])
        self.assertEqual(self.got[5][1].get("returns"), "volume")

    def test_a_guessed_name_searches_its_words_without_the_family_word(self):
        err, wall = self.got[6]
        self.assertIn("bim_wall", names(wall)[:3], wall)
        rec = [r for r in wall.get("readAs", []) if r.get("given") == "pd_wall"]
        self.assertEqual(rec[0].get("searched"), "wall")
        self.assertIn("bim_level", names(self.got[7][1])[:3])
        self.assertIn("box", json.dumps(self.got[8][1].get("readAs")))


if __name__ == "__main__":
    unittest.main()
