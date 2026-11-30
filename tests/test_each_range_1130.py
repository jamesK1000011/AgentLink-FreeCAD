# SPDX-License-Identifier: LGPL-2.1-or-later
"""Owner, 30 Nov: a range in each is text, "0..90 by 15", both ends in."""
import unittest

from agentlink import callshape as C


class Range(unittest.TestCase):
    def test_values(self):
        self.assertEqual(C.range_values("0..90 by 15", "s"), [0, 15, 30, 45, 60, 75, 90])
        self.assertEqual(C.range_values("90..0 by 15", "s"), [90, 75, 60, 45, 30, 15, 0])
        self.assertEqual(C.range_values("1..4", "s"), [1, 2, 3, 4])
        self.assertEqual(C.range_values("0..1 by 0.25", "s"), [0.0, 0.25, 0.5, 0.75, 1.0])
        self.assertEqual(C.range_values("0..10 by 3", "s"), [0, 3, 6, 9])

    def test_refusals(self):
        for t, words in (("0..90 by 0", "is 0"), ("0..9 by -3", "not signed"), ("0..1000", "1001 values")):
            with self.assertRaises(C.Refused) as e:
                C.range_values(t, "calls.0")
            self.assertIn(words, str(e.exception))

    def test_a_ref_is_not_a_range(self):
        self.assertIsNone(C.RANGE.match("$0.made.faces"))
        self.assertIsNone(C.RANGE.match("top.max[1..3]"))


if __name__ == "__main__":
    unittest.main()
