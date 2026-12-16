# The game's stone fire bowl and iron braziers built anew, drawn everywhere as [[model]] entries: the stone fire
# bowl on its three stone legs (every setup that places graphics object 0x01000687, but 0x02000285, whose ember bed
# is gen_pack.mjs's), the wall brazier and the hanging triple brazier. Each keeps retail's outline and footprint, so
# the game still stops you where it did, and the game's own flames and lights burn where they did; the coals glow.
# Every picture is painted from code in the game's colours (each channel's 2, 10, 50, 90 and 98% texels, measured once
# and kept in MATCH), so no pixel of the game's is kept. Within the developer's limits: the fire bowl 445 triangles,
# the wall brazier 250 and the triple brazier 600; the fire bowl up to 500, as the developer asked.
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
# braziers.py <pack folder>
import os, re, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import tn_furniture as T
import hub_furniture as Hb
import aged_furniture as A

TOOL = 'braziers.py'
OUT = 'braziers'
UP = np.array([0.0, 0.0, 1.0])
LIMITS = {'firebowl': 500, 'wallbrazier': 250, 'triplebrazier': 600}

# --- Pictures ---------------------------------------------------------------------------------

# The game's colours (sRGB): each channel's 2, 10, 50, 90 and 98% texels in the picture named.
MATCH = {
    # The fire bowl's stone, 0x05000E21.
    'stone': [[0.086, 0.094, 0.071], [0.149, 0.145, 0.094], [0.271, 0.224, 0.176], [0.412, 0.349, 0.278], [0.494, 0.427, 0.357]],
    # The braziers' iron, 0x050010C4.
    'iron': [[0.086, 0.098, 0.078], [0.173, 0.208, 0.165], [0.337, 0.349, 0.322], [0.467, 0.522, 0.471], [0.6, 0.655, 0.588]],
}

# The braziers' iron plates (sRGB), between 0x050010C4's 10% and middle texels.
IRON = (0.25, 0.28, 0.24)


def matched(m, key):
    a, t = m['albedo'], np.array(MATCH[key])
    out = np.empty_like(a)
    for c in range(3):
        out[..., c] = A.knots(np.percentile(a[..., c], A.Q), t[:, c])(a[..., c])
    m['albedo'] = np.clip(out, 0, 1)
    return m


def bright(m, key):
    a = m['albedo']
    lum = a.mean(-1)
    to = A.knots(np.percentile(lum, A.Q), np.array(MATCH[key]).mean(-1))(lum)
    m['albedo'] = np.clip(a * (np.maximum(to, 0) / np.maximum(lum, 1e-4))[..., None], 0, 1)
    return m


# The fire bowl's grains: 0x05000E21's colours gathered into six, darkest first, and the share each covers.
GRAINS = [((0.18, 0.148, 0.103), 0.141), ((0.237, 0.194, 0.142), 0.197), ((0.263, 0.22, 0.177), 0.181),
          ((0.271, 0.255, 0.177), 0.151), ((0.34, 0.269, 0.175), 0.221), ((0.368, 0.31, 0.27), 0.109)]


def stone(rng):
    """The fire bowl's stone, a metre a repeat at a millimetre a texel: a coarse granular stone of grains half a
    centimetre to a centimetre in the game's six stone colours, mottled softly, crossed here and there by thin dark cracks and pitted
    with small dark pores as the game's is, its pits and cracks sunk."""
    n = 1024
    # Each grain's colour drawn at random by the shares, on a grid of 8 mm and one of 4 mm, their edges wandered.
    share = np.array([w for _, w in GRAINS]) / sum(w for _, w in GRAINS)
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    wy, wx = (F.noise(rng, (n, n), 1.0, 40, 120) * 3.0 for _ in range(2))
    def grains(step):
        g = rng.choice(len(GRAINS), size=(n // step, n // step), p=share)
        return g[((yy + wy) // step).astype(int) % (n // step), ((xx + wx) // step).astype(int) % (n // step)]
    big, small = grains(8), grains(4)
    k = np.where(F.noise(rng, (n, n), 1.0, 30, 90) > 0.3, small, big)
    col = ndimage.gaussian_filter(np.array([c for c, _ in GRAINS])[k], (0.7, 0.7, 0), mode='wrap')
    cloud = F.noise(rng, (n, n), 2.4, 2, 14)
    fine = F.noise(rng, (n, n), 1.0, 200, 500)
    crack = np.minimum(np.abs(F.noise(rng, (n, n), 1.6, 3, 24)), np.abs(F.noise(rng, (n, n), 1.6, 4, 30)) * 1.3)
    crack = (1 - F.smooth(crack / 0.045)) * F.smooth((F.noise(rng, (n, n), 2.0, 2, 8) - 0.7) / 0.4)
    pores = F.smooth((F.noise(rng, (n, n), 1.0, 120, 300) - 1.7) / 0.5)
    col = col * (1 + 0.05 * cloud + 0.05 * fine)[..., None] * (1 - 0.55 * crack - 0.4 * pores)[..., None]
    H = 0.6 + 0.04 * cloud + 0.03 * fine + 0.02 * k / 5 - 0.35 * crack - 0.3 * pores
    m = dict(repeat=1.0, depth=0.003, albedo=np.clip(col, 0, 1), H=H, rough=np.clip(0.88 + 0.08 * pores, 0, 1),
             metal=np.zeros((n, n)), ao=1 - 0.4 * crack - 0.3 * pores)
    m = matched(m, 'stone')
    # The game's picture darkens to each block's edges, which the bowl's grains don't: a little darker and greyer to
    # keep its tone in the firelight.
    a = m['albedo']
    m['albedo'] = np.clip((a + (a.mean(-1, keepdims=True) - a) * 0.2) * 0.82, 0, 1)
    return m


def heap(rng, n, count):
    """Coal lumps heaped, seen from above: each an uneven rounded clod 3 to 7 cm across at its own height, the highest
    winning. Gives the height in texels (0 in the deepest gaps) and which lump lies at each texel (-1 for none)."""
    H = np.zeros((n, n)); which = np.full((n, n), -1)
    warp = F.noise(rng, (n, n), 1.0, 8, 40), F.noise(rng, (n, n), 1.0, 8, 40)
    for k in range(count):
        cy, cx = rng.uniform(0, n, 2)
        r = rng.uniform(12, 32)
        a, e = rng.uniform(0, np.pi), rng.uniform(0.65, 1.0)
        R = int(r * 1.6) + 2
        span = lambda c: np.arange(int(c) - R, int(c) + R)
        ys, xs = span(cy) % n, span(cx) % n
        yy, xx = np.meshgrid(span(cy) - cy, span(cx) - cx, indexing='ij')
        yy = yy + warp[0][np.ix_(ys, xs)] * r * 0.18
        xx = xx + warp[1][np.ix_(ys, xs)] * r * 0.18
        u = (xx * np.cos(a) + yy * np.sin(a)) / r
        v = (-xx * np.sin(a) + yy * np.cos(a)) / (r * e)
        d = np.sqrt(u * u + v * v)
        h = np.where(d < 1, np.sqrt(np.clip(1 - d ** 2.4, 0, 1)) * r * 0.55 + rng.uniform(0, 0.45) * r, -1)
        sub, sw = H[np.ix_(ys, xs)], which[np.ix_(ys, xs)]
        H[np.ix_(ys, xs)] = np.where(h > sub, h, sub)
        which[np.ix_(ys, xs)] = np.where(h > sub, k, sw)
    return H, which


def coals(rng):
    """Coals heaped in a basket: dark crusted lumps, each its own shade, greyed with ash on their tops and darker at
    their rims, the fire glowing deep in the gaps between them and in the cracks of the one lump in eight burnt thin
    (the material's glow takes the picture's colour)."""
    n, count = 512, 620
    H, which = heap(rng, n, count)
    fine = F.noise(rng, (n, n), 1.2, 40, 256)
    H = H + 0.6 * fine
    top = H / H.max()
    yy, xx = np.mgrid[-12:13, -12:13]
    around = ndimage.gaussian_filter(ndimage.grey_dilation(H, footprint=yy ** 2 + xx ** 2 <= 144, mode='wrap'), 3, mode='wrap')
    deep = np.clip((around - H) / 16, 0, 1)
    seam = np.zeros((n, n), bool)
    for ax in (0, 1):
        for sh in (1, -1):
            seam |= which != np.roll(which, sh, ax)
    dist = ndimage.distance_transform_edt(~seam)
    rim = F.smooth(dist / 7.0)
    heat = 0.55 + 0.45 * np.clip(ndimage.gaussian_filter(F.noise(rng, (n, n), 2.4, 1, 6), 4, mode='wrap') + 0.3, 0, 1)
    thin = (rng.random(count) < 0.25)[np.maximum(which, 0)] & (which >= 0)
    fissure = (np.abs(F.noise(rng, (n, n), 1.0, 14, 90)) < 0.07) & thin
    spots = np.clip(F.noise(rng, (n, n), 1.4, 6, 60) * 0.5 + 0.5, 0, 1)
    glow = np.clip(F.smooth((deep - 0.3) / 0.45) ** 1.2 * heat * (0.65 + 0.35 * spots) + (which < 0) * 0.6 * heat, 0, 1)
    glow = np.maximum(glow, fissure * 0.85)
    # Each lump's edge burning where it meets the next, as coals do.
    glow = np.maximum(glow, (1 - F.smooth(dist / 2.5)) * 0.42 * heat * (0.6 + 0.4 * spots))
    gy, gx = np.gradient(H)
    ash = F.smooth((top - 0.6) / 0.3) * F.smooth((0.9 - np.hypot(gx, gy)) / 0.6) * \
        np.clip(F.noise(rng, (n, n), 2.0, 6, 60) * 0.6 + 0.2, 0, 1)
    # A faint red over the crust itself where no ash lies, breathing with the heat.
    glow = np.maximum(glow, 0.14 * heat * (0.5 + 0.5 * spots) * (1 - ash))
    glow = np.clip(ndimage.gaussian_filter(glow, 0.8, mode='wrap'), 0, 1)[..., None]
    tone = rng.uniform(0.7, 1.3, count)[np.maximum(which, 0)]
    # The crust dark, with a little of the fire's red in it: the coals glow in the picture's own colour.
    crust = (F.hexc('#211c19') + np.array([0.07, 0.012, 0.0]) * heat[..., None]) * (tone * (0.45 + 0.55 * rim) * (0.8 + 0.4 * top))[..., None] * (0.9 + 0.2 * fine[..., None])
    crust = crust + (F.hexc('#5d5852') - crust) * (0.55 * ash)[..., None]
    # Dull red, through orange, to yellow at the hottest.
    stops = [(0.0, '#2a0402'), (0.3, '#a8180a'), (0.6, '#f0480e'), (0.85, '#ff9a2c'), (1.0, '#ffd27a')]
    ramp = np.broadcast_to(F.hexc(stops[-1][1]), crust.shape).copy()
    g = glow[..., 0]
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        t = np.clip((g - a) / (b - a), 0, 1)[..., None]
        on = ((g >= a) & (g <= b))[..., None]
        ramp = np.where(on, F.hexc(ca) + (F.hexc(cb) - F.hexc(ca)) * t, ramp)
    col = crust * (1 - glow) + ramp * np.minimum(glow * 1.6, 1)
    return dict(repeat=0.6, depth=0.03, albedo=np.clip(col, 0, 1), H=(H - 6 * (1 - rim)) / H.max(), rough=np.full((n, n), 0.9),
                metal=np.zeros((n, n)), ao=0.45 + 0.55 * (1 - deep) * (0.6 + 0.4 * rim))


# Metres of chain one repeat of its picture covers (two links), and the card's width.
CHAIN_REPEAT, CHAIN_WIDTH = 0.42, 0.14


def chainlinks(rng):
    """One repeat of a chain seen side on, laid by hand up a card: a link face-on, then one edge-on threaded through
    it, in the braziers' dark iron, the gaps cut out."""
    W, Hh = 96, 288
    m = CHAIN_WIDTH / W
    X, Y = np.meshgrid((np.arange(W) + 0.5) * m - CHAIN_WIDTH / 2, (np.arange(Hh) + 0.5) * CHAIN_REPEAT / Hh)
    L = CHAIN_REPEAT
    # Stout links: the bar 2.6 cm thick, each link 25 cm long.
    wire, rad, straight = 0.13 * CHAIN_WIDTH, 0.33 * CHAIN_WIDTH, 0.43 * CHAIN_WIDTH
    hgt = np.full(X.shape, -1.0)
    for c in (L / 4, L / 4 + L, L / 4 - L):
        dist = np.abs(np.hypot(X, np.maximum(np.abs(Y - c) - straight, 0)) - rad)
        hgt = np.maximum(hgt, np.where(dist < wire, np.sqrt(np.maximum(wire ** 2 - dist ** 2, 0)), -1))
    for c in (3 * L / 4, 3 * L / 4 - L, 3 * L / 4 + L):
        on = (np.abs(X) < wire) & (np.abs(Y - c) < straight + rad + wire * 0.5)
        hgt = np.maximum(hgt, np.where(on, np.sqrt(np.maximum(wire ** 2 - X ** 2, 0)), -1))
    solid = hgt > 0
    A = np.clip(np.where(solid, hgt, 0) / wire, 0, 1)
    rust = np.clip(F.noise(rng, X.shape, 2.0, 2, 12) * 0.4 - 0.1, 0, 1)[..., None]
    col = F.hexc('#3a403b') * (1 - rust) + F.hexc('#4a3424') * rust
    col = col * (0.55 + 0.45 * A)[..., None]
    # Laid by hand, so its depth is given against a metre's repeat across its 64 texels.
    return dict(repeat=None, depth=wire / CHAIN_WIDTH, albedo=np.clip(col, 0, 1), alpha=solid.astype(float), H=A,
                rough=np.full(X.shape, 0.7), metal=np.full(X.shape, 0.4), ao=0.6 + 0.4 * A)


def chain(mesh, a, b):
    """A chain from a to b: two crossed cut-out cards carrying the chain picture, a repeat to CHAIN_REPEAT metres."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = (b - a) / np.linalg.norm(b - a)
    side = np.cross(t, [1.0, 0.3, 0.0]); side /= np.linalg.norm(side)
    v = np.linalg.norm(b - a) / CHAIN_REPEAT
    for w in (side, np.cross(t, side)):
        h = w * CHAIN_WIDTH / 2
        q = [a - h, a + h, b + h, b - h]
        mesh.face('chain', q, F.newell(np.array(q)), [(0, 0), (1, 0), (1, v), (0, v)])


def iron(rng):
    """The braziers' iron: matte forged iron, mottled in soft blotches at two sizes, finely pitted, with darker patches
    of scale, in the game's green-grey."""
    n = 256
    blot = F.noise(rng, (n, n), 2.4, 2, 12)
    small = F.noise(rng, (n, n), 1.6, 10, 40)
    pits = F.smooth((F.noise(rng, (n, n), 1.0, 60, 128) - 1.5) / 0.6)
    scale = F.smooth((F.noise(rng, (n, n), 2.0, 3, 16) - 0.6) / 0.5)
    lum = 1 + 0.12 * blot + 0.06 * small - 0.05 * pits - 0.12 * scale
    col = F.hexc('#56605a') * lum[..., None]
    # Its middle colour alone is the game's: the game's picture spreads over its bands and rivets too, and stretched
    # onto plain iron that turns it blotchy. Its plates' green-grey, between the picture's 10% and middle texels: at
    # the middle the iron read pale and pink in the halls' firelight.
    col = col * np.array(IRON) / np.median(col.reshape(-1, 3), 0)
    return dict(repeat=0.4, depth=0.0015, albedo=np.clip(col, 0, 1), H=0.6 + 0.1 * small - 0.4 * pits,
                rough=np.clip(0.86 + 0.06 * scale, 0, 1), metal=np.full((n, n), 0.15), ao=1 - 0.3 * pits)


def basket(rng):
    """A brazier basket's iron laid by hand: a metre round it a repeat (u) and its whole height once (v, 0 at its
    rim): green-grey iron with three raised bands, each studded with brass rivets every fifth of a metre, and soot
    darkening it towards the rim."""
    m = iron(rng)
    n = m['H'].shape[0]
    v, u = (np.mgrid[0:n, 0:n] + 0.5) / n
    band = np.zeros((n, n))
    seam = np.zeros((n, n))
    for c in (0.07, 0.36, 0.64):
        band = np.maximum(band, F.smooth((0.04 - np.abs(v - c)) / 0.008))
        seam = np.maximum(seam, np.exp(-((np.abs(v - c) - 0.04) / 0.005) ** 2))
    studs = np.zeros((n, n))
    for c in (0.07, 0.36, 0.64):
        d = np.hypot(((u * 5) % 1 - 0.5) / 5, (v - c) * 1.6) / 0.024
        studs = np.maximum(studs, np.sqrt(np.clip(1 - d * d, 0, 1)))
    brass = F.hexc('#9a7a38')
    col = m['albedo'] * (1 + 0.15 * band - 0.5 * seam)[..., None] * (1 - 0.35 * np.exp(-v / 0.05))[..., None]
    col = np.where((studs > 0)[..., None], brass * (0.7 + 0.4 * studs)[..., None], col)
    m.update(repeat=None, depth=0.006, albedo=np.clip(col, 0, 1), H=m['H'] * 0.2 + 0.4 * band + 0.4 * studs,
             metal=np.where(studs > 0, 1.0, m['metal']), rough=np.where(studs > 0, 0.4, m['rough']))
    return m


PAINTERS = {
    'stone': (stone, 6101),
    'iron': (iron, 6102),
    'basket': (basket, 6103),
    'coals': (coals, 6104),
    'chain': (chainlinks, 6105),
}
MATERIALS = {
    'stone': dict(picture='stone', repeat=1.0),
    'iron': dict(picture='iron', repeat=0.4),
    'basket': dict(picture='basket', repeat=None),
    'coals': dict(picture='coals', repeat=0.6, glow=1.0),
    'chain': dict(picture='chain', repeat=None, cut=0.5),
}


# --- Shapes -----------------------------------------------------------------------------------

def loft(mesh, mat, rings, uv_of=None):
    """Sides between closed rings of points (each the same count, going round anticlockwise seen from above), each
    face facing as its winding says (out of a body rising ring by ring, into one falling), its picture laid by
    `uv_of(point, i, j, corner)` where given."""
    rings = [np.asarray(r, float) for r in rings]
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(len(r0)):
            j = (i + 1) % len(r0)
            q = [r0[i], r0[j], r1[j], r1[i]]
            uv = [uv_of(p, i, j, k) for k, p in enumerate(q)] if uv_of else None
            mesh.face(mat, q, F.newell(np.array(q)), uv)


def mound(mesh, outline, z0, peak, rise=0.7, seed=0, steps=((0.72, 0.45), (0.38, 0.82))):
    """A heap of glowing coals over a closed outline at z0, rising to `peak` through two rings; each point lifted or
    dropped and pushed in or out by a lump's worth, so the heap is lumpy."""
    rng = np.random.default_rng(7000 + seed)
    outline = np.asarray(outline, float)[:, :2]
    # Its edge keeps every corner of the outline (so it meets the basket's walls all round), each side split in two
    # or three.
    split = int(np.ceil(10 / len(outline)))
    edge = np.array([p + (q - p) * k / split for p, q in zip(outline, np.roll(outline, -1, 0)) for k in range(split)])
    m = len(edge)
    c = np.asarray(peak, float)[:2]
    rings = [np.column_stack([edge, np.full(m, z0)])]
    for share, lift in steps:
        r = c + (edge - c) * share * (1 + rng.uniform(-0.08, 0.08, (m, 1)))
        z = z0 + (peak[2] - z0) * lift * rise / 0.7 + rng.uniform(-0.015, 0.015, m)
        rings.append(np.column_stack([r, z]))
    top = np.asarray(peak, float) + [0, 0, rng.uniform(-0.01, 0.01)]
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(m):
            j = (i + 1) % m
            mesh.face('coals', [r0[i], r0[j], r1[j], r1[i]], UP)
    for i in range(m):
        mesh.face('coals', [rings[-1][i], rings[-1][(i + 1) % m], top], UP)


def shrink(poly, k):
    poly = np.asarray(poly, float)
    c = poly.mean(0)
    return c + (poly - c) * k


def chamfered(ring, c):
    """A closed ring of (x, y) corners, each cut back `c` along both its edges."""
    ring = np.asarray(ring, float)
    return np.array([p + (q - p) / np.linalg.norm(q - p) * c
                     for i, p in enumerate(ring) for q in (ring[i - 1], ring[(i + 1) % len(ring)])])


def firebowl():
    """The stone fire bowl: three legs of two stone courses each and a capstone, their upright edges chamfered, a
    twelve-sided bowl of two courses with a moulded rim on the game's six-sided outline, and glowing coals sunk in it at
    the game's height."""
    mesh = F.Mesh()
    foot = [[(-0.34, -0.9), (0.34, -0.9), (0.34, -0.4), (-0.34, -0.4)],
            [(-0.949, 0.156), (-0.516, -0.094), (-0.176, 0.494), (-0.609, 0.744)],
            [(0.949, 0.156), (0.609, 0.744), (0.176, 0.494), (0.516, -0.094)]]
    knee = [[(-0.25, -0.75), (0.25, -0.75), (0.25, -0.4), (-0.25, -0.4)],
            [(-0.775, 0.158), (-0.471, -0.017), (-0.221, 0.417), (-0.525, 0.592)],
            [(0.775, 0.158), (0.525, 0.592), (0.221, 0.417), (0.471, -0.017)]]
    for a, b in zip(foot, knee):
        a, b = np.asarray(a), np.asarray(b)
        at = lambda f, z, k=1.0: np.column_stack([chamfered(shrink(a + (b - a) * f, k), 0.04 * k),
                                                   np.full(2 * len(a), z)])
        # Two courses with a narrow joint between them, then a capstone leaning in under the bowl.
        cap = np.column_stack([chamfered(shrink(b, 0.94) * 0.62, 0.03), np.full(2 * len(b), 1.33)])
        loft(mesh, 'stone', [at(0, 0.0), at(0.48, 0.5), at(0.5, 0.52, 0.94), at(0.52, 0.54), at(1.0, 1.04), cap])
    # Twelve sides where the game has six: its six corners kept, a side between each pair.
    ang = np.arange(12) / 12 * 2 * np.pi
    hexa = lambda r, z: [(r * np.cos(a), r * 0.92 * np.sin(a), z) for a in ang]
    loft(mesh, 'stone', [hexa(0.43, 1.333), hexa(0.48, 1.39), hexa(0.62, 1.7), hexa(0.6, 1.72), hexa(0.63, 1.74),
                         hexa(0.78, 2.1), hexa(0.81, 2.15), hexa(0.77, 2.2), hexa(0.66, 2.2), hexa(0.56, 1.86)])
    mound(mesh, hexa(0.56, 1.86), 1.86, (0.0, 0.0, 1.98), steps=((0.6, 0.6),))
    return mesh


def basket_body(mesh, c, turn, rings, back):
    """A brazier basket: rings of (half width, depth out, height) round its axis at `c`, turned by `turn`, from its
    point up to its lip and down inside to its coals; `back`, its back flat against a wall at the axis."""
    R = np.array([[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]])

    def ring(hx, d, z):
        y0, y1 = (0.0, -d) if back else (d / 2, -d / 2)
        pts = [(-hx, y1), (hx, y1), (hx, y0), (-hx, y0)]
        return [(*(np.asarray(c) + R @ np.array(p)), z) for p in pts]
    rs = [ring(*r) for r in rings]
    top = rings[-3][2]
    length = [0.0]

    def uv_of(p, i, j, k):
        # Round the basket in metres, and from the rim down over its height.
        side = [0.0, 1.0, 2.0, 3.0][i] + (k in (1, 2))
        return (side * 0.5, (top - p[2]) / (top - rings[0][2]))
    loft(mesh, 'basket', rs, uv_of)
    return rs


WALL = [(0.01, 0.02, 0.04), (0.1, 0.2, 0.2), (0.28, 0.5, 0.51), (0.45, 0.9, 1.4), (0.47, 0.93, 1.43), (0.47, 0.93, 1.53),
        (0.49, 0.97, 1.59), (0.45, 0.9, 1.59), (0.43, 0.86, 1.56)]


def wall_body(mesh, c, rings, n=8):
    """The wall brazier's basket, a half bowl: rings of (half width, depth out, height) from the wall at `c`, each its
    back flat to the wall and its front a half round of `n` facets, from its point up to its lip and down inside to
    its coals."""

    def ring(hx, d, z):
        pts = [(hx * np.cos(a), d * np.sin(a)) for a in np.linspace(np.pi, 2 * np.pi, n + 1)]
        return [(c[0] + x, c[1] + y, z) for x, y in pts]
    rs = [ring(*g) for g in rings]
    top = rings[-3][2]
    # Round the basket along its rim, its front half a repeat as on the triple brazier's, and from the rim down over its
    # height.
    rim = np.array(rs[-3])
    along = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(rim[:, :2], axis=0), axis=1))])
    along *= 0.5 / (2 * rings[-3][0])

    def uv_of(p, i, j, k):
        return (along[i if k in (0, 3) else j], (top - p[2]) / (top - rings[0][2]))
    loft(mesh, 'basket', rs, uv_of)
    return rs


def wallbrazier():
    """The wall brazier: a banded iron half bowl flat against the wall, tapering to a point below, its rim lipped,
    coals heaped glowing in it to the game's height."""
    mesh = F.Mesh()
    rs = wall_body(mesh, (0.0, 0.01), WALL)
    mound(mesh, rs[-1], 1.56, (0.0, -0.38, 1.87))
    return mesh


HANG = [(0.01, 0.02, 0.04), (0.12, 0.24, 0.25), (0.3, 0.6, 0.62), (0.45, 0.9, 1.4), (0.47, 0.94, 1.43), (0.47, 0.94, 1.53),
        (0.49, 0.98, 1.59), (0.45, 0.9, 1.59), (0.43, 0.86, 1.56)]


def triplebrazier():
    """The triple brazier: a chandelier hanging by its chain from the ceiling, three arms out from its knop to three
    banded iron baskets, coals heaped glowing in each."""
    mesh = F.Mesh()
    for k, a in enumerate((np.pi / 6, 5 * np.pi / 6, 3 * np.pi / 2)):
        c = 1.495 * np.array([np.cos(a), np.sin(a)])
        rs = basket_body(mesh, c, a + np.pi / 2, HANG, False)
        mound(mesh, rs[-1], 1.56, (c[0], c[1], 1.87), seed=k)
        d = np.array([np.cos(a), np.sin(a), 0.0])
        Hb.tube(mesh, 'iron', [UP * 1.2 + d * 0.1, UP * 1.12 + d * 0.5, UP * 1.3 + d * 1.02], [0.04, 0.034, 0.028], sides=4, square=True)
    # The hub: a stout knop the arms leave, a short finial with a ring, and the chain up into the ceiling over
    # where the game's spike meets it (4 m).
    mesh.lathe('iron', [(0.0, 0.44), (0.1, 0.52), (0.08, 0.66), (0.14, 1.05), (0.15, 1.3), (0.11, 1.45),
                        (0.05, 1.62), (0.065, 1.7), (0.0, 1.76)], 6)
    ring = [(0.0, 0.08 * np.cos(t), 1.86 + 0.1 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 7)]
    Hb.tube(mesh, 'iron', ring, 0.026, sides=4, caps=False)
    chain(mesh, (0.0, 0.0, 1.94), (0.0, 0.0, 4.3))
    return mesh


# The coals' own light, each brazier's setup, in place of the game's lamp (its intensity 100 is about
# 500,000 of a pack light's lumens, past the 100,000 a pack light may have): lumens, and metres from where the game's lamp stands (the wall brazier's 0.45 m
# over its coals, the triple brazier's at (-0.24, -0.015, 3.41) by its chain), so each sits just over its coals.
WALL_IDS = ('0x02000346', '0x0200034B', '0x0200034C')
TRIPLE_IDS = ('0x02000355', '0x02000356', '0x02000357', '0x02000358')
LAMP = np.array([-0.24, -0.015, 3.41])
LIGHTS = {**{i: (100000, 9.0, (0.0, 0.0, -0.3)) for i in WALL_IDS},
          **{i: (100000, 12.0, tuple(np.array([0.0, 0.0, 2.05]) - LAMP)) for i in TRIPLE_IDS}}
# Over each of the triple brazier's baskets, for Pyreal 0.4.1 on, in place of its one light.
BASKETS = [(1.495 * np.cos(a), 1.495 * np.sin(a)) for a in (np.pi / 6, 5 * np.pi / 6, 3 * np.pi / 2)]
SEVERAL = {i: [(100000, 10.0, tuple(np.array([x, y, 2.05]) - LAMP)) for x, y in BASKETS] for i in TRIPLE_IDS}
# The wall brazier's lights orange, as the game's lamp there is; the triple brazier's a deeper red.
KELVIN = {i: 1800 for i in WALL_IDS}
# Across the wall brazier's coals, so together they light its room near as brightly as the game's lamp.
WALL_LAMP = np.array([-0.005, -0.49, 2.315])
SEVERAL.update({i: [(100000, 9.0, tuple(np.array([x, y, 2.0]) - WALL_LAMP))
                    for x, y in ((-0.22, -0.28), (0.22, -0.28), (-0.14, -0.6), (0.14, -0.6))] for i in WALL_IDS})


# --- The pieces ----------------------------------------------------------------------------------

PIECES = {
    'firebowl': (firebowl, ['0x02000104', '0x02000286', '0x02000287', '0x020005B5', '0x020005B6', '0x02000625', '0x02000626',
                            '0x02000627', '0x02000628', '0x02000629', '0x0200062A', '0x02001944', '0x02001A7E', '0x01000687']),
    'wallbrazier': (wallbrazier, ['0x02000346', '0x0200034B', '0x0200034C', '0x01000E5E']),
    'triplebrazier': (triplebrazier, ['0x02000355', '0x02000356', '0x02000357', '0x02000358', '0x01000E5A']),
}


def manifest(pack, files):
    """The pieces' [[model]] tables before the first variant table, replacing this script's earlier ones; a
    fingerprint already given is kept (pyreal-art fingerprint writes them)."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    add = ''
    for i, name in files.items():
        m = re.search(r'\[\[model\]\]\nid = "' + i + r'"\n(fingerprint = "[^"]*"\n)?', t)
        prints = m.group(1) if m and m.group(1) else ''
        t = re.sub(r'\[\[model\]\]\nid = "' + i + r'"\n.*?\n(?=\[\[(?!model\.lod))', '', t, flags=re.S)
        add += f'''[[model]]
id = "{i}"
{prints}draws_on = "any"
author = "Generated by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

[[model.lod]]
file = "{OUT}/{name}.gltf"

'''
    at = t.find('\n[[variant')
    t = t[:at + 1] + add + t[at + 1:]
    # The braziers' own lights, after the pack's other [[light]] tables, replacing this script's earlier ones.
    t = re.sub(r'\[\[light\]\]\n(?:(?!\n\n).)*?tool = "' + TOOL + r'"\n.*?\n\n', '', t, flags=re.S)
    def light(table, i, power, reach, offset):
        return f'''[[{table}]]
object = "{i}"
where = "both"
offset = [{offset[0]:.2f}, {offset[1]:.2f}, {offset[2]:.2f}]
kelvin = {KELVIN.get(i, 1300)}
brightness = {power}
size = 0.6
reach = {reach}
flicker = "embers"
haze = 2.0
presence = 1.0
author = "Generated by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

'''
    t = re.sub(r'\[\[variant\.light\]\]\n(?:(?!\n\n).)*?tool = "' + TOOL + r'"\n.*?\n\n', '', t, flags=re.S)
    lights = ''.join(light('light', i, *v) for i, v in LIGHTS.items())
    several = ''.join(light('variant.light', i, *v) for i, vs in SEVERAL.items() for v in vs)
    for table, add in (('light', lights), ('variant\\.light', several)):
        last = [m.end() for m in re.finditer(r'\[\[' + table + r'\]\]\n.*?\n\n', t, flags=re.S)][-1]
        t = t[:last] + add + t[last:]
    open(path, 'w').write(t)


if __name__ == '__main__':
    pack = sys.argv[1]
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    F.TOOL, F.OUT, F.MATERIALS = TOOL, OUT, MATERIALS
    T.MATERIALS = Hb.MATERIALS = MATERIALS
    for name, (paint, seed) in PAINTERS.items():
        F.save(pack, name, paint(np.random.default_rng(seed)))
    files = {}
    for name, (build, ids) in PIECES.items():
        count = F.write_gltf(os.path.join(pack, OUT, f'{name}.gltf'), build(), weld=True)
        if count > LIMITS[name]:
            sys.exit(f'{name}: {count} triangles, over {LIMITS[name]}')
        print(name, count, 'triangles', f'(at most {LIMITS[name]})')
        files.update({i: name for i in ids})
    manifest(pack, files)
