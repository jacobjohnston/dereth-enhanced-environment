# Aerfalle Keep's mossy sandstone spire (setup 0x02000397, graphics object 0x01000F3C) on retail's shape, drawn with
# the game's own surfaces (and the pack's materials for them): its pillar cut once finer and its sharp edges worn a
# little, as stone eroded over time, its foot where it stood; and the hood on its head sculpted anew from retail's key
# points as one closed shell of stone 3 cm thick, the game's own face kept inside it. Within the developer's limit
# of 920 triangles (about 500 of them the head's: "we don't have that many of these").
# Needs Python with numpy, and pyreal-art (ART, else on the PATH) with End of Retail's files (DAT).
# sandstone_spire.py <pack folder>
import json, os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F

TOOL = 'sandstone_spire.py'
OUT = 'sandstone_spire'
IDS = ['0x02000397', '0x01000F3C']
LIMIT = 920
ART = os.environ.get('ART', 'pyreal-art')
DAT = os.environ.get('DAT', '')
# Retail's surfaces: the grass-blade stone (inside the column's notch), the plain stone, the moss shelf and the moss
# band under its rim.
SURFACES = {0x080001F5: 'notch', 0x080001F6: 'stone', 0x080001F7: 'moss', 0x080001F8: 'band'}
INDEX = {'stone': 0, 'moss': 1, 'band': 2, 'notch': 3}  # their places on the spire, the same in every era
# Metres one repeat of the stone's picture covers on retail's pillar.
REPEAT = 1.14


def retail():
    out = subprocess.run([ART, 'mesh', IDS[0]] + (['--dat-dir', DAT] if DAT else []), capture_output=True, text=True, check=True)
    tris = []
    for s in json.loads(out.stdout):
        c = s['corners']
        tris += [(SURFACES[s['surface']], [(np.array(k[0]), np.array(k[1]), np.array(k[2])) for k in c[i:i + 3]])
                 for i in range(0, len(c), 3)]
    return tris


def in_head(P, mat):
    """Whether a retail face is the hood's: its stone standing within the head's footprint and reaching above the
    shelf, down to the skirt under its chin. Its face (the band and notch stone inside it) stays."""
    P = np.asarray(P)
    return (mat == 'stone' and (np.abs(P[:, 0]) < 0.2).all() and (P[:, 1] > -0.36).all() and (P[:, 1] < 0.16).all()
            and P[:, 2].max() > 2.2)


key = lambda p: tuple(np.round(p, 4))


def smooth_normals(faces, limit=0.5):
    """Each corner's normal the mean of the faces round its place that turn less than 60 degrees from its own."""
    fn = [F.newell(np.array(P)) for _, P, _ in faces]
    fn = [n / (np.linalg.norm(n) + 1e-12) for n in fn]
    at = {}
    for fi, (_, P, _) in enumerate(faces):
        for p in P:
            at.setdefault(key(p), []).append(fi)
    out = []
    for fi, (_, P, _) in enumerate(faces):
        N = []
        for p in P:
            n = np.sum([fn[j] for j in at[key(p)] if np.dot(fn[j], fn[fi]) > limit], 0)
            N.append(n / np.linalg.norm(n))
        out.append(N)
    return out


# --- The pillar ----------------------------------------------------------------------------------------------------

def pillar(tris):
    """Retail's pillar without its head, each triangle cut into four and its points drawn a little towards their
    neighbours once: its sharp edges worn, its foot, the shelf's rim round the head and the points where retail's mesh
    meets itself unevenly kept, and the shelf under the head held still."""
    fine = []
    for mat, t in tris:
        P = [c[0] for c in t]; U = [c[2] for c in t]
        if in_head(P, mat):
            continue
        m = [((P[a] + P[b]) / 2, (U[a] + U[b]) / 2) for a, b in ((0, 1), (1, 2), (2, 0))]
        c = [(P[k], U[k]) for k in range(3)]
        fine += [(mat, q) for q in ((c[0], m[0], m[2]), (m[0], c[1], m[1]), (m[2], m[1], c[2]), (m[0], m[1], m[2]))]
    nb, edges = {}, {}
    for _, q in fine:
        for a in range(3):
            for b in range(3):
                if a != b:
                    nb.setdefault(key(q[a][0]), set()).add(key(q[b][0]))
        for a, b in ((0, 1), (1, 2), (2, 0)):
            e = frozenset((key(q[a][0]), key(q[b][0])))
            edges[e] = edges.get(e, 0) + 1
    fixed = {k for e, n in edges.items() if n != 2 for k in e}
    pos = {}
    for k in nb:
        p = np.array(k)
        near_head = p[2] > 2.12 and abs(p[0]) < 0.3 and -0.42 < p[1] < 0.2
        if p[2] < 0.02 or k in fixed or near_head:
            pos[k] = p
        else:
            pos[k] = p + 0.3 * (np.mean([np.array(j) for j in nb[k]], 0) - p)
    return [(mat, [pos[key(p)] for p, _ in q], [u for _, u in q]) for mat, q in fine]


# --- The hood ------------------------------------------------------------------------------------------------------

# Retail's hood by its key points: its peak; its slices across from one front edge round the back to the other,
# at its hem (on the shelf) and at the opening's upper corners; and its brim, the opening's top edge between them.
PEAK = (0.003, -0.084, 2.838)
LOW = [(-0.085, -0.338), (-0.15, -0.21), (-0.18, -0.082), (-0.131, 0.04), (0.003, 0.141), (0.148, 0.04),
       (0.186, -0.082), (0.15, -0.21), (0.092, -0.338)]
HIGH = [(-0.12, -0.314), (-0.139, -0.2), (-0.135, -0.09), (-0.1, 0.0), (0.003, 0.03), (0.1, 0.0), (0.135, -0.09),
        (0.139, -0.2), (0.126, -0.314)]
BRIM = [(-0.07, -0.322, 2.64), (0.003, -0.327, 2.656), (0.07, -0.322, 2.64)]
# The heights of the body's slices, from the hem (under the shelf, so the hood grows out of it) to the corners.
SLICES = [2.2, 2.31, 2.42, 2.52, 2.604]
# Points across each slice, rings in the crown, and the hood's thickness.
ACROSS, CROWN, THICK = 13, 3, 0.03


def consistent(faces):
    """The faces wound one way round the whole piece: from the first, each neighbour turned so their shared edge runs
    opposite ways."""
    key = lambda p: tuple(np.round(p, 5))
    edges = {}
    for fi, (_, P) in enumerate(faces):
        for a in range(len(P)):
            edges.setdefault(frozenset((key(P[a]), key(P[(a + 1) % len(P)]))), []).append(fi)
    runs = lambda P: {(key(P[a]), key(P[(a + 1) % len(P)])) for a in range(len(P))}
    done, todo = {0}, [0]
    while todo:
        fi = todo.pop()
        for a, b in runs(faces[fi][1]):
            for fj in edges[frozenset((a, b))]:
                if fj in done:
                    continue
                if (a, b) in runs(faces[fj][1]):
                    faces[fj] = (faces[fj][0], faces[fj][1][::-1])
                done.add(fj)
                todo.append(fj)
    return faces


def hood():
    """The hood sculpted from retail's key points and given THICK of stone. Its body: slices across from one front
    edge round the back to the other, from the hem to the opening's upper corners, swelling at the sides between
    retail's low and high slices. Its crown: a cap over the top slice and the brim, in rings to the peak. Its inside
    THICK in towards its middle line, the two joined all round the hem, the front edges and the brim."""
    T = np.array(PEAK)
    axis = lambda z: np.array([0.0, T[1] + 0.06 * (T[2] - z) / (T[2] - SLICES[0]), z])
    def slice_at(z):
        f = (z - SLICES[0]) / (SLICES[-1] - SLICES[0])
        keys = [(np.array(a) * (1 - f) + np.array(b) * f) for a, b in zip(LOW, HIGH)]
        # A little fuller half way up, as retail's sides are.
        c = axis(z)[:2]
        keys = [c + (k - c) * (1 + 0.08 * np.sin(np.pi * f)) for k in keys]
        pts = open_curve(keys, ACROSS)
        return np.column_stack([pts, np.full(len(pts), z)])
    body = [slice_at(z) for z in SLICES]
    # The crown's edge: the top slice round the back, then the brim from right to left.
    edge = np.vstack([body[-1], np.array(BRIM)[::-1]])
    rings = []
    for k in range(1, CROWN + 1):
        r = 1 - k / (CROWN + 1)
        ring = []
        for p in edge:
            half = (T + p) / 2
            c = axis(half[2])
            mid = c + (half - c) * np.array([1.12, 1.12, 1.0])
            ring.append(T * 2 * (r - 0.5) * (r - 1) - mid * 4 * r * (r - 1) + p * 2 * r * (r - 0.5))
        rings.append(np.array(ring))
    def inward(p):
        c = axis(p[2])
        d = p - c
        d[2] = 0
        return p - d / max(np.linalg.norm(d), 1e-6) * THICK
    faces = []
    def shell(layer, top):
        for i in range(len(SLICES) - 1):
            a, b = layer(body[i]), layer(body[i + 1])
            for j in range(ACROSS - 1):
                faces.append(('stone', [a[j], a[j + 1], b[j + 1], b[j]]))
        e, n = layer(edge), len(edge)
        prev = e
        for ring in rings:
            cur = layer(ring)
            for j in range(n):
                faces.append(('stone', [prev[j], prev[(j + 1) % n], cur[(j + 1) % n], cur[j]]))
            prev = cur
        for j in range(n):
            faces.append(('stone', [prev[j], prev[(j + 1) % n], top]))
    same = lambda P: [np.array(p) for p in P]
    shell(same, T)
    shell(lambda P: [inward(np.array(p)) for p in P], T - np.array([0.0, 0.0, THICK * 1.5]))
    # The rim: the hem, the front edges and the brim, outside joined to inside.
    hem = body[0]
    border = [hem[j] for j in range(ACROSS)]
    border += [body[i][-1] for i in range(1, len(SLICES))]
    border += [np.array(p) for p in BRIM[::-1]]
    border += [body[i][0] for i in range(len(SLICES) - 1, 0, -1)]
    for j in range(len(border)):
        a, b = border[j], border[(j + 1) % len(border)]
        faces.append(('stone', [a, b, inward(b), inward(a)]))
    faces = consistent(faces)
    P = np.array(faces[0][1])
    if np.dot(F.newell(P), P.mean(0) - axis(P.mean(0)[2])) < 0:
        faces = [(m, q[::-1]) for m, q in faces]
    return faces


def open_curve(keys, n):
    """n points along an open curve through `keys` (Catmull-Rom, its ends held), spread evenly between the keys."""
    K = np.asarray(keys, float)
    m = len(K)
    out = []
    for j in range(n):
        u = j * (m - 1) / (n - 1)
        i = min(int(u), m - 2)
        f = u - i
        p0, p1, p2, p3 = K[max(i - 1, 0)], K[i], K[i + 1], K[min(i + 2, m - 1)]
        out.append(0.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3))
    return np.array(out)


# --- The model -----------------------------------------------------------------------------------------------------

def uv_of(P, mat):
    """Picture places for new faces: the stone's picture at the game's own scale, laid from whichever side the face
    looks most towards."""
    n = np.abs(F.newell(np.array(P)))
    i = int(np.argmax(n))
    a, b = [k for k in range(3) if k != i]
    return [(p[a] / REPEAT, -p[b] / REPEAT) for p in P]


def manifest(pack, prints):
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    add = ''
    for i in IDS:
        m = re.search(r'\[\[model\]\]\nid = "' + i + r'"\n(fingerprint = "[^"]*"\n)?', t)
        fp = m.group(1) if m and m.group(1) else prints
        t = re.sub(r'\[\[model\]\]\nid = "' + i + r'"\n.*?\n(?=\[\[(?!model\.lod))', '', t, flags=re.S)
        add += f'''[[model]]
id = "{i}"
{fp}draws_on = "any"
author = "Generated by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

[[model.lod]]
file = "{OUT}/spire.gltf"

'''
    at_ = t.find('\n[[variant')
    open(path, 'w').write(t[:at_ + 1] + add + t[at_ + 1:])


if __name__ == '__main__':
    pack = sys.argv[1]
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    F.TOOL, F.OUT = TOOL, OUT
    F.MATERIALS = {m: dict(picture=m, repeat=None) for m in SURFACES.values()}
    tris = retail()
    faces = pillar(tris)
    for mat, q in hood():
        faces.append((mat, q, uv_of(q, mat)))
    normals = smooth_normals(faces)
    mesh = F.Mesh()
    for (mat, P, U), N in zip(faces, normals):
        P, N, U = np.array(P), np.array(N), np.array(U)
        if len(P) == 4:
            P, N, U = P[[0, 1, 2, 0, 2, 3]], N[[0, 1, 2, 0, 2, 3]], U[[0, 1, 2, 0, 2, 3]]
        mesh.add(mat, P, N, U)
    path = os.path.join(pack, OUT, 'spire.gltf')
    count = F.write_gltf(path, mesh, weld=True, final=False)
    if count > LIMIT:
        sys.exit(f'spire: {count} triangles, over {LIMIT}')
    # Every part drawn with the game's own surface for it.
    doc = json.load(open(path))
    for m in doc['materials']:
        name = m['name']
        m.clear()
        m.update({'name': name, 'extras': {'retail_surface': INDEX[name]}})
    doc['textures'], doc['images'] = [], []
    doc.pop('samplers', None)
    open(path, 'w').write(json.dumps(doc, indent=1))
    print('spire', count, 'triangles', f'(at most {LIMIT})')
    manifest(pack, sys.argv[2] if len(sys.argv) > 2 else '')
