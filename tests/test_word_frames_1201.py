# SPDX-License-Identifier: LGPL-2.1-or-later
# E20 (approved 1 Dec): a side word on a turned object can name other faces
# in the world's frame and in the object's own. The pick is then refused
# with both readings and the faces each names; "world:" or "own:" says which.
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agentlink import wordpick  # noqa: E402
from agentlink.protocol import ToolError  # noqa: E402

# A box turned 90 deg about Z: its own -Y face now faces world +X.
# World faces of a 10 x 10 x 10 box at the origin.
BOX = [{"name": "Face1", "type": "plane", "center": [-5, 0, 0], "normal": [-1, 0, 0], "area": 100},
       {"name": "Face2", "type": "plane", "center": [5, 0, 0], "normal": [1, 0, 0], "area": 100},
       {"name": "Face3", "type": "plane", "center": [0, -5, 0], "normal": [0, -1, 0], "area": 100},
       {"name": "Face4", "type": "plane", "center": [0, 5, 0], "normal": [0, 1, 0], "area": 100},
       {"name": "Face5", "type": "plane", "center": [0, 0, -5], "normal": [0, 0, -1], "area": 100},
       {"name": "Face6", "type": "plane", "center": [0, 0, 5], "normal": [0, 0, 1], "area": 100}]
ROT_Z90 = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]  # own x -> world y, own y -> world -x


def frames():
    return {"world": BOX, "own": wordpick.turned(BOX, ROT_Z90, inverse=True), "of": "Block"}


class Readings(unittest.TestCase):
    def test_front_reads_two_ways(self):
        with self.assertRaises(ToolError) as e:
            wordpick.resolve(BOX, "front", frames())
        m = e.exception.message
        self.assertIn("'front' reads two ways, because Block is turned", m)
        self.assertIn("World -Y: [{\"face\": \"Face3\"", m)
        self.assertIn("Block's own -Y: [{\"face\": \"Face2\"", m)
        self.assertIn("\"world:front\" or \"own:front\"", m)

    def test_a_frame_word_picks(self):
        self.assertEqual(wordpick.resolve(BOX, "world:front", frames())[0], [2])
        self.assertEqual(wordpick.resolve(BOX, "own:front", frames())[0], [1])

    def test_top_is_the_same_both_ways(self):
        self.assertEqual(wordpick.resolve(BOX, "top", frames())[0], [5])

    def test_no_frames_as_before(self):
        self.assertEqual(wordpick.resolve(BOX, "front")[0], [2])
        self.assertEqual(wordpick.resolve(BOX, "own:front")[0], [2])
        self.assertTrue(wordpick.is_pick("own:top.max[1]"))


if __name__ == "__main__":
    unittest.main()
