# SPDX-License-Identifier: LGPL-2.1-or-later
"""notGiven and the card's default say the same value (ranking item 29, owner 30 Nov):
a literal default in a tool's not_given(...) step must equal inputNotes[input].default
where the card gives one. One place to read a default; this test keeps the two in step."""
import ast
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def literal_defaults(expr):
    """{input: value} of the literal values in a not_given(out, a, {...}) call."""
    m = re.search(r"not_given\(out, a, (\{.*\})\)", expr)
    if not m:
        return {}
    try:
        tree = ast.parse(m.group(1), mode="eval").body
    except SyntaxError:
        return {}
    out = {}
    if isinstance(tree, ast.Dict):
        for k, v in zip(tree.keys, tree.values):
            if isinstance(k, ast.Constant) and isinstance(v, ast.Constant) and v.value is not None:
                out[k.value] = v.value
    return out


class Defaults(unittest.TestCase):
    def test_not_given_matches_card_defaults(self):
        with open(os.path.join(ROOT, "agentlink", "data", "tools.json"), encoding="utf-8") as f:
            ents = json.load(f)["entries"]
        bad, checked = [], 0
        for name, e in ents.items():
            notes = (e.get("card") or {}).get("inputNotes") or {}
            for expr in re.findall(r"not_given\(out, a, \{[^}]*\}\)", json.dumps(e.get("answer"), ensure_ascii=False) + json.dumps(e.get("steps"), ensure_ascii=False)):
                for k, v in literal_defaults(expr.replace('\\"', '"')).items():
                    d = (notes.get(k) or {}).get("default") if isinstance(notes.get(k), dict) else None
                    if d is None:
                        continue
                    checked += 1
                    if d != v and str(d) != str(v):
                        bad.append(f"{name}.{k}: notGiven {v!r}, card default {d!r}")
        self.assertEqual(bad, [])
        self.assertGreater(checked, 0)


if __name__ == "__main__":
    unittest.main()
