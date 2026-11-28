# SPDX-License-Identifier: LGPL-2.1-or-later
"""28 Nov ranking item 54: a loop's values are checked against the inputs'
limits before its first pass, and the refusal names the pass."""
import types
import unittest

from agentlink.callshape import off_limits as _loop_off_limits

SCHEMA = {"properties": {"angle": {"type": "number", "exclusiveMinimum": 0, "maximum": 360}, "name": {"type": "string"}}}
SERVER = types.SimpleNamespace(tools={"turn": types.SimpleNamespace(schema=SCHEMA)})


def parts(*angles):
    return [{"tool": "turn", "inputs": {"angle": a, "name": "x"}} for a in angles]


class LoopLimits(unittest.TestCase):
    def test_all_in(self):
        self.assertIsNone(_loop_off_limits(SERVER, parts(90, 180, 360), 0))

    def test_the_first_off_value_names_its_pass(self):
        words = _loop_off_limits(SERVER, parts(90, 400, 0), 3)
        self.assertIn("calls.3 pass 1 (turn): input.angle", words)
        self.assertIn("not 400", words)
        self.assertTrue(words.endswith("(no pass of this loop runs)."))

    def test_a_reference_is_read_when_its_pass_runs(self):
        p = parts(90)
        p.append({"tool": "turn", "inputs": {"angle": {"$from": 0, "$at": "angle"}}})
        self.assertIsNone(_loop_off_limits(SERVER, p, 0))


if __name__ == "__main__":
    unittest.main()
