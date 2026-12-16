# The barred prison door's leaf (gfxobj 0x01000C2F, drawn twice by setup 0x02000281) built anew in at most
# five times retail's 27 triangles: a cast bronze leaf of two stiles, a bottom rail and an arched top rail in
# retail's outline, square bars with real gaps between them and bands through them, all tarnished near black. The hinge
# bands, corner plates, lock, ring pull, keyhole and rivets are painted with their relief in pictures,
# the lock in old steel.
# Drawn in the leaf's own frame, so it swings on retail's hinge; the frame 0x0100097D stays the
# dungeon door's. Shapes from measurements and pictures from code: no retail vertex or pixel is kept.
# Needs Python with numpy, and ImageMagick (`magick`).
# door_prison.py <pack folder>
import json, os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quantise  # noqa: E402
import lean_pictures  # noqa: E402

TOOL = 'door_prison.py'
OUT = 'door_prison'
LEAF = '0x01000C2F'


# --- The leaf's measurements (its own frame: x across, -x the hinge, y through, z up, 0 at its middle) --

FLOOR = -1.367
# Retail's top edge, from the hinge to the meeting edge: the leaf stays under the frame's arch.
TOP = [(-0.833, 0.792), (-0.68, 0.892), (-0.125, 1.217), (0.6, 1.33), (0.833, 1.372)]
X0, X1 = -0.833, 0.831           # hinge edge, meeting edge (2 mm short of the other leaf's)
HINGE_W, MEET_W = 0.15, 0.18     # stile widths
HINGE_IN, MEET_IN = X0 + HINGE_W, X1 - MEET_W
STILE_D, RAIL_D = 0.06, 0.048    # half depths: rails sit back from the stiles' faces
BOTTOM_H, TOP_H = 0.17, 0.13     # rail heights
BOTTOM_TOP = FLOOR + 0.011 + BOTTOM_H
SEGMENTS = 4                     # straight pieces of the arched top rail
BAR, BARS = 0.013, 6             # bar half width, bars
BAND_Y, BAND_Z = 0.019, 0.024    # band half depth and half height
BAND_X0, BAND_X1 = HINGE_IN - 0.03, MEET_IN + 0.03
BAR_X = HINGE_IN + (MEET_IN - HINGE_IN) * (np.arange(BARS) + 1) / (BARS + 1)
LOCK_Z = -0.33                   # the lock plate's middle


def pchip(pts):
    """Retail's top edge as a smooth curve through its corners, lowered 1 cm under the frame."""
    x = np.array([p[0] for p in pts]); y = np.array([p[1] for p in pts]) - 0.01
    h = np.diff(x); d = np.diff(y) / h
    m = np.zeros_like(y)
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    m[0], m[-1] = d[0], d[-1]

    def f(t):
        t = np.clip(t, x[0], x[-1])
        i = np.clip(np.searchsorted(x, t) - 1, 0, len(h) - 1)
        s = (t - x[i]) / h[i]
        return ((2 * s ** 3 - 3 * s ** 2 + 1) * y[i] + (s ** 3 - 2 * s ** 2 + s) * h[i] * m[i]
                + (-2 * s ** 3 + 3 * s ** 2) * y[i + 1] + (s ** 3 - s ** 2) * h[i] * m[i + 1])
    return f


TOPZ = pchip(TOP)
RAIL_X = np.linspace(HINGE_IN - 0.02, MEET_IN + 0.02, SEGMENTS + 1)
RAIL_TOP = TOPZ(RAIL_X) - 0.004   # 4 mm under the stiles' tops
BANDS = np.linspace(BOTTOM_TOP, RAIL_TOP[0] - TOP_H, 7)[1:-1]


# --- Pictures ---------------------------------------------------------------------------------

def hexc(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def noise(rng, shape, beta, lo, hi, stretch=1.0):
    """Repeating noise, its power falling with frequency between bands in cycles; `stretch` draws it out
    along the picture's width (grain)."""
    h, w = shape
    fy, fx = np.meshgrid(np.fft.fftfreq(h) * h, np.fft.fftfreq(w) * w * stretch, indexing='ij')
    r = np.hypot(fy, fx)
    amp = np.where((r >= max(lo, 1)) & (r <= hi), 1 / np.maximum(r, 1) ** (beta / 2), 0)
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal(shape)) * amp).real
    return ((a - a.mean()) / (a.std() + 1e-9)).astype(np.float32)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def blur(a, r):
    """A box blur r texels each way, twice."""
    for _ in range(2):
        for ax in (0, 1):
            c = np.cumsum(np.pad(a, [(r + 1, r) if k == ax else (0, 0) for k in (0, 1)], mode='edge'), axis=ax)
            a = (np.take(c, range(2 * r + 1, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * r - 1), axis=ax)) / (2 * r + 1)
    return a


def cells(rng, count, n):
    """Repeating Worley cells: distance to the nearest seed, in cells."""
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    grid = np.stack(np.meshgrid(np.arange(count), np.arange(count)), -1).reshape(-1, 2)
    seeds = (rng.random((count * count, 2)) * 0.8 + 0.1 + grid) / count
    first = np.full((n, n), 9.0, np.float32)
    for sx, sy in seeds:
        d = np.hypot(((x - sx + 0.5) % 1) - 0.5, ((y - sy + 0.5) % 1) - 0.5).astype(np.float32)
        first = np.minimum(first, d)
    return first * count


def bronze(rng, grime):
    """Old cast bronze tarnished near black: hammer dents, dark olive patina settled in the low places,
    a little brown bronze rubbed bright on the high points, and with `grime` dirt streaked along it."""
    n = 256
    dent = np.clip(cells(rng, 12, n) / 0.6, 0, 1) ** 2
    fine = noise(rng, (n, n), 1.0, 40, 128)
    H = 0.6 * dent + 0.15 * noise(rng, (n, n), 2.8, 1, 10) + 0.03 * fine
    H = (H - H.min()) / (H.max() - H.min())
    tarnish = smooth(noise(rng, (n, n), 2.8, 1, 8) * 0.35 + 0.55 + 0.1 * fine)[..., None]
    patina = (smooth((0.45 - H) / 0.3) * smooth(noise(rng, (n, n), 2.0, 2, 30) * 0.5 + 0.4))[..., None]
    rubbed = smooth((H - 0.75) / 0.2)[..., None] * (1 - tarnish) * 0.8
    c = hexc('#35281a') * (0.9 + 0.12 * H[..., None] + 0.05 * fine[..., None])
    c = c + (hexc('#120e0a') - c) * tarnish * 0.7
    c = c + (hexc('#191b14') - c) * patina * 0.5
    c = c + (hexc('#5a4227') - c) * rubbed
    metal = np.clip(1.0 - 0.2 * patina[..., 0], 0, 1)
    rough = np.clip(0.12 + 0.08 * tarnish[..., 0] + 0.12 * patina[..., 0] - 0.05 * rubbed[..., 0] + 0.02 * fine, 0, 1)
    if grime:
        streak = smooth(noise(rng, (n, n), 2.0, 1, 60, stretch=12) * 0.5 + 0.1)[..., None]
        c = c + (hexc('#0a0806') - c) * 0.4 * streak
        metal = metal * (1 - 0.1 * streak[..., 0])
        rough = np.clip(rough + 0.08 * streak[..., 0], 0, 1)
    return dict(repeat=0.4, depth=0.002, albedo=c, H=H, rough=rough, metal=metal, ao=0.8 + 0.2 * H)


def steel(rng):
    """The lock's old steel: dark grey, dulled and pitted, small rust spots, the edges worn paler."""
    n = 256
    fine = noise(rng, (n, n), 1.0, 40, 128)
    H = np.clip(0.6 + 0.15 * noise(rng, (n, n), 2.6, 1, 12) + 0.04 * fine, 0, 1)
    dull = smooth(noise(rng, (n, n), 2.6, 1, 10) * 0.35 + 0.5)[..., None]
    pits = np.clip(noise(rng, (n, n), 0.8, 60, 128) - 2.2, 0, 1)
    rust = smooth(noise(rng, (n, n), 1.8, 6, 40) * 0.5 - 0.55 + 0.1 * fine)[..., None]
    c = hexc('#4a4c4d') * (0.92 + 0.08 * fine[..., None])
    c = c + (hexc('#232425') - c) * dull * 0.7
    c = c + (hexc('#4f301c') - c) * rust * 0.8
    c = c * (1 - 0.6 * pits[..., None])
    H = H - 0.3 * pits
    metal = np.clip(0.9 - 0.6 * rust[..., 0], 0, 1)
    rough = np.clip(0.38 + 0.18 * dull[..., 0] + 0.35 * rust[..., 0] + 0.03 * fine, 0, 1)
    return dict(repeat=0.4, depth=0.002, albedo=c, H=H, rough=rough, metal=metal, ao=0.85 + 0.15 * H)


def iron(rng):
    """The stiles' sides and the rails: bronze as the bars' without their grime."""
    return bronze(rng, False)


def grille(rng):
    """The bars' and bands' bronze, with grime streaked along them from hands and damp."""
    return bronze(rng, True)


def tile(m, shape):
    """A repeating picture's fields laid over a larger picture."""
    h, w = shape
    out = {}
    for k in ('albedo', 'rough', 'metal', 'H'):
        a = m[k]
        reps = (h // a.shape[0] + 1, w // a.shape[1] + 1) + ((1,) if a.ndim == 3 else ())
        out[k] = np.tile(a, reps)[:h, :w]
    return out


# Relief painted in metres on a face: each shape gives its height where it stands, the highest wins.
def rect(A, Z, a0, a1, z0, z1, h, bevel=0.004):
    inside = np.minimum(np.minimum(A - a0, a1 - A), np.minimum(Z - z0, z1 - Z))
    return np.where(inside > 0, h * smooth(inside / bevel), 0)


def dome(A, Z, a, z, r, h):
    d = np.hypot(A - a, Z - z)
    return np.where(d < r, h * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1)), 0)


def on(base, h):
    """A shape's height raised to stand on `base`, where it stands at all."""
    return np.where(h > 0, base + h, 0)


def ring(A, Z, a, z, R, r, h0):
    d = np.abs(np.hypot(A - a, Z - z) - R)
    return np.where(d < r, h0 + r * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1)), 0)


def keyhole(A, Z, a, z):
    """Where the keyhole is cut: a round top and a slot widening downward."""
    top = np.hypot(A - a, Z - z) < 0.0085
    t = np.clip((z - Z) / 0.03, 0, 1)
    slot = (Z <= z) & (Z >= z - 0.03) & (np.abs(A - a) < 0.003 + 0.002 * t)
    return top | slot


# The stiles' faces share one picture, a column each: the hinge stile's (both faces), the meeting
# stile's face with the keyhole and its face without. Square texels, the picture's top at TEXEL_TOP.
ATLAS = (1024, 256)
TEXEL = 2.75 / ATLAS[0]
TEXEL_TOP = 1.38
COLUMNS = {'hinge': (0, HINGE_W), 'meet_key': (64, MEET_W), 'meet': (140, MEET_W)}


def stile_relief(kind, A, Z):
    """Height (m) of the fittings on a stile face, where they stand, where the steel lock is and its keyhole,
    from the face's edge (A) and z."""
    w = HINGE_W if kind == 'hinge' else MEET_W
    H = rect(A, Z, 0.015, w - 0.015, FLOOR + 0.03, FLOOR + 0.34, 0.006)          # corner plate
    for a in (0.045, w - 0.045):
        for z in (FLOOR + 0.07, FLOOR + 0.3):
            H = np.maximum(H, on(0.006, dome(A, Z, a, z, 0.009, 0.006)))
    if kind == 'hinge':
        for z in (BANDS[0], BANDS[-1]):                                             # hinge bands
            H = np.maximum(H, rect(A, Z, -1, w + 1, z - 0.032, z + 0.032, 0.007, 0.003))
            for a in (0.04, w - 0.04):
                H = np.maximum(H, on(0.007, dome(A, Z, a, z, 0.01, 0.007)))
        return H, H > 0.0005, np.zeros_like(H, bool), np.zeros_like(H, bool)
    c = w / 2
    H = np.maximum(H, rect(A, Z, 0.02, w - 0.02, LOCK_Z - 0.25, LOCK_Z + 0.13, 0.006))   # lock plate
    for a in (0.04, w - 0.04):
        for z in (LOCK_Z - 0.225, LOCK_Z + 0.1):
            H = np.maximum(H, on(0.006, dome(A, Z, a, z, 0.008, 0.006)))
    H = np.maximum(H, rect(A, Z, c - 0.055, c + 0.055, LOCK_Z - 0.055, LOCK_Z + 0.095, 0.02, 0.006))  # lock box
    H = np.maximum(H, rect(A, Z, c - 0.01, c + 0.01, LOCK_Z - 0.115, LOCK_Z - 0.085, 0.016, 0.004))  # staple
    H = np.maximum(H, ring(A, Z, c, LOCK_Z - 0.16, 0.055, 0.008, 0.004))                         # ring pull
    hole = np.zeros_like(H, bool)
    if kind == 'meet_key':
        H = np.maximum(H, on(0.02, rect(A, Z, c - 0.022, c + 0.022, LOCK_Z - 0.012, LOCK_Z + 0.062, 0.004, 0.003)))  # escutcheon
        hole = keyhole(A, Z, c, LOCK_Z + 0.04)
        H = np.where(hole, 0.014, H)
    lock = (H > 0.0005) & (A > 0.018) & (A < w - 0.018) & (Z > LOCK_Z - 0.252) & (Z < LOCK_Z + 0.132)
    return H, H > 0.0005, hole, lock


def stiles(rng):
    h, w = ATLAS
    body = tile(bronze(rng, False), (h, w))
    fit = tile(bronze(rng, False), (h, w))
    py, px = np.mgrid[0:h, 0:w] + 0.5
    Z = TEXEL_TOP - py * TEXEL
    H = body['H'] * 0.0006
    old = tile(steel(rng), (h, w))
    raised = np.zeros((h, w), bool); hole = np.zeros((h, w), bool); lock = np.zeros((h, w), bool)
    for kind, (c0, width) in COLUMNS.items():
        A = (px - c0) * TEXEL
        on = (A >= -2 * TEXEL) & (A <= width + 2 * TEXEL)
        rh, ri, rk, rl = stile_relief(kind, A, Z)
        H = np.where(on & ri, rh + fit['H'] * 0.0006, H)
        raised |= on & ri
        hole |= on & rk
        lock |= on & rl
    albedo = np.where(raised[..., None], fit['albedo'], body['albedo'])
    albedo = np.where(lock[..., None], old['albedo'], albedo)
    albedo = np.where(hole[..., None], hexc('#060504'), albedo)
    cavity = np.clip((blur(H, 4) - H) / 0.004, 0, 1)
    albedo = albedo * (1 - 0.45 * cavity[..., None])                       # grime gathered round the fittings
    rough = np.where(lock, old['rough'], np.where(raised, fit['rough'], body['rough']))
    rough = np.clip(rough + 0.2 * cavity, 0, 1)
    metal = np.where(hole, 0, np.where(lock, old['metal'], np.where(raised, fit['metal'], body['metal'])))
    ao = np.where(hole, 0.2, np.clip(1 - 0.6 * cavity, 0, 1))
    return dict(repeat=w * TEXEL, depth=1.0, albedo=albedo, H=H, rough=rough, metal=metal, ao=ao)


# The bands share one picture: their length across it, their front face down it, rivets at each bar.
BAND_PIC = (40, 1024)
BAND_FACE = (4, 36)       # rows of the front face; the rows round it lie over the bands' tops and bottoms


def band(rng):
    h, w = BAND_PIC
    g = tile(grille(rng), (h, w))
    py, px = np.mgrid[0:h, 0:w] + 0.5
    A = px / w * (BAND_X1 - BAND_X0) + BAND_X0
    r0, r1 = BAND_FACE
    Z = (py - (r0 + r1) / 2) / (r1 - r0) * 2 * BAND_Z
    H = g['H'] * 0.0006
    for x in list(BAR_X) + [HINGE_IN + 0.035, MEET_IN - 0.035]:
        H = np.maximum(H, dome(A, Z, x, 0.0, 0.0085, 0.006))
    rivet = H > 0.001
    albedo = np.where(rivet[..., None], g['albedo'] * 1.15, g['albedo'])
    return dict(repeat=BAND_X1 - BAND_X0, depth=1.0, albedo=albedo, H=H, rough=g['rough'], metal=g['metal'],
                ao=np.where(rivet, 1.0, 0.9))


def write(path, a):
    h, w, c = a.shape
    subprocess.run(['magick', '-define', 'png:exclude-chunks=date,time', '-size', f'{w}x{h}', '-depth', '8', 'rgba:-', path],
                   input=(np.clip(np.nan_to_num(a), 0, 1) * 255 + 0.5).astype(np.uint8).tobytes(), check=True)


def save(pack, name, m):
    """A picture's colour, normal, roughness and metal (glTF's green and blue) and occlusion files."""
    out = os.path.join(pack, OUT)
    H = m['H'].astype(np.float32)
    h, w = H.shape
    one = np.ones((h, w), np.float32)
    k = m['depth'] / (m['repeat'] / w)
    dx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / 2
    dy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / 2
    nx, ny = -dx * k, dy * k
    l = np.sqrt(nx * nx + ny * ny + 1)
    write(f'{out}/{name}_albedo.png', np.dstack([m['albedo'], one]))
    write(f'{out}/{name}_normal.png', np.dstack([nx / l / 2 + 0.5, ny / l / 2 + 0.5, 1 / l / 2 + 0.5, one]))
    write(f'{out}/{name}_mr.png', np.dstack([one, m['rough'], m['metal'], one]))
    ao = np.clip(m['ao'], 0, 1)
    write(f'{out}/{name}_ao.png', np.dstack([ao, ao, ao, one]))


PICTURES = {'cast': iron, 'grille': grille, 'stiles': stiles, 'band': band}
REPEAT = {'cast': 0.4, 'grille': 0.4}
SHARES = {}


# --- Shapes -------------------------------------------------------------------------------------

class Mesh:
    def __init__(self):
        self.parts = {}

    def quad(self, mat, pts, uv, out):
        """A flat four-cornered face as two triangles, wound to look along `out`."""
        p, uv = np.array(pts, float), np.array(uv, float)
        if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), out) < 0:
            p, uv = p[::-1], uv[::-1]
        n = np.cross(p[1] - p[0], p[2] - p[0]) + np.cross(p[2] - p[0], p[3] - p[0])
        n /= np.linalg.norm(n)
        idx = [0, 1, 2, 0, 2, 3]
        part = self.parts.setdefault(mat, ([], [], []))
        part[0].append(p[idx]); part[1].append(np.repeat(n[None], 6, 0)); part[2].append(uv[idx])


def atlas_uv(kind, x, z, face):
    """Where a point on a stile's face lies in the stiles' picture, read as seen from that face."""
    c0, width = COLUMNS[kind]
    x0 = X0 if kind == 'hinge' else MEET_IN
    a = (x0 + width - x) if face > 0 else (x - x0)
    h, w = ATLAS
    return ((c0 + a / TEXEL) / w, (TEXEL_TOP - z) / TEXEL / h)


def stile(mesh, kind, x0, x1, keyed):
    """An upright from the floor to just under the top edge, its top cut along the edge: four sides."""
    z0, t0, t1 = FLOOR + 0.006, TOPZ(x0), TOPZ(x1)
    for s in (-1, 1):
        k = 'meet_key' if keyed and s > 0 else kind
        pts = [(x0, s * STILE_D, z0), (x1, s * STILE_D, z0), (x1, s * STILE_D, t1), (x0, s * STILE_D, t0)]
        mesh.quad('stiles', pts, [atlas_uv(k, p[0], p[2], s) for p in pts], (0, s, 0))
    rep = REPEAT['cast']
    for x, top in ((x0, t0), (x1, t1)):
        pts = [(x, -STILE_D, z0), (x, STILE_D, z0), (x, STILE_D, top), (x, -STILE_D, top)]
        mesh.quad('cast', pts, [(p[2] / rep, p[1] / rep) for p in pts], (np.sign(x - (x0 + x1) / 2), 0, 0))


def rails(mesh):
    rep = REPEAT['cast']
    xa, xb = RAIL_X[0], RAIL_X[-1]
    z0, z1 = BOTTOM_TOP - BOTTOM_H, BOTTOM_TOP
    for s in (-1, 1):
        pts = [(xa, s * RAIL_D, z0), (xb, s * RAIL_D, z0), (xb, s * RAIL_D, z1), (xa, s * RAIL_D, z1)]
        mesh.quad('cast', pts, [(p[0] / rep, -p[2] / rep) for p in pts], (0, s, 0))
    pts = [(xa, -RAIL_D, z1), (xb, -RAIL_D, z1), (xb, RAIL_D, z1), (xa, RAIL_D, z1)]
    mesh.quad('cast', pts, [(p[0] / rep, p[1] / rep) for p in pts], (0, 0, 1))
    # The arched top rail in straight pieces: both faces and its underside.
    for i in range(SEGMENTS):
        xa, xb = RAIL_X[i], RAIL_X[i + 1]
        ta, tb = RAIL_TOP[i], RAIL_TOP[i + 1]
        for s in (-1, 1):
            pts = [(xa, s * RAIL_D, ta - TOP_H), (xb, s * RAIL_D, tb - TOP_H), (xb, s * RAIL_D, tb), (xa, s * RAIL_D, ta)]
            mesh.quad('cast', pts, [(p[0] / rep, -p[2] / rep) for p in pts], (0, s, 0))
        pts = [(xa, -RAIL_D, ta - TOP_H), (xb, -RAIL_D, tb - TOP_H), (xb, RAIL_D, tb - TOP_H), (xa, RAIL_D, ta - TOP_H)]
        mesh.quad('cast', pts, [(p[0] / rep, p[1] / rep) for p in pts], (0, 0, -1))


def bars(mesh):
    """Square bars from 3 cm inside the bottom rail to 3 cm inside the top rail's straight pieces."""
    rep = REPEAT['grille']
    for x in BAR_X:
        z0 = BOTTOM_TOP - 0.03
        z1 = np.interp(x, RAIL_X, RAIL_TOP) - TOP_H + 0.03
        corners = [(x + BAR, BAR), (x - BAR, BAR), (x - BAR, -BAR), (x + BAR, -BAR)]
        for k in range(4):
            (ax, ay), (bx, by) = corners[k], corners[(k + 1) % 4]
            pts = [(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)]
            around = k * 2 * BAR
            uv = [(z0 / rep, around / rep), (z0 / rep, (around + 2 * BAR) / rep), (z1 / rep, (around + 2 * BAR) / rep), (z1 / rep, around / rep)]
            mesh.quad('grille', pts, uv, ((ax + bx) / 2 - x, (ay + by) / 2, 0))


def bands(mesh):
    """Flat bands the bars pass through, their ends set into the stiles."""
    h, w = BAND_PIC
    r0, r1 = BAND_FACE
    v = lambda row: row / h
    for z in BANDS:
        za, zb = z - BAND_Z, z + BAND_Z
        for s in (-1, 1):
            pts = [(BAND_X0, s * BAND_Y, za), (BAND_X1, s * BAND_Y, za), (BAND_X1, s * BAND_Y, zb), (BAND_X0, s * BAND_Y, zb)]
            mesh.quad('band', pts, [(0, v(r1)), (1, v(r1)), (1, v(r0)), (0, v(r0))], (0, s, 0))
        for zz, rows, out in ((zb, (0, r0), 1), (za, (r1, h), -1)):
            pts = [(BAND_X0, -BAND_Y, zz), (BAND_X1, -BAND_Y, zz), (BAND_X1, BAND_Y, zz), (BAND_X0, BAND_Y, zz)]
            mesh.quad('band', pts, [(0, v(rows[0])), (1, v(rows[0])), (1, v(rows[1])), (0, v(rows[1]))], (0, 0, out))


def build():
    mesh = Mesh()
    stile(mesh, 'hinge', X0, HINGE_IN, False)
    stile(mesh, 'meet', MEET_IN, X1, True)
    rails(mesh)
    bars(mesh)
    bands(mesh)
    return mesh


# --- glTF and the manifest --------------------------------------------------------------------

def write_gltf(path, mesh):
    name = os.path.splitext(os.path.basename(path))[0]
    chunks, views, acc, prims, materials, images = [], [], [], [], [], []
    offset = 0
    def add(data, **a):
        nonlocal offset
        b = data.tobytes()
        chunks.append(b + b'\0' * (-len(b) % 4))
        views.append({'buffer': 0, 'byteOffset': offset, 'byteLength': len(b)})
        offset += len(chunks[-1])
        acc.append({'bufferView': len(views) - 1, **a})
        return len(acc) - 1
    def image(uri):
        if uri not in images:
            images.append(uri)
        return images.index(uri)
    tris = 0
    for mat, (vs, ns, uvs) in mesh.parts.items():
        v, n, uv = np.concatenate(vs), np.concatenate(ns), np.concatenate(uvs)
        pos = (v[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        nor = (n[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        nor /= np.linalg.norm(nor, axis=1, keepdims=True) + 1e-12
        uv = uv.astype(np.float32)
        f = np.arange(len(v), dtype=np.uint32)
        tris += len(v) // 3
        attributes = {
            'POSITION': add(pos, componentType=5126, count=len(v), type='VEC3', min=pos.min(0).tolist(), max=pos.max(0).tolist()),
            'NORMAL': add(nor, componentType=5126, count=len(v), type='VEC3'),
            'TEXCOORD_0': add(uv, componentType=5126, count=len(v), type='VEC2'),
        }
        indices = add(f, componentType=5125, count=int(f.size), type='SCALAR')
        pic, colour = SHARES.get(mat, (mat, None))
        m = {'name': mat, 'pbrMetallicRoughness': {
            'baseColorTexture': {'index': image(f'{pic}_albedo.png')},
            'metallicRoughnessTexture': {'index': image(f'{pic}_mr.png')},
            'metallicFactor': 1.0, 'roughnessFactor': 1.0},
            'normalTexture': {'index': image(f'{pic}_normal.png')},
            'occlusionTexture': {'index': image(f'{pic}_ao.png')}}
        if colour:
            m['pbrMetallicRoughness']['baseColorFactor'] = colour
        prims.append({'attributes': attributes, 'indices': indices, 'material': len(materials)})
        materials.append(m)
    doc = {'asset': {'version': '2.0', 'generator': TOOL},
           'scenes': [{'nodes': [0]}], 'scene': 0, 'nodes': [{'mesh': 0}],
           'meshes': [{'primitives': prims}], 'materials': materials,
           'textures': [{'source': i} for i in range(len(images))],
           'images': [{'uri': u} for u in images],
           'buffers': [{'uri': f'{name}.bin', 'byteLength': offset}],
           'bufferViews': views, 'accessors': acc}
    open(os.path.join(os.path.dirname(path), f'{name}.bin'), 'wb').write(b''.join(chunks))
    open(path, 'w').write(json.dumps(doc, indent=1))
    quantise.quantise(path)  # the pack keeps every model quantised
    lean_pictures.lean(path)  # flat pictures as factors, occlusion in the metal-rough picture's red
    return tris


def manifest(pack):
    """The leaf's [[model]] table, in place of this script's earlier one (its fingerprint kept), else before the first variant table."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    old = re.search(r'\[\[model\]\]\nid = "' + LEAF + r'"\n.*?\n(?=\[\[(?!model\.lod))', t, flags=re.S)
    print_ = re.search(r'fingerprint = "[^"]*"\n', old.group(0)) if old else None
    add = f'''[[model]]
id = "{LEAF}"
{print_.group(0) if print_ else ''}author = "Generated by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

[[model.lod]]
file = "{OUT}/{LEAF}.gltf"

'''
    if old:
        t = t[:old.start()] + add + t[old.end():]
    else:
        at = t.find('\n[[variant')
        t = t[:at + 1] + add + t[at + 1:] if at >= 0 else t.rstrip() + '\n\n' + add
    open(path, 'w').write(t)


if __name__ == '__main__':
    pack = sys.argv[1]
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    for k, (name, paint) in enumerate(PICTURES.items()):
        save(pack, name, paint(np.random.default_rng(281 + k)))
    print(LEAF, 'barred leaf', write_gltf(os.path.join(pack, OUT, f'{LEAF}.gltf'), build()), 'triangles')
    manifest(pack)
