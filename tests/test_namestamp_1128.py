# SPDX-License-Identifier: LGPL-2.1-or-later
"""28 Nov ranking item 9: a face name given before its object's shape
changed is answered with namesChanged (the shape then and now); nothing is
remapped. Plain Python stand-ins: no FreeCAD."""
import types
import unittest

from agentlink import namestamp


class Shape:
    def __init__(self, faces):
        self.Faces = [object()] * faces
        self.Edges = [object()] * (faces * 2)
        self.BoundBox = types.SimpleNamespace(XMin=0, YMin=0, ZMin=0, XMax=10, YMax=10, ZMax=faces)

    def isNull(self):
        return False


class Doc:
    def __init__(self):
        self.objs = {"Pad": types.SimpleNamespace(Shape=Shape(6))}

    def getObject(self, n):
        return self.objs.get(n)

    def getObjectsByLabel(self, n):
        return []


class Names(unittest.TestCase):
    def test_names_are_found_once(self):
        self.assertEqual(namestamp.names_in({"a": "Pad.Face3", "b": ["Pad.Face3", "Pocket.Edge12"], "c": "Face3"}), ["Pad.Face3", "Pocket.Edge12"])

    def test_a_name_after_a_change_is_said_and_a_fresh_one_is_not(self):
        s = types.SimpleNamespace(doc=Doc())
        namestamp.remember(s, '{"made": [{"face": "Pad.Face6"}]}', 1)
        self.assertEqual(namestamp.changed(s, {"plane": "Pad.Face6"}), [])
        s.doc.objs["Pad"].Shape = Shape(9)
        got = namestamp.changed(s, {"plane": "Pad.Face6"})
        self.assertEqual(got[0]["name"], "Pad.Face6")
        self.assertEqual(got[0]["givenInCall"], 1)
        self.assertEqual((got[0]["shapeThen"]["faces"], got[0]["shapeNow"]["faces"]), (6, 9))
        # Given again from the new shape: no longer said.
        namestamp.remember(s, "Pad.Face6", 2)
        self.assertEqual(namestamp.changed(s, {"plane": "Pad.Face6"}), [])


if __name__ == "__main__":
    unittest.main()
