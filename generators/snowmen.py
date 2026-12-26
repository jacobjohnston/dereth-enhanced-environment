# The snowmen built rounder, part by part, so the game's motions still move them: packed snow balls, coal eyes,
# buttons and mouths, carrot noses, the pipe, the top hat, the fez and the chef's hat, and stick arms with a limb of
# their own, for the creatures, the village people, the house items, the masks and the melted snowman.
# Each part keeps the game's outline, size, pivot and expression. Shapes come from measurements of the game's parts
# (its balls are rings of six). Every material names the game's own surface (glTF extras.retail_surface), so the
# client draws the player's own pictures under the pack's relief for them, and no picture is kept here.
# A snowman takes at most five times the game's triangles as a whole; its flat arms take more, its hat and balls less.
# Needs Python with numpy.
# snowmen.py <pack folder>
import json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F

TOOL = 'snowmen.py'
OUT = 'snowmen'

# What each piece is drawn with: the game's surface (as the part it is on lists it), and how smooth it is where that
# differs from its picture's own material.
SURFACES = {
    'snow': (0x08000A3A, {}),
    'coal': (0x080011AD, {'gloss': 0.5}),       # the hat brim's picture, as broken coal
    'brim': (0x080011AD, {}),
    'hat': (0x080011AC, {}),
    'pipe': (0x080011AC, {'gloss': 0.6}),       # the hat's picture, as polished briar
    'maw': (0x080011AC, {}),
    'glare': (0x080011AC, {'gloss': 0.5}),      # the Abominable's eyes
    'carrot': (0x08000A3C, {}),
    'stick': (0x080011AE, {}),
    'fez': (0x08000B3E, {}),
    'fezin': (0x08000B3D, {}),
    'maskfez': (0x0800051B, {}),
    'maskfezin': (0x08000B3E, {}),
    'chef': (0x08000DED, {}),
    'ice': (0x080000C7, {}),
    'pebble': (0x08000A3B, {'gloss': 0.5}),
    'puddle': (0x08000B3C, {}),
}
# The surfaces each of the game's parts lists, in its order. A material names its place there, so another era's
# numbers and a dyed mask's colors still find it.
LISTS = {
    0x010019D8: (0x080011AD, 0x08000A3A), 0x010019D9: (0x08000A3A, 0x080011AD), 0x010019D7: (0x080011AE,),
    0x010019DB: (0x08000A3A, 0x080011AD, 0x08000A3C), 0x010019DA: (0x08000A3A, 0x080011AD, 0x08000A3C),
    0x010019DC: (0x080011AC,), 0x010019DD: (0x080011AC, 0x080011AD), 0x0100282C: (0x08000A3A, 0x080011AD),
    0x0100286A: (0x08000A3A, 0x080011AD, 0x08000A3C), 0x01002D08: (0x08000A3A, 0x08000A3C, 0x080011AD),
    0x01003D5B: (0x08000A3A, 0x080011AD, 0x08000A3C, 0x08000DED), 0x01003D5E: (0x08000A3A, 0x080011AC, 0x08000A3C, 0x080000C7),
    0x010040C6: (0x080011AD, 0x08000A3A, 0x08000A3C), 0x01001A53: (0x08000B3D, 0x08000B3E),
    0x01003D1D: (0x08000A3A, 0x080011AD, 0x08000A3C), 0x01003D1E: (0x08000A3A, 0x080011AD, 0x08000A3C, 0x0800051B, 0x08000B3E),
    0x01003D1F: (0x08000A3A, 0x080011AD, 0x08000A3C), 0x01003D20: (0x08000A3A, 0x080011AD, 0x08000A3C),
    0x010030B0: (0x08000B3C,), 0x010030B1: (0x08000A3B,), 0x010030B3: (0x08000A3C,),
}
CUT = {'stick'}
TAU = 2 * np.pi


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def tri(mesh, mat, P, N, U):
    P, N, U = (np.asarray(a, float) for a in (P, N, U))
    f = np.cross(P[1] - P[0], P[2] - P[0])
    if np.linalg.norm(f) < 1e-10:
        return
    if np.dot(f, N.sum(0)) < 0:
        P, N, U = P[::-1], N[::-1], U[::-1]
    mesh.add(mat, P, N, U)


def quad(mesh, mat, P, N, U):
    for t in ((0, 1, 2), (0, 2, 3)):
        tri(mesh, mat, [P[i] for i in t], [N[i] for i in t], [U[i] for i in t])


def flat(mesh, mat, P, U, out):
    """A triangle or quad with one normal, facing `out`."""
    P = np.asarray(P, float)
    n = unit(np.cross(P[1] - P[0], P[2] - P[0]))
    if np.dot(n, out) < 0:
        n = -n
    (quad if len(P) == 4 else tri)(mesh, mat, P, [n] * len(P), U)


def rows(mesh, mat, P, N, U):
    """A surface through rows of points, each with its normal and place in the picture."""
    for i in range(len(P) - 1):
        for j in range(len(P[0]) - 1):
            k = ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))
            quad(mesh, mat, [P[a][b] for a, b in k], [N[a][b] for a, b in k], [U[a][b] for a, b in k])


def merge(mesh, other, R=np.eye(3), s=1.0, t=(0, 0, 0)):
    for mat, (V, N, U) in other.parts.items():
        for v, n, u in zip(V, N, U):
            mesh.add(mat, s * v @ np.asarray(R).T + t, n @ np.asarray(R).T, u)


def turn(axis, deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]]}[axis], float)


# --- The snow ------------------------------------------------------------------------------------

class Ball:
    """A ball of packed snow round `c`, `r` wide and `h` from its middle to its flattened ends, with a few soft lumps
    of its own; `egg` makes its foot wider than its head."""
    END = 0.9       # how far along its round the ends are pressed flat
    LUMP = 0.016     # how far a lump stands, in parts of the radius

    def __init__(self, c, r, h, seed, egg=0.0):
        self.c, self.r, self.h, self.egg = np.asarray(c, float), r, h, egg
        rng = np.random.default_rng(seed)
        self.waves = [(unit(rng.normal(size=3)) * rng.uniform(2.2, 4.2), rng.uniform(0, TAU)) for _ in range(7)]

    def at(self, a, t):
        """The point at angle `a` round it and `t` (-1 to 1) of the way up."""
        s = np.clip(abs(t) * self.END, 0, 1)
        q = self.r * (1 - s ** 2.5) ** (1 / 2.15) * (1 - self.egg * t)
        d = np.array([np.cos(a), np.sin(a), 0.0])
        e = np.array([q / self.r * d[0], q / self.r * d[1], t])
        lump = sum(np.sin(k @ e + p) for k, p in self.waves) / len(self.waves) ** 0.5
        return self.c + d * q * (1 + self.LUMP * 1.4 * lump * (1 - t ** 4)) + (0, 0, self.h * t)

    def normal(self, a, t):
        e = 0.02
        t = np.clip(t, -1 + 2 * e, 1 - 2 * e)
        return unit(np.cross(self.at(a + e, t) - self.at(a - e, t), self.at(a, t + e) - self.at(a, t - e)))

    def front(self, x, z):
        """The place on its front (towards -y) at x and z, and the way it faces."""
        t = np.clip((z - self.c[2]) / self.h, -0.98, 0.98)
        a = -np.pi / 2
        for _ in range(30):
            p = self.at(a, t)
            a = np.clip(a + (x - p[0]) / np.hypot(*(p - self.c)[:2]), -np.pi + 0.1, -0.1)
        return self.at(a, t), self.normal(a, t)

    def draw(self, mesh, sides, rings, dome=0.0):
        """Its picture goes three times round, as wide as the game lays it. `dome` raises its top's middle."""
        ts = np.sin(np.linspace(-1, 1, rings) * 1.25) / np.sin(1.25)
        ang = -np.pi / 2 + np.arange(sides + 1) / sides * TAU
        rep = TAU * self.r / 3
        P = [[self.at(a, t) for a in ang] for t in ts]
        N = [[self.normal(a, t) for a in ang] for t in ts]
        arc = np.cumsum([0] + [np.linalg.norm(np.subtract(P[i + 1][0], P[i][0])) for i in range(rings - 1)])
        U = [[(3 * j / sides, 1 - arc[i] / rep) for j in range(sides + 1)] for i in range(rings)]
        rows(mesh, 'snow', P, N, U)
        for i, way in ((0, -1.0), (rings - 1, 1.0)):
            ring = P[i][:-1]
            mid = np.mean(ring, 0) + (0, 0, dome if way > 0 else 0)
            up = np.array([0, 0, way])
            lean = [unit(0.5 * n + up) for n in N[i][:-1]]
            uv = lambda p: (0.5 + (p - self.c)[0] / rep, 0.5 + (p - self.c)[1] / rep)
            if way > 0 and dome:
                for j in range(sides):
                    k = (j + 1) % sides
                    tri(mesh, 'snow', [mid, ring[j], ring[k]], [up, lean[j], lean[k]], [uv(mid), uv(ring[j]), uv(ring[k])])
            else:
                for j in range(1, sides - 1):
                    tri(mesh, 'snow', [ring[0], ring[j], ring[j + 1]], [up] * 3, [uv(ring[0]), uv(ring[j]), uv(ring[j + 1])])


# --- What is stuck in it -------------------------------------------------------------------------

def lump(mesh, at, n, w, h, seed, out=0.034, slant=0.0, cut=1.0, mat='coal', sides=6):
    """A broken lump of coal pressed into the snow at `at`, facing `n`: `w` and `h` its half width and height, its top
    cut off level at `cut` of its height and the whole turned `slant` degrees (a scowl's eyes)."""
    rng = np.random.default_rng(seed)
    side = unit(np.cross(n, (0, 0, 1.0)))         # to the viewer's left
    up = np.cross(side, n)
    c, s = np.cos(np.radians(slant)), np.sin(np.radians(slant))
    a = rng.uniform(0, TAU) + np.arange(sides) / sides * TAU + rng.uniform(-0.16, 0.16, sides)
    q = np.c_[np.cos(a) * w, np.minimum(np.sin(a), cut) * h] * rng.uniform(0.94, 1.08, (sides, 1))
    put = lambda x, z, y: at + (c * x + s * z) * -side + (c * z - s * x) * up + n * y
    uv = lambda x, z: (0.5 + x / 0.17, 0.5 - z / 0.17)
    rise = rng.uniform(0.6, 0.85, sides) * out
    top = (rng.uniform(-0.12, 0.12) * w, rng.uniform(-0.12, 0.12) * h)
    for j in range(sides):
        k = (j + 1) % sides
        e, f = q[j], q[k]
        flat(mesh, mat, [put(*e, -0.008), put(*f, -0.008), put(*(f * 0.7), rise[k]), put(*(e * 0.7), rise[j])],
             [uv(*e), uv(*f), uv(*(f * 0.7)), uv(*(e * 0.7))], put(*((e + f) / 2), 0.01) - at)
        flat(mesh, mat, [put(*(e * 0.7), rise[j]), put(*(f * 0.7), rise[k]), put(*top, out)],
             [uv(*(e * 0.7)), uv(*(f * 0.7)), uv(*top)], n)


def mouth(mesh, ball, left, right, low, high, steps=6):
    """A mouth of coal between its corners (x, z), its middle from `low` to `high`: a ridge drawn over the snow,
    thickest in the middle."""
    xs = np.linspace(0, 1, steps + 1)
    side = {}
    for name, mid in (('low', low), ('high', high)):
        ctrl = 2 * mid - (left[1] + right[1]) / 2
        side[name] = [((1 - u) * left[0] + u * right[0],
                       (1 - u) ** 2 * left[1] + 2 * u * (1 - u) * ctrl + u * u * right[1]) for u in xs]
    def row(pts, out):
        got = [ball.front(*p) for p in pts]
        return [p + n * out for p, n in got], [n for _, n in got]
    mid = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(side['low'], side['high'])]
    (L, nl), (H, nh), (M, nm) = row(side['low'], -0.007), row(side['high'], -0.007), row(mid, 0.013)
    M[0], M[-1] = L[0], L[-1]
    for E, s in ((L, -1.0), (H, 1.0)):
        N = [unit(n + (0, 0, 0.8 * s)) for n in nm]
        rows(mesh, 'coal', [E, M], [N, nm], [[(u, 0.5 - 0.3 * s) for u in xs], [(u, 0.5) for u in xs]])


def cone(mesh, mat, spine, sides, vs, phase=0.0, ends=False):
    """A tapering body along `spine` [(place, radius)], its picture once round and `vs` along it."""
    spine = [(np.asarray(p, float), r) for p, r in spine]
    ang = phase + np.arange(sides + 1) / sides * TAU
    P, N, U = [], [], []
    for i, (p, r) in enumerate(spine):
        a, b = spine[max(i - 1, 0)], spine[min(i + 1, len(spine) - 1)]
        d = unit(b[0] - a[0])
        b1 = unit(np.cross(d, (0.0, 0.0, 1.0) if abs(d[2]) < 0.9 else (0.0, 1.0, 0.0)))
        b2 = np.cross(d, b1)
        slope = (a[1] - b[1]) / (np.linalg.norm(b[0] - a[0]) + 1e-9)
        ring = [np.cos(t) * b1 + np.sin(t) * b2 for t in ang]
        P.append([p + r * q for q in ring]); N.append([unit(q + slope * d) for q in ring])
        U.append([(j / sides, vs[i]) for j in range(sides + 1)])
    rows(mesh, mat, P, N, U)
    if ends:
        for i, way in ((0, -1), (-1, 1)):
            if spine[i][1] < 1e-6:
                continue
            d = way * unit(spine[i][0] - spine[1 if i == 0 else -2][0]) * (-1 if i == 0 else 1)
            d = unit(spine[0][0] - spine[1][0]) if i == 0 else unit(spine[-1][0] - spine[-2][0])
            for j in range(1, sides - 1):
                tri(mesh, mat, [P[i][0], P[i][j], P[i][j + 1]], [d] * 3, [U[i][0], U[i][j], U[i][j + 1]])


def carrot(mesh, foot, tip, r):
    foot, tip = np.asarray(foot, float), np.asarray(tip, float)
    at = lambda k: foot + (tip - foot) * k
    bow = np.array([0, 0, 0.012])
    cone(mesh, 'carrot', [(at(0.0), r), (at(0.38) + bow, r * 0.72), (tip, 0.0)], 7, [0.0, 0.4, 1.0], phase=0.3)


# --- Heads ---------------------------------------------------------------------------------------

HEAD = dict(c=(0.0, 0.001, 0.18), r=0.263, h=0.241)


def head(face, nose=True, dome=0.0, seed=33):
    """A snowman's head, its face as the game's: 'smile', 'scowl', 'three' (three eyes over a frown) or 'blind'."""
    m = F.Mesh()
    b = Ball(**HEAD, seed=seed)
    b.draw(m, 16, 6, dome=dome)
    eye = lambda x, z, k, **a: lump(m, *b.front(x, z), a.pop('w', 0.047), a.pop('h', 0.056), 700 + k, **a)
    if face == 'smile':
        eye(-0.082, 0.189, 1); eye(0.084, 0.189, 2)
        mouth(m, b, (-0.09, 0.054), (0.09, 0.044), -0.007, 0.034)
    elif face in ('scowl', 'three'):
        eye(-0.101, 0.212, 3, w=0.058, h=0.05, slant=20, cut=0.42)
        eye(0.1, 0.212, 4, w=0.058, h=0.05, slant=-20, cut=0.42)
        if face == 'three':
            eye(0.0, 0.273, 5, w=0.05, h=0.042)
        mouth(m, b, (-0.09, 0.01), (0.09, 0.0), 0.02, 0.06)
    elif face == 'blind':
        mouth(m, b, (-0.09, 0.05), (0.09, 0.05), -0.01, 0.03)
    if nose:
        carrot(m, (-0.001, -0.222, 0.143), (-0.001, -0.575, 0.087), 0.039)
    return m


def two_heads():
    """The frowning head leaning one way and the smiling one the other."""
    m = F.Mesh()
    merge(m, head('scowl', dome=0.02, seed=33), turn('y', -10.4), 1.0, (-0.204, -0.001, -0.004))
    merge(m, head('smile', dome=0.02, seed=34), turn('y', 15.9), 1.0, (0.188, -0.001, -0.004))
    return m


def chef_head():
    """The smiling head in a tall pleated toque, a little fuller at the top."""
    m = head('smile')
    n = 14
    prof = [(0.245, 0.335), (0.243, 0.43), (0.262, 0.74), (0.225, 0.8)]
    ang = -np.pi / 2 + np.arange(n + 1) / n * TAU
    P = [[np.array([r * np.cos(a), r * np.sin(a) - 0.01, z]) for a in ang] for r, z in prof]
    out = [[np.array([np.cos(a), np.sin(a), 0]) for a in ang]] * 3 + [[unit((np.cos(a), np.sin(a), 1.4)) for a in ang]]
    # The picture's pleats go twice round it, its top 0.9 and its foot 1.81 of the way down, as the game lays them.
    U = [[(2 * j / n, 1.81 - (z - 0.33) / 0.47 * 0.91) for j in range(n + 1)] for _, z in prof]
    rows(m, 'chef', P, out, U)
    for j in range(1, n - 1):
        tri(m, 'chef', [P[-1][0], P[-1][j], P[-1][j + 1]], [(0, 0, 1.0)] * 3,
            [(0.5 + p[0] * 2, 0.95 + p[1] * 0.2) for p in (P[-1][0], P[-1][j], P[-1][j + 1])])
    return m


def abominable_head():
    """The Abominable Snowman's leaning head: heavy at the jaw, angry eyes, a crooked carrot, and a dark mouth between
    lips of snow with teeth of ice."""
    m = F.Mesh()
    b = Ball((0, 0, 0), 0.338, 0.372, 91, egg=0.1)
    b.draw(m, 18, 7, dome=0.02)
    # Its middle and lean, from the game's rings.
    R, t = turn('x', 20.8), np.array([-0.003, -0.283, 0.234])
    spot = lambda x, z: b.front(x, z)
    lump(m, *spot(-0.112, 0.12), 0.078, 0.074, 811, slant=26, cut=0.5, out=0.04, mat='glare')
    lump(m, *spot(0.102, 0.155), 0.07, 0.064, 812, slant=-16, cut=0.45, out=0.04, mat='glare')
    # The mouth, a wide arch down to the chin: its rim round, then the dark sheet within.
    n, wide = 16, 0.218
    ridge = lambda x: -0.215 + 0.15 * (1 - (x / wide) ** 2) ** 0.6
    sill = lambda x: -0.215 - 0.075 * (1 - (x / wide) ** 2) ** 0.6
    angles = np.arange(n) / n * TAU
    rim = [(wide * np.cos(a), (ridge if np.sin(a) > 0 else sill)(np.clip(wide * np.cos(a), -wide, wide))) for a in angles]
    sheet = [spot(*q) for q in rim]
    cols = [(rim[j], rim[-j % n]) for j in range(n // 2 + 1)]
    mids = [spot((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in cols]
    grid = [[p + f * 0.005 for p, f in (spot(*a), mid, spot(*b))] for (a, b), mid in zip(cols, mids)]
    face = [[f for _, f in (spot(*a), mid, spot(*b))] for (a, b), mid in zip(cols, mids)]
    rows(m, 'maw', grid, face, [[(0.5 + a[0] * 2, v) for v in (0.1, 0.35, 0.6)] for a, _ in cols])
    P, N, U = [], [], []
    for i in range(n + 1):
        p, f = sheet[i % n]
        along = unit(sheet[(i + 1) % n][0] - sheet[(i - 1) % n][0])
        across = unit(np.cross(along, f))
        ring = [np.cos(a) * across * 0.016 + np.sin(a) * f * 0.017 for a in np.linspace(-0.25, np.pi + 0.25, 4)]
        P.append([p + q for q in ring]); N.append([unit(q) for q in ring]); U.append([(i / n * 1.5, 0.06 * q) for q in range(4)])
    rows(m, 'snow', P, N, U)
    rng = np.random.default_rng(92)
    for edge, way, xs in ((ridge, -1.0, (-0.15, -0.085, -0.02, 0.05, 0.11, 0.16)), (sill, 1.0, (-0.125, -0.05, 0.02, 0.095))):
        for x in xs:
            size = rng.uniform(0.075, 0.105) * (1.0 if way < 0 else 0.8)
            p, f = spot(x, edge(x))
            q, g = spot(x + rng.uniform(-0.006, 0.006), edge(x) + way * size)
            cone(m, 'ice', [(p + f * 0.012, 0.021), (q + g * 0.026, 0.0)], 5, [0.05, 0.55])
    # The crooked carrot: thick to its knee, then bent down past the mouth.
    knee = spot(0.022, 0.072)
    foot = knee[0] - knee[1] * 0.02
    inv = lambda p: (np.asarray(p, float) - t) @ R
    cone(m, 'carrot', [(foot, 0.052), (inv((0.034, -0.634, 0.165)), 0.046), (inv((0.01, -0.752, 0.166)), 0.026), (inv((0.099, -0.877, 0.068)), 0.0)],
         7, [0.0, 0.35, 0.6, 1.0])
    out = F.Mesh()
    merge(out, m, R, 1.0, t)
    return out


# --- Body, arms, pipe and hats -------------------------------------------------------------------

def base():
    m = F.Mesh()
    b = Ball((0.004, 0.002, 0.5285), 0.585, 0.5275, 11)
    b.draw(m, 18, 6)
    lump(m, *b.front(0.003, 0.856), 0.055, 0.052, 501, out=0.036)
    return m


def torso():
    m = F.Mesh()
    b = Ball((-0.02, 0.028, 0.24), 0.426, 0.397, 22)
    b.draw(m, 18, 6)
    lump(m, *b.front(-0.018, 0.331), 0.055, 0.053, 502, out=0.036)
    lump(m, *b.front(-0.018, 0.003), 0.053, 0.05, 503, out=0.036)
    return m


# The stick's limb in its picture (256 by 128 texels): across, the middle of it down, and half its thickness.
# Drawn with the heart of it alone, which is clear in 2005's picture: its limb lies lower, and the cards show it.
LIMB = [(1, 61, 5.5), (62, 59, 7.5), (124, 57.5, 5.5), (164, 55.5, 4.0)]


def stick():
    """An arm: the game's card and another square across it, both laid with the whole picture, and a round limb down
    their middle drawn with the limb of the same picture."""
    m = F.Mesh()
    X = lambda u: -0.301 + 1.042 * u
    zm = 0.33 - 0.42 * 0.455
    # The first card runs on into the body, for the arm to swing; the other starts clear of the snow.
    for axis, u0 in (((0, 0, 1.0), 0.12), ((0, 1.0, 0), 0.4)):
        at = lambda u, v: np.array([X(u), 0, zm]) + np.asarray(axis) * 0.42 * (0.455 - v)
        n = np.cross((1.0, 0, 0), axis)
        uv = [(u0, 0), (1, 0), (1, 1), (u0, 1)]
        quad(m, 'stick', [at(*q) for q in uv], [n] * 4, uv)
    sides = 5
    P, N, U = [], [], []
    for px, mid, half in LIMB:
        r = half / 128 * 0.42
        P.append([]); N.append([]); U.append([])
        for a in np.arange(sides + 1) / sides * TAU + 0.3:
            d = np.array([0, np.cos(a), np.sin(a)])
            P[-1].append(np.array([X(px / 256), 0, 0.33 - 0.42 * mid / 128]) + d * r); N[-1].append(d)
            U[-1].append((px / 256, (mid - 0.45 * half * np.sin(a)) / 128))
    rows(m, 'stick', P, N, U)
    return m


def pipe():
    """A pipe: its stem from the mouth to a round bowl, hollowed out."""
    m = F.Mesh()
    cone(m, 'pipe', [((0, 0.001, 0.001), 0.011), ((0.001, -0.15, -0.018), 0.012), ((0.0, -0.262, -0.047), 0.017)], 5, [0.05, 0.4, 0.75])
    foot, top, n = np.array([0.0, -0.268, -0.069]), np.array([0.0, -0.291, 0.034]), 7
    at = lambda k: foot + (top - foot) * k
    cone(m, 'pipe', [(at(0.0), 0.027), (at(0.45), 0.042), (at(1.0), 0.038)], n, [0.95, 0.5, 0.05])
    up = unit(top - foot)
    b1 = unit(np.cross(up, (0.0, 1.0, 0.0)))
    b2 = np.cross(up, b1)
    ring = lambda k, r: [at(k) + r * (np.cos(a) * b1 + np.sin(a) * b2) for a in np.arange(n) / n * TAU]
    outer, inner, under = ring(1.0, 0.038), ring(1.0, 0.027), ring(0.0, 0.027)
    for j in range(n):
        k = (j + 1) % n
        flat(m, 'pipe', [outer[j], outer[k], inner[k], inner[j]], [(j / n, 0.05), ((j + 1) / n, 0.05), ((j + 1) / n, 0.12), (j / n, 0.12)], up)
        flat(m, 'pipe', [inner[j], inner[k], at(0.5)], [(0.1, 0.2), (0.3, 0.2), (0.2, 0.4)], at(0.9) - inner[j])
    for j in range(1, n - 1):
        tri(m, 'pipe', [under[0], under[j], under[j + 1]], [-up] * 3, [(0.2, 0.3), (0.3, 0.3), (0.3, 0.4)])
    return m


def top_hat(crown='hat', sides=16, c=(0.0, 0.0), foot=-0.224, tall=0.5, r0=0.19, r1=0.25, wide=0.4, thick=0.014):
    """A tall felt hat, wider at its top, on a round brim turned up a little at its sides."""
    m = F.Mesh()
    ang = -np.pi / 2 + np.arange(sides + 1) / sides * TAU
    d = [np.array([np.cos(a), np.sin(a), 0]) for a in ang]
    c = np.array([*c, 0.0])
    curl = [0.022 * k[0] ** 2 - 0.008 * k[1] ** 2 for k in d]
    ring = lambda r, z, w=None: [c + k * r + (0, 0, z + (w[j] if w else 0)) for j, k in enumerate(d)]
    up = np.array([0, 0, 1.0])
    lean = unit([1.0, -(r1 - r0) / tall])
    wall = [k * lean[0] + up * lean[1] for k in d]
    rnd = [unit(k + 0.9 * up) for k in d]
    u = [j / sides for j in range(sides + 1)]
    crease = 0.022 * r1 / 0.25
    top = foot + tall
    rows(m, crown, [ring(r0, foot + thick * 0.5), ring(r1, top), ring(r1 - crease, top + crease * 0.8)], [wall, wall, rnd],
         [[(q, 0.98) for q in u], [(q, 0.09) for q in u], [(q, 0.03) for q in u]])
    rim = ring(r1 - crease, top + crease * 0.8)
    mid = c + (0, 0, top + crease * 0.8 + 0.012)
    for j in range(sides):
        tri(m, crown, [mid, rim[j], rim[j + 1]], [up, unit(rnd[j] + 2 * up), unit(rnd[j + 1] + 2 * up)],
            [(0.5, 0.35), (0.5 + 0.45 * d[j][0], 0.35 + 0.28 * d[j][1]), (0.5 + 0.45 * d[j + 1][0], 0.35 + 0.28 * d[j + 1][1])])
    disc = lambda r: [(0.5 + 0.49 * r / wide * k[0], 0.5 - 0.49 * r / wide * k[1]) for k in d]
    inner, outer = ring(r0 - 0.004, foot + thick * 0.5), ring(wide - 0.006, foot + thick * 0.5, curl)
    lip = ring(wide, foot - thick * 0.5, curl)
    rows(m, 'brim', [inner, outer], [[up] * len(d)] * 2, [disc(r0), disc(wide)])
    rows(m, 'brim', [outer, lip], [rnd, [unit(k - 0.5 * up) for k in d]], [disc(wide), disc(wide * 0.96)])
    low = c + (0, 0, foot - thick * 0.5)
    for j in range(sides):
        tri(m, 'brim', [low, lip[j], lip[j + 1]], [-up] * 3, [(0.5, 0.5), disc(wide)[j], disc(wide)[j + 1]])
    return m


# The fez's side in its picture: where the game lays (y, z) on it.
def fez_uv(p, shrink=0.0):
    u, v = FEZ_FIT @ (p[1], p[2], 1.0)
    return (u + (0.34 - u) * shrink, v + (0.5 - v) * shrink)


FEZ_FIT = np.linalg.lstsq(np.array([[-0.085, 0.169, 1], [0.104, 0.097, 1], [0.04, 0.284, 1], [0.132, 0.203, 1], [0.006, 0.192, 1], [0.025, 0.297, 1]]),
                          np.array([[0.0, 0.67], [0.56, 1.0], [0.37, 0.14], [0.65, 0.51], [0.27, 0.56], [0.33, 0.08]]), rcond=None)[0].T


def fez():
    """A felt fez leaning back, its tassel flying from the middle of its top."""
    m = F.Mesh()
    foot, top = np.array([0, 0.012, 0.132]), np.array([0, 0.081, 0.247])
    ax = unit(top - foot)
    foot = foot - ax * 0.03        # down into the snow, which rounds away from its edge
    b1 = np.array([1.0, 0, 0]); b2 = np.cross(ax, b1)
    n = 16
    ang = np.arange(n + 1) / n * TAU
    d = [np.cos(a) * b1 + np.sin(a) * b2 for a in ang]
    prof = [(0.0, 0.098), (0.5, 0.081), (0.96, 0.066), (1.02, 0.058)]
    P = [[foot + (top - foot) * k + q * r for q in d] for k, r in prof]
    N = [[unit(q + 0.2 * ax) for q in d]] * 3 + [[unit(q + ax) for q in d]]
    uv = lambda p: fez_uv(p, 0.22)
    rows(m, 'fez', P, N, [[uv(p) for p in r] for r in P])
    mid = foot + (top - foot) * 1.05
    for j in range(n):
        tri(m, 'fez', [mid, P[-1][j], P[-1][j + 1]], [ax, unit(d[j] + 2 * ax), unit(d[j + 1] + 2 * ax)], [uv(mid), uv(P[-1][j]), uv(P[-1][j + 1])])
        tri(m, 'fezin', [foot, P[0][j], P[0][j + 1]], [-ax] * 3, [(0.5, 0.5)] * 3)
    # The tassel, stood out behind on its cord as the game's is.
    k = F.Mesh()
    cone(k, 'fez', [((0, 0.078, 0.238), 0.006), ((0, 0.143, 0.291), 0.0095), ((0, 0.19, 0.295), 0.029), ((0, 0.242, 0.274), 0.036)],
         7, [0.02, 0.1, 0.22, 0.38], ends=True)
    # Round the tassel's own corner of the picture.
    for mat, (V, NN, UU) in k.parts.items():
        for v, nn, uu in zip(V, NN, UU):
            m.add(mat, v, nn, np.c_[0.76 + 0.2 * np.abs(uu[:, 0] * 2 - 1), 0.08 + uu[:, 1] * 0.5])
    return m


def pebble():
    m = F.Mesh()
    lump(m, np.array([0.005, 0.0, 0.004]), np.array([0, 0, 1.0]) + 1e-6, 0.046, 0.055, 601, mat='pebble')
    return m


def left_carrot():
    """The melted snowman's carrot, stood on its thick end where it dropped."""
    m = F.Mesh()
    cone(m, 'carrot', [((0, 0.001, -0.004), 0.04), ((0.002, -0.014, 0.15), 0.029), ((0.0, -0.053, 0.34), 0.0)], 6, [1.0, 0.55, 0.0])
    return m


# --- The masks, the heads made smaller -------------------------------------------------------------

MASK, MASK_T = 0.69, (0, 0, -0.016)


def masked(*pieces):
    m = F.Mesh()
    for p in pieces:
        merge(m, p, np.eye(3), MASK, MASK_T)
    # The game's masks wear the carrot shorter.
    for v in m.parts['carrot'][0]:
        v[:, 1] = np.where(v[:, 1] < -0.16, -0.16 + (v[:, 1] + 0.16) * 0.59, v[:, 1])
    return m


def hatted_mask():
    hat = top_hat('brim', 14, (0, 0.012), foot=0.4275, tall=0.336, r0=0.15, r1=0.208, wide=0.375)
    return masked(head('smile'), hat)


def fez_mask():
    """The smiling mask in a fez of its own, set straight, its tassel falling behind."""
    m = masked(head('smile'))
    n = 14
    ang = np.arange(n + 1) / n * TAU
    d = [np.array([np.cos(a), np.sin(a), 0]) for a in ang]
    up = np.array([0, 0, 1.0])
    prof = [(0.255, 0.119), (0.34, 0.096), (0.402, 0.078), (0.41, 0.07)]
    P = [[q * r + (0, 0, z) for q in d] for z, r in prof]
    N = [[unit(q + 0.28 * up) for q in d]] * 3 + [[unit(q + up) for q in d]]
    uv = lambda p: (0.46 + 1.32 * p[0], 0.31 - 1.23 * (p[2] - 0.275))
    rows(m, 'maskfez', P, N, [[uv(p) for p in r] for r in P])
    mid = np.array([0, 0, 0.42])
    for j in range(n):
        tri(m, 'maskfez', [mid, P[-1][j], P[-1][j + 1]], [up, unit(d[j] + 2 * up), unit(d[j + 1] + 2 * up)], [uv(mid), uv(P[-1][j]), uv(P[-1][j + 1])])
    k = F.Mesh()
    cone(k, 'maskfezin', [((0, 0.0, 0.421), 0.005), ((0, 0.107, 0.427), 0.011), ((0, 0.155, 0.422), 0.028), ((0, 0.204, 0.41), 0.038)], 6, [0, 0.1, 0.5, 1.0], ends=True)
    for v, nn, _ in zip(*k.parts['maskfezin']):
        # The game lays the tassel's threads along it from the side.
        m.add('maskfezin', v, nn, np.c_[0.44 + 2.27 * v[:, 1], 1.22 - 5.7 * (v[:, 2] - 0.41)])
    return m


def puddle():
    """The melted snowman's puddle: the game's outline, its corners rounded off, lying where the game's does."""
    k = np.array([(-1.5, .22), (-1.48, -.08), (-1.4, -.32), (-1.18, -.62), (-.9, -.78), (-.36, -1.04), (.38, -1.16),
                  (1.14, -.78), (1.36, -.14), (1.36, .24), (1.16, .66), (.46, .92), (-.02, .8), (-.44, .54), (-.7, .48), (-1.14, .58), (-1.36, .4)])
    n = len(k)
    P = []
    for i in range(n):
        a, b, c, d = k[i - 1], k[i], k[(i + 1) % n], k[(i + 2) % n]
        P += [b, (-a + 9 * b + 9 * c - d) / 16]
    P = np.c_[P, np.zeros(2 * n)]
    m = F.Mesh()
    for j in range(2 * n):
        tri(m, 'puddle', [(0, -0.1, 0), P[j], P[(j + 1) % (2 * n)]], [(0, 0, 1.0)] * 3, [(0, 0)] * 3)
    return m


# --- Writing it out ------------------------------------------------------------------------------

# Each part, its maker and the game's triangles.
PARTS = {
    0x010019D8: (base, 48),
    0x010019D9: (torso, 52),
    0x010019D7: (stick, 2),
    0x010019DB: (lambda: head('smile'), 58),
    0x010019DA: (lambda: head('scowl'), 58),
    0x0100282C: (lambda: head('smile', nose=False, dome=0.02), 54),
    0x01002D08: (lambda: head('blind'), 50),
    0x010040C6: (lambda: head('three', dome=0.02), 62),
    0x0100286A: (two_heads, 116),
    0x01003D5B: (chef_head, 78),
    0x01003D5E: (abominable_head, 129),
    0x010019DC: (pipe, 16),
    0x010019DD: (top_hat, 40),
    0x01001A53: (fez, 80),
    0x01003D1D: (lambda: masked(head('smile', dome=0.02)), 58),
    0x01003D20: (lambda: masked(two_heads()), 116),
    0x01003D1E: (fez_mask, 92),
    0x01003D1F: (hatted_mask, 82),
}
# Its arms are two triangles each in the game: held to the snowman's own limit rather than theirs.
FREE = {0x010019D7: 40}

# The snowmen a landblock's own file places, which the client draws whole: the blocks they stand in, and each part's
# place and turn (w, x, y, z). A whole model stops a creature's motions, so the Snowman (0x020006FD) keeps the game's
# in the Snowman Sentries' own dungeon (0x5768).
AHEAD, BACK = (1, 0, 0, 0), (0, 0, 0, 1)
SMOKING = [(0x010019DC, (-0.0229, 0.2175, 1.9275), (0.3873, 0.1078, 0.0132, -0.9155)), (0x010019DD, (0, 0.0425, 2.545), BACK)]
STANDING = [(0x010019D8, (0, 0, 0), BACK), (0x010019D9, (0, 0.0425, 1.2125), BACK), (0x010019D7, (-0.415, 0.0425, 1.6175), BACK),
            (0x010019D7, (0.415, 0.0425, 1.6175), AHEAD)]
PLACED = {
    0x020006FD: (['0x80E1', '0xC720', '0xCA30'], STANDING + [(0x010019DB, (0, 0.0425, 1.905), BACK)] + SMOKING),
    0x020006FE: (['0x87E0'], STANDING + [(0x010019DA, (0, 0.0425, 1.905), BACK)] + SMOKING),
    0x02000E8E: (['0x5768'], STANDING + [(0x01002D08, (0, 0.0425, 1.905), BACK)] + SMOKING),
    0x02000BC5: (['0x5768', '0x586F'], [(0x010019D8, (0, 0, 0), AHEAD), (0x010019D9, (0, -0.0425, 1.2125), AHEAD)]),
    0x02000BC7: (['0x5768'], [(0x010019D8, (0, 0, 0), AHEAD), (0x010019D9, (0, -0.0425, 1.2125), AHEAD),
                              (0x010019D7, (0.415, -0.0425, 1.6175), AHEAD), (0x010019D7, (-0.415, -0.0425, 1.6175), BACK),
                              (0x0100282C, (0, -0.0425, 1.905), AHEAD)]),
    0x02000FF7: (['0x5861', '0x9F29'], [(0x010030B0, (0, 0, 0), AHEAD), (0x010030B3, (0, -0.155, 0), AHEAD), (0x010030B1, (0.125, 0, 0), AHEAD),
                              (0x010030B1, (0.2675, -0.215, 0), AHEAD), (0x010030B1, (-0.5175, -0.215, 0), AHEAD), (0x010030B1, (-0.495, -0.14, 0), AHEAD),
                              (0x010030B1, (-0.6075, -0.3375, 0), AHEAD), (0x010019DD, (0.7077, 0.2475, 0.271), AHEAD),
                              (0x010019DC, (-1.0592, 0, 0.0754), (0.9718, 0, 0, -0.236))]),
}
MELTED = {0x010030B0: puddle, 0x010030B1: pebble, 0x010030B3: left_carrot}


def turned(q):
    w, x, y, z = np.asarray(q, float) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def whole(parts):
    """The parts of a placed snowman in their places, as one mesh, and the part each material's surface is on."""
    m, on = F.Mesh(), {}
    for k, (id, at, q) in enumerate(parts):
        piece = PARTS[id][0]() if id in PARTS else MELTED[id]()
        merge(m, piece, turned(q), 1.0, at)
        for name in piece.parts:
            on.setdefault(name, (k, LISTS[id].index(SURFACES[name][0])))
    return m, on


def triangles(mesh):
    return sum(len(x) for vs in mesh.parts.values() for x in vs[0]) // 3


def surfaced(path, on):
    """Gives the written model's materials the game's own surfaces: `on`, the part and place in its list of each."""
    doc = json.load(open(path))
    for m in doc['materials']:
        name = m['name']
        part, place = on[name]
        m.clear()
        m.update({'name': name, **({'doubleSided': True} if name in CUT else {}),
                  'extras': {'retail_part': part, 'retail_surface': place, **SURFACES[name][1]}})
    for k in ('images', 'textures', 'samplers'):
        doc.pop(k, None)
    open(path, 'w').write(json.dumps(doc, indent=1))


def write(pack, id, mesh, on, limit):
    n = triangles(mesh)
    P = np.concatenate([x for vs in mesh.parts.values() for x in vs[0]])
    print(f'0x{id:08X} {n} triangles, limit {limit} ', P.min(0).round(2), P.max(0).round(2))
    if n > limit:
        sys.exit(f'0x{id:08X} has {n} triangles, over {limit}')
    path = os.path.join(pack, OUT, f'0x{id:08X}.gltf')
    F.write_gltf(path, mesh, weld=True, final=False)
    surfaced(path, on)


def manifest(pack):
    """The [[model]] tables, replacing this script's earlier ones (keeping their fingerprints), before the first
    variant table, and the placed snowmen's [[variant.local]] tables at the end."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    prints = {}
    for kind, ids in (('model', PARTS), (r'variant\.local', PLACED)):
        for id in ids:
            head = rf'^\[\[{kind}\]\]\nid = "0x{id:08X}"\n(fingerprint = "[^"]*"\n)?(?:blocks = [^\n]*\n)?author = "Generated by {TOOL}"\n'
            m = re.search(head, t, re.M)
            if m:
                prints[id] = m.group(1) or ''
                t = re.sub(head + rf'.*?(?=^\[\[(?!{kind}\.lod)|\Z)', '', t, flags=re.S | re.M)
    table = lambda kind, id, blocks='': f'''[[{kind}]]
id = "0x{id:08X}"
{prints.get(id, '')}{blocks}author = "Generated by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

[[{kind}.lod]]
file = "{OUT}/0x{id:08X}.gltf"

'''
    add = ''.join(table('model', id) for id in PARTS)
    at = t.index('\n[[variant')
    t = t[:at + 1] + add + t[at + 1:]
    t = t.rstrip('\n') + '\n\n' + ''.join(table('variant.local', id, f'blocks = {json.dumps(b)}\n') for id, (b, _) in PLACED.items())
    open(path, 'w').write(t.rstrip('\n') + '\n')


if __name__ == '__main__':
    pack = sys.argv[1]
    F.TOOL, F.OUT = TOOL, OUT
    F.MATERIALS = {n: dict(picture=None, repeat=1.0) for n in SURFACES}
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    for id, (build, game) in PARTS.items():
        mesh = build()
        write(pack, id, mesh, {n: (0, LISTS[id].index(SURFACES[n][0])) for n in mesh.parts}, FREE.get(id, 5 * game))
    for id, (_, parts) in PLACED.items():
        write(pack, id, *whole(parts), 1090)
    manifest(pack)
