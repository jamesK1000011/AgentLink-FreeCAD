# SPDX-License-Identifier: LGPL-2.1-or-later
"""One list of refusal codes (ranking item 15, 30 Nov): every code the hub answers with is in data/reason_codes.json."""
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class ReasonCodes(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ROOT, "agentlink", "data", "reason_codes.json"), encoding="utf-8") as f:
            self.codes = json.load(f)["entries"]

    def test_the_file_checks(self):
        from agentlink import datafiles

        self.assertEqual(datafiles.check(os.path.join(ROOT, "agentlink", "data", "reason_codes.json")), [])

    def test_every_code_in_the_code_and_the_data_is_listed(self):
        used = set()
        for base, _dirs, files in os.walk(os.path.join(ROOT, "agentlink")):
            for name in files:
                if not name.endswith(".py"):
                    continue
                with open(os.path.join(base, name), encoding="utf-8") as f:
                    used |= set(re.findall(r'ToolError\("([a-z_A-Z]+)"', f.read()))
        with open(os.path.join(ROOT, "agentlink", "data", "tools.json"), encoding="utf-8") as f:
            used |= set(re.findall(r'"code": "([a-z_A-Z]+)"', f.read()))
        self.assertEqual(sorted(used - set(self.codes)), [])

    def test_kinds_are_the_protocols(self):
        from agentlink import protocol

        self.assertEqual(protocol.STOP_CODES, frozenset(c for c, e in self.codes.items() if e["kind"] == "stop"))
        self.assertEqual(protocol.refusal_kind("busy"), "retry")


if __name__ == "__main__":
    unittest.main()
