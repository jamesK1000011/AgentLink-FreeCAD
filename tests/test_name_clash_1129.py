# SPDX-License-Identifier: LGPL-2.1-or-later
"""s1129b QA fix 2: a reference that is one object's Label and another's Name is refused with both."""
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

CHILD = r'''
import json, sys
sys.path.insert(0, %r); sys.path.insert(0, %r)
import _datapd_standin
_datapd_standin.install()
from agentlink.protocol import ToolError
from agentlink.families import pd_common as pc, picks

class O:
    def __init__(self, name, label, t="Sketcher::SketchObject"):
        self.Name, self.Label, self.TypeId = name, label, t
plate = O("Sketch", "Sketch1")     # the plate's profile: Name Sketch
new = O("Sketch001", "Sketch")     # the new sketch: label Sketch
out = {}
try:
    pc.name_clash([plate, new], "Sketch", "sketch"); out["clash"] = None
except ToolError as e:
    out["clash"] = e.message
pc.name_clash([plate, new], "Sketch1", "sketch"); out["label_ok"] = True
pc.name_clash([plate, new], "Sketch001", "sketch"); out["name_ok"] = True
try:
    picks.one_of([plate, new], "Sketch", "which", "missing"); out["one_of"] = None
except ToolError as e:
    out["one_of"] = e.message
out["one_of_ok"] = picks.one_of([plate, new], "Sketch001", "which", "missing").Name
print(json.dumps(out))
''' % (ROOT, HERE)


class NameClash(unittest.TestCase):
    def test_label_of_one_name_of_another(self):
        import json

        r = subprocess.run([sys.executable, "-c", CHILD], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        out = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertIn("the label of Sketch001 and the internal name of Sketch", out["clash"])
        self.assertIn("give 'Sketch001' or 'Sketch1'", out["clash"])
        self.assertTrue(out["label_ok"] and out["name_ok"])
        self.assertIn("the label of Sketch001", out["one_of"])
        self.assertEqual(out["one_of_ok"], "Sketch001")


if __name__ == "__main__":
    unittest.main()
