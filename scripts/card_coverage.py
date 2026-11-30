#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-2.1-or-later
"""Card coverage report (ranking item 23, 30 Nov): which tool cards are thin.

For every tool in agentlink/data/tools.json: its inputs with no inputNotes
entry, whether it has returns, effects and an example, and its size in
characters. Writes docs/stats/card-coverage.md and prints a one-line total.
A thin card is a fact to look at, not a fault: a tool with no inputs needs
no notes.

    python3 scripts/card_coverage.py            write the report
    python3 scripts/card_coverage.py --check    exit 1 when the report is stale
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "stats", "card-coverage.md")


def rows():
    with open(os.path.join(ROOT, "agentlink", "data", "tools.json"), encoding="utf-8") as f:
        entries = json.load(f)["entries"]
    with open(os.path.join(ROOT, "agentlink", "data", "examples.json"), encoding="utf-8") as f:
        ex = json.load(f).get("entries") or {}
    out = []
    for name in sorted(entries):
        e = entries[name]
        card = e.get("card") or {}
        props = list(((e.get("inputSchema") or {}).get("properties") or {}))
        notes = card.get("inputNotes") or {}
        out.append({"tool": name, "group": e.get("group", ""), "inputs": len(props),
                    "noNote": [p for p in props if p not in notes],
                    "returns": len(card.get("returns") or {}), "effects": len(card.get("effects") or []),
                    "example": name in ex, "chars": len(json.dumps(card, ensure_ascii=False))})
    return out


def report(rs):
    thin = [r for r in rs if r["noNote"] or not r["returns"]]
    lines = ["<!-- SPDX-License-Identifier: LGPL-2.1-or-later -->", "# Card coverage", "",
             "Made by scripts/card_coverage.py from agentlink/data/tools.json and examples.json. "
             "A row is here when an input has no inputNotes entry or the card has no returns. "
             "Example says whether data/examples.json has a written example (every card also gets plain and ready calls made from its schema).", "",
             f"Tools: {len(rs)}. With every input noted: {sum(1 for r in rs if not r['noNote'])}. "
             f"With returns: {sum(1 for r in rs if r['returns'])}. With an example: {sum(1 for r in rs if r['example'])}.", "",
             "| Tool | Group | Inputs with no note | Returns | Effects | Example | Card chars |", "|---|---|---|---|---|---|---|"]
    for r in thin:
        lines.append(f"| {r['tool']} | {r['group']} | {', '.join(r['noNote']) or '—'} | {r['returns']} | {r['effects']} | "
                     f"{'yes' if r['example'] else 'no'} | {r['chars']} |")
    return "\n".join(lines) + "\n", len(thin)


def main(argv):
    rs = rows()
    text, n = report(rs)
    if "--check" in argv:
        try:
            with open(OUT, encoding="utf-8") as f:
                same = f.read() == text
        except OSError:
            same = False
        print("card coverage: " + ("up to date" if same else "stale: run scripts/card_coverage.py"))
        return 0 if same else 1
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"card coverage: {len(rs)} tools, {n} thin rows -> {os.path.relpath(OUT, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
