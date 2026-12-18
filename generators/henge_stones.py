# The standing stones of the stone rings (setups 0x02000374 and 0x02000375, one graphics object each) made
# anew: retail's footprint, taper, sloping top and height kept from its eight corners, the top edges and
# corners worn round as rain wears them, the upright edges softened, and a weathered stone painted from
# code at its true size, so the picture is never stretched. No retail vertex or pixel is kept.
# Needs Python with numpy, ImageMagick (`magick`), and pyreal-art (ART, else on the PATH) with End of
# Retail's files (DAT).
# henge_stones.py <pack folder>
import json, os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quantise  # noqa: E402
import lean_pictures  # noqa: E402
from forges import hexc, noise, smooth, write, welded  # noqa: E402

TOOL = 'henge_stones.py'
OUT = 'henge'
ART = os.environ.get('ART', 'pyreal-art')
DAT = os.environ.get('DAT', '')
STONES = {'0x02000374': 'the tall stone', '0x02000375': 'the short stone'}
# Retail's stone picture averages this colour (sRGB); the new stone keeps it.
RETAIL = '#483d2d'
# The top edges' rounding as a share of the top's narrower side and how much it varies from corner to corner,
# the upright edges' rounding (metres), the steps round each upright edge and over each top edge (1 and 2
# keep both stones within 5x retail's triangles: 46 each), and how far below retail's base the sides go.
ROUND, UNEVEN, UPRIGHT, BELOW = 0.22, 0.25, 0.07, 0.15
CORNER, BANDS = 1, 2
# Metres a side picture's repeat covers, and a top picture's.
SIDE, TOP = 1.6, 0.8


# --- Pictures -----------------------------------------------------------------------------------

def stretched(rng, n, beta, lo, hi, along):
    """Repeating noise drawn out `along` times down the picture (its features run up the stone)."""
    fy, fx = np.meshgrid(np.fft.fftfreq(n) * n * along, np.fft.fftfreq(n) * n, indexing='ij')
    r = np.hypot(fy, fx)
    amp = np.where((r >= lo) & (r <= hi), 1 / np.maximum(r, 1) ** (beta / 2), 0)
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * amp).real
    return ((a - a.mean()) / (a.std() + 1e-9)).astype(np.float32)


def stone(rng, n, repeat, lichen, runs):
    """Weathered sandstone: broad swells, shallow hollows dissolved by rain, a sandy grain with pale and
    dark specks, thin fissures, rain runnels and their darker stains (`runs`), and crusts of lichen."""
    k = repeat / SIDE
    swell = noise(rng, (n, n), 2.8, 1, 5 * k)
    knob = noise(rng, (n, n), 2.2, 5 * k, 40 * k)
    mottle = noise(rng, (n, n), 2.2, 3 * k, 24 * k)
    hollow = smooth((noise(rng, (n, n), 1.8, 6 * k, 30 * k) + 0.5 * knob - 1.3) / 0.9)
    crumb = noise(rng, (n, n), 1.4, 30 * k, 200 * k)
    grain = noise(rng, (n, n), 0.6, 160 * k, 512)
    pock = smooth((noise(rng, (n, n), 1.0, 90 * k, 400 * k) - 2.3) / 0.35)
    patch = noise(rng, (n, n), 2.6, 1, 8 * k)
    # Fissures: a few long, nearly straight cracks running up the stone.
    ridge = np.abs(stretched(rng, n, 2.4, 1, 10 * k, 6.0))
    fissure = (0.3 + 0.7 * runs) * smooth((0.035 - ridge) / 0.035) * smooth(noise(rng, (n, n), 2.2, 1, 4 * k) * 0.9 - 0.6)
    # Runnels: shallow grooves rain has cut down the face, and the narrow stains it leaves.
    run = np.abs(stretched(rng, n, 1.6, 8 * k, 70 * k, 14.0))
    runnel = runs * smooth((0.22 - run) / 0.22) * smooth(noise(rng, (n, n), 2.4, 1, 6 * k) * 0.7)
    stain = runs * smooth(stretched(rng, n, 2.0, 4 * k, 40 * k, 14.0) * 0.7 - 0.2)
    # Lichen: crusty rosettes in clusters, a little proud of the stone.
    grow = smooth((noise(rng, (n, n), 2.2, 3 * k, 40 * k) + 0.6 * patch - (2.0 - lichen)) / 0.3)
    crust = grow * smooth(noise(rng, (n, n), 1.2, 40 * k, 200 * k) * 0.4 + 0.8)
    H = (0.5 + 0.16 * swell + 0.09 * knob - 0.12 * hollow + 0.05 * crumb + 0.025 * grain - 0.10 * pock
         - 0.07 * runnel - 0.25 * fissure + 0.04 * crust)
    dark = smooth(noise(rng, (n, n), 2.4, 2 * k, 12 * k) * 0.7)
    c = hexc('#594530') * (1 + 0.12 * swell + 0.09 * mottle + 0.05 * crumb)[..., None]
    c = c + (hexc('#5a5246') - c) * smooth(patch * 0.6 - 0.1)[..., None] * 0.3           # greyer patches
    c = c * (1 - 0.28 * dark)[..., None]                                                 # weathered dark
    c = c + (hexc('#8c7c62') - c) * np.clip(grain - 1.9, 0, 1)[..., None] * 0.5          # pale quartz specks
    c = c * (1 - 0.45 * np.clip(-grain - 2.0, 0, 1))[..., None]                           # dark specks
    c = c * (1 - 0.15 * hollow - 0.35 * pock - 0.5 * fissure - 0.1 * runnel)[..., None]
    c = c + (hexc('#2b2219') - c) * (0.4 * stain)[..., None]                             # rain stains
    tint = hexc('#878370') + (hexc('#9a8250') - hexc('#878370')) * smooth(patch * 0.8 + 0.5)[..., None]
    c = c + (tint - c) * (0.4 * crust)[..., None]
    rough = np.clip(0.86 + 0.04 * crumb - 0.12 * stain + 0.04 * hollow + 0.08 * crust, 0, 1)
    ao = np.clip(1 - 0.12 * hollow - 0.3 * pock - 0.5 * fissure - 0.08 * runnel - 0.05 * np.clip(-knob, 0, None), 0, 1)
    H = (H - H.min()) / (H.max() - H.min())
    return dict(repeat=repeat, depth=0.03, albedo=c, H=H, rough=rough, ao=ao)


def matched(m, mean):
    """The picture's colour scaled so it averages `mean` as stored (sRGB)."""
    m['albedo'] = np.clip(m['albedo'] * (mean / m['albedo'].reshape(-1, 3).mean(0)), 0, 1)
    return m


def save(pack, name, m):
    """A picture's colour, normal, roughness (glTF's green), occlusion and height files."""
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
    write(f'{out}/{name}_mr.png', np.dstack([one, m['rough'], 0 * one, one]))
    ao = np.clip(m['ao'], 0, 1)
    write(f'{out}/{name}_ao.png', np.dstack([ao, ao, ao, one]))
    write(f'{out}/{name}_height.png', np.dstack([H, H, H, one]))


# --- Shape --------------------------------------------------------------------------------------

def corners(gfx):
    """Retail's four base corners (counter-clockwise from above) and the four top corners above them."""
    out = subprocess.run([ART, 'mesh', gfx] + (['--dat-dir', DAT] if DAT else []), capture_output=True, text=True, check=True)
    P = np.unique(np.round([c[0] for s in json.loads(out.stdout) for c in s['corners']], 5), axis=0)
    base, top = P[np.abs(P[:, 2]) < 1e-4], P[P[:, 2] > 1e-3]
    assert len(base) == 4 and len(top) == 4, (gfx, P)
    mid = base.mean(0)
    base = base[np.argsort(np.arctan2(base[:, 1] - mid[1], base[:, 0] - mid[0]))]
    top = np.array([top[np.argmax([np.dot((t - mid)[:2], (b - mid)[:2]) / np.linalg.norm((t - mid)[:2]) for t in top])] for b in base])
    return base, top


def unit(v):
    return v / np.linalg.norm(v)


def slerp(a, b, s):
    w = np.arccos(np.clip(np.dot(a, b), -1, 1))
    return a if w < 1e-6 else (np.sin((1 - s) * w) * a + np.sin(s * w) * b) / np.sin(w)


def stone_mesh(base, top, rng):
    """The stone's triangles by material, each as (points, normals, picture places): retail's block with
    every edge rounded, the upright edges by UPRIGHT in CORNER steps and the top edges by about a fifth of
    the top's width in BANDS steps, the top corners rounded as a ball's. Each point lies at the rounding's
    distance from a core corner along its normal, so the shading runs smoothly over every edge."""
    up = unit(np.cross(top[1] - top[0], top[3] - top[0]) + np.cross(top[3] - top[2], top[1] - top[2]))
    N = [unit(np.cross(base[(i + 1) % 4] - base[i], top[i] - base[i]) + np.cross(top[(i + 1) % 4] - top[i], top[(i + 1) % 4] - base[(i + 1) % 4])) for i in range(4)]
    IN = [unit(np.cross(up, top[(i + 1) % 4] - top[i])) for i in range(4)]
    narrow = min(np.linalg.norm(top[1] - top[0]), np.linalg.norm(top[2] - top[1]))
    rt = ROUND * narrow * (1 + UNEVEN * rng.uniform(-1, 1, 4))
    rv = UPRIGHT

    def core(i):
        """Corner i's core point under the top: in from both sides by rv and down by its top rounding."""
        f, g = i, (i - 1) % 4
        return top[i] + rv * (IN[f] + IN[g]) / (1 + np.dot(IN[f], IN[g])) - rt[i] * up

    def around(i):
        """The ways out round corner i, from the side before it to its own side."""
        return [unit(slerp(N[(i - 1) % 4], N[i], s / CORNER)) for s in range(CORNER + 1)]

    def ring(phi):
        """Points and normals round the stone at profile angle phi (0 on the sides, pi/2 on the top)."""
        out = []
        for i in range(4):
            c = core(i)
            for h in around(i):
                p = c + rv * np.cos(phi) * h + rt[i] * np.sin(phi) * up
                out.append((p, unit(rt[i] * np.cos(phi) * h + rv * np.sin(phi) * up), i))
        return out

    def ground():
        """The side ring carried down each upright edge, parallel to retail's, to below the ground."""
        out = []
        for p, n, i in ring(0.0):
            e = base[i] - top[i]
            out.append((p + e * (p[2] + BELOW) / -e[2], n, i))
        return out

    PHI = np.linspace(0, np.pi / 2, BANDS + 1)
    rings = [ground()] + [ring(phi) for phi in PHI[:-1]]
    arc = (rv + rt) / 2  # the rounding's length per radian, near enough, at each corner
    M = 4 * (CORNER + 1)
    side_z = [p[2] for p, _, _ in rings[1]]
    up_by = lambda k, j: rings[0][j][0][2] if k == 0 else side_z[j] + arc[rings[k][j][2]] * PHI[k - 1]

    def across(k):
        """Ring k's way round to each point (and the first again), and where corners 0 to 3 have their middles."""
        pts = [p for p, _, _ in rings[k]] + [rings[k][0][0]]
        s = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])])])
        mids = [np.interp(i * (CORNER + 1) + CORNER / 2, np.arange(M + 1), s) for i in range(4)]
        return s, mids

    def seg_u(k, j):
        """The picture's across place at segment j's two ends on ring k. Sides 0 and 1 run from corner 1's
        middle, sides 2 and 3 from corner 3's, so the joins sit in the middles of corners 0 and 2."""
        s, m = across(k)
        a, b = s[j], s[j + 1]
        mid = (a + b) / 2
        if m[0] <= mid < m[2]:
            return a - m[1], b - m[1]
        if mid < m[0]:
            a, b = a + s[M], b + s[M]
        return a - m[3] + SIDE / 3, b - m[3] + SIDE / 3

    tris = {'side': [], 'top': []}
    vert = lambda k, j, u: (rings[k][j][0], rings[k][j][1], (u / SIDE, -up_by(k, j) / SIDE))
    for k in range(len(rings) - 1):
        for j in range(M):
            j1 = (j + 1) % M
            u0, u1 = seg_u(k, j)
            w0, w1 = seg_u(k + 1, j)
            a, b, c, d = vert(k, j, u0), vert(k, j1, u1), vert(k + 1, j1, w1), vert(k + 1, j, w0)
            tris['side'] += [tuple(zip(a, b, c)), tuple(zip(a, c, d))]
    # The last band, onto the top: each corner's points close to one.
    k = len(rings) - 1
    cap = [core(i) + rt[i] * up for i in range(4)]
    for j in range(M):
        j1 = (j + 1) % M
        i, i1 = rings[k][j][2], rings[k][j1][2]
        u0, u1 = seg_u(k, j)
        a, b = vert(k, j, u0), vert(k, j1, u1)
        top_v = lambda i, u: (cap[i], up, (u / SIDE, -(side_z[i * (CORNER + 1)] + arc[i] * np.pi / 2) / SIDE))
        if i == i1:
            tris['side'].append(tuple(zip(a, b, top_v(i, (u0 + u1) / 2))))
        else:
            c, d = top_v(i1, u1), top_v(i, u0)
            tris['side'] += [tuple(zip(a, b, c)), tuple(zip(a, c, d))]
    o = rng.uniform(0, TOP, 2)
    C = [(p, up, ((p[0] + o[0]) / TOP, -(p[1] + o[1]) / TOP)) for p in cap]
    tris['top'] += [tuple(zip(C[0], C[1], C[2])), tuple(zip(C[0], C[2], C[3]))]
    return tris, rt


def write_gltf(path, tris):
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
    count = 0
    for mat, ts in tris.items():
        P = np.array([p for t in ts for p in t[0]], float)
        N = np.array([n for t in ts for n in t[1]], float)
        T = np.array([uv for t in ts for uv in t[2]], float)
        pos = (P[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        nor = (N[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        pos, nor, uv, f = welded(pos, nor, T.astype(np.float32))
        pic = f'henge_{mat}'
        prims.append({'attributes': {
            'POSITION': add(pos, componentType=5126, count=len(pos), type='VEC3', min=pos.min(0).tolist(), max=pos.max(0).tolist()),
            'NORMAL': add(nor, componentType=5126, count=len(pos), type='VEC3'),
            'TEXCOORD_0': add(uv, componentType=5126, count=len(pos), type='VEC2')},
            'indices': add(f, componentType=5125, count=int(f.size), type='SCALAR'), 'material': len(materials)})
        materials.append({'name': pic, 'pbrMetallicRoughness': {
            'baseColorTexture': {'index': image(f'{pic}_albedo.png')},
            'metallicRoughnessTexture': {'index': image(f'{pic}_mr.png')},
            'metallicFactor': 1.0, 'roughnessFactor': 1.0},
            'normalTexture': {'index': image(f'{pic}_normal.png')},
            'occlusionTexture': {'index': image(f'{pic}_ao.png')},
            'extras': {'height': {'index': image(f'{pic}_height.png')}}})
        count += int(f.size) // 3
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
    return count


def manifest(pack):
    """The stones' [[model]] tables, replacing this script's earlier ones, before the first variant table;
    a fingerprint pyreal-art filled in stays."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    kept = {id: re.search(r'\[\[model\]\]\nid = "' + id + r'"\n(fingerprint = "[^"]+"\n)?', t) for id in STONES}
    kept = {id: (k.group(1) or '') if k else '' for id, k in kept.items()}
    for id in STONES:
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

''' for id in STONES)
    at = t.find('\n[[variant')
    t = t[:at + 1] + add + t[at + 1:] if at >= 0 else t.rstrip() + '\n\n' + add
    open(path, 'w').write(t)


if __name__ == '__main__':
    pack = sys.argv[1]
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    mean = hexc(RETAIL)
    save(pack, 'henge_side', matched(stone(np.random.default_rng(3741), 1024, SIDE, lichen=0.15, runs=1.0), mean * 0.85))
    save(pack, 'henge_top', matched(stone(np.random.default_rng(3742), 512, TOP, lichen=0.6, runs=0.0), mean * 0.92))
    for k, (gfx, what) in enumerate(STONES.items()):
        base, top = corners(gfx)
        tris, r = stone_mesh(base, top, np.random.default_rng(0x374 + k))
        n = write_gltf(os.path.join(pack, OUT, f'{gfx}.gltf'), tris)
        print(f'{gfx} ({what}): base {np.ptp(base[:, 0]):.2f} x {np.ptp(base[:, 1]):.2f} m, top {top[:, 2].min():.2f}-'
              f'{top[:, 2].max():.2f} m, rounding {np.round(r, 3).tolist()} m, {n} triangles')
    manifest(pack)
