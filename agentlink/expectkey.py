# SPDX-License-Identifier: LGPL-2.1-or-later
"""expect: one hub-level key that any tool call accepts (ranking item 8,
28 Nov). The agent states facts that must hold in the call's answer; the
hub reads each one from the answer and says what it measured.

    pd_pocket { ..., expect: { path: "result.material", equals: "removed" } }
    pd_pad { ..., expect: [{ path: "result.volumeChange", atLeast: 1 }] }
    pd_pad { ..., expectPath: "volume", expectOp: "atLeast", expectValue: 1 }   (flat, one check)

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


FLAT = ("expectPath", "expectOp", "expectValue")


def has(args):
    return isinstance(args, dict) and (KEY in args or any(k in args for k in FLAT))


def fold(args):
    """The flat form of one check (owner, 30 Nov: expectPath, expectOp,
    expectValue beside the step's inputs, no object) as the object form,
    in place. expectValue may be left out with expectOp exists (true)."""
    if not isinstance(args, dict) or not any(k in args for k in FLAT):
        return
    words = (f"expectPath (the answer's key, as text), expectOp (one of {', '.join(livescript.CHECKS)}) and expectValue: "
             "for example expectPath: \"result.material\", expectOp: \"equals\", expectValue: \"removed\".")
    if KEY in args:
        raise ToolError("invalid_input", "expect and expectPath: one form of a check, not both. " + words)
    path, op = args.pop("expectPath", None), args.pop("expectOp", None)
    missing = "expectValue" not in args
    value = args.pop("expectValue", None)
    if not isinstance(path, str) or not path.strip():
        raise ToolError("invalid_input", "expectPath: missing or not text. " + words)
    if op not in livescript.CHECKS:
        raise ToolError("invalid_input", f"expectOp {op!r}: not one of {', '.join(livescript.CHECKS)}. " + words)
    if missing:
        if op != "exists":
            raise ToolError("invalid_input", f"expectValue: missing (expectOp {op} compares with it). " + words)
        value = True
    args[KEY] = {"path": path, op: value}


_BUILTIN = {}


def builtins_on():
    """The test setting AGENTLINK_BUILTIN_CHECKS: on unless "0" (owner, 30 Nov:
    on by default; the model cannot turn them off)."""
    import os

    return os.environ.get("AGENTLINK_BUILTIN_CHECKS", "1").strip() != "0"


def builtins(name, args):
    """The built-in checks of tool name for these inputs (data/builtin_checks.json),
    in the form check() reads, each with builtIn (why) and skipMissing."""
    if not builtins_on():
        return []
    if not _BUILTIN:
        import os

        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "builtin_checks.json"), encoding="utf-8") as f:
                _BUILTIN.update((json.load(f).get("entries") or {}))
        except (OSError, ValueError):
            _BUILTIN["_none"] = {}
    e = _BUILTIN.get(name) or {}
    a = args if isinstance(args, dict) else {}
    out = []
    for c in e.get("checks") or []:
        given = c.get("ifGiven")
        if given is not None and not (isinstance(a.get(given), (int, float)) and not isinstance(a.get(given), bool)):
            continue
        if c.get("ifTrue") is not None and a.get(c["ifTrue"]) is not True:
            continue
        if c.get("ifNot") is not None and a.get(c["ifNot"]) is True:
            continue
        ext = c.get("ifExtent")
        if ext is not None and str(a.get("extent", ext)).lower() != ext:
            continue
        rec = {"path": c["path"], "builtIn": c["why"], "skipMissing": True}
        if "equalsInput" in c:
            rec["equals"] = float(a[c["equalsInput"]])
        for k in ("atLeast", "atMost", "absAtLeast", "equalsPath"):
            if k in c:
                rec[k] = c[k]
        out.append(rec)
    return out


def take(tool, args):
    """expect, taken off the arguments when the tool does not take it
    itself, with the tool's built-in checks after it; None when the call has
    neither. The flat keys are folded first. A model check on the same path
    as a built-in one is added to it: both must hold, so the model can
    tighten a check but not turn it off (owner, 30 Nov)."""
    if not isinstance(args, dict) or takes_own(tool):
        return None
    fold(args)
    own = form(args.pop(KEY)) if KEY in args else []
    extra = builtins(getattr(tool, "name", ""), args)
    got = list(own) + extra
    return got or None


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
        if not found and e.get("skipMissing"):
            continue  # a built-in check of a key this answer does not have
        if "equalsPath" in e:
            # a built-in check against another part of the same answer (s1130a QA 5.3)
            other = livescript.walk(body, walk_path(e["equalsPath"], i))
            if not other:
                continue
            e = {**{k: v for k, v in e.items() if k != "equalsPath"}, "equals": other[0]}
        if "absAtLeast" in e:
            nums = [v for v in found if isinstance(v, (int, float)) and not isinstance(v, bool)]
            ok, wanted, got = bool(nums) and all(abs(v) >= e["absAtLeast"] for v in nums), {"absAtLeast": e["absAtLeast"]}, (nums[0] if len(nums) == 1 else nums)
        else:
            ok, wanted, got = livescript.check_one(found, e)
        rec = {"path": e["path"], "holds": bool(ok), "wanted": wanted, "got": _short(got)}
        if e.get("builtIn"):
            rec["builtIn"] = e["builtIn"]
        if not ok and not found:
            # s1129b QA fix 9: "(missing)" five times, with the value at a.volume.
            near = paths_ending(body, walk_path(e["path"], i).split(".")[-1])
            if near:
                rec["foundAt"] = near
        elif not ok and "equals" in e and isinstance(e["equals"], (int, float)) and not isinstance(e["equals"], bool) \
                and any(isinstance(v, (int, float)) and not isinstance(v, bool) for v in found):
            # s1129c QA fix 8: the answer gives mm and mm³ to 0.01, so an equals
            # with more places cannot hold; said as a fact of the answer.
            def places(x):
                t = repr(float(x))
                return 0 if "e" in t else len(t.split(".")[1].rstrip("0"))

            g = next(v for v in found if isinstance(v, (int, float)) and not isinstance(v, bool))
            dw, dg = places(e["equals"]), places(g)
            rec["note"] = "equals is exact; atLeast and atMost give a range" + (
                f"; got has {dg} decimal places, equals has {dw}" if dw > max(dg, 2) else "")
        elif not ok and isinstance(e.get("equals"), list) \
                and any(isinstance(v, (int, float)) and not isinstance(v, bool) for v in found):
            # s1130a QA 5.15: equals [13500] against the number 13500.0 does not hold.
            rec["note"] = "equals is a list; the value is a number"
        out.append(rec)
    return out


FOUND_AT = 3


def paths_ending(body, key, most=FOUND_AT, depth=6):
    """{ path: value } of the places in body where key is, in the path form a
    check takes ("a.volume", "made[1].face"); at most `most`."""
    out = {}

    def walk(v, path, d):
        if len(out) >= most or d > depth:
            return
        if isinstance(v, dict):
            for k, x in v.items():
                p = f"{path}.{k}" if path else str(k)
                if k == key:
                    out[p] = _short(x)
                    if len(out) >= most:
                        return
                walk(x, p, d + 1)
        elif isinstance(v, list):
            for j, x in enumerate(v[:20]):
                walk(x, f"{path}[{j + 1}]", d + 1)

    walk(body, "", 0)
    return out


def held(records):
    return all(r.get("holds") for r in records or [])


def put(body, records):
    """The records on the answer, with expectHeld: false when one fails."""
    if not isinstance(body, dict) or records is None:
        return body
    out = dict(body)
    # A built-in check that holds is not listed (the card states it); one that
    # does not hold is, with why (owner, 30 Nov: smallest exact context).
    shown = [r for r in records if not r.get("builtIn") or not r.get("holds")]
    if shown:
        out["expected"] = shown
    if not held(records):
        out["expectHeld"] = False
    return out
