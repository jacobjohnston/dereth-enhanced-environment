# The black stone spires made anew as clusters of basalt columns (setups 0x020003BF to 0x020003C1, one
# graphics object each), keeping retail's key points: each column's six-sided outline and size, its
# place in the cluster, its height and the cluster's lean, read from the player's files, and retail's
# colour. Each column is a stack of drums split by cross-joints, every drum a little shifted and turned,
# its faces pushed in or out, its edges chipped unevenly and its corners spalled at the joints; its
# top is broken and uneven, its highest point at retail's height. Its base is closed and carried below
# retail's, which stood about 10 cm over its floor and left the tall spire's base open from below.
# A rough, crumbly face with chisel bands, cracks and gas holes is painted from code, so no retail vertex or
# pixel is kept.
# Needs Python with numpy, ImageMagick (`magick`), and pyreal-art (ART, else on the PATH) with End of
# Retail's files (DAT).
# basalt_spires.py <pack folder>
import json, os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quantise  # noqa: E402
import lean_pictures  # noqa: E402
from forges import hexc, noise, smooth, weather, write  # noqa: E402

TOOL = 'basalt_spires.py'
OUT = 'spires'
ART = os.environ.get('ART', 'pyreal-art')
DAT = os.environ.get('DAT', '')
# Each spire's setup, and what it holds.
SPIRES = {
    '0x020003BF': 'graphics object 0x01000FD3, four columns',
    '0x020003C0': 'graphics object 0x01000FCA, seven columns',
    '0x020003C1': 'graphics object 0x01000FD5, nine columns',
}
# Retail's spire picture averages this colour; the basalt keeps its hue at this share of its
# brightness, which is how dark retail's spires draw.
RETAIL, SHADE = '#1f2122', 0.65
# How far below retail's base each column goes (metres), the gap left between columns, a cross-joint's
# depth and half its height, and a drum's least and most height.
BELOW, GAP, JOINT, LIP = 0.10, 0.006, 0.018, 0.012
DRUM = (0.4, 0.9)
# How much of its colour a column's underside keeps.
UNDER = 0.4
# Metres a side picture's repeat covers, across and up; a top picture's.
SIDE, TOP = 2.0, 0.8


# --- Key points ---------------------------------------------------------------------------------

def mesh(gfx):
    out = subprocess.run([ART, 'mesh', gfx] + (['--dat-dir', DAT] if DAT else []), capture_output=True, text=True, check=True)
    m = json.loads(out.stdout)
    return np.array([[c[0] for c in s['corners'][i:i + 3]] for s in m for i in range(0, len(s['corners']), 3)])


def columns(gfx):
    """Retail's columns: the hexagon's half width and half depth, the lean per metre up, and each
    column's foot (its middle at retail's base) and height."""
    T = mesh(gfx)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n /= np.linalg.norm(n, axis=1)[:, None]
    level = np.abs(n[:, 2]) > 0.99
    # The lean: the commonest run of the sides' upright edges.
    runs = {}
    for t in T[~level]:
        for a, b in zip(t, np.roll(t, -1, 0)):
            d = b - a
            if abs(d[2]) > 1e-3:
                k = tuple(np.round(d[:2] / d[2], 4))
                runs[k] = runs.get(k, 0) + 1
    lean = np.array(max(runs, key=runs.get))
    floor = T[level & (np.abs(T[:, :, 2]).max(1) < 1e-4)][:, :, :2]

    def on_base(p):
        """Whether a point lies on retail's base, within a millimetre."""
        a, b, c = floor[:, 0], floor[:, 1], floor[:, 2]
        cr = lambda u, v, q: (v[:, 0] - u[:, 0]) * (q[1] - u[:, 1]) - (v[:, 1] - u[:, 1]) * (q[0] - u[:, 0])
        s = np.stack([cr(a, b, p), cr(b, c, p), cr(c, a, p)], 1)
        return bool(((s >= -1e-3).all(1) | (s <= 1e-3).all(1)).any())
    tops = T[level & (n[:, 2] > 0) & (T[:, 0, 2] > 1e-3)]
    pts = {}
    for t in tops:
        for p in t:
            pts.setdefault(round(p[2], 3), set()).add(tuple(np.round(p[:2], 3)))
    # The hexagon's size from its widest and deepest points (a column's top is one hexagon).
    one = min(pts.values(), key=len)
    a = np.array(sorted(one))
    w, d = (a[:, 0].max() - a[:, 0].min()) / 2, (a[:, 1].max() - a[:, 1].min()) / 2
    corners = np.array([(w, 0), (w / 2, d), (-w / 2, d), (-w, 0), (-w / 2, -d), (w / 2, -d)])
    cols = []
    for z, s in pts.items():
        for p in s:
            for c in (np.array(p) - corners):
                if all(tuple(np.round(c + k, 3)) in s for k in corners) and not any(
                        np.allclose(c, q[0] + lean * z) and z == q[1] for q in cols):
                    foot = c - lean * z
                    assert all(on_base(foot + 0.99 * k) for k in corners), (gfx, foot)
                    cols.append((foot, z))
    cols = [(f, z) for i, (f, z) in enumerate(cols) if not any(np.allclose(f, g) and z == y for g, y in cols[:i])]
    return w, d, lean, cols


# --- Pictures -----------------------------------------------------------------------------------

def basalt_side(rng):
    """Dark basalt as a column's sides show it: a rough, crumbly face with a soft sheen on its raised
    stone, curved chisel bands, cracks, gas holes, dark mottling, a few pale specks and faint rust
    where water ran."""
    n, repeat = 1024, SIDE
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * repeat
    lumps = noise(rng, (n, n), 2.6, 2, 40)
    crumb = noise(rng, (n, n), 1.3, 20, 260)
    fine = noise(rng, (n, n), 1.0, 90, 500)
    pits = smooth((noise(rng, (n, n), 0.6, 80, 400) - 2.3) / 0.4)
    # Chisel bands: shallow ripples a few centimetres apart, bowed across the face.
    bow = 0.06 * np.cos(2 * np.pi * x / repeat * 4) + 0.02 * noise(rng, (n, n), 2.8, 1, 6)
    bands = np.sin(2 * np.pi * (y + bow) / 0.07) * smooth(noise(rng, (n, n), 2.4, 1, 6) * 0.6 + 0.3)
    # Cracks: the thin ridges of two stretched noises, kept where a third allows.
    crack = 0 * x
    for lo, hi in ((2, 30), (6, 60)):
        ridge = np.abs(noise(rng, (n, n), 2.2, lo, hi))
        crack = np.maximum(crack, smooth((0.07 - ridge) / 0.07) * smooth(noise(rng, (n, n), 2.0, 1, 5) + 0.2))
    H = 0.5 + 0.05 * bands + 0.08 * lumps + 0.12 * crumb + 0.03 * fine - 0.35 * pits - 0.45 * crack
    c = hexc('#222526') * (1 + 0.2 * lumps[..., None] + 0.12 * crumb[..., None])
    c = c + (hexc('#3d4141') - c) * np.clip(fine - 2.1, 0, 1)[..., None] * 0.35
    run = smooth(noise(rng, (n, n // 8), 2.4, 1, 6) * 0.5 - 0.4)
    c = c + (hexc('#2e2620') - c) * np.repeat(run, 8, 1)[..., None] * 0.4
    c = c * (1 - 0.5 * pits[..., None]) * (1 - 0.6 * crack[..., None])
    rough = np.clip(0.35 + 0.06 * fine - 0.06 * crumb + 0.5 * pits + 0.5 * crack, 0, 1)
    ao = np.clip(0.95 - 0.08 * np.clip(-crumb, 0, None) - 0.35 * pits - 0.45 * crack, 0, 1)
    m = dict(repeat=repeat, depth=0.035, albedo=c, H=H, rough=rough, metal=0 * H, ao=ao)
    return weather(rng, m, '#151617', dirt=0.22)


def basalt_top(rng):
    """A column's weathered top: the same rough basalt, a little paler, with cracks and gas holes."""
    n, repeat = 512, TOP
    lumps = noise(rng, (n, n), 2.6, 2, 24)
    crumb = noise(rng, (n, n), 1.3, 10, 120)
    fine = noise(rng, (n, n), 1.0, 50, 250)
    pits = smooth((noise(rng, (n, n), 0.6, 40, 200) - 2.3) / 0.4)
    ridge = np.abs(noise(rng, (n, n), 2.2, 2, 20))
    crack = smooth((0.07 - ridge) / 0.07) * smooth(noise(rng, (n, n), 2.0, 1, 4) + 0.2)
    H = 0.5 + 0.08 * lumps + 0.12 * crumb + 0.03 * fine - 0.35 * pits - 0.45 * crack
    c = hexc('#282b2c') * (1 + 0.2 * lumps[..., None] + 0.12 * crumb[..., None])
    c = c + (hexc('#44484a') - c) * np.clip(fine - 2.0, 0, 1)[..., None] * 0.35
    c = c * (1 - 0.5 * pits[..., None]) * (1 - 0.6 * crack[..., None])
    rough = np.clip(0.3 + 0.06 * fine - 0.06 * crumb + 0.5 * pits + 0.5 * crack, 0, 1)
    ao = np.clip(0.95 - 0.08 * np.clip(-crumb, 0, None) - 0.35 * pits - 0.45 * crack, 0, 1)
    m = dict(repeat=repeat, depth=0.02, albedo=c, H=H, rough=rough, metal=0 * H, ao=ao)
    return weather(rng, m, '#161718', dirt=0.25)


def matched(m, mean):
    """The picture's colour scaled so it averages `mean` as stored (sRGB)."""
    m['albedo'] = np.clip(m['albedo'] * (mean / m['albedo'].reshape(-1, 3).mean(0)), 0, 1)
    return m


def save(pack, name, m):
    """A picture's colour, normal, roughness (glTF's green) and occlusion files."""
    out = os.path.join(pack, OUT)
    H = m['H'].astype(np.float32)
    h, w = H.shape
    one = np.ones((h, w), np.float32)
    k = m['depth'] / (m['repeat'] / w)
    dx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / 2
    dy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / 2
    nx, ny = -dx * k, dy * k
    l = np.sqrt(nx * nx + ny * ny + 1)
    write(f'{out}/{name}_albedo.png', np.dstack([m['albedo'], one]))
    write(f'{out}/{name}_normal.png', np.dstack([nx / l / 2 + 0.5, ny / l / 2 + 0.5, 1 / l / 2 + 0.5, one]))
    write(f'{out}/{name}_mr.png', np.dstack([one, m['rough'], m['metal'], one]))
    ao = np.clip(m['ao'], 0, 1)
    write(f'{out}/{name}_ao.png', np.dstack([ao, ao, ao, one]))


# --- Shapes -------------------------------------------------------------------------------------

def inset(poly, d):
    """A convex outline (counter-clockwise) with each side moved `d` inward."""
    out = []
    for i in range(len(poly)):
        a, b, c = poly[i - 1], poly[i], poly[(i + 1) % len(poly)]
        n1 = np.array([(b - a)[1], -(b - a)[0]]); n1 /= np.linalg.norm(n1)
        n2 = np.array([(c - b)[1], -(c - b)[0]]); n2 /= np.linalg.norm(n2)
        m = n1 + n2
        out.append(b - m / np.dot(m, n1) * d)
    return np.array(out)


def chamfered(poly, e):
    """Each corner of the outline cut back along both its sides, by `e` (one for each corner)."""
    out = []
    for i in range(len(poly)):
        a, b, c = poly[i - 1], poly[i], poly[(i + 1) % len(poly)]
        out += [b + (a - b) / np.linalg.norm(a - b) * e[i], b + (c - b) / np.linalg.norm(c - b) * e[i]]
    return np.array(out)


class Mesh:
    def __init__(self):
        self.parts = {'side': [], 'top': [], 'base': []}

    def tri(self, mat, p, uv):
        self.parts[mat].append((np.array(p, float), np.array(uv, float)))


def column(mesh, rng, w, d, lean, foot, h):
    """One basalt column: drums up a leaning hexagon, split by chipped cross-joints, a broken top and a
    closed base."""
    hexagon = inset(np.array([(w, 0), (w / 2, d), (-w / 2, d), (-w, 0), (-w / 2, -d), (w / 2, -d)]), GAP)
    out = hexagon / np.linalg.norm(hexagon, axis=1)[:, None]
    # Where the cross-joints fall; the last drum keeps at least a quarter metre.
    cuts = [-BELOW]
    while cuts[-1] + DRUM[0] < h - 0.25:
        cuts.append(min(cuts[-1] + rng.uniform(*DRUM), h - 0.25))
    cuts.append(h)

    def drum():
        """One drum's own outline: shifted, turned, its corners pushed and chamfered unevenly."""
        t = rng.normal(0, 0.03)
        rot = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
        p = (hexagon + out * rng.uniform(-0.016, 0.016, (6, 1))) @ rot.T + rng.normal(0, 0.008, 2)
        return p, rng.uniform(0.008, 0.04, 6)

    def ring(shape, z, push=0.0, cut=None, extra=0.0):
        """A ring of the drum's outline at height z: pushed out (or in), corner `cut` chipped deeper."""
        p, e = shape
        e = e.copy()
        if cut is not None:
            e[cut] += extra
        r = chamfered(p + out * push, e)
        return np.c_[r + foot + lean * z, np.full(len(r), z)]

    rings = []
    drums = [drum() for _ in cuts[:-1]]
    for k, (z0, z1) in enumerate(zip(cuts, cuts[1:])):
        shape, top = drums[k], k == len(drums) - 1
        lo = z0 if k == 0 else z0 + LIP
        rings.append(ring(shape, lo))
        if z1 - z0 > 0.55:
            # A belly a little proud of its ends, now and then with one corner worn away along it.
            chip = rng.integers(6) if rng.random() < 0.7 else None
            rings.append(ring(shape, z0 + (z1 - z0) * rng.uniform(0.35, 0.65), rng.uniform(-0.004, 0.008), chip, rng.uniform(0.03, 0.08)))
        if top:
            break
        rings.append(ring(shape, z1 - LIP))
        # The joint: drawn in, a corner of it spalled now and then.
        both = (drums[k][0] + drums[k + 1][0]) / 2, np.maximum(drums[k][1], drums[k + 1][1])
        spall = rng.integers(6) if rng.random() < 0.65 else None
        rings.append(ring(both, z1, -JOINT, spall, rng.uniform(0.03, 0.07)))
    # The broken top: its corners at uneven heights, the highest at retail's height, and now and then
    # a chunk gone from one or two corners.
    drop = rng.uniform(0.0, 0.035, 6)
    if rng.random() < 0.5:
        c = rng.integers(6)
        drop[c] += rng.uniform(0.06, 0.13)
        if rng.random() < 0.5:
            drop[(c + 1) % 6] += rng.uniform(0.04, 0.1)
    drop -= drop.min()
    under = h - drop.max() - 0.03
    if under > rings[-1][0, 2] + 0.05:
        rings.append(ring(drums[-1], under))
    shape = drums[-1]
    edge = ring((shape[0], shape[1] + 0.01), h, -0.012)
    edge[:, 2] = h - np.repeat(drop, 2)
    rings.append(edge)
    # Picture coordinates: across by the way round the base outline, up by height.
    around = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(rings[0][:, :2], -1, 0) - rings[0][:, :2], axis=1))])
    u0, v0 = rng.uniform(0, SIDE, 2)
    k = len(around) - 1
    for lo, hi in zip(rings, rings[1:]):
        for i in range(k):
            j = (i + 1) % k
            q = [lo[i], lo[j], hi[j], hi[i]]
            us = [(u0 + around[n]) / SIDE for n in (i, i + 1, i + 1, i)]
            uv = [(u, -(p[2] + v0) / SIDE) for u, p in zip(us, q)]
            mesh.tri('side', [q[0], q[1], q[2]], [uv[0], uv[1], uv[2]])
            mesh.tri('side', [q[0], q[2], q[3]], [uv[0], uv[2], uv[3]])
    cap = rings[-1]
    mid = np.r_[cap[:, :2].mean(0), h - drop.mean() - rng.uniform(0.0, 0.01)]
    o = rng.uniform(0, TOP, 2)
    flat = lambda p: ((p[0] + o[0]) / TOP, -(p[1] + o[1]) / TOP)
    for i in range(k):
        a, b = cap[i], cap[(i + 1) % k]
        mesh.tri('top', [mid, a, b], [flat(mid), flat(a), flat(b)])
    base = rings[0]
    mid = np.r_[base[:, :2].mean(0), -BELOW]
    for i in range(k):
        a, b = base[i], base[(i + 1) % k]
        mesh.tri('base', [mid, b, a], [flat(mid), flat(b), flat(a)])


def write_gltf(path, mesh):
    name = os.path.splitext(os.path.basename(path))[0]
    chunks, views, acc, prims, materials, images = [], [], [], [], [], []
    offset = 0
    def add(data, **a):
        nonlocal offset
        b = data.tobytes()
        chunks.append(b + b'\0' * (-len(b) % 4))
        views.append({'buffer': 0, 'byteOffset': offset, 'byteLength': len(b)})
        offset += len(chunks[-1])
        acc.append({'bufferView': len(views) - 1, **a})
        return len(acc) - 1
    def image(uri):
        if uri not in images:
            images.append(uri)
        return images.index(uri)
    tris = 0
    for mat, ts in mesh.parts.items():
        P = np.concatenate([t[0] for t in ts]); U = np.concatenate([t[1] for t in ts])
        N = np.repeat([np.cross(t[0][1] - t[0][0], t[0][2] - t[0][0]) for t in ts], 3, axis=0)
        pos = (P[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        nor = (N[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        nor /= np.linalg.norm(nor, axis=1, keepdims=True) + 1e-12
        uv = U.astype(np.float32)
        f = np.arange(len(P), dtype=np.uint32)
        attributes = {
            'POSITION': add(pos, componentType=5126, count=len(P), type='VEC3', min=pos.min(0).tolist(), max=pos.max(0).tolist()),
            'NORMAL': add(nor, componentType=5126, count=len(P), type='VEC3'),
            'TEXCOORD_0': add(uv, componentType=5126, count=len(P), type='VEC2'),
        }
        indices = add(f, componentType=5125, count=int(f.size), type='SCALAR')
        # The underside is the top's stone, dark with grime as retail's undersides are.
        pic = 'basalt_top' if mat == 'base' else f'basalt_{mat}'
        prims.append({'attributes': attributes, 'indices': indices, 'material': len(materials)})
        materials.append({'name': pic, 'pbrMetallicRoughness': {
            'baseColorTexture': {'index': image(f'{pic}_albedo.png')},
            'metallicRoughnessTexture': {'index': image(f'{pic}_mr.png')},
            'metallicFactor': 1.0, 'roughnessFactor': 1.0,
            **({'baseColorFactor': [UNDER, UNDER, UNDER, 1.0]} if mat == 'base' else {})},
            'normalTexture': {'index': image(f'{pic}_normal.png')},
            'occlusionTexture': {'index': image(f'{pic}_ao.png')}})
        tris += len(P) // 3
    doc = {'asset': {'version': '2.0', 'generator': TOOL},
           'scenes': [{'nodes': [0]}], 'scene': 0, 'nodes': [{'mesh': 0}],
           'meshes': [{'primitives': prims}], 'materials': materials,
           'textures': [{'source': i} for i in range(len(images))],
           'images': [{'uri': u} for u in images],
           'buffers': [{'uri': f'{name}.bin', 'byteLength': offset}],
           'bufferViews': views, 'accessors': acc}
    open(os.path.join(os.path.dirname(path), f'{name}.bin'), 'wb').write(b''.join(chunks))
    open(path, 'w').write(json.dumps(doc, indent=1))
    quantise.quantise(path)  # the pack keeps every model quantised
    lean_pictures.lean(path)  # flat pictures as factors, occlusion in the metal-rough picture's red
    return tris


def manifest(pack):
    """The spires' [[model]] tables, replacing this script's earlier ones, before the first variant table."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    # A fingerprint pyreal-art filled in stays.
    kept = {id: re.search(r'\[\[model\]\]\nid = "' + id + r'"\n(fingerprint = "[^"]+"\n)?', t) for id in SPIRES}
    kept = {id: (k.group(1) or '') if k else '' for id, k in kept.items()}
    for id in SPIRES:
        t = re.sub(r'\[\[model\]\]\nid = "' + id + r'"\n.*?\n(?=\[\[(?!model\.lod))', '', t, flags=re.S)
    add = ''.join(f'''[[model]]
id = "{id}"
{kept[id]}foliage = false
wind = 0
trunk = false
author = "Generated by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

[[model.lod]]
file = "{OUT}/{id}.gltf"

''' for id in SPIRES)
    at = t.find('\n[[variant')
    t = t[:at + 1] + add + t[at + 1:] if at >= 0 else t.rstrip() + '\n\n' + add
    open(path, 'w').write(t)


if __name__ == '__main__':
    pack = sys.argv[1]
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    mean = hexc(RETAIL) * SHADE
    save(pack, 'basalt_side', matched(basalt_side(np.random.default_rng(1013)), mean))
    save(pack, 'basalt_top', matched(basalt_top(np.random.default_rng(1014)), mean * 1.12))
    for k, (gfx, what) in enumerate(SPIRES.items()):
        w, d, lean, cols = columns(gfx)
        cols.sort(key=lambda c: (c[1], c[0][0], c[0][1]))
        rng = np.random.default_rng(0xFD0 + k)
        m = Mesh()
        for foot, h in cols:
            column(m, rng, w, d, lean, foot, h)
        tris = write_gltf(os.path.join(pack, OUT, f'{gfx}.gltf'), m)
        print(f'{gfx} ({what}): {len(cols)} columns, heights {sorted(h for _, h in cols)}, '
              f'lean {lean.tolist()} a metre, {tris} triangles')
    manifest(pack)
