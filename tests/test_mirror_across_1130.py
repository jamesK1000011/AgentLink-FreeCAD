# SPDX-License-Identifier: LGPL-2.1-or-later
"""mirror_across: the mirror-by-plane-words helper (owner, 30 Nov: a separate helper tool)."""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

CHILD = r'''
import json, sys, types
sys.path.insert(0, %r); sys.path.insert(0, %r)
import _datapd_standin
_datapd_standin.install()
from agentlink.families import feature as fe, pd_common as pc
from agentlink.protocol import ToolError
BB = types.SimpleNamespace(XMin=0.0, XMax=60.0, YMin=-15.0, YMax=15.0, ZMin=0.0, ZMax=5.0)
pc.pd_body = lambda d, ref: types.SimpleNamespace(Label="Plate", Shape=types.SimpleNamespace(BoundBox=BB))
sent = []
def call(p):
    sent.append(p["arguments"]["calls"])
    ok = [{"tool": "pd_datum_plane", "ok": True, "result": {"plane": "MirrorX30"}}, {"tool": "pd_mirrored", "ok": True, "result": {"feature": "Mirrored", "volumeChange": 1125.0}}]
    return {"content": [{"type": "text", "text": json.dumps({"results": ok, "done": [0, 1]})}]}
s = types.SimpleNamespace(doc=None, server=types.SimpleNamespace(call=call))
t = [x for x in fe.tools(s) if x.name == "mirror_across"][0]
out = {"centre": t.fn({"normal": "x", "at": "centre", "features": ["Pad001"]}), "calls": sent[-1]}
try:
    t.fn({"normal": "x"})
except ToolError as e:
    out["noAt"] = e.message
print(json.dumps(out))
''' % (ROOT, HERE)


class MirrorAcross(unittest.TestCase):
    def test_centre(self):
        r = subprocess.run([sys.executable, "-c", CHILD], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        got = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(got["centre"]["plane"], {"datum": "MirrorX30", "squareTo": "x", "at": 30.0, "from": "YZ"})
        self.assertIn("(0 + 60) / 2 = 30", got["centre"]["readAs"]["at"])
        self.assertEqual(got["calls"][0]["offset"], 30.0)
        self.assertEqual(got["calls"][1]["plane"], got["calls"][0]["name"])
        self.assertIn("at:", got["noAt"])


if __name__ == "__main__":
    unittest.main()
