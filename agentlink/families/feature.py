# SPDX-License-Identifier: LGPL-2.1-or-later
# PartDesign features, one call each: pad, pocket, revolution, groove,
# hole, fillet, chamfer, draft, thickness, mirror and patterns, loft, pipe,
# datum planes; and the body's history — list, edit, remove, suppress.
# Faces and edges are named by where they are, not by index. A feature
# that fails is refused with FreeCAD's own error and nothing is kept.

import json
import re

import FreeCAD

from .. import runners
from . import pd_common as pc
from . import picks
from ..protocol import ToolError

GROUP = "feature"
INFO = "PartDesign features (pad, pocket, revolve, hole, fillet, chamfer, draft, shell, patterns, loft, pipe, datum planes) and the body's feature history."

# The tools themselves are data (agentlink/data/tools.json, run by
# agentlink/runners.py's steps runner): each entry has the tool's words, its
# checks with their refusals, the order of its steps and its answer. What is
# here is what those entries call by name: the family's finishing code and
# the small functions that are FreeCAD's API (docs/data-tools.md).

V = FreeCAD.Vector
KEYS = ("SideType", "Type", "Type2", "Length", "Length2", "Offset", "TaperAngle", "Midplane", "Reversed", "Angle", "Angle2", "Radius", "ChamferType", "Size", "Size2", "Value", "Join",
        "Occurrences", "TransformMode", "Factor", "Diameter", "Depth", "DepthType", "Threaded", "ModelThread", "ThreadType", "ThreadSize", "HoleCutType", "HoleCutDiameter", "HoleCutDepth",
        "Ruled", "Closed", "Mode", "Pitch", "Height", "Turns", "Suppressed", "Refine")


def has(o, p):
    return p in o.PropertiesList


def set_sides(f, side, length2=None):
    """A pad's or pocket's one | two | symmetric, after its Type is set.
    FreeCAD 1.1: SideType ("One side", "Two sides", "Symmetric") with a
    Type2 / Length2 for the second side; before it, Midplane and Type
    TwoLengths (1.1 warns when Midplane is set, and keeps "?TwoLengths" only
    to read old files). False where this FreeCAD has no two sides for the
    feature's Type (the entry refuses), True otherwise."""
    if side in (None, "one"):
        return True
    if has(f, "SideType"):
        # Type2 and Length2 stay FreeCAD's own defaults unless the call gives
        # length2 (27 Nov: the tool sets no value of its own; the answer's
        # stored gives what FreeCAD holds).
        f.SideType = {"two": "Two sides", "symmetric": "Symmetric"}[side]
    elif side == "symmetric":
        f.Midplane = True
    elif f.Type != "Length":
        return False
    else:
        f.Type = "TwoLengths"
    if side == "two" and length2 is not None:
        f.Length2 = float(length2)
    return True


def thread_key(name):
    """(8.0, 1.0) of "M8x1", "M8x1.0" or "m8 x 1"; (5.0, None) of "M5";
    None of what is not a metric designation."""
    m = re.match(r"^\s*[Mm]\s*(\d+(?:\.\d+)?)(?:\s*[xX×]\s*(\d+(?:\.\d+)?))?\s*$", str(name))
    return (float(m.group(1)), float(m.group(2)) if m.group(2) else None) if m else None


def thread_pick(sizes, thread, coarse):
    """The designation in sizes that thread names: the same text, else the
    same diameter and pitch (FreeCAD 1.1 writes "M5x0.8", "M8x1.0"); a
    diameter alone picks the coarse one."""
    if thread in sizes:
        return thread
    want = thread_key(thread)
    if want is None:
        return None
    for z in sizes:
        k = thread_key(z)
        if k is None or abs(k[0] - want[0]) > 1e-9:
            continue
        if want[1] is None:
            if coarse:
                return z
        elif k[1] is not None and abs(k[1] - want[1]) <= 1e-9:
            return z
    return None


def hole_spots(sk, f):
    """How many holes the sketch gives: FreeCAD drills at every circle and
    arc that is not construction geometry, and (1.1, by the Hole's
    BaseProfileType: 1 points, 2 circles, 4 arcs) at every sketch point."""
    mask = int(getattr(f, "BaseProfileType", 6))
    n = 0
    for i, g in enumerate(sk.Geometry):
        try:
            if sk.getConstruction(i):
                continue
        except Exception:
            pass
        t = type(g).__name__
        if (t == "Circle" and mask & 2) or (t == "ArcOfCircle" and mask & 4) or (t == "Point" and mask & 1):
            n += 1
    return n, bool(mask & 1)


def _axis_line(ref):
    """(base, direction) of a pattern's Axis or Direction link, in the body's
    frame, as FreeCAD reads it (FeaturePolarPattern.cpp,
    FeatureLinearPattern.cpp): an origin or datum line by its Placement (its
    x), a sketch's H_Axis, V_Axis or N_Axis by the sketch's Placement, a
    straight edge of a shape. None when it is none of these."""
    V = FreeCAD.Vector
    try:
        obj, subs = ref if isinstance(ref, (list, tuple)) else (ref, [""])
        sub = (subs[0] if isinstance(subs, (list, tuple)) and subs else subs) or ""
        pl = obj.Placement
        t = str(getattr(obj, "TypeId", ""))
        if t.startswith("Sketcher::"):
            d = {"H_Axis": V(1, 0, 0), "V_Axis": V(0, 1, 0), "N_Axis": V(0, 0, 1)}.get(sub)
            if d is not None:
                return pl.Base, pl.Rotation.multVec(d)
        if t in ("App::Line", "PartDesign::Line") and not sub:
            return pl.Base, pl.Rotation.multVec(V(1, 0, 0))
        if sub.startswith("Edge"):
            e = obj.Shape.getElement(sub)
            if type(e.Curve).__name__ in ("Line", "LineSegment"):
                p0, p1 = e.Vertexes[0].Point, e.Vertexes[-1].Point
                return p0, (p1 - p0)
    except Exception:  # noqa: BLE001 - not read
        return None
    return None


def pattern_copies(f):
    """The Placements FreeCAD puts the original at for each copy of a
    PolarPattern or LinearPattern (the original first is left out), as its
    getTransformations works them out (FreeCAD 1.1 sources), with the second
    direction as a grid; None when they are not read (another axis kind).""" 
    V = FreeCAD.Vector
    n = int(getattr(f, "Occurrences", 1) or 1)
    t = str(getattr(f, "TypeId", ""))
    if n < 2 and not (t == "PartDesign::LinearPattern" and int(getattr(f, "Occurrences2", 1) or 1) > 1):
        return []
    rev = -1.0 if getattr(f, "Reversed", False) else 1.0
    mode = str(getattr(f, "Mode", "Extent"))
    if t == "PartDesign::PolarPattern":
        line = _axis_line(getattr(f, "Axis", None))
        if line is None:
            return None
        base, d = line
        ang = float(getattr(f.Angle, "Value", f.Angle))
        if mode == "Spacing":
            step = float(getattr(f.Offset, "Value", f.Offset))
        else:
            step = 360.0 / n if abs(ang - 360.0) < 1e-9 else ang / (n - 1)
        out = []
        for k in range(1, n):
            rot = FreeCAD.Rotation(d, rev * step * k)
            out.append(FreeCAD.Placement(base - rot.multVec(base), rot))
        return out
    if t == "PartDesign::LinearPattern":
        def axis(dir_prop, n_k, mode_k, length_k, offset_k, rev_k):
            if n_k < 2:
                return V(0, 0, 0), 0.0
            line = _axis_line(getattr(f, dir_prop, None))
            if line is None:
                return None
            d = V(line[1])
            if d.Length < 1e-12:
                return None
            d.normalize()
            md = str(getattr(f, mode_k, "Extent"))
            L, O = getattr(f, length_k), getattr(f, offset_k)
            step = float(getattr(O, "Value", O)) if md == "Spacing" else float(getattr(L, "Value", L)) / (n_k - 1)
            return d, (-1.0 if getattr(f, rev_k, False) else 1.0) * step

        n2 = int(getattr(f, "Occurrences2", 1) or 1)
        one = axis("Direction", n, "Mode", "Length", "Offset", "Reversed") if n > 1 else (V(0, 0, 0), 0.0)
        two = axis("Direction2", n2, "Mode2", "Length2", "Offset2", "Reversed2") if n2 > 1 else (V(0, 0, 0), 0.0)
        if one is None or two is None:
            return None
        (d1, s1), (d2, s2) = one, two
        # FreeCAD 1.1's second direction: every place of the first times
        # every place of the second (a grid), the original at (0, 0).
        return [FreeCAD.Placement(d1 * (s1 * i) + d2 * (s2 * j), FreeCAD.Rotation())
                for j in range(n2) for i in range(max(n, 1)) if (i, j) != (0, 0)]
    return None


def lead(out, key):
    """Move key to the front of the dict out, in place (the plain sentence
    first: owner, 25 Nov). Nothing when key is not there."""
    if key not in out:
        return
    rest = [(k, out.pop(k)) for k in list(out) if k != key]
    keep = [(k, out.pop(k)) for k in list(out)]
    head = [kv for kv in rest if kv[0] in ("feature", "type")]
    out.update(head + keep + [kv for kv in rest if kv[0] not in ("feature", "type")])


def _box_words(bb):
    r = lambda v: f"{round(v, 2) + 0.0:g}"
    return f"x {r(bb.XMin)}..{r(bb.XMax)}, y {r(bb.YMin)}..{r(bb.YMax)}, z {r(bb.ZMin)}..{r(bb.ZMax)}"


def tools_before(others):
    """[(label, volume, box words)] of a boolean's tool bodies, read before the call."""
    out = []
    for o in others:
        try:
            sh = o.Shape
            out.append((o.Label, float(sh.Volume), _box_words(sh.BoundBox)))
        except Exception:  # noqa: BLE001 - one tool not read
            continue
    return out


def cut_share(label, op, tools, out, box_before=None):
    """s1129c QA fix 3: one sentence when a Cut removed less than its tools'
    volume (a tool half outside the body), from the measured volumes and boxes.
    None when it removed all of it, or for Fuse and Common."""
    try:
        if op != "Cut" or not tools or out.get("volumeChange") is None:
            return None
        tv = sum(v for _l, v, _b in tools)
        removed = -float(out["volumeChange"])
        if tv <= 0.01 or removed >= tv - max(0.01, 1e-6 * tv):
            return None
        where = "; ".join(f"{lab} at {b}" for lab, _v, b in tools)
        body = f"; the body before was at {box_before}" if box_before else ""
        r = lambda v: f"{round(v, 2) + 0.0:g}"
        return f"{label} removed {r(max(removed, 0.0))} of the tools' {r(tv)} mm³: {where}{body}."
    except Exception:  # noqa: BLE001 - a reading only
        return None


def copies_words(label, copies, old, subtractive, most=3):
    """One sentence for copies that changed nothing: where the first copies
    are, and the body before. Added material inside the body adds nothing; a
    cut outside it removes nothing (both measured by the caller)."""
    shown = "; ".join(_box_words(c.BoundBox) for c in copies[:most])
    more = f" (and {len(copies) - most} more)" if len(copies) > most else ""
    where = "outside the body" if subtractive else "inside the body"
    return (f"{label} changed nothing: its copies are at {shown}{more}, all {where} before it "
            f"({_box_words(old.BoundBox)}).")


def idle_copies_words(k, n, idle, old, subtractive, most=3):
    """One sentence for a pattern where some copies changed nothing (s1130a
    QA 5.6): how many of how many, where they are, and the body before."""
    shown = "; ".join(_box_words(c.BoundBox) for c in idle[:most])
    more = f" (and {len(idle) - most} more)" if len(idle) > most else ""
    where = "outside the body" if subtractive else "inside the body"
    return (f"{k} of {n} copies changed nothing: they are at {shown}{more}, {where} before it "
            f"({_box_words(old.BoundBox)}).")


def own_solid_words(feat, out, tol=0.01):
    """s1130a QA 5.6, for a PartDesign primitive: noChange when it changed
    no volume (its own solid and the body before, measured), or partialCut
    when a subtractive one removed less than its own solid's volume. {}
    otherwise, or when not read. Boxes in the body's own frame, as the
    pattern facts."""
    try:
        kind = str(getattr(feat, "TypeId", "")).split("::")[-1]
        sub = kind.startswith("Subtractive")
        if kind.replace("Additive", "").replace("Subtractive", "") not in PRIMITIVE_KINDS:
            return {}
        if not kind.startswith(("Additive", "Subtractive")):
            return {}
        base = getattr(feat, "BaseFeature", None)
        old = base.Shape if base is not None else None
        if old is None or old.isNull() or not old.Solids:
            return {}
        mine = own_solid(feat)
        vc = float(out.get("volumeChange"))
        r = lambda v: f"{round(v, 2) + 0.0:g}"
        if abs(vc) <= tol:
            where = "outside the body" if sub else "inside the body"
            return {"noChange": f"{feat.Label} changed nothing: its own solid is at {_box_words(mine.BoundBox)}, "
                                f"{where} before it ({_box_words(old.BoundBox)})."}
        tv = float(mine.Volume)
        if sub and -vc < tv - max(tol, 1e-6 * tv):
            return {"partialCut": f"{feat.Label} removed {r(-vc)} of its own solid's {r(tv)} mm³: the solid is at "
                                  f"{_box_words(mine.BoundBox)}; the body before was at {_box_words(old.BoundBox)}."}
        return {}
    except Exception:  # noqa: BLE001 - a reading only
        return {}


def original_removed(f, tools):
    """The volume the pattern's originals removed from the body before each
    of them (own solid against its BaseFeature), summed; None when not read."""
    try:
        total = 0.0
        for o, t in zip([o for o in f.Originals if not o.AddSubShape.isNull()], tools):
            b = getattr(o, "BaseFeature", None)
            sh = b.Shape if b is not None else None
            if sh is None or sh.isNull():
                return None
            total += float(t.common(sh).Volume)
        return total
    except Exception:  # noqa: BLE001 - a reading only
        return None


PRIMITIVE_KINDS = ("Box", "Cylinder", "Sphere", "Cone", "Ellipsoid", "Torus", "Prism", "Wedge")


def own_solid(o):
    """A feature's own solid (AddSubShape) where FreeCAD puts it in the body.
    A PartDesign primitive keeps its AddSubShape at the origin and its place in
    its Placement (checked on FreeCAD 1.1.3, 30 Nov: a SubtractiveCylinder at
    x 20 had AddSubShape x -2.5..2.5; s1130a QA 5.2); sketch-based features
    have it in place."""
    sh = o.AddSubShape
    kind = str(getattr(o, "TypeId", "")).split("::")[-1]
    if kind.startswith(("Additive", "Subtractive")) and kind.replace("Additive", "").replace("Subtractive", "") in PRIMITIVE_KINDS:
        sh = sh.copy()
        sh.Placement = o.Placement.multiply(sh.Placement)
    return sh


def pattern_facts(b, f, tol=0.01):
    """{copies: { count, occurrences, volumeEach: [mm³ each copy alone], material: removed | added }, copiesChanging, pairsSharingVolume} for a PolarPattern or LinearPattern of features (s1127f QA:
    8 copies of a hole cut less than 8 holes, and nothing said so): each
    copy is the originals' own solids (AddSubShape) placed as FreeCAD places
    them; measured against the body before the pattern (its BaseFeature):
    how many copies change it, the volume each takes alone, and how many
    pairs of occurrences share volume. {} when not measured."""
    try:
        base = getattr(f, "BaseFeature", None)
        old = base.Shape if base is not None else None
        tools = [own_solid(o) for o in (getattr(f, "Originals", None) or []) if not o.AddSubShape.isNull()]
        places = pattern_copies(f)
        if old is None or old.isNull() or not tools or places is None or not places:
            return {}
        import Part

        tool = tools[0] if len(tools) == 1 else Part.makeCompound(tools)
        subtractive = any(str(getattr(o, "TypeId", "")).split("::")[-1].startswith(("Pocket", "Groove", "Hole", "Subtractive")) for o in f.Originals)
        each = []
        shapes = [tool]
        for pl in places:
            c = tool.copy()
            c.Placement = pl.multiply(c.Placement)
            shapes.append(c)
            v = c.common(old).Volume if subtractive else c.cut(old).Volume
            each.append(v)
        changed = sum(1 for v in each if v > tol)
        pairs = 0
        shared = None
        for i in range(len(shapes)):
            for j in range(i + 1, len(shapes)):
                try:
                    both = shapes[i].common(shapes[j])
                    if both.Volume > tol:
                        pairs += 1
                        bb = both.BoundBox
                        if shared is None:
                            shared = bb
                        else:
                            shared.add(bb)
                except Exception:  # noqa: BLE001 - one pair not read
                    continue
        vols = sorted({round(v, 2) for v in each})
        copies = {"count": len(places), "occurrences": len(places) + 1, "volumeEach": vols, "material": "removed" if subtractive else "added"}
        out = {"copies": copies, "copiesChanging": changed, "pairsSharingVolume": pairs}
        if subtractive:
            # s1201a QA fix 3: copies that removed less than their own solid
            # (a hole copy over the plate's edge) were said only as volumeEach.
            # QA s1201b fix 9: against what the originals themselves removed
            # (a through-all hole's own solid is far longer than the plate).
            own = original_removed(f, tools)
            part = [v for v in each if tol < v < own - max(tol, 1e-6 * own)] if own is not None else []
            if part and own > tol:
                r = lambda v: f"{round(v, 2) + 0.0:g}"  # noqa: E731
                lo, hi = min(part), max(part)
                out["copiesPartial"] = (f"{len(part)} of {len(places)} copies removed less than the original's {r(own)} mm³: "
                                        f"{r(lo)}" + (f" to {r(hi)}" if hi - lo > tol else "") + " mm³ each.")
        if 0 < changed < len(places):
            # s1130a QA 5.6: "copiesChanging 2" of 4 was said only as a key.
            idle = [shapes[i + 1] for i, v in enumerate(each) if v <= tol]
            out["copiesIdle"] = idle_copies_words(len(idle), len(places), idle, old, subtractive)
        if changed == 0:
            # s1129b QA fix 1: a pattern that changed nothing said only
            # "copiesChanging 0"; where its copies are, against the body before.
            out["noChange"] = copies_words(f.Label, shapes[1:], old, subtractive)
        if pairs:
            # Where the shared volume lies, and of how many pairs (s1129a QA fix 9:
            # a count alone; the 8 copies of a centre hole overlapped, and the model
            # did not see it).
            n = len(shapes)
            out["pairsOf"] = n * (n - 1) // 2
            out["sharedBox"] = {ax: [round(lo, 2) + 0.0, round(hi, 2) + 0.0] for ax, lo, hi in
                                (("x", shared.XMin, shared.XMax), ("y", shared.YMin, shared.YMax), ("z", shared.ZMin, shared.ZMax))}
        return out
    except Exception:  # noqa: BLE001 - a reading only
        return {}


def mirror_facts(b, f, out, tol=0.01):
    """For a Mirrored that changed no volume (s1129b QA fix 1: a copy that
    fell inside the plate said only "volumeChange 0"): noChange, one
    sentence with where the mirrored copy is and the body before. The copy
    is the originals' own solids (AddSubShape) mirrored across the
    MirrorPlane, as FreeCAD mirrors them; {} when the plane or the solids
    are not read, or when the volume changed."""
    try:
        if abs(float(out.get("volumeChange", 1.0))) > tol:
            return {}
        base_f = getattr(f, "BaseFeature", None)
        old = base_f.Shape if base_f is not None else None
        tools = [own_solid(o) for o in (getattr(f, "Originals", None) or []) if not o.AddSubShape.isNull()]
        link = getattr(f, "MirrorPlane", None)
        if old is None or old.isNull() or not tools or not link:
            return {}
        obj, subs = link[0], [x for x in (link[1] or []) if x]  # an origin plane's subs can be [''] (s1130a QA 5.2)
        V = FreeCAD.Vector
        if subs and str(subs[0]).startswith("Face"):
            face = obj.Shape.getElement(subs[0])
            u0, u1, v0, v1 = face.ParameterRange
            pt, n = face.valueAt((u0 + u1) / 2, (v0 + v1) / 2), face.normalAt((u0 + u1) / 2, (v0 + v1) / 2)
        elif str(getattr(obj, "TypeId", "")) in ("App::Plane", "PartDesign::Plane") and not subs:
            pl = obj.Placement
            pt, n = pl.Base, pl.Rotation.multVec(V(0, 0, 1))
        else:
            return {}
        import Part

        tool = tools[0] if len(tools) == 1 else Part.makeCompound(tools)
        copy = tool.mirror(pt, n)
        subtractive = any(str(getattr(o, "TypeId", "")).split("::")[-1].startswith(("Pocket", "Groove", "Hole", "Subtractive")) for o in f.Originals)
        return {"noChange": copies_words(f.Label, [copy], old, subtractive)}
    except Exception:  # noqa: BLE001 - a reading only
        return {}


def hole_size_facts(a, f, sk):
    """{diameterNotSet, circles} for pd_hole's answer (s1127e QA, H6): the
    given diameter that was not set, and the circles of the sketch whose size
    is not the Hole's Diameter. With thread, this tool sets ThreadSize and
    not Diameter, and FreeCAD sets Diameter from the thread size
    (FeatureHole: the tap drill when Threaded, else the clearance size).
    FreeCAD's Hole drills its own Diameter at each circle's centre, whatever
    the circle's radius. {} when there is nothing to say."""
    out = {}
    try:
        dia = float(getattr(f.Diameter, "Value", f.Diameter))
    except Exception:  # noqa: BLE001
        return out
    d = a.get("diameter") if hasattr(a, "get") else None
    if a.get("thread") and isinstance(d, (int, float)) and not isinstance(d, bool) and abs(float(d) - dia) > 1e-9:
        size = str(getattr(f, "ThreadSize", ""))
        out["diameterNotSet"] = {"given": float(d), "threadSize": size, "diameter": pc.rl.n2(dia), "diameterFrom": "tapDrill" if getattr(f, "Threaded", False) else "clearance"}
    sizes = []
    try:
        for i, g in enumerate(sk.Geometry):
            try:
                if sk.getConstruction(i):
                    continue
            except Exception:  # noqa: BLE001
                pass
            if type(g).__name__ in ("Circle", "ArcOfCircle"):
                w = pc.rl.n2(2 * float(g.Radius))
                if abs(2 * float(g.Radius) - dia) > 1e-6 and w not in sizes:
                    sizes.append(w)
    except Exception:  # noqa: BLE001 - not read: not said
        sizes = []
    if sizes:
        out["circles"] = {"diameters": sizes, "holeDiameter": pc.rl.n2(dia)}
    return out


def key_values(f):
    """A feature's key values as feature_list shows them: each of KEYS it
    has, left out where it says nothing (a false flag, a second length of a
    one-sided pad, a pattern's step outside Spacing mode), its profile, its
    originals, a dress-up's edges or faces, and what is bound to what."""
    out = {}
    for k in KEYS:
        if has(f, k):
            try:
                v = getattr(f, k)
            except Exception:
                continue
            v = picks.num_json(v)
            if k in ("Suppressed", "Refine", "Midplane", "Reversed", "Threaded", "ModelThread", "Ruled", "Closed", "TaperAngle") and not v:
                continue
            if k in ("Length2", "Type2") and not (has(f, "SideType") and f.SideType == "Two sides"):
                continue
            if k == "Angle2" and not (has(f, "Type") and f.Type == "TwoAngles"):
                continue
            if k == "Size2" and not (has(f, "ChamferType") and f.ChamferType == "Two distances"):
                continue
            if k == "Offset" and (not v if not has(f, "Occurrences") else getattr(f, "Mode", None) != "Spacing"):
                # a pad's offset from its up-to face (0: none); a pattern's step, used in Spacing mode only
                continue
            if k == "TransformMode" and v == "Features":
                continue
            out[k[0].lower() + k[1:]] = v
    for k in ("Profile",):
        if has(f, k) and getattr(f, k):
            p = getattr(f, k)
            out["profile"] = (p[0] if isinstance(p, tuple) else p).Label
    if has(f, "Originals") and f.Originals:
        out["originals"] = [o.Label for o in f.Originals]
    if has(f, "Base") and f.isDerivedFrom("PartDesign::DressUp") and f.Base:
        out["on"] = list(f.Base[1])
    bound = {p.lstrip("."): e for p, e in getattr(f, "ExpressionEngine", [])}
    if bound:
        out["bound"] = bound
    return out


def own_keys(f):
    """The key properties f has, as a refusal lists them."""
    return ", ".join(k for k in KEYS if has(f, k))


def version():
    """This FreeCAD's version, "1.1.3"."""
    return ".".join(FreeCAD.Version()[:3])


def solid_tip(b):
    """The body's tip when it has a solid (None for an empty body, or one
    whose tip has no shape yet)."""
    tip = b.Tip
    return tip if (tip is not None and not tip.Shape.isNull() and tip.Shape.Solids) else None


def profile_sketch(f):
    """The sketch a feature is built on: its Profile, which FreeCAD keeps as
    the sketch or as (sketch, [sub-elements]). None when it has none."""
    prof = getattr(f, "Profile", None)
    return (prof[0] if isinstance(prof, tuple) else prof) if prof else None


def users_of(f, b):
    """The labels of what refers to f by a property of its own: a sketch on
    its face, a fillet of its edges, a pattern of it. The feature after it
    (whose BaseFeature it is) does not: the body re-links that itself. Each
    once: InList repeats an object per link."""
    return list(dict.fromkeys(o.Label for o in f.InList if o != b and o.TypeId != "PartDesign::Body" and pc.uses(o, f)))


def multi_steps(b):
    """{ step's name: its MultiTransform's label }: a MultiTransform's steps
    sit in the body after it, as FreeCAD keeps them."""
    out = {}
    for o in b.Group:
        if o.TypeId == "PartDesign::MultiTransform":
            out.update({t.Name: o.Label for t in o.Transformations})
    return out


def whole_mode(f):
    """FreeCAD 1.1's own whole-body mode of a Transformed feature
    (TransformMode: "Features" | "Whole shape"; "body" for a release that
    words it so), or None where it has none."""
    if "TransformMode" not in f.PropertiesList:
        return None
    try:
        modes = list(f.getEnumerationsOfProperty("TransformMode") or [])
    except Exception:
        modes = []
    return next((m for m in modes if "whole" in m.lower()), None) or next((m for m in modes if "body" in m.lower()), None)


def whole_body(f, b, prior):
    """The whole body transformed by the new feature f: FreeCAD's own mode
    where it has it, else every additive and subtractive feature up to
    prior (the tip before f, which the body is read up to: the tip is put
    back on f whatever happens) as the originals. What was used, as a record
    ({ transformMode } or { features: [labels] });
    None when the body has no such feature."""
    b.Tip = prior
    try:
        pick = whole_mode(f)
        if pick:
            f.TransformMode = pick
            return {"transformMode": pick}
        feats = [o for o in pc.solid_features(b, upto=None) if o is not f and o.isDerivedFrom("PartDesign::FeatureAddSub")]
        if not feats:
            return None
        f.Originals = feats
        return {"features": [o.Label for o in feats]}
    finally:
        b.Tip = f


# ---- pd_pipe: the path as edges of any object, and a tube sketch made for it -------------------

PIPE_MODES = ("Standard", "Fixed", "Frenet", "Auxiliary", "Binormal")
PIPE_TRANSITIONS = ("Transformed", "Right corner", "Round corner")
EDGE_RE = re.compile(r"^Edge([1-9][0-9]*)$")


def pipe_path(doc, b, ref, edges, sk=None):
    """The path of a pd_pipe: (object, [edge names] in the order they join,
    the start point and the direction there, in the object's own shape).
    ref: a sketch of the body first (its refusals as before), else any
    object with edges (a SubShapeBinder of a skeleton, a Draft wire).
    edges: None for all its edges, else names ("Edge3") joined end to end."""
    try:
        o = pc.sketch_of(doc, ref, b)
    except ToolError as e:
        o = picks.named(doc, ref) if isinstance(ref, str) else None
        if o is None or not getattr(getattr(o, "Shape", None), "Edges", None):
            if o is not None:
                raise ToolError("invalid_input", f"path: {o.Label} has no edges: give a sketch, a pd_binder of a skeleton, or a wire.") from None
            raise e
    if sk is not None and o is sk:
        raise ToolError("invalid_input", "path: not the sketch given in sketch — the sketch is swept along the path's edges.")
    all_edges = list(o.Shape.Edges)
    if not all_edges:
        raise ToolError("invalid_input", f"path: {o.Label} has no edges (construction geometry does not count): sketch_add a line, arc or polyline.")
    if edges is None:
        names = [f"Edge{i + 1}" for i in range(len(all_edges))]
    else:
        names = [edges] if isinstance(edges, str) else edges
        if not isinstance(names, list) or not names or not all(isinstance(n, str) for n in names):
            raise ToolError("invalid_input", f"edges: [\"Edge3\"] — names of edges of {o.Label}, joined end to end; shape_query {{ body: \"{o.Label}\", kind: \"edge\" }} lists them.")
        for n in names:
            m = EDGE_RE.match(n)
            if not m or int(m.group(1)) > len(all_edges):
                raise ToolError("not_found", f"edges: {n!r} is not an edge of {o.Label} (Edge1 … Edge{len(all_edges)}): shape_query {{ body: \"{o.Label}\", kind: \"edge\" }} lists them.")
        if len(set(names)) != len(names):
            raise ToolError("invalid_input", "edges: each edge once.")
    if edges is not None:
        names, start, tangent, flip = chain_edges(o.Shape, names, o.Label)
        return o, names, start, tangent, flip
    # All its edges, as FreeCAD's Pipe takes them (it joins them itself): the
    # start read from the chain they make, else from the first edge.
    try:
        _, start, tangent, flip = chain_edges(o.Shape, names, o.Label)
    except ToolError:
        e = all_edges[0]
        start, tangent, flip = e.Vertexes[0].Point, edge_tangent(e, False), False
    return o, names, start, tangent, flip


def chain_edges(shape, names, label, tol=1e-4):
    """The edges in the order they join end to end: (names, the start point,
    the direction there, whether the first edge runs backwards). Refused
    when they do not make one chain."""
    def ends(n):
        e = shape.getElement(n)
        vs = e.Vertexes
        return vs[0].Point, vs[-1].Point, e

    pts = {n: ends(n) for n in names}
    if len(names) == 1:
        a, z, e = pts[names[0]]
        return names, a, edge_tangent(e, False), False

    def near(p, q):
        return (p - q).Length < tol

    def links(n):
        return sum(1 for m in names if m != n for p in pts[n][:2] for q in pts[m][:2] if near(p, q))

    # The chain starts at an edge with a free end (or anywhere for a closed loop).
    first = next((n for n in names if links(n) < 2), names[0])
    left = [n for n in names if n != first]
    a, z, e = pts[first]
    # The free end is the start: when the first edge's own start joins the next edge, it runs backwards.
    free_a = not any(near(a, q) for m in left for q in pts[m][:2])
    free_z = not any(near(z, q) for m in left for q in pts[m][:2])
    flip = not free_a and free_z
    order, end = [first], (a if flip else z)
    while left:
        nxt = next((m for m in left if near(pts[m][0], end) or near(pts[m][1], end)), None)
        if nxt is None:
            raise ToolError("invalid_input", f"edges: {', '.join(names)} of {label} do not join end to end ({', '.join(left)} not reached from {order[-1]}): give edges that make one chain, in any order.")
        end = pts[nxt][1] if near(pts[nxt][0], end) else pts[nxt][0]
        order.append(nxt)
        left.remove(nxt)
    start = z if flip else a
    return order, start, edge_tangent(e, flip), flip


def edge_tangent(e, backwards):
    """The unit direction an edge leaves its start with (its end, backwards)."""
    try:
        t = e.tangentAt(e.LastParameter if backwards else e.FirstParameter)
    except Exception:
        vs = e.Vertexes
        t = vs[-1].Point - vs[0].Point
    if backwards:
        t = t * -1.0
    return t.normalize() if t.Length > 1e-12 else t


def tube_spec(spec):
    """sketch { circle: { d, wall } }: (d, wall) as numbers or expression
    text; wall None for a solid rod."""
    c = spec.get("circle") if isinstance(spec, dict) else None
    if not isinstance(c, dict) or set(spec) - {"circle"} or set(c) - {"d", "wall"} or "d" not in c:
        raise ToolError("invalid_input", "sketch: a sketch's name, or { circle: { d: 28.6, wall: 0.9 } } (mm or an expression such as \"Geo.tt_od\") — a tube square to the path at its start; leave wall out for a rod.")
    d, wall = c["d"], c.get("wall")
    for k, v in (("d", d), ("wall", wall)):
        if v is None:
            continue
        if isinstance(v, bool) or not isinstance(v, (int, float, str)) or (isinstance(v, str) and not v.strip()):
            raise ToolError("invalid_input", f"sketch.circle.{k}: mm, or an expression (\"Geo.tt_od\").")
        if isinstance(v, (int, float)) and v <= 0:
            raise ToolError("invalid_input", f"sketch.circle.{k}: more than 0 mm.")
    if isinstance(d, (int, float)) and isinstance(wall, (int, float)) and 2 * wall >= d:
        raise ToolError("invalid_input", f"sketch.circle.wall: less than half of d ({d / 2:g} mm) — a wall of {wall:g} mm leaves no bore.")
    return d, wall


def path_closed(path, names, tol=1e-4):
    """Whether a pd_pipe's path closes on itself (a ring, a circle for a
    rim): one closed edge, or edges whose every end meets another's."""
    try:
        es = [path.Shape.getElement(n) for n in names]
    except Exception:  # noqa: BLE001
        return False
    if len(es) == 1:
        e = es[0]
        try:
            if e.isClosed():
                return True
        except Exception:  # noqa: BLE001
            pass
        vs = e.Vertexes
        return len(vs) == 1 or (len(vs) > 1 and (vs[0].Point - vs[-1].Point).Length < tol)
    ends = []
    for e in es:
        vs = e.Vertexes
        if not vs:
            return False
        ends += [vs[0].Point, vs[-1].Point]
    return all(sum(1 for j, q in enumerate(ends) if j != i and (p - q).Length < tol) >= 1 for i, p in enumerate(ends))


CLOSED_TUBE = ("sketch: this tool refuses a tube (circle with wall) on a closed path ({path}: {edges}). On FreeCAD 1.1 the Pipe made a solid ring there, with no bore "
               "(measured 21 Nov). Nothing was made. These calls are taken on the same path: pd_pipe {{ sketch: {{ circle: {{ d: {d} }} }} }}, "
               "and pd_pipe {{ sketch: {{ circle: {{ d: {bore} }} }}, subtractive: true }}.")


def closed_tube_words(path, names, spec):
    d, wall = spec
    bore = (f"{d - 2 * wall:g}" if isinstance(d, (int, float)) and isinstance(wall, (int, float)) else f"\"({d if isinstance(d, str) else f'{d:g} mm'}) - 2 * ({wall if isinstance(wall, str) else f'{wall:g} mm'})\"")
    return CLOSED_TUBE.format(path=path.Label, edges=", ".join(names), d=d if isinstance(d, (int, float)) else json.dumps(d), bore=bore)


def to_body(b, o, p, direction=False):
    """A point (or direction) of o's shape in the body's coordinates."""
    if b.hasObject(o):
        return p
    try:
        outer = o.getGlobalPlacement().multiply(o.Placement.inverse())
        inner = b.getGlobalPlacement().inverse()
    except Exception:
        outer, inner = FreeCAD.Placement(), b.Placement.inverse()
    if direction:
        return inner.Rotation.multVec(outer.Rotation.multVec(p))
    return inner.multVec(outer.multVec(p))


def tube_profile(s, b, spec, path, names, start, tangent, flip):
    """A sketch in the body square to the path at its start, with the tube's
    two circles (one for a rod): attached to the path's first edge
    (NormalToEdge) when the path is in the body, so it follows the
    skeleton; else placed there. The circles' diameters are named
    constraints (od, id) bound to the expressions given. (sketch, how it
    is held)."""
    import Part
    import Sketcher

    d, wall = spec
    sk = b.newObject("Sketcher::SketchObject", "TubeProfile")
    sk.Label = s.unique(f"{path.Label} tube")
    p0, t0 = to_body(b, path, start), to_body(b, path, tangent, True)
    held = {"placed": "squareToPathStart"}
    if b.hasObject(path):
        try:
            setattr(sk, pc.support_prop(sk), [(path, names[0])])
            sk.MapMode = "NormalToEdge"
            sk.MapPathParameter = 1.0 if flip else 0.0
            held = {"attachedTo": f"{path.Label}.{names[0]}", "mapMode": "NormalToEdge"}
        except Exception:
            setattr(sk, pc.support_prop(sk), None)
            sk.MapMode = "Deactivated"
    if sk.MapMode == "Deactivated":
        sk.Placement = FreeCAD.Placement(p0, FreeCAD.Rotation(V(0, 0, 1), t0))
    num = lambda v, dflt: float(v) if isinstance(v, (int, float)) else dflt  # noqa: E731
    od = num(d, 10.0)
    idia = od - 2 * wall if isinstance(wall, (int, float)) and isinstance(d, (int, float)) else (od * 0.8 if wall is not None else None)
    rows = [("od", od)] + ([("id", idia)] if wall is not None else [])
    # A number beside an expression keeps its unit: FreeCAD refuses mm minus a plain number.
    mm = lambda v: v if isinstance(v, str) else f"{v:g} mm"  # noqa: E731
    for cname, dia in rows:
        g = sk.addGeometry(Part.Circle(V(0, 0, 0), V(0, 0, 1), dia / 2.0), False)
        sk.addConstraint(Sketcher.Constraint("Coincident", g, 3, -1, 1))
        c = sk.addConstraint(Sketcher.Constraint("Diameter", g, dia))
        sk.renameConstraint(c, cname)
        if cname == "od" and isinstance(d, str):
            sk.setExpression(f"Constraints.{cname}", d)
        if cname == "id" and (isinstance(d, str) or isinstance(wall, str)):
            sk.setExpression(f"Constraints.{cname}", f"({mm(d)}) - 2 * ({mm(wall)})")
    return sk, held


def pipe_options(f, a):
    """mode and transition passed to FreeCAD's Pipe (its own words)."""
    for key, prop, allowed in (("mode", "Mode", PIPE_MODES), ("transition", "Transition", PIPE_TRANSITIONS)):
        v = a.get(key)
        if v is None:
            continue
        if v not in allowed:
            raise ToolError("invalid_input", f"{key} {v!r}: one of {', '.join(allowed)}.")
        setattr(f, prop, v)
    # Refine is set only when the call gives it: left out, the Pipe keeps
    # the value FreeCAD gave it (27 Nov: FreeCAD's defaults everywhere).
    if a.get("refine") is not None and "Refine" in (getattr(f, "PropertiesList", None) or ()):
        f.Refine = bool(a.get("refine"))


def fit_word(f):
    """FreeCAD's own word for the Hole's stored ThreadFit ("Medium"), read
    from the feature: the value FreeCAD keeps, not the fit input's word."""
    return str(getattr(f, "ThreadFit", ""))


def thread_change(b, f):
    """The volume of body b with Hole f's modelled thread less its volume
    without it, mm³, as measured: ModelThread is set false, the document
    recomputed and the volume read; then ModelThread is set true again and
    the document recomputed. None when it was not measured."""
    try:
        if not bool(getattr(f, "ModelThread", False)):
            return None
        doc = f.Document
        with_thread = pc.volume(b)
        f.ModelThread = False
        try:
            doc.recompute()
            without = pc.volume(b)
        finally:
            f.ModelThread = True
            doc.recompute()
        return round(with_thread - without, 2) + 0.0
    except Exception:  # noqa: BLE001 - not measured: not said
        return None


def rev_axis(f):
    """A revolution's or groove's axis in the world: { along, at }. FreeCAD
    keeps it in Base and Axis, in the body's frame; the body's placement
    takes it to the world. The material turns right-handed about Axis
    (OCC's revolve). None when it is not read."""
    from .. import orient

    try:
        G = f.getGlobalPlacement().multiply(f.Placement.inverse())
        at = G.multVec(f.Base)
        d = G.Rotation.multVec(f.Axis)
        return {"along": orient.axis_word((d.x, d.y, d.z)), "at": [round(c, 2) + 0.0 for c in (at.x, at.y, at.z)]}
    except Exception:  # noqa: BLE001 - a reading only
        return None


def tools(session):
    s = session
    doc = lambda: s.doc  # noqa: E731

    def new(b, kind, label):
        """A new feature of the body, labelled (uniquely) and made the tip:
        some releases leave the tip where it was for a pattern, and the body
        is the new feature's shape from here on. A datum plane is no tip."""
        label = s.unique(label)
        f = b.newObject(kind, kind.split("::")[-1])
        f.Label = label
        if kind != "PartDesign::Plane" and b.Tip != f:
            b.Tip = f
        return f

    def settle(b, f, tool, before=None, must_change=None, hint="", seen=None):
        """Recompute, refuse a feature (or a later one) that FreeCAD reports
        as failed, else the body's reading (pd_common.settle). must_change
        and hint are not used. seen: a fillet's or chamfer's edge words, for
        the result line."""
        return pc.settle(s, b, f, tool, before, must_change, hint=hint, **({} if seen is None else {"seen": seen}))

    # What the tools' entries (agentlink/data/tools.json) call by name.
    helpers = {"ray_faces": pc.ray_faces, "face_find": pc.face_find, "face_points": pc.face_points, "rev_axis": rev_axis, "world_axes": pc.world_axes, "doc": doc, "settle": settle, "new": new, "snapshot": lambda tool: s.snapshot(tool), "steps": lambda: len(s.steps),
               "body": lambda ref: pc.pd_body(doc(), ref), "sketch_of": lambda ref, b=None: pc.sketch_of(doc(), ref, b, s), "in_body": pc.in_body,
               "volume": pc.volume, "tip_shape": pc.tip_shape, "solid_tip": solid_tip, "body_reading": pc.body_reading, "short": pc.short, "version": version,
               # FreeCAD's own
               "V": V, "placement": FreeCAD.Placement, "rotation": FreeCAD.Rotation, "setprop": setattr, "xyz": pc.geo.vec, "vec3": pc.vec3, "num_json": picks.num_json,
               # faces, edges, planes and axes by where they are (pd_common)
               "find_faces": lambda *x: pc.find_faces(*x), "draft_faces": pc.draft_faces, "find_edges": lambda *x: pc.find_edges(*x), "edges_form": pc.edges_form, "ref_shape": pc.ref_shape, "ref_names": pc.ref_names,
               "edge_words": pc.edge_words, "plane_ref": lambda *x: pc.plane_ref(*x), "axis_ref": lambda *x: pc.axis_ref(*x), "support_prop": pc.support_prop,
               "broken": pc.newly_broken,
               # the family's
               "has_prop": has, "own_keys": own_keys, "set_sides": set_sides, "thread_key": thread_key, "lead": lead, "mirror_facts": mirror_facts, "direction_reversed": pc.direction_reversed, "thread_pick": thread_pick, "hole_spots": hole_spots, "hole_size_facts": hole_size_facts, "pattern_facts": pattern_facts, "holes_cut": pc.holes_cut,
               "key_values": key_values, "profile_sketch": profile_sketch, "users_of": users_of, "multi_steps": multi_steps, "whole_body": whole_body,
               "pipe_path": lambda b, ref, edges, sk=None: pipe_path(doc(), b, ref, edges, sk), "tube_spec": tube_spec, "path_closed": path_closed, "closed_tube_words": closed_tube_words,
               "tube_profile": lambda *x: tube_profile(s, *x), "pipe_options": pipe_options, "not_given": pc.not_given, "thread_change": thread_change, "fit_word": fit_word}
    def mirror_across(a):
        """Helper (owner, 30 Nov: mirror by plane words is a separate helper):
        a datum plane square to a world axis at a stated place, then FreeCAD's
        Mirrored across it, in one batch that is taken back whole on a refusal."""
        normal = str(a.get("normal", "")).strip().lower().lstrip("+")
        if normal not in ("x", "y", "z"):
            raise ToolError("invalid_input", "normal: x, y or z — the axis the mirror plane is square to (x: a plane like YZ).")
        if "at" not in a:
            raise ToolError("invalid_input", "at: where the plane crosses that axis, in mm, or \"centre\" (the middle of the body's box along it).")
        base = {"x": "YZ", "y": "XZ", "z": "XY"}[normal]
        b = pc.pd_body(doc(), a.get("body"))
        at, read_as = a["at"], None
        if isinstance(at, str) and at.strip().lower() in ("centre", "center", "middle"):
            bb = b.Shape.BoundBox
            lo, hi = {"x": (bb.XMin, bb.XMax), "y": (bb.YMin, bb.YMax), "z": (bb.ZMin, bb.ZMax)}[normal]
            at = round((lo + hi) / 2.0, 6) + 0.0
            read_as = {"at": f"the middle of {b.Label}'s box along {normal}: ({round(lo, 4):g} + {round(hi, 4):g}) / 2 = {at:g}"}
        elif not (isinstance(at, (int, float)) and not isinstance(at, bool)):
            raise ToolError("invalid_input", "at: a number in mm or \"centre\".")
        name = a.get("name") or f"Mirror{normal.upper()}{str(at).replace('.', '_').replace('-', 'm')}"
        calls = [{"tool": "pd_datum_plane", "body": b.Label, "plane": base, "offset": float(at), "name": name},
                 {"tool": "pd_mirrored", "body": b.Label, "features": a.get("features", "all"), "plane": name}]
        got = s.server.call({"name": "batch", "arguments": {"calls": calls, "rollback": True}})
        try:
            body = json.loads(got["content"][0]["text"])
        except (ValueError, KeyError, IndexError, TypeError):
            raise ToolError("failed", "the helper's batch gave no answer that can be read.") from None
        rows = body.get("results") or []
        if body.get("refused") or len(rows) < 2 or not all(isinstance(r, dict) and r.get("ok") for r in rows[:2]):
            ref = body.get("refused") or {}
            words = ref.get("error") or ref.get("why")
            if not words and ref.get("expected"):
                e0 = ref["expected"][0]
                words = f"{e0.get('path')} {e0.get('got')!r} did not hold {e0.get('wanted')} ({e0.get('builtIn') or 'a check'})"
            raise ToolError(ref.get("code") or "failed", f"mirror_across: {ref.get('tool', 'a call')} was refused, and both calls were taken back — {words or 'no words'}"
                            + (f". The plane was {normal} = {at:g}" + (f" ({read_as['at']})" if read_as else "") + "." if isinstance(at, (int, float)) else ""))
        out = {"plane": {"datum": (rows[0].get("result") or {}).get("plane") or name, "squareTo": normal, "at": at, "from": base},
               **({"readAs": read_as} if read_as else {}), "mirrored": rows[1].get("result")}
        return out

    from ..protocol import Tool

    return runners.tools(GROUP, s, helpers) + [Tool(
        "mirror_across",
        "Helper: mirror features across a plane square to a world axis at a stated place, in one call. It makes a datum plane (pd_datum_plane from "
        "XY, XZ or YZ with offset) and FreeCAD's Mirrored across it (pd_mirrored). normal: x, y or z. at: mm along that axis, or \"centre\" (the middle of the "
        "body's box along it; readAs shows the sum). features: the features to mirror, or \"all\" (the default). The two calls are one batch: a refusal takes both back. "
        "Answer: plane { datum, squareTo, at, from }, readAs, mirrored (pd_mirrored's whole answer). at is in the body's own coordinates.",
        {"type": "object", "properties": {"body": {"type": "string"}, "features": {"anyOf": [{"type": "array", "items": {"type": "string"}}, {"type": "string"}]},
                                           "normal": {"type": "string", "enum": ["x", "y", "z", "+x", "+y", "+z"]}, "at": {"anyOf": [{"type": "number"}, {"type": "string"}]},
                                           "name": {"type": "string"}}, "required": ["normal", "at"], "additionalProperties": False},
        mirror_across, changes=True, group=GROUP)]
