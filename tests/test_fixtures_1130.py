# SPDX-License-Identifier: LGPL-2.1-or-later
"""Fixture capture on an exception (ranking item 77, 30 Nov)."""
import json
import os
import tempfile
import unittest

from agentlink import fixtures


class O:
    def __init__(self, n):
        self.Name, self.TypeId, self.Label = n, "Part::Box", n

    def getStatusString(self):
        return "Valid"


class D:
    Name = "Doc"
    Objects = [O("Box")]


class Capture(unittest.TestCase):
    def test_writes_the_call_and_keeps_the_newest(self):
        d = tempfile.mkdtemp()
        try:
            raise ValueError("bad shape")
        except ValueError as e:
            p = fixtures.capture(d, "pd_pad", {"length": 4}, e, D(), now=0)
        rec = json.load(open(p))
        self.assertEqual(rec["tool"], "pd_pad")
        self.assertEqual(rec["arguments"], {"length": 4})
        self.assertEqual(rec["error"], "ValueError: bad shape")
        self.assertIn("ValueError", rec["trace"])
        self.assertEqual(rec["objects"], [{"name": "Box", "type": "Part::Box", "label": "Box", "status": "Valid"}])
        for k in range(fixtures.KEEP + 3):
            fixtures.capture(d, "t", {}, ValueError("x"), None, now=k)
        self.assertEqual(len(os.listdir(os.path.join(d, fixtures.DIR))), fixtures.KEEP)

    def test_no_folder_no_fixture(self):
        self.assertIsNone(fixtures.capture(None, "t", {}, ValueError("x")))


if __name__ == "__main__":
    unittest.main()
