# SPDX-License-Identifier: LGPL-2.1-or-later
"""Who owns a document, and the person's approval before an agent loses their work (red team 2 Dec, H1 and H2).

A document is the agent's when doc_new in this session made it: the session keeps each one by its Uid (a
document opened again from the same file, or another document with the same name, is not the agent's).
The documents the agent only changed stay the person's.

Four calls can lose the person's work for good, so on a document the agent did not make they need the person's
approval (approve_file), as app_restart save: all does:
- doc_close with discard: true, of a document with changes;
- doc_revert of a document with changes;
- doc_save_all, when it would save a document with changes over its file;
- doc_save over the file the document already has (no path, its own path, or overwrite: true).
Everything else stays as FreeCAD has it: an ordinary edit can be undone.
"""
import os

KIND = "person-doc"


def uid(doc):
    try:
        u = getattr(doc, "Uid", None)
        return str(u) if u else "name:" + str(doc.Name)
    except Exception:  # noqa: BLE001
        return None


def note_made(session, doc):
    """doc_new made doc: it is the agent's."""
    made = getattr(session, "agent_made", None)
    if made is None:
        made = session.agent_made = set()
    u = uid(doc)
    if u:
        made.add(u)


def made_by_agent(session, doc):
    if doc is None or session is None:
        return False
    if uid(doc) in (getattr(session, "agent_made", None) or ()):
        return True
    # A file this session saved from an agent's document, opened again: still the agent's.
    try:
        fn = getattr(doc, "FileName", "") or ""
        return bool(fn) and os.path.abspath(fn) in (session.__dict__.get("agent_files") or ())
    except Exception:  # noqa: BLE001
        return False


def _docs():
    import FreeCAD

    return list((FreeCAD.listDocuments() or {}).values())


def _find(ref):
    """An open document by internal name, label or file path."""
    for d in _docs():
        try:
            if ref in (d.Name, d.Label) or (d.FileName and os.path.abspath(os.path.expanduser(str(ref))) == os.path.abspath(d.FileName)):
                return d
        except Exception:  # noqa: BLE001
            continue
    return None


def _changed(doc):
    try:
        from .store import is_changed

        return bool(is_changed(doc))
    except Exception:  # noqa: BLE001
        return True


def at_risk(tool, args, session):
    """The person's documents this call would lose work in: [(doc, what)]. Empty: nothing to ask."""
    name = getattr(tool, "name", tool)
    cur = getattr(session, "doc", None)
    out = []

    def theirs(d):
        return d is not None and not made_by_agent(session, d)

    if name == "doc_close" and args.get("discard") is True:
        refs = args.get("documents") or ([cur.Name] if cur is not None else [])
        for r in refs:
            d = _find(r) if isinstance(r, str) else None
            if theirs(d) and _changed(d):
                out.append((d, "closed without saving: its changes are lost"))
    elif name == "doc_revert":
        if theirs(cur) and _changed(cur):
            out.append((cur, "taken back to its file: its changes are lost"))
    elif name == "doc_save_all":
        for d in _docs():
            if theirs(d) and getattr(d, "FileName", "") and _changed(d):
                out.append((d, "saved over its file"))
    elif name == "doc_save" and theirs(cur):
        fn = getattr(cur, "FileName", "") or ""
        p = args.get("path")
        if fn and os.path.exists(fn):
            same = p in (None, "") or os.path.abspath(os.path.expanduser(str(p))).removesuffix(".FCStd") == os.path.abspath(fn).removesuffix(".FCStd")
            if same or args.get("overwrite") is True:
                out.append((cur, "saved over its file"))
    return out


def gate(tool, args, session):
    """None when the call may run; else the pending answer that asks the person (approve_file)."""
    risk = at_risk(tool, args, session)
    if not risk:
        return None
    from . import approvals

    name = getattr(tool, "name", tool)
    rows = [(d.Label, getattr(d, "FileName", "") or "never saved", what) for d, what in risk]
    try:
        got = approvals.ask(KIND, name, f"{name}: the person's documents lose their changes",
                            [f"{lb} ({fn}): {what}" for lb, fn, what in rows],
                            approvals.identity(KIND, name, rows, {k: v for k, v in args.items() if k != "what"}),
                            shown={"document": ", ".join(lb for lb, _f, _w in rows), "file": ", ".join(fn for _l, fn, _w in rows)})
    except approvals.Refused as e:
        from .protocol import ToolError

        raise ToolError(e.code, e.message)
    if got.get("ok"):
        return None
    return {**got, "why": "The documents are the person's (an agent did not make them with doc_new): "
                          + "; ".join(f"{lb}: {what}" for lb, _f, what in rows)
                          + ". Call approve_file with the arguments in approve, then this call again. Nothing was changed."}
