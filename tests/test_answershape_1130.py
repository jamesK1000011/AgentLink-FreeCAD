# SPDX-License-Identifier: LGPL-2.1-or-later
"""Delta and lazy answers, named sets and the session default for what (owner, 30 Nov)."""
import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agentlink import answershape as sh  # noqa: E402
from agentlink import selectwhat  # noqa: E402
from agentlink.protocol import ToolError  # noqa: E402


class Doc:
    Name, UndoCount, RedoCount = "D", 3, 0


def session():
    return types.SimpleNamespace(doc=Doc())


class Delta(unittest.TestCase):
    def setUp(self):
        os.environ.pop("AGENTLINK_DELTA", None)
        os.environ.pop("AGENTLINK_LAZY", None)

    def test_same_parts_left_out_and_named(self):
        s = session()
        a = {"feature": "Pad", "body": "Body", "volume": 10, "stored": {"Length": 5}, "bounds": [0, 1]}
        self.assertEqual(sh.shape(s, "pd_pad", dict(a)), a)
        b = dict(a, volume=12)
        got = sh.shape(s, "pd_pad", b)
        self.assertEqual(got["volume"], 12)
        self.assertNotIn("stored", got)
        self.assertEqual(got["sameAsLast"], {"tool": "pd_pad", "of": "Body", "parts": ["stored", "bounds"]})

    def test_asked_parts_and_keep_parts_stay(self):
        s = session()
        a = {"feature": "Pad", "body": "Body", "volume": 10}
        sh.shape(s, "pd_pad", dict(a))
        got = sh.shape(s, "pd_pad", dict(a), asked=["volume"])
        self.assertEqual(got["volume"], 10)
        self.assertEqual(got["feature"], "Pad")

    def test_an_outside_change_gives_the_whole_answer(self):
        s = session()
        a = {"feature": "Pad", "body": "Body", "volume": 10}
        sh.mark_before(s)
        sh.shape(s, "pd_pad", dict(a))
        sh.mark_after(s)
        s.doc.UndoCount = 2  # the person pressed undo
        sh.mark_before(s)
        got = sh.shape(s, "pd_pad", dict(a))
        self.assertEqual(got["volume"], 10)
        self.assertIn("full", got)

    def test_off(self):
        os.environ["AGENTLINK_DELTA"] = "0"
        s = session()
        a = {"feature": "Pad", "body": "Body", "volume": 10}
        sh.shape(s, "pd_pad", dict(a))
        self.assertEqual(sh.shape(s, "pd_pad", dict(a)), a)


class Lazy(unittest.TestCase):
    def setUp(self):
        os.environ.pop("AGENTLINK_DELTA", None)
        os.environ.pop("AGENTLINK_LAZY", None)

    def test_a_large_part_is_held_and_read_back(self):
        s = session()
        faces = [{"face": f"Pad.Face{i}", "normal": "+Z", "area": 1.0} for i in range(200)]
        got = sh.shape(s, "pd_pad", {"feature": "Pad", "made": faces})
        self.assertEqual(got["made"]["kind"], "list of 200")
        self.assertEqual(sh.held(s, "held." + got["made"]["held"]), faces)

    def test_asked_is_never_held(self):
        s = session()
        faces = [{"face": f"Pad.Face{i}"} for i in range(400)]
        got = sh.shape(s, "pd_pad", {"feature": "Pad", "made": faces}, asked=["made"])
        self.assertIsInstance(got["made"], list)


class Sets(unittest.TestCase):
    def test_named_set(self):
        body = {"feature": "Pad", "volume": 1, "box": [1, 1, 1], "stored": {}}
        self.assertEqual(selectwhat.answer(body, ["brief"]), {"feature": "Pad", "volume": 1, "box": [1, 1, 1]})

    def test_default(self):
        s = session()
        sh.set_default(s, ["brief"])
        self.assertEqual(sh.default(s), ["brief"])
        sh.set_default(s, [])
        self.assertIsNone(sh.default(s))
        with self.assertRaises(ToolError):
            sh.set_default(s, 5)


if __name__ == "__main__":
    unittest.main()
