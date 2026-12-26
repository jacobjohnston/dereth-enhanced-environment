# The pumpkins built full and ribbed: grooves cut where the game's pictures paint them, a dimple at the top and
# bottom and a curling ridged stem, for the Pumpkin Lord and King (part by part, so the game's motions still move
# them), the Pumpkin Kin, the scarecrows' heads, the jack o' lanterns, the Majestic Pumpkin, the pack doll's head, the
# Pumpkin Shield and the marshmallow. The Lord's and the shield's faces are cut through at the outlines their picture
# paints; the shared pumpkin wears many faces, so its own stay painted. Sizes and outlines come from measurements of the
# game's parts. Every material names the game's own surface (glTF extras.retail_surface), so the game's picture swaps
# still change the faces. The pictures are painted here: a smooth waxy rind, the faces carved at outlines traced from
# the game's (tables/pumpkin_faces.json), and a woody stem.
# A pumpkin takes at most five times the game's triangles as a whole.
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
# pumpkins.py <pack folder>
import json, os, re, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import relief
from masonry import blur
from snowmen import tri, unit, merge, turned, triangles

TOOL = 'pumpkins.py'
OUT = 'pumpkins'
TAU = 2 * np.pi

# The painted lines between the ribs, across the picture (0 to 1) at places down it. Every face picture shares them.
DOWN = (0, 0.1, 0.2, 0.3, 0.5, 0.6, 0.7, 0.8, 0.9, 1)
LINES = np.array([(.33, .28, .233, .185, .135, .128, .142, .170, .212, .25), (.385, .35, .315, .282, .236, .234, .243, .254, .283, .31),
                  (.46, .446, .432, .422, .415, .414, .413, .415, .415, .42), (.555, .572, .586, .588, .585, .587, .586, .58, .569, .557),
                  (.60, .645, .684, .72, .76, .766, .758, .741, .716, .69), (.69, .745, .80, .839, .867, .867, .845, .819, .772, .73)])
line = lambda k, v: np.interp(v, DOWN, LINES[k])
# The ribs of the picture the plain skin wears, in turn.
STRIPS = ((1, 2), (4, 5), (2, 3), (0, 1), (3, 4))

# The jack o' lantern's face in its picture, down from its top left corner.
EYE_L = [(.243, .284), (.34, .321), (.453, .419), (.387, .499), (.358, .603), (.344, .489)]
EYE_R = [(.745, .282), (.711, .338), (.656, .449), (.628, .593), (.605, .505), (.541, .411), (.605, .348)]
NOSE = [(.495, .435), (.525, .498), (.54, .58), (.526, .607), (.496, .582), (.463, .606), (.45, .575)]
MOUTH = [(.813, .523), (.838, .60), (.835, .655), (.802, .739), (.762, .775), (.673, .75), (.609, .869), (.581, .862), (.503, .795),
         (.418, .86), (.386, .864), (.322, .75), (.232, .782), (.192, .739), (.155, .648), (.162, .569), (.185, .526), (.178, .61),
         (.235, .712), (.353, .674), (.427, .745), (.493, .672), (.577, .741), (.644, .671), (.763, .705), (.80, .65), (.815, .59)]
FACE = [EYE_L, EYE_R, NOSE, MOUTH]


# --- The body ------------------------------------------------------------------------------------

class Pumpkin:
    """A ribbed pumpkin from its measurements: `z` its foot and shoulder and `cuts` its middle and half widths
    (x, y, rx, ry) a tenth, a quarter, a half, three quarters and nine tenths of the way up. `face` lays its front with
    the face's picture over `face` of its half width; `ribs` counts the others, and `closed` floors
    the dimple where a stem doesn't cover it."""
    LEVELS = (0.1, 0.25, 0.5, 0.75, 0.9)
    # Each ring: how far up, its width beside the measured one there, its place down the picture, its grooves' depth.
    ROWS = ((0.07, 0.0, 1.0, 0.0), (0.0, 0.7, 0.95, 0.11), (0.19, 1.05, 0.8, 0.09), (0.5, 1.03, 0.5, 0.08),
            (0.79, 1.13, 0.22, 0.1), (0.985, 0.95, 0.06, 0.16), (0.89, 0.3, 0.0, 0.1))
    BARE = ((0.98, 0.7, 0.06, 0.12), (0.955, 0.2, 0.0, 0.1))         # a top with no stem, rounder
    DIP = (0, -0.03, -0.01, 0, 0.012, 0.035, 0.0)       # how far its grooves sink at each ring, in its half width

    def __init__(self, z, cuts, ribs, face=0.0, turn=0.0, bare=False, closed=False):
        self.z, self.closed, cuts = z, bare or closed, np.asarray(cuts, float)
        at = lambda f: np.array([np.interp(f, self.LEVELS, c) for c in cuts.T])
        self.rows = []
        for (f, wide, v, groove), dip in zip(self.ROWS[:5] + self.BARE if bare else self.ROWS, self.DIP):
            x, y, rx, ry = at(min(max(f, 0.1), 0.9))
            self.rows.append((x, y, rx * wide, ry * wide, z[0] + (z[1] - z[0]) * f, v, groove, dip * at(0.5)[2] * (0.5 if bare else 1)))
        self.rows = np.array(self.rows)
        if face:
            front = np.degrees(np.arcsin(np.clip((LINES[:, 4] - 0.5) / face, -0.9, 0.9)))
            rest = np.array([1.0, 1.22, 1.33, 1.3, 1.22, 1.3, 1.33, 1.22, 1.0])[:ribs] if ribs == 9 else np.ones(ribs)
            cut = np.r_[front, front[-1] + np.cumsum(rest) / rest.sum() * (360 + front[0] - front[-1])]
            self.pieces = [('face', k, k + 1) for k in range(5)] + [('skin', *STRIPS[k % 5]) for k in range(ribs)]
        else:
            lean = np.array([0.0, 1.6, -1.2, 0.8, -1.7, 1.1])
            cut = turn + np.arange(ribs + 1) * 360 / ribs + np.r_[[lean[k % 6] for k in range(ribs)], lean[0]]
            self.pieces = [('skin', *STRIPS[k % 5]) for k in range(ribs)]
        self.cuts = np.radians(cut)
        self.ribs = len(self.pieces)

    def rib(self, a):
        """The rib at angle `a` (0 in front, on round to its left hand) and how far across it."""
        k = int(np.clip(np.searchsorted(self.cuts, a, 'right') - 1, 0, self.ribs - 1))
        return k, (a - self.cuts[k]) / (self.cuts[k + 1] - self.cuts[k])

    def row(self, w):
        """The ring `w` of the way through the rings, on a smooth curve through them."""
        i = int(np.clip(np.floor(w), 0, len(self.rows) - 2))
        t = w - i
        p = [self.rows[np.clip(i + k, 0, len(self.rows) - 1)] for k in (-1, 0, 1, 2)]
        return p[1] + 0.5 * t * (p[2] - p[0] + t * (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3] + t * (3 * (p[1] - p[2]) + p[3] - p[0])))

    def at(self, a, w):
        x, y, rx, ry, z, v, groove, dip = self.row(w)
        low = 1 - np.sin(np.pi * np.clip(self.rib(a)[1], 0, 1)) ** 0.7
        k = 1 - groove * low
        return np.array([x + rx * k * np.sin(a), y - ry * k * np.cos(a), z - dip * low])

    def normal(self, a, w):
        k, s = self.rib(a)
        wide = self.cuts[k + 1] - self.cuts[k]
        a = self.cuts[k] + wide * np.clip(s, 0.1, 0.9)          # each side of a groove faces its own way
        w = np.clip(w, 0.12, len(self.rows) - 1.12)
        e = 0.05
        n = unit(np.cross(self.at(a + wide * e, w) - self.at(a - wide * e, w), self.at(a, w + e) - self.at(a, w - e)))
        return n

    def uv(self, a, w, k=None):
        if k is None:
            k = self.rib(a)[0]
        s = (a - self.cuts[k]) / (self.cuts[k + 1] - self.cuts[k])
        _, l, r = self.pieces[k]
        v = self.row(w)[5]
        return ((1 - s) * line(l, v) + s * line(r, v), v)

    def place(self, u, v):
        """Where the face's picture falls on the front."""
        w = 1.0
        lo, hi = 1.0, 5.0
        for _ in range(40):
            w = (lo + hi) / 2
            lo, hi = (w, hi) if self.row(w)[5] > v else (lo, w)
        ls = [line(k, v) for k in range(6)]
        return np.interp(u, ls, self.cuts[:6]), w

    def corner(self, mesh, pts, mats=None):
        """One triangle through (angle, ring) places, all on one rib, each corner facing as that rib does there."""
        mid = np.mean([p[0] for p in pts])
        k = self.rib(mid)[0]
        near = [(p[0] + (mid - p[0]) * 0.02, p[1]) for p in pts]
        N = [self.normal(*p) for p in near]
        tri(mesh, self.pieces[k][0], [self.at(*p) for p in pts], N, [self.uv(*p, k) for p in pts])

    def draw(self, mesh, cut_face=0.0):
        """Its ribs, two faces across each. `cut_face` cuts the face through, that deep."""
        last = len(self.rows) - 1
        for k in range(self.ribs):
            g, h = self.cuts[k], self.cuts[k + 1]
            c = (g + h) / 2
            carved = cut_face and k < 5
            self.corner(mesh, [(g, 1), (h, 1), (c, 0)])
            for t in ([(g, 1), (h, 1), (c, 2)], [(g, 1), (g, 2), (c, 2)], [(h, 1), (h, 2), (c, 2)]):
                if not carved:
                    self.corner(mesh, t)
            for w in (2, 3, 4):
                if carved and w < 4:
                    continue
                self.corner(mesh, [(g, w), (c, w), (c, w + 1)]); self.corner(mesh, [(g, w), (c, w + 1), (g, w + 1)])
                self.corner(mesh, [(c, w), (h, w), (h, w + 1)]); self.corner(mesh, [(c, w), (h, w + 1), (c, w + 1)])
            for t in ([(g, last), (h, last), (c, last - 1)], [(g, last), (g, last - 1), (c, last - 1)], [(h, last), (h, last - 1), (c, last - 1)]):
                self.corner(mesh, t)
        if self.closed:
            x, y, _, _, z = self.rows[-1][:5]
            for k in range(self.ribs):
                P = [np.array([x, y, z - 0.02 * (self.z[1] - self.z[0])]), self.at(self.cuts[k], last), self.at(self.cuts[k + 1], last)]
                tri(mesh, 'skin', P, [(0, 0, 1.0)] * 3, [(0.5, 0.01), (0.45, 0.03), (0.55, 0.03)])
        if cut_face:
            self.carve(mesh, cut_face)

    def carve(self, mesh, deep):
        """The front between its foot and shoulder with the eyes, nose and mouth cut through it, each closed behind by a
        floor laid with the same place in the picture."""
        lo, hi = 1.0, 4.0
        holes = [[self.place(*p) for p in h] for h in FACE]
        pts, edges = [], []
        def put(p):
            pts.append((float(p[0]), float(p[1])))
            return len(pts) - 1
        g = [c for k in range(5) for c in (self.cuts[k], (self.cuts[k] + self.cuts[k + 1]) / 2)] + [self.cuts[5]]
        for a in g[::2]:
            put((a, lo))
        for a in g:
            put((a, hi))
        for w in (2.0, 3.0):
            put((g[0], w)); put((g[-1], w))
        for h in holes:
            ids = [put(p) for p in h]
            edges += list(zip(ids, ids[1:] + ids[:1]))
        fixed = np.array(pts)
        scale = np.array([1.0, 0.45])
        for w in (1.5, 2.0, 2.5, 3.0, 3.5):
            for a in g[1:-1]:
                if any(inside((a, w), h) for h in holes) or np.linalg.norm((fixed - (a, w)) * scale, axis=1).min() < 0.075:
                    continue
                put((a, w))
        for t in delaunay(np.array(pts) * scale, edges):
            mid = tuple(np.mean([pts[i] for i in t], 0))
            if any(inside(mid, h) for h in holes):
                continue
            P = [self.at(*pts[i]) for i in t]
            N, U = [], []
            for i in t:
                a, w = pts[i]
                N.append(self.normal(a + (mid[0] - a) * 0.1, w)); U.append(self.uv(a, w, min(self.rib(a)[0], 4)))
            tri(mesh, 'face', P, N, U)
        for h, picture in zip(holes, FACE):
            rim = [self.at(*p) for p in h]
            # Shallower and rising toward the chin, which turns in under the lower lip.
            low = [np.clip((p[1] - 0.72) / 0.08, 0, 1) for p in picture]
            cut_through(mesh, picture, rim, [p + (0, deep * (1 - 0.5 * k), 0.08 * deep * k) for p, k in zip(rim, low)])


def inside(p, poly):
    return sum((a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]
               for a, b in zip(poly, [*poly[1:], poly[0]])) % 2 == 1


def cut_through(mesh, picture, rim, floor):
    """A hole's sides from its `rim` in to its `floor`, and the floor, laid with the place in the picture it was cut from."""
    n = len(rim)
    for i in range(n):
        j = (i + 1) % n
        a, b = np.array(picture[i]), np.array(picture[j])
        out = np.array([b[1] - a[1], a[0] - b[0]])
        out = out / (np.linalg.norm(out) + 1e-9)
        if inside((a + b) / 2 + out * 0.004, picture):
            out = -out
        P = [rim[i], rim[j], floor[j], floor[i]]
        f = unit(np.cross(P[1] - P[0], P[2] - P[0]))
        f = f if np.dot(f, (-out[0], 0, out[1])) > 0 else -f
        w = min(np.linalg.norm(b - a), 0.06)
        U = [(0.015, 0.012), (0.015 + w, 0.012), (0.015 + w, 0.075), (0.015, 0.075)]        # the painted flesh
        for t in ((0, 1, 2), (0, 2, 3)):
            tri(mesh, 'face', [P[k] for k in t], [f] * 3, [U[k] for k in t])
    for t in ears(picture):
        tri(mesh, 'face', [floor[i] for i in t], [(0, -1.0, 0)] * 3, [np.array(picture[i]) for i in t])


def ears(poly):
    """A polygon in triangles."""
    P = [np.array(p) for p in poly]
    area = sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(P, P[1:] + P[:1]))
    idx, out = list(range(len(P))), []
    x = lambda a, b, c: ((b - a)[0] * (c - a)[1] - (b - a)[1] * (c - a)[0]) * np.sign(area)
    while len(idx) > 3:
        best = None
        for n in range(len(idx)):
            i, j, k = idx[n - 1], idx[n], idx[(n + 1) % len(idx)]
            if x(P[i], P[j], P[k]) <= 1e-9 or any(min(x(P[i], P[j], P[m]), x(P[j], P[k], P[m]), x(P[k], P[i], P[m])) > -1e-9
                                                  for m in idx if m not in (i, j, k)):
                continue
            size = np.linalg.norm(P[i] - P[k])
            if best is None or size < best[0]:
                best = (size, n, (i, j, k))
        out.append(best[2])
        idx.pop(best[1])
    return out + [tuple(idx)]


def delaunay(P, edges):
    """The triangles through points in the plane that keep the given edges."""
    c, r = P.mean(0), np.ptp(P, 0).max() * 20
    Q = np.r_[P + np.random.default_rng(5).normal(size=P.shape) * 1e-7, [c + (-r, -r), c + (r, -r), c + (0, r)]]
    n = len(P)
    area = lambda a, b, d: (Q[b] - Q[a])[0] * (Q[d] - Q[a])[1] - (Q[b] - Q[a])[1] * (Q[d] - Q[a])[0]
    def within(t, p):
        a, b, d = (Q[i] - Q[p] for i in t)
        m = np.linalg.det([[*a, a @ a], [*b, b @ b], [*d, d @ d]])
        return m * np.sign(area(*t)) > 0
    T = {(n, n + 1, n + 2)}
    for p in range(n):
        bad = [t for t in T if within(t, p)]
        rim = {}
        for t in bad:
            for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                k = tuple(sorted(e)); rim[k] = rim.get(k, 0) + 1
        T -= set(bad)
        T |= {(*e, p) for e, m in rim.items() if m == 1}
    crosses = lambda a, b, c, d: len({a, b, c, d}) == 4 and area(a, b, c) * area(a, b, d) < 0 and area(c, d, a) * area(c, d, b) < 0
    for a, b in edges:
        for _ in range(200):
            hit = None
            for t in T:
                for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                    if crosses(a, b, *e):
                        pair = [s for s in T if e[0] in s and e[1] in s]
                        far = [next(i for i in s if i not in e) for s in pair]
                        if len(pair) == 2 and crosses(*far, *e):
                            hit = (pair, far, e); break
                if hit:
                    break
            if not hit:
                break
            pair, far, e = hit
            T -= set(pair)
            T |= {(*far, e[0]), (*far, e[1])}
    return [t for t in T if max(t) < n]


# --- The stem ------------------------------------------------------------------------------------

# The game's stem: up out of the dimple, back over and curling down to its tip, with its thickness.
STEM = [((0.004, 0.0, 0.112), 0.054), ((0.006, 0.004, 0.152), 0.033), ((0.012, 0.016, 0.2), 0.0225), ((0.024, 0.048, 0.236), 0.0195),
        ((0.032, 0.085, 0.241), 0.0165), ((0.021, 0.114, 0.223), 0.013), ((0.008, 0.128, 0.203), 0.009)]


def stem(mesh, spine, sides=5, twist=20.0, end=True):
    """A ridged stem along `spine` [(place, thickness)], flat between its ridges, turning a little as it goes. Each side
    wears one furrow of the picture, from one painted ridge to the next."""
    spine = [(np.asarray(p, float), r) for p, r in spine]
    strips = [(.25, .51), (.51, .80), (.80, .51), (.51, .25)]
    n = len(spine)
    long = np.cumsum([0] + [np.linalg.norm(b[0] - a[0]) for a, b in zip(spine, spine[1:])])
    side = np.array([1.0, 0.0, 0.0])
    rings = []
    for i, (p, r) in enumerate(spine):
        d = unit(spine[min(i + 1, n - 1)][0] - spine[max(i - 1, 0)][0])
        side = unit(side - d * (side @ d))
        other = np.cross(d, side)
        ang = np.radians(twist * i) + np.arange(sides) / sides * TAU
        rings.append([(p + r * (np.cos(a) * side + np.sin(a) * other), np.cos(a) * side + np.sin(a) * other) for a in ang])
    v = lambda i: 0.97 - 0.93 * long[i] / long[-1]
    for i in range(n - 1):
        for j in range(sides):
            k = (j + 1) % sides
            P = [rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]]
            f = unit(np.cross(P[1][0] - P[0][0], P[3][0] - P[0][0]))
            if f @ (P[0][1] + P[1][1]) < 0:
                f = -f
            a, b = strips[j % 4]
            U = [(a, v(i)), (b, v(i)), (b, v(i + 1)), (a, v(i + 1))]
            N = [unit(f + 0.45 * q[1]) for q in P]
            for t in ((0, 1, 2), (0, 2, 3)):
                tri(mesh, 'stem', [P[m][0] for m in t], [N[m] for m in t], [U[m] for m in t])
    if end:
        tip = rings[-1]
        d = unit(spine[-1][0] - spine[-2][0])
        for j in range(1, sides - 1):
            tri(mesh, 'stem', [tip[0][0], tip[j][0], tip[j + 1][0]], [d] * 3, [(.3, .05), (.4, .05), (.35, .1)])


def stood(scale, at, spine=STEM, thick=None):
    """The game's stem at another size and place."""
    s = np.asarray(scale, float) * np.ones(3)
    return [(np.asarray(p) * s + at, r * (thick or np.cbrt(np.prod(s)))) for p, r in spine]


# --- The game's pumpkins -------------------------------------------------------------------------

# The pumpkin nearly every setup shares: the kin, the jack o' lanterns, the great and golden ones.
SHARED = dict(z=(-0.133, 0.152), cuts=[(.0075, -.0025, .152, .121), (.0075, -.0025, .201, .162), (.0075, -.0025, .2085, .1725),
                                       (.0075, -.004, .164, .139), (.0075, -.001, .093, .080)])


def shared(face=True, scale=(1, 1, 1), at=(0, 0, 0), wide=0.5, cut=0.0):
    s, at = np.asarray(scale, float) * np.ones(3), np.asarray(at, float)
    z = [k * s[2] + at[2] for k in SHARED['z']]
    cuts = [(x * s[0] + at[0], y * s[1] + at[1], rx * s[0], ry * s[1]) for x, y, rx, ry in SHARED['cuts']]
    m = F.Mesh()
    p = Pumpkin(z, cuts, 9 if face else 14, face=wide if face else 0.0, turn=-12.0)
    p.draw(m, cut_face=cut)
    stem(m, stood(s, at))
    return m


def beaked():
    """The pack doll's head, its beak where the game puts it."""
    m = shared(scale=0.711, at=(0.0, 0.0, 0.0126))
    top, tip, low, root = (0, -.131, .046), (0, -.168, .004), (0, -.111, -.013), (0, -.101, .052)
    at = lambda k, z, y: np.array([k, y, z])
    left, right = np.array([-.039, -.118, .011]), np.array([.039, -.118, .011])
    for s, side in ((-1.0, left), (1.0, right)):
        cheek = np.array([s * .021, -.147, .024])
        gape = np.array([s * .021, -.143, .001])
        N = {'top': (s * .35, -.5, .8), 'tip': (s * .3, -.9, .1), 'low': (s * .3, -.4, -.8), 'side': (s * .95, -.3, .1), 'cheek': (s * .6, -.6, .5),
             'gape': (s * .5, -.6, -.5), 'root': (0, -.3, 1.0)}
        P = {'top': top, 'tip': tip, 'low': low, 'side': side, 'cheek': cheek, 'gape': gape, 'root': root}
        U = {'top': (.05, .05), 'tip': (.01, .12), 'low': (.1, .18), 'side': (.12, .15), 'cheek': (.055, .1), 'gape': (.06, .15), 'root': (.13, .06)}
        for t in (('root', 'top', 'side'), ('top', 'cheek', 'side'), ('top', 'tip', 'cheek'), ('cheek', 'tip', 'gape'), ('cheek', 'gape', 'side'),
                  ('gape', 'tip', 'low'), ('gape', 'low', 'side')):
            tri(m, 'beak', [P[k] for k in t], [unit(N[k]) for k in t], [U[k] for k in t])
    return m


# The Pumpkin Lord's parts, each of one to three pumpkins: foot and shoulder, the middle and half widths at five
# levels, the ribs, and a stem.
LORD = {
    0x01003D32: [dict(z=(-.158, .33), ribs=13, cuts=[(-.081, -.007, .297, .236), (-.022, -.006, .395, .312), (.031, -.007, .458, .391), (.036, -.012, .383, .337), (.075, -.014, .19, .246)])],
    0x01003D33: [dict(z=(-.438, .005), ribs=10, cuts=[(-.175, .011, .1, .098), (-.191, .012, .16, .145), (-.2, .012, .179, .156), (-.18, .015, .138, .13), (-.171, .014, .109, .08)])],
    0x01003D34: [dict(z=(-.925, -.35), ribs=11, cuts=[(-.076, .025, .135, .116), (-.088, .001, .203, .195), (-.107, .004, .259, .247), (-.102, .013, .25, .226), (-.106, .033, .158, .146)],
                      stem=([(-.17, .062, -.385), (-.168, .06, -.35), (-.17, .064, -.325)], (.05, .032, .024))),
                 dict(z=(-.335, .1), ribs=9, cuts=[(-.194, .092, .101, .1), (-.2, .094, .147, .136), (-.203, .096, .149, .16), (-.215, .091, .127, .134), (-.202, .087, .081, .113)])],
    0x01003D35: [dict(z=(-.029, .412), ribs=11, cuts=[(.0, .074, .156, .148), (.004, .079, .209, .193), (.002, .079, .235, .219), (.005, .075, .188, .182), (.006, .077, .108, .11)])],
    0x01003D36: [dict(z=(-.336, -.125), ribs=9, cuts=[(.139, .01, .06, .067), (.148, .01, .093, .094), (.15, .01, .104, .103), (.147, .008, .082, .085), (.139, .011, .052, .048)],
                      stem=([(.113, .01, -.15), (.108, .02, -.115), (.103, .04, -.077), (.106, .068, -.068), (.1, .094, -.093)], (.032, .018, .0125, .0105, .006)))],
    0x01003D37: [dict(z=(-.634, .125), ribs=11, cuts=[(.081, .012, .154, .189), (.054, .012, .193, .2), (.054, .011, .212, .218), (.062, .003, .167, .179), (.072, .008, .132, .142)]),
                 dict(z=(-.672, -.418), ribs=9, cuts=[(.27, -.18, .087, .075), (.275, -.179, .108, .098), (.273, -.176, .121, .109), (.266, -.174, .09, .086), (.259, -.177, .055, .05)],
                      stem=([(.249, -.176, -.44), (.246, -.18, -.395), (.24, -.2, -.352), (.235, -.232, -.344), (.248, -.262, -.367)], (.036, .021, .0145, .012, .007)))],
    0x01003D38: [dict(z=(-.437, -.022), ribs=10, cuts=[(-.118, .016, .109, .128), (-.123, .018, .157, .15), (-.139, .022, .174, .161), (-.17, .018, .153, .13), (-.178, .018, .108, .1)])],
    0x01003D39: [dict(z=(-.667, .085), ribs=11, cuts=[(-.124, -.049, .218, .238), (-.128, -.054, .273, .293), (-.134, -.045, .288, .306), (-.136, -.028, .203, .224), (-.132, -.018, .128, .14)])],
    0x01003D4B: [dict(z=(-.418, .21), ribs=11, cuts=[(.23, .019, .14, .134), (.221, .032, .244, .227), (.22, .047, .287, .271), (.233, .035, .234, .233), (.247, .031, .176, .157)]),
                 dict(z=(-.498, -.314), ribs=7, cuts=[(.048, .156, .063, .053), (.041, .162, .079, .063), (.043, .165, .09, .073), (.041, .162, .066, .06), (.043, .16, .036, .034)]),
                 dict(z=(-.665, -.37), ribs=9, cuts=[(.207, -.121, .085, .085), (.206, -.123, .14, .118), (.207, -.12, .152, .138), (.206, -.128, .118, .108), (.2, -.138, .068, .071)],
                      stem=([(.18, -.165, -.4), (.175, -.183, -.365), (.182, -.186, -.332)], (.036, .021, .013)))],
    0x01003D4C: [dict(z=(-.745, -.1), ribs=11, cuts=[(.044, .0, .14, .103), (.04, .008, .202, .149), (.05, .007, .22, .159), (.033, .005, .167, .131), (.039, .006, .114, .07)]),
                 dict(z=(-1.02, -.612), ribs=9, cuts=[(.122, -.202, .099, .092), (.122, -.203, .132, .123), (.122, -.203, .141, .134), (.122, -.205, .11, .105), (.122, -.2, .06, .06)],
                      stem=([(.121, -.2, -.64), (.123, -.19, -.59), (.13, -.168, -.515), (.146, -.156, -.476), (.166, -.136, -.505)], (.04, .023, .0165, .013, .007)))],
}


def lord(id):
    m = F.Mesh()
    for k, p in enumerate(LORD[id]):
        Pumpkin(p['z'], p['cuts'], p['ribs'], turn=7.0 * k - 13.0, bare='stem' not in p, closed=True).draw(m)
        if 'stem' in p:
            stem(m, list(zip(*p['stem'])), sides=4)
    return m


# The Lord's head: the shared pumpkin made broader, its face cut through.
HEAD = dict(scale=(2.018, 2.323, 1.706), at=(-0.010, -0.038, -0.020), wide=0.433)


# --- The shield and the marshmallow --------------------------------------------------------------

# The shield's outline from above its stem round one side to its foot, and how wide the painted pumpkin is down its
# picture (half its width).
RIM = [(0, .285), (.05, .3), (.15, .323), (.28, .29), (.345, .235), (.38, .165), (.4, .085), (.41, 0), (.4, -.09), (.37, -.18), (.325, -.255),
       (.26, -.31), (.19, -.334), (.12, -.34), (.05, -.328), (0, -.32)]
PAINTED = ((0, .1, .2, .3, .54, .7, .8, .9, 1), (.1, .23, .345, .415, .485, .465, .43, .35, .24))


def shield():
    """A pumpkin's front as a shield, domed and ribbed where its picture paints the ribs, the face cut through to a
    floor behind."""
    m = F.Mesh()
    rim = RIM + [(-x, z) for x, z in RIM[-2:0:-1]]
    flat = lambda x, z: (.5 + 1.19 * x, .515 - 1.42 * z)
    back = lambda u, v: ((u - .5) / 1.19, (.515 - v) / 1.42)
    def uv(x, z):
        u, v = flat(x, z)
        v = np.clip(v, .03, .97)
        e, d = np.interp(v, *PAINTED) - .01, u - .5
        # The painted pumpkin narrows sooner than the shield: its outer ribs spread to the rim.
        far = 1.19 * np.interp(-z, [-q for _, q in RIM[2:-2]], [q for q, _ in RIM[2:-2]])
        k = .55 * e
        return (.5 + np.sign(d) * (abs(d) if abs(d) < k or far < e else min(k + (e - k) * (abs(d) - k) / (far - k), e)), v)
    polar = np.array([(np.arctan2(x, z), np.hypot(x, z)) for x, z in rim])
    polar = polar[np.argsort(polar[:, 0])]
    out = lambda x, z: np.hypot(x, z) / np.interp(np.arctan2(x, z), polar[:, 0], polar[:, 1], period=TAU)
    def rise(x, z, side=0.0):
        q = min(out(x, z), 1.0)
        u, v = flat(x, z)
        ls = [.5 - .5, *(line(k, v) for k in range(6)), 1.0]
        i = int(np.clip(np.searchsorted(ls, u + side) - 1, 0, 6))
        s = np.clip((u - ls[i]) / (ls[i + 1] - ls[i]), 0, 1)
        s = s / 2 if i == 6 else (1 + s) / 2 if i == 0 else s
        low = 1 - np.sin(np.pi * s) ** .7
        return -.001 - (.103 - .02 * low) * (1 - q ** 2.6) ** .75
    def face_at(x, z, to):
        e = .004
        to = np.asarray(to, float) - (x, z)
        x, z = np.array([x, z]) + to / (np.linalg.norm(to) + 1e-9) * .007
        k = min(1.0, .985 / max(out(x, z), 1e-9))
        x, z = x * k, z * k
        gx, gz = (rise(x + e, z) - rise(x - e, z)) / 2 / e, (rise(x, z + e) - rise(x, z - e)) / 2 / e
        return unit((np.clip(gx, -3, 3), -1.0, np.clip(gz, -3, 3)))
    pts, edges = list(rim), []
    n = len(rim)
    edges += [(i, (i + 1) % n) for i in range(n)]
    holes = []
    for h in FACE:
        h = [back(*p) for p in h]
        ids = range(len(pts), len(pts) + len(h))
        pts += h; holes.append(h)
        edges += list(zip(ids, [*ids[1:], ids[0]]))
    fixed = np.array(pts)
    for v in np.linspace(.08, .97, 11):
        ls = [line(k, v) for k in range(6)]
        for u in sorted([*ls, *((a + b) / 2 for a, b in zip(ls, ls[1:])), ls[0] / 2, (1 + ls[-1]) / 2]):
            x, z = back(u, v)
            if out(x, z) < .97 and not any(inside((x, z), h) for h in holes) and np.linalg.norm(fixed - (x, z), axis=1).min() > .02:
                pts.append((x, z))
    for x, z in rim:
        for k in (.93, ):
            if np.linalg.norm(np.array(pts[n:]) - (x * k, z * k), axis=1).min() > .012:
                pts.append((x * k, z * k))
    P = np.array(pts)
    for t in delaunay(P, edges):
        mid = P[list(t)].mean(0)
        if any(inside(mid, h) for h in holes) or not inside(mid, rim):
            continue
        tri(m, 'face', [(P[i][0], rise(*P[i]), P[i][1]) for i in t], [face_at(*P[i], mid) for i in t], [uv(*P[i]) for i in t])
    floor = -.018
    for h, picture in zip(holes, FACE):
        cut_through(m, picture, [np.array([x, rise(x, z), z]) for x, z in h], [np.array([x, floor, z]) for x, z in h])
    for t in ears(rim):
        tri(m, 'skin', [(rim[i][0], -.001, rim[i][1]) for i in t], [(0, 1.0, 0)] * 3, [uv(*rim[i]) for i in t])
    s = F.Mesh()
    stem(s, [((0, -.036, .262), .062), ((0, -.036, .305), .046), ((.003, -.036, .345), .037), ((.012, -.036, .388), .035)], sides=7, twist=6)
    for v, nn, u in zip(*s.parts['stem']):
        m.add('stem', v * (1, .55, 1), unit(nn * (1, 1.8, 1)), u)
    return m


def marshmallow():
    """The marshmallow, puffed up round its edge."""
    m = F.Mesh()
    n = 14
    ang = (np.arange(n + 1) + .5) / n * TAU
    ring = lambda k, z: [np.array([.118 * k * np.sign(c) * abs(c) ** .9, .102 * k * np.sign(s) * abs(s) ** .9, z]) for c, s in zip(np.cos(ang), np.sin(ang))]
    uv = lambda p: (.5 + 3.95 * p[0], .54 - 3.95 * p[1])
    foot, mid, top = ring(.88, -.002), ring(1.0, .02), ring(.8, .046)
    way = lambda r, z: [unit((p[0], p[1] * 1.3, z * .1)) for p in r]
    for (a, na), (b, nb) in (((foot, way(foot, -1)), (mid, way(mid, .15))), ((mid, way(mid, .15)), (top, way(top, 1.6)))):
        for j in range(n):
            for t in (((a, na, j), (a, na, j + 1), (b, nb, j + 1)), ((a, na, j), (b, nb, j + 1), (b, nb, j))):
                tri(m, 'face', [q[k] for q, _, k in t], [w[k] for _, w, k in t], [uv(q[k]) for q, _, k in t])
    up = way(top, 1.6)
    for j in range(n):
        tri(m, 'face', [(0, 0, .052), top[j], top[j + 1]], [(0, 0, 1.0), up[j], up[j + 1]], [uv((0, 0)), uv(top[j]), uv(top[j + 1])])
        if 0 < j < n - 1:
            tri(m, 'face', [foot[0], foot[j], foot[j + 1]], [(0, 0, -1.0)] * 3, [uv(foot[0]), uv(foot[j]), uv(foot[j + 1])])
    return m


# --- Writing it out ------------------------------------------------------------------------------

ALL, PLAIN = ('skin', 'face', 'stem'), ('skin', 'stem')
# Each part, its maker, the game's triangles, and the surfaces it lists in order.
PARTS = {
    0x01001E41: (shared, 66, ALL),
    0x010027B6: (lambda: shared(at=(0, 0, 0.08)), 66, ALL),
    0x01001E1E: (lambda: shared(at=(0, -0.02, 0.145)), 66, ALL),       # the scarecrow's head
    0x01002E86: (lambda: shared(face=False), 66, PLAIN),
    0x01003D29: (shared, 66, ALL),
    0x01003D1C: (lambda: shared(scale=2.875, at=(0, 0, 0.6415)), 66, ALL),
    0x01003D21: (lambda: shared(scale=1.486, at=(-0.015, 0, 0.798)), 66, ALL),
    0x01003F2A: (beaked, 72, ALL + ('beak',)),
    0x01003D3A: (lambda: shared(**HEAD, cut=0.09), 66, ALL),
    0x01004087: (shield, 281, ('stem', 'skin', 'face')),
    0x01003D52: (marshmallow, 20, ('face',)),
    **{id: (lambda id=id: lord(id), n, PLAIN) for id, n in {0x01003D32: 46, 0x01003D33: 36, 0x01003D34: 101, 0x01003D35: 46, 0x01003D36: 66,
        0x01003D37: 102, 0x01003D38: 36, 0x01003D39: 54, 0x01003D4B: 131, 0x01003D4C: 118}.items()},
}
LORDS = (0x01003D3A, *LORD)       # held to five times as a whole
# The pumpkins a landblock's own file places, which the client draws whole: the blocks they stand in, the part, its size
# and how it rests (place, then turn as w, x, y, z). Only there, as a whole model keeps the one face: elsewhere the
# same setups are the jack o' lanterns with faces of their own.
SITTING = ((0, 0, 0.1325), (1, 0, 0, 0))
PLACED = {
    0x02000949: (['0x2B11', '0xB381'], 0x01001E41, 1, SITTING),
    0x0200094C: (['0x5651', '0x6143', '0xA1A4', '0xB687'], 0x01001E41, 1, SITTING),
    0x0200097A: (['0x6143', '0xB687'], 0x01001E41, 1, SITTING),
    0x02000F60: (['0x6345', '0x88BF'], 0x01002E86, 1, SITTING),
    0x020014C7: (['0x005B'], 0x01001E41, 1, ((0, 0, 0.135), (0.9639, -0.2664, 0, 0))),
    0x020014CB: (['0x00AF'], 0x01001E41, 4, SITTING),
}


def whole(id):
    _, part, size, (at, q) = PLACED[id]
    m = F.Mesh()
    merge(m, PARTS[part][0](), turned(q), size, at)
    return m


def surfaced(path, order):
    """Gives the written model's materials the game's own surfaces, by their places in the part's list."""
    doc = json.load(open(path))
    for m in doc['materials']:
        name = m['name']
        m.clear()
        m.update({'name': name, 'extras': {'retail_part': 0, 'retail_surface': order.index(name)}})
    for k in ('images', 'textures', 'samplers'):
        doc.pop(k, None)
    open(path, 'w').write(json.dumps(doc, indent=1))


# --- The rind ------------------------------------------------------------------------------------

# The pumpkins' pictures and their fingerprints: the skin, the faces it wears and the stem.
SKIN, GRIN, STALK = '0x050019F4', '0x050019F5', '0x050019F7'
PRINTS = {SKIN: '128x128 00043e7f7f7e3c00', GRIN: '128x128 000019ffff7e7c00', '0x050019FE': '128x128 003c467f7f563c00',
          '0x050019FF': '128x128 003e6643676e3c00', '0x05002D09': '128x128 002c469fff5a7e10', '0x05002D0A': '128x128 003c66fffb7e7a10',
          '0x05002D0B': '128x128 002442ffff5a7e18', '0x05002D0C': '128x128 002402bdff4a7e18', STALK: '32x32 00000a5a5a7f7fff'}
SIZE = 512
rgb = lambda *c: np.array(c, float) / 255
CREST, FLANK, GROOVE, FIBRE, FLECK = rgb(212, 104, 22), rgb(188, 76, 13), rgb(112, 38, 9), rgb(230, 142, 52), rgb(232, 180, 112)
CROWN, FLESH, HOLLOW, EMBER = rgb(64, 80, 28), rgb(246, 186, 92), rgb(18, 6, 3), rgb(94, 16, 5)
# Where in a face's picture its cut flesh is painted: a corner no pumpkin wears.
FLESH_AT = 0.09
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
mix = lambda a, b, k: a + (b - a) * np.asarray(k)[..., None]


def noise(rng, q, v, across, down):
    """Smooth noise -1 to 1 at (q, v), `across` and `down` lumps to one of each."""
    g = rng.normal(size=(int(9 * across) + 8, int(1.3 * down) + 8))
    n = ndimage.map_coordinates(g, [(q + 2) * across + 3, (v + 0.1) * down + 3], order=3, mode='reflect')
    return np.tanh(n / 1.4)


def skin():
    """The rind over the whole picture, its ribs where the lines are: color, height and roughness."""
    n = SIZE * 2
    v, u = (np.mgrid[:n, :n] + 0.5) / n
    ls = np.array([ndimage.gaussian_filter1d(line(k, v[:, 0]), n * 0.02) for k in range(6)])
    ls = np.array([2.7 * ls[0] - 1.7 * ls[1], 1.9 * ls[0] - 0.9 * ls[1], *ls, 1.9 * ls[5] - 0.9 * ls[4], 2.7 * ls[5] - 1.7 * ls[4]])
    q = np.array([np.interp(u[i], ls[:, i], np.arange(-2, 8)) for i in range(n)])
    s = q % 1
    low = 1 - np.sin(np.pi * s) ** 0.55
    rng = np.random.default_rng(31)
    fibre = 0.6 * noise(rng, q, v, 34, 5) + 0.4 * noise(rng, q, v, 80, 11)
    c = mix(FLANK, CREST, np.sin(np.pi * s) ** 1.5)
    c = mix(c, FIBRE, 0.34 * step(-0.1, 1, fibre)) * (1 + 0.1 * np.minimum(fibre, 0) + 0.025 * noise(rng, q, v, 0.8, 3))[..., None]
    c = mix(c, GROOVE, 0.85 * step(0.25, 1, low))
    # Pale flecks, longer than wide, along the ribs.
    dots = np.zeros((n, n))
    for x, y, long in zip(rng.uniform(0, n, 900), rng.uniform(0.12 * n, n, 900), rng.uniform(1.5, 5, 900)):
        i, j = int(y), int(x)
        a = slice(max(i - 14, 0), i + 15), slice(max(j - 5, 0), j + 6)
        a = tuple(slice(*b.indices(n)) for b in a)
        Y, X = np.mgrid[a]
        k = q[min(i, n - 1), min(j, n - 1)]
        dots[a] = np.maximum(dots[a], np.exp(-((Y - y) / long) ** 2 - ((X - x) / 1.3) ** 2) * (0.35 + 0.65 * (abs(k % 1 - 0.5) < 0.38)))
    c = mix(c, FLECK, 0.4 * dots)
    # Green runs down from the stem, furthest in the grooves, and the foot is a little dull.
    run = v - 0.1 * low - 0.035 * noise(rng, q, v, 7, 1.5) - 0.02 * fibre
    green = 1 - step(0.03, 0.2, run)
    c = mix(c, CROWN * (1 + 0.25 * fibre[..., None]), 0.92 * green)
    c = mix(c, GROOVE, 0.35 * step(0.82, 1.0, v))
    h = 0.5 * fibre - 0.8 * dots
    return u, v, c, h, 0.3 + 0.14 * step(0.3, 1, low) + 0.03 * fibre + 0.15 * green


def carved(u, v, c, rough, holes):
    """The rind with `holes` cut in it: dark within, an ember far back, and pale flesh where the cut shows."""
    n = len(u)
    m = np.zeros((n, n), bool)
    for h in holes:
        for i in range(n):          # row by row, between the outline's crossings
            y = (i + 0.5) / n
            xs = sorted(a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]) for a, b in zip(h, [*h[1:], h[0]]) if (a[1] > y) != (b[1] > y))
            for a, b in zip(xs[::2], xs[1::2]):
                m[i, int(np.ceil(a * n - 0.5)):int(np.ceil(b * n - 0.5))] = True
    m = blur(m.astype(np.float32), n * 0.003) > 0.5         # its corners eased, as a knife leaves them
    deep = ndimage.distance_transform_edt(m) / n
    near = ndimage.distance_transform_edt(~m) / n
    wall = np.zeros((n, n))
    reach = int(0.024 * n)
    for k in range(1, reach + 1):
        up = np.roll(m, (-k, 0), (0, 1))            # what has the hole's lower edge within reach below it
        wall = np.maximum(wall, (m & ~up) * (1 - 0.6 * (k - 1) / reach))
    inner = mix(HOLLOW, EMBER, step(0.012, 0.05, deep))
    inner = mix(inner, FLESH * 0.8, blur(wall.astype(np.float32), 1.0) * step(0, 0.002, deep))
    c = mix(c, FLESH, 0.55 * (1 - step(0.0, 0.006, near)))
    k = blur(m.astype(np.float32), 0.8)
    return mix(c, inner, k), rough + (0.75 - rough) * k


def stalk():
    """The stem: green ribs gone woody along their ridges, corky at the tip."""
    n = SIZE
    v, u = (np.mgrid[:n, :n] + 0.5) / n
    at = np.interp(u, (-0.03, 0.25, 0.51, 0.8, 1.06), np.arange(5))
    ridge = np.cos(np.pi * at) ** 2
    rng = np.random.default_rng(7)
    fibre = 0.6 * noise(rng, at, v, 9, 4) + 0.4 * noise(rng, at, v, 24, 9)
    c = mix(rgb(58, 74, 24), rgb(138, 142, 62), ridge)
    c = mix(c, rgb(166, 146, 88), 0.35 * step(0.1, 0.9, fibre) * (0.4 + 0.6 * ridge)) * (1 + 0.12 * fibre[..., None])
    c = mix(c, rgb(158, 132, 82), 0.7 * (1 - step(0.02, 0.14, v)))
    return c, 0.8 * ridge + 0.6 * fibre, 0.55 + 0.08 * (1 - ridge)


def bend(h, most):
    """The normal picture of a height, its steepest usual slope `most`."""
    x, y = (np.roll(h, -1, 1) - np.roll(h, 1, 1)), (np.roll(h, -1, 0) - np.roll(h, 1, 0))
    k = most / (np.percentile(np.hypot(x, y), 97) + 1e-6)
    x, y = -np.clip(x * k, -1.5 * most, 1.5 * most), np.clip(y * k, -1.5 * most, 1.5 * most)
    l = np.sqrt(x * x + y * y + 1)
    return np.dstack([x / l / 2 + 0.5, y / l / 2 + 0.5, 1 / l / 2 + 0.5])


def rind(pack):
    """The pumpkins' pictures painted anew, with their normals and roughness, and their [[material]]s."""
    half = lambda a: a.reshape(SIZE, len(a) // SIZE, SIZE, len(a) // SIZE, -1).mean((1, 3))
    solid = lambda a: np.dstack([a, np.ones(a.shape[:2])])
    at = lambda id, part: os.path.join(pack, 'materials', f'{id}_{part}.png')
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    faces = {GRIN: FACE, **json.load(open(os.path.join(HERE, '..', 'tables', 'pumpkin_faces.json')))}
    u, v, c, h, rough = skin()
    new = ''
    for id, print_ in PRINTS.items():
        if id == STALK:
            C, H, R = stalk()
        else:
            C, R = carved(u, v, c, rough, faces[id]) if id in faces else (c, rough)
            if id == GRIN:
                C = mix(C, mix(FLESH, rgb(196, 104, 34), v / FLESH_AT), (u < FLESH_AT) & (v < FLESH_AT))
            H = h
        for part in ('fallback', 'height', 'metal', 'occlusion'):         # the leather these pictures had
            if os.path.exists(at(id, part)):
                os.remove(at(id, part))
        relief.write(at(id, 'albedo'), solid(half(C)))
        relief.grey(at(id, 'roughness'), half(R[..., None])[..., 0])
        if id in (SKIN, STALK):
            relief.write(at(id, 'normal'), solid(bend(half(H[..., None])[..., 0], 0.05 if id == SKIN else 0.35)))
        elif os.path.exists(at(id, 'normal')):
            os.remove(at(id, 'normal'))
        t = re.sub(rf'^\[\[material\]\]\ntexture = "{id}"\n.*?(?=^\[\[|\Z)', '' if new else '@RIND@\n', t, count=1, flags=re.S | re.M)
        new += f'''[[material]]
texture = "{id}"
fingerprint = "picture {print_}"
base_color = "materials/{id}_albedo.png"
normal = "materials/{STALK if id == STALK else SKIN}_normal.png"
roughness = "materials/{id}_roughness.png"
damp = 0.0
author = "Painted by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

'''
    open(path, 'w').write(t.replace('@RIND@\n', new))


def manifest(pack):
    """The [[model]] tables, replacing this script's earlier ones (keeping their fingerprints), before the first
    variant table, and the placed pumpkins' [[variant.local]] tables at the end."""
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
    at = t.find('\n[[variant')
    t = t[:at + 1] + add + t[at + 1:] if at >= 0 else t.rstrip('\n') + '\n\n' + add
    t = t.rstrip('\n') + '\n\n' + ''.join(table('variant.local', id, f'blocks = {json.dumps(b)}\n') for id, (b, *_) in PLACED.items())
    open(path, 'w').write(t.rstrip('\n') + '\n')


if __name__ == '__main__':
    pack = sys.argv[1]
    F.TOOL, F.OUT = TOOL, OUT
    F.MATERIALS = {n: dict(picture=None, repeat=1.0) for n in ('skin', 'face', 'stem', 'beak')}
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    rind(pack)
    total = 0
    jobs = [(id, *k) for id, k in PARTS.items()] + [(id, lambda id=id: whole(id), *PARTS[k[1]][1:]) for id, k in PLACED.items()]
    for id, build, game, order in jobs:
        mesh = build()
        n = triangles(mesh)
        total += n * (id in LORDS)
        print(f'0x{id:08X} {n} triangles, the game {game}')
        if id not in LORDS and n > 5 * game:
            sys.exit(f'0x{id:08X} has {n} triangles, over {5 * game}')
        path = os.path.join(pack, OUT, f'0x{id:08X}.gltf')
        F.write_gltf(path, mesh, weld=True, final=False)
        surfaced(path, order)
    print('The Pumpkin Lord', total)
    if total > 5 * sum(PARTS[id][1] for id in LORDS):
        sys.exit('the Pumpkin Lord is over five times the game\'s triangles')
    manifest(pack)
