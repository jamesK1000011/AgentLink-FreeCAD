# SPDX-License-Identifier: LGPL-2.1-or-later
"""object_lay (owner ranking S2-11, "lay this face down"): the face turns to -Z and sits on z 0."""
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
import FreeCAD
from agentlink import runners
from agentlink.protocol import ToolError
from agentlink.families import std_more

class V:
    def __init__(self, x=0.0, y=0.0, z=0.0): self.x, self.y, self.z = float(x), float(y), float(z)
    def __add__(s, o): return V(s.x + o.x, s.y + o.y, s.z + o.z)
class R:
    """A real turn: from vector a onto vector b (Rodrigues), as a 3 x 3 matrix."""
    def __init__(self, a=None, b=None, m=None):
        if m is not None:
            self.m = m; return
        if a is None:
            self.m = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]; return
        an = math.sqrt(a.x**2 + a.y**2 + a.z**2); bn = math.sqrt(b.x**2 + b.y**2 + b.z**2)
        u = [a.x / an, a.y / an, a.z / an]; w = [b.x / bn, b.y / bn, b.z / bn]
        c = sum(p * q for p, q in zip(u, w))
        k = [u[1]*w[2] - u[2]*w[1], u[2]*w[0] - u[0]*w[2], u[0]*w[1] - u[1]*w[0]]
        if c < -1 + 1e-12:
            self.m = [[1, 0, 0], [0, -1, 0], [0, 0, -1]]; return
        K = [[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]
        K2 = [[sum(K[i][t] * K[t][j] for t in range(3)) for j in range(3)] for i in range(3)]
        f = 1 / (1 + c)
        self.m = [[(i == j) + K[i][j] + K2[i][j] * f for j in range(3)] for i in range(3)]
    def multVec(self, v):
        r = [sum(self.m[i][j] * c for j, c in enumerate((v.x, v.y, v.z))) for i in range(3)]
        return V(*r)
    def multiply(self, o):
        return R(m=[[sum(self.m[i][t] * o.m[t][j] for t in range(3)) for j in range(3)] for i in range(3)])
class P:
    def __init__(self, base=None, rot=None): self.Base, self.Rotation = base or V(), rot or R()
    def multiply(self, o): return P(self.Rotation.multVec(o.Base) + self.Base, self.Rotation.multiply(o.Rotation))
FreeCAD.Vector, FreeCAD.Rotation, FreeCAD.Placement = V, R, P

class Plane: pass
class Cyl: pass
class Face:
    def __init__(self, n, c, surf=Plane): self.n, self.CenterOfMass, self.Surface, self.ParameterRange = n, c, surf(), (0, 1, 0, 1)
    def normalAt(self, u, v): return self.n
class Shape:
    Faces = [Face(V(1, 0, 0), V(50, 10, 5)), Face(V(0, 0, 1), V(0, 0, 0), Cyl)]
    def getElement(self, name): return self.Faces[int(name[4:]) - 1]
class O: Label = "Box"; Name = "Box"; Shape = Shape(); Placement = P()

got = {}
runners.tools = lambda g, s, h: got.update(h)
import types
std_more.tools(types.SimpleNamespace(unique=lambda *a, **k: None, doc=None))
lay = got["lay_face"]
out = {}
for align in ("keep", "origin"):
    pl, name, before = lay(O(), "Box.Face1", align)
    c = pl.Rotation.multVec(V(50, 10, 5)) + pl.Base
    n = pl.Rotation.multVec(V(1, 0, 0))
    out[align] = {"name": name, "before": before, "centre": [round(c.x, 6) + 0.0, round(c.y, 6) + 0.0, round(c.z, 6) + 0.0], "normal": [round(n.x, 6) + 0.0, round(n.y, 6) + 0.0, round(n.z, 6) + 0.0]}
for key, args in (("word", ("top", "keep")), ("range", ("Face9", "keep")), ("curved", ("Face2", "keep")), ("align", ("Face1", "centre"))):
    try:
        lay(O(), *args); out[key] = None
    except ToolError as e:
        out[key] = e.message
print(json.dumps(out))
''' % (ROOT, HERE)


class Lay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run([sys.executable, "-c", CHILD], capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise AssertionError(r.stderr[-2000:])
        cls.out = json.loads(r.stdout.strip().splitlines()[-1])

    def test_keep(self):
        k = self.out["keep"]
        self.assertEqual((k["name"], k["before"]), ("Face1", [1.0, 0.0, 0.0]))
        self.assertEqual(k["normal"], [0.0, 0.0, -1.0])
        self.assertEqual(k["centre"], [50.0, 10.0, 0.0])

    def test_origin(self):
        self.assertEqual(self.out["origin"]["centre"], [0.0, 0.0, 0.0])

    def test_refusals(self):
        self.assertIn("face_find", self.out["word"])
        self.assertIn("Face1..Face2", self.out["range"])
        self.assertIn("not flat", self.out["curved"])
        self.assertIn("\"keep\"", self.out["align"])


if __name__ == "__main__":
    unittest.main()
