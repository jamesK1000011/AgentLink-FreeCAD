# SPDX-License-Identifier: LGPL-2.1-or-later
# Helpers for the tests repaired after the records work (28 Nov 2026).
# A tool's words are no longer one description text but the records of its
# card (agentlink/cards.py): the data tests that compared the old description
# word for word now check the records: the tool's text is the card's text,
# the card is sound for its schema, and every input the old schema had has
# its note in the card (a fact about the input is in the card, not gone).
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def card_is_the_tool(case, name, t, e, old_schema):
    """Assert, on unittest case, that tool t made from entry e carries e's
    card: its text is the card's text, the card checks against the schema,
    and each input of old_schema has an inputNotes line."""
    from agentlink import cards
    from agentlink.tooldata import card_text

    case.assertEqual(t.description, card_text(e), name)
    case.assertEqual(cards.check(name, e.get("card"), e["inputSchema"]), [], name)
    notes = (e["card"].get("inputNotes") or {})
    old = set(((old_schema or {}).get("properties") or {})) - RENAMED.get(name, set())
    case.assertEqual(sorted(old - set(notes)), [], f"{name}: inputs with no note in the card")
    limits_kept(case, name, t.schema, old_schema)


# Inputs renamed on purpose since the snapshot (rule R5: no alias). 29 Nov: the
# primitives take FreeCAD's property names, flat beside kind (primsizes.py).
RENAMED = {"part_primitive": {"size", "sides", "wedge"}, "pd_primitive": {"size"}}


# The limits an input's schema holds since 28 Nov ("input limits are in the
# schema and checked by the hub"): a limit may be new in the schema; one the
# old schema had stays.
LIMITS = ("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "multipleOf", "minItems", "maxItems")


def sans_limits(x):
    """x (a schema) without the limit keys, recursively."""
    if isinstance(x, dict):
        return {k: sans_limits(v) for k, v in x.items() if k not in LIMITS}
    if isinstance(x, list):
        return [sans_limits(v) for v in x]
    return x


def bare(schema):
    """tests/_meant.bare(schema), without the limit keys."""
    import _meant

    return sans_limits(_meant.bare(schema))


def limits_kept(case, name, new, old, path=""):
    """Each limit the old schema had is in the new one, with the same value."""
    if isinstance(old, dict):
        for k, v in old.items():
            if k in LIMITS:
                case.assertEqual((new or {}).get(k), v, f"{name}: {path}.{k}")
            elif isinstance(new, dict) and k in new:
                limits_kept(case, name, new[k], v, f"{path}.{k}")
    elif isinstance(old, list) and isinstance(new, list):
        for i, v in enumerate(old[:len(new)]):
            limits_kept(case, name, new[i], v, f"{path}[{i}]")


def card_has_every_input(case, name, e, old_schema):
    """For an entry e with no tool built: its card is sound for its schema
    and has a note for each input the old schema had."""
    from agentlink import cards

    case.assertEqual(cards.check(name, e.get("card"), e["inputSchema"]), [], name)
    notes = e["card"].get("inputNotes") or {}
    old = set(((old_schema or {}).get("properties") or {})) - RENAMED.get(name, set())
    case.assertEqual(sorted(old - set(notes)), [], f"{name}: inputs with no note in the card")
