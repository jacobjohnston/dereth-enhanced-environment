# The penguins built rounder, part by part, so the game's motions still move them: a plump body running down into a
# short tail, a neck that meets it flush, a round head with a tapered beak, curved flippers and webbed feet, for the
# creatures, the pack dolls, the masks and heads, and the beak and wing items.
# Each part keeps the game's outline, size and pivot. The game paints a penguin from its side in one picture, so every
# new shape is laid with that same side view, measured at the game's own corners (the tables below), and the pattern's
# edges stay where they were. Every material names the game's own surface (glTF extras.retail_surface), so the palettes
# and the Uber Penguins' armored picture still reach it, and no picture is kept here.
# A penguin takes at most five times the game's triangles as a whole.
# Needs Python with numpy.
# penguins.py <pack folder>
import json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F

TOOL = 'penguins.py'
OUT = 'penguins'
TAU = 2 * np.pi


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


# --- Laying the picture ---------------------------------------------------------------------------

class Warp:
    """A smooth map of the plane through given places (a thin plate spline), and flat beyond `edge`, an outline."""

    def __init__(self, table, edge=None, soft=1e-7):
        self.a = np.array([r[:2] for r in table], float)
        b = np.array([r[2:4] for r in table], float)
        n = len(self.a)
        one = np.c_[np.ones(n), self.a]
        m = np.block([[self.bend(self.a) + soft * np.eye(n), one], [one.T, np.zeros((3, 3))]])
        self.w = np.linalg.solve(m, np.r_[b, np.zeros((3, 2))])
        self.edge = None if edge is None else np.array(edge, float)

    def bend(self, p):
        d = ((p[:, None] - self.a[None]) ** 2).sum(-1)
        return 0.5 * d * np.log(d + 1e-18)

    def held(self, p):
        """The place itself inside the outline, else the nearest on it."""
        e, f = self.edge, np.roll(self.edge, -1, 0)
        out = p.copy()
        for i, q in enumerate(p):
            cross = ((e[:, 1] > q[1]) != (f[:, 1] > q[1]))
            x = e[:, 0] + (q[1] - e[:, 1]) / np.where(cross, f[:, 1] - e[:, 1], 1) * (f[:, 0] - e[:, 0])
            if (cross & (q[0] < x)).sum() % 2:
                continue
            k = np.clip(((q - e) * (f - e)).sum(1) / ((f - e) ** 2).sum(1), 0, 1)[:, None]
            near = e + k * (f - e)
            out[i] = near[np.argmin(((near - q) ** 2).sum(1))]
        return out

    def __call__(self, p):
        p = np.asarray(p, float).reshape(-1, 2)
        if self.edge is not None:
            p = self.held(p)
        return np.c_[self.bend(p), np.ones(len(p)), p] @ self.w


class Side(Warp):
    """The side view: the picture's place (in texels of 256) for a place's y and z."""

    def __call__(self, P):
        return super().__call__(np.asarray(P, float)[..., 1:]).reshape(*np.shape(P)[:-1], 2) / 256


# Where the game's corners lie seen from the side (y, z) and in the picture, and each part's outline from there.
BODY = Side([(.002, .402, 81, 71), (-.069, .377, 49, 73), (-.1135, .3575, 29, 76), (-.135, .351, 20, 77), (.07, .321, 105, 101),
             (-.0345, .286, 59, 103), (-.119, .26, 22, 105), (-.154, .246, 7, 107), (.157, .213, 136, 140), (.04, .171, 85, 144),
             (.07, .063, 92, 178), (-.0415, .0595, 45, 171), (-.08, .053, 28, 170), (.206, .041, 148, 195), (-.016, -.002, 52, 191),
             (.07, -.002, 88, 198), (-.041, -.013, 41, 193), (.06, -.031, 83, 206), (.165, -.106, 123, 236)],
            [(.002, .402), (.07, .321), (.157, .213), (.206, .041), (.165, -.106), (.06, -.031), (-.041, -.013), (-.08, .053),
             (-.154, .246), (-.135, .351)])
NECK = Side([(.044, .079, 83, 44), (-.027, .062, 51, 52), (-.091, .033, 10, 52), (.07, .019, 82, 71), (.0085, -.001, 48, 81),
             (-.038, -.017, 24, 74), (-.057, -.026, 15, 76), (.021, -.033, 47, 85)],
            [(.044, .079), (.07, .019), (.021, -.033), (-.057, -.026), (-.091, .033)], soft=1e-5)
HEAD_AT = [(.005, .103), (-.052, .096), (.054, .078), (-.088, .053), (0, .05), (-.13, .046), (.059, .031), (0, .022), (-.168, .006),
           (-.077, .003), (-.006, -.001), (-.106, -.013)]
HEAD_IN = [(72, 4), (50, 0), (82, 20), (32, 15), (62, 24), (14, 13), (82, 44), (50, 42), (0, 31), (31, 37), (46, 52), (26, 47)]
HEAD = Side([(*a, *b) for a, b in zip(HEAD_AT, HEAD_IN)], [HEAD_AT[i] for i in (0, 2, 6, 10, 11, 8, 5, 3, 1)])
FOOT = Side([(.039, .039, 256, 171), (-.027, .038, 225, 172), (.002, .038, 238, 171), (-.006, -.025, 234, 204), (-.036, -.026, 220, 205),
             (.026, -.027, 249, 205), (-.062, -.06, 208, 228), (-.02, -.067, 228, 230), (.007, -.077, 240, 237), (-.029, -.095, 224, 248),
             (-.07, -.095, 214, 247), (-.146, -.095, 177, 248), (-.171, -.095, 160, 248), (-.013, -.095, 231, 248)],
            [(.039, .039), (.026, -.027), (.007, -.077), (-.013, -.095), (-.171, -.095), (-.062, -.06), (-.036, -.026), (-.027, .038)], soft=1e-6)


# --- Skins ----------------------------------------------------------------------------------------

def skin(mesh, mat, rings, lay, first=None, last=None, paint=None, lean=None):
    """A smooth skin through closed rings of places, ending in a point at `first` or `last` where given. `paint` holds the
    places the picture is laid by where they differ, and `lean` the rings it is shaded as, to run on into the next part."""
    R = np.asarray(rings, float)
    m, n = R.shape[:2]
    V = R.reshape(-1, 3)
    T = [t for i in range(m - 1) for j in range(n) for a, b, c, d in [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)]
         for t in ((a, b, c), (a, c, d))]
    for p, i, way in ((first, 0, 1), (last, m - 1, -1)):
        if p is not None:
            V = np.r_[V, [p]]
            T += [(len(V) - 1, i * n + (j + 1) % n, i * n + j)[::way] for j in range(n)]
    T = np.array(T)
    face = lambda V: np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if (face(V) * (V[T].mean(1) - V.mean(0))).sum() < 0:
        T = T[:, ::-1]
    as_if = lambda Q: V if Q is None else np.r_[np.asarray(Q, float).reshape(-1, 3), V[m * n:]]
    N, f = np.zeros_like(V), face(as_if(lean))
    for k in range(3):
        np.add.at(N, T[:, k], f)
    N, U = unit(N), lay(as_if(paint))
    for t, a in zip(T, face(V)):
        if np.linalg.norm(a) > 1e-9:
            mesh.add(mat, V[t], N[t], U[t])


def girths(keys, sides, x0=0.0, front=2.0, back=2.0):
    """Rings round a body: each key holds its front (y, z), its widest place (x, y, z) and its back (y, z). `front` and
    `back` draw it in towards its middle there: 2 is round, and 1 straight across, as the game's own facets are."""
    rings = []
    for fy, fz, w, sy, sz, by, bz in keys:
        ring = []
        for a in np.arange(sides) / sides * TAU:
            c, s = np.cos(a), np.sin(a)
            y, z, p = (fy, fz, front) if c > 0 else (by, bz, back)
            k = (abs(c) ** p + abs(s) ** p) ** (-1 / p)
            c, s = abs(c) * k, s * k
            ring.append((x0 + w * s, sy + (y - sy) * c, sz + (z - sz) * c))
        rings.append(ring)
    return np.array(rings)


# --- Body and neck ---------------------------------------------------------------------------------

# The body from the top of its shoulders (the first row is the dome inside the neck) to the tail.
TRUNK = [(-.122, .384, .068, -.072, .404, -.014, .420),
         (-.137, .351, .087, -.068, .376, .001, .399),
         (-.156, .247, .109, -.034, .286, .074, .321),
         (-.150, .175, .127, .008, .225, .128, .258),
         (-.124, .105, .1355, .036, .150, .176, .175),
         (-.080, .040, .126, .042, .055, .206, .055),
         (-.030, -.010, .092, .056, -.006, .203, -.018),
         (.046, -.030, .050, .108, -.040, .190, -.064),
         (.122, -.066, .024, .146, -.080, .178, -.094)]
TIP = (.0025, .164, -.107)
# Its neck, from the ball it turns on inside the body to inside the head.
THROAT = [(-.040, -.062, .066, .010, -.050, .066, -.030),
          (-.0635, -.026, .0888, .008, -.003, .076, .020),
          (-.079, .002, .080, -.010, .029, .062, .050),
          (-.074, .042, .060, -.022, .062, .036, .076)]
NECK_AT = np.array([0, -.0751, .3805])      # where the neck turns, in the body


def body():
    m = F.Mesh()
    rings = girths(TRUNK, 14, .0025)
    lean = rings.copy()
    lean[0] = girths(THROAT, 14)[2] + NECK_AT
    # The tail's sides are laid from its back, which is black, as the game's flatter tail shows it.
    back = {6: .078, 7: .150, 8: .170}
    paint = girths([(*k[:3], back.get(i, k[3]), *k[4:]) for i, k in enumerate(TRUNK)], 14, .0025, 1.3, 1.05)
    skin(m, 'coat', rings, BODY, first=(.0025, -.065, .418), last=TIP, paint=paint, lean=lean)
    return m


def neck():
    m = F.Mesh()
    rings = girths(THROAT, 14, .0007)
    lean = rings.copy()
    lean[0] = girths(TRUNK, 14)[2] - NECK_AT
    # The throat is laid a little in from the picture's edge, which is dark there.
    paint = girths([THROAT[1], *THROAT[1:]], 14, .0007, 1.2, 1.05)
    paint[..., 1] = np.maximum(paint[..., 1], -.054 - .58 * (paint[..., 2] + .026))
    skin(m, 'coat', rings, NECK, paint=paint, lean=lean)
    return m


# --- Head -----------------------------------------------------------------------------------------

# The head from its back to the point of the beak: y, its top and bottom, its half width and the height of its widest.
SKULL = [(.052, .081, -.004, .042, .040), (.024, .101, -.010, .060, .038), (-.012, .107, -.013, .067, .034), (-.046, .099, -.012, .061, .033),
         (-.074, .074, -.012, .043, .029), (-.094, .053, -.014, .029, .021), (-.126, .047, -.013, .0195, .017), (-.152, .031, -.008, .0115, .011)]
NAPE, POINT = (.066, .036), (-.170, .002)


def ovals(keys, sides):
    rings = []
    for y, top, low, w, mid in keys:
        a = np.arange(sides) / sides * TAU
        c = np.cos(a)
        rings.append(np.c_[w * np.sin(a), np.full(sides, y), mid + np.where(c > 0, top - mid, mid - low) * c])
    return np.array(rings)


def faced(P, turn):
    """Where the picture is laid on the head: drawn back round the brow, so the eyes look ahead as the game's do.
    `turn` is how far."""
    P = np.array(P, float)
    k = np.clip((P[..., 2] - .012) / .03, 0, 1)
    P[..., 1] += turn * (np.abs(P[..., 0]) / .062) ** 1.2 * np.maximum(-P[..., 1], 0) * k * k * (3 - 2 * k)
    P[..., 2] -= .4 * np.abs(P[..., 0]) * np.clip((P[..., 2] - .062) / .04, 0, 1)
    return P


def head(sides=14, keys=SKULL, shape=lambda p: p, turn=.5):
    m = F.Mesh()
    rings = ovals(keys, sides)
    ends = {'first': np.array([0, *NAPE]), 'last': np.array([0, *POINT])}
    at = {tuple(shape(p)): p for p in ends.values()}
    lay = lambda V: HEAD(np.r_[V[:-2], [at[tuple(p)] for p in V[-2:]]])
    skin(m, 'coat', shape(rings), lay, paint=faced(rings, turn), **{k: shape(p) for k, p in ends.items()})
    return m


# The masks are the head at other sizes: where the game puts the same corners, and how much wider.
MASK = [(.034, .080), (-.041, .078), (.094, .040), (-.092, .027), (.021, .012), (-.147, .024), (.095, -.021), (.017, -.025), (-.202, -.022),
        (-.085, -.038), (.006, -.053), (-.125, -.055)]
UBER = [(.067, .209), (-.079, .206), (.184, .131), (-.180, .106), (.041, .076), (-.288, .099), (.185, .011), (.033, .004), (-.395, .010),
        (-.166, -.021), (.011, -.051), (-.243, -.055)]


def mask(at, wide):
    warp = Warp([(*a, *b) for a, b in zip(HEAD_AT, at)], soft=1e-5)

    def shape(P):
        out = np.array(P, float)
        out[..., 1:] = warp(out[..., 1:]).reshape(*out.shape[:-1], 2)
        out[..., 0] *= wide
        return out
    return head(10, [SKULL[i] for i in (0, 2, 3, 4, 5, 6)], shape, .85)


BEAK_LAY = Side([(-.026, .046, 15, 9), (.016, .053, 26, 15), (.027, .003, 27, 28), (-.064, .006, 0, 24), (-.002, -.013, 18, 34)],
                [(-.026, .046), (.016, .053), (.027, .003), (-.002, -.013), (-.064, .006)])


def beak():
    """The beak alone, as it comes off the head, closed behind."""
    m = F.Mesh()
    keys = [(.026, .053, -.012, .037, .016), (-.004, .049, -.013, .025, .016), (-.040, .036, -.010, .014, .013)]
    rings = ovals(keys, 7)
    skin(m, 'coat', rings, BEAK_LAY, last=(0, -.066, .002))
    P = rings[0]
    for j in range(1, 6):
        t = P[[0, j, j + 1]]
        n = np.array([0, 1.0, 0])
        t = t if np.cross(t[1] - t[0], t[2] - t[0])[1] > 0 else t[::-1]
        m.add('coat', t, [n] * 3, BEAK_LAY(t))
    return m


# --- The holiday doll's cap -----------------------------------------------------------------------------

# Its cap's corners on the middle line and the wearer's left (mm), and each facet: its corners and where it lies in the
# picture, whose scrolls fold over the facets.
CAP = {'peak': (0, 53, 194), 'fall': (20, 72, 163), 'tip': (0, 135, 155), 'nape': (0, 114, 120), 'back': (0, 104, 101), 'hem': (0, 64, 29),
       'crown': (0, -2, 172), 'temple': (38, 28, 156), 'brow': (0, -45, 137), 'side': (47, -4, 110), 'rim': (0, -74, 81), 'cheek': (57, -26, 61),
       'ear': (54, 37, 84), 'low': (59, 22, 43), 'behind': (49, 55, 115)}
ON = {'peak': (174, 7), 'fall': (173, 34), 'tip': (219, 55), 'nape': (160, 61), 'back': (129, 96), 'hem': (112, 148), 'crown': (60, 10),
      'temple': (143, 98), 'brow': (23, 65), 'side': (74, 120), 'rim': (4, 116), 'cheek': (19, 118), 'ear': (76, 117), 'low': (58, 162),
      'behind': (72, 50), 'fall2': (159, 13)}
FACETS = ['peak fall2 tip', 'fall nape tip', 'side brow rim', 'side rim cheek', 'hem ear low', 'ear cheek low', 'ear side cheek', 'crown brow side',
          'temple crown side', 'behind temple side', 'behind side ear', 'nape fall behind', 'nape behind back', 'fall2 temple behind', 'back behind ear',
          'back ear hem', 'peak crown temple', 'peak temple fall2']
BELLS = [((.160, .156), .019, .024, [(.135, .155, 219, 55), (.162, .140, 233, 76), (.185, .157, 256, 71), (.160, .173, 244, 49)]),
         ((.141, .128), .017, .021, [(.123, .124, 200, 74), (.155, .131, 226, 80), (.145, .104, 209, 98), (.135, .155, 219, 55)])]


def capped():
    """The head in the doll's red cap: each facet of the cap curved between its corners, and its two bells round."""
    m = head()
    at = {k: np.array(v) / 1000 * (1.12, 1.02, 1) for k, v in CAP.items()}
    tris, uvs = [], []
    for f in FACETS:
        k = f.split()
        P, U = [at[q.rstrip('2')] for q in k], [np.array(ON[q], float) for q in k]
        for s in (1, -1):
            tris.append([p * (s, 1, 1) for p in P][::s]); uvs.append(U[::s])
    tris, uvs = np.array(tris), np.array(uvs)
    mid = np.array([0, .03, .10])
    face = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    turn = (face * (tris.mean(1) - mid)).sum(1) < 0
    tris[turn], uvs[turn] = tris[turn][:, ::-1], uvs[turn][:, ::-1]

    def corners(T):
        got = {}
        for t in T:
            n = np.cross(t[1] - t[0], t[2] - t[0])
            for p in t:
                k = tuple(np.round(p, 5))
                got[k] = got.get(k, 0) + n
        return lambda p: unit(got[tuple(np.round(p, 5))])
    n = corners(tris)
    fine, laid_ = [], []
    for t, u in zip(tris, uvs):
        e = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            q = (t[a] + t[b]) / 2
            e.append(q - .4 * sum((q - t[i]) @ n(t[i]) * n(t[i]) for i in (a, b)))
        w = [(u[0] + u[1]) / 2, (u[1] + u[2]) / 2, (u[2] + u[0]) / 2]
        for P, U in (((t[0], e[0], e[2]), (u[0], w[0], w[2])), ((e[0], t[1], e[1]), (w[0], u[1], w[1])),
                     ((e[2], e[1], t[2]), (w[2], w[1], u[2])), ((e[0], e[1], e[2]), (w[0], w[1], w[2]))):
            fine.append(P); laid_.append(U)
    n = corners(np.array(fine))
    for P, U in zip(fine, laid_):
        m.add('cap', P, [n(p) for p in P], np.array(U) / 256)
    for (y, z), r, tall, table in BELLS:
        ring = lambda h, k: np.array([(r * k * np.sin(a), y + r * k * np.cos(a), z + tall * h) for a in np.arange(6) / 6 * TAU])
        # Laid well inside the picture's bell, clear of the red round it.
        c = np.mean([q[:2] for q in table], 0)
        lay = Side(table, [c + .75 * (np.array(q[:2]) - c) for q in (table if y > .15 else [table[i] for i in (0, 3, 1, 2)])], soft=1e-5)
        skin(m, 'cap', [ring(-.45, .86), ring(.4, .88)], lay, first=(0, y, z - .85 * tall), last=(0, y, z + .8 * tall))
    return m


# --- Flippers ----------------------------------------------------------------------------------------

# A flipper seen flat: along it and up, its upper and lower edge from the shoulder to the tip, and half its thickness.
BLADE = [((-.034, .044), (-.006, -.024), .010), ((.020, .022), (.034, -.068), .0125), ((.090, -.026), (.092, -.128), .0115),
         ((.155, -.076), (.146, -.182), .0095), ((.200, -.116), (.183, -.212), .0065), ((.220, -.152), (.206, -.209), .003)]
CORNERS = [(-.043, .056), (.005, -.041), (.193, -.110), (.222, -.158), (.200, -.221)]
ALONG, PROUD = np.array([.73, .683, 0]), unit([.68, -.73, -.15])


def flipper(place, outer, inner, bow=.016):
    """Its lens-shaped blade, bowed in towards the tip: `place` puts (along, up, out) in the part, and `outer` and `inner`
    lay the picture on its two faces."""
    m = F.Mesh()
    rings, flat = [], []
    for U, L, half in BLADE:
        U, L = np.array(U), np.array(L)
        for k, side in ((0, 0), (.3, 1), (.72, .8), (1, 0), (.72, -.8), (.3, -1)):
            p = U + (L - U) * k
            lean = -bow * (max(p[0], 0) / .2) ** 2
            flat.append(p); rings.append(place(p[0], p[1], side * half + lean))
    V, flat, n = np.array(rings), np.array(flat), 6
    faces = []
    for i in range(len(BLADE) - 1):
        for j in range(n):
            a, b, c, d = i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j
            faces += [((a, b, c), j < 3), ((a, c, d), j < 3)]
    for i, way in ((0, 1), (len(BLADE) - 1, -1)):
        k = i * n
        for t, o in (((0, 1, 2), 1), ((0, 2, 3), 1), ((0, 3, 4), 0), ((0, 4, 5), 0)):
            faces.append((tuple(k + q for q in t)[::-way], bool(o)))
    T = np.array([t for t, _ in faces])
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if (f * (V[T].mean(1) - V.mean(0))).sum() < 0:
        T, f = T[:, ::-1], -f
    N = np.zeros_like(V)
    for k in range(3):
        np.add.at(N, T[:, k], f)
    N = unit(N)
    uv = {True: outer(flat) / 256, False: inner(flat) / 256}
    for t, (_, o) in zip(T, faces):
        m.add('coat', V[t], N[t], uv[o][t])
    return m


def laid(places):
    return Warp([(*a, *b) for a, b in zip(CORNERS, places)], CORNERS_ROUND, soft=1e-5)


CORNERS_ROUND = [CORNERS[i] for i in (0, 2, 3, 4, 1)]


def wing(left):
    m = flipper(lambda h, z, t: ALONG * h + (0, 0, z) + PROUD * (t - .003) + (0, 0, .15 * t),
                laid([(172, 19), (176, 43), (237, 75), (238, 87), (230, 97)]), laid([(195, 6), (185, 13), (242, 38), (250, 53), (244, 72)]))
    return mirrored(m, -.005) if left else m


def loose_wing():
    """The wing item, lying flat."""
    to = [(-.077, -.231), (-.071, -.122), (.074, .020), (.089, .081), (.044, .127)]
    A = np.linalg.lstsq(np.c_[CORNERS, np.ones(5)], np.array(to), rcond=None)[0]
    place = lambda h, z, t: np.array([*(np.array([h, z, 1.0]) @ A), .019 + 1.1 * t])
    return flipper(place, laid([(174, 23), (200, 68), (231, 66), (239, 79), (230, 95)]), laid([(167, 25), (180, 47), (214, 66), (228, 85), (211, 77)]), bow=.008)


def mirrored(mesh, about):
    m = F.Mesh()
    for mat, (V, N, U) in mesh.parts.items():
        for v, n, u in zip(V, N, U):
            m.add(mat, (v * (-1, 1, 1) + (about, 0, 0))[::-1], (n * (-1, 1, 1))[::-1], u[::-1])
    return m


# --- Feet --------------------------------------------------------------------------------------------

# The sole's outline from the heel round by the outer toe: the three toes (1) stand proud of the web between them (0).
SOLE = [(.009, -.004, 0), (.040, -.018, 0), (.070, -.062, .4), (.088, -.146, 1), (.066, -.150, 0), (.044, -.178, 1), (.018, -.156, 0), (-.005, -.158, 1),
        (-.031, -.088, .4), (-.024, -.028, 0)]


def foot(left):
    """A leg running down into a webbed foot of three toes."""
    m = F.Mesh()
    n = len(SOLE)
    S = np.array(SOLE)
    a = np.pi / 2 - np.array([0, .8, 1.5, 2.2, 2.75, 3.25, 3.75, 4.3, 5.0, 5.6])
    ring = lambda x, y, rx, ry, z, tilt=0.0: np.c_[x + rx * np.cos(a), y + ry * np.sin(a), z + tilt * np.sin(a)]
    ankle = ring(.007, -.022, .029, .031, -.056, .010)
    mid = ankle[:, :2] * .42 + S[:, :2] * .58
    toe = S[:, 2]
    rows = [ring(-.002, .006, .023, .024, .058), ring(-.002, .006, .031, .033, .032), ring(.003, -.005, .027, .029, -.020), ankle,
            np.c_[mid, np.where(np.arange(n) % 9 < 2, -.076, -.080 + .009 * toe)],
            np.c_[S[:, :2] + (ankle[:, :2] - S[:, :2]) * .06, -.0895 + .005 * toe], np.c_[S[:, :2], np.full(n, -.095)]]
    paint = np.array(rows)
    paint[3:, :, 1] += .45 * np.abs(paint[3:, :, 0] - .008 + .2 * paint[3:, :, 1])      # chevrons over its toes
    skin(m, 'coat', rows, FOOT, paint=paint)
    P = rows[-1]
    mids = np.array([.02, -.08, -.095])
    for j in range(n):
        t = np.array([mids, P[j], P[(j + 1) % n]])
        t = t if np.cross(t[1] - t[0], t[2] - t[0])[2] < 0 else t[::-1]
        m.add('coat', t, [(0, 0, -1.0)] * 3, FOOT(t))
    return mirrored(m, .005) if left else m


# --- Writing it out ------------------------------------------------------------------------------

# Each part, its maker, the game's triangles, and the materials in the order of the part's own surfaces.
PARTS = {
    0x010035EF: (body, 52, ('coat',)),
    0x010035F2: (neck, 18, ('coat',)),
    0x010035F0: (head, 26, ('coat',)),
    0x010035F1: (lambda: foot(False), 32, ('coat',)),
    0x010035F3: (lambda: foot(True), 32, ('coat',)),
    0x01003602: (lambda: wing(False), 16, ('coat',)),
    0x01003603: (lambda: wing(True), 16, ('coat',)),
    0x01003F57: (capped, 78, ('cap', 'coat')),
    0x01003D2C: (lambda: mask(MASK, 1.3), 26, ('coat',)),
    0x01003D2D: (lambda: mask(UBER, 2.54), 26, ('coat',)),
    0x0100368A: (loose_wing, 16, ('coat',)),
    0x010036AA: (beak, 8, ('coat',)),
}
# What the parts make up, each held to the limit as a whole; every other part is an item of its own.
BODY_PARTS = (0x010035EF, 0x010035F2, 0x010035F1, 0x010035F3, 0x01003602, 0x01003603)
WHOLES = {'a penguin': (*BODY_PARTS, 0x010035F0), 'the holiday doll': (*BODY_PARTS, 0x01003F57)}


def triangles(mesh):
    return sum(len(x) for vs in mesh.parts.values() for x in vs[0]) // 3


def surfaced(path, order):
    """Gives the written model's materials the game's own surfaces, by their place in the part's list."""
    doc = json.load(open(path))
    for m in doc['materials']:
        name = m['name']
        m.clear()
        m.update({'name': name, 'extras': {'retail_part': 0, 'retail_surface': order.index(name)}})
    for k in ('images', 'textures', 'samplers'):
        doc.pop(k, None)
    open(path, 'w').write(json.dumps(doc, indent=1))


def manifest(pack):
    """The [[model]] tables, replacing this script's earlier ones (keeping their fingerprints), before the first
    variant table."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    prints = {}
    for id in PARTS:
        head = rf'^\[\[model\]\]\nid = "0x{id:08X}"\n(fingerprint = "[^"]*"\n)?author = "Generated by {TOOL}"\n'
        m = re.search(head, t, re.M)
        if m:
            prints[id] = m.group(1) or ''
            t = re.sub(head + r'.*?(?=^\[\[(?!model\.lod)|\Z)', '', t, flags=re.S | re.M)
    add = ''.join(f'''[[model]]
id = "0x{id:08X}"
{prints.get(id, '')}author = "Generated by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

[[model.lod]]
file = "{OUT}/0x{id:08X}.gltf"

''' for id in PARTS)
    at = t.index('\n[[variant')
    open(path, 'w').write(t[:at + 1] + add + t[at + 1:])


if __name__ == '__main__':
    pack = sys.argv[1]
    F.TOOL, F.OUT = TOOL, OUT
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    made = {}
    for id, (build, game, order) in PARTS.items():
        F.MATERIALS = {n: dict(picture=None, repeat=1.0) for n in order}
        mesh = build()
        made[id] = triangles(mesh)
        P = np.concatenate([x for vs in mesh.parts.values() for x in vs[0]])
        print(f'0x{id:08X} {made[id]} triangles, the game {game} ', P.min(0).round(3), P.max(0).round(3))
        path = os.path.join(pack, OUT, f'0x{id:08X}.gltf')
        F.write_gltf(path, mesh, weld=True, final=False)
        surfaced(path, order)
    shared = {id for ids in WHOLES.values() for id in ids}
    for name, ids in {**WHOLES, **{f'0x{id:08X}': (id,) for id in PARTS if id not in shared}}.items():
        n, game = sum(made[id] for id in ids), sum(PARTS[id][1] for id in ids)
        print(f'{name}: {n} triangles, limit {5 * game}')
        if n > 5 * game:
            sys.exit(f'{name} is over the limit')
    manifest(pack)
