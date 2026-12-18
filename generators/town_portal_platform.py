# The Town Network portals' platform (setup 0x020019E3): a twelve-sided disc and three obelisks, made anew in clean
# white marble. The disc keeps the game's footprint and its top at the game's 0.30 m, stepped as a plinth and a tread
# below a riser; the obelisks keep the game's outline, the glowing band near their tops set in as a cut gem that glows.
# The developer had Gemini carve the destroyed portals' patterns anew in clean marble (town_portal_platform/, each sheet
# colour, height and normal panels): the sigil on the disc's top, and the leaf band, the palmettes and the runes, one
# for each obelisk, each band alone at the middle of its shaft. The leaf band and palmettes also run round the disc's
# riser and plinth. The obelisks take the game's blue-white hue at the marble's lightness. Normals come from the
# height panels.
# Needs Python with numpy and scipy, ImageMagick (`magick`), and pyreal-art (ART, else on the PATH) with End of
# Retail's files (DAT).
# town_portal_platform.py <pack folder>
import json, os, re, subprocess, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import quantise  # noqa: E402
import lean_pictures  # noqa: E402

TOOL = 'town_portal_platform.py'
OUT = 'town_portal_platform'
ART = os.environ.get('ART', 'pyreal-art')
DAT = os.environ.get('DAT', '')
SETUP = '0x020019E3'
SIDE = 1024
# The disc's profile from its foot up, (radius of a corner, height) in metres: a plinth with the palmettes, a
# rounded edge, a tread, a cove, the riser with the leaf band, a chamfer, then the top at the game's height.
PROFILE = [(3.02, 0.0), (3.02, 0.10), (3.00, 0.12), (2.82, 0.12), (2.80, 0.14), (2.80, 0.28), (2.78, 0.30)]
BAND = {0: 'palmette', 4: 'leaf'}   # the profile's faces that carry a frieze, by their lower point
SIGIL = 2.62        # the sigil's outer ring on the top, metres from the middle (the top face is 2.69 at its narrowest)
RING = (511.7, 515.1, 475.0)   # the sigil's centre and outer edge in its sheet, texels
MARBLE_M = 1.6      # metres the marble picture repeats over on treads and edges
# The bands in their sheets (rows, a little past their border lines) and how many motifs a frieze picture holds.
FRIEZE = {'leaf': ((378, 646), 4), 'palmette': ((738, 935), 8)}
# The obelisks: the gem's band and its setting, in the game's heights; the gem sits INSET back behind a sloped lip.
GEM = (2.447, 2.861)
INSET = 0.012
SHAFT = 0.125       # the shaft draws the sheet from here down; the plain rows above go to the lips, collar and cap
# The game's order round the disc: each obelisk's sheet and each face's window across it (motifs, or texels).
OBELISKS = (('leaf', 'motif', 1), ('runes', 'texels', 200), ('palmette', 'motif', 3))
# Each obelisk's band in its sheet (rows, with plain marble past its border lines to fade in), laid alone on plain
# marble with its middle halfway up the shaft, so all three stand at one height.
BANDS = {'leaf': (360, 665), 'runes': (830, 1022), 'palmette': (725, 950)}
FADE = 8            # rows the band fades into the plain marble over at its ends
ROUGH = {'top': 0.3, 'marble': 0.32, 'frieze': 0.32, 'leaf': 0.36, 'runes': 0.36, 'palmette': 0.36, 'gem': 0.08}
GLOW = 0.7          # the gem's glow at a full texel (glTF emissiveFactor)
STONE = (0.776, 0.827, 0.808)   # the game's obelisk stone, median sRGB: its hue goes on the obelisks' marble
GEM_COLOUR = (0.55, 0.95, 0.92)
DEPTH = 0.003       # how deep the height panel's full range cuts, metres


def lin(c):
    c = np.clip(c, 0, None)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, None)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def panel(name, k):
    out = subprocess.run(['magick', os.path.join(HERE, OUT, f'{name}.jpg'), '-crop', f'{SIDE}x{SIDE}+{k * SIDE}+0',
                          '+repage', '-depth', '8', 'rgb:-'], capture_output=True, check=True).stdout
    a = np.frombuffer(out, np.uint8).reshape(SIDE, SIDE, 3).astype(np.float64) / 255
    return a if k == 0 else a.mean(-1)


def height(H):
    lo, hi = np.percentile(H, [0.5, 99.5])
    return np.clip((H - lo) / (hi - lo), 0, 1)


def period(H, rows):
    """A band's motif width in texels, from how its carving repeats across the sheet."""
    hp = (ndimage.gaussian_filter(H[rows[0]:rows[1]], 10) - H[rows[0]:rows[1]]).clip(0).mean(0)
    hp = hp - hp.mean()
    ac = np.correlate(np.r_[hp, hp], hp, 'valid')[:SIDE // 2]
    p = 30 + int(np.argmax(ac[30:SIDE // 2]))
    # Refined to a fraction of a texel by the peak's neighbours.
    a, b, c = ac[p - 1], ac[p], ac[p + 1]
    return p + 0.5 * (a - c) / (a - 2 * b + c)


def tiled(a, wrap=True):
    """A crop made to repeat: its middle, where it is whole, faded into a copy rolled half round at its sides."""
    h, w = a.shape[:2]
    ty = np.sin(np.pi * (np.arange(h) + 0.5) / h)
    tx = np.sin(np.pi * (np.arange(w) + 0.5) / w)
    k = (ty[:, None] * tx[None, :]) ** 0.7
    k = k[..., None] if a.ndim == 3 else k
    return a * k + np.roll(a, (h // 2, w // 2), (0, 1)) * (1 - k)


def resized(a, h, w, wrap=False):
    yy, xx = np.mgrid[0:h, 0:w]
    at = [(yy + 0.5) * a.shape[0] / h - 0.5, (xx + 0.5) * a.shape[1] / w - 0.5]
    mode = 'grid-wrap' if wrap else 'nearest'
    if a.ndim == 2:
        return ndimage.map_coordinates(a, at, order=1, mode=mode)
    return np.dstack([ndimage.map_coordinates(a[..., c], at, order=1, mode=mode) for c in range(a.shape[2])])


def top_picture():
    """The sigil laid so its outer ring is SIGIL metres out on a square the top's corners just fit."""
    C, H = panel('sigil', 0), height(panel('sigil', 1))
    half = PROFILE[-1][0]
    y, x = (np.mgrid[0:SIDE, 0:SIDE] + 0.5) / SIDE * 2 * half - half
    cx, cy, outer = RING
    at = [cy + y * outer / SIGIL, cx + x * outer / SIGIL]
    C = np.dstack([ndimage.map_coordinates(C[..., c], at, order=1, mode='nearest') for c in range(3)])
    return C, ndimage.map_coordinates(H, at, order=1, mode='nearest')


def marble_picture():
    """The runes sheet's plain marble above its runes, made to repeat."""
    C, H = panel('runes', 0)[40:808, 128:896], height(panel('runes', 1))[40:808, 128:896]
    return resized(tiled(C), SIDE, SIDE, True), resized(tiled(H), SIDE, SIDE, True)


def frieze_picture():
    """1024 x 512: the leaf band over the palmettes, each the median of the sheet's repeats so it meets itself."""
    C, H = np.zeros((SIDE // 2, SIDE, 3)), np.zeros((SIDE // 2, SIDE))
    for i, (name, (rows, count)) in enumerate(FRIEZE.items()):
        c, h = panel(name, 0), height(panel(name, 1))
        p = period(h, rows)
        copies = int(SIDE // p) - 1
        # Each copy resampled onto one motif's texels, then the median of them all.
        w = int(round(p))
        xs = np.arange(w) * p / w
        def one(a, k):
            yy, xx = np.mgrid[rows[0]:rows[1], 0:w]
            at = [yy, xx * p / w + k * p]
            return ndimage.map_coordinates(a, at, order=1) if a.ndim == 2 else \
                np.dstack([ndimage.map_coordinates(a[..., j], at, order=1) for j in range(3)])
        mh = np.median([one(h, k) for k in range(copies)], 0)
        mc = np.median([one(c, k) for k in range(copies)], 0)
        rows_out = slice(i * SIDE // 4, (i + 1) * SIDE // 4)
        C[rows_out] = resized(np.tile(mc, (1, count, 1)), SIDE // 4, SIDE, True)
        H[rows_out] = resized(np.tile(mh, (1, count)), SIDE // 4, SIDE, True)
    return C, H


def obelisk_picture(name, k):
    """A sheet's band on plain marble, its middle halfway up the shaft, the marble given the game's blue-white hue at
    its own lightness."""
    C, H = marble_picture()
    C, H = np.roll(C, k * 341, 1), np.roll(H, k * 341, 1)
    a, b = BANDS[name]
    mid = int(round(SIDE * (SHAFT + 1) / 2))
    top = mid - (b - a) // 2
    t = np.arange(b - a)
    w = np.clip(np.minimum(t + 0.5, b - a - 0.5 - t) / FADE, 0, 1)
    w = (w * w * (3 - 2 * w))[:, None]
    C[top:top + b - a] = C[top:top + b - a] * (1 - w[..., None]) + panel(name, 0)[a:b] * w[..., None]
    H[top:top + b - a] = H[top:top + b - a] * (1 - w) + height(panel(name, 1))[a:b] * w
    L = lin(C).mean(-1, keepdims=True)
    hue = lin(np.array(STONE)) / lin(np.array(STONE)).mean()
    return np.clip(srgb(L * hue), 0, 1), H


def windows(name, kind, n):
    """Each face's span across its sheet, (start, width) as parts of the sheet: whole motifs from a gap, or texels."""
    if kind == 'motif':
        rows = FRIEZE[name][0]
        p = period(height(panel(name, 1)), rows) / SIDE
        return [(f * n * p, n * p) for f in range(4)]
    return [(f * 0.25, n / SIDE) for f in range(4)]


def gem_picture():
    """A step-cut gem on 256 texels: its colour, its facets' height and where it glows brightest."""
    n = 256
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    d = np.maximum(np.abs(x), np.abs(y))
    H = np.where(d < 0.65, 1.0, np.clip((1 - d) / 0.35, 0, 1)) * 0.9 + 0.1 * np.clip((1 - d) / 0.08, 0, 1)
    sparkle = np.clip(F.noise(np.random.default_rng(7), (n, n), 1.0, 8, 128), 0, None) * 0.08
    glow = np.clip(0.55 + 0.45 * np.clip((0.95 - d) / 0.5, 0, 1) + sparkle, 0, 1)
    c = np.array(GEM_COLOUR) * (0.85 + 0.15 * glow[..., None])
    return np.clip(c, 0, 1), H, glow


def normals(H, metres_per_texel, wrap):
    """glTF's normals (green up the picture) from a height in metres."""
    Hs = ndimage.gaussian_filter(H, 0.7, mode='wrap' if wrap else 'reflect')
    dy, dx = np.gradient(Hs / metres_per_texel)
    n = np.dstack([-dx, dy, np.ones_like(H)])
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def pictures(out):
    one = lambda a: np.ones(a.shape[:2])
    def put(name, colour, H, mpt, wrap, glow=None, depth=DEPTH):
        F.write(f'{out}/{name}_albedo.png', np.dstack([colour, one(colour)]))
        F.write(f'{out}/{name}_normal.png', np.dstack([normals(H * depth, mpt, wrap) * 0.5 + 0.5, one(H)]))
        ao = 0.8 + 0.2 * H
        F.write(f'{out}/{name}_ao.png', np.dstack([ao, ao, ao, one(H)]))
        if glow is not None:
            F.write(f'{out}/{name}_glow.png', np.dstack([glow, glow, glow, one(glow)]))
    put('marble', *marble_picture(), MARBLE_M / SIDE, True)
    put('top', *top_picture(), 2 * PROFILE[-1][0] / SIDE, False)
    put('frieze', *frieze_picture(), 0.14 / (SIDE // 4), True)
    for k, (name, *_) in enumerate(OBELISKS):
        put(name, *obelisk_picture(name, k), 2.14 / SIDE, True)
    c, H, glow = gem_picture()
    put('gem', c, H, 0.4 / 256, False, glow, 0.006)


def retail():
    out = subprocess.run([ART, 'mesh', SETUP] + (['--dat-dir', DAT] if DAT else []), capture_output=True, text=True, check=True)
    pts = np.array([k[0] for s in json.loads(out.stdout) for k in s['corners']], float)
    return pts


class Mesh:
    def __init__(self):
        self.faces = {}   # material: list of (points, uvs)

    def quad(self, mat, p, uv):
        """A face of 3 or 4 corners, its corners anticlockwise seen from outside."""
        f = self.faces.setdefault(mat, [])
        for t in ((0, 1, 2), (0, 2, 3))[:len(p) - 2]:
            f.append((np.array([p[i] for i in t]), np.array([uv[i] for i in t])))

    def triangles(self):
        return sum(len(v) for v in self.faces.values())


def disc(mesh, pts):
    foot = pts[np.abs(pts[:, 2]) < 0.01]
    ring = np.unique(np.round(foot[:, :2], 4), axis=0)
    c = ring.mean(0)
    ang = np.arctan2(ring[:, 1] - c[1], ring[:, 0] - c[0])
    ring = ring[np.argsort(ang)]
    ring = ring[np.hypot(*(ring - c).T) > 1.0]           # the corners, anticlockwise
    assert len(ring) == 12, len(ring)
    R0 = np.hypot(*(ring - c).T).mean()
    corner = lambda j, r, z: np.r_[c + (ring[j % 12] - c) * r / R0, z]
    seg = lambda r: 2 * r * np.sin(np.pi / 12)             # a side's length at corner radius r
    for i, ((r0, z0), (r1, z1)) in enumerate(zip(PROFILE, PROFILE[1:])):
        for j in range(12):
            p = [corner(j, r0, z0), corner(j + 1, r0, z0), corner(j + 1, r1, z1), corner(j, r1, z1)]
            if i in BAND:
                # A frieze at the sheet's proportions, a whole number of pictures round the disc.
                name = BAND[i]
                rows, count = FRIEZE[name]
                motif = (z1 - z0) * period(height(panel(name, 1)), rows) / (rows[1] - rows[0])
                per = 12 * seg(r0) / max(1, round(12 * seg(r0) / (count * motif)))
                u0, u1 = j * seg(r0) / per, (j + 1) * seg(r0) / per
                row = list(FRIEZE).index(name)
                v0, v1 = row * 0.5 + 1 / 512, row * 0.5 + 0.5 - 1 / 512
                mesh.quad('frieze', p, [(u0, v1), (u1, v1), (u1, v0), (u0, v0)])
            else:
                mesh.quad('marble', p, [(q[0] / MARBLE_M, -q[1] / MARBLE_M) for q in p])
    rt, zt = PROFILE[-1]
    half = rt
    mid = np.r_[c, zt]
    for j in range(12):
        p = [mid, corner(j, rt, zt), corner(j + 1, rt, zt)]
        mesh.quad('top', p, [(0.5 + (q[0] - c[0]) / (2 * half), 0.5 - (q[1] - c[1]) / (2 * half)) for q in p])
        p = [np.r_[c, 0.0], corner(j + 1, PROFILE[0][0], 0.0), corner(j, PROFILE[0][0], 0.0)]
        mesh.quad('marble', p, [(q[0] / MARBLE_M, -q[1] / MARBLE_M) for q in p])
    return c


def obelisks(mesh, pts, c):
    ob = pts[pts[:, 2] > 0.31 - 0.01]
    ob = ob[ob[:, 2] > 0.302]
    # Each obelisk by its apex; its foot and shoulder corners round it.
    apexes = np.unique(np.round(ob[ob[:, 2] > 3.4][:, :2], 3), axis=0)
    assert len(apexes) == 3, apexes
    order = np.argsort(np.arctan2(apexes[:, 1] - c[1], apexes[:, 0] - c[0]))
    for k, a in enumerate(apexes[order]):
        mine = ob[np.hypot(ob[:, 0] - a[0], ob[:, 1] - a[1]) < 0.5]
        zf, zs = mine[:, 2].min(), np.sort(np.unique(np.round(mine[:, 2], 3)))[-2]
        ztop = mine[:, 2].max()
        def corners(z):
            rows = mine[np.abs(mine[:, 2] - z) < 0.002][:, :2]
            rows = np.unique(np.round(rows, 5), axis=0)
            mc = rows.mean(0)
            return rows[np.argsort(np.arctan2(rows[:, 1] - mc[1], rows[:, 0] - mc[0]))], mc
        foot, fc = corners(zf)
        shoulder, sc = corners(zs)
        assert len(foot) == 4 and len(shoulder) == 4
        def at(z, inset=0.0):
            t = (z - zf) / (zs - zf)
            p = foot + (shoulder - foot) * t
            m = fc + (sc - fc) * t
            d = p - m
            p = p - d / np.linalg.norm(d, axis=1, keepdims=True) * inset * np.sqrt(2)
            return [np.r_[q, z] for q in p]
        g0, g1 = GEM
        name, kind, n = OBELISKS[k]
        win = windows(name, kind, n)
        U = lambda f, s: win[f][0] + s * win[f][1]
        vz = lambda z: SHAFT + (1 - SHAFT) * (g0 - z) / (g0 - zf)   # the shaft: its foot at the sheet's foot
        def band(A, B, va, vb, mat=None):
            for f in range(4):
                g = (f + 1) % 4
                if mat:
                    mesh.quad(mat, [A[f], A[g], B[g], B[f]], [(0, 1), (1, 1), (1, 0), (0, 0)])
                else:
                    mesh.quad(name, [A[f], A[g], B[g], B[f]], [(U(f, 0), va), (U(f, 1), va), (U(f, 1), vb), (U(f, 0), vb)])
        band(at(zf), at(g0), vz(zf), vz(g0))
        # The gem's setting: a lip down to it, the gem, a lip back out, the collar, all plain marble but the gem.
        plain = [(g0, 0, 0.10), (g0 + INSET, INSET, 0.09), (g1 - INSET, INSET, 0.07), (g1, 0, 0.06), (zs, 0, 0.04)]
        for i, ((za, ia, va), (zb, ib, vb)) in enumerate(zip(plain, plain[1:])):
            band(at(za, ia), at(zb, ib), va, vb, 'gem' if i == 1 else None)
        S = at(zs)
        apex = np.r_[mine[np.argmax(mine[:, 2])][:2], ztop]
        for f in range(4):
            g = (f + 1) % 4
            mesh.quad(name, [S[f], S[g], apex], [(U(f, 0), 0.04), (U(f, 1), 0.04), (U(f, 0.5), 0.0)])


def write_gltf(path, mesh):
    name = os.path.splitext(os.path.basename(path))[0]
    chunks, views, acc, prims, mats, images = [], [], [], [], [], []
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
        return {'index': images.index(uri)}
    for mat, faces in mesh.faces.items():
        P = np.concatenate([f[0] for f in faces])
        U = np.concatenate([f[1] for f in faces]).astype(np.float32)
        N = np.repeat([np.cross(f[0][1] - f[0][0], f[0][2] - f[0][0]) for f in faces], 3, axis=0)
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        pos = (P[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        nor = (N[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        pos, nor, uv, f = F.welded(pos, nor, U)
        prims.append({'attributes': {
            'POSITION': add(pos, componentType=5126, count=len(pos), type='VEC3', min=pos.min(0).tolist(), max=pos.max(0).tolist()),
            'NORMAL': add(nor, componentType=5126, count=len(pos), type='VEC3'),
            'TEXCOORD_0': add(uv, componentType=5126, count=len(pos), type='VEC2')},
            'indices': add(f, componentType=5125, count=int(f.size), type='SCALAR'), 'material': len(mats)})
        m = {'name': mat, 'pbrMetallicRoughness': {'baseColorTexture': image(f'{mat}_albedo.png'), 'metallicFactor': 0.0,
                                                   'roughnessFactor': ROUGH[mat]},
             'normalTexture': image(f'{mat}_normal.png'), 'occlusionTexture': image(f'{mat}_ao.png')}
        if mat == 'gem':
            m['emissiveTexture'] = image('gem_glow.png')
            m['emissiveFactor'] = [GLOW] * 3
        mats.append(m)
    doc = {'asset': {'version': '2.0', 'generator': TOOL},
           'scenes': [{'nodes': [0]}], 'scene': 0, 'nodes': [{'mesh': 0}],
           'meshes': [{'primitives': prims}], 'materials': mats,
           'textures': [{'source': i} for i in range(len(images))],
           'images': [{'uri': u} for u in images],
           'buffers': [{'uri': f'{name}.bin', 'byteLength': offset}],
           'bufferViews': views, 'accessors': acc}
    open(os.path.join(os.path.dirname(path), f'{name}.bin'), 'wb').write(b''.join(chunks))
    open(path, 'w').write(json.dumps(doc, indent=1))
    quantise.quantise(path)  # the pack keeps every model quantised
    lean_pictures.lean(path)  # flat pictures as factors, occlusion in the metal-rough picture's red


def manifest(pack):
    """The model's [[model]] table before the first variant table, replacing this script's earlier one; a
    fingerprint already given is kept (pyreal-art fingerprint writes it)."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    m = re.search(r'\[\[model\]\]\nid = "' + SETUP + r'"\n(fingerprint = "[^"]*"\n)?', t)
    prints = m.group(1) if m and m.group(1) else ''
    t = re.sub(r'\[\[model\]\]\nid = "' + SETUP + r'"\n.*?\n(?=\[\[(?!model\.lod))', '', t, flags=re.S)
    add = f'''[[model]]
id = "{SETUP}"
{prints}draws_on = "any"
author = "Generated with Gemini; the steps, the gem and the layout by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

[[model.lod]]
file = "{OUT}/{SETUP}.gltf"

'''
    at = t.find('\n[[variant')
    open(path, 'w').write(t[:at + 1] + add + t[at + 1:])


if __name__ == '__main__':
    pack = sys.argv[1]
    out = os.path.join(pack, OUT)
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        os.remove(os.path.join(out, f))
    pictures(out)
    pts = retail()
    mesh = Mesh()
    c = disc(mesh, pts)
    obelisks(mesh, pts, c)
    write_gltf(os.path.join(out, f'{SETUP}.gltf'), mesh)
    print(SETUP, mesh.triangles(), 'triangles (retail 82)')
    manifest(pack)
