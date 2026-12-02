# SPDX-License-Identifier: LGPL-2.1-or-later
# 24 Nov QA (local models, a part with fillets on its vertical outside
# corners): edges by direction, answers that show each edge given, pocket
# and hole cards that lead with the side a cut goes in, and FreeCAD errors
# without hints that do not fit them. Run on the stand-in FreeCAD
# (tests/_datapd_standin.py) in a child process.
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from agentlink.protocol import KIND_WORDS, NAMES_NOTHING, set_kind  # noqa: E402

CHILD = '''
import json, sys, tempfile
sys.path.insert(0, %r); sys.path.insert(0, %r)
import _datapd_standin
fc = _datapd_standin.install()
fc.patch()
from agentlink.protocol import ToolError
from agentlink.families import pd_common as pc, refs
def refused(fn, *a):
    try:
        fn(*a)
        return None
    except ToolError as e:
        return [e.code, e.message]
''' % (ROOT, HERE)


def _cw(entry):
    """Every word of a tools.json entry: its card and its inputs' meanings (agentlink.tooldata.card_words)."""
    from agentlink.tooldata import card_words
    return card_words(entry)


def child(body):
    r = subprocess.run([sys.executable, "-c", CHILD + body], capture_output=True, text=True, timeout=120, cwd=HERE)
    if r.returncode != 0:
        raise AssertionError(r.stderr[-3000:])
    return json.loads(r.stdout.strip().splitlines()[-1])


def entries():
    with open(os.path.join(ROOT, "agentlink", "data", "tools.json"), encoding="utf-8") as f:
        return json.load(f)["entries"]


class Cards(unittest.TestCase):
    def setUp(self):
        self.e = entries()

    def test_fillet_and_chamfer_show_the_vertical_edges(self):
        for n in ("pd_fillet", "pd_chamfer"):
            on = self.e[n]["card"]["returns"]["on"]["means"]  # each edge with its direction, length, mid-point and side
            for field in ("edge", "kind", "along (a line) or about", "length (mm)", "mid [x, y, z]", "side (outside | inside)"):
                self.assertIn(field, on, n)
        self.assertIn('{ type: "line", axis: "z" } every straight edge along z (the vertical edges)', self.e["pd_chamfer"]["card"]["inputNotes"]["edges"]["forms"])
        # pd_fillet leads with the outside-only form (26 Nov QA: the plain form also took a lid's inside corners)
        forms = self.e["pd_fillet"]["card"]["inputNotes"]["edges"]["forms"]
        self.assertIn('{ type: "line", axis: "z", outside: true }: the outside vertical corners', forms)
        self.assertLess(forms.index('{ type: "line", axis: "z", outside: true }: the outside vertical corners'),
                        forms.index('{ type: "line", axis: "z" }: every vertical edge, inside corners too'))
        self.assertIn("add length or inside to a selector to keep fewer edges", forms)

    def test_pocket_leads_with_where_the_cut_goes(self):
        c = self.e["pd_pocket"]["card"]
        d = _cw(self.e["pd_pocket"])
        fact = "The pocket starts on its sketch's plane and goes against the sketch's normal (a sketch on XY: toward -Z)"  # QA s1201b fix 3
        self.assertEqual(c["does"], "Pocket a closed sketch out of the body.")
        self.assertEqual(c["effects"][0], fact)  # the first effect, before any input's note
        self.assertEqual(d.count(fact), 1)  # said once; a card lists the kinds in order, so "first" is the first effect
        self.assertNotIn("It cuts against the normal of the sketch.", d)  # said once, first

    def test_hole_leads_with_where_it_drills(self):
        c = self.e["pd_hole"]["card"]
        d = _cw(self.e["pd_hole"])
        fact = "Drill holes into the body from the plane of the sketch, against the sketch's normal."
        self.assertEqual(c["does"], fact)
        self.assertTrue(d.startswith(fact), d)
        for later in ("thread:", "counterbore", "depth:", "diameter:"):
            self.assertLess(d.index(fact), d.index(later), later)
        self.assertEqual(c["inputNotes"]["reversed"]["means"], "true drills the other way: along the sketch's normal")

    def test_the_answer_puts_the_edge_lines(self):
        for n in ("pd_fillet", "pd_chamfer"):
            steps = json.dumps(self.e[n]["steps"])
            self.assertIn("edge_words(rs, subs)", steps, n)
            self.assertEqual(self.e[n]["answer"]["then"][0], {"put": {"on": "=seen"}}, n)


class EdgeQueries(unittest.TestCase):
    def test_axis_z_is_already_a_filter(self):
        from agentlink.families import refs

        self.assertTrue(refs.is_filter({"type": "line", "axis": "z"}, ("near", "face", "all", "kind", "tol")))

    def test_a_direction_word_is_refused_with_the_axis_form(self):
        got = child('''
out = {}
for q in ({"kind": "vertical"}, {"type": "line", "kind": "horizontal"}, {"type": "Vertical"}, [{"kind": "line"}, {"kind": "vertical"}]):
    out[json.dumps(q)] = refused(refs.pick, None, q, "edge", "edges")
out["face"] = refused(refs.pick, None, {"kind": "vertical"}, "face", "faces")
out["position"] = refused(pc._edges_legacy, None, {"face": {"side": "-z"}, "kind": "line", "position": "outer"})
print(json.dumps(out))
''')
        for q, r in got.items():
            self.assertIsNotNone(r, q)
            self.assertEqual(r[0], "invalid_input", q)
        for q in ('{"kind": "vertical"}', '{"type": "line", "kind": "horizontal"}', '{"type": "Vertical"}'):
            self.assertIn('For a direction, use axis: { type: "line", axis: "z" } is every straight edge along z', got[q][1], q)
            self.assertIn("Nothing was changed.", got[q][1])
        self.assertIn("edges: kind 'vertical' is not a kind of an edge.", got['{"kind": "vertical"}'][1])
        self.assertIn('normal: { type: "plane", normal: "+z" }', got["face"][1])
        # Unknown keys are still refused by name (417c6c4).
        self.assertTrue(got["position"][1].startswith("edges: position is not a key of an edge query."), got["position"])

    def test_edge_words(self):
        got = child('''
E = lambda p, q, c="Line": fc.Shape("edge", [fc.Vec(*p), fc.Vec(*q)], curve=c)
sh = fc.Shape("solid", [])
sh.Edges = [E((0, 0, 0), (0, 0, 10)), E((40, -30, 0), (40, 30, 0)), E((0, 0, 0), (3, 4, 0))] + [E((i, 0, 0), (i, 0, 10)) for i in range(15)]
for e in sh.Edges:
    e.Edges = [e]
print(json.dumps({"few": pc.edge_words(sh, ["Edge1", "Edge2", "Edge3"]), "many": pc.edge_words(sh, ["Edge%d" % i for i in range(1, 19)])}))
''')
        self.assertEqual(got["few"], [{"edge": "Edge1", "kind": "line", "along": "z", "length": 10.0, "mid": [0.0, 0.0, 5.0]},
                                      {"edge": "Edge2", "kind": "line", "along": "y", "length": 60.0, "mid": [40.0, 0.0, 0.0]},
                                      {"edge": "Edge3", "kind": "line", "along": [0.6, 0.8, 0.0], "length": 5.0, "mid": [1.5, 2.0, 0.0]}])
        self.assertEqual(len(got["many"]), 12)  # the cap; the result's edgesNotShown counts the rest
        self.assertEqual(got["many"][-1]["edge"], "Edge12")

    def test_fillet_answer_lists_the_edges(self):
        got = child('''
import importlib
from _datapd_cases import cases
feat = importlib.import_module("agentlink.families.feature")
out = {}
for tool, case, prepare, args in cases(fc, tempfile.mkdtemp()):
    if tool in ("pd_fillet", "pd_chamfer") and case == "by where it is":
        s = fc.Session(tempfile.mkdtemp()); prepare(s)
        t = [x for x in feat.tools(s) if x.name == tool][0]
        out[tool] = t.fn(args)["on"]
        out[tool + "List"] = t.fn({**args, "edges": ["Edge2", "Body.Edge3"]})["on"]
print(json.dumps(out))
''')
        # 27 Nov: edges is one selector (here the nearest edge) or a list of references (two edges)
        for n in ("pd_fillet", "pd_chamfer"):
            self.assertEqual(got[n], [{"edge": "Edge2", "kind": "line", "along": "x", "length": 1.0, "mid": [1.5, 0.0, 0.0]}], n)
            self.assertEqual(got[n + "List"], [{"edge": "Edge2", "kind": "line", "along": "x", "length": 1.0, "mid": [1.5, 0.0, 0.0]},
                                               {"edge": "Edge3", "kind": "line", "along": "x", "length": 1.0, "mid": [2.5, 0.0, 0.0]}], n)


SETTLE = '''
class Doc:
    def recompute(self):
        pass
class S:
    doc = Doc()
class F:
    Label = "Pocket"
    TypeId = "PartDesign::Pocket"
class B:
    Label = "Body"
HINT = "Check the sketch with sketch_state (closed wires, no open vertices); reversed: true goes the other way into the body."
out = {}
for err in ("SketchBased: Up to face: Must not intersect sketch!", "BRep_API: command not done", "Wire is not closed.",
            "Creating a face from sketch failed", "SketchBased: Up to face: Must not be parallel to extrusion direction!"):
    pc.newly_broken = lambda doc, err=err: [{"object": "Pocket", "type": "Pocket", "error": err}]
    pc.profile_words = lambda f: ""
    out[err] = refused(pc.settle, S(), B(), F(), "pd_pocket", 100.0, "cut", HINT)
out["fit"] = [pc.fit_hint(HINT), pc.fit_hint(HINT, "Wire is not closed."), pc.fit_hint("Check the sketch with sketch_state (closed wires)."), pc.fit_hint("Other words.")]
print(json.dumps(out))
'''


class KindSentence(unittest.TestCase):
    def test_no_fixable_sentence_where_nothing_is_named(self):
        e = set_kind({"code": "failed", "message": "Fillet (Fillet) failed: BRep_API: command not done — nothing was kept. " + NAMES_NOTHING})
        self.assertEqual(e["kind"], "fixable")
        self.assertTrue(e["message"].endswith(NAMES_NOTHING))
        # Once only, again and again.
        self.assertEqual(set_kind(dict(e))["message"], e["message"])

    def test_the_fixable_sentence_stays_where_a_change_is_named(self):
        e = set_kind({"code": "invalid_input", "message": "radius: mm, over 0."})
        self.assertEqual(e["message"], "radius: mm, over 0.")  # 27 Nov: the kind has no sentence of its own


if __name__ == "__main__":
    unittest.main()
