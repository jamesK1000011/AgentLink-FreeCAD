# SPDX-License-Identifier: LGPL-2.1-or-later
"""Built-in checks by the feature's kind: AdditivePipe / AdditiveLoft add, the
Subtractive ones remove (s1129c QA fix 2: 5 pipe answers had a negative volume)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agentlink import expectkey as ek  # noqa: E402


class Kinds(unittest.TestCase):
    def test_additive_by_default(self):
        for tool in ("pd_pipe", "pd_loft"):
            got = ek.builtins(tool, {"sketch": "S"})
            self.assertEqual([(c["path"], c.get("atLeast"), c.get("atMost")) for c in got], [("volumeChange", 0.01, None)], tool)

    def test_subtractive(self):
        for tool in ("pd_pipe", "pd_loft"):
            got = ek.builtins(tool, {"sketch": "S", "subtractive": True})
            self.assertEqual([(c["path"], c.get("atLeast"), c.get("atMost")) for c in got], [("volumeChange", None, -0.01)], tool)
            self.assertIn("removes", got[0]["builtIn"])


    def test_primitive_and_copies(self):
        # s1130a QA 5.3: primitives by kind; patterns: each copy changes the body; mirror: either sign
        self.assertEqual(ek.builtins("pd_primitive", {"kind": "cylinder", "subtractive": True})[0]["atMost"], -0.01)
        pat = ek.builtins("pd_linear_pattern", {})
        recs = ek.check({"copies": {"count": 4}, "copiesChanging": 2}, pat)
        self.assertEqual([(r["holds"], r["wanted"], r["got"]) for r in recs], [(False, {"equals": 4}, 2)])
        self.assertTrue(ek.check({"copies": {"count": 4}, "copiesChanging": 4}, pat)[0]["holds"])
        mir = ek.builtins("pd_mirrored", {})
        self.assertFalse(ek.check({"volumeChange": 0.0}, mir)[0]["holds"])
        self.assertTrue(ek.check({"volumeChange": -98.2}, mir)[0]["holds"])


if __name__ == "__main__":
    unittest.main()
