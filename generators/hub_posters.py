# hub_posters.py <pack folder> [--figures <folder>] [--install]: recruitment posters on the walls of the Facility Hub's
# entrance room, and clipboards and papers on its two tables, drawn into one model with hub_ivy.py's ivy.
# Each poster is printed with flat inks for its rays, bands and block lettering (poster_ink.py) round a picture from
# hub_posters/<name>.webp (the developer's generated artwork of the hub's Warden, Steward and an Olthoi), or a plain
# silhouette without one, on paper aged by folds, stains and tears. The sheets hang in mitred wooden frames, each on a wire from a nail. The room's
# [[variant.cell]] hides nothing, so nothing here stops anybody. Needs Python with numpy and scipy, and ImageMagick.
import json, os, re, subprocess, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import hub_ivy as IVY
import hub_overlay as O
import poster_ink as P

TOOL = 'hub_posters.py'
CELL, ENV, SHAPE = IVY.CELL, IVY.ENV, IVY.SHAPE
OUT = IVY.OUT
NAME = '0212-room'
UP = np.array([0.0, 0.0, 1.0])
PW, PH = 1024, 1536          # a poster's picture
DW, DH = 400.0, 600.0        # the units its layout is drawn in
TABLE_TOP = 0.92             # hub_furniture.py's table top, over the room's floor
# The tables (setup 0x0200011F) in the room's frame, both turned a quarter right: their length runs along y.
TABLES = [(1.4912, -0.0314), (-4.0819, -2.0228)]


# --- The posters' designs ------------------------------------------------------------------------
# Lines: (text, cap height, top, width, ink, shadow ink or None). Bands: (top, bottom, ink). Units of DW x DH.

DESIGNS = {
    'want': dict(paper='#e2d4b4', inks=dict(red='#b3302a', black='#1d1a22', purple='#5a3a7a', teal='#2e8580', cream='#efe4c8'),
                 figure=(18, 18, 382, 392), rays='purple', art='want',
                 bands=[(472, 530, 'black')],
                 lines=[('WE WANT YOU', 66, 398, 362, 'red', 'black'), ('TO JOIN THE WARDENS', 34, 484, 334, 'cream', None),
                        ('APPLY WITHIN. BRING YOUR OWN SWORD.', 12, 548, 300, 'black', None)]),
    'ready': dict(paper='#e4d8ba', inks=dict(navy='#1f2a4a', gold='#c8932e', violet='#6a4a9a', red='#a8322c', cream='#f0e6cc'),
                  figure=(18, 84, 382, 444), rays='gold', art='ready',
                  bands=[(452, 520, 'navy')],
                  lines=[("PROVE YOU'RE READY", 46, 24, 362, 'red', 'navy'), ('TALK TO A STEWARD', 40, 466, 340, 'gold', None),
                         ('THEY HAVE BEEN STANDING THERE FOR YEARS', 11, 538, 300, 'navy', None)]),
    'olthoi': dict(paper='#ddd0ae', inks=dict(black='#191a16', green='#86a52c', purple='#4a2f5e', cream='#eadfc0'),
                   figure=(18, 18, 382, 392), rays=None, ground='black', art='olthoi',
                   bands=[],
                   lines=[('THE OLTHOI', 60, 402, 350, 'green', None), ('ARE LISTENING', 46, 474, 350, 'cream', None),
                          ('KEEP YOUR VOICE DOWN IN THE WEST HALL', 11, 542, 290, 'green', None)]),
}

# Where they hang: design, wall ('N' y+, 'S' y-, 'E' x+, 'W' x-), place along the wall (x for N/S, y for E/W),
# the poster's centre height and width, how crooked its frame hangs (degrees), the frame's wood, and how worn it is.
HANG = [
    ('olthoi', 'N', -2.82, 1.55, 0.70, -0.6, 'frame_oak', 0.55),
    ('ready', 'N', 2.82, 1.55, 0.70, 0.5, 'frame_dark', 0.3),
    ('want', 'W', -2.3, 1.6, 0.50, 1.2, 'frame_oak', 0.7),
]
# The frame's moulding across, from its outer edge inward (d) and off the wall (h): a flat side, a round bead, a
# cove, a flat, and a stepped lip over the poster's edge.
MOULD = [(0, 0.0), (0, 0.022), (0.001, 0.026), (0.003, 0.029), (0.006, 0.031), (0.009, 0.031), (0.012, 0.03),
         (0.014, 0.027), (0.016, 0.024), (0.02, 0.0225), (0.026, 0.023), (0.034, 0.0245), (0.04, 0.0235),
         (0.043, 0.021), (0.045, 0.017), (0.051, 0.017), (0.052, 0.0155), (0.052, 0.01)]
FW = MOULD[-1][0]
OVERLAP = 0.01
WALLS = {'N': (np.array([0, 4.5, 0.0]), np.array([0, -1.0, 0])), 'S': (np.array([0, -4.5, 0.0]), np.array([0, 1.0, 0])),
         'E': (np.array([4.5, 0, 0.0]), np.array([-1.0, 0, 0])), 'W': (np.array([-4.5, 0, 0.0]), np.array([1.0, 0, 0]))}


# --- Printing a poster ---------------------------------------------------------------------------

def load(path, w, h, mirror=False):
    """An image file as RGB 0..1, trimmed to its figure and fitted inside w x h."""
    ops = ['-fuzz', '6%', '-trim', '+repage', '-resize', f'{w}x{h}'] + (['-flop'] if mirror else [])
    raw = subprocess.run(['magick', path] + ops + ['-depth', '8', 'rgba:-'], capture_output=True, check=True).stdout
    size = subprocess.run(['magick', path] + ops + ['-format', '%w %h', 'info:'], capture_output=True, check=True).stdout.split()
    fw, fh = int(size[0]), int(size[1])
    return np.frombuffer(raw, np.uint8).reshape(fh, fw, 4).astype(np.float32) / 255


def silhouette(design):
    """Without a generated figure: an armoured bust in one dark ink, for placing the sheets."""
    return P.path('M200 70 C160 70 150 100 150 130 L150 190 C150 205 160 215 175 218 L130 232 C80 240 60 270 58 320 '
                  'L50 392 L350 392 L342 320 C340 270 320 240 270 232 L225 218 C240 215 250 205 250 190 L250 130 '
                  'C250 100 240 70 200 70 Z')


def paper_age(rng, h, w, wear, folds):
    """The paper's colour scale (h, w, 3), its height and its alpha: fibres, foxing, a water stain, folds and torn
    edges."""
    fib = P.noise(rng, (h, w), 1.0, 60, 600) * 0.012 + P.noise(rng, (h, w), 2.0, 2, 40) * 0.02
    yy, xx = np.mgrid[0:h, 0:w]
    u, v = (xx + 0.5) / w, (yy + 0.5) / h
    edge = np.minimum(np.minimum(u, 1 - u) * w / h, np.minimum(v, 1 - v))
    yellow = np.exp(-edge / 0.05) * (0.12 + 0.18 * wear)
    scale = np.ones((h, w, 3), np.float32) * (1 + fib)[..., None]
    scale *= (1 - yellow[..., None] * np.array([0.15, 0.35, 0.7]))
    # Foxing.
    for _ in range(int(40 * wear) + 6):
        cx, cy, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(2, 9) * (1 + wear)
        d = np.hypot(xx - cx, yy - cy)
        scale *= 1 - (np.exp(-(d / r) ** 2) * rng.uniform(0.1, 0.3))[..., None] * np.array([0.3, 0.5, 0.8])
    # A water stain: a tide line round a paler middle.
    if wear > 0.4:
        cx, cy = rng.uniform(0.2, 0.8) * w, rng.uniform(0.55, 0.95) * h
        rad = rng.uniform(0.12, 0.25) * w * (1 + 0.15 * P.noise(rng, (h, w), 2.5, 1, 8))
        d = np.hypot(xx - cx, yy - cy) / rad
        scale *= 1 - (np.exp(-((d - 1) / 0.03) ** 2) * 0.22 + (d < 1) * 0.05)[..., None] * np.array([0.3, 0.55, 0.9])
    H = P.noise(rng, (h, w), 1.2, 40, 500) * 0.15
    crease = np.zeros((h, w), np.float32)
    for kind, at in folds:
        d = np.abs((v if kind == 'h' else u) - at) * (h if kind == 'h' else w)
        wob = P.noise(rng, (h, w), 2.0, 1, 6) * 1.5
        c = np.exp(-((d + wob) / 2.2) ** 2)
        crease = np.maximum(crease, c)
        H += np.exp(-((d + wob) / 7) ** 2) * 0.8 * (1 if kind == 'h' else -1)
    # Torn edges: ragged by a texel or two everywhere, a bite out of a corner on worn ones.
    rag = P.noise(rng, (h, w), 1.6, 20, 300) * 1.6 + 2.5
    dist = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)).astype(np.float32)
    alpha = (dist > rag).astype(np.float32)
    if wear > 0.9:
        cx, cy = (w, h) if rng.random() < 0.5 else (0, h)
        bite = np.hypot(xx - cx, yy - cy) + P.noise(rng, (h, w), 1.8, 4, 120) * 14
        alpha *= bite > rng.uniform(0.06, 0.1) * w
    # Nail holes with rust run under them.
    return scale, H, crease, alpha


def poster(name, design, figures, rng, wear=0.4):
    """A poster's albedo (with alpha), height, roughness and occlusion."""
    inks = design['inks']
    s = PW / DW
    sheet = P.Sheet(PW, PH, rng, design['paper'])
    def lay(cover, ink, raw=False, **k):
        sheet.lay(cover, ink if raw else inks[ink], **k)
    fx0, fy0, fx1, fy1 = design['figure']
    if design.get('ground'):
        lay(sheet.shape([P.rect(8, 8, DW - 8, DH - 8)], s), design['ground'], wear=0.05)
    if design['rays']:
        cx, cy = (fx0 + fx1) / 2, fy0 + (fy1 - fy0) * 0.42
        rays = []
        for k in range(18):
            a0 = k / 18 * 2 * np.pi
            rays.append(np.array([(cx, cy), (cx + 900 * np.cos(a0), cy + 900 * np.sin(a0)),
                                  (cx + 900 * np.cos(a0 + np.pi / 18), cy + 900 * np.sin(a0 + np.pi / 18))]))
        box = P.rect(fx0, fy0, fx1, fy1)
        clip = sheet.shape([box], s)
        tint = sheet.shape(rays, s) * clip
        lay(tint * clip * 0.35, design['rays'], wear=0.15)
    path = os.path.join(figures, f"{design['art']}.webp") if figures else None
    if path and os.path.exists(path):
        bw, bh = int((fx1 - fx0) * s), int((fy1 - fy0) * s)
        img = load(path, bw, bh, design.get('mirror', False))
        fh, fw, _ = img.shape
        ox, oy = int(fx0 * s + (bw - fw) / 2), int(fy1 * s - fh)
        # The picture as it is, over the paper.
        full = np.zeros((PH, PW, 4), np.float32)
        full[oy:oy + fh, ox:ox + fw] = img
        a = full[..., 3]
        sheet.col += (full[..., :3] - sheet.col) * a[..., None]
        sheet.ink = np.maximum(sheet.ink, a)
    else:
        dark = 'black' if 'black' in inks else 'navy'
        lay(sheet.shape([p * [(fx1 - fx0) / 400, (fy1 - fy0) / 374] + [fx0, fy0 - 18 * (fy1 - fy0) / 374] for p in silhouette(design)], s), dark)
    for top, bottom, ink in design['bands']:
        lay(sheet.shape([P.rect(8, top, DW - 8, bottom)], s), ink, wear=0.3)
    for text, cap, top, width, ink, shadow in design['lines']:
        t = P.text(PH, PW, text, PW / 2, top * s, cap * s, width=width * s)
        if shadow:
            lay(P.shift(t, 0.012 * cap * s, 0.016 * cap * s), shadow, register=0.6)
        lay(t, ink)
    frame = sheet.shape([P.rect(9, 9, DW - 9, DH - 9)], s) - sheet.shape([P.rect(12, 12, DW - 12, DH - 12)], s)
    dark = 'black' if 'black' in inks else 'navy'
    lay(np.clip(frame, 0, 1), dark, wear=0.4)
    folds = [('h', 0.5)] + ([('v', 0.5)] if wear > 0.3 else []) + ([('h', 0.25)] if wear > 0.6 else [])
    scale, H, crease, alpha = paper_age(rng, PH, PW, wear, folds)
    paper = P.hexc(design['paper'])
    col = sheet.col
    # Ink rubbed off along the folds, the whole print faded a little toward the paper.
    rub = crease * sheet.ink * (0.2 + 0.3 * wear)
    col = col + (paper - col) * (rub[..., None] + 0.08 + 0.1 * wear)
    col = col * scale
    H = H + sheet.ink * 0.06
    rough = 0.86 - 0.14 * sheet.ink
    ao = 1 - 0.25 * crease
    return dict(albedo=np.dstack([np.clip(col, 0, 1), alpha]), H=H, rough=rough, ao=ao, depth=0.0006, size=0.6)


# --- Desk papers ---------------------------------------------------------------------------------
# One picture holds four sheets, the clipboards' hardboard and their clips.

DESK = 1024
SHEETS = {'register': (0, 0, 360, 510), 'form': (370, 0, 730, 510), 'checklist': (0, 514, 360, 1024), 'note': (370, 514, 730, 1024)}
BOARD, CLIP = (742, 4, 1020, 400), (742, 412, 1020, 512)
INKS = dict(ink='#24242e', blue='#2c3a6a', red='#a8302a', pencil='#5a5a5e')


def scrawl(rng, x0, y0, length, size):
    """A line of handwriting: loops along a baseline, gaps between words."""
    pts, x = [], x0
    while x < x0 + length:
        word = rng.uniform(0.6, 2.2) * size * 2
        t = np.linspace(0, 1, int(word / 0.4) + 6)
        f = rng.uniform(2.2, 3.4)
        xs = x + t * word + np.sin(t * word / size * f) * size * 0.25
        ys = y0 - np.abs(np.sin(t * word / size * f * 0.5 + rng.uniform(0, 3))) * size * rng.uniform(0.6, 1.1)
        pts.append(np.stack([xs, ys], 1))
        x += word + size * rng.uniform(0.8, 1.4)
    return pts


def strokes(lines, width):
    """Quads along polylines."""
    out = []
    for p in lines:
        for a, b in zip(p[:-1], p[1:]):
            d = b - a
            n = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-9) * width / 2
            e = d / (np.linalg.norm(d) + 1e-9) * width * 0.3
            out.append(np.array([a - n - e, a + n - e, b + n + e, b - n + e]))
    return out


def desk(rng):
    n = DESK
    col = np.ones((n, n, 3), np.float32) * P.hexc('#e0d8c2')
    H = P.noise(rng, (n, n), 1.2, 40, 500) * 0.1
    rough = np.full((n, n), 0.88, np.float32)
    metal = np.zeros((n, n), np.float32)
    def lay(polys, ink, a=0.92):
        c = P.fill(polys, n, n)
        col[:] = col + (P.hexc(INKS[ink]) - col) * c[..., None] * a
        return c
    def head(x, y, w, s, cap=16):
        t = P.text(n, n, s, x + w / 2, y, cap, width=min(P.measure(s) * cap / 100, w - 30))
        col[:] = col + (P.hexc(INKS['ink']) - col) * t[..., None] * 0.92
    def boxline(x0, y0, x1, y1, w=1.6, ink='ink'):
        lay([P.rect(x0, y0, x1, y0 + w), P.rect(x0, y1 - w, x1, y1), P.rect(x0, y0, x0 + w, y1), P.rect(x1 - w, y0, x1, y1)], ink)
    # The recruit register: a ruled table of names, dates and marks.
    x0, y0, x1, y1 = SHEETS['register']
    head(x0, y0 + 22, x1 - x0, 'RECRUIT REGISTER')
    for k in range(16):
        y = y0 + 70 + k * 26
        lay([P.rect(x0 + 20, y, x1 - 20, y + 1.2)], 'blue', 0.6)
        if k < 13:
            lay(strokes(scrawl(rng, x0 + 28, y - 5, rng.uniform(80, 150), 7), 1.4), 'ink', 0.85)
            lay(strokes(scrawl(rng, x0 + 210, y - 5, rng.uniform(30, 60), 6), 1.3), 'ink', 0.85)
            if rng.random() < 0.7:
                lay(strokes([np.array([[x1 - 52, y - 10], [x1 - 46, y - 4], [x1 - 34, y - 18]])], 2.2), 'red' if rng.random() < 0.3 else 'ink')
    for x in (x0 + 200, x1 - 62):
        lay([P.rect(x, y0 + 52, x + 1.2, y0 + 70 + 15 * 26)], 'blue', 0.6)
    # The enlistment form: boxes to fill, some filled, a signature and a stamp.
    x0, y0, x1, y1 = SHEETS['form']
    head(x0, y0 + 20, x1 - x0, 'WARDEN ENLISTMENT FORM', 14)
    for k in range(7):
        y = y0 + 70 + k * 44
        t = P.text(n, n, ['NAME', 'RACE', 'LEVEL', 'WEAPON', 'NEXT OF KIN', 'FAVORITE COLOR', 'SIGNED'][k], x0 + 24, y, 8, align='left')
        col[:] = col + (P.hexc(INKS['ink']) - col) * t[..., None] * 0.9
        boxline(x0 + 22, y + 12, x1 - 22, y + 36, 1.3)
        if k != 5:
            lay(strokes(scrawl(rng, x0 + 32, y + 31, rng.uniform(60, 200), 7), 1.4), 'blue', 0.85)
    st = np.zeros((n, n), np.float32)
    st[y0 + 380:y0 + 470, x0 + 150:x1 - 20] = 1
    stamp = P.text(n, n, 'APPROVED', x0 + 255, y0 + 405, 30, width=170) + \
        P.fill([P.rect(x0 + 160, y0 + 392, x1 - 26, y0 + 395.5), P.rect(x0 + 160, y0 + 442, x1 - 26, y0 + 445.5)], n, n)
    stamp = ndimage.rotate(np.clip(stamp, 0, 1), 9, reshape=False, order=1) * (P.noise(rng, (n, n), 1.5, 30, 300) > -0.8)
    col[:] = col + (P.hexc(INKS['red']) - col) * np.clip(stamp, 0, 1)[..., None] * 0.8
    # The steward's checklist: tick boxes down the page.
    x0, y0, x1, y1 = SHEETS['checklist']
    head(x0, y0 + 22, x1 - x0, "STEWARD'S CHECKLIST", 15)
    items = ['HAS A WEAPON', 'HAS BOOTS', 'KNOWS WHICH END IS SHARP', 'HAS READ THE POSTERS', 'TALKED TO A STEWARD',
             'NOT AN OLTHOI', 'WILL PRUNE THE EAST HALL', 'BROUGHT A SNACK']
    for k, s in enumerate(items):
        y = y0 + 74 + k * 50
        boxline(x0 + 24, y, x0 + 46, y + 22, 1.8)
        t = P.text(n, n, s, x0 + 58, y + 6, 10, align='left')
        col[:] = col + (P.hexc(INKS['ink']) - col) * t[..., None] * 0.9
        if k != 5 and rng.random() < 0.8:
            lay(strokes([np.array([[x0 + 26, y + 10], [x0 + 34, y + 20], [x0 + 52, y - 6]])], 3.0), 'pencil')
    # A note in a hurried hand, struck out and written again.
    x0, y0, x1, y1 = SHEETS['note']
    for k in range(13):
        y = y0 + 50 + k * 30
        lay(strokes(scrawl(rng, x0 + 26 + (40 if k == 0 else 0), y, rng.uniform(150, 300), 8), 1.6), 'ink', 0.85)
        if k == 6:
            lay([P.rect(x0 + 24, y - 6, x0 + 220, y - 3.5)], 'ink')
    lay(strokes(scrawl(rng, x0 + 180, y0 + 470, 110, 10), 1.8), 'ink')
    # Each sheet a little dirtier toward its edges.
    yy, xx = np.mgrid[0:n, 0:n]
    for x0, y0, x1, y1 in SHEETS.values():
        u, v = (xx - x0) / (x1 - x0), (yy - y0) / (y1 - y0)
        inside = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)
        e = np.minimum(np.minimum(u, 1 - u) * (x1 - x0), np.minimum(v, 1 - v) * (y1 - y0))
        col[inside] *= (1 - np.exp(-e[inside] / 10) * 0.12)[:, None] * np.array([1, 0.97, 0.9])
    # The hardboard: brown, smooth, a darker rim and scratches.
    x0, y0, x1, y1 = BOARD
    g = P.noise(rng, (y1 - y0, x1 - x0), 2.0, 2, 60)
    col[y0:y1, x0:x1] = P.hexc('#6a4a2c') * (0.9 + 0.08 * g)[..., None]
    H[y0:y1, x0:x1] = g * 0.05
    rough[y0:y1, x0:x1] = 0.7
    # The clip: worn steel, brighter where hands hold it.
    x0, y0, x1, y1 = CLIP
    g = P.noise(rng, (y1 - y0, x1 - x0), 2.0, 2, 60)
    col[y0:y1, x0:x1] = P.hexc('#8a8c90') * (0.85 + 0.12 * g)[..., None]
    metal[y0:y1, x0:x1] = 0.85
    rough[y0:y1, x0:x1] = 0.45
    return dict(albedo=np.dstack([np.clip(col, 0, 1), np.ones((n, n), np.float32)]), H=H, rough=rough, metal=metal,
                ao=np.ones((n, n), np.float32), depth=0.0004, size=0.3)


def frame_wood(rng):
    """A frame's moulding wood: close grain along u, waxed, darker in its pores, no joints."""
    n = 512
    streak = P.noise(rng, (n, n), 2.0, 1, 40)
    grain = np.repeat(P.noise(rng, (n, 1), 1.2, 4, 200), n, 1) * 0.7 + streak * 0.3
    grain = ndimage.zoom(grain, 1, order=1)
    pores = P.noise(rng, (n, n), 0.6, 100, 500)
    col = P.hexc('#7a5030') + (P.hexc('#a87444') - P.hexc('#7a5030')) * F.smooth(grain * 0.35 + 0.5)[..., None]
    col *= (1 - 0.12 * np.clip(pores - 1.2, 0, 1))[..., None]
    H = 0.5 + 0.1 * grain - 0.1 * np.clip(pores - 1.2, 0, 1)
    return dict(repeat=0.6, depth=0.0004, albedo=col, H=H, wood=True, rough=np.full((n, n), 0.5, np.float32) + 0.15 * np.clip(pores - 1, 0, 1),
                metal=0 * H, ao=np.ones_like(H))


def save(pack, name, m):
    """Colour (with alpha), normal, roughness and metal, and occlusion files, as forges.save writes them."""
    out = os.path.join(pack, OUT)
    H = m['H'].astype(np.float32)
    h, w = H.shape
    one = np.ones((h, w), np.float32)
    k = m['depth'] / (m['size'] / w)
    dx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / 2
    dy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / 2
    nx, ny = -dx * k, dy * k
    l = np.sqrt(nx * nx + ny * ny + 1)
    F.write(f'{out}/{name}_albedo.png', m['albedo'])
    F.write(f'{out}/{name}_normal.png', np.dstack([nx / l / 2 + 0.5, ny / l / 2 + 0.5, 1 / l / 2 + 0.5, one]))
    F.write(f'{out}/{name}_mr.png', np.dstack([one, m['rough'], m.get('metal', 0 * one), one]))
    ao = np.clip(m['ao'], 0, 1)
    F.write(f'{out}/{name}_ao.png', np.dstack([ao, ao, ao, one]))


# --- Shapes -------------------------------------------------------------------------------------

MATERIALS = {}
MATERIALS.update({f'poster_{k}': dict(picture=f'poster_{k}', repeat=None) for k in DESIGNS})
MATERIALS.update({'desk': dict(picture='desk_papers', repeat=None), 'nails': dict(picture='poster_iron', repeat=0.3),
                  'frame_dark': dict(picture='poster_frame', repeat=0.6, colour=[0.42, 0.33, 0.27]),
                  'frame_oak': dict(picture='poster_frame', repeat=0.6, colour=[0.8, 0.68, 0.56])})
TWO_SIDED = {f'poster_{k}' for k in DESIGNS} | {'desk'}
MASKED = {f'poster_{k}' for k in DESIGNS}


def grid(mesh, mat, P3, UV):
    """A sheet from a grid of points (rows, cols, 3) and their UVs, its normals from the grid."""
    du = np.gradient(P3, axis=1); dv = np.gradient(P3, axis=0)
    N = np.cross(dv, du)
    N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-12
    for i in range(P3.shape[0] - 1):
        for j in range(P3.shape[1] - 1):
            for tri in (((i, j), (i + 1, j), (i + 1, j + 1)), ((i, j), (i + 1, j + 1), (i, j + 1))):
                mesh.add(mat, np.array([P3[a] for a in tri]), np.array([N[a] for a in tri]), np.array([UV[a] for a in tri]))


def wire(mesh, a, b, r=0.0012):
    """A straight length of picture wire."""
    d = b - a; d = d / np.linalg.norm(d)
    n = np.cross(d, UP if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])); n /= np.linalg.norm(n)
    m = np.cross(d, n)
    ang = np.arange(6) / 5 * 2 * np.pi
    for k in range(5):
        o0, o1 = np.cos(ang[k]) * n + np.sin(ang[k]) * m, np.cos(ang[k + 1]) * n + np.sin(ang[k + 1]) * m
        mesh.face('nails', [a + o0 * r, a + o1 * r, b + o1 * r, b + o0 * r], (o0 + o1) / 2)


def hang(mesh, rng, design, wall, along, z, width, tilt, wood, wear):
    """A framed poster on a wall: the poster flat behind the frame's lip, the frame mitred at its corners, hung
    from a nail on a wire behind it and leaning out a little at the top, as a hung frame does."""
    origin, into = WALLS[wall]
    right = np.cross(UP, into)
    centre = origin + (np.array([along, 0, 0]) if wall in 'NS' else np.array([0, along, 0])) + UP * z
    height = width * 1.5
    t = np.radians(tilt)
    r2, u2 = right * np.cos(t) + UP * np.sin(t), UP * np.cos(t) - right * np.sin(t)
    ow, oh = width - 2 * OVERLAP + 2 * FW, height - 2 * OVERLAP + 2 * FW
    lean = np.radians(rng.uniform(1.2, 2.4))
    def at(x, y, h):
        return centre + r2 * x + u2 * y + into * (h + (y + oh / 2) * np.tan(lean))
    # The poster, a touch wavy behind the glassless frame.
    s, v = np.meshgrid(np.linspace(-0.5, 0.5, 8), np.linspace(0, 1, 11))
    off = 0.0105 + 0.0015 * np.sin(np.pi * (s + 0.5)) * np.sin(np.pi * v)
    P3 = np.stack([at(x, y, h) for x, y, h in zip((s * width).ravel(), ((0.5 - v) * height).ravel(), off.ravel())]).reshape(s.shape + (3,))
    grid(mesh, f'poster_{design}', P3, np.stack([s + 0.5, v], 2))
    # The frame: each side the moulding swept along it, its ends mitred.
    rep = 0.6
    for o, a, A, B in (((0, 1), (1, 0), ow, oh), ((0, -1), (-1, 0), ow, oh), ((-1, 0), (0, 1), oh, ow), ((1, 0), (0, -1), oh, ow)):
        o, a = np.array(o, float), np.array(a, float)
        def pt(d, h, tt):
            q = o * (B / 2 - d) + a * tt
            return at(q[0], q[1], h)
        arc = 0.0
        for (d0, h0), (d1, h1) in zip(MOULD[:-1], MOULD[1:]):
            l0, l1 = A / 2 - d0, A / 2 - d1
            seg = np.hypot(d1 - d0, h1 - h0)
            n2 = np.array([-(h1 - h0), d1 - d0])
            w2 = -o * n2[0]
            out = r2 * w2[0] + u2 * w2[1] + into * n2[1]
            quad = [pt(d0, h0, -l0), pt(d0, h0, l0), pt(d1, h1, l1), pt(d1, h1, -l1)]
            uv = [(-l0 / rep, arc / rep), (l0 / rep, arc / rep), (l1 / rep, (arc + seg) / rep), (-l1 / rep, (arc + seg) / rep)]
            mesh.face(wood, quad, out, uv)
            arc += seg
    # The nail above, and the wire from it down behind the frame's top corners.
    nail = centre + u2 * (oh / 2 + rng.uniform(0.14, 0.2)) + into * 0.002
    mesh.rivet('nails', nail, into, r=0.0065)
    for sx in (-1, 1):
        wire(mesh, nail + into * 0.003, at(sx * (ow / 2 - 0.07), oh / 2 - 0.05, 0.006))


def lay_sheet(mesh, mat, centre, angle, w, l, uv, z, lift=0.004, rng=None):
    """A sheet flat on a table, its top edge toward `angle` (radians from +x), its corners lifting a little."""
    top = np.array([np.cos(angle), np.sin(angle), 0.0])
    right = np.cross(top, UP)
    s, v = np.meshgrid(np.linspace(-0.5, 0.5, 5), np.linspace(0, 1, 7))
    k = rng.uniform(0.3, 1.0, 4) if rng is not None else np.ones(4)
    h = z + lift * (k[0] * np.clip(s - 0.3, 0, None) * 5 * np.clip(0.2 - v, 0, None) * 5 + k[1] * np.clip(s - 0.25, 0, None) * 4 * np.clip(v - 0.75, 0, None) * 4
                    + k[2] * np.clip(-s - 0.3, 0, None) * 5 * np.clip(v - 0.8, 0, None) * 5) ** 1.5
    P3 = np.asarray(centre, float)[None, None, :2] + right[None, None, :2] * (s * w)[..., None] + top[None, None, :2] * ((0.5 - v) * l)[..., None]
    P3 = np.dstack([P3, h])
    u0, v0, u1, v1 = uv
    grid(mesh, mat, P3, np.stack([u0 + (s + 0.5) * (u1 - u0), v0 + v * (v1 - v0)], 2))


def uvof(px, n=DESK):
    x0, y0, x1, y1 = px
    return (x0 / n, y0 / n, x1 / n, y1 / n)


def slab(mesh, mat, centre, angle, w, l, z0, z1, top_uv, side_uv):
    """A thin box (a clipboard, a clip) with its top mapped to one part of the desk picture and its sides to another."""
    top = np.array([np.cos(angle), np.sin(angle), 0.0]); right = np.cross(top, UP)
    c = np.asarray(centre, float)
    q = [c + right * a * w / 2 + top * b * l / 2 for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    u0, v0, u1, v1 = top_uv
    tuv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    up = [p + UP * z1 for p in q]
    mesh.face(mat, up, UP, tuv)
    su0, sv0, su1, sv1 = side_uv
    for k in range(4):
        a, b = q[k], q[(k + 1) % 4]
        out = (a + b) / 2 - c; out[2] = 0
        mesh.face(mat, [a + UP * z0, b + UP * z0, b + UP * z1, a + UP * z1], out, [(su0, sv1), (su1, sv1), (su1, sv0), (su0, sv0)])


def clipboard(mesh, rng, centre, angle, sheet):
    z = TABLE_TOP
    top = np.array([np.cos(angle), np.sin(angle), 0.0])
    slab(mesh, 'desk', centre, angle, 0.23, 0.32, z, z + 0.005, uvof(BOARD), uvof(BOARD))
    lay_sheet(mesh, 'desk', np.asarray(centre) - top * 0.012, angle, 0.21, 0.28, uvof(SHEETS[sheet]), z + 0.005 + CLEAR, lift=0.0, rng=rng)
    c = np.asarray(centre, float) + top * 0.13
    slab(mesh, 'desk', c, angle, 0.11, 0.035, z + 0.005, z + 0.014, uvof(CLIP), uvof(CLIP))
    slab(mesh, 'desk', c + top * 0.004, angle, 0.07, 0.018, z + 0.014, z + 0.02, uvof(CLIP), uvof(CLIP))


# How far a sheet lies clear of what it lies on, metres: flat surfaces closer than this flicker in the depth test.
CLEAR = 0.002


def page(mesh, rng, centre, angle, kind, step, turn=0.25):
    """One loose sheet, a little askew, its corners curling; `step` clearances up, so no two sheets on a table lie
    at one height where they overlap."""
    lay_sheet(mesh, 'desk', np.asarray(centre, float), angle + rng.normal(0, turn), 0.21, 0.297, uvof(SHEETS[kind]),
              TABLE_TOP + CLEAR * step, lift=0.006, rng=rng)


def leaflet(mesh, rng, centre, angle, design, step):
    """One small print of a poster, `step` clearances up."""
    lay_sheet(mesh, f'poster_{design}', np.asarray(centre, float), angle + rng.normal(0, 0.05), 0.14, 0.21,
              (0.01, 0.01, 0.99, 0.99), TABLE_TOP + CLEAR * step, lift=0.0)


def tables(mesh, rng):
    """The tables' papers: whoever sits at them sits on their east side, so the sheets' tops point west."""
    west = np.pi
    (ax, ay), (bx, by) = TABLES
    at = lambda x, y: np.array([x, y, 0.0])
    clipboard(mesh, rng, at(ax + 0.14, ay - 0.45), west + 0.12, 'register')
    page(mesh, rng, at(ax - 0.02, ay + 0.28), west - 0.2, 'form', 1, turn=0.35)
    leaflet(mesh, rng, at(ax - 0.18, ay - 0.62), west - 0.08, 'want', 2)
    clipboard(mesh, rng, at(ax + 0.13, ay + 0.6), west - 0.3, 'form')
    page(mesh, rng, at(ax - 0.2, ay - 0.05), west + 0.5, 'note', 3, turn=0.1)
    clipboard(mesh, rng, at(bx + 0.12, by - 0.5), west - 0.1, 'checklist')
    page(mesh, rng, at(bx + 0.02, by + 0.15), west + 0.3, 'register', 1)
    leaflet(mesh, rng, at(bx - 0.12, by + 0.6), west + 0.06, 'ready', 2)
    leaflet(mesh, rng, at(bx - 0.2, by - 0.12), west - 0.15, 'olthoi', 3)


def build():
    mesh = F.Mesh()
    rng = np.random.default_rng(4212)
    for design, wall, along, z, width, tilt, wood, wear in HANG:
        hang(mesh, rng, design, wall, along, z, width, tilt, wood, wear)
    tables(mesh, rng)
    return mesh


# --- Writing ------------------------------------------------------------------------------------

BLOCK = f'''[[variant.cell]]
cell = "{CELL}"
environment = "{ENV}"
shape = {SHAPE}
hide = []
author = "Ivy and hanging moss by hub_ivy.py, framed posters and the tables' papers by hub_posters.py, in the Facility Hub entrance room; the posters' Warden, Steward and Olthoi pictures generated by the developer"
tool = "{TOOL}"
license = "CC0-1.0"
[[variant.cell.lod]]
file = "{OUT}/{NAME}.gltf"
'''


def install(pack):
    path = os.path.join(pack, 'manifest.toml')
    text = open(path).read()
    text = re.sub(r'\[\[variant\.cell\]\]\ncell = "' + CELL + r'"\n.*?file = "[^"]*"\n\n?', '', text, flags=re.S)
    open(path, 'w').write(text.rstrip('\n') + '\n\n' + BLOCK)


if __name__ == '__main__':
    pack = sys.argv[1]
    figures = sys.argv[sys.argv.index('--figures') + 1] if '--figures' in sys.argv else os.path.join(HERE, 'hub_posters')
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    F.TOOL, F.OUT, F.MATERIALS = TOOL, OUT, MATERIALS
    if '--no-pictures' not in sys.argv:
        wear = {}
        for design, *_rest in HANG:
            wear[design] = max(wear.get(design, 0), _rest[-1])
        for k, (name, design) in enumerate(DESIGNS.items()):
            save(pack, f'poster_{name}', poster(name, design, figures, np.random.default_rng(4300 + k), wear.get(name, 0.4)))
        save(pack, 'desk_papers', desk(np.random.default_rng(4400)))
        F.save(pack, 'poster_iron', dict(F.iron(np.random.default_rng(4401)), repeat=0.3))
        F.save(pack, 'poster_frame', frame_wood(np.random.default_rng(4402)))
    if '--no-pictures' not in sys.argv:
        for k, (name, paint) in enumerate(IVY.PICTURES.items()):
            O.save(pack, name, paint(np.random.default_rng(8213 + k)))
    # The posters and papers, modelled, and the ivy's layers over the plaster, in one model.
    specs = dict(IVY.MATERIALS)
    parts = []
    for mat, (vs, ns, uvs) in build().parts.items():
        v = np.concatenate(vs)
        specs[mat] = dict(MATERIALS[mat], **({'two': True} if mat in TWO_SIDED else {}),
                          **({'cut': 0.5} if mat in MASKED else {}))
        parts.append((mat, v, np.concatenate(ns), np.concatenate(uvs), np.ones(len(v)),
                      np.arange(len(v), dtype=np.int64).reshape(-1, 3)))
    # The ivy keeps clear of the frames.
    for design, wall, along, z, width, *_ in HANG:
        origin, into = WALLS[wall]
        centre = origin + (np.array([along, 0, 0]) if wall in 'NS' else np.array([0, along, 0])) + UP * z
        IVY.AWAY.append((centre, np.cross(UP, into), width / 2 + FW, width * 0.75 + FW))
    n = O.write(os.path.join(pack, OUT, f'{NAME}.gltf'), parts + IVY.overlay(), specs, TOOL)
    print(NAME, n, 'triangles')
    if '--install' in sys.argv:
        install(pack)
