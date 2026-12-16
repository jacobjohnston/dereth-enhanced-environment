# The Town Network's fountain (setup 0x02000AA3) as AlejandroCossi's "Outdoor two-tier stone fountain"
# (Sketchfab, CC-BY-4.0, generated with Rodin Gen-1), a [[variant.local]] for landblock 0x0007 alone: the model
# turned into the setup's frame and scaled to stand inside retail's octagon (the game still stops you at retail's),
# its two bowls and its cup hollowed a little to hold water, the water laid in each at retail's kind of still water
# (`extras.pool`), and a spout at each dark notch of its upper bowl and its cup (`extras.fountain`), where Pyreal
# throws a stream into the water below. Its pictures are the model's own.
# Its triangles are cut first in Blender (fountain_y_decimate.py, 34,638 to about 12,100).
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
# fountain_y.py <pack folder> <the model's glTF folder (scene.gltf, scene.bin, textures/), as fountain_y_decimate.py
# leaves it>
import json, os, re, shutil, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quantise  # noqa: E402
import lean_pictures  # noqa: E402

ID = '0x02000AA3'
OUT = 'fountain'
BLOCKS = ['0x0007']
CREDIT = ('author = "AlejandroCossi (Outdoor two-tier stone fountain, sketchfab.com/3d-models/'
          'ef997f4900bf40c2a81445fd18056f8d, made with Rodin Gen-1); water and spouts by fountain_y.py"\n'
          'tool = "fountain_y.py"\nlicense = "CC-BY-4.0"\n')
# Retail's size: the model's widest lobes (at 45 and 135 degrees) brought to retail's rim, 1.407 m out at the
# octagon's corners (the developer: roughly the old one's size).
REACH = 1.407
# The model's near-white stone darkened to retail's grey: its pictures' mean brightness (linear) brought to retail's
# 0x05002760's, 0.124 against 0.406.
STONE = 0.31


def load(folder):
    """The model's positions (the setup's axes: height up), normals, uvs and triangles."""
    d = json.load(open(os.path.join(folder, 'scene.gltf')))
    b = open(os.path.join(folder, d['buffers'][0]['uri']), 'rb').read()

    def acc(i):
        a = d['accessors'][i]
        v = d['bufferViews'][a['bufferView']]
        n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a['componentType']]
        x = np.frombuffer(b, dt, a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0))
        return x.reshape(-1, n) if n > 1 else x

    prim = d['meshes'][0]['primitives'][0]
    node = d['nodes'][0]
    if 'rotation' in node:
        x, y, z, w = node['rotation']
        m = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    else:
        m = np.array(node.get('matrix', np.eye(4).ravel()), float).reshape(4, 4).T[:3, :3]
    to_setup = lambda v: np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
    P = to_setup((m @ acc(prim['attributes']['POSITION']).astype(float).T).T)
    N = to_setup((m @ acc(prim['attributes']['NORMAL']).astype(float).T).T)
    UV = acc(prim['attributes']['TEXCOORD_0']).astype(float)
    I = acc(prim['indices']).astype(np.int64).reshape(-1, 3)
    return P, N, UV, I


def fitted(P):
    """The model scaled so its widest reach is REACH, its foot at the floor."""
    s = REACH / np.hypot(P[:, 0], P[:, 1]).max()
    Q = P * s
    Q[:, 2] -= Q[:, 2].min()
    return Q, s


def write(pack, folder, P, N, UV, I, water, fountain):
    """The model as glTF beside its pictures, its stone and its water (a second primitive), the setup's
    axes turned back to glTF's."""
    out = os.path.join(pack, OUT)
    os.makedirs(out, exist_ok=True)
    for name in ('material_0_baseColor.png', 'material_0_metallicRoughness.png', 'material_0_normal.png'):
        shutil.copyfile(os.path.join(folder, 'textures', name), os.path.join(out, 'y_' + name.split('_', 2)[2]))
    to_gltf = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1).astype(np.float32)
    chunks, views, accs = [], [], []
    def add(data, **a):
        b = data.tobytes()
        off = sum(len(c) for c in chunks)
        chunks.append(b + b'\0' * (-len(b) % 4))
        views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(b)})
        accs.append({'bufferView': len(views) - 1, **a})
        return len(accs) - 1
    prims = []
    for (v, n, uv, idx), mat in ((( P, N, UV, I), 0), (water, 1)):
        if len(idx) == 0:
            continue
        pos, nor = to_gltf(v), to_gltf(n)
        prims.append({'attributes': {
            'POSITION': add(pos, componentType=5126, count=len(pos), type='VEC3', min=pos.min(0).tolist(), max=pos.max(0).tolist()),
            'NORMAL': add(nor, componentType=5126, count=len(nor), type='VEC3'),
            'TEXCOORD_0': add(uv.astype(np.float32), componentType=5126, count=len(uv), type='VEC2')},
            'indices': add(idx.astype(np.uint32).ravel(), componentType=5125, count=int(idx.size), type='SCALAR'),
            'material': mat})
    doc = {'asset': {'version': '2.0', 'generator': 'fountain_y.py'},
           'extras': {'fountain': fountain},
           'scenes': [{'nodes': [0]}], 'scene': 0, 'nodes': [{'mesh': 0}], 'meshes': [{'primitives': prims}],
           'materials': [
               {'name': 'stone', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicRoughnessTexture': {'index': 1},
                                                         'metallicFactor': 1.0, 'roughnessFactor': 1.0, 'baseColorFactor': [STONE, STONE, STONE, 1.0]},
                'normalTexture': {'index': 2}},
               {'name': 'water', 'extras': {'pool': True}, 'alphaMode': 'BLEND',
                'pbrMetallicRoughness': {'baseColorTexture': {'index': 3}, 'baseColorFactor': [1.0, 1.0, 1.0, 0.75],
                                         'metallicFactor': 0.0, 'roughnessFactor': 0.05}}],
           'textures': [{'source': i} for i in range(4)],
           'images': [{'uri': u} for u in ('y_baseColor.png', 'y_metallicRoughness.png', 'y_normal.png', 'water_albedo.png')],
           'buffers': [{'uri': f'{ID}.bin', 'byteLength': sum(len(c) for c in chunks)}],
           'bufferViews': views, 'accessors': accs}
    open(os.path.join(out, f'{ID}.bin'), 'wb').write(b''.join(chunks))
    open(os.path.join(out, f'{ID}.gltf'), 'w').write(json.dumps(doc, indent=1))
    quantise.quantise(os.path.join(out, f'{ID}.gltf'))  # the pack keeps every model quantised
    lean_pictures.lean(os.path.join(out, f'{ID}.gltf'))  # flat pictures as factors, occlusion in the metal-rough picture's red
    return len(I) + len(water[3])


def manifest(pack):
    """The fountain's [[variant.local]] at the manifest's end, replacing any earlier one of its id."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    t = re.sub(r'\[\[variant\.local\]\]\nid = "' + ID + r'"\n.*?(?=\n\[\[(?!variant\.local\.lod)|\Z)', '', t, flags=re.S)
    blocks = ', '.join(f'"{b}"' for b in BLOCKS)
    t = t.rstrip('\n') + f'\n\n[[variant.local]]\nid = "{ID}"\nblocks = [{blocks}]\n{CREDIT}\n[[variant.local.lod]]\nfile = "{OUT}/{ID}.gltf"\n'
    open(path, 'w').write(t)


def water_picture(rng):
    """Still water seen down into: aqua, with soft light caught in ripples, painted in code."""
    import forges as F
    n = 512
    rip = F.smooth(F.noise(rng, (n, n), 1.6, 3, 24) * 0.35 + 0.35)
    cloud = F.smooth(F.noise(rng, (n, n), 2.6, 1, 6) * 0.4 + 0.5)
    c = F.hexc('#1b5763') * (0.85 + 0.3 * cloud[..., None]) + F.hexc('#5cb6bd') * 0.3 * rip[..., None]
    H = 0.5 + 0.2 * rip
    return dict(repeat=1.4, depth=0.002, albedo=np.clip(c, 0, 1), H=H, rough=0.05 + 0 * H, metal=0 * H, ao=np.ones_like(H))


def unique_faces(P, I):
    """The triangles less any that lie on another (one plane, over each other): the model's own doubled faces,
    which flicker."""
    from scipy.spatial import cKDTree
    T = P[I]
    c = T.mean(1)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    def inside(p, t):
        v0, v1, v2 = t[2] - t[0], t[1] - t[0], p - t[0]
        d00, d01, d02, d11, d12 = v0 @ v0, v0 @ v1, v0 @ v2, v1 @ v1, v1 @ v2
        den = d00 * d11 - d01 * d01
        if abs(den) < 1e-18:
            return False
        u, v = (d11 * d02 - d01 * d12) / den, (d00 * d12 - d01 * d02) / den
        return u > 1e-4 and v > 1e-4 and u + v < 1 - 1e-4
    keep = np.ones(len(I), bool)
    for i, j in cKDTree(c).query_pairs(0.08):
        if keep[i] and keep[j] and abs(abs(n[i] @ n[j]) - 1) < 1e-3 and abs(n[i] @ (c[j] - c[i])) < 0.001 \
                and (inside(c[j], T[i]) or inside(c[i], T[j])):
            keep[j] = False
    return I[keep]


def picture(path):
    """A picture's pixels, 0 to 1, rows from its top."""
    import subprocess
    w, h = map(int, subprocess.run(['magick', 'identify', '-format', '%w %h', path], capture_output=True, text=True, check=True).stdout.split())
    raw = subprocess.run(['magick', path, '-depth', '8', 'rgb:-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3).astype(np.float32) / 255


def surface(P, I, r0, r1, z0, z1, up=0.8):
    """The triangles facing up with their middles between radii r0..r1 and heights z0..z1."""
    T = P[I]
    c = T.mean(1)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    r = np.hypot(c[:, 0], c[:, 1])
    return np.where((n[:, 2] > up) & (r >= r0) & (r < r1) & (c[:, 2] >= z0) & (c[:, 2] < z1))[0]


def hollow(P, I, r_in, r_out, z0, z1, depth):
    """A bowl's level top between radii r_in..r_out sunk `depth`, easing to nothing at both edges, so it holds
    water; returns the sunk vertices."""
    r = np.hypot(P[:, 0], P[:, 1])
    tops = np.unique(I[surface(P, I, r_in, r_out, z0, z1)])
    tops = tops[(r[tops] > r_in) & (r[tops] < r_out) & (P[tops, 2] >= z0) & (P[tops, 2] < z1)]
    edge = np.minimum(r[tops] - r_in, r_out - r[tops]) / (0.25 * (r_out - r_in))
    P[tops, 2] -= depth * np.clip(edge, 0, 1) ** 0.6
    return tops


def sheet(P, I, faces, z):
    """Water laid over `faces` at height z: their own outline, so it fills the basin's shape."""
    used, inv = np.unique(I[faces], return_inverse=True)
    v = P[used].copy()
    v[:, 2] = z
    n = np.tile([0.0, 0.0, 1.0], (len(v), 1))
    uv = v[:, :2] / 1.4
    return v, n, uv, inv.reshape(-1, 3)


def notches(P, UV, I, colour, r0, r1, z0, z1, count):
    """The dark notches along a rim between radii r0..r1 and heights z0..z1: the `count` darkest places round it,
    each where its own dark run is darkest, with where it stands (on the rim's edge) and the way out."""
    r = np.hypot(P[:, 0], P[:, 1])
    on = np.where((r >= r0) & (r < r1) & (P[:, 2] >= z0) & (P[:, 2] < z1))[0]
    h, w, _ = colour.shape
    px = np.clip((UV[on, 0] * w).astype(int), 0, w - 1)
    py = np.clip((UV[on, 1] * h).astype(int), 0, h - 1)
    dark = 1 - colour[py, px].mean(1)
    ang = np.arctan2(P[on, 1], P[on, 0])
    bins = 360
    k = ((ang + np.pi) / (2 * np.pi) * bins).astype(int) % bins
    score = np.zeros(bins)
    np.maximum.at(score, k, dark)
    # Smooth round the rim, then take the darkest peaks at least a notch's width apart.
    sm = np.convolve(np.concatenate([score[-3:], score, score[:3]]), np.ones(7) / 7, 'valid')
    picks = []
    for i in np.argsort(-sm):
        if all(min(abs(i - j), bins - abs(i - j)) > bins / count * 0.6 for j in picks):
            picks.append(i)
        if len(picks) == count:
            break
    out = []
    for i in sorted(picks):
        a = (i + 0.5) / bins * 2 * np.pi - np.pi
        near = on[np.abs(((ang - a + np.pi) % (2 * np.pi)) - np.pi) < np.pi / bins * 3]
        top = P[near, 2].max() if len(near) else z1
        edge = r[near].max() if len(near) else r1
        out.append((a, edge, top))
    return out


def phase(P, UV, colour, r0, r1, z0, z1, count):
    """Where round a rim of `count` evenly spaced dark notches the first one stands, radians: the phase of the
    rim's darkness at that many turns."""
    r = np.hypot(P[:, 0], P[:, 1])
    on = np.where((r >= r0) & (r < r1) & (P[:, 2] >= z0) & (P[:, 2] < z1))[0]
    h, w, _ = colour.shape
    dark = 1 - colour[np.clip((UV[on, 1] * h).astype(int), 0, h - 1), np.clip((UV[on, 0] * w).astype(int), 0, w - 1)].mean(1)
    a = np.arctan2(P[on, 1], P[on, 0])
    return float(np.angle(np.sum((dark - dark.mean()) * np.exp(1j * count * a)))) / count


def rim_height(P, r0, r1, a, z0, z1):
    """The rim's top near angle `a` between radii r0..r1."""
    r = np.hypot(P[:, 0], P[:, 1])
    ang = np.arctan2(P[:, 1], P[:, 0])
    near = (r >= r0) & (r < r1) & (np.abs((ang - a + np.pi) % (2 * np.pi) - np.pi) < 0.06) & (P[:, 2] >= z0) & (P[:, 2] < z1)
    return float(P[near, 2].max()) if near.any() else z1


# The basins in metres at the scale these were measured at (MEASURED; scaled with the model): each its rim (radii in and out, the height window round its top), its water a little
# under the rim, how deep its top is sunk to hold the water, and its spouts (how many, how fast they throw).
MEASURED = 1.276
LOWER = dict(floor=(0.55, 1.3, 0.13, 0.21), water=0.23)
UPPER = dict(top=(0.15, 0.6, 1.2, 1.26), sink=0.05, water=1.236, rim=(0.6, 0.72, 1.1, 1.3), spouts=20, speed=0.5)
# The cup's two dark spouts on its lip, either side of +y (the developer's picture).
CUP = dict(top=(0.07, 0.19, 1.62, 1.68), sink=0.02, water=1.648, rim=(0.17, 0.24, 1.6, 1.7), at=(np.radians(62), np.radians(121)), speed=0.4)


def scaled(b, k):
    """A basin's measurements at the model's scale (k times MEASURED's)."""
    out = {}
    for key, v in b.items():
        if key in ('spouts', 'at'):
            out[key] = v
        elif isinstance(v, tuple):
            out[key] = tuple(x * k for x in v)
        else:
            out[key] = v * k
    return out


def build(P, N, UV, I, colour, s):
    """The model's bowls hollowed, its water laid, and its spouts and basins for Pyreal."""
    sk = s / MEASURED
    LOWER, UPPER, CUP = (scaled(b, sk) for b in (globals()['LOWER'], globals()['UPPER'], globals()['CUP']))
    for b in (UPPER, CUP):
        hollow(P, I, b['top'][0], b['top'][1], b['top'][2], b['top'][3], b['sink'])
    sheets = []
    lo = LOWER['floor']
    sheets.append(sheet(P, I, surface(P, I, lo[0], lo[1], lo[2], lo[3]), LOWER['water']))
    for b in (UPPER, CUP):
        t = b['top']
        f = surface(P, I, t[0] * 0.6, t[1], t[2] - b['sink'] - 0.01, b['water'] - 0.004, up=0.5)
        f = f[(P[I[f]][:, :, 2] < b['water'] - 0.003).all(1)]
        sheets.append(sheet(P, I, f, b['water']))
    base = 0
    parts = []
    for v, n, uv, idx in sheets:
        parts.append((v, n, uv, idx + base))
        base += len(v)
    water = tuple(np.concatenate([p[k] for p in parts]) for k in range(4))
    spouts = []
    ph = phase(P, UV, colour, *UPPER['rim'], UPPER['spouts'])
    for k in range(UPPER['spouts']):
        a = ph + k * 2 * np.pi / UPPER['spouts']
        r0, r1, z0, z1 = UPPER['rim']
        z = rim_height(P, r0, r1, a, z0, z1)
        spouts.append((a, UPPER['rim'][0] + 0.07 * sk, z - 0.01 * sk, UPPER['speed']))
    for a in CUP['at']:
        r0, r1, z0, z1 = CUP['rim']
        spouts.append((a, r0 + 0.04 * sk, rim_height(P, r0, r1, a, z0, z1) - 0.03 * sk, CUP['speed']))
    # glTF's axes: x, height, -y.
    out = [[round(r * np.cos(a), 4), round(z, 4), round(-r * np.sin(a), 4),
            round(sp * np.cos(a), 3), 0.05, round(-sp * np.sin(a), 3)] for a, r, z, sp in spouts]
    pools = [[-1.15 * sk, -1.15 * sk, 1.15 * sk, 1.15 * sk, LOWER['water']], [-0.62 * sk, -0.62 * sk, 0.62 * sk, 0.62 * sk, UPPER['water']],
             [-0.2 * sk, -0.2 * sk, 0.2 * sk, 0.2 * sk, CUP['water']]]
    # The streams lean toward the water's aqua (linear red, green, blue).
    return water, {'spouts': out, 'pools': pools, 'tint': [0.45, 0.85, 0.88]}


if __name__ == '__main__':
    pack, folder = sys.argv[1], sys.argv[2]
    P, N, UV, I = load(folder)
    P, s = fitted(P)
    I = unique_faces(P, I)
    colour = picture(os.path.join(folder, 'textures', 'material_0_baseColor.png'))
    water, fountain = build(P, N, UV, I, colour, s)
    # Hollowing can lay two faces on one another too.
    I = unique_faces(P, I)
    # The water's picture, painted as fountain.py paints its own.
    import forges as F
    F.OUT = OUT
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    F.save(pack, 'water', water_picture(np.random.default_rng(2731)))
    print(ID, 'fountain', write(pack, folder, P, N, UV, I, water, fountain), 'triangles, scale', round(s, 3),
          len(fountain['spouts']), 'spouts')
    manifest(pack)
