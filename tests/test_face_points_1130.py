# SPDX-License-Identifier: LGPL-2.1-or-later
"""face_points (owner, 30 Nov): "four holes on the top, evenly spaced" with the rule stated, the arithmetic by the hub."""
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
from agentlink.protocol import ToolError
from agentlink.families import pd_common as pc

class BB:
    def __init__(self, lo, hi): (self.XMin, self.YMin, self.ZMin), (self.XMax, self.YMax, self.ZMax) = lo, hi
class Face:
    def __init__(self, lo, hi): self.BoundBox = BB(lo, hi)
class Shape: Faces = [Face((0, 0, 10), (60, 20, 10)), Face((0, 0, 0), (60, 20, 10))]
class Tip: Label = "Pad"; Name = "Pad"
class Body: Label = "Body"
pc.tip_shape = lambda b: (Tip(), Shape())
pc.by_word = lambda sh, q: 0
pc.face_descs = lambda sh, pl=None: [{"type": "plane", "normal": [0, 0, 1], "area": 1200}, {"type": "cylinder", "normal": None, "area": 1}]
out = {}
out["gap"] = pc.face_points(Body(), "top", occurrences=4, along="x", ends="sameAsGap", across="centre")
out["ends"] = pc.face_points(Body(), "top", occurrences=4, along="x", ends=10, across=5)
out["inset"] = pc.face_points(Body(), "Pad.Face1", inset=5)
for name, kw in (("missing", dict(occurrences=4)), ("along", dict(occurrences=2, along="z", ends=1, across="centre")),
                 ("big", dict(inset=10)), ("cyl", None)):
    try:
        if name == "cyl":
            pc.face_points(Body(), "Pad.Face2", inset=1)
        else:
            pc.face_points(Body(), "top", **kw)
        out[name] = None
    except ToolError as e:
        out[name] = e.message
print(json.dumps(out))
''' % (ROOT, HERE)


class FacePoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run([sys.executable, "-c", CHILD], capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise AssertionError(r.stderr[-2000:])
        cls.out = json.loads(r.stdout.strip().splitlines()[-1])

    def test_same_as_gap(self):
        g = self.out["gap"]
        self.assertEqual(g["points"], [[12.0, 10.0, 10.0], [24.0, 10.0, 10.0], [36.0, 10.0, 10.0], [48.0, 10.0, 10.0]])
        self.assertEqual(g["gap"], 12.0)
        self.assertEqual(g["face"], "Pad.Face1")
        self.assertEqual(g["on"], "z 10")
        self.assertEqual(g["sketchXY"], [[12.0, 10.0], [24.0, 10.0], [36.0, 10.0], [48.0, 10.0]])

    def test_ends_in_mm(self):
        e = self.out["ends"]
        self.assertEqual([p[0] for p in e["points"]], [10.0, 23.3333, 36.6667, 50.0])
        self.assertEqual(e["pitch"], 13.3333)
        self.assertTrue(all(p[1] == 5.0 for p in e["points"]))

    def test_inset(self):
        self.assertEqual(self.out["inset"]["points"], [[5.0, 5.0, 10.0], [5.0, 15.0, 10.0], [55.0, 5.0, 10.0], [55.0, 15.0, 10.0]])

    def test_no_rule_of_its_own(self):
        self.assertIn("along, ends, across: missing", self.out["missing"])
        self.assertIn("no spacing rule of its own", self.out["missing"])
        self.assertIn("along 'z': x or y", self.out["along"])
        self.assertIn("two insets must be less", self.out["big"])
        self.assertIn("is a cylinder face", self.out["cyl"])


if __name__ == "__main__":
    unittest.main()
