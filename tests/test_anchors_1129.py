# SPDX-License-Identifier: LGPL-2.1-or-later
"""Anchors (anchors.py, owner 29 Nov): places by words, numbers and points."""
import unittest

from agentlink import anchors
from agentlink.protocol import ToolError


def face(name, center, normal):
    return {"name": name, "center": list(center), "normal": list(normal), "area": 100.0, "type": "plane"}


class Reader(anchors.Reader):
    BOX = ((0.0, 0.0, 0.0), (40.0, 30.0, 20.0))
    FACES = [face("Face1", (20, 15, 20), (0, 0, 1)), face("Face2", (20, 15, 0), (0, 0, -1)),
             face("Face3", (10, 15, 10), (0, 0, 1)), face("Face4", (40, 15, 10), (1, 0, 0))]

    def bounds(self, name):
        if name not in ("Box", "My Box"):
            raise ToolError("not_found", f"no object {name!r}")
        return self.BOX[0], self.BOX[1], name

    def faces(self, name):
        self.bounds(name)
        return self.FACES, name


R = Reader()


class Numbers(unittest.TestCase):
    def setUp(self):
        anchors.start()

    def test_scalars_and_sums(self):
        self.assertEqual(anchors.number(R, "Box.maxX"), 40.0)
        self.assertEqual(anchors.number(R, "Box.minX + 10"), 10.0)
        self.assertEqual(anchors.number(R, "(Box.maxX - Box.minX) / 4"), 10.0)
        self.assertEqual(anchors.number(R, "Box.centreY"), 15.0)
        self.assertEqual(anchors.number(R, "<<My Box>>.sizeZ * 2"), 40.0)
        got = anchors.taken()
        self.assertEqual(got[1], {"anchor": "Box.minX + 10", "readAs": 10.0, "from": "Box.minX = 0 (Box)"})
        self.assertEqual(anchors.taken(), [])

    def test_no_code(self):
        for bad in ("Box.maxX + __import__('os')", "Box.maxX ** 2", "Box.length", "Box.maxX +"):
            with self.assertRaises(ToolError, msg=bad):
                anchors.number(R, bad)


class Points(unittest.TestCase):
    def setUp(self):
        anchors.start()

    def test_box_points(self):
        self.assertEqual(anchors.point(R, "Box.centre"), [20.0, 15.0, 10.0])
        self.assertEqual(anchors.point(R, "Box.max"), [40.0, 30.0, 20.0])

    def test_face_centre_by_pick(self):
        self.assertEqual(anchors.point(R, "Box.top.max[1].centre"), [20.0, 15.0, 20.0])
        self.assertEqual(anchors.point(R, "Box.top.min[1].centre"), [10.0, 15.0, 10.0])
        self.assertEqual(anchors.point(R, "Box.right.centre"), [40.0, 15.0, 10.0])
        self.assertEqual(anchors.taken()[0]["from"], "Box.Face1")

    def test_a_pick_of_two_faces_is_refused(self):
        with self.assertRaises(ToolError) as c:
            anchors.point(R, "Box.top.centre")
        self.assertIn("2 flat faces facing top", c.exception.message)

    def test_vec3(self):
        self.assertEqual(anchors.vec3(R, "Box.top.max[1].centre", "at"), [20.0, 15.0, 20.0])
        self.assertEqual(anchors.vec3(R, ["Box.maxX + 5", 0, "Box.maxZ"], "at"), [45.0, 0.0, 20.0])
        self.assertIsNone(anchors.vec3(R, [1, 2, 3], "at"))
        self.assertIsNone(anchors.vec3(R, "+z", "at"))
        with self.assertRaises(ToolError):
            anchors.vec3(R, "Box.maxX + 5", "at")


if __name__ == "__main__":
    unittest.main()


class InInputs(unittest.TestCase):
    """protocol.check_input reads an anchor where a number or a point goes."""

    def setUp(self):
        anchors.start(lambda: R)

    def tearDown(self):
        anchors.start(None)

    def test_number_and_point_inputs(self):
        from agentlink.protocol import check_input

        schema = {"type": "object", "properties": {"length": {"type": "number"}, "at": {"type": "array", "items": {"type": "number"}}}}
        args = {"length": "Box.sizeX / 2", "at": "Box.top.max[1].centre"}
        check_input(schema, args, "x_tool")
        self.assertEqual(args, {"length": 20.0, "at": [20.0, 15.0, 20.0]})
        args = {"at": ["Box.maxX + 5", 0, 3]}
        check_input(schema, args, "x_tool")
        self.assertEqual(args["at"], [45.0, 0.0, 3.0])
        self.assertEqual(len(anchors.taken()), 3)

    def test_no_document_leaves_it_to_the_type_check(self):
        from agentlink.protocol import check_input

        anchors.start(None)
        schema = {"type": "object", "properties": {"length": {"type": "number"}}}
        with self.assertRaises(ToolError):
            check_input(schema, {"length": "Box.maxX"}, "x_tool")
