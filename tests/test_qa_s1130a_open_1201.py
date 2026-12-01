# SPDX-License-Identifier: LGPL-2.1-or-later
# s1130a blind QA, the hub fixes left open (handoff 1 Dec, item 1): 5.6
# no-op and partial words for primitives and patterns, 5.7 offBody only
# outside the body's box (else noMaterial; bodyExtent.alongNormal), 5.8 a
# taken name, 5.10 Check Geometry errors in words, 5.12 a used sketch's
# change in words, 5.15 equals as a list. The words and the logic on
# stand-ins; the geometry is checked live.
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
from agentlink.families import pd_common as pc, feature as fe, picks
from agentlink import health
''' % (ROOT, HERE)


def child(body):
    r = subprocess.run([sys.executable, "-c", CHILD + body], capture_output=True, text=True, timeout=120, cwd=HERE)
    if r.returncode != 0:
        raise AssertionError(r.stderr[-3000:])
    return json.loads(r.stdout.strip().splitlines()[-1])


BOX = '''
class BB:
    def __init__(s, x0, x1, y0, y1, z0, z1):
        s.XMin, s.XMax, s.YMin, s.YMax, s.ZMin, s.ZMax = x0, x1, y0, y1, z0, z1
class Sh:
    def __init__(s, bb, vol=0.0): s.BoundBox, s.Volume, s.Solids, s.Placement = bb, vol, [1], None
    def isNull(s): return False
    def copy(s): return s
'''


class Words(unittest.TestCase):
    def test_some_copies_idle(self):
        got = child(BOX + '''
idle = [Sh(BB(58, 62, -2, 2, 0, 5)), Sh(BB(78, 82, -2, 2, 0, 5))]
print(json.dumps(fe.idle_copies_words(2, 4, idle, Sh(BB(-50, 50, -10, 10, 0, 5)), True)))
''')
        self.assertEqual(got, "2 of 4 copies changed nothing: they are at x 58..62, y -2..2, z 0..5; x 78..82, y -2..2, z 0..5, "
                              "outside the body before it (x -50..50, y -10..10, z 0..5).")

    def test_primitive_no_change_and_partial_cut(self):
        got = child(BOX + '''
class Pl:
    def multiply(s, o): return o
class F:
    TypeId = "PartDesign::SubtractiveCylinder"
    Label = "Hole"
    Placement = Pl()
    def __init__(s, own, base):
        s.AddSubShape = own; s.Placement = Pl()
        class B: Shape = base
        s.BaseFeature = B()
plate = Sh(BB(-30, 30, -30, 30, 0, 5), 14137.17)
off = F(Sh(BB(42.5, 47.5, -2.5, 2.5, 0, 5), 98.17), plate)
corner = F(Sh(BB(-7.5, 7.5, -7.5, 7.5, 0, 20), 3534.29), Sh(BB(0, 40, 0, 30, 0, 20), 24000))
full = F(Sh(BB(0, 5, 0, 5, 0, 5), 98.17), plate)
print(json.dumps([fe.own_solid_words(off, {"volumeChange": 0.0}), fe.own_solid_words(corner, {"volumeChange": -883.57}),
                  fe.own_solid_words(full, {"volumeChange": -98.17})]))
''')
        self.assertEqual(got[0], {"noChange": "Hole changed nothing: its own solid is at x 42.5..47.5, y -2.5..2.5, z 0..5, "
                                              "outside the body before it (x -30..30, y -30..30, z 0..5)."})
        self.assertEqual(got[1], {"partialCut": "Hole removed 883.57 of its own solid's 3534.29 mm³: the solid is at "
                                                "x -7.5..7.5, y -7.5..7.5, z 0..20; the body before was at x 0..40, y 0..30, z 0..20."})
        self.assertEqual(got[2], {})

    def test_profile_over_a_hole_is_no_material_not_off_body(self):
        got = child(BOX + '''
class Prism:
    def __init__(s, bb, hits): s.BoundBox, s.hits = bb, hits
    def common(s, o):
        class R: pass
        r = R(); r.Volume = s.hits.get(id(o), 0.0); return r
body_box = fc.BoundBox(-50, -10, 0, 50, 10, 5) if hasattr(fc, "BoundBox") else None
class Box:
    def __init__(s, inside): s.inside = inside
    def intersect(s, other): return s.inside
class P:
    def __init__(s, inside): s.BoundBox = Box(inside)
    def common(s, o):
        class R: Volume = 0.0
        return R()
print(json.dumps([pc.no_material(None, None, P(False), None, 0.01), pc.no_material(None, None, P(True), None, 0.01)]))
''')
        self.assertEqual(got, [{"result": "offBody"}, {"result": "noMaterial"}])

    def test_check_errors_said_at_the_top(self):
        got = child('''
out = {"feature": "Pipe", "type": "AdditivePipe", "valid": True, "volume": 10.0,
       "health": {"shapes": [{"object": "Body", "checkErrors": ["BOPAlgo SelfIntersect", "BOPAlgo SelfIntersect"]}]}}
health._check_words(out)
print(json.dumps([list(out), out["checkGeometry"]]))
''')
        self.assertEqual(got[0], ["feature", "type", "checkGeometry", "volume", "health"])
        self.assertEqual(got[1], "Check Geometry found Body: 2 errors (BOPAlgo SelfIntersect ×2). FreeCAD's isValid is true.")

    def test_used_sketch_change_in_words(self):
        got = child('''
class Sk: Label = "Sketch"
note = {"sketch": "Sketch", "usedBy": ["Pad"], "profileOf": ["Pad"]}
print(json.dumps([pc.change_words(Sk(), note, {"body": "Body", "volumeChange": -294.52, "volume": 13205.48}),
                  pc.change_words(Sk(), note, {"body": "Body", "measured": False, "reason": "recomputeHeld"})]))
''')
        self.assertEqual(got[0], "Sketch is the profile of Pad: this change removed 294.52 mm³ of Body (volume now 13205.5 mm³).")
        self.assertIsNone(got[1])

    def test_a_taken_name(self):
        got = child('''
class BB:
    XLength, YLength, ZLength = 50.0, 30.0, 10.0
    def isValid(s): return True
class S: BoundBox = BB()
class O:
    def __init__(s, name, label, doc): s.Name, s.Label, s.TypeId, s.Visibility, s.Shape, s.Document = name, label, "Part::Box", True, S(), doc
class D: Objects = []
d = D()
old, new = O("Box", "MyBlock", d), O("Box001", "MyBlock 2", d)
d.Objects = [old, new]
print(json.dumps([picks.name_taken("MyBlock", new), picks.name_taken(None, new), picks.name_taken("MyBlock 2", new)]))
''')
        self.assertEqual(got[0], {"nameTaken": "The name MyBlock is taken by MyBlock (Part::Box, shown, 50 x 30 x 10 mm); "
                                               "this call made a new object, MyBlock 2. MyBlock is not changed."})
        self.assertEqual(got[1:], [{}, {}])


class Helpers(unittest.TestCase):
    def test_the_new_helpers_are_in_each_tools_family(self):
        # live, 1 Dec: pd_primitive's family is feature_more, not feature.
        src = lambda n: open(os.path.join(ROOT, "agentlink", "families", n + ".py"), encoding="utf-8").read()
        self.assertIn('"name_taken": picks.name_taken', src("feature_more"))
        self.assertIn('"name_taken": picks.name_taken', src("model"))
        self.assertIn('"made_faces": _made_all', src("model"))


class Equals(unittest.TestCase):
    def test_a_list_against_a_number_gets_a_note(self):
        from agentlink import expectkey
        got = expectkey.check({"volume": 13500.0}, [{"path": "volume", "equals": [13500]}])
        self.assertFalse(got[0]["holds"])
        self.assertEqual(got[0]["note"], "equals is a list; the value is a number")


class Cards(unittest.TestCase):
    def test_cards_name_the_new_keys(self):
        with open(os.path.join(ROOT, "agentlink", "data", "tools.json")) as f:
            E = json.load(f)["entries"]
        self.assertIn("nameTaken", E["pd_primitive"]["card"]["returns"])
        self.assertIn("partialCut", E["pd_primitive"]["card"]["returns"])
        self.assertIn("made", E["part_primitive"]["card"]["returns"])
        self.assertIn("copiesIdle", E["pd_polar_pattern"]["card"]["returns"])
        self.assertIn("closeWith", E["doc_save"]["card"]["returns"])
        self.assertIn("alongNormal", E["sketch_new"]["card"]["returns"]["bodyExtent"]["means"])


if __name__ == "__main__":
    unittest.main()
