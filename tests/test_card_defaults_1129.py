# SPDX-License-Identifier: LGPL-2.1-or-later
"""The card's default fields as one named setting (owner, 29 Nov)."""
import os
import unittest

from agentlink import cards

CARD = {"tool": "pd_pad", "group": "feature", "changes": True, "does": "Pad", "freecad": ["PartDesign_Pad"], "inputs": {"length": "number"},
        "inputNotes": {"length": {"means": "depth", "unit": "mm"}}, "links": [{"line": "x"}], "effects": ["e"],
        "returns": {"volume": {"means": "v"}, "faces": {"means": "f"}}, "examples": {"plain": {"a": 1}, "ready": {"b": 2}}}


class CardSets(unittest.TestCase):
    def tearDown(self):
        os.environ.pop("AGENTLINK_CARD_DEFAULTS", None)

    def test_all_is_the_default_and_changes_nothing(self):
        self.assertEqual(cards.card_set(), "all")
        self.assertEqual(cards.defaults_cut(dict(CARD)), CARD)

    def test_v1(self):
        os.environ["AGENTLINK_CARD_DEFAULTS"] = "v1"
        got = cards.defaults_cut(dict(CARD))
        self.assertEqual(got["returns"], ["volume", "faces"])
        self.assertEqual(got["examples"], {"plain": {"a": 1}})
        self.assertEqual(got["onRequest"], ["links", "effects"])
        self.assertNotIn("links", got)

    def test_v2_is_v1_with_the_effects(self):
        # Owner, 30 Nov (after s1129c): expand the default card with its effects.
        os.environ["AGENTLINK_CARD_DEFAULTS"] = "v2"
        got = cards.defaults_cut(dict(CARD))
        self.assertEqual(got["effects"], ["e"])
        self.assertEqual(got["onRequest"], ["links"])

    def test_reply_cost_is_measured_data(self):
        # ranking item 10/48 (owner, 30 Nov): data/reply_costs.json
        rc = cards.reply_cost("sketch_add")
        self.assertGreater(rc["typicalTokens"], 0)
        self.assertIn("answers", rc["from"])
        self.assertIsNone(cards.reply_cost("no_such_tool"))

    def test_named_fields_are_never_cut(self):
        os.environ["AGENTLINK_CARD_DEFAULTS"] = "v1"
        self.assertEqual(cards.defaults_cut(dict(CARD), want=["returns"]), CARD)


if __name__ == "__main__":
    unittest.main()
