# SPDX-License-Identifier: LGPL-2.1-or-later
"""The sizes of a primitive as FreeCAD names them, flat beside kind (owner,
29 Nov 2026): one table for pd_primitive and part_primitive, so two tools that
make the same FreeCAD shape take the same inputs.

    { "tool": "part_primitive", "kind": "box", "length": 20, "width": 10, "height": 5 }
    { "tool": "pd_primitive", "kind": "cylinder", "radius": 4, "height": 12 }

Each input is FreeCAD's property name with a small first letter (Length ->
length, Radius1 -> radius1, Polygon -> polygon, X2min -> x2min, OuterRadius
-> outerRadius). An input that is not a size of the kind is refused with the
sizes the kind takes. A size not given takes the default in this table, and
the answer's notGiven names it. Plain Python: no FreeCAD."""
import math

from .protocol import ToolError

# kind: {input: (FreeCAD property, default)}. The order is the order a refusal lists them in.
SIZES = {
    "box": {"length": ("Length", 10), "width": ("Width", 10), "height": ("Height", 10)},
    "cylinder": {"radius": ("Radius", 5), "height": ("Height", 10), "angle": ("Angle", 360)},
    "sphere": {"radius": ("Radius", 5)},
    "cone": {"radius1": ("Radius1", 5), "radius2": ("Radius2", 0), "height": ("Height", 10)},
    "ellipsoid": {"radius1": ("Radius1", 6), "radius2": ("Radius2", 4), "radius3": ("Radius3", 0)},
    "torus": {"radius1": ("Radius1", 10), "radius2": ("Radius2", 2)},
    "prism": {"polygon": ("Polygon", 6), "circumradius": ("Circumradius", 5), "height": ("Height", 10)},
    "wedge": {"xmin": ("Xmin", 0), "ymin": ("Ymin", 0), "zmin": ("Zmin", 0), "x2min": ("X2min", 2), "z2min": ("Z2min", 2),
              "xmax": ("Xmax", 10), "ymax": ("Ymax", 10), "zmax": ("Zmax", 10), "x2max": ("X2max", 8), "z2max": ("Z2max", 8)},
    "tube": {"outerRadius": ("OuterRadius", 5), "innerRadius": ("InnerRadius", 2), "height": ("Height", 10)},
}
INPUTS = tuple(dict.fromkeys(k for v in SIZES.values() for k in v))
COUNTS = ("polygon",)  # whole numbers; every other size is mm (angle: degrees)


def takes(kind):
    return ", ".join(SIZES[kind])


def _num(v, key):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        unit = "a whole number" if key in COUNTS else ("degrees" if key == "angle" else "mm")
        raise ToolError("invalid_input", f"{key}: a number ({unit}) — not {v!r}.")
    return v


def sizes(kind, a, kinds=None):
    """{FreeCAD property: value} for the kind, from the call's flat inputs a
    and the defaults; (given, notGiven) names too. Refused: a size of another
    kind, a value that is not a number, a size FreeCAD cannot build."""
    kinds = kinds or tuple(SIZES)
    if kind not in kinds:
        raise ToolError("invalid_input", f"kind: one of {', '.join(kinds)} — not {kind!r}.")
    table = SIZES[kind]
    other = [k for k in INPUTS if k in a and k not in table]
    if other:
        owners = [x for x in kinds if other[0] in SIZES[x]]
        raise ToolError("invalid_input", f"{other[0]}: a size of kind {', '.join(owners)}, not of {kind}. A {kind} takes {takes(kind)}"
                                         f"{' (mm)' if kind != 'prism' else ' (polygon: the count of sides; the rest mm)'}. Nothing was made.")
    out, not_given = {}, {}
    for key, (prop, default) in table.items():
        if key in a and a[key] is not None:
            v = _num(a[key], key)
        else:
            v = default
            not_given[key] = default
        out[prop] = int(v) if key in COUNTS else float(v)
    _check(kind, out)
    return out, not_given


def _bad(key, words):
    raise ToolError("invalid_input", f"{key}: {words}. Nothing was made.")


def _check(kind, v):
    """What FreeCAD cannot build from these sizes, said before it is made."""
    def pos(*props):
        for p in props:
            if v[p] <= 0:
                _bad(p[0].lower() + p[1:], f"above 0 mm — not {v[p]:g}")
    if kind == "box":
        pos("Length", "Width", "Height")
    elif kind == "cylinder":
        pos("Radius", "Height")
        if not 0 < v["Angle"] <= 360:
            _bad("angle", f"degrees, above 0 and at most 360 — not {v['Angle']:g}")
    elif kind == "sphere":
        pos("Radius")
    elif kind == "cone":
        pos("Height")
        if v["Radius1"] < 0 or v["Radius2"] < 0:
            _bad("radius1" if v["Radius1"] < 0 else "radius2", "0 (a point) or more, mm")
        if abs(v["Radius1"] - v["Radius2"]) < 1e-9:
            _bad("radius2", "not equal to radius1 — equal radii are kind \"cylinder\"")
    elif kind == "ellipsoid":
        pos("Radius1", "Radius2")
        if v["Radius3"] < 0:
            _bad("radius3", "0 (as radius2) or more, mm")
    elif kind == "torus":
        pos("Radius1", "Radius2")
        if v["Radius2"] >= v["Radius1"]:
            _bad("radius2", f"the tube's radius ({v['Radius2']:g}), under radius1, the ring's ({v['Radius1']:g}) — else the torus cuts through itself")
    elif kind == "prism":
        if v["Polygon"] < 3:
            _bad("polygon", f"3 or more sides — not {v['Polygon']}")
        pos("Circumradius", "Height")
    elif kind == "wedge":
        if not (v["Xmax"] > v["Xmin"] and v["Ymax"] > v["Ymin"] and v["Zmax"] > v["Zmin"] and v["X2max"] >= v["X2min"] and v["Z2max"] >= v["Z2min"]):
            _bad("wedge", "xmax above xmin, ymax above ymin, zmax above zmin; x2max not under x2min and z2max not under z2min "
                          "(equal: a ridge or a point). Front face xmin…xmax by zmin…zmax at ymin, rear face x2min…x2max by z2min…z2max at ymax")
    elif kind == "tube":
        pos("OuterRadius", "Height")
        if not 0 < v["InnerRadius"] < v["OuterRadius"]:
            _bad("innerRadius", f"the bore's radius, above 0 and under outerRadius ({v['OuterRadius']:g})")
