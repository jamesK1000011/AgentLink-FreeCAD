# SPDX-License-Identifier: LGPL-2.1-or-later
"""The flagged facts of a batch's calls, lifted to the top of its answer.

QA s1201b fix 1: the fact that showed a wrong step was in the answer every
time (nameTaken, sketchChange, visibleSolids at save, checkGeometry), but at
results[i].result, behind kilobytes of other fields. flags copies, word for
word, only keys that the calls' own answers already hold, in call order.
No new words and no reading of them: placement only.
"""

# Keys whose value is already a sentence of the call's own answer.
WORDS = ("nameTaken", "noChange", "sketchChange", "partialCut", "copiesPartial", "copiesIdle", "checkGeometry")
MAX_FLAGS = 12


def _places(row):
    """The dicts of one batch row where its facts are: the row, its result,
    and the result's health."""
    out = [row]
    res = row.get("result")
    if isinstance(res, dict):
        out.append(res)
        h = res.get("health")
        if isinstance(h, dict):
            out.append(h)
    h = row.get("health")
    if isinstance(h, dict):
        out.append(h)
    return out


def _solids(v):
    rows = []
    for x in v if isinstance(v, list) else []:
        if isinstance(x, dict):
            rows.append({k: x[k] for k in ("object", "label", "volume") if k in x})
    return rows


def of_rows(rows, first=0):
    """[{call, tool, key, text}] for the rows of a batch, in call order."""
    out, seen = [], set()
    for j, r in enumerate(rows or []):
        if not isinstance(r, dict) or not r.get("ok"):
            continue
        call, tool = first + j, r.get("tool")
        for d in _places(r):
            for k in WORDS:
                v = d.get(k)
                if isinstance(v, str) and v and (call, k, v) not in seen:
                    seen.add((call, k, v))
                    out.append({"call": call, "tool": tool, "key": k, "text": v})
            if d.get("fault") is True and isinstance(d.get("checkErrors"), list) and (call, "checkErrors") not in seen:
                seen.add((call, "checkErrors"))
                out.append({"call": call, "tool": tool, "key": "checkErrors", "text": d["checkErrors"]})
            exp = d.get("expected")
            if isinstance(exp, list) and (call, "expected") not in seen:
                bad = [e for e in exp if isinstance(e, dict) and e.get("holds") is False]
                if bad:
                    seen.add((call, "expected"))
                    out.append({"call": call, "tool": tool, "key": "expected", "text": bad})
            if tool == "doc_save" and "visibleSolids" in d and (call, "visibleSolids") not in seen:
                seen.add((call, "visibleSolids"))
                vs = _solids(d.get("visibleSolids"))
                out.append({"call": call, "tool": tool, "key": "visibleSolids", "count": len(vs), "text": vs})
    if len(out) > MAX_FLAGS:
        more = len(out) - MAX_FLAGS
        out = out[:MAX_FLAGS] + [{"more": more}]
    return out


def place(out, first=0):
    """Put flags in out (a batch answer, in place) after stays, before the rest."""
    rows = out.get("results")
    if not isinstance(rows, list) or len(rows) < 2:
        return out  # one call: its own answer is the top
    fl = of_rows(rows, first)
    if not fl:
        return out
    rest = [(k, v) for k, v in out.items() if k not in ("stays", "flags")]
    head = [("stays", out["stays"])] if "stays" in out else []
    out.clear()
    out.update(head)
    out["flags"] = fl
    out.update(rest)
    return out
