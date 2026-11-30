# SPDX-License-Identifier: LGPL-2.1-or-later
"""Owner, 30 Nov: pad and pocket take direction, a world axis; the hub sets FreeCAD's Reversed."""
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

class V:
    def __init__(self, x, y, z): self.x, self.y, self.z = x, y, z
class Rot:
    def __init__(self, n): self.n = n
    def multVec(self, v): return V(*self.n)
class PL:
    def __init__(self, n): self.Rotation = Rot(n)
class Sk:
    Label = "Sketch"
    def __init__(self, n): self.n = n
    def getGlobalPlacement(self): return PL(self.n)
pc.FreeCAD.Vector = lambda x, y, z: V(x, y, z)
out = {}
up, down = Sk((0, 0, 1)), Sk((0, 0, -1))
out["pad_up_+Z"] = pc.direction_reversed(up, "+Z", "pad")
out["pad_up_-Z"] = pc.direction_reversed(up, "-z", "pad")
out["pocket_up_-Z"] = pc.direction_reversed(up, "-Z", "pocket")
out["pocket_up_+Z"] = pc.direction_reversed(up, "+Z", "pocket")
out["pad_down_+Z"] = pc.direction_reversed(down, "+Z", "pad")
for name, sk, w in (("side", up, "+X"), ("word", up, "up")):
    try:
        pc.direction_reversed(sk, w, "pad"); out[name] = None
    except ToolError as e:
        out[name] = e.message
print(json.dumps(out))
''' % (ROOT, HERE)


class Direction(unittest.TestCase):
    def test_reversed_from_the_axis(self):
        r = subprocess.run([sys.executable, "-c", CHILD], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        out = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual([out["pad_up_+Z"], out["pad_up_-Z"], out["pocket_up_-Z"], out["pocket_up_+Z"], out["pad_down_+Z"]],
                         [False, True, False, True, True])
        self.assertIn("normal is +Z", out["side"])
        self.assertIn("not along X", out["side"])
        self.assertIn("one of +X, -X", out["word"])


if __name__ == "__main__":
    unittest.main()
