# SPDX-License-Identifier: LGPL-2.1-or-later
"""29 Nov: a refusal of the wrong type names the input's form from the card's
inputNotes (forms, or means with its unit). The 28 Nov card shape moved those
words out of the schema, and the form had gone empty (the s1128c shell run:
pd_primitive size refused with no form)."""
import json
import os
import unittest

from agentlink.protocol import ToolError, check_input

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = json.load(open(os.path.join(ROOT, "agentlink", "data", "tools.json"), encoding="utf-8"))["entries"]


def words(tool, args):
    try:
        check_input(E[tool]["inputSchema"], dict(args), tool)
    except ToolError as e:
        return e.message
    return None


class RefusalForm(unittest.TestCase):
    def test_the_forms_of_the_card_are_named(self):
        w = words("part_primitive", {"kind": "box", "size": {"x": 1}})
        self.assertIn("input.size: a list, not an object.", w)
        self.assertIn("The form:", w)

    def test_means_and_unit_when_the_card_has_no_forms(self):
        w = words("pd_pad", {"sketch": "S", "length": [6]})
        self.assertIn("The form:", w)
        self.assertIn("(mm)", w)

    def test_a_long_form_is_cut_with_one_mark(self):
        w = words("pd_primitive", {"kind": "box", "size": [60, 40, 30]})
        self.assertTrue(w.endswith("…") or w.endswith("."), w)
        self.assertNotIn("….", w)


if __name__ == "__main__":
    unittest.main()
