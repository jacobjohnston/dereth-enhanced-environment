# The tuskers' pictures (their fur, faces, tusks and armour, the Tusker King's and the snow tuskers'): each a height and
# normal from tuskers/<picture>.jpg, the height (left) and normal (right) generated with Gemini from that picture,
# which the client keeps drawing. What each texel is made of comes from the picture: its palette's parts where a
# clothing table tints them (steel, leather, fur), the grey of its steel where none does (the king's). That gives the
# metal map and the roughness; occlusion follows the height. No retail pixel goes into the pack.
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
# tuskers.py <pack folder> <the player's pictures> <their palette indices> [--masks <folder>]
# The pictures and indices are armor.py's. Run it after relief.py and armor.py, whose materials it takes the place of.
import os, re, subprocess, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fallback as FALLBACK
import relief
from armor import BRIGHTEN, KINDS, RANGE, SMOOTHEST, ROUGHEST, indices
from masonry import blur
from recipes import crevices

TOOL = 'tuskers.py'
# Maps are SCALE times their picture, no side past MOST, and never smaller than the picture.
SCALE, MOST = 4, 512
# How much of Gemini's slopes is kept, by what a texel is made of: fur's strands are fine and many.
SLOPE = {'fur': 0.6, 'skin': 0.7, 'bone': 0.7, 'leather': 0.8, 'plate': 0.8, 'rock': 0.8}
ROUGH = {k: KINDS[k][1] for k in ('fur', 'skin', 'bone', 'leather', 'plate')} | {'rock': 0.9}
# How much smoother than its kind the highest texels are, and rougher the lowest: worn edges, grimy hollows.
WORN = {'plate': 0.16, 'leather': 0.10, 'bone': 0.12, 'skin': 0.10, 'fur': 0.05, 'rock': 0.06}
# The palette entries a clothing table tints as an armoured tusker's steel and leather; the rest is the kind beside.
STEEL, STRAPS = (384, 640), (640, 896)
PARTS = {'1A24': 'fur', '1A25': 'fur', '1A26': 'fur', '1A27': 'fur', '1A28': 'fur', '1A29': 'fur', '1A2A': 'fur', '1A2B': 'fur',
         '1A2C': 'fur', '1A2D': 'fur', '1A2E': 'fur', '1A2F': 'fur', '1A30': 'bone', '1A31': 'skin', '1A32': 'skin', '1A33': 'skin',
         '1A34': 'skin', '1A35': 'fur', '1A36': 'fur', '1A37': 'plate', '1A38': 'fur', '1A39': 'leather', '1A3A': 'plate',
         '1A3B': 'fur', '1A3C': 'bone', '208B': 'plate', '208C': 'plate'}
# Pictures no palette part tells apart: the kind of what is painted grey, and of the rest.
GREY = {'208E': ('plate', 'fur'), '2092': ('plate', 'leather'), '2094': ('plate', 'plate'), '2095': ('plate', 'leather'),
        '2090': ('fur', 'fur'), '208D': ('fur', 'fur'), '208F': ('bone', 'bone'), '2091': ('skin', 'skin'), '2093': ('bone', 'bone'), '2096': ('bone', 'bone'),
        '19D7': ('rock', 'rock'), '2FEB': ('fur', 'fur'), '2FEC': ('fur', 'fur'), '2FED': ('fur', 'fur')}
# The king's pictures drawn over a tusker's: what is not grey is what the tusker's palette says it is.
TWIN = {'208E': '1A2D', '2092': '1A27'}
# The king's helm is painted green over its steel.
GREEN = {'2090': 'plate'}
# Smaller copies of these drawings (the young tuskers'): each takes its maps from the larger one's sheet.
COPIES = {'1BA8': '208D', '1BAB': '2092', '1BAC': '1A28', '1BAE': '1A2A', '1BB1': '208E', '1BB4': '208F', '1BB5': '1A31',
          '1BB8': '2091', '1BB9': '1A35', '1BBB': '1A37', '1BBC': '1A38', '1BBE': '2094'}
# A picture that repeats: its sheet's edges are evened so it tiles.
TILES, BAND = {'19D7'}, 12
# The thumb claw's sheet has the claw's edge at the first share of its width, its picture at the second.
EDGE = {'1A30': (0.63, 0.70)}


def panel(id, side, w, h, c):
    """One panel of a sheet (0 its height, 1 its normal) at the maps' size."""
    src = os.path.join(HERE, 'tuskers', f'0x0500{id}.jpg')
    sw, sh = map(int, subprocess.run(['magick', 'identify', '-format', '%w %h', src], capture_output=True, text=True, check=True).stdout.split())
    raw = subprocess.run(['magick', src, '-crop', f'{sw // 2}x{sh}+{side * sw // 2}+0', '+repage', '-resize', f'{w}x{h}!',
                          '-colorspace', 'gray' if c == 1 else 'sRGB', '-depth', '16', '-endian', 'MSB', 'gray:-' if c == 1 else 'rgb:-'],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, '>u2').reshape(h, w, c).astype(np.float32) / 65535
    if id in EDGE:
        at, to = EDGE[id]
        u = (np.arange(w) + 0.5) / w
        x = np.where(u < to, u * at / to, at + (u - to) * (1 - at) / (1 - to)) * w - 0.5
        a = np.dstack([ndimage.map_coordinates(a[..., k], np.meshgrid(np.arange(h), x, indexing='ij'), order=1, mode='nearest') for k in range(c)])
    if id in TILES:
        r = (1 - np.arange(BAND) / BAND) ** 2
        for ax in (0, 1):
            b = np.moveaxis(a, ax, 0); d = b[0] - b[-1]
            b[:BAND] -= d / 2 * r[:, None, None]; b[-BAND:] += d / 2 * r[::-1, None, None]
    return a


def kinds(id, pictures, idx_dir, w, h):
    """What each texel is made of."""
    if id in PARTS:
        idx = indices(os.path.join(idx_dir, f'0500{id}.idx'), w, h)
        kind = np.full((h, w), PARTS[id], dtype=object)
        if PARTS[id] != 'plate':
            for (lo, hi), k in ((STEEL, 'plate'), (STRAPS, 'leather')):
                kind[(idx >= lo) & (idx < hi)] = k
        return kind
    grey, rest = GREY[id]
    kind = kinds(TWIN[id], pictures, idx_dir, w, h) if id in TWIN else np.full((h, w), rest, dtype=object)
    kind[kind == grey] = rest
    a = relief.read(os.path.join(pictures, f'0x0500{id}.png'), w, h)[..., :3]
    px = w / PICTURE[id][0]
    if grey != rest:
        soft = np.dstack([blur(a[..., c], 0.7 * px) for c in range(3)])
        m = (soft.max(-1) - soft.min(-1)) / (soft.max(-1) + 0.04) < 0.22
        pad = round(3 * px)
        m = ndimage.binary_closing(np.pad(m, pad, mode='edge'), iterations=round(px))
        kind[ndimage.binary_opening(m, iterations=round(1.5 * px))[pad:-pad, pad:-pad]] = grey
    if id in GREEN:
        soft = np.dstack([blur(a[..., c], px) for c in range(3)])
        m = soft[..., 1] > 1.25 * np.maximum(soft[..., 0], soft[..., 2])
        lab, n = ndimage.label(ndimage.binary_closing(m, iterations=round(3 * px)))
        kind[lab == 1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1)))] = GREEN[id]
    return kind


PICTURE = {}


def maps(id, pictures, idx_dir, w, h):
    """The height, normal, roughness, occlusion and metal of picture `id`, each `w` by `h`."""
    kind = kinds(id, pictures, idx_dir, w, h)
    hgt = panel(id, 0, w, h, 1)[..., 0]
    lo, hi = np.percentile(hgt, [0.5, 99.5])
    hgt = np.clip((hgt - lo) / (hi - lo), 0, 1)
    n = panel(id, 1, w, h, 3) * 2 - 1
    # A normal channel leaning against the height's own slope is turned round.
    sy, sx = np.gradient(blur(hgt, 1.0))
    for ch, slope in ((0, -sx), (1, sy)):
        if (c := np.corrcoef(n[..., ch].ravel(), slope.ravel())[0, 1]) < -0.05:
            n[..., ch] = -n[..., ch]; print(id, 'turned', 'xy'[ch], f'{c:.2f}')
        elif c < 0.15:
            print(id, 'xy'[ch], f'only {c:.2f} like its height')
    each = lambda t: blur(sum((kind == k) * np.float32(t[k]) for k in ROUGH), 0.6)
    n[..., :2] *= each(SLOPE)[..., None]
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    rough = np.clip(each(ROUGH) - each(WORN) * (2 * hgt - 1), SMOOTHEST, 0.97)
    metal = blur((kind == 'plate').astype(np.float32), 0.6) * KINDS['plate'][0]
    occ = crevices(hgt, 0.03 * max(w, h), 0.45)
    return 1 - RANGE * (1 - hgt), n, rough, occ, metal, kind


def size(path):
    return tuple(map(int, subprocess.run(['magick', 'identify', '-format', '%w %h', path], capture_output=True, text=True, check=True).stdout.split()))


def main(args):
    pack, pictures, idx_dir = args[:3]
    masks = relief.option(args, '--masks', None)
    if masks:
        os.makedirs(masks, exist_ok=True)
    prints = dict(l.rstrip('\n').split('\t')[:2] for l in open(os.path.join(pictures, 'fingerprints.tsv')) if l.strip())
    path = os.path.join(pack, 'manifest.toml')
    blocks = re.split(r'(?m)^(?=\[\[)', open(path).read())
    texture = lambda b: (re.search(r'^texture = "(0x[0-9A-F]{8})"$', b, re.M) or [None, ''])[1] if b.startswith('[[material]]') else ''
    out = os.path.join(pack, 'materials')
    for short in sorted([*PARTS, *GREY, *COPIES]):
        id, of = f'0x0500{short}', COPIES.get(short, short)
        for i in {short, of}:
            PICTURE[i] = size(os.path.join(pictures, f'0x0500{i}.png'))
        pw, ph = PICTURE[short]
        k = max(1, min(SCALE, MOST / max(pw, ph)))
        w, h = int(pw * k), int(ph * k)
        hgt, n, rough, occ, metal, kind = maps(of, pictures, idx_dir, w, h)
        at = lambda part: os.path.join(out, f'{id}_{part}.png')
        relief.write(at('normal'), np.dstack([n / 2 + 0.5, np.ones((h, w), np.float32)]))
        relief.grey(at('height'), hgt); relief.grey(at('roughness'), rough); relief.grey(at('occlusion'), occ)
        steel = metal.max() > 0.3
        if steel:
            relief.grey(at('metal'), metal)
        elif os.path.exists(at('metal')):
            os.remove(at('metal'))
        FALLBACK.write(at('fallback'), FALLBACK.average(os.path.join(pictures, id + '.png')))
        if masks:
            cols = {'fur': (.35, .6, .3), 'skin': (1, .75, .65), 'bone': (.95, .92, .75), 'leather': (.75, .45, .15), 'plate': (.65, .8, 1), 'rock': (.5, .5, .5)}
            relief.write(os.path.join(masks, f'{short}.png'), np.dstack([sum((kind == q)[..., None] * np.float32(c) for q, c in cols.items()), np.ones((h, w))]))
        grit = 'metal' if metal.mean() > 0.5 else 'clay'
        shiny = f'metal_map = "materials/{id}_metal.png"\nbrighten = {BRIGHTEN["plate"]:g}\n' if steel else ''
        new = f'''[[material]]
texture = "{id}"
fingerprint = "{prints[id]}"
base_color = "materials/{id}_fallback.png"
keep_retail_picture = true
{shiny}normal = "materials/{id}_normal.png"
roughness = "materials/{id}_roughness.png"
occlusion = "materials/{id}_occlusion.png"
height = "materials/{id}_height.png"
damp = 0.0
grit = "grit/{grit}.png"
grit_repeat = [1, 1]
author = "Height and normal generated with Gemini from the tusker's picture; metal and roughness worked out by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

'''
        old = next((i for i, b in enumerate(blocks) if texture(b) == id), None)
        if old is not None:
            blocks[old] = new
        else:
            blocks.insert(max(i for i, b in enumerate(blocks) if texture(b) and texture(b) < id and texture(b)[:7] == id[:7]) + 1, new)
        print(id, f'{pw}x{ph} -> {w}x{h}', ' '.join(f'{q} {(kind == q).mean():.2f}' for q in ROUGH if (kind == q).any()))
    open(path, 'w').write(''.join(blocks))


if __name__ == '__main__':
    main(sys.argv[1:])
