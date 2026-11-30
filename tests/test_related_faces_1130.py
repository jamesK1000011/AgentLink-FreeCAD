# SPDX-License-Identifier: LGPL-2.1-or-later
"""Related faces: coplanar, coaxial, concentric (ranking E19, owner 30 Nov)."""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

CHILD = r'''
import json, math, sys
sys.path.insert(0, %r); sys.path.insert(0, %r)
import _datapd_standin
_datapd_standin.install()
from agentlink.families import pd_common as pc

class V:
    def __init__(s, x, y, z): s.x, s.y, s.z = float(x), float(y), float(z)
    def __sub__(s, o): return V(s.x - o.x, s.y - o.y, s.z - o.z)
    def __mul__(s, k): return V(s.x * k, s.y * k, s.z * k)
    def dot(s, o): return s.x * o.x + s.y * o.y + s.z * o.z
    @property
    def Length(s): return math.sqrt(s.dot(s))
    def getAngle(s, o): return math.acos(max(-1.0, min(1.0, s.dot(o) / (s.Length * o.Length))))
class Plane:
    def __init__(s, p, n): s.Position, s.Axis = p, n
class Cylinder:
    def __init__(s, c, a): s.Center, s.Axis = c, a
class F:
    def __init__(s, srf): s.Surface = srf
class Sh: pass
sh = Sh()
sh.Faces = [F(Plane(V(0, 0, 10), V(0, 0, 1))),       # 0 top of a step
            F(Plane(V(50, 5, 10), V(0, 0, -1))),      # 1 same plane, facing down
            F(Plane(V(0, 0, 5), V(0, 0, 1))),         # 2 a lower step
            F(Cylinder(V(10, 10, 0), V(0, 0, 1))),    # 3 a hole
            F(Cylinder(V(10, 10, 7), V(0, 0, -1))),   # 4 its counterbore, same axis
            F(Cylinder(V(30, 10, 0), V(0, 0, 1)))]    # 5 another hole
print(json.dumps([pc.related_faces(sh, 0), pc.related_faces(sh, 3)]))
''' % (ROOT, HERE)


class Related(unittest.TestCase):
    def test_coplanar_and_coaxial(self):
        r = subprocess.run([sys.executable, "-c", CHILD], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        got = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(got, [[[1, "coplanar"]], [[4, "coaxial"]]])


if __name__ == "__main__":
    unittest.main()
