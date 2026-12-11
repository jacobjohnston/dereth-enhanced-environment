# The weathering library: stain stamps laid faintly over walls, floors and roofs at a few metres a stamp. Damp
# (uneven damp, a dried water mark's rim and spatter), streaks (water run down from a wall's head), soot (smoke
# gathered under a wall's head), wear (mottled dust and rubbing), grime (settled dirt), lichen (crusted colonies),
# mildew (speckled colonies), drips (run-off from a ledge), splash (rain thrown back up a wall's foot), rising (damp
# risen up a wall to a tide line) and scuffs (rubbed marks). Each kind has VARIANTS pictures from its own seeds, so
# stamps can pick among them. Each picture's grey is how much the stamp darkens, black none, and it lies within the
# picture's inscribed circle, so a stamp turned any way never shows its square; UPRIGHT kinds keep their top up on
# walls. Painted from noise alone.
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
# weathering.py <pack folder> [kind ...]
import os, sys
import numpy as np
from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F

TOOL = 'weathering.py'
OUT = 'weathering'
N = 1024


def blob(rng, y, x, cy, cx, r, rough):
    """A soft-edged patch round (cx, cy), `r` across, its edge wandering by `rough` of it."""
    a = np.arctan2(y - cy, x - cx)
    edge = r * (1 + sum(rough * rng.uniform(0.3, 1) / k * np.sin(k * a + rng.uniform(0, 6.3)) for k in range(2, 7)))
    return np.hypot(y - cy, x - cx) / edge


def circle(d, y, x):
    """`d` gone well within the inscribed circle."""
    return np.clip(d * np.clip((0.48 - np.hypot(y, x)) / 0.08, 0, 1) ** 2, 0, 1)


def damp(rng):
    """Damp: broad patches, a dried water mark's rim and spatter; darkness 0 to 1."""
    y, x = (np.mgrid[0:N, 0:N] + 0.5) / N - 0.5
    d = np.zeros((N, N), np.float32)
    grain = F.noise(rng, (N, N), 2.6, 2, 160)
    fine = F.noise(rng, (N, N), 1.6, 30, 400)
    # Broad damp, which carries the stamp: overlapping patches with ragged edges, darker toward their middles.
    for _ in range(rng.integers(5, 8)):
        r = rng.uniform(0.1, 0.24)
        cy, cx = rng.normal(0, 0.15, 2)
        t = blob(rng, y, x, cy, cx, r, 0.35)
        t = t + 0.12 * grain
        d = np.maximum(d, np.clip(1.15 - t, 0, 1) ** 1.2 * rng.uniform(0.6, 1.0))
    # Dried water marks: a darker rim where the water stood, faint within.
    for _ in range(rng.integers(1, 3)):
        r = rng.uniform(0.07, 0.15)
        cy, cx = rng.normal(0, 0.14, 2)
        t = blob(rng, y, x, cy, cx, r, 0.25) + 0.05 * grain
        rim = np.exp(-((t - 1) / 0.035) ** 2) * 0.5 + np.clip(1 - t, 0, 1) * 0.2
        d = np.maximum(d, rim * rng.uniform(0.6, 1))
    # Spatter: drops flung out from a few centres, smaller further out.
    for _ in range(rng.integers(2, 4)):
        cy, cx = rng.normal(0, 0.1, 2)
        for _ in range(rng.integers(80, 160)):
            a, far = rng.uniform(0, 6.3), abs(rng.normal(0, 0.16)) + 0.02
            py, px = cy + far * np.sin(a), cx + far * np.cos(a)
            r = rng.uniform(0.0015, 0.007) * (1.2 - min(far / 0.35, 1)) + 0.001
            box = int(r * N * 2) + 3
            iy, ix = int((py + 0.5) * N), int((px + 0.5) * N)
            if not (box <= iy < N - box and box <= ix < N - box):
                continue
            ys, xs = slice(iy - box, iy + box), slice(ix - box, ix + box)
            t = np.hypot(y[ys, xs] - py, x[ys, xs] - px) / r
            d[ys, xs] = np.maximum(d[ys, xs], np.clip(1.6 - t, 0, 1) * rng.uniform(0.25, 0.55))
    d = d * np.clip(1 + 0.25 * fine, 0.4, 1.3)
    d = nd.gaussian_filter(d, 0.8)
    # A mask: the damp's body whole, so the strength alone says how dark it lays.
    return circle(np.clip(d / 0.45, 0, 1), y, x)


def streaks(rng):
    """Water run down from a ragged wet line near the top: streaks of their own widths and lengths, fading as they
    fall, over a faint wash."""
    y, x = (np.mgrid[0:N, 0:N] + 0.5) / N - 0.5
    d = np.zeros((N, N), np.float32)
    grain = F.noise(rng, (N, N), 2.2, 4, 300)
    top = -0.3 + 0.05 * np.sin(x * 9 + rng.uniform(0, 6)) + 0.03 * np.sin(x * 23 + rng.uniform(0, 6))
    wet = np.clip(1 - np.abs(y - top) / 0.05, 0, 1) ** 1.5 * 0.55
    d = np.maximum(d, wet)
    for _ in range(rng.integers(25, 45)):
        cx = rng.uniform(-0.42, 0.42)
        w = rng.uniform(0.003, 0.018)
        L = rng.uniform(0.15, 0.75)
        y0 = -0.3 + rng.normal(0, 0.03)
        wig = 0.003 * np.sin(y * rng.uniform(6, 14) + rng.uniform(0, 6))
        along = np.clip((y - y0) / L, 0, 1)
        on = (y > y0) & (y < y0 + L)
        prof = np.clip(1 - np.abs(x - cx - wig) / (w * (1 - 0.5 * along)), 0, 1)
        d = np.maximum(d, prof * on * (1 - along) ** 0.7 * rng.uniform(0.4, 1.0))
    d = nd.gaussian_filter(d, (1.5, 0.6)) * np.clip(1 + 0.3 * grain, 0.3, 1.4)
    d += 0.12 * np.clip(0.4 - (y + 0.3), 0, 1) * (y > -0.3) * np.clip(0.5 + 0.5 * grain, 0, 1)
    return circle(d, y, x)


def soot(rng):
    """Smoke gathered under a wall's head: dark at the top, tongues of it reaching down, wisped by noise."""
    y, x = (np.mgrid[0:N, 0:N] + 0.5) / N - 0.5
    wisp = F.noise(rng, (N, N), 2.8, 2, 120)
    fine = F.noise(rng, (N, N), 1.8, 20, 300)
    reach = -0.12 + 0.07 * wisp
    for _ in range(rng.integers(2, 4)):
        cx, w = rng.uniform(-0.25, 0.25), rng.uniform(0.06, 0.14)
        reach = reach + rng.uniform(0.15, 0.3) * np.exp(-((x - cx) / w) ** 2)
    d = np.clip((reach - y) / 0.35, 0, 1) ** 1.3
    d = d * np.clip(0.85 + 0.1 * fine + 0.1 * wisp, 0.4, 1.2) * np.clip(1 - np.abs(x) / 0.45, 0, 1) ** 0.7
    return circle(nd.gaussian_filter(d, 1.5), y, x)


def wear(rng):
    """Mottled dust and rubbing across the whole patch: blotches at a few sizes, none strong."""
    y, x = (np.mgrid[0:N, 0:N] + 0.5) / N - 0.5
    big = F.noise(rng, (N, N), 3.0, 2, 30)
    mid = F.noise(rng, (N, N), 2.4, 10, 120)
    fine = F.noise(rng, (N, N), 1.4, 80, 500)
    d = np.clip(0.45 + 0.22 * big + 0.12 * mid, 0, 1) * np.clip(0.75 + 0.35 * fine, 0, 1.3)
    d = np.where(mid > 1.1, np.maximum(d, 0.75 + 0.1 * fine), d)
    # Thinning toward its edge, so overlapping patches never show a round rim.
    return circle(d * np.clip(1 - (np.hypot(y, x) / 0.46) ** 2, 0, 1), y, x)


def spot(y, x, py, px, r):
    """The slices of a box round (px, py) reaching `r` out, and the distance in it over `r`; None off the picture."""
    box = int(r * N) + 3
    iy, ix = int((py + 0.5) * N), int((px + 0.5) * N)
    if not (box <= iy < N - box and box <= ix < N - box):
        return None
    ys, xs = slice(iy - box, iy + box), slice(ix - box, ix + box)
    return ys, xs, np.hypot(y[ys, xs] - py, x[ys, xs] - px) / r


def grime(rng):
    """Settled dirt: a broad uneven wash with darker pockets and a fine sandy grain, thinning toward its edge."""
    y, x = (np.mgrid[0:N, 0:N] + 0.5) / N - 0.5
    big = F.noise(rng, (N, N), 3.4, 1, 18)
    mid = F.noise(rng, (N, N), 2.2, 12, 140)
    sand = F.noise(rng, (N, N), 0.6, 200, 512)
    d = np.clip(0.4 + 0.25 * big + 0.08 * mid, 0, 1)
    d = np.maximum(d, np.clip(big - 0.9, 0, 1) * 0.9)
    d = d * np.clip(0.8 + 0.25 * sand, 0.4, 1.3) + 0.25 * np.clip(sand - 1.8, 0, 1)
    return circle(nd.gaussian_filter(d, 0.6) * np.clip(1 - (np.hypot(y, x) / 0.46) ** 2, 0, 1), y, x)


def lichen(rng):
    """Crusted colonies: clusters of round crusts, each darker at its rim than its middle, smaller toward a cluster's
    edge, over a faint stain where they grow."""
    y, x = (np.mgrid[0:N, 0:N] + 0.5) / N - 0.5
    d = np.zeros((N, N), np.float32)
    grain = F.noise(rng, (N, N), 1.4, 60, 400)
    for _ in range(rng.integers(3, 6)):
        cy, cx = rng.normal(0, 0.12, 2)
        spread = rng.uniform(0.05, 0.12)
        t = blob(rng, y, x, cy, cx, spread * 1.6, 0.3)
        d = np.maximum(d, np.clip(1 - t, 0, 1) ** 1.5 * 0.22)
        for _ in range(rng.integers(25, 70)):
            off = rng.normal(0, spread, 2)
            far = np.hypot(*off) / spread
            r = rng.uniform(0.004, 0.028) * max(1.1 - 0.35 * far, 0.25)
            s = spot(y, x, cy + off[0], cx + off[1], r)
            if s is None:
                continue
            ys, xs, t = s
            crust = np.clip((1 - t) / 0.15, 0, 1) * (0.55 + 0.45 * np.exp(-((t - 0.85) / 0.12) ** 2))
            d[ys, xs] = np.maximum(d[ys, xs], crust * rng.uniform(0.5, 0.95))
    d = d * np.clip(0.85 + 0.3 * grain, 0.4, 1.3)
    return circle(nd.gaussian_filter(d, 0.7), y, x)


def mildew(rng):
    """Speckled colonies: fine dots thick in each colony's middle and sparse at its edge, over a faint haze."""
    y, x = (np.mgrid[0:N, 0:N] + 0.5) / N - 0.5
    fine = F.noise(rng, (N, N), 0.4, 150, 512)
    grain = F.noise(rng, (N, N), 2.0, 8, 120)
    dense = np.zeros((N, N), np.float32)
    for _ in range(rng.integers(4, 8)):
        cy, cx = rng.normal(0, 0.12, 2)
        t = blob(rng, y, x, cy, cx, rng.uniform(0.08, 0.18), 0.4) + 0.15 * grain
        dense = np.maximum(dense, np.clip(1.2 - t, 0, 1) * rng.uniform(0.7, 1))
    dots = np.clip((fine - (2.0 - 2.0 * dense)) / 0.4, 0, 1)
    d = np.maximum(dots * (0.55 + 0.45 * dense), dense ** 1.2 * 0.45)
    return circle(nd.gaussian_filter(d, 0.6), y, x)


def drips(rng):
    """Run-off from a ledge: a few wet spots high up, each letting fall one to three thin trails that thin and fade
    as they run, ending in a bead."""
    y, x = (np.mgrid[0:N, 0:N] + 0.5) / N - 0.5
    d = np.zeros((N, N), np.float32)
    grain = F.noise(rng, (N, N), 2.0, 6, 300)
    for _ in range(rng.integers(5, 10)):
        sx, sy = rng.uniform(-0.3, 0.3), rng.uniform(-0.38, -0.12)
        t = blob(rng, y, x, sy, sx, rng.uniform(0.03, 0.07), 0.3)
        d = np.maximum(d, np.clip(1.1 - t, 0, 1) * rng.uniform(0.45, 0.75))
        for _ in range(rng.integers(1, 4)):
            cx = sx + rng.normal(0, 0.015)
            w = rng.uniform(0.004, 0.012)
            L = rng.uniform(0.2, 0.75)
            wig = 0.004 * np.sin(y * rng.uniform(8, 20) + rng.uniform(0, 6))
            along = np.clip((y - sy) / L, 0, 1)
            on = (y > sy) & (y < sy + L)
            prof = np.clip(1 - np.abs(x - cx - wig) / (w * (1 - 0.4 * along)), 0, 1)
            d = np.maximum(d, prof * on * (1 - 0.7 * along) * rng.uniform(0.5, 0.9))
            s = spot(y, x, sy + L, cx, w * 1.4)
            if s is not None:
                ys, xs, t = s
                d[ys, xs] = np.maximum(d[ys, xs], np.clip(1.2 - t, 0, 1) * 0.4)
    d = nd.gaussian_filter(d, (1.2, 0.5)) * np.clip(1 + 0.25 * grain, 0.4, 1.3)
    return circle(d, y, x)


def splash(rng):
    """Rain thrown back up a wall's foot: specks thick at the bottom and thinning upward to a ragged edge, over a
    dirty wash."""
    y, x = (np.mgrid[0:N, 0:N] + 0.5) / N - 0.5
    d = np.zeros((N, N), np.float32)
    ragged = F.noise(rng, (N, N), 2.6, 3, 80)
    grain = F.noise(rng, (N, N), 1.4, 40, 400)
    reach = 0.02 + 0.06 * ragged
    wash = np.clip((y - reach) / 0.3, 0, 1) ** 1.3
    d = np.maximum(d, wash * 0.45 * np.clip(0.8 + 0.3 * grain, 0.3, 1.3))
    for _ in range(rng.integers(700, 1300)):
        py = 0.45 - abs(rng.normal(0, 0.22))
        px = rng.uniform(-0.45, 0.45)
        r = rng.uniform(0.0015, 0.006)
        s = spot(y, x, py, px, r)
        if s is None:
            continue
        ys, xs, t = s
        d[ys, xs] = np.maximum(d[ys, xs], np.clip(1.5 - t, 0, 1) * rng.uniform(0.3, 0.75))
    return circle(nd.gaussian_filter(d, 0.7), y, x)


def rising(rng):
    """Damp risen up a wall: dark below a wandering tide line, its salt rim darkest, a fainter older line above."""
    y, x = (np.mgrid[0:N, 0:N] + 0.5) / N - 0.5
    grain = F.noise(rng, (N, N), 2.4, 4, 200)
    line = F.noise(rng, (1, N), 3.0, 1, 14)[0]
    tide = 0.08 + 0.03 * line[None, :] + 0.006 * grain
    below = np.clip((y - tide) / 0.08, 0, 1) * np.clip(0.35 + 0.1 * grain, 0.15, 0.6)
    rim = np.exp(-((y - tide) / 0.012) ** 2) * 0.6
    old = tide - rng.uniform(0.08, 0.14)
    faint = np.exp(-((y - old) / 0.01) ** 2) * 0.3 + np.clip((y - old) / 0.1, 0, 1) * (y < tide) * 0.12
    d = np.maximum(np.maximum(below, rim), faint) * np.clip(0.85 + 0.2 * grain, 0.4, 1.2)
    return circle(nd.gaussian_filter(d, 0.8), y, x)


def scuffs(rng):
    """Rubbed marks: short strokes running mostly across, tapered at their ends, gathered in a band, over a faint
    rubbed haze."""
    y, x = (np.mgrid[0:N, 0:N] + 0.5) / N - 0.5
    d = np.zeros((N, N), np.float32)
    grain = F.noise(rng, (N, N), 1.6, 30, 400)
    band = rng.uniform(-0.1, 0.1)
    haze = np.exp(-((y - band) / 0.1) ** 2) * np.exp(-(x / 0.3) ** 2)
    d = np.maximum(d, haze * 0.12 * np.clip(1 + 0.5 * grain, 0, 1.5))
    for _ in range(rng.integers(30, 70)):
        cy, cx = band + rng.normal(0, 0.08), rng.normal(0, 0.18)
        a = rng.normal(0, 0.25)
        L, w = rng.uniform(0.03, 0.18), rng.uniform(0.002, 0.009)
        s = spot(y, x, cy, cx, L / 2 + w)
        if s is None:
            continue
        ys, xs, _ = s
        u = (x[ys, xs] - cx) * np.cos(a) + (y[ys, xs] - cy) * np.sin(a)
        v = -(x[ys, xs] - cx) * np.sin(a) + (y[ys, xs] - cy) * np.cos(a)
        taper = np.clip(1 - np.abs(u) / (L / 2), 0, 1) ** 0.6
        stroke = np.clip(1 - np.abs(v) / (w * taper + 1e-4), 0, 1) * taper
        d[ys, xs] = np.maximum(d[ys, xs], stroke * rng.uniform(0.3, 0.7))
    d = d * np.clip(0.8 + 0.3 * grain, 0.4, 1.3)
    return circle(nd.gaussian_filter(d, 0.7), y, x)


# The library in order: a kind's first picture's seed is 9100 plus its place here (damp keeps the first stain's), and
# its variant v's (2 on) that plus 100 times v - 1.
LIBRARY = {'damp': damp, 'streaks': streaks, 'soot': soot, 'wear': wear, 'grime': grime, 'lichen': lichen,
           'mildew': mildew, 'drips': drips, 'splash': splash, 'rising': rising, 'scuffs': scuffs}
# Kinds drawn with their picture's top up on a wall.
UPRIGHT = {'streaks', 'soot', 'drips', 'splash', 'rising', 'scuffs'}
# Pictures of each kind.
VARIANTS = 4


def seed(k, v):
    """The seed of variant `v` (1 the first) of the kind at place `k` in LIBRARY."""
    return 9100 + k + 100 * (v - 1)


if __name__ == '__main__':
    pack = sys.argv[1]
    only = set(sys.argv[2:])
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    for k, (name, paint) in enumerate(LIBRARY.items()):
        if only and name not in only:
            continue
        for v in range(1, VARIANTS + 1):
            d = paint(np.random.default_rng(seed(k, v)))
            # A softer rim, so a patch reaching the edge fades rather than cuts; damp's first stays as Pyreal ships it.
            if (name, v) != ('damp', 1):
                yy, xx = (np.mgrid[0:N, 0:N] + 0.5) / N - 0.5
                d = d * np.clip((0.47 - np.hypot(yy, xx)) / 0.15, 0, 1) ** 0.7
            file = f'{name}.png' if v == 1 else f'{name}-{v}.png'
            F.write(os.path.join(pack, OUT, file), np.dstack([d, d, d, np.ones_like(d)]))
            print(f'{OUT}/{file}: seed {seed(k, v)}, darkness mean {d.mean():.3f}, covered {np.mean(d > 0.05):.2f}')
