# The giant stone head of Aerfalle Keep (setup 0x020003B1, graphics object 0x0100286E) on retail's own mesh, its
# face modelled finer from a height map. Its face, side and back column pictures come from giant_head/gemini.webp,
# generated with Gemini: its colour, height and occlusion panels laid onto the head's picture layout, the colours
# matched to the game's. Its ear and the thin strip keep the head's own surfaces (and the pack's materials for them).
# Every one of retail's points stays where it is, so the head keeps its outline; the face's edges are split where
# the height map most differs from the flat triangles, and only the new points are pushed out. Within the
# developer's limit of 1,250 triangles.
# Needs Python with numpy and scipy, ImageMagick (`magick`), and pyreal-art (ART, else on the PATH) with End of
# Retail's files (DAT).
# giant_head.py <pack folder>
import json, os, re, subprocess, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import lean_pictures

TOOL = 'giant_head.py'
OUT = 'giant_head'
IDS = ['0x020003B1', '0x0100286E']
LIMIT, BUDGET = 1250, 1200
ART = os.environ.get('ART', 'pyreal-art')
DAT = os.environ.get('DAT', '')
# Metres the face's height map moves a point, a unit of its height.
AMP = 0.7
# Retail's surfaces by their index in the mesh, and the head's own surfaces kept for the ear and the strip.
SURF = {0x0800042D: 'face', 0x0800042E: 'rock', 0x0800042F: 'strip', 0x08000430: 'column', 0x08000431: 'ear'}
RETAIL = {'strip': '0x0800042F', 'ear': '0x08000431'}
# Gemini's sheet: its colour, height and occlusion panels (x, y), each 998 by 520.
PANELS = {'alb': (0, 42), 'hgt': (1002, 42), 'ao': (1002, 605)}
# Where each picture of the head lies in a panel (x, y, width, height), fitted once to the head's pictures.
PLACE = {'face': (3.216, 2.532, 437.464, 513.295), 'rock': (447.250, 3.402, 359.092, 513.761),
         'column': (790.733, 0.245, 203.733, 517.139)}
SIZE = {'face': (1024, 1024), 'rock': (1024, 1024), 'column': (512, 1024)}
# The game's colours: each channel's 2, 10, 50, 90 and 98% texels in the picture each stands for.
MATCH = {
    'face': [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.451, 0.38, 0.208], [0.839, 0.824, 0.647], [0.937, 0.937, 0.776]],
    'rock': [[0.063, 0.031, 0.0], [0.063, 0.055, 0.031], [0.549, 0.498, 0.353], [0.776, 0.745, 0.58], [0.839, 0.796, 0.678]],
    'column': [[0.259, 0.204, 0.11], [0.482, 0.38, 0.224], [0.627, 0.596, 0.416], [0.776, 0.745, 0.549], [0.871, 0.843, 0.647]],
}


def load(p):
    w, h = map(int, subprocess.run(['magick', 'identify', '-format', '%w %h', p], capture_output=True, text=True, check=True).stdout.split())
    out = subprocess.run(['magick', p, '-depth', '8', 'rgb:-'], capture_output=True, check=True).stdout
    return np.frombuffer(out, np.uint8).reshape(h, w, 3).astype(float) / 255


# --- The pictures --------------------------------------------------------------------------------

def pictures():
    """Each picture's colour, height and occlusion laid out as the head's own, Gemini's dark surround filled from the
    nearest stone, the column's top fifth (where Gemini drew a rock) taken from the stone below its dark band."""
    sheet = load(os.path.join(HERE, 'giant_head', 'gemini.webp'))
    P = {k: sheet[y:y + 520, x:x + 998] for k, (x, y) in PANELS.items()}
    bg = ndimage.binary_opening(P['alb'].max(-1) < 0.16, iterations=2)
    idx = ndimage.distance_transform_edt(bg, return_distances=False, return_indices=True)
    P = {k: p[idx[0], idx[1]] for k, p in P.items()}
    out = {}
    for name, (x, y, w, h) in PLACE.items():
        W, H = SIZE[name]
        vv, uu = np.mgrid[0:H, 0:W] + 0.5
        v, u = vv / H, uu / W
        if name == 'column':
            v = np.where(v < 0.215, v + 0.235, v)
        out[name] = {k: np.stack([ndimage.map_coordinates(p[..., c], [y + v * h - 0.5, x + u * w - 0.5], order=3, mode='nearest')
                                  for c in range(3)], -1) for k, p in P.items()}
        a, t = out[name]['alb'], np.array(MATCH[name])
        for c in range(3):
            a[..., c] = np.interp(a[..., c], np.percentile(a[..., c], [2, 10, 50, 90, 98]), t[:, c])
    return out


# --- The mesh ------------------------------------------------------------------------------------

def retail():
    out = subprocess.run([ART, 'mesh', IDS[0]] + (['--dat-dir', DAT] if DAT else []), capture_output=True, text=True, check=True)
    tris = {}
    for s in json.loads(out.stdout):
        c = s['corners']
        tris.setdefault(SURF[s['surface']], []).extend(
            [[(np.array(k[0]), np.array(k[1]), np.array(k[2])) for k in c[i:i + 3]] for i in range(0, len(c), 3)])
    return tris


def texel_metres(tris, width):
    """Metres a texel of a surface's picture covers, from its triangles' sizes in the model and in the picture."""
    r = []
    for t in tris:
        P = np.array([c[0] for c in t]); U = np.array([c[2] for c in t])
        a3 = np.linalg.norm(np.cross(P[1] - P[0], P[2] - P[0])) / 2
        d1, d2 = U[1] - U[0], U[2] - U[0]
        a2 = abs(d1[0] * d2[1] - d1[1] * d2[0]) / 2
        if a2 > 1e-6:
            r.append(np.sqrt(a3 / a2))
    return float(np.median(r)) / width


def edges_of(T):
    E = {}
    for ti, t in enumerate(T):
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            E.setdefault(frozenset((a, b)), []).append(ti)
    return E


def head(tris, hgt):
    """Retail's head, its face refined to BUDGET triangles in all: returns the face's points, normals, picture places
    and triangles, and the other surfaces' triangles (split where they meet the face's)."""
    # The face's height with its cracks closed (they are the picture's to draw) and its broad shape taken out.
    shape = ndimage.grey_closing(hgt, size=(11, 11))
    D = ndimage.gaussian_filter(shape, 2.5) - ndimage.gaussian_filter(shape, 50)
    Hh, Hw = D.shape

    def Dat(uv):
        uv = np.atleast_2d(uv)
        return ndimage.map_coordinates(D, [uv[:, 1] * Hh - 0.5, uv[:, 0] * Hw - 0.5], order=1, mode='nearest')

    # Each point: base place and normal on retail's surface, picture place, and the height laid flat across retail's
    # triangle there (a point keeps retail's place where its height is that).
    V, key = [], {}

    def vid(P, N, U):
        k = (tuple(np.round(P, 4)), tuple(np.round(U, 4)))
        if k not in key:
            key[k] = len(V)
            V.append([P, N, U, float(Dat(U)[0])])
        return key[k]
    T = [tuple(vid(*c) for c in t) for t in tris['face']]
    T = [t for t in T if len(set(t)) == 3]  # retail's face has a triangle that repeats a point
    OTHER = {n: [list(t) for t in ts] for n, ts in tris.items() if n != 'face'}
    BW = np.array([(a, b, 1 - a - b) for a in np.linspace(0.08, 0.84, 6) for b in np.linspace(0.08, 0.84, 6) if a + b < 0.95])

    def resid(i):
        return float(Dat(V[i][2])[0]) - V[i][3]

    def err(t):
        U = np.array([V[i][2] for i in t]); L = np.array([V[i][3] for i in t]); R = np.array([resid(i) for i in t])
        d = Dat(BW @ U) - BW @ L - BW @ R
        P = np.array([V[i][0] for i in t])
        e = max(np.linalg.norm(P[0] - P[1]), np.linalg.norm(P[1] - P[2]), np.linalg.norm(P[2] - P[0]))
        return float(np.sqrt((d * d).mean()) * AMP * e)

    def split_other(Pa, Pb):
        # The other surfaces' triangles along the edge Pa-Pb split too, so the seam stays closed.
        for ts in OTHER.values():
            for ti in range(len(ts) - 1, -1, -1):
                tr = ts[ti]
                ia = [i for i in range(3) if np.linalg.norm(tr[i][0] - Pa) < 1e-4]
                ib = [i for i in range(3) if np.linalg.norm(tr[i][0] - Pb) < 1e-4]
                if not ia or not ib:
                    continue
                i, j = ia[0], ib[0]
                nm = tr[i][1] + tr[j][1]
                cm = ((tr[i][0] + tr[j][0]) / 2, nm / np.linalg.norm(nm), (tr[i][2] + tr[j][2]) / 2)
                r = next(r for r in range(3) if {r, (r + 1) % 3} == {i, j})
                x, y, z = tr[r], tr[(r + 1) % 3], tr[(r + 2) % 3]
                ts[ti] = [x, cm, z]
                ts.append([cm, y, z])

    E = edges_of(T)
    errs = [err(t) for t in T]
    while len(T) + sum(len(ts) for ts in OTHER.values()) + 2 <= BUDGET:
        for ti in np.argsort(errs)[::-1][:40]:
            t = T[ti]
            a, b = max(((t[0], t[1]), (t[1], t[2]), (t[2], t[0])), key=lambda e: np.linalg.norm(V[e[0]][0] - V[e[1]][0]))
            if np.linalg.norm(V[a][0] - V[b][0]) < 0.05:
                errs[ti] = 0.0
                continue
            Pa, Na, Ua, La = V[a]; Pb, Nb, Ub, Lb = V[b]
            m, Um = len(V), (Ua + Ub) / 2
            rim = len(E[frozenset((a, b))]) == 1
            # A point on the face's rim stays on retail's edge.
            V.append([(Pa + Pb) / 2, (Na + Nb) / np.linalg.norm(Na + Nb), Um, float(Dat(Um)[0]) if rim else (La + Lb) / 2])
            if rim:
                split_other(Pa, Pb)
            for tj in E[frozenset((a, b))]:
                x, y, z = T[tj]
                for _ in range(3):
                    if {x, y} == {a, b}:
                        break
                    x, y, z = y, z, x
                T[tj] = (x, m, z)
                T.append((m, y, z)); errs.append(0.0)
            E = edges_of(T)
            for tj in set(E.get(frozenset((a, m)), []) + E.get(frozenset((m, b)), [])):
                errs[tj] = err(T[tj])
            break
        else:
            break

    pos = np.array([v[0] + v[1] * AMP * resid(i) for i, v in enumerate(V)])
    nor = np.zeros_like(pos)
    for t in T:
        n = np.cross(pos[t[1]] - pos[t[0]], pos[t[2]] - pos[t[0]])
        for i in t:
            nor[i] += n
    ln = np.linalg.norm(nor, axis=1, keepdims=True)
    nor = np.where(ln > 1e-9, nor / np.maximum(ln, 1e-9), np.array([v[1] for v in V]))
    # The face's rim keeps retail's normals, so it meets the rest of the head as before.
    for e, ts in edges_of(T).items():
        if len(ts) == 1:
            for i in e:
                nor[i] = V[i][1]
    return pos, nor, np.array([v[2] for v in V]), T, OTHER


def manifest(pack):
    """The head's [[model]] tables before the first variant table, replacing this script's earlier ones; a
    fingerprint already given is kept (pyreal-art fingerprint writes them)."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    add = ''
    for i in IDS:
        m = re.search(r'\[\[model\]\]\nid = "' + i + r'"\n(fingerprint = "[^"]*"\n)?', t)
        prints = m.group(1) if m and m.group(1) else ''
        t = re.sub(r'\[\[model\]\]\nid = "' + i + r'"\n.*?\n(?=\[\[(?!model\.lod))', '', t, flags=re.S)
        add += f'''[[model]]
id = "{i}"
{prints}draws_on = "any"
author = "Generated with Gemini; modelled by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

[[model.lod]]
file = "{OUT}/0x020003B1.gltf"

'''
    at = t.find('\n[[variant')
    open(path, 'w').write(t[:at + 1] + add + t[at + 1:])


if __name__ == '__main__':
    pack = sys.argv[1]
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    tris = retail()
    pics = pictures()
    F.TOOL, F.OUT = TOOL, OUT
    MATERIALS = {}
    for name, p in pics.items():
        w = p['alb'].shape[1]
        h = p['hgt'].mean(-1)
        # The normal map carries the fine carving and the cracks, its broad shape taken out (the mesh has that).
        fine = ndimage.gaussian_filter(h, 0.8) - ndimage.gaussian_filter(h, 24)
        F.save(pack, name, dict(repeat=texel_metres(tris[name], w) * w, depth=0.06, albedo=np.clip(p['alb'], 0, 1), H=fine,
                                rough=np.full(h.shape, 0.88), metal=np.zeros(h.shape), ao=0.35 + 0.65 * p['ao'].mean(-1)))
        MATERIALS[name] = dict(picture=name, repeat=None)
    for name in RETAIL:
        MATERIALS[name] = dict(picture='face', repeat=None)
    F.MATERIALS = MATERIALS
    pos, nor, uv, T, OTHER = head(tris, pics['face']['hgt'].mean(-1))
    mesh = F.Mesh()
    for t in T:
        mesh.add('face', pos[list(t)], nor[list(t)], uv[list(t)])
    for name in ('rock', 'column', 'strip', 'ear'):
        for t in OTHER[name]:
            mesh.add(name, np.array([c[0] for c in t]), np.array([c[1] for c in t]), np.array([c[2] for c in t]))
    path = os.path.join(pack, OUT, '0x020003B1.gltf')
    count = F.write_gltf(path, mesh, weld=True, final=False)
    if count > LIMIT:
        sys.exit(f'giant head: {count} triangles, over {LIMIT}')
    # The ear and the strip drawn with the head's own surfaces.
    doc = json.load(open(path))
    for m in doc['materials']:
        if m['name'] in RETAIL:
            n = m['name']
            m.clear()
            m.update({'name': n, 'extras': {'retail_surface_id': RETAIL[n]}})
    open(path, 'w').write(json.dumps(doc, indent=1))
    lean_pictures.lean(path)  # flat pictures as factors, occlusion in the metal-rough picture's red
    print('giant head', count, 'triangles', f'(at most {LIMIT})')
    manifest(pack)
