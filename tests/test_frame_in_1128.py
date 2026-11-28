# SPDX-License-Identifier: LGPL-2.1-or-later
"""28 Nov ranking items 3 and 6: world points into a sketch (sketch_add
frame: "world") and the frame read (sketch_point). An XZ sketch of a body
at y 15: sketch x runs +X, sketch y runs +Z, the normal points -Y."""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

CHILD = '''
import json, sys
sys.path.insert(0, %r); sys.path.insert(0, %r)
import _datapd_standin
fc = _datapd_standin.install()
fc.patch()
from agentlink.protocol import ToolError
from agentlink.families import sketch
V = fc.Vec

class XZ:
    """The XZ plane at y 15: (u, v, h) -> (u, 15 - h, v)."""
    def __init__(s, inv=False):
        s.inv = inv
        s.Base = V(0, 15, 0)
    def inverse(s):
        return XZ(not s.inv)
    def multVec(s, p):
        if s.inv:
            return V(p.x, p.z, 15 - p.y)
        return V(p.x, 15 - p.z, p.y)

class Sk:
    Label = "Sketch"
    def getGlobalPlacement(s):
        return XZ()

sketch.axes = lambda pl: {"x": "+X", "y": "+Z", "normal": "-Y"}
out = {}
it, said = sketch.world_in(Sk(), {"kind": "circle", "center": [10, 12, 4], "radius": 3, "frame": "world"})
out["circle"] = [it, said]
it, said = sketch.world_in(Sk(), {"kind": "polyline", "points": [[0, 15, 0], [20, 15, 5]], "frame": "world"})
out["poly"] = [it, said]
try:
    sketch.world_in(Sk(), {"kind": "line", "from": [0, 0], "to": [1, 1, 1], "frame": "world"})
except ToolError as e:
    out["two"] = e.message if hasattr(e, "message") else str(e)
out["read"] = sketch.frame_points(Sk(), [10, 12, 4], [[1, 2], [3, 4]])
try:
    sketch.frame_points(Sk())
except ToolError as e:
    out["none"] = e.message if hasattr(e, "message") else str(e)
print(json.dumps(out))
''' % (ROOT, HERE)


def child():
    r = subprocess.run([sys.executable, "-c", CHILD], capture_output=True, text=True, timeout=120, cwd=HERE)
    if r.returncode != 0:
        raise AssertionError(r.stderr[-3000:])
    return json.loads(r.stdout.strip().splitlines()[-1])


class FrameIn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.got = child()

    def test_a_world_point_goes_to_the_sketch_with_its_distance_off_the_plane(self):
        it, said = self.got["circle"]
        self.assertEqual(it, {"kind": "circle", "center": [10.0, 4.0], "radius": 3})
        self.assertEqual(said, [{"input": "center", "world": [10.0, 12.0, 4.0], "sketch": [10.0, 4.0], "offPlane": 3.0}])

    def test_points_go_one_by_one(self):
        it, said = self.got["poly"]
        self.assertEqual(it["points"], [[0.0, 0.0], [20.0, 5.0]])
        self.assertEqual([s["input"] for s in said], ["points[0]", "points[1]"])
        self.assertEqual([s["offPlane"] for s in said], [0.0, 0.0])

    def test_a_point_of_two_numbers_is_refused_with_frame_world(self):
        self.assertIn("input.from: with frame world, a point is [x, y, z] in the world", self.got["two"])

    def test_the_read_goes_both_ways(self):
        r = self.got["read"]
        self.assertEqual(r["axes"], {"x": "+X", "y": "+Z", "normal": "-Y"})
        self.assertEqual(r["fromWorld"], [{"world": [10.0, 12.0, 4.0], "sketch": [10.0, 4.0], "offPlane": 3.0}])
        self.assertEqual(r["fromSketch"], [{"sketch": [1.0, 2.0], "world": [1.0, 15.0, 2.0]}, {"sketch": [3.0, 4.0], "world": [3.0, 15.0, 4.0]}])
        self.assertIn("Give world", self.got["none"])


if __name__ == "__main__":
    unittest.main()
