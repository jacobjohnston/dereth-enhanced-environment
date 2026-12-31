#!/usr/bin/env python3
# The game's two wells built anew as one family: the open well (setup 0x02000118) and the roofed well (0x02000180). Both
# are a round curb of rough field stone laid in courses, where the game's has six sides, under eight worn capstones, with
# dark water that gives back the sky and the stones around it; the roofed one has two oak posts in iron shoes,
# braces, and a roof of three broad boards a side. Heights and colours are the game's, by measurement; the pictures are
# drawn from code, so no retail vertex or pixel is kept.
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
#   wells.py <pack folder> [--no-manifest]
import json, math, os, re, sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import lean_pictures

TOOL, OUT = 'wells.py', 'wells'
OPEN, ROOFED = '0x02000118', '0x02000180'
LIMIT = {OPEN: 500, ROOFED: 750}         # the developer's, for a round curb (the game's have 44 and 98)
DEEPEST = 0.12                          # how deep the client's deepest relief reaches, metres (a height map's 0)

# --- Measurements (metres; x across, y back, z up) ------------------------------------------------------------------

R, R_IN = 0.665, 0.505                  # the round rim's outside and inside, within the game's six corners
WALL_R, SHAFT_R = 0.655, 0.525          # the wall's at the ground, and the shaft's
AROUND = 24                             # sides to the wall and the rim
SHAFT_SIDES = {OPEN: 20, ROOFED: 24}
RIM = 1.008                             # the rim's top
SUNK = 0.10                             # the wall runs on below the ground
LEVEL = 0.47                            # the water, over any stray grass blade
BATTER = 0.022                          # how far the wall leans in by its top
WALL_TOP = 0.90
RIDGE, EAVE, REACH, HALF = 2.70, 1.94, 0.985, 0.78   # the roof's ridge and eaves, how far out they are, half its length
BOARD = 0.050                           # the boards' thickness
PURLIN = 0.70                           # how far down the roof the purlins run
POST_X, POST_W, POST_D = 0.585, 0.055, 0.066         # the posts' middle and half sizes


def spot(turn, r):
    """The point r metres out, `turn` radians round from the front toward +x."""
    return np.array([r * math.sin(turn), -r * math.cos(turn)])


# --- Noise ----------------------------------------------------------------------------------------------------------

def lattice(x, y, seed):
    """A steady pseudo-random number from 0 to 1 for each whole x, y."""
    h = (x.astype(np.int64) * 374761393 + y.astype(np.int64) * 668265263 + seed * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 16)) * 2246822519) & 0xFFFFFFFF
    return ((h ^ (h >> 15)) & 0xFFFFFF) / 0xFFFFFF


def noise(x, y, size, seed, octaves=1, round_=None):
    """Smooth noise from -1 to 1 laid in metres, `size` metres a lump; it repeats every `round_` metres of x."""
    out, amp, total = np.zeros_like(x), 1.0, 0.0
    turns = max(1, round(round_ / size)) if round_ else 0
    for o in range(octaves):
        k = turns * 2 ** o
        u = x / round_ * k if round_ else x * 2 ** o / size + 0.37 * o
        v = y * 2 ** o / size + 0.71 * o
        i, j = np.floor(u), np.floor(v)
        a, b = u - i, v - j
        a, b = a * a * a * (a * (a * 6 - 15) + 10), b * b * b * (b * (b * 6 - 15) + 10)
        n = lambda di, dj: lattice((i + di) % k if k else i + di, j + dj, seed + o)
        out += amp * ((n(0, 0) * (1 - a) + n(1, 0) * a) * (1 - b) + (n(0, 1) * (1 - a) + n(1, 1) * a) * b)
        total, amp = total + amp, amp * 0.55
    return (out / total * 2 - 1) * 1.6


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def facets(x, y, size, seed, round_=None):
    """Hewn stone: flat breaks `size` metres across, each leaning its own way, their height from about -1 to 1, and
    each break's own number from 0 to 1."""
    w = 0.35 * size
    u = x + w * noise(x, y, size * 0.8, seed + 7, 2, round_)
    v = y + w * noise(x, y, size * 0.8, seed + 8, 2, round_)
    cols = max(1, round(round_ / size)) if round_ else 0
    pitch = round_ / cols if cols else size
    i, j = np.floor(u / pitch), np.floor(v / size)
    best, out, own = np.full(x.shape, 9.0), np.zeros_like(x), np.zeros_like(x)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            a, b = i + di, j + dj
            wa = a % cols if cols else a
            sx = (a + 0.1 + 0.8 * lattice(wa, b, seed)) * pitch
            sy = (b + 0.1 + 0.8 * lattice(wa, b, seed + 1)) * size
            d = np.hypot(u - sx, v - sy)
            near = d < best
            plane = (lattice(wa, b, seed + 2) * 2 - 1) * 0.5 + ((lattice(wa, b, seed + 3) * 2 - 1) * (u - sx)
                                                              + (lattice(wa, b, seed + 4) * 2 - 1) * (v - sy)) / size * 1.6
            out, own, best = np.where(near, plane, out), np.where(near, lattice(wa, b, seed + 5), own), np.where(near, d, best)
    return out, own


def cracks(x, y, size, seed, round_=None):
    """How open a crack is at each point: a few jagged, tapering lines, one in some of the cells `size` metres wide."""
    u = x + 0.0055 * noise(x, y, 0.022, seed, 3, round_)
    v = y + 0.0055 * noise(x, y, 0.022, seed + 1, 3, round_)
    cols = max(1, round(round_ / size)) if round_ else 0
    pitch = round_ / cols if cols else size
    i, j = np.floor(u / pitch), np.floor(v / size)
    wi = i % cols if cols else i
    p = [lattice(wi, j, seed + k) for k in range(2, 8)]
    way = (p[0] - 0.5) * 2.2 + np.where(p[1] > 0.6, math.pi / 2, 0)
    a, b = u - (i + 0.35 + 0.3 * p[2]) * pitch, v - (j + 0.35 + 0.3 * p[3]) * size
    along, off = a * np.cos(way) + b * np.sin(way), -a * np.sin(way) + b * np.cos(way)
    wide = 0.0019 * np.clip(1 - np.abs(along) / (size * (0.18 + 0.16 * p[4])), 0, 1) ** 0.6
    return np.where(p[5] < 0.30, 1 - step(0.4, 1.5, np.abs(off) / np.maximum(wide, 1e-5)), 0) * (wide > 1e-5)


def blur(a, s):
    from scipy import ndimage
    return ndimage.gaussian_filter(a, s, mode='nearest')


# --- Stone ----------------------------------------------------------------------------------------------------------

TONES = np.array([[0.312, 0.288, 0.212], [0.302, 0.288, 0.222], [0.330, 0.294, 0.207], [0.252, 0.235, 0.176],
                  [0.364, 0.340, 0.259], [0.286, 0.264, 0.191]])
EARTH = np.array([0.115, 0.098, 0.066])
MOSS = np.array([0.185, 0.205, 0.075])
LICHEN = np.array([0.47, 0.47, 0.355])


def rubble(length, z0, z1, rng, course, lengths):
    """Field stones in rough courses round a wall `length` metres about: each a list of corners, (s, z)."""
    rows = [z0]
    while rows[-1] < z1 - 0.6 * course[0]:
        rows.append(rows[-1] + rng.uniform(*course))
    rows = z0 + (np.array(rows) - z0) * (z1 - z0) / (rows[-1] - z0)
    wave = [(rng.uniform(0.004, 0.011), rng.integers(1, 5), rng.uniform(0, 6.28)) for _ in rows]
    at = lambda k, s: rows[k] + (0 if k in (0, len(rows) - 1) else wave[k][0] * math.sin(2 * math.pi * wave[k][1] * s / length + wave[k][2]))
    stones, last = [], []
    for k in range(len(rows) - 1):
        for _ in range(200):                        # upright joints clear of the course's below
            w = []
            while sum(w) < length - 0.6 * lengths[0]:
                w.append(rng.uniform(*lengths))
            j = (np.cumsum(w) / sum(w) * length + rng.uniform(0, length)) % length
            if not len(last) or min(abs((a - b + length / 2) % length - length / 2) for a in j for b in last) > 0.035:
                break
        j.sort()
        last = j
        lean = rng.uniform(-0.016, 0.016, len(j))
        for n in range(len(j)):
            a, b, la, lb = j[n], j[(n + 1) % len(j)], lean[n], lean[(n + 1) % len(j)]
            b += length if b <= a else 0
            low, high = lambda s: at(k, s), lambda s: at(k + 1, s)
            tall, wide = high(a) - low(a), b - a
            if tall > 0.125 and wide > 0.17 and rng.random() < 0.34:     # two thin stones, one on the other
                f, g = rng.uniform(0.38, 0.62), rng.uniform(-0.09, 0.09)
                m0, m1 = low(a) + tall * (f - g), low(b) + (high(b) - low(b)) * (f + g)
                stones.append([(a - la, low(a)), (b - lb, low(b)), (b, m1), (a, m0)])
                stones.append([(a, m0), (b, m1), (b + lb, high(b)), (a + la, high(a))])
            else:
                stones.append([(a - la, low(a)), (b - lb, low(b)), (b + lb, high(b)), (a + la, high(a))])
    return stones


def inside(s, z, corners, r):
    """How far each point lies inside a stone whose corners are rounded by `r` metres (below 0 outside)."""
    d = np.full(s.shape, 9.0)
    P = np.array(corners)
    for a, b in zip(P, np.roll(P, -1, 0)):
        e = (b - a) / np.linalg.norm(b - a)
        q = (z - a[1]) * e[0] - (s - a[0]) * e[1]
        k = np.clip(0.5 + 0.5 * (d - q) / r, 0, 1)      # a smooth minimum rounds the corner off
        d = d * (1 - k) + q * k - r * k * (1 - k) * 0.5
    return d


def masonry(s, z, length, stones, seed, wet=0.0):
    """A wall's colour, height in metres, roughness and shade at each point (s round it, z up)."""
    N = lambda size, k, o=1: noise(s, z, size, seed + k, o, length)
    # Their edges wander and are chipped, so no joint is ruled.
    u, v = s + 0.0075 * N(0.075, 1, 2) + 0.0032 * N(0.018, 2, 2), z + 0.0065 * N(0.085, 3, 2) + 0.0032 * N(0.020, 4, 2)
    rng = np.random.default_rng(seed)
    d, own = np.full(s.shape, -9.0), np.zeros(s.shape, int)
    gap = 0.0035
    for n, c in enumerate(stones):
        r = rng.uniform(0.022, 0.060)
        for turn in (-length, 0, length):
            C = np.array(c) + [turn, 0]
            lo, hi = C.min(0) - 0.03, C.max(0) + 0.03
            near = (u > lo[0]) & (u < hi[0]) & (v > lo[1]) & (v < hi[1])
            if near.any():
                q = inside(u[near], v[near], C, r) - gap
                better = q > d[near]
                d[near], own[near] = np.where(better, q, d[near]), np.where(better, n, own[near])
    k = len(stones)
    middle = np.array([np.mean(c, 0) for c in stones])
    pick, tone, bulge, edge, ls, lz = rng.integers(0, len(TONES), k), rng.uniform(0.84, 1.16, k), rng.uniform(0.010, 0.020, k), rng.uniform(0.016, 0.034, k), rng.normal(0, 0.030, k), rng.normal(0, 0.035, k)
    ds = (s - middle[own, 0] + length / 2) % length - length / 2
    dz = z - middle[own, 1]
    on = step(-0.0015, 0.0025, d)
    e = np.clip(d / edge[own], 0, 1)
    dome = np.sqrt(np.clip(1 - (1 - e) ** 2, 0, 1))
    big, face = facets(s, z, 0.060, seed + 20, length)
    small, chip = facets(s, z, 0.021, seed + 30, length)
    lumps, fine, grit = N(0.045, 40, 3), N(0.011, 41, 3), N(0.0042, 42, 1)
    pits = step(0.50, 0.95, N(0.015, 43, 2))
    hgt = -0.020 + on * (0.004 + bulge[own] * dome + 0.0035 * dome * big + 0.0013 * small + 0.0024 * lumps + 0.0006 * fine + 0.0002 * grit
                         + ls[own] * ds + lz[own] * dz - 0.0022 * pits) + (1 - on) * (0.0030 * N(0.030, 44, 3) + 0.0012 * fine)
    hgt = np.minimum(hgt, 0.012)
    # Splits across some stones, along the grain of the rock.
    split = cracks(s, z, 0.115, seed + 45, length) * on
    hgt -= 0.0035 * split
    # Colour.
    blotch, broad = N(0.07, 47, 4), N(0.35, 48, 3)
    col = TONES[pick[own]] * tone[own][..., None]
    col = col * (1 + 0.16 * blotch + 0.10 * fine + 0.08 * grit + 0.22 * (face - 0.5) + 0.12 * (chip - 0.5) - 0.24 * pits - 0.55 * split)[..., None]
    warm = step(0.1, 0.9, N(0.11, 49, 3))[..., None]
    col = col * (1 + warm * np.array([0.06, 0.0, -0.08]))
    earth = EARTH * (1 + 0.28 * fine + 0.2 * blotch)[..., None]
    col = earth + (col - earth) * on[..., None]
    # Light from above over the shapes, as the game paints it, and the joints' own shade.
    px, py = abs(s[0, 1] - s[0, 0]), abs(z[0, 0] - z[1, 0])
    soft = blur(hgt, (0.0018 / py, 0.0018 / px))
    up = -(np.gradient(soft, axis=0) / -py)
    hollow = np.clip((blur(hgt, (0.013 / py, 0.013 / px)) - hgt) / 0.010, -1, 1)
    col *= np.clip(1 + 0.42 * np.tanh(1.5 * up) - 0.42 * hollow, 0.25, 1.6)[..., None]
    worn = np.exp(-((d - 0.007) / 0.005) ** 2) * (0.5 + 0.5 * lumps).clip(0, 1) * on
    col *= (1 + 0.20 * worn)[..., None]
    # Lichen in small crusts, moss in the joints and round the foot, water runs from the rim.
    crust = step(0.62, 0.80, N(0.040, 50, 3) + 0.35 * N(0.30, 51, 2)) * on * (1 - wet)
    col += (LICHEN * (0.85 + 0.25 * fine)[..., None] - col) * (0.42 * crust * (0.6 + 0.4 * chip))[..., None]
    low = 1 - step(0.02, 0.30, z + 0.07 * broad)
    ledge = step(0.05, 0.6, up) * 0.6 + (1 - on) * 0.9 + 0.25
    moss = step(0.25, 0.85, N(0.085, 52, 4) + 0.55 * low + 0.45 * N(0.40, 53, 2) - 0.12) * np.clip(ledge, 0, 1)
    moss = np.clip(moss * (0.62 + 0.55 * wet), 0, 1)
    nap = 0.80 + 0.34 * N(0.006, 54, 2) + 0.20 * fine
    col += (MOSS * nap[..., None] - col) * (0.80 * moss)[..., None]
    hgt += 0.0028 * moss * (0.6 + 0.4 * nap)
    run = step(0.05, 0.9, noise(s, z * 0.10, 0.06, seed + 55, 3, length)) * step(0.15, 1.0, z)
    col *= (1 - 0.30 * run * (1 - wet) - 0.30 * low)[..., None]
    rough = 0.88 + 0.05 * fine + 0.06 * moss - 0.04 * worn
    shade = np.clip(1 - 0.55 * np.clip(hollow, 0, 1) - 0.25 * (1 - on), 0.25, 1)
    return col, hgt, rough, shade


WALL_L, SHAFT_L = math.pi * WALL_R, math.pi * SHAFT_R         # half the way round: the other half is the same turned about
WALL_ROWS = [0.0, WALL_L / 2]           # where the sheet's two rows start
WALL_WIDE = WALL_L / 2 + 0.03           # metres across the sheet
WALL_Z = (-0.02, WALL_TOP + 0.01)


def grid(h, w, x0, x1, z0, z1):
    """Points across a picture from x0 to x1 and down it from z1 to z0."""
    return np.meshgrid(x0 + (np.arange(w) + 0.5) / w * (x1 - x0), z1 - (np.arange(h) + 0.5) / h * (z1 - z0))


def wall_sheet():
    stones = rubble(WALL_L, -0.06, WALL_TOP + 0.05, np.random.default_rng(1186), (0.105, 0.175), (0.15, 0.36))
    out = []
    for a in WALL_ROWS:
        s, z = grid(512, 1024, a - 0.015, a - 0.015 + WALL_WIDE, *WALL_Z)
        col, H, rough, ao = masonry(s, z, WALL_L, stones, 301)
        # The capstones' shade, and the ground's damp.
        lip = 1 - 0.45 * np.exp(-(WALL_TOP - 0.02 - z).clip(0) / 0.022)
        out.append((col * lip[..., None], H, rough, ao * lip, (WALL_WIDE / 1024, (WALL_Z[1] - WALL_Z[0]) / 512)))
    return sheet(out)


def shaft_sheet():
    """The shaft: smaller stones, damp and green toward the water."""
    stones = rubble(SHAFT_L, -0.06, WALL_TOP + 0.05, np.random.default_rng(77), (0.095, 0.15), (0.13, 0.30))
    s, z = grid(512, 1024, SHAFT_L, 0, -0.02, 0.93)     # seen from inside, so the round runs the other way
    col, H, rough, ao = masonry(s, z, SHAFT_L, stones, 911, wet=0.5)
    col = col * (0.90 - 0.12 * step(0.78, 0.50, z))[..., None]
    grey = col.mean(-1, keepdims=True)
    slime = step(-0.2, 0.8, noise(s, z * 0.45, 0.12, 940, 3, SHAFT_L)) * step(1.0, 0.55, z)
    col += (grey * [0.80, 1.02, 0.52] - col) * (0.60 * slime)[..., None]
    rough = rough - 0.34 * step(0.95, 0.55, z) * (0.7 + 0.3 * slime)
    return sheet([(col, H, rough, ao, (SHAFT_L / 1024, 0.95 / 512))])


def water_sheet():
    """Still water, repeating both ways: a clear mirror over blue of its own, under slow ripples. Few texels across, so
    the faint slopes blend from one to the next; many texels would share a step and break the mirror into plates."""
    n = 32
    rng = np.random.default_rng(311)
    x, y = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n)
    one, H, nx, ny = np.ones((n, n)), 0, 0, 0
    for _ in range(12):
        size, turn, start = rng.uniform(1, 3), rng.uniform(0, 2 * math.pi), rng.uniform(0, 2 * math.pi)
        a, b = round(size * math.cos(turn)), round(size * math.sin(turn))
        at = 2 * math.pi * (a * x + b * y) + start
        H, nx, ny = H + np.cos(at), nx + a * np.sin(at), ny - b * np.sin(at)
    steep = 0.012 / max(nx.std(), ny.std())
    col = np.array([0.52, 0.695, 0.935]) * (1 + 0.01 * H)[..., None]
    # It mirrors while over half metal; the rest is its own blue.
    return [col, H * steep * WATER_WIDE / (2 * math.pi), 0.05 * one, 0.55 * one, one, nx * steep, ny * steep]


def sheet(rows):
    """Rows of pictures, one over another, as one: colour, height, roughness, metal, shade and slopes."""
    parts = []
    for col, H, rough, ao, (px, py), *more in rows:
        gy, gx = np.gradient(H)
        lean = more[0] if more else 0.0
        parts.append((col, H, rough, more[1] if len(more) > 1 else 0 * H, ao, -gx / px, gy / py + lean))
    return [np.concatenate(p) for p in zip(*parts)]


def beside(cells):
    """The same for pictures side by side."""
    return [np.concatenate(p, 1) for p in zip(*cells)]


# --- The capstones ---------------------------------------------------------------------------------------------------

# The joints between them, metres round the rim from the front, clear of the posts.
PERIMETER = 2 * math.pi * R
JOINTS = [0.30, 0.88, 1.52, 1.93, 2.46, 2.95, 3.60, 3.97]
NOTCH, NOTCH_Z = 0.011, 0.036           # a joint's groove: half its width and its depth
INNER = 0.895
# Their section from the wall out, up and over to the shaft: how far out, how high, and the way it faces (out, up).
PROFILE = [(0.620, 0.866, 0.7, -0.7), (R - 0.002, 0.910, 1.0, -0.12), (R, RIM - 0.021, 0.95, 0.30), (R - 0.019, RIM - 0.002, 0.22, 0.97),
           (R_IN + 0.021, RIM, -0.22, 0.97), (R_IN, RIM - 0.023, -0.95, 0.30), (R_IN, INNER, -1.0, 0.0)]
ALONG = np.concatenate([[0], np.cumsum([math.dist(a[:2], b[:2]) for a, b in zip(PROFILE, PROFILE[1:])])])
SECTION = np.array([0, ALONG[1], (ALONG[2] + ALONG[3]) / 2, (ALONG[4] + ALONG[5]) / 2, ALONG[6]])     # its edges
WATER_WIDE = 0.95                       # metres across the water's picture
CAP_W = 0.72                            # metres across one capstone's picture
CAP_CELLS = [(k % 2, k // 2) for k in range(8)]


def capstone(k, length):
    """One capstone's picture, unrolled from the shaft (top) over the rim and down its outer face (foot)."""
    h, w = 256, 512
    seed = 2000 + 61 * k
    x, q = grid(h, w, -0.012, CAP_W - 0.012, -0.004, SECTION[-1] + 0.004)
    X = x + 5.0 * k
    N = lambda size, n, o=1: noise(X, q, size, seed + n, o)
    rng = np.random.default_rng(seed)
    big, face = facets(X, q, 0.085, seed + 20)
    small, chip = facets(X, q, 0.024, seed + 30)
    lumps, fine, grit, blotch = N(0.05, 1, 3), N(0.011, 2, 3), N(0.0042, 3), N(0.08, 4, 4)
    top = step(SECTION[2] - 0.01, SECTION[2] + 0.02, q) * (1 - step(SECTION[3] - 0.02, SECTION[3] + 0.01, q))
    pits = step(0.55, 1.0, N(0.017, 5, 2))
    H = 0.0034 * big * (1 - 0.55 * top) + 0.0009 * small * (1 - 0.6 * top) + 0.0024 * lumps + 0.0004 * fine + 0.0001 * grit - 0.0011 * pits
    # The edges are rounded over by hands and buckets, and chipped.
    edges = [np.abs(q - SECTION[n]) for n in (1, 2, 3)]
    lean = 0
    for n, r in ((1, 0.013), (2, 0.017), (3, 0.021)):
        turn = {1: 0.55, 2: 0.25, 3: 0.25}[n]
        t = (q - SECTION[n] + 0.004 * lumps) / r
        lean = lean + np.where(np.abs(t) < 1, np.sign(-t) * (1 - np.abs(t)) * turn, 0) * -1
    near = np.minimum(edges[1] / 0.016, edges[2] / 0.020)
    nick = step(0.15, 0.55, N(0.035, 6, 3)) * (1 - step(0.5, 1.3, near))
    H -= 0.0045 * nick
    split = cracks(X, q, 0.17, seed + 7)
    H -= 0.0030 * split
    # Grooves the ropes have worn over the shaft's edge.
    rope = np.zeros_like(x)
    for at in rng.uniform(0.16, max(0.20, length - 0.16), 2 if k % 3 else 1):
        rope = np.maximum(rope, np.exp(-((x - at - 0.10 * (q - SECTION[3])) / 0.0085) ** 2) * np.exp(-((q - SECTION[3]) / 0.034) ** 2))
    H -= 0.0075 * rope
    base = TONES[[1, 0, 4, 1, 0, 5, 1, 0][k]] * rng.uniform(0.98, 1.12)
    col = base * (1 + 0.17 * blotch + 0.075 * fine + 0.05 * grit + 0.14 * (face - 0.5) + 0.07 * (chip - 0.5) - 0.15 * pits - 0.55 * split - 0.12 * nick)[..., None]
    warm = step(0.1, 0.9, N(0.13, 9, 3))[..., None]
    col = col * (1 + warm * np.array([0.06, 0.0, -0.08]))
    py = (SECTION[-1] + 0.008) / h
    px = CAP_W / w
    up = np.gradient(blur(H, (0.0018 / py, 0.0018 / px)), axis=0) / py
    hollow = np.clip((blur(H, (0.012 / py, 0.012 / px)) - H) / 0.006, -1, 1)
    col *= np.clip(1 + 0.35 * np.tanh(1.5 * up) - 0.30 * hollow, 0.3, 1.6)[..., None]
    rub = np.exp(-(near / 0.75) ** 2) * np.clip(0.65 + 0.45 * lumps, 0, 1) + 0.22 * top + 0.35 * np.exp(-((rope - 0.45) / 0.2) ** 2)
    col *= (1 + 0.27 * np.clip(rub, 0, 1.2))[..., None]
    col *= (1 - 0.30 * rope)[..., None]
    crust = step(0.55, 0.75, N(0.045, 10, 3) + 0.4 * N(0.3, 11, 2))
    col += (LICHEN * (0.85 + 0.25 * fine)[..., None] - col) * (0.42 * crust * (0.6 + 0.4 * chip))[..., None]
    # The joint at each end, earth and moss in it.
    end = np.minimum(x, length - x) + 0.004 * N(0.02, 12, 2)
    joint = 1 - step(0.001, 0.0095, end)
    green = step(0.15, 0.7, N(0.05, 13, 3)) * (1 - step(0.006, 0.034, end))
    under = 1 - step(SECTION[0], SECTION[1], q)
    earth = EARTH * (1 + 0.25 * fine)[..., None]
    col += (earth - col) * (0.88 * joint)[..., None]
    col += (MOSS * (0.8 + 0.3 * fine)[..., None] - col) * (0.65 * green)[..., None]
    col *= (1 - 0.45 * under)[..., None]
    H -= 0.0030 * joint
    rough = 0.86 + 0.05 * fine - 0.16 * np.clip(rub, 0, 1) + 0.06 * green
    ao = np.clip(1 - 0.5 * np.clip(hollow, 0, 1) - 0.35 * joint - 0.35 * under, 0.25, 1)
    return col, H, rough, ao, (px, py), lean


def rim_sheet():
    cells = [sheet([capstone(k, (b - a) % PERIMETER)]) for k, (a, b) in enumerate(zip(JOINTS, JOINTS[1:] + JOINTS[:1]))]
    return [np.concatenate(p) for p in zip(*[beside(cells[r * 2:r * 2 + 2]) for r in range(4)])]



# --- Wood and iron ---------------------------------------------------------------------------------------------------

def wood(a, c, seed, half, knots, tone=1.0):
    """Sawn oak at points a metres along the grain and c across from a board's middle (`half` its half width): colour,
    height and roughness. The rings are cut as a saw cuts them, in long arches, and bend round the knots."""
    N = lambda sa, sc, n, o=1: noise(a / sa, c / sc, 1.0, seed + n, o)
    off, turn = 0.05 + 0.05 * lattice(np.array(seed), np.array(3), 5), 0.045 * (lattice(np.array(seed), np.array(4), 5) - 0.5)
    pith = off + 0.05 * N(0.75, 0.6, 1, 2)
    R = np.hypot(c - turn + 0.010 * N(0.35, 0.08, 2, 2), pith)
    dark = np.zeros_like(a)
    for ka, kc, kr in knots:
        d = np.hypot((a - ka) / 1.7, c - kc) / kr
        R = R + 0.55 * kr * np.exp(-(d / 1.7) ** 2)
        dark = np.maximum(dark, 1 - step(0.45, 1.05, d + 0.12 * N(0.01, 0.01, 3, 2)))
    ring = R / 0.0068 + 0.35 * N(0.20, 0.02, 4, 2)
    late = (ring - np.floor(ring)) ** 2.2
    late = np.where(ring - np.floor(ring) > 0.93, (1 - (ring - np.floor(ring))) / 0.07, late)
    c1 = c + 0.0035 * N(0.13, 0.03, 10, 2)
    fibre = noise(a / 0.16, c1 / 0.0060, 1.0, seed + 5, 3)
    pores = step(0.35, 1.1, noise(a / 0.055 + 0.6 * noise(a / 0.02, c1 / 0.004, 1.0, seed + 11), c1 / 0.0048, 1.0, seed + 6, 2))
    tint = N(0.45, 0.05, 7, 3)
    check = 1 - step(0.02, 0.10, np.abs(N(0.55, 0.030, 8, 2)))
    check = check * step(0.45, 0.85, N(0.30, 0.06, 9, 2))
    col = np.array([0.455, 0.300, 0.125]) * tone * (1 + 0.20 * tint + 0.10 * fibre)[..., None]
    col = col + (np.array([0.245, 0.140, 0.045]) * tone - col) * (0.62 * late)[..., None]
    col *= (1 - 0.22 * pores - 0.66 * check)[..., None]
    col = col + (np.array([0.13, 0.072, 0.028]) - col) * (0.82 * dark)[..., None]
    H = 0.0006 * late + 0.0003 * fibre - 0.0006 * pores - 0.0040 * check + 0.0010 * dark + 0.0012 * tint
    return col, H, 0.74 + 0.05 * fibre + 0.10 * check - 0.06 * late


SLOPE = math.hypot(REACH, RIDGE - EAVE)
SEAMS = [0.0, 0.535, 1.035, 2 * HALF]   # the boards' joints across one side of the roof
ROOF_V = 1.27                           # metres down the roof's picture


def nail(col, H, rough, metal, x, y, at, r=0.0075):
    d = np.hypot(x - at[0], y - at[1])
    head = d < r
    run = np.exp(-((x - at[0]) / 0.007) ** 2) * step(0.0, 0.01, y - at[1]) * np.exp(-(y - at[1]).clip(0) / 0.07)
    stain = np.clip(0.75 * np.exp(-((d - r).clip(0)) / 0.007) + 0.55 * run, 0, 1) * ~head
    col += (np.array([0.10, 0.060, 0.030]) - col) * stain[..., None]
    col[head] = (np.array([0.17, 0.155, 0.14]) * (1.15 - 0.4 * (d[head] / r)[..., None] ** 2))
    H[head] = H[head].mean() + 0.0014 * (1 - (d[head] / r) ** 2) if head.any() else 0
    rough[head], metal[head] = 0.55, 0.7


def roof_sheet():
    """One side of the roof, ridge at the top: three broad boards, sun-bleached in the middle and dark at their ends."""
    n = 1024
    x, y = np.meshgrid((np.arange(n) + 0.5) / n * 2 * HALF, (np.arange(n) + 0.5) / n * ROOF_V)
    col, H, rough = np.zeros((n, n, 3)), np.zeros((n, n)), np.zeros((n, n))
    end = np.zeros((n, n))
    knots = [[(0.88, 0.10, 0.017), (0.30, -0.13, 0.010)], [(0.44, -0.08, 0.013)], [(0.27, 0.05, 0.020), (0.98, -0.10, 0.011)]]
    for k, (a, b) in enumerate(zip(SEAMS, SEAMS[1:])):
        on = (x >= a) & (x < b)
        c, h, r = wood(y[on], x[on] - (a + b) / 2, 4100 + 97 * k, (b - a) / 2, knots[k], (1.0, 1.10, 0.92)[k])
        col[on], H[on], rough[on] = c, h, r
        end[on] = np.minimum(x[on] - a, b - x[on])
    metal = np.zeros((n, n))
    wide = noise(x, y, 0.30, 4500, 4)
    # Weather: silvered where the sun falls, the seams, the ridge and the eave dark as the game paints them.
    silver = step(-0.2, 1.1, noise(x, y * 0.35, 0.16, 4510, 4) + 0.3) * step(0.08, 0.4, y) * (1 - step(0.85, 1.2, y))
    grey = col.mean(-1, keepdims=True)
    col += (grey * [1.22, 1.06, 0.80] - col) * (0.40 * silver)[..., None]
    col *= (1 + 0.14 * wide)[..., None]
    drip = step(0.0, 0.9, noise(x, y * 0.13, 0.045, 4520, 3)) * step(0.55, 1.25, y)
    green = step(0.45, 0.95, noise(x, y, 0.09, 4530, 4) + 0.75 * step(0.95, 1.22, y) + 0.35 * np.exp(-end / 0.02) - 0.25)
    seam = np.exp(-(end / 0.010) ** 2) + 0.5 * np.exp(-end / 0.035)
    low, high = step(1.03, 1.24, y), 1 - step(0.0, 0.13, y)
    col *= ((1 - 0.62 * np.clip(seam, 0, 1)) * (1 - 0.50 * low) * (1 - 0.45 * high) * (1 - 0.30 * drip))[..., None]
    col += (MOSS * (0.8 + 0.4 * noise(x, y, 0.006, 4540, 2))[..., None] * 0.85 - col) * (0.42 * green)[..., None]
    H -= 0.003 * np.exp(-(end / 0.006) ** 2)
    H += 0.0016 * green
    # Two nails in each board over the purlin and over the ridge beam.
    for a, b in zip(SEAMS, SEAMS[1:]):
        for down in (0.065, 0.715):
            for g in (0.075, 0.5, 0.925):
                nail(col, H, rough, metal, x, y, (a + (b - a) * g + 0.012 * math.sin(40 * a + 9 * g), down + 0.008 * math.cos(31 * g + a)))
    ao = np.clip(1 - 0.5 * np.exp(-end / 0.008), 0, 1)
    return sheet([(col, H, rough + 0.08 * green, ao, (2 * HALF / n, ROOF_V / n), 0.0, metal)])


# The timbers' sheet, 1.6 m by 0.64: three lengths of beam 0.16 m wide, and a row of butt ends and shoe iron.
BEAMS, BEAM_L, BEAM_W = 3, 1.6, 0.16


def beam_sheet():
    rows = []
    w, h = 1024, 128
    a, c = np.meshgrid((np.arange(w) + 0.5) / w * BEAM_L, (np.arange(h) + 0.5) / h * BEAM_W)
    for k in range(BEAMS):
        knots = [[(0.62, 0.02, 0.011)], [(1.12, -0.025, 0.012), (0.24, 0.03, 0.007)], [(0.85, 0.0, 0.009)]][k]
        col, H, rough = wood(a, c - BEAM_W / 2, 5200 + 83 * k, BEAM_W / 2, knots, 0.84)
        wear = noise(a, c, 0.12, 5300 + k, 4)
        col *= (1 + 0.16 * wear)[..., None] * 0.92
        # The adze's shallow scoops.
        H = H + 0.0011 * facets(a, c, 0.045, 5310 + k)[0]
        rows.append((col, H, rough, np.ones_like(H), (BEAM_L / w, BEAM_W / h)))
    last = []
    x, y = np.meshgrid((np.arange(128) + 0.5) / 128 * 2 - 1, (np.arange(128) + 0.5) / 128 * 2 - 1)
    for k in range(4):                              # butt ends: rings and drying cracks
        r = np.hypot(x - 0.25 + 0.2 * k % 0.5, y + 0.35) + 0.03 * noise(x, y, 0.5, 5400 + k, 3)
        ring = (r * 11) % 1.0
        ang = np.arctan2(y + 0.35, x - 0.25)
        crack = 1 - step(0.02, 0.09, np.abs(np.sin(ang * 2.5 + k + 0.2 * noise(x, y, 0.3, 5410 + k, 2)))) if k % 2 else 0 * x
        crack = crack * step(0.25, 0.7, r)
        col = np.array([0.315, 0.200, 0.085]) * (1 - 0.35 * ring ** 2 - 0.6 * crack + 0.15 * noise(x, y, 0.12, 5420 + k, 3))[..., None]
        edge = np.maximum(np.abs(x), np.abs(y))
        col *= (1 - 0.35 * step(0.7, 1.0, edge))[..., None]
        last.append(sheet([(col, 0.0008 * ring - 0.004 * crack, 0.88 + 0 * x, 1 - 0.3 * crack, (0.16 / 128, 0.16 / 128))]))
    last.append(iron_strip(512, 128))
    main = sheet(rows)
    return [np.concatenate([m, l]) for m, l in zip(main, beside(last))]


IRON_L, SHOE = 0.50, 0.085              # the shoes' iron: metres round a post and up it


def iron_strip(w, h):
    """The posts' shoes unrolled: hammered black iron, a bolt on each broad face, rust along its foot."""
    x, y = np.meshgrid((np.arange(w) + 0.5) / w * IRON_L, (np.arange(h) + 0.5) / h * SHOE)
    dents, _ = facets(x, y, 0.016, 5600)
    pits, blot = step(0.4, 0.9, noise(x, y, 0.008, 5610, 2)), noise(x, y, 0.05, 5620, 3)
    H = 0.0006 * dents - 0.0006 * pits
    col = np.array([0.185, 0.180, 0.170]) * (1 + 0.16 * blot + 0.10 * dents)[..., None]
    edge = np.minimum(y, SHOE - y)
    bright = np.exp(-(edge / 0.0028) ** 2)
    rust = np.clip(step(0.1, 0.9, blot + 0.8 * step(0.045, SHOE, y) - 0.1) + 0.5 * pits, 0, 0.9)
    for at in SHOE_BOLTS:
        d = np.hypot(x - at, y - SHOE * 0.5)
        H += 0.005 * np.sqrt(np.clip(1 - (d / 0.0125) ** 2, 0, 1))
        rust = np.maximum(rust, 0.8 * np.exp(-((d - 0.0135) / 0.003) ** 2))
        bright = np.maximum(bright, np.exp(-(d / 0.007) ** 2))
    col += (np.array([0.44, 0.43, 0.40]) - col) * (0.45 * bright)[..., None]
    col += (np.array([0.235, 0.125, 0.055]) * (1 + 0.25 * blot)[..., None] - col) * (0.75 * rust * (1 - 0.6 * bright))[..., None]
    return sheet([(col, H, 0.48 + 0.34 * rust - 0.1 * bright, 1 - 0.3 * pits, (IRON_L / w, SHOE / h), 0.0, 0.75 * (1 - rust))])


# --- Pictures' files -------------------------------------------------------------------------------------------------

def save(folder, name, picture, relief):
    """A picture's files. `relief`: its height map is written too, the highest stone at the model's surface."""
    col, H, rough, metal, ao, nx, ny = picture
    l = np.sqrt(nx * nx + ny * ny + 1)
    one = np.ones_like(H)
    put = lambda kind, *c: F.write(f'{folder}/{name}_{kind}.png', np.dstack([*c, one]))
    put('albedo', np.clip(col, 0, 1))
    put('normal', nx / l / 2 + 0.5, ny / l / 2 + 0.5, 1 / l / 2 + 0.5)
    put('mr', one, np.clip(rough, 0.05, 1), np.clip(metal, 0, 1))
    put('ao', *[np.clip(ao, 0, 1)] * 3)
    if relief:
        put('height', *[np.clip(1 - (np.percentile(H, 99.8) - H) / DEEPEST, 0, 1)] * 3)
    mean = (np.clip(col, 0, 1).reshape(-1, 3).mean(0) * 255).round()
    print(f'  {name}: mean {mean}, relief {1000 * np.ptp(np.percentile(H, [1, 99])):.1f} mm')


def paint(job):
    folder, name = job
    F.TOOL, F.OUT = TOOL, OUT
    make, relief = PICTURES[name]
    save(folder, name, make(), relief)


PICTURES = {'wall': (wall_sheet, True), 'shaft': (shaft_sheet, True), 'rim': (rim_sheet, True), 'roof': (roof_sheet, False), 'beam': (beam_sheet, False), 'water': (water_sheet, False)}
MATERIALS = {k: dict(picture=k, repeat=None) for k in PICTURES} | {'water': dict(picture='water', repeat=1.0)}


# --- The curb --------------------------------------------------------------------------------------------------------

def smooth_face(mesh, mat, pts, normals, uv):
    """A flat face with a normal of its own at each corner."""
    P, N, U = np.array(pts, float), np.array(normals, float), np.array(uv, float)
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    if np.dot(F.newell(P), N.mean(0)) < 0:
        P, N, U = P[::-1], N[::-1], U[::-1]
    idx = np.array([(0, i, i + 1) for i in range(1, len(P) - 1)]).ravel()
    mesh.add(mat, P[idx], N[idx], U[idx])


def curb(mesh, sides):
    out = lambda turn, up=0.0: (*spot(turn, 1.0), up)
    # The wall, its light turning smoothly round it.
    lean = BATTER / WALL_TOP
    half = AROUND // 2
    for k in range(AROUND):
        a, b = (2 * math.pi * n / AROUND for n in (k, k + 1))
        row = int(k % half >= half // 2)
        u = lambda s: (s - WALL_ROWS[row] + 0.015) / WALL_WIDE
        v = lambda z: (row + np.clip((WALL_Z[1] - z) / (WALL_Z[1] - WALL_Z[0]), 0.004, 0.996)) / 2
        s0, s1 = (WALL_L * n / half for n in (k % half, k % half + 1))
        foot, head = WALL_R + lean * SUNK, WALL_R - BATTER
        smooth_face(mesh, 'wall', [(*spot(a, foot), -SUNK), (*spot(b, foot), -SUNK), (*spot(b, head), WALL_TOP), (*spot(a, head), WALL_TOP)],
                    [out(a, lean), out(b, lean)] + [out(b, lean), out(a, lean)],
                    [(u(s0), v(-SUNK)), (u(s1), v(-SUNK)), (u(s1), v(WALL_TOP)), (u(s0), v(WALL_TOP))])
    # The shaft down to the water.
    low = LEVEL - 0.02
    half = sides // 2
    u = lambda s: 1 - s / half
    v = lambda z: (0.93 - z) / 0.95
    for k in range(sides):
        a, b = (2 * math.pi * n / sides for n in (k, k + 1))
        p, q, s = spot(a, SHAFT_R), spot(b, SHAFT_R), k % half
        back = [-np.array(out(n)) for n in (a, b, b, a)]
        smooth_face(mesh, 'shaft', [(*p, low), (*q, low), (*q, 0.925), (*p, 0.925)], back,
                    [(u(s), v(low)), (u(s + 1), v(low)), (u(s + 1), v(0.925)), (u(s), v(0.925))])
    ring = [spot(2 * math.pi * k / sides, SHAFT_R + 0.02) for k in range(sides)]      # its edge out of sight in the wall
    mesh.face('water', [(*p, LEVEL) for p in ring], F.UP, [(0.5 + p[0] / WATER_WIDE, 0.5 - p[1] / WATER_WIDE) for p in ring])
    rim(mesh)


def rim(mesh):
    """Eight capstones, each a little in or out and up or down of the next, a groove between them."""
    rng = np.random.default_rng(45)
    ends = JOINTS[1:] + [JOINTS[0] + PERIMETER]
    share = [(b - a) / PERIMETER * AROUND for a, b in zip(JOINTS, ends)]
    sides = [int(n) for n in share]
    for k in sorted(range(8), key=lambda k: sides[k] - share[k])[:AROUND - sum(sides)]:
        sides[k] += 1
    deep = [(R - 0.003, RIM - NOTCH_Z, ALONG[2] - 0.012), (R_IN + 0.003, RIM - NOTCH_Z, ALONG[5] + 0.012)]
    for k, (a, b) in enumerate(zip(JOINTS, ends)):
        col, row = CAP_CELLS[k]
        cols = np.linspace(a, b, sides[k] + 1)
        tops, off = rng.uniform(-0.009, 0.0, 2), rng.uniform(-0.007, 0.004, 2)
        uv = lambda s, q: ((col + (s - a + 0.012) / CAP_W) / 2, (row + 1 - (q + 0.004) / (SECTION[-1] + 0.008)) / 4)
        for s0, s1 in zip(cols, cols[1:]):
            near = {s0: s0 + NOTCH * (s0 == a), s1: s1 - NOTCH * (s1 == b)}     # where the stone's top ends short of a joint
            flat = lambda s, r: spot(s0 / R, r) * (s1 - s) / (s1 - s0) + spot(s1 / R, r) * (s - s0) / (s1 - s0)

            def at(s, n):
                """The section's point n at s: where it is, the way it faces and its place in the picture."""
                r, z, o, up = PROFILE[n]
                f = (s - a) / (b - a)
                joint = s in (a, b)                             # what two stones share stays put
                r += 0 if n in (0, 6) or joint else off[int(n > 3)]
                z += 0 if n in (0, 1, 6) else tops[0] * (1 - f) + tops[1] * f
                return (*flat(s, r), z), (*spot(s / R, o), up), uv(s, ALONG[n])

            def pit(s, n):
                r, z, q = deep[n]
                return (*flat(s, r), z), (*spot(s / R, 1 - 2 * n), 0.3), uv(s, q)
            face = lambda *c: smooth_face(mesh, 'rim', *zip(*c))
            t0, t1 = near[s0], near[s1]
            pits = lambda n: ([pit(s1, n)] if s1 == b else [], [pit(s0, n)] if s0 == a else [])
            under = lambda c: (c[0], (*c[1][:2], -0.9), c[2])
            face(at(s0, 0), at(s1, 0), under(at(s1, 1)), under(at(s0, 1)))
            p1, p0 = pits(0)
            face(at(s0, 1), at(s1, 1), *p1, at(t1, 2), at(t0, 2), *p0)
            for n in (2, 3, 4):
                face(at(t0, n), at(t1, n), at(t1, n + 1), at(t0, n + 1))
            p1, p0 = pits(1)
            face(at(s0, 6), at(s1, 6), *p1, at(t1, 5), at(t0, 5), *p0)
            # The groove's slope, from the capstone's top down to the joint.
            for s, t in ((s0, t0), (s1, t1)):
                if s != t:
                    o, i, c = pit(s, 0), pit(s, 1), [at(t, n) for n in (2, 3, 4, 5)]
                    for shape in ((o, c[0], c[1]), (o, c[1], c[2], i), (i, c[2], c[3])):
                        mesh.face('rim', [v[0] for v in shape], F.UP, [v[2] for v in shape])


# --- The roof --------------------------------------------------------------------------------------------------------

def beam_uv(row, a, c):
    """On beam `row` of the timbers' sheet, a metres along it and c across."""
    return (a / BEAM_L, (row + 0.02 + 0.96 * c / BEAM_W) / (BEAMS + 1))


def end_uv(k, u, v):
    """On butt end k, u and v from 0 to 1."""
    return ((k + 0.04 + 0.92 * u) / 8, (BEAMS + 0.04 + 0.92 * v) / (BEAMS + 1))


def timber(mesh, a, b, across, up, w, h, row, start=0.0, skip=(), mitre=0.0):
    """A squared timber from a to b, 2w across and 2h up; faces named by side ('+w', '-w', '+h', '-h', 'a', 'b').
    `mitre`: how far its end at a is cut back along it for each metre up it."""
    a, b, across, up = (np.array(v, float) for v in (a, b, across, up))
    L = np.linalg.norm(b - a)
    cut = (b - a) / L * mitre
    sides = {'+w': (across, up, w, h), '-w': (-across, up, w, h), '+h': (up, across, h, w), '-h': (-up, across, h, w)}
    for k, (name, (out, other, d, e)) in enumerate(sides.items()):
        if name in skip:
            continue
        r = (row + k) % BEAMS
        slant = [cut * (v @ up) for v in (out * d - other * e, out * d + other * e)]
        q = [a + slant[0] + out * d - other * e, b + out * d - other * e, b + out * d + other * e, a + slant[1] + out * d + other * e]
        c0 = 0.01 + 0.02 * k
        mesh.face('beam', q, out, [beam_uv(r, start, c0), beam_uv(r, start + L, c0), beam_uv(r, start + L, c0 + 2 * e), beam_uv(r, start, c0 + 2 * e)])
    for name, p, out in (('a', a, a - b), ('b', b, b - a)):
        if name not in skip:
            q = [p - across * w - up * h, p + across * w - up * h, p + across * w + up * h, p - across * w + up * h]
            mesh.face('beam', q, out, [end_uv(row + 1, 0, 1), end_uv(row + 1, 1, 1), end_uv(row + 1, 1, 0), end_uv(row + 1, 0, 0)])


SHOE_BOLTS = []
POST = []                               # a post's section, its edges cut back


def _post():
    c = 0.016
    w, d = POST_W, POST_D
    pts = [(w, -d + c), (w, d - c), (w - c, d), (-w + c, d), (-w, d - c), (-w, -d + c), (-w + c, -d), (w - c, -d)]
    POST.extend(np.array(p) for p in pts)
    s = 0.0
    for k in range(8):
        e = math.dist(pts[k], pts[(k + 1) % 8])
        if k % 2 == 0:
            SHOE_BOLTS.append(s + e / 2)
        s += e


_post()


def roof(mesh):
    down = np.array([0, REACH, EAVE - RIDGE]) / SLOPE            # down the back slope
    level = lambda g: (np.array([0, g * down[1], down[2]]), np.array([0, g * -down[2], down[1]]))
    apex = np.array([0, 0, RIDGE])
    x_at = lambda s, g: g * (s - HALF)                          # both sides alike, turned about
    lengths, lift = [SLOPE - 0.004, SLOPE - 0.020, SLOPE - 0.010], [0.000, -0.007, -0.003]
    lean = (RIDGE - EAVE) / REACH                               # under the ridge the boards are cut to meet upright
    V, VD = 0.013, 0.010                                        # a seam's groove: half its width, its depth
    for g in (-1, 1):
        d, n = level(g)
        X = np.array([-g, 0, 0.0])
        at = lambda s, t, h: apex + X * (s - HALF) + d * t + n * h
        uv = lambda s, t: (s / (2 * HALF), t / ROOF_V)
        for k, (a, b) in enumerate(zip(SEAMS, SEAMS[1:])):
            L, h = lengths[k], lift[k]
            ga, gb = V * (k > 0), V * (k < 2)
            eave = [at(a, L, -BOARD), at(b, L, -BOARD)]
            face = lambda s0, h0, k0, s1, h1, k1, side: smooth_face(mesh, 'roof', [at(s0, 0, k0), at(s0, L, h0), at(s1, L, h1), at(s1, 0, k1)],
                                                                    [n + X * side] * 4, [uv(s0, 0), uv(s0, L), uv(s1, L), uv(s1, 0)])
            face(a + ga, h, 0, b - gb, h, 0, 0)
            if ga:
                face(a, -VD, -VD, a + ga, h, 0, -0.55)
            if gb:
                face(b - gb, h, 0, b, -VD, -VD, 0.55)
            # Its end at the eave.
            top = ([at(b, L, -VD)] if gb else []) + [at(b - gb, L, h), at(a + ga, L, h)] + ([at(a, L, -VD)] if ga else [])
            tex = lambda p: end_uv((k + (g > 0)) % 4, float((p - eave[0]) @ X) / (b - a), 1 - float((p - eave[0]) @ n) / 0.16)
            mesh.face('beam', eave + top, d, [tex(p) for p in eave + top])
            # Where the next board is shorter or longer, the side of the longer one shows.
            for s, m, o in ((a, k - 1, -1), (b, k + 1, 1)):
                if not 0 <= m < 3:                              # the gable's edge
                    mesh.face('beam', [at(s, 0, 0), at(s, L, h), at(s, L, -BOARD), at(s, BOARD * lean, -BOARD)], o * X,
                              [beam_uv(k, 0.1, 0), beam_uv(k, 0.1 + L, 0), beam_uv(k, 0.1 + L, BOARD), beam_uv(k, 0.1 + BOARD * lean, BOARD)])
                elif lengths[m] < L:
                    mesh.face('beam', [at(s, lengths[m], -VD), at(s, L, -VD), at(s, L, -BOARD), at(s, lengths[m], -BOARD)], o * X,
                              [beam_uv(k, 0, 0), beam_uv(k, 0.016, 0), beam_uv(k, 0.016, 0.04), beam_uv(k, 0, 0.04)])
        # The boards from below, all three as one.
        L = min(lengths)
        mesh.face('roof', [at(0, BOARD * lean, -BOARD), at(0, L, -BOARD), at(2 * HALF, L, -BOARD), at(2 * HALF, BOARD * lean, -BOARD)], -n,
                  [uv(2 * HALF, 0.03), uv(2 * HALF, L), uv(0, L), uv(0, 0.03)])
        # A rafter under each gable's edge, and the purlin the braces carry.
        for e in (-1, 1):
            h, x = 0.022, HALF + e * (HALF - 0.036)
            mid = -BOARD - h + 0.002
            timber(mesh, at(x, -mid * lean, mid), at(x, SLOPE - 0.05, mid), X, n, 0.028, h, (e + 1) // 2 + (g > 0), 0.15, skip=('+h', 'a'), mitre=-lean)
        p = [at(HALF + e * (HALF - 0.062), PURLIN, -BOARD - 0.018) for e in (-1, 1)]
        timber(mesh, p[0], p[1], d, n, 0.036, 0.021, 1 + (g > 0), 0.1, skip=('+h', 'a', 'b'))
    # The ridge beam on the posts' heads.
    z = RIDGE - (BOARD + 0.045) * SLOPE / REACH
    timber(mesh, (-HALF + 0.066, 0, z - 0.028), (HALF - 0.066, 0, z - 0.028), (0, 1, 0), (0, 0, 1), 0.038, 0.048, 2, 0.03, skip=('+h', 'a', 'b'))
    for e in (-1, 1):
        post(mesh, e)


def post(mesh, e):
    turn = lambda p: np.array([e * POST_X + e * p[0], e * p[1]])
    foot, head = 0.985, RIDGE - 0.16
    c = 0.0
    for k in range(8):
        p, q = turn(POST[k]), turn(POST[(k + 1) % 8])
        w = math.dist(p, q)
        out = np.array([q[1] - p[1], p[0] - q[0], 0]) / w
        row, off = (k // 2 + (e > 0)) % BEAMS, 0.018 if k % 2 == 0 else 0.0
        mesh.face('beam', [(*p, foot), (*q, foot), (*q, head), (*p, head)], out,
                  [beam_uv(row, 1.59, off), beam_uv(row, 1.59, off + w), beam_uv(row, 1.59 - head + foot, off + w), beam_uv(row, 1.59 - head + foot, off)])
        # Its iron shoe, a little proud of it.
        g = 1.0 + 0.007 / 0.06
        top = RIM + SHOE - 0.012
        iu, iv = lambda s: 0.5 + 0.5 * s / IRON_L, lambda t: (BEAMS + 0.01 + 0.98 * t) / (BEAMS + 1)
        P, Q = turn(POST[k] * g), turn(POST[(k + 1) % 8] * g)
        soft = [out + 0.7 * np.array([*(turn(POST[n]) - turn((0, 0))) / np.hypot(*POST[n]), 0]) for n in (k, (k + 1) % 8)]
        smooth_face(mesh, 'beam', [(*P, RIM - 0.014), (*Q, RIM - 0.014), (*Q, top), (*P, top)], [soft[0], soft[1], soft[1], soft[0]],
                    [(iu(c), iv(1)), (iu(c + w), iv(1)), (iu(c + w), iv(0)), (iu(c), iv(0))])
        c += w
    # Its two braces, up and out to the purlins.
    for g in (-1, 1):
        h = -BOARD - 0.024
        a = np.array([e * POST_X, g * 0.045, 1.80])
        b = np.array([e * POST_X, g * (PURLIN * REACH + h * (RIDGE - EAVE)) / SLOPE, RIDGE + (h * REACH - PURLIN * (RIDGE - EAVE)) / SLOPE])
        d = (b - a) / np.linalg.norm(b - a)
        timber(mesh, a, b, (1, 0, 0), np.cross((1, 0, 0), d), 0.026, 0.036, (e > 0) + (g > 0), 0.3 + 0.3 * (g > 0), skip=('a', 'b'))


# --- The pack's files ------------------------------------------------------------------------------------------------

def model(folder, id):
    mesh = F.Mesh()
    curb(mesh, SHAFT_SIDES[id])
    if id == ROOFED:
        roof(mesh)
    path = os.path.join(folder, f'{id}.gltf')
    n = F.write_gltf(path, mesh, weld=True, final=False)
    doc = json.load(open(path))
    uri = [i['uri'] for i in doc['images']]
    for k, m in enumerate(doc['materials']):
        name = m['name']
        if name == 'water':
            m['extras'] = {'mirror': 'tinted', 'brew': {'swirl': 0.5}}            # it mirrors what stands over it, and drifts
        elif PICTURES[MATERIALS[name]['picture']][1]:
            uri.append(f"{MATERIALS[name]['picture']}_height.png")
            m['extras'] = {'height': {'index': len(uri) - 1}}
    doc['images'], doc['textures'] = [{'uri': u} for u in uri], [{'source': i} for i in range(len(uri))]
    open(path, 'w').write(json.dumps(doc, indent=1))
    lean_pictures.lean(path)
    print(f'{id}: {n} triangles of {LIMIT[id]}')
    if n > LIMIT[id]:
        sys.exit('over the limit')


def manifest(pack):
    """The wells' [[model]] tables before the first variant table, in place of this script's earlier ones; a fingerprint
    already given is kept (pyreal-art fingerprint writes it)."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    add = ''
    for id in (OPEN, ROOFED):
        m = re.search(r'\[\[model\]\]\nid = "' + id + r'"\n(fingerprint = "[^"]*"\n)?', t)
        mark = m.group(1) or '' if m else ''
        t = re.sub(r'\[\[model\]\]\nid = "' + id + r'"\n.*?\n(?=\[\[(?!model\.lod))', '', t, flags=re.S)
        add += (f'[[model]]\nid = "{id}"\n{mark}draws_on = "any"\nauthor = "Generated by {TOOL}"\ntool = "{TOOL}"\nlicense = "CC0-1.0"\n\n'
                f'[[model.lod]]\nfile = "{OUT}/{id}.gltf"\n\n')
    at = t.find('\n[[variant')
    open(path, 'w').write(t[:at + 1] + add + t[at + 1:])


if __name__ == '__main__':
    pack = sys.argv[1]
    folder = os.path.join(pack, OUT)
    os.makedirs(folder, exist_ok=True)
    F.TOOL, F.OUT, F.MATERIALS = TOOL, OUT, MATERIALS
    with ProcessPoolExecutor() as pool:
        list(pool.map(paint, [(folder, name) for name in PICTURES]))
    for id in (OPEN, ROOFED):
        model(folder, id)
    if '--no-manifest' not in sys.argv:
        manifest(pack)
