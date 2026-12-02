# SPDX-License-Identifier: LGPL-2.1-or-later
# Meant changes to tool descriptions since the data tests' snapshots were taken
# (private records: famfix-findings.md): each tool's old words and the true facts
# added or changed. The data tests apply them to the snapshot before comparing
# byte for byte, so any other change to a description still fails.

DESCRIPTIONS = {
    'bim_import': ('Type, read (which reader)',
        "Type, read (which reader), and a note when what was read lies over the document's own model: the file is read in its own coordinates into this document (doc_new first for a document of its own)"),
    'bim_rebar': (', totalLength_m, mass_kg.',
        ", totalLength_m, mass_kg. FreeCAD's rebar is laid on a hidden Draft wire (its base, from which FreeCAD reads the bar's length)."),
    'fea_buckle': ('nd gmsh (timeout s, 300).',
        "nd gmsh (timeout s, 300). Its results are the answer and files in the out folder (files): it makes no FEM objects in the document's tree."),
    'fea_heat': ('300); needs ccx and gmsh.',
        "300); needs ccx and gmsh. Its results are the answer and files in the out folder (files): it makes no FEM objects in the document's tree."),
    'fea_modes': ('nd gmsh (timeout s, 300).',
        "nd gmsh (timeout s, 300). Its results are the answer and files in the out folder (files): it makes no FEM objects in the document's tree."),
    'fea_native': ('ElmerSolver is installed.',
        'ElmerSolver is installed. Refused, with nothing made, in a FreeCAD session that can no longer draw a FEM mesh ("Cannot add static property", FreeCAD\'s own fault): restart FreeCAD.'),
    'fea_results': (' (kept with the session, not the file), with stale: true and staleWhy when the body or the study changed since.',
        " (kept with the session, not the file), with solvedFor { document, body } and stale: true and staleWhy when the body or the study changed since. Only the solve of this document's study: one kept from another study or document is refused, named (fea_solve first)."),
    'fea_export': (' (both by default), name.',
        " (both by default), name. Only the solve of this document's study (solvedFor names it; another study's is refused)."),
    'fea_analysis': ('rary figures are typical.',
        "rary figures are typical. The study is Agent Link's, kept with the document: fea_analysis, fea_hold and fea_load add no FEM objects to the tree (fea_native builds it as FreeCAD's own analysis, fea_solve where its FEM route runs)."),
    'fea_solve': ('s ccx and gmsh installed.',
        's ccx and gmsh installed. When FreeCAD\'s FEM route fails, what it had made is taken out again and the own deck\'s results are the answer and files only (solvedBy says so). In a FreeCAD session where FreeCAD can no longer draw a FEM mesh ("Cannot add static property", a FreeCAD fault left by the first FEM mesh made while a window observer listened) the route fails until FreeCAD is restarted.'),
    'meshobj_segments': (': true makes those meshes',
        ": true makes those meshes, each in a colour of its own in the window (as FreeCAD's Mesh_Segmentation colours its segments)"),
    'pd_multitransform': ('t: stepOf) and go with it',
        "t: stepOf) and go with it; as FreeCAD's own command leaves them, the steps are hidden and listed after the MultiTransform, which is the tip and the one shown"),
    'td_balloon': ("ext number), at [dx, dy] from the view's centre",
        "ext number), at [dx, dy] paper mm from the view's centre. Its tip and bubble are kept as FreeCAD keeps them, in the view's own unscaled frame (OriginX/Y, X/Y over the view's scale)"),
    'td_circle_center_lines': (' only. Drawn by td_export, not in the window',
        " only. Drawn by td_export; in the window the same chain lines are drawn as FreeCAD's own cosmetic centre lines on those circles only, and FreeCAD's own crosses of the view (its ArcCenterMarks, which mark every arc's centre, a slot's ends too) are switched off"),
    'td_export': ("notes says what was skipped.",
        "notes says what was skipped; stacked names dimensions whose texts lie on one spot (td_dim_align or object_set X, Y moves one)."),
    'td_hatch': ('Drawn by td_export, not in the window;',
        "Drawn by td_export, and in the window as FreeCAD's own hatch (TechDraw::DrawHatch, its default pattern) on the view's face that shows each (window says which, or why none);"),
    'td_spreadsheet_view': ('an empty sheet is refused.',
        "an empty sheet is refused. size: the text's height on the paper, mm (3.5): the table's scale is set for it (reply: scale)."),
    'td_weld': ('page), drawn by td_export (the window shows the leader only',
        "page), drawn by td_export, and in the window as FreeCAD's own weld symbol on the leader (TechDraw::DrawWeldSymbol, with FreeCAD's own symbol for fillet, square, v, plug and surfacing; the other kinds show their words only, and window says which"),
    # 24 Nov, rename set 3 (rule R5): type -> extent, upToFace -> face.
    'pd_pad': ('normal: type length (length mm) | up_to_last | up_to_first | up_to_face (upToFace {',
        'normal: extent length (length mm) | up_to_last | up_to_first | up_to_face (face {'),
    'pd_pocket': ('body: type length | through_all | up_to_first | up_to_face (upToFace);',
        'body: extent length | through_all | up_to_first | up_to_face (face);'),
    # 18 Nov live build, 18 Nov: heavy changes estimated first, a big export a job.
    'part_from_mesh': ('omes the solid (note says so).',
        'omes the solid (note says so). refine about doubles the time; an estimate over a minute: the first call answers with the time and runs nothing, the same call again runs it.'),
    'insp_run': ('st [{ at, distance }], health.',
        'st [{ at, distance }], health. An estimate over a minute: the first call answers with the time and runs nothing, the same call again runs it.'),
    'export': ('nce: the chord error, 0.01 mm.',
        'nce: the chord error, 0.01 mm. Meshing B-spline faces can be slow: an estimate over 20 s runs as a job (job_status); in a batch an estimate over a minute answers with the time first, the same call again runs it.'),
    # Test drive of 20 Nov (findings 1, 2, 3, 9, 11, 12).
    'object_delete': ('Again, renamed). Reply: deleted, errors, health.',
        "Again, renamed). Reply: deleted, errors, health. A container that only holds the object is not a user (a Body, an App::Part, a group): an unused sketch or the tip feature of a Body deletes without force, and the Body's tip moves back."),
    'object_get': ('— use it, a feature has dozens. Changes nothing.',
        '— use it, a feature has dozens. Changes nothing. Several words go in one filter with | between them ("Length|Width"): a property that has one of them matches.'),
    'asm_joint': [
        # Test drive of 20 Nov (bicycle, findings 4, 3, 5): no flip by itself, keep, chain by teeth.
        ("gears and belt (radius1, radius2 — read off round edges when left out).",
         "gears and belt (radius1, radius2 — read off round edges when left out); chain, FreeCAD's belt joint with the ratio teeth1 / teeth2 (50 / 16 = 3.125): "
         "the teeth given, or read from a PartDesign Sprocket (NumberOfTeeth) in each part, pitch the chain pitch mm (12.7); gears and belt take teeth1, teeth2 too; "
         "reply ratio and ratioFrom."),
        ("(false keeps FreeCAD's way; left out, it is turned over when that stops parts overlapping).",
         "(false keeps FreeCAD's way; left out, no part is turned over by itself: parts that overlap after the solve get a warning naming them, with how to flip; "
         "autoFlip: true turns the moved part over when that stops the overlap, the old way, and flipWarning says when the flip put a part's centre on the other "
         "side of the joint's plane). keep: true, for parts already placed: the offset (and the turn about the joint) that holds them where they stand, so nothing "
         "moves — reply kept { property, at, axis, angle, moved }; not with offset, rotate, gap, reverse or autoFlip."),
        (': asm_check and asm_sweep show what still moves.',
        ": asm_check and asm_sweep show what still moves. near in a query is in document coordinates (where the part is now); nearLocal is a point in the part's own frame, as modelled. offset's direction depends on which part moves; gap: mm between the two joined faces after the solve, positive apart, negative overlapping — the tool finds the offset for it (gap or offset, not both). Reply also: gap (the result across the joint, mm, negative for overlap) and at (the centre of each element when picked, in document coordinates)."
         # asm2, 20 Nov: joints on datums (LCS) and the stored query's re-pick
         ' a or b may be a datum inside the part — an LCS, datum plane, line or point (element: its name or label, or { datum }): the joint sits on its origin along its z axis, and stays on through booleans and edits; put joints on LCS markers, not on faces a boolean makes. An end picked by a query keeps the query (queryKept): when a later change renumbers that face, the health check runs it again and re-points the joint ("re-picked Face12 -> Face15"), or leaves it broken and says why (nothing found, or two equal matches).'),
    ],
    'asm_sweep': ("Each step cuts every pair of parts (a call is dropped after about 80 s): with many parts, fewer steps or a shorter range, not a job.",
        "Each step cuts every pair of parts (a call is dropped after about 80 s): the sweep stops in time (about 60 s), and then answers the steps done with "
        "partial: true, stepsDone and continueWith { joint, from, to, steps } for the next call; with many parts, fewer steps or a shorter range, not a job. "
        "Overlaps there at the first step with the same volume at every step are static (a press fit, parts modelled into each other): staticOverlaps lists "
        "them with their volume, and verdict, collidesAt and clearFromStart count only the contacts the motion makes."),
    'asm_bom': (' volume }]; a part with no material has no mass.',
        " volume }]; a part with no material has no mass. A part can be in a print setup: then mass is the printed estimate (walls and infill) of an installed add-on that owns mass, massAs tells how and solidMass is the solid mass; without that add-on, massAs marks the mass as solid, not as printed. slice gives the slicer's own figure."),
    'material_set': ('bject_rename does not carry it to the new label.',
        "bject_rename does not carry it to the new label. The short ids of measure_mass also work (steel, stainless, aluminium, brass …): the tool sets a FreeCAD library card for one, or Agent Link's stock figures; mapped tells which."),
    # pipe 20 Nov (bicycle, skeleton build): pd_pipe on edges of any object and a tube profile; shape_query of wires; sheet_table makes a named sheet; object_list by label.
    'pd_pipe': ('Sweep a closed profile sketch along a path sketch (all its edges, joined end to end); subtractive: true cuts it. The profile should sit across the path\'s start. Orientation, corners: feature_edit { Mode: "Frenet", Transition: "Round corner" }. Reply: feature, volume mm³',
        'Sweep a closed profile along a path: a sketch in the body, a pd_binder of a skeleton or a wire; edges ["Edge3"] sweeps along those only, joined end to end (all its edges by default; shape_query { body: path, kind: "edge" } names them); subtractive: true cuts it. profile: a sketch across the path\'s start, or { circle: { d: 28.6, wall: 0.9 } } — a sketch made square to the path at its start with two circles, a tube (no wall: a rod); d and wall mm or an expression ("Geo.tt_od"). mode Standard | Fixed | Frenet | Auxiliary | Binormal, transition Transformed | Right corner | Round corner. Reply: feature, profile, path, edges, volume mm³'),
    'object_list': ('type: part of the type to keep ("Part::", "Sketch").',
        'type: part of the type to keep ("Part::", "Sketch"); a full type ("PartDesign::Body") also keeps the types derived from it. label: part of the label to keep, any case. Nothing kept: typesHere lists the types there are.'),
    'shape_query': ('Reply items: ref, type, area / length, centroid / mid, normal, radius, axis, center.',
        "Reply items: ref, type, area / length, centroid / mid, normal, radius, axis, center. body may also be an object of edges and no solid (a pd_binder of a skeleton, a sketch, a wire): kind is edge by default, each edge also has from and to [x,y,z], dir a line's direction."),
    'sheet_table': ('sheet (else a new one)',
        'sheet (made with that label when no sheet has it; else a new one)'),
}



# Branch explore/full-ste: every hub tool's description is rewritten in ASD-STE100, in place. A snapshot's
# words (with the meant changes above) must still be main's original word for word (scripts/ste_originals.json);
# the tool's words are then the STE text, which tests/test_ste_lint.py checks against that original: every
# number, unit, input name, other tool's name and guard word kept, every sentence 20 words at most.
_STE = {}


def _ste():
    if not _STE:
        import json
        import os

        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "scripts", "ste_originals.json"), encoding="utf-8") as f:
            _STE["orig"] = json.load(f)["tools"]
        with open(os.path.join(root, "agentlink", "data", "tools.json"), encoding="utf-8") as f:
            from agentlink.tooldata import card_words

            _STE["now"] = {n: card_words(e) for n, e in json.load(f)["entries"].items()}  # the card and the inputs' meanings: what the one text held
    return _STE


def _input_words(schema):
    return [p["description"] for p in ((schema or {}).get("properties") or {}).values() if isinstance(p, dict) and p.get("description")]


def words(description, schema):
    """The sorted words of a tool's description and of its inputs' own
    descriptions. Since 28 Nov a tool's words are spread over the card and
    the inputs (agentlink.tooldata.card_words), so a test compares words,
    not the one text."""
    return sorted(" ".join([description or ""] + _input_words(schema)).split())


def expected_words(name, old, schema):
    """words() of the snapshot's tool with its meant changes; the STE
    rewrite already holds the inputs' words (they come from card_words)."""
    text = description(name, old)
    if name not in FLAT_1127 and name in _ste()["now"] and text == _ste()["now"][name]:
        return sorted(text.split())
    return words(text, schema)


def word_gap(description, schema, expected, old_schema):
    """([words lost], [words that are new]) of a tool's words against the
    expected sorted words. A word that is new is allowed only in the meaning
    of an input that had none in old_schema (the one line per input of 28 Nov
    is new by design); no other new word, and no lost word, passes."""
    from collections import Counter

    a, b = Counter(words(description, schema)), Counter(expected)
    old_props = (old_schema or {}).get("properties") or {}
    allowed = Counter()
    for k, p in ((schema or {}).get("properties") or {}).items():
        if isinstance(p, dict) and p.get("description") and not (old_props.get(k) or {}).get("description"):
            allowed.update(p["description"].split())
    return sorted((b - a).elements()), sorted(((a - b) - allowed).elements())


def bare(schema):
    """schema without the descriptions of its own inputs (words() checks
    those); every other key, in its order, stays."""
    import copy

    s = copy.deepcopy(schema)
    for p in (s.get("properties") or {}).values():
        if isinstance(p, dict):
            p.pop("description", None)
    return s


# Rename sets of 24 Nov (owner rule R5: a renamed input keeps no alias).
# Per tool: "inputs" {old: new}, a dotted path for a key inside an object
# input ("move.geo"); "answer" {old: new} for answer fields; "words" [(old,
# new)], whole-word changes made to the snapshot's description and schema
# words and to the old handler's answers and refusals. The data tests give a
# case's inputs to the new entry by the new names (args_as_meant) and make
# the word changes in the old run (old_as_renamed).
_GEO = [("geo", "geometry"), ("geos", "geometry")]
RENAMES = {
    # Set 5: geo -> geometry (V.2), in sketch_extend, sketch_bspline and sketch_edit's keys; sketch_join's words.
    "sketch_extend": {"inputs": {"geo": "geometry"}, "words": _GEO},
    "sketch_bspline": {"inputs": {"geo": "geometry"}, "answer": {"geo": "geometry"}, "words": _GEO},
    "sketch_edit": {"inputs": {**{f"{k}.geo": "geometry" for k in ("move", "construction", "trim", "split")},
                               **{f"{k}.geos": "geometry" for k in ("fillet", "mirror")}}, "words": _GEO},
    "sketch_join": {"words": _GEO},
    # Set 6: flip and reverse -> reversed (V.2).
    "sketch_new": {"inputs": {"flip": "reversed"}, "words": [("flip", "reversed")]},
    "sketch_attach": {"inputs": {"flip": "reversed"}, "words": [("flip", "reversed")]},
    "asm_joint": {"inputs": {"reverse": "reversed"}, "words": [("reverse", "reversed")]},
    # Set 10: one property map, values (V.2). object_set's { property, value } (finding 12) went: values only.
    "feature_edit": {"inputs": {"set": "values"}, "words": [("set", "values")]},
    "varset_set": {"inputs": {"properties": "values"}, "words": [("properties", "values")]},
    "varset_new": {"inputs": {"properties": "values"}, "words": [("properties", "values")]},
    "pd_revolution": {"words": [("feature, set:", "feature, values:")]},
    # Set 11: args -> arguments (V.2), a call's inputs.
    "cookbook_run": {"inputs": {"args": "arguments"}, "words": [("args", "arguments")]},
    # Sets 4, 7, 9 (their refusal words are in CASES; pd_boolean's answer field in ANSWER_RENAMES).
    "pd_helix": {"inputs": {"profile": "sketch"}},
    "pd_loft": {"inputs": {"profile": "sketch"}},
    "pd_pipe": {"inputs": {"profile": "sketch"}},
    "pd_linear_pattern": {"inputs": {"occurrences": "count"}},
    "pd_polar_pattern": {"inputs": {"occurrences": "count"}},
    "pd_boolean": {"inputs": {"with": "bodies"}},
    "part_boolean": {"inputs": {"base": "body", "tools": "bodies"}},
    # Set 12 (26 Nov): no input is named like a step key (tool, each, writeTo). tool -> cutter, toolbit, endTool.
    # Whole phrases in "words", not the word tool: the descriptions use it in its plain sense too.
    "part_join": {"inputs": {"tool": "cutter"}, "words": [("base and tool:", "base and cutter:"), ("tool:", "cutter:")]},
    "cam_job": {"inputs": {"tool": "toolbit"}, "words": [("tool: {", "toolbit: {")]},
    "cam_op": {"inputs": {"tool": "toolbit"}, "words": [("tool {", "toolbit {"), ("cam_tool_add and tool)", "cam_tool_add and toolbit)")]},
    "robot_create": {"inputs": {"tool": "endTool"}},
    "robot_tool": {"inputs": {"tool": "endTool"}},
}


def _rename_words(name, text):
    import re

    for was, now in RENAMES.get(name, {}).get("words", ()):
        text = re.sub(r"(?<![\w])" + re.escape(was) + r"(?![\w])", lambda _m, now=now: now, text)
    return text


def args_as_meant(name, args):
    """A case's inputs, as the snapshot gave them, by the new names."""
    import copy

    ren = RENAMES.get(name, {}).get("inputs")
    if not ren or not isinstance(args, dict):
        return args
    args = copy.deepcopy(args)
    for path, new in ren.items():
        *outer, key = path.split(".")
        at = args
        for k in outer:
            at = at.get(k) if isinstance(at, dict) else None
        for d in (at if isinstance(at, list) else [at]):
            if isinstance(d, dict) and key in d:
                d[new] = d.pop(key)
    return args


def old_as_renamed(name, old):
    """The old handler's run with the renamed answer fields and words."""
    if name not in RENAMES:
        return old
    fields = RENAMES[name].get("answer", {})

    def walk(x, top=False):
        if isinstance(x, str):
            return _rename_words(name, x)
        if isinstance(x, list):
            return [walk(v) for v in x]
        if isinstance(x, dict):
            return {(fields.get(k, k) if top else k): walk(v) for k, v in x.items()}
        return x

    res = old.get("result")
    if isinstance(res, list) and res and res[0] == "ok" and isinstance(res[1], dict):
        res = [res[0], walk(res[1], True)] + walk(res[2:])
    elif isinstance(res, list):
        res = walk(res)
    return {**old, "result": res}


def _meant_only(name, old):
    if name not in DESCRIPTIONS:
        return old
    pairs = DESCRIPTIONS[name]
    for was, now in (pairs if isinstance(pairs, list) else [pairs]):
        assert old.count(was) == 1, (name, was)
        old = old.replace(was, now)
    return old


def _flat():
    """The tools whose inputs were made flat on 27 Nov (tests/_flat_1127.py and
    tests/_flat_1127b.py: description and inputSchema as made then; the new
    tests check what they say)."""
    import _flat_1127
    import _flat_1127b
    return {**_flat_1127.FLAT, **_flat_1127b.FLAT}


# The six of the first line (tests/test_flat_inputs_1127.py), and the five that
# took a list of objects and now take one item for each call
# (tests/test_flat_lists_1127.py).
# Flat tools changed again after 27 Nov: their SCHEMAS entry applies to the flat snapshot.
AFTER_FLAT = ("sketch_add", "sketch_external")
FLAT_1127 = ("sketch_add", "sketch_constrain", "pd_fillet", "pd_chamfer", "sketch_projection", "sketch_external",
             "td_cosmetic", "asm_fits", "cam_property_bag", "sheet_table", "pd_binder")


def description(name, old):
    """The snapshot's description of a tool with its meant change made, and
    then the STE rewrite when the result is main's original word for word."""
    if name in FLAT_1127:
        return _flat()[name]["description"]
    text = _rename_words(name, _meant_only(name, old))
    s = _ste()
    if name in s["now"] and s["orig"].get(name, {}).get("description") == text:
        return s["now"][name]
    return text


# Meant changes to what a converted tool does on the stand-in FreeCAD since
# its handler (the trace line at BASE, the line now, why). The data tests put
# the new line in place of the old one before they compare the traces.
TRACES = [
    (", 0.0873, False)", ", 0.5, False)",
     "Live 65: an exported mesh is made with an angular deflection of 0.5 rad (geometry.EXPORT_ANGULAR), not 0.0873: one loft face made 3.77 M triangles."),
    (".newObject('PartDesign::CoordinateSystem', 'LCS')", ".newObject('Part::LocalCoordinateSystem', 'LCS')",
     "20 Nov, skeleton workflow: pd_datum kind lcs makes FreeCAD 1.1's Part::LocalCoordinateSystem (an App::LocalCoordinateSystem, which a Body "
     "takes and Assembly joints read with its own origin, axes and planes); PartDesign::CoordinateSystem only where that type is not there."),
]


def trace_as_meant(lines):
    """A trace from BASE with the meant changes (TRACES) made."""
    out = []
    for ln in lines:
        if isinstance(ln, str):
            for old, new, _why in TRACES:
                ln = ln.replace(old, new)
        out.append(ln)
    return out


# Meant changes to a converted tool's inputSchema since its snapshot (test
# drive of 20 Nov): per tool, new descriptions of inputs, inputs put
# in after a named one (in that order), and the required list.
# a: near's frame said, nearLocal (20 Nov); b said as a, so the card holds at 900 tokens (bicycle drive).
_NEAR_A = "{ part, element }: \"Face6\", a datum (\"LCS\", { datum }), or a shape_query query (near picks the closest; nearLocal)."
_UPTO = "The face to go up to: { side: \"+z\" } (also of, largest; one face only), { at, normal }, \"Face8\", or shape_query's filters."
_EDGES = ("edges: [{ near: [x,y,z] } the edge nearest a point | { face: { side: \"+z\" } or { at, normal } } every edge of a face | { all: true }, "
          "kind: line|circle], a reference shape_query gives (\"Edge3\", \"Body.Edge3\"; a face's: its edges) or a list of them, "
          "or shape_query's filters ({ type: circle, radius, axis, near, outside, \u2026 })")  # outside: 26 Nov QA, fix 9
_FACES = ("faces: [{ side: \"+z\" } | { at, normal }] by where they are, a reference shape_query gives (\"Face8\", \"Body.Face8\") "
          "or a list of them, or shape_query's filters ({ type, normal, near, x, y, z, \u2026 })")
_PLANE_FACE = "XY | XZ | YZ, a datum plane's name, or a face { side: \"+z\" } | { at, normal }"
SCHEMAS = {
    "asm_joint": {"why": "findings 2, 3: gap across the joint; near's frame said, nearLocal. Bicycle 3, 4, 5: keep, autoFlip, chain by teeth. asm2: a datum (LCS) as an end",
                  "describe": {"a": _NEAR_A, "b": "As a."},
                  "enum_add": {"kind": ["chain"]},
                  # asm2: gap's own words left to the card (the card stays at 900 tokens)
                  "after": [("offset", "gap", {"type": "number"}),
                            ("reverse", "autoFlip", {"type": "boolean"}), ("autoFlip", "keep", {"type": "boolean"}), ("keep", "teeth1", {"type": "integer"}),
                            ("teeth1", "teeth2", {"type": "integer"})]},
    # 20 Nov, the skeleton workflow of the design kickoff: a datum on several references of any object,
    # its mode, its AttachmentOffset, and (part_datum) the Body or App::Part that holds it.
    "pd_datum": {"why": "skeleton workflow: refs, mode, offset",
                 "after": [("rotate", "refs", {"type": "array", "items": {"type": "string"},
                                               "description": "One to four references in order, any object: \"Binder.Vertex1\", \"Skeleton.Edge2\", a whole \"Skeleton\". Not with on."}),
                           ("refs", "mode", {"type": "string", "description": "With refs: a FreeCAD MapMode (OZX, ObjectXY, Translate, Concentric, NormalToEdge …)."}),
                           ("mode", "offset", {"type": "object", "description": "With refs: { at: [x,y,z], rotate: { axis, angle } }, the AttachmentOffset in the frame that the references give."})]},
    "part_datum": {"why": "skeleton workflow: refs, offset, body, part",
                   "after": [("to", "refs", {"type": "array", "items": {"type": "string"},
                                             "description": "One to four references in order, any object: \"Binder.Vertex3\", \"Skeleton.Edge2\", a whole \"LCS\". Not with to."}),
                             ("mode", "offset", {"type": "object", "description": "{ at: [x,y,z], rotate: { axis, angle } }: the AttachmentOffset, in the frame that the references give."}),
                             ("offset", "body", {"type": "string", "description": "A PartDesign Body to hold the datum."}),
                             ("body", "part", {"type": "string", "description": "An App::Part to hold the datum."})]},
    # pipe 20 Nov: pd_pipe's profile is a sketch or { circle }, its path any object with edges, and edges, mode, transition; object_list's label.
    "pd_pipe": {"why": "bicycle skeleton build: a tube along one edge of a binder",
                "replace": {"profile": {"description": "A sketch in the body, or { circle: { d, wall } }."}},
                "describe": {"path": "A sketch in the body, a binder, or another object with edges."},
                "after": [("path", "edges", {"description": "Edges of the path to sweep along, joined end to end: [\"Edge3\"]."}),
                          ("edges", "mode", {"type": "string"}), ("mode", "transition", {"type": "string"}),
                          # bicycle L5 build (21 Nov, finding 4): Refine off by default on a pipe
                          ("subtractive", "refine", {"type": "boolean", "description": "FreeCAD's Refine on the pipe; left out: FreeCAD's own value."})]},
    # bicycle L5 build (21 Nov, finding 3): a sketch hung on an edge again in place, or its lost element re-pointed
    "sketch_attach": {"why": "bicycle L5 finding 3: edge, mode, at, repair; s1127e QA H11: the face's form",
                      "describe": {"face": "{ side: \"+z\" | \"-z\" | \"+x\" | \"-x\" | \"+y\" | \"-y\", feature } or { at: [x,y,z], normal: [x,y,z], feature }. A face by its name is text in plane: \"Pad.Face3\"."},
                      "after": [("flip", "edge", {"type": "string", "description": "An object's edge, \"Binder.Edge1\": the sketch hangs on it."}),
                                ("edge", "mode", {"type": "string", "description": "On an edge: NormalToEdge (default), FrenetNB, FrenetTN, FrenetTB, Concentric, RevolutionSection."}),
                                ("mode", "at", {"type": "number", "description": "On an edge: where, 0 (its start) to 1 (its end)."}),
                                ("at", "repair", {"type": "boolean"}),
                                # 28 Nov ranking item 7: up, as on sketch_new
                                ("repair", "up", {"type": "string", "enum": ["x", "y", "z"]})]},
    # later bicycle runs, finding 1: a sweep of 25 parts checks only the pairs asked
    "asm_sweep": {"why": "bicycle runs finding 1: parts and skip",
                  "after": [("turn", "parts", {"type": "array", "items": {"type": "string"}}), ("parts", "skip", {"type": "array", "items": {"type": "string"}})]},
    "object_list": {"why": "bicycle skeleton build: a label filter", "after": [("type", "label", {"type": "string"})]},
    # bicycle drive of 20 Nov, finding 5: pd_gear on a plane (body, datum, LCS), turned on it
    "pd_gear": {"why": "bicycle finding 5: a gear on any plane",
                "after": [("at", "rotate", {"type": "object", "description": "{ axis: [x,y,z], angle: degrees }, on the plane."}),
                          ("rotate", "plane", {"type": "string", "description": "XY, XZ, YZ, a datum plane, \"LCS.XZ_Plane\" or an LCS."})]},
    # bicycle runs of 20 Nov, finding 5: relative: true keeps FreeCAD's default on a binder of a document-level source
    "pd_binder": {"why": "bicycle finding 5: Relative false for a source at document level", "after": [("frozen", "relative", {"type": "boolean"})]},
    # 21 Nov, one file for each part: link_make links an object of another .FCStd
    "link_make": {"why": "parts in other files: file", "after": [("to", "file", {"type": "string"})]},
    # 22 Nov efficiency design D1: pictures go to the file by default; width makes the window's picture smaller
    "window_snapshot": {"why": "efficiency design D1: width", "after": [("path", "width", {"type": "integer"})]},
    # 22 Nov co-work design E5 item 7b: the command's selection for its run only, the person's put back
    "cmd_run": {"why": "co-work E5 7b: select",
                "after": [("index", "select", {"type": "array", "items": {"type": "string"},
                                               "description": "Objects (\"Block\") or faces and edges (\"Block.Face6\") selected for this run only. The person's selection comes back after the run."})]},
    # 22 Nov (owner-approved): face selectors { side: "+z", of, largest } beside { at, normal }; one face only (agentlink/facesel.py)
    # 24 Nov, audit top 10 #1: length has a description (small models guessed height or depth)
    # 24 Nov, rename set 3 (rule R5, no alias): type -> extent, upToFace -> face
    "pd_pad": {"why": "face selectors; length described; rename set 3", "describe": {"upToFace": _UPTO, "length": "The pad's depth in mm, along the sketch's normal (extent length)."},
               "rename": {"type": ("extent", {"type": "string", "description": "length (default), up_to_first, up_to_last or up_to_face."}), "upToFace": ("face", None)}},
    "pd_pocket": {"why": "face selectors; length described; rename set 3", "describe": {"upToFace": _UPTO, "length": "The cut's depth in mm (extent length)."},
                  "rename": {"type": ("extent", {"type": "string", "description": "length (default), through_all, up_to_first or up_to_face."}), "upToFace": ("face", None)}},
    **{n: {"why": "face selectors", "describe": {"edges": _EDGES}} for n in ("pd_fillet", "pd_chamfer")},
    # 26 Nov QA, fix 9: outside (convex) or inside (concave) edges
    "shape_query": {"why": "26 Nov QA: outside edges", "after": [("inside", "outside", {"type": "boolean"})]},
    "pd_draft": {"why": "face selectors", "describe": {"faces": _FACES, "neutral": _PLANE_FACE}},
    "pd_thickness": {"why": "face selectors", "describe": {"faces": _FACES}},
    # 24 Nov, rename set 8 (rule R5): the plane-or-face field split in two, one meaning each
    "pd_mirrored": {"why": "face selectors; rename set 8",
                    "replace": {"plane": {"type": "string", "description": "XY, XZ, YZ (default) or a datum plane's name."}},
                    "after": [("plane", "face", {"description": "A flat face: { side: \"+z\" }, { at, normal } or \"Pad.Face3\"."})]},
    "pd_datum_plane": {"why": "face selectors; rename set 8",
                       "rename": {"on": ("plane", {"type": "string", "description": "XY (default), XZ, YZ or a datum plane's name."})},
                       "after": [("plane", "face", {"description": "A flat face: { side: \"+z\" }, { at, normal } or \"Pad.Face3\"."})]},
    # 24 Nov, local-model runs (a, b, kind sent for a constraint's fields): each constraint item typed on the card
    "sketch_constrain": {"why": "local-model runs: a constraint item's fields typed",
                         "replace": {"constraints": {
                             "type": "array", "description": "One item for each constraint: { type, refs, value, name }.",
                             "items": {"type": "object",
                                       "properties": {"type": {"type": "string", "description": "coincident, tangent, distance, radius \u2026 (the card lists all)."},
                                                      "refs": {"type": "array", "description": "Ids g or points [g, vertex]. Line 0 tangent to circle 1: [0, 1]."},
                                                      "value": {"type": "number", "description": "A size: mm, or deg for angle."},
                                                      "name": {"type": "string", "description": "A name for param_bind."}},
                                       "required": ["type"], "additionalProperties": False}}}},
    # 28 Nov ranking item 3: world points into sketch_add
    "sketch_external": {"why": "ranking A3: a face's outline", "after": [("edges", "face", {"anyOf": [{"type": "string"}, {"type": "object"}]})],
                        "required": []},
    "sketch_add": {"why": "ranking item 3: frame world", "after": [("name", "frame", {"type": "string", "enum": ["sketch", "world"]})]},
    # 25 Nov orientation fixes (owner-approved peer idea 3): up, the world axis that sketch y runs along
    "sketch_new": {"why": "face selectors; orientation: up",
                   "after": [("flip", "up", {"type": "string", "enum": ["x", "y", "z"],
                                             "description": "The world axis that sketch y runs along. On a standing face, z when left out."})],
                   "replace": {"face": {
        "type": "object",
        "description": "{ side: \"+z\" | \"-z\" | \"+x\" | \"-x\" | \"+y\" | \"-y\", of: the feature that made it, largest: true } (one face only), "
                       "or { at: [x,y,z] a point on the face, normal: [x,y,z] its outward normal }",
        "properties": {"side": {"type": "string", "enum": ["+z", "-z", "+x", "-x", "+y", "-y"]},
                       # 28 Nov ranking item 4: a tilted flat face, and a face by its surface type
                       "facing": {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3},
                       "type": {"type": "string", "enum": ["plane", "cylinder", "cone", "sphere", "torus", "bspline", "bezier", "revolution",
                                                           "extrusion", "offset"]},
                       "of": {"type": "string"}, "largest": {"type": "boolean"},
                       "at": {"type": "array", "items": {"type": "number"}}, "normal": {"type": "array", "items": {"type": "number"}},
                       "tol": {"type": "number"}},
        "additionalProperties": False}}},
}


# 29 Nov (owner): the primitives take FreeCAD's property names flat beside kind
# (agentlink/primsizes.py; rule R5, no alias). The whole schema is the data's.
FLAT_1129 = ("pd_primitive", "part_primitive")
# 29 Nov (owner): sketch_new's and sketch_attach's face is a face name or a
# word pick, text; finding a face by what it is went to face_find.
FACE_1129 = ("sketch_new", "sketch_attach")


def _data_schema(name):
    import json
    import os

    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agentlink", "data", "tools.json")
    with open(p, encoding="utf-8") as f:
        return json.load(f)["entries"][name]["inputSchema"]


def schema(name, old):
    """The snapshot's inputSchema of a tool with its meant change made."""
    import copy

    if name in FLAT_1129:
        return _data_schema(name)

    if name in FLAT_1127:
        old = _flat()[name]["inputSchema"]
        if name not in AFTER_FLAT:
            return old
    m = SCHEMAS.get(name) or {}
    if name == "pd_hole" and not m and name not in RENAMES:
        # QA s1201b fix 3 (2 Dec): direction, a world axis, sets FreeCAD's Reversed.
        new = copy.deepcopy(old)
        new["properties"]["direction"] = {"type": "string", "enum": ["+X", "-X", "+Y", "-Y", "+Z", "-Z"]}
        return new
    if not m and name not in RENAMES:
        return old
    new = copy.deepcopy(old)
    props = new["properties"]
    for k, text in m.get("describe", {}).items():
        props[k]["description"] = text
    for k, val in m.get("replace", {}).items():
        props[k] = val
    for k, (to, val) in m.get("rename", {}).items():
        # a field renamed in its place (rule R5: the old name is gone); val None keeps its value
        props = {(to if kk == k else kk): ((v if val is None else val) if kk == k else v) for kk, v in props.items()}
    for k, more in m.get("enum_add", {}).items():
        props[k]["enum"] = list(props[k]["enum"]) + list(more)
    for at, key, val in m.get("after", []):
        out = {}
        for k, v in props.items():
            out[k] = v
            if k == at:
                out[key] = val
        props = out
    new["properties"] = props
    if "required" in m:
        new["required"] = list(m["required"])
    ren = {k: v for k, v in RENAMES.get(name, {}).get("inputs", {}).items() if "." not in k}
    if ren:
        new["properties"] = {ren.get(k, k): v for k, v in new["properties"].items()}
        if "required" in new:
            new["required"] = [ren.get(k, k) for k in new["required"]]
    if name in RENAMES:  # the words of each description, not the schema's own keys
        def words(x):
            if isinstance(x, dict):
                return {k: (_rename_words(name, v) if k == "description" and isinstance(v, str) else words(v)) for k, v in x.items()}
            return [words(v) for v in x] if isinstance(x, list) else x

        new = words(new)
    if name in FACE_1129:
        new["properties"]["face"] = {"type": "string"}
    if name in ("pd_pad", "pd_pocket", "pd_hole"):
        # 30 Nov (owner): direction, a world axis, sets FreeCAD's Reversed (pd_hole: QA s1201b fix 3, 2 Dec).
        new["properties"]["direction"] = {"type": "string", "enum": ["+X", "-X", "+Y", "-Y", "+Z", "-Z"]}
    if name == "pd_linear_pattern":
        # 30 Nov: FreeCAD 1.1's second direction, a grid.
        new["properties"].update({"direction2": {"type": "string"}, "count2": {"type": "integer", "minimum": 1},
                                  "spacing2": {"type": "number", "exclusiveMinimum": 0}, "length2": {"type": "number"},
                                  "reversed2": {"type": "boolean"}})
    if name == "sketch_new":
        # 30 Nov: sketch_new { edge, mode, at } hangs the sketch on an edge, as sketch_attach does.
        new["properties"]["edge"] = {"type": "string"}
        new["properties"]["mode"] = {"type": "string"}
        new["properties"]["at"] = {"type": "number", "minimum": 0, "maximum": 1}
    # the keys in the order the entry keeps them
    return {k: new[k] for k in old}


# Inputs renamed since a converted tool's handler (rule R5, no alias): per
# tool, the new name -> the handler's old name, and the refusal words that
# changed with them (old, new), made in that order. The data tests give the
# handler the old names and put the new words in its refusals before the
# compare, so any other change still fails.
_PADWORDS = [("sides two with type UpToFirst: this FreeCAD (0.21.2) has two sides for type length only",
              "sides two with extent up_to_first: this FreeCAD (0.21.2) has two sides for extent length only"),
             ("give upToFace", "give face"), ("type ", "extent ")]
RENAMED = {
    "pd_pad": {"why": "rename set 3, 24 Nov", "args": {"extent": "type", "face": "upToFace"}, "words": _PADWORDS},
    "pd_pocket": {"why": "rename set 3, 24 Nov", "args": {"extent": "type", "face": "upToFace"}, "words": _PADWORDS},
    # rename set 8: one field, one meaning (plane: a plane's name; face: a face selector)
    "pd_datum_plane": {"why": "rename set 8, 24 Nov", "args": {"plane": "on", "face": "on"}, "words": [
        ("nothing was kept. on takes a flat face or XY | XZ | YZ.", "nothing was kept. face takes a flat face; plane takes XY, XZ, YZ or a datum plane."),
        ("on: XY, XZ, YZ, a datum plane's name (pd_datum_plane makes one), an LCS or its plane (\"LCS.XZ_Plane\"), \"Pad.Face3\" as shape_query names it, "
         "or a face { side: \"+z\" } or { at: [x,y,z], normal: [x,y,z] }.",
         "face: { side: \"+z\" }, { at: [x,y,z], normal: [x,y,z] } or \"Pad.Face3\". Give a plane as plane.")]},
    "pd_mirrored": {"why": "rename set 8, 24 Nov", "args": {"face": "plane"}},
}


def args_for_old(tool, args):
    """A case's inputs as the handler at BASE named them (RENAMED)."""
    names = RENAMED.get(tool, {}).get("args", {})
    return {names.get(k, k): v for k, v in args.items()}


def renamed_words(tool, old):
    """The handler's run with its refusal said in the renamed words (RENAMED)."""
    import copy

    words = RENAMED.get(tool, {}).get("words")
    res = old.get("result")
    if not words or not (isinstance(res, list) and res and res[0] == "refused"):
        return old
    old = copy.deepcopy(old)
    for was, now in words:
        old["result"][2] = old["result"][2].replace(was, now)
    return old


# Renamed answer fields (rename set 9): per tool, {old: new}. case_as_meant
# gives the old run's answer the new names.
ANSWER_RENAMES = {
    "pd_boolean": {"with": "bodies"},
}


# Answer fields a converted tool now adds to what its handler answered (the
# data tests take them out of the new answer before they compare): per tool,
# the field names and why.
RESULTS = {
    "asm_joint": (("gap", "gapIs", "gapWarning", "offset", "at", "flipWarning", "crossedPlane", "kept", "keepWarning", "ratio", "ratioFrom", "teeth", "queryKept", "sideCheck", "sideWarning"),
                  "findings 2, 3: the gap across the joint and where each element was picked; bicycle 3, 4, 5: keep, the flip's plane, a coupling's ratio; asm2: the ends whose query is kept"),
    "asm_sweep": (("staticOverlaps", "staticNote", "partial", "stepsDone", "continueWith", "partialNote", "pairsChecked", "pairsSkipped"), "bicycle 6, 7: a sweep in time, static overlaps apart; runs finding 1: the pairs counted"),
    "asm_bom": ((), "finding 11: rows of parts in a print setup carry massAs and solidMass (none in the stand-in's cases)"),
    "pd_datum": (("refs", "mode", "offset", "world", "type"), "skeleton workflow (20 Nov): a datum attached by refs says them, its mode, offset and world placement"),
    "part_datum": (("refs", "offset", "in", "world"), "skeleton workflow (20 Nov): refs, the container and the world placement"),
    "pd_pipe": (("sketch", "path", "edges", "sketchIs"), "pipe 20 Nov: a made tube sketch, a path of a binder or chosen edges are named (sketch, sketchIs: rename set 4)"),
    "sheet_table": (("newSheet",), "pipe 20 Nov: a sheet made with the label given"),
    "shape_query": (("shapeIs",), "pipe 20 Nov: an object of edges only"),
    "object_list": (("typesHere",), "pipe 20 Nov: the types there are when nothing is kept"),
    "pd_gear": (("on", "stored"), "bicycle finding 5: the plane used and the properties that keep the teeth"),
    "sketch_add": (("dimsNote",), "bicycle finding 6: dims asked of a kind with no size"),
    # 25 Nov orientation fixes (owner-approved audit 1, 7; peer idea 1): the frame in words, the face a side took
    "sketch_new": (("axes", "picked"), "orientation audit 1, 7: the frame in words on every answer; which face a side picked"),
    "sketch_state": (("axes",), "orientation audit 1: the frame in words"),
}


def result_as_meant(tool, new):
    """A case's new run with the fields RESULTS names taken out of its answer."""
    names = RESULTS.get(tool, ((),))[0]
    res = new.get("result")
    if not names or not (isinstance(res, list) and res and res[0] == "ok" and isinstance(res[1], dict)):
        return new
    return {**new, "result": [res[0], {k: v for k, v in res[1].items() if k not in names}] + res[2:]}


# Trace lines a converted tool now adds to what its handler did on the
# stand-in FreeCAD (the data tests take them out of the new trace before
# they compare): per tool, the lines' starts and why.
TRACE_ADDED = {
    "asm_joint": (("{j}.addProperty('App::PropertyString', 'AgentLinkQuery')", "{j}.AgentLinkQuery = "),
                  "asm2 20 Nov: an end picked by a query keeps the query on the joint (AgentLinkQuery) for the re-pick"),
}


def trace_added_out(tool, new):
    """A case's new run with the trace lines TRACE_ADDED names taken out."""
    starts = TRACE_ADDED.get(tool, ((),))[0]
    if not starts or not isinstance(new.get("trace"), list):
        return new
    import re

    pats = [re.compile(re.escape(s_).replace(re.escape("{j}"), r"[^.]+")) for s_ in starts]
    return {**new, "trace": [ln for ln in new["trace"] if not (isinstance(ln, str) and any(p.match(ln) for p in pats))]}


# Trace lines and objects a converted tool now adds on the stand-in FreeCAD
# (taken out of the new run before the compare, as TRACE_ADDED): per tool,
# the line starts, the object labels, and why.
TRACE_ADDED["draft_clone"] = (("addObject('App::FeaturePython', 'AgentLinkRecords')", "AgentLinkRecords."),
                              "7a8477d, bicycle finding 11: a clone keeps its source's material; the record (materialFrom) is written to the document's records object")
TRACE_ADDED["pd_gear"] = (("{j}.addProperty('App::PropertyInteger', 'AgentLinkTeeth'", "{j}.addProperty('App::PropertyLength', 'AgentLinkPitch'",
                            "{j}.addProperty('App::PropertyString', 'AgentLinkKind'", "{j}.AgentLinkTeeth = ", "{j}.AgentLinkPitch = ", "{j}.AgentLinkKind = "),
                           "bicycle finding 5: a sprocket's profile keeps its teeth and chain pitch for asm_joint kind chain")
OBJECTS_ADDED = {
    "draft_clone": (("Agent Link records",), "7a8477d: the records object that holds materialFrom"),
}


def objects_added_out(tool, new):
    """A case's new run with the objects OBJECTS_ADDED names taken out."""
    labels = OBJECTS_ADDED.get(tool, ((),))[0]
    if not labels or not isinstance(new.get("objects"), list):
        return new
    return {**new, "objects": [o for o in new["objects"] if o not in labels]}


# Meant changes to one case's run since the handler at BASE: the handler's
# old way is no longer the tool's way (a test drive found it wrong). The
# data tests make these changes to the old run before the compare, so any
# other change still fails. Per (tool, case): why, and the changes:
#   message: (old words, new words) in a refusal's message, once
#   set: answer fields with their new value; drop: answer fields gone
#   result: the whole new result (a refusal where the handler answered)
#   trace: [(old lines, new lines)]: a run of trace lines put in place of another
#   objects: the document's labels after the call
_KINDS = ("gears, belt (got", "gears, belt, chain (got")
_TURN_OVER = [  # the old way's flip on an overlap, gone (bicycle finding 4)
    "common(Solid<Base>, [Solid<Lid>])", "flipOnePart(<Fixed>)"]
_SLIDE_STEPS = [{"at": 0.0}, {"at": 5.0}, {"at": 10.0}]
CASES = {
    ("asm_joint", "a kind not offered"): {"why": "bicycle finding 5: kind chain", "message": _KINDS},
    ("asm_joint", "no kind"): {"why": "bicycle finding 5: kind chain", "message": _KINDS},
    ("asm_joint", "kept as FreeCAD put it, overlapping"): {
        "why": "bicycle finding 4: the warning names each overlap and its volume",
        "set": {"warning": "Parts overlap after the solve: Base/Lid 100 mm³ — a face picked the wrong way round, or the parts do not fit. "
                           "reversed: true flips the second part, or check the sizes."}},
    ("asm_joint", "a ball joint is not turned over"): {
        "why": "bicycle finding 4: the warning names each overlap and its volume",
        "set": {"warning": "Parts overlap after the solve: Base/Lid 100 mm³ — a face picked the wrong way round, or the parts do not fit. "
                           "reversed: true flips the second part, or check the sizes."}},
    ("asm_joint", "turned over to stop an overlap"): {
        "why": "bicycle finding 4: only autoFlip: true turns a part over; it reads the solve's state again first (one more solve)",
        "set": {"flipped": "turned over to stop the parts overlapping (autoFlip: true; leave autoFlip out to keep it as FreeCAD first put it)"},
        "trace": [(["solve(<Assembly>)", "common(Solid<Base>, [Solid<Lid>])", "flipOnePart(<Fixed>)"],
                   ["solve(<Assembly>)", "solve(<Assembly>)", "common(Solid<Base>, [Solid<Lid>])", "flipOnePart(<Fixed>)"])]},
    ("asm_joint", "turning over does not help"): {
        "why": "bicycle finding 4: no part is turned over by itself; the warning says how to flip",
        "set": {"warning": "Parts overlap after the solve: Base/Lid 100 mm³. The tool did not turn a part over. reversed: true turns the moved part over "
                           "on the joint; autoFlip: true lets the tool try it; else check the sizes."},
        "trace": [(_TURN_OVER + ["recompute()", "solve(<Assembly>)", "common(Solid<Base>, [Solid<Lid>])",
                                 "Base.Placement = Placement(V(0, 0, 0), Rotation(V(0, 0, 1), 0))",
                                 "Lid.Placement = Placement(V(0, 0, -5), Rotation(V(0, 0, 1), 0))", "recompute()", "solve(<Assembly>)"], [])]},
    ("asm_joint", "turned over, it no longer solves"): {
        "why": "bicycle finding 4: no part is turned over by itself; the warning says how to flip",
        "set": {"warning": "Parts overlap after the solve: Base/Lid 100 mm³. The tool did not turn a part over. reversed: true turns the moved part over "
                           "on the joint; autoFlip: true lets the tool try it; else check the sizes."},
        "trace": [(_TURN_OVER + ["Lid.Placement = Placement(V(0, 0, 0), Rotation(V(0, 0, 1), 0))", "recompute()", "solve(<Assembly>)",
                                 "Base.Placement = Placement(V(0, 0, 0), Rotation(V(0, 0, 1), 0))",
                                 "Lid.Placement = Placement(V(0, 0, -5), Rotation(V(0, 0, 1), 0))", "recompute()", "solve(<Assembly>)"], [])]},
    ("asm_sweep", "a slider that collides from the start"): {
        "why": "bicycle finding 7: the same overlap at every step is static (staticOverlaps); steps, verdict and collidesAt count motion contacts only",
        "set": {"steps": _SLIDE_STEPS, "verdict": "clear"}, "drop": ("collidesAt", "clearFromStart")},
    ("sketch_new", "plane wrong"): {
        "why": "bicycle finding 3: a plane may be an LCS's, a whole LCS or a Part datum plane; the refusal names what there is",
        "message": ("datum plane 'XW': not in Body — there: none.", "plane 'XW': no datum plane, coordinate system or plane of that name — there: XY, XZ, YZ.")},
    ("part_refine", "a PartDesign body's tip, made worse"): {
        "why": "7a8477d, bicycle finding 10: a tip's Refine that makes the body worse is set back and refused",
        "result": ["refused", "failed", "Refine made Housing worse: the volume went from 1000.000 to 500.000 mm³ (-50.00 %). Refine of Pad is set back, "
                                        "so Housing is as it was. body_check Housing says what is wrong with it now; leave the faces as they are, "
                                        "or rebuild the step that left them."],
        "trace": [(["Pad.Refine = True"], ["copy(Solid<housing>)", "Pad.Refine = True"]),
                  (["soundness(Solid<refined housing>)", "snapshot('part_refine')"], ["Pad.Refine = False", "recompute()"])]},
}


# Rename set 4 (24 Nov): pd_helix, pd_loft and pd_pipe take sketch, not profile; their words say sketch.
_PIPE_HINT = ("The profile should sit at the path's start, square to it; the path's edges must join end to end; a path that turns tighter than the profile fails.",
              "The sketch should sit at the path's start, square to it; the path's edges must join end to end; a path that turns tighter than the sketch fails.")
_LOFT_SECTIONS = ("the profiles after the first (profile), in order", "the sketches after the first (sketch), in order")
CASES.update({
    ("pd_pipe", "it fails"): {"why": "rename set 4: sketch in the words", "message": _PIPE_HINT},
    ("pd_pipe", "it adds nothing"): {"why": "rename set 4: sketch in the words", "message": _PIPE_HINT},
    ("pd_pipe", "the profile as its path"): {"why": "rename set 4: sketch in the words",
                                            "message": ("path: another sketch than the profile — the profile is swept", "path: not the sketch given in sketch — the sketch is swept")},
    ("pd_loft", "no sections"): {"why": "rename set 4: sketch in the words", "message": _LOFT_SECTIONS},
    ("pd_loft", "the profile among the sections"): {"why": "rename set 4: sketch in the words", "message": _LOFT_SECTIONS},
    ("pd_helix", "a cut that misses"): {"why": "rename set 4: sketch in the words",
                                        "message": ("The profile is swept around the axis: it must be closed, off the axis and not across it; a pitch smaller than the profile's height",
                                                    "The sketch is swept around the axis: it must be closed, off the axis and not across it; a pitch smaller than the sketch's height")},
})


# Rename set 7 (24 Nov): pd_linear_pattern and pd_polar_pattern take count, not occurrences.
_COUNT = ("occurrences: a whole number", "count: a whole number")
CASES.update({(t, c): {"why": "rename set 7: count in the words", "message": _COUNT}
              for t, c in (("pd_linear_pattern", "occurrences one"), ("pd_linear_pattern", "occurrences a fraction"),
                           ("pd_linear_pattern", "occurrences a boolean"), ("pd_polar_pattern", "occurrences one"))})


# Rename set 9 (24 Nov): pd_boolean takes bodies, not with; part_boolean body and bodies, not base and tools.
_PD_WITH = {"why": "rename set 9: bodies in the words", "message": ("with: ", "bodies: ")}
_PART_TOOLS = {"why": "rename set 9: body and bodies in the words",
               "message": ("tools: the bodies to fuse, cut away or keep in common with base.", "bodies: the bodies to fuse, cut away or keep in common with body.")}
CASES.update({
    ("pd_boolean", "with nothing"): _PD_WITH,
    ("pd_boolean", "with itself"): _PD_WITH,
    ("part_boolean", "no tools"): _PART_TOOLS,
    ("part_boolean", "tools left out"): _PART_TOOLS,
    ("part_boolean", "base among the tools"): {
        "why": "rename set 9: body and bodies in the words",
        "message": ("tools: base (Block) is among them — a body with itself changes nothing. tools: the other bodies; base: the one that is kept.",
                    "bodies: body (Block) is among them — a body with itself changes nothing. bodies: the other bodies; body: the one that is kept.")},
})


def case_as_meant(tool, case, old):
    """A case's run at BASE with the meant changes CASES names for it."""
    import copy

    names = ANSWER_RENAMES.get(tool)
    res = old.get("result")
    if names and isinstance(res, list) and res and res[0] == "ok" and isinstance(res[1], dict):
        old = {**old, "result": [res[0], {names.get(k, k): v for k, v in res[1].items()}] + res[2:]}
    m = CASES.get((tool, case))
    if not m:
        return old
    old = copy.deepcopy(old)
    res = old["result"]
    if "result" in m:
        res = old["result"] = copy.deepcopy(m["result"])
    if "message" in m:
        was, now = m["message"]
        assert res[0] == "refused" and res[2].count(was) == 1, (tool, case, res)
        res[2] = res[2].replace(was, now)
    if m.get("set") or m.get("drop"):
        assert res[0] == "ok", (tool, case, res)
        for k, v in m.get("set", {}).items():
            assert k in res[1], (tool, case, k)
            res[1][k] = copy.deepcopy(v)
        for k in m.get("drop", ()):
            del res[1][k]
    for was, now in m.get("trace", []):
        t = old["trace"]
        at = [i for i in range(len(t) - len(was) + 1) if t[i:i + len(was)] == was]
        assert len(at) == 1, (tool, case, was, at)
        old["trace"] = t[:at[0]] + list(now) + t[at[0] + len(was):]
    if "objects" in m:
        old["objects"] = list(m["objects"])
    return old
