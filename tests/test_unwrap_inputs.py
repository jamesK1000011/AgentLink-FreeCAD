# SPDX-License-Identifier: LGPL-2.1-or-later
"""Inputs one level down under a wrapper key are read from inside (3 Dec held set)."""
import unittest

from agentlink.protocol import check_input, unwrap_inputs

SCHEMA = {"type": "object", "properties": {"objects": {"type": "array"}, "force": {"type": "boolean"}},
          "required": ["objects"], "additionalProperties": False}


class UnwrapTest(unittest.TestCase):
    def test_wrappers(self):
        for k in ("inputs", "properties", "object", "object_delete", "agentlink_object_delete"):
            a = {k: {"objects": ["Box"]}}
            read = check_input(SCHEMA, a, "object_delete")
            self.assertEqual(a, {"objects": ["Box"]}, k)
            self.assertIn({"given": k, "as": "topLevel"}, read)

    def test_sibling_fields_kept(self):
        a = {"force": True, "inputs": {"objects": ["Box"]}}
        check_input(SCHEMA, a, "object_delete")
        self.assertEqual(a, {"force": True, "objects": ["Box"]})

    def test_unknown_inside_is_refused(self):
        with self.assertRaises(Exception):
            check_input(SCHEMA, {"inputs": {"objects": ["Box"], "nope": 1}}, "object_delete")

    def test_clash_not_unwrapped(self):
        a = {"objects": ["A"], "inputs": {"objects": ["B"]}}
        self.assertEqual(unwrap_inputs(SCHEMA["properties"], a, "object_delete"), [])

    def test_schema_type_word_dropped(self):
        a = {"type": "string", "objects": ["Box"]}
        read = check_input(SCHEMA, a, "object_delete")
        self.assertEqual(a, {"objects": ["Box"]})
        self.assertIn({"names": ["type"], "reason": "schemaWord"}, read)

    def test_strict_shape_untouched(self):
        a = {"inputs": {"objects": ["Box"]}}
        self.assertEqual(unwrap_inputs(SCHEMA["properties"], a, "approve_file"), [])


if __name__ == "__main__":
    unittest.main()


class CoerceTest(unittest.TestCase):
    P = {"objects": {"type": "array"}, "normal": {"type": "array"}, "uv": {"type": "array"},
         "thickness": {"type": "number"}, "done": {"type": "boolean"}, "id": {"type": "integer"}}

    def test_forms(self):
        from agentlink.protocol import coerce_inputs
        a = {"object": "Wall", "normal": "z", "uv": {"u": 10, "v": 5}, "thickness": 2, "thickness_unit": "mm"}
        read = coerce_inputs(self.P, a, "x_tool")
        self.assertEqual(a, {"objects": ["Wall"], "normal": [0, 0, 1], "uv": [10, 5], "thickness": 2})
        self.assertEqual(len(read), 4)
        b = {"id": 1, "x_tool": True}
        coerce_inputs(self.P, b, "x_tool")
        self.assertEqual(b, {"id": 1, "done": True})

    def test_word_not_for_other_fields(self):
        from agentlink.protocol import coerce_inputs
        a = {"uv": "z"}
        self.assertEqual(coerce_inputs(self.P, a, "x_tool"), [])


class StepKeyTest(unittest.TestCase):
    def test_tool_name_as_key(self):
        from agentlink import callshape

        class S:
            tools = {"history_undo": object()}

        parts = callshape.steps_of(S(), {"history_undo": {"steps": 1}}, "calls.0")
        self.assertEqual(parts[0]["tool"], "history_undo")
        with self.assertRaises(callshape.Refused):
            callshape.steps_of(S(), {"no_such_tool": {"steps": 1}}, "calls.0")
