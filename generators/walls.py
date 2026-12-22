# Writes Holtburg's outside walls, the Colosseum and Gauntlet Vaults and Westwatch's mossy logs a height, normal,
# roughness and occlusion from walls/<picture>.jpg, each the height (left) and normal (right) generated with Gemini from
# that picture, which the client keeps drawing; a sheet of three panels has Gemini's colour first, left unused.
# walls.py <pack folder>
import os, re, subprocess, sys
import numpy as np
from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__))
PACK = sys.argv[1]
SCALE, BAND = 2, 12   # maps at twice the picture's size; each edge evened over BAND texels
THREE = {'0x05002753', '0x05002857', '0x0500138C', '0x05002D41'}   # the vaults' sheets: colour, height, normal
LOGS = {'0x050028E0', '0x050028E1'}   # Westwatch's mossy logs, each picture once round a 14 m log: maps at four times
# A round middle set below its ring: centre x, y and radii (parts of the picture) where it ends and its trench is; its
# strands cut where Gemini's height passes CUT, all at one height TOP over a floor GAP (the medallion's knot).
SINK = {'0x05002753': (0.511, 0.493, 0.126, 0.136, 0.18, 0.36, 0.45)}
STRAND = 12.0   # the strands' edges' slope, height per texel at 512, as a normal
def load(src, crop, w, h, c):
    raw = subprocess.run(['magick', src, '-crop', crop, '+repage', '-resize', f'{w}x{h}!', '-colorspace', 'gray' if c == 1 else 'sRGB',
                          '-depth', '16', '-endian', 'MSB', 'gray:-' if c == 1 else 'rgb:-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, '>u2').reshape(h, w, c).astype(np.float32).squeeze() / 65535
def even(x):
    # Gemini's panels do not quite tile: each edge's jump is spread over a band either side.
    x = x.copy(); r = (1 - np.arange(BAND) / BAND) ** 2
    for ax in (1, 0):
        a = np.moveaxis(x, ax, 0); d = a[0] - a[-1]
        r1 = r.reshape((BAND,) + (1,) * (a.ndim - 1))
        a[:BAND] -= d / 2 * r1; a[-BAND:] += d / 2 * r1[::-1]
    return x
def write(path, a, mode):
    subprocess.run(['magick', '-define', 'png:exclude-chunks=date,time', '-size', f'{a.shape[1]}x{a.shape[0]}', '-depth', '8',
                    f'{mode}:-', path], input=(np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes(), check=True)
path = os.path.join(PACK, 'manifest.toml'); text = open(path).read()
blocks = re.split(r'\n(?=\[\[)', text)
# Pictures relief.py draws flat get a material of their own (walls/new.tsv); `pyreal-art fingerprint` then names them.
new = {}
for line in open(os.path.join(HERE, 'walls', 'new.tsv')):
    if line.strip() and not line.startswith('#'):
        id, size, rgb = line.rstrip('\n').split('\t')
        new[id] = tuple(map(int, size.split('x'))), tuple(int(v) for v in rgb.split(','))
for name in sorted(f for f in os.listdir(os.path.join(HERE, 'walls')) if f.endswith('.jpg')):
    id = name[:-4]; src = os.path.join(HERE, 'walls', name)
    k = next((k for k, b in enumerate(blocks) if b.startswith('[[material]]') and f'texture = "{id}"' in b
              and f'base_color = "materials/{id}_fallback.png"' in b), None)
    if k is None and id in new:
        (pw, ph), rgb = new[id]
        write(os.path.join(PACK, 'materials', f'{id}_fallback.png'), np.full((4, 4, 3), rgb, np.float32) / 255, 'rgb')
        blocks.append(f'[[material]]\ntexture = "{id}"\nbase_color = "materials/{id}_fallback.png"\ndamp = 0.0\n'); k = len(blocks) - 1
    if k is None:
        sys.exit(f'walls.py: no End of Retail [[material]] for {id}')
    b = blocks[k]
    m = re.search(r'fingerprint = "picture (\d+)x(\d+)', b)
    pw, ph = map(int, m.groups()) if m else new[id][0]
    w, h = (pw * 4, ph * 4) if id in LOGS else (pw * SCALE, ph * SCALE)
    sw, sh = map(int, subprocess.run(['magick', 'identify', '-format', '%w %h', src], capture_output=True, text=True, check=True).stdout.split())
    # Three panels are cut a few texels in from their seams.
    k3 = id in THREE
    pc, cut = (sw // 3, 3) if k3 else (sw // 2, 0)
    hp, np_ = f'{pc - 2 * cut}x{sh}+{(pc if k3 else 0) + cut}+0', f'{pc - 2 * cut}x{sh}+{(2 if k3 else 1) * pc + cut}+0'
    hgt = nd.gaussian_filter(even(load(src, hp, w, h, 1)), 0.5, mode='wrap')
    lo, hi = np.percentile(hgt, 0.5), np.percentile(hgt, 99.5); hgt = np.clip((hgt - lo) / (hi - lo), 0, 1)
    n = even(load(src, np_, w, h, 3) * 2 - 1)
    if id in SINK:
        cx, cy, r0, r1, gap, top, edge = SINK[id]
        yy, xx = (np.mgrid[0:h, 0:w] + 0.5) / np.array([h, w])[:, None, None]
        m = np.clip((r1 - np.hypot(xx - cx, yy - cy)) / (r1 - r0), 0, 1)
        strand = np.clip((nd.gaussian_filter(hgt, 0.8 * w / 512) - edge) / 0.12 + 0.5, 0, 1)
        knot = gap + (top - gap) * strand
        hgt = hgt * (1 - m) + knot * m
        sy, sx = np.gradient(knot)
        kn = np.dstack([-sx * STRAND * w / 512, sy * STRAND * w / 512, np.ones_like(knot)])
        kn /= np.linalg.norm(kn, axis=-1, keepdims=True)
        n = n * (1 - m[..., None]) + kn * m[..., None]
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    # A normal channel leaning against the height's own slope (Gemini's thatch) is turned round.
    sy, sx = np.gradient(nd.gaussian_filter(hgt, 1.0, mode='wrap'))
    for ch, slope in ((0, -sx), (1, sy)):
        if np.sum((n[..., ch] - n[..., ch].mean()) * (slope - slope.mean())) < 0:
            n[..., ch] = -n[..., ch]; print(id, 'turned', 'xy'[ch])
    # The stone a little smoother than its joints, and only the joints darkened.
    joint = np.clip((0.3 - nd.gaussian_filter(hgt, 1.0, mode='wrap')) / 0.25, 0, 1)
    out = os.path.join(PACK, 'materials')
    write(f'{out}/{id}_height.png', hgt, 'gray')
    write(f'{out}/{id}_normal.png', n / 2 + 0.5, 'rgb')
    write(f'{out}/{id}_roughness.png', 0.86 + 0.1 * joint, 'gray')
    write(f'{out}/{id}_occlusion.png', 1 - 0.3 * joint, 'gray')
    get = lambda key: next((l for l in b.split('\n') if l.startswith(key + ' = ')), None)
    blocks[k] = '\n'.join(l for l in ['[[material]]', get('texture'), get('fingerprint'), get('base_color'), 'keep_retail_picture = true',
        f'normal = "materials/{id}_normal.png"', f'roughness = "materials/{id}_roughness.png"', f'occlusion = "materials/{id}_occlusion.png"',
        f'height = "materials/{id}_height.png"', get('damp'), get('grit'), get('grit_repeat'),
        f'author = "Height and normal generated with Gemini from the {"vault" if id in THREE else "log" if id in LOGS else "wall"}\'s picture; tiled by walls.py"',
        'tool = "walls.py"', 'license = "CC0-1.0"', ''] if l is not None)
    print(id, f'{w}x{h}')
open(path, 'w').write('\n'.join(blocks))
