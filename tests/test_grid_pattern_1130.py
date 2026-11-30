# SPDX-License-Identifier: LGPL-2.1-or-later
"""FreeCAD 1.1's second LinearPattern direction (owner, 30 Nov voice): the copies are a grid."""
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
import FreeCAD
from agentlink.families import feature as fe
fe._axis_line = lambda link: (FreeCAD.Vector(0, 0, 0), link)
class Q:
    def __init__(self, v): self.Value = v
class F:
    TypeId = "PartDesign::LinearPattern"
    Occurrences, Mode, Length, Offset, Reversed = 3, "Extent", Q(20.0), Q(0.0), False
    Occurrences2, Mode2, Length2, Offset2, Reversed2 = 2, "Spacing", Q(0.0), Q(5.0), True
    Direction, Direction2 = FreeCAD.Vector(1, 0, 0), FreeCAD.Vector(0, 1, 0)
got = fe.pattern_copies(F())
print(json.dumps([[round(p.Base.x, 6), round(p.Base.y, 6)] for p in got]))
''' % (ROOT, HERE)


class Grid(unittest.TestCase):
    def test_every_place_times_every_place(self):
        r = subprocess.run([sys.executable, "-c", CHILD], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        got = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(got, [[10.0, 0.0], [20.0, 0.0], [0.0, -5.0], [10.0, -5.0], [20.0, -5.0]])


if __name__ == "__main__":
    unittest.main()
