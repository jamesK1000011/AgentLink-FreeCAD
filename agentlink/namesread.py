# SPDX-License-Identifier: LGPL-2.1-or-later
"""Which object a typed name was read as (owner, 29 Nov: where the model
types a FreeCAD name, the hub takes the Name or the Label and says which
object it took). A name that is an object's own Name is not recorded; one
read by its Label, by its Label in another case, or by a label the object
had before object_rename is, and the answer lists them under namesRead:
[{ given, object (FreeCAD's Name), label, by }]. Each pair of a text and
an object is said once in a session (a body labelled Plate is not said
again on every call); a new object for the same text is said again."""

_state = {"read": [], "on": False, "said": None, "asked": {}}
_said = {}  # session key -> {(given, object Name)}
BY = ("label", "label, other case", "label before a rename")


def start(session_key=None):
    """Begin a top-level call; session_key: the pairs said before in this
    session are not said again (None: every pair is said)."""
    _state["read"] = []
    _state["on"] = True
    _state["asked"] = {}
    if session_key is None:
        _state["said"] = None
    else:
        if session_key not in _said and len(_said) > 50:
            _said.clear()
        _state["said"] = _said.setdefault(session_key, set())


def note(given, o, by=None):
    """o was found for the text given. by: one of BY, or None to work it out
    from o's Name and Label."""
    if not _state["on"] or o is None or not isinstance(given, str):
        return
    try:
        from . import needs

        if needs.dry():
            return
    except Exception:  # noqa: BLE001 - no needs module: record as usual
        pass
    name, label = str(getattr(o, "Name", "")), str(getattr(o, "Label", ""))
    ask = _state["asked"].get(given)
    if ask is not None and label != ask["made"]:
        # QA s1201b fix 8: an earlier call of this batch asked for this name
        # and got another (nameTaken); this call read the object made before.
        rec = {"given": given, "object": name, "label": label, "madeBefore": True, "askedBy": ask["call"], "made": ask["made"]}
        if rec not in _state["read"]:
            _state["read"].append(rec)
        return
    if given == name:
        return
    if by is None:
        by = "label" if given == label else ("label, other case" if given.lower() == label.lower() else None)
    if by is None:
        return
    said = _state.get("said")
    if said is not None:
        if (given, name) in said:
            return
        said.add((given, name))
    rec = {"given": given, "object": name, "label": label, "by": by}
    if rec not in _state["read"]:
        _state["read"].append(rec)


def asked(given, made, call):
    """Call call of this batch asked for the name given and FreeCAD made made
    (another label: the name was taken)."""
    if _state["on"] and isinstance(given, str) and given != made:
        _state["asked"][given] = {"call": call, "made": made}


def taken():
    """The records since start(), and stop recording."""
    got = list(_state["read"])
    _state["read"] = []
    _state["on"] = False
    return got
