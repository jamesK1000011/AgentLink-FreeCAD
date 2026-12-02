# SPDX-License-Identifier: LGPL-2.1-or-later
# s1201a blind QA (1 Dec), the fixes the QA ranked: 2 noChange in the sketch's
# plane, 3 partialCut on pattern copies and part_boolean, 4 the empty-Body
# refusal names the solids outside a Body, 5 a list written as text, 6 run
# takes one step, 7 pd_body_new nameTaken, 8 doc_close's "Label (Name)" form,
# 10 pd_draft side faces, 11 ".Shape" in a face ref, 15 a Part result's name,
# 16 card noise. Words and logic on stand-ins; geometry live.
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

CHILD = '''
import json, sys
sys.path.insert(0, %r); sys.path.insert(0, %r)
import _datapd_standin
fc = _datapd_standin.install()
fc.patch()
from agentlink.families import pd_common as pc, model
''' % (ROOT, HERE)


def child(body):
    r = subprocess.run([sys.executable, "-c", CHILD + body], capture_output=True, text=True, timeout=120, cwd=HERE)
    if r.returncode != 0:
        raise AssertionError(r.stderr[-3000:])
    return json.loads(r.stdout.strip().splitlines()[-1])


class Words(unittest.TestCase):
    def test_outline_beside_the_body(self):
        got = child('''
print(json.dumps(pc.outside_rec((42.5, 47.5, -2.5, 2.5, 0, 5), (-30, 30, -30, 30, 0, 5), (0, 0, 1))))
''')
        self.assertEqual(got, {"x": {"outline": [42.5, 47.5], "body": [-30.0, 30.0]}})
        src = open(os.path.join(ROOT, "agentlink", "families", "pd_common.py"), encoding="utf-8").read()
        self.assertIn("changed nothing: {side}. They do not meet.", src)

    def test_part_boolean_partial_cut(self):
        got = child('''
class BB:
    def __init__(s, a): s.XMin, s.XMax, s.YMin, s.YMax, s.ZMin, s.ZMax = a
class S:
    def __init__(s, v, a): s.Volume, s.BoundBox = v, BB(a)
class O:
    def __init__(s, l): s.Label = l
base, tool = S(24000.0, (0, 40, 0, 30, 0, 20)), S(3534.29, (-7.5, 7.5, -7.5, 7.5, 0, 20))
res = S(23116.43, (0, 40, 0, 30, 0, 20))
print(json.dumps([model.cut_words("cut", O("Block"), [O("Cylinder")], base, [tool], res),
                  model.cut_words("cut", O("Block"), [O("Cylinder")], base, [tool], S(20465.71, (0, 40, 0, 30, 0, 20))),
                  model.cut_words("fuse", O("Block"), [O("Cylinder")], base, [tool], res)]))
''')
        self.assertEqual(got[0], {"partialCut": "cut removed 883.57 of the tools' own 3534.29 mm³: Cylinder at x -7.5..7.5, y -7.5..7.5, z 0..20; "
                                                "Block at x 0..40, y 0..30, z 0..20."})
        self.assertEqual(got[1:], [{}, {}])

    def test_no_solid_outside_a_body_says_nothing(self):
        got = child('''
class D: Objects = []
class B:
    Document = D()
print(json.dumps(pc.outside_body_words(B())))
''')
        self.assertEqual(got, "")


class Inputs(unittest.TestCase):
    def test_list_written_as_text_takes_array(self):
        from agentlink import protocol
        self.assertTrue(protocol._takes_array({"anyOf": [{"type": "array"}, {"type": "string"}]}))
        self.assertTrue(protocol._takes_array({"type": "array"}))
        self.assertFalse(protocol._takes_array({"type": "string"}))

    def test_run_takes_one_step(self):
        from agentlink import staticbase
        self.assertEqual(staticbase.LISTED_SCHEMAS["run"]["properties"]["calls"]["maxItems"], 1)


class Data(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ROOT, "agentlink", "data", "tools.json"), encoding="utf-8") as f:
            self.E = json.load(f)["entries"]

    def test_answers_and_cards(self):
        E = self.E
        self.assertIn("nameTaken", E["pd_body_new"]["answer"]["fields"])
        self.assertIn("partialCut", E["part_boolean"]["card"]["returns"])
        self.assertIn("copiesPartial", E["pd_linear_pattern"]["card"]["returns"])
        self.assertIn("sideFaces", E["pd_draft"]["card"]["returns"])
        self.assertIn("their internal names", json.dumps(E["doc_close"]["steps"]))

    def test_card_noise(self):
        E = self.E
        means = [v.get("means") for v in E["pd_primitive"]["card"]["inputNotes"].values() if isinstance(v, dict)]
        self.assertEqual(sum(1 for m in means if m and "The front face" in m), 1)
        self.assertNotIn("This tool sets one direction", E["pd_linear_pattern"]["card"]["effects"])
        eff = E["part_boolean"]["card"]["effects"]
        self.assertEqual(len(eff), len(set(eff)))

    def test_helpers_in_each_family(self):
        src = lambda n: open(os.path.join(ROOT, "agentlink", "families", n + ".py"), encoding="utf-8").read()  # noqa: E731
        self.assertIn('"draft_faces": pc.draft_faces', src("feature"))
        self.assertIn('"cut_words": cut_words', src("model"))
        self.assertIn('"name_taken": picks.name_taken', src("sketch"))


if __name__ == "__main__":
    unittest.main()
