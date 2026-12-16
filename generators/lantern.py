# The game's hexagonal paper lantern built anew, drawn everywhere as [[model]] entries: every setup that places
# graphics object 0x01000621 and the graphics object alone. Six dark bronze corner posts between a top rail and a
# plinth, paper panels lit from within, a six-sided spun copper roof with a fascia, and the game's folded strap for a
# hanger: everything but the paper brushed metal in the game's hues, as the developer asked. It
# keeps retail's outline and footprint, so the game still stops you where it did, and the game's own lamp burns where
# it did. The paper glows in its own colour as the game's does, painted as paper with a light behind it: brightest
# over the flame, its fibres and thicker places darker, darker still where the frame lies behind it. Every picture is
# painted from code in the game's colours for that part (each channel's 2, 10, 50, 90 and 98% texels, measured once
# and kept in MATCH), so no pixel of the game's is kept. At most five times retail's 30 triangles.
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
# lantern.py <pack folder>
import os, re, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import aged_furniture as A

TOOL = 'lantern.py'
OUT = 'lantern'
UP = np.array([0.0, 0.0, 1.0])
LIMIT = 150

# --- Pictures ---------------------------------------------------------------------------------

# The game's colours (sRGB): each channel's 2, 10, 50, 90 and 98% texels in the part of its picture named.
MATCH = {
    # The paper of the lantern's sides, 0x05000B2D, where it is lit.
    'paper': [[0.757, 0.565, 0.318], [0.813, 0.682, 0.439], [0.89, 0.82, 0.667], [0.988, 0.929, 0.765], [0.988, 0.929, 0.812]],
}
# The metal parts' colours (sRGB) in the game's hues: the frame round the paper in 0x05000B2D a dark bronze; the
# roof, 0x05000B2C, copper, light over its upper half and darkening to its rim; the bottom, 0x05000B2B, bronze. All
# are fully metal, so each is lighter than the game's picture: a metal's colour is what it reflects, and the game's
# own colours, reflected in a dim room, turn muddy.
FRAME = (0.42, 0.27, 0.13)
ROOF = ((0.8, 0.55, 0.36), (0.36, 0.2, 0.1))
BASE = (0.45, 0.3, 0.15)
# The eaves' underside and fascia, as the roof a little above its rim, and the strap, the roof a little below its
# lightest.
EAVE = (0.46, 0.27, 0.14)
STRAP = (0.72, 0.48, 0.3)
# Brushed metal, as the developer asked: somewhat shiny, its sheen spread.
ROUGH = 0.32


def matched(m, key, within=None):
    """The picture's colour carried channel by channel onto the game's texels for `key`, measured over `within`."""
    a, t = m['albedo'], np.array(MATCH[key])
    src = a if within is None else a[within]
    out = np.empty_like(a)
    for c in range(3):
        out[..., c] = A.knots(np.percentile(src[..., c], A.Q), t[:, c])(a[..., c])
    m['albedo'] = np.clip(out, 0, 1)
    return m


def metal(rng, colour, n=256, repeat=0.3, axis=1):
    """Brushed metal in one colour (sRGB), fully metal: fine streaks along `axis` (u, or v with 0) in its colour and
    sheen, lightly tarnished in soft clouds."""
    streak = ndimage.uniform_filter1d(F.noise(rng, (n, n), 0.2, 80, 256), 96, axis=axis, mode='wrap')
    streak = (streak - streak.mean()) / (streak.std() + 1e-9)
    cloud = F.noise(rng, (n, n), 2.4, 2, 10)
    tarnish = np.clip(0.5 + 0.25 * cloud, 0, 1)
    lum = (1 + 0.015 * streak) * (1.05 - 0.1 * tarnish)
    return dict(repeat=repeat, depth=0.0003, albedo=np.clip(np.array(colour) * lum[..., None], 0, 1), H=0.5 + 0.2 * streak,
                rough=np.clip(ROUGH + 0.03 * streak + 0.08 * (tarnish - 0.5), 0, 1), metal=np.ones((n, n)),
                ao=np.ones((n, n)))


RINGS = 5


def slope(rng):
    """A roof slope laid by hand, from its eave (u 0) up to the apex (u 1): spun copper brushed round the roof, in five
    bands along the eave, each a little its own tone with a fine raised ring between them, in the game's light
    orange-brown, darker towards the eave as the game's roof darkens to its rim."""
    n = 256
    m = metal(rng, (1.0, 1.0, 1.0), axis=0)
    u = ((np.arange(n) + 0.5) / n)[None, :].repeat(n, 0)
    k = np.minimum((u * RINGS).astype(int), RINGS - 1)
    up = u * RINGS - k
    tone = rng.uniform(0.94, 1.06, RINGS)[k]
    ring = np.exp(-(np.minimum(up, 1 - up) / 0.035) ** 2)
    ramp = F.smooth(u / 0.24) ** 1.3
    light, rim = (np.array(c) for c in ROOF)
    col = (rim + (light - rim) * ramp[..., None]) * (m['albedo'] * (tone * (1 - 0.15 * ring))[..., None])
    m.update(repeat=None, depth=0.0012, albedo=np.clip(col, 0, 1), H=m['H'] * 0.2 + 0.7 * ring,
             rough=np.clip(m['rough'] + 0.08 * (1 - ramp), 0, 1), ao=0.85 + 0.15 * ramp)
    return m


def fibres(rng, h, w, count, length):
    """Long paper fibres wandering across the sheet: their density, 0 to about 1."""
    acc = np.zeros((h, w))
    for _ in range(count):
        p = rng.uniform(0, [h, w])
        a = rng.uniform(0, np.pi)
        steps = int(length * rng.uniform(0.4, 1.0))
        for _ in range(steps):
            a += rng.normal(0, 0.12)
            p = p + (np.sin(a), np.cos(a))
            acc[int(p[0]) % h, int(p[1]) % w] += 1
    acc = ndimage.gaussian_filter(acc, 0.7, mode='wrap')
    return acc / (np.percentile(acc, 99.5) + 1e-9)


# The paper panel in metres, and where the flame stands behind it (across, down from its top, depth behind).
PANEL = (0.151, 0.338)
FLAME = (0.5, 0.56, 0.13)


def paper(rng):
    """One paper panel laid by hand (u across it, v from its top down), seen from outside with the flame behind it:
    warm cream, brightest over the flame and falling off towards its rails, cloudy where the sheet is thicker,
    its long fibres darker against the light, a little browned towards the top by the heat, and darker in a band
    where the frame lies behind its edges. It glows in this colour (the material's glow)."""
    h, w = 512, 256
    v, u = (np.mgrid[0:h, 0:w] + 0.5) / np.array([h, w])[:, None, None]
    x, y = (u - FLAME[0]) * PANEL[0], (v - FLAME[1]) * PANEL[1]
    r = np.sqrt(x * x + y * y + FLAME[2] ** 2)
    light = 0.5 + 0.5 * (FLAME[2] / r) ** 2.2
    cloud = F.noise(rng, (h, w), 2.0, 3, 30)
    fine = F.noise(rng, (h, w), 1.2, 40, 200)
    long = fibres(rng, h, w, 260, 90)
    short = fibres(rng, h, w, 900, 18)
    thick = 0.06 * cloud + 0.02 * fine + 0.11 * np.clip(long, 0, 1.5) + 0.05 * np.clip(short, 0, 1.5)
    # The frame behind the paper's edges, 6 mm, softly, and the paste a little darker beside it.
    edge = np.minimum(np.minimum(u, 1 - u) * PANEL[0], np.minimum(v, 1 - v) * PANEL[1])
    behind = 1 - F.smooth((edge - 0.002) / 0.008)
    brown = F.smooth((0.35 - v) / 0.35) * 0.08
    lum = light * (1 - thick) * (1 - 0.55 * behind) * (1 - brown)
    # Where less light comes through, warmer: cream to amber.
    warm = np.clip(1 - lum, 0, 1)[..., None]
    col = F.hexc('#fff0d0') * (1 - warm) + F.hexc('#d08a3c') * warm
    col = col * lum[..., None]
    m = dict(repeat=None, depth=0.0003, albedo=np.clip(col, 0, 1), H=0.5 - 0.3 * long - 0.1 * cloud,
             rough=np.full((h, w), 0.92), metal=np.zeros((h, w)), ao=np.ones((h, w)))
    # Matched over the paper the posts leave showing, short of the band behind the frame.
    return matched(m, 'paper', within=(edge > 0.008) & (u > 0.11) & (u < 0.89))


PAINTERS = {
    'paper': (paper, 7101),
    'frame': (lambda rng: metal(rng, FRAME, repeat=0.25), 7102),
    'roof': (lambda rng: metal(rng, ROOF[0]), 7103),
    'base': (lambda rng: metal(rng, BASE), 7104),
    'slope': (slope, 7105),
}


def tint(target, picture):
    """glTF's colour factor (linear) that turns a picture's sRGB colour into the target's."""
    lin = lambda c: np.asarray(c) ** 2.2
    return [round(float(x), 4) for x in lin(target) / lin(picture)]

MATERIALS = {
    'paper': dict(picture='paper', repeat=None, glow=1.0),
    'frame': dict(picture='frame', repeat=0.25),
    'post': dict(picture='frame', repeat=None),
    'roof': dict(picture='roof', repeat=0.3),
    'eave': dict(picture='roof', repeat=0.3, colour=tint(EAVE, ROOF[0])),
    'slope': dict(picture='slope', repeat=None),
    'base': dict(picture='base', repeat=0.3),
    'strap': dict(picture='roof', repeat=None, colour=tint(STRAP, ROOF[0])),
}


# --- Shape ------------------------------------------------------------------------------------

# The game's six corners, on the y axis and at 30 degrees either side of the x axis.
ANGLES = np.radians(30 + 60 * np.arange(6))
# Heights: the bottom, the plinth's top, the top rail's foot and the roof's underside (the game's eaves), and the
# game's apex.
Z_BOTTOM, Z_PLINTH, Z_RAIL, Z_EAVES, Z_APEX = -0.5595, -0.5195, -0.1845, -0.1295, -0.0355
# The game's body (its corners 0.16 out), the plinth and rail a few millimetres proud of it, the paper 8 mm in.
R_BODY, R_RAIL = 0.16, 0.163
R_PAPER = (R_BODY * np.cos(np.pi / 6) - 0.008) / np.cos(np.pi / 6)
# The game's eaves, a little wider across y than x, and the fascia's depth.
EAVES = np.array([(0.172235, 0.09504), (0.0, 0.19008), (-0.172235, 0.09504), (-0.172235, -0.09504), (0.0, -0.19008),
                  (0.172235, -0.09504)])
FASCIA = 0.014
# How far each post reaches along the paper from its corner.
POST = 0.022


def hexa(r, z):
    return np.array([(r * np.cos(a), r * np.sin(a), z) for a in ANGLES])


def band(mesh, mat, lo, hi):
    """Upright sides between two rings, facing out."""
    for i in range(6):
        j = (i + 1) % 6
        q = [lo[i], lo[j], hi[j], hi[i]]
        mesh.face(mat, q, np.append(q[0][:2] + q[1][:2], 0))


def annulus(mesh, mat, outer, inner, out):
    for i in range(6):
        j = (i + 1) % 6
        mesh.face(mat, [outer[i], outer[j], inner[j], inner[i]], out)


def strap(mesh):
    """The game's hanger: a strap 6 cm wide and 7 mm thick folded over a ridge, its feet sunk in the roof."""
    path = np.array([(-0.0416, -0.075), (-0.0416, 0.0084), (0.0, 0.044), (0.0416, 0.0084), (0.0416, -0.075)])
    t, w = 0.007, 0.03
    # Each point's inward offset, along the mean of its segments' inward normals, lengthened at the bends.
    seg = np.diff(path, axis=0)
    nrm = np.column_stack([seg[:, 1], -seg[:, 0]]) / np.linalg.norm(seg, axis=1)[:, None]
    nrm = -nrm if nrm[0][0] < 0 else nrm
    ins = []
    for k in range(len(path)):
        n = nrm[max(k - 1, 0)] + nrm[min(k, len(nrm) - 1)]
        n /= np.linalg.norm(n)
        ins.append(path[k] + n * t / max(np.dot(n, nrm[min(k, len(nrm) - 1)]), 0.5))
    ins = np.array(ins)
    along = np.concatenate([[0.0], np.cumsum(np.linalg.norm(seg, axis=1))]) / 0.3
    P = lambda yz, x: np.array([x, yz[0], yz[1]])
    for k in range(len(path) - 1):
        o0, o1, i0, i1 = path[k], path[k + 1], ins[k], ins[k + 1]
        mid = (o0 + o1) / 2 - (i0 + i1) / 2
        out = np.array([0.0, *mid])
        uv = [(along[k], 0), (along[k + 1], 0), (along[k + 1], 0.2), (along[k], 0.2)]
        mesh.face('strap', [P(o0, -w), P(o1, -w), P(o1, w), P(o0, w)], out, uv)
        mesh.face('strap', [P(i0, -w), P(i1, -w), P(i1, w), P(i0, w)], -out, uv)
        for x in (-w, w):
            mesh.face('strap', [P(o0, x), P(o1, x), P(i1, x), P(i0, x)], np.array([x, 0.0, 0.0]),
                      [(along[k], 0), (along[k + 1], 0), (along[k + 1], 0.03), (along[k], 0.03)])


def lantern():
    mesh = F.Mesh()
    # The plinth, its top and its bottom.
    plinth = hexa(R_RAIL, Z_BOTTOM), hexa(R_RAIL, Z_PLINTH)
    band(mesh, 'base', *plinth)
    annulus(mesh, 'base', plinth[1], hexa(R_PAPER, Z_PLINTH), UP)
    mesh.face('base', plinth[0][::-1], -UP)
    # The paper, a panel between each pair of corners, laid by hand.
    lo, hi = hexa(R_PAPER, Z_PLINTH), hexa(R_PAPER, Z_RAIL)
    for i in range(6):
        j = (i + 1) % 6
        mesh.face('paper', [lo[i], lo[j], hi[j], hi[i]], np.append(lo[i][:2] + lo[j][:2], 0),
                  [(0, 1), (1, 1), (1, 0), (0, 0)])
    # The posts: a ridge at each corner, leaning back to the paper either side, their grain up them.
    for i in range(6):
        c = np.array([R_BODY * np.cos(ANGLES[i]), R_BODY * np.sin(ANGLES[i])])
        for j in ((i + 1) % 6, (i - 1) % 6):
            d = lo[j][:2] - lo[i][:2]
            q = lo[i][:2] + d / np.linalg.norm(d) * POST
            out = np.append((c + q) / 2, 0)
            pts = [(*c, Z_PLINTH), (*q, Z_PLINTH), (*q, Z_RAIL), (*c, Z_RAIL)]
            uv = [(Z_PLINTH / 0.25, 0), (Z_PLINTH / 0.25, 0.08), (Z_RAIL / 0.25, 0.08), (Z_RAIL / 0.25, 0)]
            mesh.face('post', pts, out, uv)
    # The top rail and its underside.
    rail = hexa(R_RAIL, Z_RAIL), hexa(R_RAIL, Z_EAVES)
    band(mesh, 'frame', *rail)
    annulus(mesh, 'frame', rail[0], hexa(R_PAPER, Z_RAIL), -UP)
    # The roof: under the eaves, the fascia, and six slopes up to the game's apex, their grain down them.
    eaves = np.column_stack([EAVES, np.full(6, Z_EAVES)])
    top = np.column_stack([EAVES, np.full(6, Z_EAVES + FASCIA)])
    annulus(mesh, 'eave', eaves, rail[1], -UP)
    band(mesh, 'eave', eaves, top)
    apex = np.array([0.0, 0.0, Z_APEX])
    for i in range(6):
        j = (i + 1) % 6
        mid = (top[i] + top[j]) / 2
        half = np.linalg.norm(top[j] - top[i]) / 2 / 0.3
        mesh.face('slope', [top[i], top[j], apex], np.append(mid[:2], 0.5), [(0, -half), (0, half), (1, 0)])
    strap(mesh)
    return mesh


# --- The manifest -----------------------------------------------------------------------------

IDS = ['0x0200010C', '0x020001BA', '0x020001BB', '0x020001BC', '0x020001BD', '0x020001BE', '0x020001BF', '0x02000283',
       '0x02000284', '0x02001005', '0x01000621']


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


def manifest(pack, ids, name):
    """The lantern's [[model]] tables before the first variant table, replacing this script's earlier ones; a
    fingerprint already given is kept (pyreal-art fingerprint writes them)."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    add = ''
    for i in ids:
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
    for name, (paint, seed) in PAINTERS.items():
        F.save(pack, name, paint(np.random.default_rng(seed)))
    count = F.write_gltf(os.path.join(pack, OUT, 'lantern.gltf'), lantern(), weld=True)
    if count > LIMIT:
        sys.exit(f'lantern: {count} triangles, over {LIMIT}')
    print('lantern', count, 'triangles', f'(at most {LIMIT})')
    manifest(pack, IDS, 'lantern')
