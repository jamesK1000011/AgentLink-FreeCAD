# SPDX-License-Identifier: LGPL-2.1-or-later
"""face_find (owner, 29 Nov): find faces by what they are and give their real
names; sketch_new and sketch_attach take a face name or a word pick. Run on
the stand-in FreeCAD in a child process."""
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
fc = _datapd_standin.install()
fc.patch()
from agentlink.protocol import ToolError
from agentlink.families import pd_common as pc

def face(center, normal, area=100.0, type="plane"):
    return {"center": list(center), "at": list(center), "normal": list(normal) if normal else None, "area": area, "type": type}

FACES = [face((0, 0, 10), (0, 0, 1), 400), face((0, 0, 20), (0, 0, 1), 100), face((0, 0, 0), (0, 0, -1), 400),
         face((5, 5, 5), (0.6, 0, 0.8), 50), face((0, 0, 5), None, 30, "cylinder")]

class Tip: Label = "Pad"; Name = "Pad"
class Body: Label = "Body"; Name = "Body"
pc.tip_shape = lambda b: (Tip(), object())
pc.face_descs = lambda sh, pl=None: [dict(f) for f in FACES]
pc.word_descs = lambda sh: [dict(f, name="Face%%d" %% (i + 1)) for i, f in enumerate(FACES)]

def names(r): return [m["face"] for m in r["matches"]]
out = {}
out["all"] = pc.face_find(Body())["count"]
out["up"] = names(pc.face_find(Body(), facing=[0, 0, 1]))
out["largest_up"] = names(pc.face_find(Body(), facing=[0, 0, 2], largest=True))
out["tilted"] = names(pc.face_find(Body(), facing=[0.6, 0, 0.8]))
out["cyl"] = pc.face_find(Body(), type="cylinder")["matches"]
out["pick"] = names(pc.face_find(Body(), pick="top.all"))
out["pick_max"] = names(pc.face_find(Body(), pick="top.max[1]"))
try:
    pc.face_find(Body(), pick="top", facing=[0, 0, 1]); out["both"] = None
except ToolError as e:
    out["both"] = e.message
try:
    pc.face_find(Body(), facing=[0, 0, 0]); out["zero"] = None
except ToolError as e:
    out["zero"] = e.message
class O: Label = "Pad"; Name = "Pad"
class O2: Label = "My pad"; Name = "Pad001"
out["name"] = [pc.face_name((O(), ["Face6"])), pc.face_name((O2(), ["Face2"]))]
print(json.dumps(out))
''' % (ROOT, HERE)


class FaceFind(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run([sys.executable, "-c", CHILD], capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise AssertionError(r.stderr[-3000:])
        cls.out = json.loads(r.stdout.strip().splitlines()[-1])

    def test_nothing_given_is_every_face(self):
        self.assertEqual(self.out["all"], 5)

    def test_facing_and_largest(self):
        self.assertEqual(self.out["up"], ["Pad.Face1", "Pad.Face2"])
        self.assertEqual(self.out["largest_up"], ["Pad.Face1"])
        self.assertEqual(self.out["tilted"], ["Pad.Face4"])

    def test_type_row(self):
        row = self.out["cyl"][0]
        self.assertEqual(row["face"], "Pad.Face5")
        self.assertEqual(row["type"], "cylinder")
        self.assertIsNone(row["normal"])

    def test_word_picks(self):
        self.assertEqual(sorted(self.out["pick"]), ["Pad.Face1", "Pad.Face2"])
        self.assertEqual(self.out["pick_max"], ["Pad.Face2"])
        self.assertIn("pick: not with facing", self.out["both"])
        self.assertIn("not zero", self.out["zero"])

    def test_face_name(self):
        self.assertEqual(self.out["name"], ["Pad.Face6", "Pad001.Face2"])


class Schema(unittest.TestCase):
    def test_sketch_face_is_text_and_the_card_says_where_to_find_one(self):
        with open(os.path.join(ROOT, "agentlink", "data", "tools.json"), encoding="utf-8") as f:
            d = json.load(f)["entries"]
        for t in ("sketch_new", "sketch_attach"):
            self.assertEqual(d[t]["inputSchema"]["properties"]["face"], {"type": "string"}, t)
            self.assertIn("face_find", d[t]["card"]["inputNotes"]["face"]["means"], t)
        self.assertFalse(d["face_find"]["changes"])

    def test_sketch_new_takes_an_edge_as_sketch_attach_does(self):
        with open(os.path.join(ROOT, "agentlink", "data", "tools.json"), encoding="utf-8") as f:
            d = json.load(f)["entries"]
        new, att = d["sketch_new"], d["sketch_attach"]
        for k in ("edge", "mode", "at"):
            self.assertEqual(new["inputSchema"]["properties"][k], att["inputSchema"]["properties"][k], k)
        self.assertIn("NormalToEdge", new["card"]["inputNotes"]["edge"]["means"])
        self.assertIn("one of them", new["steps"][1]["refuse"])
        self.assertIn("sketch_new { edge:", " ".join(d["pd_pipe"]["card"]["effects"]))


if __name__ == "__main__":
    unittest.main()
