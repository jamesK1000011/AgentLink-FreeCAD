# SPDX-License-Identifier: LGPL-2.1-or-later
# Input limits live in one place (owner, 28 Nov 2026): the JSON Schema of the
# input (minimum, maximum, exclusiveMinimum, exclusiveMaximum, multipleOf;
# minItems, maxItems), and the hub checks them before the call
# (agentlink/protocol.py). These tests pin:
#   - the words of a limit refusal: "input.size: over 0 up to 50 — not 80.",
#     with the unit of the tool's card (inputNotes unit) when it has one, for
#     a number, for a list and for the items of a list; the code is
#     invalid_input; a value on a limit passes;
#   - the served card shows min / max (over, under ...) from the schema, and
#     the stored inputNotes hold no min or max that the schema holds;
#   - a sample of the limits moved from refuse steps into the schemas, with
#     the refuse step still there;
#   - agentlink/data/tools.json loads and tooldata.check gives [].
import json
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from agentlink import cards, protocol, tooldata  # noqa: E402
from agentlink.protocol import ToolError, check_input  # noqa: E402

DATA = os.path.join(ROOT, "agentlink", "data")


def doc(name="tools.json"):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return json.load(f)


def refusal(schema, args, tool=None):
    try:
        check_input(schema, args, tool)
    except ToolError as e:
        return e.code, e.message
    return None


def one(spec):
    return {"type": "object", "properties": {"size": spec}, "additionalProperties": False}


class Words(unittest.TestCase):
    def test_over_and_up_to(self):
        s = one({"type": "number", "exclusiveMinimum": 0, "maximum": 50})
        self.assertEqual(refusal(s, {"size": 80}), ("invalid_input", "input.size: over 0 up to 50 — not 80."))
        self.assertEqual(refusal(s, {"size": 0})[1], "input.size: over 0 up to 50 — not 0.")
        self.assertIsNone(refusal(s, {"size": 50}))
        self.assertIsNone(refusal(s, {"size": 0.001}))

    def test_or_more_and_under(self):
        self.assertEqual(refusal(one({"type": "number", "minimum": 0}), {"size": -1})[1], "input.size: 0 or more — not -1.")
        self.assertIsNone(refusal(one({"type": "number", "minimum": 0}), {"size": 0}))
        s = one({"type": "number", "exclusiveMaximum": 50})
        self.assertEqual(refusal(s, {"size": 50})[1], "input.size: under 50 — not 50.")
        self.assertIsNone(refusal(s, {"size": 49.9}))

    def test_both_ends_inclusive_read_to(self):
        s = one({"type": "integer", "minimum": 3, "maximum": 2000000})
        self.assertEqual(refusal(s, {"size": 2000001})[1], "input.size: 3 to 2000000 — not 2000001.")
        self.assertIsNone(refusal(s, {"size": 3}))

    def test_a_multiple_of(self):
        s = one({"type": "number", "minimum": 0, "multipleOf": 0.5})
        self.assertEqual(refusal(s, {"size": 0.3})[1], "input.size: 0 or more, a multiple of 0.5 — not 0.3.")
        self.assertIsNone(refusal(s, {"size": 2.5}))
        self.assertIsNone(refusal(s, {"size": 1.5}))

    def test_a_list_is_counted_in_items(self):
        s = one({"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 6})
        self.assertEqual(refusal(s, {"size": []})[1], "input.size: 1 to 6 items — not 0 items.")
        self.assertEqual(refusal(s, {"size": list("abcdefg")})[1], "input.size: 1 to 6 items — not 7 items.")
        self.assertIsNone(refusal(s, {"size": ["a"]}))
        self.assertIsNone(refusal(s, {"size": list("abcdef")}))
        self.assertEqual(refusal(one({"type": "array", "minItems": 2}), {"size": [1]})[1], "input.size: 2 or more items — not 1 items.")

    def test_the_items_of_a_list_have_their_own_limits(self):
        s = one({"type": "array", "items": {"type": "number", "exclusiveMinimum": 0}})
        self.assertEqual(refusal(s, {"size": [1, -2]}), ("invalid_input", "input.size[1]: over 0 — not -2."))
        self.assertIsNone(refusal(s, {"size": [1, 2]}))

    def test_a_number_given_as_text_is_checked_after_it_is_read(self):
        s = one({"type": "number", "maximum": 50})
        self.assertEqual(refusal(s, {"size": "80"})[1], "input.size: up to 50 — not 80.")

    def test_the_type_is_checked_first_and_a_flag_is_no_number(self):
        s = one({"type": "number", "minimum": 0})
        self.assertIn("a number", refusal(s, {"size": "abc"})[1])
        self.assertIn("a number", refusal(s, {"size": True})[1])

    def test_an_input_with_no_type_still_counts_a_list(self):
        s = one({"maxItems": 6})
        self.assertEqual(refusal(s, {"size": list(range(7))})[1], "input.size: up to 6 items — not 7 items.")
        self.assertIsNone(refusal(s, {"size": "all"}))

    def test_the_unit_of_the_card_goes_after_the_numbers(self):
        d = doc()["entries"]
        # pd_fillet radius: mm (inputNotes unit); pd_revolution angle: deg
        self.assertEqual(d["pd_fillet"]["card"]["inputNotes"]["radius"]["unit"], "mm")
        self.assertEqual(refusal(d["pd_fillet"]["inputSchema"], {"edges": ["Pad.Edge1"], "radius": -1}, "pd_fillet")[1],
                         "input.radius: over 0 mm — not -1 mm.")
        self.assertEqual(refusal(d["pd_revolution"]["inputSchema"], {"sketch": "S", "angle": 400}, "pd_revolution")[1],
                         "input.angle: over 0 up to 360 deg — not 400 deg.")
        # a tool whose card gives no unit has none
        self.assertEqual(refusal(d["meshobj_refine"]["inputSchema"], {"rounds": 4}, "meshobj_refine")[1], "input.rounds: 1 to 3 — not 4.")

    def test_the_hub_batch_budget_is_checked_by_its_schema(self):
        s = {"type": "object", "properties": {"budget": {"type": "number", "minimum": 1, "maximum": 100.0}}}
        self.assertEqual(refusal(s, {"budget": 101})[1], "input.budget: 1 to 100 — not 101.")
        with open(os.path.join(ROOT, "agentlink", "tools.py"), encoding="utf-8") as f:
            src = f.read()
        self.assertIn("BATCH_BUDGET, BATCH_BUDGET_MAX = 55.0, 100.0", src)
        # a literal in the schema (the tool list is read as data); the code's own check uses BATCH_BUDGET_MAX
        self.assertIn('"budget": {"type": "number", "minimum": 1, "maximum": 100}', src)


class Served(unittest.TestCase):
    def tool(self, name, entry):
        return types.SimpleNamespace(name=name, group=entry.get("group", "g"), changes=bool(entry.get("changes")),
                                     fields=entry["card"], schema=entry["inputSchema"], entry=entry)

    def test_the_served_card_shows_the_schema_limits_in_the_notes(self):
        d = doc()["entries"]
        card = cards.serve(self.tool("points_sample", d["points_sample"]))
        self.assertEqual(card["inputNotes"]["count"]["min"], 3)
        self.assertEqual(card["inputNotes"]["count"]["max"], 2000000)
        self.assertEqual(card["inputNotes"]["noise"]["min"], 0)
        self.assertEqual(card["inputNotes"]["noise"]["unit"], "mm")
        card = cards.serve(self.tool("pd_polar_pattern", d["pd_polar_pattern"]))
        self.assertEqual(card["inputNotes"]["angle"]["over"], 0)
        self.assertEqual(card["inputNotes"]["angle"]["max"], 360)
        self.assertEqual(card["inputNotes"]["count"]["min"], 1)
        card = cards.serve(self.tool("pd_datum", d["pd_datum"]))
        self.assertEqual((card["inputNotes"]["refs"]["minItems"], card["inputNotes"]["refs"]["maxItems"]), (1, 4))

    def test_serving_does_not_change_the_stored_notes(self):
        d = doc()["entries"]
        t = self.tool("points_sample", d["points_sample"])
        cards.serve(t)
        self.assertNotIn("min", t.fields["inputNotes"]["count"])
        self.assertNotIn("max", t.fields["inputNotes"]["count"])

    def test_a_note_without_a_schema_limit_is_served_as_stored(self):
        d = doc()["entries"]
        card = cards.serve(self.tool("part_cross_sections", d["part_cross_sections"]))
        self.assertEqual(card["inputNotes"]["count"]["min"], 1)  # depends on at: stays in the note
        self.assertEqual(card["inputNotes"]["count"]["max"], 500)

    def test_a_hub_tool_card_shows_its_schema_limit(self):
        h = doc("hubcards.json")["entries"]
        self.assertNotIn("min", h["tool_find"]["inputNotes"]["limit"])
        self.assertNotIn("max", h["batch"]["inputNotes"]["budget"])
        schema = {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 20}, "budget": {}}}
        notes = cards.with_limits(h["tool_find"]["inputNotes"], schema)
        self.assertEqual((notes["limit"]["min"], notes["limit"]["max"]), (1, 20))


class Data(unittest.TestCase):
    def test_the_data_loads_and_checks(self):
        d = doc()
        self.assertEqual(tooldata.check(d), [])

    def test_no_note_holds_a_limit_that_the_schema_holds(self):
        both = []
        for name, e in doc()["entries"].items():
            props = e["inputSchema"]["properties"]
            for k, n in (e.get("card", {}).get("inputNotes") or {}).items():
                for note_key, schema_keys in cards.SCHEMA_LIMITS.items():
                    if note_key in n and any(x in props.get(k, {}) for x in schema_keys):
                        both.append((name, k, note_key))
        self.assertEqual(both, [])

    def test_the_check_names_a_note_that_repeats_a_schema_limit(self):
        c = {"does": "Does a thing.", "inputNotes": {"n": {"means": "how many", "max": 5}}}
        out = cards.check("t", c, {"properties": {"n": {"type": "integer", "maximum": 5}}})
        self.assertTrue(any("also in the schema" in x for x in out), out)
        self.assertEqual(cards.check("t", c, {"properties": {"n": {"type": "integer"}}}), [])

    def test_a_limit_that_depends_on_another_input_stays_in_its_note(self):
        d = doc()["entries"]
        for tool, key in (("part_cross_sections", "count"), ("part_wire", "start"), ("sketch_add", "sides")):
            n = d[tool]["card"]["inputNotes"][key]
            self.assertTrue("min" in n or "max" in n, (tool, key))
            self.assertFalse(any(x in d[tool]["inputSchema"]["properties"][key] for x in protocol.LIMIT_KEYS), (tool, key))

    def test_a_sample_of_limits_moved_from_refuse_steps(self):
        d = doc()["entries"]
        sample = [
            ("meshobj_refine", "rounds", {"minimum": 1, "maximum": 3}, "rounds: 1 … 3"),
            ("meshobj_smoothing", "iterations", {"minimum": 1, "maximum": 200}, "iterations: a whole number, 1 … 200"),
            ("points_sample", "count", {"minimum": 3, "maximum": 2000000}, "count: 3 … 2000000 points."),
            ("points_sample", "noise", {"minimum": 0}, "noise: mm of scatter"),
            ("pd_linear_pattern", "count", {"minimum": 1}, "count: a whole number, 1 or more"),
            ("pd_polar_pattern", "angle", {"exclusiveMinimum": 0, "maximum": 360}, "angle: degrees, over 0 up to 360"),
            ("pd_revolution", "angle", {"exclusiveMinimum": 0, "maximum": 360}, "angle: degrees, over 0 up to 360."),
            ("pd_pad", "taper", {"exclusiveMinimum": -90, "exclusiveMaximum": 90}, "taper: degrees, under 90"),
            ("asm_create_view", "factor", {"exclusiveMinimum": 1, "maximum": 10}, "factor: how far out, over 1"),
            ("asm_sweep", "steps", {"minimum": 1, "maximum": 72}, "steps: 1 to 72"),
            ("bim_fence", "height", {"exclusiveMinimum": 0}, "height: above 0 mm."),
            ("fea_modes", "count", {"minimum": 1, "maximum": 30}, "count: modes to find, 1 to 30."),
            ("sheet_rows", "count", {"minimum": 1, "maximum": 1000}, "count: 1 … 1000."),
            ("view_snapshot", "width", {"minimum": 16, "maximum": 4096}, "width and height: 16 to 4096 px."),
            ("meshobj_merge", "meshes", {"minItems": 2}, "meshes: two or more"),
        ]
        for tool, key, limits, text in sample:
            spec = d[tool]["inputSchema"]["properties"][key]
            for lk, lv in limits.items():
                self.assertEqual(spec.get(lk), lv, (tool, key, lk))
            # the refuse step stays, with its words
            steps = json.dumps(d[tool].get("steps"), ensure_ascii=False)
            self.assertIn(text, steps, (tool, key))

    def test_a_moved_limit_refuses_before_the_call(self):
        d = doc()["entries"]
        r = refusal(d["points_sample"]["inputSchema"], {"object": "O", "count": 2}, "points_sample")
        self.assertEqual(r, ("invalid_input", "input.count: 3 to 2000000 — not 2."))
        r = refusal(d["pd_pad"]["inputSchema"], {"sketch": "S", "length": 5, "taper": 95}, "pd_pad")
        self.assertEqual(r, ("invalid_input", "input.taper: over -90 under 90 deg — not 95 deg."))
        self.assertIsNone(refusal(d["pd_pad"]["inputSchema"], {"sketch": "S", "length": 5, "taper": 30}, "pd_pad"))


if __name__ == "__main__":
    unittest.main()
