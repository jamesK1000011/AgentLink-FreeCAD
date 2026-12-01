# SPDX-License-Identifier: LGPL-2.1-or-later
"""Word picks for faces: flat text, one grammar (owner, 29 Nov 2026).

    "top"             the one flat face facing +Z (refused on none or several)
    "top.max"         the face farthest along +Z, the same as "top.max[1]"
    "top.max[2]"      the second level from the farthest
    "top.min[1]"      the nearest level (the lowest up-facing face)
    "top.max[1,2,4]"  a list of levels; "top.max[1..3]" a range, both ends in;
    "top.max[1..3,5]" both together
    "top.all"         every flat face facing +Z
    "z.max[1]"        the highest flat face square to Z, whichever way it
                      faces; "z.min[1]" the lowest (x and y the same). A bare
                      "z" or "z[1]" is refused: the end is always named.

Side words are FreeCAD's standard view names with its view directions: top +Z,
bottom -Z, front -Y, rear +Y, right +X, left -X. Levels are the planes the
faces lie on, counted from 1. Faces on one plane share a level, so a level
with two faces is refused with both, as "top" is. max counts from the
farthest along the side's own direction (for bottom: the lowest), min from the
nearest. A list of picks (["top.max[1]", "rear.all"]) takes every face each
pick names; if one pick fails, the whole list is refused with that pick named.

Plain Python over facesel's face descriptions ({ center, normal, area, type,
name? }), so it runs and tests without FreeCAD. Nothing is guessed: every
answer says which faces each pick took (read_as)."""
import json
import re

from . import facesel
from .protocol import ToolError

SIDE_WORDS = {"top": "+z", "bottom": "-z", "front": "-y", "rear": "+y", "right": "+x", "left": "-x"}
AXES = {"x": 0, "y": 1, "z": 2}
ENDS = ("max", "min", "all")
MOST_INDICES = 50
_PICK = re.compile(r"^(?:(?P<frame>world|own):)?(?P<word>[a-z]+)(?:\.(?P<end>[a-z]+))?(?:\[(?P<idx>[^\]]*)\])?$")
FRAMES = ("world", "own")
_RANGE = re.compile(r"^(\d+)\.\.(\d+)$")

FORMS = ('a face pick: "top", "top.max", "top.max[2]", "top.min[1]", "top.max[1,2,4]", "top.max[1..3]", "top.all" '
         '(also bottom, front, rear, left, right), or "z.max[1]", "z.min[1]" (also x, y); a list of these for several; '
         '"world:" or "own:" before a pick names the frame of a turned object')


def is_pick(v):
    """Whether v is written as a word pick (a string that starts with a side
    or axis word followed by nothing, a dot or a bracket)."""
    if not isinstance(v, str):
        return False
    m = _PICK.match(v.strip())
    return bool(m) and (m.group("word") in SIDE_WORDS or m.group("word") in AXES)


def _indices(text, given):
    out = []
    for part in text.split(","):
        part = part.strip()
        if not part:
            raise ToolError("invalid_input", f"{given!r}: an empty place in the brackets — {FORMS}.")
        r = _RANGE.match(part)
        if r:
            a, b = int(r.group(1)), int(r.group(2))
            if a < 1 or b < a:
                raise ToolError("invalid_input", f"{given!r}: the range {part} must count up from 1 ({min(a, b) or 1}..{max(a, b)}); both ends are taken.")
            out.extend(range(a, b + 1))
        elif part.isdigit():
            i = int(part)
            if i < 1:
                raise ToolError("invalid_input", f"{given!r}: places count from 1, so [1] is the first — not [{part}].")
            out.append(i)
        else:
            raise ToolError("invalid_input", f"{given!r}: {part!r} is not a place — whole numbers from 1, a list [1,2,4] or a range [1..3]. {FORMS}.")
        if len(out) > MOST_INDICES:
            raise ToolError("invalid_input", f"{given!r}: at most {MOST_INDICES} places in one pick.")
    return list(dict.fromkeys(out))


def parse(given):
    """A pick string as { text, word, side|axis, end, places }. Refused with
    the forms when it is not one."""
    if not isinstance(given, str):
        raise ToolError("invalid_input", f"A face pick is text — {FORMS}.")
    text = given.strip()
    m = _PICK.match(text.lower())
    if not m:
        raise ToolError("invalid_input", f"{given!r} is not a face pick — {FORMS}.")
    word, end, idx = m.group("word"), m.group("end"), m.group("idx")
    frame = m.group("frame")
    if word not in SIDE_WORDS and word not in AXES:
        raise ToolError("invalid_input", f"{given!r}: {word!r} is not a side or axis word — {FORMS}.")
    if end is not None and end not in ENDS:
        raise ToolError("invalid_input", f"{given!r}: after the dot, max, min or all — not {end!r}.")
    if word in AXES and end not in ("max", "min"):
        raise ToolError("invalid_input", f"{given!r}: an axis pick names its end — \"{word}.max[1]\" (the highest along {word.upper()}) or \"{word}.min[1]\" (the lowest).")
    if idx is not None and end not in ("max", "min"):
        raise ToolError("invalid_input", f"{given!r}: places in brackets come after max or min (\"{word}.max[{idx}]\"), so the end they count from is named.")
    out = {"text": text, "word": word, "end": end, **({"frame": frame} if frame else {})}
    if word in AXES:
        if end not in ("max", "min"):
            raise ToolError("invalid_input", f"{given!r}: an axis pick names its end — \"{word}.max[1]\" (the highest along {word.upper()}) or \"{word}.min[1]\" (the lowest).")
        out["axis"] = AXES[word]
    else:
        out["side"] = SIDE_WORDS[word]
    out["places"] = _indices(idx, given) if idx is not None else ([1] if end in ("max", "min") else None)
    return out


def _flat(f):
    return f.get("type") == "plane" and f.get("normal") is not None


def _pool(faces, p):
    """The faces a pick chooses among, and the direction its levels are read
    along (max is the farthest along it)."""
    if "side" in p:
        ax = facesel.SIDES[p["side"]]
        pool = [i for i, f in enumerate(faces) if _flat(f) and facesel.side_word(f["normal"]) == p["side"]]
    else:
        k = p["axis"]
        ax = tuple(1.0 if j == k else 0.0 for j in range(3))
        pool = [i for i, f in enumerate(faces) if _flat(f) and (facesel.side_word(f["normal"]) or "  ")[1] == "xyz"[k]]
    return pool, ax


def levels(faces, pool, ax):
    """The planes the pool's faces lie on, farthest along ax first: a list of
    (position, [face indices])."""
    out = []
    for i in sorted(pool, key=lambda j: -facesel._dot(faces[j]["center"], ax)):
        v = facesel._dot(faces[i]["center"], ax)
        if out and abs(out[-1][0] - v) <= facesel.TIE:
            out[-1] = (out[-1][0], out[-1][1] + [i])
        else:
            out.append((v, [i]))
    return out


def _name(faces, i):
    return faces[i].get("name") or f"face {i + 1}"


def _show(faces, idx):
    items = []
    for i in idx[:facesel.LIST]:
        f = faces[i]
        d = {"face": _name(faces, i), "center": facesel._r(f["center"], 2)}
        if f.get("normal") is not None:
            k = facesel._len(f["normal"]) or 1.0
            d["normal"] = facesel._r([x / k for x in f["normal"]], 3)
        items.append(d)
    more = f" ({len(idx) - len(items)} more)" if len(idx) > len(items) else ""
    return json.dumps(items, separators=(", ", ": ")) + more


def _level_words(faces, lv, p):
    k = "xyz".index(p["side"][1]) if "side" in p else p["axis"]
    return ", ".join(f"[{n}] {'xyz'[k]} {facesel._num(facesel._level(faces[ids[0]], k))}"
                     + (f" ({len(ids)} faces)" if len(ids) > 1 else "")
                     for n, (_, ids) in enumerate(lv[:facesel.SHOWN_LEVELS], 1)) + (", …" if len(lv) > facesel.SHOWN_LEVELS else "")


def resolve_one(faces, given):
    """The face indices one pick names. Refused, with the faces or levels
    there, when it names none, or a place with two faces."""
    p = parse(given)
    pool, ax = _pool(faces, p)
    what = f"flat faces facing {p['word']} ({p['side'].upper()})" if "side" in p else f"flat faces square to {p['word'].upper()}"
    if not pool:
        raise ToolError("not_found", f"{p['text']!r}: no {what} on this shape.")
    if p["end"] is None:
        if len(pool) == 1:
            return pool
        raise ToolError("invalid_input", f"{p['text']!r}: {len(pool)} {what}, so it must say which: "
                                         f"\"{p['word']}.max[1]\", \"{p['word']}.min[1]\" or \"{p['word']}.all\". They are: {_show(faces, pool)}")
    if p["end"] == "all":
        return pool
    lv = levels(faces, pool, ax)
    if p["end"] == "min":
        lv = lv[::-1]
    out = []
    for n in p["places"]:
        if n > len(lv):
            raise ToolError("not_found", f"{p['text']!r}: place [{n}], but the {what} lie on {len(lv)} level{'s' if len(lv) != 1 else ''}, "
                                         f"counted from the {p['end']}: {_level_words(faces, lv, p)}.")
        ids = lv[n - 1][1]
        if len(ids) > 1:
            raise ToolError("invalid_input", f"{p['text']!r}: place [{n}] has {len(ids)} faces on one plane, so a place picks no one face. "
                                             f"Give a face name: {_show(faces, ids)}")
        out.append(ids[0])
    return out


def turned(faces, rot, base=(0.0, 0.0, 0.0), inverse=False):
    """The face descriptions read in another frame: each centre and normal
    turned by rot (3 rows of 3; inverse: by its transpose, after taking
    base off the centre), else as given. Names stay, so a face is the same
    face in both readings."""
    def mul(m, v):
        return [sum(m[i][j] * v[j] for j in range(3)) for i in range(3)]

    mt = [[rot[j][i] for j in range(3)] for i in range(3)]
    out = []
    for f in faces:
        g = dict(f)
        c = f.get("center")
        if c is not None:
            g["center"] = mul(mt, [c[k] - base[k] for k in range(3)]) if inverse else [x + b for x, b in zip(mul(rot, c), base)]
        n = f.get("normal")
        if n is not None:
            g["normal"] = mul(mt if inverse else rot, n)
        out.append(g)
    return out


def _one_reading(faces, given):
    try:
        return resolve_one(faces, given), None
    except ToolError as e:
        return None, e.message


def _readings(frames, given, p):
    """For a side or axis word that names faces in a turned object's frame
    other than in the world's (E20, approved 1 Dec: "front" can mean two
    axes): refused with both readings and the faces each names, so the
    caller picks. None when both readings name the same faces."""
    w = frames["world"]
    o = frames["own"]
    of = frames.get("of") or "the object"
    bare = given.split(":", 1)[-1] if isinstance(given, str) else given
    a, ea = _one_reading(w, bare)
    b, eb = _one_reading(o, bare)
    if a is not None and b is not None and sorted(a) == sorted(b):
        return None
    word = p.get("side", "").upper() or p["word"].upper()

    def said(faces, got, err):
        return _show(faces, got) if got is not None else f"none ({err})"

    raise ToolError("invalid_input", f"{bare!r} reads two ways, because {of} is turned. World {word}: {said(w, a, ea)}. "
                                     f"{of}'s own {word}: {said(w, b, eb)} (centres and normals in world). "
                                     f"Say which: \"world:{bare}\" or \"own:{bare}\".")


def resolve(faces, picks, frames=None):
    """The faces a pick or a list of picks names, in order, each once, and
    read_as: [{ pick, faces }] for the answer. One failed pick refuses all.
    frames: { world, own, of } face descriptions of the same faces in the
    world's frame and in a turned object's own frame (turned()); a pick
    with no frame word that names other faces in the two is refused with
    both readings, and "world:" or "own:" before the pick names the frame.
    Without frames, a frame word is read as the faces' own frame."""
    many = isinstance(picks, (list, tuple))
    items = list(picks) if many else [picks]
    if not items:
        raise ToolError("invalid_input", f"An empty list of face picks — {FORMS}.")
    out, read_as = [], []
    for given in items:
        try:
            p = parse(given)
            if frames is not None and p.get("frame"):
                got = resolve_one(frames[p["frame"]], given.split(":", 1)[1])
            elif frames is not None:
                _readings(frames, given, p)
                got = resolve_one(frames["world"], given)
            else:
                got = resolve_one(faces, given.split(":", 1)[1] if p.get("frame") else given)
        except ToolError as e:
            if many:
                raise ToolError(e.code, f"Nothing was done: one pick of the list failed. {e.message}") from None
            raise
        read_as.append({"pick": given, "faces": [_name(faces, i) for i in got]})
        out.extend(i for i in got if i not in out)
    return out, read_as
