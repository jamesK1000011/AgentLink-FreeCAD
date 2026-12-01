# SPDX-License-Identifier: LGPL-2.1-or-later
# param_sweep (owner, 1 Dec): one property over a range, a table of facts per
# value, each value on a hidden copy. The range form and the refusals here;
# the copies and the reads are checked live (FreeCAD opens the copies).
import os
import subprocess
import sys
import json
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

CHILD = '''
import json, sys
sys.path.insert(0, %r); sys.path.insert(0, %r)
import _datapd_standin
fc = _datapd_standin.install()
fc.patch()
from agentlink.families import sweep
from agentlink.protocol import ToolError
out = {}
out["range"] = sweep.values_of("1..3 by 0.5")
out["list"] = sweep.values_of([2, 4.5])
for k, v in (("zero", "1..3 by 0"), ("word", "big"), ("bools", [True]), ("many", list(range(300)))):
    try:
        sweep.values_of(v); out[k] = "kept"
    except ToolError as e:
        out[k] = e.message
class O:
    def __init__(s, label, state, words=""): s.Label, s.State, s.w = label, state, words
    def getStatusString(s): return s.w
class D: Objects = [O("Pad", ["Invalid"], "Pad: length too small"), O("Sketch", [])]
out["broken"] = sweep.broken(D())
print(json.dumps(out))
''' % (ROOT, HERE)


class Sweep(unittest.TestCase):
    def test_values_and_refusals(self):
        r = subprocess.run([sys.executable, "-c", CHILD], capture_output=True, text=True, timeout=120, cwd=HERE)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        got = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(got["range"], [1, 1.5, 2, 2.5, 3])
        self.assertEqual(got["list"], [2, 4.5])
        self.assertIn("the step after by is 0", got["zero"])
        self.assertIn("a range", got["word"])
        self.assertIn("a range", got["bools"])
        self.assertIn("At most 200", got["many"])
        self.assertEqual(got["broken"], {"Pad": "Pad: length too small"})

    def test_it_runs_in_place_and_is_heavy(self):
        sys.path.insert(0, ROOT)
        from agentlink import jobs, keep
        self.assertIn("param_sweep", jobs.IN_PLACE)
        self.assertIn("param_sweep", keep.HEAVY)


if __name__ == "__main__":
    unittest.main()
