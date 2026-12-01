#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-2.1-or-later
"""Card lint (owner, 1 Dec, voice): every tool card, read for missing safety facts.

Three rules, each a fact a card states or does not state:

1. writesFile: a tool that writes a file says where. A tool writes a file
   when its card's does or effects say write, export or save to a file, or
   it takes a path-like input (path, file, out, output, folder) and returns
   a path. It says where when the path input's note names the folder ("output
   folder", "relative", "folder") or the card returns the path written.
2. undoStep: a changing tool says that it is one undo step: "undo" in its
   card. (The hub makes each changing call one undo step; batch says it for
   a batch's calls.)
3. personConfirm: a tool that needs the person's word names the input and the
   value to send. Such a tool has an input named overwrite, discard, confirm,
   force or yes (a boolean), or its card says it needs the person's approval or word. It
   names them when the card says "<input>: true" for each such input, or
   names the approval tool (approve_code, approve_file, cookbook_approve,
   dialog_answer).

It reports only: it never rewrites a card. Writes docs/stats/card-lint.md
and prints the counts. The tests check that the report is current, so it
runs with the other gates before each push.

    python3 scripts/card_lint.py            write the report
    python3 scripts/card_lint.py --check    exit 1 when the report is stale
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "stats", "card-lint.md")
PATH_INPUTS = ("path", "file", "out", "output", "folder", "writeTo")
CONFIRM_INPUTS = ("overwrite", "discard", "confirm", "force", "yes")
PERSON = re.compile(r"person'?s? (approval|word|ok|okay|yes|confirm)|once the person|the person (says|agrees|approves|confirms|oks)", re.I)
APPROVAL = re.compile(r"\b(approve_code|approve_file|cookbook_approve|dialog_answer)\b")
WRITES = re.compile(r"\b(writes?|exports?|saves?)\b[^.;]*\b(file|files|folder|\.[a-z0-9]{2,5})\b", re.I)


def words(card):
    return json.dumps(card, ensure_ascii=False)


def findings(name, e):
    card = e.get("card") or {}
    text = words(card)
    low = text.lower()
    props = ((e.get("inputSchema") or {}).get("properties") or {})
    notes = card.get("inputNotes") or {}
    returns = card.get("returns") or {}
    out = []
    path_in = [p for p in props if p in PATH_INPUTS]
    does = " ".join([str(card.get("does") or "")] + [str(x) for x in card.get("effects") or []])
    writes = bool(WRITES.search(does)) or (bool(path_in) and any(k in returns for k in ("path", "file", "files", "paths")))
    if writes:
        where = any(re.search(r"folder|relative|directory", str((notes.get(p) or {}).get("means", "")), re.I) for p in path_in)
        where = where or any(k in returns for k in ("path", "file", "files", "paths", "folder"))
        if not where:
            out.append(("writesFile", "writes a file, and the card does not say where"))
    if e.get("changes") and "undo" not in low:
        out.append(("undoStep", "changes the document, and the card does not say it is one undo step"))
    asks = [p for p in props if p in CONFIRM_INPUTS and (props[p] or {}).get("type") == "boolean"]
    needs = PERSON.search(text)
    if asks or needs:
        missing = [p for p in asks if not re.search(rf"\b{re.escape(p)}\s*:\s*true\b", text)]
        if missing:
            out.append(("personConfirm", "takes the person's word, and the card does not name " + ", ".join(f"{p}: true" for p in missing)))
        elif needs and not asks and not APPROVAL.search(text):
            out.append(("personConfirm", "needs the person's word, and names no input or approval tool to send it"))
    return out


def rows():
    with open(os.path.join(ROOT, "agentlink", "data", "tools.json"), encoding="utf-8") as f:
        entries = json.load(f)["entries"]
    return {name: findings(name, entries[name]) for name in sorted(entries)}


def report(rs):
    by = {}
    for name, fs in rs.items():
        for rule, why in fs:
            by.setdefault(rule, []).append((name, why))
    lines = ["<!-- SPDX-License-Identifier: LGPL-2.1-or-later -->", "# Card lint", "",
             "Made by scripts/card_lint.py from agentlink/data/tools.json. It reports only; it never changes a card. "
             "The rules are in the script's head.", "",
             f"Cards read: {len(rs)}. " + " ".join(f"{rule}: {len(v)}." for rule, v in sorted(by.items())), ""]
    for rule in sorted(by):
        lines += [f"## {rule}", "", "| Tool | Finding |", "|---|---|"]
        lines += [f"| {n} | {w} |" for n, w in by[rule]]
        lines.append("")
    return "\n".join(lines), {k: len(v) for k, v in by.items()}


def main(argv):
    text, counts = report(rows())
    if "--check" in argv:
        try:
            with open(OUT, encoding="utf-8") as f:
                same = f.read() == text
        except OSError:
            same = False
        print("card lint: " + ("up to date" if same else "stale: run scripts/card_lint.py"))
        return 0 if same else 1
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print("card lint: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) + f" -> {os.path.relpath(OUT, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
