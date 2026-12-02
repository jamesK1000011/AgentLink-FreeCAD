# SPDX-License-Identifier: LGPL-2.1-or-later
"""s1129b QA fix 1: a cut that changed nothing says why in words, from its measured spans."""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

CHILD = r'''
import json, sys
sys.path.insert(0, %r); sys.path.insert(0, %r)
import _datapd_standin
_datapd_standin.install()
from agentlink.families import pd_common as pc

class V:
    def __init__(self, x, y, z): self.x, self.y, self.z = x, y, z
class PL:
    def __init__(self, base): self.Base = V(*base)
class F: Label = "Hole"
out = {}
# a sketch on XY at z 0, normal +Z; the hole's solid is at -208.28..0, the body 0..15
out["z"] = pc.no_meet_words(F(), PL((0, 0, 0)), V(0, 0, 1), {"span": [0, 15]}, {"span": [-208.28, 0]}, 0.0)
# a sketch at z 5 with its normal -Z: s 0..5 is z 5..0
out["down"] = pc.no_meet_words(F(), PL((0, 0, 5)), V(0, 0, -1), {"span": [0, 5]}, {"span": [-10, 0]}, 0.0)
out["tilted"] = pc.no_meet_words(F(), PL((0, 0, 0)), V(0.6, 0, 0.8), {"span": [0, 15]}, {"span": [-3, 0]}, 0.0)
out["meets"] = pc.no_meet_words(F(), PL((0, 0, 0)), V(0, 0, 1), {"span": [0, 15]}, {"span": [-5, 5]}, 5.0)
out["no_tool"] = pc.no_meet_words(F(), PL((0, 0, 0)), V(0, 0, 1), {"span": [0, 15]}, {}, None)
# s1129c QA fix 2: a first feature (no body before it, span 0 to 0) gets no "do not meet"
out["first"] = pc.no_meet_words(F(), PL((0, 0, 0)), V(0, 0, 1), {"span": [0, 0]}, {"span": [0, 0]}, 0.0)
from agentlink.families import feature as fe
class BB:
    def __init__(self, a, b): (self.XMin, self.YMin, self.ZMin), (self.XMax, self.YMax, self.ZMax) = a, b
class Sh:
    def __init__(self, a, b): self.BoundBox = BB(a, b)
out["copies"] = fe.copies_words("Mirrored", [Sh((0, 7.5, 0), (15, 22.5, 5))], Sh((0, 0, 0), (60, 30, 5)), False)
out["cuts"] = fe.copies_words("LinearPattern", [Sh((i * 10, 0, -5), (i * 10 + 4, 4, 0)) for i in range(5)], Sh((0, 0, 0), (60, 30, 5)), True)
out["share"] = fe.cut_share("Boolean", "Cut", [("Cyl", 3534.29, "x 12.5..27.5, y 7.5..22.5, z 0..20")], {"volumeChange": -1767.15}, "x 0..40, y 0..30, z -10..10")
out["full"] = fe.cut_share("Boolean", "Cut", [("Cyl", 3534.29, "b")], {"volumeChange": -3534.29})
out["fuse"] = fe.cut_share("Boolean", "Fuse", [("Cyl", 3534.29, "b")], {"volumeChange": 10})
d = {"feature": "P", "type": "LP", "volume": 1, "noChange": "x", "copies": 2}
fe.lead(d, "noChange")
out["lead"] = list(d)
print(json.dumps(out))
''' % (ROOT, HERE)


class NoChange(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run([sys.executable, "-c", CHILD], capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise AssertionError(r.stderr[-2000:])
        cls.out = json.loads(r.stdout.strip().splitlines()[-1])

    def test_world_axis_words(self):
        self.assertEqual(self.out["z"], "Hole changed nothing: it went -Z from the sketch at z 0; its own solid is at z -208.28 to 0, the body is at z 0 to 15, on the +Z side of the sketch. They do not meet.")
        self.assertEqual(self.out["down"], "Hole changed nothing: it went +Z from the sketch at z 5; its own solid is at z 5 to 15, the body is at z 0 to 5, on the -Z side of the sketch. They do not meet.")

    def test_tilted_normal_stays_in_sketch_terms(self):
        self.assertIn("along the sketch's normal (mostly +Z", self.out["tilted"])

    def test_copies(self):
        self.assertEqual(self.out["copies"], "Mirrored changed nothing: its copies are at x 0..15, y 7.5..22.5, z 0..5, "
                                             "all inside the body before it (x 0..60, y 0..30, z 0..5).")
        self.assertIn("(and 2 more), all outside the body before it", self.out["cuts"])
        self.assertEqual(self.out["lead"], ["feature", "type", "noChange", "volume", "copies"])

    def test_nothing_when_they_meet_or_not_read(self):
        self.assertIsNone(self.out["meets"])
        self.assertIsNone(self.out["no_tool"])
        self.assertIsNone(self.out["first"])

    def test_a_cut_that_removed_part_of_its_tools(self):
        # s1129c QA fix 3
        self.assertEqual(self.out["share"], "Boolean removed 1767.15 of the tools' 3534.29 mm³: Cyl at x 12.5..27.5, y 7.5..22.5, z 0..20; the body before was at x 0..40, y 0..30, z -10..10.")
        self.assertIsNone(self.out["full"])
        self.assertIsNone(self.out["fuse"])


if __name__ == "__main__":
    unittest.main()
