# The Olthoi grubs, larvae and eggs built rounder, part by part, so the game's motions still move them: the plated grub's
# shell in overlapping plates with thick edges over soft flesh that swells into every joint, its horns and its small
# head; the older grub (and the Phyntos larva that shares its parts) in soft rolls with claws of its own; and the egg
# with an uneven shell, three roots and a curled grub inside.
# Each part keeps the game's outline, size and pivot. Shapes come from measurements of the game's parts, and the plates
# follow the plates the shell's picture paints. Every material names the game's own surface (glTF
# extras.retail_surface), so each grub keeps its palette and picture, and no picture is kept here.
# A whole creature or egg takes at most five times the game's triangles.
# Needs Python with numpy.
# olthoi_grubs.py <pack folder>
import json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F

TOOL = 'olthoi_grubs.py'
OUT = 'olthoi_grubs'

# What each piece is drawn with: the game's surface, by its place in the list of the part it is on.
SURFACES = {
    'flesh': 0x08000400, 'shell': 0x08000E00, 'horn': 0x08000E01, 'head': 0x08000E02, 'mouth': 0x08000E03,
    'face': 0x08000401, 'claw': 0x080005F3, 'cup': 0x08000402, 'egg': 0x08000403,
}
BOTH = {'cup', 'shell'}     # drawn from both sides: the egg's foot as in the game, the shell where a joint opens under it
PLATED, SOFT = (0x08000400, 0x08000E00, 0x08000E01), (0x08000400,)
EGG = (0x08000400, 0x08000401, 0x08000402, 0x08000403)
LISTS = {
    0x01002E53: PLATED, 0x01002E54: PLATED, 0x01002E55: PLATED, 0x01002E56: PLATED, 0x01002E57: PLATED[:2],
    0x01002E58: (0x08000E02, 0x08000E03), 0x01001575: (0x08000401,), 0x01001577: (0x080005F3,), 0x01001579: (0x080005F3,),
    0x0100157B: SOFT, 0x0100157D: SOFT, 0x0100157F: SOFT, 0x01001581: SOFT, 0x01001583: SOFT,
    0x0100263F: EGG, 0x02000AE1: EGG, 0x02001706: EGG,
}
TAU = 2 * np.pi


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def tri(mesh, mat, P, N, U):
    P, N, U = (np.asarray(a, float) for a in (P, N, U))
    f = np.cross(P[1] - P[0], P[2] - P[0])
    if np.linalg.norm(f) < 1e-9:
        return
    if np.dot(f, N.sum(0)) < 0:
        P, N, U = P[::-1], N[::-1], U[::-1]
    mesh.add(mat, P, N, U)


def rows(mesh, mat, P, N, U):
    """A surface through rows of points, each with its normal and place in the picture."""
    for i in range(len(P) - 1):
        for j in range(len(P[0]) - 1):
            k = ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))
            # Split along the shorter diagonal, so a bend stays round.
            d = [np.linalg.norm(np.subtract(P[k[a][0]][k[a][1]], P[k[b][0]][k[b][1]])) for a, b in ((0, 2), (1, 3))]
            for t in (((0, 1, 2), (0, 2, 3)) if d[0] <= d[1] + 1e-9 else ((0, 1, 3), (1, 2, 3))):
                tri(mesh, mat, *([g[k[q][0]][k[q][1]] for q in t] for g in (P, N, U)))


def normals(P, out):
    """The normals of a grid of points, facing the way `out` (a point's direction) says."""
    P = np.asarray(P, float)
    a = np.gradient(P, axis=0) if len(P) > 1 else np.zeros_like(P)
    b = np.gradient(P, axis=1)
    n = np.cross(a, b)
    flip = np.sum(n * np.asarray(out, float), -1, keepdims=True) < 0
    return unit(np.where(flip, -n, n))


def fan(mesh, mat, mid, n, u, ring, N, U):
    for j in range(len(ring) - 1):
        tri(mesh, mat, [mid, ring[j], ring[j + 1]], [n, N[j], N[j + 1]], [u, U[j], U[j + 1]])


def curve(table, y):
    """A smooth line through a table's rows [(y, value, ...)] at y, never overshooting them."""
    t = np.array(sorted(table), float)
    x, v = t[:, 0], t[:, 1:]
    h = np.diff(x)[:, None]
    d = np.diff(v, axis=0) / h
    m = np.zeros_like(v)
    if len(x) > 2:
        with np.errstate(divide='ignore', invalid='ignore'):
            m[1:-1] = np.where(d[1:] * d[:-1] > 0, 2 * d[1:] * d[:-1] / (d[1:] + d[:-1]), 0)
    m[0], m[-1] = d[0], d[-1]
    i = int(np.clip(np.searchsorted(x, y) - 1, 0, len(x) - 2))
    s, h = (y - x[i]) / h[i, 0], h[i, 0]
    if s < 0 or s > 1:          # straight on past its ends
        e = 0 if s < 0 else -1
        return v[e] + m[e] * (y - x[e])
    return ((1 + 2 * s) * (1 - s) ** 2 * v[i] + s * (1 - s) ** 2 * h * m[i]
            + s * s * (3 - 2 * s) * v[i + 1] + s * s * (s - 1) * h * m[i + 1])


# --- The plated grub -------------------------------------------------------------------------------

# The shell's picture paints three plates, its top at the body's rear: a line across at each edge, and from its middle a
# tongue laid over the plate ahead. Where the lines lie (down the picture) and how far each tongue reaches.
EDGES = [(0.208, 0.26), (0.596, 0.305)]
TONGUE = 0.172              # half a tongue's width, in parts of the picture: just outside its painted crest
SIDES = (TONGUE, 0.28, 0.355)     # the columns between the middle and the rim
UNDER = 0.012               # how far under the shell the flesh fills it
LIP = 0.014                 # how thick a plate's edge stands
OVER = 0.02                 # how far a body part's first plate reaches over the part ahead


class Plates:
    """A body part's shell from its rear (v 0) to its front (v 1). `table` holds the rim's half width and height and
    the crown's height at places along it; front is towards -y."""

    def __init__(self, table, rear, front):
        self.table, self.rear, self.front = table, rear, front

    def y(self, v):
        return self.rear + (self.front - self.rear) * v

    def rim(self, v):       # how far from the picture's middle the painted shell reaches
        return 0.33 + 0.155 * v

    def at(self, u, v, lift=0.0, slip=0.0):
        """The point the picture's (0.5 + u, v) lies on, `lift` off it and `slip` rearward."""
        w, low, top = curve(self.table, self.y(v))
        k = np.clip(abs(u) / self.rim(v), 0, 1)
        s = 0.9 * k / (1.9 - k)         # the game lays the picture wide on the crown and narrow down the sides
        a = s * np.pi / 2
        n = 2 / 2.45
        x, z = np.sin(a) ** n, max(np.cos(a), 0) ** n
        g = unit([x ** 1.45 / w, z ** 1.45 / (top - low)])
        side = np.sign(u) if u else 0.0
        return np.array([side * (w * x + g[0] * lift), self.y(v) + slip, low + (top - low) * z + g[1] * lift])

    def inside(self, v, y, lift, n):
        """`n` points round the inside of the shell at v, `lift` under it, moved to y."""
        w, low, top = curve(self.table, self.y(v))
        w, top, e = w - lift, top - lift, 2 / 2.45
        a = np.linspace(-1, 1, n) * np.pi / 2
        return [np.array([np.sign(q) * w * abs(np.sin(q)) ** e, y, low + 0.004 + (top - low - 0.004) * max(np.cos(q), 0) ** e]) for q in a]

    def out(self, u, v):
        e = 0.01
        r = self.rim(v) * 0.985
        u = np.clip(u, -r + e, r - e)
        n = np.cross(self.at(u + e, v) - self.at(u - e, v), self.at(u, v + e) - self.at(u, v - e))
        return unit(n * np.sign(np.dot(n, (np.sign(u) * abs(u), 0, 0.3)) or 1))

    def columns(self, v, sides=SIDES):
        r = self.rim(v)
        half = [s if s == TONGUE else s * r / 0.41 for s in sides]
        return [-r] + [-s for s in half[::-1]] + [0.0] + half + [r]

    def edge(self, k):
        """Where plate `k`'s front edge runs: (u, v) of each column."""
        if k == len(EDGES):
            return [(u, 1.0) for u in self.columns(1.0)]
        line, reach = EDGES[k]
        return [(u, line + reach * max(0.0, 1 - abs(u) / TONGUE)) for u in self.columns(line)]

    def draw(self, mesh, over=OVER, mids=(), first=0, lip=LIP):
        """Its plates, each rising to a thick front edge over the next one's rear. `mids` are the plates given a row
        of points between their ends; `first` leaves out the edges before it."""
        line = [(u, 0.0) for u in self.columns(0.0)]
        n = len(line)
        rims = []
        start = [self.at(*q, lift=-0.004) for q in line]
        for k in range(first, len(EDGES) + 1):
            end = self.edge(k)
            last = k == len(EDGES)
            slip = -over if last else 0.0
            sag = lambda j: np.array([0, 0, -0.012 if j in (0, n - 1) else 0.0])     # each plate's corner hangs lower
            thick = lip if last else LIP
            top = [self.at(*q, lift=thick, slip=slip) + sag(j) for j, q in enumerate(end)]
            # A part's own front edge reaches down onto the part ahead.
            foot = [self.at(*q, lift=-0.014 if last else -0.002, slip=slip + 0.006) + sag(j) * 0.4 for j, q in enumerate(end)]
            P, Q = [start], [line]
            if k in mids:
                half = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(line, end)]
                P.append([self.at(*q, lift=LIP * 0.7) + 0.5 * sag(j) for j, q in enumerate(half)]); Q.append(half)
            P.append(top); Q.append(end)
            N = [[self.out(*q) for q in row] for row in Q]
            uv = lambda row, d=0.0: [(0.5 + q[0] * 0.985, np.clip(q[1] + d, 0.004, 0.996)) for q in row]
            rows(mesh, 'shell', P, N, [uv(r) for r in Q])
            ahead = np.array([0, -1.0, 0])
            lean = [unit(m + ahead) for m in N[-1]]
            rows(mesh, 'shell', [top, foot], [lean, [unit(ahead - 0.4 * m) for m in N[-1]]], [uv(end, -0.03), uv(end, -0.012)] if last else [uv(end, -0.004), uv(end, 0.02)])
            rims.append((P, Q))
            line, start = end, foot
        # The shell's lower edge, turned in under it.
        for j, side in ((0, -1.0), (n - 1, 1.0)):
            for P, Q in rims[-2:]:          # the hindmost plate is too short to show it
                edge = [p[j] for p in P]
                under = [p + (-side * 0.022, 0, 0.004) for p in edge]
                U = [[(0.5 + q[j][0] * 0.985, q[j][1]) for q in Q], [(0.5 + q[j][0] * 0.93, q[j][1]) for q in Q]]
                rows(mesh, 'shell', [edge, under], [[unit((side * 0.5, 0, -1))] * len(edge), [(0, 0, -1.0)] * len(edge)], U)


def skin(p, side=1.0):
    """Where the flesh's picture lies: along the body, and down its side."""
    return (p[1] / 0.42, side)


def flesh(mesh, shell, belly, ends, folds, tuck=0.0):
    """The soft body under a part's shell: rolls down each side, a flat belly, and a swell at each end that fills the
    joint as it bends. `belly` holds the half width of the belly; `ends` how far the rear and front swell, and `folds`
    the places along it (v) and how far the flesh stands out there. `tuck` draws the rear end in, clear of a small
    part behind."""
    low = -0.0795
    girth = []
    for v, swell in folds:
        w, rim, _ = curve(shell.table, shell.y(v))
        b, y = belly(shell.y(v)), shell.y(v)
        girth.append([(w - 0.024, y, rim + 0.012), (max(b + 0.012, (w - 0.02 + b) / 2 + 0.018) + swell, y, (rim + low) / 2 - 0.008), (b - 0.006 + swell * 0.6, y, low)])
    G = np.array(girth, float)
    # Its ends run on a little way inside the parts it meets, clear of their own flesh.
    ends_in = [G[0] * (0.94, 1, 1) + (0, 0.014 * np.sign(shell.rear - shell.front), 0.008), G[-1] * (0.94, 1, 1) - (0, 0.014 * np.sign(shell.rear - shell.front), -0.008)]
    for r, v in zip(ends_in, (0.0, 1.0)):
        r[0] = shell.inside(v, r[0][1], UNDER + (tuck if v == 0.0 else 0), 3)[2]
        r[1] = (r[0] + r[2]) / 2
    G = np.array([ends_in[0], *G[1:-1], ends_in[1]])
    for side in (-1.0, 1.0):
        P = G * (side, 1, 1)
        out = np.zeros_like(P); out[..., 0] = side; out[..., 2] = np.array([0.4, 0.0, -0.9])
        N = normals(P, out)
        N[:, 2] = unit(N[:, 2] + (0, 0, -0.8))
        rows(mesh, 'flesh', P, N, [[(q[1] / 0.42, d) for q, d in zip(r, (0.52, 0.74, 0.98))] for r in P])
    B = np.array([[r[2] * (-1, 1, 1), r[2]] for r in G])
    rows(mesh, 'flesh', B, np.broadcast_to((0, 0, -1.0), B.shape), [[(q[1] / 0.42, q[0] / 0.42) for q in r] for r in B])
    for v, swell, r in ((0.0, ends[0], G[0]), (1.0, ends[1], G[-1])):
        way = 1.0 if v == 0.0 else -1.0
        y, top = r[0][1], curve(shell.table, shell.y(v))[2]
        ring = np.array([r[2] * (-1, 1, 1)] + shell.inside(v, y, UNDER + (tuck if v == 0.0 else 0), 7) + [r[2]])
        mid = np.array([0, y, low + 0.62 * (top - low)])
        uv = lambda p: (0.5 + p[0] / 0.42, 0.2 - (p[2] - low) / 0.42)
        def lobe(k):                    # nearer the middle, further out, and least at the belly
            p = mid + (ring - mid) * k
            up = np.clip((p[:, 2] - low) / (top - low), 0, 1)
            p[:, 1] = y + way * swell * np.sqrt(1 - k * k) * np.clip(1.5 * up, 0.12, 1)
            return p
        tip = mid + (0, way * swell, 0)
        P = [ring, lobe(0.66)] if swell > 0.07 else [ring]
        back = np.array([0, way, 0])
        N = [[unit(0.55 * unit((p - mid) * (1, 0, 1)) + 0.5 * back) for p in ring], [unit(0.6 * unit((p - mid) * (1, 0, 1)) + back) for p in P[-1]]]
        if len(P) > 1:
            rows(mesh, 'flesh', P, N, [[uv(p) for p in q] for q in P])
        fan(mesh, 'flesh', tip, back, uv(tip), P[-1], N[1] if len(P) > 1 else N[0], [uv(p) for p in P[-1]])


def horn(mesh, foot, tip, r, sides=5):
    """A horn on the crown, bent back, its picture's pale root at its tip as the game lays it."""
    foot, tip = np.asarray(foot, float), np.asarray(tip, float)
    knee = foot + (tip - foot) * 0.5 + (0, -0.008, 0.004)
    ang = -np.pi / 2 + np.arange(sides + 1) / sides * TAU
    d = [np.array([np.cos(a), np.sin(a), 0]) for a in ang]
    P = [[foot + q * r * (1, 1.05, 1) for q in d], [knee + q * r * 0.52 for q in d]]
    N = [[unit(q + (0, 0, 0.35)) for q in d]] * 2
    U = [[(j / sides, v) for j in range(sides + 1)] for v in (0.98, 0.5)]
    rows(mesh, 'horn', P, N, U)
    for j in range(sides):
        tri(mesh, 'horn', [P[1][j], P[1][j + 1], tip], [N[1][j], N[1][j + 1], unit(N[1][j] + N[1][j + 1])], [U[1][j], U[1][j + 1], ((j + 0.5) / sides, 0.03)])


# A part's shell at places along it: y, the rim's half width and height, and the crown's height. Where two parts meet
# the rear one's plate lies over the front one's.
def first():
    """The part behind the head, drawn in to a neck."""
    m = F.Mesh()
    s = Plates([(0.0, 0.178, 0.003, 0.218), (-0.101, 0.18, 0.001, 0.184), (-0.198, 0.143, -0.008, 0.128), (-0.256, 0.078, -0.03, 0.05)], 0.0, -0.256)
    s.draw(m, over=0.0, mids=(2,), lip=0.006)
    flesh(m, s, lambda y: np.interp(-y, (0, 0.1, 0.2, 0.256), (0.133, 0.133, 0.104, 0.052)), (0.085, 0.02),
          [(0.0, -0.004), (0.55, 0.006), (1.0, -0.008)])
    horn(m, (0, -0.074, 0.18), (0, -0.036, 0.252), 0.026)
    return m


def second():
    m = F.Mesh()
    s = Plates([(-0.004, 0.226, 0.037, 0.25), (-0.166, 0.233, 0.034, 0.252), (-0.312, 0.184, 0.008, 0.212)], -0.004, -0.306)
    s.draw(m)
    flesh(m, s, lambda y: np.interp(-y, (0, 0.166, 0.312), (0.17, 0.17, 0.133)), (0.1, 0.03),
          [(0.0, -0.006), (0.45, 0.007), (1.0, -0.006)])
    horn(m, (0, -0.138, 0.247), (0, -0.103, 0.332), 0.026)
    return m


def third():
    """The widest part, which the rest hang from."""
    m = F.Mesh()
    s = Plates([(0.342, 0.192, 0.014, 0.236), (0.169, 0.274, 0.04, 0.289), (0.0, 0.227, 0.038, 0.25)], 0.34, 0.004)
    s.draw(m)
    flesh(m, s, lambda y: np.interp(y, (0, 0.169, 0.34), (0.157, 0.2, 0.145)), (0.06, 0.1),
          [(0.0, -0.006), (0.48, 0.008), (1.0, -0.006)])
    horn(m, (0, 0.15, 0.28), (0, 0.206, 0.367), 0.027)
    return m


def fourth():
    m = F.Mesh()
    s = Plates([(0.289, 0.117, -0.02, 0.134), (0.144, 0.165, -0.004, 0.222), (0.0, 0.197, 0.006, 0.236)], 0.287, 0.003)
    s.draw(m)
    flesh(m, s, lambda y: np.interp(y, (0, 0.144, 0.289), (0.145, 0.148, 0.108)), (0.045, 0.1),
          [(0.0, -0.006), (0.5, 0.005), (1.0, -0.006)], tuck=0.014)
    horn(m, (0, 0.126, 0.215), (0, 0.17, 0.258), 0.024)
    return m


def tail():
    """The last plates, and the flesh they end in."""
    m = F.Mesh()
    s = Plates([(0.196, 0.05, -0.006, 0.014), (0.1, 0.083, -0.018, 0.081), (0.0, 0.105, -0.028, 0.128)], 0.196, 0.002)
    s.draw(m, over=0.014, first=1)
    # Its flesh runs on past the shell to a blunt tip.
    low, n = -0.077, 5
    P = []
    for y, w, rim in ((0.0, 0.086, -0.018), (0.12, 0.072, -0.012), (0.196, 0.047, 0.006), (0.24, 0.026, -0.03)):
        a = np.linspace(0, np.pi, n)
        lo = low + 0.004 * (y > 0.2)
        P.append([(w * np.cos(q) * (1.08 if 0 < np.sin(q) < 0.6 else 1.0), y, rim + (lo - rim) * np.sin(q) ** 0.7) for q in a])
    P = np.array(P)
    out = P - np.array([[(0, q[0][1], -0.02)] for q in P])
    N = normals(P, out)
    U = [[(q[1] / 0.42, 0.52 + 0.5 * abs(1 - 2 * j / (n - 1))) for j, q in enumerate(r)] for r in P]
    rows(m, 'flesh', P, N, U)
    tip = np.array([0.001, 0.259, -0.064])
    # Past the shell its back is rounded over, from under the last plate down to the tip.
    crest = [np.array([0, 0.192, 0.011]), np.array([0, 0.24, -0.016])]
    back = [unit((0, 0.35, 1.0)), unit((0, 0.6, 1.0))]
    M = [[unit(N[i][-1] + (0, 0, 0.5)), c, unit(N[i][0] + (0, 0, 0.5))] for i, c in zip((-2, -1), back)]
    W = [[U[i][-1], (q[1] / 0.42, 1.12), U[i][0]] for i, q in zip((-2, -1), crest)]
    rows(m, 'flesh', [[P[i][-1], q, P[i][0]] for i, q in zip((-2, -1), crest)], M, W)
    fan(m, 'flesh', tip, unit((0, 1.0, 0.2)), (0.62, 1.0), [*P[-1], crest[1], P[-1][0]], [*N[-1], back[1], N[-1][0]], [*U[-1], W[1][1], U[-1][0]])
    # The swell at its front, inside the part ahead.
    ring = [(-0.08, 0.002, -0.074)] + s.inside(1.0, 0.002, UNDER, 7) + [(0.08, 0.002, -0.074)]
    mid = np.array([0, -0.06, 0.04])
    uv = lambda p: (0.5 + p[0] / 0.42, 0.3 - p[2] / 0.42)
    fan(m, 'flesh', mid, (0, -1.0, 0), uv(mid), ring, [unit((p[0] * 6, -0.6, (p[2] - 0.02) * 6)) for p in ring], [uv(p) for p in ring])
    return m


def grub_head():
    """The small black head: a domed cap, a feeler laid along each side of its lip, and the mouth sunk in its
    underside. The picture is laid on it from the side, as the game's is."""
    m = F.Mesh()
    n = 8
    ang = np.pi / 2 + np.arange(n + 1) / n * TAU
    uv = lambda p: (np.clip((0.008 - p[1]) / 0.135, 0.01, 0.99), np.clip((0.058 - p[2]) / 0.102, 0.01, 0.99))
    def laid(ring):         # round its front half, the picture runs on evenly from the side to the middle
        s, f = uv(ring[2])[0], uv(ring[n // 2])[0]
        return [(s + (f - s) * (1 - abs(j - n / 2) / 2), uv(p)[1]) if abs(j - n / 2) < 2 else uv(p) for j, p in enumerate(ring)]
    levels = [(-0.044, 0.079, 0.062, -0.064), (-0.005, 0.077, 0.06, -0.055), (0.034, 0.058, 0.05, -0.038)]
    P = np.array([[(rx * np.cos(a), yc + ry * np.sin(a) * (1.0 if np.sin(a) < 0 else 0.92), z) for a in ang] for z, rx, ry, yc in levels])
    out = P - (0, -0.05, -0.04)
    N = normals(P, out)
    N[:, -1] = N[:, 0] = unit(N[:, 0] + N[:, -1])
    rows(m, 'head', P, N, [laid(r) for r in P])
    crown = np.array([0, -0.022, 0.059])
    fan(m, 'head', crown, (0, -0.15, 1.0), uv(crown), P[-1], [unit(q + (0, 0, 0.8)) for q in N[-1]], laid(P[-1]))
    # The mouth.
    low = lambda p: (np.clip(0.5 + p[0] / 0.166, 0, 1), np.clip((-0.002 - p[1]) / 0.125, 0, 1))
    c = np.array([0, -0.064, -0.044])
    ring, inner = P[0], c + (P[0] - c) * 0.72 + (0, 0, 0.012)
    down = np.array([0, 0, -1.0])
    rows(m, 'mouth', [ring, inner], [[down] * (n + 1), [unit(down - 0.5 * unit(p - c)) for p in inner]], [[low(p) for p in r] for r in (ring, inner)])
    fan(m, 'mouth', c + (0, 0, 0.02), down, low(c), inner, [unit(down - 0.3 * unit(p - c)) for p in inner], [low(p) for p in inner])
    # The feelers, where the picture paints them: thick at the rear, tapering round the lip to its front.
    for side in (-1.0, 1.0):
        spine = [((0.076, -0.03, -0.033), 0.006), ((0.079, -0.055, -0.032), 0.013), ((0.06, -0.095, -0.032), 0.012), ((0.024, -0.126, -0.034), 0.005)]
        Q, M, U = [], [], []
        for i, (p, r) in enumerate(spine):
            p = np.array(p) * (side, 1, 1)
            o = unit((p - (0, -0.064, 0)) * (1, 1, 0))
            ring = [np.cos(a) * o + np.array([0, 0, np.sin(a)]) for a in (1.75, 0.6, -0.6, -1.75)]
            Q.append([p + r * d for d in ring]); M.append([unit(d + (0, 0, 1e-3)) for d in ring])
            U.append([(0.25 + 0.55 * i / 3, v) for v in (0.77, 0.82, 0.9, 0.96)])
        rows(m, 'head', Q, M, U)
    return m


# --- The older grub --------------------------------------------------------------------------------

def roll(stations, v0, u0, sides=12, turn=1.0):
    """A soft body part through its stations (y, half width, height above and below its middle): round above and
    fuller below, as the game's. Its picture is laid alike on both sides, from the top down."""
    m = F.Mesh()
    ang = np.arange(sides + 1) / sides * TAU
    P = []
    for y, w, up, dn in stations:
        ring = []
        for a in ang:
            s, c = np.sin(a), np.cos(a)
            n = 2 / 2.1 if c > 0 else 2 / 2.7
            ring.append((w * np.sign(s) * abs(s) ** n * (1 - 0.06 * c), y, (up if c > 0 else dn) * np.sign(c) * abs(c) ** n))
        P.append(ring)
    P = np.array(P)
    mid = np.array([[(0, r[0][1], 0)] for r in P])
    N = normals(P, P - mid)
    N[:, 0] = N[:, -1] = unit(N[:, 0] + N[:, -1])
    # Along its middle the picture lies as the game's; towards its ends it follows the surface in.
    k = len(P) // 2
    step = np.linalg.norm(np.diff(P, axis=0), axis=-1).mean(1)
    along = [stations[k][0] + (step[k:i].sum() if i >= k else -step[i:k].sum()) for i in range(len(P))]
    U = [[(u0 + y * 2.2, v0 + 1.35 * (1 - abs(1 - 2 * j / sides))) for j, p in enumerate(r)] for r, y in zip(P, along)]
    rows(m, 'flesh', P, N, U)
    for i, way in ((0, -1.0), (-1, 1.0)):
        c = np.array([0, stations[i][0] + way * 0.03, 0])
        fan(m, 'flesh', c, (0, way, 0), (u0 + (along[i] + way * 0.1) * 2.2, v0 + 0.6), P[i], N[i], U[i])
    return m


def scaled(profile, front, rear, w, up, dn):
    """Stations along a part from `front` to `rear`, `profile` giving (place 0 to 1, size) and w, up and dn the sizes
    at its two ends."""
    return [(front + (rear - front) * t, *(k * np.interp(t, (0, 1), e) for e in (w, up, dn))) for t, k in profile]


# A roll of the soft body: narrow inside the part ahead, a round shoulder, a crease, and a second swell that ends in a
# lip over the part behind.
ROLL = [(-0.25, 0.66), (-0.02, 0.95), (0.2, 1.02), (0.46, 0.95), (0.72, 1.03), (1.08, 1.0), (1.2, 0.8)]


def soft_first():
    return roll(scaled([(-0.36, 0.42), (-0.17, 0.74), *ROLL[1:]], -0.264, 0.042, (0.236, 0.262), (0.24, 0.258), (0.232, 0.27)), 0.6, 1.7)


def soft_second():
    return roll(scaled(ROLL, -0.03, 0.255, (0.25, 0.215), (0.294, 0.248), (0.29, 0.258)), 0.17, 0.5)


def soft_third():
    return roll(scaled(ROLL, -0.11, 0.123, (0.252, 0.208), (0.252, 0.205), (0.249, 0.22)), 0.96, 1.05)


def soft_fourth():
    return roll(scaled(ROLL, -0.185, 0.01, (0.182, 0.158), (0.216, 0.192), (0.212, 0.187)), 0.0, 1.78)


def soft_last():
    """The last part, drawn in to a soft point."""
    return roll(scaled([(-0.22, 0.6), (0.0, 0.9), (0.3, 1.02), (0.55, 0.96), (1.0, 1.0), (1.8, 0.7), (2.55, 0.3)],
                       -0.3, -0.19, (0.126, 0.14), (0.148, 0.169), (0.146, 0.168)), 0.83, 1.29)


def soft_head():
    """The older grub's round head, drawn to a snout with the picture's eye on each side."""
    m = F.Mesh()
    n = 12
    ang = np.arange(n + 1) / n * TAU
    # Down the head from its crown at the rear to its snout: y, the middle's height, half width and half height.
    line = [(0.119, 0.0, 0.082, 0.079), (0.075, -0.002, 0.103, 0.083), (0.02, -0.01, 0.1, 0.078), (-0.03, -0.02, 0.072, 0.066), (-0.066, -0.034, 0.042, 0.044)]
    # The game's picture is laid from the side: along the head, and down it.
    # Towards the middle it runs on ahead, or it would smear across the snout.
    uv = lambda p: (np.clip(0.41 + p[1] * 4.95 + (abs(p[0]) - 0.07) * 0.8, 0.01, 0.99), np.clip(0.5 - p[2] * 6.0, 0.02, 0.98))
    P = np.array([[(w * np.sin(a) * (1 - 0.1 * np.cos(a)), y, z + h * np.cos(a)) for a in ang] for y, z, w, h in line])
    # A brow over each eye.
    for r, k in ((1, 0.4), (2, 1.0)):
        for j in (2, n - 2):
            P[r][j] += (0.007 * k * np.sign(P[r][j][0]), -0.003 * k, 0.006 * k)
    N = normals(P, P - np.array([[(0, y + 0.01, z)] for y, z, _, _ in line]))
    N[:, 0] = N[:, -1] = unit(N[:, 0] + N[:, -1])
    rows(m, 'face', P, N, [[uv(p) for p in r] for r in P])
    for i, c, d in ((0, (0, 0.121, 0.0), (0, 1.0, 0)), (-1, (0, -0.083, -0.036), (0, -1.0, 0))):
        fan(m, 'face', np.array(c), d, uv(c), P[i], N[i], [uv(p) for p in P[i]])
    return m


def claws(left):
    """Three claws, each round and bent, from the game's shoulder, knuckle and tip."""
    m = F.Mesh()
    s, rise = (-1.0, 0.0) if left else (1.0, 0.038)
    sides = 4
    for k, (yc, toe) in enumerate(((-0.065, -0.025), (0.0, 0.0), (0.065, 0.025))):
        line = [((0.227 * s, toe, 0.07 + rise), 0.006), ((0.03 * s, yc, 0.012 + rise), 0.026), ((0.027 * s, yc, -0.062 + rise), 0.016), ((-0.022 * s, yc, -0.146 + rise), 0.0)]
        ang = np.arange(sides + 1) / sides * TAU
        P, N, U = [], [], []
        for i, (p, r) in enumerate(line):
            a, b = line[max(i - 1, 0)][0], line[min(i + 1, 3)][0]
            d = unit(np.subtract(b, a))
            b1 = np.array([0, 1.0, 0]); b2 = unit(np.cross(d, b1))
            ring = [np.cos(q) * b1 + np.sin(q) * b2 for q in ang]
            P.append([np.array(p) + r * q for q in ring]); N.append(ring)
            U.append([(0.15 + 0.35 * k + 0.13 * np.cos(q), (0.02, 0.27, 0.6, 0.98)[i]) for q in ang])
        rows(m, 'claw', P, N, U)
    return m


# --- The egg ---------------------------------------------------------------------------------------

EGG_TABLE = [(0.004, 0.147), (0.092, 0.27), (0.271, 0.353), (0.464, 0.37), (0.667, 0.342), (0.839, 0.262), (0.925, 0.18), (0.975, 0.095)]
ROOTS = [(-0.4325, -0.413, 0.439), (0.4325, -0.413, 0.439), (0.0, 0.563, 0.0)]
SPLIT = 0.271               # where the clear shell stands on its solid cup


def egg_at(a, z, waves):
    """The shell's point at angle `a` (from the front) and height z: uneven, and drawn out a little over each root."""
    r = curve(EGG_TABLE, z)[0]
    d = np.array([np.sin(a), -np.cos(a), 0.0])
    q = np.array([d[0], d[1], z * 2.2])
    lump = sum(np.sin(k @ q * 1.0 + p) for k, p in waves) / len(waves) ** 0.5
    r *= 1 + 0.02 * lump * np.clip((1.0 - z) * 5, 0, 1)
    for x, y, _ in ROOTS:
        c = np.dot(d[:2], unit((x, y)))
        r += 0.045 * max(c, 0) ** 14 * np.exp(-((z - 0.1) / 0.13) ** 2)
    return d * r + (0, 0, z)


def egg():
    m = F.Mesh()
    rng = np.random.default_rng(41)
    waves = [(unit(rng.normal(size=3)) * rng.uniform(2.0, 4.2), rng.uniform(0, TAU)) for _ in range(7)]
    n = 20
    ang = np.arange(n + 1) / n * TAU
    side = [1 - abs(1 - (2 * j / n % 1) * 2) for j in range(n + 1)]      # 0 at front and back, 1 at each side
    side = [s * (1 if j < n / 2 else -1) for j, s in enumerate(side)]
    def normal(a, z):
        e = 0.03
        z = np.clip(z, 0.01, 0.965)
        t = np.cross(egg_at(a + e, z, waves) - egg_at(a - e, z, waves), egg_at(a, z + 0.01, waves) - egg_at(a, z - 0.01, waves))
        return unit(t * np.sign(np.dot(t, (np.sin(a), -np.cos(a), 0))))
    def band(mat, zs, v):
        P = [[egg_at(a, z, waves) for a in ang] for z in zs]
        N = [[normal(a, z) for a in ang] for z in zs]
        U = [[(0.5 + 0.49 * s * curve(EGG_TABLE, z)[0] / 0.365, v(z)) for s in side] for z in zs]
        rows(m, mat, P, N, U)
        return P, N, U
    # The clear shell's far wall, seen from inside. It comes first, so the near wall is laid over it.
    far = [SPLIT, 0.45, 0.65, 0.83, 0.93]
    ring = [[egg_at(a, z, waves) * (0.98, 0.98, 1) for a in ang[::2]] for z in far]
    inward = [[-normal(a, z) for a in ang[::2]] for z in far]
    down = lambda z: np.interp(z, (0.271, 0.464, 0.667, 0.839, 0.955, 0.995), (0.74, 0.54, 0.33, 0.16, 0.04, 0.0))
    U = [[(0.5 + 0.49 * s * curve(EGG_TABLE, z)[0] / 0.365, down(z)) for s in side[::2]] for z in far]
    rows(m, 'egg', ring, inward, U)
    fan(m, 'egg', np.array([0, 0, 0.985]), (0, 0, -1.0), (0.5, 0.0), ring[-1], inward[-1], U[-1])
    band('cup', [0.004, 0.07, 0.17, SPLIT], lambda z: np.interp(z, (0, 0.092, 0.271), (1.0, 0.81, 0.44)))
    P, N, U = band('egg', [SPLIT, 0.4, 0.53, 0.66, 0.78, 0.875, 0.95], down)
    fan(m, 'egg', np.array([0.006, 0.004, 0.996]), (0, 0, 1.0), (0.5, 0.0), P[-1], [unit(q + (0, 0, 0.6)) for q in N[-1]], U[-1])
    # The roots, from under the shell to their tips on the floor.
    for k, (x, y, _) in enumerate(ROOTS):
        d = unit((x, y, 0))
        far = np.hypot(x, y)
        across = np.array([-d[1], d[0], 0])
        bend = (0.02, -0.022, 0.018)[k]
        Q, M, W = [], [], []
        for i, (r, w, h) in enumerate(((0.09, 0.118, 0.07), (0.23, 0.108, 0.098), (0.35, 0.066, 0.06), (0.46, 0.03, 0.031), (far, 0.0, 0.002))):
            r = r * far / 0.58 if i > 1 else r
            c = d * r + across * bend * np.sin(i / 4 * np.pi)
            row = [c + across * w * np.cos(a) + (0, 0, 0.001 + h * np.sin(a)) for a in np.linspace(0, np.pi, 6)]
            Q.append(row); M.append([unit(across * np.cos(a) * h + np.array([0, 0, 1.0]) * np.sin(a) * w + d * 0.02 + (0, 0, 0.004)) for a in np.linspace(0, np.pi, 6)])
            W.append([(1.5 + (0.32 - 0.07 * i) * np.cos(a), 0.55 - 0.137 * i) for a in np.linspace(0, np.pi, 6)])
        rows(m, 'cup', Q, M, W)
    unborn(m)
    return m


def unborn(m):
    """The grub curled inside: its head at the front, its back behind and its tail tucked up before it, in the place of
    the game's."""
    line = [((0, -0.075, 0.612), 0.062), ((0, -0.02, 0.612), 0.083), ((0, 0.05, 0.59), 0.09), ((0, 0.098, 0.53), 0.104), ((0, 0.112, 0.455), 0.095),
            ((0, 0.09, 0.375), 0.101), ((0, 0.03, 0.312), 0.088), ((0, -0.045, 0.285), 0.09), ((0, -0.12, 0.302), 0.066), ((0, -0.17, 0.35), 0.044), ((0, -0.19, 0.405), 0.0)]
    # Its normals lean up, so its shaded side still shows through the shell.
    soft = lambda q: unit(np.asarray(q) * 0.55 + (0, 0, 0.8))
    n = 7
    ang = np.arange(n + 1) / n * TAU
    P, N, U = [], [], []
    run = 0.0
    for i, (p, r) in enumerate(line):
        a, b = line[max(i - 1, 0)][0], line[min(i + 1, len(line) - 1)][0]
        d = unit(np.subtract(b, a))
        b1 = np.array([1.0, 0, 0]); b2 = np.cross(d, b1)
        ring = [np.cos(q) * b1 + np.sin(q) * b2 for q in ang]
        run += np.linalg.norm(np.subtract(p, line[max(i - 1, 0)][0]))
        P.append([np.array(p) + q * r for q in ring]); N.append([soft(q) for q in ring])
        U.append([(run * 2.4, j / n * 1.4) for j in range(n + 1)])
    rows(m, 'flesh', P, N, U)
    # Its head.
    c, sides = np.array([0, -0.085, 0.622]), 8
    ang = np.arange(sides + 1) / sides * TAU
    Q = np.array([[(w * np.sin(a), y, z + h * np.cos(a)) for a in ang] for y, z, w, h in ((-0.045, 0.622, 0.055, 0.056), (-0.09, 0.624, 0.05, 0.046), (-0.122, 0.614, 0.027, 0.026))])
    M = normals(Q, Q - c)
    M[:, 0] = M[:, -1] = unit(M[:, 0] + M[:, -1])
    M = np.array([[soft(q) for q in r] for r in M])
    uv = lambda p: (np.clip(0.41 + (p[1] + 0.075) * 7, 0.01, 0.99), np.clip(0.5 - (p[2] - 0.622) * 8, 0.02, 0.98))
    rows(m, 'face', Q, M, [[uv(p) for p in r] for r in Q])
    tip = np.array([0, -0.134, 0.608])
    fan(m, 'face', tip, soft((0, -1.0, 0)), uv(tip), Q[-1], M[-1], [uv(p) for p in Q[-1]])


# --- Writing it out --------------------------------------------------------------------------------

# Each part, its maker and the game's triangles.
PARTS = {
    0x01002E53: (first, 42), 0x01002E54: (second, 39), 0x01002E55: (third, 38), 0x01002E56: (fourth, 34),
    0x01002E57: (tail, 14), 0x01002E58: (grub_head, 18),
    0x01001575: (soft_head, 28), 0x01001577: (lambda: claws(True), 42), 0x01001579: (lambda: claws(False), 42),
    0x0100157B: (soft_first, 24), 0x0100157D: (soft_second, 24), 0x0100157F: (soft_third, 24), 0x01001581: (soft_fourth, 24), 0x01001583: (soft_last, 24),
    0x0100263F: (egg, 157),
}
# The creatures, held to the limit as wholes.
WHOLES = {'the plated grub': range(0x01002E53, 0x01002E59), 'the older grub': [p for p in PARTS if 0x01001575 <= p <= 0x01001583], 'the egg': [0x0100263F]}
# The eggs a landblock places are drawn by their setups, with the part's own model. An egg has no motion to lose.
PLACED = {0x02000AE1: 0x0100263F, 0x02001706: 0x0100263F}


def triangles(mesh):
    return sum(len(x) for vs in mesh.parts.values() for x in vs[0]) // 3


def surfaced(path, id):
    """Gives the written model's materials the game's own surfaces."""
    doc = json.load(open(path))
    for m in doc['materials']:
        name = m['name']
        m.clear()
        m.update({'name': name, **({'doubleSided': True} if name in BOTH else {}),
                  'extras': {'retail_part': 0, 'retail_surface': LISTS[id].index(SURFACES[name])}})
    for k in ('images', 'textures', 'samplers'):
        doc.pop(k, None)
    open(path, 'w').write(json.dumps(doc, indent=1))


def manifest(pack):
    """The [[model]] tables, replacing this script's earlier ones (keeping their fingerprints), before the first
    variant table."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    prints, ids = {}, [*PARTS, *PLACED]
    for id in ids:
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
file = "{OUT}/0x{PLACED.get(id, id):08X}.gltf"

''' for id in ids)
    at = t.index('\n[[variant')
    open(path, 'w').write(t[:at + 1] + add + t[at + 1:])


if __name__ == '__main__':
    pack = sys.argv[1]
    F.TOOL, F.OUT = TOOL, OUT
    F.MATERIALS = {n: dict(picture=None, repeat=1.0) for n in SURFACES}
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    made = {}
    for id, (build, _) in PARTS.items():
        mesh = build()
        made[id] = triangles(mesh)
        P = np.concatenate([x for vs in mesh.parts.values() for x in vs[0]])
        print(f'0x{id:08X} {made[id]} triangles ', {k: sum(map(len, v[0])) // 3 for k, v in mesh.parts.items()}, P.min(0).round(3), P.max(0).round(3))
        path = os.path.join(pack, OUT, f'0x{id:08X}.gltf')
        F.write_gltf(path, mesh, weld=True, final=False)
        surfaced(path, id)
    for name, ids in WHOLES.items():
        n, limit = sum(made[i] for i in ids), 5 * sum(PARTS[i][1] for i in ids)
        print(f'{name}: {n} triangles, limit {limit}')
        if n > limit:
            sys.exit(f'{name} has {n} triangles, over {limit}')
    manifest(pack)
