# Writes End of Retail's road (0x05001458) a height, normal, roughness and occlusion from road/gemini.jpg, the
# height (left) and normal (right) generated with Gemini from the road's picture, which the client keeps drawing.
# road.py <pack folder>
import os, re, subprocess, sys
import numpy as np
from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__))
PACK = sys.argv[1]
ID, N, BAND = '0x05001458', 512, 24
SUB = 'materials/eor'
FALLBACK = (112, 116, 105)   # the road picture's average colour, for a client without depth mapping
def load(crop, c):
    raw = subprocess.run(['magick', os.path.join(HERE, 'road', 'gemini.jpg'), '-crop', crop, '+repage', '-resize', f'{N}x{N}!',
                          '-colorspace', 'gray' if c == 1 else 'sRGB', '-depth', '16', '-endian', 'MSB', 'gray:-' if c == 1 else 'rgb:-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, '>u2').reshape(N, N, c).astype(np.float32).squeeze() / 65535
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
h = nd.gaussian_filter(even(load('1000x1000+0+0', 1)), 0.5, mode='wrap')
lo, hi = np.percentile(h, 0.5), np.percentile(h, 99.5); h = np.clip((h - lo) / (hi - lo), 0, 1)
n = even(load('1000x1000+1000+0', 3) * 2 - 1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
# The stone a little smoother than the grout, and only the grout darkened.
grout = np.clip((0.35 - nd.gaussian_filter(h, 1.0, mode='wrap')) / 0.25, 0, 1)
out = os.path.join(PACK, SUB); os.makedirs(out, exist_ok=True)
write(f'{out}/{ID}_height.png', h, 'gray')
write(f'{out}/{ID}_normal.png', n / 2 + 0.5, 'rgb')
write(f'{out}/{ID}_roughness.png', 0.88 + 0.08 * grout, 'gray')
write(f'{out}/{ID}_occlusion.png', 1 - 0.3 * grout, 'gray')
write(f'{out}/{ID}_fallback.png', np.full((4, 4, 3), FALLBACK, np.float32) / 255, 'rgb')
# The road's End of Retail [[material]]: its fingerprint, damp and grit kept, the rest this tool's.
path = os.path.join(PACK, 'manifest.toml'); text = open(path).read()
blocks = re.split(r'\n(?=\[\[)', text)
for k, b in enumerate(blocks):
    if b.startswith('[[material]]') and f'texture = "{ID}"' in b and f'base_color = "{SUB}/{ID}_fallback.png"' in b:
        get = lambda key: next((l for l in b.split('\n') if l.startswith(key + ' = ')), None)
        blocks[k] = '\n'.join(l for l in ['[[material]]', get('texture'), get('fingerprint'),
            f'base_color = "{SUB}/{ID}_fallback.png"', 'keep_retail_picture = true', f'normal = "{SUB}/{ID}_normal.png"',
            f'roughness = "{SUB}/{ID}_roughness.png"', f'occlusion = "{SUB}/{ID}_occlusion.png"', f'height = "{SUB}/{ID}_height.png"',
            get('damp'), get('grit'), get('grit_repeat'),
            'author = "Height and normal generated with Gemini from the road\'s picture; tiled by road.py"',
            'tool = "road.py"', 'license = "CC0-1.0"', ''] if l is not None)
        break
else:
    sys.exit(f'road.py: no End of Retail [[material]] for {ID} in {path}')
open(path, 'w').write('\n'.join(blocks))
