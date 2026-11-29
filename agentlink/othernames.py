# SPDX-License-Identifier: LGPL-2.1-or-later
# Names other CAD software gives to what a tool does (owner, 29 Nov:
# SOLIDWORKS Shell is FreeCAD's Thickness). A recorded table with a public
# source for each name, in data/othernames.json: a fact, not a pick by
# spelling. tool_find ranks by it, the no-such-tool refusal names the tool,
# and a card shows it on request (what: ["otherNames"]).

import json
import os

_DATA = {}


def _load():
    if not _DATA:
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "othernames.json"), encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            d = {}
        _DATA["entries"] = d.get("entries") or {}
    return _DATA


def for_tool(tool):
    """[{ name, software, source (the URL it was read on) }] of tool, or []."""
    e = _load()["entries"].get(tool) or {}
    return [{"name": r["name"], "software": r["software"], "source": r.get("url", "")}
            for r in e.get("names") or [] if isinstance(r, dict) and r.get("name")]


def words_of(text):
    from .toolindex import tokens

    return set(tokens(str(text or "").replace("_", " ").replace("-", " ")))


def all_words(tool):
    """Every word of the tool's other names."""
    out = set()
    for r in for_tool(tool):
        out |= words_of(r["name"])
    return out


def named(text, tools=None):
    """[(tool, record)] whose other name is text in full, by its words
    ("Extruded Cut", "extruded_cut" and "ExtrudedCut" are alike: words only,
    split at a capital). tools: the names that exist."""
    import re

    t = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", str(text or ""))
    w = words_of(t)
    if not w:
        return []
    out = []
    for tool in _load()["entries"]:
        if tools is not None and tool not in tools:
            continue
        for r in for_tool(tool):
            if words_of(r["name"]) == w:
                out.append((tool, r))
    return out
