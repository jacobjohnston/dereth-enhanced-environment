# Orbs drawn round: each orb's graphics object from the player's files, every triangle cut into
# smaller ones and the points of its ball laid on the ball it was cut from, with normals out from
# its middle, so the 14-point orb and its kin read as spheres. Each triangle keeps its texture
# coordinates and its own retail surface by index (glTF extras.retail_surface), so it draws in every
# era; spikes, rims and settings off the ball, and panels through its middle (a swirl inside), keep
# their shape; a triangle between bends part way. No retail point or pixel goes into the pack: the mesh
# is read from the player's files.
# Needs Python with numpy, and pyreal-art (ART, else on the PATH) with End of Retail's files (DAT).
# orbs.py <pack folder> [graphics object ids]
import json, os, struct, subprocess, sys
import numpy as np

TOOL = 'orbs.py'
ART = os.environ.get('ART', 'pyreal-art')
DAT = os.environ.get('DAT', '')
# Each orb's graphics object: the caster orbs players wield and find.
ORBS = {
    '0x0100066E': 'Orb, the crystal orbs, the recall orbs, Quiddity Orb',
    '0x01003CF1': 'Mukkir Orbs',
    '0x0100355A': 'Flaming Orb', '0x0100355B': 'Slicing Orb', '0x0100355C': 'Prickly Orb', '0x0100355D': 'Freezing Orb',
    '0x0100355E': 'Zapping Orb', '0x0100355F': 'Smashing Orb', '0x01003560': 'Searing Orb',
    '0x01002D8F': 'Orb of Black Fire, Nether Society Orb',
    '0x01002D6A': 'Assault Orb',
    '0x010020B5': "Hieromancer's Orb",
    '0x01003128': 'Orb of Splendor',
    '0x010031B8': "Elysa's Wondrous Orb", '0x010031B9': "Elysa's Wondrous Orb",
    '0x010027A0': 'Asteliary Orbs',
    '0x010039F8': 'Orb of the Ironsea',
    '0x01003750': 'Banished Orb',
    '0x01003D5F': 'Winter Orb, Orb of Eternal Frost',
    '0x01003D8C': 'Pursuit Orb',
    '0x01002D88': 'Blue Orb',
    '0x01002D92': 'Drudge Scrying Orb',
}
# Orbs turned on an upright axis rather than balls (domes over and under a wider disc): drawn as a
# smooth lathe through their rings with this many sides.
TURNED = {'0x01002D8F': 24}
# A bend in a turned orb's outline sharper than this (degrees) stays a crisp edge.
CREASE = 40
# The most triangles an orb is drawn with, and the least share of its points on its ball for it to be one.
MOST, ROUND = 400, 0.5
# How far from the ball, against its radius, a point may lie and still be on it.
ON_BALL = 0.1


def groups(gfx):
    if not DAT:
        sys.exit('orbs.py: set DAT to the folder of End of Retail\'s files')
    out = subprocess.run([ART, 'mesh', gfx, '--dat-dir', DAT], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def ball(P):
    """The sphere through the points most of them lie on: its middle and radius."""
    use = np.ones(len(P), bool)
    for _ in range(4):
        Q = P[use]
        A = np.c_[2 * Q, np.ones(len(Q))]
        c = np.linalg.lstsq(A, (Q * Q).sum(1), rcond=None)[0]
        mid, r = c[:3], np.sqrt(c[3] + c[:3] @ c[:3])
        d = np.abs(np.linalg.norm(P - mid, axis=1) - r) / r
        use = d < max(ON_BALL, np.percentile(d, 40))
    return mid, r, d < ON_BALL


def cut(tri, n, mid, r):
    """Triangle `tri` (three corners: position, normal, uv, on the ball) cut n times along each
    edge: its points, normals, uvs and triangles."""
    P = np.array([c[0] for c in tri]); N = np.array([c[1] for c in tri])
    U = np.array([c[2] for c in tri]); S = np.array([c[3] for c in tri], float)
    idx, pts = {}, []
    for i in range(n + 1):
        for j in range(n + 1 - i):
            idx[(i, j)] = len(pts)
            pts.append((np.array([n - i - j, i, j]) / n))
    B = np.array(pts)
    p, nn, uv = B @ P, B @ N, B @ U
    w = B @ S
    out = p - mid
    out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-12
    p = p + (w * w)[:, None] * (mid + r * out - p)
    nn = nn / (np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12)
    nn = nn + w[:, None] * (out - nn)
    nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12
    tris = []
    for i in range(n):
        for j in range(n - i):
            a, b, c = idx[(i, j)], idx[(i + 1, j)], idx[(i, j + 1)]
            tris.append((a, b, c))
            if j + i + 1 < n:
                tris.append((b, idx[(i + 1, j + 1)], c))
    return p, nn, uv, np.array(tris)


def make(gfx):
    """The orb's primitives cut as often along each edge as MOST allows (the same for every triangle,
    so no seam opens), its ball, and the share of its points on the ball; None for one no rounder."""
    gs = groups(gfx)
    P = np.unique(np.round(np.array([c[0] for g in gs for c in g['corners']]), 6), axis=0)
    mid, r, on = ball(P)
    near = lambda q: abs(np.linalg.norm(np.array(q) - mid) - r) / r < ON_BALL
    def shell(C):
        """Whether a triangle lies on the ball's skin: facing out from its middle, not a panel through it."""
        a, b, c = (np.array(q[0]) for q in C)
        f = np.cross(b - a, c - a)
        out = (a + b + c) / 3 - mid
        return abs(f @ out) > 0.5 * np.linalg.norm(f) * np.linalg.norm(out) + 1e-12
    tris = [[near(c[0]) and shell(g['corners'][k:k + 3]) for c in g['corners'][k:k + 3]]
            for g in gs for k in range(0, len(g['corners']), 3)]
    round_, rest = sum(any(t) for t in tris), sum(not any(t) for t in tris)
    n = int(np.sqrt(max(MOST - rest, 0) / max(round_, 1)))
    if on.mean() < ROUND or n < 2:
        return None, mid, r, on.mean(), n
    prims = []
    for g in gs:
        C = g['corners']
        verts, index = {}, []
        for k in range(0, len(C), 3):
            skin = shell(C[k:k + 3])
            tri = [(np.array(c[0]), np.array(c[1]), np.array(c[2]), skin and near(c[0])) for c in C[k:k + 3]]
            m = n if any(t[3] for t in tri) else 1
            p, nn, uv, T = cut(tri, m, mid, r)
            for t in T:
                for v in t:
                    key = tuple(np.round(np.r_[p[v], uv[v]], 6))
                    if key not in verts:
                        verts[key] = (len(verts), p[v], nn[v], uv[v])
                    index.append(verts[key][0])
        vs = sorted(verts.values(), key=lambda v: v[0])
        prims.append(dict(surface=g['surface'], two=g['two_sided'], P=np.array([v[1] for v in vs]),
                          N=np.array([v[2] for v in vs]), U=np.array([v[3] for v in vs]), I=np.array(index)))
    return prims, mid, r, on.mean(), n


def outline(P):
    """A turned orb's axis (x, y) and its outline: (height, radius) for each ring, foot to top."""
    ax = P[:, :2].mean(0)
    rings = {}
    for p in P:
        rings.setdefault(round(float(p[2]), 3), []).append(float(np.linalg.norm(p[:2] - ax)))
    O = np.array([(z, np.mean(r)) for z, r in sorted(rings.items())])
    # A tip is a single point: on the axis, so the lathe closes there.
    for k in (0, -1):
        if len(rings[round(float(O[k][0]), 3)]) == 1:
            O[k][1] = 0.0
    return ax, O


def smooth_outline(O, k=3):
    """The outline drawn as a curve through its rings (centripetal Catmull-Rom), each tip mirrored so
    the domes meet the axis level, crisp where it bends past CREASE: the (height, radius) points."""
    pts = [np.array([r, z]) for z, r in O]
    def bend(i):
        a, b = pts[i] - pts[i - 1], pts[i + 1] - pts[i]
        c = a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12)
        return np.degrees(np.arccos(np.clip(c, -1, 1)))
    sharp = [0] + [i for i in range(1, len(pts) - 1) if bend(i) > CREASE] + [len(pts) - 1]
    out = []
    for s0, s1 in zip(sharp, sharp[1:]):
        seg = pts[s0:s1 + 1]
        before = np.array([-pts[1][0], pts[1][1]]) if s0 == 0 else 2 * seg[0] - seg[1]
        after = np.array([-pts[-2][0], pts[-2][1]]) if s1 == len(pts) - 1 else 2 * seg[-1] - seg[-2]
        ext = [before] + seg + [after]
        for i in range(1, len(ext) - 2):
            p0, p1, p2, p3 = ext[i - 1:i + 3]
            t = lambda a, b: max(np.linalg.norm(b - a) ** 0.5, 1e-6)
            t0, t1, t2, t3 = 0, t(p0, p1), 0, 0
            t2 = t1 + t(p1, p2); t3 = t2 + t(p2, p3)
            m = k if (s0 == 0 and i == 1) or (s1 == len(pts) - 1 and i == len(ext) - 3) else 1
            for u in np.linspace(t1, t2, m + 1)[:-1] if out or i > 1 else np.linspace(t1, t2, m + 1)[:-1]:
                a1 = (t1 - u) / (t1 - t0) * p0 + (u - t0) / (t1 - t0) * p1
                a2 = (t2 - u) / (t2 - t1) * p1 + (u - t1) / (t2 - t1) * p2
                a3 = (t3 - u) / (t3 - t2) * p2 + (u - t2) / (t3 - t2) * p3
                b1 = (t2 - u) / (t2 - t0) * a1 + (u - t0) / (t2 - t0) * a2
                b2 = (t3 - u) / (t3 - t1) * a2 + (u - t1) / (t3 - t1) * a3
                out.append((t2 - u) / (t2 - t1) * b1 + (u - t1) / (t2 - t1) * b2)
    out.append(pts[-1])
    return np.array([(p[1], max(p[0], 0.0)) for p in out])


def turned(gfx, sides):
    """A turned orb as a lathe of `sides` sides through its smoothed outline; each new triangle takes
    the retail surface and texture coordinates of the retail triangle under its middle."""
    gs = groups(gfx)
    P = np.unique(np.round(np.array([c[0] for g in gs for c in g['corners']]), 6), axis=0)
    ax, O = outline(P)
    Z = smooth_outline(O)
    # Retail's triangles: corners, texture coordinates and which surface.
    faces = [(gi, np.array([c[0] for c in g['corners'][k:k + 3]]), np.array([c[2] for c in g['corners'][k:k + 3]]))
             for gi, g in enumerate(gs) for k in range(0, len(g['corners']), 3)]
    def nearest(p):
        """The retail triangle nearest point p: its surface, corners and texture coordinates."""
        best = None
        for gi, A, uv in faces:
            e1, e2 = A[1] - A[0], A[2] - A[0]
            n = np.cross(e1, e2)
            if n @ n < 1e-16:
                continue
            l = np.linalg.lstsq(np.c_[e1, e2], p - A[0], rcond=None)[0]
            l = np.clip(l, 0, 1); l = l / max(1, l.sum())
            d = np.linalg.norm(A[0] + e1 * l[0] + e2 * l[1] - p)
            if best is None or d < best[0]:
                best = (d, gi, A, uv)
        return best[1:]
    def uv_on(A, uv, p):
        """Texture coordinates at p laid onto triangle A's plane (its own affine mapping)."""
        l1, l2 = np.linalg.lstsq(np.c_[A[1] - A[0], A[2] - A[0]], p - A[0], rcond=None)[0]
        return uv[0] * (1 - l1 - l2) + uv[1] * l1 + uv[2] * l2
    ring = lambda z, r, t: np.array([ax[0] + r * np.cos(t), ax[1] + r * np.sin(t), z])
    dz = np.gradient(Z[:, 0]); dr = np.gradient(Z[:, 1])
    def normal(i, t):
        n = np.array([dz[i] * np.cos(t), dz[i] * np.sin(t), -dr[i]])
        return n / (np.linalg.norm(n) + 1e-12)
    T = np.linspace(-np.pi, np.pi, sides + 1)
    tris = []
    for i in range(len(Z) - 1):
        for j in range(sides):
            quad = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            for tri in ((quad[0], quad[1], quad[2]), (quad[0], quad[2], quad[3])):
                pts = [(Z[a, 0], Z[a, 1], T[b], a) for a, b in tri]
                if min(abs(pts[0][1] - pts[1][1]) + abs(pts[0][2] - pts[1][2]), 1) == 0:
                    continue
                if (pts[0][1] < 1e-6 and pts[1][1] < 1e-6) or (pts[1][1] < 1e-6 and pts[2][1] < 1e-6) or (pts[0][1] < 1e-6 and pts[2][1] < 1e-6):
                    continue
                tris.append(pts)
    by = {}
    for pts in tris:
        q = [ring(z, r, t) for z, r, t, i in pts]
        gi, A, uv = nearest(np.mean(q, 0))
        corner = [(p, normal(i, t), uv_on(A, uv, p)) for p, (z, r, t, i) in zip(q, pts)]
        by.setdefault(gi, []).append(corner)
    prims = []
    for gi, ts in by.items():
        Pp = np.array([c[0] for t in ts for c in t]); Nn = np.array([c[1] for t in ts for c in t])
        Uu = np.array([c[2] for t in ts for c in t])
        # The lathe runs round the axis one way: keep retail's facing (outward).
        I = np.arange(len(Pp)).reshape(-1, 3)
        face = np.cross(Pp[I[:, 1]] - Pp[I[:, 0]], Pp[I[:, 2]] - Pp[I[:, 0]])
        out = Pp[I].mean(1) - np.r_[ax, 0]
        out[:, 2] = 0
        flip = (face * Nn[I[:, 0]]).sum(1) < 0
        I[flip] = I[flip][:, ::-1]
        prims.append(dict(surface=gs[gi]['surface'], two=gs[gi]['two_sided'], P=Pp, N=Nn, U=Uu, I=I.ravel()))
    return prims, O


def gltf(path, prims):
    """One mesh, a primitive a retail surface; heights from the world's third axis onto glTF's second."""
    blob, views, accs, mats, ps = b'', [], [], [], []
    def add(a, kind, comp, target=None):
        nonlocal blob
        data = a.astype('<f4' if comp == 5126 else '<u4').tobytes()
        while len(blob) % 4:
            blob += b'\0'
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(data), **({'target': target} if target else {})})
        blob += data
        acc = {'bufferView': len(views) - 1, 'componentType': comp, 'count': len(a), 'type': kind}
        if kind == 'VEC3' and comp == 5126:
            acc['min'], acc['max'] = a.min(0).tolist(), a.max(0).tolist()
        accs.append(acc)
        return len(accs) - 1
    up = lambda v: np.c_[v[:, 0], v[:, 2], -v[:, 1]]
    for k, p in enumerate(prims):
        mats.append({'name': f'surface {k}', 'doubleSided': bool(p['two']),
                     'extras': {'retail_surface': k}})
        ps.append({'attributes': {'POSITION': add(up(p['P']), 'VEC3', 5126, 34962), 'NORMAL': add(up(p['N']), 'VEC3', 5126, 34962),
                                  'TEXCOORD_0': add(p['U'], 'VEC2', 5126, 34962)},
                   'indices': add(p['I'], 'SCALAR', 5125, 34963), 'material': k})
    bin_name = os.path.basename(path)[:-5] + '.bin'
    doc = {'asset': {'version': '2.0', 'generator': TOOL}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0}],
           'meshes': [{'primitives': ps}], 'materials': mats, 'buffers': [{'uri': bin_name, 'byteLength': len(blob)}],
           'bufferViews': views, 'accessors': accs}
    open(path, 'w').write(json.dumps(doc, indent=1))
    open(os.path.join(os.path.dirname(path), bin_name), 'wb').write(blob)


def block(gfx):
    return f'''[[model]]
id = "{gfx}"
foliage = false
wind = 0
trunk = false
author = "Made by {TOOL} from the player's own orb"
tool = "{TOOL}"
license = "CC0-1.0"

[[model.lod]]
file = "orbs/{gfx}.gltf"
'''


def main(args):
    pack = args[0]
    ids = args[1:] or list(ORBS)
    os.makedirs(os.path.join(pack, 'orbs'), exist_ok=True)
    made = []
    for gfx in ids:
        if gfx in TURNED:
            # The most sides, in steps of six, that keep it within MOST.
            for sides in range(TURNED[gfx], 5, -6):
                prims, O = turned(gfx, sides)
                if sum(len(p['I']) // 3 for p in prims) <= MOST:
                    break
            gltf(os.path.join(pack, 'orbs', f'{gfx}.gltf'), prims)
            tris = sum(len(p['I']) // 3 for p in prims)
            print(f'{gfx} ({ORBS[gfx]}): turned, {len(O)} rings, {sides} sides, {tris} triangles')
            made.append(gfx)
            continue
        prims, mid, r, on, n = make(gfx)
        if prims is None:
            print(f'{gfx} ({ORBS[gfx]}): left as it is ({on:.0%} on its ball, cut {n} times)')
            continue
        gltf(os.path.join(pack, 'orbs', f'{gfx}.gltf'), prims)
        tris = sum(len(p['I']) // 3 for p in prims)
        print(f'{gfx} ({ORBS[gfx]}): ball r {r * 100:.1f} cm, {on:.0%} on it, cut {n} times, {tris} triangles')
        made.append(gfx)
    open(os.path.join(pack, 'orbs.toml'), 'w').write('\n'.join(block(g) for g in made))


if __name__ == '__main__':
    main(sys.argv[1:])
