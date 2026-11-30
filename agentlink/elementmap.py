# SPDX-License-Identifier: LGPL-2.1-or-later
"""Element names that follow FreeCAD's element map (owner, 29 Nov: element-map
plan step 2; claude/element-map-plan-2026-11-29.md).

A face, edge or vertex name the hub gives in an answer ("Pad.Face6") is kept
with the mapped name FreeCAD's element map gives it at that time
(Shape.getElementMappedName). When a later call sends the same name back,
the hub asks the map which indexed name that mapped name has now
(Shape.getElementIndexedName, FreeCAD 1.1.3 sources: App/ComplexGeoData.pyi).
One answer that differs: the call uses it, and its answer says so under
renamed: [{ input, now, by: "FreeCAD element map" }]. No answer: the call is
refused with the facts. A name the hub did not give, or a shape with no
element map (a Part primitive), is used as sent."""

import re

PATTERN = re.compile(r"^([^.\s;]+)\.((?:Face|Edge|Vertex)[1-9][0-9]*)$")
KEEP = 4000  # names kept per session (the oldest go first)
WALK = 500  # names read from one answer, at most
BY = "FreeCAD element map"
_kept = {}  # id(session) -> {(doc Name, object Name, indexed): mapped}


def _obj(doc, head):
    o = doc.getObject(head)
    if o is None:
        try:
            got = doc.getObjectsByLabel(head)
        except Exception:  # noqa: BLE001 - an old FreeCAD
            got = []
        o = got[0] if len(got) == 1 else None
    if o is None:
        return None
    sh = getattr(o, "Shape", None)
    try:
        if sh is None or sh.isNull():
            return None
    except Exception:  # noqa: BLE001 - not a Part shape
        return None
    return o


# Keys whose names are of a shape before the call (health.renamed's was, the
# renamed list's input): keeping them would read the old name on the new shape.
PAST = ("was", "input")


def _strings(value, out, most):
    if len(out) >= most:
        return
    if isinstance(value, str):
        if PATTERN.match(value):
            out.append(value)
    elif isinstance(value, dict):
        for k, v in value.items():
            if k not in PAST:
                _strings(v, out, most)
    elif isinstance(value, (list, tuple)):
        for v in value:
            _strings(v, out, most)


def _store(session):
    if session is None:
        return None
    key = id(session)
    if key not in _kept and len(_kept) > 20:
        _kept.clear()
    return _kept.setdefault(key, {})


def remember(session, out):
    """Keep the mapped name of each element name in the answer out."""
    doc = getattr(session, "doc", None)
    store = _store(session)
    if doc is None or store is None or not isinstance(out, dict):
        return
    found = []
    _strings(out, found, WALK)
    for text in found:
        head, idx = PATTERN.match(text).groups()
        o = _obj(doc, head)
        if o is None:
            continue
        try:
            mapped = o.Shape.getElementMappedName(idx)
        except Exception:  # noqa: BLE001 - no map on this FreeCAD or shape
            continue
        if not mapped:
            continue
        k = (doc.Name, o.Name, idx)
        store.pop(k, None)
        store[k] = mapped
        while len(store) > KEEP:
            store.pop(next(iter(store)))


def _now(o, mapped):
    """The indexed name the mapped name has in o's shape now ('' when none)."""
    try:
        return str(o.Shape.getElementIndexedName(";" + mapped) or "")
    except Exception:  # noqa: BLE001 - read as none
        return ""


def follow(session, args):
    """Rewrite, in place, each element name in args the hub gave before and
    FreeCAD's map now names otherwise. Returns the renamed list. Raises
    ToolError(not_found) for a name whose mapped name the map has lost."""
    doc = getattr(session, "doc", None)
    store = _kept.get(id(session)) if session is not None else None
    if doc is None or not store or not isinstance(args, dict):
        return []
    renamed = []

    def fix(value):
        if isinstance(value, str):
            m = PATTERN.match(value)
            if not m:
                return value
            head, idx = m.groups()
            o = _obj(doc, head)
            if o is None:
                return value
            k = (doc.Name, o.Name, idx)
            mapped = store.get(k)
            if not mapped:
                return value
            now = _now(o, mapped)
            if now == idx:
                return value
            if not now:
                try:
                    has_map = int(getattr(o.Shape, "ElementMapSize", 0) or 0) > 0
                except Exception:  # noqa: BLE001 - read as no map
                    has_map = False
                if not has_map:
                    return value
                from .protocol import ToolError

                kind = re.sub(r"[0-9]+$", "", idx).lower()
                raise ToolError(
                    "not_found",
                    f"{value}: the {kind} the hub named {idx} is not in {o.Label} now — FreeCAD's element map has no {kind} for it "
                    f"(the shape changed since that answer). Read the {kind}s again: face_find, object_get.",
                )
            store.pop(k, None)
            store[(doc.Name, o.Name, now)] = mapped
            new = f"{head}.{now}"
            renamed.append({"input": value, "now": new, "by": BY})
            return new
        if isinstance(value, dict):
            for key in list(value):
                value[key] = fix(value[key])
            return value
        if isinstance(value, list):
            for i, v in enumerate(value):
                value[i] = fix(v)
            return value
        return value

    fix(args)
    return renamed


def wrap(session, fn, args):
    """fn() with args' element names followed first, and the answer's names kept."""
    renamed = follow(session, args)
    out = fn()
    if isinstance(out, dict):
        if renamed:
            out["renamed"] = renamed
        try:
            remember(session, out)
        except Exception:  # noqa: BLE001 - keeping is best effort
            pass
    return out
