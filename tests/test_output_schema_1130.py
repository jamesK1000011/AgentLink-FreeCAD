# SPDX-License-Identifier: LGPL-2.1-or-later
"""Typed returns as the MCP outputSchema: a named setting, off by default (owner, 30 Nov)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agentlink import protocol  # noqa: E402


class OutSchema(unittest.TestCase):
    def tearDown(self):
        os.environ.pop("AGENTLINK_OUTPUT_SCHEMA", None)

    def test_off_by_default(self):
        self.assertFalse(protocol.output_schema_on())

    def test_schema_from_returns(self):
        got = protocol.returns_schema({"volume": {"means": "mm³ of the body", "unit": "mm³"}, "made.faces": {"means": "faces"}})
        self.assertEqual(got["properties"], {"volume": {"description": "mm³ of the body"}, "made": {"description": "faces"}})
        self.assertTrue(got["additionalProperties"])
        self.assertNotIn("required", got)

    def test_on(self):
        os.environ["AGENTLINK_OUTPUT_SCHEMA"] = "1"
        self.assertTrue(protocol.output_schema_on())


if __name__ == "__main__":
    unittest.main()
