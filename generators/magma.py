# The magma picture 0x05002021 (the Rolling Ball of Death, the Elementals, the Guardian of the Monolith, Ashbane,
# the Salvaging Forge and a Wood Stove) as crusted magma glowing from its veins, in every palette laid over it.
# The client keeps drawing the game's picture, in the element's palette, under a height and normal generated with
# Gemini from it (magma/gemini.jpg: height left, normal right), made to tile. Roughness and occlusion follow the height.
# The glow map is the picture's vein network found in its own default palette, so each element's veins glow in
# their own tint. No retail pixel goes into the pack: only the mask.
# Writes End of Retail's and 2005's blocks (their fingerprints, fallback, damp and grit kept); run it after relief.py.
# Needs Python with numpy and scipy, and ImageMagick.
# magma.py <pack folder> <End of Retail pictures> <2005 pictures>
import os, re, subprocess, sys
import numpy as np
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = 'magma.py'
ID, N, BAND = '0x05002021', 512, 24
# A full texel's glow (Pyreal's glow), and the luminance over which a texel is vein: none below the first, full above the second.
GLOW, VEIN = 1.0, (0.13, 0.45)
# Each era: its maps' folder in the pack and the fingerprint its block names.
ERAS = {'eor': ('materials', 'picture 128x128 b9029e326ef59dc2'),
        '2005': ('materials/2005', 'picture 128x128 a03efea22e559582')}


def sheet(crop, c):
    raw = subprocess.run(['magick', os.path.join(HERE, 'magma', 'gemini.jpg'), '-crop', crop, '+repage', '-resize', f'{N}x{N}!',
                          '-colorspace', 'gray' if c == 1 else 'sRGB', '-depth', '16', '-endian', 'MSB', 'gray:-' if c == 1 else 'rgb:-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, '>u2').reshape(N, N, c).astype(np.float32).squeeze() / 65535


def picture(p):
    w, h = map(int, subprocess.run(['magick', 'identify', '-format', '%w %h', p], capture_output=True, text=True, check=True).stdout.split())
    out = subprocess.run(['magick', p, '-depth', '8', 'rgb:-'], capture_output=True, check=True).stdout
    return np.frombuffer(out, np.uint8).reshape(h, w, 3).astype(np.float32) / 255


def even(x):
    # Gemini's panels do not quite tile: each edge's jump is spread over a band either side.
    x = x.copy(); r = (1 - np.arange(BAND) / BAND) ** 2
    for ax in (1, 0):
        a = np.moveaxis(x, ax, 0); d = a[0] - a[-1]
        r1 = r.reshape((BAND,) + (1,) * (a.ndim - 1))
        a[:BAND] -= d / 2 * r1; a[-BAND:] += d / 2 * r1[::-1]
    return x


def vein(a):
    """How much each texel is glowing vein: its luminance through VEIN (the hot core, not the red round it), softened by a texel."""
    y = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    v = np.clip((y - VEIN[0]) / (VEIN[1] - VEIN[0]), 0, 1)
    v = v * v * (3 - 2 * v)
    return np.clip(0.7 * v + 0.3 * nd.gaussian_filter(v, 0.8, mode='wrap'), 0, 1)


def write(path, a, mode):
    subprocess.run(['magick', '-define', 'png:exclude-chunks=date,time', '-size', f'{a.shape[1]}x{a.shape[0]}', '-depth', '8',
                    f'{mode}:-', path], input=(np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes(), check=True)


def lay(manifest, sub, print_):
    """The era's [[material]] or [[variant.material]] for ID: its fingerprint, fallback, damp and grit kept, the rest this tool's."""
    text = open(manifest).read()
    blocks = re.split(r'\n(?=\[\[)', text)
    done = 0
    for k, b in enumerate(blocks):
        if f'texture = "{ID}"' in b and f'fingerprint = "{print_}"' in b:
            get = lambda key: next((l for l in b.split('\n') if l.startswith(key + ' = ')), None)
            blocks[k] = '\n'.join(l for l in [b.split('\n')[0], get('texture'), get('fingerprint'), get('base_color'),
                'keep_retail_picture = true', f'normal = "{sub}/{ID}_normal.png"', f'roughness = "{sub}/{ID}_roughness.png"',
                f'occlusion = "{sub}/{ID}_occlusion.png"', f'height = "{sub}/{ID}_height.png"',
                f'glow_map = "{sub}/{ID}_glow.png"', f'glow = {GLOW}', get('damp'), get('grit'), get('grit_repeat'),
                'author = "Height and normal generated with Gemini from the game\'s picture; tiled, with its glow map, by magma.py"',
                f'tool = "{TOOL}"', 'license = "CC0-1.0"', ''] if l is not None)
            done += 1
    if done != 1:
        sys.exit(f'{TOOL}: {done} blocks for {ID} with {print_}')
    open(manifest, 'w').write('\n'.join(blocks))


def main(args):
    pack, pics = args[0], {'eor': args[1], '2005': args[2]}
    h = nd.gaussian_filter(even(sheet('1000x1000+0+0', 1)), 0.5, mode='wrap')
    lo, hi = np.percentile(h, 0.5), np.percentile(h, 99.5); h = np.clip((h - lo) / (hi - lo), 0, 1)
    n = even(sheet('1000x1000+1000+0', 3) * 2 - 1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    # The crust rough, the sunk veins between its plates smoother and darker.
    seam = np.clip((0.3 - nd.gaussian_filter(h, 1.5, mode='wrap')) / 0.25, 0, 1)
    for era, (sub, print_) in ERAS.items():
        out = os.path.join(pack, sub)
        write(f'{out}/{ID}_height.png', h, 'gray')
        write(f'{out}/{ID}_normal.png', n / 2 + 0.5, 'rgb')
        write(f'{out}/{ID}_roughness.png', 0.85 - 0.35 * seam, 'gray')
        write(f'{out}/{ID}_occlusion.png', 1 - 0.35 * seam, 'gray')
        v = vein(picture(os.path.join(pics[era], f'{ID}.png')))
        write(f'{out}/{ID}_glow.png', v, 'gray')
        lay(os.path.join(pack, 'manifest.toml'), sub, print_)
        print(f'{era} {ID}: maps {N}, {np.mean(v > 0.5):.0%} of the picture vein, glow {GLOW}')


if __name__ == '__main__':
    main(sys.argv[1:])
