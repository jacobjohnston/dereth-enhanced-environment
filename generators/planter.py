# planter.py <pack folder> [--install]: makes the Town Network hub's raised centre a planter.
# A low mound of soil runs round the dais's edge under its sixteen topiary trees, and a shallow bed of low flowering
# plants grows in it; the slate walk round the fountain stays clear. One model in cell 0x00070144's own frame, added
# over the retail dais by a [[variant.cell]] that hides nothing; the dais still stops the player. Soil and plants are
# painted here from noise and shapes alone.
import json, os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quantise  # noqa: E402
import lean_pictures  # noqa: E402
import townnet

TOOL = 'planter.py'
CELL, ENV, SHAPE = '0x00070144', '0x0D000065', 0
OUT = 'cells/0007'
NAME = '0144-planter'
# The dais (0x020018C5 at the cell's origin): its slate top's height and apothem, then its brick coping falling 1 cm
# to the rim's outer edge; its octagon's corners at 22.5 degrees.
TOP, EDGE, RIM, FALL = 0.42, 4.39, 4.63, 0.01
# The soil ring's inner and outer apothems, how high its edges and crown stand over the slate, and its rings across.
INNER, OUTER = 3.45, 4.58
LIP, CROWN = 0.006, 0.05
ACROSS = [0.0, 0.5, 1.0]
# The topiary trees' trunks, in the cell's frame (the cell's statics, 0x02001967 at z 0.35).
TREES = [(-1.73, -4.23), (-4.16, -1.89), (-4.28, 1.62), (-1.69, 4.30), (1.74, 4.35), (3.09, 3.05), (4.32, -1.74),
         (1.90, -4.21), (-4.25, -0.05), (-2.97, -3.04), (0.11, -4.25), (3.05, -2.97), (4.33, 0.12), (0.08, 4.37),
         (-3.00, 2.98), (4.33, 1.89)]
# Plants: how far apart clumps stand, how wide and tall they grow, and how near a trunk one may root.
SPACING, WIDE, TALL, TRUNK = 0.27, (0.15, 0.22), (0.15, 0.26), 0.22
# Within this of a trunk a clump stays under the topiary's lowest leaves, no taller than LOW.
NEAR, LOW = 0.32, 0.12
# Cards a clump leans out round its root, and whether one lies over them.
SIDES, LYING = 2, True
# Soil picture: metres it repeats over, texels.
SOIL_M, SOIL_PX = 1.5, 1024
# Plant sprites: kinds (leaf green, bloom colour, bloom centre), sprite texels.
KINDS = [((0.16, 0.27, 0.10), (0.52, 0.34, 0.72), (0.95, 0.85, 0.40)),   # violet
         ((0.14, 0.25, 0.11), (0.80, 0.79, 0.74), (0.90, 0.75, 0.25)),   # white
         ((0.18, 0.28, 0.09), (0.88, 0.66, 0.22), (0.50, 0.28, 0.08)),   # marigold yellow
         ((0.13, 0.23, 0.10), (0.66, 0.12, 0.14), (0.25, 0.10, 0.06))]   # deep red
SPRITE = 256

def octagon(a):
    """The eight corners of an octagon of apothem a, as the dais lies."""
    r = a / np.cos(np.pi / 8)
    t = np.pi / 8 + np.arange(8) * np.pi / 4
    return np.stack([r * np.cos(t), r * np.sin(t)], 1)

def apothem(p):
    """How far point p lies out from the centre across the octagon's nearest side."""
    t = np.arange(8) * np.pi / 4
    return np.max(p[..., :1] * np.cos(t) + p[..., 1:2] * np.sin(t), axis=-1)

def mound(s):
    """The soil's height s of the way across the ring, over the slate and the coping beyond it."""
    a = INNER + (OUTER - INNER) * np.clip(s, 0, 1)
    under = TOP - FALL * np.clip((a - EDGE) / (RIM - EDGE), 0, 1)
    return under + LIP + (CROWN - LIP) * np.sin(np.pi * np.clip(s, 0, 1)) ** 0.7

def soil():
    v, uv, f = [], [], []
    rings = [octagon(INNER + (OUTER - INNER) * s) for s in ACROSS]
    for s, ring in zip(ACROSS, rings):
        for x, y in ring:
            v.append((x, y, float(mound(s))))
            uv.append((x / SOIL_M, -y / SOIL_M))
    for r in range(len(ACROSS) - 1):
        for i in range(8):
            a, b = r * 8 + i, r * 8 + (i + 1) % 8
            c, d = a + 8, b + 8
            f += [(a, d, b), (a, c, d)]
    v = np.array(v, np.float32)
    n = np.zeros_like(v)
    for a, b, c in f:
        n[[a, b, c]] += np.cross(v[b] - v[a], v[c] - v[a])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    return v, n, np.array(uv, np.float32), np.array(f, np.uint32)

def roots(rng):
    """Where each clump grows: jittered rows round the ring, clear of the trunks."""
    out = []
    rows = int((OUTER - INNER - 0.1) / (SPACING * 0.87)) + 1
    for k in range(rows):
        a = INNER + 0.08 + (OUTER - INNER - 0.16) * (k + 0.5) / rows
        corners = octagon(a)
        for i in range(8):
            p, q = corners[i], corners[(i + 1) % 8]
            m = max(1, int(round(np.linalg.norm(q - p) / SPACING)))
            for j in range(m):
                t = (j + 0.5 * (k % 2) + 0.5) / m
                x = p + (q - p) * min(t, 1) + rng.normal(0, 0.05, 2)
                if INNER + 0.06 < apothem(x[None])[0] < OUTER - 0.06 and \
                        min(np.hypot(x[0] - tx, x[1] - ty) for tx, ty in TREES) > TRUNK:
                    out.append(x)
    return out

def plants(rng):
    """Each clump: three cards leaning out round its root (the plant from the side) and one lying over them (from above)."""
    v, n, uv, f = [], [], [], []
    for x, y in roots(rng):
        # Colours go in drifts, one a gap between trees, now and then a stray.
        drift = int(np.floor((np.arctan2(y, x) / (2 * np.pi) % 1) * 16 + 0.5)) % len(KINDS)
        kind = drift if rng.uniform() < 0.85 else int(rng.integers(len(KINDS)))
        w, h = rng.uniform(*WIDE), rng.uniform(*TALL)
        if min(np.hypot(x - tx, y - ty) for tx, ty in TREES) < NEAR:
            h = min(h, LOW)
        s = (apothem(np.array([[x, y]]))[0] - INNER) / (OUTER - INNER)
        z = float(mound(s)) - 0.015
        spin = rng.uniform(0, 2 * np.pi)
        quads = []
        for k in range(SIDES):
            t = spin + k * 2 * np.pi / SIDES
            out, side = np.array([np.cos(t), np.sin(t), 0]), np.array([-np.sin(t), np.cos(t), 0])
            lean = np.radians(rng.uniform(15, 30))
            up = np.cos(lean) * np.array([0, 0, 1]) + np.sin(lean) * out
            base = np.array([x, y, z]) - out * w * 0.25
            quads.append(([base - side * w, base + side * w, base + side * w + up * h, base - side * w + up * h], kind, 0))
        c = np.array([x, y, z + h * 0.62])
        t = rng.uniform(0, 2 * np.pi)
        a, b = np.array([np.cos(t), np.sin(t), 0]) * w * 1.05, np.array([-np.sin(t), np.cos(t), 0]) * w * 1.05
        if LYING:
            quads.append(([c - a - b, c + a - b, c + a + b, c - a + b], kind, 1))
        for corners, kind, top in quads:
            i0 = len(v)
            u0, v0 = kind / len(KINDS), top / 2
            cu = [(u0, v0 + 0.5), (u0 + 1 / len(KINDS), v0 + 0.5), (u0 + 1 / len(KINDS), v0), (u0, v0)]
            for p, q in zip(corners, cu):
                v.append(p)
                d = np.array([(p[0] - x) * 1.5, (p[1] - y) * 1.5, 1.0])
                n.append(d / np.linalg.norm(d))
                uv.append(q)
            f += [(i0, i0 + 1, i0 + 2), (i0, i0 + 2, i0 + 3)]
    return np.array(v, np.float32), np.array(n, np.float32), np.array(uv, np.float32), np.array(f, np.uint32)

def ellipse(img, cx, cy, a, b, ang, rgba, shade=0.0):
    """Paints a filled ellipse onto an RGBA image, lighter along its long axis by `shade`."""
    H, W = img.shape[:2]
    r = int(max(a, b)) + 2
    x0, x1, y0, y1 = max(0, int(cx) - r), min(W, int(cx) + r), max(0, int(cy) - r), min(H, int(cy) + r)
    if x0 >= x1 or y0 >= y1:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32) + 0.5
    dx, dy = xx - cx, yy - cy
    u = dx * np.cos(ang) + dy * np.sin(ang)
    w = -dx * np.sin(ang) + dy * np.cos(ang)
    d = (u / a) ** 2 + (w / b) ** 2
    m = np.clip((1 - d) * max(a, b) * 0.7, 0, 1)
    col = np.array(rgba[:3], np.float32) * (1 + shade * (1 - np.abs(w / b)).clip(0, 1)[..., None] - shade * 0.5)
    sub = img[y0:y1, x0:x1]
    sub[..., :3] = sub[..., :3] * (1 - m[..., None]) + col * m[..., None]
    sub[..., 3] = np.maximum(sub[..., 3], m * rgba[3])

def bloom(img, cx, cy, r, petal, eye, rng):
    t0 = rng.uniform(0, 2 * np.pi)
    tone = rng.uniform(0.85, 1.1)
    for k in range(5):
        t = t0 + k * 2 * np.pi / 5
        ellipse(img, cx + np.cos(t) * r * 0.55, cy + np.sin(t) * r * 0.55, r * 0.6, r * 0.38, t,
                (*(np.array(petal) * tone), 1), 0.25)
    ellipse(img, cx, cy, r * 0.3, r * 0.3, 0, (*eye, 1))

def sprite(kind, top, rng):
    """One plant, painted on a clear SPRITE square: from the side a mound of leaves, from above a rosette, with blooms."""
    S = SPRITE
    img = np.zeros((S, S, 4), np.float32)
    leaf, petal, eye = (np.array(c) for c in KINDS[kind])
    for i in range(140):
        g = leaf * rng.uniform(0.6, 1.25) * np.array([rng.uniform(0.9, 1.1), 1, rng.uniform(0.85, 1.1)])
        if top:
            t, rr = rng.uniform(0, 2 * np.pi), S * 0.42 * np.sqrt(rng.uniform(0.05, 1))
            cx, cy = S / 2 + np.cos(t) * rr * 0.6, S / 2 + np.sin(t) * rr * 0.6
            g = g * (0.7 + 0.5 * rr / (S * 0.42))
            ellipse(img, cx, cy, S * rng.uniform(0.08, 0.13), S * rng.uniform(0.03, 0.05), t, (*g, 1), 0.35)
        else:
            t = rng.uniform(-1.25, 1.25)
            rr = S * rng.uniform(0.2, 0.85)
            cx = S / 2 + np.sin(t) * rr * 0.55
            cy = S - np.cos(t) * rr * 0.75
            if cy < S * 0.12:
                continue
            g = g * (0.8 + 0.35 * (1 - cy / S))
            ellipse(img, cx, cy, S * rng.uniform(0.08, 0.14), S * rng.uniform(0.028, 0.045), np.pi / 2 + t * 0.8,
                    (*g, 1), 0.35)
    for i in range(int(rng.integers(9, 14)) if top else int(rng.integers(6, 10))):
        if top:
            t, rr = rng.uniform(0, 2 * np.pi), S * 0.33 * np.sqrt(rng.uniform(0, 1))
            cx, cy = S / 2 + np.cos(t) * rr, S / 2 + np.sin(t) * rr
        else:
            t = rng.uniform(-1.1, 1.1)
            rr = S * rng.uniform(0.6, 0.82)
            cx, cy = S / 2 + np.sin(t) * rr * 0.55, S - np.cos(t) * rr * 0.75
        bloom(img, cx, cy, S * rng.uniform(0.04, 0.06), petal, eye, rng)
    img[..., 3] = np.where(img[..., 3] > 0.5, 1.0, img[..., 3])
    # Bleed colour into the clear texels so mip levels keep the leaf's green at the edge.
    from scipy import ndimage
    clear = img[..., 3] < 0.5
    idx = ndimage.distance_transform_edt(clear, return_distances=False, return_indices=True)
    img[..., :3] = np.where(clear[..., None], img[idx[0], idx[1], :3], img[..., :3])
    return img

def atlas(path, rng):
    S = SPRITE
    out = np.zeros((2 * S, len(KINDS) * S, 4), np.float32)
    for k in range(len(KINDS)):
        for top in (0, 1):
            out[top * S:(top + 1) * S, k * S:(k + 1) * S] = sprite(k, top, rng)
    townnet.write(path, out)

def soil_maps(folder, rng):
    """Loam, crumbs, pebbles and bits of bark, tiling over SOIL_M."""
    P = SOIL_PX
    px = P / SOIL_M
    h = 0.5 + 0.12 * townnet.noise(rng, (P, P), 0.05 * px) + 0.06 * townnet.noise(rng, (P, P), 0.01 * px)
    tone = 0.08 * townnet.noise(rng, (P, P), 0.12 * px)
    col = np.zeros((P, P, 3), np.float32) + np.array([0.31, 0.21, 0.13]) * (1 + tone[..., None])
    def blob(cx, cy, a, b, ang, rgb, lift):
        r = int(max(a, b)) + 2
        ys, xs = np.arange(int(cy) - r, int(cy) + r + 1), np.arange(int(cx) - r, int(cx) + r + 1)
        dy, dx = np.meshgrid(ys + 0.5 - cy, xs + 0.5 - cx, indexing='ij')
        u = dx * np.cos(ang) + dy * np.sin(ang)
        w = -dx * np.sin(ang) + dy * np.cos(ang)
        m = np.clip(1 - (u / a) ** 2 - (w / b) ** 2, 0, 1)
        at = np.ix_(ys % P, xs % P)
        inside = (m > 0)[..., None]
        col[at] = np.where(inside, np.array(rgb) * (0.75 + 0.25 * np.sqrt(m))[..., None], col[at])
        h[at] = np.maximum(h[at], np.where(m > 0, 0.5 + lift * np.sqrt(m), 0))
    for i in range(1800):   # crumbs
        k = rng.uniform(0.7, 1.3)
        blob(rng.uniform(0, P), rng.uniform(0, P), rng.uniform(1.5, 4) * px / 600, rng.uniform(1.2, 3) * px / 600,
             rng.uniform(0, np.pi), (0.26 * k, 0.175 * k, 0.11 * k), 0.15)
    for i in range(160):    # bits of bark and leaf litter
        k = rng.uniform(0.6, 1.2)
        blob(rng.uniform(0, P), rng.uniform(0, P), rng.uniform(0.008, 0.02) * px, rng.uniform(0.002, 0.004) * px,
             rng.uniform(0, np.pi), (0.36 * k, 0.24 * k, 0.13 * k), 0.12)
    for i in range(70):     # pebbles
        k = rng.uniform(0.7, 1.15)
        a = rng.uniform(0.004, 0.009) * px
        blob(rng.uniform(0, P), rng.uniform(0, P), a, a * rng.uniform(0.6, 0.9), rng.uniform(0, np.pi),
             (0.46 * k, 0.43 * k, 0.38 * k), 0.3)
    occ = np.clip(0.55 + (h - 0.5) * 2.0, 0.35, 1)
    col *= (0.75 + 0.25 * occ)[..., None]
    nrm = townnet.normal(h * 0.25 + 0.75, (SOIL_M, SOIL_M))
    rough = np.clip(0.9 - (h - 0.5) * 0.3, 0.7, 1)
    mr = np.dstack([np.zeros_like(rough), rough, np.zeros_like(rough)])
    townnet.write(os.path.join(folder, 'planter_soil.png'), col)
    townnet.write(os.path.join(folder, 'planter_soil_normal.png'), nrm)
    townnet.write(os.path.join(folder, 'planter_soil_mr.png'), mr)
    townnet.write(os.path.join(folder, 'planter_soil_occlusion.png'), occ)

def write_gltf(path, prims):
    """prims: (vertices, normals, uvs, faces, material) each; z-up vertices are turned onto glTF's y-up."""
    name = os.path.splitext(os.path.basename(path))[0]
    chunks, views, acc, meshes = [], [], [], []
    offset = 0
    def add(data, **a):
        nonlocal offset
        b = data.tobytes()
        chunks.append(b + b'\0' * (-len(b) % 4))
        views.append({'buffer': 0, 'byteOffset': offset, 'byteLength': len(b)})
        offset += len(chunks[-1])
        acc.append({'bufferView': len(views) - 1, **a})
        return len(acc) - 1
    for v, n, uv, f, mat in prims:
        pos = (v[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        nor = (n[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        meshes.append({'attributes': {
            'POSITION': add(pos, componentType=5126, count=len(v), type='VEC3', min=pos.min(0).tolist(), max=pos.max(0).tolist()),
            'NORMAL': add(nor, componentType=5126, count=len(v), type='VEC3'),
            'TEXCOORD_0': add(uv.astype(np.float32), componentType=5126, count=len(v), type='VEC2')},
            'indices': add(f.astype(np.uint32).ravel(), componentType=5125, count=int(f.size), type='SCALAR'),
            'material': mat})
    materials = [
        {'name': 'soil', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicRoughnessTexture': {'index': 2},
                                                  'metallicFactor': 1.0, 'roughnessFactor': 1.0},
         'normalTexture': {'index': 1}, 'occlusionTexture': {'index': 3}},
        {'name': 'flowering plants', 'doubleSided': True, 'alphaMode': 'MASK', 'alphaCutoff': 0.5,
         'pbrMetallicRoughness': {'baseColorTexture': {'index': 4}, 'metallicFactor': 0.0, 'roughnessFactor': 0.8}}]
    images = ['planter_soil.png', 'planter_soil_normal.png', 'planter_soil_mr.png', 'planter_soil_occlusion.png',
              'planter_plants.png']
    doc = {'asset': {'version': '2.0', 'generator': TOOL},
           'scenes': [{'nodes': [0]}], 'scene': 0, 'nodes': [{'mesh': 0}],
           'meshes': [{'primitives': meshes}], 'materials': materials,
           'textures': [{'source': i} for i in range(len(images))],
           'images': [{'uri': u} for u in images],
           'buffers': [{'uri': f'{name}.bin', 'byteLength': offset}],
           'bufferViews': views, 'accessors': acc}
    open(os.path.join(os.path.dirname(path), f'{name}.bin'), 'wb').write(b''.join(chunks))
    open(path, 'w').write(json.dumps(doc, indent=1))
    quantise.quantise(path)  # the pack keeps every model quantised
    lean_pictures.lean(path)  # flat pictures as factors, occlusion in the metal-rough picture's red

BLOCK = f'''[[variant.cell]]
cell = "{CELL}"
environment = "{ENV}"
shape = {SHAPE}
hide = []
author = "Soil and flowering plants made by planter.py over the hub's dais"
tool = "{TOOL}"
license = "CC0-1.0"
[[variant.cell.lod]]
file = "{OUT}/{NAME}.gltf"
'''

def install(pack):
    path = os.path.join(pack, 'manifest.toml')
    text = open(path).read()
    text = re.sub(r'\[\[variant\.cell\]\]\ncell = "' + CELL + r'"\n.*?file = "[^"]*"\n\n?', '', text, flags=re.S)
    open(path, 'w').write(text.rstrip('\n') + '\n\n' + BLOCK)

def main():
    pack = sys.argv[1]
    folder = os.path.join(pack, OUT)
    os.makedirs(folder, exist_ok=True)
    rng = np.random.default_rng(1440)
    soil_maps(folder, rng)
    atlas(os.path.join(folder, 'planter_plants.png'), rng)
    s, p = soil(), plants(np.random.default_rng(1441))
    write_gltf(os.path.join(folder, f'{NAME}.gltf'), [(*s, 0), (*p, 1)])
    print(f'soil {len(s[3])} triangles, plants {len(p[3])} triangles in {len(p[3]) // (2 * (SIDES + LYING))} clumps')
    if '--install' in sys.argv:
        install(pack)

if __name__ == '__main__':
    main()
