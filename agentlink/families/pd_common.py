# SPDX-License-Identifier: LGPL-2.1-or-later
# What the sketch, feature and param families share: finding a PartDesign
# body, its origin planes and axes, its features and sketches; faces and
# edges found by where they are (a point, a normal) rather than by index;
# and one reading of a body after a change. Written for FreeCAD's public
# Python API, tolerant of the property renames between releases
# (Support -> AttachmentSupport, Midplane -> SideType).

import math
import re

import FreeCAD
import Part

from .. import geometry as geo
from .. import resultline as rl
from ..protocol import ToolError, describe
from . import picks
from .. import facesel
from .. import wordpick

V = FreeCAD.Vector
PLANES = {"XY": "XY_Plane", "XZ": "XZ_Plane", "YZ": "YZ_Plane"}
AXES = {"X": "X_Axis", "Y": "Y_Axis", "Z": "Z_Axis"}


def short(o):
    return o.TypeId.split("::", 1)[-1]


def vec3(a, what):
    got = anchor_vec3(a, what)
    if got is not None:
        return got
    if not (isinstance(a, (list, tuple)) and len(a) == 3 and all(isinstance(x, (int, float)) for x in a)):
        raise ToolError("invalid_input", f"{what}: [x, y, z] in mm.")
    return V(float(a[0]), float(a[1]), float(a[2]))


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def vec2(a, what):
    """A sketch point [x, y]. Any other form is refused, with what was
    given and the form (owner, 22 Nov: no guessing in a change)."""
    if not (isinstance(a, (list, tuple)) and len(a) == 2 and all(_num(x) for x in a)):
        got = ""
        if isinstance(a, (list, tuple)) and len(a) == 3 and all(_num(x) for x in a):
            got = " You gave [x, y, z]: a sketch is flat, so give [x, y]; sketch_new's offset or plane sets its height."
        elif isinstance(a, dict):
            got = f" You gave an object ({', '.join(map(str, a))}): give a list, [x, y]."
        elif a is not None:
            got = f" You gave {describe(a)}."
        raise ToolError("invalid_input", f"{what}: [x, y] in mm, in the sketch's own coordinates.{got} Example: \"{what.split('.')[-1]}\": [10, 0].")
    return V(float(a[0]), float(a[1]), 0)


def support_prop(o):
    return "AttachmentSupport" if "AttachmentSupport" in o.PropertiesList else "Support"


# ---- bodies, features, sketches ------------------------------------------------------------

def pd_bodies(doc):
    return [o for o in doc.Objects if o.TypeId == "PartDesign::Body"]


def pd_body(doc, ref):
    return picks.one_of(pd_bodies(doc), ref, "body: say which — {labels}.", "body {ref}: no such PartDesign body — they are: {labels}.",
                        none="No PartDesign Body in the document." + part_solids_words(doc), nocase=True)


PART_SHOWN = 5  # Part features named in part_solids_words


def part_solids_words(doc):
    """" The document has Box (Part::Box), a Part feature, not a PartDesign
    Body." for the solids of the document that are no PartDesign Body nor in
    one (s1127e QA, H15: a Part::Box was taken for a body); "" when there
    are none or they cannot be read. FreeCAD's TypeId names each."""
    try:
        objs = []
        for o in doc.Objects:
            t = str(getattr(o, "TypeId", ""))
            if not t.startswith("Part::") or getattr(o, "InList", None) and any(str(getattr(p, "TypeId", "")).startswith("PartDesign::") for p in o.InList):
                continue
            sh = getattr(o, "Shape", None)
            if sh is None or sh.isNull() or not sh.Solids:
                continue
            objs.append(f"{o.Label} ({t})")
        if not objs:
            return ""
        more = f" and {len(objs) - PART_SHOWN} more" if len(objs) > PART_SHOWN else ""
        one = len(objs) == 1
        return f" The document has {', '.join(objs[:PART_SHOWN])}{more}: {'a Part feature' if one else 'Part features'}, not {'a PartDesign Body' if one else 'PartDesign Bodies'}."
    except Exception:  # noqa: BLE001 - not read: not said
        return ""


def body_of(o):
    try:
        g = o.getParentGeoFeatureGroup()
    except Exception:
        g = None
    if g is not None and g.TypeId == "PartDesign::Body":
        return g
    for b in pd_bodies(o.Document):
        if b.hasObject(o):
            return b
    return None


def name_clash(objs, ref, what):
    """Refuse a reference that is one object's Label and another object's
    Name (s1129b QA fix 2: "Sketch" was the label of Sketch001 and the
    internal name of Sketch1, and the hub took the wrong one). A fact of the
    document, not a pick: both are listed."""
    if not isinstance(ref, str):
        return
    by_name = [o for o in objs if o.Name == ref]
    by_label = [o for o in objs if o.Label == ref and o.Name != ref]
    if by_name and by_label:
        a, b = by_label[0], by_name[0]
        raise ToolError("invalid_input", f"{what} {ref!r}: it is the label of {a.Name} and the internal name of {b.Name} (labelled {b.Label!r}) — "
                                         f"give {a.Name!r} or {b.Label!r}.")


def _names_note(ref, o, by=None):
    from .. import namesread

    namesread.note(ref, o, by)


def in_body(body, ref, kinds=None, what="feature"):
    """An object of the body by label or name; kinds: TypeId prefixes allowed."""
    items = [o for o in body.Group if kinds is None or any(o.TypeId.startswith(k) for k in kinds)]
    name_clash(items, ref, what)
    for o in items:
        if ref in (o.Label, o.Name) or o.Label.lower() == str(ref).lower():
            _names_note(ref, o)
            return o
    raise ToolError("not_found", f"{what} {ref!r}: not in {body.Label} — there: {', '.join(o.Label for o in items) or 'none'}.")


# Which sketch a tool takes when none is named (local fixes, 23 Nov,
# decision 4; rule R2: no other guess): (1) the sketch open in edit in the
# window, else (2) the sketch this session's agent made last (its last
# sketch_new), else (3) the only sketch there is, else a refusal that lists
# the sketches: unused first, newest first, each marked "(not used)" or
# "(used by Pad)". A sketch taken by this rule is said in the answer's
# filled (agentlink/protocol.py): took() puts it on the session.

def sketch_users(sk):
    """Labels of what uses a sketch (a feature, not the body or a group)."""
    out = []
    for p in getattr(sk, "InList", None) or []:
        t = str(getattr(p, "TypeId", "") or "")
        if t.startswith(("PartDesign::Body", "App::")):
            continue
        out.append(str(p.Label))
    return out


def sketch_list(sketches):
    """The sketches in words: unused first, newest first, each marked."""
    order = list(reversed(list(sketches)))
    unused = [o for o in order if not sketch_users(o)]
    used = [o for o in order if sketch_users(o)]
    return ", ".join([f"{o.Label} (not used)" for o in unused] + [f"{o.Label} (used by {', '.join(sketch_users(o))})" for o in used])


def sketch_in_edit(doc):
    """The sketch of doc open in edit in the window, or None (no GUI too)."""
    try:
        if not getattr(FreeCAD, "GuiUp", False):
            return None
        import FreeCADGui

        gd = FreeCADGui.ActiveDocument
        o = getattr(gd.getInEdit(), "Object", None) if gd is not None else None
    except Exception:
        return None
    if o is None or getattr(o, "TypeId", "") != "Sketcher::SketchObject" or getattr(o, "Document", None) is not doc:
        return None
    return o


def note_made_sketch(session, sk, asked=None):
    """Record sk as the sketch this session's agent made last (sketch_new).
    asked: the name the call gave. When another object had it, sk got
    "asked 2" (Session.unique, as every tool that makes an object does): the
    answer's filled says so, and the later calls of the same batch that
    name asked get sk (26 Nov QA: they drew into the old sketch)."""
    if session is None or sk is None:
        return
    if isinstance(asked, str) and asked and sk.Label != asked and not _dry():
        got = getattr(session, "filled_now", None)
        if isinstance(got, list):
            got.append({"input": "name", "value": sk.Label, "asked": asked, "from": "nameTaken"})
        alias = session.__dict__.get("_batch_aliases") if hasattr(session, "__dict__") else None
        if isinstance(alias, dict):
            try:
                alias[(sk.Document.Name, asked)] = sk.Name
            except Exception:  # noqa: BLE001
                pass
    if getattr(session, "by", "agent") != "agent":
        return
    try:
        rec = getattr(session, "made_sketch", None)
        if not isinstance(rec, dict):
            rec = session.made_sketch = {}
        rec[sk.Document.Name] = sk.Name
    except Exception:
        pass


def renamed_sketch(session, doc, ref):
    """The sketch that sketch_new made in this batch in place of the taken
    name ref, or None."""
    try:
        alias = session.__dict__.get("_batch_aliases") if session is not None else None
        name = alias.get((doc.Name, ref)) if isinstance(alias, dict) else None
        return doc.getObject(name) if name else None
    except Exception:  # noqa: BLE001
        return None


def made_sketch(session, doc):
    """The sketch this session's agent made last in doc, if it is still there."""
    try:
        name = (getattr(session, "made_sketch", None) or {}).get(doc.Name)
        return doc.getObject(name) if name else None
    except Exception:
        return None


def _dry():
    try:
        from .. import needs

        return needs.dry()
    except Exception:
        return False


def took(session, sk, why, body=None):
    """Say in the answer's filled which sketch a left-out sketch took. Only
    the call's own answer notes; nothing in a dry reading (needs.py)."""
    got = getattr(session, "filled_now", None) if session is not None else None
    if isinstance(got, list) and not _dry():
        # A record (28 Nov: answers as records): the input, the value it took, and from where.
        rec = {"input": "sketch", "value": sk.Label, "from": why}
        if body is not None:
            rec["in"] = body.Label  # onlySketch: the only sketch in this body
        got.append(rec)


def note_named(session, sk):
    """Keep the first sketch a call works on: the used-sketch note reads it.
    Only the call's own answer notes; nothing in a dry reading (needs.py)."""
    if session is None or _dry():
        return
    try:
        if getattr(session, "sketch_now", None) is None and isinstance(getattr(session, "filled_now", None), list):
            session.sketch_now = sk
            # The body before the call, for the measured change of a used
            # sketch (used_change): read here, before the tool's own steps.
            session.sketch_before = used_mark(sk)
    except Exception:
        pass


def sketch_of(doc, ref, body=None, session=None):
    sk = [o for o in doc.Objects if o.TypeId == "Sketcher::SketchObject"]
    if ref is None:
        if body is not None:
            sk = [o for o in sk if body.hasObject(o)]
        if session is not None:
            for o, why in ((sketch_in_edit(doc), "openInEdit"), (made_sketch(session, doc), "madeLast")):
                if o is not None and any(o is x for x in sk):
                    took(session, o, why)
                    note_named(session, o)
                    return o
        if len(sk) == 1:
            if session is not None:
                took(session, sk[0], "onlySketch", body)
                note_named(session, sk[0])
            return sk[0]
        where = f" in {body.Label}" if body is not None else ""
        if not sk:
            raise ToolError("invalid_input", f"sketch: there is no sketch{where} yet.")
        why = "No sketch is open in edit, and you made none here. " if session is not None else ""
        raise ToolError("invalid_input", f"sketch: say which. {why}The sketches{where}, unused first and newest first: {sketch_list(sk)}.")
    o = renamed_sketch(session, doc, ref)
    if o is not None and any(o is x for x in sk):
        note_named(session, o)
        return o
    name_clash(sk, ref, "sketch")
    for o in sk:
        if ref in (o.Label, o.Name) or o.Label.lower() == str(ref).lower():
            note_named(session, o)
            _names_note(ref, o)
            return o
    # 24 Nov (Gemma: "Sketch1" for "Sketch 2"): the same ordered, marked
    # list as say-which, and where the names come from.
    if not sk:
        raise ToolError("not_found", f"sketch {ref!r}: no such sketch — there is no sketch yet.")
    raise ToolError("not_found", f"sketch {ref!r}: no such sketch. The sketches, unused first and newest first: {sketch_list(sk)}.")


def profile_users(sk):
    """Labels of the features whose profile is sketch sk (their Profile
    link: a Pad, Pocket, Revolution, Groove, Hole …)."""
    out = []
    for p in getattr(sk, "InList", None) or []:
        prof = getattr(p, "Profile", None)
        if isinstance(prof, (tuple, list)):
            prof = prof[0] if prof else None
        if prof is sk:
            out.append(str(p.Label))
    return out


def used_sketch_note(sk, body=None, tool=None, change=None):
    """For a change to the geometry of a sketch that a feature uses (decision
    4, D-b): a record { sketch, usedBy, profileOf, change, unusedSketches
    { body, sketches, more } }; else None. Blind QA, 24 Nov: holes were added to the sketch
    of a Pad, then that sketch was pocketed, and the pocket cut nothing.
    change: the measured change of the body (used_change; 27 Nov QA: the
    body lost volume and no answer gave the number)."""
    users = sketch_users(sk)
    if not users:
        return None
    body = body if body is not None else body_of(sk)
    if body is None:
        return None
    free = [o for o in reversed(list(getattr(body, "Group", None) or [])) if getattr(o, "TypeId", "") == "Sketcher::SketchObject"
            and o is not sk and not sketch_users(o)]
    prof = profile_users(sk)
    out = {"sketch": sk.Label, "usedBy": list(users)}
    if prof:
        out["profileOf"] = list(prof)
    if change:
        out["change"] = change
        words = change_words(sk, out, change)
        if words:
            out = {"said": words, **out}
    if free:
        out["unusedSketches"] = {"body": body.Label, "sketches": [o.Label for o in free[:UNUSED_SHOWN]], **({"more": len(free) - UNUSED_SHOWN} if len(free) > UNUSED_SHOWN else {})}
    return out


def change_words(sk, note, change):
    """s1130a QA 5.12: the measured change of the body after a change to a
    used sketch, in one sentence (it was keys inside sketchNote.change, and
    the model did not read it). None when there is no volume change."""
    try:
        vc = change.get("volumeChange")
        if vc is None:
            return None  # not measured: the record says why
        users = ", ".join(note.get("profileOf") or note.get("usedBy") or [])
        role = "the profile of" if note.get("profileOf") else "used by"
        if abs(float(vc)) <= 0.01:
            return f"{sk.Label} is {role} {users}: this change left {change.get('body')} at the same volume ({change.get('volume'):g} mm³)."
        verb = "removed" if float(vc) < 0 else "added"
        return (f"{sk.Label} is {role} {users}: this change {verb} {abs(float(vc)):g} mm³ of {change.get('body')} "
                f"(volume now {change.get('volume'):g} mm³).")
    except Exception:  # noqa: BLE001 - a reading only
        return None


UNUSED_SHOWN = 3  # unused sketches the used-sketch note names; the rest are counted


def used_mark(sk):
    """Before a call changes sketch sk: its body's volume, box and solids,
    when a feature uses the sketch and the body has a solid; else None.
    used_change compares it with the body after the call."""
    try:
        if not sketch_users(sk):
            return None
        body = body_of(sk)
        shape = body.Shape if body is not None else None
        if shape is None or shape.isNull() or not shape.Solids:
            return None
        return {"sketch": sk.Name, "body": body.Name, "volume": float(shape.Volume), "box": exact_box(shape), "solids": len(shape.Solids)}
    except Exception:  # noqa: BLE001 - not measured: nothing is said
        return None


HELD = {"measured": False, "reason": "recomputeHeld"}  # a batch with build: "end"
NOT_RECOMPUTED = {"measured": False, "reason": "notRecomputed"}  # the body's features are Touched


def used_change(sk, mark, only_changed=False):
    """After a call that changed sketch sk: what the call changed of the
    body, measured against mark (used_mark's, read before the call), as a
    record { body, volumeChange, volume, boxBefore, boxNow, solids,
    solidsWas } (the box and solids only when they differ); { body,
    measured: false, reason: recomputeHeld | notRecomputed } when the
    document's recompute is held (a batch with build: "end") or an object
    of the body still waits after a recompute here (recomputed: true when this
    read recomputed the document). None when there is no mark or it is
    another sketch.
    only_changed: None too when the volume, the box and the solids are as
    they were (a constraint that moves nothing of the body)."""
    try:
        if not mark or mark.get("sketch") != sk.Name:
            return None
        body = body_of(sk)
        if body is None or body.Name != mark.get("body"):
            return None
        if getattr(getattr(sk, "Document", None), "RecomputesFrozen", False) is True:
            # The State flags are not read here: only what is known is said.
            return {"body": body.Label, **HELD}
        def touched():
            return any("Touched" in (getattr(o, "State", None) or ()) for o in [body, *list(getattr(body, "Group", None) or [])])

        recomputed = False
        if touched():
            # On FreeCAD the features wait for a recompute after a sketch tool
            # (27 Nov, a real run). s1129b QA fix 8: the document is recomputed
            # here, so the change to the features that use the sketch is
            # measured, not left as "not recomputed".
            try:
                sk.Document.recompute()
                recomputed = True
            except Exception:  # noqa: BLE001 - said as not recomputed below
                pass
            if touched():
                return {"body": body.Label, **NOT_RECOMPUTED}
        shape = body.Shape
        if shape is None or shape.isNull():
            return None
        vol, box, solids = float(shape.Volume), exact_box(shape), len(shape.Solids)
        same = abs(vol - mark["volume"]) <= 1e-2 and solids == mark["solids"] and all(abs(a - b) <= rl.TOL for a, b in zip(box, mark["box"]))
        if only_changed and same:
            return None
        rec = {"body": body.Label, "volumeChange": rl.n2(vol - mark["volume"]), "volume": rl.n2(vol)}
        if recomputed:
            rec["recomputed"] = True
        if any(abs(a - b) > rl.TOL for a, b in zip(box, mark["box"])):
            rec["boxBefore"], rec["boxNow"] = rl.box_rec(mark["box"]), rl.box_rec(box)
        if solids != mark["solids"]:
            rec["solids"], rec["solidsWas"] = solids, mark["solids"]
        return rec
    except Exception:  # noqa: BLE001 - not measured: nothing is said
        return None


def draft_faces(feat, pull, most=12):
    """s1201a QA fix 10: after a Draft, each flat face of its shape that is
    not square to the pull direction, with its angle to the pull (deg, 0.01),
    as [{ face, normal, angleToPull }], largest first; and how many of those
    stand at 90 deg (not drafted). pull: "x", "y" or "z" (else nothing:
    another pull is not read here). {} when not read."""
    from .. import orient

    try:
        k = "xyz".index(str(pull).lower().lstrip("+-")[:1])
    except ValueError:
        return {}
    try:
        sh = feat.Shape
        rows = []
        for i, f in enumerate(sh.Faces):
            if type(f.Surface).__name__ != "Plane":
                continue
            u0, u1, v0, v1 = f.ParameterRange
            n = f.normalAt((u0 + u1) / 2, (v0 + v1) / 2)
            c = abs([n.x, n.y, n.z][k])
            if c > 1 - 1e-9:
                continue  # square to the pull: a top or a bottom
            ang = math.degrees(math.acos(min(1.0, c)))
            rows.append({"face": f"{feat.Label}.Face{i + 1}", "normal": orient.axis_word((n.x, n.y, n.z)), "angleToPull": round(ang, 2), "_a": f.Area})
        rows.sort(key=lambda r: -r["_a"])
        for r in rows:
            r.pop("_a")
        out = {"sideFaces": rows[:most], "sideFacesAt90": sum(1 for r in rows if abs(r["angleToPull"] - 90) < 0.01)}
        ends = pull_ends(sh, k)
        if ends:
            out["pullEnds"] = ends
        return out
    except Exception:  # noqa: BLE001 - a reading only
        return {}


def pull_ends(sh, k):
    """QA s1201b fix 12: the shape's width on the other two axes at each end
    along axis k (just inside each end), from a slice of the shape there:
    [{ at: "z 0", x: 40, y: 40 }, { at: "z 20", x: 43.5, y: 43.5 }]. Lean-in
    and lean-out then read as facts. [] when not read."""
    try:
        ax = "xyz"[k]
        bb = sh.BoundBox
        lo, hi = [(bb.XMin, bb.XMax), (bb.YMin, bb.YMax), (bb.ZMin, bb.ZMax)][k]
        eps = max(1e-4, 1e-4 * (hi - lo))
        d = FreeCAD.Vector(*[1.0 if i == k else 0.0 for i in range(3)])
        others = [i for i in range(3) if i != k]
        out = []
        for at, cut in ((lo, lo + eps), (hi, hi - eps)):
            wires = sh.slice(d, cut)
            if not wires:
                return []
            box = wires[0].BoundBox
            for w in wires[1:]:
                box.add(w.BoundBox)
            size = [box.XLength, box.YLength, box.ZLength]
            out.append({"at": f"{ax} {round(at, 2) + 0.0:g}", **{"xyz"[i]: round(size[i], 2) + 0.0 for i in others}})
        return out
    except Exception:  # noqa: BLE001 - a reading only
        return []


def outside_body_words(body, most=4):
    """s1201a QA fix 4: the solids of the body's document that are in no
    PartDesign Body (a Part box made just before), as a sentence; "" when there
    are none or they are not read."""
    try:
        doc = body.Document
        rows = []
        for o in doc.Objects:
            if o is body or o.TypeId in ("PartDesign::Body", "App::Part", "App::DocumentObjectGroup") or not hasattr(o, "Shape"):
                continue
            p = o.getParentGeoFeatureGroup() if hasattr(o, "getParentGeoFeatureGroup") else None
            if p is not None and p.TypeId == "PartDesign::Body":
                continue
            sh = o.Shape
            if sh.isNull() or not sh.Solids or o.InList:
                continue
            bb = sh.BoundBox
            rows.append(f"{o.Label} ({o.TypeId}, {bb.XLength:g} x {bb.YLength:g} x {bb.ZLength:g} mm)")
        if not rows:
            return ""
        more = f" and {len(rows) - most} more" if len(rows) > most else ""
        return f" Solids in this document outside a PartDesign Body: {', '.join(rows[:most])}{more}."
    except Exception:  # noqa: BLE001 - a reading only
        return ""


def tip_shape(body, need=True):
    tip = body.Tip
    if tip is None or tip.Shape.isNull() or not tip.Shape.Solids:
        if need:
            raise ToolError("invalid_state", f"{body.Label} has no solid yet: " + (f"its Tip is {tip.Label} ({tip.TypeId}), which has no solid." if tip is not None else "it has no Tip (no feature).") + outside_body_words(body))
        return None, None
    return tip, tip.Shape


def ref_shape(body, shape):
    """The shape to find faces and edges on: the Body's own (where
    shape_query and session_state read them: the Body's placement in it),
    the tip's when the Body has not caught up. The numbering is the
    same."""
    try:
        bs = body.Shape
        if not bs.isNull() and len(bs.Edges) == len(shape.Edges) and len(bs.Faces) == len(shape.Faces):
            return bs
    except Exception:
        pass
    return shape


def ref_names(body, *objs):
    """The names a reference may carry for this body: "Body.Face8",
    "Pad.Face8" (its tip)."""
    out = []
    for o in (body,) + objs:
        if o is not None:
            out += [o.Label, o.Name]
    return tuple(out)


# ---- the body's origin ---------------------------------------------------------------------

def origin_feature(body, role):
    org = body.Origin
    feats = list(getattr(org, "OriginFeatures", None) or getattr(org, "Group", None) or org.OutList)
    for f in feats:
        if getattr(f, "Role", "") == role:
            return f
    for f in feats:
        if f.Name.startswith(role) or f.Label.startswith(role):
            return f
    raise ToolError("failed", f"{body.Label}'s origin has no {role}.")


# Coordinate systems and the planes in them (FreeCAD 1.1, src/App/Datums.h): an
# App::LocalCoordinateSystem (Part::LocalCoordinateSystem is one) keeps its
# axes and planes in OriginFeatures, each with its Role ("XY_Plane" …), as a
# Body's origin does. PartDesign::CoordinateSystem is a Part::Datum with no
# planes of its own: a sketch takes its XY, XZ or YZ by the ObjectXY, ObjectXZ
# or ObjectYZ mode. Part::DatumPlane is an App::Plane.
CSYS_TYPES = ("App::LocalCoordinateSystem", "Part::LocalCoordinateSystem", "PartDesign::CoordinateSystem")
PLANE_TYPES = ("PartDesign::Plane", "Part::DatumPlane", "App::Plane")
_CSYS_PLANE = re.compile(r"\.(XY|XZ|YZ)_Plane \((?:.* has no planes|Object(?:XY|XZ|YZ)\))")


def _is(o, types):
    if getattr(o, "TypeId", "") in types:
        return True
    try:
        return any(o.isDerivedFrom(t) for t in types)
    except Exception:
        return False


def _role_feature(holder, role):
    """The axis or plane of a body's origin or of a coordinate system by its
    Role (its name's start where an older file has no Role), or None."""
    feats = list(getattr(holder, "OriginFeatures", None) or [])
    for f in feats:
        if getattr(f, "Role", "") == role:
            return f
    for f in feats:
        if f.Name.startswith(role) or f.Label.startswith(role):
            return f
    return None


def _plane_key(word):
    key = str(word).upper().replace("-PLANE", "").replace("_PLANE", "").replace(" PLANE", "")
    return key if key in PLANES else None


def _holder_of(plane):
    """The coordinate system or origin that holds an App::Plane, or None."""
    for o in getattr(plane, "InList", None) or []:
        if plane in list(getattr(o, "OriginFeatures", None) or []):
            return o
    return None


def _plane_objects(body, ref, kinds):
    """The objects of kinds that ref names: the body's own first, then the
    document's; an exact name, an exact label, then a label in any case."""
    doc = body.Document
    pool = [o for o in doc.Objects if _is(o, kinds)]
    own = [o for o in pool if body.hasObject(o) or any(body.hasObject(h) for h in [_holder_of(o)] if h is not None)]
    low = str(ref).lower()
    for group in (own, pool):
        for how in ("name", "label", "case"):
            hits = [o for o in group if (o.Name == ref if how == "name" else o.Label == ref if how == "label" else o.Label.lower() == low)]
            if hits:
                return hits
    return []


def _csys_plane(body, cs, key, what, for_sketch=False):
    """A coordinate system's XY, XZ or YZ plane as a link, and its words."""
    out = "" if body.hasObject(cs) else f" (outside {body.Label}: a cross-reference)"
    pl = _role_feature(cs, PLANES[key])
    if pl is not None:
        # The system itself by FreeCAD's ObjectXY | ObjectXZ | ObjectYZ, not its
        # plane object (s1129a QA fix 12, checked live on 1.1.3: a sketch
        # FlatFace on an LCS's own XY_Plane sat at z 0 with the LCS at z 30;
        # the plane's Placement is the LCS's own frame, not the world's).
        if for_sketch:
            return (cs, [""]), f"{cs.Label}.{PLANES[key]} (Object{key}){out}"
        return (pl, [""]), f"{cs.Label}.{PLANES[key]}{out}"
    if cs.TypeId == "PartDesign::CoordinateSystem" or not _is(cs, ("App::LocalCoordinateSystem",)):
        # no planes of its own: the sketch takes the system by ObjectXY | ObjectXZ | ObjectYZ (plane_mode)
        return (cs, [""]), f"{cs.Label}.{PLANES[key]} ({cs.Label} has no planes: Object{key}){out}"
    raise ToolError("failed", f"{what}: {cs.Label} has no {PLANES[key]}.")


def plane_mode(link, words=""):
    """The MapMode for a sketch on what plane_ref gave (link, words): FlatFace, or
    Object<XY|XZ|YZ> on a coordinate system with no planes of its own
    (PartDesign::CoordinateSystem)."""
    m = _CSYS_PLANE.search(words or "")
    if m and _is(link[0], CSYS_TYPES):
        return "Object" + m.group(1)
    return "FlatFace"


def plane_ref(body, ref, what="plane", for_sketch=False):
    """XY | XZ | YZ, a datum plane's name (PartDesign or Part), a coordinate
    system's plane ("LCS.XZ_Plane", or the plane's own name), a whole
    coordinate system (its XY plane), or a face query {at, normal}: the
    (object, [sub]) a property links to, and what it is."""
    if isinstance(ref, str) and wordpick.is_pick(ref) and not _plane_objects(body, ref, PLANE_TYPES + CSYS_TYPES):
        # A word pick ("top", "top.max[2]"): a face of the body's solid, as a
        # face query is. An object with that label wins (FreeCAD's names first).
        return _face_plane(body, ref, what)
    if isinstance(ref, str):
        key = _plane_key(ref)
        if key:
            return (origin_feature(body, PLANES[key]), [""]), key
        if "." in ref and ref.rsplit(".", 1)[1].startswith("Face"):
            # "Pad.Face3": that feature's face, as the reference names it.
            name, sub = ref.rsplit(".", 1)
            o = in_body(body, name, None, "feature")
            _owner_ok(o, sub, what)
            try:
                o.Shape.getElement(sub)
            except Exception:
                raise ToolError("invalid_input", f"{what}: {o.Label} has no {sub}.")
            return (o, [sub]), f"{o.Label}.{sub}"
        if "." in ref and _plane_key(ref.rsplit(".", 1)[1]):
            # "LCS.XZ_Plane", "Part.LCS.XY", "Body.YZ_Plane": the plane of that system or origin.
            head, tail = ref.rsplit(".", 1)
            key = _plane_key(tail)
            name = head.rsplit(".", 1)[-1]
            hits = _plane_objects(body, name, CSYS_TYPES + ("PartDesign::Body",))
            if not hits:
                raise ToolError("not_found", f"{what} {ref!r}: no coordinate system or body {name!r} — {_planes_there(body)}.")
            if len(hits) > 1:
                raise ToolError("invalid_input", f"{what} {ref!r}: {len(hits)} objects are labelled {name!r} ({', '.join(o.Name for o in hits)}) — give the name.")
            h = hits[0]
            if h.TypeId == "PartDesign::Body":
                return (origin_feature(h, PLANES[key]), [""]), f"{h.Label}.{PLANES[key]}"
            return _csys_plane(body, h, key, what, for_sketch)
        hits = _plane_objects(body, ref, PLANE_TYPES + CSYS_TYPES)
        if len(hits) > 1:
            def said(o):
                h = _holder_of(o)
                return f"{h.Label}.{o.Label}" if h is not None else o.Label
            raise ToolError("invalid_input", f"{what} {ref!r}: {len(hits)} planes have that label ({', '.join(said(o) for o in hits)}) — "
                                             "give \"LCS.XZ_Plane\" or the plane's name.")
        if not hits:
            raise ToolError("not_found", f"{what} {ref!r}: no datum plane, coordinate system or plane of that name — {_planes_there(body)}.")
        o = hits[0]
        if _is(o, CSYS_TYPES):
            # a whole coordinate system: its XY plane
            return _csys_plane(body, o, "XY", what, for_sketch)
        out = "" if body.hasObject(o) else f" (outside {body.Label}: a cross-reference)"
        h = _holder_of(o)
        if h is not None and getattr(h, "TypeId", "") != "App::Origin":
            role = getattr(o, "Role", "") or o.Label
            k = _plane_key(role)
            if for_sketch and k and _is(h, CSYS_TYPES):
                return _csys_plane(body, h, k, what, True)  # the system by Object<k>, as above
            return (o, [""]), f"{h.Label}.{role}{'' if body.hasObject(h) else out}"
        return (o, [""]), f"{o.Label}{out}"
    if isinstance(ref, dict):
        return _face_plane(body, ref, what)
    raise ToolError("invalid_input", f"{what}: XY, XZ, YZ, a datum plane's name (pd_datum_plane makes one), an LCS or its plane (\"LCS.XZ_Plane\"), "
                                     f"\"Pad.Face3\" as shape_query names it, a face pick (\"top\", \"top.max[1]\"), or a face {{ side: \"+z\" }} or {{ at: [x,y,z], normal: [x,y,z] }}.")


def _face_plane(body, ref, what):
    """plane_ref for a face query or a word pick: the face's owner feature and
    its face, checked."""
    tip, shape = tip_shape(body)
    i, f = find_face(shape, ref, body=body)
    own, j = face_owner(body, ref, tip, f)
    # Checked before the sketch is bound to it (decision 5, 23 Nov): a
    # broken feature, or a face that is not there, gives a lost face.
    _owner_ok(own, f"Face{j + 1}", what)
    try:
        there = own.Shape.getElement(f"Face{j + 1}") is not None
    except AttributeError:
        there = True  # a shape with no getElement: nothing to check
    except Exception:
        there = False
    if not there:
        raise ToolError("invalid_state", f"{what}: {own.Label} has no Face{j + 1} now. Its faces changed. "
                                         f"Find the face again: {facesel.FORMS}.")
    said = f"face at {geo.vec(f.CenterOfMass)}" + ("" if own is tip else f" ({own.Label}'s)")
    if isinstance(ref, str):
        said = f"{ref!r} read as {own.Label}.Face{j + 1}, {said}"
    return (own, [f"Face{j + 1}"]), said


def _owner_ok(own, sub, what):
    """Refuse a face of a feature that failed its recompute."""
    try:
        ok = own.isValid()
    except Exception:
        ok = True
    if not ok:
        raise ToolError("invalid_state", f"{what}: {own.Label} is broken now (it failed to recompute). "
                                         f"So its {sub} cannot hold a sketch. Repair {own.Label} first, or use a plane: XY, XZ or YZ.")


def status_words(o):
    """FreeCAD's status of a failed object, word for word (27 Nov, facts
    only: no other words are put in its place)."""
    try:
        return o.getStatusString()
    except Exception:
        return "invalid"


PLANES_SHOWN = 12  # datum planes a refusal names; the rest are counted


def _planes_there(body):
    """The planes a sketch of this body can take, for a refusal."""
    doc = body.Document
    names = [o.Label for o in body.Group if _is(o, ("PartDesign::Plane", "Part::DatumPlane"))]
    names += [f"{o.Label}.XY_Plane" for o in doc.Objects if _is(o, CSYS_TYPES)]
    names += [o.Label for o in doc.Objects if _is(o, ("Part::DatumPlane",)) and o.Label not in names]
    return "there: XY, XZ, YZ" + (", " + ", ".join(names[:PLANES_SHOWN]) if names else "") + (f" and {len(names) - PLANES_SHOWN} more" if len(names) > PLANES_SHOWN else "")


def solid_features(body, upto=None):
    """The body's features with a solid, in the body's order, up to and
    including upto (the tip when left out)."""
    upto = upto if upto is not None else getattr(body, "Tip", None)
    out = []
    for o in list(body.Group):
        try:
            if o.isDerivedFrom("PartDesign::Feature") and not o.Shape.isNull() and o.Shape.Solids:
                out.append(o)
        except Exception:
            pass
        if o is upto:
            break
    return out


def same_face(a, b, tol=1e-4):
    """Two faces that are the same face: the same area, centre and edge
    count (a face a later feature left as it was)."""
    try:
        return (abs(a.Area - b.Area) <= tol * max(1.0, b.Area) and (a.CenterOfMass - b.CenterOfMass).Length <= tol
                and len(a.Edges) == len(b.Edges))
    except Exception:
        return False


def face_owner(body, ref, tip, face):
    """The feature that owns a face of the body: the one the reference names
    (feature: "Pad"), else the earliest feature in the body whose shape has
    that same face; the tip when no earlier one has it. Bound to the tip, a
    sketch's support pointed at a feature built after it (or at itself once
    the sketch's own feature became the tip), and FreeCAD warned on every
    recompute. (feature, face index)."""
    named = ref.get("feature") if isinstance(ref, dict) else None
    if named:
        o = in_body(body, named, None, "feature")
        i, _ = find_face(o.Shape, ref, body=body)
        return o, i
    for o in solid_features(body, tip):
        if o is tip:
            break
        try:
            i, g = find_face(o.Shape, ref, body=body)
        except ToolError:
            continue
        if same_face(g, face):
            return o, i
    i, _ = find_face(tip.Shape, ref, body=body)
    return tip, i


def _construction(sketch, i):
    try:
        return bool(sketch.getConstruction(i))
    except Exception:
        return False


def axis_ref(body, ref, sketch=None, what="axis"):
    """x | y | z (the body's origin axes), H_Axis | V_Axis of the sketch, or a
    sketch geometry id (a line, often construction)."""
    if isinstance(ref, str):
        key = ref.upper().replace("_AXIS", "")
        if key in AXES:
            return (origin_feature(body, AXES[key]), [""]), key.lower()
        if key in ("H", "V") and sketch is not None:
            return (sketch, [f"{key}_Axis"]), f"{sketch.Label} {key}_Axis"
        line = next((o for o in body.Group if o.TypeId == "PartDesign::Line" and ref in (o.Label, o.Name)), None)
        if line is not None:
            return (line, [""]), line.Label
    if isinstance(ref, int) and not isinstance(ref, bool) and sketch is not None:
        geo_ = sketch.Geometry
        if not (0 <= ref < len(geo_)):
            raise ToolError("invalid_input", f"{what}: geometry {ref} is not in {sketch.Label} (0 to {len(geo_) - 1}).")
        g = geo_[ref]
        if type(g).__name__ != "LineSegment":
            raise ToolError("invalid_input", f"{what}: geometry {ref} of {sketch.Label} is a {type(g).__name__}, not a line — a straight line's id (sketch_state lists them), or x | y | z | V_Axis | H_Axis.")
        # FreeCAD names a sketch's construction lines "Axis0", "Axis1" … in
        # their own count (SketchObject::getAxis), and reads "Edge3" on the
        # sketch's shape, which holds the profile's edges only: a geometry id
        # is neither (FeatureSketchBased.cpp, ProfileBased::getAxis).
        if _construction(sketch, ref):
            k = sum(1 for i in range(ref) if type(geo_[i]).__name__ == "LineSegment" and _construction(sketch, i))
            return (sketch, [f"Axis{k}"]), f"{sketch.Label} geometry {ref} (construction line {k})"
        pl = sketch.Placement
        a0, a1 = pl.multVec(g.StartPoint), pl.multVec(g.EndPoint)
        for i, e in enumerate(sketch.Shape.Edges):
            if len(e.Vertexes) == 2 and type(e.Curve).__name__ == "Line":
                p0, p1 = e.Vertexes[0].Point, e.Vertexes[1].Point
                if ((p0 - a0).Length < 1e-6 and (p1 - a1).Length < 1e-6) or ((p0 - a1).Length < 1e-6 and (p1 - a0).Length < 1e-6):
                    return (sketch, [f"Edge{i + 1}"]), f"{sketch.Label} geometry {ref}"
        raise ToolError("invalid_input", f"{what}: geometry {ref} of {sketch.Label} was not found among its profile's edges — make the axis a construction line (sketch_add {{ kind: line, construction: true }}).")
    raise ToolError("invalid_input", f"{what}: x, y, z (the body's axes)" + (", H_Axis or V_Axis (the sketch's), a line's geometry id in the sketch (a number, from 0)" if sketch is not None else "") + ", or a datum line's name (pd_datum { kind: line } makes one).")


# ---- faces and edges by where they are -----------------------------------------------------

def _normal_at(face, p):
    try:
        u, v = face.Surface.parameter(p)
        n = face.normalAt(u, v)
        return n if n.Length > 1e-12 else None
    except Exception:
        return None


def _angle(a, b):
    if a is None or a.Length < 1e-12 or b.Length < 1e-12:
        return 180.0
    c = max(-1.0, min(1.0, a.dot(b) / (a.Length * b.Length)))
    return math.degrees(math.acos(c))


def face_descs(shape, pl=None):
    """The shape's faces as facesel describes them (center, a point on the
    face, outward normal there, area, type); pl: a placement to carry them
    into another shape's frame."""
    out = []
    for f in shape.Faces:
        c = f.CenterOfMass
        at = c
        try:
            d, pts, _ = f.distToShape(Part.Vertex(c))
            if d > 1e-6:
                at = pts[0][0]
        except Exception:
            pass
        n = _normal_at(f, at)
        if pl is not None:
            c, at = pl.multVec(c), pl.multVec(at)
            n = pl.Rotation.multVec(n) if n is not None else None
        out.append({"center": [c.x, c.y, c.z], "at": [at.x, at.y, at.z], "normal": [n.x, n.y, n.z] if n is not None else None,
                    "area": f.Area, "type": facesel.surface_type(type(f.Surface).__name__)})
    return out


def _body_named(names):
    doc = FreeCAD.ActiveDocument
    for b in (pd_bodies(doc) if doc is not None else []):
        if b.Label in names or b.Name in names:
            return b
    return None


def _mark_of(shape, descs, of, body=None, names=()):
    """descs again, with of among the owners of the faces it made: those on
    its AddSubShape (a PartDesign feature), else on its shape; the body:
    all of them."""
    body = body if body is not None else _body_named(names)
    if of in names or (body is not None and of in (body.Label, body.Name)):
        return facesel.with_owner(descs, set(range(len(descs))), of)
    if body is not None:
        o = in_body(body, of, None, "face.of")
    else:
        doc = FreeCAD.ActiveDocument
        o = None
        if doc is not None:
            o = doc.getObject(of) or next(iter(doc.getObjectsByLabel(of)), None)
        if o is None:
            raise ToolError("not_found", f"face.of {of!r}: no feature or body of that name.")
    # A PartDesign feature's Shape is the whole body up to it: the faces it
    # made are those on its AddSubShape (the solid it added or cut).
    theirs = None
    for prop in ("AddSubShape", "Shape"):
        t = getattr(o, prop, None)
        if t is not None and not t.isNull() and t.Faces:
            theirs = t
            break
    if theirs is None:
        raise ToolError("invalid_input", f"face.of {of!r}: {o.Label} has no faces — a feature with a solid, or the body.")
    pl = shape.Placement * theirs.Placement.inverse()
    back = pl.inverse()
    owned = set()
    for i, j in facesel.owner_pairs(descs, face_descs(theirs, pl)):
        if i not in owned and theirs.Faces[j].distToShape(Part.Vertex(back.multVec(FreeCAD.Vector(*descs[i]["at"]))))[0] <= 1e-4:
            owned.add(i)
    return facesel.with_owner(descs, owned, of)


RAY_HITS = 8


def ray_faces(body, at, toward):
    """The faces of a body's solid that a ray meets (ranking E18, 28 Nov):
    from at [x, y, z] along toward [x, y, z], each crossing as { face,
    at, distance, normal, normalVector, type }, nearest first, RAY_HITS at
    most. normal is the face's outward normal there as an axis word. Read
    with FreeCAD's section of each face with the ray's segment."""
    from .. import orient

    tip, shape = tip_shape(body)
    p = vec3(at, "at")
    d = vec3(toward, "toward")
    if d.Length < 1e-9:
        raise ToolError("invalid_input", "toward: a direction [x, y, z], not zero.")
    d = d.normalize()
    bb = shape.BoundBox
    reach = (p - bb.Center).Length + bb.DiagonalLength + 1.0
    seg = Part.Edge(Part.LineSegment(p, p + d * reach))
    who = tip.Label if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", str(tip.Label)) else tip.Name
    hits = []
    for i, f in enumerate(shape.Faces):
        try:
            sec = f.section(seg)
        except Exception:  # noqa: BLE001 - a face FreeCAD cannot cut: not a crossing
            continue
        for v in sec.Vertexes:
            q = v.Point
            n = _normal_at(f, q)
            hits.append({"face": f"{who}.Face{i + 1}", "at": [round(c, 3) + 0.0 for c in (q.x, q.y, q.z)],
                         "distance": round((q - p).Length, 3) + 0.0,
                         "normal": orient.axis_word((n.x, n.y, n.z)) if n is not None else None,
                         "normalVector": [round(c, 4) + 0.0 for c in (n.x, n.y, n.z)] if n is not None else None,
                         "type": facesel.surface_type(type(f.Surface).__name__)})
    hits.sort(key=lambda h: h["distance"])
    return {"body": body.Label, "from": [p.x, p.y, p.z], "toward": [round(c, 4) + 0.0 for c in (d.x, d.y, d.z)],
            "hits": hits[:RAY_HITS], **({"hitsLeftOut": len(hits) - RAY_HITS} if len(hits) > RAY_HITS else {})}


FIND_ROWS = 12


RELATED_MM = 1e-4  # stated tolerances of related faces (ranking E19, owner 30 Nov)
RELATED_RAD = 1e-6


def _axis_of(face):
    """(kind, point, unit direction) of a flat face's plane or a round face's
    axis; None for other surfaces."""
    srf = face.Surface
    name = type(srf).__name__
    try:
        if name == "Plane":
            return "plane", srf.Position, srf.Axis
        if name in ("Cylinder", "Cone", "Sphere", "Toroid", "SurfaceOfRevolution"):
            c = getattr(srf, "Center", None) or getattr(srf, "Apex", None) or getattr(srf, "Location", None)
            if name == "Sphere":
                return "point", c, None
            return "axis", c, srf.Axis
    except Exception:  # noqa: BLE001 - not read
        return None
    return None


def related_faces(shape, k):
    """Faces that share a plane or an axis with face k (0-based): [(index,
    "coplanar" | "coaxial" | "concentric")], within RELATED_MM and RELATED_RAD."""
    me = _axis_of(shape.Faces[k])
    if me is None:
        return []
    kind, p0, d0 = me
    out = []
    for i, f in enumerate(shape.Faces):
        if i == k:
            continue
        other = _axis_of(f)
        if other is None or other[0] != kind:
            continue
        _k, p1, d1 = other
        if kind == "point":
            if (p1 - p0).Length <= RELATED_MM:
                out.append((i, "concentric"))
            continue
        if abs(abs(d0.getAngle(d1)) % math.pi) > RELATED_RAD and abs(math.pi - d0.getAngle(d1)) > RELATED_RAD:
            continue
        v = p1 - p0
        if kind == "plane":
            if abs(v.dot(d0)) <= RELATED_MM:
                out.append((i, "coplanar"))
        else:
            off = v - d0 * v.dot(d0) if d0.Length else v
            if off.Length <= RELATED_MM:
                out.append((i, "coaxial"))
    return out


def face_find(body, pick=None, facing=None, type=None, of=None, largest=False, like=None):
    """The faces of a body's solid that a description names, each with its
    real name, so the next call can pass the name (owner, 29 Nov: a mirror
    tool takes face names; finding a face by what it is comes first, here).
    pick: a word pick ("top", "top.all", "z.max[1]", wordpick.py); facing
    [x, y, z]: the flat faces whose outward normal is within 1 deg of it;
    type: one surface type (cylinder …); of: only the faces a feature made;
    largest: only the largest. Nothing given: every face. It reads only."""
    from .. import orient

    tip, shape = tip_shape(body)
    who = tip.Label if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", str(tip.Label)) else tip.Name
    if pick is not None and any(x is not None and x is not False for x in (facing, type, of)) or (pick is not None and largest):
        raise ToolError("invalid_input", "pick: not with facing, type, of or largest — a word pick names its faces alone.")
    read_as = None
    if pick is not None:
        descs = word_descs(shape)
        # The tip's shape is in the Body's own frame (in_body_frame).
        pl = body.getGlobalPlacement() if hasattr(body, "getGlobalPlacement") else getattr(body, "Placement", None)
        idx, read_as = wordpick.resolve(descs, pick, word_frames(descs, pl, body.Label, world=False) if pl is not None else None)
    else:
        descs = face_descs(shape)
        if of is not None:
            descs = _mark_of(shape, descs, of, body)
        idx = [i for i, f in enumerate(descs) if of is None or of in (f.get("owners") or ())]
        if facing is not None:
            d = [float(c) for c in vec3(facing, "facing")]
            k = math.sqrt(sum(c * c for c in d))
            if k < 1e-9:
                raise ToolError("invalid_input", "facing: a direction [x, y, z], not zero.")
            cos = math.cos(math.radians(facesel.FACING_DEG))
            idx = [i for i in idx if descs[i].get("type") == "plane" and descs[i].get("normal") is not None
                   and sum(a * b / k for a, b in zip(descs[i]["normal"], d)) >= cos * (math.sqrt(sum(c * c for c in descs[i]["normal"])) or 1.0)]
        if type is not None:
            idx = [i for i in idx if descs[i].get("type") == type]
        if largest and idx:
            top = max(descs[i]["area"] for i in idx)
            idx = [i for i in idx if descs[i]["area"] >= top - facesel.TIE]
    rel = None
    if like is not None:
        # E19: the faces that share a plane or an axis with one face, by its FreeCAD name
        m = re.match(r"^(?:.+\.)?Face([1-9][0-9]*)$", str(like))
        if not m or int(m.group(1)) > len(shape.Faces):
            raise ToolError("invalid_input", f"like: a face of {body.Label} by its name (\"{who}.Face6\"), Face1..Face{len(shape.Faces)}.")
        rel = dict(related_faces(shape, int(m.group(1)) - 1))
        if rel == {} and _axis_of(shape.Faces[int(m.group(1)) - 1]) is None:
            raise ToolError("invalid_input", f"like: Face{m.group(1)} is neither flat nor round about an axis: no plane or axis to share.")
        idx = [i for i in idx if i in rel]
    rows = []
    for i in idx[:FIND_ROWS]:
        f = descs[i]
        n = f.get("normal")
        rows.append({"face": f"{who}.Face{i + 1}", "center": [round(c, 3) + 0.0 for c in f["center"]],
                     "normal": orient.axis_word(tuple(n)) if n is not None else None,
                     "normalVector": [round(c, 4) + 0.0 for c in n] if n is not None else None,
                     "area": round(float(f["area"]), 3), "type": f.get("type"), **({"relation": rel[i]} if rel else {})})
    out = {"body": body.Label, "matches": rows, "count": len(idx)}
    if rel is not None:
        out["tolerance"] = {"mm": RELATED_MM, "rad": RELATED_RAD}
    if len(idx) > FIND_ROWS:
        out["matchesLeftOut"] = len(idx) - FIND_ROWS
    if read_as:
        out["readAs"] = read_as
    return out


POINTS_MOST = 200


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def face_points(body, face, inset=None, occurrences=None, along=None, ends=None, across=None):
    """Points on one flat face of a body's solid, worked out by the hub from
    the face's measured box, so the model does no spacing arithmetic
    (owner, 30 Nov: "four holes on the top, evenly spaced"; the rule is
    always stated by the model, never guessed):
      inset d: the four corners of the face's box, d mm in from each edge;
      occurrences n, along x|y|z, ends "sameAsGap" | e mm, across "centre"
      | a coordinate: n points along that world axis on the face; with
      sameAsGap the ends get the same gap as between points (gap = length /
      (n + 1)); with e the first and last are e mm in from the edges.
    The face's normal must lie along a world axis. Reads only."""
    from .. import orient

    tip, shape = tip_shape(body)
    i = by_word(shape, face) if wordpick.is_pick(face) else None
    if i is None:
        m = re.fullmatch(r"(?:[A-Za-z_][A-Za-z0-9_]*\.)?Face(\d+)", str(face or "").strip())
        if not m or not 1 <= int(m.group(1)) <= len(shape.Faces):
            raise ToolError("invalid_input", f"face {face!r}: a word pick (\"top\", \"top.max[1]\") or a face name (\"Pad.Face6\"); "
                                             f"{body.Label}'s solid has Face1 to Face{len(shape.Faces)}.")
        i = int(m.group(1)) - 1
    f = shape.Faces[i]
    who = tip.Label if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", str(tip.Label)) else tip.Name
    name = f"{who}.Face{i + 1}"
    d = face_descs(shape)[i]
    n = d.get("normal")
    if d.get("type") != "plane" or n is None:
        raise ToolError("invalid_input", f"{name} is a {d.get('type')} face: points are laid on a flat face.")
    k = max(range(3), key=lambda j: abs(n[j]))
    if abs(abs(n[k]) - 1.0) > 1e-6:
        raise ToolError("invalid_input", f"{name}'s normal is {orient.axis_word(tuple(n))}, not along a world axis: points are laid on a face square to x, y or z.")
    bb = f.BoundBox
    lo, hi = (bb.XMin, bb.YMin, bb.ZMin), (bb.XMax, bb.YMax, bb.ZMax)
    plane = [a for a in range(3) if a != k]
    axes = "xyz"
    r = lambda v: round(float(v), 4) + 0.0
    out = {"body": body.Label, "face": name, "on": f"{axes[k]} {r(lo[k]):g}",
           "faceBox": {axes[a]: [r(lo[a]), r(hi[a])] for a in plane}}
    if inset is not None:
        if any(x is not None for x in (occurrences, along, ends, across)):
            raise ToolError("invalid_input", "inset: alone — or occurrences with along, ends and across.")
        if not is_num(inset) or inset < 0:
            raise ToolError("invalid_input", f"inset {inset!r}: mm, 0 or more, from each edge of the face's box.")
        a0, a1 = plane
        if 2 * inset >= hi[a0] - lo[a0] or 2 * inset >= hi[a1] - lo[a1]:
            raise ToolError("invalid_input", f"inset {inset:g}: the face's box is {r(hi[a0] - lo[a0]):g} by {r(hi[a1] - lo[a1]):g} mm; "
                                             f"two insets must be less than each side.")
        pts = []
        for u in (lo[a0] + inset, hi[a0] - inset):
            for v in (lo[a1] + inset, hi[a1] - inset):
                p = [0.0, 0.0, 0.0]
                p[k], p[a0], p[a1] = lo[k], u, v
                pts.append([r(c) for c in p])
        out.update({"points": pts, "rule": f"the corners of the face's box, {inset:g} mm in from each edge"})
        return _with_xy(out, k, n)
    choices = 'occurrences (a count), along (x, y or z on the face), ends ("sameAsGap" or mm from the edge) and across ("centre" or a coordinate)'
    missing = [k2 for k2, v2 in (("occurrences", occurrences), ("along", along), ("ends", ends), ("across", across)) if v2 is None]
    if missing:
        raise ToolError("invalid_input", f"{', '.join(missing)}: missing. Give inset, or {choices}. The hub uses no spacing rule of its own.")
    if not isinstance(occurrences, int) or isinstance(occurrences, bool) or not 1 <= occurrences <= POINTS_MOST:
        raise ToolError("invalid_input", f"occurrences {occurrences!r}: a whole count, 1 to {POINTS_MOST}.")
    ax = str(along).strip().lower()
    if ax not in ("x", "y", "z") or axes.index(ax) == k:
        on = " or ".join(axes[a] for a in plane)
        raise ToolError("invalid_input", f"along {along!r}: {on} (the face lies square to {axes[k]}).")
    a0 = axes.index(ax)
    a1 = next(a for a in plane if a != a0)
    L = hi[a0] - lo[a0]
    if ends == "sameAsGap":
        gap = L / (occurrences + 1)
        us = [lo[a0] + gap * (j + 1) for j in range(occurrences)]
        rule = f"{occurrences} along {ax}, the ends the same as the gap: gap {r(gap):g} mm"
        out["gap"] = r(gap)
    elif is_num(ends) and not isinstance(ends, bool):
        e = float(ends)
        if e < 0 or 2 * e > L:
            raise ToolError("invalid_input", f"ends {ends!r}: mm from each edge, 0 to {r(L / 2):g} (the face is {r(L):g} mm along {ax}).")
        if occurrences == 1:
            us = [(lo[a0] + hi[a0]) / 2]
            rule = f"1 along {ax}: the middle"
        else:
            pitch = (L - 2 * e) / (occurrences - 1)
            us = [lo[a0] + e + pitch * j for j in range(occurrences)]
            rule = f"{occurrences} along {ax}, the first and last {e:g} mm from the edges: pitch {r(pitch):g} mm"
            out["pitch"] = r(pitch)
    else:
        raise ToolError("invalid_input", f"ends {ends!r}: \"sameAsGap\" or mm from each edge.")
    if across == "centre" or across == "center":
        v = (lo[a1] + hi[a1]) / 2
    elif is_num(across) and not isinstance(across, bool):
        v = float(across)
        if not lo[a1] - 1e-6 <= v <= hi[a1] + 1e-6:
            raise ToolError("invalid_input", f"across {across!r}: a {axes[a1]} on the face, {r(lo[a1]):g} to {r(hi[a1]):g}.")
    else:
        raise ToolError("invalid_input", f"across {across!r}: \"centre\" or a {axes[a1]} on the face.")
    pts = []
    for u in us:
        p = [0.0, 0.0, 0.0]
        p[k], p[a0], p[a1] = lo[k], u, v
        pts.append([r(c) for c in p])
    out.update({"points": pts, "rule": rule + f", at {axes[a1]} {r(v):g}"})
    return _with_xy(out, k, n)


def _with_xy(out, k, n):
    """On a face whose normal is +Z: sketchXY, the points as [x, y]. A
    sketch made on that face with sketch_new { face } is lined up with the
    world there, so its x and y are world x and y (its answer's frame says
    so); on other faces the frame is read from that answer."""
    if k == 2 and n[2] > 0:
        out["sketchXY"] = [[p[0], p[1]] for p in out["points"]]
    return out


def extrude_direction(feat):
    """A pad's or pocket's FreeCAD Direction as an axis word, and its
    Reversed: { along: "+Z", reversed: false }; a hole's drill direction
    (against its sketch's normal, the other way when Reversed). FreeCAD's
    FeatureExtrude::computeDirection writes Direction; buildExtrusion turns
    the extrusion the other way when Reversed is true. None for other
    features or when not read."""
    from .. import orient

    try:
        t = str(getattr(feat, "TypeId", ""))
        if t == "PartDesign::Hole":
            # FreeCAD's Hole drills against its sketch's normal; Reversed
            # turns it (the card's does line). The normal is the sketch's
            # world placement's z.
            prof = getattr(feat, "Profile", None)
            sk = prof[0] if isinstance(prof, (list, tuple)) else prof
            n = sk.getGlobalPlacement().Rotation.multVec(FreeCAD.Vector(0, 0, 1))
            sg = 1.0 if feat.Reversed else -1.0
            return {"along": orient.axis_word((sg * n.x, sg * n.y, sg * n.z)), "reversed": bool(feat.Reversed)}
        if t not in ("PartDesign::Pad", "PartDesign::Pocket"):
            return None
        d = feat.Direction
        return {"along": orient.axis_word((d.x, d.y, d.z)), "reversed": bool(feat.Reversed)}
    except Exception:  # noqa: BLE001 - a reading only
        return None


MADE_FACES = 8  # the made faces an answer gives, largest first
MADE_SHAPE_FACES = 2000  # past this many faces on the feature's shape, not worked out


def made_faces(feat):
    """The flat faces a feature made that its shape keeps (ranking item 10,
    28 Nov): those of its Shape that lie on its AddSubShape, as
    { face: "Pad.Face7", normal: "+Z", offset, area, at }, largest first, at
    most MADE_FACES. offset is the plane's distance from the world origin
    along normal. Returns (faces, leftOut, notRead)."""
    from .. import orient

    try:
        shape = feat.Shape
        if shape is None or shape.isNull() or not getattr(feat, "AddSubShape", None) or feat.AddSubShape.isNull():
            return [], 0, None
        if len(shape.Faces) > MADE_SHAPE_FACES:
            return [], 0, {"reason": "limit", "faces": len(shape.Faces), "limit": MADE_SHAPE_FACES}
        descs = _mark_of(shape, face_descs(shape), feat.Name, body=None, names=())
    except ToolError:
        return [], 0, None
    except Exception:  # noqa: BLE001 - a reading only
        return [], 0, {"reason": "notRead"}
    rows = []
    for i, d in enumerate(descs):
        if feat.Name not in (d.get("owners") or ()) or d.get("type") != "plane" or not d.get("normal"):
            continue
        n, at = d["normal"], d["at"]
        # By its Label as the other answers name it; by its Name when the Label has a space or sign.
        who = feat.Label if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", str(feat.Label)) else feat.Name
        rows.append({"face": f"{who}.Face{i + 1}", "normal": orient.axis_word(tuple(n)),
                     "offset": round(sum(a * b for a, b in zip(n, at)), 3) + 0.0, "area": round(d["area"], 2) + 0.0,
                     "at": [round(c, 3) + 0.0 for c in d["center"]]})
    rows.sort(key=lambda r: -r["area"])
    return rows[:MADE_FACES], max(0, len(rows) - MADE_FACES), None


def all_flat_faces(o):
    """s1130a QA 5.8 (s1129c fix 9): the flat faces of a Part object's
    shape, in the form of made_faces ({ face: "Box.Face6", normal, offset,
    area, at }), largest first, at most MADE_FACES: a Part primitive made
    all of its faces. Returns (faces, leftOut); ([], 0) when not read."""
    from .. import orient

    try:
        shape = o.Shape
        if shape is None or shape.isNull() or len(shape.Faces) > MADE_SHAPE_FACES:
            return [], 0
        descs = face_descs(shape)
    except Exception:  # noqa: BLE001 - a reading only
        return [], 0
    who = o.Label if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", str(o.Label)) else o.Name
    rows = []
    for i, d in enumerate(descs):
        if d.get("type") != "plane" or not d.get("normal"):
            continue
        n, at = d["normal"], d["at"]
        rows.append({"face": f"{who}.Face{i + 1}", "normal": orient.axis_word(tuple(n)),
                     "offset": round(sum(a * b for a, b in zip(n, at)), 3) + 0.0, "area": round(d["area"], 2) + 0.0,
                     "at": [round(c, 3) + 0.0 for c in d["center"]]})
    rows.sort(key=lambda r: -r["area"])
    return rows[:MADE_FACES], max(0, len(rows) - MADE_FACES)


def _by_selector(shape, q, body=None, names=()):
    """(index, descs) of the one face a selector names on the shape."""
    descs = face_descs(shape)
    _, of, _ = facesel.check(q)
    if of is not None:
        descs = _mark_of(shape, descs, of, body, names)
    return facesel.select(descs, q), descs


class AnchorReader:
    """What anchors.py reads from a document: an object by its Name or Label
    (a Label two objects share is refused with both), its shape's bounding
    box in the world, and its faces as facesel describes them."""

    def __init__(self, doc):
        self.doc = doc

    def _obj(self, name):
        o = self.doc.getObject(name) if self.doc is not None else None
        if o is None and self.doc is not None:
            hits = self.doc.getObjectsByLabel(name)
            if len(hits) > 1:
                raise ToolError("invalid_input", f"anchor: {len(hits)} objects are labelled {name!r} ({', '.join(h.Name for h in hits)}) — give the name.")
            o = hits[0] if hits else None
        if o is None or not hasattr(o, "Shape") or o.Shape.isNull():
            raise ToolError("not_found", f"anchor: no object with a shape named or labelled {name!r} in {getattr(self.doc, 'Label', 'the document')}.")
        return o

    def bounds(self, name):
        o = self._obj(name)
        b = o.Shape.BoundBox
        return (b.XMin, b.YMin, b.ZMin), (b.XMax, b.YMax, b.ZMax), o.Label

    def faces(self, name):
        o = self._obj(name)
        return word_descs(o.Shape), o.Label


def anchor_vec3(v, what):
    """A point input with an anchor in it, as a FreeCAD Vector; None when v
    holds none (or no call gave a reader)."""
    from .. import anchors

    if not (isinstance(v, str) and anchors.is_anchor(v)) and not (isinstance(v, (list, tuple)) and any(anchors.is_anchor(x) for x in v)):
        return None
    r = anchors.reader()
    if r is None:
        return None
    got = anchors.vec3(r, v, what)
    return V(*got) if got is not None else None


def word_descs(shape):
    """face_descs with each face's own name (Face1 …), for word picks."""
    return [dict(d, name=f"Face{i + 1}") for i, d in enumerate(face_descs(shape))]


def word_frames(descs, pl, of, world=True):
    """{ world, own, of } for wordpick.resolve (E20, approved 1 Dec): the
    descriptions in the world's frame and in the frame of the object of
    placement pl, when pl turns it (a rotation other than none); None when
    it does not, so a side word reads one way. world: the descriptions are
    the world's (a Part object's or a Body's Shape); False: they are the
    object's own (a feature's shape inside a Body)."""
    try:
        r = pl.Rotation
        if r.isIdentity() if hasattr(r, "isIdentity") else abs(r.Angle) < 1e-9:
            return None
        V = FreeCAD.Vector
        rot = [[r.multVec(V(*[1.0 if k == j else 0.0 for k in range(3)]))[i] for j in range(3)] for i in range(3)]
        base = (float(pl.Base.x), float(pl.Base.y), float(pl.Base.z))
        if world:
            return {"world": descs, "own": wordpick.turned(descs, rot, base, inverse=True), "of": of}
        return {"world": wordpick.turned(descs, rot, base), "own": descs, "of": of}
    except Exception:  # noqa: BLE001 - not read: one reading, as before
        return None


def by_word(shape, q):
    """The index of the one face a word pick names ("top", "top.max[2]",
    "z.min[1]": wordpick.py). A pick that names several faces is refused here:
    this input takes one face."""
    descs = word_descs(shape)
    idx, _ = wordpick.resolve(descs, q, word_frames(descs, shape.Placement, "the shape"))
    if len(idx) != 1:
        raise ToolError("invalid_input", f"{q!r} names {len(idx)} faces ({', '.join(descs[i]['name'] for i in idx)}); this input takes one face — "
                                         f"give one place, for example \"{wordpick.parse(q)['word']}.max[1]\".")
    return idx[0]


def find_face(shape, q, tol=0.5, body=None, names=()):
    """The face a query names: at [x,y,z] on it (within tol mm), normal
    [x,y,z] outward there (within 15°); or a selector { side: "+z", of,
    largest } (facesel.py) that must match one face. Returns (index, face).
    body / names: the body, to read a selector's of."""
    if facesel.is_selector(q):
        i, _ = _by_selector(shape, q, body, names)
        return i, shape.Faces[i]
    if wordpick.is_pick(q):
        i = by_word(shape, q)
        return i, shape.Faces[i]
    if not isinstance(q, dict) or "at" not in q:
        raise ToolError("invalid_input", f"{facesel.FORMS} — not its index or name (they change after edits).")
    p = vec3(q["at"], "face.at")
    n = vec3(q["normal"], "face.normal") if q.get("normal") is not None else None
    tol = float(q.get("tol", tol))
    vx = Part.Vertex(p)
    cands = []
    for i, f in enumerate(shape.Faces):
        d = f.distToShape(vx)[0]
        if d > max(tol, 5.0) * 4:
            continue
        nn = _normal_at(f, f.distToShape(vx)[1][0][0]) if d > 1e-9 else _normal_at(f, p)
        cands.append((d, i, f, nn))
    cands.sort(key=lambda c: c[0])
    for d, i, f, nn in cands:
        if d <= tol and (n is None or _angle(nn, n) <= 15.0):
            return i, f
    near = [{"center": geo.vec(f.CenterOfMass), "normal": geo.vec(nn) if nn is not None else None, "distance": round(d, 3)} for d, i, f, nn in cands[:5]]
    raise ToolError("not_found", f"No face within {tol} mm of {geo.vec(p)}" + (f" facing {geo.vec(n)}" if n is not None else "") + f". Nearest faces: {near or 'none'} — give a point on the face and its outward normal.")


def face_pick(body, ref):
    """The form that picks the face ref names on the body's solid, for an
    answer the next call can copy: { side, … } when one picks it alone,
    else { at, normal }."""
    _, shape = tip_shape(body)
    sel = facesel.is_selector(ref)
    if sel:
        i, descs = _by_selector(shape, ref, body)
    else:
        i, _ = find_face(shape, ref, body=body)
        descs = face_descs(shape)
    return facesel.copyable(descs, i, ref if sel else None)


def face_pick_said(body, ref):
    """face_pick's form, and with it which face a { side } selector took
    when it had a choice, in words (facesel.pick_words; None when it had
    none, or for { at, normal })."""
    _, shape = tip_shape(body)
    if wordpick.is_pick(ref):
        i = by_word(shape, ref)
        return facesel.copyable(face_descs(shape), i, None), f"{ref!r} read as Face{i + 1} of the body's solid"
    if not facesel.is_selector(ref):
        return face_pick(body, ref), None
    i, descs = _by_selector(shape, ref, body)
    return facesel.copyable(descs, i, ref), facesel.pick_words(descs, i, ref)


def face_name(link):
    """The real name of the face a plane_ref link holds: "Pad.Face6"."""
    o, subs = link[0], link[1]
    sub = subs[0] if subs else ""
    who = o.Label if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", str(o.Label)) else o.Name
    return f"{who}.{sub}" if sub else who


def face_read_as(body, ref):
    """For a word pick: "'top.max[1]' read as Face6 of the body's solid";
    None for a face name."""
    if not wordpick.is_pick(ref):
        return None
    _, shape = tip_shape(body)
    i = by_word(shape, ref)
    return f"{ref!r} read as Face{i + 1} of the body's solid"


EDGE_KEYS = ("near", "face", "all", "kind", "tol")
FACE_KEYS = ("at", "normal", "tol")


def _edges_legacy(shape, q, names=()):
    """The older edge forms: { near } the edge nearest a point (within 1
    mm), { face: { at, normal } } every edge of a face, { all: true };
    kind: line | circle filters any of them."""
    unknown = sorted(k for k in q if k not in EDGE_KEYS) if isinstance(q, dict) else []
    if unknown:
        # 24 Nov QA: an unknown key (position) was dropped without a word,
        # and the wrong edges were rounded. No key is guessed or left out.
        from .refs import FILTER_KEYS

        raise ToolError("invalid_input", f"edges: {', '.join(unknown)} is not a key of an edge query. Keys: {', '.join(EDGE_KEYS)}; "
                                         f"or shape_query's filters ({', '.join(sorted(FILTER_KEYS))}). Nothing was changed.")
    edges = shape.Edges
    if q.get("all"):
        idx = list(range(len(edges)))
    elif "near" in q:
        p = Part.Vertex(vec3(q["near"], "edges.near"))
        ds = sorted((e.distToShape(p)[0], i) for i, e in enumerate(edges))
        tol = float(q.get("tol", 1.0))
        if not ds or ds[0][0] > tol:
            close = [{"edge": geo.vec(edges[i].CenterOfMass), "distance": round(d, 3)} for d, i in ds[:4]]
            raise ToolError("not_found", f"No edge within {tol} mm of {q['near']}: nearest edges (their mid-points) {close} — give a point on the edge.")
        idx = [ds[0][1]]
    elif "face" in q:
        _, f = find_face(shape, q["face"], names=names)
        idx = [i for i, e in enumerate(edges) if any(e.isSame(fe) for fe in f.Edges)]
    else:
        raise ToolError("invalid_input", "edges: each one { near } | { face } | { all: true }, a reference (\"Edge3\", \"Body.Edge3\") or shape_query's filters.")
    kind = q.get("kind")
    if kind:
        want = {"line": "Line", "circle": "Circle"}.get(kind)
        if not want:
            raise ToolError("invalid_input", "edges.kind: line or circle.")
        idx = [i for i in idx if type(edges[i].Curve).__name__ == want]
    return [(f"Edge{i + 1}", edges[i]) for i in idx]


EDGES_FORM = ('edges: one selector — "Edge3", { near: [x, y, z] }, { face: { side: "+z" } }, { all: true } or shape_query\'s filters such as '
              '{ type: "line", axis: "z" } — or a list of references ["Edge3", "Edge5"]. A list of selector objects is not taken: make one call '
              "for each selector, or take the references from shape_query and give them as a list (one feature).")


def edges_form(q):
    """The edges input as a list for find_edges: one selector (an object or a
    reference) is a list of one, and a list holds references only. A list that
    holds an object, a number or a list is refused with the form (27 Nov:
    one selector, or a list of references)."""
    if isinstance(q, (str, dict)):
        return [q]
    if isinstance(q, list) and all(isinstance(x, str) for x in q):
        return q
    if q is None or q == []:
        return q
    raise ToolError("invalid_input", EDGES_FORM)


def edge_word_split(text):
    """("top", "rear") for an edge word: two face picks one after the other,
    "top.rear", "top.max[1].rear" (owner, 30 Nov). None when text is not one."""
    if not isinstance(text, str):
        return None
    parts = text.strip().split(".")
    for j in range(1, len(parts)):
        head = parts[j].split("[")[0]
        if head in wordpick.SIDE_WORDS:
            a, b = ".".join(parts[:j]), ".".join(parts[j:])
            if wordpick.is_pick(a) and wordpick.is_pick(b):
                return a, b
    return None


def edge_by_words(shape, text):
    """The name of the one edge where the faces of two face picks meet
    ("top.rear": the one top face and the one rear face). Each pick must name
    one face; 0 or 2+ shared edges are refused with what is there. Read from
    the shape's own edges (isSame); nothing guessed."""
    a, b = edge_word_split(text)
    fa, fb = by_word(shape, a), by_word(shape, b)
    A, B = shape.Faces[fa], shape.Faces[fb]
    shared = [i for i, e in enumerate(shape.Edges) if any(e.isSame(x) for x in A.Edges) and any(e.isSame(x) for x in B.Edges)]
    if len(shared) != 1:
        rows = [f"Edge{i + 1} (mid {geo.vec(shape.Edges[i].CenterOfMass)})" for i in shared[:6]]
        raise ToolError("invalid_input", f"{text!r}: Face{fa + 1} ({a}) and Face{fb + 1} ({b}) share {len(shared)} edges"
                                         + (f": {', '.join(rows)}" if rows else "") + " — give the edge's name.")
    return f"Edge{shared[0] + 1}"


def find_edges(shape, queries, names=()):
    """Edge names (Edge1 …) for queries (families/refs.py): a reference
    "Edge3" / "Body.Edge3" (a face's reference: its edges), shape_query's
    filters, or the older { near: [x,y,z] } the edge nearest a point (within
    1 mm), { face: { at, normal } } every edge of a face, { all: true } every
    edge, kind: line | circle filtering any of them; one or a list."""
    from . import refs

    if not queries:
        raise ToolError("invalid_input", EDGES_FORM + " kind: line | circle filters.")
    # Edge words ("top.rear"), read as the edge's own name first.
    queries = [edge_by_words(shape, q) if edge_word_split(q) else q for q in queries] if isinstance(queries, list) else \
        (edge_by_words(shape, queries) if edge_word_split(queries) else queries)
    try:
        got = refs.pick(shape, queries, "edge", "edges", legacy=lambda q: _edges_legacy(shape, q, names), is_legacy=refs.legacy_of(EDGE_KEYS), names=names)
    except ToolError as e:
        if e.message == "edges: nothing matched.":
            raise ToolError("not_found", "The queries matched no edge (kind filtered them all out?).") from None
        raise
    return [n for n, _ in got]


EDGES_SHOWN = 12  # edges an answer describes one by one; the rest are counted
EDGES_SIDED = 200  # edges sorted into outside and inside; past this, not


def _dir_rec(d):
    """"x", "z" … for a direction along an axis (within 1°), else [x, y, z] (numbers)."""
    for i, ax in enumerate("xyz"):
        if abs(d[i]) >= math.cos(math.radians(1.0)):
            return ax
    return [rl.n2(c) for c in d]


def edge_words(shape, names, cap=EDGES_SHOWN):
    """Each edge of names on shape as a record (28 Nov: answers are
    records): { edge: "Edge9", kind: "line", along: "y", length: 60, mid:
    [40, 0, 0], side: "outside" | "inside" } and for a circle or an arc
    { kind: "circle" | "arc", radius, about: the axis }. along and about are
    an axis name ("x") when the direction is along it within 1 degree, else
    [x, y, z]. side is left out when it is not known (smooth edge, or more
    than EDGES_SIDED edges). At most cap records (24 Nov QA: an answer that
    named the edges only let a wrong choice of edges pass unseen); how many
    were given is the result's edgesGiven and edgesNotShown."""
    from .measure import describe_edge

    edges = shape.Edges
    sides = edge_sides(shape, names)
    out = []
    for k, n in enumerate(names[:cap]):
        try:
            i = int(str(n)[4:])
            d = describe_edge(edges[i - 1], i)
        except Exception:  # noqa: BLE001 - a name that is not an edge stays as it is
            out.append({"edge": str(n)})
            continue
        t = d.get("type", "edge")
        rec = {"edge": str(n)}
        if t == "line" and d.get("dir"):
            rec.update(kind="line", along=_dir_rec(d["dir"]))
        elif "radius" in d:
            rec.update(kind="circle" if d.get("closed") else "arc", radius=rl.n2(d["radius"]), about=_dir_rec(d["axis"]))
        else:
            rec["kind"] = t
        rec["length"] = rl.n2(d["length"])
        rec["mid"] = [rl.n2(c) for c in d["mid"]]
        if sides and sides[k]:
            rec["side"] = sides[k]
        out.append(rec)
    return out


def edge_sides(shape, names):
    """"outside", "inside" or None for each edge of names on shape
    (measure.edge_side); [] when there are too many to look at."""
    if len(names) > EDGES_SIDED:
        return []
    from .measure import edge_side

    edges = shape.Edges
    out = []
    for n in names:
        try:
            out.append(edge_side(shape, edges[int(str(n)[4:]) - 1]))
        except Exception:  # noqa: BLE001 - not an edge: not known
            out.append(None)
    return out


def find_faces(shape, queries, names=()):
    """Face names for queries (families/refs.py): a reference "Face8" /
    "Body.Face8", shape_query's filters, or the older { at: [x,y,z],
    normal: [x,y,z] } — by where they are; one or a list."""
    from . import refs

    if not queries:
        raise ToolError("invalid_input", "faces: [{ side: \"+z\" } | { at: [x,y,z], normal: [x,y,z] } | \"Face8\" | shape_query's filters { type, normal, near, … }, …] — by where they are, not by index.")

    def legacy(q):
        i, f = find_face(shape, q, names=names)
        return [(f"Face{i + 1}", f)]

    old = refs.legacy_of(FACE_KEYS, lambda q: "at" in q)
    return [n for n, _ in refs.pick(shape, queries, "face", "faces", legacy=legacy,
                                    is_legacy=lambda q: facesel.is_selector(q) or old(q), names=names)]


# ---- after a change ------------------------------------------------------------------------

def broken(doc):
    out = []
    for o in doc.Objects:
        try:
            ok = o.isValid()
        except Exception:
            ok = "Invalid" not in o.State
        if not ok:
            out.append({"object": o.Label, "type": short(o), "error": (status_words(o) if hasattr(o, "getStatusString") else "invalid")})
    return out


def newly_broken(doc):
    """broken(doc) less the objects that were already failing when the call
    in hand began (the hub's health check knows them: health.failing_before).
    What a guard refuses a change for: a change is not to blame for what
    was red before it, and a document with one old failure in it refused
    every guarded change (a cell set in a new, empty sheet, live)."""
    try:
        from .. import health

        was = health.failing_before(doc)
    except Exception:
        was = set()
    if not was:
        return broken(doc)
    labels = set()
    for o in doc.Objects:
        if o.Name in was:
            labels.add(o.Label)
    return [b for b in broken(doc) if b["object"] not in labels]


def shape_valid(body):
    """FreeCAD's shape check of the body's shape (Shape.isValid): True or
    False; { notChecked: { faces, limit } } when it was not run (more faces
    than health.FACES_VALID); None when it could not be read."""
    try:
        sh = body.Shape
        if sh is None or sh.isNull():
            return None
        from ..health import FACES_VALID

        if len(sh.Faces) > FACES_VALID:
            return {"notChecked": {"faces": len(sh.Faces), "limit": FACES_VALID}}
        return bool(sh.isValid())
    except Exception:  # noqa: BLE001 - not known: not said
        return None


def body_reading(body):
    s = body.Shape
    if s is None or s.isNull() or not s.Solids:
        return {"body": body.Label, "solid": False}
    return {"body": body.Label, **geo.stats(s)}


def profile_words(feat):
    """Why a feature's sketch makes no face, or "": no geometry, an open
    outline, or outlines that cross or touch each other."""
    try:
        prof = getattr(feat, "Profile", None)
        sk = prof[0] if isinstance(prof, (list, tuple)) else prof
        if sk is None or not hasattr(sk, "Shape"):
            return ""
        name = sk.Label
        geo = [g for i, g in enumerate(getattr(sk, "Geometry", ()) or ()) if not sk.getConstruction(i)] if hasattr(sk, "getConstruction") else list(getattr(sk, "Geometry", ()) or ())
        if not geo:
            return f"The sketch {name} has no geometry that is not construction geometry."
        wires = list(sk.Shape.Wires)
        opened = [i for i, w in enumerate(wires) if not w.isClosed()]
        if opened:
            return f"The sketch {name} has {len(opened)} open wire{'s' if len(opened) > 1 else ''} (sketch_state gives the open ends)."
        for i in range(len(wires)):
            for j in range(i + 1, len(wires)):
                if wires[i].distToShape(wires[j])[0] < 1e-6:
                    return f"In the sketch {name}, wire {i + 1} and wire {j + 1} cross or touch."
    except Exception:  # noqa: BLE001 - a reading only
        return ""
    return ""


def round_holes(shape):
    """(count, radii) of the round holes in a solid (s1130a QA 5.4: the brief
    says compare holes, and only pd_hole counted them): a hole is a full
    cylindrical face whose normal points to its axis (material around it);
    faces that share an axis line and a radius are one hole."""
    seen = []
    try:
        for f in shape.Faces:
            srf = f.Surface
            if type(srf).__name__ != "Cylinder":
                continue
            u0, u1, v0, v1 = f.ParameterRange
            if abs((u1 - u0) - 2 * math.pi) > 1e-6:
                continue
            mid = f.valueAt((u0 + u1) / 2, (v0 + v1) / 2)
            n = f.normalAt((u0 + u1) / 2, (v0 + v1) / 2)
            ax, c = srf.Axis, srf.Center
            off = (mid - c) - ax * (mid - c).dot(ax)
            if off.Length < 1e-9 or n.dot(off) >= 0:
                continue  # a boss or a pin: the material is inside the cylinder
            r = round(float(srf.Radius), 3)
            # one key per axis line: the point of the line nearest the origin
            foot = c - ax * c.dot(ax)
            key = (r, round(foot.x, 3), round(foot.y, 3), round(foot.z, 3), round(abs(ax.x), 4), round(abs(ax.y), 4), round(abs(ax.z), 4))
            if key not in seen:
                seen.append(key)
    except Exception:  # noqa: BLE001 - not read
        return None
    return len(seen), sorted({k[0] for k in seen})


def revolve_facts(feat):
    """One or two sentences for a Revolution or Groove FreeCAD refused
    (s1130a QA 5.9), measured in the profile sketch's own frame: the
    sketch's plane and normal; the profile's span in sketch x and y; the
    axis (its line in the sketch, or that it is square to the sketch's
    plane); and the sketch's own axes as world axes. None when not read."""
    from .. import orient

    try:
        prof = getattr(feat, "Profile", None)
        sk = prof[0] if isinstance(prof, (list, tuple)) else prof
        if sk is None or sk.Shape.isNull():
            return None
        gp = sk.getGlobalPlacement()
        inv = gp.inverse()
        rot = gp.Rotation
        V = FreeCAD.Vector
        loc = sk.Shape.copy()
        loc.transformShape(inv.toMatrix())
        bb = loc.BoundBox
        r = lambda v: f"{round(v, 2) + 0.0:g}"  # noqa: E731
        n = rot.multVec(V(0, 0, 1))
        hx, vy = rot.multVec(V(1, 0, 0)), rot.multVec(V(0, 1, 0))
        out = [f"{sk.Label}'s normal is {orient.axis_word((n.x, n.y, n.z))}; its profile spans sketch x {r(bb.XMin)}..{r(bb.XMax)}, "
               f"y {r(bb.YMin)}..{r(bb.YMax)}. Its own axes: H_Axis (sketch x, {orient.axis_word((hx.x, hx.y, hx.z))}), "
               f"V_Axis (sketch y, {orient.axis_word((vy.x, vy.y, vy.z))})."]
        ax = getattr(feat, "ReferenceAxis", None)
        if ax and ax[0] is not None:
            obj, subs = ax[0], [x for x in (ax[1] or []) if x]
            sub = subs[0] if subs else ""
            name = f"{obj.Label}{'.' + sub if sub else ''}"
            if obj is sk and sub in ("H_Axis", "V_Axis"):
                p0, d = (V(0, 0, 0), V(1, 0, 0)) if sub == "H_Axis" else (V(0, 0, 0), V(0, 1, 0))
            else:
                if sub.startswith("Edge"):
                    e = obj.Shape.getElement(sub)
                    a, b = e.Vertexes[0].Point, e.Vertexes[-1].Point
                    gpt, gdir = a, b - a
                else:
                    pl = obj.getGlobalPlacement() if hasattr(obj, "getGlobalPlacement") else obj.Placement
                    # An origin axis (App::Line) runs along its own x, turned by
                    # its Placement (live, 1 Dec: Y_Axis read along its y was
                    # said to be square to the sketch's y); a datum line along z.
                    own = V(1, 0, 0) if str(getattr(obj, "TypeId", "")) == "App::Line" else V(0, 0, 1)
                    gpt, gdir = pl.Base, pl.Rotation.multVec(own)
                p0 = inv.multVec(gpt)
                d = inv.Rotation.multVec(gdir)
            if d.Length < 1e-12:
                return " ".join(out)
            d = V(d.x / d.Length, d.y / d.Length, d.z / d.Length)
            if abs(d.z) > 1 - 1e-6:
                out.append(f"The axis {name} is square to {sk.Label}'s plane.")
            elif abs(d.y) < 1e-6:
                out.append(f"The axis {name} is the line sketch y {r(p0.y)}, along sketch x.")
            elif abs(d.x) < 1e-6:
                out.append(f"The axis {name} is the line sketch x {r(p0.x)}, along sketch y.")
            else:
                out.append(f"The axis {name} runs through sketch ({r(p0.x)}, {r(p0.y)}) along [{r(d.x)}, {r(d.y)}, {r(d.z)}].")
        return " ".join(out)
    except Exception:  # noqa: BLE001 - a reading only
        return None


def settle(session, body, feat, tool, before=None, must_change=None, hint="", seen=None):
    """Recompute; refuse (the call's transaction is rolled back) if FreeCAD
    reports that the feature or anything after it failed, with FreeCAD's
    own error; else the body's reading, with result first
    (agentlink/resultline.py). seen: the edge words of a fillet or chamfer,
    when the tool has them.

    Facts only (27 Nov): what FreeCAD kept is kept. A feature that changed
    no volume, and a dress-up whose shape FreeCAD's check says is not
    valid, are answered with the measured fact (volumeChange 0; valid:
    false). must_change and hint are taken and not used: no call is refused
    for its result, and no words of the authors follow FreeCAD's error. The
    measured facts that follow it: the sketch's own state when FreeCAD says
    the profile makes no face, and the body's AllowCompound when FreeCAD
    refuses several solids."""
    doc = session.doc
    doc.recompute()
    bad = newly_broken(doc)  # not what was failing before the call
    if bad:
        mine = [b for b in bad if feat is not None and b["object"] == feat.Label]
        first = (mine or bad)[0]
        fact = ""
        if "shape object is empty" in first["error"].lower() or "wire is not closed" in first["error"].lower():
            # The profile makes no face (live, 22 Nov: a circle across the
            # outline's edge, twice): the sketch's measured state.
            fact = profile_words(feat)
        if "topods::wire" in first["error"].lower() or ("wire" in first["error"].lower() and "Pipe" in str(getattr(feat, "TypeId", ""))):
            # s1127f QA: pd_pipe refused with "TopoDS::Wire" and no word on
            # which input: each input's wires, as measured.
            fact = pipe_wire_words(feat)
        tid = str(getattr(feat, "TypeId", ""))
        if "Loft" in tid or "Pipe" in tid:
            # s1129a QA fix 1: loft and pipe failures gave FreeCAD's text only;
            # the profiles' planes, as measured, say where they lie.
            geom = section_facts(feat)
            if geom:
                fact = (fact + " " if fact else "") + geom
        if "Revolution" in tid or "Groove" in tid:
            # s1130a QA 5.9: "Revolve axis intersects the sketch" and "Axis
            # must not be perpendicular" gave FreeCAD's text only; the
            # profile's span and the axis, measured in the sketch's frame.
            geom = revolve_facts(feat)
            if geom:
                fact = (fact + " " if fact else "") + geom
        if "multiple solids" in first["error"].lower():
            # FreeCAD 1.1: a body takes several solids only while its
            # AllowCompound is true (the default).
            fact = f"AllowCompound is false on {body.Label}."
        raise ToolError("failed", f"{first['object']} ({first['type']}) failed: {first['error']}" + (f"; also broken: {[b['object'] for b in bad if b is not first]}" if len(bad) > 1 else "") + f" — nothing was kept.{(' ' + fact) if fact else ''}")
    valid = shape_valid(body)
    out = {**({"feature": feat.Label, "type": short(feat)} if feat is not None else {}), **({} if valid is None else {"validNotChecked": valid["notChecked"]} if isinstance(valid, dict) else {"valid": valid}), **body_reading(body)}
    stored = stored_values(feat)
    if stored:
        out["stored"] = stored
    placed = geo.placement_fact(body)
    if placed:
        # The boxes of this answer are the world's; the body's sketch planes
        # (XY, XZ, YZ) and axes are the body's own, placed so.
        out["bodyPlacement"] = placed
    if "box" in out:
        # Where the body is, not only its size (24 Nov QA: a centred
        # sketch on XZ gave the right size 40 as z -20..20, in 7 of 9 runs).
        try:
            out["bounds"] = span_rec(geo.bound_box(body.Shape))
        except Exception:  # noqa: BLE001 - a reading only
            pass
        rh = round_holes(body.Shape)
        if rh is not None:
            out["roundHoles"] = rh[0]
            if rh[0]:
                out["holeRadii"] = rh[1]
    keep = {}
    # The body rebuilt before this call's own change (FreeCAD rebuilds a
    # feature when its sketch leaves edit, as the window does): the volume
    # the last answer gave and the volume this call started from (28 Nov,
    # owner: match FreeCAD; say it, measured).
    vols = session.__dict__.setdefault("_body_volumes", {}) if session is not None else {}
    # One body of one document (s1129b QA fix 7: 10 of 14 rebuiltBefore lines
    # compared a new document's first Pad with a body of another document).
    bname = getattr(body, "Name", None) or getattr(body, "Label", None)
    # By the document's identity (its Uid), not its name: a new document can
    # take the name of one closed before (s1130a QA, rebuiltBefore).
    _d = getattr(body, "Document", None)
    bdoc = str(getattr(_d, "Uid", "") or "") or getattr(_d, "Name", None)
    bkey = (bdoc, bname) if bname else None
    was = vols.get(bkey)
    if before is not None and was is not None and abs(was - before) > max(0.01, 1e-7 * abs(before)):
        out["rebuiltBefore"] = {"volumeWas": rl.n2(was), "volumeBefore": rl.n2(before)}
    if "volume" in out and bkey:
        vols[bkey] = out["volume"]
    if before is not None and "volume" in out:
        delta = out["volume"] - before
        out["volumeChange"] = round(delta, 2) + 0.0  # never "-0.0"
        tid = str(getattr(feat, "TypeId", ""))
        # s1129c QA fix 2: also a volume change of the wrong sign for the
        # feature's kind (5 pipe answers had a negative volume and no words).
        wrong_sign = (delta < -0.01 and "Additive" in tid) or (delta > 0.01 and "Subtractive" in tid)
        # QA s1201b fix 7: a pipe's profile against its path on every pipe (a
        # 3 mm offset of the profile from the path start built, and was not said).
        if ((abs(delta) <= 0.01 or wrong_sign) and "Loft" in tid) or "Pipe" in tid:
            # s1129a QA fix 1: a pipe that built with volume 0 (its profile in the
            # path's plane) said nothing on why; the inputs' planes, measured.
            geom = section_facts(feat)
            if geom:
                out["sections"] = geom
        # The region of the change is worked out only when its volume is more
        # than the noise of FreeCAD's volume on a curved body.
        tol = max(0.01, 1e-7 * max(abs(before), abs(out["volume"])))
        if feat is not None and out["volumeChange"] == 0:
            # FreeCAD kept a feature that changed no volume: where its sketch
            # lies against the body, as measured (no word on what was meant).
            lies = sketch_lies(feat, body)
            if lies:
                said = lies.pop("noChange", None)
                keep["lies"] = lies
                if said:
                    # The plain sentence first, as for "where" (owner, 25 Nov).
                    head = {k: out[k] for k in ("feature", "type") if k in out}
                    out = {**head, "noChange": said, **{k: v for k, v in out.items() if k not in head}}
        if feat is not None and "noChange" not in out:
            # s1130a QA 5.6: a primitive has no Profile, so sketch_lies said
            # nothing; its own solid against the body before, measured.
            from .feature import own_solid_words

            said = own_solid_words(feat, out, tol)
            if said:
                head = {k: out[k] for k in ("feature", "type") if k in out}
                out = {**head, **said, **{k: v for k, v in out.items() if k not in head}}
        if feat is not None:
            out.update(where_went(feat, body, delta, tol, keep))
            if "where" in out:
                # The one plain sentence first (owner, 25 Nov: a small model reads
                # the top of an ok answer and moves on; the numbers follow it).
                head = {k: out[k] for k in ("feature", "type") if k in out}
                out = {**head, "where": out["where"], **{k: v for k, v in out.items() if k not in head and k != "where"}}
    out = with_changed(session, body, out, before)
    if feat is not None and out.get("volumeChange") != 0:
        # A feature that changed no volume made no face (live, 28 Nov: a
        # hole that missed listed the body's bottom face, which lies on its tool).
        made, left, unread = made_faces(feat)
        if made:
            out["made"] = made
        if left:
            out["madeLeftOut"] = left
        if unread:
            out["madeNotRead"] = unread
    if feat is not None:
        ext = extrude_direction(feat)
        if ext:
            out["direction"] = ext
    rec = result_line(feat, body, tool, out.get("volumeChange"), keep, seen)
    note = geo.box_note(body.Shape) if "box" in out else ""
    if note:
        out["boxNote"] = note
    if rec and feat is not None:
        if keep.get("lies"):
            rec.update(keep["lies"])
        elif keep.get("old") is None:
            # The first feature of a body: which side of its sketch it went.
            along = normal_span(feat, body)
            if along:
                rec["normalSpan"] = along
    held = geo.container_fact(body)
    if held:
        out["containerPlacement"] = held
    if rec:
        out = {"result": rec, **out}
    return picks.finish(session, tool, out, recompute=False)


def _plane_of(o):
    """(normal, origin) of a sketch or a flat profile in the world, or None."""
    try:
        pl = o.getGlobalPlacement() if hasattr(o, "getGlobalPlacement") else o.Placement
        n = pl.Rotation.multVec(FreeCAD.Vector(0, 0, 1))
        return n, pl.Base
    except Exception:  # noqa: BLE001 - not read
        return None


def _v3(v):
    return [round(v.x, 3) + 0.0, round(v.y, 3) + 0.0, round(v.z, 3) + 0.0]


def section_facts(feat):
    """The planes of a loft's sections, or a pipe's profile against the start
    of its path, measured: "Profile Sketch: normal [0, 0, 1], origin [0, 0, 0];
    Section Sketch2: normal [0, -1, 0], origin [0, 0, 0], 90° to the profile,
    0 mm along its normal." / "Profile: normal …, centre …; path start …,
    tangent …: 90° between them, centre 0 mm from the start." "" when not
    read. Facts of the inputs, nothing on what to change."""
    out = []
    try:
        prof = getattr(feat, "Profile", None)
        p = prof[0] if isinstance(prof, (list, tuple)) else prof
        first = _plane_of(p) if p is not None else None
        if first is None:
            return ""
        n0, o0 = first
        tid = str(getattr(feat, "TypeId", ""))
        def wires(o):
            # s1129b QA fix 4: a loft section with no wire failed with "Failed
            # to get shape"; its wires, as FreeCAD sorts its edges.
            try:
                es = list(o.Shape.Edges)
                n = len(Part.sortEdges(es)) if es else 0
                return f", {n} wire{'' if n == 1 else 's'}"
            except Exception:  # noqa: BLE001 - not read
                return ""

        if "Loft" in tid:
            out.append(f"Profile {p.Label}: normal {_v3(n0)}, origin {_v3(o0)}{wires(p)}")
            for sec in getattr(feat, "Sections", None) or []:
                so = sec[0] if isinstance(sec, (list, tuple)) else sec
                got = _plane_of(so) if so is not None else None
                if got is None:
                    continue
                n, o = got
                ang = math.degrees(n0.getAngle(n)) if n.Length and n0.Length else 0.0
                along = (o - o0).dot(n0)
                out.append(f"section {so.Label}: normal {_v3(n)}, origin {_v3(o)}, {round(ang, 1):g}° to the profile's normal, "
                           f"{round(along, 3):g} mm along it{wires(so)}")
        else:
            sp = getattr(feat, "Spine", None)
            if not (isinstance(sp, (list, tuple)) and sp and sp[0] is not None):
                return ""
            subs = [x for x in (sp[1] or []) if str(x).startswith("Edge")]
            edges = [sp[0].Shape.getElement(x) for x in subs] if subs else list(sp[0].Shape.Edges)
            if not edges:
                return ""
            wire = Part.Wire(Part.__sortEdges__(edges))
            e0 = wire.OrderedEdges[0]
            start = wire.OrderedVertexes[0].Point
            par = e0.FirstParameter if (e0.valueAt(e0.FirstParameter) - start).Length < 1e-6 else e0.LastParameter
            t = e0.tangentAt(par)
            centre = p.Shape.BoundBox.Center
            ang = math.degrees(n0.getAngle(t)) if n0.Length and t.Length else 0.0
            out.append(f"Profile {p.Label}: normal {_v3(n0)}, centre {_v3(centre)}; path start {_v3(start)}, tangent {_v3(t)}: "
                       f"{round(ang, 1):g}° between the profile's normal and the path, centre {round((centre - start).Length, 3):g} mm from the start")
            k = next((i for i, x in enumerate(sp[0].Shape.Edges) if x.isSame(e0)), None)
            first_edge = f"{sp[0].Label}.Edge{k + 1}" if k is not None else f"{sp[0].Label}.Edge1"
            # s1129b QA fix 4: the angle alone did not say what FreeCAD asks
            # for. FreeCAD's PartDesign AdditivePipe page: a cross-section not
            # square to the path in 3D can lead to issues; the page attaches
            # the profile's sketch to a vertex of the path.
            # s1129c QA fix 2: "square to the path" was read as 90° twice; the
            # angle is said as the normal's direction, one reading only.
            out.append("FreeCAD's AdditivePipe page asks for the profile's normal along the path's tangent at its start "
                       f"(0° or 180°; here {round(ang, 1):g}°) and its sketch attached to a vertex of the path. "
                       f"sketch_new {{ edge: \"{first_edge}\" }} makes such a sketch at the path's start")
    except Exception:  # noqa: BLE001 - not read
        return ""
    return ("; ".join(out) + ".") if out else ""


def pipe_wire_words(feat):
    """"Profile Sketch: 1 wire (closed). Spine PathSketch (Edge1, Edge2): 2
    wires, 3 edges, 1 point where 3 or more edges meet." for a pipe or loft
    whose build failed on a wire; "" when not read. Facts of the inputs as
    FreeCAD has them; nothing on which to change."""
    def words(what, shape, subs=None):
        try:
            if subs:
                edges = [shape.getElement(x) for x in subs if str(x).startswith("Edge")]
                shape = Part.Compound(edges) if edges else shape
            # FreeCAD's own sorting of edges into connected chains (Part.sortEdges).
            wires = [Part.Wire(es) for es in Part.sortEdges(list(shape.Edges))] if shape.Edges else []
            closed = sum(1 for w in wires if w.isClosed())
            ends = {}
            for e in shape.Edges:
                for v in e.Vertexes:
                    k = tuple(round(c, 6) for c in (v.Point.x, v.Point.y, v.Point.z))
                    ends[k] = ends.get(k, 0) + 1
            branch = sum(1 for n in ends.values() if n >= 3)
            return (f"{what}: {len(wires)} wire{'' if len(wires) == 1 else 's'} ({closed} closed), {len(shape.Edges)} edge{'' if len(shape.Edges) == 1 else 's'}"
                    + (f", {branch} point{'' if branch == 1 else 's'} where 3 or more edges meet" if branch else ""))
        except Exception:  # noqa: BLE001 - not read
            return ""
    out = []
    try:
        prof = getattr(feat, "Profile", None)
        p, psubs = (prof[0], prof[1]) if isinstance(prof, (list, tuple)) else (prof, None)
        if p is not None:
            out.append(words(f"Profile {p.Label}", p.Shape, psubs))
        sp = getattr(feat, "Spine", None)
        if isinstance(sp, (list, tuple)) and sp and sp[0] is not None:
            out.append(words(f"Spine {sp[0].Label}" + (f" ({', '.join(sp[1])})" if sp[1] else ""), sp[0].Shape, sp[1]))
    except Exception:  # noqa: BLE001
        pass
    out = [x for x in out if x]
    return ("; ".join(out) + ".") if out else ""


FILLS_LOOKED = 30  # earlier subtractive features looked at by fills_cuts


def fills_cuts(feat, body, reg, tol=0.01):
    """[{ cut: "Pocket", volume: 50 }] (mm³ of that cut the new material
    fills) for each earlier subtractive feature of the body whose own solid
    (AddSubShape) the new material meets (s1127f QA: a mirror filled a
    pocket again, and no word named it). [] when none or not read."""
    try:
        group = list(body.Group)
        mine = group.index(feat) if feat in group else len(group)
        out = []
        for o in group[:mine][-FILLS_LOOKED:]:
            if add_sub(o) != "subtractive":
                continue
            t = getattr(o, "AddSubShape", None)
            if t is None or t.isNull():
                continue
            v = reg.common(in_body_frame(body, t) or t).Volume
            if v > tol:
                out.append({"cut": o.Label, "volume": rl.n2(v)})
        return out
    except Exception:  # noqa: BLE001 - a reading only
        return []


# ---- what FreeCAD stored (facts only, 27 Nov) ---------------------------------------------
# A feature's answer gives the values FreeCAD holds for it after the
# recompute, under FreeCAD's own property names: a caller that cannot see
# the task panel reads there what a left-out input became (Type, SideType,
# Reversed, Refine, ThreadFit …). Only the properties this FreeCAD's
# feature has; a link is said as its object's label and sub-names.

STORED = {
    "PartDesign::Pad": ("Type", "SideType", "Midplane", "Length", "Type2", "Length2", "Offset", "Reversed", "TaperAngle", "TaperAngle2", "AlongSketchNormal", "UseCustomVector", "Direction", "Refine"),
    "PartDesign::Pocket": ("Type", "SideType", "Midplane", "Length", "Type2", "Length2", "Offset", "Reversed", "TaperAngle", "TaperAngle2", "AlongSketchNormal", "UseCustomVector", "Direction", "Refine"),
    "PartDesign::Revolution": ("Type", "Angle", "Angle2", "Midplane", "Reversed", "ReferenceAxis", "Refine"),
    "PartDesign::Groove": ("Type", "Angle", "Angle2", "Midplane", "Reversed", "ReferenceAxis", "Refine"),
    "PartDesign::Hole": ("Diameter", "DepthType", "Depth", "DrillPoint", "DrillPointAngle", "DrillForDepth", "Threaded", "ModelThread", "ThreadType", "ThreadSize", "ThreadClass",
                         "ThreadFit", "ThreadDirection", "ThreadDepthType", "ThreadDepth", "HoleCutType", "HoleCutCustomValues", "HoleCutDiameter", "HoleCutDepth",
                         "HoleCutCountersinkAngle", "Tapered", "TaperedAngle", "Reversed", "BaseProfileType", "Refine"),
    "PartDesign::Fillet": ("Radius", "UseAllEdges", "Refine"),
    "PartDesign::Chamfer": ("ChamferType", "Size", "Size2", "Angle", "FlipDirection", "UseAllEdges", "Refine"),
    "PartDesign::Draft": ("Angle", "NeutralPlane", "PullDirection", "Reversed", "Refine"),
    "PartDesign::Thickness": ("Value", "Reversed", "Intersection", "Mode", "Join", "Refine"),
    "PartDesign::LinearPattern": ("Originals", "Direction", "Reversed", "Mode", "Length", "Offset", "Occurrences", "Direction2", "Occurrences2", "TransformMode", "Refine"),
    "PartDesign::PolarPattern": ("Originals", "Axis", "Reversed", "Mode", "Angle", "Offset", "Occurrences", "TransformMode", "Refine"),
    "PartDesign::Mirrored": ("Originals", "MirrorPlane", "TransformMode", "Refine"),
    "PartDesign::MultiTransform": ("Originals", "TransformMode", "Refine"),
    "PartDesign::AdditivePipe": ("Mode", "Transition", "Transformation", "Refine"),
    "PartDesign::SubtractivePipe": ("Mode", "Transition", "Transformation", "Refine"),
    "PartDesign::AdditiveLoft": ("Ruled", "Closed", "Refine"),
    "PartDesign::SubtractiveLoft": ("Ruled", "Closed", "Refine"),
    "PartDesign::AdditiveHelix": ("Mode", "Pitch", "Height", "Turns", "Angle", "LeftHanded", "Reversed", "Refine"),
    "PartDesign::SubtractiveHelix": ("Mode", "Pitch", "Height", "Turns", "Angle", "LeftHanded", "Reversed", "Refine"),
    "PartDesign::Boolean": ("Type", "Refine"),
}
# Any other feature: its Refine, when it has one (FreeCAD takes its default
# from a preference, so the caller cannot know it).
STORED_ELSE = ("Refine",)


def _stored_value(v):
    """One property value as JSON: a number of a quantity, a link as
    "Label" or "Label: sub, sub", a vector as [x, y, z]."""
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if hasattr(v, "Label") and hasattr(v, "Name"):
        return str(v.Label)
    if isinstance(v, (list, tuple)):
        if len(v) == 2 and hasattr(v[0], "Label") and isinstance(v[1], (list, tuple, str)):
            subs = [v[1]] if isinstance(v[1], str) else [str(x) for x in v[1] if x]
            return str(v[0].Label) + (": " + ", ".join(subs) if subs else "")
        return [_stored_value(x) for x in v]
    if all(hasattr(v, k) for k in ("x", "y", "z")):
        return [round(float(v.x), 6), round(float(v.y), 6), round(float(v.z), 6)]
    return picks.num_json(v)


def stored_values(feat):
    """{ FreeCAD property: stored value } of feat for the properties STORED
    lists for its type and this FreeCAD's feature has; {} for another
    type. Read after the recompute. Never raises."""
    if feat is None:
        return {}
    out = {}
    try:
        have = set(feat.PropertiesList)
    except Exception:  # noqa: BLE001
        return {}
    for k in STORED.get(getattr(feat, "TypeId", ""), STORED_ELSE):
        if k not in have:
            continue
        try:
            out[k] = _stored_value(getattr(feat, k))
        except Exception:  # noqa: BLE001 - not read: not said
            continue
    return out


def not_given(out, a, defaults):
    """Put notGiven into the answer out: { <input>: <value> } for each
    input of defaults ({input: the value the tool used})
    that the call a did not give (the form sketch_add uses for center).
    Returns out. A default of None is passed over (the input does not
    apply to this call). Nothing is put when the call gave them all."""
    try:
        # A record, not a sentence (owner, 28 Nov: answers as records): each input
        # the call left out, with the value FreeCAD used. { "extent": "length" }.
        got = {k: v for k, v in (defaults or {}).items() if v is not None and a.get(k) is None}
        if got and isinstance(out, dict):
            out["notGiven"] = got
    except Exception:  # noqa: BLE001 - a reading only
        pass
    return out


def _default_word(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return rl.num(v) if not float(v).is_integer() else str(int(v))
    return str(v)


# ---- what changed since the body's last reading (owner, 25 Nov) ----------------------------
# Each feature's answer gives the whole body again (volume, area, faces,
# solids, box, bounds); a small model read the same numbers each step and
# missed the one that moved. changed says only what moved, from the last
# reading of the same body in this conversation.

CHANGED_KEYS = ("volume", "faces", "solids", "box", "bounds")


def _num(x):
    return f"{round(x, 2):g}"


def changed_rec(old, new):
    """What moved from one body reading to the next, as a record (owner,
    28 Nov: answers as records): { "volume": [old, new], "faces": [6, 14],
    "box": { "z": [5, 40] }, "bounds": {...} }; {} when nothing did."""
    out = {}
    try:
        if isinstance(old.get("volume"), (int, float)) and isinstance(new.get("volume"), (int, float)):
            d = new["volume"] - old["volume"]
            if abs(d) > max(0.01, 1e-7 * max(abs(old["volume"]), abs(new["volume"]))):
                out["volume"] = [round(old["volume"], 2), round(new["volume"], 2)]
        ob, nb = old.get("box"), new.get("box")
        if isinstance(ob, (list, tuple)) and isinstance(nb, (list, tuple)) and len(ob) == len(nb) == 3:
            moved = {ax: [round(a, 2), round(b, 2)] for ax, a, b in zip("xyz", ob, nb) if abs(b - a) > 1e-3}
            if moved:
                out["box"] = moved
        for k in ("faces", "solids"):
            if isinstance(old.get(k), int) and isinstance(new.get(k), int) and old[k] != new[k]:
                out[k] = [old[k], new[k]]
        if old.get("bounds") and new.get("bounds") and old["bounds"] != new["bounds"] and "box" not in out:
            out["bounds"] = new["bounds"]  # moved, the same size
    except Exception:  # noqa: BLE001 - a reading only
        return {}
    return out


def with_changed(session, body, out, before):
    """out with changed right after where (or after feature and type),
    from the last reading of this body kept in the session; the reading
    kept for the next one. No line on the body's first reading, or when the
    body changed since it by another way (before, the volume when this
    call began, is not the kept one): the line would compare with the
    wrong shape. Never raises."""
    try:
        from .. import once

        kept = once.state(session).setdefault("bodies", {})
        key = (getattr(getattr(body, "Document", None), "Name", ""), body.Name)
        last = kept.get(key)
        kept[key] = {k: out[k] for k in CHANGED_KEYS if k in out}
        if not last or before is None or not isinstance(last.get("volume"), (int, float)):
            return out
        if abs(last["volume"] - before) > max(0.01, 1e-6 * max(abs(before), 1.0)):
            return out
        words = changed_rec(last, out)
        if not words:
            return out
        lead = [k for k in ("feature", "type", "where") if k in out]
        return {**{k: out[k] for k in lead}, "changed": words, **{k: v for k, v in out.items() if k not in lead}}
    except Exception:  # noqa: BLE001 - a reading only
        return out


# ---- where a feature's material went (24 Nov QA) -------------------------------------------
# A feature's answer gave the body's size and volume change, never where the
# change was: an upright padded across the middle of a base, holes cut below
# it, a hollow made from the top and the wrong edges rounded all answered as
# if right. One boolean (after less before, or before less after) says where.

WHERE_FACES = 4000  # faces of the two shapes together: past this, not worked out
WHERE_LIDS = 40  # faces of the removed region looked at for where it opens


def _r(x):
    v = round(x, 2)
    return 0.0 if v == 0 else v


def span_rec(bb):
    """A bounding box as a record: { "x": [-30, 30], "y": [-15, 15], "z": [0, 5] } (mm)."""
    return {"x": [_r(bb.XMin), _r(bb.XMax)], "y": [_r(bb.YMin), _r(bb.YMax)], "z": [_r(bb.ZMin), _r(bb.ZMax)]}


def span_text(bb):
    """A bounding box as one short line: "x -30..30, y -15..15, z 0..5"."""
    return f"x {_r(bb.XMin):g}..{_r(bb.XMax):g}, y {_r(bb.YMin):g}..{_r(bb.YMax):g}, z {_r(bb.ZMin):g}..{_r(bb.ZMax):g}"


def beyond_sides(new, old, tol=1e-3):
    """The sides of the old box the new box goes past, as ["-z", "+z"]
    (boxes as xmin, xmax, ymin, ymax, zmin, zmax)."""
    out = []
    for i, ax in enumerate("xyz"):
        if new[2 * i] < old[2 * i] - tol:
            out.append(f"-{ax}")
        if new[2 * i + 1] > old[2 * i + 1] + tol:
            out.append(f"+{ax}")
    return out


def side_word(normal, point):
    """"+z at z 10" for a face whose normal runs along an axis; else
    "normal [0.71, 0, 0.71] at [x, y, z]"."""
    ax = max(range(3), key=lambda i: abs(normal[i]))
    if abs(normal[ax]) > 0.999:
        name = "xyz"[ax]
        return f"{'+' if normal[ax] > 0 else '-'}{name} at {name} {_r(point[ax]):g}"
    return f"normal [{', '.join(f'{_r(c):g}' for c in normal)}] at [{', '.join(f'{_r(c):g}' for c in point)}]"


def _bbt(bb):
    return (bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax)


def exact_box(shape):
    """A shape's box as (xmin, xmax, ymin, ymax, zmin, zmax), from its
    geometry (geometry.bound_box: the exact box, not the box of the display
    mesh; geometry.box_note says when it is not exact)."""
    return _bbt(geo.bound_box(shape))


def in_body_frame(body, shape):
    """A feature's shape (kept in the body's own frame) placed as the Body's
    own Shape is: with the Body's Placement. FreeCAD's Body gives its Shape
    with its Placement (Body.cpp, Body::execute), and a feature's Shape has
    none of it, so the two are in one frame only after this (27 Nov review,
    A4: a placed body's "before" and its change were read across two
    frames). The shape itself when the Body's Placement is the identity or
    there is no shape. Never changes the feature's shape: a copy is placed."""
    if shape is None or geo.placement_fact(body) is None:
        return shape
    try:
        if shape.isNull():
            return shape
        placed = shape.copy()
        placed.Placement = body.Placement.multiply(shape.Placement)
        return placed
    except Exception:  # noqa: BLE001 - not placed: the caller's measure fails or is left out
        return None


def where_went(feat, body, delta, tol=0.01, keep=None):
    """{added: "x .., y .., z ..", beyond: [sides]} or {removed: …, opens:
    [faces of the body it breaks through]}, from the body before the
    feature (its BaseFeature) and after, and where: the same in one
    sentence, against the body before (26 Nov QA: no model read the terse
    fields). A sketch of several profiles adds profiles: what each one did.
    {} when there was no body before (the first feature: bounds says it
    all). Large bodies: {where: why not}. keep: a dict that gets what was
    measured (old, new, reg, cut, lids), for result_line."""
    try:
        base = getattr(feat, "BaseFeature", None)
        old = in_body_frame(body, getattr(base, "Shape", None) if base is not None else None)
        new = body.Shape
        if keep is not None:
            keep["old"], keep["new"], keep["tol"] = old, new, tol
        if old is None or old.isNull() or not old.Solids or new is None or new.isNull():
            return {}
        if getattr(feat, "TypeId", "") in ("PartDesign::Fillet", "PartDesign::Chamfer"):
            # A round or a bevel says its edges (on); its region is slivers
            # along them, whose box is the whole body: noise.
            return {}
        if len(old.Faces) + len(new.Faces) > WHERE_FACES:
            return {"where": {"notWorkedOut": "faces", "limit": WHERE_FACES // 2}}
        if delta > 0:
            reg = new.cut(old)
            if reg.isNull() or reg.Volume <= tol:
                return {}
            if keep is not None:
                keep["reg"], keep["cut"] = reg, False
            nb, ob = exact_box(reg), exact_box(old)
            out = {"added": span_rec(geo.bound_box(reg)), "beyond": beyond_sides(nb, ob), "where": added_where(nb, ob)}
            out.update(profile_results(feat, reg, old, tol, cut=False, rec=_profile_rec(keep)))
            fills = fills_cuts(feat, body, reg, tol)
            if fills:
                out["fills"] = fills
                if keep is not None:
                    keep["fills"] = fills
            return out
        reg = old.cut(new)
        if reg.isNull() or reg.Volume <= tol:
            return {}
        if keep is not None:
            keep["reg"], keep["cut"] = reg, True
        out = {"removed": span_rec(geo.bound_box(reg))}
        diag = max(old.BoundBox.DiagonalLength, 1.0)
        # The old body's surface, not its solid: a point inside a solid is at
        # distance 0 from it (live, 25 Nov: a hollow's inner walls were listed).
        skin = Part.Compound(list(old.Faces))
        lids, sides = _lids(reg, skin, diag)
        if keep is not None:
            keep["lids"] = lids
        out["opens"] = lids
        out["where"] = removed_where(sides, exact_box(reg))
        pieces = [x for x in reg.Solids if x.Volume > tol]
        if len(pieces) > 1:
            # 26 Nov QA: two notches in one pocket came back as one box that
            # "goes all the way through along x". Each piece apart.
            out["where"] = pieces_where(pieces, skin, diag)
        out.update(profile_results(feat, reg, old, tol, cut=True, rec=_profile_rec(keep)))
        return out
    except Exception as e:  # noqa: BLE001 - a reading only
        return {"where": {"notWorkedOut": "error", "error": type(e).__name__}}


def _profile_rec(keep):
    """The dict of keep that profile_results fills for the result line, or None."""
    if keep is None:
        return None
    return keep.setdefault("profiles", {})


def _profiles_rec(keep):
    """The result record's profile counts (resultline.profiles_rec), from
    what profile_results measured; {}."""
    rec = keep.get("profiles") if isinstance(keep, dict) else None
    if not rec or "n" not in rec:
        return {}
    return rl.profiles_rec(rec["n"], rec["looked"], rec["part"], rec["none"])


PIECES_SHOWN = 4  # separate pieces of one cut said one by one
TOUCH = 1e-7  # mm: FreeCAD's own confusion tolerance; a distance this small is a touch


def _dim(q):
    return float(getattr(q, "Value", q))


def _size_rec(feat):
    """A fillet's radius or a chamfer's size, read from the feature, as
    { size } ({ size, size2 } for two distances, { size, angle } for a
    distance and an angle; mm and degrees); {} when not read."""
    t = getattr(feat, "TypeId", "")
    try:
        if t == "PartDesign::Fillet":
            return {"size": rl.n2(_dim(feat.Radius))}
        if t == "PartDesign::Chamfer":
            kind, size = str(getattr(feat, "ChamferType", "")), rl.n2(_dim(feat.Size))
            if kind == "Two distances":
                return {"size": size, "size2": rl.n2(_dim(feat.Size2))}
            if kind == "Distance and Angle":
                return {"size": size, "angle": rl.n2(_dim(feat.Angle))}
            return {"size": size}
    except Exception:  # noqa: BLE001 - not read: not said
        return {}
    return {}


def result_line(feat, body, tool, delta, keep, seen=None):
    """The result record of a feature (agentlink/resultline.py
    feature_result), from the shapes before and after and what where_went
    measured (keep). {} when there is no feature. A fact that cannot be
    measured is left out; never raises."""
    if feat is None:
        return {}
    try:
        return sign_facts(feat, delta, _result_line(feat, body, tool, delta, keep, seen))
    except Exception:  # noqa: BLE001 - a reading only
        try:
            return {k: v for k, v in {"material": rl.material(tool, delta)}.items() if v}
        except Exception:  # noqa: BLE001
            return {}


def add_sub(feat):
    """"additive" or "subtractive" for a PartDesign feature that adds or
    removes material by its type (FreeCAD's FeatureAddSub: Pad, Revolution,
    the Additive* types; Pocket, Groove, Hole, the Subtractive* types);
    None for another."""
    t = str(getattr(feat, "TypeId", "") or "")
    if t in ("PartDesign::Pad", "PartDesign::Revolution") or t.startswith("PartDesign::Additive"):
        return "additive"
    if t in ("PartDesign::Pocket", "PartDesign::Groove", "PartDesign::Hole") or t.startswith("PartDesign::Subtractive"):
        return "subtractive"
    return None


def sign_facts(feat, delta, rec):
    """The result record with featureKind where the measured change has the
    other sign than the feature's type (s1127e QA, H2: "Pipe removed
    material" for an AdditivePipe): "additive" or "subtractive", read from
    the type. Nothing is guessed about why."""
    kind = add_sub(feat)
    if kind and delta is not None and rl.num(delta) != "0" and (delta > 0) != (kind == "additive"):
        rec = {**rec, "featureKind": kind}
    return rec


def _result_line(feat, body, tool, delta, keep, seen):
    new = body.Shape
    new_ok = new is not None and not new.isNull()
    old = keep.get("old") if "old" in keep else None
    if "old" not in keep:
        base = getattr(feat, "BaseFeature", None)
        old = in_body_frame(body, getattr(base, "Shape", None) if base is not None else None)
    have_old = old is not None and not old.isNull() and bool(old.Solids)
    solids = len(new.Solids) if new_ok else None
    was = len(old.Solids) if have_old else None
    if getattr(feat, "TypeId", "") in ("PartDesign::Fillet", "PartDesign::Chamfer"):
        try:
            names = list(feat.Base[1])
        except Exception:  # noqa: BLE001
            names = []
        edges = seen
        if edges is None and have_old and names:
            edges = edge_words(old, names)
        out = rl.dressup_result(len(names), _size_rec(feat), list(edges or []), solids, was,
                                changed=edges_changed(old, new, names) if have_old and new_ok else None)
        if len(names) > EDGES_SIDED:
            out["sideLimit"] = EDGES_SIDED  # outside and inside are not worked out for more edges
        return out
    if not have_old:
        return rl.feature_result(tool, delta)
    old_box = exact_box(old)
    reg = keep.get("reg")
    if reg is None:
        return rl.feature_result(tool, delta, old_box=old_box, solids=solids, solids_was=was)
    cut = bool(keep.get("cut"))
    tol = keep.get("tol", 0.01)
    pieces = [x for x in reg.Solids if x.Volume > tol] or [reg]
    boxes = [exact_box(x) for x in pieces[:PIECES_SHOWN]]
    more = max(0, len(pieces) - PIECES_SHOWN)
    unlooked = max(0, len(reg.Faces) - WHERE_LIDS)
    faces, gap, touching, looked = [], None, None, True
    if cut:
        faces = list(keep.get("lids") or [])
        looked = "lids" in keep
    else:
        diag = max(old.BoundBox.DiagonalLength, 1.0)
        try:
            faces, _sides = _lids(reg, Part.Compound(list(old.Faces)), diag, True)
        except Exception:  # noqa: BLE001 - not measured
            faces = []
        if faces:
            touching = True
        else:
            try:
                gap = float(reg.distToShape(old)[0])
                touching = gap <= TOUCH
            except Exception:  # noqa: BLE001 - not measured: nothing is said
                gap = touching = None
    return rl.feature_result(tool, delta, region=boxes, region_more=more, old_box=old_box, cut=cut, faces=faces,
                             faces_more=unlooked, gap=gap, touching=touching, looked=looked, solids=solids, solids_was=was,
                             profiles=_profiles_rec(keep))


def _lids(reg, skin, diag, flip=False):
    """(the side words, side_key's) of the faces of the removed region reg
    that lie on the old body's surface skin: where the cut opens the body.
    flip: the words are of the old body's outward side where the region is
    outside it (added material that lies on the old body)."""
    lids, sides = [], []
    for f in list(reg.Faces)[:WHERE_LIDS]:
        # A face of the removed region that lies on the body's old
        # surface is where the cut opens the body; the others are the
        # new walls inside it.
        try:
            u0, u1, v0, v1 = f.ParameterRange
            p = f.valueAt((u0 + u1) / 2, (v0 + v1) / 2)
            if not f.isInside(p, 1e-6, True):
                p = f.CenterOfMass
            if skin.distToShape(Part.Vertex(p))[0] > 1e-4 * diag:
                continue
            n = f.normalAt(*f.Surface.parameter(p))
            # Outward from the removed region (and so from the old body)
            # whatever the face's orientation: a step along it is outside.
            step = 1e-3 * diag
            if reg.isInside(p + n * step, 1e-7, False):
                n = -n
            if flip:
                n = -n
            w = side_word((n.x, n.y, n.z), (p.x, p.y, p.z))
        except Exception:  # noqa: BLE001 - one face not read
            continue
        if w not in lids:
            lids.append(w)
            sides.append(side_key((n.x, n.y, n.z), (p.x, p.y, p.z)))
    return lids, sides


def pieces_where(pieces, skin, diag):
    """{ pieces: [{ box: "x -15..-10, y …", through, opens, slanted }], more:
    n } for a removed region in several solids (removed_where's keys for
    each)."""
    rows = []
    for x in pieces[:PIECES_SHOWN]:
        _w, sides = _lids(x, skin, diag)
        rows.append({"box": span_text(geo.bound_box(x)), **removed_where(sides, exact_box(x))})
    return {"pieces": rows, **({"more": len(pieces) - PIECES_SHOWN} if len(pieces) > PIECES_SHOWN else {})}


def _g(x):
    return f"{_r(x):g}"


OWNER = "the body's"


def added_where(new, old, tol=1e-3):
    """Where added material goes against the body before it, as a record:
    { past: [{ side: "-z", mm: 20, at: 0 }, …] } (the side of the old box it
    goes past, how far, and that side's coordinate) or { insideBoxBefore:
    true } (boxes as xmin, xmax, ymin, ymax, zmin, zmax)."""
    past = []
    for i, ax in enumerate("xyz"):
        lo, hi = old[2 * i], old[2 * i + 1]
        if new[2 * i] < lo - tol:
            past.append({"side": f"-{ax}", "mm": _r(lo - new[2 * i]), "at": _r(lo)})
        if new[2 * i + 1] > hi + tol:
            past.append({"side": f"+{ax}", "mm": _r(new[2 * i + 1] - hi), "at": _r(hi)})
    return {"past": past} if past else {"insideBoxBefore": True}


def _and(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def side_key(normal, point):
    """(axis index, +1 or -1, coordinate) for a face whose normal runs along
    an axis; None for a slanted or curved one."""
    ax = max(range(3), key=lambda i: abs(normal[i]))
    if abs(normal[ax]) > 0.999:
        return (ax, 1 if normal[ax] > 0 else -1, point[ax])
    return None


def removed_where(sides, reg):
    """Where a cut opens the body, as a record, from side_key's of the faces
    it opens and the removed region's box (xmin, xmax, …): { through: ["z"]
    (axes it goes all the way through), opens: [{ side: "+z", at: 10, deep:
    7 }] (the other sides it opens on, and how deep along that axis, mm),
    slanted: n (faces not square to an axis) } or { closedInside: true }."""
    if not sides:
        return {"closedInside": True}
    keyed = [k for k in sides if k is not None]
    slant = len(sides) - len(keyed)
    signs = {}
    for ax, sg, at in keyed:
        signs.setdefault(ax, {})[sg] = at
    through = [ax for ax in sorted(signs) if len(signs[ax]) == 2]
    ends = [(ax, sg, at) for ax in sorted(signs) if ax not in through for sg, at in sorted(signs[ax].items(), reverse=True)]
    out = {}
    if through:
        out["through"] = ["xyz"[ax] for ax in through]
    if ends:
        out["opens"] = [{"side": f"{'+' if sg > 0 else '-'}{'xyz'[ax]}", "at": _r(at), "deep": _r(reg[2 * ax + 1] - reg[2 * ax])} for ax, sg, at in ends]
    if slant:
        out["slanted"] = slant
    return out


PROFILES_SHOWN = 12  # profiles of one sketch looked at one by one
NOT_CUT = "holesNotCut"  # profile_results' count for pd_hole's answer, taken out by holes_cut
PROFILE_FEATURES = ("PartDesign::Pad", "PartDesign::Pocket", "PartDesign::Hole")


def profile_faces(feat):
    """[(profile, face)] for each profile (outline with its holes) of a pad's,
    pocket's or hole's sketch, when it has more than one; else []. profile:
    { kind: circle, radius, at: [x, y] } or { kind: outline, at: [x, y] }."""
    return _profile_faces(feat, 2)


def one_profile(feat):
    """profile_faces' list for a sketch of one profile; else []. The
    result line gives a partial cut of one profile too (27 Nov QA)."""
    got = _profile_faces(feat, 1)
    return got if len(got) == 1 else []


def _profile_faces(feat, least):
    if getattr(feat, "TypeId", "") not in PROFILE_FEATURES:
        return []
    sk = _profile_of(feat)
    if sk is None or "Sketch" not in getattr(sk, "TypeId", ""):
        return []
    wires = [w for w in sk.Shape.Wires if w.isClosed()]
    if len(wires) < least:
        return []
    try:
        faces = list(Part.makeFace(wires, "Part::FaceMakerBullseye").Faces)
    except Exception:  # noqa: BLE001 - older FreeCAD
        faces = list(Part.Face(wires, "Part::FaceMakerBullseye").Faces)
    if len(faces) < least:
        return []
    inv = sk.Placement.inverse()
    out = []
    for f in faces:
        edges = f.OuterWire.Edges
        c = inv.multVec(f.CenterOfMass)
        at = [_r(c.x), _r(c.y)]
        if len(edges) == 1 and type(edges[0].Curve).__name__ == "Circle":
            out.append(({"kind": "circle", "radius": _r(edges[0].Curve.Radius), "at": at}, f))
        else:
            out.append(({"kind": "outline", "at": at}, f))
    return out


def profile_results(feat, reg, old, tol, cut=True, rec=None):
    """{profiles: { count: 2, looked (when fewer), did: cut | added, inFull:
    1, others: [{ profile: { kind: circle, radius: 2.5, at: [45, 0] }, result:
    offBody | noMaterial (+ removedBy) | cutNothing | addsNothing | partial |
    drilled | meetsNotMeasured,
    percent, volume, of (mm³), holeDiameter }] }} for a sketch of several
    profiles (26 Nov QA: one hole of two was off the part, and nothing said
    so); {} for one profile, or on any error. A profile did something when its prism along the sketch's
    normal meets the region the feature added or removed. One that did only
    part says the share: the volume it took against its area times the depth
    it took (27 Nov QA: "both cut" for two half holes). rec: a dict that
    gets the measured numbers for the result line, for one profile too
    (n, looked, part: the shares in percent of those that did a part,
    none: how many did nothing)."""
    try:
        got = profile_faces(feat) or one_profile(feat)
        if not got:
            return {}
        n_all = len(got)
        got = got[:PROFILES_SHOWN]
        # The profiles are in the body's own frame (the sketch's shape); reg
        # and old are placed as the Body's Shape is (in_body_frame). 27 Nov
        # live proof, c: on a body at [100, 0, 0] a pad of +500 mm³ was said
        # to be "1 of 1 profile added nothing": the prisms missed the region.
        try:
            body = body_of(feat)
        except Exception:  # noqa: BLE001 - a stand-in: no body, no Placement
            body = None
        if body is not None:
            got = [(w, in_body_frame(body, f) or f) for w, f in got]
        part, none = [], 0
        bb = old.BoundBox
        span = 2 * max(bb.DiagonalLength, reg.BoundBox.DiagonalLength, 1.0) + bb.Center.Length + reg.BoundBox.Center.Length
        verb = "cut" if cut else "added"
        idle, idle_circles, full_n = [], 0, 0
        isc = lambda w: isinstance(w, dict) and w.get("kind") == "circle"
        # FreeCAD's Hole drills its own Diameter (and drill point, counterbore)
        # at each circle's centre, not the circle's area: a share of the
        # circle's area is no fact of a hole (s1127e QA, H3: a Ø6 circle drilled
        # as a Ø5 tap drill was said to be "69.44% cut in part", (5/6)²). For a
        # Hole the volume each circle's place took is said, with the Diameter.
        hole_d = None
        if getattr(feat, "TypeId", "") == "PartDesign::Hole":
            try:
                hole_d = float(getattr(feat.Diameter, "Value", feat.Diameter))
            except Exception:  # noqa: BLE001 - not read: the volume alone
                hole_d = float("nan")
        for words, f in got:
            n = f.normalAt(0, 0)
            prism = f.translated(n * -span).extrude(n * (2 * span))
            hit = prism.common(reg)
            if hit.Volume > tol and hole_d is not None:
                idle.append({"profile": words, "result": "drilled", "volume": float(f"{hit.Volume:.4g}"), **({"holeDiameter": hole_d} if hole_d == hole_d else {})})
                continue
            if hit.Volume > tol:
                # How much of the profile did it: the volume it took against
                # the volume its area gives over the same depth (the extent
                # of what it took along the sketch's normal).
                try:
                    along = [v.Point.x * n.x + v.Point.y * n.y + v.Point.z * n.z for v in hit.Vertexes]
                    whole = f.Area * (max(along) - min(along))
                    if whole <= 0:
                        raise ValueError("no depth")
                except Exception:  # noqa: BLE001 - not measured: said so, never "cut"
                    idle.append({"profile": words, "result": "meetsNotMeasured"})
                    continue
                if hit.Volume >= whole - tol:
                    full_n += 1
                else:
                    part.append(100 * hit.Volume / whole)
                    idle.append({"profile": words, "result": "partial", "percent": float(f"{100 * hit.Volume / whole:.4g}"), "volume": float(f"{hit.Volume:.4g}"), "of": float(f"{whole:.4g}")})
                continue
            idle_circles += isc(words) or (isinstance(words, str) and words.startswith("the circle"))
            none += 1
            if not cut:
                idle.append({"profile": words, "result": "addsNothing"})
            elif prism.common(old).Volume > tol:
                idle.append({"profile": words, "result": "cutNothing"})
            else:
                idle.append({"profile": words, **no_material(feat, body, prism, bb, tol)})
        if rec is not None:
            rec.update(n=n_all, looked=len(got), part=part, none=none)
        if n_all < 2:
            return {}  # the profiles field is for a sketch of several profiles
        head = {"count": n_all, **({"looked": len(got)} if n_all > len(got) else {}), "did": verb, "inFull": full_n}
        if not idle:
            return {"profiles": head}
        out = {"profiles": {**head, "others": idle}}
        if getattr(feat, "TypeId", "") == "PartDesign::Hole":
            # The holes not drilled (26 Nov QA: "holes: 2" when one circle of
            # two was off the body): pd_hole's answer counts only those cut
            # (holes_cut). FreeCAD keeps such a hole feature, so no refusal.
            out[NOT_CUT] = idle_circles
        return out
    except Exception:  # noqa: BLE001 - a reading only: left out
        return {}


def no_material(feat, body, prism, bb, tol):
    """The result of a profile whose prism meets no material of the body
    before: offBody when the prism is outside the box of the body before;
    else noMaterial, with removedBy: the subtractive features before feat in
    its body whose own solid meets the prism (s1130a QA 5.7: circles over
    holes cut by an earlier pocket were said to be "offBody", and the model
    read that as off the plate). Box not read: offBody, as before."""
    try:
        if not prism.BoundBox.intersect(bb):
            return {"result": "offBody"}
    except Exception:  # noqa: BLE001 - not read: the word used before
        return {"result": "offBody"}
    out = {"result": "noMaterial"}
    try:
        from .feature import own_solid

        group = list(getattr(body, "Group", None) or ())
        before = group[:group.index(feat)] if feat in group else []
        by = []
        for o in before:
            kind = str(getattr(o, "TypeId", "")).split("::")[-1]
            if not kind.startswith(("Pocket", "Groove", "Hole", "Subtractive")):
                continue
            sh = getattr(o, "AddSubShape", None)
            if sh is None or sh.isNull():
                continue
            mine = own_solid(o)
            mine = in_body_frame(body, mine) or mine
            if prism.common(mine).Volume > tol:
                by.append(o.Label)
        if by:
            out["removedBy"] = by
    except Exception:  # noqa: BLE001 - who removed it is a reading only
        pass
    return out


def holes_cut(spots, out):
    """pd_hole's holes: the spots the sketch gives, less the circles that
    cut nothing (profile_results); that count is taken out of the answer.
    0 when the volume change is 0 mm³: nothing was drilled (s1127e QA, H1:
    "holes": 1 beside "volume change 0 mm³"). When the count is not the
    sketch's, the answer also gives holeSpots: the circles and points of the
    sketch, the places FreeCAD's Hole drills at."""
    try:
        n = max(int(spots) - int(out.pop(NOT_CUT, 0) or 0), 0)
        if out.get("volumeChange") == 0:
            n = 0
        if n != int(spots) and isinstance(out, dict):
            out["holeSpots"] = int(spots)
        return n
    except Exception:  # noqa: BLE001
        return spots


def edges_changed(old, new, names):
    """How many of the edges names of the shape old are not on the shape
    new: an edge counts when the point halfway along it is farther than
    TOUCH from every face of new (a rounded or bevelled edge is not there
    now). None when it cannot be measured."""
    try:
        skin = Part.Compound(list(new.Faces))
        edges = old.Edges
        n = 0
        for name in names:
            e = edges[int(str(name)[4:]) - 1]
            mid = e.valueAt((e.FirstParameter + e.LastParameter) / 2.0)
            if skin.distToShape(Part.Vertex(mid))[0] > TOUCH:
                n += 1
        return n
    except Exception:  # noqa: BLE001 - not measured: not said
        return None


def _profile_of(o):
    prof = getattr(o, "Profile", None)
    return prof[0] if isinstance(prof, (list, tuple)) and prof else prof


def outside_words(sk, bb, n):
    """Where the sketch's outline lies beside the body along an axis of the
    sketch's plane (world axes, the normal's axis left out), as
    outside_rec's record; {} when it overlaps on each."""
    try:
        pb = geo.world_shape(sk).BoundBox
    except Exception:  # noqa: BLE001
        return {}
    return outside_rec((pb.XMin, pb.XMax, pb.YMin, pb.YMax, pb.ZMin, pb.ZMax),
                       (bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax), (n.x, n.y, n.z))


def outside_rec(prof, body, normal, tol=1e-6):
    """The measured spans of the outline and of the body on each axis of the
    sketch's plane where the two do not overlap, as { x: { outline: [lo, hi],
    body: [lo, hi] } } (mm; profile and body boxes as xmin, xmax, ymin, ymax,
    zmin, zmax; normal x, y, z); {} when they overlap on each."""
    out = {}
    for i, ax in enumerate("xyz"):
        if abs(normal[i]) > 0.9:  # the axis the cut goes along
            continue
        plo, phi, blo, bhi = prof[2 * i], prof[2 * i + 1], body[2 * i], body[2 * i + 1]
        if phi < blo - tol or plo > bhi + tol:
            out[ax] = {"outline": [rl.n2(plo), rl.n2(phi)], "body": [rl.n2(blo), rl.n2(bhi)]}
    return out


def _normal_frame(sk):
    """(the sketch's frame for resultline.frame_ranges, its normal) in the world."""
    pl = sk.getGlobalPlacement() if hasattr(sk, "getGlobalPlacement") else sk.Placement
    import FreeCAD

    n = pl.Rotation.multVec(FreeCAD.Vector(0, 0, 1))
    return pl, n, ((pl.Base.x, pl.Base.y, pl.Base.z), (1, 0, 0), (0, 1, 0), (n.x, n.y, n.z))


def normal_span(feat, body):
    """{ sketch: "Sketch", span: [0, 10] } for a feature with a sketch: the
    body's span along the sketch's normal (mm; 0 is the sketch plane; + is
    the way the normal points: the card says it); {} when there is no sketch
    or it cannot be read."""
    try:
        prof = getattr(feat, "Profile", None)
        sk = prof[0] if isinstance(prof, (list, tuple)) else prof
        if sk is None or not hasattr(sk, "Placement"):
            return {}
        _pl, _n, frame = _normal_frame(sk)
        along = rl.frame_ranges(frame, exact_box(geo.world_shape(body)))[2]
        return {"sketch": sk.Label, "span": rl.range_rec(along)}
    except Exception:  # noqa: BLE001 - a reading only
        return {}


def tool_span(feat, body, sk, pl):
    """{ sketch, span } of the feature's own solid (its AddSubShape) along the
    sketch's normal, for a feature that changed no volume: where FreeCAD put
    the solid it adds or cuts, measured, beside the body's span (s1127e QA,
    H7: a hole drilled away from the body said only "volume change 0").
    {} when the feature has no AddSubShape or it is not read."""
    try:
        tool = getattr(feat, "AddSubShape", None)
        if tool is None or tool.isNull() or not tool.Solids:
            return {}
        import FreeCAD

        n = pl.Rotation.multVec(FreeCAD.Vector(0, 0, 1))
        frame = ((pl.Base.x, pl.Base.y, pl.Base.z), (1, 0, 0), (0, 1, 0), (n.x, n.y, n.z))
        placed = geo.world_shape(body, in_body_frame(body, tool) or tool)
        along = rl.frame_ranges(frame, exact_box(placed))[2]
        return {"sketch": sk.Label, "span": rl.range_rec(along)}
    except Exception:  # noqa: BLE001 - a reading only
        return {}


AXIS_WORDS = {"+X": (1, 0, 0), "-X": (-1, 0, 0), "+Y": (0, 1, 0), "-Y": (0, -1, 0), "+Z": (0, 0, 1), "-Z": (0, 0, -1)}


def direction_reversed(sk, word, kind):
    """FreeCAD's Reversed for a pad or pocket that must go along the world
    axis word (owner, 30 Nov: direction "+Z" in place of a sign). A Pad goes
    along its sketch's normal and a Pocket against it, Reversed flips that.
    The sketch's normal must lie along the axis; otherwise refused with the
    normal it has."""
    w = str(word or "").strip().upper()
    if w not in AXIS_WORDS:
        raise ToolError("invalid_input", f"direction {word!r}: one of {', '.join(AXIS_WORDS)} (world axes).")
    n = sk.getGlobalPlacement().Rotation.multVec(FreeCAD.Vector(0, 0, 1))
    d = FreeCAD.Vector(*AXIS_WORDS[w])
    dot = n.x * d.x + n.y * d.y + n.z * d.z
    if abs(abs(dot) - 1.0) > 1e-6:
        from .. import orient

        raise ToolError("invalid_input", f"direction {w}: {sk.Label}'s normal is {orient.axis_word((n.x, n.y, n.z))} "
                                         f"[{n.x:.3g}, {n.y:.3g}, {n.z:.3g}], not along {w[1]}. A {kind} goes along its sketch's normal: "
                                         f"give a direction along it, or a sketch square to {w[1]}.")
    along_normal = dot > 0
    return (not along_normal) if kind == "pad" else along_normal


def no_meet_words(feat, pl, n, along, tool_along, overlap):
    """One sentence, in world axes, when a feature's own solid and the body
    do not meet along the sketch's normal (s1129b QA fix 1: the facts were
    there only as numbers, toolSpan [-208, 0] and normalSpan [0, 15], and no
    model put them together). From the measured spans only; None otherwise."""
    from .. import orient

    try:
        if overlap is None or overlap > 0 or not along or not tool_along:
            return None
        (b0, b1), (t0, t1) = along["span"], tool_along["span"]
        if abs(float(b1) - float(b0)) < 1e-9:
            # s1129c QA fix 2: no body before the call (a first feature): there is
            # nothing for it to meet, so "they do not meet" is no cause.
            return None
        nv = (float(n.x), float(n.y), float(n.z))
        i = max(range(3), key=lambda k: abs(nv[k]))
        base = (float(pl.Base.x), float(pl.Base.y), float(pl.Base.z))
        if abs(abs(nv[i]) - 1.0) < 1e-6:
            ax = "xyz"[i]

            def world(a, b):
                lo, hi = sorted((base[i] + nv[i] * a, base[i] + nv[i] * b))
                return f"{ax} {rl.n2(lo):g} to {rl.n2(hi):g}"

            # QA s1201b fix 2: the way the solid went from the sketch, and the
            # side the body is on, in the direction input's words (+Z, -Z).
            def way(a, b):
                m = nv[i] * (float(a) + float(b)) / 2.0
                return ("+" if m > 0 else "-") + ax.upper()

            went = f"it went {way(t0, t1)} from the sketch at {ax} {rl.n2(base[i]):g}; "
            return (f"{feat.Label} changed nothing: {went}its own solid is at {world(t0, t1)}, "
                    f"the body is at {world(b0, b1)}, on the {way(b0, b1)} side of the sketch. They do not meet.")
        word = orient.axis_word(nv)
        sign = lambda a, b: "+" if (float(a) + float(b)) > 0 else "-"
        return (f"{feat.Label} changed nothing: along the sketch's normal ({word}, 0 at the sketch), its own solid went the "
                f"{sign(t0, t1)} way, at {rl.n2(t0):g} to {rl.n2(t1):g}, and the body is on the {sign(b0, b1)} side, "
                f"at {rl.n2(b0):g} to {rl.n2(b1):g}. They do not meet.")
    except Exception:  # noqa: BLE001 - a reading only
        return None


def sketch_lies(feat, body):
    """Where the sketch of a feature that changed no volume lies against the
    body, as measured, as record keys of the result: sketchAlsoProfileOf
    (the features that share the sketch as their profile), normalSpan (the
    body's span along the sketch's normal), toolSpan (the feature's own
    solid), outline (the axes of the sketch's plane on which the outline and
    the body do not overlap). {} for a feature with no sketch, or when it
    cannot be read. No word says what the caller meant or what to change."""
    try:
        prof = getattr(feat, "Profile", None)
        sk = prof[0] if isinstance(prof, (list, tuple)) else prof
        if sk is None or not hasattr(sk, "Placement"):
            return {}
        pl, n, _frame = _normal_frame(sk)
        out = {}
        others = [o for o in (getattr(sk, "InList", None) or ()) if o is not feat and _profile_of(o) is sk]
        if others:
            out["sketchAlsoProfileOf"] = [o.Label for o in others]
        bb = geo.bound_box(geo.world_shape(body))
        along = normal_span(feat, body)
        if along:
            out["normalSpan"] = along
        tool_along = tool_span(feat, body, sk, pl)
        if tool_along:
            out["toolSpan"] = tool_along
        try:
            # How far the two spans share along the normal: 0 when the
            # feature's own solid and the body do not meet (s1128c QA).
            (b0, b1), (t0, t1) = along["span"], tool_along["span"]
            out["spanOverlap"] = rl.n2(max(0.0, min(b1, t1) - max(b0, t0)))
        except Exception:  # noqa: BLE001 - a reading only
            pass
        words = no_meet_words(feat, pl, n, along, tool_along, out.get("spanOverlap"))
        off = outside_words(sk, bb, n)
        if off:
            out["outline"] = {"sketch": sk.Label, **off}
            # s1201a QA fix 2: the outline beside the body in the sketch's plane
            # was given only as numbers (a hole outline at x 42.5..47.5 on a
            # body at x -30..30, after the spans along the normal met).
            side = "; ".join(f"its outline is at {ax} {rl.n2(r['outline'][0]):g} to {rl.n2(r['outline'][1]):g}, "
                             f"the body at {ax} {rl.n2(r['body'][0]):g} to {rl.n2(r['body'][1]):g}" for ax, r in off.items())
            if words:
                words = words[:-len(" They do not meet.")] + f" Also, {side}. They do not meet." if words.endswith(" They do not meet.") else words + f" Also, {side}."
            else:
                words = f"{feat.Label} changed nothing: {side}. They do not meet."
        if not words:
            words = in_void_words(feat, body)
        if words:
            out["noChange"] = words
        return out
    except Exception:  # noqa: BLE001 - a reading only
        return {}


def in_void_words(feat, body, tol=0.01):
    """QA s1201b fix 2b: a feature whose own solid meets the body's span but
    changed nothing: a cut whose solid lies only where the body before it has
    no material (a hole inside a hole), or an added solid that lies only
    inside material. Measured (the common of its own solid and the body
    before); with the earlier cuts whose own solid meets it. None otherwise."""
    try:
        from .feature import _box_words, own_solid

        tid = str(getattr(feat, "TypeId", "")).split("::")[-1]
        sub = tid.startswith(("Pocket", "Groove", "Hole", "Subtractive"))
        base = getattr(feat, "BaseFeature", None)
        old = base.Shape if base is not None else None
        if old is None or old.isNull() or not old.Solids:
            return None
        mine = own_solid(feat)
        if mine is None or mine.isNull() or float(mine.Volume) <= tol:
            return None
        common = float(old.common(mine).Volume)
        placed = in_body_frame(body, mine) or mine
        box = _box_words(placed.BoundBox)
        if sub and common <= tol:
            said = f"{feat.Label} changed nothing: its own solid ({box}) lies only where the body before it has no material."
            by = no_material(feat, body, placed, (in_body_frame(body, old) or old).BoundBox, tol).get("removedBy")
            if by:
                said += f" That material was cut by {', '.join(by)}."
            return said
        if not sub and float(mine.Volume) - common <= tol:
            return f"{feat.Label} changed nothing: its own solid ({box}) lies only inside the material of the body before it."
        return None
    except Exception:  # noqa: BLE001 - a reading only
        return None


def uses(o, f):
    """Whether object o refers to feature f by a property of its own (a
    profile, a base and its edges, originals, a support, an axis): the
    body's own bookkeeping (BaseFeature, the feature before it; _Body) does
    not count."""
    def has(v):
        if v is f:
            return True
        if isinstance(v, (list, tuple)):
            return any(has(x) for x in v)
        return False

    for p in o.PropertiesList:
        if p in ("BaseFeature", "_Body", "Group", "Tip"):
            continue
        try:
            if o.getTypeIdOfProperty(p).startswith(("App::PropertyLink", "App::PropertyXLink")) and has(getattr(o, p)):
                return True
        except Exception:
            continue
    # an expression that reads it (<<Pad>>.Length, Pad.Length)
    try:
        if any(f.Name in str(e) or f.Label in str(e) for _, e in (getattr(o, "ExpressionEngine", None) or [])):
            return True
    except Exception:
        pass
    return False


def volume(body):
    s = body.Shape
    return s.Volume if s is not None and not s.isNull() and s.Solids else 0.0


# ---- datums attached to several references (the skeleton workflow) -------------------------
#
# A datum (point, line, plane, coordinate system) attached to one or more
# references of any object: a sketch, a SubShapeBinder, a datum, an LCS, a
# feature. FreeCAD's attacher (src/Mod/Part/App/Attacher.cpp, 1.1) reads the
# references in order; the default mode for a combination comes from its
# table of reference types per mode:
#   coordinate system / plane (AttachEngine3D)
#     vertex              Translate     origin at the vertex, axes as the global ones
#     vertex + edge       OZX           origin at the vertex, Z along the edge (start to end)
#     vertex + vertex     OZX           origin at the first, Z toward the second
#     vertex + 2 more     OZX           Z by the second, X by the third
#     vertex + circle     Concentric    origin at the circle's centre, Z on its axis
#     straight edge       NormalToEdge  Z along the edge, at its start
#     circle or arc       Concentric
#     flat face           FlatFace
#     face + vertex       TangentPlane
#     whole object        ObjectXY      the object's own placement
#   line (AttachEngineLine): straight edge or two vertices TwoPointLine, circle
#     AxisOfCurvature, two faces IntersectionLine, whole object ObjectZ
#   point (AttachEnginePoint): vertex Vertex, circle CenterOfCurvature, whole
#     object ObjectOrigin, other edges, faces and several vertices CenterOfMass

MODE_KIND = {"lcs": "csys"}


def _elem_kind(o, sub):
    """V vertex, E straight edge, C circle or arc, K other curve, F face, O whole object or a datum's own element."""
    if not sub:
        return "O"
    m = picks.SUB.match(sub)
    if not m:
        return "O"  # an LCS's own Origin, X_Axis, XY_Plane …
    sh = getattr(o, "Shape", None)
    if sh is None or sh.isNull():
        raise ToolError("invalid_state", f"{o.Label}.{sub}: {o.Label} has no shape to take {sub} from — give the whole object, or a binder, sketch or feature with a shape.")
    el = picks.element(sh, sub, o.Label)
    kind = m.group(1)
    if kind == "Vertex":
        return "V"
    if kind == "Face":
        return "F"
    try:
        c = el.Curve
        name = type(c).__name__
    except Exception:
        name = ""
    if name in ("Line", "LineSegment"):
        return "E"
    if name == "Circle":
        return "C"
    return "K"


def default_mode(kind, sig):
    """The attacher's mode for a datum kind and the references' kinds in
    order (a string of V E C K F O), and the order to give them in: a list of
    indexes. (None, None) when there is no plain choice: then mode is needed."""
    k = MODE_KIND.get(kind, kind)
    n = len(sig)
    order = list(range(n))
    if k in ("csys", "plane"):
        one = {"V": "Translate", "E": "NormalToEdge", "C": "Concentric", "K": "NormalToEdge", "F": "FlatFace", "O": "ObjectXY"}
        if n == 1:
            return one[sig], order
        if sorted(sig) in (["C", "V"],):
            return "Concentric", order
        if "V" in sig and 2 <= n <= 3 and all(c in "VE" for c in sig):
            v = sig.index("V")  # the origin first: the O-modes take it so
            return "OZX", [v] + [i for i in order if i != v]
        if sorted(sig) == ["F", "V"]:
            return "TangentPlane", order
        return None, None
    if k == "line":
        if sig in ("E", "VV"):
            return "TwoPointLine", order
        if sig == "C":
            return "AxisOfCurvature", order
        if sig == "FF":
            return "IntersectionLine", order
        if sig == "O":
            return "ObjectZ", order
        return None, None
    if k == "point":
        if sig == "V":
            return "Vertex", order
        if sig == "C":
            return "CenterOfCurvature", order
        if sig == "O":
            return "ObjectOrigin", order
        if all(c != "O" for c in sig) and n <= 4:
            return "CenterOfMass", order
        return None, None
    return None, None


def ref_object(doc, name, body=None):
    """The object a reference names, any kind, shown or hidden; one of the
    body's own first when two have that label."""
    if body is not None:
        for o in getattr(body, "Group", None) or []:
            if name in (o.Label, o.Name):
                return o
    return picks.named(doc, name, prefer=())


def attach_refs(doc, o, refs, mode=None, kind="csys", offset=None, body=None):
    """Attach the datum o to refs ["Obj.Vertex1", "Obj.Edge2", "Obj"] by
    mode (a FreeCAD MapMode), or by the default for the references (the
    table above). offset: the AttachmentOffset Placement. Returns
    { refs: [as kept, in order], mode }."""
    if not isinstance(refs, list) or not refs or len(refs) > 4 or not all(isinstance(r, str) and r for r in refs):
        raise ToolError("invalid_input", "refs: one to four references, \"Binder.Vertex3\", \"Skeleton.Edge2\" or a whole object \"Skeleton\" — a sketch, binder, datum, LCS or feature.")
    pairs, sig = [], ""
    for r in refs:
        head, sub = picks.split_ref(r)
        if head is None:
            raise ToolError("invalid_input", f"refs {r!r}: name the object too, \"Binder.{sub}\".")
        t = ref_object(doc, head, body)
        if t is None:
            raise ToolError("not_found", f"refs {r!r}: no object {head!r} — session_state names them; a binder or sketch by its label.")
        if t is o:
            raise ToolError("invalid_input", f"refs {r!r}: the datum cannot attach to itself.")
        sig += _elem_kind(t, sub)
        pairs.append((t, sub or ""))
    if mode:
        order, chosen = list(range(len(pairs))), str(mode)
    else:
        chosen, order = default_mode(kind, sig)
        if chosen is None:
            raise ToolError("invalid_input", f"refs: no plain mode for these references ({', '.join(refs)}) — give mode, a FreeCAD MapMode: "
                            "OZX (origin at a vertex, Z along an edge), ObjectXY, FlatFace, NormalToEdge, Concentric, Translate, TwoPointLine, CenterOfMass …")
    pairs = [pairs[i] for i in order]
    try:
        allowed = o.getEnumerationsOfProperty("MapMode") or []
    except Exception:
        allowed = []
    if allowed and chosen not in allowed:
        raise ToolError("invalid_input", f"mode {chosen!r}: not a FreeCAD attachment mode of this datum — its modes: {', '.join(allowed)}.")
    setattr(o, support_prop(o), pairs)
    o.MapMode = chosen
    if offset is not None:
        o.AttachmentOffset = offset
    return {"refs": [f"{t.Label}.{s}" if s else t.Label for t, s in pairs], "mode": chosen}


def world_json(o):
    """Where o is in the document's coordinates (its body or part's placement applied)."""
    try:
        p = o.getGlobalPlacement()
    except Exception:
        p = o.Placement
    return picks.placement_json(p)


def world_axes(o, third="normal"):
    """The world axis that an object's x, y and z run along (its global
    placement, with its body's; a placement as it is), as a record:
    { x: "+X", y: "+Z", normal: "-Y" } (orient.axis_word of each; third
    names the z key). None when it is not read."""
    from .. import orient

    try:
        if hasattr(o, "Rotation"):
            pl = o
        else:
            try:
                pl = o.getGlobalPlacement()
            except Exception:  # noqa: BLE001 - a stand-in: its own placement
                pl = o.Placement
        r = pl.Rotation
        t = [r.multVec(V(*e)) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
        w = [orient.axis_word((v.x, v.y, v.z)) for v in t]
        return {"x": w[0], "y": w[1], third: w[2]}
    except Exception:  # noqa: BLE001 - a reading only
        return None
