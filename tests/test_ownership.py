# SPDX-License-Identifier: LGPL-2.1-or-later
"""The person's documents (red team 2 Dec, H1/H2): agentlink/ownership.py.

1. A document is the agent's only when doc_new made it (by its Uid), or it is a file this session saved from one.
2. A changed person's document asks the person (approve_file) before doc_close discard, doc_revert, doc_save_all
   and doc_save over its file; the agent's own documents and unchanged ones do not.
"""
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))


class Doc:
    def __init__(self, name, uid, file="", changed=False):
        self.Name, self.Label, self.Uid, self.FileName, self.changed = name, name, uid, file, changed


class Session:
    def __init__(self, doc):
        self.doc = doc


class Tool:
    def __init__(self, name):
        self.name = name


class Ownership(unittest.TestCase):
    def setUp(self):
        self.docs = {}
        fc = sys.modules.get("FreeCAD")
        self._fc = fc
        sys.modules["FreeCAD"] = types.SimpleNamespace(listDocuments=lambda: dict(self.docs))
        from agentlink import ownership, approvals

        self.o, self.approvals = ownership, approvals
        self._changed, self._ask = ownership._changed, approvals.ask
        ownership._changed = lambda d: d.changed
        self.asked = []

        def ask(kind, name, title, lines=(), fingerprint=None, **kw):
            self.asked.append((kind, name, list(lines)))
            return {"pending": True, "kind": kind, "approve": {"tool": "approve_file", "arguments": {"kind": kind}}}

        approvals.ask = ask
        self.mine = Doc("Part", "u-mine", changed=True)
        self.theirs = Doc("House", "u-theirs", "/Users/x/house.FCStd", changed=True)
        self.docs = {"Part": self.mine, "House": self.theirs}
        self.s = Session(self.mine)
        ownership.note_made(self.s, self.mine)

    def tearDown(self):
        self.o._changed, self.approvals.ask = self._changed, self._ask
        if self._fc is None:
            sys.modules.pop("FreeCAD", None)
        else:
            sys.modules["FreeCAD"] = self._fc

    def test_made_by_agent_is_by_uid_not_name(self):
        self.assertTrue(self.o.made_by_agent(self.s, self.mine))
        self.assertFalse(self.o.made_by_agent(self.s, self.theirs))
        again = Doc("Part", "u-other")  # a person's document with the same name
        self.assertFalse(self.o.made_by_agent(self.s, again))

    def test_a_file_saved_from_an_agents_document_stays_the_agents(self):
        self.s.agent_files = {os.path.abspath("/tmp/agent/part.FCStd")}
        opened = Doc("part", "u-new", "/tmp/agent/part.FCStd")
        self.assertTrue(self.o.made_by_agent(self.s, opened))

    def test_discard_of_the_persons_changed_document_asks(self):
        got = self.o.gate(Tool("doc_close"), {"documents": ["House"], "discard": True}, self.s)
        self.assertTrue(got and got.get("pending"), got)
        self.assertEqual(self.asked[0][0], "person-doc")
        self.assertIn("Nothing was changed", got["why"])

    def test_the_agents_own_document_and_a_plain_close_do_not_ask(self):
        self.assertIsNone(self.o.gate(Tool("doc_close"), {"documents": ["Part"], "discard": True}, self.s))
        self.assertIsNone(self.o.gate(Tool("doc_close"), {"documents": ["House"]}, self.s))
        self.theirs.changed = False
        self.assertIsNone(self.o.gate(Tool("doc_close"), {"documents": ["House"], "discard": True}, self.s))
        self.assertEqual(self.asked, [])

    def test_save_all_asks_for_the_persons_changed_file(self):
        self.assertTrue(self.o.gate(Tool("doc_save_all"), {}, self.s))
        self.theirs.changed = False
        self.asked.clear()
        self.assertIsNone(self.o.gate(Tool("doc_save_all"), {}, self.s))

    def test_revert_and_save_over_the_persons_file_ask(self):
        self.s.doc = self.theirs
        self.assertTrue(self.o.gate(Tool("doc_revert"), {}, self.s))
        orig = os.path.exists
        os.path.exists = lambda p: True if p == "/Users/x/house.FCStd" else orig(p)
        try:
            self.assertTrue(self.o.gate(Tool("doc_save"), {}, self.s))
            self.assertTrue(self.o.gate(Tool("doc_save"), {"path": "/Users/x/house"}, self.s))
            self.assertIsNone(self.o.gate(Tool("doc_save"), {"path": "/Users/x/house copy.FCStd"}, self.s))
        finally:
            os.path.exists = orig


if __name__ == "__main__":
    unittest.main()
