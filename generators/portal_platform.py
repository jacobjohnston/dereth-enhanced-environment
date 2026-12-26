# The destroyed portals' platform (setup 0x02000B61: a twelve-sided disc and three obelisks), the bare disc
# (0x020014F3, 0x02001650), the tall obelisks on their pots (0x02000ABC-0x02000ABE, the pot keeping the game's
# surface) and the thin dungeon obelisks (0x02000BE0, 0x02000BE1) on retail's meshes, with stone pictures
# generated with Gemini.
# The developer had Gemini reimagine the four pictures these draw; each sheet in portal_platform/ holds a picture's
# colour, height and normal panels side by side. Each colour is matched to the game's picture by its percentiles,
# and the obelisks' down their length to the game's row brightness, with a wash of the game's row colour over the
# top as the game's glow fades down the stone. The disc is darker, its sigil drawn within the top face, its carving
# a worn grey. Normals come from the height panels (Gemini's own normals disagree with them). Somewhat glossy
# stone, the disc less so. Every point and triangle is retail's; the disc's side walls draw the plain stone round
# the sigil at their own angle, where retail's stretch the sigil's edge down them.
# Needs Python with numpy and scipy, ImageMagick (`magick`), and pyreal-art (ART, else on the PATH) with End of
# Retail's files (DAT).
# portal_platform.py <pack folder>
import json, os, re, subprocess, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import quantise  # noqa: E402
import lean_pictures  # noqa: E402

TOOL = 'portal_platform.py'
OUT = 'portal_platform'
ART = os.environ.get('ART', 'pyreal-art')
DAT = os.environ.get('DAT', '')
MODELS = ['0x02000B61', '0x020014F3', '0x02001650', '0x02000ABC', '0x02000ABD', '0x02000ABE', '0x02000BE0', '0x02000BE1']
# Retail's surfaces and the sheet drawn for each.
SHEET = {0x08000755: 'platform', 0x08000499: 'green', 0x08000754: 'red', 0x08000497: 'blue'}
KEEP = {0x08000764: 0}  # the tall obelisks' pot, drawn with the game's own surface, by index
SIDE = 1024
BLEND = 48          # texels blended across an obelisk picture's left and right sides, which meet round it
ROUGH = {'platform': 0.62, 'green': 0.42, 'red': 0.42, 'blue': 0.42}  # the obelisks somewhat glossy, the disc less
DEPTH = 0.004       # relief in metres for the height panel's full range
TEXEL = 1.6 / SIDE  # metres a texel spans round an obelisk; the disc's are coarser, its carving bolder
Q = [1, 5, 10, 25, 50, 75, 90, 95, 99]
# The game's pictures: each channel's percentiles (Q), and for the obelisks the mean linear colour of each of 32
# rows down the picture and the top rows' colour, softened (WASH: how far down, how strong).
GAME = {
    'platform': {'pc': [[0.0, 0.016, 0.031, 0.031, 0.094, 0.208, 0.322, 0.353, 0.482],
                        [0.0, 0.016, 0.031, 0.031, 0.094, 0.204, 0.314, 0.365, 0.494],
                        [0.0, 0.016, 0.031, 0.031, 0.094, 0.208, 0.306, 0.353, 0.482]]},
    'green': {'pc': [[0.0, 0.0, 0.031, 0.031, 0.063, 0.098, 0.129, 0.133, 0.176],
                     [0.0, 0.031, 0.063, 0.161, 0.259, 0.42, 0.549, 0.616, 0.741],
                     [0.0, 0.0, 0.031, 0.063, 0.106, 0.196, 0.271, 0.322, 0.404]],
              'rows': [[0.0045, 0.2341, 0.0582], [0.0055, 0.2433, 0.0588], [0.006, 0.2203, 0.0534], [0.006, 0.1617, 0.039],
                       [0.0065, 0.1237, 0.0293], [0.0072, 0.117, 0.0283], [0.0076, 0.0918, 0.0222], [0.0046, 0.2719, 0.0708],
                       [0.0109, 0.1832, 0.0432], [0.0113, 0.1354, 0.0294], [0.0121, 0.168, 0.0366], [0.0123, 0.1105, 0.0249],
                       [0.0095, 0.0877, 0.0147], [0.0096, 0.1418, 0.0293], [0.008, 0.1879, 0.0396], [0.0063, 0.1798, 0.0449],
                       [0.0077, 0.0678, 0.0167], [0.0082, 0.0658, 0.0157], [0.0064, 0.1039, 0.0263], [0.0075, 0.0693, 0.0161],
                       [0.0089, 0.0533, 0.0118], [0.0106, 0.0481, 0.0097], [0.0105, 0.0397, 0.0087], [0.009, 0.0305, 0.0076],
                       [0.0069, 0.028, 0.0081], [0.0053, 0.0227, 0.0069], [0.0036, 0.0149, 0.0043], [0.0022, 0.0099, 0.0033],
                       [0.0044, 0.0112, 0.0052], [0.0036, 0.0074, 0.0036], [0.0063, 0.0098, 0.0056], [0.0072, 0.0098, 0.0063]],
              'top': [[0.055, 0.517, 0.264], [0.061, 0.525, 0.266], [0.066, 0.497, 0.25], [0.067, 0.435, 0.214],
                      [0.071, 0.384, 0.184], [0.075, 0.36, 0.171], [0.076, 0.337, 0.16], [0.064, 0.45, 0.226]],
              'wash': (0.22, 0.55)},
    'red': {'pc': [[0.0, 0.031, 0.031, 0.031, 0.192, 0.353, 0.451, 0.518, 0.647],
                   [0.0, 0.0, 0.0, 0.0, 0.016, 0.078, 0.11, 0.125, 0.173],
                   [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.016, 0.031, 0.063]],
            'rows': [[0.1464, 0.0126, 0.0005], [0.1431, 0.0116, 0.0], [0.1714, 0.0135, 0.0], [0.1678, 0.0125, 0.0001],
                     [0.1478, 0.0124, 0.0004], [0.1517, 0.0118, 0.0005], [0.1156, 0.0073, 0.0004], [0.0672, 0.0043, 0.0004],
                     [0.0325, 0.0017, 0.0001], [0.0788, 0.0037, 0.0], [0.0477, 0.0024, 0.0], [0.0205, 0.0016, 0.0],
                     [0.025, 0.0013, 0.0001], [0.0187, 0.0008, 0.0], [0.0176, 0.0008, 0.0], [0.0193, 0.0009, 0.0],
                     [0.0247, 0.001, 0.0], [0.0231, 0.0007, 0.0], [0.0194, 0.0006, 0.0], [0.0216, 0.0006, 0.0],
                     [0.0202, 0.0006, 0.0001], [0.0203, 0.0004, 0.0], [0.02, 0.0008, 0.0001], [0.0378, 0.0024, 0.0002],
                     [0.0672, 0.0032, 0.0002], [0.1108, 0.0052, 0.0004], [0.1074, 0.0057, 0.0008], [0.0435, 0.0037, 0.0013],
                     [0.1113, 0.007, 0.0019], [0.0299, 0.0028, 0.001], [0.0378, 0.0037, 0.0012], [0.0458, 0.0045, 0.0015]],
            'top': [[0.409, 0.109, 0.005], [0.41, 0.107, 0.001], [0.432, 0.113, 0.0], [0.432, 0.112, 0.002],
                    [0.415, 0.11, 0.004], [0.406, 0.103, 0.006], [0.357, 0.079, 0.006], [0.262, 0.049, 0.004],
                    [0.176, 0.027, 0.002]],
            'wash': (0.25, 0.3)},
    'blue': {'pc': [[0.0, 0.0, 0.0, 0.016, 0.031, 0.094, 0.129, 0.161, 0.192],
                    [0.031, 0.031, 0.047, 0.055, 0.078, 0.141, 0.271, 0.329, 0.412],
                    [0.031, 0.063, 0.063, 0.078, 0.129, 0.192, 0.388, 0.451, 0.549]],
             'rows': [[0.0254, 0.0462, 0.0961], [0.0221, 0.1017, 0.2223], [0.0156, 0.0738, 0.1683], [0.0148, 0.0553, 0.1248],
                      [0.0155, 0.019, 0.0507], [0.0132, 0.0115, 0.0304], [0.0118, 0.009, 0.0251], [0.0104, 0.0075, 0.0213],
                      [0.0082, 0.0086, 0.0212], [0.0071, 0.0088, 0.0195], [0.0058, 0.0103, 0.0199], [0.0031, 0.01, 0.0163],
                      [0.0019, 0.0105, 0.0161], [0.0012, 0.0101, 0.015], [0.001, 0.0088, 0.0131], [0.0009, 0.0087, 0.013],
                      [0.0008, 0.0077, 0.0116], [0.001, 0.009, 0.0137], [0.001, 0.0078, 0.0114], [0.001, 0.0065, 0.0096],
                      [0.0011, 0.0061, 0.0086], [0.0015, 0.0063, 0.0092], [0.0015, 0.0065, 0.0093], [0.0016, 0.0069, 0.0101],
                      [0.0011, 0.0073, 0.011], [0.001, 0.0071, 0.0109], [0.0006, 0.0203, 0.0328], [0.0008, 0.0088, 0.0136],
                      [0.0016, 0.0534, 0.0862], [0.0015, 0.0209, 0.0338], [0.0022, 0.0324, 0.0512], [0.0024, 0.0131, 0.0195]],
             'top': [[0.169, 0.247, 0.358], [0.157, 0.323, 0.47], [0.134, 0.299, 0.443], [0.127, 0.237, 0.364],
                     [0.126, 0.146, 0.251], [0.117, 0.099, 0.187]],
             'wash': (0.18, 0.6)},
}
DARK, WHITE, LIFT = 1.35, 0.42, 0.7    # the disc's black deepened, its carving lifted toward a worn grey
WEAR = 0.6          # how much of the carving's grey wears away in patches
SIGIL = (0.465, 0.395)  # the sigil's outer edge in Gemini's picture, and where it is drawn (the top face ends at 0.413)
CORNER = 0.14      # the plain stone in Gemini's corner, as a part of the picture's side
WALLS = (0.495, 0.425)  # the picture radii the side walls draw from their foot to the top face's height


def lin(c):
    c = np.clip(c, 0, None)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, None)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def panel(path, k):
    out = subprocess.run(['magick', path, '-crop', f'{SIDE}x{SIDE}+{k * SIDE}+0', '+repage', '-depth', '8', 'rgb:-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(out, np.uint8).reshape(SIDE, SIDE, 3).astype(np.float64) / 255


def matched(colour, game):
    """Each channel mapped from its own percentiles to the game's, straight on past the ends."""
    out = np.empty_like(colour)
    for c in range(3):
        x = colour[..., c]
        src = np.maximum.accumulate(np.percentile(x, Q) + np.arange(len(Q)) * 1e-6)
        dst = np.array(game['pc'][c])
        y = np.interp(x, src, dst)
        y = np.where(x < src[0], dst[0] + (x - src[0]) * (dst[1] - dst[0]) / (src[1] - src[0]), y)
        out[..., c] = np.where(x > src[-1], dst[-1] + (x - src[-1]) * (dst[-1] - dst[-2]) / (src[-1] - src[-2]), y)
    out = np.clip(out, 0, 1)
    if 'rows' not in game:
        return out
    # Each row's gain, in linear light, so the shading down the stone follows the game's.
    rows = np.array(game['rows'])
    have = lin(out).mean(axis=1).reshape(len(rows), -1, 3).mean(axis=1)
    at = (np.arange(SIDE) + 0.5) / SIDE * len(rows) - 0.5
    gain = np.stack([np.interp(at, np.arange(len(rows)), rows[:, c] / np.maximum(have[:, c], 1e-4)) for c in range(3)], 1)
    out = srgb(lin(out) * gain[:, None, :])
    deep, strength = game['wash']
    top = np.array(game['top'])
    y = np.linspace(0, 1, SIDE)
    wash = np.stack([np.interp(y * 31, np.arange(len(top)), top[:, c]) for c in range(3)], 1)
    a = strength * np.clip(1 - y / deep, 0, 1) ** 1.5
    return np.clip(out * (1 - a[:, None, None]) + wash[:, None, :] * a[:, None, None], 0, 1)


def onto_top(a):
    """Gemini's sigil shrunk to lie within the disc's top face, and round it Gemini's corner stone at its own size."""
    i, o = SIGIL
    y, x = (np.mgrid[0:SIDE, 0:SIDE] + 0.5) / SIDE - 0.5
    r = np.hypot(x, y)
    at = [(y * i / o + 0.5) * SIDE - 0.5, (x * i / o + 0.5) * SIDE - 0.5]
    sigil = np.dstack([ndimage.map_coordinates(a[..., c], at, order=1) for c in range(a.shape[2])])
    k = int(SIDE * CORNER)
    # The patch made to repeat: its middle, where it is whole, faded into a copy rolled half round at its sides.
    patch = a[:k, :k]
    t = np.sin(np.pi * (np.arange(k) + 0.5) / k)
    w = (t[:, None] * t[None, :])[..., None]
    patch = patch * w + np.roll(patch, (k // 2, k // 2), (0, 1)) * (1 - w)
    stone = np.tile(patch, (SIDE // k + 1, SIDE // k + 1, 1))[:SIDE, :SIDE]
    w = np.clip((r - o) / 0.01, 0, 1)[..., None]
    return sigil * (1 - w) + stone * w


def wrapped(a):
    """Its left and right sides blended into each other, so it meets itself round an obelisk."""
    t = (np.arange(BLEND) + 0.5) / BLEND
    left, right = a[:, :BLEND].copy(), a[:, -BLEND:].copy()
    w = (0.5 - 0.5 * t)[None, :, None]
    a[:, :BLEND] = left * (1 - w) + right * w
    a[:, -BLEND:] = right * (1 - w[:, ::-1]) + left * w[:, ::-1]
    return a


def pictures(pack):
    out = os.path.join(pack, OUT)
    for name, game in GAME.items():
        sheet = os.path.join(HERE, OUT, f'{name}.jpg')
        colour, height = panel(sheet, 0), panel(sheet, 1)
        if name == 'platform':
            colour, height = onto_top(colour), onto_top(height)
        H = height.mean(-1)
        lo, hi = np.percentile(H, [1, 99])
        H = np.clip((H - lo) / (hi - lo), 0, 1)
        colour = matched(colour, game)
        if name == 'platform':
            m = np.clip((np.percentile(H, 60) - H) / (np.percentile(H, 60) - np.percentile(H, 2)), 0, 1)
            rng = np.random.default_rng(4)
            worn = ndimage.gaussian_filter(rng.random((SIDE, SIDE)), 14)
            worn = np.clip((worn - worn.mean()) / (worn.std() * 3) + 0.5, 0, 1)
            fine = ndimage.gaussian_filter(rng.random((SIDE, SIDE)), 1.5)
            fine = np.clip((fine - fine.mean()) / (fine.std() * 3) + 0.5, 0, 1)
            m = ndimage.gaussian_filter(m, 1.0) * LIFT * (1 - WEAR * np.clip(worn * 0.7 + fine * 0.6 - 0.15, 0, 1))
            m = m[..., None]
            colour = colour ** DARK * (1 - m) + WHITE * m
        else:
            colour, H = wrapped(colour), wrapped(H[..., None])[..., 0]
        # Normals from the height, as glTF's (green up the picture); the disc's texels are about four times as wide.
        texel = TEXEL * (4 if name == 'platform' else 1)
        Hs = ndimage.gaussian_filter(H, 0.8, mode='wrap' if name != 'platform' else 'reflect')
        dy, dx = np.gradient(Hs * DEPTH / texel)
        n = np.dstack([-dx, dy, np.ones_like(H)])
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        one = np.ones(H.shape)
        F.write(f'{out}/{name}_albedo.png', np.dstack([colour, one]))
        F.write(f'{out}/{name}_normal.png', np.dstack([n * 0.5 + 0.5, one]))
        d = 0.55 + 0.45 * H
        F.write(f'{out}/{name}_height.png', np.dstack([d, d, d, one]))
        ao = 0.8 + 0.2 * H
        F.write(f'{out}/{name}_ao.png', np.dstack([ao, ao, ao, one]))


def retail(id):
    out = subprocess.run([ART, 'mesh', id] + (['--dat-dir', DAT] if DAT else []), capture_output=True, text=True, check=True)
    parts = {}
    for s in json.loads(out.stdout):
        c = s['corners']
        parts.setdefault(s['surface'], []).append(tuple(np.array([k[i] for k in c], float) for i in range(3)))
    parts = {k: tuple(np.concatenate([p[i] for p in v]) for i in range(3)) for k, v in parts.items()}
    disc = next((k for k in parts if SHEET.get(k) == 'platform'), None)
    if disc:
        parts[disc] = walls(*parts[disc])
    return parts


def walls(P, N, UV):
    """The disc's side walls drawn from the plain stone round the sigil: each corner at its own angle in retail's
    top-down picture places, its height setting how far out."""
    flat = np.repeat(np.ptp(P[:, 2].reshape(-1, 3), axis=1) < 0.01, 3)
    A, *_ = np.linalg.lstsq(np.c_[P[flat, :2], np.ones(flat.sum())], UV[flat], rcond=None)
    d = P[:, :2] @ A[:2]
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    top = P[:, 2].max()
    r = WALLS[0] + (WALLS[1] - WALLS[0]) * P[:, 2] / top
    UV = UV.copy()
    UV[~flat] = (A[2] + d * r[:, None])[~flat]
    return P, N, UV


def write_gltf(path, parts):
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
        return images.index(uri)
    for surface in sorted(parts):
        if surface not in SHEET and surface not in KEEP:
            sys.exit(f'{name}: surface 0x{surface:08X} has no sheet')
        v, n, uv = parts[surface]
        pos = (v[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        nor = (n[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        pos, nor, uv2, f = F.welded(pos, nor, uv.astype(np.float32))
        prims.append({'attributes': {
            'POSITION': add(pos, componentType=5126, count=len(pos), type='VEC3', min=pos.min(0).tolist(), max=pos.max(0).tolist()),
            'NORMAL': add(nor, componentType=5126, count=len(pos), type='VEC3'),
            'TEXCOORD_0': add(uv2, componentType=5126, count=len(pos), type='VEC2')},
            'indices': add(f, componentType=5125, count=int(f.size), type='SCALAR'), 'material': len(mats)})
        if surface in KEEP:
            mats.append({'name': f'0x{surface:08X}', 'extras': {'retail_surface': KEEP[surface]}})
            continue
        pic = SHEET[surface]
        mats.append({'name': pic, 'pbrMetallicRoughness': {
            'baseColorTexture': {'index': image(f'{pic}_albedo.png')}, 'metallicFactor': 0.0, 'roughnessFactor': ROUGH[pic]},
            'normalTexture': {'index': image(f'{pic}_normal.png')},
            'occlusionTexture': {'index': image(f'{pic}_ao.png')},
            'extras': {'height': {'index': image(f'{pic}_height.png')}}})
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
    return sum(len(p[0]) for p in parts.values()) // 3


def manifest(pack):
    """The models' [[model]] tables before the first variant table, replacing this script's earlier ones; a
    fingerprint already given is kept (pyreal-art fingerprint writes them)."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    add = ''
    for i in MODELS:
        m = re.search(r'\[\[model\]\]\nid = "' + i + r'"\n(fingerprint = "[^"]*"\n)?', t)
        prints = m.group(1) if m and m.group(1) else ''
        t = re.sub(r'\[\[model\]\]\nid = "' + i + r'"\n.*?\n(?=\[\[(?!model\.lod))', '', t, flags=re.S)
        add += f'''[[model]]
id = "{i}"
{prints}draws_on = "any"
author = "Generated with Gemini; laid on the game's meshes by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

[[model.lod]]
file = "{OUT}/{i}.gltf"

'''
    at = t.find('\n[[variant')
    open(path, 'w').write(t[:at + 1] + add + t[at + 1:])


if __name__ == '__main__':
    pack = sys.argv[1]
    out = os.path.join(pack, OUT)
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        os.remove(os.path.join(out, f))
    pictures(pack)
    for model in MODELS:
        print(model, write_gltf(os.path.join(out, f'{model}.gltf'), retail(model)), "triangles (retail's)")
    manifest(pack)
