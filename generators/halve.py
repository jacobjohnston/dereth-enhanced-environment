# Halves a material's maps where its normal holds no detail finer than half its size: halved and
# enlarged again, the normal's red and green must come back within TOLERANCE (root mean square, 0..1),
# so the pack drops texels that only repeat their neighbours. Halves once, never below LEAST texels a
# side. The normal, height, occlusion, roughness and metal maps halve together.
# armor.py calls it for each picture it makes. Run alone, it halves a pack's maps as armor.py left
# them: run it once, as each run halves what still allows it.
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
# halve.py <pack folder> [--tool armor.py] [--only <id,id>]
import os, re, subprocess, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import relief
from relief import option
TOLERANCE = 0.01
LEAST = 32
PARTS = ('normal', 'height', 'occlusion', 'roughness', 'metal')

def load(path):
    w, h = map(int, subprocess.run(['identify', '-format', '%w %h', path], capture_output=True, text=True, check=True).stdout.split())
    raw = subprocess.run(['magick', path, '-depth', '8', 'rgba:-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 4).astype(np.float32) / 255

def half(a):
    """`a` at half its size, each texel the mean of four."""
    h, w = a.shape[:2]
    return a.reshape(h // 2, 2, w // 2, 2, -1).mean((1, 3))

def lossless(n):
    """Whether the normal `n` comes back within TOLERANCE from half its size."""
    h, w = n.shape[:2]
    if h % 2 or w % 2 or min(h, w) // 2 < LEAST:
        return False
    back = np.stack([ndimage.zoom(half(n)[..., c], 2, order=1, mode='grid-wrap', grid_mode=True) for c in (0, 1)], -1)
    return float(np.sqrt(((back - n[..., :2]) ** 2).mean())) < TOLERANCE

def material(normal):
    """Halve the maps beside the normal map `normal` where it allows; their new size, or None."""
    at = lambda part: normal.replace('_normal.png', f'_{part}.png')
    if not os.path.exists(normal):
        return None
    maps = {p: load(at(p)) for p in PARTS if os.path.exists(at(p))}
    if not lossless(maps['normal']):
        return None
    maps = {p: half(a) for p, a in maps.items()}
    v = maps['normal'][..., :3] * 2 - 1
    v /= np.linalg.norm(v, axis=-1, keepdims=True) + 1e-6
    maps['normal'][..., :3] = v / 2 + 0.5
    for p, a in maps.items():
        a[..., 3] = 1
        if p == 'normal':
            relief.write(at(p), a)
        else:
            relief.grey(at(p), a[..., 0])
    return maps['normal'].shape[1], maps['normal'].shape[0]

def main(args):
    pack = args[0]
    tool = option(args, '--tool', 'armor.py')
    only = option(args, '--only', None)
    normals = set()
    for block in re.split(r'\n(?=\[\[)', open(os.path.join(pack, 'manifest.toml')).read()):
        n = re.search(r'^normal = "([^"]+_normal\.png)"', block, re.M)
        t = re.search(r'^texture = "([^"]+)"', block, re.M)
        if n and re.search(r'^tool = "' + re.escape(tool) + '"', block, re.M) and (not only or (t and t.group(1) in only.split(','))):
            normals.add(n.group(1))
    halved = 0
    for path in sorted(normals):
        side = material(os.path.join(pack, path))
        if side:
            halved += 1
            print(path, f'{side[0]}x{side[1]}')
    print(f'{halved} of {len(normals)} materials halved')

if __name__ == '__main__':
    main(sys.argv[1:])
