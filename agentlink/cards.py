# SPDX-License-Identifier: LGPL-2.1-or-later
"""Tool cards as records: one kind of fact per field (owner, 28 Nov 2026).

A card is data, small and typed, that code and an agent both read. Every
kind can be asked for alone, and one subject of a kind:
tool_find { card: "pd_chamfer", what: ["inputNotes.size2"] }.

The kinds (an entry's "card" in agentlink/data/tools.json, or a hub
tool's card in agentlink/data/hubcards.json):
  does          one line: what the tool does.
  inputNotes    { input: { means, unit, default, min, max, values, forms } }:
                what one input means; only means is required. min and max
                are stored only for a limit that the input's schema cannot
                hold (one that depends on another input); a limit of the
                schema (minimum, maximum, exclusiveMinimum, exclusiveMaximum,
                multipleOf, minItems, maxItems) lives there alone, the hub
                checks it before the call (agentlink/protocol.py), and
                serve() shows it in the note as min, max, over, under,
                multipleOf, minItems, maxItems (owner, 28 Nov).
  links         [ { inputs: [a, b, ...], rel, when, line } ]: a fact between
                inputs. rel: excludes | needs | with | overrides | order.
  effects       [ line ]: what the tool does to the model or the document
                that is not an input, a link, a refusal or an answer key.
  returns       { key: { means, unit } }: the answer's keys.
  refusalNotes  [ line ]: refusal facts that are not one of the tool's own
                refuse steps.
  hints         [ line ]: method advice only.
Made by code, never stored twice:
  inputs        the bare schema: types, enums, required; no description.
  refusals      the tool's own refuse steps: [ { code, when, message } ].
  examples      { plain, ready, fill } (agentlink/examples.py).

Default (owner, 28 Nov): every kind comes back except hints and refusals
(refusals and refusalNotes); those come when what names them, and hints
also at help level 1 and up (agentlink/helplevel.py)."""

KINDS = ("does", "inputNotes", "links", "effects", "returns", "refusalNotes", "hints")
MADE = ("inputs", "refusals", "examples")
BY_EXCEPTION = ("hints", "refusals", "refusalNotes")
NOTE_KEYS = ("means", "unit", "default", "min", "max", "values", "forms")
# The schema keys of a limit, and the note key that serve() shows each as.
SCHEMA_LIMITS = {"min": ("minimum", "exclusiveMinimum", "minItems"), "max": ("maximum", "exclusiveMaximum", "maxItems")}
SHOWN_AS = (("minimum", "min"), ("maximum", "max"), ("exclusiveMinimum", "over"), ("exclusiveMaximum", "under"),
            ("multipleOf", "multipleOf"), ("minItems", "minItems"), ("maxItems", "maxItems"))
RELS = ("excludes", "needs", "with", "overrides", "order")
# The order of the kinds in an answer.
ORDER = ("tool", "group", "changes", "does", "freecad", "otherNames", "inputs", "inputNotes", "links", "effects", "returns", "replyCost", "examples",
         "refusals", "refusalNotes", "hints")


def check(name, c, schema=None):
    """What is wrong with a card's records (an empty list: nothing)."""
    if not isinstance(c, dict):
        return [f"{name}.card: an object of {', '.join(KINDS)}"]
    out = []
    extra = set(c) - set(KINDS)
    if extra:
        out.append(f"{name}.card: unknown kinds {sorted(extra)}")
    if not isinstance(c.get("does"), str) or len(c["does"]) < 6:
        out.append(f"{name}.card.does: one line on what the tool does")
    props = ((schema or {}).get("properties") or {}) if schema is not None else None
    notes = c.get("inputNotes", {})
    if not isinstance(notes, dict):
        out.append(f"{name}.card.inputNotes: an object by input name")
        notes = {}
    for k, n in notes.items():
        if props is not None and k not in props:
            out.append(f"{name}.card.inputNotes.{k}: not an input")
        if not isinstance(n, dict) or not isinstance(n.get("means"), str) or not n["means"]:
            out.append(f"{name}.card.inputNotes.{k}: means, one line")
        elif set(n) - set(NOTE_KEYS):
            out.append(f"{name}.card.inputNotes.{k}: unknown keys {sorted(set(n) - set(NOTE_KEYS))}")
        if props is not None and isinstance(n, dict) and isinstance(props.get(k), dict):
            held = [x for x in ("min", "max") if x in n and any(y in props[k] for y in SCHEMA_LIMITS[x])]
            if held:
                out.append(f"{name}.card.inputNotes.{k}: {' and '.join(held)} also in the schema: the limit lives in the schema only")
    for i, L in enumerate(c.get("links", []) or []):
        ins = L.get("inputs") if isinstance(L, dict) else None
        if (not isinstance(L, dict) or L.get("rel") not in RELS or not isinstance(L.get("line"), str)
                or not isinstance(ins, list) or len(ins) < 2 or (props is not None and not all(x in props for x in ins))):
            out.append(f"{name}.card.links.{i}: inputs (2 or more), rel ({' | '.join(RELS)}), line")
    for k, r in (c.get("returns") or {}).items():
        if not isinstance(r, dict) or not isinstance(r.get("means"), str) or not r["means"]:
            out.append(f"{name}.card.returns.{k}: means, one line")
    for kind in ("effects", "refusalNotes", "hints"):
        v = c.get(kind, [])
        if not isinstance(v, list) or not all(isinstance(x, str) and x for x in v):
            out.append(f"{name}.card.{kind}: a list of lines")
    if props is not None:
        for k, p in props.items():
            if isinstance(p, dict) and "description" in p:
                out.append(f"{name}.inputSchema.{k}: no description (its meaning is in card.inputNotes)")
    return out


def bare(schema):
    """The schema with no description at any level (its meanings are in
    inputNotes). Property names are kept as they are, also an input named
    description."""
    if isinstance(schema, list):
        return [bare(x) for x in schema]
    if not isinstance(schema, dict):
        return schema
    out = {}
    for k, v in schema.items():
        if k == "description":
            continue
        if k == "properties" and isinstance(v, dict):
            out[k] = {name: bare(p) for name, p in v.items()}
        elif k in ("items", "anyOf", "oneOf", "allOf", "not", "additionalProperties") and isinstance(v, (dict, list)):
            out[k] = bare(v)
        else:
            out[k] = v
    return out


HUB = "hubcards.json"


def hub_cards():
    """The cards of the hub tools written in code (agentlink/data/hubcards.json)."""
    import json
    import os

    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", HUB)
    with open(p, encoding="utf-8") as f:
        got = json.load(f)["entries"]
    # Each entry says its source and date (the data-file rule); they are
    # not card records.
    return {n: {k: v for k, v in c.items() if k not in ("source", "date")} for n, c in got.items()}


_UNITS = {}


_NOTES = {}


def input_note(tool, key):
    """The card's inputNotes record of a tool's input ({ means, unit, forms,
    values, … }), or None. Read once from tools.json and the hub cards."""
    if not _NOTES:
        import json
        import os

        base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
        for fn in ("tools.json", HUB):
            try:
                with open(os.path.join(base, fn), encoding="utf-8") as f:
                    for name, e in json.load(f)["entries"].items():
                        notes = ((e.get("card") if isinstance(e, dict) and isinstance(e.get("card"), dict) else e) or {}).get("inputNotes") or {}
                        for k, n in notes.items():
                            if isinstance(n, dict):
                                _NOTES[(name, k)] = n
            except (OSError, ValueError, KeyError):
                pass
        _NOTES[None] = None
    return _NOTES.get((tool, key))


def input_unit(tool, key):
    """The unit that the card of the tool gives for an input (inputNotes
    unit), or None: the words of a limit refusal carry it."""
    if not _UNITS:
        import json
        import os

        base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
        for fn in ("tools.json", HUB):
            try:
                with open(os.path.join(base, fn), encoding="utf-8") as f:
                    for name, e in json.load(f)["entries"].items():
                        notes = ((e.get("card") if isinstance(e, dict) and isinstance(e.get("card"), dict) else e) or {}).get("inputNotes") or {}
                        for k, n in notes.items():
                            if isinstance(n, dict) and n.get("unit"):
                                _UNITS[(name, k)] = n["unit"]
            except (OSError, ValueError, KeyError):
                pass
        _UNITS[None] = None
    return _UNITS.get((tool, key))


def attach_hub(tools):
    """Give each hub tool its card from hubcards.json (tools: name → Tool)."""
    try:
        got = hub_cards()
    except Exception:  # noqa: BLE001 - no file: the tools keep their descriptions
        return 0
    n = 0
    for name, c in got.items():
        t = tools.get(name)
        if t is not None and not getattr(t, "fields", None):
            t.fields = dict(c)
            n += 1
    return n


def refusals(entry):
    """The tool's own refusals, read from its refuse steps:
    [ { code, when, message } ], in the order of the steps."""
    out = []

    def walk(x):
        if isinstance(x, dict):
            if "refuse" in x:
                m = x["refuse"]
                out.append({"code": x.get("code", "invalid_input"), **({"when": x["when"]} if x.get("when") else {}),
                            "message": m if isinstance(m, str) else (m.get("fmt") if isinstance(m, dict) else str(m))})
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    if isinstance(entry, dict):
        walk(entry.get("steps") or [])
        walk(entry.get("rules") or [])
    return out


def lines(c):
    """Every line of a card's records, in kind order: for the search index
    and other readers of the words (never shown as one text)."""
    if not isinstance(c, dict):
        return []
    out = [c.get("does", "")]
    for k, n in (c.get("inputNotes") or {}).items():
        out.append(f"{k}: {n.get('means', '')}")
        out += [f"{k}: {f}" for f in n.get("forms", []) or []]
    out += [L.get("line", "") for L in c.get("links", []) or []]
    out += list(c.get("effects", []) or [])
    out += [f"{k}: {r.get('means', '')}" for k, r in (c.get("returns") or {}).items()]
    out += list(c.get("refusalNotes", []) or [])
    out += list(c.get("hints", []) or [])
    return [x for x in out if x]


HEALTH_MEANS = ("the hub's health check after the call: { recompute, fault, shapes, sketches, measured, window, addons }, "
                "or \"nothing new\"; Check Geometry errors are also said at the top, in checkGeometry")


def with_limits(notes, schema):
    """The notes with each input's limits from its schema (the one place
    they live): min, max, over, under, multipleOf, minItems, maxItems."""
    props = (schema or {}).get("properties") or {}
    out = {}
    for k, n in notes.items():
        p = props.get(k)
        add = {to: p[frm] for frm, to in SHOWN_AS if isinstance(p, dict) and isinstance(p.get(frm), (int, float)) and not isinstance(p.get(frm), bool)}
        out[k] = {**n, **add} if add else n
    return out


_COMMANDS = {}


def freecad_commands(name):
    """The FreeCAD commands a tool calls, from tool_index.json (["PartDesign_Pad"]),
    or []. A fact of the index, shown on the card (owner, 29 Nov: the card
    says which FreeCAD command a tool calls, so a name that is not FreeCAD's
    is a stated mapping)."""
    if not _COMMANDS:
        import json
        import os

        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "tool_index.json"), encoding="utf-8") as f:
                d = json.load(f)
            ents = d.get("entries", d) if isinstance(d, dict) else {}
            _COMMANDS.update({k: list(v.get("commands") or []) for k, v in ents.items() if isinstance(v, dict)})
        except (OSError, ValueError):
            _COMMANDS["\0"] = []
    return _COMMANDS.get(name) or []


def serve(t, extra=None, want=None):
    """The card of tool t as tool_find answers it: every kind by default
    but hints and refusals; those when want names them (or hints at help
    level 1). extra: the made fields (examples, said, ...)."""
    from . import helplevel

    want = set(want or ())
    asked = {w.split(".", 1)[0] for w in want}
    c = getattr(t, "fields", None) or {}
    out = {"tool": t.name, "group": t.group, "changes": bool(t.changes)}
    out["does"] = c.get("does", "")
    cmds = freecad_commands(t.name)
    if cmds:
        out["freecad"] = cmds
    out["inputs"] = bare(t.schema)
    for k in ("inputNotes", "links", "effects", "returns"):
        if c.get(k):
            out[k] = c[k]
    if out.get("inputNotes"):
        out["inputNotes"] = with_limits(out["inputNotes"], t.schema)
    if t.changes and "health" not in (out.get("returns") or {}):
        # The hub adds health to every changing call's answer
        # (protocol.Server._call), so the card says it once for every
        # tool, an add-on's too.
        out["returns"] = {**(out.get("returns") or {}), "health": {"means": HEALTH_MEANS}}
    if extra:
        ex = {k: extra[k] for k in ("plain", "ready", "fill") if k in extra}
        if ex:
            out["examples"] = ex
        for k, v in extra.items():
            if k not in ("plain", "ready", "fill"):
                out[k] = v
    if "refusals" in asked:
        r = refusals(getattr(t, "entry", None))
        if r:
            out["refusals"] = r
    if "otherNames" in asked:
        from . import othernames

        on = othernames.for_tool(t.name)
        if on:
            out["otherNames"] = on
    rc = reply_cost(t.name)
    if rc:
        out["replyCost"] = rc
    if "refusalNotes" in asked and c.get("refusalNotes"):
        out["refusalNotes"] = c["refusalNotes"]
    if c.get("hints") and ("hints" in asked or helplevel.shown("hint")):
        out["hints"] = c["hints"]
    out = defaults_cut(out, want)
    return {k: out[k] for k in sorted(out, key=lambda k: ORDER.index(k) if k in ORDER else len(ORDER))}


_COSTS = {}


def reply_cost(name):
    """The tool's typical answer size (data/reply_costs.json, ranking item 10/48):
    { typicalTokens, largestTokens, parts: { part: tokens }, from }; None when not measured."""
    if not _COSTS:
        import json
        import os

        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "reply_costs.json"), encoding="utf-8") as f:
                _COSTS.update(json.load(f).get("entries") or {})
        except (OSError, ValueError):
            _COSTS["_none"] = {}
    e = _COSTS.get(name)
    if not e:
        return None
    return {"typicalTokens": e["typicalTokens"], "largestTokens": e["largestTokens"], **({"parts": e["parts"]} if e.get("parts") else {}),
            "from": f"{e['answers']} answers, {e['date']}"}


# The card's default fields, one named data setting (owner, 29 Nov: a
# baseline to test; a series names the set it ran with). AGENTLINK_CARD_DEFAULTS:
#   all  every field but hints and refusals (as before; the default)
#   v1   tool, freecad, does, inputs, inputNotes, one example, and the names
#        of the answer's parts only (returns as a list); the rest on request
#        (what: ["links", "effects", "returns"]).
#   v2   v1 and the effects (owner, 30 Nov, after s1129c: 0 of 207 card
#        reads asked for effects, and 14 runs needed one).
CARD_SETS = ("all", "v1", "v2")
V1_KEEP = ("tool", "group", "changes", "does", "freecad", "inputs", "inputNotes", "examples", "returns")
KEEP = {"v1": V1_KEEP, "v2": V1_KEEP + ("effects",)}


def card_set():
    import os

    v = os.environ.get("AGENTLINK_CARD_DEFAULTS", "all").strip().lower()
    return v if v in CARD_SETS else "all"


def defaults_cut(out, want=None):
    """The card cut to the default set when the call named no fields."""
    if want or card_set() == "all":
        return out
    got = {k: v for k, v in out.items() if k in KEEP[card_set()]}
    if isinstance(got.get("returns"), dict):
        got["returns"] = list(got["returns"])  # the names; what: ["returns"] gives their meanings
    ex = got.get("examples")
    if isinstance(ex, dict) and len(ex) > 1:
        k = next(iter(ex))
        got["examples"] = {k: ex[k]}
    left = [k for k in out if k not in got]
    if left:
        got["onRequest"] = left
    return got
