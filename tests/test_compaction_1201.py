# SPDX-License-Identifier: LGPL-2.1-or-later
# Compaction (approved 1 Dec): a freshness stamp on each answer (the hub's
# step count and the undo count), one short state answer (session_state
# { what: "state" }), and state-now.json for the runner's OpenCode plugin.
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

CHILD = '''
import json, os, sys, types
sys.path.insert(0, %r); sys.path.insert(0, %r)
import _datacore_standin
_datacore_standin.install()
from agentlink.tools import Session
from agentlink import protocol, keep
keep.path = lambda *p: os.path.join(os.environ["AGENTLINK_HOME"], *p)  # the stand-in's keep has no home
class Doc:
    Name, Label, UndoCount = "Part", "My part", 7
class B:
    Label = "Body"
s = types.SimpleNamespace(doc=Doc(), steps=[1, 2, 3])
s.stamp = lambda: Session.stamp(s)
s.bodies = lambda: [B()]
s.stats_of = lambda o: {"volume": 10.0, "box": [1, 2, 3], "solids": 1, "area": 99}
s._steps_state = lambda: {"steps": [{"call": 1, "tool": "pd_pad"}, {"call": 2, "tool": "pd_pocket", "refused": "failed"}]}
s.state_now = lambda: Session.state_now(s)
out = {"stamp": s.stamp(), "state": s.state_now()}
protocol.write_state_now(s)
with open(os.path.join(os.environ["AGENTLINK_HOME"], "state-now.json")) as f:
    out["file"] = json.load(f)
print(json.dumps(out))
''' % (ROOT, HERE)


class Compaction(unittest.TestCase):
    def test_stamp_state_and_file(self):
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, AGENTLINK_HOME=home)
            r = subprocess.run([sys.executable, "-c", CHILD], capture_output=True, text=True, timeout=120, cwd=HERE, env=env)
            self.assertEqual(r.returncode, 0, r.stderr[-3000:])
            got = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(got["stamp"], {"doc": "Part", "step": 3, "undo": 7})
        self.assertEqual(got["state"], {"document": "Part", "label": "My part",
                                        "bodies": [{"name": "Body", "volume": 10.0, "box": [1, 2, 3], "solids": 1}],
                                        "lastGood": {"call": 1, "tool": "pd_pad"}, "stamp": {"doc": "Part", "step": 3, "undo": 7}})
        self.assertEqual({k: v for k, v in got["file"].items() if k != "at"}, got["state"])

    def test_state_and_stamp_are_part_names(self):
        sys.path.insert(0, ROOT)
        src = open(os.path.join(ROOT, "agentlink", "tools.py"), encoding="utf-8").read()
        self.assertIn('"stamp", "state")', src)


if __name__ == "__main__":
    unittest.main()
