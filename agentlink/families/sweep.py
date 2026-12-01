# SPDX-License-Identifier: LGPL-2.1-or-later
# Parameter sweeps (owner, 1 Dec, voice): one call changes one value over a
# range ("1..3 by 0.5", the range form of each) and answers a table of facts
# per step. Each step runs on a copy of the document: the document is saved
# to a copy once, and each step opens that copy hidden, sets the value,
# recomputes, reads, and closes it. The agent's document is never changed,
# so it ends exactly as it started. A step FreeCAD refuses is a row with
# FreeCAD's reason; the sweep goes on, and it picks no winner (facts only).
# The reads are get's (agentlink/fastpath.py read) and, with calls, the
# answers of read tools, run on the copy.

import os
import time

import FreeCAD

from .. import callshape, keep
from ..protocol import Tool, ToolError

GROUP = "param"
MAX_STEPS = callshape.MAX_EACH   # the values of one sweep, as of one each
MAX_READS = 20                   # as get's list
MAX_CALLS = 4                    # read tools per step
KEEP_MAX = 8                     # paths kept of one call's answer


def values_of(v):
    """The values of the sweep: a range text ("1..3 by 0.5") or a list of
    numbers. Refused as each refuses a range."""
    if isinstance(v, str):
        if not callshape.RANGE.match(v):
            raise ToolError("invalid_input", f"values {v!r}: a range \"1..3 by 0.5\" (both ends in) or a list of numbers.")
        try:
            return callshape.range_values(v, "values")
        except callshape.Refused as e:
            raise ToolError("invalid_input", e.words) from None
    if isinstance(v, list) and v and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v):
        if len(v) > MAX_STEPS:
            raise ToolError("invalid_input", f"values: {len(v)} values. At most {MAX_STEPS}: split the sweep.")
        return list(v)
    raise ToolError("invalid_input", "values: a range \"1..3 by 0.5\" (both ends in) or a list of numbers.")


def broken(doc):
    """{label: FreeCAD's status words} of the objects of doc that FreeCAD
    marks invalid or in error after a recompute."""
    out = {}
    for o in doc.Objects:
        st = getattr(o, "State", None) or ()
        if "Invalid" in st or "Error" in st:
            try:
                words = o.getStatusString() or ", ".join(st)
            except Exception:  # noqa: BLE001 - the State flags only
                words = ", ".join(st)
            out[o.Label] = words
    return out


def stored_value(v):
    """A property value as JSON: a Quantity as its number (its unit beside it)."""
    if hasattr(v, "Value") and hasattr(v, "Unit"):
        return float(v.Value), str(getattr(v, "UserString", "")).split(" ")[-1] if " " in str(getattr(v, "UserString", "")) else None
    if isinstance(v, (int, float, str, bool)) or v is None:
        return v, None
    return str(v), None


def _walk(body, path):
    from .. import livescript

    got = livescript.walk(body, path)
    return got[0] if len(got) == 1 else (got or None)


def _open_hidden(path):
    try:
        return FreeCAD.openDocument(path, True)
    except TypeError:
        return FreeCAD.openDocument(path)


def tools(session):
    s = session

    def param_sweep(a):
        doc = s.doc
        if doc is None:
            raise ToolError("invalid_state", "No document: doc_new or doc_open first.")
        ref = a.get("object")
        prop = a.get("property")
        if not isinstance(ref, str) or not ref:
            raise ToolError("invalid_input", "object: the name or label of the object whose property the sweep changes (\"Pad\").")
        if not isinstance(prop, str) or not prop:
            raise ToolError("invalid_input", "property: FreeCAD's property name (\"Length\").")
        from . import picks

        o = picks.find(doc, ref)
        if prop not in o.PropertiesList:
            raise ToolError("not_found", f"property {prop!r}: {o.Label} has no such property — object_get lists them.")
        vals = values_of(a.get("values"))
        reads = a.get("read")
        given = reads is not None
        if not given:
            body = o.getParentGeoFeatureGroup() if hasattr(o, "getParentGeoFeatureGroup") else None
            who = body.Label if body is not None and body.TypeId == "PartDesign::Body" else o.Label
            reads = [f"{who}.volume", f"{who}.size"]
        if not isinstance(reads, list) or not all(isinstance(x, str) and x for x in reads) or len(reads) > MAX_READS:
            raise ToolError("invalid_input", f"read: a list of get's what (\"Body.volume\", \"Body.mass\", \"Pad.Length\"), at most {MAX_READS}.")
        calls = a.get("calls") or []
        if not isinstance(calls, list) or len(calls) > MAX_CALLS or not all(isinstance(c, dict) and isinstance(c.get("tool"), str) for c in calls):
            raise ToolError("invalid_input", f"calls: up to {MAX_CALLS} read tools, each {{ tool, <its inputs>, keep: [paths in its answer] }}.")
        runs = []
        for c in calls:
            t = s.server.tools.get(c["tool"]) if getattr(s, "server", None) is not None else None
            if t is None:
                raise ToolError("not_found", f"calls: no tool {c['tool']!r} — tool_find names them.")
            if t.changes:
                raise ToolError("invalid_input", f"calls: {c['tool']} changes the document; a sweep's calls are reads (each step's change is the value).")
            keep_paths = c.get("keep")
            if keep_paths is not None and (not isinstance(keep_paths, list) or not all(isinstance(p, str) for p in keep_paths) or len(keep_paths) > KEEP_MAX):
                raise ToolError("invalid_input", f"calls[].keep: up to {KEEP_MAX} paths in the tool's answer (\"thickness.least\").")
            runs.append((t, {k: v for k, v in c.items() if k not in ("tool", "keep")}, keep_paths))
        was, unit = stored_value(getattr(o, prop))

        from .. import fastpath

        copy = keep.path("sweeps", f"{doc.Name}-{keep.stamp()}-{int(time.time() * 1000) % 1000:03d}.FCStd")
        os.makedirs(os.path.dirname(copy), exist_ok=True)
        doc.saveCopy(copy)
        rows = []
        t0 = time.time()
        try:
            for v in vals:
                nd = _open_hidden(copy)
                row = {"value": v}
                try:
                    before = broken(nd)
                    oo = nd.getObject(o.Name)
                    try:
                        setattr(oo, prop, v)
                        nd.recompute()
                    except Exception as e:  # noqa: BLE001 - FreeCAD's refusal is the row
                        row["refused"] = str(e) or type(e).__name__
                        rows.append(row)
                        continue
                    bad = {k: w for k, w in broken(nd).items() if k not in before}
                    if bad:
                        row["refused"] = "; ".join(f"{k}: {w}" for k, w in list(bad.items())[:3])
                        rows.append(row)
                        continue
                    held = s.__dict__.get("_doc")
                    s.__dict__["_doc"] = nd
                    try:
                        for w in reads:
                            try:
                                got, u = fastpath.read(s.server, s, w)
                                row[w] = fastpath.with_unit(got, u)
                            except ToolError as e:
                                row.setdefault("missed", {})[w] = e.message
                        for t, args, keep_paths in runs:
                            try:
                                ans = t.fn(dict(args))
                                row[t.name] = {p: _walk(ans, p) for p in keep_paths} if keep_paths else ans
                            except ToolError as e:
                                row.setdefault("missed", {})[t.name] = e.message
                    finally:
                        s.__dict__["_doc"] = held
                    rows.append(row)
                finally:
                    try:
                        FreeCAD.closeDocument(nd.Name)
                    except Exception:  # noqa: BLE001 - already closed
                        pass
        finally:
            try:
                os.remove(copy)
            except OSError:
                pass
        out = {"object": o.Label, "property": prop, "stored": was, **({"unit": unit} if unit else {}),
               "steps": len(vals), "refused": sum(1 for r in rows if "refused" in r), "rows": rows,
               "document": doc.Name, "documentChanged": False, "took": round(time.time() - t0, 2)}
        if not given:
            out["notGiven"] = {"read": reads}
        return out

    return [Tool(
        "param_sweep",
        "Change one property over a range of values and read facts at each value, as a table. Each value runs on a copy of the document "
        "(saved once, opened hidden per value): the document is not changed. object: the object (\"Pad\"). property: FreeCAD's property "
        "name (\"Length\"). values: a range \"1..3 by 0.5\" (both ends in) or a list of numbers, in the property's own unit (mm, deg). "
        "read: get's what per value (\"Body.volume\", \"Body.mass\"); left out, the body's volume and size. calls: up to 4 read tools per value, "
        "{ tool, <its inputs>, keep: [paths in its answer] }. A value FreeCAD refuses is a row with its reason, and the sweep goes on. "
        "Answer: rows [{ value, <each read>, refused }], stored (the value before), steps, refused (how many). No row is picked.",
        {"type": "object", "properties": {"object": {"type": "string"}, "property": {"type": "string"},
                                           "values": {"anyOf": [{"type": "string"}, {"type": "array", "items": {"type": "number"}}]},
                                           "read": {"type": "array", "items": {"type": "string"}},
                                           "calls": {"type": "array", "items": {"type": "object"}}},
         "required": ["object", "property", "values"], "additionalProperties": False},
        param_sweep, changes=False, group=GROUP)]
