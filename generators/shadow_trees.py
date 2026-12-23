#!/usr/bin/env python3
# Bakes a light solid shape for the sun's shadows alone for each tall tree whose leaves are cut-out cards: the
# trunk as a few tapered sides, and the crown as clumps fitted to the finest level's leaves where their pictures
# are solid, each shrunk so the crown lets as much sun through as the finest level and the gaps between clumps
# (the god rays) stay. It goes in as a `[[model.lod]]` with `shadows_only = true` just before the model's last
# level, `<finest file>_shadow.gltf`, with no picture and no distance. Models that share a finest level share it.
# Run after slim_trees.py and twins.py; a second run gives the same bytes. Needs Python and ImageMagick (`magick`).
# shadow_trees.py <pack folder> [--report <folder>] [<id>...]   the ids default to every tree that qualifies;
# --report writes each tree's shadow beside the finest level's from three sun heights, and the numbers.
import array, json, math, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quantise  # noqa: E402
import variants  # noqa: E402
from slim_trees import pieces, read  # noqa: E402

TOOL = 'shadow_trees.py'
# The most triangles a shape takes, trunk included, and a clump's: an eight-sided double pyramid round its
# three axes (8) or a six-sided one (12).
BUDGET = 220
CLUMP = 8
# Trees lower than this, metres, or whose last level has fewer triangles, gain nothing from a shape.
LEAST_HEIGHT = 4.0
LEAST_LAST = 300
# The least share of the finest level's triangles that are cut-out cards.
LEAST_CUT = 0.25
# The wood the trunk is found in.
WOOD = ('bark', 'trunk', 'wood', 'stem')
# The suns the crown is fitted under: (height above the land, bearing), degrees.
SUNS = [(20, a) for a in (0, 90, 180, 270)] + [(45, a) for a in (45, 135, 225, 315)] + [(90, 0)]
# The shadow's cells across the tree's height when fitting and when reporting.
CELLS_FIT, CELLS_REPORT = 96, 192
# Clumps are fitted to the leaves gathered in boxes this share of the tree's height.
VOXEL = 1 / 40
ALPHA_SIZE = 512


def alpha_of(path):
    raw = subprocess.run(['magick', path, '-alpha', 'extract', '-resize', f'{ALPHA_SIZE}x{ALPHA_SIZE}!',
                          '-depth', '8', 'gray:-'], check=True, capture_output=True).stdout
    assert len(raw) == ALPHA_SIZE * ALPHA_SIZE, path
    return raw


def sample(p, step, alpha=None, cutoff=0.5):
    """Points about `step` apart on `p`'s triangles where its picture is solid, as a flat xyz array, and
    the area each stands for."""
    pos, uv, idx = p['position'], p['uv'], p['index']
    out, area = array.array('d'), array.array('d')
    lim = cutoff * 255
    S = ALPHA_SIZE
    for i in range(0, len(idx), 3):
        a, b, c = pos[idx[i]], pos[idx[i + 1]], pos[idx[i + 2]]
        e1 = [b[k] - a[k] for k in range(3)]
        e2 = [c[k] - a[k] for k in range(3)]
        cx = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]
        A = 0.5 * math.sqrt(cx[0] ** 2 + cx[1] ** 2 + cx[2] ** 2)
        if A <= 0:
            continue
        m = max(1, math.ceil(math.sqrt(2 * A) / step))
        w = A / (m * m)
        ta, tb, tc = uv[idx[i]], uv[idx[i + 1]], uv[idx[i + 2]]
        f1 = (tb[0] - ta[0], tb[1] - ta[1])
        f2 = (tc[0] - ta[0], tc[1] - ta[1])
        for ii in range(m):
            for jj in range(m - ii):
                for s, t in (((ii + 1 / 3) / m, (jj + 1 / 3) / m),) + ((((ii + 2 / 3) / m, (jj + 2 / 3) / m),)
                                                                      if ii + jj < m - 1 else ()):
                    if alpha is not None:
                        u = (ta[0] + f1[0] * s + f2[0] * t) % 1.0
                        v = (ta[1] + f1[1] * s + f2[1] * t) % 1.0
                        if alpha[min(S - 1, int(v * S)) * S + min(S - 1, int(u * S))] < lim:
                            continue
                    out.extend((a[0] + e1[0] * s + e2[0] * t, a[1] + e1[1] * s + e2[1] * t,
                                a[2] + e1[2] * s + e2[2] * t))
                    area.append(w)
    return out, area


def eigen(c):
    """The eigenvalues and eigenvectors (columns) of the symmetric 3x3 `c`, by plane rotations."""
    a = [row[:] for row in c]
    v = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
    for _ in range(50):
        p, q = max(((0, 1), (0, 2), (1, 2)), key=lambda pq: abs(a[pq[0]][pq[1]]))
        if abs(a[p][q]) < 1e-12:
            break
        th = 0.5 * math.atan2(2 * a[p][q], a[q][q] - a[p][p])
        cs, sn = math.cos(th), math.sin(th)
        for k in range(3):
            akp, akq = a[k][p], a[k][q]
            a[k][p], a[k][q] = cs * akp - sn * akq, sn * akp + cs * akq
        for k in range(3):
            apk, aqk = a[p][k], a[q][k]
            a[p][k], a[q][k] = cs * apk - sn * aqk, sn * apk + cs * aqk
        for k in range(3):
            vkp, vkq = v[k][p], v[k][q]
            v[k][p], v[k][q] = cs * vkp - sn * vkq, sn * vkp + cs * vkq
    return [a[i][i] for i in range(3)], [[v[k][i] for k in range(3)] for i in range(3)]


def kmeans(vox, k):
    """`vox` ((x, y, z), weight) gathered into at most `k` groups, each a list of indices."""
    pts = [p for p, _ in vox]
    ws = [w for _, w in vox]
    d2 = lambda a, b: (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2
    centres = [pts[max(range(len(pts)), key=lambda i: ws[i])]]
    near = [d2(p, centres[0]) for p in pts]
    while len(centres) < min(k, len(pts)):
        i = max(range(len(pts)), key=lambda i: ws[i] * near[i])
        if near[i] == 0:
            break
        centres.append(pts[i])
        near = [min(n, d2(p, pts[i])) for n, p in zip(near, pts)]
    owner = None
    for _ in range(30):
        new = [min(range(len(centres)), key=lambda c: d2(p, centres[c])) for p in pts]
        if new == owner:
            break
        owner = new
        sums = [[0.0, 0.0, 0.0, 0.0] for _ in centres]
        for p, w, o in zip(pts, ws, owner):
            s = sums[o]
            s[0] += p[0] * w
            s[1] += p[1] * w
            s[2] += p[2] * w
            s[3] += w
        centres = [(s[0] / s[3], s[1] / s[3], s[2] / s[3]) if s[3] else c for s, c in zip(sums, centres)]
    groups = [[] for _ in centres]
    for i, o in enumerate(owner):
        groups[o].append(i)
    return [g for g in groups if g]


def clumps(vox, k, size):
    """Each group's middle, axes and half-widths, and its share of sun stopped when solid."""
    out = []
    for g in kmeans(vox, k):
        W = sum(vox[i][1] for i in g)
        c = [sum(vox[i][0][a] * vox[i][1] for i in g) / W for a in range(3)]
        cov = [[sum(vox[i][1] * (vox[i][0][a] - c[a]) * (vox[i][0][b] - c[b]) for i in g) / W
                + (size * size / 12 if a == b else 0) for b in range(3)] for a in range(3)]
        vals, vecs = eigen(cov)
        order = sorted(range(3), key=lambda i: -vals[i])
        radii = [max(size / 2, math.sqrt(5 * max(vals[i], 0))) for i in order]
        axes = [vecs[i] for i in order]
        # The mean shadow of the ellipsoid, and of the leaves in it: its sun stopped when solid.
        pp = 1.6075
        r0, r1, r2 = radii
        shadow = math.pi * (((r0 * r1) ** pp + (r0 * r2) ** pp + (r1 * r2) ** pp) / 3) ** (1 / pp)
        stopped = 1 - math.exp(-W / shadow)
        out.append((c, axes, radii, math.sqrt(stopped)))
    return out


def clump_mesh(c, axes, radii, scale, lo, hi):
    """A double pyramid round `c` (see CLUMP), its tips along the thinnest axis, kept inside lo..hi."""
    e0, e1, e2 = axes
    r0, r1, r2 = (r * scale for r in radii)
    if CLUMP == 8:
        pts = [[c[k] + sg * e[k] * r for k in range(3)] for e, r in ((e0, r0), (e1, r1), (e2, r2)) for sg in (1, -1)]
        pts = [[min(hi[k], max(lo[k], p[k])) for k in range(3)] for p in pts]
        return pts, outward(pts, [(a, b, 4) for a, b in ((0, 2), (2, 1), (1, 3), (3, 0))]
                                + [(b, a, 5) for a, b in ((0, 2), (2, 1), (1, 3), (3, 0))])
    pts = [[c[k] + e2[k] * r2 for k in range(3)], [c[k] - e2[k] * r2 for k in range(3)]]
    for j in range(6):
        a = math.pi * j / 3
        pts.append([c[k] + e0[k] * r0 * math.cos(a) + e1[k] * r1 * math.sin(a) for k in range(3)])
    pts = [[min(hi[k], max(lo[k], p[k])) for k in range(3)] for p in pts]
    tris = []
    for j in range(6):
        a, b = 2 + j, 2 + (j + 1) % 6
        tris += [(0, a, b), (1, b, a)]
    return pts, outward(pts, tris)


def trunk_mesh(points, top, sides, rings):
    """The trunk's tapered sides from its foot up to `top`, and a lid."""
    y0 = min(p[1] for p in points)
    y1 = max(y0 + 0.1, min(top, max(p[1] for p in points)))
    band = (y1 - y0) / (rings - 1) / 2
    ring_at = []
    for r in range(rings):
        y = y0 + (y1 - y0) * r / (rings - 1)
        near = [p for p in points if abs(p[1] - y) <= band] or sorted(points, key=lambda p: abs(p[1] - y))[:8]
        cx = sum(p[0] for p in near) / len(near)
        cz = sum(p[2] for p in near) / len(near)
        rad = sum(math.hypot(p[0] - cx, p[2] - cz) for p in near) / len(near)
        ring_at.append((cx, y, cz, max(rad, 0.02)))
    pts, tris = [], []
    for cx, y, cz, rad in ring_at:
        for j in range(sides):
            a = 2 * math.pi * j / sides
            pts.append([cx + rad * math.cos(a), y, cz + rad * math.sin(a)])
    for r in range(rings - 1):
        for j in range(sides):
            a, b = r * sides + j, r * sides + (j + 1) % sides
            tris += [(a, b + sides, b), (a, a + sides, b + sides)]
    last = (rings - 1) * sides
    tris += [(last, last + j + 1, last + j) for j in range(1, sides - 1)]
    tris += [(0, j, j + 1) for j in range(1, sides - 1)]
    return pts, outward(pts, tris), [(cx, y, cz) for cx, y, cz, _ in ring_at]


def volume(pts, tris):
    """A closed piece's signed volume, above zero when its faces turn outward (counter-clockwise seen from outside)."""
    c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
    v = 0.0
    for t in tris:
        a, b, d = ([pts[i][k] - c[k] for k in range(3)] for i in t)
        v += a[0] * (b[1] * d[2] - b[2] * d[1]) + a[1] * (b[2] * d[0] - b[0] * d[2]) + a[2] * (b[0] * d[1] - b[1] * d[0])
    return v / 6


def facing(pts, t, middle):
    """How far the face `t` turns away from `middle`: above zero when it faces out."""
    a, b, c = (pts[i] for i in t)
    e1 = [b[k] - a[k] for k in range(3)]
    e2 = [c[k] - a[k] for k in range(3)]
    n = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]
    return sum(n[k] * ((a[k] + b[k] + c[k]) / 3 - middle[k]) for k in range(3))


def axis_at(axis, y):
    """The point at height `y` on the line through `axis`'s points, or `axis` itself for a single middle."""
    if len(axis) == 1 or y <= axis[0][1]:
        return axis[0]
    for a, b in zip(axis, axis[1:]):
        if y <= b[1]:
            f = (y - a[1]) / (b[1] - a[1])
            return [a[k] + (b[k] - a[k]) * f for k in range(3)]
    return axis[-1]


def outward(pts, tris):
    """`tris` turned to face out of the closed piece they make."""
    return tris if volume(pts, tris) > 0 else [(a, c, b) for a, b, c in tris]


def basis(elev, bearing):
    e, b = math.radians(elev), math.radians(bearing)
    L = (math.cos(e) * math.sin(b), math.sin(e), math.cos(e) * math.cos(b))
    if elev >= 89.9:
        return (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)
    u = (L[2], 0.0, -L[0])
    n = math.hypot(u[0], u[2])
    u = (u[0] / n, 0.0, u[2] / n)
    w = (L[1] * u[2] - L[2] * u[1], L[2] * u[0] - L[0] * u[2], L[0] * u[1] - L[1] * u[0])
    return u, w


class Grid:
    """The shadow under one sun: cells across the plane facing it, round the tree's box."""

    def __init__(self, sun, lo, hi, cells):
        self.u, self.w = basis(*sun)
        corners = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        us = [self.dot(self.u, c) for c in corners]
        ws = [self.dot(self.w, c) for c in corners]
        self.cell = (hi[1] - lo[1]) / cells
        self.u0, self.w0 = min(us) - self.cell, min(ws) - self.cell
        self.nu = int((max(us) - self.u0) / self.cell) + 2
        self.nw = int((max(ws) - self.w0) / self.cell) + 2

    @staticmethod
    def dot(a, b):
        return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

    def points(self, xyz):
        m = bytearray(self.nu * self.nw)
        u, w, c = self.u, self.w, self.cell
        for i in range(0, len(xyz), 3):
            x, y, z = xyz[i], xyz[i + 1], xyz[i + 2]
            pu = int((x * u[0] + y * u[1] + z * u[2] - self.u0) / c)
            pw = int((x * w[0] + y * w[1] + z * w[2] - self.w0) / c)
            m[pw * self.nu + pu] = 1
        return m

    def triangles(self, pts, tris, m=None):
        m = m if m is not None else bytearray(self.nu * self.nw)
        c = self.cell
        q = [((self.dot(self.u, p) - self.u0) / c, (self.dot(self.w, p) - self.w0) / c) for p in pts]
        for t in tris:
            (ax, ay), (bx, by), (cx, cy) = q[t[0]], q[t[1]], q[t[2]]
            d = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
            if abs(d) < 1e-12:
                continue
            for py in range(max(0, int(min(ay, by, cy))), min(self.nw, int(max(ay, by, cy)) + 1)):
                y = py + 0.5
                for px in range(max(0, int(min(ax, bx, cx))), min(self.nu, int(max(ax, bx, cx)) + 1)):
                    x = px + 0.5
                    w0 = ((bx - ax) * (y - ay) - (by - ay) * (x - ax)) / d
                    w1 = ((cx - bx) * (y - by) - (cy - by) * (x - bx)) / d
                    w2 = ((ax - cx) * (y - cy) - (ay - cy) * (x - cx)) / d
                    if w0 >= 0 and w1 >= 0 and w2 >= 0:
                        m[py * self.nu + px] = 1
        return m


def compare(g, real, shape, block=4):
    """Sun let through the outline by each, the outlines' overlap, and the mean difference in shade."""
    nu, nw = g.nu, g.nw
    fr, fs = [], []
    for by in range(0, nw, block):
        for bx in range(0, nu, block):
            cells = [(y * nu + x) for y in range(by, min(nw, by + block)) for x in range(bx, min(nu, bx + block))]
            fr.append(sum(real[i] for i in cells) / len(cells))
            fs.append(sum(shape[i] for i in cells) / len(cells))
    out_r = [f >= 0.1 for f in fr]
    out_s = [f >= 0.1 for f in fs]
    both = sum(a and b for a, b in zip(out_r, out_s))
    either = [a or b for a, b in zip(out_r, out_s)]
    n = sum(either) or 1
    return {
        'through_real': 1 - sum(f for f, e in zip(fr, either) if e) / n,
        'through_shape': 1 - sum(f for f, e in zip(fs, either) if e) / n,
        'outline': both / n,
        'shade_error': sum(abs(a - b) for a, b, e in zip(fr, fs, either) if e) / n,
    }


def bake(trees, stem, report=None):
    """The shadow shape for the finest level `trees/<stem>_lod0.gltf`, written as `<stem>_shadow.gltf`."""
    src = os.path.join(trees, f'{stem}_lod0.gltf')
    doc, prims = read(src)
    allpos = [v for p in prims for v in p['position']]
    lo = [min(v[k] for v in allpos) for k in range(3)]
    hi = [max(v[k] for v in allpos) for k in range(3)]
    H = hi[1] - lo[1]
    step = H / CELLS_REPORT / 2
    size = H * VOXEL
    seen = array.array('d')
    gather = {}
    wood_points = []
    for p in prims:
        mat = doc['materials'][p['material']]
        cut = mat.get('alphaMode', 'OPAQUE') != 'OPAQUE'
        if cut:
            tex = mat['pbrMetallicRoughness']['baseColorTexture']['index']
            img = os.path.join(trees, doc['images'][doc['textures'][tex]['source']]['uri'])
            xyz, area = sample(p, step, alpha_of(img), mat.get('alphaCutoff', 0.5))
            # A card shades half its area on the mean; a closed body a quarter.
            share, skip = 0.5, set()
        else:
            xyz, area = sample(p, step)
            share, skip = 0.25, set()
            if any(w in mat.get('name', '').lower() for w in WOOD):
                # The trunks: each piece starting low, a tenth of the tree tall and twice as tall as it is
                # wide, which leaves out the root ball.
                for tris in pieces(p):
                    vs = sorted({v for t in tris for v in t})
                    q = [p['position'][v] for v in vs]
                    ys = [v[1] for v in q]
                    tall = max(ys) - min(ys)
                    wide = max(max(v[k] for v in q) - min(v[k] for v in q) for k in (0, 2))
                    if min(ys) <= lo[1] + 0.15 * H and tall >= 0.1 * H and tall >= 2 * wide:
                        wood_points.append(q)
        seen.extend(xyz)
        for i in range(len(area)):
            x, y, z = xyz[3 * i], xyz[3 * i + 1], xyz[3 * i + 2]
            key = (int((x - lo[0]) / size), int((y - lo[1]) / size), int((z - lo[2]) / size))
            s = gather.setdefault(key, [0.0, 0.0, 0.0, 0.0, 0])
            s[0] += x
            s[1] += y
            s[2] += z
            s[3] += area[i] * share
            s[4] += 1
    # The crown: everything gathered but the trunks' own boxes below the leaves.
    leaf_ys = sorted(seen[1::3])
    top = leaf_ys[int(len(leaf_ys) * 0.4)] if leaf_ys else hi[1]
    trunk_pts, trunk_tris, trunk_pieces = [], [], []
    sides, rings = (6, 4) if len(wood_points) <= 1 else (4, 3)
    for pts in wood_points[:4]:
        tp, tt, axis = trunk_mesh(pts, top, sides, rings)
        tp = [[min(hi[k], max(lo[k], p[k])) for k in range(3)] for p in tp]
        trunk_tris += [tuple(v + len(trunk_pts) for v in t) for t in outward(tp, tt)]
        trunk_pieces.append((len(trunk_pts), len(trunk_pts) + len(tp), axis))
        trunk_pts += tp
    vox = [((s[0] / s[4], s[1] / s[4], s[2] / s[4]), s[3]) for _, s in sorted(gather.items())]
    k = max(1, (BUDGET - len(trunk_tris)) // CLUMP)
    found = clumps(vox, k, size)

    def shape(scale):
        pts, tris, parts = list(trunk_pts), list(trunk_tris), list(trunk_pieces)
        for c, axes, radii, s in found:
            cp, ct = clump_mesh(c, axes, radii, s * scale, lo, hi)
            tris += [tuple(v + len(pts) for v in t) for t in ct]
            parts.append((len(pts), len(pts) + len(cp), None))
            pts += cp
        return pts, tris, parts

    # One scale on every clump, so the shape stops as much sun as the finest level under the suns together.
    grids = [Grid(sun, lo, hi, CELLS_FIT) for sun in SUNS]
    reals = [g.points(seen) for g in grids]
    goal = sum(sum(r) for r in reals)
    a, b = 0.2, 3.0
    for _ in range(14):
        mid = (a + b) / 2
        pts, tris, _ = shape(mid)
        got = sum(sum(g.triangles(pts, tris)) for g in grids)
        a, b = (mid, b) if got < goal else (a, mid)
    scale = round((a + b) / 2, 4)
    pts, tris, parts = shape(scale)
    write(os.path.join(trees, f'{stem}_shadow.gltf'), pts, tris, parts)
    result = {'stem': stem, 'triangles': len(tris), 'clumps': len(found), 'trunks': len(wood_points[:4]),
              'scale': scale, 'height': round(H, 1)}
    if report is not None:
        result['suns'] = []
        for sun in SUNS:
            g = Grid(sun, lo, hi, CELLS_REPORT)
            r, s = g.points(seen), g.triangles(pts, tris)
            result['suns'].append({'sun': sun, **{k: round(v, 3) for k, v in compare(g, r, s).items()}})
            if sun in ((20, 0), (45, 45), (90, 0)):
                picture(os.path.join(report, f'{stem}_{sun[0]}_{sun[1]}.ppm'), g, r, s)
    return result


def picture(path, g, real, shape):
    """Both shadows on one picture: dark where both fall, red the finest level's alone, blue the shape's alone."""
    colours = {(0, 0): b'\xff\xff\xff', (1, 1): b'\x32\x32\x32', (1, 0): b'\xdc\x50\x3c', (0, 1): b'\x3c\x78\xdc'}
    rows = [b''.join(colours[(real[y * g.nu + x], shape[y * g.nu + x])] for x in range(g.nu))
            for y in reversed(range(g.nw))]
    with open(path, 'wb') as f:
        f.write(f'P6 {g.nu} {g.nw} 255\n'.encode() + b''.join(rows))


def write(path, pts, tris, parts):
    """The shape as a glTF with one plain material, each closed piece (`parts`: its vertex range and a trunk's
    axis) facing out, its normals pointing away from its middle or axis, then quantised."""
    base = os.path.basename(path)[:-5]
    normals = []
    for a, b, axis in parts:
        own = [t for t in tris if a <= t[0] < b]
        assert all(a <= v < b for t in own for v in t), path
        middle = [sum(pts[v][k] for v in range(a, b)) / (b - a) for k in range(3)]
        axis = axis or [middle]
        # A clump is convex and a trunk round its axis, so every face turns away from the middle beside it: a
        # trunk's side from its axis at that height, and its flat lid and foot from its middle.
        beside = lambda t: middle if max(pts[v][1] for v in t) - min(pts[v][1] for v in t) < 1e-9 else \
            axis_at(axis, sum(pts[v][1] for v in t) / 3)
        if volume([pts[v] for v in range(a, b)], [tuple(v - a for v in t) for t in own]) <= 0 or any(
                facing(pts, t, beside(t)) <= 0 for t in own):
            raise SystemExit(f'{path}: a piece faces inward')
        for p in pts[a:b]:
            m = axis_at(axis, p[1])
            d = [p[k] - m[k] for k in range(3)]
            n = math.sqrt(sum(x * x for x in d)) or 1.0
            normals += [x / n for x in d]
    assert len(normals) == 3 * len(pts), path
    pos = [round(x, 5) for p in pts for x in p]
    out, views, accessors = bytearray(), [], []

    def put(values, fmt, kind, code, target, extra=None):
        while len(out) % 4:
            out.append(0)
        data = struct_pack(fmt, values)
        views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(data), 'target': target})
        out.extend(data)
        n = len(values) // {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[kind]
        accessors.append({'bufferView': len(views) - 1, 'componentType': code, 'count': n, 'type': kind,
                          **(extra or {})})
        return len(accessors) - 1

    box = {'min': [min(pos[k::3]) for k in range(3)], 'max': [max(pos[k::3]) for k in range(3)]}
    prim = {'material': 0, 'attributes': {
        'POSITION': put(pos, 'f', 'VEC3', 5126, 34962, box),
        'NORMAL': put([round(x, 5) for x in normals], 'f', 'VEC3', 5126, 34962),
        'TEXCOORD_0': put([0.0] * (2 * len(pts)), 'f', 'VEC2', 5126, 34962),
    }, 'indices': put([v for t in tris for v in t], 'I', 'SCALAR', 5125, 34963)}
    doc = {
        'asset': {'version': '2.0', 'generator': TOOL},
        'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0}],
        'meshes': [{'name': 'Shadow', 'primitives': [prim]}],
        'materials': [{'name': 'Shadow', 'doubleSided': True, 'alphaMode': 'OPAQUE',
                       'pbrMetallicRoughness': {'baseColorFactor': [0.2, 0.24, 0.16, 1], 'metallicFactor': 0,
                                                'roughnessFactor': 1}}],
        'buffers': [{'uri': f'{base}.bin', 'byteLength': len(out)}],
        'bufferViews': views, 'accessors': accessors,
    }
    open(os.path.join(os.path.dirname(path), f'{base}.bin'), 'wb').write(out)
    json.dump(doc, open(path, 'w'), indent=1)
    quantise.quantise(path)


def struct_pack(fmt, values):
    a = array.array({'f': 'f', 'I': 'I'}[fmt], values)
    if sys.byteorder != 'little':
        a.byteswap()
    return a.tobytes()


def field(block, key):
    m = re.search(rf'(?m)^{key} = (.*)$', block)
    return m and m.group(1)


def models(listed):
    """Each [[model]]'s (and [[variant.model]]'s) id, tool and levels: (index in `listed`, file, shadows only)."""
    out, cur = [], None
    for k, (h, b) in enumerate(listed):
        if h in ('[[model]]', '[[variant.model]]'):
            cur = {'id': json.loads(field(b, 'id')), 'tool': json.loads(field(b, 'tool') or '""'),
                   'lod': h[:-2] + '.lod]]', 'lods': []}
            out.append(cur)
        elif cur and h == cur['lod']:
            cur['lods'].append((k, json.loads(field(b, 'file')), field(b, 'shadows_only') == 'true'))
        else:
            cur = None
    return out


def qualifies(pack, m):
    """A tall tree with cut-out leaves whose last level is heavy enough to gain from a shape."""
    files = [f for _, f, shadow in m['lods'] if not shadow]
    if len(files) < 2 or not files[0].startswith('trees/') or not files[0].endswith('_lod0.gltf'):
        return False
    if 'boulders.py' in m['tool']:
        return False
    first, last = (json.load(open(os.path.join(pack, f))) for f in (files[0], files[-1]))
    # The bare trees, whose shade is their wood, keep their own levels.
    tris = lambda d, cut: sum(d['accessors'][p['indices']]['count'] for p in d['meshes'][0]['primitives']
                              if not cut or d['materials'][p['material']].get('alphaMode', 'OPAQUE') != 'OPAQUE')
    if tris(first, True) < LEAST_CUT * tris(first, False):
        return False
    if sum(last['accessors'][p['indices']]['count'] for p in last['meshes'][0]['primitives']) // 3 < LEAST_LAST:
        return False
    _, prims = read(os.path.join(pack, files[0]))
    ys = [v[1] for p in prims for v in p['position']]
    return max(ys) - min(ys) >= LEAST_HEIGHT


def main():
    args = sys.argv[1:]
    report = None
    if '--report' in args:
        i = args.index('--report')
        report = args[i + 1]
        del args[i:i + 2]
        os.makedirs(report, exist_ok=True)
    pack, ids = args[0], set(args[1:])
    path = os.path.join(pack, 'manifest.toml')
    # Edited in place, so only the shadow levels change.
    head, listed = variants.blocks(open(path).read())
    found = models(listed)
    stems = {}
    for m in found:
        files = [f for _, f, shadow in m['lods'] if not shadow]
        if (not ids or m['id'] in ids) and qualifies(pack, m):
            stems[files[0]] = os.path.basename(files[0])[:-len('_lod0.gltf')]
    results = []
    for f in sorted(stems):
        r = bake(os.path.join(pack, 'trees'), stems[f], report)
        results.append(r)
        print(f"{r['stem']}: {r['triangles']} triangles, {r['clumps']} clumps, {r['trunks']} trunks, scale {r['scale']}")
    if report is not None:
        json.dump(results, open(os.path.join(report, 'shadow_trees.json'), 'w'), indent=1)
    # Every model drawn from a finest level baked here, twins included, gets the shadow level before its last.
    lods = {}
    for m in found:
        kept = [(k, f) for k, f, shadow in m['lods'] if not shadow]
        mine = kept and kept[0][1] in stems
        # A run over some ids leaves the others' shadow levels as they are.
        if mine or not ids:
            for k, f, shadow in m['lods']:
                if shadow and f.endswith('_shadow.gltf'):
                    lods[k] = ''
        if mine:
            k = kept[-1][0]
            lods[k] = f'{m["lod"]}\nfile = "trees/{stems[kept[0][1]]}_shadow.gltf"\nshadows_only = true\n\n' + \
                listed[k][1]
    open(path, 'w').write(head + ''.join(lods.get(k, b) for k, (_, b) in enumerate(listed)))


if __name__ == '__main__':
    main()
