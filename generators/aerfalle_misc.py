# Five of Aerfalle Keep's small props built anew, each keeping retail's outline, footprint and hue within five times
# retail's triangles: the library's books and scrolls (the two rolled scrolls 0x02000158, the open book 0x02000154 and
# the open scroll 0x0200018A), the six-sided iron fire pot 0x02000624 with coals in its dish, the floating crystal
# shard 0x01000D86, the Nexus-keyed mana shard 0x020018C9 in its gold straps, and the wall lever 0x020004B5 part by
# part (plate 0x010012C5, arm 0x010012C6), so the game still swings its arm about its pivot. Shapes come from
# measurements of the game's models; every picture is painted from code in the game's colours (each channel's 2, 10,
# 50, 90 and 98% texels, measured once and kept in MATCH), so no pixel of the game's is kept.
# The two crystals are drawn with their own retail surfaces: the shard made clear as the red crystals are, the mana
# shard solid and polished.
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
# aerfalle_misc.py <pack folder>
import json, os, re, subprocess, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import lean_pictures
import braziers as Bz

TOOL = 'aerfalle_misc.py'
OUT = 'aerfalle_misc'
Q = [2, 10, 50, 90, 98]

# --- Colours ----------------------------------------------------------------------------------

# The game's colours (sRGB): each channel's 2, 10, 50, 90 and 98% texels in the picture named.
MATCH = {
    # The pages' paper, 0x05000AD1, its lighter 60% (the paper between the lines).
    'paper': [[0.824, 0.784, 0.596], [0.824, 0.784, 0.596], [0.878, 0.8, 0.675], [0.89, 0.843, 0.761], [0.922, 0.894, 0.812]],
    # The book's cover, 0x05000ACE, without its corner fittings.
    'cover': [[0.031, 0.043, 0.016], [0.063, 0.059, 0.067], [0.094, 0.11, 0.165], [0.137, 0.204, 0.255], [0.346, 0.337, 0.337]],
    # The scroll rods' wood, the middle of 0x05000B0B.
    'rodwood': [[0.086, 0.043, 0.016], [0.133, 0.067, 0.016], [0.243, 0.157, 0.078], [0.494, 0.4, 0.282], [0.616, 0.509, 0.417]],
    # The fire pot's iron, 0x05002683.
    'potiron': [[0.129, 0.141, 0.094], [0.161, 0.188, 0.161], [0.224, 0.255, 0.224], [0.29, 0.318, 0.29], [0.322, 0.349, 0.322]],
    # The mana shard's gold straps, 0x050001EE.
    'gold': [[0.333, 0.173, 0.031], [0.502, 0.243, 0.063], [0.643, 0.475, 0.169], [0.816, 0.631, 0.325], [0.859, 0.741, 0.42]],
    # The wall lever's stone 0x050010C3, the wood of its handle and the iron bands at its ends (0x050010C5).
    'stone': [[0.118, 0.145, 0.149], [0.188, 0.216, 0.18], [0.294, 0.341, 0.322], [0.447, 0.494, 0.467], [0.502, 0.557, 0.486]],
    'leverwood': [[0.086, 0.043, 0.016], [0.153, 0.067, 0.016], [0.243, 0.149, 0.024], [0.416, 0.275, 0.118], [0.42, 0.337, 0.165]],
    'band': [[0.063, 0.059, 0.067], [0.125, 0.157, 0.153], [0.259, 0.298, 0.255], [0.416, 0.494, 0.39], [0.516, 0.58, 0.546]],
}
INK = np.array([0.3, 0.19, 0.11])           # dark brown ink, as the game's darkest letters
WAX = np.array([0.6, 0.06, 0.07])           # the red seal


def knots(src, dst):
    src = np.maximum.accumulate(np.asarray(src, float) + np.arange(len(src)) * 1e-6)
    dst = np.asarray(dst, float)
    lo = (dst[1] - dst[0]) / (src[1] - src[0])
    hi = (dst[-1] - dst[-2]) / (src[-1] - src[-2])
    return lambda x: np.where(x < src[0], dst[0] + (x - src[0]) * lo,
                              np.where(x > src[-1], dst[-1] + (x - src[-1]) * hi, np.interp(x, src, dst)))


def match(a, key, mask=None, lum=False):
    """a's colours carried onto the game's MATCH[key] percentiles: channel by channel, or by brightness alone
    (keeping a's own hue) with `lum`."""
    t = np.array(MATCH[key])
    sel = a if mask is None else a[mask]
    if lum:
        l = a.mean(-1)
        to = knots(np.percentile(sel.mean(-1), Q), t.mean(-1))(l)
        return np.clip(a * (np.maximum(to, 0) / np.maximum(l, 1e-4))[..., None], 0, 1)
    out = np.empty_like(a)
    for c in range(3):
        out[..., c] = knots(np.percentile(sel[..., c], Q), t[:, c])(a[..., c])
    return np.clip(out, 0, 1)


def mono(t):
    return np.dstack([t, t, t])


def blur1(a, k, axis):
    return ndimage.uniform_filter1d(a, k, axis=axis, mode='wrap')


# --- Writing -----------------------------------------------------------------------------------

def letter(kind, x, w, base, xh, rng):
    """One cursive letter's stroke as points from (x, base) to (x + w, base)."""
    t = np.linspace(0, 1, 9)
    if kind == 'n':                          # two humps
        y = -xh * np.abs(np.sin(np.pi * 2 * t)) ** 0.7
    elif kind == 'i':                        # one minim
        y = -xh * np.sin(np.pi * t) ** 0.6
    elif kind == 'o':                        # a loop and its tail
        th = np.linspace(0.25 * np.pi, 2.25 * np.pi, 10)
        return [(x, base)] + [(x + w * (0.5 + 0.33 * np.cos(a)), base - xh * (0.5 + 0.48 * np.sin(a))) for a in th] + [(x + w, base)]
    elif kind == 'l':                        # an ascender
        y = -xh * rng.uniform(2.0, 2.4) * np.sin(np.pi * t) ** 2.2
    elif kind == 'g':                        # a descender
        y = np.where(t < 0.5, -xh * np.sin(2 * np.pi * t), xh * rng.uniform(0.9, 1.2) * np.sin(np.pi * (2 * t - 1)))
    else:                                    # 't'
        y = -xh * 1.5 * np.sin(np.pi * t) ** 1.6
    return list(zip(x + w * t, base + y))


def writing(W, H, lines, seed, width=(1.1, 1.55)):
    """Lines of handwriting (an MVG drawing rendered by ImageMagick), as ink coverage 0-1: `lines` are
    (x0, x1, baseline, x-height) in texels; words of cursive letters leaning right, each word its own pressure."""
    rng = np.random.default_rng(seed)
    kinds = ['n', 'i', 'o', 'l', 'g', 't']
    p = [0.3, 0.22, 0.22, 0.12, 0.07, 0.07]
    mvg = [f'viewbox 0 0 {W} {H}', 'fill none', 'stroke white', 'stroke-linecap round', 'stroke-linejoin round']
    for x0, x1, base, xh in lines:
        x = x0
        while x < x1 - xh * 2:
            n = int(rng.integers(2, 9))
            pts = []
            for _ in range(n):
                w = xh * rng.uniform(0.6, 0.95)
                if x + w > x1:
                    break
                pts += letter(rng.choice(kinds, p=p), x, w, base + rng.uniform(-0.12, 0.12) * xh, xh, rng)
                x += w
            if len(pts) > 2:
                q = np.array(pts)
                q[:, 0] += (base - q[:, 1]) * 0.28          # the hand leans right
                mvg.append(f'stroke-width {rng.uniform(*width) * xh / 9:.2f}')
                mvg.append(f'stroke-opacity {rng.uniform(0.7, 0.92):.2f}')
                mvg.append('polyline ' + ' '.join(f'{a:.1f},{b:.1f}' for a, b in q))
            x += xh * rng.uniform(1.0, 1.6)
    path = os.path.join(os.environ.get('TMPDIR', '/tmp'), f'aerfalle_misc_{seed}.mvg')
    open(path, 'w').write('\n'.join(mvg) + '\n')
    b = subprocess.run(['magick', '-size', f'{W}x{H}', 'xc:black', '-draw', f'@{path}', '-depth', '8', 'gray:-'],
                       capture_output=True, check=True).stdout
    os.remove(path)
    return np.frombuffer(b, np.uint8).reshape(H, W).astype(np.float32) / 255


def seal(X, Y, cx, cy, r, rng):
    """A red wax seal at (cx, cy), radius r (texels): its edge irregular, a raised rim and a stamped cross. Gives
    coverage and height."""
    a = np.arctan2(Y - cy, X - cx)
    d = np.hypot(X - cx, Y - cy)
    edge = r * (1 + 0.08 * np.sin(5 * a + 1.3) + 0.05 * np.sin(9 * a + 0.4) + 0.03 * np.sin(17 * a))
    cover = 1 - F.smooth((d - edge) / 1.5)
    rim = np.exp(-((d - 0.72 * r) / (0.08 * r)) ** 2)
    cross = ((np.abs(X - cx) < 0.09 * r) | (np.abs(Y - cy) < 0.09 * r)) & (d < 0.5 * r)
    H = cover * (0.6 + 0.3 * (1 - (d / edge) ** 2)) - 0.25 * rim * cover - 0.3 * cross * cover
    return cover, H


def parchment(rng, h, w, age=1.0):
    """Paper: soft clouds, fibres laid along it, fine grain and a few foxing spots, browner towards its edges. Gives
    a brightness about 1 and a height."""
    cloud = F.noise(rng, (h, w), 2.6, 1, 10)
    fibre = blur1(F.noise(rng, (h, w), 0.6, 30, 400), 24, 1)
    grain = F.noise(rng, (h, w), 0.8, 120, 600)
    fox = F.smooth((F.noise(rng, (h, w), 1.2, 10, 80) - 2.1) / 0.6)
    v, u = np.mgrid[0:h, 0:w] + 0.5
    v, u = v / h, u / w
    e = np.minimum(np.minimum(u, 1 - u) * w, np.minimum(v, 1 - v) * h) / min(h, w)
    edge = np.exp(-e / 0.05) * age
    t = 1 + 0.035 * cloud + 0.02 * fibre + 0.015 * grain - 0.12 * fox * age - 0.16 * edge
    return t, 0.5 + 0.06 * fibre + 0.05 * grain + 0.1 * cloud, edge, fox


def paper_colour(t, edge, fox):
    """The paper's colour from its brightness, browner where it is aged."""
    a = mono(t) * [1.0, 0.93, 0.75]
    a = a * (1 - (0.25 * edge + 0.3 * fox)[..., None] * [0.0, 0.15, 0.4])
    return a


def page_block(rng, h, w, seed, seal_at=None, title=True, margin=0.12):
    """One written page, `h` by `w` texels: a title line, two paragraphs of writing, and a red seal where `seal_at`
    (fractions across and down) says."""
    t, Hp, edge, fox = parchment(rng, h, w)
    xh = 0.016 * h
    lines = []
    x0, x1 = margin * w, (1 - margin) * w
    y = 0.13 * h
    if title:
        lines.append((x0 + 0.18 * w, x1 - 0.18 * w, y, xh * 1.3))
        y += 0.075 * h
    for para in (8, 7):
        for k in range(para):
            end = x1 if k < para - 1 else x0 + (x1 - x0) * rng.uniform(0.35, 0.75)
            lines.append((x0 + (0.06 * w if k == 0 else 0), end, y, xh))
            y += 0.045 * h
        y += 0.025 * h
    ink = writing(w, h, lines, seed)
    ink = np.clip(ndimage.gaussian_filter(ink, 0.5) * (0.85 + 0.15 * F.noise(rng, (h, w), 1.5, 4, 60)), 0, 1)
    paper = match(paper_colour(t, edge, fox), 'paper')
    a = paper * (1 - ink[..., None]) + INK * ink[..., None] * (0.9 + 0.2 * t[..., None])
    H = Hp - 0.15 * ink
    if seal_at:
        Y, X = np.mgrid[0:h, 0:w].astype(float)
        cov, sh = seal(X, Y, seal_at[0] * w, seal_at[1] * h, 0.055 * w, rng)
        wax = WAX * (0.85 + 0.25 * sh[..., None]) * (1 + 0.05 * F.noise(rng, (h, w), 1.5, 8, 80))[..., None]
        a = a * (1 - cov[..., None]) + wax * cov[..., None]
        H = H + 0.8 * sh
        return a, H, ink, cov
    return a, H, ink, np.zeros((h, w))


def pages(rng):
    """The open book's two pages side by side (left u 0-0.5, right 0.5-1), each 0.24 by 0.31 m."""
    h, w = 1024, 800
    left = page_block(rng, h, w, 71, seal_at=(0.17, 0.09))
    right = page_block(rng, h, w, 72, title=False)
    a = np.concatenate([left[0], right[0]], 1)
    H = np.concatenate([left[1], right[1]], 1)
    cov = np.concatenate([left[3], right[3]], 1)
    # The gutter shaded where the pages bend down into it.
    u = (np.arange(2 * w) + 0.5) / (2 * w)
    gut = np.exp(-np.abs(u - 0.5) / 0.03)[None, :]
    a = a * (1 - 0.3 * gut[..., None])
    return dict(repeat=0.486, depth=0.0004, albedo=np.clip(a, 0, 1), H=H, rough=np.clip(0.8 - 0.45 * cov, 0, 1),
                metal=np.zeros_like(H), ao=1 - 0.25 * gut + 0 * H)


def sheet(rng):
    """The open scroll's sheet, 0.24 by 0.31 m between its rolls, written down its length, the seal at its head."""
    h, w = 1024, 800
    a, H, ink, cov = page_block(rng, h, w, 73, seal_at=(0.14, 0.09), margin=0.1)
    return dict(repeat=0.244, depth=0.0004, albedo=np.clip(a, 0, 1), H=H, rough=np.clip(0.8 - 0.45 * cov, 0, 1),
                metal=np.zeros_like(H), ao=np.ones_like(H))


def parch(rng):
    """Plain paper, the outside of a rolled sheet: a little darker, rubbed and stained from handling."""
    n = 512
    t, H, _, fox = parchment(rng, n, n, age=0.0)
    rub = F.smooth((F.noise(rng, (n, n), 2.2, 2, 16) + 0.4) / 1.2)
    fox2 = F.smooth((F.noise(rng, (n, n), 1.2, 6, 60) - 1.8) / 0.6)
    t = t * (0.93 - 0.08 * rub) - 0.08 * fox2
    a = match(paper_colour(t, 0 * t, fox + fox2), 'paper', lum=True) * 0.92
    return dict(repeat=0.25, depth=0.0003, albedo=a, H=H, rough=np.full((n, n), 0.8), metal=np.zeros((n, n)),
                ao=np.ones((n, n)))


def rollend(rng):
    """A rolled sheet's end, polar about the middle: the rod's end grain in the middle, then the sheet's turns as
    fine spiral lines, its edges a little browner."""
    n = 256
    Y, X = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    r, a = np.hypot(X, Y), np.arctan2(Y, X)
    turns = 9
    ph = (r - 0.42) / 0.58 * turns - a / (2 * np.pi)
    line = np.exp(-((ph - np.round(ph)) / 0.08) ** 2) * (r > 0.42)
    t = 1 + 0.03 * F.noise(rng, (n, n), 1.5, 6, 60)
    paper = match(paper_colour(t, 0.3 + 0 * t, 0 * t), 'paper', lum=True) * 0.88
    paper = paper * (1 - 0.45 * line[..., None])
    rings = 0.5 + 0.5 * np.sin(r * 60 + 2 * F.noise(rng, (n, n), 2.0, 2, 12))
    wood = match(mono(0.5 + 0.3 * rings) * [1, 0.8, 0.6], 'rodwood') * 0.8
    core = (r < 0.4)[..., None]
    a = np.where(core, wood, paper)
    a[(r > 0.4) & (r < 0.43)] *= 0.4
    H = np.where(r < 0.42, 0.45 + 0.05 * rings, 0.55 - 0.25 * line)
    return dict(repeat=0.041, depth=0.0006, albedo=np.clip(a, 0, 1), H=H, rough=np.full((n, n), 0.8),
                metal=np.zeros((n, n)), ao=1 - 0.3 * line)


def leaves(rng):
    """The edges of the book's leaves: fine lines of stacked pages along u, a little uneven, darker between."""
    n = 256
    v = (np.arange(n) + 0.5) / n
    k = 140
    wob = F.noise(rng, (n, n), 2.0, 1, 8) * 0.4
    line = np.abs(np.sin(np.pi * (v[:, None] * k + wob)))
    t = 0.92 + 0.08 * line ** 0.4 + 0.03 * F.noise(rng, (n, n), 1.0, 20, 120)
    a = match(paper_colour(t, 0.25 + 0 * t, 0 * t), 'paper', lum=True) * 0.9
    return dict(repeat=0.04, depth=0.0002, albedo=a, H=0.5 + 0.3 * line, rough=np.full((n, n), 0.85),
                metal=np.zeros((n, n)), ao=0.85 + 0.15 * line)


def leather(rng):
    """The book's cover: dark blue leather, finely pebbled, rubbed paler in patches."""
    n = 512
    pebble = F.smooth((F.noise(rng, (n, n), 0.4, 60, 220) + 0.3) / 1.2)
    rub = F.smooth((F.noise(rng, (n, n), 2.2, 2, 14) - 0.6) / 0.8)
    t = 0.75 + 0.2 * pebble + 0.08 * F.noise(rng, (n, n), 1.2, 20, 200) + 0.35 * rub
    a = match(mono(t) * [0.75, 0.9, 1.15], 'cover')
    return dict(repeat=0.12, depth=0.0005, albedo=a, H=0.4 + 0.4 * pebble, rough=np.clip(0.62 - 0.2 * rub, 0, 1),
                metal=np.zeros((n, n)), ao=0.85 + 0.15 * pebble)


def wood(rng, key, rings=40):
    """Turned or planed wood, its grain down the picture (v): late-wood lines, long dark streaks and pores."""
    n = 512
    v, u = (np.mgrid[0:n, 0:n] + 0.5) / n
    warp = F.noise(rng, (n, n), 3.0, 1, 6)
    late = np.clip(np.sin(2 * np.pi * (u * rings + 0.2 * warp + 0.04 * F.noise(rng, (n, n), 2.0, 2, 16))), 0, 1) ** 6
    streak = blur1(F.noise(rng, (n, n), 1.0, 30, 200), 49, 0)
    pores = F.noise(rng, (n, n), 0.4, 120, 256) < -1.5
    t = -0.35 * late + 0.9 * streak + 0.2 * warp - 0.2 * pores
    a = match(np.dstack([t, t * 0.98, t * 0.94]), key)
    H = 0.5 - 0.25 * late + 0.1 * streak - 0.12 * pores
    return dict(repeat=0.2, depth=0.0008, albedo=a, H=H, wood=True, rough=np.clip(0.62 + 0.08 * late - 0.04 * streak, 0, 1),
                metal=np.zeros((n, n)), ao=1 - 0.12 * late)


def potiron(rng):
    """The fire pot's wrought iron, one side a picture across (u) and its whole height up (v, 0.45 m): hammered,
    dark green-grey as the game's, a little rust in its pits, and three round-headed rivets across its waist."""
    h, w = 896, 256
    ham = F.noise(rng, (h, w), 2.4, 2, 30)
    fine = F.noise(rng, (h, w), 1.0, 60, 300)
    pits = F.smooth((F.noise(rng, (h, w), 1.0, 40, 200) - 1.6) / 0.5)
    Y, X = np.mgrid[0:h, 0:w].astype(float)
    riv = np.zeros((h, w)); halo = np.zeros((h, w))
    for cx in (0.22, 0.5, 0.78):
        for cy in (0.5,):
            d = np.hypot(X - cx * w, Y - cy * h) / 16.0
            riv = np.maximum(riv, np.sqrt(np.clip(1 - d * d, 0, 1)))
            halo = np.maximum(halo, np.exp(-((d - 1.2) / 0.3) ** 2))
    t = 0.3 * ham + 0.12 * fine - 0.5 * pits + 0.9 * riv ** 2 - 0.5 * halo
    a = match(mono(t) * [0.95, 1.02, 0.95], 'potiron')
    rust = pits[..., None] * np.array([0.32, 0.17, 0.08])
    a = a * (1 - 0.5 * pits[..., None]) + rust * 0.5
    a = a * (1 - 0.5 * halo[..., None]) + np.array([0.24, 0.13, 0.06]) * 0.5 * halo[..., None]
    H = 0.5 + 0.08 * ham + 0.02 * fine - 0.15 * pits + 0.6 * riv
    return dict(repeat=0.13, depth=0.003, albedo=np.clip(a, 0, 1), H=H, rough=np.clip(0.55 - 0.15 * riv + 0.2 * pits, 0, 1),
                metal=np.clip(0.7 - 0.5 * pits, 0, 1), ao=1 - 0.4 * pits)


def gold(rng):
    """The mana shard's straps: beaten gold, a little uneven in colour, duller in its dents."""
    n = 256
    dent = F.noise(rng, (n, n), 2.2, 4, 30)
    cast = F.noise(rng, (n, n), 1.4, 12, 80)
    tone = 1 + 0.035 * dent + 0.02 * cast
    # Gold's own colour as a metal: the game's straps at their brighter (90%) texels.
    a = np.clip(np.dstack([tone, tone, tone]) * np.array(MATCH['gold'][3]) * 1.08, 0, 1)
    return dict(repeat=0.1, depth=0.0004, albedo=a, H=0.5 + 0.2 * dent, rough=np.clip(0.3 + 0.08 * dent, 0, 1),
                metal=np.ones((n, n)), ao=np.ones((n, n)))


def stone(rng):
    """The lever's dressed stone: fine-grained green-grey stone with tool marks, small dark pores and pale flecks."""
    n = 512
    cloud = F.noise(rng, (n, n), 2.4, 2, 16)
    grain = F.noise(rng, (n, n), 1.0, 80, 400)
    speck = F.noise(rng, (n, n), 1.2, 20, 120)
    tool = blur1(F.noise(rng, (n, n), 1.0, 20, 120), 15, 0) * 0.6
    pores = F.smooth((F.noise(rng, (n, n), 1.0, 100, 300) - 1.7) / 0.5)
    fleck = F.smooth((F.noise(rng, (n, n), 0.8, 150, 400) - 2.0) / 0.4)
    t = 0.08 * cloud + 0.3 * grain + 0.25 * speck + 0.12 * tool - 0.6 * pores + 0.4 * fleck
    a = match(np.dstack([t, t, t]) * [0.95, 1.0, 0.97] + np.dstack([0 * t, 0.05 * cloud, 0.02 * cloud]), 'stone') * 0.8
    return dict(repeat=0.4, depth=0.002, albedo=a, H=0.5 + 0.06 * cloud + 0.08 * tool - 0.3 * pores, rough=np.clip(0.82 + 0.1 * pores, 0, 1),
                metal=np.zeros((n, n)), ao=1 - 0.3 * pores)


def leveriron(rng):
    """The lever's iron socket and cap: dark wrought iron gone green-grey, hammered."""
    n = 256
    ham = F.noise(rng, (n, n), 2.4, 2, 24)
    pits = F.smooth((F.noise(rng, (n, n), 1.0, 30, 128) - 1.5) / 0.5)
    t = 0.4 * ham + 0.12 * F.noise(rng, (n, n), 1.0, 40, 200) - 0.5 * pits
    a = match(mono(t) * [0.95, 1.05, 0.98], 'band')
    return dict(repeat=0.15, depth=0.001, albedo=a, H=0.5 + 0.1 * ham - 0.2 * pits, rough=np.clip(0.5 + 0.2 * pits, 0, 1),
                metal=np.clip(0.75 - 0.4 * pits, 0, 1), ao=1 - 0.3 * pits)


# Each picture's painter and its seed (5150 plus the number), kept as reviewed.
PICTURES = {
    'pages': (pages, 0), 'sheet': (sheet, 1), 'parch': (parch, 2), 'rollend': (rollend, 3), 'leaves': (leaves, 4),
    'leather': (leather, 5), 'rodwood': (lambda rng: wood(rng, 'rodwood', 30), 6), 'potiron': (potiron, 7),
    'gold': (gold, 12), 'stone': (stone, 13), 'leverwood': (lambda rng: wood(rng, 'leverwood', 24), 14),
    'leveriron': (leveriron, 15),
}
MATERIALS = {
    'pages': dict(picture='pages', repeat=None),
    'sheet': dict(picture='sheet', repeat=None),
    'parch': dict(picture='parch', repeat=0.25),
    'rollend': dict(picture='rollend', repeat=None),
    'leaves': dict(picture='leaves', repeat=0.04),
    'leather': dict(picture='leather', repeat=0.12),
    'rodwood': dict(picture='rodwood', repeat=0.08),
    'potiron': dict(picture='potiron', repeat=None),
    'coals': dict(picture='coals', repeat=0.6, glow=1.0),
    'gold': dict(picture='gold', repeat=0.1),
    'stone': dict(picture='stone', repeat=0.4),
    # The lever's boss a shade darker than its plate, so it stands out from it in a room's light.
    'boss': dict(picture='stone', repeat=0.4, colour=[0.68, 0.74, 0.72]),
    'leverwood': dict(picture='leverwood', repeat=0.2),
    'leveriron': dict(picture='leveriron', repeat=0.15),
    # Drawn with the object's own retail surface (SURFACES); no picture of their own.
    'shard': dict(picture='none', repeat=0.3),
    'mana': dict(picture='none', repeat=0.45),
}
# Clear crystal as the red crystals are: a little less clear than the blue crystals' 0.55, with a cut gem's sparkle.
CRYSTAL = {'clear': 0.4, 'refraction': 1.6, 'sparkle': 1.0}
# The mana shard stands in a mana field's glow, which a clear crystal let wash it pale (clear 0.4 and 0.25 both): it
# is a solid polished crystal in the game's blue instead.
# By index where an older era has the object too (surface numbers differ between eras), else by id.
SURFACES = {'shard': (0, CRYSTAL), 'mana': ('0x08000B2E', {'solid': True, 'gloss': 0.9})}


# --- Shapes -----------------------------------------------------------------------------------

def tri(mesh, mat, pts, n, uv):
    """A triangle facing as its corners' normals say."""
    pts = np.asarray(pts, float); n = np.asarray(n, float); uv = np.asarray(uv, float)
    if n.ndim == 1:
        n = np.repeat(n[None], 3, 0)
    fn = np.cross(pts[1] - pts[0], pts[2] - pts[0])
    if np.linalg.norm(fn) < 1e-14:
        return
    if np.dot(fn, n.sum(0)) < 0:
        pts, n, uv = pts[::-1], n[::-1], uv[::-1]
    mesh.add(mat, pts, n, uv)


def grid(mesh, mat, P, UV, wrap=True, flip=False, N=None, cols=None, bands=False):
    """A smooth surface through rows of points P[station][around] (closed round when `wrap`, its last column
    then repeating the first's place for the picture's seam), normals from the grid (out of a body whose rows go
    anticlockwise round its axis as the stations rise along it) unless N gives them; with `bands`, each band between
    two rows flat along its length (creased where the rows turn) and smooth round. A row drawn in to a point takes the
    mean of its neighbour's normals. `cols` limits the faces drawn to those columns."""
    P = np.asarray(P, float); UV = np.asarray(UV, float)
    S, M = P.shape[:2]
    if bands and N is None:
        for i in range(S - 1):
            sub = P[i:i + 2]
            grid(mesh, mat, sub, UV[i:i + 2], wrap, flip, normals(sub[[0, 1]], wrap, flip, along=sub[1] - sub[0]), cols)
        return
    if N is None:
        N = normals(P, wrap, flip)
    for i in range(S - 1):
        for j in range(M - 1):
            if cols is not None and j not in cols:
                continue
            a, b, c, d = (i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)
            for t in ((a, b, c), (a, c, d)):
                tri(mesh, mat, [P[k] for k in t], [N[k] for k in t], [UV[k] for k in t])


def normals(P, wrap=True, flip=False, along=None):
    """grid's normals for rows P: across the rows from neighbouring points, along them from neighbouring rows (or
    `along`, one direction for each column)."""
    S = P.shape[0]
    if wrap:
        core = P[:, :-1]
        dm = np.roll(core, -1, 1) - np.roll(core, 1, 1)
        dm = np.concatenate([dm, dm[:, :1]], 1)
    else:
        dm = np.gradient(P, axis=1)
    ds = np.broadcast_to(along, P.shape) if along is not None else np.gradient(P, axis=0)
    N = np.cross(dm, ds)
    if flip:
        N = -N
    l = np.linalg.norm(N, axis=-1, keepdims=True)
    N = N / (l + 1e-12)
    for i in range(S):
        if l[i].max() < 1e-12:
            k = i + 1 if i + 1 < S else i - 1
            m = N[k].mean(0)
            N[i] = m / (np.linalg.norm(m) + 1e-12)
    return N


def fan(mesh, mat, centre, ring, normal, uv_c, uv_ring, cn=None):
    """A cap: triangles from `centre` to each pair of `ring`'s points (closed), facing `normal` (the centre's own
    normal cn where it is domed)."""
    ring = np.asarray(ring, float)
    m = len(ring)
    for j in range(m):
        k = (j + 1) % m
        tri(mesh, mat, [centre, ring[j], ring[k]], [cn if cn is not None else normal, normal, normal],
            [uv_c, uv_ring[j], uv_ring[k]])


def frame(axis):
    """Two unit vectors square to `axis` and to each other."""
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    s = np.array([0, 0, 1.0]) if abs(a[2]) < 0.9 else np.array([1.0, 0, 0])
    b1 = np.cross(s, a); b1 /= np.linalg.norm(b1)
    return a, b1, np.cross(a, b1)


def lathe(mesh, mat, origin, axis, prof, sides, phase=0.0, rep=None, ellipse=(1.0, 1.0), basis=None):
    """A body turned round `axis` from `origin`: prof is [(along, radius)], `ellipse` scales the two cross axes.
    Picture: u round (in `rep` metres at the widest), v along."""
    a, b1, b2 = basis if basis is not None else frame(axis)
    o = np.asarray(origin, float)
    rep = rep or MATERIALS[mat]['repeat'] or 1.0
    ang = phase + np.arange(sides + 1) / sides * 2 * np.pi
    wide = max(r for _, r in prof)
    P = np.array([[o + a * s + (np.cos(t) * b1 * ellipse[0] + np.sin(t) * b2 * ellipse[1]) * r for t in ang] for s, r in prof])
    UV = np.array([[((t - phase) * wide / rep, -s / rep) for t in ang] for s, r in prof])
    # Rows go round b1 to b2: anticlockwise about b1 x b2, which is the axis.
    closed(mesh, mat, P, UV, lambda p: (np.dot(p - o, b1) / rep, np.dot(p - o, b2) / rep))
    return P


def closed(mesh, mat, P, UV, cap_uv, flip=False):
    """grid's smooth closed surface, its end rows drawn in to a point (if they are) as fans with the picture laid
    flat on them by cap_uv(point), so it doesn't pinch to a star there."""
    P = np.asarray(P, float); UV = np.asarray(UV, float)
    N = normals(P, True, flip)
    pt = lambda i: np.ptp(P[i], axis=0).max() < 1e-9
    i0 = 1 if pt(0) else 0
    i1 = len(P) - 2 if pt(len(P) - 1) else len(P) - 1
    grid(mesh, mat, P[i0:i1 + 1], UV[i0:i1 + 1], N=N[i0:i1 + 1])
    for tip, ring in ((0, 1), (len(P) - 1, len(P) - 2)):
        if not pt(tip):
            continue
        for j in range(P.shape[1] - 1):
            tri(mesh, mat, [P[tip, 0], P[ring, j], P[ring, j + 1]], [N[tip, 0], N[ring, j], N[ring, j + 1]],
                [cap_uv(P[tip, 0]), cap_uv(P[ring, j]), cap_uv(P[ring, j + 1])])


def chamfered(corners, c):
    """A closed ring of corners, each cut back `c` (a share of the shorter edge) along both its edges."""
    corners = np.asarray(corners, float)
    out = []
    for i, p in enumerate(corners):
        for q in (corners[i - 1], corners[(i + 1) % len(corners)]):
            out.append(p + (q - p) * c)
    return np.array(out)


def triangles(mesh):
    return sum(len(x) for vs in mesh.parts.values() for x in vs[0]) // 3


# --- Books and scrolls --------------------------------------------------------------------------

ROLL_R = 0.0225            # a rolled sheet's radius, as wide as the game's
X_PAPER = 0.1219           # the sheet's half width, as the game's
X_END = 0.15               # the knobs' ends


def knob(mesh, x0, sgn, y, z):
    """A turned dark-wood knob on the rod's end, from the roll's end face outwards to the game's 0.15."""
    prof = [(0.0, 0.0115), (0.0045, 0.0135), (0.008, 0.0092), (0.014, 0.0138), (0.022, 0.0115), (X_END - x0, 0.0)]
    lathe(mesh, 'rodwood', (sgn * x0, y, z), (sgn, 0, 0), prof, 6, phase=np.pi / 6)


def roll(mesh, y, z, sides=12, inward=1):
    """A rolled sheet along x at (y, z): its outer turn written as the game's are and a step proud where the sheet's
    edge lies underneath (towards -y when `inward` is 1), its two ends the spiral of its turns round the rod, and a
    knob on each end."""
    start = np.radians(-90 - 25 * inward)
    ang = start + np.arange(sides + 1) / sides * 2 * np.pi
    step = 0.0007
    # The outer turn climbs a little round the roll and drops back at the sheet's edge.
    rad = ROLL_R - step + step * (ang - start) / (2 * np.pi)
    ring = lambda x: [np.array([x, y + np.cos(a) * r, z + np.sin(a) * r]) for a, r in zip(ang, rad)]
    P = np.array([ring(-X_PAPER), ring(X_PAPER)])
    # The writing runs along the roll, a band of the sheet's middle lines round it.
    UV = np.array([[(u, 0.45 + (a - start) * ROLL_R / 0.312) for a in ang] for u in (0.0, 1.0)])
    # Rows go round from +y towards +z, anticlockwise about +x, as the rows run: normals out of it as built.
    grid(mesh, 'sheet', P, UV)
    # The step where the sheet's edge lies, facing on round the roll.
    mesh.face('parch', [P[0, -1], P[1, -1], P[1, 0], P[0, 0]], np.array([0, -np.sin(start), np.cos(start)]))
    for sgn in (-1, 1):
        r = [np.array([sgn * X_PAPER, y + np.cos(a) * rr, z + np.sin(a) * rr]) for a, rr in zip(ang[:-1], rad[:-1])]
        uvr = [(0.5 + 0.5 * np.cos(a) * sgn, 0.5 - 0.5 * np.sin(a)) for a in ang[:-1]]
        fan(mesh, 'rollend', np.array([sgn * X_PAPER, y, z]), r, np.array([sgn, 0, 0.0]), (0.5, 0.5), uvr)
        knob(mesh, X_PAPER, sgn, y, z)


def rolled_scrolls():
    """Two rolled scrolls side by side, as the game's (0x02000158)."""
    mesh = F.Mesh()
    for y in (-0.0255, 0.0255):
        roll(mesh, y, ROLL_R + 0.002, inward=-np.sign(y))
    return mesh


def open_scroll():
    """The open scroll (0x0200018A): its sheet lying between two rolls, rising gently into each, the writing on it."""
    mesh = F.Mesh()
    yr, zr = 0.1705, ROLL_R + 0.002
    for s in (-1, 1):
        roll(mesh, s * yr, zr, inward=s)
    # The sheet: from where it leaves one roll's underside, down to 4 mm over the table, and up into the other.
    n = 13
    a0 = np.radians(48)
    y_end = yr - ROLL_R * np.sin(a0)
    z_end = zr - ROLL_R * np.cos(a0)
    ys = np.linspace(-y_end, y_end, n)
    zs = 0.004 + (z_end - 0.004) * (np.abs(ys) / y_end) ** 3.2
    xs = np.array([-X_PAPER, 0.0, X_PAPER])
    lift = np.array([0.0012, 0.0, 0.0012])               # its long edges curl up a little
    P = np.array([[[x, yy, zz + lf] for x, lf in zip(xs, lift)] for yy, zz in zip(ys, zs)])
    # The picture down the sheet from the head (+y, its top) to its foot.
    arc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(ys), np.diff(zs)))])
    UV = np.array([[((x + X_PAPER) / (2 * X_PAPER), 1 - a / arc[-1]) for x in xs] for a in arc])
    grid(mesh, 'sheet', P, UV, wrap=False, N=face_up(P))
    return mesh


def face_up(P):
    """Normals of a surface lying face up, from its rows and columns."""
    ds = np.gradient(P, axis=0)
    dm = np.gradient(P, axis=1)
    N = np.cross(dm, ds)
    N *= np.sign(N[..., 2:3] + 1e-9)
    return N / np.linalg.norm(N, axis=-1, keepdims=True)


def open_book():
    """The open book (0x02000154): two blocks of leaves on the game's outline, each page curving up from the gutter
    and rounding down to its fore-edge, on a cover of dark blue leather a little larger."""
    mesh = F.Mesh()
    zb, zt = 0.0065, 0.0095                              # the cover's bottom (the game's) and top
    X, Y = 0.249, 0.1585
    corners = [(-X, -Y), (X, -Y), (X, Y), (-X, Y)]
    mesh.face('leather', [(x, y, zt) for x, y in corners], F.UP)
    for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
        out = np.array([y1 - y0, x0 - x1, 0.0])
        mesh.face('leather', [(x0, y0, zb), (x1, y1, zb), (x1, y1, zt), (x0, y0, zt)], out)
    # One page's top across it (x from the gutter, z), the game's: 0.019 at 0.04 to 0.2205 at 0.025, down to 0.243.
    top = [(0.006, 0.031), (0.016, 0.0385), (0.04, 0.0425), (0.09, 0.0425), (0.15, 0.0395), (0.2, 0.0345),
           (0.228, 0.0285), (0.2405, 0.0195)]
    foot = (0.2425, zt)
    Yp = 0.1533
    for s in (-1, 1):
        ys = np.array([-Yp, 0.0, Yp])
        P = np.array([[[s * x, y, z + (0.0012 * (1 - abs(y) / Yp) if 0.03 < x < 0.2 else 0)] for x, z in top] for y in ys])
        arc = np.concatenate([[0], np.cumsum([np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(top, top[1:])])])
        uu = arc / arc[-1]
        U = (0.5 + 0.5 * uu) if s > 0 else (0.5 - 0.5 * uu)
        UV = np.array([[(u, 0.5 - y / (2 * Yp)) for u in U] for y in ys])
        grid(mesh, 'pages', P, UV, wrap=False, N=face_up(P))
        # The head and tail of the leaves, and the fore-edge, in stacked lines.
        for y in (-Yp, Yp):
            poly = [(s * x, y, z) for x, z in top] + [(s * foot[0], y, foot[1]), (s * 0.006, y, zt)]
            mesh.face('leaves', poly, np.array([0, np.sign(y), 0.0]),
                      [(abs(p[0]) / 0.04, -(p[2]) / 0.04) for p in poly])
        fx0, fz0 = top[-1]
        mesh.face('leaves', [(s * fx0, -Yp, fz0), (s * fx0, Yp, fz0), (s * foot[0], Yp, foot[1]), (s * foot[0], -Yp, foot[1])],
                  np.array([s, 0, 0.0]), [(-Yp / 0.04, fz0 / 0.04), (Yp / 0.04, fz0 / 0.04), (Yp / 0.04, foot[1] / 0.04), (-Yp / 0.04, foot[1] / 0.04)])
        # The gutter, where the leaves part.
        gx, gz = top[0]
        mesh.face('leaves', [(s * gx, -Yp, zt), (s * gx, Yp, zt), (s * gx, Yp, gz), (s * gx, -Yp, gz)], np.array([-s, 0, 0.0]))
    return mesh


# --- The fire pot -------------------------------------------------------------------------------

# The game's six corners (at the rim and foot), and its outline as (height, share of them) from the measurements:
# a foot flaring out to the floor, a waist, the bowl flaring to the rim, the dish sinking to 0.39 in the middle.
POT_CORNERS = [(0.24, 0.0), (0.12, 0.2252), (-0.12, 0.2252), (-0.24, 0.0), (-0.12, -0.2252), (0.12, -0.2252)]
POT_PROFILE = [(0.0, 1.0), (0.018, 0.985), (0.1, 0.49), (0.35, 0.539), (0.43, 0.975), (0.444, 1.01),
               (0.452, 0.93), (0.436, 0.865)]


def fire_pot():
    """The iron fire pot (0x02000624) on the game's six-sided outline, each corner rounded off: a foot with a
    standing band, the waist, the bowl flaring to a rolled rim, and coals heaped glowing in its dish under the game's
    flame."""
    mesh = F.Mesh()
    ring = chamfered(POT_CORNERS, 0.1)                       # twelve points, anticlockwise from above
    m = len(ring)
    pts = np.vstack([ring, ring[:1]])
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    acc = np.concatenate([[0], np.cumsum(seg)])
    # u in sides: six across the whole round, measured round the outline so each side spans one.
    u = acc / acc[-1] * 6 + 0.5
    P = np.array([[[x * s, y * s, z] for x, y in pts] for z, s in POT_PROFILE])
    UV = np.array([[(uu, 1 - z / 0.452) for uu in u] for z, s in POT_PROFILE])
    grid(mesh, 'potiron', P, UV, bands=True)
    # The coals: a low glowing heap filling the dish inside its inner wall.
    z0, s0 = POT_PROFILE[-1]
    Bz.mound(mesh, [(x * s0, y * s0, z0) for x, y in ring], z0, (0.0, 0.0, 0.478), steps=((0.72, 0.5), (0.4, 0.85)))
    return mesh


# --- The crystals --------------------------------------------------------------------------------

def crystal_shard():
    """The floating crystal shard (0x01000D86): the game's square double point, its four corners cut back to eight
    sides, a short crown to the top point and a long pavilion in two tiers to the bottom one, each facet flat."""
    mesh = F.Mesh()
    zg, top, bot = 0.1315, 0.2379, -0.2379
    ring = chamfered([(0.1102, 0.1102), (-0.1102, 0.1102), (-0.1102, -0.1102), (0.1102, -0.1102)], 0.14)
    g = [np.array([x, y, zg]) for x, y in ring]
    c = np.array([0.0, 0.0, 0.0])
    # The pavilion's break: a ring turned half a step, drawn in, a third of the way down.
    zm = zg + (bot - zg) * 0.42
    mid = []
    for k in range(8):
        p = (g[k] + g[(k + 1) % 8]) / 2 * 0.62
        mid.append(np.array([p[0], p[1], zm]))
    apex, foot = np.array([0, 0, top]), np.array([0, 0, bot])
    for k in range(8):
        j = (k + 1) % 8
        mesh.face('shard', [g[k], g[j], apex], (g[k] + g[j]) / 2 - c + [0, 0, 0.05])
        mesh.face('shard', [g[k], g[j], mid[k]], (g[k] + g[j] + mid[k]) / 3 - c)
        mesh.face('shard', [mid[k - 1], g[k], mid[k]], (mid[k - 1] + g[k] + mid[k]) / 3 - c)
        mesh.face('shard', [mid[k - 1], mid[k], foot], (mid[k] + mid[k - 1]) / 2 - c - [0, 0, 0.05])
    return mesh


# The mana shard's crystal, from the game's: its upper ring, lower ring and points.
MANA_TOP = [(0.0953, 0.0095, 0.362), (0.0676, 0.082, 0.362), (-0.0376, 0.082, 0.302), (-0.0953, 0.0095, 0.362),
            (-0.0376, -0.083, 0.302), (0.0576, -0.063, 0.362)]
MANA_LOW = [(0.0953, 0.0095, 0.232), (0.0676, 0.082, 0.212), (-0.0176, 0.102, 0.122), (-0.0953, 0.0095, 0.232),
            (-0.0276, -0.083, 0.122), (0.0576, -0.063, 0.212)]
MANA_TIP, MANA_FOOT = (0.02, -0.0005, 0.482), (0.02, -0.0005, 0.002)
# Its three gold straps, each the game's five corners round the crystal and the height of its lower and upper edge there.
STRAPS = [[(-0.0518, -0.0997, 0.1629, 0.1776), (0.0997, -0.0565, 0.1951, 0.2112), (0.1013, 0.0781, 0.1945, 0.2106),
           (-0.0367, 0.1133, 0.1723, 0.1871), (-0.0819, 0.0083, 0.1535, 0.1682)],
          [(-0.0511, -0.0947, 0.2527, 0.2913), (0.103, -0.0565, 0.2527, 0.2913), (0.1047, 0.0781, 0.2527, 0.2913),
           (-0.0333, 0.1081, 0.2527, 0.2913), (-0.116, 0.0082, 0.2527, 0.2913)],
          [(-0.0256, -0.0947, 0.356, 0.3714), (0.103, -0.0565, 0.3283, 0.3457), (0.1047, 0.0781, 0.3283, 0.3457),
           (-0.0099, 0.1081, 0.3477, 0.363), (-0.0829, 0.0082, 0.3865, 0.4019)]]
STRAP_T = 0.0045           # the straps' thickness


def mana_shard():
    """The Nexus-keyed mana shard (0x020018C9): the game's six-sided blue crystal, its faces broken once at a slightly
    swelling middle and each point ending in a small cluster of facets, bound by three straps of beaten gold that keep
    the game's places, each a band with a rounded outer face and its corners bent sharp."""
    mesh = F.Mesh()
    top, low = np.array(MANA_TOP), np.array(MANA_LOW)
    mid = (top + low) / 2
    c2 = mid.mean(0)
    mid = c2 + (mid - c2) * [1.05, 1.05, 1.0]
    tip, foot = np.array(MANA_TIP), np.array(MANA_FOOT)
    t1 = tip + (top - tip) * 0.4 + [0, 0, 0.012]
    f1 = foot + (low - foot) * 0.4 - [0, 0, 0.012]
    cz = lambda q: np.array([c2[0], c2[1], np.mean([p[2] for p in q])])
    for k in range(6):
        j = (k + 1) % 6
        for q in ([low[k], low[j], mid[j], mid[k]], [mid[k], mid[j], top[j], top[k]],
                  [top[k], top[j], t1[j], t1[k]], [low[j], low[k], f1[k], f1[j]]):
            mesh.face('mana', q, np.mean(q, 0) - cz(q))
        mesh.face('mana', [t1[k], t1[j], tip], np.mean([t1[k], t1[j]], 0) - c2 + [0, 0, 0.08])
        mesh.face('mana', [f1[j], f1[k], foot], np.mean([f1[k], f1[j]], 0) - c2 - [0, 0, 0.08])
    for strap in STRAPS:
        band(mesh, strap)
    return mesh


def band(mesh, corners):
    """A gold strap through five corners (x, y, z low, z high): its inner face, a rounded outer face, and its top and
    bottom edges, each corner mitred."""
    n = len(corners)
    c = np.mean([(x, y) for x, y, _, _ in corners], 0)
    lo = np.array([(x, y, a) for x, y, a, _ in corners])
    hi = np.array([(x, y, b) for x, y, _, b in corners])
    # Outward at each corner: the bisector of its two sides' outward normals, scaled so the faces stay parallel.
    outs = []
    for k in range(n):
        p0, p1, p2 = lo[k - 1][:2], lo[k][:2], lo[(k + 1) % n][:2]
        n0 = np.array([p1[1] - p0[1], p0[0] - p1[0]]); n0 /= np.linalg.norm(n0)
        n1 = np.array([p2[1] - p1[1], p1[0] - p2[0]]); n1 /= np.linalg.norm(n1)
        if np.dot(n0, p1 - c) < 0:
            n0, n1 = -n0, -n1
        b = n0 + n1; b /= np.linalg.norm(b)
        outs.append(np.array([*(b / np.dot(b, n0)), 0.0]))
    outs = np.array(outs)
    t = STRAP_T
    # The section's faces as pairs of rows (out, share up, normal out, normal up): the inner face, the top edge, the
    # rounded outer face in three, and the bottom edge.
    faces = [((0.0, 0.0, -1, 0), (0.0, 1.0, -1, 0)), ((0.0, 1.0, 0, 1), (t * 0.55, 1.0, 0, 1)),
             ((t * 0.55, 1.0, 0.45, 1), (t, 0.8, 1, 0.3)), ((t, 0.8, 1, 0.3), (t, 0.2, 1, -0.3)),
             ((t, 0.2, 1, -0.3), (t * 0.55, 0.0, 0.45, -1)), ((t * 0.55, 0.0, 0, -1), (0.0, 0.0, 0, -1))]
    L = np.concatenate([[0], np.cumsum([np.linalg.norm(lo[(k + 1) % n] - lo[k]) for k in range(n)])])
    for a, b in faces:
        for k in range(n):
            j = (k + 1) % n
            rows = []
            for o, up, no, nu in (a, b):
                for idx, along in ((k, L[k]), (j, L[k + 1])):
                    up_v = hi[idx] - lo[idx]
                    width = np.linalg.norm(up_v)
                    up_v = up_v / width
                    p = lo[idx] + (hi[idx] - lo[idx]) * up + outs[idx] * o
                    nn = outs[idx] / np.linalg.norm(outs[idx]) * no + up_v * nu
                    rows.append((p, nn / np.linalg.norm(nn), (along / 0.1, (o + up * width) / 0.1)))
            for q in ((0, 1, 3), (0, 3, 2)):
                r = [rows[i] for i in q]
                tri(mesh, 'gold', [x[0] for x in r], [x[1] for x in r], [x[2] for x in r])


# --- The wall lever -----------------------------------------------------------------------------

PLATE, ARM = '0x010012C5', '0x010012C6'


def plate():
    """The lever's wall plate (0x010012C5): the game's bevelled stone slab, its corners rounded off, its front edge
    rounded over."""
    mesh = F.Mesh()
    back = [(0.2, 0.1771), (-0.2, 0.1771), (-0.2, -0.1771), (0.2, -0.1771)]
    rings = [(0.0364, 1.0, 0.04), (-0.029, 0.83, 0.05), (-0.0364, 0.785, 0.06)]
    pts = []
    for y, s, ch in rings:
        r = chamfered([(x * s, z * s) for x, z in back], ch)
        pts.append([np.array([x, y, z]) for x, z in r])
    pts.append(pts[-1])
    for r0, r1 in zip(pts, pts[1:-1]):
        for k in range(8):
            j = (k + 1) % 8
            q = [r0[k], r0[j], r1[j], r1[k]]
            out = np.mean(q, 0) * [1, 0, 1] + [0, -0.02, 0]
            mesh.face('stone', q, out)
    mesh.face('stone', pts[-1], np.array([0, -1.0, 0]))
    return mesh


def arm():
    """The lever's arm (0x010012C6), turning about y through its origin as the game swings it: the game's five-sided
    stone boss with its front edge bevelled and an iron pin in its middle, and the handle rising from it, an iron
    socket, an oak shaft with its corners taken off, and an iron cap."""
    mesh = F.Mesh()
    penta = [(0.0983, 0.0), (0.0675, 0.0983), (-0.0688, 0.0983), (-0.0983, 0.0), (0.0, -0.0983)]
    cx = np.mean([p[0] for p in penta]); cz = np.mean([p[1] for p in penta])
    inset = lambda d: [(cx + (x - cx) * (1 - d), cz + (z - cz) * (1 - d)) for x, z in penta]
    rings = [(0.0495, penta), (-0.034, penta), (-0.0495, inset(0.16))]
    pts = [[np.array([x, y, z]) for x, z in r] for y, r in rings]
    for r0, r1 in zip(pts, pts[1:]):
        for k in range(5):
            j = (k + 1) % 5
            q = [r0[k], r0[j], r1[j], r1[k]]
            m = np.mean(q, 0)
            mesh.face('boss', q, np.array([m[0] - cx, 0.0, m[2] - cz]))
    mesh.face('boss', pts[-1], np.array([0, -1.0, 0]))
    mesh.face('boss', pts[0], np.array([0, 1.0, 0]))
    # The pin through the boss, its head proud of the front.
    lathe(mesh, 'leveriron', (0.0, -0.0495, 0.0), (0, -1, 0), [(0.0, 0.03), (0.006, 0.029), (0.0085, 0.022), (0.009, 0.0)], 8)
    # The handle: rows of a rectangle with its corners cut, (z, half width x, half depth y, material up to the next).
    rect = lambda hx, hy: chamfered([(hx, hy), (-hx, hy), (-hx, -hy), (hx, -hy)], 0.16)
    yc = 0.0013
    rows = [(0.0983, 0.068, 0.0495, 'leveriron'), (0.172, 0.051, 0.038, 'leveriron'), (0.176, 0.0465, 0.0335, 'leverwood'),
            (0.383, 0.0455, 0.0325, 'leveriron'), (0.387, 0.0505, 0.0375, 'leveriron'), (0.42, 0.049, 0.0355, 'leveriron')]
    for (z0, x0, y0, mat), (z1, x1, y1, _) in zip(rows, rows[1:]):
        r0 = [np.array([x, y + yc, z0]) for x, y in rect(x0, y0)]
        r1 = [np.array([x, y + yc, z1]) for x, y in rect(x1, y1)]
        P = np.array([r0 + r0[:1], r1 + r1[:1]])
        per = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(r0 + r0[:1], (r0 + r0[:1])[1:])])])
        UV = np.array([[(p / MATERIALS[mat]['repeat'], -z / MATERIALS[mat]['repeat']) for p in per] for z in (z0, z1)])
        grid(mesh, mat, P, UV, N=handle_normals(P))
    topr = [np.array([x, y + yc, 0.42]) for x, y in rect(0.049, 0.0355)]
    fan(mesh, 'leveriron', np.array([0, yc, 0.426]), topr, np.array([0, 0, 1.0]), (0, 0),
        [(p[0] / 0.15, p[1] / 0.15) for p in topr])
    return mesh


def handle_normals(P):
    """Smooth normals round a band of the handle, out from its middle and leaning with its taper."""
    c = P.mean((0, 1))
    N = P - [c[0], c[1], 0] * np.ones_like(P)
    N[..., 2] = 0
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    return N


# --- Writing it out -----------------------------------------------------------------------------

# What each model is drawn for, its maker and its limit (five times the game's triangles).
MODELS = {
    '0x02000158': (rolled_scrolls, 370),
    '0x02000154': (open_book, 120),
    '0x0200018A': (open_scroll, 370),
    '0x02000624': (fire_pot, 230),
    '0x01000D86': (crystal_shard, 40),
    '0x020018C9': (mana_shard, 270),
    PLATE: (plate, 50),
    ARM: (arm, 160),
}


def tidy(path):
    """Gives the written model's SURFACES materials the object's own retail surface with their matter, and keeps
    only the pictures its materials still name."""
    doc = json.load(open(path))
    old = [im['uri'] for im in doc.get('images', [])]
    texs = doc.get('textures', [])
    images = []

    def walk(o):
        if isinstance(o, dict):
            for key, val in o.items():
                if key == 'index' and isinstance(val, int):
                    uri = old[texs[val]['source']]
                    if uri not in images:
                        images.append(uri)
                    o[key] = images.index(uri)
                else:
                    walk(val)
    for m in doc['materials']:
        if m['name'] in SURFACES:
            sid, matter = SURFACES[m['name']]
            name = m['name']
            m.clear()
            m.update({'name': name, 'extras': {'retail_surface' if isinstance(sid, int) else 'retail_surface_id': sid, **matter}})
        else:
            walk(m)
    doc['images'] = [{'uri': u} for u in images]
    doc['textures'] = [{'source': i} for i in range(len(images))]
    if not images:
        del doc['images'], doc['textures']
    open(path, 'w').write(json.dumps(doc, indent=1))


def manifest(pack):
    """The [[model]] tables, replacing this script's earlier ones (keeping their fingerprints), before the first
    variant table."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    prints = {}
    for id in MODELS:
        m = re.search(r'\[\[model\]\]\nid = "' + id + r'"\n(fingerprint = "[^"]*"\n)?', t)
        if m and m.group(1):
            prints[id] = m.group(1)
        t = re.sub(r'^\[\[model\]\]\nid = "' + id + r'"\n.*?(?=^\[\[(?!model\.lod)|\Z)', '', t, flags=re.S | re.M)
    add = ''.join(f'''[[model]]
id = "{id}"
{prints.get(id, '')}author = "Generated by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

[[model.lod]]
file = "{OUT}/{id}.gltf"

''' for id in MODELS)
    at = t.find('\n[[variant')
    t = t[:at + 1] + add + t[at + 1:] if at >= 0 else t.rstrip() + '\n\n' + add.rstrip() + '\n'
    open(path, 'w').write(t)


if __name__ == '__main__':
    pack = sys.argv[1]
    F.TOOL, F.OUT, F.MATERIALS = TOOL, OUT, MATERIALS
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    only = set(sys.argv[2:])
    for name, (paint, k) in PICTURES.items():
        if not only or name in only:
            F.save(pack, name, paint(np.random.default_rng(5150 + k)))
    if not only or 'coals' in only:
        F.save(pack, 'coals', Bz.coals(np.random.default_rng(6104)))
    for id, (build, limit) in MODELS.items():
        mesh = build()
        n = triangles(mesh)
        print(id, n, 'triangles, limit', limit)
        if n > limit:
            sys.exit(f'{id} has {n} triangles, over {limit}')
        path = os.path.join(pack, OUT, f'{id}.gltf')
        F.write_gltf(path, mesh, weld=True, final=False)
        tidy(path)
        lean_pictures.lean(path)  # flat pictures as factors, occlusion in the metal-rough picture's red
    manifest(pack)
