# SPDX-License-Identifier: LGPL-2.1-or-later
"""28 Nov quick wins from the ranking QA: a single "did you mean" pick only
at the hint level, an "unknown" outcome where the take-back was not read,
up on sketch_attach, the revolve axis in world words, and pd_primitive
sizes on X, Y and Z."""
import json
import os
import pathlib
import types
import unittest
from unittest import mock

from agentlink import changes
from agentlink.protocol import meant_words

DATA = json.loads((pathlib.Path(__file__).resolve().parents[1] / "agentlink" / "data" / "tools.json").read_text())["entries"]


class DidYouMean(unittest.TestCase):
    def test_the_facts_level_gives_no_pick(self):
        with mock.patch.dict(os.environ, {"AGENTLINK_HELP_LEVEL": "0"}):
            self.assertEqual(meant_words("lenght", ["length", "length2", "reversed"]), "")

    def test_the_hint_level_gives_one_clear_pick(self):
        with mock.patch.dict(os.environ, {"AGENTLINK_HELP_LEVEL": "1"}):
            self.assertEqual(meant_words("lenght", ["length", "reversed"]), " Did you mean length?")
            # Two names that are as close as each other: no pick.
            self.assertEqual(meant_words("offset3", ["offset1", "offset2"]), "")


class UnknownOutcome(unittest.TestCase):
    def test_a_document_that_cannot_be_read_gives_unknown(self):
        class Doc:
            @property
            def Objects(self):
                raise RuntimeError("gone")

        exc = types.SimpleNamespace()
        changes.mark_outcome(exc, [], [], Doc(), set())
        self.assertEqual(exc.outcome, "unknown")

    def test_nothing_changed_is_still_not_started(self):
        exc = types.SimpleNamespace()
        changes.mark_outcome(exc, [], [], types.SimpleNamespace(Objects=[]), set())
        self.assertEqual(exc.outcome, "not_started")


class Cards(unittest.TestCase):
    def test_sketch_attach_takes_up(self):
        e = DATA["sketch_attach"]
        self.assertEqual(e["inputSchema"]["properties"]["up"]["enum"], ["x", "y", "z"])
        self.assertIn({"inputs": ["up", "rotate"], "rel": "excludes", "line": "up, or rotate"}, e["card"]["links"])

    def test_revolve_and_groove_give_the_axis_in_the_world(self):
        for n in ("pd_revolution", "pd_groove"):
            self.assertIn("axisWorld", DATA[n]["card"]["returns"])
            self.assertIn({"put": {"axisWorld": "=rev_axis(f)"}}, DATA[n]["answer"]["then"])

    def test_primitive_sizes_name_their_axis(self):
        notes = DATA["pd_primitive"]["card"]["inputNotes"]
        self.assertIn("along X", notes["length"]["means"])
        self.assertIn("along Y", notes["width"]["means"])
        self.assertIn("along Z", notes["height"]["means"])


if __name__ == "__main__":
    unittest.main()
