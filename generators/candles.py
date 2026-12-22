# The game's candles and candle holders built anew, drawn everywhere as [[model]] entries: the tall and the shorter
# iron candlesticks, the tall candle, the small candle, the Bronze Candlestick, the brass three-candle holder and the
# wall candle. Each shape is built once in its graphics object's frame and drawn under each setup that places it
# (moved by where the setup sets it) and under the graphics object placed alone. Each keeps retail's outline and its
# candles' tops where the game's flames burn. Every picture is painted from code in the game's colours for it
# (each channel's 2, 10, 50, 90 and 98% texels, measured once and kept in MATCH), so no pixel of the game's is kept.
# A candle stays near 100 triangles and a holder with its candle within 300 (the developer's limits), the
# three-candle holder 300 and its two more candles.
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
# candles.py <pack folder>
import os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import tn_furniture as T
import hub_furniture as Hb
import aged_furniture as A

TOOL = 'candles.py'
OUT = 'candles'
UP = np.array([0.0, 0.0, 1.0])
LIMIT = 300
# The three-candle holder's two more candles, each allowed about 100 on top of the 300.
MORE = {'three': 2 * 110}

# --- Pictures ---------------------------------------------------------------------------------

# The game's colours (sRGB): each channel's 2, 10, 50, 90 and 98% texels in the part of its picture named.
MATCH = {
    # The candles' wax above their silver band, 0x05000AF7.
    'wax': [[0.424, 0.349, 0.2], [0.569, 0.475, 0.294], [0.784, 0.682, 0.494], [0.878, 0.818, 0.665], [0.89, 0.82, 0.675]],
    # The iron candlesticks' iron, 0x0500141A.
    'iron': [[0.086, 0.094, 0.078], [0.106, 0.129, 0.122], [0.184, 0.184, 0.18], [0.286, 0.298, 0.267], [0.349, 0.341, 0.337]],
    # The three-candle holder's brass, 0x05000293.
    'brass': [[0.216, 0.216, 0.031], [0.239, 0.227, 0.035], [0.463, 0.447, 0.09], [0.79, 0.8, 0.463], [0.843, 0.843, 0.616]],
    # The Bronze Candlestick's turned wood and silver rims, 0x050003D2.
    'wood': [[0.086, 0.043, 0.016], [0.086, 0.043, 0.016], [0.224, 0.118, 0.059], [0.416, 0.278, 0.165], [0.498, 0.408, 0.376]],
    'silver': [[0.294, 0.317, 0.329], [0.349, 0.357, 0.345], [0.62, 0.616, 0.616], [0.776, 0.774, 0.788], [0.879, 0.863, 0.871]],
}


def matched(m, key):
    a, t = m['albedo'], np.array(MATCH[key])
    out = np.empty_like(a)
    for c in range(3):
        out[..., c] = A.knots(np.percentile(a[..., c], A.Q), t[:, c])(a[..., c])
    m['albedo'] = np.clip(out, 0, 1)
    return m


def bright(m, key):
    a = m['albedo']
    lum = a.mean(-1)
    to = A.knots(np.percentile(lum, A.Q), np.array(MATCH[key]).mean(-1))(lum)
    m['albedo'] = np.clip(a * (np.maximum(to, 0) / np.maximum(lum, 1e-4))[..., None], 0, 1)
    return m


def wax(rng):
    """A candle's wax laid once round it (u) and from its crown (v 0) to its foot (v 1): warm ivory with a faint
    banding of poured layers and soft clouding, smoke-darkened in a wavering band at its crown. Its drips are
    modelled."""
    n = 256
    v, u = (np.mgrid[0:n, 0:n] + 0.5) / n
    layers = np.sin(v * 2 * np.pi * 14 + F.noise(rng, (n, n), 2.0, 1, 6) * 1.5)
    cloud = F.noise(rng, (n, n), 2.4, 2, 16)
    col = F.hexc('#e6d2a8') * (1 + 0.03 * layers + 0.04 * cloud)[..., None]
    wavy = 0.035 + 0.02 * F.noise(rng, (n, n), 2.0, 2, 8)
    col = col * (1 - 0.35 * F.smooth((wavy - v) / 0.03))[..., None]
    # Its middle colour alone is the game's: stretched onto the game's whole spread, plain wax turns blotchy.
    col = col * np.array(MATCH['wax'][2]) / np.median(col.reshape(-1, 3), 0)
    return dict(repeat=None, depth=0.002, albedo=np.clip(col, 0, 1), H=0.4 + 0.03 * layers, rough=np.full((n, n), 0.45),
                metal=np.zeros((n, n)), ao=np.ones((n, n)))


def metal(rng, colour, metalness, rough, key, matte=False, middle=False):
    """Worked metal, smooth: tarnished in soft clouds and finely mottled, at the game's brightness for `key`, its hue
    kept; `matte`, forged iron's dull blotches and pits; `middle`, only its middle brightness matched (the game's
    brass spreads from dark to light over its polished curves, which stretched onto flat metal turns it blotchy)."""
    n = 256
    cloud = F.noise(rng, (n, n), 2.4, 2, 12)
    fine = F.noise(rng, (n, n), 1.2, 30, 120)
    pits = F.smooth((F.noise(rng, (n, n), 1.0, 60, 128) - 1.5) / 0.6) if matte else np.zeros((n, n))
    lum = 1 + (0.2 if matte else 0.1) * cloud + 0.05 * fine - 0.3 * pits
    m = dict(repeat=0.3, depth=0.001, albedo=np.clip(F.hexc(colour) * lum[..., None], 0, 1), H=0.6 + 0.05 * fine - 0.4 * pits,
             rough=np.clip(rough + 0.08 * cloud, 0, 1), metal=np.full((n, n), metalness), ao=1 - 0.3 * pits)
    if middle:
        m['albedo'] = np.clip(m['albedo'] * np.mean(MATCH[key][2]) / np.median(m['albedo'].mean(-1)), 0, 1)
        return m
    return bright(m, key)


def forged(rng, metal=0.7, rough=0.4, lift=1.0):
    """The candlesticks' forged iron: even, at `lift` times the game's middle brightness in its hue (the game's whole
    spread is a painted highlight, which stretched onto clouds turns them into pale blotches; a metal needs the lift to
    show a sheen), finely pitted: small dull dark pits a texel or two across."""
    n = 256
    cloud = F.noise(rng, (n, n), 2.4, 2, 12)
    fine = F.noise(rng, (n, n), 1.2, 30, 120)
    pits = F.smooth((F.noise(rng, (n, n), 0.5, 70, 128) - 1.2) / 0.5)
    lum = 1 + 0.04 * cloud + 0.05 * fine - 0.3 * pits
    col = F.hexc('#4a4a46') * lum[..., None]
    col = col * lift * np.array(MATCH['iron'][2]) / np.median(col.reshape(-1, 3), 0)
    return dict(repeat=0.3, depth=0.0008, albedo=np.clip(col, 0, 1), H=0.6 + 0.04 * fine - 0.5 * pits,
                rough=np.clip(rough + 0.05 * cloud + 0.35 * pits, 0, 1), metal=metal * (1 - 0.5 * pits), ao=1 - 0.2 * pits)


def wood(rng):
    """The Bronze Candlestick's turned wood: a reddish hardwood, its grain round it, in the game's colours."""
    g, H = A.grain(rng, 256, 6)
    col = F.hexc('#6a3a22') * g[..., None]
    m = dict(repeat=0.25, depth=0.0006, albedo=np.clip(col, 0, 1), H=H, wood=True, rough=np.full((256, 256), 0.6),
             metal=np.zeros((256, 256)), ao=np.ones((256, 256)))
    return matched(m, 'wood')


PAINTERS = {
    'wax': (wax, 5101),
    'iron': (lambda rng: forged(rng, 0.8, 0.3, 1.9), 5102),
    'brass': (lambda rng: metal(rng, '#b89a3a', 0.85, 0.42, 'brass', middle=True), 5103),
    'silver': (lambda rng: metal(rng, '#b8b8b8', 0.8, 0.4, 'silver'), 5104),
    'wood': (wood, 5105),
}
MATERIALS = {
    'wax': dict(picture='wax', repeat=None),
    'iron': dict(picture='iron', repeat=0.3),
    'brass': dict(picture='brass', repeat=0.3),
    'silver': dict(picture='silver', repeat=0.3),
    'wood': dict(picture='wood', repeat=0.25),
    # The drips, the candle's wax a little deeper in tone where it ran thick.
    'drip': dict(picture='wax', repeat=None, colour=[1.0, 0.93, 0.8]),
}


# --- Shapes -----------------------------------------------------------------------------------

def candle(mesh, c, r, z0, z1, sides=8, drips=3, seed=0):
    """A candle standing at `c` from z0 to z1, shaded round: its crown melted uneven, a dish round the wick, and
    `drips` runs of wax down its side, each modelled as a ridge spreading from the crown, narrowing and wandering as
    it runs, ending in a bead; the wax picture laid
    once round it and from its crown down."""
    rng = np.random.default_rng(seed)
    x, y = c
    ang = np.arange(sides + 1) / sides * 2 * np.pi
    wob = lambda k, a: np.r_[a, a[:1]][k]
    lip = rng.uniform(-0.004, 0.004, sides)
    crown = rng.uniform(-0.003, 0.003, sides)
    rings = [lambda k: (r, z0, 0.0), lambda k: (r, z1 - 0.012 + wob(k, lip), 0.15), lambda k: (r * 0.86, z1 + wob(k, crown), 0.85),
             lambda k: (r * 0.5, z1 - 0.008, 1.0)]
    v_of = lambda z, up: 0.01 * up if up > 0.5 else min(1.0, max(0.0, (z1 - z) / (z1 - z0)))
    for ra, rb in zip(rings, rings[1:]):
        for k in range(sides):
            corners = [(k, *ra(k)), (k + 1, *ra(k + 1)), (k + 1, *rb(k + 1)), (k, *rb(k))]
            v = [np.array([x + rr * np.cos(ang[kk]), y + rr * np.sin(ang[kk]), z]) for kk, rr, z, _ in corners]
            n = [np.array([np.cos(ang[kk]) * (1 - up), np.sin(ang[kk]) * (1 - up), up]) / np.hypot(1 - up, up) for kk, _, _, up in corners]
            uv = [(kk / sides, v_of(z, up)) for kk, _, z, up in corners]
            for tri in ((0, 1, 2), (0, 2, 3)):
                mesh.add('wax', np.array([v[t] for t in tri]), np.array([n[t] for t in tri]), np.array([uv[t] for t in tri]))
    rd, zd, _ = rings[-1](0)
    for k in range(sides):
        v = np.array([(x + rd * np.cos(ang[k]), y + rd * np.sin(ang[k]), zd), (x + rd * np.cos(ang[k + 1]), y + rd * np.sin(ang[k + 1]), zd),
                      (x, y, zd - 0.004)])
        mesh.add('wax', v, np.tile(UP, (3, 1)), np.array([(k / sides, 0.0), ((k + 1) / sides, 0.0), ((k + 0.5) / sides, 0.01)]))
    # The drips, each down the middle of one flat face of the candle, standing a few millimetres proud of it.
    flat = r * np.cos(np.pi / sides)
    scale = min(1.0, r / 0.06)
    for f in rng.choice(sides, drips, replace=False):
        am = (ang[f] + ang[f + 1]) / 2
        nf, tf = np.array([np.cos(am), np.sin(am), 0.0]), np.array([-np.sin(am), np.cos(am), 0.0])
        w = 2 * flat * np.tan(np.pi / sides) * rng.uniform(0.6, 0.8)
        top = z1 - 0.004
        length = min(z1 - z0 - 0.03, rng.uniform(0.25, 0.6) * (z1 - z0), 0.22)
        P = lambda s, z, out: np.array([x, y, 0.0]) + nf * (flat + 0.0006 + out) + tf * s + UP * z
        stations = []
        drift = rng.uniform(-0.12, 0.12, 4) * w
        drift[0] = 0.0
        for (t, wf, bulge), dx in zip(((0.0, 1.0, 0.006), (0.35, 0.5, 0.005), (0.75, 0.42, 0.0045), (1.0, 0.56, 0.007)), drift):
            z = top - length * t
            stations.append((P(dx - w / 2 * wf, z, 0.0), P(dx, z, bulge * scale), P(dx + w / 2 * wf, z, 0.0)))
        uvz = lambda p: ((am / (2 * np.pi)) % 1.0, 0.02 + 0.98 * (z1 - p[2]) / (z1 - z0))
        face = lambda q: mesh.face('drip', q, nf, [uvz(p) for p in q])
        for (l0, c0, r0), (l1, c1, r1) in zip(stations, stations[1:]):
            face([l0, c0, c1, l1]); face([c0, r0, r1, c1])
        l, cc, rr = stations[-1]
        tip = P(drift[-1], top - length - w * 0.35, 0.002 * scale)
        face([l, cc, tip]); face([cc, rr, tip])
        l, cc, rr = stations[0]
        over = P(0, z1 + 0.001, -0.004)
        face([l, over, cc]); face([cc, over, rr])
    return mesh


def ringed(mesh, mat, profile, sides, c=(0.0, 0.0), phase=0.0):
    """A body of flat faces from a (radius, height) profile: `sides` round, its corners at `phase`, set at `c`; each
    face turned outward by the profile (up where it steps in, in where it falls into a cup)."""
    prof = np.asarray(profile, float)
    ang = phase + np.arange(sides + 1) / sides * 2 * np.pi
    for (ra, za), (rb, zb) in zip(prof, prof[1:]):
        sn = np.array([zb - za, -(rb - ra)])
        for i in range(sides):
            q = [(c[0] + rr * np.cos(a), c[1] + rr * np.sin(a), zz) for rr, zz, a in
                 ((ra, za, ang[i]), (ra, za, ang[i + 1]), (rb, zb, ang[i + 1]), (rb, zb, ang[i]))]
            mid = (ang[i] + ang[i + 1]) / 2
            mesh.face(mat, q, np.array([sn[0] * np.cos(mid), sn[0] * np.sin(mid), sn[1]]))


def strap(mesh, mat, centres, outward, widths, thick):
    """A flat iron strap along `centres`, its broad faces turned to `outward` (a horizontal direction), `widths` across
    at each point and `thick` through."""
    P = np.asarray(centres, float)
    rings = []
    for i, p in enumerate(P):
        t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        n = outward - t * np.dot(outward, t); n /= np.linalg.norm(n)
        s = np.cross(t, n)
        h, d = s * widths[i] / 2, n * thick / 2
        rings.append([p - h - d, p + h - d, p + h + d, p - h + d])
    for r0, r1 in zip(rings, rings[1:]):
        mid = (np.mean(r0, 0) + np.mean(r1, 0)) / 2
        for k in range(4):
            q = [r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]]
            mesh.face(mat, q, np.mean(q, 0) - mid)


SQ = np.sqrt(2)


def turned(mesh, mat, profile, sides, c=(0.0, 0.0), phase=0.0):
    """A turned part from a (radius, height) profile, set at `c`."""
    mesh.lathe(mat, profile, sides, centre=c, phase=phase)


def iron_stand(top):
    """The iron candlestick, as the game's: three broad iron straps for legs, rising from the floor and curving in to
    meet the post at 0.41 m, a post with a collar at each end, a six-sided drip pan 0.4 m across, and the candle 17 cm
    thick, its top at `top` where the game's flame burns."""
    mesh = F.Mesh()
    pan = top - 0.39
    for a in (np.pi / 2, np.radians(210), np.radians(330)):
        d = np.array([np.cos(a), np.sin(a), 0.0])
        centre = [d * r + UP * z for r, z in ((0.255, 0.008), (0.232, 0.136), (0.198, 0.265), (0.128, 0.355), (0.04, 0.405))]
        strap(mesh, 'iron', centre, d, [0.07, 0.066, 0.06, 0.052, 0.045], 0.014)
    turned(mesh, 'iron', [(0.055, 0.37), (0.05, 0.44), (0.032, 0.49), (0.03, pan - 0.07), (0.05, pan - 0.02)], 6)
    ringed(mesh, 'iron', [(0.05, pan - 0.02), (0.19, pan - 0.004), (0.2, pan + 0.022), (0.188, pan + 0.026), (0.09, pan + 0.008)], 6)
    candle(mesh, (0.0, 0.0), 0.085, pan + 0.008, top, seed=int(top * 100))
    return mesh


def tall_candle(z0, z1, r):
    """A candle in a band of silver round its foot, its top at the game's."""
    mesh = F.Mesh()
    ringed(mesh, 'silver', [(r * 1.04, z0), (r * 1.04, z0 + 0.035)], 8)
    candle(mesh, (0.0, 0.0), r, z0, z1, seed=int((z1 - z0) * 100))
    return mesh


def bronze():
    """The Bronze Candlestick, as the game's: a square block of dark turned hardwood, stepped in, waisted to a narrow
    neck with a bead and flaring to a square cup, with the candle standing in it."""
    mesh = F.Mesh()
    half = [(0.14, -0.13), (0.14, -0.118), (0.101, -0.074), (0.101, -0.068), (0.064, -0.066), (0.031, 0.0), (0.038, 0.012),
            (0.031, 0.024), (0.095, 0.124), (0.095, 0.13), (0.07, 0.13), (0.055, 0.1), (0.0, 0.1)]
    ringed(mesh, 'wood', [(h * SQ, z) for h, z in half], 4, phase=np.pi / 4)
    candle(mesh, (0.0, 0.0), 0.05, 0.1, 0.303, seed=3)
    return mesh


def three_holder():
    """The brass three-candle holder, as the game's: a square foot plate, a stem tapering up to a straight bar, and
    three cups along the bar with their candles at the game's three heights."""
    mesh = F.Mesh()
    ringed(mesh, 'brass', [(0.15 * SQ, -0.23), (0.15 * SQ, -0.218), (0.135 * SQ, -0.205), (0.0, -0.2)], 4, phase=np.pi / 4)
    turned(mesh, 'brass', [(0.04, -0.2), (0.03, -0.12), (0.018, 0.12), (0.026, 0.19), (0.02, 0.236)], 6)
    Hb.tube(mesh, 'brass', [(-0.29, 0.02, 0.249), (0.29, 0.02, 0.249)], 0.014, sides=4, square=True)
    for k, (x, top) in enumerate(((-0.26, 0.64), (0.0, 0.75), (0.255, 0.71))):
        ringed(mesh, 'brass', [(0.015, 0.25), (0.046, 0.268), (0.042, 0.276)], 6, c=(x, 0.02))
        candle(mesh, (x, 0.02), 0.038, 0.27, top, sides=6, drips=2, seed=10 + k)
    return mesh


def wall_candle():
    """The wall candle, as the game's: a square plate on the wall, a stout square bar out from it bending up under a
    six-sided drip pan, and the candle 17 cm thick."""
    mesh = F.Mesh()
    mesh.box('iron', -0.08, 0.08, 0.0, 0.012, -0.08, 0.08, skip=('-y',))
    Hb.tube(mesh, 'iron', [(0.0, 0.012, 0.0), (0.0, 0.15, 0.0), (0.0, 0.235, 0.06), (0.0, 0.25, 0.165)], 0.032, sides=4, square=True)
    ringed(mesh, 'iron', [(0.04, 0.165), (0.13, 0.192), (0.14, 0.212), (0.13, 0.216), (0.09, 0.204)], 6, c=(0.0, 0.25))
    candle(mesh, (0.0, 0.25), 0.085, 0.204, 0.59, seed=7)
    return mesh


# --- The pieces ----------------------------------------------------------------------------------

# Each shape: its builder, and the ids it draws with where each sets the shape (a setup places its graphics object
# moved by this much; the graphics object placed alone, not at all).
PIECES = {
    'iron_tall': (lambda: iron_stand(2.14), {'0x020005D8': 0, '0x020016B3': 0, '0x02001AAE': 0, '0x01001774': 0}),
    'iron': (lambda: iron_stand(1.64), {'0x020005D9': 0, '0x0200190D': 0, '0x02001AAF': 0, '0x01001775': 0}),
    'candle_tall': (lambda: tall_candle(-0.74, 0.04, 0.085), {f'0x02000DB{c}': 0 for c in '456789A'} | {'0x01002B7D': 0}),
    'candle_small': (lambda: tall_candle(-0.35, 0.04, 0.085), {'0x02000107': (-0.005, -0.142, 0.355), '0x02001951': (-0.005, -0.142, 0.355),
                                                              '0x0100068F': 0}),
    'bronze': (bronze, {'0x02000106': (0.0, 0.0, 0.13), '0x0100068E': 0}),
    'three': (three_holder, {'0x02000105': (0.0, 0.368, 0.235), '0x02000B8D': (0.0, 0.368, 0.235), '0x0100068A': 0}),
    'wall': (wall_candle, {'0x02000BE9': 0}),
}


def moved(mesh, by):
    if not by:
        return mesh
    out = F.Mesh()
    for mat, (vs, ns, uvs) in mesh.parts.items():
        for v, n, uv in zip(vs, ns, uvs):
            out.add(mat, np.asarray(v) + np.asarray(by), n, uv)
    return out


def entry(i, name, prints=''):
    return f'''[[model]]
id = "{i}"
{prints}draws_on = "any"
author = "Generated by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

[[model.lod]]
file = "{OUT}/{name}.gltf"

'''


def manifest(pack, files):
    """The pieces' [[model]] tables before the first variant table, replacing this script's earlier ones; a
    fingerprint already given is kept (pyreal-art fingerprint writes them)."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    add = ''
    for i, name in files.items():
        m = re.search(r'\[\[model\]\]\nid = "' + i + r'"\n(fingerprint = "[^"]*"\n)?', t)
        prints = m.group(1) if m and m.group(1) else ''
        t = re.sub(r'\[\[model\]\]\nid = "' + i + r'"\n.*?\n(?=\[\[(?!model\.lod))', '', t, flags=re.S)
        add += entry(i, name, prints)
    at = t.find('\n[[variant')
    open(path, 'w').write(t[:at + 1] + add + t[at + 1:])


if __name__ == '__main__':
    pack = sys.argv[1]
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    F.TOOL, F.OUT, F.MATERIALS = TOOL, OUT, MATERIALS
    T.MATERIALS = Hb.MATERIALS = MATERIALS
    for name, (paint, seed) in PAINTERS.items():
        F.save(pack, name, paint(np.random.default_rng(seed)))
    files = {}
    for name, (build, ids) in PIECES.items():
        base = build()
        offsets = sorted({by for by in ids.values() if by}, key=str)
        for by in [0] + offsets:
            fname = name if not by else f'{name}_{offsets.index(by) + 1}'
            count = F.write_gltf(os.path.join(pack, OUT, f'{fname}.gltf'), moved(base, by), weld=True)
            if count > LIMIT + MORE.get(name, 0):
                sys.exit(f'{fname}: {count} triangles, over {LIMIT + MORE.get(name, 0)}')
            print(fname, count, 'triangles')
            for i, b in ids.items():
                if b == by:
                    files[i] = fname
    manifest(pack, files)
