# Two of Aerfalle Keep's pieces wearing pictures generated with Gemini (aerfalle_gemini/*.jpeg, each four quarters:
# colour, normal, height and occlusion), their colours matched to the game's for each (MATCH): the
# tattered banner (0x02000186) as retail's card cut out round the hide, its rod and horns; and the hanging chain
# (gfx 0x01000E0E) as two crossed cut-out cards, its links at the game's size. Within five times retail's triangles.
# Needs Python with numpy and scipy, ImageMagick (`magick`), and pyreal-art (ART, else on the PATH) with End of
# Retail's files (DAT).
# aerfalle_gemini.py <pack folder>
import json, os, re, subprocess, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F

TOOL = 'aerfalle_gemini.py'
OUT = 'aerfalle_gemini'
ART = os.environ.get('ART', 'pyreal-art')
DAT = os.environ.get('DAT', '')
SRC = os.path.join(HERE, 'aerfalle_gemini')
UP = np.array([0.0, 0.0, 1.0])
# The game's colours: each channel's 2, 10, 50, 90 and 98% texels in the picture each stands for (its dark surround
# left out).
MATCH = {
    'banner': [[0.086, 0.043, 0.016], [0.153, 0.067, 0.016], [0.275, 0.184, 0.067], [0.498, 0.376, 0.204], [0.616, 0.49, 0.337]],
    'chain': [[0.086, 0.098, 0.078], [0.184, 0.176, 0.153], [0.349, 0.341, 0.337], [0.659, 0.656, 0.682], [0.89, 0.886, 0.882]],
}
# Each picture's size here, its roughness and metal, and how deep its relief.
LOOK = {'banner': (512, 0.85, 0.0, 0.003), 'chain': (256, 0.45, 0.85, 0.004)}
LIMITS = {'banner': 10, 'chain': 10}


def load(p):
    w, h = map(int, subprocess.run(['magick', 'identify', '-format', '%w %h', p], capture_output=True, text=True, check=True).stdout.split())
    out = subprocess.run(['magick', p, '-depth', '8', 'rgb:-'], capture_output=True, check=True).stdout
    return np.frombuffer(out, np.uint8).reshape(h, w, 3).astype(float) / 255


def quarters(name):
    """A sheet's colour, height and occlusion quarters."""
    a = load(os.path.join(SRC, f'{name}.jpeg'))
    h, w = a.shape[0] // 2, a.shape[1] // 2
    return a[:h, :w], a[h:, :w].mean(-1), a[h:, w:].mean(-1)


def resized(a, w, h):
    zoom = (h / a.shape[0], w / a.shape[1]) + ((1,) if a.ndim == 3 else ())
    return ndimage.zoom(a, zoom, order=1)


def picture(name, cut=False):
    """A picture from its sheet in the game's colours; `cut` takes the hide or iron alone, its dark surround clear."""
    col, H, ao = quarters(name)
    n, rough, metal, depth = LOOK[name]
    w, h = (n, n) if col.shape[0] == col.shape[1] else (n, 2 * n)
    col, H, ao = resized(col, w, h), resized(H, w, h), resized(ao, w, h)
    alpha = np.ones((h, w))
    if cut:
        alpha = (ndimage.gaussian_filter(H, 1.0) > 0.08).astype(float)
        alpha = ndimage.binary_opening(alpha > 0.5, iterations=1).astype(float)
    t, keep = np.array(MATCH[name]), alpha > 0.5
    for c in range(3):
        col[..., c] = np.interp(col[..., c], np.percentile(col[..., c][keep], [2, 10, 50, 90, 98]), t[:, c])
    m = dict(repeat=None, depth=depth, albedo=np.clip(col, 0, 1), H=H, rough=np.full((h, w), rough),
             metal=np.full((h, w), metal), ao=0.4 + 0.6 * ao / max(ao.max(), 1e-3))
    if cut:
        m['alpha'] = alpha
    return m


def retail(i):
    out = subprocess.run([ART, 'mesh', i] + (['--dat-dir', DAT] if DAT else []), capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


# --- The banner and the chain --------------------------------------------------------------------------------------

def banner():
    """Retail's card, the hide and its rod and horns cut out of the picture over it, seen from both sides."""
    mesh = F.Mesh()
    q = [(-0.6, 0.0, 0.11), (0.55, 0.0, 0.11), (0.55, 0.0, 2.61), (-0.6, 0.0, 2.61)]
    mesh.add('banner', np.array([q[0], q[1], q[2], q[0], q[2], q[3]]), np.tile([0.0, -1.0, 0.0], (6, 1)),
             np.array([(0, 1), (1, 1), (1, 0), (0, 1), (1, 0), (0, 0)]))
    return mesh


CHAIN_TILE = 0.3  # metres a sheet's two links cover, as the game's card draws four in 0.6 m


def chain():
    """Two crossed cards at retail's width and length, the links cut out, the picture repeating down them."""
    mesh = F.Mesh()
    v = 0.6 / CHAIN_TILE
    for s, n in (((1, 0, 0), (0, -1, 0)), ((0, 1, 0), (1, 0, 0))):
        s = np.array(s, float) * 0.05
        a, b = np.array([0, 0, -0.3]), np.array([0, 0, 0.3])
        q = [a - s, a + s, b + s, b - s]
        mesh.add('chain', np.array([q[0], q[1], q[2], q[0], q[2], q[3]]), np.tile(n, (6, 1)),
                 np.array([(0, v), (1, v), (1, 0), (0, v), (1, 0), (0, 0)]))
    return mesh


PIECES = {
    'banner': (banner, ['0x02000186', '0x0100061D']),
    'chain': (chain, ['0x01000E0E']),
}


def manifest(pack):
    """The pieces' [[model]] tables before the first variant table, replacing this script's earlier ones; a
    fingerprint already given is kept (pyreal-art fingerprint writes them)."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    add = ''
    for name, (_, ids) in PIECES.items():
        for i in ids:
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
file = "{OUT}/{name}.gltf"

'''
    at = t.find('\n[[variant')
    open(path, 'w').write(t[:at + 1] + add + t[at + 1:])


if __name__ == '__main__':
    pack = sys.argv[1]
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    F.TOOL, F.OUT = TOOL, OUT
    F.MATERIALS = {k: dict(picture=k, repeat=None) for k in LOOK}
    F.MATERIALS['banner']['cut'] = 0.5
    F.MATERIALS['chain']['cut'] = 0.5
    for name in LOOK:
        F.save(pack, name, picture(name, cut=name in ('banner', 'chain')))
    for name, (build, ids) in PIECES.items():
        count = F.write_gltf(os.path.join(pack, OUT, f'{name}.gltf'), build(), weld=True)
        if count > LIMITS[name]:
            sys.exit(f'{name}: {count} triangles, over {LIMITS[name]}')
        print(name, count, 'triangles', f'(at most {LIMITS[name]})')
    manifest(pack)
