# SPDX-License-Identifier: LGPL-2.1-or-later
"""s1129b QA fix 3: doc_save lists the solids shown in the saved file."""
import json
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
from agentlink.families import doc as D
from agentlink.tools import Session

class BB:
    def __init__(self, x, y, z): self.XLength, self.YLength, self.ZLength = x, y, z
class Sh:
    def __init__(self, v, box): self.Volume, self.BoundBox, self.Solids = v, BB(*box), [1]
class O:
    def __init__(self, name, label, sh, vis=True, t="Part::Box", parent=None):
        self.Name, self.Label, self.Shape, self.Visibility, self.TypeId, self._p = name, label, sh, vis, t, parent
    def getParentGeoFeatureGroup(self): return self._p
class Body: TypeId = "PartDesign::Body"
class Doc: pass
d = Doc()
d.Objects = [O("Box", "Box", Sh(24000, (60, 40, 10))), O("Body", "Tray", Sh(15552, (60, 40, 30)), t="PartDesign::Body"),
             O("Pad", "Pad", Sh(1, (1, 1, 1)), t="PartDesign::Pad", parent=Body()), O("Hidden", "Hidden", Sh(5, (1, 1, 5)), vis=False)]
Session._solid = staticmethod(lambda o: bool(getattr(getattr(o, "Shape", None), "Solids", None)))
print(json.dumps(D.visible_solids(d)))
''' % (ROOT, HERE)


class VisibleSolids(unittest.TestCase):
    def test_shown_solids_only(self):
        r = subprocess.run([sys.executable, "-c", CHILD], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        got = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(got, [{"object": "Box", "label": "Box", "volume": 24000.0, "box": [60.0, 40.0, 10.0]},
                               {"object": "Body", "label": "Tray", "volume": 15552.0, "box": [60.0, 40.0, 30.0]}])


if __name__ == "__main__":
    unittest.main()
