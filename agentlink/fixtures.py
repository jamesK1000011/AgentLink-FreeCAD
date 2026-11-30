# SPDX-License-Identifier: LGPL-2.1-or-later
"""Fixture capture on an exception (ranking item 77, 30 Nov).

When a tool's code raises an exception that is not a refusal (a ToolError),
the call is written to fixtures/<date>-<time>-<tool>.json in the session
folder: the tool, its arguments, the error and its traceback, the hub's
version, FreeCAD's version and the document's objects (name, type, label,
valid). That is enough to make a test that calls the tool again on a
document built the same way. The newest KEEP are kept. Nothing is sent to
the agent; the refusal's words do not change. Writing is best-effort: a
fixture that cannot be written is skipped."""
import json
import os
import time
import traceback

DIR, KEEP, MOST_OBJECTS = "fixtures", 30, 200


def _doc_rows(doc):
    rows = []
    try:
        for o in list(doc.Objects)[:MOST_OBJECTS]:
            try:
                st = o.getStatusString() if hasattr(o, "getStatusString") else ""
            except Exception:  # noqa: BLE001
                st = ""
            rows.append({"name": o.Name, "type": o.TypeId, "label": o.Label, "status": st})
    except Exception:  # noqa: BLE001 - no document
        pass
    return rows


def _versions():
    out = {}
    try:
        from . import __version__ as v

        out["agentLink"] = v
    except Exception:  # noqa: BLE001
        pass
    try:
        import FreeCAD

        out["freecad"] = ".".join(str(x) for x in FreeCAD.Version()[:3])
    except Exception:  # noqa: BLE001
        pass
    return out


def capture(out_dir, tool, args, exc, doc=None, now=None):
    """Write one fixture; its path, or None when not written."""
    if not out_dir:
        return None
    try:
        folder = os.path.join(out_dir, DIR)
        os.makedirs(folder, exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(now if now is not None else time.time()))
        safe = "".join(c if c.isalnum() or c in "_-" else "_" for c in str(tool))[:40]
        path = os.path.join(folder, f"{stamp}-{safe}.json")
        n = 1
        while os.path.exists(path):
            n += 1
            path = os.path.join(folder, f"{stamp}-{safe}-{n}.json")
        try:
            text_args = json.loads(json.dumps(args, default=str))
        except (TypeError, ValueError):
            text_args = str(args)
        rec = {"tool": tool, "arguments": text_args, "error": f"{type(exc).__name__}: {exc}",
               "trace": "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))[-6000:],
               "versions": _versions(), "document": getattr(doc, "Name", None), "objects": _doc_rows(doc)}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rec, f, indent=1, ensure_ascii=False)
        trim(folder)
        return path
    except Exception:  # noqa: BLE001 - best-effort
        return None


def trim(folder, keep=KEEP):
    try:
        names = sorted(n for n in os.listdir(folder) if n.endswith(".json"))
        for n in names[:-keep]:
            os.remove(os.path.join(folder, n))
    except OSError:
        pass
