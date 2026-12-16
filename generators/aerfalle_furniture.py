# Aerfalle Keep's stone furniture on retail's outlines, carved finer: the settee (setup 0x02000122), the plinth
# (0x02000275), the throne (0x02000187), the altar in plain stone (0x02000274) and painted (0x02000969), and the arch
# bracket (graphics object 0x01000DEC). Seats and backs are parted into cushions, panels and courses by chamfered
# grooves where the game's pictures frame them, arms roll into a scroll at the front, fluted fronts stand on a plinth
# course, every edge is chamfered and a few millimetres unevenly worn. Each within five times retail's triangles.
# Their pictures were generated with Gemini (aerfalle_furniture/<picture>.jpg: colour, height and normal side by side),
# one for each of the game's pictures and laid where retail lays it, the colours matched to the game's.
# Needs Python with numpy and scipy, ImageMagick (`magick`), and pyreal-art (ART, else on the PATH) with End of
# Retail's files (DAT).
# aerfalle_furniture.py <pack folder> [model...]
import json, os, re, subprocess, sys, tempfile
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F

TOOL = 'aerfalle_furniture.py'
OUT = 'aerfalle_furniture'
ART = os.environ.get('ART', 'pyreal-art')
DAT = os.environ.get('DAT', '')
FLUTED, PLAIN = 0x080001A2, 0x08000102
# The picture each of the game's surfaces draws, and the size its Gemini picture is made at.
PICTURE = {FLUTED: '0x05000E1F', PLAIN: '0x05000E21', 0x080000FF: '0x05001A3F', 0x08000100: '0x05001A3D',
           0x08000101: '0x05001A02'}
SIZE = {'0x05001A02': (1024, 512), '0x05001A3D': (1024, 1024)}

FLOOR = 0.0075
RECESS = 0.015       # a fluted panel set back above its plinth course
CH = 0.02            # chamfer on the carved blocks' edges
ROUND = 0.04         # the seats' chamfers, rounded by their normals
WEAR = 0.003         # how far each worn corner strays


def retail(rid, surfaces):
    out = subprocess.run([ART, 'mesh', rid] + (['--dat-dir', DAT] if DAT else []), capture_output=True, text=True, check=True)
    tris = []
    for s in json.loads(out.stdout):
        c = s['corners']
        for i in range(0, len(c), 3):
            P = np.array([k[0] for k in c[i:i + 3]]); U = np.array([k[2] for k in c[i:i + 3]])
            n = F.newell(P)
            tris.append((surfaces[s['surface']], P, U, n / np.linalg.norm(n)))
    return tris


def uv_map(tris, mat, P, ref=None):
    """Picture places for a new face: those of the retail face of its stone turned most its way (among equals the one
    whose plane lies nearest), carried on across its plane. A chamfer at a block's end takes those of `ref`, the face
    it turns from."""
    R = P if ref is None else ref
    n = F.newell(R); n /= np.linalg.norm(n)
    g = R.mean(0)
    cands = [t for t in tris if t[0] == mat]
    best = max(np.dot(t[3], n) for t in cands)
    near = lambda t: abs(np.dot(g - t[1][0], t[3])) + 0.1 * np.linalg.norm(t[1].mean(0) - g)
    _, Q, U, _ = min((t for t in cands if np.dot(t[3], n) > best - 0.05), key=near)
    E = np.stack([Q[1] - Q[0], Q[2] - Q[0]], 1)
    ab = np.linalg.lstsq(E, (P - Q[0]).T, rcond=None)[0].T
    return U[0] + ab[:, :1] * (U[1] - U[0]) + ab[:, 1:] * (U[2] - U[0])


UNWRAP = {}  # a part's own even picture places in place of retail's: fn(points, normal) -> places


def wrapped(profile, density):
    """Even picture places for a block along x with the 2D section `profile`: around the section on its sides, flat
    on its ends."""
    S = np.asarray(profile, float)
    seg = np.roll(S, -1, 0) - S
    L = np.linalg.norm(seg, axis=1)
    cum = np.r_[0, np.cumsum(L)[:-1]]

    def along(yz):
        t = np.clip(((yz - S) * seg).sum(1) / L ** 2, 0, 1)
        i = np.linalg.norm(S + t[:, None] * seg - yz, axis=1).argmin()
        return cum[i] + t[i] * L[i]

    def places(q, n):
        if abs(n[0]) > 0.7:
            return q[:, 1:] * density
        s = np.array([along(p[1:]) for p in q])
        if np.ptp(s) > L.sum() / 2:
            s[s < L.sum() / 2] += L.sum()
        return np.stack([q[:, 0], s], 1) * density
    return places


# --- Shapes --------------------------------------------------------------------------------------------------------
# A face is (material, points, a direction it faces out towards, corner normals or None, the face whose picture
# places it takes or None, and optionally the points its picture places are read at).

def ccw(poly):
    return (poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1]).sum() > 0


def offset(poly, d):
    """A 2D polygon with each edge moved d[i] inwards."""
    poly = np.asarray(poly, float)
    k = len(poly)
    inward = (lambda e: np.array([-e[1], e[0]])) if ccw(poly) else (lambda e: np.array([e[1], -e[0]]))
    lines = []
    for i in range(k):
        a, b = poly[i], poly[(i + 1) % k]
        e = (b - a) / np.linalg.norm(b - a)
        lines.append((a + inward(e) * d[i], e))
    out = []
    for i in range(k):
        (p0, e0), (p1, e1) = lines[i - 1], lines[i]
        if d[i - 1] and d[i]:
            # Both edges drawn in: the corner moves by both their offsets, so a short chamfer never folds over.
            out.append(poly[i] + inward(e0) * d[i - 1] + inward(e1) * d[i])
            continue
        t = np.linalg.solve(np.stack([e0, -e1], 1), p1 - p0)
        out.append(p0 + e0 * t[0])
    return np.array(out)


def earclip(poly):
    """Triangles (index triples) filling a simple 2D polygon."""
    poly = np.asarray(poly, float)
    idx = list(range(len(poly))) if ccw(poly) else list(range(len(poly)))[::-1]
    cross = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    tris = []
    while len(idx) > 3:
        for n in range(len(idx)):
            i, j, k = idx[n - 1], idx[n], idx[(n + 1) % len(idx)]
            a, b, c = poly[i], poly[j], poly[k]
            if cross(a, b, c) <= 1e-12:
                continue
            if any(cross(a, b, poly[m]) > 0 and cross(b, c, poly[m]) > 0 and cross(c, a, poly[m]) > 0
                   for m in idx if m not in (i, j, k)):
                continue
            tris.append((i, j, k)); idx.pop(n)
            break
        else:
            raise ValueError('earclip: no ear')
    return tris + [tuple(idx)]


AXES = {'x': np.eye(3), 'y': np.array([[0, 1, 0], [1, 0, 0], [0, 0, 1.0]])}


def slab(faces, mat, poly, x0, x1, cut, ends=None, shown=None, end_shown=None, caps=(False, False), smooth=(),
         axis='x'):
    """A block of stone along `axis` with the 2D section `poly` across it (y, z along x; x, z along y), its ends
    chamfered: each end's section drawn in by `cut[i]` on edge i (0 where it sits into another block). Edges in
    `shown` are drawn along the middle, those in `end_shown` also over the chamfers; `smooth` edges take a rounded
    normal along the middle."""
    M = AXES[axis]
    ends = (CH, CH) if ends is None else ends
    k = len(poly)
    shown = range(k) if shown is None else shown
    end_shown = shown if end_shown is None else end_shown
    full = np.asarray(poly, float)
    rings = []
    if ends[0]:
        rings.append((x0, offset(full, [c * ends[0] / CH for c in cut])))
    rings.append((x0 + ends[0], full))
    rings.append((x1 - ends[1], full))
    if ends[1]:
        rings.append((x1, offset(full, [c * ends[1] / CH for c in cut])))
    pt = lambda x, yz: M @ np.array([x, yz[0], yz[1]])
    sign = 1 if ccw(full) else -1
    en = []
    for i in range(k):
        e = full[(i + 1) % k] - full[i]
        en.append(sign * np.array([e[1], -e[0]]) / np.linalg.norm(e))
    xm0, xm1 = x0 + ends[0], x1 - ends[1]
    main = [np.array([pt(xm0, full[i]), pt(xm0, full[(i + 1) % k]), pt(xm1, full[(i + 1) % k]), pt(xm1, full[i])])
            for i in range(k)]
    for r in range(len(rings) - 1):
        (xa, A), (xb, B) = rings[r], rings[r + 1]
        middle = xa == xm0 and xb == xm1
        for i in (shown if middle else end_shown):
            j = (i + 1) % k
            q = np.array([pt(xa, A[i]), pt(xa, A[j]), pt(xb, B[j]), pt(xb, B[i])])
            N = None
            if middle and i in smooth:
                ni = en[i] + (en[i - 1] if (i - 1) % k in smooth else en[i])
                nj = en[i] + (en[j] if j in smooth else en[i])
                ni, nj = ni / np.linalg.norm(ni), nj / np.linalg.norm(nj)
                N = [M @ np.r_[0, ni], M @ np.r_[0, nj], M @ np.r_[0, nj], M @ np.r_[0, ni]]
            faces.append((mat, q, M @ np.r_[0, en[i]], N, None if middle else main[i]))
    for (x, R), on, s in ((rings[0], caps[0], -1), (rings[-1], caps[1], 1)):
        if on:
            for t in earclip(R):
                faces.append((mat, np.array([pt(x, R[m]) for m in t]), M @ np.array([s, 0, 0.0]), None, None))


def rect(x0, x1, y0, y1, z, c=None):
    """A level ring round x0..x1, y0..y1 at height z, its corners cut by c."""
    c = CH if c is None else c
    return np.array([(x0, y0 + c, z), (x0 + c, y0, z), (x1 - c, y0, z), (x1, y0 + c, z),
                     (x1, y1 - c, z), (x1 - c, y1, z), (x0 + c, y1, z), (x0, y1 - c, z)])


def loft(faces, mat, rings, top=False, bottom=False, sides=None, edges=()):
    """Bands of quads between level rings of equal count (rect's rings), and flat caps on the ends named. A cut
    corner carries on the picture of the face before it, and a band in `edges` (a chamfer along a top or bottom edge,
    by its index) that of the band beside it (towards the middle ring)."""
    n = len(rings[0])
    for b, (A, B) in enumerate(zip(rings, rings[1:])):
        mid = (A.mean(0) + B.mean(0)) / 2
        C, D = (rings[b - 1], rings[b]) if b in edges and b > 0 else (rings[b + 1], rings[b + 2]) if b in edges else (A, B)
        for i in range(n) if sides is None else sides:
            j = (i + 1) % n
            q = np.array([A[i], A[j], B[j], B[i]])
            out = (q.mean(0) - mid) * [1, 1, 0]
            h = i - 1 if i % 2 == 0 else i
            if b in edges or i % 2 == 0:
                g = (h + 1) % n
                faces.append((mat, q, out, None, np.array([C[h], C[g], D[g], D[h]])))
            else:
                faces.append((mat, q, out, None, None))
    for R, on, s in ((rings[0], bottom, -1), (rings[-1], top, 1)):
        if on:
            for t in earclip(R[:, :2]):
                faces.append((mat, R[list(t)], np.array([0, 0, s]), None, None))


def block(faces, mat, lo, hi, z0, z1, top=None, bottom=0, caps=(False, True)):
    """A block from the box lo = (x0, x1, y0, y1) at z0 to hi at z1, its upright corners cut, its top edge (and its
    bottom edge, when it overhangs) chamfered by `top` and `bottom`."""
    top = CH if top is None else top
    at = lambda z: np.array(lo) + (np.array(hi) - lo) * (z - z0) / (z1 - z0)
    inset = lambda b, c: b + np.array([c, -c, c, -c])
    rings = []
    if bottom:
        rings.append(rect(*inset(at(z0), bottom), z0))
    rings.append(rect(*at(z0 + bottom), z0 + bottom))
    rings.append(rect(*at(z1 - top), z1 - top))
    if top:
        rings.append(rect(*inset(at(z1), top), z1))
    edges = ([0] if bottom else []) + ([len(rings) - 2] if top else [])
    loft(faces, mat, rings, top=caps[1], bottom=caps[0], edges=edges)


def mirrored(faces, fn):
    """fn's faces for the right side, and the same mirrored across x for the left."""
    right = []
    fn(right)
    flip = np.array([-1, 1, 1.0])
    left = [(m, q * flip, o * flip, None if N is None else [n * flip for n in N], None if r is None else r * flip,
             *[a * flip for a in at]) for m, q, o, N, r, *at in right]
    faces += right + left


# --- Seats ---------------------------------------------------------------------------------------------------------

def seat_front(faces, x0, x1, front, lip, back_y):
    """A fluted front: its plinth course in retail's face, the panel above it set back, closed on top under the
    cushions."""
    top = lip + 0.01
    zs = [FLOOR, 0.14, 0.16, top]
    ys = [front(FLOOR), front(0.14), front(0.16) + RECESS, front(top) + RECESS]
    for (ya, za), (yb, zb) in zip(zip(ys, zs), zip(ys[1:], zs[1:])):
        faces.append(('fluted', np.array([[x0, ya, za], [x1, ya, za], [x1, yb, zb], [x0, yb, zb]]), np.array([0, -1, 0.0]), None, None))
    faces.append(('fluted', np.array([[x0, ys[-1], top], [x1, ys[-1], top], [x1, back_y, top], [x0, back_y, top]]), np.array([0, 0, 1.0]), None, None))


def cushion(faces, splits, front, lip, seat, back_y):
    """Seat cushions between the x splits: their front edge worn into a broader chamfer, their underside a lip over
    the panel."""
    c = 1.5 * CH
    poly = [(front(lip), lip), (front(seat - c), seat - c), (front(seat) + c, seat), (back_y, seat), (back_y, lip)]
    cut = [CH, CH, CH, 0, 0]
    for x0, x1 in zip(splits, splits[1:]):
        slab(faces, 'plain', poly, x0, x1, cut, shown=[0, 1, 2, 4], end_shown=[0, 1, 2])


def pedestal(faces, lo, hi, z1):
    """An arm's fluted block, leaning in from its foot as retail's does, its upright edges chamfered."""
    loft(faces, 'fluted', [rect(*lo, FLOOR), rect(*hi, z1)])


def arm(faces, x0, x1, y_front, y_back, y_back_foot, z0, z1, segments=5, wrap=None):
    """An arm's plain top, its front rolled into a scroll and its back edge chamfered; with `wrap`, its picture laid
    evenly at that many repeats a metre rather than on retail's stretched places."""
    cy, ry = y_front + 0.105, 0.105
    cz, rz = (z0 + z1) / 2, (z1 - z0) / 2
    roll = [(cy - ry * np.sin(t), cz - rz * np.cos(t)) for t in np.linspace(0, np.pi, segments + 1)]
    c = 1.5 * CH
    poly = roll + [(y_back - c, z1), (y_back, z1 - c), (y_back_foot, z0)]
    k = len(poly)
    if wrap:
        UNWRAP['arm'] = wrapped(poly, wrap)
    slab(faces, 'arm' if wrap else 'plain', poly, x0, x1, [CH] * (k - 1) + [0], shown=range(k), end_shown=range(k - 1), caps=(True, True),
         smooth=range(segments))


def settee():
    seat, lip = 0.5075, 0.42
    front = lambda z: -0.47 - 0.12 * (z - FLOOR)
    faces = []
    seat_front(faces, -1.255, 1.255, front, lip, 0.1)
    # Two cushions, parted where the game's picture frames them (2.5 cm right of the middle).
    cushion(faces, (-1.25, 0.025, 1.25), front, lip, seat, 0.07)
    # Three back panels, parted where the picture frames them; the ridge chamfered, the outer ends closed.
    ridge, crease, rear = np.array([0.57, 1.4575]), np.array([0.15, 1.2075]), np.array([0.37, FLOOR])
    c = 1.5 * CH
    a = ridge + (crease - ridge) / np.linalg.norm(crease - ridge) * c
    b = ridge + (rear - ridge) / np.linalg.norm(rear - ridge) * c
    lean = (crease[0] - 0.05) / (crease[1] - seat)
    foot = 0.05 - lean * (seat - lip)
    poly = [(foot, lip), tuple(crease), tuple(a), tuple(b), tuple(rear), (foot, FLOOR)]
    for x0, x1, caps in ((-1.24, -0.625, (True, False)), (-0.625, 0.625, (False, False)), (0.625, 1.24, (False, True))):
        slab(faces, 'plain', poly, x0, x1, [CH, CH, CH, CH, 0, 0], shown=[0, 1, 2, 3], caps=caps)
    mirrored(faces, lambda f: pedestal(f, (1.25, 1.51, -0.81, 0.50), (1.25, 1.41, -0.69, 0.3256), 0.6275))
    mirrored(faces, lambda f: arm(f, 1.25, 1.49, -0.81, 0.3524, 0.3256, 0.6275, 0.8475, wrap=1.2))
    return faces


def throne():
    seat, lip = 0.502, 0.42
    front = lambda z: -0.12 - 0.12 * (z - FLOOR)
    faces = []
    seat_front(faces, -0.398, 0.398, front, lip, 0.24)
    cushion(faces, (-0.395, 0.395), front, lip, seat, 0.22)
    # The back in three courses, parted where the game's picture frames them, the top one's slope kept.
    crease, ridge = 1.803, 2.053
    face = lambda z: 0.2 + (z - 0.503) * 0.1 / 1.3 if z <= crease else 0.3 + (z - crease) * 0.42 / 0.25
    rear = lambda z: 0.52 + (z - 0.003) * 0.2 / 2.05
    ring = lambda z, c=0, k=None: rect(-0.395 + c, 0.395 - c, face(z) + c, rear(z) - c, z, k)
    s1, s2, top = 1.019, 1.535, ridge - 0.03
    loft(faces, 'plain', [ring(FLOOR), ring(s1 - CH), ring(s1, CH)], edges=[1])
    loft(faces, 'plain', [ring(s1, CH), ring(s1 + CH), ring(s2 - CH), ring(s2, CH)], edges=[0, 2])
    loft(faces, 'plain', [ring(s2, CH), ring(s2 + CH), ring(crease), ring(top, k=0.02)], top=True, edges=[0])
    mirrored(faces, lambda f: pedestal(f, (0.40, 0.66, -0.46, 0.65), (0.40, 0.56, -0.34, 0.476), 0.623))
    mirrored(faces, lambda f: arm(f, 0.40, 0.64, -0.46, 0.502, 0.476, 0.623, 0.843, segments=4))
    return faces


def plinth():
    faces = []
    # The stepped foot, its top edge chamfered; the fluted shaft, its corners cut; the capital's overhang chamfered
    # above and below.
    block(faces, 'plain', (-0.6, 0.6, -0.6, 0.6), (-0.5, 0.5, -0.5, 0.5), -0.0025, 0.1975)
    loft(faces, 'fluted', [rect(-0.4, 0.4, -0.4, 0.4, 0.1975), rect(-0.4, 0.4, -0.4, 0.4, 0.8975)])
    block(faces, 'plain', (-0.495, 0.495, -0.495, 0.495), (-0.44, 0.44, -0.44, 0.44), 0.8975, 0.9975, bottom=CH,
          caps=(True, True))
    return faces


def altar():
    faces = []
    block(faces, 'base', (-0.77, 0.77, -0.53, 0.53), (-0.747, 0.747, -0.514, 0.514), -0.002, 0.312)
    # The stem's ends and sides are each one face, as the painted altar's pictures want; each cut corner goes with
    # the face before it.
    lo, hi = rect(-0.614, 0.614, -0.35, 0.35, 0.312), rect(-0.614, 0.614, -0.266, 0.266, 0.841)
    for i, mat in enumerate(['end', 'side', 'side', 'end', 'end', 'side', 'side', 'end']):
        loft(faces, mat, [lo, hi], sides=[i])
    block(faces, 'top', (-0.87, 0.87, -0.5, 0.5), (-0.983, 0.983, -0.565, 0.565), 0.841, 1.015, bottom=CH,
          caps=(True, True))
    return faces


def bracket():
    # The bracket's underside smoothed through retail's points, its two faces' edges chamfered; it sits on the wall
    # behind and the ceiling above.
    keys = np.array([(-1.75, -2.0), (-0.95, 0.0), (0.0, 1.0), (2.25, 1.98)])
    curve = [keys[0]]
    for i in range(3):
        p0, p1, p2, p3 = keys[max(i - 1, 0)], keys[i], keys[i + 1], keys[min(i + 2, 3)]
        for f in np.linspace(0, 1, 4)[1:]:
            curve.append(0.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3))
    poly = [(-2.245, -2.0)] + [tuple(p) for p in curve] + [(-2.245, 1.98)]
    k = len(poly)
    faces = []
    slab(faces, 'fluted', poly, -0.625, 0.625, [CH] * (k - 2) + [0, 0], shown=range(k - 2), caps=(True, True),
         smooth=range(1, k - 2), axis='y')
    return faces


def rounded(fn):
    """fn's faces with ROUND's chamfers, their normals rounded in build."""
    def make():
        global CH
        keep, CH = CH, ROUND
        try:
            return fn()
        finally:
            CH = keep
    make.rounded = True
    return make


MODELS = [
    # name, retail mesh, keys, triangle limit, builder, its parts' surfaces
    ('settee', '0x02000122', ['0x02000122', '0x010006C5'], 310, rounded(settee), {'fluted': FLUTED, 'plain': PLAIN, 'arm': PLAIN}),
    ('plinth', '0x02000275', ['0x02000275'], 220, plinth, {'fluted': FLUTED, 'plain': PLAIN}),
    ('throne', '0x02000187', ['0x02000187', '0x010007B4'], 310, rounded(throne), {'fluted': FLUTED, 'plain': PLAIN}),
    ('altar', '0x02000274', ['0x02000274'], 150, altar, {'base': PLAIN, 'end': PLAIN, 'side': PLAIN, 'top': PLAIN}),
    ('altar_painted', '0x02000969', ['0x02000969'], 150, altar,
     {'base': 0x080000FF, 'end': 0x08000100, 'side': 0x08000101, 'top': 0x080000FF}),
    ('bracket', '0x01000DEC', ['0x01000DEC', '0x020006F6'], 80, bracket, {'fluted': FLUTED}),
]


# --- The pictures --------------------------------------------------------------------------------------------------

def panels(pic, w, h):
    """Gemini's colour, height and normal panels for a picture, each made w by h."""
    sheet = os.path.join(HERE, 'aerfalle_furniture', f'{pic}.jpg')
    W, H = map(int, subprocess.run(['magick', 'identify', '-format', '%w %h', sheet], capture_output=True, text=True, check=True).stdout.split())
    out = []
    for k in range(3):
        raw = subprocess.run(['magick', sheet, '-crop', f'{W // 3}x{H}+{k * W // 3}+0', '+repage', '-resize', f'{w}x{h}!',
                              '-depth', '8', 'rgb:-'], capture_output=True, check=True).stdout
        out.append(np.frombuffer(raw, np.uint8).reshape(h, w, 3).astype(np.float32) / 255)
    return out


def pictures(pack, pics):
    """Each picture's colour (matched channel by channel to the game's picture at its 2, 10, 50, 90 and 98 percent
    points), Gemini's normal, its roughness and its occlusion (the hollows of its height) in the pack."""
    with tempfile.TemporaryDirectory() as tmp:
        open(f'{tmp}/ids.txt', 'w').write('\n'.join(pics) + '\n')
        subprocess.run([ART, 'pictures', f'{tmp}/ids.txt', '--out', tmp] + (['--dat-dir', DAT] if DAT else []),
                       capture_output=True, check=True)
        game = {}
        for pic in pics:
            w, h = map(int, subprocess.run(['magick', 'identify', '-format', '%w %h', f'{tmp}/{pic}.png'], capture_output=True, text=True, check=True).stdout.split())
            raw = subprocess.run(['magick', f'{tmp}/{pic}.png', '-depth', '8', 'rgb:-'], capture_output=True, check=True).stdout
            game[pic] = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.float32) / 255
    out = os.path.join(pack, OUT)
    q = [2, 10, 50, 90, 98]
    for pic in pics:
        w, h = SIZE.get(pic, (512, 512))
        col, hgt, nor = panels(pic, w, h)
        for c in range(3):
            col[..., c] = np.interp(col[..., c], np.percentile(col[..., c], q), np.percentile(game[pic][:, c], q))
        hg = hgt.mean(-1)
        hollow = np.maximum(ndimage.gaussian_filter(hg, w / 48) - hg, 0)
        ao = np.clip(1 - 2.5 * hollow, 0.5, 1)
        one = np.ones((h, w), np.float32)
        F.write(f'{out}/{pic}_albedo.png', np.dstack([np.clip(col, 0, 1), one]))
        F.write(f'{out}/{pic}_normal.png', np.dstack([nor, one]))
        F.write(f'{out}/{pic}_mr.png', np.dstack([one, one * 0.88, one * 0, one]))
        F.write(f'{out}/{pic}_ao.png', np.dstack([ao, ao, ao, one]))


# --- The models ----------------------------------------------------------------------------------------------------

def wear(p):
    """A corner strayed a few millimetres, the same wherever blocks share it; the floor kept."""
    k = np.round(p, 4)
    rng = np.random.default_rng(abs(hash(tuple((k * 1e4).astype(int).tolist()))) % (2 ** 32))
    d = rng.uniform(-WEAR, WEAR, 3)
    if p[2] < FLOOR + 1e-3:
        d[2] = 0
    return p + d


def chamfer(q, ref):
    """A chamfer or cut corner: a quad taking another face's picture, or a strip at most 6 cm across."""
    if len(q) != 4:
        return False
    a = np.linalg.norm(F.newell(q)) / 2
    return ref is not None or a / max(np.linalg.norm(q - np.roll(q, 1, 0), axis=1)) < 0.06


def rounding(faces):
    """Corner normals that round each chamfer off: at each of its corners the normal of the faces beside it there
    (those within 65 degrees of it), so it shades as a fillet between them."""
    key = lambda p: tuple(np.round(p, 4))
    flat, beside = [], {}
    for mat, q, out, N, ref, *at in faces:
        n = F.newell(q); n = n / np.linalg.norm(n) * np.sign(np.dot(n, out) or 1)
        flat.append(n)
        if N is None and not chamfer(q, ref):
            for p in q:
                beside.setdefault(key(p), []).append(n)
    out = []
    for (mat, q, o, N, ref, *at), n in zip(faces, flat):
        if N is None and chamfer(q, ref):
            N = []
            for p in q:
                near = [m for m in beside.get(key(p), []) if np.dot(m, n) > np.cos(np.radians(65))]
                s = np.sum(near, 0) if near else n
                N.append(s / np.linalg.norm(s))
        out.append((mat, q, o, N, ref, *at))
    return out


def build(faces, tris, parts, rounded=False):
    mesh = F.Mesh()
    if rounded:
        faces = rounding(faces)
    for mat, q, out, N, ref, *at in faces:
        at = at[0] if at else q
        if np.dot(F.newell(q), out) < 0:
            q, at = q[::-1], at[::-1]
            N = None if N is None else N[::-1]
        if ref is not None and np.dot(F.newell(ref), out) < 0:
            ref = ref[::-1]
        if mat in UNWRAP:
            n = F.newell(at)
            U = UNWRAP[mat](at, n / np.linalg.norm(n))
        else:
            U = uv_map(tris, f'0x{parts[mat]:08X}', at, ref)
        P = np.array([wear(p) for p in q])
        idx = [0, 1, 2] if len(P) == 3 else [x for i in range(1, len(P) - 1) for x in (0, i, i + 1)]
        if N is None:
            nn = F.newell(P); nn /= np.linalg.norm(nn)
            Nv = np.repeat(nn[None], len(idx), 0)
        else:
            Nv = np.array(N)[idx]
        mesh.add(PICTURE[parts[mat]], P[idx], Nv, U[idx])
    return mesh


def manifest(pack, models):
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    add = ''
    for name, ids in models:
        for i in ids:
            m = re.search(r'\[\[model\]\]\nid = "' + i + r'"\n(fingerprint = "[^"]*"\n)?', t)
            fp = m.group(1) if m and m.group(1) else ''
            t = re.sub(r'\[\[model\]\]\nid = "' + i + r'"\n.*?\n(?=\[\[(?!model\.lod))', '', t, flags=re.S)
            add += f'''[[model]]
id = "{i}"
{fp}draws_on = "any"
author = "Generated with Gemini; modelled by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

[[model.lod]]
file = "{OUT}/{name}.gltf"

'''
    at_ = t.find('\n[[variant')
    open(path, 'w').write(t[:at_ + 1] + add + t[at_ + 1:])


if __name__ == '__main__':
    pack = sys.argv[1]
    only = sys.argv[2:]
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    F.TOOL, F.OUT = TOOL, OUT
    models = [m for m in MODELS if not only or m[0] in only]
    pictures(pack, sorted({PICTURE[v] for m in models for v in m[5].values()}))
    F.MATERIALS = {p: dict(picture=p, repeat=None) for p in PICTURE.values()}
    done = []
    for name, rid, ids, limit, fn, parts in models:
        tris = retail(rid, {v: f'0x{v:08X}' for v in set(parts.values())})
        path = os.path.join(pack, OUT, f'{name}.gltf')
        count = F.write_gltf(path, build(fn(), tris, parts, getattr(fn, 'rounded', False)), weld=True)
        if count > limit:
            sys.exit(f'{name}: {count} triangles, over {limit}')
        print(name, count, 'triangles', f'(at most {limit})')
        done.append((name, ids))
    manifest(pack, done)
