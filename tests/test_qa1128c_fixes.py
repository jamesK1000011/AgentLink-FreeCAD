# SPDX-License-Identifier: LGPL-2.1-or-later
"""s1128c QA fixes: what refused before a changing call when it names no
part of the answer; options in the call's flat shape."""
import types
import unittest

from agentlink import options, selectwhat
from agentlink.protocol import ToolError


class WhatBefore(unittest.TestCase):
    def test_a_name_that_is_no_part_of_doc_new_is_refused(self):
        t = types.SimpleNamespace(name="doc_new", schema={"properties": {"name": {"type": "string"}}})
        with self.assertRaises(ToolError) as e:
            selectwhat.refuse_before(t, ["ShortRod"], {})
        self.assertIn("what: ShortRod — not a part of doc_new's answer", e.exception.message)
        self.assertIn("doc_new's inputs: name", e.exception.message)
        with self.assertRaises(ToolError) as e:
            selectwhat.refuse_before(t, ["name"], {})
        self.assertIn("name is an input: give it beside tool", e.exception.message)

    def test_a_part_of_the_answer_is_not_refused(self):
        t = types.SimpleNamespace(name="doc_new", schema={"properties": {}})
        selectwhat.refuse_before(t, ["document", "health"], {})

    def test_a_tool_whose_parts_are_not_all_known_is_not_refused(self):
        t = types.SimpleNamespace(name="pd_pad", schema={"properties": {}})
        selectwhat.refuse_before(t, ["anything"], {})


class OptionsShape(unittest.TestCase):
    def test_line_rows_hold_a_flat_step(self):
        got = options.line({"step": 3, "list": [{"n": 1, "tool": "sketch_new", "arguments": {"body": "Body", "plane": "XY"}, "ask": [{"arg": "plane"}]}]})
        self.assertEqual(got["list"][0], {"n": 1, "step": {"tool": "sketch_new", "body": "Body", "plane": "XY"}, "ask": ["plane"]})


if __name__ == "__main__":
    unittest.main()
