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
