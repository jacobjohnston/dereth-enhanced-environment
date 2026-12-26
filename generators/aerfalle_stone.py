# Aerfalle Keep's stone props on retail's own meshes, with stone pictures generated with Gemini: the torch
# sconce (setups 0x020005C3, 0x020005C0), the 6 m pillar (graphics object 0x01000DED), the small dolmen
# (0x02000418), the font (0x02000116) and the fountain (0x0200027F).
# The developer had Gemini reimagine the stone pictures these draw; each sheet in aerfalle_stone/ holds a
# picture's colour, height and normal panels side by side. Each is laid where the game lays its own picture, so
# the blocks, the carved band and the face land where the game's do. The roots' sides are blended into each
# other so they repeat across a face. The water keeps its own surface, which Pyreal draws as water. Every point,
# triangle and picture place is retail's; each face takes its own flat normal.
# Needs Python with numpy, ImageMagick (`magick`), and pyreal-art (ART, else on the PATH) with End of Retail's
# files (DAT).
# aerfalle_stone.py <pack folder>
import json, os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import quantise  # noqa: E402
import lean_pictures  # noqa: E402

TOOL = 'aerfalle_stone.py'
OUT = 'aerfalle_stone'
ART = os.environ.get('ART', 'pyreal-art')
DAT = os.environ.get('DAT', '')
# Each model and the ids drawn with it.
MODELS = {'0x020005C3': ['0x020005C3', '0x020005C0'], '0x01000DED': ['0x01000DED'], '0x02000418': ['0x02000418'],
          '0x02000116': ['0x02000116'], '0x0200027F': ['0x0200027F']}
# Retail's surfaces and the sheet drawn for each; the water keeps its own.
SHEET = {0x08000102: 'block', 0x080001A2: 'roots', 0x08000070: 'rock', 0x080001A0: 'face'}
WATER = 0x080001A1
WATER_AT = 2  # its index on both fountains, the same in every era
# Each sheet's three panels (colour, height, normal): left edges, top, width and height, inside Gemini's borders.
PANELS = (2, 669, 1336)
TOP, PW, PH = 1, 662, 664
SIDE = 1024
# Texels blended across the roots' left and right sides, of SIDE.
BLEND = 48
ROUGH = {'block': 0.88, 'roots': 0.86, 'rock': 0.9, 'face': 0.86}


def panel(path, k):
    """A sheet's panel k, resized to SIDE."""
    out = subprocess.run(['magick', path, '-crop', f'{PW}x{PH}+{PANELS[k]}+{TOP}', '+repage', '-filter', 'Lanczos',
                          '-resize', f'{SIDE}x{SIDE}!', '-depth', '8', 'rgb:-'], capture_output=True, check=True).stdout
    return np.frombuffer(out, np.uint8).reshape(SIDE, SIDE, 3).astype(np.float32) / 255


def wrapped(a):
    """Its left and right sides blended into each other, so it repeats across."""
    t = (np.arange(BLEND) + 0.5) / BLEND
    left, right = a[:, :BLEND].copy(), a[:, -BLEND:].copy()
    w = (0.5 - 0.5 * t)[None, :, None]
    # Each side takes in the other's texels beside the join, fading to its own away from it.
    a[:, :BLEND] = left * (1 - w) + right * w
    a[:, -BLEND:] = right * (1 - w[:, ::-1]) + left * w[:, ::-1]
    return a


def pictures(pack, names):
    out = os.path.join(pack, OUT)
    for name in sorted(names):
        sheet = os.path.join(HERE, OUT, f'{name}.jpg')
        colour, height, normal = (panel(sheet, k) for k in range(3))
        if name == 'roots':
            colour, height, normal = wrapped(colour), wrapped(height), wrapped(normal)
        n = normal * 2 - 1
        n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-6
        H = height.mean(-1)
        lo, hi = np.percentile(H, [1, 99])
        H = np.clip((H - lo) / (hi - lo), 0, 1)
        one = np.ones(H.shape, np.float32)
        F.write(f'{out}/{name}_albedo.png', np.dstack([colour, one]))
        F.write(f'{out}/{name}_normal.png', np.dstack([n * 0.5 + 0.5, one]))
        # Shallow, as rockgen.py's, so the walk through its depth casts no specks of self-shadow.
        d = 0.55 + 0.45 * H
        F.write(f'{out}/{name}_height.png', np.dstack([d, d, d, one]))
        ao = 0.62 + 0.38 * H
        F.write(f'{out}/{name}_ao.png', np.dstack([ao, ao, ao, one]))


def retail(id):
    out = subprocess.run([ART, 'mesh', id] + (['--dat-dir', DAT] if DAT else []), capture_output=True, text=True, check=True)
    parts = {}
    for s in json.loads(out.stdout):
        c = s['corners']
        P = np.array([k[0] for k in c], float); N = np.array([k[1] for k in c], float); UV = np.array([k[2] for k in c], float)
        if s['surface'] != WATER:
            # Each face its own flat normal.
            T = P.reshape(-1, 3, 3)
            n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
            N = np.repeat(n / np.linalg.norm(n, axis=1, keepdims=True), 3, 0)
        parts.setdefault(s['surface'], []).append((P, N, UV))
    return {k: tuple(np.concatenate([p[i] for p in v]) for i in range(3)) for k, v in parts.items()}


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
        v, n, uv = parts[surface]
        pos = (v[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        nor = (n[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        pos, nor, uv2, f = F.welded(pos, nor, uv.astype(np.float32))
        prims.append({'attributes': {
            'POSITION': add(pos, componentType=5126, count=len(pos), type='VEC3', min=pos.min(0).tolist(), max=pos.max(0).tolist()),
            'NORMAL': add(nor, componentType=5126, count=len(pos), type='VEC3'),
            'TEXCOORD_0': add(uv2, componentType=5126, count=len(pos), type='VEC2')},
            'indices': add(f, componentType=5125, count=int(f.size), type='SCALAR'), 'material': len(mats)})
        if surface == WATER:
            mats.append({'name': 'water', 'extras': {'retail_surface': WATER_AT}})
            continue
        if surface not in SHEET:
            sys.exit(f'{name}: surface 0x{surface:08X} has no sheet')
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
    for model, ids in MODELS.items():
        for i in ids:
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
file = "{OUT}/{model}.gltf"

'''
    at = t.find('\n[[variant')
    open(path, 'w').write(t[:at + 1] + add + t[at + 1:])


if __name__ == '__main__':
    pack = sys.argv[1]
    out = os.path.join(pack, OUT)
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        os.remove(os.path.join(out, f))
    meshes = {model: retail(model) for model in MODELS}
    pictures(pack, {SHEET[s] for parts in meshes.values() for s in parts if s != WATER})
    for model, parts in meshes.items():
        print(model, write_gltf(os.path.join(out, f'{model}.gltf'), parts), "triangles (retail's)")
    manifest(pack)
