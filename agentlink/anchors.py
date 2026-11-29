# SPDX-License-Identifier: LGPL-2.1-or-later
"""Anchors: a place named by words, worked out by the hub from FreeCAD's
shapes, so a model passes the person's own numbers and no frame maths
(owner, 29 Nov 2026; ranking item 34). Flat text, one grammar with the face
picks (wordpick.py):

    "Box.maxX"            a number: the largest x of Box's shape (world, mm)
    "Box.minZ + 10"       a number: + - * / with numbers and other anchors
    "Box.centre"          a point: the centre of Box's bounding box
    "Box.min", "Box.max"  points: the box's corners
    "Box.top.centre"      a point: the centre of the face "top" picks on Box
    "Box.top.max[2].centre"  the same with a place ("top.max[2]")

An anchor goes where a number or a point goes: at: "Box.top.centre", or
at: ["Box.maxX + 5", 0, "Box.maxZ"]. Plain numbers do not change. Object
names are FreeCAD's Name or Label (a Label two objects share is refused).
Every anchor taken is recorded (taken()) so the answer says what each was
read as. Nothing is run as code: an expression is +, -, *, / and brackets.

Plain Python: the shapes come through a reader (bounds, faces of an object),
so it tests without FreeCAD."""
import ast
import re

from . import wordpick
from .protocol import ToolError

SCALARS = {"minX": ("min", 0), "maxX": ("max", 0), "minY": ("min", 1), "maxY": ("max", 1), "minZ": ("min", 2), "maxZ": ("max", 2),
           "centreX": ("mid", 0), "centreY": ("mid", 1), "centreZ": ("mid", 2), "centerX": ("mid", 0), "centerY": ("mid", 1), "centerZ": ("mid", 2),
           "sizeX": ("size", 0), "sizeY": ("size", 1), "sizeZ": ("size", 2)}
POINTS = ("centre", "center", "min", "max")
FORMS = ('an anchor: "Box.maxX", "Box.minZ + 10" (numbers); "Box.centre", "Box.min", "Box.max", "Box.top.centre", '
         '"Box.top.max[2].centre" (points). Scalars: minX maxX minY maxY minZ maxZ centreX centreY centreZ sizeX sizeY sizeZ')
_TOKEN = re.compile(r"(<<[^>]+>>|[A-Za-z_][A-Za-z0-9_]*)\.((?:[a-z]+(?:\.(?:max|min|all))?(?:\[[0-9.,]+\])?\.)?[A-Za-z]+)")

# One call at a time (the hub runs calls one by one; the tool may run on
# FreeCAD's thread, so this is not thread-local).
_state = {"taken": [], "reader": None}


def start(reader=None):
    """Begin a top-level call: no anchors taken yet; reader() gives the
    document's reader when an anchor is met."""
    _state["taken"] = []
    _state["reader"] = reader


def reader():
    """The reader of the call's document, or None (no call started)."""
    f = _state.get("reader")
    return f() if callable(f) else f


def taken():
    """[{ anchor, readAs, from }] taken since start(), and clear them."""
    got = list(_state.get("taken") or [])
    _state["taken"] = []
    return got


def _note(text, value, words=None):
    lst = _state.setdefault("taken", [])
    rec = {"anchor": text, "readAs": value}
    if words:
        rec["from"] = words
    lst.append(rec)


def is_anchor(v):
    return isinstance(v, str) and bool(_TOKEN.search(v)) and not v.strip().lower() in ("+x", "-x", "+y", "-y", "+z", "-z")


def _r(x):
    return round(float(x), 4) + 0.0


class Reader:
    """What anchors read from the document; a FreeCAD one is in
    families/pd_common.py. bounds(name) -> ((xmin, ymin, zmin), (xmax, ymax,
    zmax), label); faces(name) -> (facesel descriptions with names, label)."""

    def bounds(self, name):  # pragma: no cover - the FreeCAD reader has it
        raise NotImplementedError

    def faces(self, name):  # pragma: no cover
        raise NotImplementedError


def _obj(tok):
    return tok[2:-2] if tok.startswith("<<") else tok


def _scalar(reader, obj, key, text):
    lo, hi, label = reader.bounds(obj)
    how, k = SCALARS[key]
    v = {"min": lo[k], "max": hi[k], "mid": (lo[k] + hi[k]) / 2, "size": hi[k] - lo[k]}[how]
    return v, label


def point(reader, text):
    """[x, y, z] for a point anchor, recorded. Refused with the forms."""
    s = text.strip()
    head, _, rest = s.partition(".")
    if not rest:
        raise ToolError("invalid_input", f"{text!r} is not an anchor — {FORMS}.")
    obj = _obj(head)
    if rest in POINTS:
        lo, hi, label = reader.bounds(obj)
        p = {"min": lo, "max": hi}.get(rest) or tuple((a + b) / 2 for a, b in zip(lo, hi))
        out = [_r(x) for x in p]
        _note(text, out, f"{label}'s bounding box")
        return out
    if rest.endswith((".centre", ".center")):
        pick = rest.rsplit(".", 1)[0]
        if not wordpick.is_pick(pick):
            raise ToolError("invalid_input", f"{text!r}: {pick!r} is not a face pick — {wordpick.FORMS}.")
        descs, label = reader.faces(obj)
        idx, _ = wordpick.resolve(descs, pick)
        if len(idx) != 1:
            raise ToolError("invalid_input", f"{text!r}: {pick!r} names {len(idx)} faces of {label}; a point takes one — give one place, \"{wordpick.parse(pick)['word']}.max[1]\".")
        f = descs[idx[0]]
        out = [_r(x) for x in f["center"]]
        _note(text, out, f"{label}.{f.get('name') or 'face'}")
        return out
    raise ToolError("invalid_input", f"{text!r} is not a point anchor — {FORMS}.")


_OPS = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Name, ast.Load, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.USub, ast.UAdd)


def number(reader, text):
    """A number for a scalar anchor or an expression of anchors and numbers
    (+ - * / and brackets), recorded. Refused with the forms."""
    names, vals, froms = {}, {}, []

    def swap(m):
        obj, key = _obj(m.group(1)), m.group(2)
        if key not in SCALARS:
            raise ToolError("invalid_input", f"{text!r}: {m.group(0)!r} is not a number anchor — {FORMS}.")
        v, label = _scalar(reader, obj, key, text)
        n = f"_a{len(names)}"
        names[m.group(0)] = n
        vals[n] = v
        froms.append(f"{m.group(0)} = {_r(v):g} ({label})")
        return n

    expr = _TOKEN.sub(swap, text.strip())
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError:
        raise ToolError("invalid_input", f"{text!r} is not an anchor expression — numbers, anchors and + - * / ( ). {FORMS}.") from None
    for node in ast.walk(tree):
        if not isinstance(node, _OPS) or (isinstance(node, ast.Constant) and not isinstance(node.value, (int, float))) \
                or (isinstance(node, ast.Name) and node.id not in vals):
            raise ToolError("invalid_input", f"{text!r}: only numbers, anchors and + - * / ( ) — {FORMS}.")
    try:
        v = eval(compile(tree, "<anchor>", "eval"), {"__builtins__": {}}, vals)  # noqa: S307 - checked above: arithmetic only
    except ZeroDivisionError:
        raise ToolError("invalid_input", f"{text!r}: a division by 0.") from None
    out = _r(v)
    _note(text, out, "; ".join(froms))
    return out


def vec3(reader, v, what):
    """A point input that may hold anchors: "Box.top.centre", or [x, y, z]
    with any item an anchor expression. Plain numbers pass as they are.
    None when v holds no anchor (the caller reads it its own way)."""
    if isinstance(v, str) and is_anchor(v):
        if any(op in v for op in "+-*/") and not re.search(r"\.(centre|center|min|max)\s*$", v.strip()):
            raise ToolError("invalid_input", f"{what}: {v!r} gives a number; {what} takes a point — {FORMS}.")
        return point(reader, v)
    if isinstance(v, (list, tuple)) and len(v) == 3 and any(is_anchor(x) for x in v):
        out = []
        for i, x in enumerate(v):
            if isinstance(x, str):
                out.append(number(reader, x))
            elif isinstance(x, (int, float)) and not isinstance(x, bool):
                out.append(float(x))
            else:
                raise ToolError("invalid_input", f"{what}[{i}]: a number or an anchor — not {x!r}.")
        return out
    return None
