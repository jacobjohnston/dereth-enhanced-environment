# The wooden double door's leaf (0x05002AA8, both leaves of 0x02000C9D): relief, roughness and a metal
# map at four times retail's texels, in millimetres at the leaf's own size, over the player's own
# picture. The leaf's bevelled edge and the crease inside it, the wood's grain running down it, the
# two scrolled hinges as forged plates with their scrolls raised, and the ring pull as a ring. The
# iron is told from the wood by its colour (cold against the wood's red); nothing of the picture's
# pixels goes into the pack. Replaces relief.py's material for the picture (run after it).
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
# door.py <pack folder> <the player's pictures>
import os, re, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import relief

TOOL = 'door.py'
ID = '0x05002AA8'
# How many texels of the maps to one of retail's, and the leaf's size in metres (across, down).
SCALE, SIZE = 4, (1.667, 2.970)
# Where the iron lies, in retail texels (x0, y0, x1, y1): the two hinges and the ring pull's rosette.
IRON = [(70, 14, 128, 84), (70, 164, 128, 234), (17, 104, 48, 154)]
# The ring in retail texels: its middle, its radii across and down, and the half-thickness of its bar.
RING = (32.75, 133.75, 12.25, 14.6, 1.6)
# Heights, metres: the bevel's rise over its width (retail texels), the crease inside it, the grain,
# the hinge plates, their scrolls raised and sunk, and the ring's most.
BEVEL, BEVEL_W, CREASE, GRAIN, PLATE, SCROLL, RING_H = 0.006, 8.0, 0.0015, 0.0005, 0.004, 0.0025, 0.009
# How deep the client's deepest relief reaches, metres (a height map's 0).
DEEPEST = 0.12
# Roughness: the wood, its crease, the iron and how much smoother it is worn bright, the ring.
WOOD, CREASED, IRON_ROUGH, WORN, RING_ROUGH = 0.72, 0.85, 0.5, 0.2, 0.35
# How many times brighter than the picture the iron is drawn.
BRIGHTEN = 2


def ramp(x, lo, hi):
    return np.clip((x - lo) / (hi - lo), 0, 1)


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def maps(a):
    """The leaf's height (metres), roughness and metal from the picture `a` at SCALE."""
    h, w = a.shape[:2]
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = (X + 0.5) / SCALE, (Y + 0.5) / SCALE
    R, B = a[..., 0], a[..., 2]
    L = (a * [0.3, 0.59, 0.11]).sum(-1)
    # The bevel all round and the crease just inside it.
    edge = np.minimum.reduce([u, w / SCALE - u, v, h / SCALE - v])
    hgt = BEVEL * smooth(edge / BEVEL_W) - CREASE * np.exp(-((edge - BEVEL_W - 0.7) / 0.5) ** 2)
    crease = np.exp(-((edge - BEVEL_W - 0.7) / 0.6) ** 2)
    # Grain: fine streaks down the leaf, a little of the picture's own streaks among them.
    rng = np.random.default_rng(2)
    streak = ndimage.gaussian_filter(rng.standard_normal((h, w)), (10 * SCALE, 0.35 * SCALE))
    own = ndimage.gaussian_filter(L - ndimage.gaussian_filter(L, 6 * SCALE), (3 * SCALE, 0.4 * SCALE))
    norm = lambda x: x / (np.percentile(np.abs(x), 95) + 1e-9)
    g = norm(0.75 * norm(streak) + 0.25 * norm(own))
    hgt += GRAIN * np.clip(g, -1.5, 1.5)
    # The iron: cold texels within the hinges and the rosette, closed and cleared of specks.
    inside = np.zeros((h, w), bool)
    for x0, y0, x1, y1 in IRON:
        inside[y0 * SCALE:y1 * SCALE, x0 * SCALE:x1 * SCALE] = True
    cold = 1 - ramp((R - B) / (R + 0.03), 0.22, 0.36)
    iron = (ndimage.gaussian_filter(cold, 0.6 * SCALE) > 0.5) & inside
    iron = ndimage.binary_closing(iron, iterations=2)
    lab, n = ndimage.label(iron)
    sizes = ndimage.sum(iron, lab, range(1, n + 1))
    iron = np.isin(lab, 1 + np.nonzero(sizes >= 6 * SCALE * SCALE)[0])
    depth = ndimage.distance_transform_edt(iron)
    soft = ndimage.gaussian_filter(iron.astype(np.float32), 0.5 * SCALE)
    # Its scrolls: bright iron raised, dark sunk, against the iron's middle.
    Li = ndimage.gaussian_filter(L, 0.5 * SCALE)
    lo, mid, hi = np.percentile(Li[iron], [5, 50, 95])
    scroll = np.clip((Li - mid) / (hi - lo + 1e-6) * 2, -1, 1)
    hgt += soft * (PLATE * smooth(depth / (1.5 * SCALE)) + SCROLL * scroll * smooth(depth / SCALE))
    # The ring, a bar bent round an oval, over the plate, only where the picture paints it iron.
    cx, cy, rx, ry, t = RING
    e = np.sqrt(((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2)
    d = (e - 1) * (rx + ry) / 2
    bar = np.clip(1 - (d / t) ** 2, 0, 1) * np.clip(ndimage.gaussian_filter(cold, 0.5 * SCALE) * 2 - 0.5, 0, 1)
    ring = RING_H * np.sqrt(bar)
    hgt = np.maximum(hgt, np.where(bar > 0, PLATE * 0.5 + ring, -1))
    ringed = np.clip(bar * 4, 0, 1)
    # Never metal over the wood's red, where the masks' soft edges reach past the iron.
    metal = np.maximum(soft, ringed) * np.clip(ndimage.gaussian_filter(cold, 0.3 * SCALE) * 2 - 0.4, 0, 1)
    rough = WOOD + 0.06 * np.clip(-g, -1, 1) + (CREASED - WOOD) * crease
    worn = IRON_ROUGH - WORN * ramp(Li, 0.3, 0.6)
    rough = rough * (1 - soft) + worn * soft
    rough = rough * (1 - ringed) + RING_ROUGH * ringed
    return hgt.astype(np.float32), np.clip(rough, 0, 1), np.clip(metal, 0, 1)


def write_maps(out, hgt, rough, metal):
    at = lambda part: os.path.join(out, f'{ID}_{part}.png')
    mx, my = SIZE[0] / hgt.shape[1], SIZE[1] / hgt.shape[0]
    one = np.ones(hgt.shape, np.float32)
    top = float(hgt.max())
    relief.grey(at('height'), np.clip(1 - (top - hgt) / DEEPEST, 0, 1))
    sx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) / 2 / mx
    sy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) / 2 / my
    s = np.minimum(1, relief.STEEPEST / (np.sqrt(sx * sx + sy * sy) + 1e-6))
    nx, ny = -sx * s, sy * s
    n = np.sqrt(nx * nx + ny * ny + 1)
    relief.write(at('normal'), np.dstack([nx / n / 2 + 0.5, ny / n / 2 + 0.5, 1 / n / 2 + 0.5, one]))
    cavity = ndimage.gaussian_filter(hgt, 1.5 * SCALE) - hgt
    relief.grey(at('occlusion'), 1 - np.clip(cavity / 0.003 * 0.35, 0, 0.35))
    relief.grey(at('roughness'), rough)
    relief.grey(at('metal'), metal)


def main(args):
    pack, pictures = args[:2]
    path = os.path.join(pack, 'manifest.toml')
    text = open(path).read()
    blocks = re.split(r'\n(?=\[\[)', text)
    k = next((i for i, b in enumerate(blocks) if b.startswith('[[material]]') and f'texture = "{ID}"' in b), None)
    if k is None:
        sys.exit(f'{ID}: no material from relief.py to replace')
    w, h = 128 * SCALE, 256 * SCALE
    a = relief.read(os.path.join(pictures, f'{ID}.png'), w, h)[..., :3]
    hgt, rough, metal = maps(a)
    write_maps(os.path.join(pack, 'materials'), hgt, rough, metal)
    b = blocks[k]
    keep = lambda key: re.search(rf'^{key} = .*$', b, re.M)[0]
    m = f'materials/{ID}'
    blocks[k] = '\n'.join([
        '[[material]]', f'texture = "{ID}"', keep('fingerprint'), keep('base_color'), 'keep_retail_picture = true',
        f'metal_map = "{m}_metal.png"', f'brighten = {BRIGHTEN}', f'normal = "{m}_normal.png"',
        f'roughness = "{m}_roughness.png"', f'occlusion = "{m}_occlusion.png"', f'height = "{m}_height.png"',
        'damp = 0.0', keep('grit'), keep('grit_repeat'), 'author = "Worked out from the player\'s own picture by door.py"',
        f'tool = "{TOOL}"', 'license = "CC0-1.0"']) + '\n'
    open(path, 'w').write('\n'.join(blocks))
    print(f'{ID}: {w}x{h}, iron {metal.mean():.2f}, relief {hgt.min() * 1000:.1f} to {hgt.max() * 1000:.1f} mm')


if __name__ == '__main__':
    main(sys.argv[1:])
