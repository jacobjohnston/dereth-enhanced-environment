# arches.py: arched brick heads for the Town Network's doorways, drawn by vault.py into each cell's model.
# Every doorway is a square cut 3.3 m wide and 3 m tall. Each gets a segmental arch of two rings of brick on edge,
# springing from quoined jambs, standing a little proud of the wall with rounded arrises. Where a passage meets a
# hall the arch stands on the hall's face and runs a brick's depth into the passage, whose vault (vault.py) takes the
# arch's curve just above it; where a doorway pierces a thick wall (its flat head picture 0x05002796, hidden) the arch
# runs through it with a face on each side. All of it is in the square opening's own outline or proud of the wall, so
# the retail walls still stop the player.
import json, os, sys
from collections import defaultdict
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import townnet

TOOL = 'arches.py'
OUT = 'cells/0007'
# The flat head of a doorway through a thick wall, hidden where its arch is drawn.
HEAD = '0x05002796'
# The Town Network's own wall bricks: a doorway's room wall is one of these (the block's leftover cells are not).
WALLS = {'0x05002EA7', '0x05002EB9'}
# The arch's rise, each ring's depth and how many rings, the jambs' width, how far the faces stand proud (also the
# arrises' radius), and how far an arch runs into a passage.
RISE, RING, RINGS, JAMB, PROUD, DEPTH = 0.6, 0.32, 2, 0.45, 0.05, 0.38
# Metres the arch's flat pieces may stray from its underside's curve.
TOL = 0.008
# The surround's picture: metres from the opening's middle to each side, and its height.
PIC_X, PIC_Y, PIC_W = 2.2, 3.8, 2048
COURSE, JOINT = 0.15, 0.02

def rot(q, v):
    w, x, y, z = q; u = np.array([x, y, z])
    return v + 2 * np.cross(u, np.cross(u, v) + w * v)

def plane_normal(w):
    best = np.zeros(3)
    for k in range(len(w)):
        n = np.cross(w[(k + 1) % len(w)] - w[k], w[(k + 2) % len(w)] - w[k])
        if np.linalg.norm(n) > np.linalg.norm(best):
            best = n
    return best / np.linalg.norm(best)

def doorways(path):
    """The doorways: each portal under 4 m tall with a wall in its plane on one side (the room) and a passage on
    the other. Returns {passage cell: dict(frame, through, faces=[(centre at the floor, normal into the room,
    half width, height)])}, landblock frame."""
    cells = defaultdict(list)
    for line in open(path):
        d = json.loads(line)
        if len(d['pts']) >= 3:
            d['w'] = np.array([rot(d['q'], np.array(p)) + np.array(d['o']) for p in d['pts']])
            cells[d['cell']].append(d)
    by = defaultdict(list)
    for c, ps in cells.items():
        for p in ps:
            if p['portal']:
                by[tuple(sorted(tuple(np.round(x, 1)) for x in p['w']))].append(p)
    out = {}
    for ps in by.values():
        if len(ps) != 2:
            continue
        w = ps[0]['w']
        n = plane_normal(w)
        if abs(n[2]) > 0.3 or np.ptp(w[:, 2]) >= 4:
            continue
        lo, hi = w.min(0) - 0.3, w.max(0) + 0.3
        def walls(cell):
            return [p for p in cells[cell] if not p['portal'] and ((p['w'] >= lo) & (p['w'] <= hi)).all(1).any()
                    and abs(plane_normal(p['w']) @ n) > 0.95 and np.abs((p['w'] - w[0]) @ n).max() < 0.05]
        rooms = [p['cell'] for p in ps if any(q['pic'] in WALLS for q in walls(p['cell']))]
        if len(rooms) != 1:
            continue
        room = rooms[0]
        passage = next(p['cell'] for p in ps if p['cell'] != room)
        c = w.mean(0); c[2] = w[:, 2].min()
        floor = np.concatenate([p['w'] for p in cells[room] if not p['portal']]).mean(0)
        if (floor - c) @ n < 0:
            n = -n
        n = np.array([n[0], n[1], 0.0]); n /= np.linalg.norm(n)
        side = np.array([-n[1], n[0], 0.0])
        half = float(np.ptp(w @ side)) / 2
        p0 = cells[passage][0]
        e = out.setdefault(passage, dict(frame=(np.array(p0['o']), p0['q'], p0['env']),
                                         through=any(p['pic'] == HEAD for p in cells[passage]), faces=[]))
        e['faces'].append((c, n, half, float(np.ptp(w[:, 2]))))
    return out

class Arch:
    """One doorway's arch in its own frame: t across the opening, v up from the floor, d out from the face."""
    def __init__(self, half, height):
        self.w, self.H = half, height
        self.R = (half * half + RISE * RISE) / (2 * RISE)
        self.c = height - self.R                      # the arch's centre, below the floor's level by far
        self.Hs = height - RISE                        # the springing
        self.B = RING * RINGS
        self.t0 = np.arcsin(half / self.R)             # half the angle the arch spans
        # Pieces along the curve: as many as the underside, seen against the passage, needs to stay within TOL.
        step = 2 * np.arccos(1 - TOL / self.R)
        self.k = max(2, int(np.ceil(2 * self.t0 / step)))
        r, J = PROUD, JAMB
        # Where the jamb's rounded edge meets the arch's: the rounded edges' outer lines crossing.
        self.kink = np.array([half + r, self.c + np.sqrt((self.R + r) ** 2 - (half + r) ** 2)])
        self.tk = np.arcsin((half + r) / (self.R + r))
        # Where the jamb's outer side meets the arch's outer edge.
        self.te = np.arcsin(min(1, (half + J) / (self.R + self.B)))
        self.vj = self.c + np.sqrt(max(0, (self.R + self.B) ** 2 - (half + J) ** 2))
    def at(self, th, rad):
        return np.array([rad * np.sin(th), self.c + rad * np.cos(th)])
    def stations(self):
        """The opening's outline: base point, direction out into the surround (unit), and the offset that reaches
        the rounded edge's outer line (the corner's mitre), from the right jamb's foot over the arch to the left's."""
        w, Hs = self.w, self.Hs
        out = [((w, 0.0), (1.0, 0.0), (1.0, 0.0), 'jamb')]
        # The springing: a mitre between the jamb and the arch.
        def spring(sgn):
            m1 = np.array([sgn, 0.0]); m2 = np.array([sgn * np.sin(self.t0), np.cos(self.t0)])
            off = (self.kink * [sgn, 1] - np.array([sgn * w, Hs])) / PROUD
            return ((sgn * w, Hs), tuple(m2), tuple(off), 'spring')
        out.append(spring(1))
        for th in np.linspace(self.t0, -self.t0, self.k + 1)[1:-1]:
            m = (np.sin(th), np.cos(th))
            out.append((tuple(self.at(th, self.R)), m, m, 'arch'))
        out.append(spring(-1))
        out.append(((-w, 0.0), (-1.0, 0.0), (-1.0, 0.0), 'jamb'))
        return out

class Mesh:
    def __init__(self):
        self.p, self.n, self.uv, self.t = [], [], [], []
    def quad(self, a, b, c, d, na, nb, nc, nd, ua, ub, uc, ud):
        i = len(self.p)
        self.p += [a, b, c, d]; self.n += [na, nb, nc, nd]; self.uv += [ua, ub, uc, ud]
        self.t += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
    def fan(self, pts, nrm, uvs):
        i = len(self.p)
        self.p += list(pts); self.n += [nrm] * len(pts); self.uv += list(uvs)
        self.t += [(i, i + k, i + k + 1) for k in range(1, len(pts) - 1)]
    def arrays(self):
        """Points, normals, coordinates and triangles, each triangle's front along its normals."""
        p, n, uv, t = np.array(self.p), np.array(self.n, float), np.array(self.uv), np.array(self.t)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        back = (f * (n[t[:, 0]] + n[t[:, 1]] + n[t[:, 2]])).sum(1) < 0
        t[back] = t[back][:, [0, 2, 1]]
        return p, n, uv, t

def picture_uv(q, flip):
    """The surround picture's coordinates of point q (t, v) on a face."""
    return ((flip * q[0] + PIC_X) / (2 * PIC_X), 1 - q[1] / PIC_Y)

def face(mesh, a, X, flip, depth, sgn=1):
    """One face of the surround at depth `depth`: the rounded edge round the opening, the arch band, the jambs and
    the proud edge outside. X maps (t, v, d) to the landblock; sgn -1 for a face looking the other way."""
    r, J, R, B = PROUD, JAMB, a.R, a.B
    fwd = X(0, 0, sgn) - X(0, 0, 0)
    P = lambda t, v, d=0.0: X(t, v, depth + sgn * d)
    uv = lambda q: picture_uv(q, flip * sgn)
    st = a.stations()
    # The rounded edge, swept along the outline in one bevel whose normals turn it round, its picture unrolled
    # inward from the face.
    phis = np.linspace(0, np.pi / 2, 2)
    for (p0, m0, o0, _), (p1, m1, o1, _) in zip(st[:-1], st[1:]):
        for f0, f1 in zip(phis[:-1], phis[1:]):
            pts, nrm, uvs = [], [], []
            for (p, m, o), f in [((p0, m0, o0), f0), ((p1, m1, o1), f0), ((p1, m1, o1), f1), ((p0, m0, o0), f1)]:
                p, m, o = np.array(p), np.array(m), np.array(o)
                q = p + o * r * (1 - np.cos(f))
                pts.append(P(q[0], q[1], r * np.sin(f)))
                nrm.append(np.cos(f) * -(X(m[0], m[1], 0) - X(0, 0, 0)) + np.sin(f) * fwd)
                uvs.append(uv(p + m * (r - r * (np.pi / 2 - f))))
            mesh.quad(*pts, *nrm, *uvs)
    # The arch band, from springing to springing.
    arch = [s for s in st if s[3] != 'jamb']
    ths = [a.tk] + [np.arctan2(s[0][0], s[0][1] - a.c) for s in arch[1:-1]] + [-a.tk]
    for (s0, th0), (s1, th1) in zip(zip(arch[:-1], ths[:-1]), zip(arch[1:], ths[1:])):
        q = (np.array(s0[0]) + np.array(s0[2]) * r, a.at(th0, R + B), a.at(th1, R + B), np.array(s1[0]) + np.array(s1[2]) * r)
        mesh.quad(*[P(*x, r) for x in q], *[fwd] * 4, *[uv(x) for x in q])
    # The jambs, each a convex piece up to the arch's outer edge.
    for g in (1, -1):
        poly = [(g * (a.w + r), 0.0), (g * (a.w + J), 0.0), (g * (a.w + J), a.vj), tuple(a.at(g * a.tk, R + B)),
                (g * a.kink[0], a.kink[1])]
        mesh.fan([P(*q, r) for q in poly], fwd, [uv(np.array(q)) for q in poly])
    # The proud edge outside: up a jamb's outer side, over the arch's outer edge and down the other.
    out = [(a.w + J, 0.0), (a.w + J, a.vj)] + [tuple(a.at(th, R + B)) for th in ths] + [(-a.w - J, a.vj), (-a.w - J, 0.0)]
    for q0, q1 in zip(out[:-1], out[1:]):
        q0, q1 = np.array(q0), np.array(q1)
        e = q1 - q0; m = np.array([e[1], -e[0]]) / np.linalg.norm(e)   # outward: the outline runs counter-clockwise
        nm = X(m[0], m[1], 0) - X(0, 0, 0)
        mesh.quad(P(*q0, 0), P(*q1, 0), P(*q1, r), P(*q0, r), *[nm] * 4, uv(q0 - m * r), uv(q1 - m * r), uv(q1), uv(q0))

def soffit(mesh, a, X, flip, d0, d1, split=None):
    """The arch's underside from depth d0 (the face) back to d1, its picture unrolled inward from the face at d0,
    and past `split` from the face at d1 (an arch through a wall)."""
    st = [s for s in a.stations() if s[3] != 'jamb']
    parts = [(d0, d1, d0, flip)] if split is None else [(d0, split, d0, flip), (split, d1, d1, -flip)]
    for (p0, m0, _, _), (p1, m1, _, _) in zip(st[:-1], st[1:]):
        for e0, e1, at, f in parts:
            pts, nrm, uvs = [], [], []
            for p, m, d in [(p0, m0, e0), (p1, m1, e0), (p1, m1, e1), (p0, m0, e1)]:
                p, m = np.array(p), np.array(m)
                pts.append(X(p[0], p[1], d))
                nrm.append(-(X(m[0], m[1], 0) - X(0, 0, 0)))
                uvs.append(picture_uv(p + m * (PROUD - PROUD * np.pi / 2 - abs(d - at)), f))
            mesh.quad(*pts, *nrm, *uvs)

def lip(mesh, a, X, flip, d):
    """The arch's back, looking into the passage: the lip between its underside and the passage's vault, which takes
    the arch's curve PROUD above it."""
    st = [s for s in a.stations() if s[3] != 'jamb']
    nb = X(0, 0, -1) - X(0, 0, 0)
    for (p0, m0, _, _), (p1, m1, _, _) in zip(st[:-1], st[1:]):
        q = [np.array(p0), np.array(p1), np.array(p1) + np.array(m1) * PROUD, np.array(p0) + np.array(m0) * PROUD]
        mesh.quad(*[X(x[0], x[1], d) for x in q], *[nb] * 4, *[picture_uv(x, -flip) for x in q])

def frame(c, n):
    side = np.array([-n[1], n[0], 0.0])
    return lambda t, v, d: c + t * side + v * np.array([0, 0, 1.0]) + d * n

def build(path):
    """Each passage cell's arch triangles, landblock frame: {cell: dict(frame, hide, mesh)}."""
    out = {}
    for cell, e in sorted(doorways(path).items()):
        mesh = Mesh()
        flip = 1 if int(cell, 16) % 2 else -1
        if e['through']:
            # Both faces of one opening through a wall: the face nearer the passage's first portal and its depth.
            (c, n, half, h), (c2, _, _, _) = e['faces'][0], e['faces'][1]
            a = Arch(half, h)
            X = frame(c, n)
            depth = -float((c - c2) @ n)
            face(mesh, a, X, flip, 0.0)
            face(mesh, a, X, flip, depth, -1)
            soffit(mesh, a, X, flip, 0.0, depth, depth / 2)
            hide = [HEAD]
        else:
            for c, n, half, h in e['faces']:
                a = Arch(half, h)
                X = frame(c, n)
                face(mesh, a, X, flip, 0.0)
                soffit(mesh, a, X, flip, 0.0, -DEPTH)
                lip(mesh, a, X, flip, -DEPTH)
            hide = []
        out[cell] = dict(frame=e['frame'], hide=hide, mesh=mesh.arrays())
    return out

# The surround's picture.

def paint(src, seed=4231):
    """The surround's colour, normal, metal-roughness and occlusion pictures, the arch's bricks painted flat round
    the arch and bent onto it, the jambs' courses painted in place."""
    rng = np.random.default_rng(seed)
    tones = [b['rgb'] for b in townnet.bricks(townnet.read(os.path.join(src, '0x05002EA7.png')))]
    a = Arch(3.333 / 2, 3.0)
    texel = 2 * PIC_X / PIC_W
    Hn = int(round(PIC_Y / texel / 4)) * 4
    # The jambs, in place: courses of 13 cm bricks, alternate courses a long and a short brick from the opening.
    laid = []
    t2x = lambda t: (t + PIC_X) / texel
    v2y = lambda v: (PIC_Y - v) / texel
    G = townnet.GROW
    for k in range(int(PIC_Y / COURSE) + 1):
        v0, v1 = k * COURSE + JOINT / 2, (k + 1) * COURSE - JOINT / 2
        cuts = [0.30, 0.47] if k % 2 == 0 else [0.15, 0.32]
        for g in (1, -1):
            edges = [-0.12] + [x for c_ in cuts for x in (c_ - JOINT / 2, c_ + JOINT / 2)] + [JAMB + 0.3]
            for e0, e1 in zip(edges[0::2], edges[1::2]):
                t0_, t1_ = sorted((g * (a.w + e0), g * (a.w + e1)))
                laid.append(dict(rect=tuple(int(round(x)) for x in (t2x(t0_) + G, v2y(v1) + G, t2x(t1_) - G, v2y(v0) - G)),
                                 rgb=tones[rng.integers(len(tones))]))
    blank = np.zeros((Hn, PIC_W, 3), np.float32)
    rgb, hgt, rough, occ = townnet.paint('jambs', blank, (2 * PIC_X, PIC_Y), 1, seed, laid)
    # The arch's bricks, flat: rows of rings (the inner one wrapping round onto the underside), each brick on edge.
    # Across: metres round the arch at the rings' middle; up: metres out from its centre, from the underside's far
    # end to past the outer ring.
    ref = a.R + a.B / 2
    rho0, rho1 = a.R - 0.65, a.R + a.B + 0.05
    span = 2 * (a.te + 0.06) * ref
    SW, SH = int(round(span / texel / 4)) * 4, int(round((rho1 - rho0) / texel / 4)) * 4
    sx = lambda th: (th * ref + span / 2) / span * SW
    sy = lambda rho: (rho1 - rho) / (rho1 - rho0) * SH
    under = a.R + PROUD - PROUD * np.pi / 2           # where the underside's picture begins, unrolled
    slaid = []
    for ring in range(RINGS):
        r0, r1 = a.R + ring * RING, a.R + (ring + 1) * RING - JOINT
        mid = (r0 + r1) / 2
        n = int(round(2 * a.t0 * mid / COURSE)) | 1
        ths = np.linspace(-a.t0, a.t0, n + 1)
        for k in range(n):
            j = JOINT / 2 / mid
            th0, th1 = ths[k] + (j if k else 0), ths[k + 1] - (j if k < n - 1 else 0)
            if k == 0: th0 -= 0.05
            if k == n - 1: th1 += 0.05
            lo = r0 if ring else under - 0.24
            slaid.append(dict(rect=tuple(int(round(x)) for x in (sx(th0) + G, sy(r1) + G, sx(th1) - G, sy(lo) - G)), rgb=tones[rng.integers(len(tones))]))
            if ring == 0:
                # The underside's second brick, behind the first.
                slaid.append(dict(rect=tuple(int(round(x)) for x in (sx(th0) + G, sy(under - 0.26) + G, sx(th1) - G, sy(rho0 - 0.02) - G)),
                                  rgb=tones[rng.integers(len(tones))]))
    sblank = np.zeros((SH, SW, 3), np.float32)
    srgb, shgt, srough, socc = townnet.paint('arch', sblank, (span, rho1 - rho0), 1, seed + 1, slaid)
    # Bent onto the arch: each texel of the surround inside the rings takes the flat picture's texel at its angle
    # and distance from the arch's centre.
    yy, xx = np.mgrid[0:Hn, 0:PIC_W]
    t = (xx + 0.5) * texel - PIC_X
    v = PIC_Y - (yy + 0.5) * texel
    rho = np.hypot(t, v - a.c)
    th = np.arctan2(t, v - a.c)
    ring = (rho >= rho0) & (rho <= a.R + a.B + JOINT / 2) & (np.abs(th) <= a.t0 + JOINT / 2 / a.R)
    # Below the springing the jambs' own, round their rounded edges; the underside's bricks run on into the opening.
    ring &= ~((np.abs(t) > a.w - 0.03) & (v < a.Hs))
    cy, cx = sy(rho) - 0.5, sx(th) - 0.5
    take = lambda img: ndimage.map_coordinates(img, [cy[ring], cx[ring]], order=1, mode='nearest')
    for img, s in ((hgt, shgt), (rough, srough), (occ, socc)):
        img[ring] = take(s)
    for ch in range(3):
        rgb[..., ch][ring] = take(srgb[..., ch])
    # Where a jamb's brick runs into the arch it stops at a joint.
    seam = ring & ~ndimage.binary_erosion(ring, iterations=3)
    hgt[seam] = np.minimum(hgt[seam], townnet.MORTAR + 0.05)
    rgb[seam] = townnet.MORTAR_RGB
    metres = (2 * PIC_X, Hn * texel)
    return rgb, townnet.normal(hgt, metres), rough, occ

def write_pictures(src, pack):
    rgb, nrm, rough, occ = paint(src)
    out = os.path.join(pack, OUT)
    os.makedirs(out, exist_ok=True)
    townnet.write(f'{out}/arch_albedo.png', np.clip(rgb, 0, 1))
    townnet.write(f'{out}/arch_normal.png', nrm)
    townnet.write(f'{out}/arch_mr.png', np.dstack([np.zeros_like(rough), np.clip(rough, 0, 1), np.zeros_like(rough)]))
    townnet.write(f'{out}/arch_occlusion.png', occ)

MATERIAL = ('arch brick', ['arch_albedo.png', 'arch_normal.png', 'arch_mr.png', 'arch_occlusion.png'])
