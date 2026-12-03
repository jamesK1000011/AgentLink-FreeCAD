# SPDX-License-Identifier: LGPL-2.1-or-later
"""One flat step for run, batch and fast (owner decisions, 26 and 27 Nov):

  { "tool": "pd_pad", "sketch": "Sketch", "length": 6 }

All three tools take the same list: { "calls": [ step, … ] } (27 Nov: a
client can force additionalProperties: false on the top level of a tool, so
the steps stand one level down). run runs the first step only.

The tool's name is tool. Its inputs stand beside it, by the names on its
card. There is no arguments wrapper.

Three keys of a step are the step's own and are never a tool's input:
tool, each and writeTo (RESERVED).

  * each: [15, 45] runs the step once for each value, in order; a range
    as text, "0..90 by 15", is its values with both ends in.
    "$x" in the inputs (also inside a list) is that value; "$x.edge" is the
    part of the value at that dotted path. One variable. The list can be an
    earlier call's answer: { "$from": 0, "$at": "made.faces" } (batch also
    takes $file), read when the step is reached (ranking 53, 29 Nov).
    A loop is one step (owner, 29 Nov): it has one call number, and its
    answer is one table, one row per pass (ranking 56); what narrows each
    row. A writeTo does not go with each.
  * writeTo: a .json file for the call's whole answer. A batch step only.
  * In run, each runs the step as a batch of that one step.

The old forms are refused with the new form in the words (rule R5: no
alias, nothing is read silently): { tool, arguments }, { call, … }, do,
as, when, then, else, let, try, choose, and each with in and steps.
arguments is refused as the old form only when the named tool has no
input called arguments (cookbook_run has one).

No tool has an input with a reserved name (tests/test_flat_call_1126.py
checks tools.json). A tool that has one cannot be given it in a step.

Plain Python: reads the tools' schemas only."""
import copy
import re

RESERVED = ("tool", "each", "writeTo")
OLD_KEYS = ("arguments", "as", "when", "then", "else", "let", "try", "choose")
MAX_EACH = 200  # the values of one each (a block takes at most 200 calls)
EXAMPLE = '{ "tool": "sketch_new", "plane": "XY" }'
RUN_EXAMPLE = '{ "tool": "pd_pad", "sketch": "Sketch", "length": 6 }'
RUN_FORM = 'run { "calls": [ ' + RUN_EXAMPLE + ' ] }'
LOOP_EXAMPLE = '{ "tool": "sketch_add", "each": [15, 45], "kind": "circle", "center": ["$each", 15], "radius": 5 }'
_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_VAR = re.compile(r"^\$([A-Za-z_][A-Za-z0-9_]*)(?:\.(\S+))?$")


def card_fields(server, name):
    t = getattr(server, "tools", {}).get(name) if isinstance(name, str) else None
    if t is None:
        return None
    return list(((getattr(t, "schema", None) or {}).get("properties") or {}))


class Refused(Exception):
    def __init__(self, words, no_tool=False):
        super().__init__(words)
        self.words = words
        self.no_tool = no_tool  # the step has no tool at all


def _form(name="pd_pad"):
    return f'{{ "tool": "{name}", <the inputs> }}'


def old_words(key, where, name=None):
    """The words for an old key of a step: what to write now."""
    n = name if isinstance(name, str) and name else "sketch_new"
    if key == "arguments":
        # The example's inputs are the named tool's own (27 Nov: doc_new was
        # shown with plane, which it does not have): sketch_new has plane;
        # any other tool is shown with its inputs not written out.
        shown = EXAMPLE if n == "sketch_new" else _form(n)
        return (f"{where}: arguments is the old form. Put the inputs beside tool: {shown}. "
                "There is no arguments wrapper.")
    if key == "call":
        return (f"{where}: {{ call, … }} is the old form of a step. A step is {_form(n)}, "
                "with the inputs beside tool.")
    if key == "as":
        return (f"{where}: as is not part of a step. To use an earlier call's answer in a batch, give "
                "\"$0.feature\" (call 0's answer, its key feature) where the value goes.")
    if key in ("when", "then", "else", "try", "choose"):
        return (f"{where}: {key} is not part of a step. A step is {_form(n)}. "
                "Send only the calls that you want to run.")
    if key == "let":
        return (f"{where}: let is not part of a step. Write the value in the inputs, or use each for a list of values: "
                f"{LOOP_EXAMPLE}.")
    if key == "do":
        return "do is now calls: { \"calls\": [{ \"tool\": \"sketch_new\", \"plane\": \"XY\" }] }. Nothing was run."
    return f"{where}: {key} is not part of a step."


_NUM = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)"
RANGE = re.compile(rf"^\s*({_NUM})\s*\.\.\s*({_NUM})(?:\s+by\s+({_NUM}))?\s*$")


def range_values(text, where):
    """The values of a range in each (owner, 30 Nov): "0..90 by 15" is
    [0, 15, 30, 45, 60, 75, 90]. Both ends are in, as in the picks
    ("[1..3]"); "by" is the step (1 when left out). A step that does not
    land on the end stops at the last value before it, and the answer has
    them all. Refused: step 0, a step away from the end, over MAX_EACH."""
    m = RANGE.match(text)
    a, b = float(m.group(1)), float(m.group(2))
    step = float(m.group(3)) if m.group(3) is not None else 1.0
    if step == 0:
        raise Refused(f"{where}: each {text!r}: the step after by is 0. \"0..90 by 15\" counts 0, 15 … 90.")
    if step < 0:
        raise Refused(f"{where}: each {text!r}: the step after by is a size, not signed. \"90..0 by 15\" counts down.")
    n = int(abs(b - a) / step + 1e-9) + 1
    if n > MAX_EACH:
        raise Refused(f"{where}: each {text!r} has {n} values. At most {MAX_EACH}: split the step.")
    sign = 1.0 if b >= a else -1.0
    whole = all(float(x).is_integer() for x in (a, b, step))
    out = []
    for k in range(n):
        v = a + sign * step * k
        out.append(int(round(v)) if whole else round(v, 9))
    return out


def _each_old(c, where):
    """An old loop form ({ each: name, in, steps }, or each: { x: [...] }): refused."""
    return (f"{where}: each is a list of values, or an earlier call's list as text (\"$0.made.faces\"): {LOOP_EXAMPLE}. "
            "The step runs once for each value, and \"$each\" is the value (\"$each.area\" one key of it). Steps inside steps are not part of a step.")


def _name_ok(n):
    return isinstance(n, str) and bool(_NAME.match(n))


def _show(v):
    import json

    try:
        t = json.dumps(v, ensure_ascii=False)
    except (TypeError, ValueError):
        t = repr(v)
    return t if len(t) <= 40 else t[:37] + "…"


def put_in(v, var, value):
    """v with every string "$var" put at value, and "$var.a[1]" at the part
    of value at that path (a new copy). A path that is not in value raises
    chain.Miss."""
    if isinstance(v, str):
        if v == f"${var}":
            return copy.deepcopy(value)
        if v.startswith(f"${var}."):
            from . import chain

            return copy.deepcopy(chain.at(value, chain.user_path(v[len(var) + 1:], f"${var}"), f"the value of ${var}"))
        return v
    if isinstance(v, list):
        return [put_in(x, var, value) for x in v]
    if isinstance(v, dict):
        return {k: put_in(x, var, value) for k, x in v.items()}
    return v


def _loose_vars(v, var, out):
    if isinstance(v, str):
        m = _VAR.match(v)
        if m and m.group(1) != var:
            out.append(v)
    elif isinstance(v, list):
        for x in v:
            _loose_vars(x, var, out)
    elif isinstance(v, dict):
        for x in v.values():
            _loose_vars(x, var, out)
    return out


def inputs_of(c):
    """The inputs of a flat step: every key but the reserved ones."""
    return {k: v for k, v in c.items() if k not in RESERVED}


def steps_of(server, c, where, runner="batch"):
    """The calls of one step as a list of { tool, inputs, writeTo, pass,
    of }, or Refused. c: the step as sent. where: "calls.2". runner: run,
    batch or fast. A step without each is one call. The inputs are copies."""
    if not isinstance(c, dict):
        from .protocol import describe

        # What it is, never its own text (an echo of a failed call makes the same call again more likely).
        raise Refused(f"{where} is {describe(c)}, not an object. A step is {EXAMPLE}.")
    if "tool" not in c:
        # A step whose one key is a tool's name, its inputs inside ({"history_undo": {"steps": 1}}; 3 Dec held
        # set, gemma 4 times): read as that tool. The inputs stay under the name, so check_input reads them from
        # inside and says so (unwrap_inputs: given <name>, as topLevel).
        own = [k for k in c if k not in RESERVED]
        if len(own) == 1 and isinstance(c[own[0]], dict):
            from .cookbook import own_name

            name = own_name(own[0])
            tools = getattr(server, "tools", None) or {}
            if isinstance(name, str) and name in tools:
                c = dict(c, tool=name)
    if "tool" not in c:
        if "call" in c:
            raise Refused(old_words("call", where, c["call"] if isinstance(c["call"], str) else None))
        if isinstance(c.get("each"), str):
            raise Refused(_each_old(c, where))
        if isinstance(c.get("arguments"), dict):
            raise Refused(old_words("arguments", where))
        for k in ("let", "when", "try", "choose"):
            if k in c:
                raise Refused(old_words(k, where))
        for k in ("get", "refuse", "push"):
            if k in c:
                raise Refused(f"{where}: {k} is not a step. A step is {_form('get')}: a read is the tool get, "
                              "for example { \"tool\": \"get\", \"what\": \"Body.volume\" }.")
        keys = [k for k in c if k not in RESERVED]
        raise Refused(f"{where}: a step has no \"tool\". A step is {_form()}, with the tool's plain name"
                      + (f" (it has: {', '.join(str(k) for k in list(c)[:6])})." if keys else "."), no_tool=True)
    name = c["tool"]
    if not isinstance(name, str) or not name.strip():
        from .protocol import describe

        raise Refused(f"{where} has a tool that is {describe(name)}, not a tool's name (text). A step is {EXAMPLE}.")
    label = f"{where} ({name})"
    fields = card_fields(server, name)
    held = set(fields or ())
    for k in OLD_KEYS:
        if k in c and k not in held:
            raise Refused(old_words(k, label, name))
    loop = None
    if "each" in c:
        # Owner, 29 Nov: each is a plain list or an earlier call's list as text
        # ("$0.made.faces"); the value of a pass is always "$each".
        from .chain import is_text_ref

        vals, var = c["each"], "each"
        if isinstance(vals, str) and RANGE.match(vals):
            vals = range_values(vals, label)
        elif isinstance(vals, str) and is_text_ref(vals):
            pass
        elif isinstance(vals, (dict, str)):
            raise Refused(_each_old(c, label))
        elif not isinstance(vals, list) or not vals:
            raise Refused(f"{label}: each is a list of values, at least one ([15, 45]), or an earlier call's list as text (\"$0.made.faces\"): {LOOP_EXAMPLE}.")
        if isinstance(vals, list) and len(vals) > MAX_EACH:
            raise Refused(f"{label}: each has {len(vals)} values. At most {MAX_EACH}: split the step.")
        loose = _loose_vars(inputs_of(c), var, [])
        if loose:
            raise Refused(f"{label}: {loose[0]} is not the value of each. \"$each\" is the value of a pass (\"$each.area\" one key of it).")
        loop = (var, vals)
    if "writeTo" in c:
        if runner != "batch":
            raise Refused(f"{label}: writeTo is a key of batch steps. {runner} gives its own answer; "
                          "use batch { calls: [{ tool, …, writeTo }] } to write a call's answer to a file.")
        if loop is not None:
            raise Refused(f"{label}: writeTo does not go with each: every pass would write the same file. Send one step for each file.")
    base = inputs_of(c)
    if loop is None:
        return [{"tool": name, "inputs": copy.deepcopy(base), "writeTo": c.get("writeTo") if "writeTo" in c else None, "each": None}]
    # A loop is one step (owner, 29 Nov): one part, its passes made when it is reached.
    return [{"tool": name, "inputs": copy.deepcopy(base), "writeTo": None, "each": {"var": loop[0], "values": copy.deepcopy(loop[1])}}]


NOT_IN_RUN = ("approve_file", "approve_code", "run", "batch", "fast")


def _step_name(c):
    t = c.get("tool") if isinstance(c, dict) else None
    return t if isinstance(t, str) and t.strip() else "no tool"


def extra_notice(calls):
    """The fact about the steps after the first: run takes one call."""
    rest = [f"{i} ({_step_name(c)})" for i, c in enumerate(calls) if i > 0]
    n = len(rest)
    return (f"run takes one call. It ran calls.0 only. {n} step{'s were' if n != 1 else ' was'} not run and not checked: {', '.join(rest)}. "
            "batch runs several calls.")


def with_notice(r, notice):
    """The answer r (an MCP result) with notice put after result, near the top."""
    import json

    from .protocol import compact

    try:
        body = json.loads(r["content"][0]["text"])
    except Exception:  # noqa: BLE001 - an answer that is not one JSON object stays as it is
        return r
    if not isinstance(body, dict):
        return r
    out = {}
    for k in ("result", "error"):
        if k in body:
            out[k] = body[k]
    out["notice"] = notice
    out.update({k: v for k, v in body.items() if k not in out})
    r = dict(r)
    r["content"] = [dict(r["content"][0], text=compact(out))] + list(r["content"][1:])
    return r


def run_call(server, params):
    """A call of run: { calls: [step, …] }, the same list as batch and fast.
    The first step runs as a call of the named tool, through the normal
    path, so the answer is the one a direct call gives. The steps after the
    first are not run and not checked: the answer says so (notice, after
    result). A step with each runs as a batch of its passes. Refused: the
    old flat form, an empty list, the approvals, run, batch and fast."""
    a = params.get("arguments")
    if not isinstance(a, dict):
        return server.refusal("invalid_input", f"run: the input is {RUN_FORM}.")
    if "calls" not in a:
        if "tool" in a:
            return server.refusal("invalid_input", f"run: the call goes in calls now. Send {RUN_FORM}. The inputs stand beside tool, inside the step. Nothing was run.")
        return server.refusal("invalid_input", f"run: calls is the list of calls. Send {RUN_FORM}. Nothing was run.")
    others = [k for k in a if k != "calls"]
    if others:
        return server.refusal("invalid_input", f"run takes only calls, not {', '.join(str(k) for k in others[:4])}. "
                                               f"Send {RUN_FORM}. batch has rollback. Nothing was run.")
    calls = a["calls"]
    if not isinstance(calls, list) or not calls:
        return server.refusal("invalid_input", f"run: calls is a list of one step at least. Send {RUN_FORM}. Nothing was run.")
    step = calls[0]
    try:
        parts = steps_of(server, step, "calls.0", runner="run")
    except Refused as e:
        return server.refusal("invalid_input", e.words)
    from .protocol import plain_name

    name = plain_name(server, parts[0]["tool"])
    if name in NOT_IN_RUN:
        if name == "run":
            return server.refusal("invalid_input", "run: tool is the tool to run, not run.")
        if name in ("batch", "fast"):
            return server.refusal("invalid_input", f"run: {name} is not a step of run. A step of run is one tool's call. Call {name} by its own name. Nothing was run.")
        return server.refusal("not_allowed", f"run: {name} takes only a direct call from the client, which asks the person first. "
                                              f"A step of run, batch or fast cannot call it. Call {name} by its own name. Nothing was approved.")
    if parts[0]["each"] is not None:
        r = server.call({"name": "batch", "arguments": {"calls": [step]}})
    else:
        r = server.call({"name": parts[0]["tool"], "arguments": parts[0]["inputs"]})
    return with_notice(r, extra_notice(calls)) if len(calls) > 1 else r


def off_limits(server, parts, first):
    """The first value of a loop's passes that is off its input's limits, as
    a refusal's words (which pass, which input); None when all are in. Only
    values given as they are: a reference ($from) is read when its pass runs."""
    from .chain import has_refs
    from .protocol import ToolError as _TE, _limits

    for p, part in enumerate(parts):
        t = server.tools.get(part["tool"])
        props = ((getattr(t, "schema", None) or {}).get("properties") or {}) if t is not None else {}
        for k, v in (part.get("inputs") or {}).items():
            spec = props.get(k)
            if not isinstance(spec, dict) or has_refs(v) or isinstance(v, bool) or not isinstance(v, (int, float, list)):
                continue
            try:
                at = first if isinstance(first, str) else f"calls.{first}"
                _limits(f"{at} pass {p} ({part['tool']}): input.{k}", spec, v, part["tool"], k)
            except _TE as e:
                return e.message.rstrip(".") + " (no pass of this loop runs)."
    return None


# ---- a loop as one step (owner, 29 Nov; ranking 53 and 56) -----------------------------------

# Steps that hold the call in a menu's or dialog's loop, or run as a job:
# a loop runs all its passes inside one call, so these go one step a value.
NOT_IN_LOOP = ("gui_input", "dialog_answer", "job_start")


def passes_of(server, name, base, each, where, resolve=None):
    """[(value, inputs)] for each pass of a loop step, or Refused. each:
    { var, values }; values a list, or a reference that resolve(v) reads
    now (an earlier call's answer, a file). Every pass's inputs are made
    and checked against the limits before the first pass runs."""
    var, vals = each["var"], each["values"]
    from . import chain

    if chain.is_ref(vals):
        if resolve is None:
            raise Refused(f"{where} ({name}): each is a reference, read only as the step runs.")
        try:
            vals = resolve(vals)
        except chain.Miss as e:
            raise Refused(f"{where} ({name}): each: {e.message}") from None
        if not isinstance(vals, list):
            raise Refused(f"{where} ({name}): each names {chain.there(vals)}, not a list: give the path of a list (\"$0.made.faces\").")
        if len(vals) > MAX_EACH:
            raise Refused(f"{where} ({name}): each names a list of {len(vals)}. At most {MAX_EACH} passes: split the step.")
    out = []
    for p, v in enumerate(vals):
        try:
            out.append((v, put_in(copy.deepcopy(base), var, v)))
        except chain.Miss as e:
            raise Refused(f"{where} ({name}) pass {p}: {e.message}") from None
    words = off_limits(server, [{"tool": name, "inputs": a} for _v, a in out], where) if out else None
    if words:
        raise Refused(words)
    return out


def loop_row(p, value, body):
    """One row of a loop's table: the pass, its value, then its answer."""
    row = {"pass": p, "value": value}
    if isinstance(body, dict):
        row.update({k: v for k, v in body.items() if k not in row})
    else:
        row["answer"] = body
    return row


def loop_table(name, var, rows, n):
    """A loop's answer: one row per pass, in order (ranking 56)."""
    return {"result": f"{name}: {len(rows)} of {n} passes", "each": var, "passes": len(rows), "of": n, "rows": rows}


def loop_refusal(name, var, p, value, err, rows, n):
    """The error of a loop stopped at pass p: the pass's own error, which
    pass and value, and the passes before it, which ran and stay."""
    err = dict(err) if isinstance(err, dict) else {"code": "failed", "message": str(err)}
    msg = (err.get("message") or f"{name} was refused").rstrip()
    if not msg.endswith("."):
        msg += "."
    ran = (f" Passes 0 to {p - 1} ran and stay." if p > 1 else " Pass 0 ran and stays.") if p else " No pass ran before it."
    err["message"] = f"pass {p} of {n} ({var} = {_show(value)}): {msg}{ran}"
    err["pass"] = p
    return err, loop_table(name, var, rows, n)


def run_passes(name, var, passes, call, want=None, checks=None, narrow=None, check=None, put=None, held=None):
    """Run a loop's passes in order. call(inputs) -> (ok, body). Returns
    (ok, answer, expect records or None): ok answer is the table; a refused
    pass gives (False, { error, loop }). want: what, applied to each row
    (narrow); checks: expect, checked on each pass (check, put, held): the
    loop stops after the first pass whose check does not hold."""
    rows, n = [], len(passes)
    for p, (v, args) in enumerate(passes):
        ok, body = call(args)
        if not ok:
            err, tab = loop_refusal(name, var, p, v, (body or {}).get("error") if isinstance(body, dict) else body, rows, n)
            return False, {"error": err, "loop": tab}, None
        shown = narrow(body, want) if want is not None and narrow is not None else body
        recs = None
        if checks is not None and check is not None:
            recs = check(body, checks)
            shown = put(shown, recs)
        rows.append(loop_row(p, v, shown))
        if recs is not None and not held(recs):
            tab = loop_table(name, var, rows, n)
            return True, tab, [dict(r, **{"pass": p}) for r in recs]
    return True, loop_table(name, var, rows, n), None
