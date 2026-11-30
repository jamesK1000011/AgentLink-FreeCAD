# SPDX-License-Identifier: LGPL-2.1-or-later
"""Word picks (picks.py, owner 29 Nov): side words, max/min/all, places from 1."""
import os
import unittest

from agentlink import wordpick as picks
from agentlink.protocol import ToolError


def face(name, center, normal, area=100.0, type="plane"):
    return {"name": name, "center": list(center), "normal": list(normal), "area": area, "type": type}


# A block with three steps up its top: tops at z 10, 20, 30; one bottom; a hole.
STEPS = [
    face("Face1", (5, 5, 10), (0, 0, 1)),
    face("Face2", (15, 5, 20), (0, 0, 1)),
    face("Face3", (25, 5, 30), (0, 0, 1)),
    face("Face4", (15, 5, 0), (0, 0, -1), 300),
    face("Face5", (15, 0, 15), (0, -1, 0)),
    face("Face6", (15, 10, 15), (0, 1, 0)),
    face("Face7", (0, 5, 5), (-1, 0, 0)),
    face("Face8", (30, 5, 15), (1, 0, 0)),
    face("Face9", (10, 5, 15), (1, 0, 0)),   # riser of step 1
    face("Face10", (20, 5, 25), (1, 0, 0)),  # riser of step 2
    face("Face11", (15, 5, 5), (0, 0, 1), 10, "cylinder"),
]


def names(faces, picks_):
    idx, _ = picks.resolve(faces, picks_)
    return [faces[i]["name"] for i in idx]


class Parse(unittest.TestCase):
    def test_forms(self):
        self.assertEqual(picks.parse("top")["end"], None)
        self.assertEqual(picks.parse("top.max")["places"], [1])
        self.assertEqual(picks.parse("top.max[1..3,5]")["places"], [1, 2, 3, 5])
        self.assertEqual(picks.parse("top.max[2,2,1]")["places"], [2, 1])
        self.assertEqual(picks.parse("z.min[1]")["axis"], 2)
        self.assertEqual(picks.parse("rear.all")["side"], "+y")

    def test_refusals(self):
        for bad, words in (("z[1]", "names its end"), ("z", "names its end"), ("top[1]", "after max or min"),
                           ("top.max[0]", "count from 1"), ("top.max[3..1]", "count up"), ("top.max[1:3]", "not a place"),
                           ("back", "not a side"), ("top.mid", "max, min or all"), ("top.all[1]", "after max or min")):
            with self.assertRaises(ToolError, msg=bad) as c:
                picks.parse(bad)
            self.assertIn(words, c.exception.message, bad)

    def test_is_pick(self):
        self.assertTrue(picks.is_pick("top.max[2]"))
        self.assertTrue(picks.is_pick("z.min[1]"))
        self.assertFalse(picks.is_pick("Pad.Face6"))
        self.assertFalse(picks.is_pick("Box"))


class Resolve(unittest.TestCase):
    def test_steps(self):
        self.assertEqual(names(STEPS, "top.max[1]"), ["Face3"])
        self.assertEqual(names(STEPS, "top.max"), ["Face3"])
        self.assertEqual(names(STEPS, "top.max[2]"), ["Face2"])
        self.assertEqual(names(STEPS, "top.min[1]"), ["Face1"])
        self.assertEqual(names(STEPS, "top.max[1,2]"), ["Face3", "Face2"])
        self.assertEqual(names(STEPS, "top.max[1..3]"), ["Face3", "Face2", "Face1"])
        self.assertEqual(names(STEPS, "top.all"), ["Face1", "Face2", "Face3"])

    def test_bottom_max_is_lowest(self):
        self.assertEqual(names(STEPS, "bottom.max"), ["Face4"])
        self.assertEqual(names(STEPS, "bottom"), ["Face4"])

    def test_axis_either_way(self):
        self.assertEqual(names(STEPS, "z.max[1]"), ["Face3"])
        self.assertEqual(names(STEPS, "z.min[1]"), ["Face4"])
        self.assertEqual(names(STEPS, "x.max[1]"), ["Face8"])
        self.assertEqual(names(STEPS, "x.min[1]"), ["Face7"])

    def test_one_face_needed(self):
        with self.assertRaises(ToolError) as c:
            picks.resolve(STEPS, "top")
        self.assertIn("3 flat faces facing top", c.exception.message)
        self.assertIn("top.max[1]", c.exception.message)
        self.assertEqual(names(STEPS, "front"), ["Face5"])

    def test_place_past_the_end(self):
        with self.assertRaises(ToolError) as c:
            picks.resolve(STEPS, "top.max[4]")
        self.assertEqual(c.exception.code, "not_found")
        self.assertIn("3 levels", c.exception.message)

    def test_tie(self):
        twin = STEPS + [face("Face12", (25, 8, 30), (0, 0, 1))]
        with self.assertRaises(ToolError) as c:
            picks.resolve(twin, "top.max[1]")
        self.assertIn("2 faces on one plane", c.exception.message)
        self.assertIn("Face12", c.exception.message)
        self.assertEqual(names(twin, "top.max[2]"), ["Face2"])

    def test_cylinder_is_not_flat(self):
        self.assertNotIn("Face11", names(STEPS, "top.all"))

    def test_across_sides(self):
        idx, read_as = picks.resolve(STEPS, ["top.max[1..2]", "rear.all", "left.min[1]"])
        self.assertEqual([STEPS[i]["name"] for i in idx], ["Face3", "Face2", "Face6", "Face7"])
        self.assertEqual(read_as[1], {"pick": "rear.all", "faces": ["Face6"]})

    def test_list_all_or_nothing(self):
        with self.assertRaises(ToolError) as c:
            picks.resolve(STEPS, ["top.max[1]", "top.max[9]"])
        self.assertIn("Nothing was done", c.exception.message)
        self.assertIn("top.max[9]", c.exception.message)

    def test_no_dupes(self):
        self.assertEqual(names(STEPS, ["top.max[1]", "top.all"]), ["Face3", "Face1", "Face2"])




class EdgeWords(unittest.TestCase):
    """Owner, 30 Nov: "top.rear" is the one edge where two picked faces meet."""

    def test_split(self):
        import subprocess, sys, json as _j
        here = os.path.dirname(os.path.abspath(__file__))
        code = ("import sys, json; sys.path.insert(0, %r); sys.path.insert(0, %r); import _datapd_standin; _datapd_standin.install(); "
                "from agentlink.families import pd_common as pc; "
                "print(json.dumps([pc.edge_word_split(t) for t in ['top.rear', 'top.max[1].rear', 'top', 'Edge3', 'top.all', 'z.max[1].front']]))"
                % (os.path.dirname(here), here))
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        self.assertEqual(_j.loads(r.stdout.strip().splitlines()[-1]),
                         [["top", "rear"], ["top.max[1]", "rear"], None, None, None, ["z.max[1]", "front"]])


if __name__ == "__main__":
    unittest.main()
