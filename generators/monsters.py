# Monsters made of what they show: a [[material]] for each retail picture a creature's body, armour or shield draws,
# worked out part by part, so steel plate is a metal and the hide, fur, horn, leather and bone beside it are not.
# tables/monsters.tsv says what each part of a picture is made of; its shapes are the picture's own shading, taken
# kind by kind as armor.py takes a suit's. Each keeps the player's own picture (`keep_retail_picture`), so a
# creature's palettes and hues stay as they are, and no retail pixel goes into the pack.
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
# monsters.py <pack folder> <the player's pictures> <their palette indices> [--only <id,id>] [--masks <folder>] [--into <era>]
# The pictures are pyreal-art pictures' PNGs (with fingerprints.tsv), in their own colours; the indices are armor.py's.
# --into: an older era's pictures (tables/monsters-<era>.tsv), for its materials in materials/<era>/.
# Run it after relief.py, whose materials it takes the place of. A picture another tool covers is left to it.
import concurrent.futures, os, re, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import armor
import fallback as FALLBACK
import halve
import relief
from armor import BRIGHT, KINDS as WORN, RANGE, SMOOTHEST, STEEPEST, unit
from masonry import blur
from recipes import crevices
from relief import option

TOOL = 'monsters.py'
TABLE = os.path.join(HERE, '..', 'tables', 'monsters{}.tsv')
# armor.py's kinds, its plate a little duller for bodies this broad, and what only creatures are made of: how much a metal, roughness, level and depth (retail texels).
KINDS = {**WORN,
    'plate': (WORN['plate'][0], WORN['plate'][1] + 0.07, *WORN['plate'][2:]),
    'hide':  (0, 0.62, 0.0, 0.9),
    'slick': (0, 0.6, 0.0, 0.8),
    'scaly': (0, 0.50, 0.0, 1.0),
    'horn':  (0, 0.36, 0.3, 0.7),
    'glaze': (0, 0.42, 0.0, 1.0),
    'eye':   (0, 0.34, 0.2, 0.0),
    'paint': (0, 0.70, 0.0, 0.0),
    'tattoo': (0, 0.62, 0.0, 0.9),
    'wood':  (0, 0.72, 0.0, 1.0),
    'stone': (0, 0.86, 0.0, 1.2),
    'cord':  (0, 0.80, 0.4, 0.9),
    'straw': (0, 0.80, 0.0, 1.0),
    'feather': (0, 0.68, 0.0, 0.9),
    'leaf':  (0, 0.60, 0.0, 0.8),
    'gilt':  (0.9, 0.34, 0.4, 0.9),
    'iron':  (0.85, 0.55, 0.3, 1.2),
    'back':  (0, 0.80, 0.0, 0.0),
    'beyond': (0.9, 0.47, 0.0, 0.0),
}
# The kind of armor.py's whose shapes one of these takes.
SHAPED = {'scaly': 'scale', 'cord': 'leather', 'straw': 'fur', 'feather': 'fur', 'leaf': 'fur', 'gilt': 'fitting', 'iron': 'plate', 'stone': 'plate'}
EDGED = ('fitting', 'plate', 'gilt', 'iron')
GRAINED = ('leather', 'quilt', 'padding', 'fur', 'hide')
# What a metal's brightest tenth is lifted to (linear), and the least and most it is brightened.
LIFT, LEAST, MOST = 0.5, 1.15, 1.7
# How many times their picture the maps are: small pictures more, none past SIDE.
SIDE = 512
COLOURS = {'hide': (.75, .55, .45), 'scaly': (.3, .6, .35), 'slick': (.4, .7, .2), 'horn': (1, .95, .6), 'glaze': (.9, .9, 1), 'eye': (1, 0, 0), 'paint': (.9, .3, .9),
           'wood': (.5, .3, .1), 'stone': (.5, .5, .5), 'cord': (.9, .8, .4), 'straw': (.8, .7, .2), 'feather': (.3, .6, .6), 'leaf': (.2, .6, .1), 'gilt': (1, .8, .1), 'iron': (.45, .55, .7),
           'back': (0, 0, 0), 'beyond': (.2, 0, .3), 'plate': (.65, .85, 1), 'fitting': (1, .5, .1), 'stud': (1, 1, 0), 'chain': (.2, .5, 1),
           'scale': (0, .8, .9), 'leather': (.6, .35, .15), 'fur': (.35, .25, .2), 'cloth': (.6, .45, .8), 'silk': (.95, .55, .85),
           'bone': (.95, .92, .8), 'chitin': (.5, .8, .5), 'hair': (.4, .4, .2), 'quilt': (.5, .3, .4), 'padding': (.8, .8, .6), 'skin': (1, .75, .65)}


def table(era=None):
    """tables/monsters.tsv: each picture's creature and its parts, in the order they are laid. An era's row may take
    the parts of a picture of monsters.tsv (like=ID) and add its own."""
    out, main = {}, table() if era else {}
    for line in open(TABLE.format(f'-{era}' if era else '')):
        if line.strip() and not line.startswith('#'):
            id, who, *rest = line.rstrip('\n').split('\t')
            assert id not in out, f'{id} is listed twice'
            spec = ' '.join(rest).split()
            out[id] = who, [s for q in spec for s in (main[q[5:]][1] if q.startswith('like=') else [q])]
    return out


def atom(s, a, idx, px):
    """The texels one selector takes."""
    h, w = idx.shape
    if s.startswith('!'):
        return ~atom(s[1:], a, idx, px)
    if s == 'all':
        return np.ones((h, w), bool)
    if m := re.fullmatch(r'(\d+)-(\d+)', s):
        return (idx >= int(m[1])) & (idx < int(m[2]))
    soft = np.dstack([blur(a[..., c], 0.5 * px) for c in range(3)])
    top, low = soft.max(-1), soft.min(-1)
    sat = (top - low) / (top + 0.04)
    name, *v = s.split(':')
    if name == 'grey':
        # grey[:most]: as colourless as steel.
        return sat < (float(v[0]) if v else 0.2)
    if name in ('light', 'dark'):
        return (top > float(v[0])) if name == 'light' else (top < float(v[0]))
    if name == 'hue':
        # hue:from-to[:least colour]: degrees round the wheel, past 360 back through 0.
        lo, hi = map(float, v[0].split('-'))
        R, G, B = soft[..., 0], soft[..., 1], soft[..., 2]
        d = top - low + 1e-6
        hue = np.where(top == R, (G - B) / d % 6, np.where(top == G, (B - R) / d + 2, (R - G) / d + 4)) * 60
        return ((hue - lo) % 360 <= (hi - lo) % 360) & (sat > (float(v[1]) if len(v) > 1 else 0.25))
    y, x = (np.mgrid[0:h, 0:w] + 0.5) / np.array([h, w])[:, None, None]
    if name == 'oval':
        cx, cy, rx, ry = map(float, v[0].split(','))
        return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1
    if name == 'poly':
        p = [tuple(map(float, q.split(','))) for q in v[0].split('/')]
        inside = np.zeros((h, w), bool)
        for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]):
            if y0 != y1:
                inside ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
        return inside
    x0, y0, rw, rh = map(float, s.split(','))
    return (x >= x0) & (x < x0 + rw) & (y >= y0) & (y < y0 + rh)


def parts_of(spec, a, idx, px):
    """Each texel's kind: every WHERE=kind of the row in turn, WHERE selectors joined by &, then ~N, which
    drops specks and fills gaps up to N texels across."""
    kind = np.full(idx.shape, 'hide', dtype=object)
    for s in spec:
        where, k = s.rsplit('=', 1)
        if k not in KINDS:
            continue
        where, _, tidy = where.partition('~')
        m = np.logical_and.reduce([atom(q, a, idx, px) for q in where.split('&')])
        if tidy:
            n = max(1, round(float(tidy) * px / 2))
            pad = n + 1
            m = np.pad(m, pad, mode='edge')
            m = ndimage.binary_opening(ndimage.binary_closing(m, iterations=n), iterations=n)[pad:-pad, pad:-pad]
        kind[m] = k
    return kind


def shape(k, L, px):
    """A part's own shapes from the picture's shading, 0 its lowest and 1 its highest."""
    if KINDS[k][3] == 0:
        return np.zeros_like(L)
    g = lambda s: blur(L, s * px)
    if k in ('hide', 'slick'):
        # Hide: the muscles' broad shading and its folds; little of its painted spots.
        s = 0.12 * np.tanh(unit(g(0.6) - g(2))) + 0.5 * np.tanh(unit(g(2) - g(6))) + 0.8 * np.tanh(unit(g(6) - g(18)))
    elif k == 'horn':
        s = 0.1 * np.tanh(unit(g(0.8) - g(2))) + 0.8 * np.tanh(unit(g(2) - g(8)))
    elif k == 'glaze':
        # A glazed mask: its brow, nose and cheeks, and the cracks across it.
        s = 0.3 * np.tanh(unit(g(0.5) - g(1.6))) + 0.8 * np.tanh(unit(g(2) - g(9)))
    elif k == 'wood':
        s = 0.5 * np.tanh(unit(g(0.5) - g(1.6))) + 0.6 * np.tanh(unit(g(1.6) - g(6)))
    else:
        return armor.shape(SHAPED.get(k, k), L, px)
    lo, hi = np.percentile(s, [1, 99])
    return np.clip((s - lo) / (hi - lo + 1e-5), 0, 1)


def monster(pack, pictures, idx_dir, id, who, spec, print_, masks, sub=''):
    """The picture's maps and its [[material]]."""
    out = os.path.join(pack, 'materials', sub)
    path = os.path.join(pictures, id + '.png')
    sw, sh = halve.load(path).shape[1::-1]
    a, px = armor.picture(pictures, id, 4.0 if max(sw, sh) <= 64 else 2.0)
    h, w = a.shape[:2]
    # A plain twin's shading stands in for a picture with a badge painted over it, so the badge has no shapes.
    twin = next((s[8:] for s in spec if s.startswith('shading=')), None)
    b = armor.picture(pictures, twin, 4.0 if max(sw, sh) <= 64 else 2.0)[0] if twin else a
    L = (b[..., :3] * [0.3, 0.59, 0.11]).sum(-1) ** 0.8
    L = L / (blur(L, 24 * px) + 0.04)
    ip = os.path.join(idx_dir, id[2:] + '.idx')
    idx = armor.indices(ip, w, h) if os.path.exists(ip) else np.full((h, w), 4096, np.uint16)
    kind = parts_of(spec, a, idx, px)
    if (inked := kind == 'tattoo').any():
        # Hide under a painted mark: shaped as the hide around it, so the mark has no edges of its own.
        bare = 1 - ndimage.binary_dilation(inked, iterations=round(px)).astype(np.float32)
        round_ = blur(L * bare, 2.5 * px) + 0.02 * blur(L * bare, 9 * px)
        L = np.where(bare > 0, L, round_ / (blur(bare, 2.5 * px) + 0.02 * blur(bare, 9 * px) + 1e-5))
        kind[inked] = 'hide'
    names = [n for n in KINDS if (kind == n).any()]
    depth = relief.setting(spec, 'depth=', 1.0)
    duller = relief.setting(spec, 'rough=', 0.0)
    A, rough, metal = (np.zeros((h, w), np.float32) for _ in range(3))
    lit = np.clip(L / (np.percentile(L, 99) + 1e-5), 0, 1)
    for n in names:
        m = (kind == n).astype(np.float32)
        isme, r0, level, amp = KINDS[n]
        s = armor.domes(kind == n, px) if n in ('stud', 'eye') else shape(n, L, px)
        if n in EDGED:
            # A plate's edge eases down to what it sits on.
            s = s * 0.7 + 0.3 * np.clip(ndimage.distance_transform_edt(kind == n) / (1.5 * px), 0, 1)
        A += m * (level + (0.6 if n == 'eye' else amp) * s) * px
        if isme:
            r = r0 - BRIGHT * np.clip((lit - 0.5) * 2, 0, 1) + (0.25 * np.clip(0.4 - lit, 0, 0.4) if n == 'chain' else 0)
        elif n == 'eye':
            r = r0
        else:
            r = r0 + duller + 0.12 * (0.5 - lit) + 0.04 * unit(L - blur(L, 1.0 * px)).clip(-1, 1)
        rough += m * r
        metal += m * isme
    A = blur(A, 0.35 * px) * depth
    # Fine grain bends the light without being a height of its own.
    fine = np.isin(kind, GRAINED) * 0.2 * px * np.tanh(unit(blur(L, 0.4 * px) - blur(L, 1.2 * px)))
    B = A + fine * depth
    sx = (np.roll(B, -1, 1) - np.roll(B, 1, 1)) / 2 / px
    sy = (np.roll(B, -1, 0) - np.roll(B, 1, 0)) / 2 / px
    if 'beyond' in names:
        # A shield is one quarter mirrored about its edges, so it is level across them.
        sx, sy = np.gradient(B, axis=1) / px, np.gradient(B, axis=0) / px
        sx[:, [0, -1]] = 0
        sy[[0, -1]] = 0
    kk = np.minimum(1, STEEPEST / (np.sqrt(sx * sx + sy * sy) + 1e-6))
    nx, ny = -sx * kk, sy * kk
    l = np.sqrt(nx * nx + ny * ny + 1)
    lo, hi = np.percentile(A, [0.5, 99.8])
    hgt = 1 - RANGE * np.clip((hi - A) / (hi - lo + 1e-5), 0, 1)
    if 'beyond' in names:
        # What lies beyond a shield's outline stays level with its face, or the depth pulls it in over the rim.
        out_ = ndimage.binary_dilation(kind == 'beyond', iterations=round(4 * px)).astype(np.float32)
        hgt = hgt + (1 - hgt) * np.clip(blur(out_, 1.5 * px) * 1.5, 0, 1)
    occ = crevices(hgt, 2.5 * px, 0.5)
    at = lambda part: os.path.join(out, f'{id}_{part}.png')
    relief.write(at('normal'), np.dstack([nx / l / 2 + 0.5, ny / l / 2 + 0.5, 1 / l / 2 + 0.5, np.ones((h, w), np.float32)]))
    relief.grey(at('height'), hgt)
    relief.grey(at('occlusion'), occ)
    relief.grey(at('roughness'), np.clip(blur(rough, 0.4 * px), SMOOTHEST if 'eye' not in names else 0.2, 0.97))
    metal = np.clip(blur(metal, 0.4 * px), 0, 1)
    shiny = ''
    if metal.max() > 0.3:
        relief.grey(at('metal'), metal)
        c = a[..., :3]
        lum = (np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) * [0.2126, 0.7152, 0.0722]).sum(-1)
        brighten = float(np.clip(LIFT / max(float(np.percentile(lum[metal > 0.3], 90)), 1e-3), LEAST, MOST))
        shiny = f'metal_map = "materials/{sub}{id}_metal.png"\nbrighten = {brighten:.2g}\n'
    elif os.path.exists(at('metal')):
        os.remove(at('metal'))
    halve.material(at('normal'))
    FALLBACK.write(at('fallback'), FALLBACK.average(path))
    if masks:
        rgb = np.ones((h, w, 4), np.float32)
        for n in names:
            rgb[kind == n, :3] = COLOURS[n]
        relief.write(os.path.join(masks, f'{id}_parts.png'), rgb)
    grit = 'metal' if metal.mean() > 0.5 else 'clay'
    print(id, who, f'{w}x{h}', ' '.join(f'{n} {(kind == n).mean():.2f}' for n in names), flush=True)
    return f'''[[material]]
texture = "{id}"
{print_}base_color = "materials/{sub}{id}_fallback.png"
keep_retail_picture = true
{shiny}normal = "materials/{sub}{id}_normal.png"
roughness = "materials/{sub}{id}_roughness.png"
occlusion = "materials/{sub}{id}_occlusion.png"
height = "materials/{sub}{id}_height.png"
damp = 0.0
grit = "grit/{grit}.png"
grit_repeat = [1, 1]
author = "Worked out from the player's own picture, part by part, by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"
'''


def main(args):
    pack, pictures, idx_dir = args[:3]
    only = set(option(args, '--only', '').split(',')) - {''}
    masks = option(args, '--masks', None)
    era = option(args, '--into', None)
    sub = f'{era}/' if era else ''
    if masks:
        os.makedirs(masks, exist_ok=True)
    prints = dict(l.rstrip('\n').split('\t')[:2] for l in open(os.path.join(pictures, 'fingerprints.tsv')) if l.strip())
    path = os.path.join(pack, 'manifest.toml')
    blocks = re.split(r'(?m)^(?=\[\[)', open(path).read())
    texture = lambda b: (re.search(r'^texture = "(0x[0-9A-Fa-f]{8})"$', b, re.M) or [None, None])[1]
    # This era's own: an older era's stand among the variants too.
    ours = lambda b: b.startswith(('[[material]]', '[[variant.material]]') if era else '[[material]]') and re.search(rf'^base_color = "materials/{sub}[^/"]+"$', b, re.M)
    tool = lambda b: re.search(r'^tool = "([^"]+)"', b, re.M)[1]
    have = {texture(b): i for i, b in enumerate(blocks) if ours(b)}
    older = {texture(b): i for i, b in enumerate(blocks) if b.startswith('[[material]]') and texture(b) not in have}
    todo, fresh, moved = [], [], []
    for id, (who, spec) in table(era).items():
        if only and id not in only:
            continue
        if not os.path.exists(os.path.join(pictures, id + '.png')):
            print(id, 'is not among the pictures; left as it is')
        elif id in have and tool(blocks[have[id]]) not in ('relief.py', TOOL):
            print(id, 'already has a material of', tool(blocks[have[id]]) + '; left as it is')
        else:
            todo.append((pack, pictures, idx_dir, id, who, spec, f'fingerprint = "{prints[id]}"\n', masks, sub))
    with concurrent.futures.ProcessPoolExecutor(6) as pool:
        for job, new in zip(todo, pool.map(monster, *zip(*todo))):
            if (at := have.get(job[3], older.get(job[3]))) is None:
                fresh.append(new + '\n')
                continue
            if era:
                # An older era's keeps its place, and goes with the variants where the main table holds another's.
                if job[3] in have:
                    blocks[at] = blocks[at].split('\n', 1)[0] + '\n' + new.split('\n', 1)[1] + '\n'
                else:
                    moved.append(new.replace('[[material]]', '[[variant.material]]', 1) + '\n')
                continue
            if job[3] not in have:
                # An older era's material held the main table's one place for this picture: it goes with the variants.
                moved.append(blocks[at].replace('[[material]]', '[[variant.material]]', 1))
            blocks[at] = new + '\n'
    # New ones follow the last material of the main table, and nothing else in the file moves.
    last = max(i for i, b in enumerate(blocks) if b.startswith('[[material]]')) + 1
    held = max(i for i, b in enumerate(blocks) if b.startswith('[[variant.material]]')) + 1
    for at, more in sorted([(last, fresh), (held, moved)], reverse=True):
        blocks[at:at] = more
    open(path, 'w').write(''.join(blocks))
    print(len(todo), 'materials of monsters')


if __name__ == '__main__':
    main(sys.argv[1:])
