# chandelier.py: brass chandeliers for the Town Network's bare ceiling lamps, drawn by vault.py into each cell's model.
# The chandelier is Poly Haven's Chandelier_02 (CC0, https://polyhaven.com/a/Chandelier_02), read from the folder
# given: its bulbs and shades become candles, its rod and canopy a rod of the length each vault needs, and it is
# thinned to the triangles its shape needs. Each hangs where a retail lamp with no fitting of its own lights the
# ceiling (a hidden one-polygon setup), halfway between its candles at the lamp and a short rod from the vault above.
import json, os, struct, subprocess, sys
import heapq
from collections import defaultdict
import numpy as np

ASSET = 'Chandelier_02'
# The island's size for it.
SCALE = 1.6
# Retail's bare lamps: one hidden polygon and a light.
BARE = {0x02000360, 0x02000361, 0x02000362, 0x02000363, 0x02000364, 0x02000365}
# Above this (metres, scaled) the asset is its rod and canopy.
BODY_TOP = 0.47 * SCALE
# A candle's height and radius, and its flame's.
CANDLE_H, CANDLE_R, FLAME_H, FLAME_R = 0.15, 0.026, 0.035, 0.009
# The rod's radius, the rose's radius and depth where it meets the vault.
ROD_R, ROSE_R, ROSE_D = 0.012, 0.07, 0.05
# The shortest rod below the vault, and the least height of the chandelier's foot over the floor.
DROP, HEAD_ROOM = 0.35, 2.6
# Metres the thinned shape may stray from the asset's, on average over the faces a collapse moves.
TOL = 0.0035
WAX = {'name': 'candle wax', 'pbrMetallicRoughness': {'baseColorFactor': [0.78, 0.72, 0.58, 1.0], 'metallicFactor': 0.0,
                                                       'roughnessFactor': 0.55}}
FLAME = {'name': 'candle flame', 'pbrMetallicRoughness': {'baseColorFactor': [1.0, 0.72, 0.36, 1.0], 'metallicFactor': 0.0,
                                                          'roughnessFactor': 1.0}, 'emissiveFactor': [1.0, 0.62, 0.28]}
BRASS = {'name': 'brass', 'doubleSided': True,
         'pbrMetallicRoughness': {'baseColorTexture': {'uri': 'brass_albedo.png'},
                                  'metallicRoughnessTexture': {'uri': 'brass_arm.png'},
                                  'metallicFactor': 1.0, 'roughnessFactor': 1.0},
         'normalTexture': {'uri': 'brass_normal.png'}, 'occlusionTexture': {'uri': 'brass_arm.png'}}
# vault.py's materials by the names the pieces carry.
MATERIALS = {'brass': BRASS, 'wax': WAX, 'flame': FLAME}


def read(src):
    """The asset's primitives as (positions, normals, uvs, triangles) in the client's axes (z up), scaled."""
    doc = json.load(open(os.path.join(src, f'{ASSET}_2k.gltf')))
    buf = open(os.path.join(src, doc['buffers'][0]['uri']), 'rb').read()
    def acc(i):
        a = doc['accessors'][i]; v = doc['bufferViews'][a['bufferView']]
        w = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]
        dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a['componentType']]
        x = np.frombuffer(buf, dt, a['count'] * w, v.get('byteOffset', 0) + a.get('byteOffset', 0))
        return x.reshape(a['count'], w).astype(np.float64) if w > 1 else x.astype(np.int64)
    out = []
    for p in doc['meshes'][0]['primitives']:
        P = acc(p['attributes']['POSITION'])[:, [0, 2, 1]] * [1, -1, 1] * SCALE
        N = acc(p['attributes']['NORMAL'])[:, [0, 2, 1]] * [1, -1, 1]
        out.append((P, N, acc(p['attributes']['TEXCOORD_0']), acc(p['indices']).reshape(-1, 3)))
    return out


def lathe(prof, sides, at):
    """A surface of turning: profile (radius, height) pairs about the upright through `at`."""
    a = np.linspace(0, 2 * np.pi, sides + 1)
    P, N, U, F = [], [], [], []
    prof = np.asarray(prof, float)
    for k, (r, z) in enumerate(prof):
        d = prof[min(k + 1, len(prof) - 1)] - prof[max(k - 1, 0)]
        nr, nz = d[1], -d[0]
        ln = np.hypot(nr, nz) or 1
        for t in a:
            P.append([at[0] + r * np.cos(t), at[1] + r * np.sin(t), at[2] + z])
            N.append([nr / ln * np.cos(t), nr / ln * np.sin(t), nz / ln])
            U.append([t / (2 * np.pi), k / (len(prof) - 1)])
    m = sides + 1
    for k in range(len(prof) - 1):
        for j in range(sides):
            a0, a1, b0, b1 = k * m + j, k * m + j + 1, (k + 1) * m + j, (k + 1) * m + j + 1
            F += [[a0, a1, b1], [a0, b1, b0]]
    P, F = np.array(P), np.array(F)
    # Drop the slivers where the profile meets the axis.
    keep = [f for f in F if np.linalg.norm(np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]])) > 1e-10]
    return P, np.array(N), np.array(U), np.array(keep)


def decimate(P, N, U, F, tol=None):
    """Half-edge collapses (a point joins a neighbour that stays put) by the quadric error, cheapest first, until the
    next would stray more than `tol` metres on average over the faces it moves. Points at one place (a seam in the
    pictures) collapse as one, each side keeping its own picture corner; the mesh's open edges stay put."""
    tol = TOL if tol is None else tol
    F = [list(f) for f in F]
    _, at = np.unique(np.round(P / 1e-5).astype(np.int64), axis=0, return_inverse=True)
    at = at.ravel()
    n = at.max() + 1
    X = np.zeros((n, 3)); X[at] = P
    Q = np.zeros((n, 4, 4))
    vf = defaultdict(set)
    for i, f in enumerate(F):
        a, b, c = at[f]
        nrm = np.cross(X[b] - X[a], X[c] - X[a]); ln = np.linalg.norm(nrm)
        if ln > 0:
            pl = np.append(nrm / ln, -np.dot(nrm / ln, X[a]))
            K = np.outer(pl, pl) * ln
            Q[a] += K; Q[b] += K; Q[c] += K
        for v in (a, b, c):
            vf[v].add(i)
    edges = defaultdict(int)
    for f in F:
        a, b, c = at[f]
        for e in ((a, b), (b, c), (c, a)):
            edges[tuple(sorted(e))] += 1
    lock = np.zeros(n, bool)
    for (a, b), k in edges.items():
        if k == 1:
            lock[a] = lock[b] = True
    alive = np.ones(len(F), bool)
    ver = np.zeros(n, int)
    def area(fs):
        return sum(np.linalg.norm(np.cross(X[at[F[i][1]]] - X[at[F[i][0]]], X[at[F[i][2]]] - X[at[F[i][0]]])) for i in fs)
    def cost(b, a):
        if lock[b]:
            return None
        x = np.append(X[a], 1)
        return max(x @ (Q[a] + Q[b]) @ x, 0) / max(area(vf[a] | vf[b]), 1e-12)
    heap = []
    def push(a, b):
        for u, v in ((a, b), (b, a)):
            c = cost(u, v)
            if c is not None:
                heapq.heappush(heap, (c, u, v, ver[u], ver[v]))
    for a, b in edges:
        push(a, b)
    while heap:
        c, b, a, vb, va = heapq.heappop(heap)
        if vb != ver[b] or va != ver[a]:
            continue
        if c > tol * tol:
            break
        shared = vf[a] & vf[b]
        if not shared:
            continue
        # Each of b's picture corners goes to a's on the same side of the seam.
        to, ok = {}, True
        for i in shared:
            wb = next(w for w in F[i] if at[w] == b); wa = next(w for w in F[i] if at[w] == a)
            if to.setdefault(wb, wa) != wa:
                ok = False
        moved = vf[b] - shared
        for i in moved:
            wb = next(w for w in F[i] if at[w] == b)
            if wb not in to:
                ok = False
                break
            # Refuse a collapse that would turn a face over or join it to a's other faces.
            pts = [X[a] if at[w] == b else X[at[w]] for w in F[i]]
            n0 = np.cross(X[at[F[i][1]]] - X[at[F[i][0]]], X[at[F[i][2]]] - X[at[F[i][0]]])
            n1 = np.cross(pts[1] - pts[0], pts[2] - pts[0])
            if np.dot(n0, n1) <= 0.2 * np.linalg.norm(n0) * np.linalg.norm(n1):
                ok = False
                break
        if ok:
            # Keep the surface a manifold: b's other neighbours may not already be a's, past the two faces they share.
            nb = {at[w] for i in vf[b] for w in F[i]} - {a, b}
            na = {at[w] for i in vf[a] for w in F[i]} - {a, b}
            ok = len(nb & na) <= 2
        if not ok:
            continue
        Q[a] = Q[a] + Q[b]
        for i in shared:
            alive[i] = False
            for w in F[i]:
                vf[at[w]].discard(i)
        for i in moved:
            F[i] = [to[w] if at[w] == b else w for w in F[i]]
            vf[a].add(i)
        vf[b] = set()
        ver[a] += 1; ver[b] += 1
        for v in {at[w] for i in vf[a] for w in F[i]} - {a}:
            push(a, v)
    F = np.array([F[i] for i in range(len(F)) if alive[i]])
    used = np.unique(F)
    remap = np.full(len(P), -1); remap[used] = np.arange(len(used))
    return P[used], N[used], U[used], remap[F]


def model(src):
    """The chandelier, its foot at z 0 on its axis: [(positions, normals, uvs, triangles, material)], the flames'
    height over its foot, and the triangle counts before and after thinning."""
    (P, N, U, F), (bP, _, _, bF) = read(src)
    seats = []
    for i in np.unique(bF):
        p = bP[i]
        for g in seats:
            if np.hypot(*(g[0][:2] - p[:2])) < 0.12 * SCALE:
                g.append(p); break
        else:
            seats.append([p])
    seats = [(np.mean([q[0] for q in g]), np.mean([q[1] for q in g]), min(q[2] for q in g)) for g in seats]
    def shade(f):
        """A lampshade: what stands just over a bulb (candles burn bare)."""
        c = P[f].mean(0)
        for x, y, z in seats:
            r, dz = np.hypot(c[0] - x, c[1] - y), c[2] - z
            if (r < 0.19 * SCALE / 1.6 and 0.02 < dz < 0.32) or (0.07 < r < 0.19 * SCALE / 1.6 and -0.12 < dz <= 0.02):
                return True
        return False
    rod_uv = U[np.unique(F[(P[F][:, :, 2] > BODY_TOP).any(1)])].mean(0)
    keep = np.array([not shade(f) and P[f][:, 2].max() <= BODY_TOP for f in F])
    before = len(F) + len(bF)
    P2, N2, U2, F2 = decimate(P, N, U, F[keep])
    parts = [(P2, N2, U2, F2, 'brass')]
    wax, flame = [], []
    for x, y, z in seats:
        wax.append(lathe([(0.0, 0.0), (CANDLE_R, 0.0), (CANDLE_R, CANDLE_H - 0.01), (CANDLE_R - 0.004, CANDLE_H),
                          (0.0, CANDLE_H - 0.004)], 8, (x, y, z)))
        flame.append(lathe([(0.0, 0.0), (FLAME_R, FLAME_H * 0.3), (FLAME_R * 0.6, FLAME_H * 0.7), (0.0, FLAME_H)], 6,
                           (x, y, z + CANDLE_H + 0.004)))
    for group, mat in ((wax, 'wax'), (flame, 'flame')):
        base, ps = 0, []
        for p, n, u, f in group:
            ps.append((p, n, u, f + base)); base += len(p)
        parts.append(tuple(np.concatenate([q[k] for q in ps]) for k in range(4)) + (mat,))
    foot = min(p[0][:, 2].min() for p in parts)
    parts = [(p - [0, 0, foot], n, u, f, m) for p, n, u, f, m in parts]
    flames = max(s[2] for s in seats) + CANDLE_H + FLAME_H * 0.5 - foot
    after = sum(len(p[3]) for p in parts)
    return parts, flames, rod_uv, BODY_TOP - foot, before, after


def rod(top, length, uv):
    """The rod from the chandelier's top up `length` metres, and a rose where it meets the vault."""
    sides = 8
    P, N, U, F = lathe([(ROD_R, 0.0), (ROD_R, length - ROSE_D), (ROSE_R, length - 0.01), (ROSE_R, length)], sides,
                       (0, 0, top))
    return P, N, np.tile(uv, (len(P), 1)) + (U - 0.5) * 0.004, F


def textures(src, out, side=1024, seed=7316):
    """The brass maps: colour, normal, and occlusion, roughness and metalness in one; the colour and the roughness
    weathered with tarnish blooms, grime in the fine work and dulled wear; the glass bowl (pale, unsaturated) kept clean."""
    for role, name in (('diff', 'brass_albedo.png'), ('nor_gl', 'brass_normal.png'), ('arm', 'brass_arm.png')):
        subprocess.run(['magick', os.path.join(src, 'textures', f'{ASSET}_{role}_2k.jpg'), '-resize', f'{side}x{side}',
                        '-strip', '-depth', '8', 'PNG24:' + os.path.join(out, name)], check=True)
    import townnet
    rng = np.random.default_rng(seed)
    S = (side, side)
    big, mid, fine = (townnet.noise(rng, S, w) for w in (60, 14, 2.5))
    tarnish = np.clip((big + 0.5 * mid + 0.2) / 1.6, 0, 1)[..., None]
    grime = np.clip((fine + 0.4 * mid - 1.2) / 1.2, 0, 1)[..., None]
    col = townnet.read(os.path.join(out, 'brass_albedo.png'))
    sat = (col.max(2) - col.min(2)) / np.maximum(col.max(2), 1e-3)
    metal = townnet.blur(np.clip((sat - 0.12) / 0.1, 0, 1), 1.5)[..., None]
    tarnish, grime = tarnish * metal, grime * metal
    dull = col.mean(2, keepdims=True) * np.array([0.95, 0.8, 0.55])
    col = col * (1 - 0.6 * tarnish) + dull * 0.6 * tarnish
    col *= (1 - 0.18 * tarnish) * (1 - 0.4 * grime)
    townnet.write(os.path.join(out, 'brass_albedo.png'), col)
    arm = townnet.read(os.path.join(out, 'brass_arm.png'))
    arm[..., 0] *= 1 - 0.25 * grime[..., 0]
    arm[..., 1] = np.clip(arm[..., 1] + 0.22 * tarnish[..., 0] + 0.15 * grime[..., 0], 0, 1)
    arm[..., 2] *= 1 - 0.15 * tarnish[..., 0] - 0.25 * grime[..., 0]
    townnet.write(os.path.join(out, 'brass_arm.png'), arm)


def hang(lamps_path, src, out, room_of, skip=()):
    """Each bare lamp's chandelier, in the landblock's frame, by the cell whose model draws it: {cell: [(positions,
    normals, uvs, triangles, material)]}. `room_of(x, y, z)` answers the cell and the vault's height over a lamp and
    the floor's under it, or None where the lamp hangs under no vault. Lamps in `skip` (cell, setup) get none."""
    parts, flames, rod_uv, top, before, after = model(src)
    textures(src, out)
    hung = defaultdict(list)
    count = 0
    for line in open(lamps_path):
        l = json.loads(line)
        if int(l['setup'], 16) not in BARE or (l['cell'], l['setup']) in skip:
            continue
        x, y, z = l['p']
        room = room_of(x, y, z)
        if room is None:
            continue
        cell, vault, floor = room
        foot = min(max((z - flames + vault - DROP - top) / 2, floor + HEAD_ROOM), vault - ROSE_D - top)
        at = np.array([x, y, foot])
        for p, n, u, f, m in parts + [rod(top, vault - foot - top, rod_uv) + ('brass',)]:
            hung[cell].append((p + at, n, u, f, m))
        count += 1
    print(f'{count} chandeliers, each {after} triangles (the asset {before}) and its rod', file=sys.stderr)
    return hung
