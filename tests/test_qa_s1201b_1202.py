# SPDX-License-Identifier: LGPL-2.1-or-later
"""QA s1201b fixes (2 Dec): flags at the top of a batch answer (fix 1), the
name a batch asked for and the older object a later call read (fix 8),
doc_names always as "Label (Name)" (fix 10), and the card words (fixes 3,
5, 12, 13)."""
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agentlink import flags, namesread  # noqa: E402

TOOLS = json.load(open(os.path.join(ROOT, "agentlink", "data", "tools.json"), encoding="utf-8"))["entries"]
HUB = json.load(open(os.path.join(ROOT, "agentlink", "data", "hubcards.json"), encoding="utf-8"))["entries"]


class Flags(unittest.TestCase):
    def rows(self):
        return [
            {"tool": "doc_new", "ok": True, "result": {"document": "D"}},
            {"tool": "pd_primitive", "ok": True, "result": {"feature": "Disc 2", "nameTaken": "The name Disc is taken by Disc."}},
            {"tool": "sketch_add", "ok": True, "sketchChange": "Sketch is the profile of Pad: this change removed 9842.92 mm³ of Body (volume now 0 mm³).", "result": {}},
            {"tool": "pd_pocket", "ok": True, "result": {"noChange": "Pocket changed nothing.", "expected": [{"path": "volumeChange", "holds": False}, {"path": "box", "holds": True}]}},
            {"tool": "pd_pipe", "ok": True, "result": {"health": {"fault": True, "checkErrors": ["SelfIntersect"]}}},
            {"tool": "doc_save", "ok": True, "result": {"visibleSolids": [{"object": "Body", "label": "Body", "volume": 0.0, "box": [1, 1, 1]}, {"object": "Body001", "label": "Body001", "volume": 9.0}]}},
            {"tool": "pd_pad", "ok": False, "error": {"code": "x"}},
        ]

    def test_word_for_word_in_call_order(self):
        got = flags.of_rows(self.rows(), first=0)
        self.assertEqual([(f["call"], f["key"]) for f in got],
                         [(1, "nameTaken"), (2, "sketchChange"), (3, "noChange"), (3, "expected"), (4, "checkErrors"), (5, "visibleSolids")])
        self.assertEqual(got[0]["text"], "The name Disc is taken by Disc.")
        self.assertEqual(got[3]["text"], [{"path": "volumeChange", "holds": False}])
        self.assertEqual(got[5]["count"], 2)
        self.assertEqual(got[5]["text"][0], {"object": "Body", "label": "Body", "volume": 0.0})

    def test_placed_after_stays(self):
        out = {"stays": "Calls 0–1 ran and stay.", "results": self.rows(), "done": [0]}
        flags.place(out, 0)
        self.assertEqual(list(out)[:2], ["stays", "flags"])

    def test_one_call_has_no_flags(self):
        out = {"results": self.rows()[1:2]}
        flags.place(out, 0)
        self.assertNotIn("flags", out)

    def test_card(self):
        self.assertIn("flags", HUB["batch"]["returns"])


class NamesAsked(unittest.TestCase):
    class O:
        def __init__(self, name, label):
            self.Name, self.Label = name, label

    def test_older_object_read_for_an_asked_name(self):
        namesread.start(None)
        namesread.asked("Block", "Block 2", 3)
        namesread.note("Block", self.O("Block", "Block"))
        namesread.note("Block 2", self.O("Block001", "Block 2"))
        got = namesread.taken()
        self.assertEqual(got[0], {"given": "Block", "object": "Block", "label": "Block", "madeBefore": True, "askedBy": 3, "made": "Block 2"})
        self.assertEqual(len(got), 2)

    def test_nothing_asked_nothing_said_for_a_name(self):
        namesread.start(None)
        namesread.note("Block", self.O("Block", "Block"))
        self.assertEqual(namesread.taken(), [])


class Cards(unittest.TestCase):
    def test_pocket_and_hole_direction_words(self):
        pe = TOOLS["pd_pocket"]["card"]["effects"]
        self.assertFalse(any("goes into the body" in e for e in pe))
        self.assertFalse(any("against direction.along" in e for e in pe))
        self.assertIn("direction", TOOLS["pd_hole"]["inputSchema"]["properties"])
        self.assertIn("It goes that way whether or not the body is there", TOOLS["pd_hole"]["card"]["effects"])
        steps = json.dumps(TOOLS["pd_hole"]["steps"])
        self.assertIn("direction_reversed(sk, a.direction, 'pocket')", steps)

    def test_boolean_tool_bodies_and_draft_ends(self):
        self.assertIn("toolBodies", TOOLS["pd_boolean"]["card"]["returns"])
        self.assertIn("pullEnds", TOOLS["pd_draft"]["card"]["returns"])

    def test_noise_trimmed(self):
        notes = TOOLS["part_primitive"]["card"]["inputNotes"]
        self.assertEqual(sum("front face" in (v.get("means") or "") for v in notes.values()), 1)
        for n in ("pd_linear_pattern", "pd_pipe"):
            self.assertFalse(any("normalSpan" in e for e in TOOLS[n]["card"]["effects"]))
        self.assertFalse(any(re.search(r"\} there is a block", e) for e in TOOLS["sketch_new"]["card"]["effects"]))


class Source(unittest.TestCase):
    def src(self, *p):
        return open(os.path.join(ROOT, "agentlink", *p), encoding="utf-8").read()

    def test_doc_names_always_both(self):
        self.assertIn('f"{d.Label} ({d.Name})" for d in docs', self.src("families", "doc.py"))

    def test_no_change_way_and_in_void(self):
        src = self.src("families", "pd_common.py")
        self.assertIn("on the {way(b0, b1)} side of the sketch", src)
        self.assertIn("def in_void_words", src)
        self.assertIn('or "Pipe" in tid:', src)

    def test_copies_partial_baseline_and_arc3(self):
        self.assertIn("def original_removed", self.src("families", "feature.py"))
        self.assertIn("lie on one line, or two of them are the same point", self.src("families", "sketch.py"))


if __name__ == "__main__":
    unittest.main()
