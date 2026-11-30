# SPDX-License-Identifier: LGPL-2.1-or-later
"""Rebuild agentlink/data/reply_costs.json from test-run session records.

python3 scripts/reply_costs.py <runs folder> [<runs folder> ...]

Each run folder holds session.json (an OpenCode session export). Every batch
row that ran (tool, ok, result) is one answer of that tool. A size is
len(json) / 4 tokens. Writes the median whole answer, the largest, and the
median of each part of 20 tokens or more (the 8 largest)."""
import glob
import json
import os
import statistics as st
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def answers(folders):
    per, runs = {}, 0

    def walk(v):
        if isinstance(v, str):
            t = v.strip()
            if t.startswith('{"results"') or t.startswith('{"stays"'):
                try:
                    d = json.loads(t)
                except ValueError:
                    return
                for r in d.get("results", []):
                    if isinstance(r, dict) and r.get("ok") and isinstance(r.get("result"), dict):
                        per.setdefault(r["tool"], []).append(r["result"])
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)

    for folder in folders:
        for f in sorted(glob.glob(os.path.join(folder, "*", "session.json"))):
            try:
                with open(f, encoding="utf-8") as h:
                    walk(json.load(h))
                runs += 1
            except (OSError, ValueError):
                continue
    return per, runs


def main(folders):
    per, runs = answers(folders)
    day = time.strftime("%Y-%m-%d")
    ents = {}
    for t, ans in sorted(per.items()):
        tot = [len(json.dumps(a, ensure_ascii=False)) // 4 for a in ans]
        parts = {}
        for a in ans:
            for k, v in a.items():
                parts.setdefault(k, []).append(len(json.dumps(v, ensure_ascii=False)) // 4)
        big = {k: int(st.median(v)) for k, v in parts.items() if st.median(v) >= 20}
        ents[t] = {"typicalTokens": int(st.median(tot)), "largestTokens": max(tot), "answers": len(ans),
                   "parts": dict(sorted(big.items(), key=lambda x: -x[1])[:8]),
                   "source": f"measured: the median of {len(ans)} answers in {runs} test runs, about 4 characters a token", "date": day}
    p = os.path.join(ROOT, "agentlink", "data", "reply_costs.json")
    with open(p, encoding="utf-8") as h:
        doc = json.load(h)
    doc["entries"] = ents
    with open(p, "w", encoding="utf-8") as h:
        json.dump(doc, h, indent=1, ensure_ascii=False)
    print(f"{len(ents)} tools from {runs} runs")


if __name__ == "__main__":
    main(sys.argv[1:])
