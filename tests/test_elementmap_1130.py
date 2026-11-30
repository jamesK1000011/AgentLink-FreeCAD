# SPDX-License-Identifier: LGPL-2.1-or-later
"""Element names that follow FreeCAD's element map (element-map plan step 2, 30 Nov)."""
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from agentlink import elementmap as em  # noqa: E402
from agentlink.protocol import ToolError  # noqa: E402


class Shape:
    def __init__(self):
        self.map = {"Face6": "#14:1;:G0;XTR;:Hd1a:8,F", "Edge5": "#11;:G;XTR;:Hd1a:7,E"}
        self.ElementMapSize = 2

    def isNull(self):
        return False

    def getElementMappedName(self, idx):
        return self.map.get(idx, "")

    def getElementIndexedName(self, name):
        rev = {v: k for k, v in self.map.items()}
        return rev.get(name[1:], "")


class Obj:
    def __init__(self):
        self.Name, self.Label, self.Shape = "Pad", "Pad", Shape()


class Doc:
    Name = "D"

    def __init__(self):
        self.o = Obj()

    def getObject(self, n):
        return self.o if n == "Pad" else None

    def getObjectsByLabel(self, n):
        return [self.o] if n == "Pad" else []


class Follow(unittest.TestCase):
    def setUp(self):
        self.s = types.SimpleNamespace(doc=Doc())
        em._kept.clear()
        em.remember(self.s, {"faces": [{"name": "Pad.Face6"}], "edge": "Pad.Edge5", "word": "Pad.top"})

    def test_same_name_untouched(self):
        a = {"face": "Pad.Face6"}
        self.assertEqual(em.follow(self.s, a), [])
        self.assertEqual(a, {"face": "Pad.Face6"})

    def test_renumbered(self):
        sh = self.s.doc.o.Shape
        sh.map = {"Face10": sh.map["Face6"], "Edge5": sh.map["Edge5"]}
        a = {"faces": ["Pad.Face6", "Pad.Edge5"]}
        out = em.wrap(self.s, lambda: {"ok": True}, a)
        self.assertEqual(a["faces"], ["Pad.Face10", "Pad.Edge5"])
        self.assertEqual(out["renamed"], [{"input": "Pad.Face6", "now": "Pad.Face10", "by": "FreeCAD element map"}])
        # The new name is kept: sent again, it stays.
        b = {"face": "Pad.Face10"}
        self.assertEqual(em.follow(self.s, b), [])

    def test_old_names_not_kept(self):
        sh = self.s.doc.o.Shape
        sh.map = {"Face10": sh.map["Face6"], "Face6": "#d:6;:G;XTR;:Hd1a:7,F", "Edge5": sh.map["Edge5"]}
        # An answer that says what FreeCAD renamed: was is the old shape's name.
        em.remember(self.s, {"health": {"renamed": [{"was": "Pad.Face6", "now": "Pad.Face10"}]}})
        a = {"face": "Pad.Face6"}
        self.assertEqual(em.follow(self.s, a)[0]["now"], "Pad.Face10")

    def test_lost(self):
        self.s.doc.o.Shape.map = {"Edge5": "#11;:G;XTR;:Hd1a:7,E"}
        with self.assertRaises(ToolError) as e:
            em.follow(self.s, {"face": "Pad.Face6"})
        self.assertIn("element map has no face", e.exception.message)

    def test_no_map_used_as_sent(self):
        sh = self.s.doc.o.Shape
        sh.map, sh.ElementMapSize = {}, 0
        a = {"face": "Pad.Face6"}
        self.assertEqual(em.follow(self.s, a), [])

    def test_never_given_used_as_sent(self):
        a = {"face": "Pad.Face3"}
        self.assertEqual(em.follow(self.s, a), [])


if __name__ == "__main__":
    unittest.main()
