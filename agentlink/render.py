# SPDX-License-Identifier: LGPL-2.1-or-later
# Pictures of the parts without a screen: an orthographic software
# rasteriser in numpy — shaded, with silhouettes and creases drawn, cut open
# at a plane, painted with a map (wall thickness, stress, a scan's
# deviation) and a legend — written as PNG. So an agent can look at what it
# made, headless, and see where a number says something is wrong.
#
# What is drawn comes in layers. The parts are a layer of their own; other
# families add theirs (register_layer: a scan, a reference) and their maps
# (register_map: stress, deviation …), each a function of the session.

import math
import struct
import zlib

import numpy as np

# Camera: the direction from the part towards the eye, and which way is up.
VIEWS = {
    "iso": ((1, -1, 1), (0, 0, 1)),
    "iso-front-left": ((-1, -1, 1), (0, 0, 1)),
    "iso-rear-left": ((-1, 1, 1), (0, 0, 1)),
    "iso-rear-right": ((1, 1, 1), (0, 0, 1)),
    "top": ((0, 0, 1), (0, 1, 0)),
    "bottom": ((0, 0, -1), (0, -1, 0)),
    "front": ((0, -1, 0), (0, 0, 1)),
    "rear": ((0, 1, 0), (0, 0, 1)),
    "left": ((-1, 0, 0), (0, 0, 1)),
    "right": ((1, 0, 0), (0, 0, 1)),
}
PALETTE = [(0.72, 0.45, 0.30), (0.40, 0.58, 0.78), (0.55, 0.70, 0.45), (0.80, 0.70, 0.40), (0.65, 0.50, 0.75), (0.45, 0.70, 0.70)]
BG = np.array([0.17, 0.19, 0.22])
LINE = np.array([0.06, 0.06, 0.07])
UNMEASURED = np.array([0.55, 0.55, 0.55])

LAYERS = {}
MAPS = {}


def register_layer(name, fn, about=""):
    """fn(session, args) -> [layer]; a layer is { name, V (n,3), F (m,3),
    color (r,g,b) or colors (n,3), creases: bool }."""
    LAYERS[name] = (fn, about)


def register_map(name, fn, about=""):
    """fn(session, args) -> { layers: [layer with values (n,)], unit, range?
    [lo, hi], symmetric?: bool, cmap?: "jet"|"jet_r", note? }."""
    MAPS[name] = (fn, about)


# ---- colour --------------------------------------------------------------------------------

def jet(t):
    t = np.clip(t, 0.0, 1.0)
    r = np.clip(1.5 - np.abs(4 * t - 3), 0, 1)
    g = np.clip(1.5 - np.abs(4 * t - 2), 0, 1)
    b = np.clip(1.5 - np.abs(4 * t - 1), 0, 1)
    return np.stack([r, g, b], axis=-1)


def colours_for(values, lo, hi, cmap="jet"):
    v = np.asarray(values, dtype=float)
    t = (v - lo) / (hi - lo) if hi > lo else np.zeros_like(v)
    if cmap == "jet_r":
        t = 1 - t
    c = jet(t)
    bad = ~np.isfinite(v)
    c[bad] = UNMEASURED
    return c


# ---- a tiny font for labels ---------------------------------------------------------------

_GLYPHS = {
    "0": "0e1113151911 0e", "1": "040c040404040e", "2": "0e11010204081f", "3": "1f020402011 10e",
    "4": "02060a121f0202", "5": "1f101e0101110e", "6": "0608101e11110e", "7": "1f010204080808",
    "8": "0e11110e11110e", "9": "0e11110f01020c", ".": "00000000000c0c", "-": "000000 1f000000",
    "+": "0004041f040400", ":": "000c0c000c0c00", "/": "00010204081000", "%": "18190204081303",
    " ": "00000000000000", "_": "0000000000001f", "(": "02040808080402", ")": "08040202020408",
    "A": "0e11111f111111", "B": "1e11111e11111e", "C": "0e11101010110e", "D": "1c12111111121c",
    "E": "1f10101e10101f", "F": "1f10101e101010", "G": "0e11101713110f", "H": "1111111f111111",
    "I": "0e04040404040e", "J": "07020202021 20c", "K": "11121418141211", "L": "1010101010101f",
    "M": "111b1515111111", "N": "11111915131111", "O": "0e11111111110e", "P": "1e11111e101010",
    "Q": "0e11111115120d", "R": "1e11111e141211", "S": "0f10100e01011e", "T": "1f040404040404",
    "U": "1111111111110e", "V": "11111111110a04", "W": "11111115151b11", "X": "11110a040a1111",
    "Y": "11110a04040404", "Z": "1f01020408101f",
}


def _glyph(ch):
    g = _GLYPHS.get(ch.upper(), _GLYPHS[" "]).replace(" ", "")
    return [int(g[i:i + 2], 16) for i in range(0, 14, 2)]


def text(img, s, x, y, colour=(0.92, 0.92, 0.92), scale=2):
    """Write s at (x, y), top-left, in 5 x 7 cells scaled up."""
    h, w = img.shape[:2]
    cx = x
    for ch in s:
        for row, bits in enumerate(_glyph(ch)):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    y0, x0 = y + row * scale, cx + col * scale
                    if 0 <= y0 < h - scale and 0 <= x0 < w - scale:
                        img[y0:y0 + scale, x0:x0 + scale] = colour
        cx += 6 * scale
    return cx


# ---- the rasteriser -----------------------------------------------------------------------

def _basis(view):
    d, up = VIEWS[view]
    back = np.array(d, dtype=float)
    back /= np.linalg.norm(back)
    right = np.cross(np.array(up, dtype=float), back)
    right /= np.linalg.norm(right)
    upv = np.cross(back, right)
    return right, upv, back


def _vertex_colours(layer):
    n = len(layer["V"])
    if layer.get("colors") is not None:
        return np.asarray(layer["colors"], dtype=float)
    return np.tile(np.asarray(layer.get("color", PALETTE[0]), dtype=float), (n, 1))


def draw(layers, view, width, height, frame=None, section=None, margin=14, bottom=0, stop_at=None, cut=None, cover=None):
    """One view of the layers, shaded: (rgb image h x w x 3 in 0..1,
    millimetres across, whether anything was drawn). stop_at (a time.time()):
    past it the triangles drawn one by one are left (cut, a list, gets
    the view's name), so a render never runs into the watchdog. cover (a
    dict) gets the share of the view's pixels a part covers, under the
    view's name: 0 is an empty picture."""
    import time as _t

    right, upv, back = _basis(view)
    light = back + 0.5 * upv + 0.2 * right
    light /= np.linalg.norm(light)
    img = np.tile(BG, (height, width, 1))
    zbuf = np.full((height, width), -np.inf)
    fid = np.full((height, width), -1, dtype=np.int64)
    bmask = np.zeros((height, width), bool)

    sec_n, sec_d = None, None
    if section:
        ax = section.get("axis", "x")
        sec_n = np.array({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[ax] if isinstance(ax, str) else ax, dtype=float)
        sec_n /= np.linalg.norm(sec_n)
        # Keep the half away from the eye, so the cut faces it.
        sec_sign = 1.0
        if (sec_n @ back < 0) != bool(section.get("flip")):
            sec_n, sec_sign = -sec_n, -1.0

    allv = [l["V"] for l in layers if len(l["F"])]
    if not allv:
        return img, 0.0, False
    P = np.concatenate(allv)
    if sec_n is not None:
        sec_d = sec_sign * float(section["offset"]) if "offset" in section else float(np.median(P @ sec_n))
        keep = P @ sec_n <= sec_d + 1e-9
        # Framed on the whole part, so a cut does not move the camera.
    if frame:
        at = np.asarray(frame["at"], dtype=float)
        half = float(frame["size"]) / 2
        cx, cy = at @ right, at @ upv
        sx = sy = 2 * half
    else:
        xs, ys = P @ right, P @ upv
        cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
        sx, sy = max(np.ptp(xs), 1e-6), max(np.ptp(ys), 1e-6)
    avail_w, avail_h = width - 2 * margin, height - 2 * margin - bottom
    scale = min(avail_w / sx, avail_h / sy)
    ox, oy = width / 2 - cx * scale, margin + avail_h / 2 + cy * scale

    face_normals, face_crease, face_tint, face_layer = [], [], [], []
    base = 0
    for layer in layers:
        V, F = np.asarray(layer["V"], dtype=float), np.asarray(layer["F"], dtype=np.int64)
        if not len(F):
            continue
        C = _vertex_colours(layer)
        T = V[F]
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        ln = np.linalg.norm(n, axis=1)
        ok = ln > 1e-12
        n[ok] /= ln[ok, None]
        # Seen from behind (the inside, through a cut): tinted, so a cut reads.
        behind = (n @ back) < 0
        shade = 0.22 + 0.78 * np.abs(n @ light)
        face_normals.append(n)
        face_crease.append(np.full(len(F), bool(layer.get("creases", True))))
        face_tint.append(behind)
        face_layer.append(np.full(len(F), len(face_layer)))
        px = V @ right * scale + ox
        py = oy - V @ upv * scale
        pz = V @ back
        tx, ty, tz = px[F], py[F], pz[F]
        tc = C[F]
        x0 = np.clip(np.floor(tx.min(1)).astype(int), 0, width - 1)
        x1 = np.clip(np.ceil(tx.max(1)).astype(int), 0, width - 1)
        y0 = np.clip(np.floor(ty.min(1)).astype(int), 0, height - 1)
        y1 = np.clip(np.ceil(ty.max(1)).astype(int), 0, height - 1)
        span = (x1 - x0 + 1) * (y1 - y0 + 1)
        small = span <= 4
        # Large triangles one by one, by their pixels.
        for j, i in enumerate(np.nonzero(~small & ok)[0]):
            if stop_at is not None and j % 512 == 0 and _t.time() > stop_at:
                if cut is not None and view not in cut:
                    cut.append(view)
                break
            xs_ = np.arange(x0[i], x1[i] + 1) + 0.5
            ys_ = np.arange(y0[i], y1[i] + 1) + 0.5
            gx, gy = np.meshgrid(xs_, ys_)
            (a0, a1, a2), (b0, b1, b2) = tx[i], ty[i]
            den = (b1 - b2) * (a0 - a2) + (a2 - a1) * (b0 - b2)
            if abs(den) < 1e-12:
                continue
            w0 = ((b1 - b2) * (gx - a2) + (a2 - a1) * (gy - b2)) / den
            w1 = ((b2 - b0) * (gx - a2) + (a0 - a2) * (gy - b2)) / den
            w2 = 1 - w0 - w1
            m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not m.any():
                continue
            z = w0 * tz[i, 0] + w1 * tz[i, 1] + w2 * tz[i, 2]
            if sec_n is not None:
                W = T[i]
                s_ = (w0[..., None] * W[0] + w1[..., None] * W[1] + w2[..., None] * W[2]) @ sec_n
                m &= s_ <= sec_d
            sub = zbuf[y0[i]:y1[i] + 1, x0[i]:x1[i] + 1]
            m &= z > sub
            if not m.any():
                continue
            sub[m] = z[m]
            col = (w0[..., None] * tc[i, 0] + w1[..., None] * tc[i, 1] + w2[..., None] * tc[i, 2]) * shade[i]
            bmask[y0[i]:y1[i] + 1, x0[i]:x1[i] + 1][m] = behind[i]
            img[y0[i]:y1[i] + 1, x0[i]:x1[i] + 1][m] = col[m]
            fid[y0[i]:y1[i] + 1, x0[i]:x1[i] + 1][m] = base + i
        # Small ones as points, nearest last.
        idx = np.nonzero(small & ok)[0]
        if len(idx):
            cxp = tx[idx].mean(1)
            cyp = ty[idx].mean(1)
            czp = tz[idx].mean(1)
            if sec_n is not None:
                keep = T[idx].mean(1) @ sec_n <= sec_d
                idx, cxp, cyp, czp = idx[keep], cxp[keep], cyp[keep], czp[keep]
            ix = np.clip(cxp.astype(int), 0, width - 1)
            iy = np.clip(cyp.astype(int), 0, height - 1)
            order = np.argsort(czp)
            flat = iy[order] * width + ix[order]
            zz = np.full(height * width, -np.inf)
            zz[flat] = czp[order]
            owner = np.full(height * width, -1, dtype=np.int64)
            owner[flat] = idx[order]
            win = zz > zbuf.ravel()
            pix = np.nonzero(win)[0]
            if len(pix):
                f = owner[pix]
                col = tc[f].mean(1) * shade[f, None]
                bmask.ravel()[pix] = behind[f]
                zbuf.ravel()[pix] = zz[pix]
                img.reshape(-1, 3)[pix] = col
                fid.ravel()[pix] = base + f
        base += len(F)

    # Lines: silhouettes (a part against the background, or a jump in
    # depth) and creases (neighbouring faces of a CAD part meeting at over
    # 35°; a scan's own facets are not drawn).
    fn = np.concatenate(face_normals) if face_normals else np.zeros((0, 3))
    fc = np.concatenate(face_crease) if face_crease else np.zeros(0, bool)
    fl = np.concatenate(face_layer) if face_layer else np.zeros(0, np.int64)
    diag = math.hypot(sx, sy)
    edge = np.zeros((height, width), bool)
    for dy, dx in ((0, 1), (1, 0)):
        a = fid[: height - dy, : width - dx]
        b = fid[dy:, dx:]
        za = zbuf[: height - dy, : width - dx]
        zb = zbuf[dy:, dx:]
        diff = a != b
        sil = diff & ((a < 0) ^ (b < 0))
        both = diff & (a >= 0) & (b >= 0)
        with np.errstate(invalid="ignore"):
            dz = np.where(np.isfinite(za) & np.isfinite(zb), za - zb, 0.0)
        # A step of a few tenths (engraved text seen head on) is a line too.
        jump = both & (np.abs(dz) > 0.004 * diag)
        crease = np.zeros_like(both)
        if both.any():
            ia, ib = a[both], b[both]
            cosang = np.einsum("ij,ij->i", fn[ia], fn[ib])
            # Two parts touching (a lid on its box): their meeting line drawn.
            crease[both] = ((cosang < math.cos(math.radians(35))) & fc[ia] & fc[ib]) | (fl[ia] != fl[ib])
        e = sil | jump | crease
        edge[: height - dy, : width - dx] |= e
    # Inside a solid, seen through a cut: hatched, so the cut reads as one.
    if sec_n is not None and bmask.any():
        yy, xx = np.mgrid[0:height, 0:width]
        hatch = ((xx + yy) % 7) < 2
        img[bmask] = img[bmask] * 0.45 + np.array([0.62, 0.16, 0.14]) * 0.55
        img[bmask & hatch] *= 0.6
    img[edge] = img[edge] * 0.25 + LINE * 0.75
    drawn = bool((fid >= 0).any())
    if cover is not None:
        cover[view] = float((fid >= 0).mean())
    return img, (width / scale), drawn


def legend(img, lo, hi, unit, cmap, label, y):
    h, w = img.shape[:2]
    x0, x1 = 20, w - 20
    bar = np.linspace(0, 1, max(2, x1 - x0))
    cols = jet(1 - bar if cmap == "jet_r" else bar)
    img[y:y + 12, x0:x1] = cols[None, :, :]
    fmt = (lambda v: f"{v:.3f}") if max(abs(lo), abs(hi)) < 1 else (lambda v: f"{v:.2f}") if max(abs(lo), abs(hi)) < 100 else (lambda v: f"{v:.0f}")
    text(img, fmt(lo), x0, y + 16, scale=2)
    mid = fmt((lo + hi) / 2)
    text(img, mid, (x0 + x1) // 2 - len(mid) * 6, y + 16, scale=2)
    s = f"{fmt(hi)} {unit}"
    text(img, s, x1 - len(s) * 12, y + 16, scale=2)
    if label:
        text(img, label, x0, y - 18, scale=2)


def png(img):
    """An RGB image (h x w x 3, 0..1) as PNG bytes."""
    a = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w = a.shape[:2]
    raw = b"".join(b"\x00" + a[r].tobytes() for r in range(h))

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")


AXIS_COLOURS = {"X": (0.93, 0.30, 0.30), "Y": (0.35, 0.80, 0.35), "Z": (0.40, 0.55, 0.98)}  # FreeCAD's own red, green, blue


def _line(img, x0, y0, x1, y1, colour, width=2):
    """A straight line of pixels from (x0, y0) to (x1, y1)."""
    h, w = img.shape[:2]
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n + 1):
        t = i / max(n, 1)
        x, y = int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t))
        if 0 <= y < h - width and 0 <= x < w - width:
            img[y:y + width, x:x + width] = colour


def axis_marker(img, view, x, y, size=26):
    """The world X, Y and Z axes as seen in view, drawn from (x, y) (s1129
    ranking item 43: the model reads the orientation from the picture). An axis
    that points at the viewer or away from it is drawn as a dot with + or -.
    Returns what each axis looks like on screen: { X: "right", … }."""
    right, upv, back = _basis(view)
    seen = {}
    for name, v in (("X", (1, 0, 0)), ("Y", (0, 1, 0)), ("Z", (0, 0, 1))):
        v = np.array(v, dtype=float)
        sx, sy = float(np.dot(v, right)), -float(np.dot(v, upv))
        col = AXIS_COLOURS[name]
        if math.hypot(sx, sy) < 0.2:
            toward = float(np.dot(v, back)) > 0
            img[y - 2:y + 3, x - 2:x + 3] = col
            text(img, name + ("+" if toward else "-"), x + 6, y - 14 if name == "Z" else y + 4, colour=col, scale=1)
            seen[name] = "toward the viewer" if toward else "away from the viewer"
            continue
        x1, y1 = x + sx * size, y + sy * size
        _line(img, x, y, x1, y1, col)
        text(img, name, int(x1 + (4 if sx >= 0 else -10)), int(y1 + (-10 if sy < 0 else 2)), colour=col, scale=1)
        horiz = "right" if sx > 0.2 else "left" if sx < -0.2 else ""
        vert = "up" if sy < -0.2 else "down" if sy > 0.2 else ""
        seen[name] = " and ".join(w for w in (vert, horiz) if w)
    return seen


def compose(layers, views, width, height, frame=None, section=None, mapinfo=None, stop_at=None, cut=None, cover=None, axes=None):
    """One picture: a view, or a grid of views each fitted; the map's legend
    under them. (image, per-view mm across, drawn). stop_at: a time past
    which no further view is drawn and a view in hand stops drawing its
    large triangles; cut (a list) gets the views left short; cover (a dict)
    each drawn view's share of pixels covered (draw); axes (a dict): the axis
    marker is drawn in each view, and gets what each axis looks like there.""" 
    import time as _t

    n = len(views)
    cols = 1 if n == 1 else 2 if n <= 4 else 3
    rows = math.ceil(n / cols)
    leg = 54 if mapinfo else 0
    cw, ch = width // cols, (height - leg) // rows
    img = np.tile(BG, (height, width, 1))
    across, any_drawn = {}, False
    for k, v in enumerate(views):
        r, c = divmod(k, cols)
        if stop_at is not None and _t.time() > stop_at:
            if cut is not None:
                cut.append(v)
            text(img, v.upper() + " (NOT DRAWN: TIME)", c * cw + 8, r * ch + 8, scale=2)
            continue
        sub, mm, drawn = draw(layers, v, cw, ch, frame=frame, section=section, stop_at=stop_at, cut=cut, cover=cover)
        any_drawn |= drawn
        img[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] = sub
        if n > 1:
            img[r * ch:(r + 1) * ch, c * cw] = BG * 0.6
            img[r * ch, c * cw:(c + 1) * cw] = BG * 0.6
        text(img, v.upper(), c * cw + 8, r * ch + 8, scale=2)
        if axes is not None:
            axes[v] = axis_marker(img, v, c * cw + 40, (r + 1) * ch - 40)
        across[v] = round(mm, 2)
    if mapinfo:
        legend(img, mapinfo["range"][0], mapinfo["range"][1], mapinfo.get("unit", ""), mapinfo.get("cmap", "jet"), mapinfo.get("label", ""), height - leg + 22)
    return img, across, any_drawn


# ---- the parts as a layer -------------------------------------------------------------------

_COLOURS = list(PALETTE)


def colour(i):
    """The i-th part's colour: the palette, then hues stepped by the golden
    angle at two lightnesses, each kept only when no earlier colour is close
    to it — never a repeat (a seventh part came out the first's orange, a
    screw the same as the stem)."""
    import colorsys

    k = len(_COLOURS) - len(PALETTE)
    while len(_COLOURS) <= i:
        h = (0.95 + k * 0.381966) % 1.0
        s, v = (0.45, 0.80) if k % 2 == 0 else (0.62, 0.60)
        c = tuple(round(x, 3) for x in colorsys.hsv_to_rgb(h, s, v))
        k += 1
        if k > 400 or not any(_close(c, u, 0.1) for u in _COLOURS):
            _COLOURS.append(c)
    return _COLOURS[i]


def _close(a, b, tol=0.08):
    return all(abs(float(x) - float(y)) <= tol for x, y in zip(a, b))


def distinct_colours(layers):
    """Each layer drawn in one colour (no per-vertex map colours) gets a
    colour no earlier layer has: an add-on layer that came with a part's
    colour, or a body past the palette, is given the next free one. In
    place; the layers."""
    used = []
    k = 0
    for l in layers:
        if l.get("colors") is not None:
            continue
        c = l.get("color")
        if c is None or any(_close(c, u) for u in used):
            while any(_close(colour(k), u) for u in used):
                k += 1
            c = colour(k)
            l["color"] = c
        used.append(tuple(c))
    return layers


def body_layer(o, i, tol=0.05):
    pts, tris = o.Shape.tessellate(tol)
    V = np.array([[p.x, p.y, p.z] for p in pts], dtype=float)
    F = np.array(tris, dtype=np.int64).reshape(-1, 3)
    return {"name": o.Label, "V": V, "F": F, "color": colour(i), "creases": True}


def vertex_normals(V, F):
    T = V[F]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    vn = np.zeros_like(V)
    for k in range(3):
        np.add.at(vn, F[:, k], n)
    ln = np.linalg.norm(vn, axis=1)
    ok = ln > 0
    vn[ok] /= ln[ok, None]
    return vn


# Cells (query x source points) one brute-force pass of nearest_values
# holds: 2048 queries against 230,896 points was 11 GB a pass, and a map
# of an inspection on a fine body's mesh froze the window for minutes.
NEAREST_CELLS = 4_000_000
# Past this many sources a brute-force pass samples them evenly (a grid
# keeps one per cell is not needed for colours: the nearest of an even
# sample is a neighbour of the nearest).
NEAREST_SOURCES = 60_000


def nearest_values(points, src_points, src_values, chunk=None):
    """Each point takes the value of the nearest source point: a k-d tree
    when scipy is here, else brute force in passes of NEAREST_CELLS cells,
    the sources sampled evenly to NEAREST_SOURCES when there are more."""
    P = np.asarray(points, dtype=float).reshape(-1, 3)
    S = np.asarray(src_points, dtype=float).reshape(-1, 3)
    vals = np.asarray(src_values, dtype=float)
    out = np.full(len(P), np.nan)
    if not len(P) or not len(S):
        return out
    try:
        from scipy.spatial import cKDTree

        _, idx = cKDTree(S).query(P)
        return vals[idx]
    except Exception:
        pass
    if len(S) > NEAREST_SOURCES:
        pick = np.linspace(0, len(S) - 1, NEAREST_SOURCES).astype(np.int64)
        S, vals = S[pick], vals[pick]
    step = int(chunk) if chunk else max(1, NEAREST_CELLS // len(S))
    for i in range(0, len(P), step):
        d = ((P[i:i + step, None, :] - S[None, :, :]) ** 2).sum(-1)
        out[i:i + step] = vals[d.argmin(1)]
    return out


# Nodes blended for each point of a smooth map (smooth_values). Fault 17
# Nov: a map that took its nearest node's value read in patches, one flat
# colour round each node of a coarse mesh.
SMOOTH_K = 8


def _k_nearest(P, S, k, chunk=None):
    """(distances, indexes), each (len(P), k), of the k nearest sources: a
    k-d tree when scipy is here, else brute force in passes of
    NEAREST_CELLS cells (the sources sampled evenly to NEAREST_SOURCES)."""
    try:
        from scipy.spatial import cKDTree

        d, idx = cKDTree(S).query(P, k=k)
        return np.asarray(d, dtype=float).reshape(len(P), k), np.asarray(idx, dtype=np.int64).reshape(len(P), k), None
    except Exception:
        pass
    pick = None
    if len(S) > NEAREST_SOURCES:
        pick = np.linspace(0, len(S) - 1, NEAREST_SOURCES).astype(np.int64)
        S = S[pick]
    k = min(k, len(S))
    D = np.empty((len(P), k))
    I = np.empty((len(P), k), dtype=np.int64)
    step = int(chunk) if chunk else max(1, NEAREST_CELLS // len(S))
    for i in range(0, len(P), step):
        d2 = ((P[i:i + step, None, :] - S[None, :, :]) ** 2).sum(-1)
        part = np.argpartition(d2, k - 1, axis=1)[:, :k] if k < len(S) else np.tile(np.arange(len(S)), (len(d2), 1))
        dd = np.take_along_axis(d2, part, 1)
        order = np.argsort(dd, axis=1)
        I[i:i + step] = np.take_along_axis(part, order, 1)
        D[i:i + step] = np.sqrt(np.take_along_axis(dd, order, 1))
    return D, I, pick


def smooth_values(points, src_points, src_values, k=SMOOTH_K, chunk=None):
    """Each point's value blended from its k nearest source points (a
    modified Shepard weight, ((R - d) / (R d))², R just past the k-th
    distance): a colour map that runs smoothly between the nodes of a
    coarse mesh, never past the least or largest node value, and a point
    on a node takes that node's value. nan where there is no source."""
    P = np.asarray(points, dtype=float).reshape(-1, 3)
    S = np.asarray(src_points, dtype=float).reshape(-1, 3)
    vals = np.asarray(src_values, dtype=float)
    out = np.full(len(P), np.nan)
    if not len(P) or not len(S):
        return out
    k = max(1, min(int(k), len(S)))
    if k == 1:
        return nearest_values(P, S, vals, chunk)
    D, I, pick = _k_nearest(P, S, k, chunk)
    if pick is not None:
        vals = vals[pick]
    V = vals[I]
    size = float(np.linalg.norm(np.ptp(S, axis=0))) or 1.0
    on = D[:, 0] <= 1e-9 * size
    R = D[:, -1:] * 1.0001 + 1e-12 * size
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        W = ((R - D) / (R * np.maximum(D, 1e-12 * size))) ** 2
    W[~np.isfinite(W)] = 0.0
    W = np.where(np.isfinite(V), W, 0.0)
    total = W.sum(1)
    with np.errstate(invalid="ignore"):
        out = np.where(total > 0, (W * np.nan_to_num(V)).sum(1) / np.where(total > 0, total, 1.0), V[:, 0])
    out[on] = V[on, 0]
    return out


# The faces of a tetrahedron (4 or 10 nodes, CalculiX's and FreeCAD's SMESH
# order: 4 corners, then the mid-side nodes 01 12 20 03 13 23): its three
# corners and their mid-side nodes.
_TET_FACES = (((0, 1, 2), (4, 5, 6)), ((0, 3, 1), (7, 8, 4)), ((1, 3, 2), (8, 9, 5)), ((2, 3, 0), (9, 7, 6)))


def surface_nodes(elements):
    """The indexes of the nodes on a tetrahedral mesh's outside: those of
    each face that only one element has. elements: [node indexes] of 4 or
    10 (others are left out). A sorted list, empty when none is found.
    Plain Python and numpy."""
    seen = {}
    for e in elements or ():
        try:
            e = [int(n) for n in e]
        except Exception:
            continue
        if len(e) not in (4, 10):
            continue
        for corners, mids in _TET_FACES:
            key = tuple(sorted(e[c] for c in corners))
            nodes = [e[c] for c in corners] + ([e[m] for m in mids] if len(e) == 10 else [])
            if key in seen:
                seen[key] = None
            else:
                seen[key] = nodes
    out = set()
    for nodes in seen.values():
        if nodes:
            out.update(nodes)
    return sorted(out)


def thin(layer, cap):
    """A layer drawn on at most about cap triangles: its vertices merged in
    an even grid (each cell one vertex, at their mean; a map's value their
    mean over the measured ones, nan when none was), the triangles that
    collapse dropped. The layer as it is when already under cap. A new
    layer with "thinnedFrom" (the triangles it had)."""
    F = np.asarray(layer.get("F"), dtype=np.int64).reshape(-1, 3)
    cap = max(500, int(cap))
    if len(F) <= cap:
        return layer
    V = np.asarray(layer["V"], dtype=float).reshape(-1, 3)
    vals = layer.get("values")
    vals = None if vals is None else np.asarray(vals, dtype=float)
    T = V[F]
    area = float(np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1).sum() / 2)
    lo = V.min(0)
    # A surface of n vertices has about 2n triangles: cells sized so about
    # cap / 2 of them hold a vertex, grown until the triangles fit.
    h = math.sqrt(max(area, 1e-12) / (0.5 * cap)) if area > 0 else float(np.ptp(V, axis=0).max() or 1.0) / math.sqrt(cap)
    best = None
    for _ in range(12):
        key = np.floor((V - lo) / h).astype(np.int64)
        _, inv = np.unique(key, axis=0, return_inverse=True)
        inv = inv.reshape(-1)
        G = inv[F]
        ok = (G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 0] != G[:, 2])
        G = G[ok]
        best = (inv, G)
        if len(G) <= cap:
            break
        h *= 1.25
    inv, G = best
    n = int(inv.max()) + 1
    cnt = np.bincount(inv, minlength=n).astype(float)
    NV = np.stack([np.bincount(inv, weights=V[:, k], minlength=n) for k in range(3)], 1) / np.maximum(cnt, 1)[:, None]
    out = {k: v for k, v in layer.items() if k not in ("V", "F", "values", "colors")}
    out.update(V=NV, F=G, thinnedFrom=int(len(F)))
    if vals is not None and len(vals) == len(V):
        fin = np.isfinite(vals)
        num = np.bincount(inv[fin], weights=vals[fin], minlength=n)
        den = np.bincount(inv[fin], minlength=n).astype(float)
        with np.errstate(invalid="ignore", divide="ignore"):
            out["values"] = np.where(den > 0, num / np.maximum(den, 1), np.nan)
    elif vals is not None:
        out["values"] = vals
    if layer.get("colors") is not None and vals is None:
        C = np.asarray(layer["colors"], dtype=float)
        if len(C) == len(V):
            out["colors"] = np.stack([np.bincount(inv, weights=C[:, k], minlength=n) for k in range(3)], 1) / np.maximum(cnt, 1)[:, None]
    return out


# Layers under this many triangles are never thinned (a CAD part's
# creases read on its own tessellation).
THIN_FLOOR = 5000


def triangle_cap(views, w, h, rate, target=40.0):
    """The triangles a render of these views and pixels can draw within
    target seconds at rate."""
    pix = (int(w) * int(h) * max(1, len(views))) // 50
    room = target / max(rate, 1e-12) - pix
    return max(2000, int(room / max(1, len(views))))


def fit_layers(layers, cap, floor=THIN_FLOOR):
    """Layers thinned so their triangles total about cap: the big ones (over
    floor) share what the small ones leave, in proportion. (layers,
    [{ layer, from, to }])."""
    tot = sum(int(len(l["F"])) for l in layers)
    if tot <= cap:
        return layers, []
    small = sum(int(len(l["F"])) for l in layers if len(l["F"]) <= floor)
    big = tot - small
    if big <= 0:
        return layers, []
    k = max(0.0, (cap - small)) / big
    out, said = [], []
    for l in layers:
        n = int(len(l["F"]))
        if n <= floor:
            out.append(l)
            continue
        t = thin(l, max(floor, int(n * k)))
        out.append(t)
        if t is not l:
            said.append({"layer": l.get("name"), "from": n, "to": int(len(t["F"]))})
    return out, said


# The area of a triangle subdivide leaves, as a share of its longest edge
# squared: halving the longest edge gives right-angled ones from L²/4 down to
# about L²/10 by where the halving stops (a box's faces measured 0.10 to 0.20).
SPLIT_AREA = 0.1


def even_length(V, F, cap, floor=None):
    """The longest edge that lets the whole surface be split evenly within
    cap triangles: so no face is left whole when the budget runs out on
    the others."""
    T = np.asarray(V, dtype=float)[np.asarray(F, dtype=np.int64)]
    area = float(np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1).sum() / 2)
    L = math.sqrt(area / (SPLIT_AREA * cap)) if area > 0 else 1.0
    return max(L, floor or 0.0, 0.2)


def subdivide(V, F, maxlen, cap=60000, parents=False):
    """Split triangles until no edge is over maxlen (or the count reaches
    cap): so a map has points to show on a big flat face. Each split halves
    a triangle's longest edge (by edge length, not by count: a long thin
    triangle becomes a row of small ones, not ever thinner slivers that
    spend the count and left the face's edge saw-toothed — README
    screenshot pass, finding 1). When cap would be passed, the longest go
    first. Unshared vertices out — each triangle its own three."""
    T = np.asarray(V, dtype=float)[np.asarray(F, dtype=np.int64)].reshape(-1, 3, 3)
    P = np.arange(len(T), dtype=np.int64)  # each small triangle's triangle of F
    while len(T) < cap:
        e = np.stack([np.linalg.norm(T[:, 1] - T[:, 0], axis=1), np.linalg.norm(T[:, 2] - T[:, 1], axis=1), np.linalg.norm(T[:, 0] - T[:, 2], axis=1)], axis=1)
        top = e.max(1)
        long_ = top > maxlen
        if not long_.any():
            break
        room = cap - len(T)  # each split adds one triangle
        if long_.sum() > room:
            order = np.argsort(-top)[:room]
            long_ = np.zeros(len(T), bool)
            long_[order] = True
        A = T[long_]
        k = e[long_].argmax(1)
        # Turned (keeping the winding) so the longest edge runs from 0 to 1.
        turn = np.stack([k, (k + 1) % 3, (k + 2) % 3], axis=1)
        R = np.take_along_axis(A, turn[:, :, None], axis=1)
        m = (R[:, 0] + R[:, 1]) / 2
        new = np.concatenate([np.stack([R[:, 0], m, R[:, 2]], 1), np.stack([m, R[:, 1], R[:, 2]], 1)])
        T = np.concatenate([T[~long_], new])
        P = np.concatenate([P[~long_], P[long_], P[long_]])
    n = len(T)
    if parents:
        return T.reshape(-1, 3), np.arange(3 * n, dtype=np.int64).reshape(n, 3), P
    return T.reshape(-1, 3), np.arange(3 * n, dtype=np.int64).reshape(n, 3)


# Points a map's blend (blend_fit) is first timed on, to see whether the
# whole would fit in its time.
BLEND_PROBE = 1024


def map_budget(session, floor=2.0):
    """Seconds a map's own reading may still take in this render (the time
    view_render leaves it before drawing: render_deadline on the session),
    or None outside view_render. Test drive of 20 Nov, finding 4: a stress map
    blended for 330 s before a cut that only watched the drawing."""
    import time

    t = getattr(session, "render_deadline", None)
    if not isinstance(t, (int, float)):
        return None
    return max(float(floor), float(t) - time.time())


def blend_fit(V, F, src_points, src_values, budget=None, k=SMOOTH_K):
    """Values per vertex of the layer (V, F), blended from the sources
    (smooth_values) on its distinct points only. With budget (s), the blend
    is first timed on BLEND_PROBE points; when the whole would pass the
    budget, the layer is thinned (thin) to the points that fit. (V, F,
    values, info): info None, or { from, to, estimate, budget } triangles
    and seconds when it was thinned."""
    import time

    V = np.asarray(V, dtype=float).reshape(-1, 3)
    F = np.asarray(F, dtype=np.int64).reshape(-1, 3)
    S = np.asarray(src_points, dtype=float).reshape(-1, 3)
    vals = np.asarray(src_values, dtype=float)
    U, inv = np.unique(V, axis=0, return_inverse=True)
    info = None
    if budget is not None and len(U) > BLEND_PROBE and len(S):
        pick = np.linspace(0, len(U) - 1, BLEND_PROBE).astype(np.int64)
        t0 = time.time()
        smooth_values(U[pick], S, vals, k)
        rate = (time.time() - t0) / BLEND_PROBE
        est = rate * len(U)
        if est > budget:
            room = max(250, int(0.8 * float(budget) / max(rate, 1e-12)))
            L = thin({"V": V, "F": F}, 2 * room)
            if L.get("thinnedFrom"):
                info = {"from": int(len(F)), "to": int(len(L["F"])), "estimate": round(est, 1), "budget": round(float(budget), 1)}
                V, F = np.asarray(L["V"], dtype=float), np.asarray(L["F"], dtype=np.int64)
                U, inv = np.unique(V, axis=0, return_inverse=True)
    out = smooth_values(U, S, vals, k)[np.asarray(inv).reshape(-1)]
    return V, F, out, info


def is_mesh(o):
    """Whether a document object is a mesh (Mesh::Feature and its kinds)."""
    try:
        if o.isDerivedFrom("Mesh::Feature"):
            return True
    except Exception:  # noqa: BLE001
        pass
    return str(getattr(o, "TypeId", "")).startswith("Mesh::") and hasattr(o, "Mesh")


def mesh_layer(o, i):
    """A mesh object as a layer, as body_layer makes one of a solid: its
    triangles where they are in the document (Topology gives them placed)."""
    pts, tris = o.Mesh.Topology
    V = np.array([[p.x, p.y, p.z] for p in pts], dtype=float).reshape(-1, 3)
    F = np.array(tris, dtype=np.int64).reshape(-1, 3)
    return {"name": o.Label, "V": V, "F": F, "color": colour(i), "creases": True}


def cast(origins, dirs, V, F, reach, group=48, chunk_cells=4_000_000, which=False):
    """For each ray, the distance to the nearest triangle it meets past
    2 µm and within reach, else nan (Möller–Trumbore). Rays go in groups of
    neighbours, each against only the triangles within reach of the group:
    a wall map's rays look a few millimetres in, not across the part.
    which: also the index in F of the triangle met (-1 for none)."""
    V = np.asarray(V, dtype=float)
    F = np.asarray(F, dtype=np.int64)
    T = V[F]
    tlo, thi = T.min(1), T.max(1)
    O = np.asarray(origins, dtype=float)
    D = np.asarray(dirs, dtype=float)
    out = np.full(len(O), np.nan)
    hit = np.full(len(O), -1, dtype=np.int64)
    if not len(O) or not len(F):
        return (out, hit) if which else out
    finite = np.isfinite(reach) and reach < 1e8
    # Neighbours together: sorted along a coarse grid.
    cell = max((float(reach) / 3) if finite else np.ptp(O, axis=0).max(), 1e-6)
    key = np.floor((O - O.min(0)) / cell).astype(np.int64)
    order = np.lexsort((key[:, 2], key[:, 1], key[:, 0]))
    for i in range(0, len(O), group):
        idx = order[i:i + group]
        if finite:
            # The box the group's ray segments sweep, not a ball round them.
            ends = O[idx] + D[idx] * reach
            lo = np.minimum(O[idx].min(0), ends.min(0)) - 1e-6
            hi = np.maximum(O[idx].max(0), ends.max(0)) + 1e-6
            near = np.nonzero(np.all((thi >= lo) & (tlo <= hi), axis=1))[0]
        else:
            near = np.arange(len(F))
        if not len(near):
            continue
        v0, e1, e2 = T[near, 0], T[near, 1] - T[near, 0], T[near, 2] - T[near, 0]
        step = max(1, chunk_cells // len(near))
        for j in range(0, len(idx), step):
            r = idx[j:j + step]
            o, d = O[r, None, :], D[r, None, :]
            h = np.cross(d, e2[None])
            a = (e1[None] * h).sum(-1)
            ok = np.abs(a) > 1e-12
            f = np.where(ok, 1.0 / np.where(ok, a, 1.0), 0.0)
            s_ = o - v0[None]
            u = f * (s_ * h).sum(-1)
            q = np.cross(s_, e1[None])
            v = f * (q * d).sum(-1)
            t = f * (e2[None] * q).sum(-1)
            m = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 2e-3) & (t <= reach)
            tt = np.where(m, t, np.inf)
            k = tt.argmin(1)
            best = tt[np.arange(len(r)), k]
            out[r] = np.where(np.isfinite(best), best, np.nan)
            hit[r] = np.where(np.isfinite(best), near[k], -1)
    return (out, hit) if which else out


# Triangles past which wall_map does not check which way they face
# (outward): a CAD part's tessellation is far under it.
ORIENT_MAX = 400000
# The rays a spot of the wall map is read on: straight in, and WALL_TILTS
# more tilted WALL_TILT degrees round it, each length taken along the
# straight-in direction (times the cosine). A ray that leaves through a side
# face (one whose normal is more than 60 degrees off the way in: out at a
# near edge) says nothing; the spot reads the shortest of the rest. Test
# drive of 20 Nov, screenshot finding 1 again: one straight ray read along
# the next wall where a floor meets a wall (dark wedges by the edges). On a
# 2 mm shell every spot past 1 mm from an edge reads 2 mm, and within it all
# but the outer corners (three slabs) do; a tight curved wall (8 mm inside
# a 10 mm tube) reads at most 10 % under from inside.
WALL_TILT = 45.0
WALL_TILTS = 6


def crossings(points, dirs, V, F, chunk_cells=4_000_000):
    """How many triangles each ray from a point crosses (t > 0, any
    distance): odd inside a closed surface, even outside."""
    V = np.asarray(V, dtype=float)
    T = V[np.asarray(F, dtype=np.int64)]
    v0, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    O = np.asarray(points, dtype=float).reshape(-1, 3)
    D = np.asarray(dirs, dtype=float).reshape(-1, 3)
    out = np.zeros(len(O), dtype=np.int64)
    if not len(O) or not len(T):
        return out
    step = max(1, chunk_cells // len(T))
    for j in range(0, len(O), step):
        o, d = O[j:j + step, None, :], D[j:j + step, None, :]
        h = np.cross(d, e2[None])
        a = (e1[None] * h).sum(-1)
        ok = np.abs(a) > 1e-12
        f = np.where(ok, 1.0 / np.where(ok, a, 1.0), 0.0)
        s_ = o - v0[None]
        u = f * (s_ * h).sum(-1)
        q = np.cross(s_, e1[None])
        v = f * (q * d).sum(-1)
        t = f * (e2[None] * q).sum(-1)
        out[j:j + step] = (ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-9)).sum(1)
    return out


def outward(V, F):
    """F with each triangle wound so its normal points out of the solid. A
    tessellation whose faces came wound both ways read through the air (a
    whole triangle read reach). The triangles are made to agree with their
    neighbours across each edge two of them share (points merged by
    place), then each connected piece is turned over when the crossings
    of three skew rays from just behind its largest triangles say outside.
    F as it is past ORIENT_MAX triangles."""
    from collections import deque

    V = np.asarray(V, dtype=float)
    F = np.asarray(F, dtype=np.int64).reshape(-1, 3)
    if not len(F) or len(F) > ORIENT_MAX:
        return F
    size = float(np.linalg.norm(np.ptp(V, axis=0))) or 1.0
    _, vid = np.unique(np.round(V / (1e-7 * size)).astype(np.int64), axis=0, return_inverse=True)
    G = np.asarray(vid).reshape(-1)[F]
    by = {}
    for t, (x, y, z) in enumerate(G.tolist()):
        for u, v in ((x, y), (y, z), (z, x)):
            by.setdefault((min(u, v), max(u, v)), []).append((t, u < v))
    flip = np.zeros(len(F), bool)
    piece = np.full(len(F), -1, dtype=np.int64)
    edges_of = [[] for _ in range(len(F))]
    for key, uses in by.items():
        if len(uses) == 2:
            (t1, d1), (t2, d2) = uses
            edges_of[t1].append((t2, d1 == d2))
            edges_of[t2].append((t1, d1 == d2))
    n_pieces = 0
    for start in range(len(F)):
        if piece[start] >= 0:
            continue
        piece[start] = n_pieces
        todo = deque([start])
        while todo:
            t = todo.popleft()
            for u, same in edges_of[t]:
                if piece[u] < 0:
                    piece[u] = n_pieces
                    flip[u] = flip[t] != same  # an edge run the same way twice: one of the two is turned
                    todo.append(u)
        n_pieces += 1
    H = F.copy()
    H[flip] = H[flip][:, [0, 2, 1]]
    T = V[H]
    nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    area = np.linalg.norm(nrm, axis=1)
    ok = area > 1e-12
    nrm[ok] /= area[ok, None]
    c = T.mean(1)
    eps = 1e-4 * size
    dirs = np.array([[0.5773, 0.5774, 0.5776], [-0.6402, 0.2871, 0.7124], [0.3127, -0.8813, 0.3542]])
    dirs /= np.linalg.norm(dirs, axis=1)[:, None]
    for p in range(n_pieces):
        mine = np.nonzero((piece == p) & ok)[0]
        if not len(mine):
            continue
        pick = mine[np.argsort(-area[mine])[:5]]
        vote = 0
        for d in dirs:
            D = np.repeat(d[None], len(pick), 0)
            behind = crossings(c[pick] - nrm[pick] * eps, D, V, H) % 2
            front = crossings(c[pick] + nrm[pick] * eps, D, V, H) % 2
            vote += int(((behind == 0) & (front == 1)).sum()) - int(((behind == 1) & (front == 0)).sum())
        if vote > 0:
            H[piece == p] = H[piece == p][:, [0, 2, 1]]
    return H


def _cone(n, tilt, k):
    """k unit directions tilt degrees round each unit vector of n. (k, len(n), 3)"""
    a = np.where(np.abs(n[:, :1]) < 0.9, np.array([[1.0, 0.0, 0.0]]), np.array([[0.0, 1.0, 0.0]]))
    u = np.cross(n, a)
    u /= np.maximum(np.linalg.norm(u, axis=1), 1e-12)[:, None]
    w = np.cross(n, u)
    t = math.radians(tilt)
    out = []
    for i in range(k):
        phi = 2 * math.pi * i / k
        out.append(math.cos(t) * n + math.sin(t) * (math.cos(phi) * u + math.sin(phi) * w))
    return np.stack(out)


def wall_map(V, F, reach=12.0, maxlen=None, cap=16000, closed=True):
    """The wall at each spot of a solid's surface: from each small
    triangle's middle in through the material to where it ends, the
    shortest of a straight ray and WALL_TILTS tilted ones that leave
    through a face across from the spot (each taken along the straight
    one). The triangles are first wound out of the solid (outward), and
    each spot looks along its own triangle of F's normal (a small
    triangle's own is less sure). Nothing past reach: reach (thick). A
    solid's tessellation is closed; for a mesh that may not be
    (closed=False) a spot whose straight ray finds no way out at all reads
    nan. (V, F, values per vertex)."""
    V = np.asarray(V, dtype=float)
    F = outward(V, np.asarray(F, dtype=np.int64)) if closed else np.asarray(F, dtype=np.int64)
    SV, SF, par = subdivide(V, F, even_length(V, F, cap, maxlen), cap=cap, parents=True)
    T0 = V[F]
    n0 = np.cross(T0[:, 1] - T0[:, 0], T0[:, 2] - T0[:, 0])
    ln = np.linalg.norm(n0, axis=1)
    ok = ln > 1e-12
    n0[ok] /= ln[ok, None]
    T = SV[SF]
    c = T.mean(1)
    n = n0[par]
    size = float(np.linalg.norm(np.ptp(V, axis=0))) or 1.0
    eps = max(1e-3, 1e-5 * size)
    o = c - n * eps
    dirs = np.concatenate([(-n)[None], _cone(-n, WALL_TILT, WALL_TILTS)])
    cosines = np.array([1.0] + [math.cos(math.radians(WALL_TILT))] * WALL_TILTS)
    reads = np.full((len(dirs), len(c)), np.nan)
    for i, d in enumerate(dirs):
        reads[i], met = cast(o, d, V, F, reach / cosines[i] * 1.0001, which=True)
        # A ray that leaves through a side face (its normal across the way
        # in, not along it: out at a near edge) says nothing of this wall.
        side = (met >= 0) & ((n0[np.maximum(met, 0)] * (-n)).sum(1) < 0.5)
        reads[i][side] = -1.0
    open_ = np.zeros(len(c), bool)
    if not closed:
        # A spot whose straight ray finds no way out at all: the mesh is open there.
        far = np.isnan(reads[0])
        if far.any():
            d2 = cast(o[far], -n[far], V, F, 1e9)
            open_[np.nonzero(far)[0][~np.isfinite(d2)]] = True
    reads = np.where(np.isnan(reads), reach / cosines[:, None], reads) * cosines[:, None]
    reads[reads < 0] = np.inf
    d = np.minimum(reads.min(axis=0), reach)
    d[open_] = np.nan
    vals = np.repeat(d, 3)
    return SV, SF, vals
