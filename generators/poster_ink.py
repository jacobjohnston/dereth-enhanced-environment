# poster_ink.py: flat-ink poster printing for hub_posters.py. Shapes are polygons filled by winding at a few samples a
# texel; letters come from a heavy block alphabet drawn here from rectangles, rounded rectangles and slanted strokes;
# inks lie one over another, shifted a little out of register, with halftone dots for tints, over grained paper.
import numpy as np

SS = 3  # samples a texel each way


# --- Filling ------------------------------------------------------------------------------------

def fill(polys, h, w):
    """Coverage (h, w) of polygons [(n, 2) arrays in texels, x right, y down], filled by nonzero winding, sampled at
    SS x SS points a texel."""
    H, W = h * SS, w * SS
    acc = np.zeros((H, W + 1), np.int32)
    for p in polys:
        p = np.asarray(p, float) * SS
        a, b = p, np.roll(p, -1, 0)
        for (x0, y0), (x1, y1) in zip(a, b):
            if y0 == y1:
                continue
            d = 1 if y1 > y0 else -1
            lo, hi = (y0, y1) if y0 < y1 else (y1, y0)
            r0, r1 = max(int(np.ceil(lo - 0.5)), 0), min(int(np.ceil(hi - 0.5)), H)
            if r1 <= r0:
                continue
            yc = np.arange(r0, r1) + 0.5
            xc = x0 + (yc - y0) * (x1 - x0) / (y1 - y0)
            col = np.clip(np.ceil(xc - 0.5).astype(int), 0, W)
            np.add.at(acc, (np.arange(r0, r1), col), d)
    inside = np.cumsum(acc[:, :W], 1) != 0
    return inside.reshape(h, SS, w, SS).mean((1, 3)).astype(np.float32)


def fine(polys, h, w):
    """The same polygons at sample resolution, as booleans, for letters built by adding and cutting shapes."""
    H, W = h * SS, w * SS
    acc = np.zeros((H, W + 1), np.int32)
    for p in polys:
        p = np.asarray(p, float) * SS
        for (x0, y0), (x1, y1) in zip(p, np.roll(p, -1, 0)):
            if y0 == y1:
                continue
            d = 1 if y1 > y0 else -1
            lo, hi = sorted((y0, y1))
            r0, r1 = max(int(np.ceil(lo - 0.5)), 0), min(int(np.ceil(hi - 0.5)), H)
            if r1 <= r0:
                continue
            yc = np.arange(r0, r1) + 0.5
            xc = x0 + (yc - y0) * (x1 - x0) / (y1 - y0)
            np.add.at(acc, (np.arange(r0, r1), np.clip(np.ceil(xc - 0.5).astype(int), 0, W)), d)
    return np.cumsum(acc[:, :W], 1) != 0


def down(m):
    """Samples back to texels."""
    h, w = m.shape[0] // SS, m.shape[1] // SS
    return m.reshape(h, SS, w, SS).mean((1, 3)).astype(np.float32)


# --- Paths --------------------------------------------------------------------------------------

def path(d, steps=12):
    """Polygons from an SVG-like path string (M L H V C Q Z, absolute and relative, no arcs)."""
    import re
    tok = re.findall(r'[MLHVCQZmlhvcqz]|-?\d*\.?\d+(?:e-?\d+)?', d)
    polys, cur, pos, start, i, cmd = [], [], np.zeros(2), np.zeros(2), 0, None
    def num():
        nonlocal i
        v = float(tok[i]); i += 1
        return v
    while i < len(tok):
        if tok[i].isalpha():
            cmd = tok[i]; i += 1
        rel = cmd.islower()
        c = cmd.upper()
        base = pos.copy() if rel else np.zeros(2)
        if c == 'M':
            if len(cur) > 2:
                polys.append(np.array(cur))
            pos = base + [num(), num()]; start = pos.copy(); cur = [pos.copy()]
            cmd = 'l' if rel else 'L'
        elif c == 'L':
            pos = base + [num(), num()]; cur.append(pos.copy())
        elif c == 'H':
            pos = np.array([(pos[0] if rel else 0) + num(), pos[1]]); cur.append(pos.copy())
        elif c == 'V':
            pos = np.array([pos[0], (pos[1] if rel else 0) + num()]); cur.append(pos.copy())
        elif c in 'CQ':
            pts = [base + [num(), num()] for _ in range(3 if c == 'C' else 2)]
            ctrl = [pos] + pts
            for t in np.linspace(0, 1, steps + 1)[1:]:
                if c == 'C':
                    q = ((1 - t) ** 3 * ctrl[0] + 3 * (1 - t) ** 2 * t * ctrl[1] + 3 * (1 - t) * t * t * ctrl[2] + t ** 3 * ctrl[3])
                else:
                    q = (1 - t) ** 2 * ctrl[0] + 2 * (1 - t) * t * ctrl[1] + t * t * ctrl[2]
                cur.append(q)
            pos = pts[-1].copy()
        elif c == 'Z':
            if len(cur) > 2:
                polys.append(np.array(cur))
            cur, pos = [], start.copy()
    if len(cur) > 2:
        polys.append(np.array(cur))
    return polys


def rrect(x0, y0, x1, y1, r, corners=(1, 1, 1, 1), n=10):
    """A rounded rectangle; corners says which (top left, top right, bottom right, bottom left) are rounded."""
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    pts = []
    for (cx, cy, a0), on in zip(((x0 + r, y0 + r, np.pi), (x1 - r, y0 + r, 1.5 * np.pi), (x1 - r, y1 - r, 0.0), (x0 + r, y1 - r, 0.5 * np.pi)), corners):
        if on and r > 0:
            for a in np.linspace(a0, a0 + np.pi / 2, n):
                pts.append((cx + r * np.cos(a), cy + r * np.sin(a)))
        else:
            pts.append((cx + r * np.cos(a0 + np.pi / 4) * np.sqrt(2), cy + r * np.sin(a0 + np.pi / 4) * np.sqrt(2)))
    return np.array(pts)


def rect(x0, y0, x1, y1):
    return np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float)


def slant(x0, y0, x1, y1, hw):
    """A stroke from (x0, y0) to (x1, y1), `hw` wide across, its ends cut level."""
    return np.array([(x0 - hw / 2, y0), (x0 + hw / 2, y0), (x1 + hw / 2, y1), (x1 - hw / 2, y1)], float)


def ellipse(cx, cy, rx, ry, n=48, rot=0.0):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    x, y = rx * np.cos(a), ry * np.sin(a)
    c, s = np.cos(rot), np.sin(rot)
    return np.stack([cx + c * x - s * y, cy + s * x + c * y], 1)


# --- Block letters ------------------------------------------------------------------------------
# Cap height 100, y down. V: upright stroke, S: level stroke, R: outer corner radius.

V, S, R = 25, 20, 24
IN = 7


def _glyphs():
    g = {}
    def ring(x0, y0, x1, y1, r=R, corners=(1, 1, 1, 1), sv=V, sh=S):
        return [('+', rrect(x0, y0, x1, y1, r, corners)), ('-', rrect(x0 + sv, y0 + sh, x1 - sv, y1 - sh, IN, corners))]
    W = 64
    g['A'] = (W, [('+', slant(13, 100, W / 2, 0, 27)), ('+', slant(W - 13, 100, W / 2, 0, 27)), ('+', rect(8, 62, W - 8, 79)),
                  ('&', np.array([(0, 100), (W / 2 - 13.5, 0), (W / 2 + 13.5, 0), (W, 100)]))])
    g['B'] = (W, [('+', rrect(0, 0, W - 5, 59, R, (0, 1, 1, 0))), ('+', rrect(0, 41, W, 100, R, (0, 1, 1, 0))),
                  ('-', rrect(V, S, W - 5 - V, 41, IN, (0, 1, 1, 0))), ('-', rrect(V, 59, W - V, 100 - S, IN, (0, 1, 1, 0)))])
    g['C'] = (W, ring(0, 0, W, 100) + [('-', rect(W * 0.56, 36, W + 1, 64))])
    g['D'] = (W, ring(0, 0, W, 100, R * 1.3, (0, 1, 1, 0)))
    g['E'] = (W - 8, [('+', rect(0, 0, V, 100)), ('+', rect(0, 0, W - 8, S)), ('+', rect(0, 41, W - 16, 59)), ('+', rect(0, 100 - S, W - 8, 100))])
    g['F'] = (W - 10, [('+', rect(0, 0, V, 100)), ('+', rect(0, 0, W - 10, S)), ('+', rect(0, 42, W - 18, 60))])
    g['G'] = (W, ring(0, 0, W, 100) + [('-', rect(W * 0.56, 34, W + 1, 50)), ('+', rect(W * 0.46, 50, W, 66))])
    g['H'] = (W, [('+', rect(0, 0, V, 100)), ('+', rect(W - V, 0, W, 100)), ('+', rect(0, 41, W, 59))])
    g['I'] = (V, [('+', rect(0, 0, V, 100))])
    g['J'] = (W - 6, [('+', rrect(0, 58, W - 6, 100, R, (0, 0, 1, 1))), ('+', rect(W - 6 - V, 0, W - 6, 70)),
                      ('-', rrect(V, 40, W - 6 - V, 100 - S, IN, (0, 0, 1, 1)))])
    g['K'] = (W, [('+', rect(0, 0, V, 100)), ('+', slant(W - 14, 0, V + 2, 62, 29)), ('+', slant(V + 12, 40, W - 14, 100, 29)),
                  ('&', rect(0, 0, W, 100))])
    g['L'] = (W - 10, [('+', rect(0, 0, V, 100)), ('+', rect(0, 100 - S, W - 10, 100))])
    M = 86
    g['M'] = (M, [('+', rect(0, 0, V, 100)), ('+', rect(M - V, 0, M, 100)), ('+', slant(13, 0, M / 2, 78, 27)), ('+', slant(M - 13, 0, M / 2, 78, 27))])
    g['N'] = (W + 2, [('+', rect(0, 0, V, 100)), ('+', rect(W + 2 - V, 0, W + 2, 100)), ('+', slant(13, 0, W + 2 - 13, 100, 28))])
    g['O'] = (W, ring(0, 0, W, 100))
    g['P'] = (W, [('+', rect(0, 0, V, 100))] + ring(0, 0, W, 62, R, (0, 1, 1, 0), sh=19))
    g['Q'] = (W, ring(0, 0, W, 100) + [('+', slant(W * 0.62, 72, W - 2, 106, 24))])
    g['R'] = (W, [('+', rect(0, 0, V, 100))] + ring(0, 0, W, 60, R, (0, 1, 1, 0), sh=19) + [('+', slant(W * 0.55, 55, W - 13, 100, 27))])
    def s_shape(W):
        top = [('+', rrect(0, 0, W, 59, R)), ('-', rrect(V, S, W - V, 41, IN)), ('-', rect(W / 2, 27, W + 1, 41))]
        bot = [('+', rrect(0, 41, W, 100, R)), ('-', rrect(V, 59, W - V, 100 - S, IN)), ('-', rect(-1, 59, W / 2, 73))]
        return [('group', top), ('group', bot)]
    g['S'] = (W, s_shape(W))
    g['T'] = (W, [('+', rect(0, 0, W, S)), ('+', rect(W / 2 - V / 2, 0, W / 2 + V / 2, 100))])
    g['U'] = (W, [('+', rrect(0, 0, W, 100, R, (0, 0, 1, 1))), ('-', rrect(V, -5, W - V, 100 - S, IN, (0, 0, 1, 1)))])
    g['V'] = (W + 2, [('+', slant(13, 0, (W + 2) / 2, 100, 27)), ('+', slant(W + 2 - 13, 0, (W + 2) / 2, 100, 27))])
    Wd = 96
    g['W'] = (Wd, [('+', slant(12, 0, Wd * 0.29, 100, 25)), ('+', slant(Wd / 2, 14, Wd * 0.29, 100, 25)),
                   ('+', slant(Wd / 2, 14, Wd * 0.71, 100, 25)), ('+', slant(Wd - 12, 0, Wd * 0.71, 100, 25)), ('&', rect(0, 0, Wd, 100))])
    g['X'] = (W, [('+', slant(13, 0, W - 13, 100, 28)), ('+', slant(W - 13, 0, 13, 100, 28))])
    g['Y'] = (W + 2, [('+', slant(13, 0, (W + 2) / 2, 54, 27)), ('+', slant(W + 2 - 13, 0, (W + 2) / 2, 54, 27)),
                      ('+', rect((W + 2) / 2 - 12.5, 50, (W + 2) / 2 + 12.5, 100))])
    g['Z'] = (W - 4, [('+', rect(0, 0, W - 4, S)), ('+', rect(0, 100 - S, W - 4, 100)), ('+', slant(W - 4 - 14, S - 1, 14, 100 - S + 1, 29))])
    g["'"] = (14, [('+', slant(9, 0, 5, 34, 13))])
    g['!'] = (V, [('+', rect(0, 0, V, 70)), ('+', rect(0, 80, V, 100))])
    g['.'] = (V, [('+', rect(0, 80, V, 100))])
    g[','] = (V, [('+', rect(0, 80, V, 100)), ('+', slant(V - 6, 95, 6, 116, 14))])
    g[':'] = (V, [('+', rect(0, 28, V, 48)), ('+', rect(0, 80, V, 100))])
    g['-'] = (34, [('+', rect(0, 43, 34, 59))])
    g['?'] = (W - 4, [('group', [('+', rrect(0, 0, W - 4, 58, R)), ('-', rrect(V, S, W - 4 - V, 40, IN)), ('-', rect(-1, 22, V + 1, 60)),
                                 ('-', rect(-1, 40, W / 2 - 13, 60))]), ('+', rect(W / 2 - 14, 40, W / 2 + 11, 68)), ('+', rect(W / 2 - 14, 80, W / 2 + 11, 100))])
    g[' '] = (30, [])
    return g


GLYPHS = _glyphs()
TRACK = 8


def _ops(ops, xf, h, w):
    m = np.zeros((h * SS, w * SS), bool)
    for op, shape in ops:
        if op == 'group':
            m |= _ops(shape, xf, h, w)
            continue
        s = fine([xf(shape)], h, w)
        if op == '+':
            m |= s
        elif op == '-':
            m &= ~s
        else:
            m &= s
    return m


def measure(text, track=TRACK):
    return sum(GLYPHS[c][0] for c in text) + track * (len(text) - 1)


def text(h, w, s, x, y, cap, width=None, align='centre', italic=0.0, track=TRACK, squeeze=1.0):
    """Coverage (h, w) of a line of block capitals, `cap` texels tall with its top at y, centred on x (or starting at x
    with align 'left'); `width` stretches or squeezes it to that many texels across; `italic` slants it."""
    k = cap / 100.0
    sx = k * squeeze
    full = measure(s, track) * sx
    if width:
        sx *= width / full; full = width
    x0 = x - full / 2 if align == 'centre' else x
    m = np.zeros((h * SS, w * SS), bool)
    pen = 0.0
    for c in s:
        adv, ops = GLYPHS[c]
        def xf(p, pen=pen):
            p = np.asarray(p, float)
            return np.stack([x0 + (pen + p[:, 0]) * sx + italic * (100 - p[:, 1]) * k, y + p[:, 1] * k], 1)
        if ops:
            m |= _ops(ops, xf, h, w)
        pen += adv + track
    return down(m)


# --- Printing -----------------------------------------------------------------------------------

def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], np.float32)


def noise(rng, shape, beta, lo=1, hi=None):
    """Fractal noise of slope `beta`, frequencies lo..hi cycles a picture, about unit spread."""
    h, w = shape
    fy, fx = np.fft.fftfreq(h)[:, None] * h, np.fft.rfftfreq(w)[None] * w
    f = np.hypot(fy, fx)
    amp = np.where((f >= lo) & ((f <= hi) if hi else True), 1 / np.maximum(f, 1e-6) ** (beta / 2 * 2) , 0.0)
    spec = (rng.normal(size=f.shape) + 1j * rng.normal(size=f.shape)) * amp
    n = np.fft.irfft2(spec, s=shape)
    return (n / (n.std() + 1e-12)).astype(np.float32)


def halftone(tone, cell=7.0, angle=0.785, soft=0.7):
    """Coverage of round dots on a screen `cell` texels apart at `angle`, each dot's area the tone (0..1)."""
    h, w = tone.shape
    y, x = np.mgrid[0:h, 0:w] + 0.5
    c, s = np.cos(angle), np.sin(angle)
    u, v = (c * x + s * y) / cell, (-s * x + c * y) / cell
    du, dv = u - np.round(u), v - np.round(v)
    d = np.hypot(du, dv)
    r = np.sqrt(np.clip(tone, 0, 1) / np.pi)
    # Past half coverage the dots join; a cosine screen keeps the swap smooth.
    spot = 0.5 + 0.25 * (np.cos(2 * np.pi * du) + np.cos(2 * np.pi * dv))
    big = np.clip((spot - (1 - np.clip(tone, 0, 1))) / (soft / cell) + 0.5, 0, 1)
    small = np.clip((r - d) * cell / soft + 0.5, 0, 1)
    return np.where(tone < 0.5, small, big).astype(np.float32)


def shift(m, dx, dy):
    """A layer moved out of register by whole texels."""
    return np.roll(np.roll(m, int(round(dy)), 0), int(round(dx)), 1)


class Sheet:
    """A poster being printed: paper, then inks laid one over another."""
    def __init__(self, w, h, rng, paper='#e8dcbd'):
        self.w, self.h, self.rng = w, h, rng
        self.col = np.ones((h, w, 3), np.float32) * hexc(paper)
        self.ink = np.zeros((h, w), np.float32)

    def lay(self, cover, colour, register=1.2, wear=0.25):
        """An ink over the sheet where `cover` is (0..1), a little out of register, thin where the press ran dry."""
        rng = self.rng
        cover = shift(cover, rng.uniform(-register, register), rng.uniform(-register, register))
        if wear:
            spots = noise(rng, cover.shape, 2.2, 30, 400)
            cover = cover * np.clip(1.25 - wear * np.clip(spots - 0.9, 0, None), 0, 1)
        c = hexc(colour) if isinstance(colour, str) else np.asarray(colour, np.float32)
        self.col += (c - self.col) * cover[..., None] * 0.96
        self.ink = np.maximum(self.ink, cover)

    def shape(self, polys, scale=1.0):
        return fill([np.asarray(p, float) * scale for p in polys], self.h, self.w)


def png(path, a):
    """An RGB or RGBA (h, w, c) array, 0..1, as a PNG."""
    import subprocess
    a = np.asarray(a, np.float32)
    if a.ndim == 2:
        a = np.repeat(a[..., None], 3, 2)
    if a.shape[2] == 3:
        a = np.dstack([a, np.ones(a.shape[:2], np.float32)])
    h, w, _ = a.shape
    subprocess.run(['magick', '-define', 'png:exclude-chunks=date,time', '-size', f'{w}x{h}', '-depth', '8', 'rgba:-', path],
                   input=(np.clip(np.nan_to_num(a), 0, 1) * 255 + 0.5).astype(np.uint8).tobytes(), check=True)
