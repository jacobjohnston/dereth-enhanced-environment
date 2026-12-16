# Writes Holtburg's outside walls a height, normal, roughness and occlusion from walls/<picture>.jpg, each the height
# (left) and normal (right) generated with Gemini from that picture, which the client keeps drawing. walls.py <pack folder>
import os, re, subprocess, sys
import numpy as np
from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__))
PACK = sys.argv[1]
SCALE, BAND = 2, 12   # maps at twice the picture's size; each edge evened over BAND texels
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
    w, h = pw * SCALE, ph * SCALE
    sw, sh = map(int, subprocess.run(['magick', 'identify', '-format', '%w %h', src], capture_output=True, text=True, check=True).stdout.split())
    hgt = nd.gaussian_filter(even(load(src, f'{sw // 2}x{sh}+0+0', w, h, 1)), 0.5, mode='wrap')
    lo, hi = np.percentile(hgt, 0.5), np.percentile(hgt, 99.5); hgt = np.clip((hgt - lo) / (hi - lo), 0, 1)
    n = even(load(src, f'{sw // 2}x{sh}+{sw // 2}+0', w, h, 3) * 2 - 1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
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
        'author = "Height and normal generated with Gemini from the wall\'s picture; tiled by walls.py"',
        'tool = "walls.py"', 'license = "CC0-1.0"', ''] if l is not None)
    print(id, f'{w}x{h}')
open(path, 'w').write('\n'.join(blocks))
