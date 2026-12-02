# SPDX-License-Identifier: LGPL-2.1-or-later
"""Shorter answers for long sessions (owner, 30 Nov, ranking items 2, 4, 5, 6):

- Named sets for what: "brief", "geometry", "health" stand for the parts
  listed in SETS. A part of a set that the answer does not have is not a
  miss.
- A session default for what: whatDefault: [names] on any call sets it,
  whatDefault: [] clears it. Each answer it narrows says whatInForce.
- Delta answers (on by default): a part whose value is the same as in the
  last answer of the same tool for the same body or document is left out,
  and sameAsLast names those parts. When the document changed outside the
  hub's calls since then (an undo or an edit in the window: FreeCAD's undo
  count moved between calls), the whole answer comes back, and full says why.
- Lazy answers (on by default): a part larger than LAZY_CHARS is held back
  in the session. In its place: { held: "h3", size: tokens, kind }.
  get { what: "held.h3" } reads it.

The test settings AGENTLINK_DELTA=0 and AGENTLINK_LAZY=0 turn each off. A
part the call named in what is never left out or held back. KEEP parts are
always shown. $from / $at and expect read the whole answer (they run before
this)."""

import json
import os

SETS = {
    "brief": ["feature", "body", "document", "volume", "volumeChange", "box", "valid", "noChange", "partialCut", "copiesIdle", "copiesPartial", "checkGeometry", "sketchChange", "refused", "error"],
    "geometry": ["box", "bounds", "made", "direction", "where", "removed", "opens", "placement"],
    "health": ["health", "expected", "expectHeld", "checkErrors"],
}
KEEP = ("tool", "feature", "body", "document", "sketch", "type", "label", "ok", "error", "refused", "noChange", "partialCut", "copiesIdle", "copiesPartial", "checkGeometry", "sketchChange",
        "expected", "expectHeld", "renamed", "namesChanged", "notice", "warning", "warnings", "sections", "whatNotFound", "whatNames")
# Reads whose answer is what was asked for: never shortened.
SKIP = ("get", "guide_read", "record_read", "tool_find", "batch", "run", "fast", "session_state")
LAZY_TOKENS = 400  # owner, 30 Nov
LAZY_CHARS = LAZY_TOKENS * 4  # about 4 characters a token, the size rule used for cards
HELD_MAX = 200


def _on(name):
    return os.environ.get(name, "1").strip() not in ("0", "off", "false")


def delta_on():
    return _on("AGENTLINK_DELTA")


def lazy_on():
    return _on("AGENTLINK_LAZY")


def expand(want):
    """want with the named sets put in place of their names; (names, the set members)."""
    if not want:
        return want, set()
    out, members = [], set()
    for w in want:
        if w in SETS:
            for m in SETS[w]:
                if m not in out:
                    out.append(m)
                members.add(m)
        elif w not in out:
            out.append(w)
    return out, members


# ---- session state ---------------------------------------------------------------------

def _state(s):
    return s.__dict__.setdefault("_answershape", {"last": {}, "held": {}, "n": 0, "count": None, "doc": None, "default": None})


def set_default(s, value):
    """whatDefault: a list of names sets the session's default what; [] or None clears it."""
    from .protocol import ToolError
    from . import selectwhat

    st = _state(s)
    if value in (None, [], ""):
        st["default"] = None
        return
    st["default"] = selectwhat.names(value)
    if not st["default"]:
        raise ToolError("invalid_input", "whatDefault: a name or a list of names of the answers' parts, or [] to clear it.")


def default(s):
    return _state(s).get("default") if s is not None else None


def mark_before(s):
    """At a call's start: did the document's undo count move since the hub's
    last call ended (an undo or an edit in the window)? Then the delta
    baselines are dropped."""
    st = _state(s)
    doc = getattr(s, "doc", None)
    try:
        cnt = (doc.Name, doc.UndoCount, doc.RedoCount) if doc is not None else None
    except Exception:  # noqa: BLE001 - a document that is gone
        cnt = None
    st["outside"] = st.get("count") is not None and cnt is not None and cnt != st["count"]
    if st["outside"]:
        st["last"].clear()


def mark_after(s):
    st = _state(s)
    doc = getattr(s, "doc", None)
    try:
        st["count"] = (doc.Name, doc.UndoCount, doc.RedoCount) if doc is not None else None
    except Exception:  # noqa: BLE001
        st["count"] = None


# ---- the shaping ------------------------------------------------------------------------

def _ident(body):
    for k in ("body", "document", "sketch", "feature"):
        v = body.get(k)
        if isinstance(v, str):
            return f"{k}:{v}"
    return ""


def _same(a, b):
    try:
        return json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str)
    except (TypeError, ValueError):
        return False


def _kind(v):
    if isinstance(v, list):
        return f"list of {len(v)}"
    if isinstance(v, dict):
        return f"record of {len(v)} parts"
    return type(v).__name__


def shape(s, tool, body, asked=None):
    """The answer as shown: delta, then lazy. body: the whole answer (a dict);
    asked: the parts the call named in what (never left out)."""
    if s is None or not isinstance(body, dict) or tool in SKIP or body.get("error"):
        return body
    st = _state(s)
    asked = set(asked or ())
    out = dict(body)
    if delta_on():
        key = (tool, _ident(body))
        last = st["last"].get(key)
        st["last"][key] = dict(body)
        if last is not None:
            same = [k for k in body if k not in KEEP and k not in asked and k in last and _same(body[k], last[k])
                    and not (k == "health" and isinstance(body[k], dict) and body[k].get("fault"))]
            if same:
                for k in same:
                    out.pop(k, None)
                out["sameAsLast"] = {"tool": tool, **({"of": _ident(body).split(":", 1)[1]} if _ident(body) else {}), "parts": same}
        elif st.get("outside") and st.get("hadLast", {}).get(key):
            out["full"] = "the document changed outside these calls (an undo or an edit in the window) since the last answer"
        st.setdefault("hadLast", {})[key] = True
    if lazy_on():
        for k in list(out):
            if k in KEEP or k in asked or k in ("sameAsLast", "full", "whatInForce"):
                continue
            try:
                text = json.dumps(out[k], ensure_ascii=False, default=str)
            except (TypeError, ValueError):
                continue
            if len(text) <= LAZY_CHARS:
                continue
            st["n"] += 1
            ref = f"h{st['n']}"
            st["held"][ref] = out[k]
            while len(st["held"]) > HELD_MAX:
                st["held"].pop(next(iter(st["held"])))
            out[k] = {"held": ref, "size": len(text) // 4, "kind": _kind(out[k]), "read": f"get {{ what: \"held.{ref}\" }}"}
    return out


def held(s, ref):
    """A held part by its ref ("h3" or "held.h3"); KeyError when it is gone."""
    r = ref.split(".", 1)[1] if ref.startswith("held.") else ref
    return _state(s)["held"][r]
