# SPDX-License-Identifier: LGPL-2.1-or-later
# Card lint (owner, 1 Dec): the report is current, so the lint runs with the
# other gates before each push. It reports only; it never changes a card.
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class CardLint(unittest.TestCase):
    def test_the_report_is_current(self):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "card_lint.py"), "--check"], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr + " — run python3 scripts/card_lint.py")

    def test_rules_on_made_up_cards(self):
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        import card_lint as cl
        quiet = {"changes": True, "card": {"does": "Save the part to a file", "effects": ["One undo step"],
                                           "inputNotes": {"path": {"means": "a relative path is in the output folder"}},
                                           "returns": {"path": {"means": "the file written"}}},
                 "inputSchema": {"properties": {"path": {"type": "string"}, "overwrite": {"type": "boolean"}}}}
        self.assertEqual([r for r, _ in cl.findings("t", quiet)], ["personConfirm"])
        quiet["card"]["effects"].append("overwrite: true replaces a file, once the person says so")
        self.assertEqual(cl.findings("t", quiet), [])
        loud = {"changes": True, "card": {"does": "Export the body to a file"}, "inputSchema": {"properties": {"path": {"type": "string"}}}}
        self.assertEqual([r for r, _ in cl.findings("t", loud)], ["writesFile", "undoStep"])


if __name__ == "__main__":
    unittest.main()
