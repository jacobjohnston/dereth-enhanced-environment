# Furniture built anew for one place, drawn everywhere else as [[model]] entries in the game's own colours, and
# furniture built anew for everywhere: the Town Network's bookcase (closed at the back, its books in a lighter form,
# and five other looks with their own shelving and books, [[variant.look]] entries each bookcase takes one of by where
# it stands), cask and open cask (the garbage barrel), the Facility Hub's wall torch (in a lighter form), the plank crates, alone and stacked, and the plank bed,
# made up with a pelt painted as the sleeping mat's is and the bedroll for a pillow (gen_pack.mjs's own model and
# pictures, read from the pack), and the red crystals, as clear crystal in the game's own red. Each keeps retail's outline, so the game still stops you where it did, and stays
# within its triangle limit (LIMITS). Every picture is painted from code in the game's colours for that piece,
# measured once from the game's own pictures and kept here, so no pixel of the game's is kept. Wood is aged as the
# game paints it: each board darker towards its ends and edges, never splattered with grime.
# Needs Python with numpy and scipy, ImageMagick (`magick`) and Node.js (`node`, for the bed's pelt).
# aged_furniture.py <pack folder> [--only NAME,...] [--studio <folder>]
import json, os, re, subprocess, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import lean_pictures
import tn_furniture as T
import hub_furniture as Hb
import bookcase as Bk

TOOL = 'aged_furniture.py'
OUT = 'aged'
PACK = 'pack'
UP = np.array([0.0, 0.0, 1.0])
AXES = np.eye(3)

# The most triangles each piece's nearest level may have, as the developer set them: five times retail's unless
# given.
LIMITS = {'redcrystal': 80, 'redcrystals': 260, 'vat': 400, 'lectern': 250, 'bookcase': 600, **{f'bookcase{k}': 600 for k in range(2, 7)}, 'torch': 300, 'cask': 400, 'opencask': 400, 'crate': 300, 'crates2': 600, 'crates3': 900, 'crates5': 1500,
          'bed': 500, 'bench': 160, 'stool': 260, 'desk': 290, 'roundtable': 190, 'table': 260, 'chair': 260, 'longtable': 260, 'ropebridge': 1660, 'woodbridge': 1280, 'mixedbridge': 1470}


# --- Pictures ---------------------------------------------------------------------------------

# The game's colours (sRGB): each channel's 2, 10, 50, 90 and 98% texels in the part of its picture named.
Q = [2, 10, 50, 90, 98]
MATCH = {
    # The cask's staves and hoops, 0x05000A91.
    'staves': [[0.153, 0.067, 0.016], [0.224, 0.149, 0.059], [0.357, 0.275, 0.133], [0.498, 0.384, 0.263], [0.569, 0.49, 0.353]],
    'hoop': [[0.086, 0.043, 0.016], [0.118, 0.129, 0.118], [0.224, 0.255, 0.239], [0.447, 0.463, 0.431], [0.616, 0.612, 0.588]],
    # The torch's handle and the iron band under its head, 0x05002A9F.
    'handle': [[0.129, 0.078, 0.031], [0.259, 0.173, 0.063], [0.42, 0.282, 0.094], [0.498, 0.349, 0.129], [0.58, 0.412, 0.129]],
    'wrought': [[0.031, 0.016, 0.0], [0.063, 0.078, 0.063], [0.129, 0.141, 0.161], [0.353, 0.385, 0.388], [0.451, 0.412, 0.451]],
    # The crate's corner irons, 0x05000C92.
    'iron': [[0.004, 0.0, 0.0], [0.031, 0.043, 0.02], [0.063, 0.059, 0.067], [0.211, 0.22, 0.195], [0.34, 0.339, 0.327]],
    # The wooden bridge's plank bands, the iron across both ends of 0x05002620.
    'shoe': [[0.031, 0.04, 0.031], [0.031, 0.047, 0.031], [0.094, 0.118, 0.094], [0.216, 0.243, 0.224], [0.32, 0.345, 0.325]],
}
# The game's boards (sRGB): the middle of a board and its ends, where its picture darkens them. The middles are a
# tenth darker than the game's brightest: the developer found them too light and new.
WOOD = {
    # The crate's frame and middle boards, 0x05000C92 (the bed's frame is the same picture).
    'crate': ((0.44, 0.33, 0.16), (0.14, 0.12, 0.07)),
    'cratepanel': ((0.46, 0.35, 0.18), (0.12, 0.11, 0.08)),
    # The bookcase's frame, 0x05000B15's stiles and rails, and its sides, 0x05000E13.
    'bookcase': ((0.27, 0.18, 0.06), (0.08, 0.055, 0.025)),
    # The lectern, 0x05000E13 and 0x05000E5C: their middle colour, lighter than the bookcase's as the game draws it.
    'lectern': ((0.36, 0.24, 0.075), (0.15, 0.095, 0.03)),
    # The rope bridge's planks and posts, 0x05002620 (the dungeon door's wood): a tenth under its 90% texel, its ends
    # about half its middle.
    'bridge': ((0.41, 0.28, 0.145), (0.14, 0.1, 0.05)),
}
# The bridges' tarred post tops: near black, a little warm.
TAR = (0.03, 0.026, 0.022)
# The bridge's rope, 0x050017F0: its middle colour.
ROPE = (0.322, 0.259, 0.192)
# The bed's linen, 0x05000BE4's sheet: its middle colour.
LINEN = (0.537, 0.498, 0.459)
# The books' brightness (the mean of the channels) at 10, 50 and 90% on 0x05000B15's shelves; their colours kept.
BOOKS = [0.063, 0.149, 0.361]


def knots(src, dst):
    """A rising map through (src, dst) knots, carried on past the ends at the end segments' slopes."""
    src = np.maximum.accumulate(np.asarray(src, float) + np.arange(len(src)) * 1e-6)
    dst = np.asarray(dst, float)
    lo = (dst[1] - dst[0]) / (src[1] - src[0])
    hi = (dst[-1] - dst[-2]) / (src[-1] - src[-2])
    return lambda x: np.where(x < src[0], dst[0] + (x - src[0]) * lo,
                              np.where(x > src[-1], dst[-1] + (x - src[-1]) * hi, np.interp(x, src, dst)))


def matched(m, key):
    """The picture's colour carried channel by channel onto the game's 2-98% texels for `key`."""
    a, t = m['albedo'], np.array(MATCH[key])
    out = np.empty_like(a)
    for c in range(3):
        out[..., c] = knots(np.percentile(a[..., c], Q), t[:, c])(a[..., c])
    m['albedo'] = np.clip(out, 0, 1)
    return m


def bright(m, key):
    """The picture's brightness (the mean of its channels) carried onto the game's for `key`, its hue kept: for
    metal, whose dents and rust a channel-by-channel match would overstate."""
    a = m['albedo']
    lum = a.mean(-1)
    t = np.array(MATCH[key]).mean(-1)
    to = knots(np.percentile(lum, Q), t)(lum)
    m['albedo'] = np.clip(a * (np.maximum(to, 0) / np.maximum(lum, 1e-4))[..., None], 0, 1)
    return m


def aged(rng, m, amount):
    """Grime in small soft patches and fine dirt, darkening the picture and roughening it where it gathers (the
    cask's staves and the torch's handle, as they passed)."""
    n = m['H'].shape[0]
    cloud = F.smooth(F.noise(rng, (n, n), 2.2, 4, 40) * 0.45 + 0.45)
    fine = np.clip(F.noise(rng, (n, n), 1.2, 30, 200) * 0.5, 0, 1)
    dirt = np.clip(0.6 * cloud + 0.4 * fine, 0, 1)
    m['albedo'] = m['albedo'] * (1 - amount * dirt)[..., None]
    # Old dry wood is matte: no sheen to wash its colour out.
    m['rough'] = np.clip(np.maximum(m['rough'], 0.82) + 0.1 * dirt, 0, 1)
    return m


def edges(n, k, power=1.6):
    """0 at a picture's edges along its second axis rising to 1 a share `k` in, softly."""
    v = (np.arange(n) + 0.5) / n
    return F.smooth(np.minimum(v, 1 - v) / k) ** power


def grain(rng, n=512, rings=8):
    """Wood's grain along u as a brightness about 1 and a height: `rings` late-wood lines across the picture,
    wandering, long dark streaks drawn out along it, and fine pores."""
    g = T.grain(rng, '#808080', 0.8, rings=rings, n=n)
    lum = g['albedo'].mean(-1)
    late = lum / lum.mean() - 1
    streak = ndimage.uniform_filter1d(F.noise(rng, (n, n), 1.0, 6, 200), 120, axis=1, mode='wrap')
    streak = (streak - streak.mean()) / (streak.std() + 1e-9)
    pores = ndimage.uniform_filter1d((F.noise(rng, (n, n), 0.3, 60, 256) > 1.6).astype(float), 9, axis=1, mode='wrap')
    factor = 1 + 1.4 * late + 0.13 * streak - 0.35 * pores
    return np.clip(factor, 0.45, 1.5), g['H'] + 0.12 * streak - 0.25 * pores


def board(rng, wood, ramp=0.4):
    """One board laid by hand along its whole length (u) and once across its width (v): the game's colour in its
    middle, darkening smoothly to the game's colour at its ends, a little darker along its edges and quiet in its
    grain; aged, not dirtied."""
    n = 512
    middle, ends = (np.array(c) for c in WOOD[wood])
    g, H = grain(rng, n)
    v, u = (np.mgrid[0:n, 0:n] + 0.5) / n
    along = F.smooth(np.minimum(u, 1 - u) / ramp) ** 1.3
    side = 0.75 + 0.25 * F.smooth(np.minimum(v, 1 - v) / 0.2)
    wear = 1 + 0.05 * F.noise(rng, (n, n), 2.6, 1, 4)
    col = (ends + (middle - ends) * along[..., None]) * (g * side * wear)[..., None]
    # A knot 2.5 cm by 6 cm, on a board about 0.25 m wide and 1.5 m long.
    return dict(repeat=None, depth=0.0015, albedo=np.clip(col, 0, 1), H=H - 0.2 * (1 - side), wood=True,
                knot=(0.012 / 0.25 * n, 0.03 / 1.5 * n, True), rough=np.full((n, n), 0.86),
                metal=np.zeros((n, n)), ao=0.8 + 0.2 * side)


def boards(rng, wood, count, ramp=0.38):
    """A panel of `count` upright boards laid by hand over a whole face (u across, v up): each the game's colour in its
    middle darkening to its ends, its own tone, dark joints between, shaded a little where the frame meets it."""
    n = 512
    middle, ends = (np.array(c) for c in WOOD[wood])
    g, H = grain(rng, n, 7 * count)
    g, H = g.T, H.T
    v, u = (np.mgrid[0:n, 0:n] + 0.5) / n
    k = np.minimum((u * count).astype(int), count - 1)
    gap = np.minimum((u * count) % 1, 1 - (u * count) % 1) / count
    joint = gap < 0.004
    tone = rng.uniform(0.88, 1.08, count)[k]
    along = F.smooth(np.minimum(v, 1 - v) / ramp) ** 1.3
    beside = 0.55 + 0.45 * F.smooth(np.minimum(u, 1 - u) / 0.14)
    near = 1 - 0.3 * (1 - F.smooth(gap / 0.02))
    col = (ends + (middle - ends) * along[..., None]) * (g * tone * beside * near)[..., None]
    col = np.where(joint[..., None], np.array(ends) * 0.35, col)
    # A knot 2.5 cm by 6 cm, on a panel of boards about 0.18 m wide and 0.8 m high.
    return dict(repeat=None, depth=0.0015, albedo=np.clip(col, 0, 1), H=np.where(joint, 0.0, H), wood=True,
                knot=(0.012 / (0.18 * count) * n, 0.03 / 0.8 * n, False), rough=np.full((n, n), 0.86),
                metal=np.zeros((n, n)), ao=np.where(joint, 0.5, 0.8 + 0.2 * beside))


def plate(rng):
    """A corner iron laid by hand over its face: black iron a little pitted, its edge bevelled, and two domed rivets
    down its middle, at the game's crate irons' brightness."""
    n = 256
    v, u = (np.mgrid[0:n, 0:n] + 0.5) / n
    pits = np.clip(F.noise(rng, (n, n), 0.8, 20, 120) - 1.9, 0, 1) * 0.5
    cloud = F.noise(rng, (n, n), 2.4, 2, 20)
    rim = F.smooth(np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) / 0.08)
    H = 0.4 + 0.15 * rim - 0.2 * pits
    for cy in (0.3, 0.72):
        d = np.hypot(u - 0.5, v - cy) / 0.09
        H = np.maximum(H, np.where(d < 1, 0.55 + 0.4 * np.sqrt(np.clip(1 - d * d, 0, 1)), 0))
    col = F.hexc('#3a3836') * (1 + 0.12 * cloud - 0.4 * pits)[..., None] * (0.75 + 0.25 * rim)[..., None]
    m = dict(repeat=None, depth=0.004, albedo=np.clip(col, 0, 1), H=H, rough=np.clip(0.6 + 0.1 * cloud + 0.2 * pits, 0, 1),
             metal=np.full((n, n), 0.75), ao=0.85 + 0.15 * rim)
    return bright(m, 'iron')


def shoe(rng):
    """The wooden bridge's iron plank shoe laid by hand over a face: iron a little pitted, its edge bevelled, three
    domed rivets in a row along its middle, in the game's band colours."""
    n = 256
    v, u = (np.mgrid[0:n, 0:n] + 0.5) / n
    pits = np.clip(F.noise(rng, (n, n), 0.8, 20, 120) - 1.9, 0, 1) * 0.5
    cloud = F.noise(rng, (n, n), 2.4, 2, 20)
    rim = F.smooth(np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) / 0.08)
    H = 0.4 + 0.15 * rim - 0.2 * pits
    for cx in (1 / 6, 1 / 2, 5 / 6):
        d = np.hypot((u - cx) * 2, v - 0.5) / 0.16
        H = np.maximum(H, np.where(d < 1, 0.55 + 0.4 * np.sqrt(np.clip(1 - d * d, 0, 1)), 0))
    col = F.hexc('#3a3836') * (1 + 0.12 * cloud - 0.4 * pits + 0.5 * np.clip(H - 0.6, 0, 1))[..., None] * (0.75 + 0.25 * rim)[..., None]
    m = dict(repeat=None, depth=0.004, albedo=np.clip(col, 0, 1), H=H, rough=np.clip(0.6 + 0.1 * cloud + 0.2 * pits, 0, 1),
             metal=np.full((n, n), 0.75), ao=0.85 + 0.15 * rim)
    return matched(m, 'shoe')


def tar(rng):
    """The bridges' post tops: a coat of black tar, a little lumpy where it set, with a soft sheen dulled further in
    patches."""
    n = 256
    lump = F.smooth(F.noise(rng, (n, n), 2.0, 6, 60) * 0.5 + 0.5)
    dull = np.clip(F.noise(rng, (n, n), 2.4, 3, 30) * 0.5 + 0.5, 0, 1)
    col = np.ones((n, n, 3)) * np.array(TAR) * (0.9 + 0.2 * lump)[..., None]
    return dict(repeat=0.5, depth=0.0015, albedo=np.clip(col, 0, 1), H=lump, rough=np.clip(0.5 + 0.15 * dull, 0, 1),
                metal=np.zeros((n, n)), ao=np.ones((n, n)))


def rope(rng):
    """Rope laid of three strands twisting round it, as the pack's rope walkways' (u round, v along: two full turns
    to the picture), each strand rounded and fine-fibred, dark in the grooves between them, in the bridge's rope
    colour."""
    w, h = 128, 256
    v, u = np.mgrid[0:h, 0:w] + 0.5
    v, u = v / h, u / w
    s = (u * 3 + v * 2) % 1
    rise = np.sin(np.pi * s) ** 0.55 * (0.88 + 0.12 * (0.5 + 0.5 * np.sin((u * 3 - v * 2) * 2 * np.pi * 7 + s * 9)))
    g = (0.22 + 0.78 * rise) * (0.86 + 0.28 * np.clip(F.noise(rng, (h, w), 1.4, 4, 40) * 0.5 + 0.5, 0, 1))
    col = np.array(ROPE) / 0.62 * g[..., None]
    return dict(repeat=None, depth=0.004, albedo=np.clip(col, 0, 1), H=rise, rough=np.full((h, w), 0.92),
                metal=np.zeros((h, w)), ao=0.6 + 0.4 * rise)


def books(rng):
    """The bookcase's books, their colours kept and their brightness brought to the game's books."""
    m = Bk.books(rng)
    a = m['albedo']
    lum = a.mean(-1)
    to = knots(np.percentile(lum, [10, 50, 90]), BOOKS)(lum)
    m['albedo'] = np.clip(a * (np.maximum(to, 0) / np.maximum(lum, 1e-4))[..., None], 0, 1)
    return m


# Two more atlases of book looks for the bookcase's other looks: faded cloth and vellum, and dark leather with bright
# gilt; each's brightness against the game's books.
CLOTH = ['#6b6a4e', '#7d7258', '#a8987a', '#4e5a48', '#5f4f3e', '#8a7f6a', '#3e4a50', '#77704f', '#5a6058', '#9a8c70',
         '#6e5a48', '#4a4a3a', '#b0a080', '#5d5246', '#6a6e60', '#43403a']
DARK = ['#3a0e0e', '#1a1414', '#2a1a10', '#14202a', '#401818', '#2a2a14', '#100c0c', '#3a2416', '#1e2a1a', '#2a0f1e',
        '#4a2a14', '#181818', '#30140c', '#1c1c2c', '#3c1c10', '#262018']


def atlas(rng, leather, scale):
    """bookcase.py's atlas of book looks bound in `leather`, at `scale` times the game's books' brightness."""
    old = Bk.LEATHER
    Bk.LEATHER = leather
    m = Bk.books(rng)
    Bk.LEATHER = old
    lum = m['albedo'].mean(-1)
    to = knots(np.percentile(lum, [10, 50, 90]), [b * scale for b in BOOKS])(lum)
    m['albedo'] = np.clip(m['albedo'] * (np.maximum(to, 0) / np.maximum(lum, 1e-4))[..., None], 0, 1)
    return m


def pages(rng):
    m = Bk.pages(rng)
    m['albedo'] = m['albedo'] * 0.7
    return m


def staves(rng):
    """The cask's staves, darkened towards its two heads (a repeat is the cask's height) and in their joints."""
    m = T.staves(rng)
    n = m['H'].shape[0]
    m['albedo'] = m['albedo'] * (0.45 + 0.55 * edges(n, 0.25))[:, None, None]
    return matched(aged(rng, m, 0.3), 'staves')


def ticking(rng):
    """The mattress's linen: a fine plain weave, a little slubbed, the game's sheet colour, barely soiled."""
    n = 512
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    weave = 0.5 * (np.sin(x * 2 * np.pi * 220) + np.sin(y * 2 * np.pi * 220))
    slub = F.noise(rng, (n, n), 1.0, 40, 200)
    soil = F.smooth(F.noise(rng, (n, n), 2.4, 2, 12) * 0.4 + 0.4)
    col = (0.97 + 0.03 * weave + 0.03 * slub - 0.05 * soil)[..., None] * np.ones(3)
    col = col * np.array(LINEN) / np.median(col.reshape(-1, 3), 0)
    H = 0.5 + 0.04 * weave + 0.03 * slub
    return dict(repeat=0.5, depth=0.0003, albedo=np.clip(col, 0, 1), H=H, rough=np.full((n, n), 0.92), metal=0 * H,
                ao=np.ones_like(H))


# Each picture's painter and its seed (the cask's and the torch's as they passed).
PAINTERS = {
    'books': (books, 4101),
    'books2': (lambda rng: atlas(rng, CLOTH, 1.15), 4207),
    'books3': (lambda rng: atlas(rng, DARK, 0.9), 4208),
    'pages': (pages, 4102),
    'wrought': (lambda rng: bright(Hb.wrought(rng), 'wrought'), 4105),
    'handle': (lambda rng: matched(aged(rng, Hb.handle(rng), 0.3), 'handle'), 4106),
    'wrapping': (Hb.wrapping, 4107),
    'staves': (staves, 4108),
    'hoop': (lambda rng: bright(T.hoop(rng), 'hoop'), 4109),
    'board': (lambda rng: board(rng, 'crate'), 4201),
    'panel': (lambda rng: boards(rng, 'cratepanel', 4), 4202),
    'plate': (plate, 4203),
    'caseboard': (lambda rng: board(rng, 'bookcase', 0.3), 4204),
    'caseback': (lambda rng: boards(rng, 'bookcase', 5, 0.25), 4205),
    'lectboard': (lambda rng: board(rng, 'lectern', 0.3), 4208),
    'lectpanel': (lambda rng: boards(rng, 'lectern', 3, 0.25), 4207),
    'ticking': (ticking, 4206),
    'bridgeboard': (lambda rng: board(rng, 'bridge', 0.3), 4209),
    'rope': (rope, 4210),
    'shoe': (shoe, 4211),
    'tar': (tar, 4212),
}
MATERIALS = {
    'books': dict(picture='books', repeat=None),
    'books2': dict(picture='books2', repeat=None),
    'books3': dict(picture='books3', repeat=None),
    'pages': dict(picture='pages', repeat=None),
    'wrought': dict(picture='wrought', repeat=0.25),
    'handle': dict(picture='handle', repeat=0.3),
    'wrapping': dict(picture='wrapping', repeat=0.16, glow=1.6),
    'staves': dict(picture='staves', repeat=1.0),
    'hoop': dict(picture='hoop', repeat=None),
    'board': dict(picture='board', repeat=None),
    'panel': dict(picture='panel', repeat=None),
    'plate': dict(picture='plate', repeat=None),
    'caseboard': dict(picture='caseboard', repeat=None),
    'caseback': dict(picture='caseback', repeat=None),
    'lectboard': dict(picture='lectboard', repeat=None),
    'lectpanel': dict(picture='lectpanel', repeat=None),
    'iron': dict(picture='plate', repeat=None),
    'ticking': dict(picture='ticking', repeat=0.5),
    'bridgeboard': dict(picture='bridgeboard', repeat=None),
    'rope': dict(picture='rope', repeat=None),
    'shoe': dict(picture='shoe', repeat=None),
    'tar': dict(picture='tar', repeat=0.5),
    # The bed's pelt and bedroll, pictures painted by shapes.mjs (see SHAPED).
    'pelt': dict(picture='pelt', repeat=None),
    'roll': dict(picture='roll', repeat=None),
    'rollend': dict(picture='rollend', repeat=None),
    # The red crystals' own surfaces (see CLEAR).
    'crystal': dict(picture='crystal', repeat=0.5),
    'crystaltip': dict(picture='crystal', repeat=0.5),
    # The vat's water, its own retail surface (see SURFACES).
    'water': dict(picture='water', repeat=1.0),
}
# Materials drawn with a retail surface of the object's: the red crystals' made clear crystal (a little less clear
# than the blue crystals' picture, 0.55, so the game's red stays strong, and with a cut gem's sparkle), and the vat's
# water as the game draws it.
CRYSTAL = {'clear': 0.4, 'refraction': 1.6, 'sparkle': 1.0}
# By index where an older era has the object too (surface numbers differ between eras), else by id.
SURFACES = {'crystal': ('0x08001454', CRYSTAL), 'crystaltip': ('0x08001456', CRYSTAL), 'water': (1, {})}
# Materials drawn with pictures shapes.mjs paints: the pictures' name, their normal's scale and their folder beside
# this script's (trees/, gen_pack.mjs's, or this script's own, where it has shapes.mjs paint them).
SHAPED = {
    'pelt': ('Gen_BedPelt', 1.3, OUT),
    'roll': ('Gen_RollPelt', 1.3, 'trees'),
    'rollend': ('Gen_RollEnd', 1.3, 'trees'),
}


# --- Boards ----------------------------------------------------------------------------------------

def at(frame, u, v, w):
    eu, ev, en = frame
    return u * eu + v * ev + w * en


def plank(mesh, mat, frame, u, v, w, along, skip=()):
    """A board given along a face's own axes (u along it, v up it, w out of it), its length along `along` ('u' or
    'v'): its board picture laid once along its whole length and once across its width, its sides taking the
    picture's dark edge. Faces named in those axes in `skip` are left out."""
    lo = {'u': u[0], 'v': v[0], 'w': w[0]}; hi = {'u': u[1], 'v': v[1], 'w': w[1]}
    across = 'v' if along == 'u' else 'u'
    unit = dict(zip('uvw', frame))
    share = lambda c, k: (c[k] - lo[k]) / (hi[k] - lo[k])

    def uv(c, k):
        if k == 'w':
            return (share(c, along), share(c, across))
        if k == across:
            return (share(c, along), 0.01 + 0.08 * share(c, 'w'))
        return (share(c, across), 0.05)
    for k in 'uvw':
        o1, o2 = [x for x in 'uvw' if x != k]
        for sgn, side in ((1, hi), (-1, lo)):
            if ('+' if sgn > 0 else '-') + k in skip:
                continue
            cs = [{k: side[k], o1: a1[o1], o2: a2[o2]} for a1, a2 in ((lo, lo), (hi, lo), (hi, hi), (lo, hi))]
            mesh.face(mat, [at(frame, c['u'], c['v'], c['w']) for c in cs], sgn * unit[k], [uv(c, k) for c in cs])


def sheet(mesh, mat, pts, out, flip=False):
    """A quad with its picture laid once over it: u along its first edge, v along its second."""
    uv = [(0, 1), (1, 1), (1, 0), (0, 0)]
    if flip:
        uv = [(1 - a, b) for a, b in uv]
    mesh.face(mat, pts, np.asarray(out, float), uv)


# --- The crates --------------------------------------------------------------------------------

# Retail's crate: 0.95 by 1.2 m, each crate of a stack a fifth of a metre under 1 m high.
HX, HY = 0.475, 0.6
# The frame boards' width and thickness, how far the middle boards sit in, and the corner irons' size and how far
# they stand off the wood.
WIDE, THICK, SUNK, IRON, PLATE = 0.09, 0.028, 0.016, 0.13, 0.003


def crate(mesh, z0, z1, top, bottom):
    """One crate of a stack between z0 and z1: frame boards standing proud round each face, the middle boards sunk
    between them, and an iron plate over each corner, its rivets painted. `top` draws its lid, `bottom` stands it on
    the floor (the faces it hides are not drawn)."""
    ends = ('-v',) if bottom else ()
    ends_top = () if top else ('+v',)
    for sides, half_u, half_w in (((1, 0, 0), HY, HX), ((0, 1, 0), HX, HY)):
        for sgn in (1, -1):
            en = np.array(sides, float) * sgn
            eu = np.array([0.0, 1.0, 0.0]) if sides[0] else np.array([1.0, 0.0, 0.0])
            fr = (eu, AXES[2], en)
            # The x faces' boards run to the corners; the y faces' stop at them.
            edge = half_u if sides[0] else half_u - THICK
            stile = (half_u - WIDE, edge)
            ww = (half_w - THICK, half_w)
            plank(mesh, 'board', fr, stile, (z0, z1), ww, 'v', ('-w',) + ends + ends_top + (() if sides[0] else ('+u',)))
            plank(mesh, 'board', fr, (-edge, -stile[0]), (z0, z1), ww, 'v', ('-w',) + ends + ends_top + (() if sides[0] else ('-u',)))
            inner = half_u - WIDE
            plank(mesh, 'board', fr, (-inner, inner), (z1 - WIDE, z1), ww, 'u', ('-w', '-u', '+u') + ends_top)
            plank(mesh, 'board', fr, (-inner, inner), (z0, z0 + WIDE), ww, 'u', ('-w', '-u', '+u') + ends)
            sheet(mesh, 'panel', [at(fr, a, b, half_w - SUNK) for a, b in
                                  ((-inner, z0 + WIDE), (inner, z0 + WIDE), (inner, z1 - WIDE), (-inner, z1 - WIDE))], en)
    if top:
        fr = (AXES[0], AXES[1], AXES[2])
        ix, iy = HX - WIDE, HY - WIDE
        lid = (z1 - THICK, z1)
        for s in (1, -1):
            plank(mesh, 'board', fr, tuple(sorted((s * ix, s * (HX - THICK)))), (-(HY - THICK), HY - THICK), lid, 'v',
                  ('-w', '+v', '-v', '+u' if s > 0 else '-u'))
            plank(mesh, 'board', fr, (-ix, ix), tuple(sorted((s * iy, s * (HY - THICK)))), lid, 'u',
                  ('-w', '-u', '+u', '+v' if s > 0 else '-v'))
        sheet(mesh, 'panel', [(-ix, -iy, z1 - SUNK), (ix, -iy, z1 - SUNK), (ix, iy, z1 - SUNK), (-ix, iy, z1 - SUNK)], UP)
    # The corner irons: on each side face at each corner, top and foot, and over the lid's corners; each a single
    # face a few millimetres off the wood, its rivets and bevel painted.
    for sx in (1, -1):
        for sy in (1, -1):
            for upper in (True, False):
                za, zb = (z1 - IRON, z1) if upper else (z0, z0 + IRON)
                x, y = sx * (HX + PLATE), sy * (HY + PLATE)
                sheet(mesh, 'plate', [(x, sy * (HY - IRON), za), (x, y, za), (x, y, zb), (x, sy * (HY - IRON), zb)], (sx, 0, 0))
                sheet(mesh, 'plate', [(sx * (HX - IRON), y, za), (x, y, za), (x, y, zb), (sx * (HX - IRON), y, zb)], (0, sy, 0))
                if upper and top:
                    z = z1 + PLATE
                    sheet(mesh, 'plate', [(sx * (HX - IRON), sy * (HY - IRON), z), (x, sy * (HY - IRON), z), (x, y, z),
                                          (sx * (HX - IRON), y, z)], UP)


def crates(count, height):
    """`count` crates stacked to retail's `height`."""
    mesh = F.Mesh()
    h = height / count
    for k in range(count):
        crate(mesh, k * h, (k + 1) * h, k == count - 1, k == 0)
    return mesh


# --- The bookcase ------------------------------------------------------------------------------

def bookcase(look=None):
    """The Town Network's bookcase, closed at the back and drawn lightly: its stiles and rails as boards in the
    game's bookcase colours, darker at their ends, iron plates over its front corners, a board behind each shelf and
    one over the whole back, and bookcase.py's books in their light form; or, for one of LOOKS, books set out anew
    (the first layout of its seed that keeps it within its limit)."""
    if look is not None:
        for attempt in range(40):
            mesh = bookcase()
            mesh.parts = {k: v for k, v in mesh.parts.items() if k not in ('books', 'pages')}
            seed, mix = LOOKS[look]
            shelved(mesh, np.random.default_rng(seed * 100 + attempt), mix)
            if triangles(mesh) <= LIMITS['bookcase']:
                return mesh
        sys.exit(f'bookcase look {look}: no layout within its limit')
    mesh = F.Mesh()
    X0, X1, YF, YB, Z0, Z1, px, pz = Bk.X0, Bk.X1, Bk.YF, Bk.YB, Bk.Z0, Bk.Z1, Bk.px, Bk.pz
    s0, s1 = px(0.13), px(0.87)
    fr = (AXES[0], AXES[2], -AXES[1])
    deep = (-YB, -YF)
    for a, b, side in ((X0, s0, '+u'), (s1, X1, '-u')):
        plank(mesh, 'caseboard', fr, (a, b), (Z0, Z1), deep, 'v', ('-v', '-w'))
    rails = [(pz(0.065), Z1), (pz(0.375), pz(0.31)), (pz(0.685), pz(0.62)), (Z0, pz(0.925))]
    for z0, z1 in rails:
        plank(mesh, 'caseboard', fr, (s0, s1), (z0, z1), deep, 'u', ('-u', '+u', '-w') + (('-v',) if z0 == Z0 else ()))
    for (_, below), (above, _) in zip(rails[1:], rails[:-1]):
        sheet(mesh, 'caseback', [(s0, YB - 0.014, below), (s1, YB - 0.014, below), (s1, YB - 0.014, above),
                                 (s0, YB - 0.014, above)], (0, -1, 0))
    sheet(mesh, 'caseback', [(X1, YB, Z0), (X0, YB, Z0), (X0, YB, Z1), (X1, YB, Z1)], (0, 1, 0))
    P = Bk.PROUD
    for xa, xb, side in ((X0 - P, s0 - P, X0), (s1 + P, X1 + P, X1)):
        for za, zb in ((pz(0.065), Z1 + P), (Z0, pz(0.93))):
            mesh.box('iron', xa, xb, YF - P, YF + 0.12, za, zb, skip=('+y', '+x' if side == X0 else '-x') + (('-z',) if za == Z0 else ()))
    Bk.contents_light(mesh, np.random.default_rng(183))
    return mesh


def triangles(mesh):
    return sum(len(x) for vs in mesh.parts.values() for x in vs[0]) // 3


# The bookcase's five other looks: each the seed of its shelving and its shares of the three atlases of book looks.
ATLASES = ['books', 'books2', 'books3']
LOOKS = [(11, (0.2, 0.8, 0.0)), (12, (0.2, 0.0, 0.8)), (13, (0.6, 0.4, 0.0)), (14, (0.0, 0.5, 0.5)), (15, (0.34, 0.33, 0.33))]


def shelved(mesh, rng, mix):
    """Books set out anew on the bookcase's three shelves: runs of upright books of many heights and thicknesses, a
    gap here and there, a book leaning on a run's end and a stack lying flat, each book a look from one of the
    atlases in the shares `mix`. Upright books stand on one front and back line, and drop the covers a taller
    neighbour within a centimetre hides, as bookcase.py's light form does."""
    px, pz, YF = Bk.px, Bk.pz, Bk.YF
    xa, xb = px(0.13) + 2 * Bk.GAP, px(0.87) - 2 * Bk.GAP
    pick = lambda: (int(rng.integers(Bk.COLS)), ATLASES[rng.choice(3, p=mix)])
    stood = []
    for floor, roof in ((pz(0.31), pz(0.065)), (pz(0.62), pz(0.375)), (pz(0.925), pz(0.685))):
        room = roof - floor
        x = xa + rng.uniform(0, 0.02)
        stacked = False
        while x < xb - 0.02:
            r = rng.random()
            last = stood[-1] if stood and stood[-1]['floor'] == floor and x - stood[-1]['b'] < 0.01 else None
            if r < 0.03:
                x += rng.uniform(0.03, 0.1)
            elif r < 0.07 and xb - x > 0.3 and not stacked:
                stacked = True
                # A stack lying flat, its spines to the front.
                length, z = rng.uniform(0.22, 0.3), floor
                for _ in range(int(rng.integers(2, 5))):
                    t = rng.uniform(0.03, 0.06)
                    look, mat = pick()
                    Bk.book(mesh, rng, look, (x + rng.uniform(0, 0.015), YF + 0.02 + rng.uniform(0, 0.02), z), (1, 0, 0),
                            (0, 0, 1), length, t, rng.uniform(0.17, 0.23), 'both', True, mat=mat)
                    z += t + 0.002
                x += length + 0.03
            elif r < 0.1 and last:
                # A book leaning on the run's end, its top against the last book's side.
                t, a = rng.uniform(0.025, 0.045), rng.uniform(0.25, 0.45)
                tall = min(room - 0.03, last['tall'] / np.cos(a), rng.uniform(0.22, 0.34))
                head = np.array([x + 0.004, floor + tall * np.cos(a)])
                foot = np.array([x + 0.004 + tall * np.sin(a), floor])
                run = head - foot
                Lx, Lz = run / np.linalg.norm(run)
                along, across = (Lx, 0, Lz), (Lz, 0, -Lx)
                o = np.array([foot[0], 0, foot[1]]) - (t / 2) * np.array(across)
                lift = -min(0.0, o[2] - floor, o[2] + t * across[2] - floor)
                look, mat = pick()
                Bk.book(mesh, rng, look, (o[0], YF + 0.025, o[2] + lift), along, across, float(np.linalg.norm(run)), t,
                        rng.uniform(0.17, 0.22), 'both', True, mat=mat)
                x = foot[0] + t + 0.012
            else:
                t = rng.uniform(0.02, 0.055)
                if x + t > xb:
                    break
                look, mat = pick()
                stood.append(dict(look=look, mat=mat, a=x, b=x + t, floor=floor, tall=min(room - 0.025, room * rng.uniform(0.72, 0.95))))
                x += t + Bk.GAP
    y = YF + 0.022
    for k, s_ in enumerate(stood):
        # Of two books as tall, only the later drops its cover.
        hides = lambda n: n is not s_ and n['floor'] == s_['floor'] and (
            n['tall'] > s_['tall'] + 0.002 or (abs(n['tall'] - s_['tall']) <= 0.002 and stood.index(n) < k))
        left = any(hides(n) and 0 <= s_['a'] - n['b'] < 0.01 for n in stood)
        right = any(hides(n) and 0 <= n['a'] - s_['b'] < 0.01 for n in stood)
        Bk.book(mesh, rng, s_['look'], (s_['a'], y, s_['floor']), (0, 0, 1), (1, 0, 0), s_['tall'], s_['b'] - s_['a'],
                YF + 0.28 - y, 'top', True, (not left, not right), mat=s_['mat'])


# --- The torch ---------------------------------------------------------------------------------

def torch():
    """The Facility Hub's wall torch, lighter: its back plate folded into the corner from fewer points, the arm and a
    plain brace out to the collars, four prongs round the head, and the handle and wrapping turned with fewer
    sides. The game's own flame and light burn where they did."""
    mesh = F.Mesh()
    ax, ay = Hb.AXIS
    leaf = [Hb.LEAF[i] for i in (0, 2, 4, 6, 7, 9, 11)]
    for side in (1, -1):
        T.slab(mesh, 'wrought', leaf, 0.0, 0.01, frame=Hb.leaf_frame(side))
    back = Hb.APEX - 0.012
    lo, hi = 0.0, 0.22
    Hb.tube(mesh, 'wrought', [(0, back, lo + 0.03), (0, (back + ay) / 2, lo + 0.012), (0, ay + 0.04, lo)], 0.0075, sides=4, square=True)
    Hb.tube(mesh, 'wrought', [(0, ay + 0.04, lo - 0.006), (0, (back + ay) / 2, lo - 0.08), (0, back - 0.02, lo - 0.11)], 0.005,
            sides=4, square=True)
    Hb.tube(mesh, 'wrought', [(0, back, hi - 0.03), (0, (back + ay) / 2, hi - 0.008), (0, ay + 0.05, hi)], 0.0055, sides=4, square=True)
    for z, r in ((lo, 0.039), (hi, 0.05)):
        ring = [(ax + r * np.cos(a), ay + r * np.sin(a), z) for a in np.linspace(0, 2 * np.pi, 6)]
        Hb.tube(mesh, 'wrought', ring, 0.0075, sides=3, caps=False)
    for k in range(4):
        a = k / 4 * 2 * np.pi + np.pi / 4
        d = np.array([np.cos(a), np.sin(a), 0.0])
        c = np.array([ax, ay, hi])
        Hb.tube(mesh, 'wrought', [c + d * 0.05, c + d * 0.066 + UP * 0.09], [0.006, 0.0035], sides=3)
    shaft = [(0.0, -0.37), (0.02, -0.35), (0.03, 0.0), (0.034, 0.24)]
    T.place(mesh, T.turned_part('handle', shaft, 4), np.eye(3), (ax, ay, 0))
    head = [(0.034, 0.232), (0.054, 0.28), (0.049, 0.348), (0.017, 0.378), (0.0, 0.38)]
    T.place(mesh, T.turned_part('wrapping', head, 5, crease=60), np.eye(3), (ax, ay, 0))
    return mesh


# --- The cask ----------------------------------------------------------------------------------

def cask():
    """The Town Network's closed cask, as it passed: twelve staves round and its hoops whole."""
    return T.cask()


def opencask():
    """The garbage barrel: the cask with its top open, as the Town Network's passed."""
    return T.cask(True)


# --- The bed -------------------------------------------------------------------------------------

def borrowed(path, names):
    """A model of the pack's own (glTF, quantised or not) as triangles in this script's axes, each primitive under
    the material name `names` gives it: {name: (points, normals, picture coordinates)}."""
    doc = json.load(open(path))
    raw = open(os.path.join(os.path.dirname(path), doc['buffers'][0]['uri']), 'rb').read()
    node = doc['nodes'][0]
    scale, move = np.array(node.get('scale', [1.0] * 3)), np.array(node.get('translation', [0.0] * 3))
    kinds = {5120: (np.int8, 127), 5121: (np.uint8, 255), 5122: (np.int16, 32767), 5123: (np.uint16, 65535),
             5125: (np.uint32, 1), 5126: (np.float32, 1)}

    def read(i):
        a = doc['accessors'][i]
        v = doc['bufferViews'][a['bufferView']]
        kind, top = kinds[a['componentType']]
        w = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        step = v.get('byteStride', np.dtype(kind).itemsize * w)
        start = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        out = np.array([np.frombuffer(raw, kind, w, start + e * step) for e in range(a['count'])], np.float64)
        return out / top if a.get('normalized') else out

    parts = {}
    for k, prim in enumerate(doc['meshes'][0]['primitives']):
        at_ = prim['attributes']
        p = read(at_['POSITION']) * scale + move
        n = read(at_['NORMAL'])
        uv = read(at_['TEXCOORD_0'])
        f = read(prim['indices']).astype(int).ravel()
        to = lambda q: np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1)
        n = to(n); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        parts[names[k]] = (to(p)[f], n[f], uv[f])
    return parts


def laid(mesh, parts, scale, move):
    """Borrowed parts scaled along each axis and moved into the mesh, their normals turned to match."""
    scale, move = np.asarray(scale, float), np.asarray(move, float)
    for name, (p, n, uv) in parts.items():
        n2 = n / scale
        n2 /= np.linalg.norm(n2, axis=1, keepdims=True) + 1e-12
        mesh.add(name, p * scale + move, n2, uv)


# Retail's bed: 1.08 by 2.44 m, its foot (-y) board 0.62 m high and its head board 0.88 m.
BED_X, BED_FOOT, BED_HEAD = 0.542, -1.21, 1.23
POST = 0.08
RAIL = (0.2, 0.36)
MATTRESS = (0.3, 0.5)


def mattress(mesh, x1, y0, y1, z0, z1, r):
    """The mattress: a slab with its top crowned a little and bevelled down at its edges, the pelt over its top
    (padding at the head, +y) and linen down its sides to its foot. Nothing under it is drawn."""
    xs = [-x1, -x1 + r, 0.0, x1 - r, x1]
    ys = [y0, y0 + r, y0 + (y1 - y0) * 0.35, y0 + (y1 - y0) * 0.7, y1 - r, y1]
    height = lambda x, y: z1 - (r * 0.6 if abs(x) >= x1 - 1e-9 or y in (y0, y1) else -0.012 * (1 - (x / x1) ** 2))
    uv = lambda x, y: ((x + x1) / (2 * x1), (y1 - y) / (y1 - y0))
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            q = [(xs[a], ys[b], height(xs[a], ys[b])) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            mesh.face('pelt', q, UP, [uv(x, y) for x, y, _ in q])
    low = z1 - r * 0.6
    for a, b, out in (((-x1, y0), (x1, y0), (0, -1, 0)), ((x1, y0), (x1, y1), (1, 0, 0)), ((x1, y1), (-x1, y1), (0, 1, 0)),
                      ((-x1, y1), (-x1, y0), (-1, 0, 0))):
        mesh.face('ticking', [(*a, z0), (*b, z0), (*b, low), (*a, low)], np.array(out, float))


def bed(far=False):
    """The bed: four square posts with pointed caps, side rails, head and foot boards of a top and foot rail with a
    panel of upright boards between, all in the crate's aged wood, a mattress made up with the pelt, and the bedroll
    across the head for a pillow."""
    mesh = F.Mesh()
    xi = BED_X - POST
    ends = ((BED_FOOT + 0.02, 0.615), (BED_HEAD - 0.03, 0.878))
    fr = (AXES[0], AXES[2], AXES[1])
    for yc, top in ends:
        y0, y1 = (yc, yc + POST) if yc < 0 else (yc - POST, yc)
        for sx in (1, -1):
            x0, x1 = sorted((sx * xi, sx * BED_X))
            plank(mesh, 'board', fr, (x0, x1), (0.0, top - 0.02), (y0, y1), 'v', ('-v', '+v'))
            c = [(x0, y0, top - 0.02), (x1, y0, top - 0.02), (x1, y1, top - 0.02), (x0, y1, top - 0.02)]
            tip = ((x0 + x1) / 2, (y0 + y1) / 2, top)
            for k in range(4):
                mesh.face('board', [c[k], c[(k + 1) % 4], tip], np.array(tip) - np.mean([c[k], c[(k + 1) % 4]], 0) + (0, 0, 0.02),
                          [(0.02, 0.2), (0.02, 0.8), (0.0, 0.5)])
        mid = (y0 + y1) / 2
        rails = ((top - 0.13, top - 0.06), (RAIL[0], RAIL[0] + 0.08))
        for z0, z1 in rails:
            plank(mesh, 'board', fr, (-xi, xi), (z0, z1), (mid - 0.022, mid + 0.022), 'u', ('-u', '+u'))
        za, zb = rails[1][1], rails[0][0]
        for yy, out in ((mid - 0.01, -1), (mid + 0.01, 1)):
            sheet(mesh, 'panel', [(-xi, yy, za), (xi, yy, za), (xi, yy, zb), (-xi, yy, zb)], (0, out, 0))
    yf, yh = ends[0][0] + POST, ends[1][0] - POST
    for sx in (1, -1):
        plank(mesh, 'board', (AXES[1], AXES[2], AXES[0] * sx), (yf, yh), RAIL, (xi - 0.05, xi), 'u', ('-u', '+u'))
    xm, y0, y1 = xi - 0.055, yf + 0.025, yh - 0.025
    mattress(mesh, xm, y0, y1, MATTRESS[0], MATTRESS[1], 0.04)
    roll = borrowed(os.path.join(PACK, 'trees', f'0x02000277_lod{2 if far else 0}.gltf'), ['roll', 'rollend'])
    p = np.concatenate([q[0] for q in roll.values()])
    lo, hi = p.min(0), p.max(0)
    k = (2 * xm - 0.05) / (hi[0] - lo[0])
    laid(mesh, roll, (k, k, k), (-(lo[0] + hi[0]) / 2 * k, y1 - 0.2 - (lo[1] + hi[1]) / 2 * k, MATTRESS[1] + 0.005 - lo[2] * k))
    return mesh


def shaped_pictures(pack):
    """Has shapes.mjs paint the pictures it makes for this script's own folder (the bed's pelt)."""
    names = [f'{pic}{tail}.png' for pic, _, folder in SHAPED.values() if folder == OUT for tail in ('', '_Normal', '_ORM')]
    script = ("import { pathToFileURL } from 'node:url'; import fs from 'node:fs';"
              "const [shapes, out, ...names] = process.argv.slice(1);"
              "const s = await import(pathToFileURL(shapes).href);"
              "for (const n of names) fs.writeFileSync(out + '/' + n, s.PICTURES[n]());")
    subprocess.run(['node', '--input-type=module', '-e', script, os.path.join(HERE, 'shapes.mjs'),
                    os.path.join(pack, OUT)] + names, check=True)


def relink(path):
    """Points the materials shapes.mjs paints at its pictures, as its own models draw them, and drops the picture
    files write_gltf named for them."""
    doc = json.load(open(path))
    images = []

    def tex(uri):
        if uri not in images:
            images.append(uri)
        return images.index(uri)
    old = [im['uri'] for im in doc.get('images', [])]
    texs = doc.get('textures', [])
    for m in doc['materials']:
        if m['name'] in SHAPED:
            pic, scale, folder = SHAPED[m['name']]
            at_ = '' if folder == OUT else f'../{folder}/'
            name = m['name']
            m.clear()
            m.update({'name': name, 'doubleSided': True,
                      'pbrMetallicRoughness': {'baseColorTexture': {'index': tex(f'{at_}{pic}.png')},
                                               'metallicFactor': 0, 'roughnessFactor': 1,
                                               'metallicRoughnessTexture': {'index': tex(f'{at_}{pic}_ORM.png')}},
                      'normalTexture': {'index': tex(f'{at_}{pic}_Normal.png'), 'scale': scale},
                      'occlusionTexture': {'index': tex(f'{at_}{pic}_ORM.png')}})
        else:
            def walk(o):
                if isinstance(o, dict):
                    for key, val in o.items():
                        if key == 'index' and isinstance(val, int) and o is not m:
                            o[key] = tex(old[texs[val]['source']])
                        else:
                            walk(val)
            walk(m)
    doc['images'] = [{'uri': u} for u in images]
    doc['textures'] = [{'source': i} for i in range(len(images))]
    if not images:
        del doc['images'], doc['textures']
    open(path, 'w').write(json.dumps(doc, indent=1))


# --- The red crystals -----------------------------------------------------------------------------

# Retail's red crystals as columns: where each stands, where its top's middle is (x, y, z) and how wide it is
# across, measured from the game's models; each a six-sided column of new faces with a low pointed tip.
RED_CLUSTER = [((-0.22, 0.0), (-0.24, 0.125, 0.5), 0.13), ((0.0, -0.1), (0.0, 0.25, 1.5), 0.16),
               ((0.22, 0.0), (0.24, 0.31, 1.25), 0.13), ((0.0, 0.1), (0.0, 0.44, 1.25), 0.14)]
RED_ONE = [((0.0, -0.032), (0.0, 0.03, 0.22), 0.15)]


def crystals(columns):
    """Clear red crystal columns: six faceted sides leaning from foot to top and a low pointed tip, the foot standing
    on the floor (not drawn)."""
    mesh = F.Mesh()
    # Each column turned a little off the axes, as the game's are.
    turn = 0.4
    for (fx, fy), (tx, ty, tz), r in columns:
        ring = lambda c, z, k: [np.array([c[0] + k * r * np.cos(turn + a), c[1] + k * r * 0.9 * np.sin(turn + a), z])
                                for a in np.arange(6) / 6 * 2 * np.pi]
        foot, top = ring((fx, fy), 0.0, 1.0), ring((tx, ty), tz, 0.94)
        tip = np.array([tx, ty, tz + r * 0.55])
        for k in range(6):
            q = [foot[k], foot[(k + 1) % 6], top[(k + 1) % 6], top[k]]
            out = np.mean(q, 0) - np.array([(fx + tx) / 2, (fy + ty) / 2, np.mean([p[2] for p in q])])
            mesh.face('crystal', q, out)
            mesh.face('crystaltip', [top[k], top[(k + 1) % 6], tip], np.mean([top[k], top[(k + 1) % 6]], 0) - np.array([tx, ty, tz]) + (0, 0, r))
    return mesh


def surfaced(path):
    """Gives the written model's SURFACES materials the object's own retail surface with their matter."""
    doc = json.load(open(path))
    for m in doc['materials']:
        if m['name'] in SURFACES:
            sid, matter = SURFACES[m['name']]
            name = m['name']
            m.clear()
            m.update({'name': name, 'extras': {'retail_surface' if isinstance(sid, int) else 'retail_surface_id': sid, **matter}})
    open(path, 'w').write(json.dumps(doc, indent=1))


# --- The vat and the lectern -----------------------------------------------------------------------

def vat():
    """The vat: a low tub of oak staves as the cask's are (twelve round, a little wider at the top), three iron hoops
    standing proud, the staves' cut tops round its rim and their inner faces down to its water, laid at the game's
    height as the game's own water surface."""
    mesh = F.Mesh()
    n, H = 12, 0.816
    ang = np.arange(n + 1) / n * 2 * np.pi
    rad = lambda z: 0.66 + 0.04 * z / H
    hoops = [(0.07, 0.15), (0.38, 0.46), (0.68, 0.76)]
    stops = sorted({0.004, H, *[z for h in hoops for z in h]})
    k12 = n / (2 * np.pi)
    for z0, z1 in zip(stops, stops[1:]):
        hoop = any(abs(z0 - a) < 1e-6 for a, _ in hoops)
        mat, out = ('hoop', 0.007) if hoop else ('staves', 0.0)
        for k in range(n):
            a0, a1 = ang[k], ang[k + 1]
            q = [((rad(z0) + out) * np.cos(a), (rad(z0) + out) * np.sin(a), z) for a, z in ((a0, z0), (a1, z0))] + \
                [((rad(z1) + out) * np.cos(a), (rad(z1) + out) * np.sin(a), z1) for a in (a1, a0)]
            mid = (a0 + a1) / 2
            uv = [(a * k12 * 0.1, -z) for a, z in ((a0, z0), (a1, z0), (a1, z1), (a0, z1))] if not hoop else \
                 [(a * k12, 0.1 + 0.9 * (z1 - z) / (z1 - z0)) for a, z in ((a0, z0), (a1, z0), (a1, z1), (a0, z1))]
            mesh.face(mat, q, (np.cos(mid), np.sin(mid), 0.0), uv)
            if hoop:
                for z, sgn in ((z1, 1), (z0, -1)):
                    lip = [(rad(z) * np.cos(a0), rad(z) * np.sin(a0), z), (rad(z) * np.cos(a1), rad(z) * np.sin(a1), z),
                           ((rad(z) + out) * np.cos(a1), (rad(z) + out) * np.sin(a1), z), ((rad(z) + out) * np.cos(a0), (rad(z) + out) * np.sin(a0), z)]
                    if sgn > 0:
                        mesh.face('hoop', lip, (0, 0, 1.0), [(a0 * k12, 0.1), (a1 * k12, 0.1), (a1 * k12, 0.0), (a0 * k12, 0.0)])
    inner = lambda z: rad(z) - 0.04
    for k in range(n):
        a0, a1 = ang[k], ang[k + 1]
        rim = [(rad(H) * np.cos(a0), rad(H) * np.sin(a0), H), (rad(H) * np.cos(a1), rad(H) * np.sin(a1), H),
               (inner(H) * np.cos(a1), inner(H) * np.sin(a1), H), (inner(H) * np.cos(a0), inner(H) * np.sin(a0), H)]
        mesh.face('staves', rim, (0, 0, 1.0), [(a0 * k12 * 0.1, 0.0), (a1 * k12 * 0.1, 0.0), (a1 * k12 * 0.1, 0.04), (a0 * k12 * 0.1, 0.04)])
        wall = [(inner(H) * np.cos(a0), inner(H) * np.sin(a0), H), (inner(H) * np.cos(a1), inner(H) * np.sin(a1), H),
                (inner(0.5) * np.cos(a1), inner(0.5) * np.sin(a1), 0.5), (inner(0.5) * np.cos(a0), inner(0.5) * np.sin(a0), 0.5)]
        mid = (a0 + a1) / 2
        mesh.face('staves', wall, (-np.cos(mid), -np.sin(mid), 0.0), [(a0 * k12 * 0.1, -H), (a1 * k12 * 0.1, -H), (a1 * k12 * 0.1, -0.5), (a0 * k12 * 0.1, -0.5)])
        w = inner(0.55) + 0.002
        mesh.face('water', [(0.0, 0.0, 0.55), (w * np.cos(a0), w * np.sin(a0), 0.55), (w * np.cos(a1), w * np.sin(a1), 0.55)], (0, 0, 1.0),
                  [(0.5, 0.5), (0.5 + 0.5 * np.cos(a0), 0.5 + 0.5 * np.sin(a0)), (0.5 + 0.5 * np.cos(a1), 0.5 + 0.5 * np.sin(a1))])
    return mesh


def quadmix(q, s, t):
    """The point a share s along and t up a quad given bottom left, bottom right, top right, top left."""
    q = np.asarray(q, float)
    return (1 - t) * ((1 - s) * q[0] + s * q[1]) + t * ((1 - s) * q[3] + s * q[2])


def lectern():
    """The lectern on retail's outline: its bevelled plinth 0.84 m square, the post rising from 0.45 m square to the
    sloping desk (0.98 m at the reader's side, 1.19 m at the back), leaning out as retail's does. Each side of the post
    is a frame of stiles and rails round a sunk panel of three upright boards, a low skirting round its foot, the desk
    a board 3 cm thick standing 1.5 cm proud of the post; in retail's lectern wood, a little
    lighter than the bookcase's."""
    mesh = F.Mesh()
    b0, b1, z0 = 0.42, 0.378, 0.07
    base = [(-b0, -b0, 0.0), (b0, -b0, 0.0), (b0, b0, 0.0), (-b0, b0, 0.0)]
    btop = [(-b1, -b1, z0), (b1, -b1, z0), (b1, b1, z0), (-b1, b1, z0)]
    lo = [(-0.227, -0.227, z0), (0.227, -0.227, z0), (0.227, 0.227, z0), (-0.227, 0.227, z0)]
    hi = [(-0.28, -0.28, 1.19), (0.28, -0.28, 1.19), (0.266, 0.266, 0.98), (-0.266, 0.266, 0.98)]
    for i in range(4):
        j = (i + 1) % 4
        sheet(mesh, 'lectboard', [base[i], base[j], btop[j], btop[i]], np.r_[np.mean([base[i], base[j]], 0)[:2], 0.4])
        sheet(mesh, 'lectboard', [btop[i], btop[j], lo[j], lo[i]], UP)
    # The skirting: 2.5 cm proud and 6 cm high round the post's foot.
    sk = [np.array(p) * [1.11, 1.11, 1] for p in lo]
    skt = [quadmix([lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]], 0, 0.065) * [1.11, 1.11, 1] for i in range(4)]
    for i in range(4):
        j = (i + 1) % 4
        out = np.r_[np.mean([lo[i], lo[j]], 0)[:2], 0.0]
        mesh.face('lectboard', [sk[i], sk[j], skt[j], skt[i]], out, [(0, 0.95), (1, 0.95), (1, 0.6), (0, 0.6)])
        mesh.face('lectboard', [skt[i], skt[j], quadmix([lo[j], lo[(j + 1) % 4], hi[(j + 1) % 4], hi[j]], 0, 0.065),
                                quadmix([lo[i], lo[j], hi[j], hi[i]], 0, 0.065)], UP, [(0, 0.1), (1, 0.1), (1, 0.0), (0, 0.0)])
    # The post's four sides: stiles and rails flush, the panel sunk 1.2 cm, the reveals between.
    centre = np.array([0.0, 0.0, 0.6])
    for i in range(4):
        j = (i + 1) % 4
        q = [lo[i], lo[j], hi[j], hi[i]]
        out = F.newell(np.array(q))
        if np.dot(out, np.mean(q, 0) - centre) < 0:
            out = -out
        out = out / np.linalg.norm(out)
        width = np.linalg.norm(np.subtract(q[1], q[0]))
        height = np.linalg.norm(np.subtract(q[3], q[0]))
        s0, t0, t1 = 0.06 / width, 0.065 + 0.07 / height, 1 - 0.07 / height
        P = lambda s, t, sunk=0.0: quadmix(q, s, t) - out * sunk
        for (sa, sb), (ta, tb) in (((0, s0), (0, 1)), ((1 - s0, 1), (0, 1))):
            mesh.face('lectboard', [P(sa, ta), P(sb, ta), P(sb, tb), P(sa, tb)], out, [(1, 0), (1, 1), (0, 1), (0, 0)])
        for ta, tb in ((0.065, t0), (t1, 1)):
            mesh.face('lectboard', [P(s0, ta), P(1 - s0, ta), P(1 - s0, tb), P(s0, tb)], out, [(0, 1), (1, 1), (1, 0), (0, 0)])
        inner = [(s0, t0), (1 - s0, t0), (1 - s0, t1), (s0, t1)]
        sheet(mesh, 'lectpanel', [P(s, t, 0.012) for s, t in inner], out)
        mid = np.mean([P(s, t, 0.006) for s, t in inner], 0)
        for k in range(4):
            (sa, ta), (sb, tb) = inner[k], inner[(k + 1) % 4]
            r = [P(sa, ta), P(sb, tb), P(sb, tb, 0.012), P(sa, ta, 0.012)]
            mesh.face('lectboard', r, mid - np.mean(r, 0), [(0, 0.02), (1, 0.02), (1, 0.0), (0, 0.0)])
    # The desk: 3 cm thick on the post's sloping top, 1.5 cm proud all round.
    n = F.newell(np.array(hi)); n = n / np.linalg.norm(n)
    c = np.mean(hi, 0)
    under = [c + (np.array(p) - c) * 1.055 for p in hi]
    over = [p + n * 0.03 for p in under]
    sheet(mesh, 'lectboard', over, n)
    sheet(mesh, 'lectboard', under[::-1], -n)
    for i in range(4):
        j = (i + 1) % 4
        r = [under[i], under[j], over[j], over[i]]
        mesh.face('lectboard', r, np.mean(r, 0) - c, [(0, 0.06), (1, 0.06), (1, 0.0), (0, 0.0)])
    return mesh


# --- The keep's tables, seats and desk -------------------------------------------------------------

# Their legs, tops and panels in the lectern's wood (they draw the same pictures, 0x05000E13 and 0x05000E5C); the
# chair's seat and back in the crate's boards, with its irons, as its picture shows them.

def chamfered(rect, c):
    """A rectangle (x0, x1, y0, y1) with its corners cut back c: eight points, a face edge first, going round
    anticlockwise seen from above."""
    x0, x1, y0, y1 = rect
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]


def timber(mesh, mat, ring_a, ring_b):
    """A length of wood between two rings of eight points (each a face edge then a chamfer, round and round), its
    board laid along it: a face takes the whole board's width, a chamfer the board's dark edge."""
    a, b = [np.asarray(r, float) for r in (ring_a, ring_b)]
    mid = (a.mean(0) + b.mean(0)) / 2
    axis = b.mean(0) - a.mean(0)
    axis /= np.linalg.norm(axis)
    for i in range(8):
        j = (i + 1) % 8
        q = [a[i], a[j], b[j], b[i]]
        d = np.mean(q, 0) - mid
        uv = [(0, 0), (0, 1), (1, 1), (1, 0)] if i % 2 == 0 else [(0, 0.02), (0, 0.08), (1, 0.08), (1, 0.02)]
        mesh.face(mat, q, d - axis * np.dot(d, axis), uv)


def post(mesh, mat, bot, top, z0, z1, c=0.012):
    """An upright leg or post from rectangle `bot` at z0 to `top` at z1, its upright edges chamfered c."""
    timber(mesh, mat, [(x, y, z0) for x, y in chamfered(bot, c)], [(x, y, z1) for x, y in chamfered(top, c)])


def inset(poly, d):
    """A convex outline (anticlockwise) drawn in d all round."""
    poly = np.asarray(poly, float)
    out = []
    for i, p in enumerate(poly):
        e0, e1 = p - poly[i - 1], poly[(i + 1) % len(poly)] - p
        n0 = np.array([-e0[1], e0[0]]) / np.linalg.norm(e0)
        n1 = np.array([-e1[1], e1[0]]) / np.linalg.norm(e1)
        out.append(p + d * (n0 + n1) / (1 + np.dot(n0, n1)))
    return np.array(out)


def slab(mesh, top_mat, edge_mat, outline, z0, z1, bevel=0.012, under=None, along=0, wrap=False):
    """A top or seat over a convex outline (anticlockwise) from z0 to z1, its top edge bevelled: its upper face the
    boards picture with its boards running along axis `along` (0 x, 1 y), its edges and underside the board. `under`
    is the outline at z0 where the slab narrows below (retail's bench), else the outline itself. `wrap` lays the
    board once round the whole edge (a round top), else once along each side."""
    top = np.asarray(outline, float)
    rings = [np.asarray(under if under is not None else top, float), top, inset(top, bevel)]
    zs = (z0, z1 - bevel, z1)
    R = [np.column_stack([r, np.full(len(r), z)]) for r, z in zip(rings, zs)]
    c = np.r_[top.mean(0), (z0 + z1) / 2]
    n = len(top)
    for k in range(2):
        for i in range(n):
            j = (i + 1) % n
            q = [R[k][i], R[k][j], R[k + 1][j], R[k + 1][i]]
            # The edge a band of the board's own grain, the bevel its dark worn edge.
            v0, v1 = (0.3, 0.7) if k == 0 else (0.02, 0.08)
            u0, u1 = (i / n, (i + 1) / n) if wrap else (0, 1)
            mesh.face(edge_mat, q, np.mean(q, 0) - c, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    lo, hi = top.min(0), top.max(0)
    across = 1 - along
    flat = lambda r: [((p[across] - lo[across]) / (hi[across] - lo[across]), (p[along] - lo[along]) / (hi[along] - lo[along])) for p in r]
    mesh.face(top_mat, list(R[2]), UP, flat(rings[2]))
    mesh.face(edge_mat, list(R[0][::-1]), -UP, flat(rings[0][::-1]))


def panel(mesh, quad, thick, out):
    """A panel of upright boards over `quad` (bottom left, bottom right, top right, top left), `thick` deep towards
    -out, its faces the boards picture, its edges the board."""
    q = np.asarray(quad, float)
    out = np.asarray(out, float) / np.linalg.norm(out)
    back = q - out * thick
    sheet(mesh, 'lectpanel', [q[3], q[2], q[1], q[0]], out)
    sheet(mesh, 'lectpanel', [back[2], back[3], back[0], back[1]], -out)
    for i in range(4):
        j = (i + 1) % 4
        r = [q[i], q[j], back[j], back[i]]
        mesh.face('lectboard', r, np.mean(r, 0) - q.mean(0), [(0, 0.02), (1, 0.02), (1, 0.08), (0, 0.08)])


def legs(mesh, feet, heads, z1):
    """Four legs, each from its foot rectangle on the floor to its head rectangle at z1."""
    for bot, top in zip(feet, heads):
        post(mesh, 'lectboard', bot, top, 0.0, z1)


def mirror4(r):
    """A rectangle (x0, x1, y0, y1) and its mirrors across x, y and both."""
    x0, x1, y0, y1 = r
    return [(x0, x1, y0, y1), (-x1, -x0, y0, y1), (x0, x1, -y1, -y0), (-x1, -x0, -y1, -y0)]


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def table(hx, hy, leg_x, leg_y):
    """A plank table on retail's outline: four square legs 0.79 m high, chamfered, and a top 12.8 cm thick of three
    boards running its length, its top edge bevelled."""
    mesh = F.Mesh()
    r = (leg_x[0], leg_x[1], leg_y[0], leg_y[1])
    legs(mesh, mirror4(r), mirror4(r), 0.792)
    slab(mesh, 'lectpanel', 'lectboard', rect(-hx, hx, -hy, hy), 0.792, 0.92, along=0 if hx >= hy else 1)
    return mesh


def stool():
    """The stool: four legs splayed out to the floor, chamfered, and its top of three boards 10 cm thick, on retail's
    outline."""
    mesh = F.Mesh()
    feet = [(-0.356, -0.298, -0.214, -0.146), (-0.356, -0.298, 0.166, 0.234), (0.278, 0.335, -0.214, -0.146), (0.278, 0.335, 0.166, 0.234)]
    heads = [(-0.336, -0.18, -0.174, -0.077), (-0.336, -0.18, 0.077, 0.174), (0.159, 0.315, -0.174, -0.077), (0.159, 0.315, 0.077, 0.174)]
    legs(mesh, feet, heads, 0.818)
    slab(mesh, 'lectpanel', 'lectboard', rect(-0.447, 0.426, -0.292, 0.272), 0.818, 0.919)
    return mesh


def bench():
    """The bench: two trestles wide at the floor and narrowing to the seat, and the seat a thick board bevelled
    below, on retail's outline."""
    mesh = F.Mesh()
    for y0, y1, t0, t1 in ((1.119, 1.42, 1.186, 1.333), (-0.72, -0.419, -0.639, -0.482)):
        post(mesh, 'lectboard', (-0.265, 0.265, y0, y1), (-0.145, 0.145, t0, t1), 0.004, 0.364, c=0.02)
    slab(mesh, 'lectboard', 'lectboard', rect(-0.25, 0.25, -0.931, 1.581), 0.364, 0.508, bevel=0.015,
         under=rect(-0.191, 0.191, -0.931, 1.581), along=1)
    return mesh


def desk():
    """The desk: four legs, panels of upright boards closing its two ends and its back between them, and a top of
    three boards, on retail's outline."""
    mesh = F.Mesh()
    r = (0.746, 0.867, 0.353, 0.486)
    legs(mesh, mirror4(r), mirror4(r), 0.792)
    for sx in (1, -1):
        x = sx * 0.838
        panel(mesh, [(x, -0.353, 0.18), (x, 0.353, 0.18), (x, 0.353, 0.792), (x, -0.353, 0.792)], 0.022, (sx, 0, 0))
    panel(mesh, [(0.746, 0.456, 0.18), (-0.746, 0.456, 0.18), (-0.746, 0.456, 0.792), (0.746, 0.456, 0.792)], 0.022, (0, 1, 0))
    slab(mesh, 'lectpanel', 'lectboard', rect(-0.919, 0.919, -0.532, 0.532), 0.792, 0.92)
    return mesh


def roundtable():
    """The round table: a square post tapering up from a splayed foot, chamfered, under a round top of three boards,
    28-sided, as wide as the game's eight-sided one across its corners."""
    mesh = F.Mesh()
    post(mesh, 'lectboard', (-0.2, 0.2, -0.2, 0.2), (-0.156, 0.156, -0.158, 0.158), 0.0, 0.797, c=0.03)
    ang = np.arange(28) / 28 * 2 * np.pi
    slab(mesh, 'lectpanel', 'lectboard', [(0.67 * np.cos(a), 0.67 * np.sin(a)) for a in ang], 0.8, 0.92, wrap=True)
    return mesh


def chair():
    """The chair on retail's outline: front legs to the seat, back legs rising on as the back's stiles and leaning
    back to 1.13 m, a seat of the crate's boards, a back of upright boards between the stiles under a top rail, and
    iron plates over the back's top corners and the seat's front corners."""
    mesh = F.Mesh()
    for sx in (1, -1):
        xs = sorted((sx * 0.18, sx * 0.29))
        xt = sorted((sx * 0.18, sx * 0.27))
        post(mesh, 'lectboard', (*xs, -0.26, -0.13), (*xt, -0.22, -0.13), 0.002, 0.412)
        post(mesh, 'lectboard', (*xs, 0.13, 0.26), (*xt, 0.13, 0.23), 0.002, 0.413)
        timber(mesh, 'lectboard', [(x, y, 0.413) for x, y in chamfered((*xt, 0.13, 0.23), 0.012)],
               [(x, y, 1.133) for x, y in chamfered((*xt, 0.24, 0.34), 0.012)])
    slab(mesh, 'panel', 'board', rect(-0.27, 0.27, -0.26, 0.17), 0.412, 0.502, along=1)
    # The back: a panel of the crate's boards between the stiles, its foot at the seat and its head under the rail.
    lean = lambda z: 0.185 + (z - 0.413) / (1.133 - 0.413) * 0.105
    za, zb = 0.52, 1.06
    q = [(0.18, lean(za), za), (-0.18, lean(za), za), (-0.18, lean(zb), zb), (0.18, lean(zb), zb)]
    n = F.newell(np.array(q)); n = n / np.linalg.norm(n)
    if n[1] > 0:
        n = -n
    sheet(mesh, 'panel', q, n)
    sheet(mesh, 'panel', [np.array(p) + n * 0.02 for p in q], -n)
    # The top rail across the stiles' heads.
    y = lean(1.1)
    rail = chamfered((y - 0.05, y + 0.05, 1.06, 1.133), 0.01)
    timber(mesh, 'lectboard', [(-0.27, a, b) for a, b in rail], [(0.27, a, b) for a, b in rail])
    # Iron plates 3 mm proud: the back's top corners and the seat's front corners.
    for sx in (1, -1):
        x0, x1 = sorted((sx * 0.27, sx * 0.17))
        y = lean(1.0) - 0.055
        sheet(mesh, 'iron', [(x0, y, 1.0), (x1, y, 1.0), (x1, y + 0.01, 1.133), (x0, y + 0.01, 1.133)], (0, -1, 0.1))
        sheet(mesh, 'iron', [(x0, -0.263, 0.43), (x1, -0.263, 0.43), (x1, -0.263, 0.49), (x0, -0.263, 0.49)], (0, -1, 0))
    return mesh


# --- The rope bridge -------------------------------------------------------------------------------

# Retail's planks on the bridge's west half (x from, x to, top at each end), mirrored for the east: the boards lie
# where the game walks.
BRIDGE_PLANKS = [(-5.019, -4.121, 0.0, 0.005), (-3.925, -3.115, -0.077, -0.163), (-2.965, -2.055, -0.217, -0.271),
                 (-1.877, -1.063, -0.357, -0.383), (-0.969, -0.071, -0.48, -0.48)]
# Its ropes on the west half, each from and to (x, z) on either side (y), as the game's rope cards run: the handrail
# from the end post's top to the middle post, the lower rope from beside the deck's end up to the middle post, the
# under rope beneath the deck to its low point.
BRIDGE_ROPES = [((-4.69, 2.6), (-0.45, 0.47), 0.12), ((-4.29, 0.49), (-0.45, -0.18), 0.06), ((-5.0, -0.25), (0.0, -0.84), 0.0)]


def rope_along(mesh, pts, r, sides=5):
    """A round rope through `pts`, its picture's twist laid round it and along it at the rope's own lay."""
    pts = np.asarray(pts, float)
    length = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    lay = 0.84 * (2 * r / 0.12)
    rings = []
    for i, p in enumerate(pts):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        s = np.cross(t, UP); s /= np.linalg.norm(s)
        d = np.cross(s, t)
        rings.append([p + r * (np.cos(a) * s + np.sin(a) * d) for a in np.linspace(0, 2 * np.pi, sides + 1)])
    for i in range(len(pts) - 1):
        for k in range(sides):
            q = [rings[i][k], rings[i][k + 1], rings[i + 1][k + 1], rings[i + 1][k]]
            uv = [(k / sides, length[i] / lay), ((k + 1) / sides, length[i] / lay), ((k + 1) / sides, length[i + 1] / lay),
                  (k / sides, length[i + 1] / lay)]
            mesh.face('rope', q, np.mean(q, 0) - (pts[i] + pts[i + 1]) / 2, uv)


def sag(a, b, droop, n):
    """n points from a to b hanging `droop` metres low in the middle."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    s = np.linspace(0, 1, n)
    return [a + (b - a) * k - UP * droop * 4 * k * (1 - k) for k in s]


def tartop(mesh, outline, top):
    """A post's flat top in `outline` (anticlockwise from above) at height `top`, coated in tar: the coat 3 mm thick
    over the top and running 3 cm down each side, as if the post's head were dipped."""
    ring = inset(np.array(outline, float), -0.003)
    c = np.r_[np.mean(ring, 0), top - 0.1]
    n = len(ring)
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        q = [(*a, top - 0.03), (*b, top - 0.03), (*b, top + 0.003), (*a, top + 0.003)]
        mesh.face('tar', q, np.mean(q, 0) - c)
    mesh.face('tar', [(*p, top + 0.003) for p in ring], UP)


def ropehalf(mesh, sx):
    """The rope bridge's west half (sx 1) or its east half (sx -1), its middle posts aside: three boards across for
    each of the game's planks, on two stringers following the deck's sag, the end posts wedge-shaped as the game's,
    iron-banded at their feet, their tops tarred, and round three-strand ropes where the game's rope cards hang."""
    BOARD = 0.06
    X = lambda x: sx * x
    line = []
    for x0, x1, z0, z1 in BRIDGE_PLANKS:
        w = (x1 - x0 - 0.03) / 3
        for k in range(3):
            a, b = x0 + k * (w + 0.015), x0 + k * (w + 0.015) + w
            za, zb = np.interp([a, b], [x0, x1], [z0, z1])
            xa, xb = sorted((X(a), X(b)))
            zl, zr = (za, zb) if X(a) < X(b) else (zb, za)
            # A board across the bridge, its top tilted along the sag.
            r0 = [(xa, -2.35, zl), (xb, -2.35, zr), (xb, -2.35, zr - BOARD), (xa, -2.35, zl - BOARD)]
            r1 = [(x, 2.35, z) for x, _, z in r0]
            ring_a = [r0[0], r0[1], r0[1], r0[2], r0[2], r0[3], r0[3], r0[0]]
            ring_b = [r1[0], r1[1], r1[1], r1[2], r1[2], r1[3], r1[3], r1[0]]
            for i in range(0, 8, 2):
                q = [ring_a[i], ring_a[i + 1], ring_b[i + 1], ring_b[i]]
                mesh.face('bridgeboard', q, np.mean(q, 0) - np.array([(xa + xb) / 2, 0, (zl + zr) / 2 - BOARD / 2]),
                          [(0, 0), (0, 1), (1, 1), (1, 0)] if i in (0, 4) else [(0, 0.02), (0, 0.08), (1, 0.08), (1, 0.02)])
            for yy, out in ((-2.35, -1), (2.35, 1)):
                sheet(mesh, 'bridgeboard', [(xa, yy, zl - BOARD), (xb, yy, zr - BOARD), (xb, yy, zr), (xa, yy, zl)], (0, out, 0))
        line += [(X(x0), z0 - BOARD), (X(x1), z1 - BOARD)]
    line.sort()
    # Two stringers under the boards near either side, along the sag.
    for yc in (-2.0, 2.0):
        for (xa, za), (xb, zb) in zip(line, line[1:]):
            ra = [(xa, yc + u, za + v) for u, v in chamfered((-0.07, 0.07, -0.16, 0.0), 0.015)]
            rb = [(xb, yc + u, zb + v) for u, v in chamfered((-0.07, 0.07, -0.16, 0.0), 0.015)]
            timber(mesh, 'bridgeboard', ra, rb)
    # The end posts: wedges as the game's, thinning to their tops, an iron band round each foot and an iron cap.
    for y0, y1 in ((1.7, 2.3), (-2.3, -1.7)):
        xs = sorted((X(-4.99), X(-4.2)))
        xt = sorted((X(-4.99), X(-4.8)))
        post(mesh, 'bridgeboard', (*xs, y0, y1), (*xt, y0, y1), 0.005, 4.2, c=0.03)
        band = [(x, y, z) for x, y in chamfered((xs[0] - 0.012, xs[1] + 0.012, y0 - 0.012, y1 + 0.012), 0.03) for z in (0.005,)]
        band_top = [(x, y, 0.16) for x, y, _ in band]
        timber(mesh, 'shoe', band, band_top)
        tartop(mesh, chamfered((*xt, y0, y1), 0.03), 4.2)
    # The ropes: the under rope runs straight beneath the deck, the others hang a little.
    for (xa, za), (xb, zb), droop in BRIDGE_ROPES:
        for yc in (-1.9, 1.9):
            rope_along(mesh, sag((X(xa), yc, za), (X(xb), yc, zb), droop, 5 if droop else 2), 0.045)


def ropemiddle(mesh):
    """The rope bridge's middle post on each side, where its halves meet: eight-sided, up to the game's height, its top
    tarred."""
    ang = np.arange(8) / 8 * 2 * np.pi + np.pi / 8
    for yc in (-1.85, 1.85):
        ring = lambda r, z: [(r * np.cos(a), yc + r * np.sin(a), z) for a in ang]
        timber(mesh, 'bridgeboard', ring(0.45, -0.74), ring(0.45, 0.7))
        tartop(mesh, [(x, y) for x, y, _ in ring(0.45, 0.7)], 0.7)


def ropebridge():
    """The rope bridge on retail's outline: its two halves and its middle posts."""
    mesh = F.Mesh()
    ropehalf(mesh, 1)
    ropehalf(mesh, -1)
    ropemiddle(mesh)
    return mesh


# --- The wooden bridge -----------------------------------------------------------------------------

# Retail's planks on one 5 m half of the wooden bridge 0x02000225 (x from, x to, top at each end, y from, y to); the
# other half is the same 5 m on. Each is a bundle of boards across the bridge, its ends capped in iron.
WOOD_PLANKS = [(-4.89, -4.09, -0.485, -0.485, -2.2, 2.3), (-3.95, -3.071, -0.51, -0.5, -2.33, 2.3),
               (-2.907, -2.107, -0.503, -0.477, -2.3, 2.2), (-1.94, -1.06, -0.419, -0.49, -2.3, 2.32),
               (-0.78, 0.02, -0.485, -0.485, -2.27, 2.33)]
# Its posts' outline (x, y) on the north side: six-sided at the middle, halved at the ends; their feet and tops; the
# two rope rails' heights between them; and the stringers' tops under the deck.
WOOD_POST = [(0.0, 1.4), (0.51, 1.7), (0.51, 2.0), (0.0, 2.3), (-0.51, 2.0), (-0.51, 1.7)]
WOOD_FOOT, WOOD_TOP, WOOD_RAILS, WOOD_UNDER = -0.47, 0.695, (0.41, -0.29), -0.7


def tube(mesh, mat, a, b, r, sides, length=1.0):
    """A straight round sleeve from a to b, open at its ends, its picture laid once round it and `length` along."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = (b - a) / np.linalg.norm(b - a)
    s = np.cross(t, UP); s /= np.linalg.norm(s)
    d = np.cross(s, t)
    ring = lambda p: [p + r * (np.cos(k) * s + np.sin(k) * d) for k in np.linspace(0, 2 * np.pi, sides + 1)]
    ra, rb = ring(a), ring(b)
    for k in range(sides):
        q = [ra[k], ra[k + 1], rb[k + 1], rb[k]]
        mesh.face(mat, q, np.mean(q, 0) - (a + b) / 2, [(k / sides, 0), ((k + 1) / sides, 0), ((k + 1) / sides, length),
                                                        (k / sides, length)])


def woodpost(mesh, outline):
    """A post standing on the deck on `outline` (anticlockwise from above), each face a board up its height, an iron
    band round its foot and its top tarred. A half post's flat back is closed, where the game's is
    open."""
    ring = [np.array(p, float) for p in outline]
    c = np.r_[np.mean(ring, 0), (WOOD_FOOT + WOOD_TOP) / 2]
    n = len(ring)
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        q = [(*a, WOOD_FOOT), (*b, WOOD_FOOT), (*b, WOOD_TOP), (*a, WOOD_TOP)]
        mesh.face('bridgeboard', q, np.mean(q, 0) - c, [(0, 0), (0, 1), (1, 1), (1, 0)])
    tartop(mesh, ring, WOOD_TOP)
    # The band: 12 mm proud and 14 cm high, its top a narrow ledge back to the wood.
    out = inset(np.array(ring), -0.012)
    z0, z1 = WOOD_FOOT, WOOD_FOOT + 0.14
    for i in range(n):
        j = (i + 1) % n
        q = [(*out[i], z0), (*out[j], z0), (*out[j], z1), (*out[i], z1)]
        mesh.face('shoe', q, np.mean(q, 0) - c, [(0, 0.15), (1, 0.15), (1, 0.85), (0, 0.85)])
        q = [(*out[i], z1), (*out[j], z1), (*ring[j], z1), (*ring[i], z1)]
        mesh.face('shoe', q, UP, [(0, 0.85), (1, 0.85), (1, 0.95), (0, 0.95)])


def woodhalf(mesh, shift, middle=True, face=0.51):
    """The wooden bridge's west half (shift 0) or its east half (shift 5): three boards across for each of the game's
    planks, shod in iron at their ends, on two stringers; its half post at the deck's end and, with `middle`, the
    six-sided middle posts; the rope rails between them, their ends in iron sleeves. Every post iron-banded at its
    foot and its top tarred."""
    GAP, SHOE, SLEEVE = 0.015, 0.14, 0.12
    for x0, x1, z0, z1, y0, y1 in WOOD_PLANKS:
        x0, x1 = x0 + shift, x1 + shift
        w = (x1 - x0 - 2 * GAP) / 3
        top = lambda x: np.interp(x, [x0, x1], [z0, z1])
        for k in range(3):
            xa, xb = x0 + k * (w + GAP), x0 + k * (w + GAP) + w
            za, zb = top(xa), top(xb)
            r0 = [(xa, y0, za), (xb, y0, zb), (xb, y0, WOOD_UNDER), (xa, y0, WOOD_UNDER)]
            r1 = [(xa, y1, za), (xb, y1, zb), (xb, y1, WOOD_UNDER), (xa, y1, WOOD_UNDER)]
            mid = np.array([(xa + xb) / 2, 0.0, (za + WOOD_UNDER) / 2])
            for i in range(4):
                j = (i + 1) % 4
                q = [r0[i], r0[j], r1[j], r1[i]]
                mesh.face('bridgeboard', q, np.mean(q, 0) - np.array([mid[0], np.mean(q, 0)[1], mid[2]]),
                          [(0, 0), (0, 1), (1, 1), (1, 0)] if i in (0, 2) else [(0, 0.02), (0, 0.08), (1, 0.08), (1, 0.02)])
        # An iron shoe over each end of the bundle, 4 mm off the wood, as the game's planks are capped: over its
        # top, down its two outer boards, across its end and under it.
        e0, e1, lo = x0 - 0.004, x1 + 0.004, WOOD_UNDER - 0.004
        ta, tb = top(x0) + 0.004, top(x1) + 0.004
        for end, sgn in ((y0, -1), (y1, 1)):
            ya, yb = end - sgn * SHOE, end + sgn * 0.004
            ya, yb = min(ya, yb), max(ya, yb)
            c = np.array([(x0 + x1) / 2, end, (top((x0 + x1) / 2) + WOOD_UNDER) / 2])
            flat, edge = [(0, 0), (1, 0), (1, 1), (0, 1)], [(0.45, 0), (0.55, 0), (0.55, 1), (0.45, 1)]
            for q, uv in (([(e0, ya, ta), (e1, ya, tb), (e1, yb, tb), (e0, yb, ta)], flat), ([(e0, ya, lo), (e1, ya, lo), (e1, yb, lo), (e0, yb, lo)], flat),
                          ([(e0, ya, lo), (e0, yb, lo), (e0, yb, ta), (e0, ya, ta)], edge), ([(e1, ya, lo), (e1, yb, lo), (e1, yb, tb), (e1, ya, tb)], edge)):
                mesh.face('shoe', q, np.mean(q, 0) - c, uv)
            y = yb if sgn > 0 else ya
            mesh.face('shoe', [(e0, y, lo), (e1, y, lo), (e1, y, tb), (e0, y, ta)], (0, sgn, 0), flat)
    # The two stringers under the deck near either side, along this half.
    for yc in (-2.0, 2.0):
        ra = [(shift - 5.0, yc + u, WOOD_UNDER + v) for u, v in chamfered((-0.07, 0.07, -0.12, 0.0), 0.015)]
        rb = [(shift, yc + u, WOOD_UNDER + v) for u, v in chamfered((-0.07, 0.07, -0.12, 0.0), 0.015)]
        timber(mesh, 'bridgeboard', ra, rb)
    # The half post against the deck's end and the six-sided middle posts; the rails between them, from the middle
    # post's `face` (0.45 against the rope bridge's post).
    end = [(-5.0, 1.4), (-4.49, 1.7), (-4.49, 2.0), (-5.0, 2.3)] if shift == 0 else [(5.0, 2.3), (4.49, 2.0), (4.49, 1.7), (5.0, 1.4)]
    span = (-4.49, -face) if shift == 0 else (face, 4.49)
    for sy in (1, -1):
        ring = [(x, sy * y) for x, y in end]
        woodpost(mesh, ring if sy > 0 else ring[::-1])
        if middle:
            whole = [(x, sy * y) for x, y in WOOD_POST]
            woodpost(mesh, whole if sy > 0 else whole[::-1])
        xa, xb = span
        for z in WOOD_RAILS:
            y = sy * 1.85
            rope_along(mesh, sag((xa, y, z), (xb, y, z), 0.025, 5), 0.05)
            for x, d in ((xa, 1), (xb, -1)):
                tube(mesh, 'shoe', (x, y, z), (x + d * SLEEVE, y, z), 0.064, 6)


def woodbridge():
    """The wooden bridge on retail's outline, built as the rope bridge is: its two halves sharing their middle posts,
    where the fire pots stand."""
    mesh = F.Mesh()
    woodhalf(mesh, 0.0)
    woodhalf(mesh, 5.0, middle=False)
    return mesh


def mixedbridge():
    """The bridge of one rope half and one wooden half (0x02000224): the rope bridge's west half, the wooden bridge's
    east half, and the rope bridge's middle posts where they meet, as the game joins its two halves."""
    mesh = F.Mesh()
    ropehalf(mesh, 1)
    ropemiddle(mesh)
    woodhalf(mesh, 5.0, middle=False, face=0.45)
    return mesh


# --- The pieces ----------------------------------------------------------------------------------

# Each piece: its builder, its far level's builder (or none), and the ids it draws.
PIECES = {
    'bookcase': (bookcase, None, ['0x02000183']),
    **{f'bookcase{k + 2}': ((lambda k=k: bookcase(k)), None, []) for k in range(len(LOOKS))},
    # Every setup of the wall torch's graphics object 0x01000938 (they differ only in their light's reach), and the
    # graphics object placed bare.
    'torch': (torch, None, ['0x020001E5', '0x020001EA', '0x020001E8', '0x020001EB', '0x0200026D', '0x0200026E',
                            '0x02000E16', '0x0200111F', '0x01000938']),
    'cask': (cask, None, ['0x020000A5']),
    'opencask': (opencask, None, ['0x020000A4']),
    'crate': (lambda: crates(1, 0.805), None, ['0x0200011E', '0x010006B7']),
    'crates2': (lambda: crates(2, 1.6), None, ['0x02000267', '0x01000A4A']),
    'crates3': (lambda: crates(3, 2.4), None, ['0x02000266', '0x01000A49']),
    'crates5': (lambda: crates(5, 4.031), None, ['0x01004904']),
    'bed': (bed, lambda: bed(True), ['0x0200016D', '0x010007A7']),
    'redcrystal': (lambda: crystals(RED_ONE), None, ['0x020017AF']),
    'redcrystals': (lambda: crystals(RED_CLUSTER), None, ['0x02001780']),
    'vat': (vat, None, ['0x0200016C']),
    'lectern': (lectern, None, ['0x020002FD', '0x01000D33']),
    'bench': (bench, None, ['0x02000120', '0x010006BE']),
    'stool': (stool, None, ['0x02000185', '0x010007B3']),
    'desk': (desk, None, ['0x02000272', '0x01000C13']),
    'roundtable': (roundtable, None, ['0x020002FC', '0x01000176']),
    # The plank table, chair and long table are the Facility Hub's and the Town Network's own there
    # ([[variant.local]]); their setups alone, so those stay as they are.
    'table': (lambda: table(0.91, 0.4, (0.52, 0.72), (0.16, 0.32)), None, ['0x0200011F']),
    'chair': (chair, None, ['0x02000121']),
    'longtable': (lambda: table(1.5, 0.67, (1.12, 1.32), (0.36, 0.52)), None, ['0x020002FB']),
    # Its setup alone: its two halves are the one graphics object, which the model draws whole.
    'ropebridge': (ropebridge, None, ['0x02000222']),
    # Its setup alone: its two halves are the one graphics object 0x01000BB3, which other setups also draw.
    'woodbridge': (woodbridge, None, ['0x02000225']),
    # One half of each: 0x01000BB2 and 0x01000BB3 (0x02000FEE is the same, and placed nowhere).
    'mixedbridge': (mixedbridge, None, ['0x02000224']),
}
FAR = {'bed': 10.0}


def entry(i, name, prints=''):
    lods = (f'[[model.lod]]\ndistance = {FAR[name]}\nfile = "{OUT}/{name}.gltf"\n\n[[model.lod]]\nfile = "{OUT}/{name}_far.gltf"\n'
            if name in FAR else f'[[model.lod]]\nfile = "{OUT}/{name}.gltf"\n')
    return f'''[[model]]
id = "{i}"
{prints}draws_on = "any"
author = "Generated by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

''' + lods + '\n'


def manifest(pack):
    """The pieces' [[model]] tables before the first variant table, replacing this script's earlier ones; a
    fingerprint already given is kept (pyreal-art fingerprint writes them)."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    prints, add = {}, ''
    for name, (_, _, ids) in PIECES.items():
        for i in ids:
            m = re.search(r'\[\[model\]\]\nid = "' + i + r'"\n(fingerprint = "[^"]*"\n)?', t)
            if m and m.group(1):
                prints[i] = m.group(1)
            t = re.sub(r'\[\[model\]\]\nid = "' + i + r'"\n.*?\n(?=\[\[(?!model\.lod))', '', t, flags=re.S)
            add += entry(i, name, prints.get(i, ''))
    at_ = t.find('\n[[variant')
    t = t[:at_ + 1] + add + t[at_ + 1:]
    # The bookcase's other looks, at the manifest's end, each with the bookcase's fingerprint.
    t = re.sub(r'\n\[\[variant\.look\]\]\nid = "0x02000183"\n.*?(?=\n\[\[(?!variant\.look\.lod)|\Z)', '', t, flags=re.S)
    looks = ''.join(f'''
[[variant.look]]
id = "0x02000183"
{prints.get('0x02000183', '')}draws_on = "any"
author = "Generated by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

[[variant.look.lod]]
file = "{OUT}/bookcase{k + 2}.gltf"
''' for k in range(len(LOOKS)))
    open(path, 'w').write(t.rstrip('\n') + '\n' + looks)


def studio(pack, folder):
    """A pack of these pieces alone, for the studio."""
    os.makedirs(folder, exist_ok=True)
    link = os.path.join(folder, OUT)
    if not os.path.islink(link):
        os.symlink(os.path.join(os.path.abspath(pack), OUT), link)
    body = ''.join(entry(i, name) for name, (_, _, ids) in PIECES.items() for i in ids)
    open(os.path.join(folder, 'manifest.toml'), 'w').write('[pack]\nformat = 1\nname = "aged furniture studio"\n\n' + body)


if __name__ == '__main__':
    pack = PACK = sys.argv[1]
    only = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    F.TOOL, F.OUT, F.MATERIALS = TOOL, OUT, MATERIALS
    T.MATERIALS = Hb.MATERIALS = Bk.MATERIALS = MATERIALS
    for name, (paint, seed) in PAINTERS.items():
        F.save(pack, name, paint(np.random.default_rng(seed)))
    shaped_pictures(pack)
    for name, (build, far, ids) in PIECES.items():
        if only and name not in only:
            continue
        for tail, make in (('', build), ('_far', far)):
            if make is None:
                continue
            path = os.path.join(pack, OUT, f'{name}{tail}.gltf')
            count = F.write_gltf(path, make(), weld=True, final=False)
            print(name + tail, count, 'triangles', f'(at most {LIMITS[name]})' if not tail else '')
            if not tail and count > LIMITS[name]:
                sys.exit(f'{name}: {count} triangles, over its {LIMITS[name]}')
            surfaced(path)
            relink(path)
            lean_pictures.lean(path)  # flat pictures as factors, occlusion in the metal-rough picture's red
    manifest(pack)
    if '--studio' in sys.argv:
        studio(pack, sys.argv[sys.argv.index('--studio') + 1])
