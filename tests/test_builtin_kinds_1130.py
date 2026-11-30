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


if __name__ == "__main__":
    unittest.main()
