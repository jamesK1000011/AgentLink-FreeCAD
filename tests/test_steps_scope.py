# SPDX-License-Identifier: LGPL-2.1-or-later
"""session_state's steps (owner, 2 Dec 2026): the changes to the document the session is in now.

1. Calls that only read (tool_find, guide_read, session_state, get) put no line on the list.
2. The lines of another document are left out of steps and counted in stepsOtherDocuments.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))


def run_calls(calls):
    from test_hubfix2 import in_a_process
    from test_hubfix4 import SETUP

    out = tempfile.mkdtemp(prefix="agentlink-steps-")
    try:
        return in_a_process(SETUP + '''
    from agentlink import tools
    s = tools.Session(out_dir=%r)
    srv = tools.build_server(s, lean=False)
    def call(c):
        name, args = c
        r = srv.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}})["result"]
        return [r.get("isError", False), json.loads(r["content"][0]["text"])]
    print(json.dumps([call(c) for c in json.loads(%r)]))
''' % (out, json.dumps(calls)))
    finally:
        shutil.rmtree(out, True)


class StepsScope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.got = run_calls([
            ["doc_new", {"name": "First"}],
            ["part_primitive", {"kind": "box", "name": "Box"}],
            ["tool_find", {"words": "pad"}],
            ["tool_find", {"card": "pd_pad"}],
            ["guide_read", {}],
            ["session_state", {"what": ["steps", "stepsOtherDocuments"]}],
            ["doc_new", {"name": "Second"}],
            ["tool_find", {"words": "sphere"}],
            ["part_primitive", {"kind": "sphere", "name": "Ball"}],
            ["session_state", {"what": ["steps", "stepsOtherDocuments"]}],
        ])

    def test_reads_put_no_line(self):
        err, first = self.got[5]
        self.assertFalse(err, first)
        tools_ = [ln["tool"] for ln in first.get("steps") or []]
        self.assertEqual(tools_, ["doc_new", "part_primitive"], first.get("steps"))

    def test_other_document_lines_are_counted_not_given(self):
        err, second = self.got[9]
        self.assertFalse(err, second)
        steps = second.get("steps") or []
        self.assertTrue(all("doc" not in ln for ln in steps), steps)
        self.assertEqual([ln["tool"] for ln in steps][-1], "part_primitive", steps)
        self.assertNotIn("tool_find", [ln["tool"] for ln in steps])
        self.assertGreaterEqual(second.get("stepsOtherDocuments", 0), 1, second)


if __name__ == "__main__":
    unittest.main()
