# The Exploration Markers (setup 0x0200187F), made anew in the game's outline: the globe of Auberean floating over a
# five-sided stand, a foot of dark mortared stone, a sandstone neck, an iron collar and a verdigris copper dish with
# a coiled dragon on it. The foot carries runes that glow between copper inlays, the dish a glowing ring round two
# dragons, and round the globe hang two gold rings and a slow circle of runes. The game's two moons are particles of
# its own and keep to their orbit, their pictures painted from the pack's own moons (moons.py, run first).
# Until its character finds it a marker rests: the globe down in the dish with the rings flat round its foot (pose()).
# The shapes are drawn from measurements and the pictures from code: no point or texel of the game's is kept. The
# globe's lands are outlines measured from the game's globe, their coasts drawn by noise.
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
# exploration_marker.py <pack folder>
import json, os, re, subprocess, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import quantise  # noqa: E402
import lean_pictures  # noqa: E402

TOOL = 'exploration_marker.py'
OUT = 'exploration_marker'
SETUP = '0x0200187F'
N = 1024
hexc = F.hexc
SIDE5 = 2 * np.sin(np.pi / 5)      # a five-sided ring's side, for a corner radius of 1
FLAT5 = np.cos(np.pi / 5)          # and how far out its sides stand

RUNE = hexc('#3cc4ff')             # the runes' light
GOLD, GOLD_LOW = hexc('#b98f45'), hexc('#4f3414')
COPPER, COPPER_LOW = hexc('#8c5836'), hexc('#3a2215')
GREEN, GREEN_PALE = hexc('#33604f'), hexc('#6b9480')
IRON, IRON_LOW = hexc('#4b4a4a'), hexc('#1f1e1f')

# The stand's outline from its buried point up: (corner radius, height), metres.
FOOT, PLINTH, SHOULDER, WAIST = (0.0, -0.34), (0.195, 0.0), (0.195, 0.05), (0.172, 0.065)
SHAFT = (0.062, 0.455)
BAND = [(0.072, 0.468), (0.072, 0.494), (0.052, 0.508)]
NECK = (0.050, 0.735)
FLARE = [(0.070, 0.752), (0.118, 0.790)]
COLLAR = (0.118, 0.925)
UNDER = [(0.135, 0.935), (0.276, 0.976)]
RIM = [(0.286, 0.982), (0.286, 1.020)]
TOP = [(0.264, 1.028), (0.250, 1.018)]
GLOBE = (1.505, 0.150)             # the globe's middle and radius
TILT = np.radians(23.5)            # how far the rings round the globe lean
RINGS = {'meridian': (0.176, 0.189, 0.018), 'equator': (0.197, 0.211, 0.026)}   # the fin's inside, the band, its width
RUNES = (0.205, 1.075, 1.165)      # the circle of runes: its radius, foot and head
DRIFT = 0.03                       # repeats a second it turns by, two repeats a round
REST = {'globe': 1.1725, 'meridian': 1.031, 'equator': 1.044}   # where each lies in the dish before it wakes
WAKE = 3.0                         # seconds from rest to its full light
TURN = {'globe': 30.0, 'rings': -48.0}   # seconds a round of each takes, east and west
BOB = (0.024, 5.0)                 # how far the globe rises and sinks as it hangs, and how long it takes
LIT = (0.1, 2.4)                   # the seconds of the waking its light comes up over
GLOW = {'stone': 0.55, 'metal': 0.55, 'globe': 0.26, 'runes': 0.55}   # a full texel's glow


# --- Drawing ----------------------------------------------------------------------------------

def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def grid(h, w):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5
    return x, y


def arc(cx, cy, r, a, b, n=14):
    t = np.radians(np.linspace(a, b, n))
    return [(cx + r * np.cos(q), cy + r * np.sin(q)) for q in t]


def curve(*pts, n=7):
    """A smooth line through `pts` (Catmull-Rom)."""
    P = np.array([pts[0], *pts, pts[-1]], float)
    u = np.arange(n) / n
    out = [0.5 * (2 * b + np.outer(u, c - a) + np.outer(u ** 2, 2 * a - 5 * b + 4 * c - d) + np.outer(u ** 3, 3 * b - a - 3 * c + d))
           for a, b, c, d in zip(P, P[1:], P[2:], P[3:])]
    return [tuple(q) for q in np.concatenate(out)] + [tuple(pts[-1])]


def dot(x, y):
    return [(x - .03, y), (x + .03, y + .03)]


# Runes drawn for this marker, a flowing script written with a broad pen: strokes in a box 1 wide and 1.5 tall, y down.
GLYPHS = [
    [curve((.04, 1.42), (.12, .82), (.5, .54), (.88, .82), (.96, 1.42)), curve((.5, .02), (.5, .96)), dot(.5, 1.26)],
    [curve((.52, 0), (.45, .5), (.55, 1.0), (.42, 1.5)), curve((.08, .22), (.18, .64), (.5, .82), (.82, .64), (.94, .22)), dot(.86, 1.08)],
    [curve((.08, .06), (.40, .42), (.40, 1.08), (.08, 1.44)), curve((.92, .06), (.60, .42), (.60, 1.08), (.92, 1.44)), dot(.06, .75), dot(.94, .75)],
    [curve((.02, .42), (.28, .20), (.62, .46), (.98, .24)), curve((.02, .88), (.28, .66), (.62, .92), (.98, .70)), curve((.54, .06), (.42, .70), (.56, 1.48))],
    [curve((.02, .75), (.5, .40), (.98, .75)), curve((.02, .75), (.5, 1.10), (.98, .75)), dot(.5, .75), curve((.5, 0), (.54, .28)), curve((.5, 1.24), (.40, 1.5))],
    [curve((.20, 1.5), (.34, .80), (.74, .02)), curve((.42, .64), (.76, .56), (.98, .82)), curve((.32, .96), (.68, .92), (.88, 1.20)), dot(.18, .34)],
    [curve((.50, .72), (.37, .62), (.34, .82), (.54, .93), (.73, .74), (.60, .44), (.24, .40), (.06, .76), (.24, 1.16), (.80, 1.46)), curve((.70, .20), (.98, .04))],
    [curve((.06, .12), (.13, .60), (.5, .86), (.87, .60), (.94, .12)), curve((.5, .02), (.5, 1.46)), curve((.20, 1.26), (.5, 1.10), (.80, 1.26))],
    [curve((.86, .06), (.34, .12), (.18, .62), (.30, 1.14), (.80, 1.44)), curve((.20, .66), (.60, .50), (.92, .80)), dot(.62, 1.04)],
    [curve((.5, .02), (.58, .60), (.96, .75), (.58, .90), (.5, 1.48)), curve((.5, 1.48), (.42, .90), (.04, .75), (.42, .60), (.5, .02))],
]


def strokes(X, Y, lines, pen=0.0):
    """The distance to the nearest line, less `pen` where it runs across a pen held at forty-five degrees."""
    d = np.full(X.shape, 1e9, np.float32)
    for pts in lines:
        for a, b in zip(pts, pts[1:]):
            across = abs(np.sin(np.arctan2(b[1] - a[1], b[0] - a[0]) + np.pi / 4))
            d = np.minimum(d, F.segdist(X, Y, a, b) - pen * across)
    return d


def rune(X, Y, k, cx, cy, h, pen=0.045):
    """The distance to rune `k`, `h` tall about (cx, cy), in the units of X and Y."""
    s = h / 1.5
    box = (np.abs(X - cx) < s) & (np.abs(Y - cy) < h)
    d = np.full(X.shape, 1e9, np.float32)
    d[box] = np.clip(strokes((X[box] - cx) / s + 0.5, (Y[box] - cy) / s + 0.75, GLYPHS[k % len(GLYPHS)], pen), 0, None) * s
    return d


class Panel:
    """A piece of a picture, drawn at `dens` texels a metre: colour, height in metres, roughness, metal, glow."""

    def __init__(self, h, w, dens, seed):
        self.h, self.w, self.dens, self.rng = h, w, dens, np.random.default_rng(seed)
        self.X, self.Y = (a / dens for a in grid(h, w))
        self.C = np.zeros((h, w, 3), np.float32)
        self.H, self.R, self.M, self.G = (np.zeros((h, w), np.float32) for _ in range(4))
        self.A = np.ones((h, w), np.float32)

    def noise(self, beta, lo_mm, hi_mm):
        """Noise with features between two sizes, millimetres."""
        n = max(self.h, self.w)
        span = n / self.dens * 1000
        return F.noise(self.rng, (n, n), beta, max(1, span / hi_mm), span / lo_mm)[:self.h, :self.w]

    def lay(self, k, colour=None, rough=None, metal=None):
        k = np.clip(k, 0, 1)
        if colour is not None:
            self.C += (colour - self.C) * k[..., None]
        if rough is not None:
            self.R += (rough - self.R) * k
        if metal is not None:
            self.M += (metal - self.M) * k

    def stone(self, colour, worn):
        big, mid, fine = self.noise(2.4, 12, 90), self.noise(2.2, 4, 24), self.noise(1.0, 1, 4)
        self.C[:] = colour * (1 + 0.09 * big + 0.06 * mid + 0.035 * fine)[..., None]
        self.H += 0.00032 * mid + 0.00008 * fine - worn * np.clip(-mid - 2.0, 0, 1)
        self.R[:] = 0.78 + 0.05 * fine
        return big, mid, fine

    def metal(self, colour, low, rough, k=1.0, dents=1.0):
        big, mid, fine = self.noise(2.2, 10, 80), self.noise(2.0, 3, 14), self.noise(0.6, 0.8, 3)
        c = colour * (1 + 0.05 * big + 0.05 * mid + 0.03 * fine)[..., None]
        self.lay(np.full(self.H.shape, k), c, rough + 0.06 * mid, 1.0)
        self.H += 0.00025 * dents * mid
        return big, mid, fine

    def patina(self, amount, only=None):
        """Verdigris: thickest where the work is sunk, paler where it runs."""
        a, b = self.noise(2.6, 12, 90), self.noise(1.8, 3, 25)
        sunk = np.clip((ndimage.gaussian_filter(self.H, self.dens * 0.006) - self.H) / 0.0014, -1, 1)
        k = step(-0.7, 1.1, a * 0.55 + b * 0.22 + sunk * 1.1 + amount) * 0.9
        k = k if only is None else k * only
        c = GREEN + (GREEN_PALE - GREEN) * step(0.0, 2.0, 0.8 * a + 0.5 * b)[..., None]
        self.lay(k, c * (1 + 0.06 * b)[..., None], 0.68, 0.0)

    def inlay(self, d, half, proud, colour, rough=0.28, metal=1.0):
        """A strip of metal along the line `d` metres off, `half` wide each side, standing `proud`."""
        e = 0.7 / self.dens
        k = 1 - step(half - e, half + e, d)
        self.lay(k, colour * (0.92 + 0.16 * np.clip(1 - d / half, 0, 1))[..., None], rough, metal)
        self.H = self.H * (1 - k) + (proud * np.sqrt(np.clip(1 - (d / (half * 1.25)) ** 2, 0, 1))) * k
        groove = np.exp(-((d - half * 1.35) / (half * 0.35 + e)) ** 2)
        self.H -= 0.0008 * groove
        self.C *= (1 - 0.45 * groove)[..., None]

    def light(self, d, half, sink=0.0016, halo=0.0, strength=1.0):
        """A groove along the line `d` metres off, filled with light."""
        e = 0.8 / self.dens
        k = 1 - step(half - e, half + e, d)
        core = np.exp(-(d / (half * 0.9)) ** 2)
        self.lay(k, RUNE + (hexc('#d8f5ff') - RUNE) * (0.6 * core)[..., None], 0.35, 0.0)
        self.H -= sink * k
        g = k * (0.55 + 0.45 * core)
        if halo:
            near = np.exp(-np.clip(d - half, 0, None) / halo)
            self.lay(near * (1 - k) * 0.30, RUNE * 0.55)
            g = np.maximum(g, near * 0.10)
        self.G = np.maximum(self.G, g * strength)

    def shade(self, reach=0.004, much=0.55):
        """Dirt and shade where the work is sunk under what stands round it."""
        s = np.clip((ndimage.gaussian_filter(self.H, self.dens * reach) - self.H) / 0.002, 0, 1) * (1 - np.clip(self.G * 3, 0, 1))
        self.C *= (1 - much * s)[..., None]
        self.A = np.minimum(self.A, 1 - 0.5 * s)

    def polish(self, colour, much=0.5):
        """Wear on what stands proud."""
        s = np.clip((self.H - ndimage.gaussian_filter(self.H, self.dens * 0.004)) / 0.0012, 0, 1) * self.M
        self.lay(s * much, colour)

    def normal(self):
        dy, dx = np.gradient(ndimage.gaussian_filter(self.H, 0.6) * self.dens)
        n = np.dstack([-dx, dy, np.ones_like(dx)])
        return n / np.linalg.norm(n, axis=-1, keepdims=True)


class Sheet:
    def __init__(self, h, w):
        self.h, self.w = h, w
        self.C, self.Nm = np.zeros((h, w, 3), np.float32), np.zeros((h, w, 3), np.float32)
        self.Nm[..., 2] = 1
        self.R, self.M, self.G, self.A = (np.zeros((h, w), np.float32) for _ in range(4))
        self.A[:] = 1
        self.at, self.done = {}, np.zeros((h, w), bool)

    def put(self, name, p, x, y):
        s = np.s_[y:y + p.h, x:x + p.w]
        assert not self.done[s].any() and y + p.h <= self.h and x + p.w <= self.w, name
        self.C[s], self.Nm[s], self.R[s], self.M[s], self.G[s], self.A[s] = p.C, p.normal(), p.R, p.M, p.G, p.A
        self.done[s] = True
        self.at[name] = (x, y, p.w, p.h)

    def save(self, folder, name, alpha=None):
        # The gaps take their nearest panel, so nothing bleeds in from between them.
        if not self.done.all():
            i = ndimage.distance_transform_edt(~self.done, return_distances=False, return_indices=True)
            for k in ('C', 'Nm', 'R', 'M', 'G', 'A'):
                setattr(self, k, getattr(self, k)[tuple(i)])
        one = np.ones((self.h, self.w))
        put = lambda kind, a, al=one: F.write(f'{folder}/{name}_{kind}.png', np.dstack([a, al]))
        put('albedo', self.C, one if alpha is None else alpha)
        put('normal', self.Nm * 0.5 + 0.5)
        put('orm', np.dstack([self.A, np.clip(self.R, 0.05, 1), self.M]))
        put('glow', np.dstack([self.G] * 3))

    def uv(self, name, x, y):
        """Where (x, y), in parts of the panel, lies in the sheet."""
        a, b, w, h = self.at[name]
        return ((a + 0.5 + x * (w - 1)) / self.w, (b + 0.5 + y * (h - 1)) / self.h)


# --- The stone sheet --------------------------------------------------------------------------

def slant(a, b):
    return float(np.hypot((a[0] - b[0]) * FLAT5, a[1] - b[1]))


def shaft(k):
    """One face of the foot: corner stones in mortar round a sunk panel of glowing runes framed in copper."""
    dens = 1480
    w, h = WAIST[0] * SIDE5, slant(WAIST, SHAFT)
    p = Panel(int(round(h * dens)), int(round(w * dens)), dens, 100 + k)
    t = p.Y / h                                   # 0 at the head, 1 at the foot
    half = (SHAFT[0] + (WAIST[0] - SHAFT[0]) * t) * SIDE5 / 2
    x = p.X - w / 2
    side = half - np.abs(x)                       # metres in from the face's slanting edge
    p.stone(hexc('#47433d'), 0.0010)
    # Dressed blocks in pale mortar, their courses shrinking up the foot; the panel cuts through the middle of them.
    rng = np.random.default_rng(7 + k)
    rows = np.cumsum(np.r_[0, 0.034 * 1.17 ** np.arange(9) * rng.uniform(0.9, 1.1, 9)])
    rows = np.r_[rows[rows < h - 0.03], h] / h
    wob = 0.0011 * p.noise(2.4, 15, 80)
    y = np.clip(p.Y + wob, 0, h - 1e-6)
    joint = np.min([np.abs(y - r * h) for r in rows[1:-1]], axis=0)
    course = np.searchsorted(rows, (y / h).ravel(), 'right').reshape(t.shape)
    lean = rng.uniform(0.02, 0.5, 40)[course] * np.where(course % 2, 1, -1)
    joint = np.minimum(joint, np.abs(x + wob - lean * half))
    tone = rng.uniform(0.72, 1.18, 200)[(course * 2 + (x > lean * half)) % 200]
    warm = rng.uniform(0, 1, 200)[(course * 2 + (x > lean * half)) % 200]
    p.C *= tone[..., None] * (1 + (np.array([1.10, 1.0, 0.86]) - 1) * warm[..., None])
    p.H += 0.0040 * step(0.0010, 0.0100, joint)
    mortar = 1 - step(0.0013, 0.0028, joint)
    p.lay(mortar, hexc('#857a63') * (1 + 0.07 * p.noise(1.4, 2, 10))[..., None], 0.95)
    # The panel: a tall sunk shape between copper strips, narrowing with the foot.
    top, foot = 0.052, h - 0.040
    margin = np.minimum(side - (0.013 + 0.019 * t), np.minimum(p.Y - top, foot - p.Y))
    corner = step(-0.001, 0.001, margin)
    inner = p.noise(2.0, 4, 40)
    p.C += (hexc('#1f2329') * (1 + 0.10 * inner)[..., None] - p.C) * (corner * 0.92)[..., None]
    p.R += (0.5 - p.R) * corner
    p.H = p.H * (1 - corner) + (-0.002 + 0.0003 * inner) * corner
    p.inlay(np.abs(margin), 0.0026, 0.0022, COPPER)
    p.patina(-0.2, np.exp(-np.clip(np.abs(margin) - 0.0026, 0, None) / 0.0035) * 0.8)
    p.light(np.abs(margin - 0.0066), 0.0006, halo=0.003, strength=0.6)
    # The runes, largest at the foot, a gem-like star over them.
    y, i = foot - 0.012, 0
    while True:
        tall = 0.050 * (0.45 + 0.75 * y / h)
        if y - tall < top + 0.020:
            break
        d = rune(x, p.Y, i * 3 + k * 4 + i // 3, 0.0, y - tall / 2, tall * 0.86)
        p.light(d, 0.0009 + 0.0004 * y / h, halo=0.006)
        y, i = y - tall - 0.007, i + 1
    r, a = np.hypot(x, p.Y - top - 0.014), np.arctan2(p.Y - top - 0.014, x)
    p.light(np.clip(r - 0.0022 - 0.0036 * np.abs(np.cos(2 * a)) ** 8, 0, None), 0.0009, halo=0.004)
    # The arris is worn round and pale.
    p.H -= 0.0022 * (1 - step(0, 0.006, side))
    p.lay((1 - step(0, 0.004, side)) * 0.22, hexc('#7d776a'))
    p.shade()
    return p


def plinth(k):
    dens = 1480
    w, h = PLINTH[0] * SIDE5, SHOULDER[1] - PLINTH[1]
    p = Panel(int(round(h * dens)), int(round(w * dens)), dens, 140 + k)
    p.stone(hexc('#413d38'), 0.0012)
    x = p.X - w / 2
    # A copper key pattern between two lines, let into the stone.
    q = 0.0216
    u, v = (x / q) % 1 * q, p.Y - h / 2
    key = strokes(u, v, [[(0, .009), (.0036, .009), (.0036, -.009), (.018, -.009), (.018, .004), (.0108, .004), (.0108, -.002)],
                         [(.018, .009), (.0216, .009)]])
    k_in = step(0.004, 0.0045, w / 2 - np.abs(x))
    p.inlay(np.where(k_in > 0.5, np.minimum(key, np.abs(np.abs(v) - 0.0155)), 1.0), 0.0013, 0.0008, COPPER)
    p.patina(-0.2, 1 - step(0.0013, 0.004, np.minimum(key, np.abs(np.abs(v) - 0.0155))))
    p.H -= 0.002 * (1 - step(0, 0.005, np.minimum(p.Y, w / 2 - np.abs(x))))
    p.shade()
    return p


def plain(h, w, dens, seed, colour):
    p = Panel(h, w, dens, seed)
    p.stone(colour, 0.0014)
    p.shade()
    return p


def neck(k):
    """A face of the neck: sandstone with a reeded edge, a vine of light climbing its middle."""
    dens = 1780
    w, h = BAND[2][0] * SIDE5, slant(BAND[2], NECK)
    p = Panel(int(round(h * dens)), int(round(w * dens)), dens, 160 + k)
    p.stone(hexc('#6a5a3e'), 0.0007)
    x = p.X - w / 2
    side = w / 2 - np.abs(x)
    p.H += 0.0016 * np.clip(1 - ((side - 0.006) / 0.004) ** 2, 0, 1) ** 0.5
    p.H -= 0.0012 * step(0.011, 0.0125, side)
    turn = 2 * np.pi * 3 / h
    amp = 0.0085
    for s in (1, -1):
        c = s * amp * np.sin(p.Y * turn)
        d = np.abs(x - c) / np.sqrt(1 + (amp * turn * np.cos(p.Y * turn)) ** 2)
        if s > 0:
            p.light(d, 0.0009, halo=0.0035, strength=0.7)
        else:
            over = np.abs(np.sin(p.Y * turn)) > 0.3
            p.inlay(np.where(over, d, 1.0), 0.0014, 0.0010, COPPER)
    p.shade()
    return p


def stone_sheet():
    s = Sheet(N, N)
    x = 2
    for k in range(3):
        p = shaft(k)
        s.put(f'shaft{k}', p, x, 2)
        x += p.w + 6
    y = 2 + p.h + 6
    x = 2
    for k in range(5):
        p = neck(k)
        s.put(f'neck{k}', p, x, y)
        x += p.w + 5
    for k in range(2):
        p = plinth(k)
        s.put(f'plinth{k}', p, x, y)
        y += p.h + 6
    wide = N - x - 2
    s.put('chamfer', plain(40, wide, 1480, 170, hexc('#4b4740')), x, y)
    s.put('buried', plain(N - y - 48, wide, 700, 171, hexc('#3d3a35')), x, y + 46)
    return s


# --- The metal sheet --------------------------------------------------------------------------

def dragon(p, turn, X, Y):
    """A dragon coiled into its half of the medallion: its body a tapering curl with scales, a crest, and a head."""
    c, s = np.cos(turn), np.sin(turn)
    x, y = X * c + Y * s, -X * s + Y * c
    # Its spine: from a tail that sweeps under the other, round its half and in to the head at the middle of the coil.
    t = np.linspace(0, 1, 420)
    ang = np.radians(-150 + 560 * t)
    r = 0.0600 - 0.0400 * step(0.12, 1.0, t) + 0.052 * (1 - step(0.0, 0.34, t))
    px, py = r * np.cos(ang) * 1.10, 0.0655 + r * np.sin(ang) * 0.90
    wide = 0.0018 + 0.0092 * np.sin(np.pi * np.clip(t * 0.78 + 0.02, 0, 1)) ** 0.9
    best, along, off = np.full(x.shape, 9.0, np.float32), np.zeros(x.shape, np.float32), np.zeros(x.shape, np.float32)
    run = np.r_[0, np.cumsum(np.hypot(np.diff(px), np.diff(py)))]
    tx, ty = np.gradient(px), np.gradient(py)
    ln = np.hypot(tx, ty)
    for i in range(len(t)):
        dx, dy = x - px[i], y - py[i]
        d = np.hypot(dx, dy) / wide[i]
        m = d < best
        best = np.where(m, d, best)
        along = np.where(m, run[i] + (dx * tx[i] + dy * ty[i]) / ln[i], along)
        off = np.where(m, (dx * ty[i] - dy * tx[i]) / ln[i] / wide[i], off)
    body = 1 - step(0.92, 1.04, best)
    dome = np.sqrt(np.clip(1 - best ** 2, 0, 1))
    # Scales in staggered rows, a smooth belly along the inner side.
    row = np.floor(off * 3.0)
    u = (along / 0.0085 + 0.5 * (row % 2)) % 1 - 0.5
    v = off * 3.0 - row - 0.5
    scale = np.clip(1 - np.hypot(u * 1.5 + 0.35, v * 1.2), 0, 1)
    belly = step(0.35, 0.5, -off)
    scale = scale * (1 - belly) + belly * (0.5 + 0.5 * np.cos(along / 0.0055 * 2 * np.pi)) * 0.5
    H = (0.0048 * dome + 0.0012 * scale) * body
    # A crest of spines down its back.
    q = (along / 0.0115) % 1
    crest = (off > 0.8) * (1 - step(0.0, 0.12, best - 1.0 - 0.5 * (1 - q) * (along > 0.02))) * (along < run[-1] - 0.02)
    H = np.maximum(H, 0.0026 * crest)
    # The head at the curl's inner end: a wedge with a brow, an eye that glows, two horns and a whisker.
    hx, hy = px[-1], py[-1]
    a = np.arctan2(ty[-1], tx[-1])
    fx, fy = (x - hx) * np.cos(a) + (y - hy) * np.sin(a), -(x - hx) * np.sin(a) + (y - hy) * np.cos(a)
    poly = [(-.012, -.009), (-.002, -.014), (.012, -.011), (.024, -.0065), (.033, -.006), (.034, .001), (.022, .0035),
            (.032, .0065), (.026, .0095), (.012, .0095), (-.004, .012), (-.012, .009)]
    d = F.polysdf(fx, fy, poly)
    head = 1 - step(-0.0004, 0.0008, d)
    H = np.maximum(H, head * 0.0062 * np.sqrt(np.clip(-d / 0.0085, 0.06, 1)))
    horns = strokes(fx, fy, [[(-.002, -.011), (-.016, -.019), (-.029, -.018)], [(.004, -.012), (-.006, -.024), (-.018, -.029)],
                             [(.027, .004), (.040, .012), (.036, .022)]])
    H = np.maximum(H, 0.0034 * np.sqrt(np.clip(1 - (horns / 0.0022) ** 2, 0, 1)))
    eye = np.hypot(fx - 0.012, (fy + 0.0045) * 1.3)
    return H, eye


def medallion():
    """The dish's top: verdigris copper, a ring of runes, a ring of light and two gold dragons coiled about each other."""
    dens = 1215
    R = TOP[1][0]
    side = int(2 * R * dens) + 4
    p = Panel(side, side, dens, 200)
    X, Y = p.X - side / dens / 2, p.Y - side / dens / 2
    r, a = np.hypot(X, Y), np.arctan2(Y, X)
    p.metal(COPPER, COPPER_LOW, 0.38)
    # Five rays out to the corners of the dish, laid over concentric fluting.
    ray = np.abs(((a + np.pi / 2) / (2 * np.pi / 5) + 0.5) % 1 - 0.5) * 2 * np.pi / 5 * r
    out = r > 0.190
    p.H += np.where(out, 0.0006 * np.cos(r / 0.0105 * 2 * np.pi), 0)
    p.H -= 0.0025 * ((r > 0.147) & (r < 0.190))
    p.patina(0.55)
    leaf = np.clip(1 - ray / (0.013 * np.clip((0.255 - r) / 0.06, 0.05, 1)), 0, 1) * step(0.192, 0.196, r)
    k = step(0, 0.12, leaf)
    p.lay(k, GOLD * (0.85 + 0.2 * leaf)[..., None], 0.27, 1.0)
    p.H = p.H * (1 - k) + 0.0034 * np.sqrt(leaf) * k
    # The runes' ring, sunk, dark.
    ring = step(0.1475, 0.149, r) * (1 - step(0.1875, 0.189, r))
    p.lay(ring * 0.85, hexc('#1c2a2c') * (1 + 0.1 * p.noise(1.5, 2, 20))[..., None], 0.5, 0.2)
    count = 20
    n = np.round(a / (2 * np.pi / count)).astype(int) % count
    for i in range(count):
        q = 2 * np.pi * i / count
        lx, ly = -X * np.sin(q) + Y * np.cos(q), -(X * np.cos(q) + Y * np.sin(q))
        near = (np.abs(lx) < 0.022) & (np.abs(ly + 0.168) < 0.022)
        d = np.full(r.shape, 1.0, np.float32)
        d[near] = rune(lx[near][None], ly[near][None], i * 7 + 2, 0.0, -0.168, 0.029)[0]
        p.light(d, 0.0009, halo=0.005)
    for at, w in ((0.1905, 0.0028), (0.1455, 0.0028)):
        p.inlay(np.abs(r - at), w, 0.0030, GOLD)
    # The well the dragons lie in, dark, a ring of light at its edge.
    well = 1 - step(0.139, 0.141, r)
    p.lay(well, hexc('#16302f') * (1 + 0.16 * p.noise(1.6, 2, 24))[..., None], 0.45, 0.35)
    p.H = p.H * (1 - well) - 0.004 * well
    p.light(np.abs(r - 0.1345), 0.0014, halo=0.009)
    for turn in (0.0, np.pi):
        H, eye = dragon(p, turn + 0.35, X, Y)
        k = step(0.0002, 0.0009, H)
        shine = np.clip(H / 0.006, 0, 1)
        p.C *= (1 - 0.5 * step(0, 1, ndimage.gaussian_filter(k, 5)) * (1 - k))[..., None]
        p.lay(k, GOLD_LOW + (GOLD - GOLD_LOW) * np.clip(0.35 + 0.8 * shine, 0, 1)[..., None], 0.27, 1.0)
        p.H = np.maximum(p.H * (1 - k), -0.004 + H * 1.25) * k + p.H * (1 - k)
        p.light(eye, 0.0022, sink=0.0, halo=0.003)
    # A pearl of light between them.
    pearl = np.hypot(X, Y)
    p.light(np.clip(pearl - 0.0045, 0, None), 0.0012, sink=0.0, halo=0.010)
    p.shade(0.004, 0.6)
    p.polish(hexc('#dcb86f'), 0.5)
    return p


def under():
    """The dish's underside: petals beaten up out of the copper, veined with light at their roots."""
    dens = 1170
    w0, w1, h = UNDER[1][0] * SIDE5, UNDER[0][0] * SIDE5, slant(*UNDER)
    p = Panel(int(round(h * dens)), int(round(w0 * dens)), dens, 220)
    t = p.Y / h                                   # 0 at the rim, 1 at the collar
    x = (p.X - w0 / 2) / ((w0 + (w1 - w0) * t) / 2)
    p.metal(COPPER, COPPER_LOW, 0.4)
    u = (x * 2.5 + 0.5) % 1 - 0.5
    edge = 0.46 * np.sqrt(np.clip(1 - (np.clip(0.42 - t, 0, 1) / 0.36) ** 2, 0, 1)) - np.abs(u)
    d = edge * w0 / 5
    k = step(0, 0.004, d)
    p.H += 0.0045 * k * np.sqrt(np.clip(edge / 0.46, 0, 1)) - 0.0012 * np.exp(-(u / 0.035) ** 2) * k
    p.inlay(np.abs(d - 0.001) + (t < 0.05), 0.0011, 0.0046, GOLD)
    p.patina(0.65)
    vein = np.abs(u) * w0 / 5 + np.clip(0.30 - t, 0, 1) * 0.2 + np.clip(t - 0.93, 0, 1) * 0.2
    p.light(vein, 0.0008, halo=0.005, strength=0.6)
    p.shade()
    p.polish(hexc('#b07a4c'))
    return p


def rim(k):
    """The dish's edge: an iron band between gold beads, runes of light along it between rivets."""
    w, h = RIM[0][0] * SIDE5, RIM[1][1] - RIM[0][1]
    dens = 384 / w
    p = Panel(int(round(h * dens)), 384, dens, 240 + k)
    p.metal(hexc('#5b5a57'), IRON_LOW, 0.42)
    v = p.Y - h / 2
    x = p.X - w / 2
    q = w / 8
    for i in range(8):
        cx = (i - 3.5) * q
        p.light(rune(x, v, i * 3 + k * 5, cx, 0.0, 0.021), 0.0008, halo=0.004)
    u = np.abs(((x / q + 0.5) % 1) - 0.5) * q
    stud = np.hypot(np.where(np.abs(x) > w / 2 - 0.004, 1.0, u), v)
    dome = np.sqrt(np.clip(1 - (stud / 0.0036) ** 2, 0, 1))
    p.lay(step(0, 0.2, dome), GOLD, 0.25, 1.0)
    p.H += 0.0026 * dome
    p.inlay(np.abs(np.abs(v) - 0.0165), 0.0021, 0.0020, GOLD)
    p.shade()
    p.polish(hexc('#d9b873'))
    return p


def collar(k):
    """A face of the collar: dark iron, a gold lozenge frame round where its gem stands, studs at the corners."""
    dens = 1250
    w, h = COLLAR[0] * SIDE5, COLLAR[1] - FLARE[1][1]
    p = Panel(int(round(h * dens)), int(round(w * dens)), dens, 260 + k)
    p.metal(hexc('#514f4c'), IRON_LOW, 0.45)
    x, y = p.X - w / 2, p.Y - h / 2
    side = np.minimum(w / 2 - np.abs(x), h / 2 - np.abs(y))
    p.H += 0.0024 * (1 - step(0.007, 0.010, side))
    p.inlay(np.abs(side - 0.0085), 0.0015, 0.0028, GOLD)
    d = np.abs(x) / 0.034 + np.abs(y) / 0.046
    p.inlay(np.abs(d - 0.92) * 0.027, 0.0024, 0.0036, GOLD)
    # Four leaves springing from the frame, chased into the iron.
    a, r = np.arctan2(y, x), np.hypot(x, y)
    leaf = 0.046 + 0.010 * np.abs(np.cos(2 * a + np.pi / 2)) - r
    vine = np.minimum(np.abs(leaf), np.abs(np.abs(x) - np.abs(y) * 0.85) + np.clip(0.030 - r, 0, 1) + np.clip(r - 0.052, 0, 1))
    p.inlay(np.where(d > 1.05, vine, 1.0), 0.0010, 0.0016, GOLD * 0.9)
    p.light(np.abs(d - 1.12) * 0.027, 0.0006, halo=0.003, strength=0.6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            stud = np.hypot(x - sx * (w / 2 - 0.021), y - sy * (h / 2 - 0.021))
            dome = np.sqrt(np.clip(1 - (stud / 0.0055) ** 2, 0, 1))
            p.lay(step(0, 0.2, dome), GOLD, 0.25, 1.0)
            p.H += 0.0030 * dome
            curl = np.abs(np.hypot(x - sx * (w / 2 - 0.021), y - sy * (h / 2 - 0.021)) - 0.0095)
            p.inlay(curl, 0.0008, 0.0012, COPPER)
    p.patina(-0.75)
    p.shade()
    p.polish(hexc('#d9b873'))
    return p


def beads(h, w, dens, seed, colour, low, size, green=None):
    """A strip of metal with a row of beads between two edges."""
    p = Panel(h, w, dens, seed)
    p.metal(colour, low, 0.3)
    tall = h / dens
    u = ((p.X / size) % 1 - 0.5) * size
    v = p.Y - tall / 2
    dome = np.sqrt(np.clip(1 - np.hypot(u, v) ** 2 / (size * 0.44) ** 2, 0, 1))
    p.H += size * 0.18 * dome + 0.0012 * step(0, 0.002, np.abs(v) - tall * 0.36)
    if green is not None:
        p.patina(green)
    p.shade(much=0.65)
    p.polish(hexc('#dcb86f'), 0.4)
    return p


def hoop(k, height):
    """The outer face of a ring round the globe, unrolled: a graduated scale, its long marks lit."""
    inner, outer, wide = RINGS[k]
    dens = N / (2 * np.pi * outer)
    # Drawn taller than it is, for its marks to keep their texels: `s` metres for each metre up it.
    s = height / (wide * dens)
    p = Panel(height, N, dens, 300 + len(k))
    p.metal(GOLD, GOLD_LOW, 0.27, dents=0.4)
    v = p.Y / s - wide / 2
    e = 2 * np.pi * outer
    fine = np.abs((p.X / e * 72 + 0.5) % 1 - 0.5) * e / 72
    long = np.abs((p.X / e * 12 + 0.5) % 1 - 0.5) * e / 12
    p.inlay(np.abs(np.abs(v) - wide * 0.46), wide * 0.05, 0.0010, GOLD)
    groove = (1 - step(0.0007, 0.0014, fine)) * (v > wide * 0.10) * (v < wide * 0.38)
    p.C *= (1 - 0.75 * groove)[..., None]
    p.H -= 0.0006 * groove
    p.light(np.maximum(long, (np.abs(v) - wide * 0.34) * 1.0), 0.0017, halo=0.0)
    p.light(np.abs(v + wide * 0.10) , wide * 0.045, sink=0.0004, strength=0.8)
    p.shade(much=0.4)
    return p


def gem():
    """A cut gem's facet, from its girdle at the foot up to its point: dark at the edges, lit from within."""
    n = 96
    p = Panel(n, n, n / 0.06, 340)
    x, y = p.X / 0.06, p.Y / 0.06                 # y 0 at the girdle, 1 at the point
    edge = np.minimum(np.minimum(y, (x - 0.5 * y) * 0.9), (1 - 0.5 * y - x) * 0.9)
    table = step(0.0, 0.05, edge) * (0.35 + 0.65 * step(0.1, 0.95, y))
    streak = np.clip(p.noise(2.0, 6, 40), -1, 2) * 0.10
    p.C[:] = hexc('#0e4f8f') + (hexc('#79d6ff') - hexc('#0e4f8f')) * np.clip(table + streak, 0, 1)[..., None]
    p.R[:] = 0.08
    p.G[:] = np.clip(0.10 + 0.55 * table + streak, 0, 1)
    return p


def metal_sheet():
    s = Sheet(N, N)
    m = medallion()
    s.put('medallion', m, 2, 2)
    x = m.w + 8
    wide = N - x - 2
    y = 2
    def down(name, p):
        nonlocal y
        s.put(name, p, x, y)
        y += p.h + 5
    down('under', under())
    for k in range(3):
        down(f'rim{k}', rim(k))
    down('lip', beads(26, wide, 1150, 280, GOLD, GOLD_LOW, 0.012))
    for k in range(2):
        p = collar(k)
        s.put(f'collar{k}', p, x + k * (p.w + 6), y)
    y += p.h + 5
    down('flare', beads(70, wide, 1250, 281, COPPER, COPPER_LOW, 0.016, 0.15))
    y = m.h + 8
    for k in RINGS:
        s.put(k, hoop(k, 48), 0, y)
        y += 53
    s.put('gold', beads(24, N, 860, 282, GOLD, GOLD_LOW, 0.0065), 0, y)
    y += 29
    s.put('band', beads(44, N, 1500, 283, GOLD, GOLD_LOW, 0.0135, -0.9), 0, y)
    y += 49
    s.put('gem', gem(), 2, y)
    return s


# --- The globe and the runes ------------------------------------------------------------------

# Its lands as measured from the game's globe: outlines on the half each faces, across and up, in parts of the radius.
LANDS = {
    'front': [
        [(-1.06, 1.03), (-.22, 1.03), (-.21, .88), (-.27, .86), (-.35, .92), (-.40, .80), (-.30, .78), (-.21,
         .79), (-.20, .76), (-.27, .68), (-.39, .65), (-.43, .61), (-.33, .59), (-.26, .62), (-.21, .61),
         (-.09, .48), (-.06, .40), (-.07, .32), (-.15, .25), (-.16, .22), (-.04, .17), (.05, .18), (.08, .13),
         (.08, .09), (.03, 0), (.08, -.11), (.06, -.26), (.04, -.30), (-.03, -.37), (-.09, -.42), (-.10,
         -.53), (-.13, -.56), (-.23, -.59), (-.28, -.66), (-.39, -.63), (-.52, -.65), (-.56, -.60), (-.57,
         -.47), (-.71, -.47), (-.75, -.50), (-.75, -.59), (-.82, -.66), (-.95, -.75), (-1.06, -.75), (-1.06,
         -.42), (-.95, -.41), (-.88, -.37), (-.89, -.32), (-1.06, -.32)],
        [(.41, 1.03), (.55, 1.03), (.55, .97), (.50, .86), (.50, .80), (.56, .74), (.60, .57), (.66, .44),
         (.78, .33), (.84, .22), (.84, .09), (.90, -.05), (.89, -.08), (.83, -.03), (.79, -.05), (.80, -.16),
         (.73, -.26), (.73, -.36), (.68, -.43), (.64, -.44), (.63, -.37), (.54, -.35), (.44, -.44), (.38,
         -.49), (.34, -.50), (.30, -.45), (.20, -.39), (.21, -.35), (.40, -.28), (.43, -.21), (.36, -.07),
         (.23, -.01), (.24, .06), (.28, .12), (.28, .16), (.22, .22), (.12, .26), (.25, .43), (.25, .48),
         (.20, .60), (.23, .65), (.25, .73), (.30, .80), (.39, .86)],
        [(.88, -.18), (.90, -.19), (.91, -.24), (.98, -.31), (1.06, -.32), (1.06, -.41), (1.03, -.41), (.95,
         -.40), (.86, -.31), (.84, -.24)]],
    'back': [
        [(-1.06, 1.03), (-.28, 1.03), (-.28, .96), (-.25, .92), (-.21, .90), (-.05, .90), (-.02, .89), (.02,
         .81), (-.07, .77), (-.17, .68), (-.15, .58), (-.18, .56), (-.24, .57), (-.25, .49), (-.28, .45),
         (-.38, .44), (-.43, .40), (-.43, .31), (-.48, .26), (-.55, .16), (-.67, .15), (-.71, .11), (-.75,
         -.06), (-.80, -.16), (-.83, -.25), (-.89, -.28), (-.93, -.22), (-1.06, -.22)],
        [(.20, 1.03), (.41, 1.03), (.41, .86), (.45, .81), (.44, .79), (.39, .78), (.22, .88), (.20, .90)],
        [(.94, 1.03), (1.06, 1.03), (1.06, .50), (.98, .49), (.88, .43), (.81, .46), (.79, .52), (.72, .56),
         (.66, .63), (.66, .67), (.93, .94)],
        [(-.21, .31), (-.18, .31), (-.16, .28), (-.12, .15), (-.14, .07), (-.20, 0), (-.29, -.03), (-.34,
         -.02), (-.41, .01), (-.43, .06), (-.33, .20)],
        [(.21, -.38), (.26, -.39), (.33, -.48), (.34, -.57), (.29, -.63), (.23, -.62), (.17, -.57), (.19,
         -.42)],
        [(.38, -.67), (.42, -.71), (.36, -.79), (.37, -.86), (.32, -.91), (.32, -1.10), (.18, -1.10), (.13,
         -1.10), (.14, -.91)],
        [(.01, -.82), (.05, -.82), (.07, -.86), (.07, -1.10), (-.07, -1.10), (-.12, -1.10), (-.12, -.94),
         (-.11, -.91), (-.04, -.89)]],
}
# Where the lands are dry (middle and reach) and the lines their high ground follows.
DRY = {'front': [(-.46, .38, .44, .28), (-.58, .70, .42, .12), (.36, -.40, .20, .09)], 'back': [(-.26, .13, .16, .20), (-.78, .16, .26, .34)]}
HIGH = {'front': [[(-.86, .13), (-.58, -.05), (-.30, -.28)], [(.74, .20), (.52, -.01), (.55, -.30)], [(.42, .72), (.46, .55)]],
        'back': [[(-.84, .34), (-.61, .46), (-.34, .65), (-.30, .46)], [(-.18, .26), (-.17, .10)]]}


def globe_sheet():
    h, w = 512, 1024
    p = Panel(h, w, w / (2 * np.pi * GLOBE[1]), 400)
    lon, lat = ((p.X * p.dens / w) - 0.5) * 2 * np.pi, (0.5 - p.Y * p.dens / h) * np.pi
    rng = p.rng
    n = lambda beta, lo, hi: F.noise(rng, (h, w), beta, lo, hi)
    wx, wy = 0.007 * n(1.2, 20, 200), 0.007 * n(1.2, 20, 200)
    coastal = n(2.2, 3, 90)
    land, dry, high = np.full((h, w), 9.0, np.float32), np.full((h, w), -1.0, np.float32), np.full((h, w), 9.0, np.float32)
    lands = lambda part, x, y: np.minimum.reduce([F.polysdf(x, y, q) for q in LANDS[part]])
    for part, other, off in (('front', 'back', 0.0), ('back', 'front', np.pi)):
        q = (lon - off + np.pi) % (2 * np.pi) - np.pi
        half = np.abs(q) <= np.pi / 2
        x, y = np.sin(q) * np.cos(lat) + wx, np.sin(lat) + wy
        # The game's halves disagree where they meet, so a land cut off there gets a coast of its own.
        edge = (np.pi / 2 - np.abs(q)) * np.cos(lat)
        met = lands(other, -np.sign(q) * np.cos(lat), np.sin(lat))
        d = np.maximum(lands(part, x, y), np.minimum(0.09 + 0.06 * coastal - edge, met))
        land = np.where(half, d, land)
        for cx, cy, rx, ry in DRY[part]:
            dry = np.where(half, np.maximum(dry, 1 - np.hypot((x - cx) / rx, (y - cy) / ry)), dry)
        for line in HIGH[part]:
            for u, v in zip(line, line[1:]):
                high = np.where(half, np.minimum(high, F.segdist(x, y, u, v)), high)
    ice = np.abs(lat) - np.radians(80) + 0.05 * n(1.8, 4, 60)
    k = 1 - step(-0.008, 0.008, land)
    rise = np.clip(-land / 0.25, 0, 1)
    ridge = np.exp(-(high / 0.10) ** 2) * step(-0.9, 0.9, n(1.8, 10, 90)) * step(0.02, 0.2, rise)
    dry = step(-0.35, 0.45, dry + 0.22 * n(2.0, 5, 60))
    # The sea, deep blue with currents and paler shoals.
    flow = n(2.4, 3, 60)
    shoal = np.exp(-np.clip(land, 0, None) / 0.045)
    sea = hexc('#0d1184') + (hexc('#2430b8') - hexc('#0d1184')) * np.clip(0.35 + 0.3 * flow, 0, 1)[..., None]
    sea = sea + (hexc('#3fa4e8') - sea) * (0.40 * shoal)[..., None]
    p.C[:] = sea
    ground = hexc('#3f6420') + (hexc('#b39a35') - hexc('#3f6420')) * dry[..., None]
    ground = ground * (0.9 + 0.12 * n(1.2, 10, 200))[..., None]
    ground = ground + (hexc('#efe9d8') - ground) * (0.6 * ridge)[..., None]
    p.lay(k, ground)
    p.lay(step(-0.02, 0.04, ice), hexc('#eaf4ff'))
    p.H = (0.0016 * k * (0.45 + 0.5 * rise) + 0.0022 * ridge * k + 0.0002 * n(1.0, 40, 250)).astype(np.float32)
    p.R[:] = 0.22 + 0.45 * k
    # Its light: the sea softly, the coasts and a graticule bright.
    # Full texels are drawn well past white, so the whole stays low and keeps its colours.
    glow = 0.24 + 0.07 * flow + 0.08 * shoal
    glow = glow * (1 - k) + k * (0.26 + 0.12 * ridge)
    glow = np.maximum(glow, step(-0.02, 0.04, ice) * 0.30)
    coast = np.exp(-(land / 0.0085) ** 2)
    p.lay(coast * 0.8, hexc('#9fe9ff'))
    glow = np.maximum(glow, coast * 0.72)
    m = lambda v, gap: np.abs((np.degrees(v) / gap + 0.5) % 1 - 0.5) * np.radians(gap)
    line = np.minimum(np.where(np.abs(lat) < np.radians(74), m(lon, 30) * np.cos(lat), 1.0), m(lat, 30))
    line = np.exp(-(line / 0.0065) ** 2)
    p.lay(line * 0.65, hexc('#8fdcff'))
    glow = np.maximum(glow, line * 0.62)
    p.G[:] = np.clip(glow, 0, 1)
    s = Sheet(h, w)
    s.put('globe', p, 0, 0)
    return s


def runes_sheet():
    """Half the circle of runes, repeating: loose glyphs of light."""
    h, w = 128, 1024
    high = RUNES[2] - RUNES[1]
    p = Panel(h, w, w / (np.pi * RUNES[0]), 420)
    x, y = p.X * p.dens / w, p.Y * p.dens / h * high
    x = x * np.pi * RUNES[0]
    count = 9
    q = np.pi * RUNES[0] / count
    d = np.full((h, w), 1.0, np.float32)
    for i in range(count):
        d = np.minimum(d, rune(x, y, i * 7 + 1, (i + 0.5) * q, high / 2, 0.062) - 0.0010)
    p.C[:] = RUNE + (hexc('#f0fbff') - RUNE) * np.clip(-d / 0.0013, 0, 1)[..., None]
    p.R[:] = 0.5
    p.G[:] = 1.0
    alpha = np.clip(0.5 - d * p.dens / 3, 0, 1)
    s = Sheet(h, w)
    s.put('runes', p, 0, 0)
    return s, alpha


# --- The moons --------------------------------------------------------------------------------

# The game's picture of each, and its files in the pack's sky/: Alb'arel with its clouds, and Rez'arel.
MOONS = {'albarel': '0x05001A6D', 'rezarel': '0x05001A6C'}
MOON_SIDE, MOON_FILL = 512, 0.97   # a card's texels, and the share of it the moon is across
MOON_SUN = np.array([0.72, 0.22, 0.66]) / np.linalg.norm([0.72, 0.22, 0.66])   # right, up and toward the eye


def picture(path):
    size = subprocess.run(['magick', 'identify', '-format', '%w %h', path], capture_output=True, check=True).stdout.split()
    raw = subprocess.run(['magick', path, '-depth', '8', 'rgba:-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(int(size[1]), int(size[0]), 4).astype(np.float32) / 255


def moon_card(pack, name):
    """The moon `name` as a ball seen from Dereth, lit from the right with its own lights on its night side."""
    fine = MOON_SIDE * 3
    x, y = grid(fine, fine)
    x, y = (x / fine * 2 - 1) / MOON_FILL, (1 - y / fine * 2) / MOON_FILL
    r = np.hypot(x, y)
    bx, by = x / np.maximum(r, 1), y / np.maximum(r, 1)
    z = np.sqrt(np.clip(1 - bx * bx - by * by, 0, 1))
    n = np.stack([bx, by, z], -1)
    lon, lat = np.arctan2(bx, z), np.arcsin(np.clip(by, -1, 1))

    def seen(v):
        h, w = v.shape[:2]
        at = [(0.5 - lat / np.pi) * h - 0.5, (lon / (2 * np.pi) + 0.5) * w - 0.5]
        return ndimage.map_coordinates(v, at, order=1, mode='grid-wrap')
    sky = lambda part: picture(os.path.join(pack, 'sky', f'{name}_{part}.png'))
    ground = sky('surface')
    high = ndimage.gaussian_filter(ground[..., 3], 1.5, mode='wrap')
    texel = 2 * np.pi / high.shape[1]
    up, across = np.gradient(high)
    sx = seen(across) / texel / np.maximum(np.cos(lat), 0.05)
    sy = -seen(up) / texel
    east = np.stack([np.cos(lon), 0 * lon, -np.sin(lon)], -1)
    north = np.stack([-np.sin(lat) * np.sin(lon), np.cos(lat), -np.sin(lat) * np.cos(lon)], -1)
    bent = n - (0.05 * step(0, 0.3, z))[..., None] * (east * sx[..., None] + north * sy[..., None])
    bent /= np.linalg.norm(bent, axis=-1, keepdims=True)
    linear = lambda im: np.stack([seen(im[..., k] ** 2.2) for k in range(3)], -1)

    def lit(m):
        matte = np.clip(m @ MOON_SUN, 0, None)
        dust = 2 * matte / (matte + np.maximum(m[..., 2], 0.05)) * step(0, 0.15, matte)
        return 0.5 * (dust + matte)
    day = lit(bent) * step(-0.04, 0.08, n @ MOON_SUN)
    c = linear(ground) * (day * 1.25 + 0.012)[..., None]
    if os.path.exists(os.path.join(pack, 'sky', f'{name}_clouds.png')):
        clouds = sky('clouds')
        cover = seen(clouds[..., 3])[..., None]
        c = c * (1 - 0.5 * cover) * (1 - cover) + linear(clouds) * (lit(n) * 1.1 + 0.01)[..., None] * cover
    # Spread a little, so a lamp still shows on so small a card.
    lamps = ndimage.gaussian_filter(sky('lights')[..., :3], (2, 2, 0), mode='wrap')
    c = c + 5 * linear(lamps) * (1 - step(0, 0.25, day))[..., None]
    c = np.clip(c, 0, 1) ** (1 / 2.2)
    a = np.clip((1 - r) * fine / 2 * MOON_FILL / 3 + 0.5, 0, 1)
    half = lambda v: v.reshape(MOON_SIDE, 3, MOON_SIDE, 3, -1).mean((1, 3))
    return np.concatenate([half(c), half(a[..., None])], -1)


def moons(pack, out):
    for name in MOONS:
        px = (np.clip(moon_card(pack, name), 0, 1) * 255 + 0.5).astype(np.uint8)
        subprocess.run(['magick', '-size', f'{MOON_SIDE}x{MOON_SIDE}', '-depth', '8', 'rgba:-', '-strip',
                        os.path.join(out, f'{name}.png')], input=px.tobytes(), check=True)


# --- The model --------------------------------------------------------------------------------

def corner(j, r, z):
    a = 2 * np.pi * j / 5 - np.pi / 2
    return np.array([r * np.cos(a), r * np.sin(a), z])


def lathe(mesh, sheet, mat, a, b, name, true=False):
    """The five faces between two of the stand's rings, the lower `a`; `name(j)` is each one's panel. `true` keeps a
    tapering face's picture unstretched, laid by its wider end; else it is stretched to the panel."""
    wide = max(a[0], b[0])
    for j in range(5):
        lo, hi = corner(j, *a), corner(j, *b)
        lo2, hi2 = corner(j + 1, *a), corner(j + 1, *b)
        fa, fb = (a[0] / wide, b[0] / wide) if true else (1.0, 1.0)
        pts, uvs = [lo, lo2, hi2, hi], [(0.5 - fa / 2, 1), (0.5 + fa / 2, 1), (0.5 + fb / 2, 0), (0.5 - fb / 2, 0)]
        if a[0] == 0:
            pts, uvs = pts[1:], [(0.5, 1), uvs[2], uvs[3]]
        n = F.newell(np.array(pts))
        mesh.face(mat, pts, n, [sheet.uv(name(j), *q) for q in uvs])


def under_dish(mesh, sheet):
    """The dish's underside, its panel drawn with the rim at the head."""
    a, b = UNDER
    for j in range(5):
        pts = [corner(j, *a), corner(j + 1, *a), corner(j + 1, *b), corner(j, *b)]
        f = a[0] / b[0] / 2
        uv = [(0.5 - f, 1), (0.5 + f, 1), (1, 0), (0, 0)]
        mesh.face('metal', pts, F.newell(np.array(pts)), [sheet.uv('under', *q) for q in uv])


def smooth(mesh, mat, P, Nn, UV, quads):
    idx = np.array([t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))])
    # Triangles with no area (a pole's) are left out.
    e = np.linalg.norm(np.cross(P[idx[:, 1]] - P[idx[:, 0]], P[idx[:, 2]] - P[idx[:, 0]]), axis=1)
    idx = idx[e > 1e-9].ravel()
    mesh.add(mat, P[idx], Nn[idx], UV[idx])


def about(axis, a):
    """A turn of `a` radians about the x, y or z axis (0, 1, 2)."""
    c, s, m = np.cos(a), np.sin(a), np.eye(3)
    i, j = (axis + 1) % 3, (axis + 2) % 3
    m[i, i], m[j, j], m[j, i], m[i, j] = c, c, s, -s
    return m


def pose(t):
    """Each moving piece's turn, height and size `t` seconds after the marker wakes: at rest up to 0, and hanging from
    WAKE, where the turning starts from none."""
    t = max(t, 0.0)
    turned = t - WAKE if t > WAKE else max(t - 1.2, 0.0) ** 2 / 3.6 - 0.9
    lift = lambda a, k: REST[k] + (GLOBE[0] - REST[k]) * float(step(a, 2.2, t)) + bob
    bob = BOB[0] * (1 - np.cos(2 * np.pi * max(t - WAKE, 0.0) / BOB[1])) / 2
    spin = about(2, 2 * np.pi * turned / TURN['rings'])
    lean = float(step(1.7, WAKE, t))
    leant = spin @ about(1, TILT * lean)
    return {'globe': (about(2, 2 * np.pi * turned / TURN['globe']), lift(0.2, 'globe'), 1.0),
            'equator': (leant, lift(0.35, 'equator'), 1.0),
            'meridian': (leant @ about(0, np.pi / 2 * (1 - lean)), lift(0.35, 'meridian'), 1.0),
            'runes': (np.eye(3), RUNES[1], max(float(step(1.2, 2.4, t)), 0.05))}


def globe(mesh, long, high):
    r = GLOBE[1]
    i, j = np.meshgrid(np.arange(long + 1), np.arange(high + 1))
    lon, lat = (i / long - 0.5) * 2 * np.pi, (0.5 - j / high) * np.pi
    n = np.stack([np.sin(lon) * np.cos(lat), -np.cos(lon) * np.cos(lat), np.sin(lat)], -1).reshape(-1, 3)
    # Stood out a little, so the flat faces hold the round globe's size.
    P = n * r / np.cos(np.pi / long) ** 0.5
    uv = np.stack([i / long, j / high], -1).reshape(-1, 2).astype(float)
    top, foot = j.ravel() == 0, j.ravel() == high
    uv[top | foot, 0] += 0.5 / long
    w = long + 1
    quads = [(b * w + a, (b + 1) * w + a, (b + 1) * w + a + 1, b * w + a + 1) for b in range(high) for a in range(long)]
    smooth(mesh, 'globe', P, n, uv, quads)


def hoop_round(mesh, sheet, sides, k, fin=True):
    """Ring `k` round the globe: a thin graduated band with a fin inside it, drawn from both sides."""
    r0, r1, wide = RINGS[k]
    a = 2 * np.pi * np.arange(sides + 1) / sides
    flat, axis = np.stack([np.cos(a), np.sin(a), 0 * a], -1), np.array([0.0, 0.0, 1.0])
    if k == 'meridian':
        flat, axis = np.stack([np.cos(a), 0 * a, np.sin(a)], -1), np.array([0.0, 1.0, 0.0])
    grow = 1 / np.cos(np.pi / sides) ** 0.5
    across = np.tile(axis, (sides + 1, 1))
    band = (flat * r1 * grow - axis * wide / 2, flat * r1 * grow + axis * wide / 2, flat, k)
    for A, B, n, name in (band, (flat * r0 * grow, flat * (r1 - 0.0005) * grow, across, 'gold'))[:2 if fin else 1]:
        P = np.concatenate([A, B])
        uv = np.array([sheet.uv(name, q / sides, v) for v in (1, 0) for q in range(sides + 1)])
        w = sides + 1
        quads = [(q, q + 1, w + q + 1, w + q) for q in range(sides)]
        if np.dot(np.cross(P[1] - P[0], P[w] - P[0]), n[0]) < 0:
            quads = [t[::-1] for t in quads]
        smooth(mesh, 'hoops', P, np.concatenate([n, n]), uv, quads)


def gems(mesh, sheet):
    """A cut gem on each face of the collar, standing in its gold frame."""
    zc, d, e, t = (FLARE[1][1] + COLLAR[1]) / 2, 0.0285, 0.0385, 0.016
    for j in range(5):
        a, b = corner(j, COLLAR[0], zc), corner(j + 1, COLLAR[0], zc)
        c, along = (a + b) / 2, (b - a) / np.linalg.norm(b - a)
        out = np.array([c[0], c[1], 0]) / np.hypot(c[0], c[1])
        base = c + out * 0.0022
        ring = [base + along * d, base + np.array([0, 0, e]), base - along * d, base - np.array([0, 0, e])]
        for q in range(4):
            pts = [ring[q], ring[(q + 1) % 4], c + out * t]
            mesh.face('metal', pts, out, [sheet.uv('gem', 0, 0), sheet.uv('gem', 1, 0), sheet.uv('gem', 0.5, 1)])


def circle(mesh, sides):
    r, high = RUNES[0], RUNES[2] - RUNES[1]
    a = 2 * np.pi * np.arange(sides + 1) / sides
    n = np.stack([np.cos(a), np.sin(a), 0 * a], -1)
    P = np.concatenate([n * r, n * r + [0, 0, high]])
    u = 2 * np.arange(sides + 1) / sides
    uv = np.concatenate([np.stack([u, 0 * u + 1], -1), np.stack([u, 0 * u], -1)])
    w = sides + 1
    smooth(mesh, 'runes', P, np.concatenate([n, n]), uv, [(q, q + 1, w + q + 1, w + q) for q in range(sides)])


def build(sheets, lod):
    """The stand and each moving piece about its own middle (the runes' foot)."""
    stone, metal = sheets['stone'], sheets['metal']
    m = F.Mesh()
    lathe(m, stone, 'stone', FOOT, PLINTH, lambda j: 'buried')
    lathe(m, stone, 'stone', PLINTH, SHOULDER, lambda j: f'plinth{j % 2}')
    lathe(m, stone, 'stone', SHOULDER, WAIST, lambda j: 'chamfer')
    lathe(m, stone, 'stone', WAIST, SHAFT, lambda j: f'shaft{(0, 1, 2, 0, 1)[j]}', True)
    if lod == 0:
        lathe(m, metal, 'metal', SHAFT, BAND[0], lambda j: 'part:band')
        lathe(m, metal, 'metal', BAND[0], BAND[1], lambda j: 'part:band')
        lathe(m, metal, 'metal', BAND[1], BAND[2], lambda j: 'part:band')
    lathe(m, stone, 'stone', BAND[2] if lod == 0 else SHAFT, NECK, lambda j: f'neck{j}')
    if lod == 0:
        lathe(m, metal, 'metal', NECK, FLARE[0], lambda j: 'part:band')
        lathe(m, metal, 'metal', FLARE[0], FLARE[1], lambda j: 'flare')
    else:
        lathe(m, metal, 'metal', NECK, FLARE[1], lambda j: 'flare')
    lathe(m, metal, 'metal', FLARE[1], COLLAR, lambda j: f'collar{j % 2}')
    if lod == 0:
        lathe(m, metal, 'metal', COLLAR, UNDER[0], lambda j: 'part:band')
    under_dish(m, metal)
    if lod == 0:
        lathe(m, metal, 'metal', UNDER[1], RIM[0], lambda j: 'lip')
    lathe(m, metal, 'metal', RIM[0], RIM[1], lambda j: f'rim{j % 3}')
    if lod == 0:
        lathe(m, metal, 'metal', RIM[1], TOP[0], lambda j: 'lip')
        lathe(m, metal, 'metal', TOP[0], TOP[1], lambda j: 'part:band')
    R = TOP[1][0]
    r, z = TOP[1] if lod == 0 else RIM[1]
    pts = [corner(j, r, z) for j in range(5)]
    f = R / r
    m.face('metal', pts, np.array([0, 0, 1.0]), [metal.uv('medallion', 0.5 + q[0] * f / (2 * R), 0.5 - q[1] * f / (2 * R)) for q in pts])
    if lod == 0:
        gems(m, metal)
    parts = {'stand': m, **{k: F.Mesh() for k in ('globe', 'meridian', 'equator', 'runes')}}
    globe(parts['globe'], *((16, 9) if lod == 0 else (10, 6)))
    for k in RINGS:
        hoop_round(parts[k], metal, 26 if lod == 0 else 12, k, lod == 0)
    circle(parts['runes'], 20 if lod == 0 else 10)
    return parts


PICTURES = {'hoops': 'metal'}      # materials that draw another's pictures


def quaternion(m):
    """The turn `m` in glTF's axes (x, z, -y)."""
    w = np.sqrt(max(1 + m[0, 0] + m[1, 1] + m[2, 2], 0)) / 2
    v = np.sqrt(np.maximum([1 + m[0, 0] - m[1, 1] - m[2, 2], 1 - m[0, 0] + m[1, 1] - m[2, 2], 1 - m[0, 0] - m[1, 1] + m[2, 2]], 0)) / 2
    x, y, z = np.copysign(v, [m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1]])
    return [float(x), float(z), float(-y), float(w)]


def moved(at):
    turn, z, size = at
    return {'translation': [0.0, float(z), 0.0], 'rotation': quaternion(turn), 'scale': [float(size)] * 3}


def write_gltf(path, parts, at):
    """The stand on a still node and each moving piece on a named node of its own, placed as `at` says, its mesh on a
    node under it."""
    name = os.path.splitext(os.path.basename(path))[0]
    chunks, views, acc, meshes, nodes, mats, images = [], [], [], [], [], [], []
    offset = 0

    def add(data, **a):
        nonlocal offset
        b = data.tobytes()
        chunks.append(b + b'\0' * (-len(b) % 4))
        views.append({'buffer': 0, 'byteOffset': offset, 'byteLength': len(b)})
        offset += len(chunks[-1])
        acc.append({'bufferView': len(views) - 1, **a})
        return len(acc) - 1

    def image(uri):
        if uri not in images:
            images.append(uri)
        return {'index': images.index(uri)}

    def material(mat):
        for i, m in enumerate(mats):
            if m['name'] == mat:
                return i
        pic = PICTURES.get(mat, mat)
        m = {'name': mat, 'pbrMetallicRoughness': {'baseColorTexture': image(f'{pic}_albedo.png'),
                                                   'metallicRoughnessTexture': image(f'{pic}_orm.png')},
             'normalTexture': image(f'{pic}_normal.png'), 'occlusionTexture': image(f'{pic}_orm.png'),
             'emissiveTexture': image(f'{pic}_glow.png'), 'emissiveFactor': [GLOW[pic]] * 3}
        if mat == 'hoops':
            m.update(doubleSided=True)
        if mat == 'runes':
            m.update(alphaMode='MASK', alphaCutoff=0.5, doubleSided=True, extras={'scroll': [DRIFT, 0.0]})
        mats.append(m)
        return len(mats) - 1
    for part, mesh in parts.items():
        prims = []
        for mat, (vs, ns, uvs) in mesh.parts.items():
            P, Nn, U = np.concatenate(vs), np.concatenate(ns), np.concatenate(uvs).astype(np.float32)
            Nn = Nn / np.linalg.norm(Nn, axis=1, keepdims=True)
            pos, nor = ((a[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32) for a in (P, Nn))
            pos, nor, uv, f = F.welded(pos, nor, U)
            prims.append({'attributes': {
                'POSITION': add(pos, componentType=5126, count=len(pos), type='VEC3', min=pos.min(0).tolist(), max=pos.max(0).tolist()),
                'NORMAL': add(nor, componentType=5126, count=len(pos), type='VEC3'),
                'TEXCOORD_0': add(uv, componentType=5126, count=len(pos), type='VEC2')},
                'indices': add(f, componentType=5125, count=int(f.size), type='SCALAR'), 'material': material(mat)})
        meshes.append({'primitives': prims})
        nodes.append({'mesh': len(meshes) - 1})
    pieces = [k for k in parts if k != 'stand']
    for k in pieces:
        nodes.append({'name': k, **moved(at[k]), 'children': [list(parts).index(k)], **({'extras': {'glows': True}} if k == 'runes' else {})})
    doc = {'asset': {'version': '2.0', 'generator': TOOL}, 'scenes': [{'nodes': [0, *range(len(parts), len(nodes))]}], 'scene': 0,
           'nodes': nodes, 'meshes': meshes, 'materials': mats, 'textures': [{'source': i} for i in range(len(images))],
           'images': [{'uri': u} for u in images], 'buffers': [{'uri': f'{name}.bin', 'byteLength': offset}],
           'bufferViews': views, 'accessors': acc}
    open(os.path.join(os.path.dirname(path), f'{name}.bin'), 'wb').write(b''.join(chunks))
    open(path, 'w').write(json.dumps(doc, indent=1))
    quantise.quantise(path)  # the pack keeps every model quantised
    lean_pictures.lean(path)


def clips():
    """What each moving piece does at rest (dull), as the marker wakes (waking, once) and as it hangs (glowing, each
    channel round at its own last key): {clip: {(piece, path): (times, values)}}."""
    out = {'dull': {}, 'waking': {}, 'glowing': {}}
    wake = np.linspace(0, WAKE, 46)
    for k in pose(0):
        still, waking = moved(pose(0)[k]), [moved(pose(t)[k]) for t in wake]
        for path in still:
            out['dull'][k, path] = ([0.0], [still[path]])
            out['waking'][k, path] = (wake, [w[path] for w in waking])
            long, keys = {'translation': (BOB[1], 41), 'rotation': (abs(TURN.get(k, TURN['rings'])), 13)}.get(path, (0.0, 1))
            times = [0.0] if k == 'runes' else np.linspace(0, long, keys)
            out['glowing'][k, path] = (times, [moved(pose(WAKE + t)[k])[path] for t in times])
            v = out['glowing'][k, path][1]
            v[-1] = v[0]
    return out


def animate(path):
    """Adds the clips to the quantised model at `path`: quantise.py leaves an animated one as it is."""
    doc = json.load(open(path))
    file = os.path.join(os.path.dirname(path), doc['buffers'][0]['uri'])
    raw = bytearray(open(file, 'rb').read())
    at = {n['name']: i for i, n in enumerate(doc['nodes']) if 'name' in n}
    seen = {}

    def add(values, kind):
        a = np.array(values, np.float32)
        key = (kind, a.tobytes())
        if key not in seen:
            raw.extend(b'\0' * (-len(raw) % 4))
            doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(raw), 'byteLength': a.nbytes})
            raw.extend(a.tobytes())
            doc['accessors'].append({'bufferView': len(doc['bufferViews']) - 1, 'componentType': 5126, 'count': len(a), 'type': kind,
                                     **({'min': [float(a.min())], 'max': [float(a.max())]} if kind == 'SCALAR' else {})})
            seen[key] = len(doc['accessors']) - 1
        return seen[key]
    doc['animations'] = []
    for clip, tracks in clips().items():
        samplers, channels = [], []
        for (piece, what), (times, values) in tracks.items():
            channels.append({'sampler': len(samplers), 'target': {'node': at[piece], 'path': what}})
            samplers.append({'input': add(times, 'SCALAR'), 'output': add(values, 'VEC4' if what == 'rotation' else 'VEC3'), 'interpolation': 'LINEAR'})
        doc['animations'].append({'name': clip, 'samplers': samplers, 'channels': channels, **({'extras': {'glow': list(LIT)}} if clip == 'waking' else {})})
    doc['buffers'][0]['byteLength'] = len(raw)
    open(file, 'wb').write(raw)
    open(path, 'w').write(json.dumps(doc, indent=1))


# Its light: the globe's, over the dish, and the runes' round its foot. Linear colours.
LIGHTS = [((0.0, 0.0, 1.50), (0.30, 0.62, 1.0), 40, 0.3, 4.5), ((0.0, 0.0, 0.30), (0.22, 0.62, 1.0), 8, 0.2, 1.6)]


def manifest(pack):
    """The model's [[model]] table before the first variant table and its lights after, replacing this script's
    earlier ones; a fingerprint already given is kept (pyreal-art fingerprint writes it)."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    m = re.search(r'\[\[model\]\]\nid = "' + SETUP + r'"\n(fingerprint = "[^"]*"\n)?', t)
    prints = m.group(1) if m and m.group(1) else ''
    t = re.sub(r'\[\[model\]\]\nid = "' + SETUP + r'"\n.*?\n(?=\[\[(?!model\.lod))', '', t, flags=re.S)
    t = re.sub(r'\[\[variant\.light\]\]\nobject = "' + SETUP + r'"\n(?:.+\n)+\n?', '', t)
    credit = f'author = "{TOOL}"\ntool = "{TOOL}"\nlicense = "CC0-1.0"\n'
    model = (f'[[model]]\nid = "{SETUP}"\n{prints}draws_on = "any"\n{credit}\n'
             f'[[model.lod]]\nfile = "{OUT}/{SETUP}_lod0.gltf"\ndistance = 25.0\n\n'
             f'[[model.lod]]\nfile = "{OUT}/{SETUP}_lod1.gltf"\n\n')
    at = t.find('\n[[variant')
    t = t[:at + 1] + model + t[at + 1:]
    for name, picture_id in MOONS.items():
        head = f'[[material]]\ntexture = "{picture_id}"\n'
        m = re.search(re.escape(head) + r'(fingerprint = .*\n)?(?:.+\n)*\n?', t)
        kept = m.group(1) or '' if m else ''
        t = t[:m.start()] + t[m.end():] if m else t
        at = t.find('\n[[material]]')
        t = t[:at + 1] + f'{head}{kept}base_color = "{OUT}/{name}.png"\n{credit}\n' + t[at + 1:]
    lights = ''.join(f'[[variant.light]]\nobject = "{SETUP}"\nwhere = "both"\noffset = [{o[0]:.2f}, {o[1]:.2f}, {o[2]:.2f}]\n'
                     f'kelvin = 6500\ncolour = [{c[0]:g}, {c[1]:g}, {c[2]:g}]\nbrightness = {b}\nsize = {s}\nreach = {r}\n'
                     f'flicker = "steady"\nhaze = 0.5\npresence = 1.0\nshadows = false\n{credit}\n' for o, c, b, s, r in LIGHTS)
    at = t.find('\n[[variant.light')
    at = t.find('\n[[variant') if at < 0 else at
    open(path, 'w').write(t[:at + 1] + lights + t[at + 1:])


def painted():
    """The sheets, and the runes' cut."""
    runes, alpha = runes_sheet()
    sheets = {'stone': stone_sheet(), 'metal': metal_sheet(), 'globe': globe_sheet(), 'runes': runes}
    # The gold band is long: each face draws a piece of it a face long.
    x, y, w, h = sheets['metal'].at['band']
    sheets['metal'].at['part:band'] = (x + 4, y, 162, h)
    x, y, w, h = sheets['metal'].at['flare']
    sheets['metal'].at['flare'] = (x + 4, y, 176, h)
    x, y, w, h = sheets['stone'].at['chamfer']
    sheets['stone'].at['chamfer'] = (x + 4, y, 340, h)
    return sheets, alpha


def main(pack):
    out = os.path.join(pack, OUT)
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        os.remove(os.path.join(out, f))
    sheets, alpha = painted()
    for k, s in sheets.items():
        s.save(out, k, alpha if k == 'runes' else None)
    moons(pack, out)
    for lod in (0, 1):
        parts, path = build(sheets, lod), os.path.join(out, f'{SETUP}_lod{lod}.gltf')
        write_gltf(path, parts, pose(WAKE))
        if lod == 0:
            animate(path)
        print(SETUP, 'lod', lod, sum(len(v) // 3 for m in parts.values() for part in m.parts.values() for v in part[0]), 'triangles (the game 142)')
    manifest(pack)


if __name__ == '__main__':
    main(sys.argv[1])
