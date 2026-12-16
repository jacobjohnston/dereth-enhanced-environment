# The Facility Hub's growth as layers laid over its rooms' own polygons, not modelled: each wall, floor and ceiling
# carries a layer close over the stone (moss east, the Olthoi hive's own surface west) and one standing off it (an
# ivy mat east, the hive's swellings west), each covering the stone where its vertices' colour alpha says. Pyreal
# keeps a layer where its height picture stands above the share left bare (glTF extras.coverage, extras.height), so
# the fronts break up along the pictures; the depth is the pictures' relief. Lianas hang from the east ceilings as
# crossed cut-out cards. How far the growth has come is hub_halls.py's: by metres walked from each hall's start.
# A square metre wholly covered or bare is one quad; a front is cut into half metres.
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
# hub_overlay.py <polygons.jsonl> <pack folder> [--only west|east] [--install] [--no-pictures]
import json, os, sys
import numpy as np
from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quantise  # noqa: E402
import lean_pictures  # noqa: E402
import forges as F
import hub_halls as H

TOOL = 'hub_overlay.py'
OUT = H.OUT
UP = H.UP
# A square's side where the growth is whole or none, and where its front crosses, metres.
STEP, FINE = 1.0, 1.0
# How far each layer stands off the stone, metres.
CLOSE, OUTER = 0.004, 0.03
HUMP = 0.014
# The share a growth field gives: half at its old front, whole or none this far either side of it.
RAMP = 0.45
# Below this height (the landblock's metres) a floor is the portal level's.
PORTAL_FLOOR = -11.0
# Wall torches (retail's 0x020001E5) down the halls, one on each stretch of solid wall at least this many metres long
# and on alternate walls, their torch this high over the floor and this far out from the wall, as retail hangs its own.
TORCH, TORCH_EVERY, TORCH_UP, TORCH_OUT = '0x020001E5', 5.0, 1.5, 0.246
# The Olthoi rooms' own light and mist (as dungeon 0x0282's room 0x0282021A holds them): a purple light and a green
# one, and the emitter of their green mist; how high each stands over the floor, metres.
OLTHOI_PURPLE, OLTHOI_GREEN, OLTHOI_MIST = '0x02000819', '0x02000810', '0x02000693'
OLTHOI_LIGHT_UP, OLTHOI_MIST_UP = 2.2, 0.5
# The halls' walls (the landblock's y) and floor.
HALL_WALLS, HALL_FLOOR = (-41.667, -38.333), -6.0
# Each layer's pictures or the game's surface it draws, metres a repeat, and what the glTF adds: `cover` lays it over
# the stone by its corners' shares, `height` names its height picture, `cut` and `two` cut it out and draw both faces.
MATERIALS = {
    'moss': dict(picture='jungle_moss', repeat=2.0, cover=True),
    'ivymat': dict(picture='jungle_ivymat', repeat=0.8, cut=0.5, cover=True),
    'liana': dict(picture='jungle_lianas', repeat=None, cut=0.5, two=True, height=True),
    'plants': dict(picture='jungle_plants', repeat=None, cut=0.5, two=True, height=True),
    # The Olthoi rooms' own walls and ceilings (dungeon 0x0282): 0x080003FA (picture 0x05002738) on the walls,
    # 0x080003FC (0x0500273A) overhead. (Their 0x080003FB is a strip for a wall's foot, fading to stone.)
    'hive_wall': dict(retail='0x080003FA', repeat=2.93, cover=True),
    'hive_ceiling': dict(retail='0x080003FC', repeat=5.0, cover=True),
    # The Olthoi rooms' own floor (0x080003F9, picture 0x05002737), as in dungeon 0x0282's room 0x0282021A.
    'hive_floor': dict(retail='0x080003F9', repeat=4.6, cover=True),
    'hive_wall_hump': dict(retail='0x080003FA', repeat=2.93, shift=0.37, cover=True),
    'hive_ceiling_hump': dict(retail='0x080003FC', repeat=5.0, shift=0.37, cover=True),
    'hive_floor_hump': dict(retail='0x080003F9', repeat=4.6, shift=0.37, cover=True),
}


# --- Pictures ---------------------------------------------------------------------------------

def save(pack, name, m):
    """A layer's pictures: its colour with its cut-out alpha, normal, roughness and metal, occlusion and height."""
    out = os.path.join(pack, OUT)
    Hh = m['H'].astype(np.float32)
    h, w = Hh.shape
    one = np.ones((h, w), np.float32)
    k = m['depth'] / ((m['repeat'] or 1.0) / w)
    dx = (np.roll(Hh, -1, 1) - np.roll(Hh, 1, 1)) / 2
    dy = (np.roll(Hh, -1, 0) - np.roll(Hh, 1, 0)) / 2
    nx, ny = -dx * k, dy * k
    l = np.sqrt(nx * nx + ny * ny + 1)
    F.write(f'{out}/{name}_albedo.png', np.dstack([m['albedo'], m.get('alpha', one)]))
    F.write(f'{out}/{name}_normal.png', np.dstack([nx / l / 2 + 0.5, ny / l / 2 + 0.5, 1 / l / 2 + 0.5, one]))
    F.write(f'{out}/{name}_mr.png', np.dstack([one, m['rough'], m['metal'], one]))
    ao = np.clip(m['ao'], 0, 1)
    F.write(f'{out}/{name}_ao.png', np.dstack([ao, ao, ao, one]))
    hn = np.clip((Hh - Hh.min()) / max(float(Hh.max() - Hh.min()), 1e-6), 0, 1)
    F.write(f'{out}/{name}_height.png', np.dstack([hn, hn, hn, one]))


def moss(rng):
    """hub_halls.py's moss, its height standing for how far it stands off the stone."""
    return H.mossy(rng)


TONES = [('#0b170a', '#1e3516'), ('#13240c', '#2f4a1c'), ('#0e1c14', '#24402e'), ('#22280e', '#4a5222'),
         ('#161f0a', '#3a4c20')]


def stamp(out, rng, n, cx, cy, size, angle, shape, layer, tone, wet=0.0, tones=None):
    """One leaf laid on the tile `out` at pixel (cx, cy), `size` pixels long, its tip toward `angle`, over what lies
    under it where it stands higher (`layer` 0 to 1); wrapped round the tile's edges."""
    r = int(size * 0.75) + 2
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
    ca, sa = np.cos(angle), np.sin(angle)
    lx = (-xx * sa + yy * ca) / size
    ly = 0.5 + (xx * ca + yy * sa) / size
    ins = H.inside(lx, ly, shape)
    if not ins.any():
        return
    width = max(float(np.abs(shape[:, 0]).max()), 1e-3)
    cup = 1 - np.clip(np.abs(lx) / width, 0, 1) ** 2
    vein = np.exp(-(lx / 0.02) ** 2) * (ly > 0.05)
    for y0 in np.linspace(0.15, 0.8, 5):
        vein = np.maximum(vein, 0.5 * np.exp(-((ly - y0 - np.abs(lx) * 0.9) / 0.015) ** 2) * (np.abs(lx) < width * 0.85))
    h = 0.25 + 0.55 * layer + 0.12 * cup + 0.04 * vein - 0.12 * np.clip(ly - 0.6, 0, 1)
    dark, light = (F.hexc(t) for t in (tones or TONES)[tone])
    mottle = 0.3 + 0.5 * rng.random() + 0.2 * cup
    col = dark + (light - dark) * mottle[..., None]
    col = col * (0.75 + 0.25 * cup[..., None])
    col = col + (F.hexc('#b4c088') - col) * (vein * 0.3)[..., None]
    col = col * (1 - 0.35 * wet)
    ys = (int(cy) + yy.astype(int)) % n
    xs = (int(cx) + xx.astype(int)) % n
    take = ins & (h > out['H'][ys, xs])
    out['H'][ys[take], xs[take]] = h[take]
    out['albedo'][ys[take], xs[take]] = col[take]
    out['alpha'][ys[take], xs[take]] = 1.0
    out['rough'][ys[take], xs[take]] = 0.32 + 0.2 * (1 - cup[take]) + 0.1 * (tone == 3)


def ivymat(rng, kinds=None, tones=None, rep=0.8, strands=8):
    """Ivy and creepers hanging down a wall in strands, 0.8 m to a repeat: each strand a wandering stem with leaves on
    either side tipped down, the stone between them cut out. Each strand stands at a height of its own, so as the
    layer's share falls down a wall the strands give out one by one, a ragged curtain."""
    n = 1024
    out = dict(albedo=np.zeros((n, n, 3), np.float32), alpha=np.zeros((n, n), np.float32),
               H=np.zeros((n, n), np.float32), rough=np.full((n, n), 0.6, np.float32))
    shapes = [H.SHAPES[k] for k in (kinds or ('ivy', 'ivy', 'heart', 'oval'))]
    weights = [0.3, 0.3, 0.15, 0.1, 0.15][:len(tones or TONES)]
    weights = np.array(weights) / sum(weights)
    for k in range(strands):
        x, a = (k + rng.uniform(0.25, 0.75)) * n / strands, np.pi / 2
        stand = rng.uniform(0.15, 1.0)
        kind = int(rng.integers(len(shapes)))
        tone = int(rng.choice(len(weights), p=weights))
        y, since, side = rng.random() * n, 0.0, 1
        for _ in range(n // 2):
            a += rng.normal(0, 0.06) + (np.pi / 2 - a) * 0.05
            x, y = x + np.cos(a) * 2, y + np.sin(a) * 2
            yi, xi = np.mgrid[-2:3, -2:3]
            ys, xs = (int(y) + yi) % n, (int(x) + xi) % n
            k = (yi ** 2 + xi ** 2) <= 4
            low = out['H'][ys[k], xs[k]] < stand * 0.6
            out['albedo'][ys[k][low], xs[k][low]] = F.hexc('#2a2414')
            out['alpha'][ys[k][low], xs[k][low]] = 1.0
            out['H'][ys[k][low], xs[k][low]] = stand * 0.6
            since += 2
            if since >= rng.uniform(26, 48):
                since, side = 0.0, -side
                size = rng.uniform(0.045, 0.09) / rep * n
                stamp(out, rng, n, x + side * size * 0.45, y + size * 0.2, size, np.pi / 2 + side * rng.uniform(0.5, 1.4),
                      shapes[kind if rng.random() < 0.8 else int(rng.integers(len(shapes)))],
                      stand * 0.75 + rng.random() * 0.2, tone if rng.random() < 0.7 else int(rng.integers(len(weights))),
                      wet=rng.random() * 0.3, tones=tones)
    shade = nd.gaussian_filter(out['H'], 6)
    ao = np.clip(0.45 + 0.75 * shade + 0.2 * (out['H'] - shade), 0, 1)
    out['albedo'] *= (0.55 + 0.45 * ao)[..., None]
    return dict(repeat=rep, depth=0.004, metal=np.zeros((n, n), np.float32), ao=ao, **out)


def lianas(rng):
    """Four hanging lianas side by side, each a column of the picture: a twisting woody strand 2.4 m long with leaves
    on short stalks along it, cut out round."""
    w, n = 128, 1024
    out = dict(albedo=np.zeros((n, 4 * w, 3), np.float32), alpha=np.zeros((n, 4 * w), np.float32),
               H=np.zeros((n, 4 * w), np.float32), rough=np.full((n, 4 * w), 0.7, np.float32))
    yy = np.arange(n)
    for k in range(4):
        x = w * k + w / 2 + 14 * np.sin(yy / rng.uniform(60, 110) + rng.uniform(0, 6)) + 6 * np.sin(yy / 23.0)
        r = 4.5 + 3.0 * (1 - yy / n) + rng.uniform(-0.5, 0.5)
        for y in yy:
            xs = np.arange(int(x[y] - r[y] - 1), int(x[y] + r[y] + 2))
            d = np.abs(xs - x[y]) / r[y]
            on = d < 1
            xs = xs[on]
            fib = 0.75 + 0.25 * np.sin(y / 5.0 + xs * 0.9)
            out['albedo'][y, xs] = F.hexc('#3a3020') * (0.7 + 0.3 * np.sqrt(1 - d[on] ** 2))[:, None] * fib[:, None]
            out['alpha'][y, xs] = 1.0
            out['H'][y, xs] = 0.3 + 0.2 * np.sqrt(1 - d[on] ** 2)
        tile = dict(albedo=out['albedo'][:, k * w:(k + 1) * w], alpha=out['alpha'][:, k * w:(k + 1) * w],
                    H=out['H'][:, k * w:(k + 1) * w], rough=out['rough'][:, k * w:(k + 1) * w])
        sub = dict(tile)
        y = rng.uniform(20, 50)
        while y < n - 20:
            side = rng.choice([-1, 1])
            size = rng.uniform(40, 70) * (0.7 + 0.5 * y / n)
            cx = x[int(y)] - w * k + side * size * 0.45
            leaf_on_column(sub, rng, w, n, cx, y, size, np.pi / 2 + side * rng.uniform(0.3, 0.9),
                           H.SHAPES[rng.choice(['heart', 'oval', 'lance'])], 0.6 + 0.3 * rng.random(),
                           int(rng.choice(5)))
            y += rng.uniform(24, 55)
    ao = np.clip(0.55 + 0.6 * out['H'], 0, 1)
    return dict(repeat=None, depth=0.003, metal=np.zeros_like(out['H']), ao=ao, **out)


def plants(rng):
    """Four clumps of broad-leaved jungle plants side by side, each a square of the picture: stalks fanning up from
    the foot, each ending in a large heart or oval leaf, the inner ones taller; cut out round."""
    w = n = 512
    out = dict(albedo=np.zeros((n, 4 * w, 3), np.float32), alpha=np.zeros((n, 4 * w), np.float32),
               H=np.zeros((n, 4 * w), np.float32), rough=np.full((n, 4 * w), 0.5, np.float32))
    for k in range(4):
        sub = {key: v[:, k * w:(k + 1) * w] for key, v in out.items()}
        shape = H.SHAPES['heart' if k % 2 == 0 else 'oval']
        stalks = int(rng.integers(6, 10))
        for j in range(stalks):
            lean = (j / (stalks - 1) - 0.5) * 1.1 + rng.normal(0, 0.08)
            reach = rng.uniform(0.55, 0.95) * (1 - 0.35 * abs(lean))
            foot = np.array([w / 2 + rng.normal(0, 12), n - 4.0])
            tip = foot + np.array([np.sin(lean), -np.cos(lean)]) * reach * n * 0.82
            for t in np.linspace(0, 1, 120):
                p = foot + (tip - foot) * t + np.array([0, 18 * np.sin(t * np.pi)]) * lean
                yi, xi = int(p[1]), int(p[0])
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        if 0 <= yi + dy < n and 0 <= xi + dx < w and dx * dx + dy * dy <= 5:
                            if sub['H'][yi + dy, xi + dx] < 0.25:
                                sub['albedo'][yi + dy, xi + dx] = F.hexc('#2c3a14')
                                sub['alpha'][yi + dy, xi + dx] = 1.0
                                sub['H'][yi + dy, xi + dx] = 0.25
            size = rng.uniform(110, 165) * (0.75 + 0.35 * reach)
            angle = -np.pi / 2 + lean * 1.2 + rng.normal(0, 0.15)
            leaf_on_column(sub, rng, w, n, tip[0] + np.cos(angle) * size * 0.4, tip[1] + np.sin(angle) * size * 0.4,
                           size, angle, shape, 0.4 + 0.5 * (1 - abs(lean)), int(rng.choice(5)))
    ao = np.clip(0.5 + 0.6 * out['H'], 0, 1)
    return dict(repeat=None, depth=0.004, metal=np.zeros_like(out['H']), ao=ao, **out)


def leaf_on_column(out, rng, w, n, cx, cy, size, angle, shape, layer, tone):
    """[`stamp`] onto one liana's column, kept within it rather than wrapped."""
    r = int(size * 0.75) + 2
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
    ca, sa = np.cos(angle), np.sin(angle)
    lx = (-xx * sa + yy * ca) / size
    ly = 0.5 + (xx * ca + yy * sa) / size
    ins = H.inside(lx, ly, shape)
    ys, xs = int(cy) + yy.astype(int), int(cx) + xx.astype(int)
    ins &= (ys >= 0) & (ys < n) & (xs >= 0) & (xs < w)
    if not ins.any():
        return
    width = max(float(np.abs(shape[:, 0]).max()), 1e-3)
    cup = 1 - np.clip(np.abs(lx) / width, 0, 1) ** 2
    vein = np.exp(-(lx / 0.025) ** 2) * (ly > 0.05)
    h = 0.3 + 0.5 * layer + 0.15 * cup
    dark, light = (F.hexc(t) for t in TONES[tone])
    col = (dark + (light - dark) * (0.35 + 0.45 * rng.random()))[None, None, :] * (0.75 + 0.25 * cup[..., None])
    col = col + (F.hexc('#b4c088') - col) * (vein * 0.3)[..., None]
    take = ins & (h > out['H'][np.clip(ys, 0, n - 1), np.clip(xs, 0, w - 1)])
    out['H'][ys[take], xs[take]] = h[take]
    out['albedo'][ys[take], xs[take]] = col[take]
    out['alpha'][ys[take], xs[take]] = 1.0
    out['rough'][ys[take], xs[take]] = 0.4


# New pictures go at the end: each one's seed is its place here.
PICTURES = {'jungle_moss': moss, 'jungle_ivymat': ivymat, 'jungle_lianas': lianas, 'jungle_plants': plants}


# --- The growth's fields ----------------------------------------------------------------------

def fields_of(name, cell, poly, fields):
    """One polygon's growth fields on a grid over it: the close layer's and the outer layer's, as hub_halls.py's
    growth reckons them, with the polygon's frame."""
    n, e1, e2 = H.plane(poly, cell['centre'])
    G = H.GRID[cell['kind']]
    o = poly[0]
    p2 = np.stack([(poly - o) @ e1, (poly - o) @ e2], 1)
    lo, hi = p2.min(0) - G, p2.max(0) + G
    nu, nv = int(np.ceil((hi[0] - lo[0]) / G)) + 1, int(np.ceil((hi[1] - lo[1]) / G)) + 1
    gu, gv = lo[0] + np.arange(nu) * G, lo[1] + np.arange(nv) * G
    U, V = np.meshgrid(gu, gv)
    ins = H.inside(U, V, p2)
    wp = H.world(cell, (o + U[..., None] * e1 + V[..., None] * e2).reshape(-1, 3)).reshape(U.shape + (3,))
    wn = H.quat(cell['q'], n)
    floor, ceiling = wn[2] > 0.7, wn[2] < -0.7
    t = H.progress(cell, name, wp, wn[2] < -0.3)
    edge = nd.distance_transform_edt(ins) * G
    big, fine, _ = fields
    grow = -0.95 + 1.75 * t + 0.55 * np.exp(-edge / 0.35) + 0.45 * big(wp) + 0.15 * fine(wp)
    grow -= (0.35 + 0.6 * (cell['kind'] == 'room')) * floor
    if floor:
        grow = nd.gaussian_filter(np.where(ins, grow, -1.0), 2.5) - 0.15 * (1 - np.exp(-edge / 0.6))
    if name == 'east':
        low = np.exp(-(wp[..., 2] - cell['lo'][2]) / 0.9) * (abs(wn[2]) < 0.3)
        grow += 0.35 * low - 0.5 - 0.35 * np.clip(fine(wp * 1.4) - 0.2, 0, 1) - 0.25 * np.clip(big(wp * 0.6), 0, 1)
        # The ivy hangs from the ceiling and the walls' heads in clumps, and climbs a little from their feet.
        tall = max(cell['hi'][2] - cell['lo'][2], 0.5)
        high = np.clip((wp[..., 2] - cell['lo'][2]) / tall, 0, 1)
        clump = big(wp * 1.3 + 17.0)
        outer = -1.75 + 1.3 * t + 0.75 * clump + 0.9 * (high ** 1.5 if not ceiling else 0.45) - 9.0 * floor
        outer += 0.25 * np.exp(-edge / 0.5) - 0.15 * np.clip(fine(wp * 2.0), 0, 1)
    else:
        grow -= 0.1 * fine(wp)
        outer = grow - 0.5 + 0.35 * big(wp * 2.2)
        # Where the Olthoi portal in, from the foot of the hall's stairs and all through the portal room, the hive
        # floors the whole of it.
        if floor and wp[..., 2].mean() < PORTAL_FLOOR:
            grow = np.full_like(grow, 3.0)
    behind = {'close': 0.3, 'outer': 0.35} if name == 'east' else {}
    return dict(o=o, n=n, e1=e1, e2=e2, p2=p2, u0=lo[0], v0=lo[1], G=G, close=grow, outer=outer, wn=wn, behind=behind)


def share(f, key, u, v):
    """A field's share of the surface at points (u, v) of its polygon, 0 to 1: bilinear between its grid's points."""
    g = f[key] - f.get('behind', {}).get(key, 0.0)
    x = np.clip((u - f['u0']) / f['G'], 0, g.shape[1] - 1.001)
    y = np.clip((v - f['v0']) / f['G'], 0, g.shape[0] - 1.001)
    i, j = x.astype(int), y.astype(int)
    a, b = x - i, y - j
    val = (g[j, i] * (1 - a) * (1 - b) + g[j, i + 1] * a * (1 - b) + g[j + 1, i] * (1 - a) * b
           + g[j + 1, i + 1] * a * b)
    return np.clip(0.5 + val / RAMP, 0, 1)


def clip(square, p2):
    """A convex polygon cut to the convex polygon `p2` (2D, either way round)."""
    out = square
    s = np.sign(np.sum((np.roll(p2, -1, 0)[:, 0] - p2[:, 0]) * (np.roll(p2, -1, 0)[:, 1] + p2[:, 1])))
    turn = -1.0 if s > 0 else 1.0
    for a, b in zip(p2, np.roll(p2, -1, 0)):
        if len(out) == 0:
            break
        side = lambda p: turn * ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]))
        res = []
        for p, q in zip(out, np.roll(out, -1, 0)):
            sp, sq = side(p), side(q)
            if sp >= 0:
                res.append(p)
            if (sp >= 0) != (sq >= 0):
                res.append(p + (q - p) * (sp / (sp - sq)))
        out = np.array(res)
    return out


def layer(f, key, lift):
    """A layer over one polygon: its corners (u, v) and their shares, and its triangles; whole squares where it
    wholly covers, quarter metres where its front crosses, none where it is bare."""
    p2 = f['p2']
    lo, hi = p2.min(0), p2.max(0)
    pts, tris = [], []
    def emit(sq):
        poly = clip(sq, p2)
        if len(poly) < 3:
            return
        a = 0.5 * abs(np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1]))
        if a < 1e-5:
            return
        base = len(pts)
        pts.extend(poly)
        tris.extend((base, base + k, base + k + 1) for k in range(1, len(poly) - 1))
    for u0 in np.arange(lo[0], hi[0], STEP):
        for v0 in np.arange(lo[1], hi[1], STEP):
            k = int(round(STEP / FINE))
            su, sv = np.meshgrid(np.linspace(u0, u0 + STEP, k + 1), np.linspace(v0, v0 + STEP, k + 1))
            s = share(f, key, su, sv)
            if s.max() <= 0.002:
                continue
            if s.min() >= 0.998:
                emit(np.array([[u0, v0], [u0 + STEP, v0], [u0 + STEP, v0 + STEP], [u0, v0 + STEP]]))
                continue
            for i in range(k):
                for j in range(k):
                    if s[j:j + 2, i:i + 2].max() <= 0.002:
                        continue
                    a, b = u0 + i * FINE, v0 + j * FINE
                    emit(np.array([[a, b], [a + FINE, b], [a + FINE, b + FINE], [a, b + FINE]]))
    if not pts:
        return None
    uv = np.array(pts)
    cover = share(f, key, uv[:, 0], uv[:, 1])
    # A triangle stays only if one of its own corners has share: a square's other half may be bare at every
    # corner, and a GPU that interpolates a bare overlay a hair off its value may draw it whole.
    tris = np.array(tris, np.int64)
    tris = tris[cover[tris].max(1) > 0.002]
    if not len(tris):
        return None
    used, tris = np.unique(tris, return_inverse=True)
    uv, cover = uv[used], cover[used]
    local = f['o'] + uv[:, :1] * f['e1'] + uv[:, 1:] * f['e2'] + lift * f['n']
    return local, cover, tris.reshape(-1, 3)


def planar_uv(cell, local, wn, repeat, shift=0.0):
    """Picture coordinates in metres along the world's own axes, so a picture runs on across polygons and cells:
    east and north on a floor or ceiling, along and down a wall."""
    wp = H.world(cell, local)
    if abs(wn[2]) > 0.7:
        uv = np.stack([wp[:, 0], -wp[:, 1]], 1)
    else:
        along = np.cross(UP, wn); along /= np.linalg.norm(along)
        uv = np.stack([wp @ along, -wp[:, 2]], 1)
    return uv / repeat + shift


# --- Lianas -----------------------------------------------------------------------------------

def lianas_in(cell, rng, prog):
    """Crossed cut-out cards hanging from where a cell's walls meet its ceiling, more the further the jungle has
    come: (corners, coordinates) in the cell's frame."""
    out = []
    inv = np.array(cell['q'], float) * [1, -1, -1, -1]
    to_local = lambda p: H.quat(inv, p - cell['o'])
    for poly in cell['polys']:
        wn = H.quat(cell['q'], H.plane(poly, cell['centre'])[0])
        if abs(wn[2]) > 0.3:
            continue
        wp = H.world(cell, poly)
        z1 = wp[:, 2].max()
        # From where a wall meets the ceiling alone, not the joint halfway up a wall; along all the wall's polygon
        # spans, a triangle reaching the ceiling at one corner as well.
        if z1 < cell['hi'][2] - 0.15:
            continue
        a, b = span_of(wp, wn, z1)
        span = np.linalg.norm(b - a)
        t = float(prog(cell, (a + b) / 2, wn))
        if span < 0.3 or t < 0.15:
            continue
        tall = z1 - wp[:, 2].min()
        for _ in range(int(rng.poisson(span * 1.2 * (t - 0.1)))):
            top = a + (b - a) * rng.random() + wn * rng.uniform(0.06, 0.35) - UP * 0.02
            L = min(rng.uniform(0.6, 2.4) * (0.5 + t), tall * 0.85)
            wide = rng.uniform(0.3, 0.5)
            k = int(rng.integers(4))
            along = (b - a) / span
            for d in (along, wn):
                quad = [top - d * wide / 2, top + d * wide / 2, top + d * wide / 2 - UP * L, top - d * wide / 2 - UP * L]
                cov = [(k / 4, 0.0), ((k + 1) / 4, 0.0), ((k + 1) / 4, L / 2.4), (k / 4, L / 2.4)]
                out.append((np.array([to_local(p) for p in quad]), np.array(cov), to_local(cell['o'] + d) - to_local(cell['o'])))
    return out


def roof_lianas(cell, rng, prog):
    """Crossed cut-out cards of lianas hanging all over the portal room's roof, longer than the walls', more the
    further the jungle has come: (corners, coordinates) in the cell's frame."""
    out = []
    # The portal level's roofs: its own rooms', the upper halves over them, and the stairs down.
    if not (cell['kind'] in ('room', 'top') or cell['lo'][2] < -6.1):
        return out
    inv = np.array(cell['q'], float) * [1, -1, -1, -1]
    to_local = lambda p: H.quat(inv, p - cell['o'])
    for poly in cell['polys']:
        wn = H.quat(cell['q'], H.plane(poly, cell['centre'])[0])
        if wn[2] > -0.7:
            continue
        wp = H.world(cell, poly)
        area = sum(np.linalg.norm(np.cross(wp[k] - wp[0], wp[k + 1] - wp[0])) / 2 for k in range(1, len(wp) - 1))
        t = float(prog(cell, wp.mean(0), wn))
        if t < 0.2:
            continue
        for _ in range(int(rng.poisson(area * 0.35 * (t - 0.15)))):
            # A point on the roof polygon, even over its area.
            k = int(rng.integers(1, len(wp) - 1))
            r1, r2 = rng.random(2)
            if r1 + r2 > 1:
                r1, r2 = 1 - r1, 1 - r2
            top = wp[0] + (wp[k] - wp[0]) * r1 + (wp[k + 1] - wp[0]) * r2 - UP * 0.02
            # Shorter under a low roof: none hangs within 1.5 m of the portal level's floor.
            L = min(rng.uniform(2.0, 4.5) * (0.5 + 0.6 * t), top[2] - (PORTAL_FLOOR - 1.0) - 1.5)
            if L < 0.5:
                continue
            wide = rng.uniform(0.5, 0.8)
            col = int(rng.integers(4))
            turn = rng.uniform(0, np.pi)
            d1 = np.array([np.cos(turn), np.sin(turn), 0.0])
            for d in (d1, np.cross(UP, d1)):
                quad = [top - d * wide / 2, top + d * wide / 2, top + d * wide / 2 - UP * L, top - d * wide / 2 - UP * L]
                v = min(L / 2.4, 1.0)
                cov = [(col / 4, 0.0), ((col + 1) / 4, 0.0), ((col + 1) / 4, v), (col / 4, v)]
                out.append((np.array([to_local(q) for q in quad]), np.array(cov), None))
    return out


def span_of(wp, wn, z):
    """A wall polygon's ends along the wall, at height `z`."""
    along = np.cross(UP, wn); along /= np.linalg.norm(along) + 1e-12
    d = wp @ along
    a, b = wp[np.argmin(d)].copy(), wp[np.argmax(d)].copy()
    a[2] = b[2] = z
    return a, b


def plants_in(cell, rng, prog):
    """Crossed cut-out cards of broad-leaved plants standing along the feet of a cell's walls, more the further the
    jungle has come: (corners, coordinates) in the cell's frame."""
    out = []
    inv = np.array(cell['q'], float) * [1, -1, -1, -1]
    to_local = lambda p: H.quat(inv, p - cell['o'])
    for poly in cell['polys']:
        wn = H.quat(cell['q'], H.plane(poly, cell['centre'])[0])
        if abs(wn[2]) > 0.3:
            continue
        wp = H.world(cell, poly)
        z0 = wp[:, 2].min()
        if z0 > cell['lo'][2] + 0.15:
            continue
        a, b = span_of(wp, wn, z0)
        span = np.linalg.norm(b - a)
        t = float(prog(cell, (a + b) / 2, wn))
        if span < 0.5 or t < 0.25:
            continue
        along = (b - a) / span
        for _ in range(int(rng.poisson(span * 0.55 * (t - 0.2)))):
            at = a + (b - a) * rng.uniform(0.1, 0.9) + wn * rng.uniform(0.15, 0.35)
            tall = rng.uniform(0.45, 0.95) * (0.6 + 0.5 * t)
            wide = tall * rng.uniform(0.9, 1.2)
            k = int(rng.integers(4))
            turn = rng.uniform(-0.4, 0.4)
            for d in (along * np.cos(turn) + wn * np.sin(turn), wn * np.cos(turn) - along * np.sin(turn)):
                quad = [at - d * wide / 2 + UP * tall, at + d * wide / 2 + UP * tall, at + d * wide / 2, at - d * wide / 2]
                cov = [(k / 4, 0.0), ((k + 1) / 4, 0.0), ((k + 1) / 4, 1.0), (k / 4, 1.0)]
                out.append((np.array([to_local(p) for p in quad]), np.array(cov), None))
    return out


# --- Writing ----------------------------------------------------------------------------------

def write(path, parts, materials=None, tool=TOOL):
    """A cell's layers as glTF, each part (material, positions, normals, coordinates, shares, triangles) its own
    primitive, its corners shared, the shares in the colour's alpha; `materials` as MATERIALS, which it defaults to."""
    specs = materials or MATERIALS
    name = os.path.splitext(os.path.basename(path))[0]
    chunks, views, acc, prims, materials, images, textures = [], [], [], [], [], [], {}
    offset = 0
    def add(data, **a):
        nonlocal offset
        b = data.tobytes()
        chunks.append(b + b'\0' * (-len(b) % 4))
        views.append({'buffer': 0, 'byteOffset': offset, 'byteLength': len(b)})
        offset += len(chunks[-1])
        acc.append({'bufferView': len(views) - 1, **a})
        return len(acc) - 1
    def texture(uri):
        if uri not in textures:
            images.append({'uri': uri})
            textures[uri] = len(images) - 1
        return {'index': textures[uri]}
    tris = 0
    for mat, pos, nor, uv, cov, idx in parts:
        pos = (pos[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        nor = (nor[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        col = np.concatenate([np.ones((len(pos), 3)), cov[:, None]], 1).astype(np.float32)
        rows = np.ascontiguousarray(np.hstack([pos, nor, uv.astype(np.float32), col]))
        _, first, back = np.unique(rows.view(np.dtype((np.void, rows.dtype.itemsize * rows.shape[1]))).ravel(),
                                   return_index=True, return_inverse=True)
        order = np.argsort(first)
        rank = np.empty_like(order); rank[order] = np.arange(len(order))
        keep = first[order]
        pos, nor, uv, col = pos[keep], nor[keep], uv[keep].astype(np.float32), col[keep]
        f = rank[back.ravel()][idx.ravel()].astype(np.uint32)
        tris += len(idx)
        attributes = {
            'POSITION': add(pos, componentType=5126, count=len(pos), type='VEC3', min=pos.min(0).tolist(), max=pos.max(0).tolist()),
            'NORMAL': add(nor, componentType=5126, count=len(pos), type='VEC3'),
            'TEXCOORD_0': add(uv, componentType=5126, count=len(pos), type='VEC2'),
            'COLOR_0': add(col, componentType=5126, count=len(pos), type='VEC4'),
        }
        indices = add(f, componentType=5125, count=int(f.size), type='SCALAR')
        spec = specs[mat]
        extras = {'coverage': True} if spec.get('cover') else {}
        if 'retail' in spec:
            m = {'name': mat, 'extras': {'retail_surface_id': spec['retail'], **extras}}
        else:
            pic = spec['picture']
            m = {'name': mat, 'pbrMetallicRoughness': {
                'baseColorTexture': texture(f'{pic}_albedo.png'), 'metallicRoughnessTexture': texture(f'{pic}_mr.png'),
                'metallicFactor': 1.0, 'roughnessFactor': 1.0},
                'normalTexture': texture(f'{pic}_normal.png'), 'occlusionTexture': texture(f'{pic}_ao.png'),
                'extras': {**extras, **({'height': texture(f'{pic}_height.png')}
                                        if spec.get('cover') or spec.get('height') else {})}}
            if not m['extras']:
                del m['extras']
            if 'colour' in spec:
                m['pbrMetallicRoughness']['baseColorFactor'] = spec['colour'] + [1.0]
            if 'cut' in spec:
                m['alphaMode'], m['alphaCutoff'] = 'MASK', spec['cut']
            if spec.get('two'):
                m['doubleSided'] = True
        prims.append({'attributes': attributes, 'indices': indices, 'material': len(materials)})
        materials.append(m)
    doc = {'asset': {'version': '2.0', 'generator': tool},
           'scenes': [{'nodes': [0]}], 'scene': 0, 'nodes': [{'mesh': 0}],
           'meshes': [{'primitives': prims}], 'materials': materials,
           'buffers': [{'uri': f'{name}.bin', 'byteLength': offset}], 'bufferViews': views, 'accessors': acc}
    if images:
        doc['textures'] = [{'source': i} for i in range(len(images))]
        doc['images'] = images
    open(os.path.join(os.path.dirname(path), f'{name}.bin'), 'wb').write(b''.join(chunks))
    open(path, 'w').write(json.dumps(doc, indent=1))
    quantise.quantise(path)  # the pack keeps every model quantised
    lean_pictures.lean(path)  # flat pictures as factors, occlusion in the metal-rough picture's red
    return tris


def build(path, pack, only=None):
    """Every cell the growth reaches, its layers written: [(cell, environment, shape, side, file, triangles)]."""
    allc = H.cells(path)
    reach = [c for c, cell in sorted(allc.items()) if H.kind_of(cell)]
    paths = H.walks(allc, reach)
    for c in reach:
        allc[c]['kind'], allc[c]['walks'] = H.kind_of(allc[c]), paths
    rooms = [allc[c] for c in reach if allc[c]['kind'] == 'room']
    for c in reach:
        cell = allc[c]
        if cell['kind'] == 'hall' and cell['lo'][2] >= -6.1:
            cell['under'] = [r for r in rooms if r['hi'][2] <= cell['lo'][2] + 0.1 and
                             min(r['hi'][0], cell['hi'][0]) - max(r['lo'][0], cell['lo'][0]) > 0.5 and
                             min(r['hi'][1], cell['hi'][1]) - max(r['lo'][1], cell['lo'][1]) > 0.5]
    made = []
    hall_cells = {c: allc[c] for c in reach}
    torches = {**hall_torches(hall_cells, 'west'), **hall_torches(hall_cells, 'east')}
    for c, lit in olthoi_air(hall_cells).items():
        torches.setdefault(c, []).extend(lit)
    for c in reach:
        cell = allc[c]
        ctr = cell['lo'] * 0.5 + cell['hi'] * 0.5
        near = {k: float(H.from_below(cell, k, ctr) if cell['kind'] == 'top' else H.walked(cell, paths[k], ctr))
                for k in H.HALLS}
        name = min(near, key=near.get)
        if near[name] >= 1e5 or (only and name != only):
            continue
        rng = np.random.default_rng(c)
        fields = (H.Field(np.random.default_rng(90 if name == 'west' else 91), 24, 1.6),
                  H.Field(np.random.default_rng(92 if name == 'west' else 93), 24, 0.35),
                  H.Field(np.random.default_rng(95), 24, 0.7))
        parts = []
        for poly in cell['polys']:
            f = fields_of(name, cell, poly, fields)
            down, up = f['wn'][2] > 0.7, f['wn'][2] < -0.7
            for key, lift in (('close', CLOSE), ('outer', OUTER if name == 'east' else HUMP)):
                if name == 'east':
                    mat = 'moss' if key == 'close' else 'ivymat'
                else:
                    mat = ('hive_floor' if down else 'hive_ceiling' if up else 'hive_wall') + ('' if key == 'close' else '_hump')
                got = layer(f, key, lift)
                if got is None:
                    continue
                local, cover, tri = got
                spec = MATERIALS[mat]
                uv = planar_uv(cell, local, f['wn'], spec['repeat'], spec.get('shift', 0.0))
                parts.append((mat, local, np.repeat(f['n'][None], len(local), 0), uv, cover, tri))
        if name == 'east':
            prog = lambda cl, p, wn: H.progress(cl, 'east', p[None], wn[2] < -0.3)[0]
            for mat, cards in (('liana', lianas_in(cell, rng, prog) + roof_lianas(cell, rng, prog)),
                               ('plants', plants_in(cell, rng, prog))):
                if not cards:
                    continue
                pos = np.concatenate([q for q, _, _ in cards])
                uv = np.concatenate([u for _, u, _ in cards])
                nor = np.concatenate([np.repeat(np.cross(q[1] - q[0], q[3] - q[0])[None] /
                                                (np.linalg.norm(np.cross(q[1] - q[0], q[3] - q[0])) + 1e-9), 4, 0)
                                      for q, _, _ in cards])
                tri = np.concatenate([[(4 * k, 4 * k + 1, 4 * k + 2), (4 * k, 4 * k + 2, 4 * k + 3)]
                                      for k in range(len(cards))])
                parts.append((mat, pos, nor, uv, np.ones(len(pos)), tri))
        # Each material once, its polygons' parts together.
        merged = {}
        for mat, pos, nor, uv, cov, tri in parts:
            m = merged.setdefault(mat, [[], [], [], [], [], 0])
            m[0].append(pos); m[1].append(nor); m[2].append(uv); m[3].append(cov); m[4].append(tri + m[5]); m[5] += len(pos)
        if not merged:
            continue
        env, shape = cell['env'].split('/')
        file = f'{c & 0xFFFF:04x}-{name}'
        n = write(os.path.join(pack, OUT, f'{file}.gltf'),
                  [(mat, *(np.concatenate(m[k]) for k in range(5))) for mat, m in merged.items()])
        made.append((c, env, int(shape), name, file, n, torches.get(c, [])))
        print(f'0x{c:08X} {name} {n} triangles')
    return made


# --- Torches ------------------------------------------------------------------------------------

def hall_torches(cells, name):
    """The wall torches down a hall, staggered: one at the middle of each stretch where its walls stand solid (the
    halls open onto the portal room between), on the north and south walls by turns, each held by the cell it hangs
    in: {cell: [(id, place in the cell's frame, turn in degrees)]}."""
    a, b = sorted(H.HALLS[name])
    z = HALL_FLOOR + TORCH_UP
    def holder(x, wall):
        c = next((c for c, cl in cells.items() if H.hall_of(cl) == name and cl['lo'][0] <= x < cl['hi'][0]
                  and cl['lo'][1] - 0.05 <= wall <= cl['hi'][1] + 0.05), None)
        return c if c is not None and solid(cells[c], x, wall) else None
    xs = np.arange(a + 0.25, b, 0.5)
    both = np.array([all(holder(x, w) is not None for w in HALL_WALLS) for x in xs])
    out = {}
    k, n = 0, 0
    while k < len(xs):
        if not both[k]:
            k += 1
            continue
        j = k
        while j < len(xs) and both[j]:
            j += 1
        if xs[j - 1] - xs[k] >= TORCH_EVERY / 5:
            x = (xs[k] + xs[j - 1]) / 2
            n += 1
            for wall in (HALL_WALLS[n % 2],):
                c = holder(x, wall)
                cl = cells[c]
                into = 1.0 if wall < -40 else -1.0
                inv = np.array(cl['q'], float) * [1, -1, -1, -1]
                yaw = np.degrees(2 * np.arctan2(cl['q'][3], cl['q'][0]))
                # Retail's torch stands with its wall to +y; one on the south wall turns half round.
                turn = ((0.0 if into < 0 else 180.0) - yaw + 180) % 360 - 180
                out.setdefault(c, []).append((TORCH, H.quat(inv, np.array([x, wall + into * TORCH_OUT, z]) - cl['o']), turn))
        k = j
    return out


def olthoi_air(cells):
    """A little of the Olthoi rooms' air on the west side: on the west portal level a light over the floor in every
    other cell, purple and green by turns, and their green mist in every third; in the west hall's far half, past
    where the hive has grown in, the mist alone in every other cell. {cell: [(id, place in the cell's frame,
    turn)]}."""
    out = {}
    west = sorted(c for c, cl in cells.items() if west_of(cells, c))
    lit = 0
    for k, c in enumerate(west):
        cl = cells[c]
        portal = cl['lo'][2] < PORTAL_FLOOR
        far = H.hall_of(cl) == 'west' and (cl['lo'][0] + cl['hi'][0]) / 2 < 40.0
        inv = np.array(cl['q'], float) * [1, -1, -1, -1]
        mid = (cl['lo'] + cl['hi']) / 2
        at = lambda up: H.quat(inv, np.array([mid[0], mid[1], cl['lo'][2] + up]) - cl['o'])
        if portal and k % 2 == 0:
            out.setdefault(c, []).append((OLTHOI_PURPLE if lit % 2 else OLTHOI_GREEN, at(OLTHOI_LIGHT_UP), 0.0))
            lit += 1
        if (portal and k % 3 == 0) or (far and k % 2 == 0):
            out.setdefault(c, []).append((OLTHOI_MIST, at(OLTHOI_MIST_UP), 0.0))
    return out


def west_of(cells, c):
    """Whether a cell the growth reaches grows the hive (the west side), as build() decides."""
    cl = cells[c]
    ctr = cl['lo'] * 0.5 + cl['hi'] * 0.5
    near = {k: float(H.from_below(cl, k, ctr) if cl['kind'] == 'top' else H.walked(cl, cl['walks'][k], ctr))
            for k in H.HALLS}
    return min(near, key=near.get) == 'west' and near['west'] < 1e5


def solid(cell, x, wall):
    """Whether the cell's wall at `wall` is solid all round where a torch at `x` hangs: every point of its bracket's
    reach on one of the wall's polygons, none in a window or doorway."""
    z = HALL_FLOOR + TORCH_UP
    xs, zs = np.meshgrid(np.linspace(x - 0.3, x + 0.3, 5), np.linspace(z - 0.4, z + 0.6, 6))
    covered = np.zeros(xs.shape, bool)
    for poly in cell['polys']:
        wp = H.world(cell, poly)
        if np.abs(wp[:, 1] - wall).max() > 0.05:
            continue
        covered |= H.inside(xs, zs, wp[:, [0, 2]])
    return bool(covered.all())


def install(pack, made, only=None):
    """hub_halls.py's install, the cells' entries naming the torches they hold."""
    plain, by_cell = H.block, {m[0]: m[6] for m in made}
    def block(c, env, shape, name, file):
        text = plain(c, env, shape, name, file)
        torches = by_cell.get(c)
        if torches:
            listed = ', '.join(f'{{ id = "{i}", at = [{a[0]:.3f}, {a[1]:.3f}, {a[2]:.3f}], turn = {t:.1f} }}'
                               for i, a, t in torches)
            text = text.replace('hide = []\n', f'hide = []\nstatics = [{listed}]\n')
        return text
    H.block = block
    try:
        H.install(pack, [m[:6] for m in made], only)
    finally:
        H.block = plain


if __name__ == '__main__':
    polys, pack = sys.argv[1], sys.argv[2]
    only = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else None
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    F.TOOL, F.OUT = TOOL, OUT
    if '--no-pictures' not in sys.argv:
        for k, (name, paint) in enumerate(PICTURES.items()):
            save(pack, name, paint(np.random.default_rng(8400 + k)))
    made = build(polys, pack, only)
    print(len(made), 'cells,', sum(m[5] for m in made), 'triangles')
    if '--install' in sys.argv:
        H.TOOL = TOOL
        install(pack, made, only)
