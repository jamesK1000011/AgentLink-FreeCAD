# SPDX-License-Identifier: LGPL-2.1-or-later
"""Face and edge names given in answers, with the shape they were read from
(ranking item 9, 28 Nov). FreeCAD names faces by their index ("Pad.Face3"),
and the index can change when the shape changes. The hub keeps, for each
name an answer gave, its object's shape then (faces, edges, box). A later
call that names it, after that shape changed, gets namesChanged: the name,
the call that gave it, and the shape then and now. The hub remaps nothing,
and the call runs as it is: a changed count is a measured fact, not a sign
that the name now means another face."""
import json
import re

NAME = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]{0,79})\.((?:Face|Edge|Vertex)[1-9][0-9]{0,5})\b")
KEPT = 400   # names kept for a session; the oldest go first
PER_ANSWER = 40  # names read from one answer
ATTR = "_names_given"
COUNT = "_names_call"


def _obj(doc, name):
    try:
        o = doc.getObject(name)
        if o is None:
            got = doc.getObjectsByLabel(name)
            o = got[0] if got else None
        return o
    except Exception:  # noqa: BLE001 - a reading only
        return None


def shape_of(doc, name):
    """{ faces, edges, box } of an object's shape; None when not read."""
    o = _obj(doc, name)
    try:
        sh = o.Shape
        if sh is None or sh.isNull():
            return None
        b = sh.BoundBox
        return {"faces": len(sh.Faces), "edges": len(sh.Edges),
                "box": [round(v, 3) + 0.0 for v in (b.XMin, b.YMin, b.ZMin, b.XMax, b.YMax, b.ZMax)]}
    except Exception:  # noqa: BLE001 - a reading only
        return None


def names_in(x, most=PER_ANSWER):
    """The "Object.FaceN" names in a value (its JSON text), each once."""
    try:
        text = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)
    except (TypeError, ValueError):
        return []
    out = []
    for m in NAME.finditer(text):
        n = m.group(0)
        if n not in out:
            out.append(n)
            if len(out) >= most:
                break
    return out


def tick(session):
    """The session's call number, one more for each top-level call."""
    n = getattr(session, COUNT, 0) + 1
    setattr(session, COUNT, n)
    return n


def remember(session, text, call):
    doc = getattr(session, "doc", None)
    if doc is None:
        return
    given = getattr(session, ATTR, None)
    if given is None:
        given = {}
        setattr(session, ATTR, given)
    shapes = {}
    for n in names_in(text):
        obj = n.split(".", 1)[0]
        if obj not in shapes:
            shapes[obj] = shape_of(doc, obj)
        if shapes[obj] is None:
            continue
        given.pop(n, None)
        given[n] = {"call": call, "shape": shapes[obj]}
    while len(given) > KEPT:
        given.pop(next(iter(given)))


def changed(session, args):
    """[{ name, givenInCall, shapeThen, shapeNow }] for each name in the
    arguments whose object's shape is not the one it was given from."""
    doc = getattr(session, "doc", None)
    given = getattr(session, ATTR, None)
    if doc is None or not given:
        return []
    out, now = [], {}
    for n in names_in(args):
        g = given.get(n)
        if g is None:
            continue
        obj = n.split(".", 1)[0]
        if obj not in now:
            now[obj] = shape_of(doc, obj)
        if now[obj] is not None and now[obj] != g["shape"]:
            out.append({"name": n, "givenInCall": g["call"], "shapeThen": g["shape"], "shapeNow": now[obj]})
    return out
