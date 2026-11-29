# SPDX-License-Identifier: LGPL-2.1-or-later
"""expect: one hub-level key that any tool call accepts (ranking item 8,
28 Nov). The agent states facts that must hold in the call's answer; the
hub reads each one from the answer and says what it measured.

    pd_pocket { ..., expect: { path: "result.material", equals: "removed" } }
    pd_pad { ..., expect: [{ path: "result.volumeChange", atLeast: 1 }] }

A check is { path, and one of equals, contains, atLeast, atMost, exists,
noneContain } (the checks of the live scripts, agentlink/livescript.py).
The path walks the call's whole answer: dots for keys and list indices,
[*] for each item. The answer gets expected: [{ path, holds, wanted, got }],
and expectHeld: false when one does not hold. A direct call has run by
then, and its change stays: the hub takes nothing back for a check. In a
batch, a call whose check does not hold stops the batch there, as a
refused call does; rollback: true then undoes the batch.

Like what, it is not in any tool's schema: the call layer takes it off
the arguments before the tool sees them. A tool whose own schema has an
input called expect keeps its own meaning. Nothing in a check is run as
code."""
import json

from . import livescript
from .protocol import ToolError

KEY = "expect"
MOST = 10
GOT_CHARS = 300


def takes_own(tool):
    return KEY in ((getattr(tool, "schema", None) or {}).get("properties") or {})


def form(v):
    """The checks of an expect value, or a refusal of its form."""
    items = [v] if isinstance(v, dict) else v
    words = (f"expect: a check {{ path, and one of {', '.join(livescript.CHECKS)} }}, or a list of up to {MOST}. "
             "Example: expect: { path: \"result.material\", equals: \"removed\" }.")
    if not isinstance(items, list) or not items or len(items) > MOST:
        raise ToolError("invalid_input", words)
    for i, e in enumerate(items):
        if not isinstance(e, dict) or not isinstance(e.get("path"), str) or not e["path"].strip():
            raise ToolError("invalid_input", f"expect[{i}]: path is the answer's key, as text. " + words)
        kinds = [k for k in livescript.CHECKS if k in e]
        if len(kinds) != 1:
            raise ToolError("invalid_input", f"expect[{i}]: one of {', '.join(livescript.CHECKS)}, not {len(kinds)}. " + words)
        other = [k for k in e if k not in ("path", "ignoreLinesWith") and k not in livescript.CHECKS]
        if other:
            raise ToolError("invalid_input", f"expect[{i}].{', '.join(other)}: not a part of a check. " + words)
        walk_path(e["path"], i)
    return items


def walk_path(path, i=0):
    """A check's path as the walk reads it. One rule for every index (owner,
    29 Nov): a list place is [1], counting from 1, no minus; [*] is every
    item. A bare number between dots is refused with the [1] form."""
    import re

    parts = [x for x in re.split(r"\.(?![^\[]*\])", path.strip()) if x != ""]
    out, told = [], []
    for part in parts:
        head, *rest = re.split(r"\[", part)
        if re.fullmatch(r"-?\d+", head):
            told.append(f"[{int(head) + 1}]" if not head.startswith("-") else "[n]")
            out.append(None)
            continue
        if head:
            out.append(head)
            told.append(("." if told else "") + head)
        for r in rest:
            r = r.rstrip("]")
            if r == "*":
                out.append("*")
                told.append("[*]")
            elif re.fullmatch(r"\d+", r) and int(r) >= 1:
                out.append(str(int(r) - 1))
                told.append(f"[{r}]")
            else:
                raise ToolError("invalid_input", f"expect[{i}].path {path!r}: a list place is [1], counting from 1 (no minus), or [*] for every item.")
    if None in out:
        raise ToolError("invalid_input", f"expect[{i}].path {path!r}: a list place is [1], counting from 1 (no minus): {''.join(told)!r}.")
    return ".".join(out)


def take(tool, args):
    """expect, taken off the arguments when the tool does not take it
    itself; None when the call has none."""
    if not isinstance(args, dict) or KEY not in args or takes_own(tool):
        return None
    return form(args.pop(KEY))


def _short(got):
    try:
        text = json.dumps(got, ensure_ascii=False)
    except (TypeError, ValueError):
        return str(got)[:GOT_CHARS]
    if len(text) <= GOT_CHARS:
        return got
    if isinstance(got, list):
        return {"list": len(got)}
    if isinstance(got, dict):
        return {"keys": list(got)[:20]}
    return text[:GOT_CHARS]


def check(body, checks):
    """[{ path, holds, wanted, got }] for each check against the answer."""
    out = []
    for i, e in enumerate(checks or []):
        found = livescript.walk(body, walk_path(e["path"], i))
        ok, wanted, got = livescript.check_one(found, e)
        out.append({"path": e["path"], "holds": bool(ok), "wanted": wanted, "got": _short(got)})
    return out


def held(records):
    return all(r.get("holds") for r in records or [])


def put(body, records):
    """The records on the answer, with expectHeld: false when one fails."""
    if not isinstance(body, dict) or records is None:
        return body
    out = dict(body)
    out["expected"] = records
    if not held(records):
        out["expectHeld"] = False
    return out
