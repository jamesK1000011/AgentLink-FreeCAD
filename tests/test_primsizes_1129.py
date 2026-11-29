# SPDX-License-Identifier: LGPL-2.1-or-later
"""Primitive sizes flat, by FreeCAD's names (primsizes.py, owner 29 Nov)."""
import json
import os
import unittest

from agentlink import primsizes
from agentlink.protocol import ToolError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = json.load(open(os.path.join(ROOT, "agentlink", "data", "tools.json"), encoding="utf-8"))["entries"]


class Sizes(unittest.TestCase):
    def test_box(self):
        v, ng = primsizes.sizes("box", {"kind": "box", "length": 20, "width": 10})
        self.assertEqual(v, {"Length": 20.0, "Width": 10.0, "Height": 10.0})
        self.assertEqual(ng, {"height": 10})

    def test_prism_count(self):
        v, _ = primsizes.sizes("prism", {"polygon": 8, "circumradius": 3, "height": 4})
        self.assertEqual(v["Polygon"], 8)
        self.assertIsInstance(v["Polygon"], int)

    def test_a_size_of_another_kind(self):
        with self.assertRaises(ToolError) as c:
            primsizes.sizes("cylinder", {"length": 5})
        self.assertIn("length: a size of kind box", c.exception.message)
        self.assertIn("radius, height, angle", c.exception.message)

    def test_kinds_limit_the_owner_list(self):
        with self.assertRaises(ToolError) as c:
            primsizes.sizes("box", {"radius3": 2}, ("box", "cylinder"))
        self.assertIn("radius3", c.exception.message)

    def test_what_freecad_cannot_build(self):
        for kind, a, words in (("box", {"length": 0}, "length: above 0"), ("cone", {"radius1": 3, "radius2": 3}, "equal radii"),
                               ("torus", {"radius1": 2, "radius2": 3}, "cuts through itself"), ("prism", {"polygon": 2}, "3 or more"),
                               ("tube", {"outerRadius": 2, "innerRadius": 3}, "under outerRadius"), ("wedge", {"xmax": -1}, "xmax above xmin"),
                               ("cylinder", {"angle": 400}, "at most 360"), ("box", {"length": "10"}, "a number")):
            with self.assertRaises(ToolError, msg=kind) as c:
                primsizes.sizes(kind, a)
            self.assertIn(words, c.exception.message, kind)


class Schemas(unittest.TestCase):
    def test_both_tools_take_the_same_names(self):
        pd = E["pd_primitive"]["inputSchema"]["properties"]
        part = E["part_primitive"]["inputSchema"]["properties"]
        for k in ("length", "width", "height", "radius", "radius1", "radius2", "polygon", "circumradius", "xmin", "z2max"):
            self.assertIn(k, pd, k)
            self.assertIn(k, part, k)
        self.assertNotIn("size", pd)
        self.assertNotIn("size", part)
        self.assertIn("outerRadius", part)
        self.assertIn("radius3", pd)

    def test_every_size_has_a_note(self):
        for tool in ("pd_primitive", "part_primitive"):
            notes = E[tool]["card"]["inputNotes"]
            for k in E[tool]["inputSchema"]["properties"]:
                self.assertIn(k, notes, (tool, k))


if __name__ == "__main__":
    unittest.main()
