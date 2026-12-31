# The game's wooden dungeon stairs (graphics object 0x010000D1, a flight of twelve steps 3.3 m wide and 3 m high, laid
# over a room's ramp in 141 dungeons) built anew: each step a thick timber tread with a rounded, worn nose over a
# recessed riser board, its ends shod in riveted iron plates. The treads stand at retail's heights with retail's
# depth; the ramp under them still carries the player. Twenty triangles a step: the rounding, joints, grain, nails,
# rivets and the iron's raised rim are in the pictures, whose colours are carried onto the game's own (measured from
# its picture 0x05002682). Pictures are drawn from code, so no retail vertex or pixel is kept.
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
# wooden_stairs.py <pack folder>
import os, re, sys
import numpy as np
from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import wooden_doors as D

TOOL = 'wooden_stairs.py'
OUT = 'wooden_stairs'
ID = '0x010000D1'

# --- Measurements (metres; x across, y up the flight, z up) --------------------------------------

STEPS = 12
GOING, RISE = 0.27, 0.246        # each tread's depth and each riser's height
FIRST_Y, SECOND_Y = -1.6667, -1.3733   # the first and second risers
FIRST_Z = -1.206                 # the first tread's height; the flight's foot is at -1.5
HALF, WOOD = 1.6667, 1.25        # half the flight's width, and half the timber's between the irons
WALL = 1.675                     # the irons run a little into the walls
NOSE, NOSE_T = 0.032, 0.11       # the nose's reach over its riser, and its thickness
UNDER = 0.012                    # the nose's underside falls this much back to the riser
IRON = 0.040                     # the iron's front before the riser: 8 mm proud of the nose
SUNK = 0.07                      # the foot runs on below the floor
HEAD = (1.692, 1.4775)           # the last tread falls to the landing, 2 cm below it, and closes on its edge


def riser(k):
    return FIRST_Y if k == 0 else SECOND_Y + (k - 1) * GOING


def height(k):
    return FIRST_Z + k * RISE


# --- Pictures ---------------------------------------------------------------------------------

# The timber's picture: BANDS steps one over another, each unrolled from its tread's back down over the nose and
# under it to the riser's foot; the iron's: PLATES plates side by side, each from the tread's back down its front.
BANDS, PLATES = 3, 2
TOP = GOING + NOSE
SLOPE = float(np.hypot(NOSE, UNDER))
RISER = 0.19                     # the first riser is taller than the rest and shows this much
S_NOSE, S_UNDER, S_RISER = TOP, TOP + NOSE_T, TOP + NOSE_T + SLOPE
BAND = S_RISER + RISER
I_TOP, I_FRONT = GOING + IRON, 0.32
PLATE_W, PLATE_L = WALL - WOOD, I_TOP + I_FRONT
JOINT = 0.135                    # the tread's back board ends here, and the nose timber begins

# Retail's colours (sRGB): the lit upper half of a step and its shaded lower half at D.Q, the irons' middle, and the
# light line along an iron's inner edge.
UPPER = [[0.259, 0.157, 0.02], [0.322, 0.211, 0.045], [0.482, 0.302, 0.11], [0.58, 0.396, 0.192], [0.612, 0.427, 0.224]]
LOWER = [[0.078, 0.047, 0.008], [0.094, 0.063, 0.012], [0.161, 0.094, 0.024], [0.28, 0.175, 0.075], [0.345, 0.22, 0.105]]
IRON_COLOUR = np.array([0.135, 0.162, 0.172])
RIM = np.array([0.23, 0.30, 0.31])
RUST = np.array([0.27, 0.14, 0.06])


def carried(col, mask, target, k=1.0):
    """The picture's colour under `mask` carried channel by channel onto the game's at D.Q, `k` times as bright."""
    t = np.array(target) * k
    out = col.copy()
    for c in range(3):
        out[..., c][mask] = D.knots(np.percentile(col[..., c][mask], D.Q), t[:, c])(col[..., c][mask])
    return np.clip(out, 0, 1)


def save(pack, name, albedo, H, texel, lean, rough, metal, ao):
    """A picture's files; `H` in metres, `texel` its (down, across) metres, `lean` the slope of a rounded edge added to
    the picture's own, positive leaning up the picture."""
    out = os.path.join(pack, OUT)
    dy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / 2 / texel[0]
    dx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / 2 / texel[1]
    nx, ny = -dx, dy + lean
    l = np.sqrt(nx * nx + ny * ny + 1)
    one = np.ones_like(H)
    F.write(f'{out}/{name}_albedo.png', np.dstack([np.clip(albedo, 0, 1), one]))
    F.write(f'{out}/{name}_normal.png', np.dstack([nx / l / 2 + 0.5, ny / l / 2 + 0.5, 1 / l / 2 + 0.5, one]))
    F.write(f'{out}/{name}_mr.png', np.dstack([one, np.clip(rough, 0, 1), np.clip(metal, 0, 1), one]))
    ao = np.clip(ao, 0, 1)
    F.write(f'{out}/{name}_ao.png', np.dstack([ao, ao, ao, one]))


def rounded(s, edge, back, front):
    """The slope of an edge rounded over `back` before it and `front` after it, where a face turns a right angle:
    leaning down the picture before the edge and up it after."""
    before = np.clip((s - (edge - back)) / back, 0, 1) * (s < edge)
    after = np.clip(((edge + front) - s) / front, 0, 1) * (s >= edge)
    return np.tan(np.radians(48) * after) - np.tan(np.radians(48) * before)


def nail(col, H, rough, metal, ao, x, s, at, r):
    """A square-headed iron nail driven into the timber, a dark ring round it."""
    d = np.maximum(np.abs(x - at[0]), np.abs(s - at[1]))
    round_ = np.hypot(x - at[0], s - at[1])
    head = d < r
    halo = np.exp(-np.clip(round_ - r, 0, None) / 0.008)
    col *= (1 - 0.45 * halo * ~head)[..., None]
    col[head] = np.array([0.13, 0.135, 0.13]) * (0.8 + 0.5 * (1 - d[head] / r))[..., None]
    H[head] = -0.0006
    rough[head], metal[head] = 0.5, 0.45
    ao *= 1 - 0.3 * halo * ~head


def step(rng, h, w):
    """One step's timber, u across the flight and s down from its tread's back: a back board, the nose timber whose
    grain runs on over its rounded edge, the nose's underside, and the riser."""
    edges = np.array([0.0, JOINT, S_UNDER, S_RISER, BAND])
    col, H, rough, ao, _, _ = D.timber(rng, w, h, BAND, edges, D.WOOD, 0.3, stains=0.35)
    col, H, rough, ao = (np.array(a.swapaxes(0, 1)) for a in (col, H, rough, ao))
    s = np.repeat((np.arange(h) + 0.5)[:, None] / h * BAND, w, 1)
    x = np.repeat((np.arange(w) + 0.5)[None] / w * 2 * WOOD - WOOD, h, 0)
    H = H * 0.0035
    top, nose = s < S_NOSE, (s >= S_NOSE) & (s < S_UNDER)
    under, board = (s >= S_UNDER) & (s < S_RISER), s >= S_RISER
    # The nose as bright as retail's lit half, the riser as its shaded half, the tread between, paler where feet fall.
    col = carried(col, top, LOWER, 1.25)
    col = carried(col, nose, UPPER, 1.05)
    col = carried(col, under, LOWER, 0.6)
    col = carried(col, board, LOWER, 1.45)
    drift = D.noise(rng, (h, w), 2.6, 2, 14)
    path = np.exp(-(x / 0.62) ** 2) * F.smooth((s - 0.02) / 0.2) * top
    path = np.clip(path * (0.85 + 0.25 * drift), 0, 1)
    pale = np.array([0.47, 0.33, 0.17])
    fine = 0.75 + 0.5 * (H - H.min()) / (np.ptp(H) + 1e-9)
    col = col + (pale * fine[..., None] - col) * (0.42 * path)[..., None]
    rough = np.where(top | nose, 0.8, 0.86) + 0.04 * drift - 0.22 * path
    # The nose's edge rounded, rounder and paler where it is worn, nicked here and there; its foot eased.
    worn = np.clip(np.exp(-(x / 0.75) ** 2) + 0.25 * D.noise(rng, (1, w), 2.0, 2, 40), 0, 1.3)
    r = 0.022 + 0.014 * worn
    lean = rounded(s, S_NOSE, r, r * 1.15)
    foot = np.clip((s - (S_UNDER - 0.04)) / 0.04, 0, 1) * nose
    lean = lean - np.tan(np.radians(50) * foot)
    near = np.exp(-((s - S_NOSE) / (0.55 * r)) ** 2)
    col = col + (np.array([0.62, 0.46, 0.25]) * fine[..., None] - col) * (0.5 * near * np.clip(worn, 0.25, 1))[..., None]
    rough = rough - 0.12 * near
    for _ in range(5):
        cx, wd, dp = rng.uniform(-1.15, 1.15), rng.uniform(0.02, 0.07), rng.uniform(0.006, 0.012)
        nick = np.exp(-((x - cx) / wd) ** 2 - ((s - S_NOSE - 0.002) / dp) ** 2)
        H -= 0.002 * nick
        col *= (1 - 0.1 * nick)[..., None]
    # Shade: the tread's back corner, the riser under the nose and down to its foot, and beside the irons.
    corner = 1 - 0.55 * np.exp(-s / 0.035) * top
    lip = 1 - 0.7 * np.exp(-np.clip(s - S_RISER, 0, None) / 0.035) * board
    base = 1 - 0.35 * F.smooth((s - (S_RISER + 0.09)) / 0.05) * board
    roll = 1 - 0.55 * F.smooth((s - (S_NOSE + 0.03)) / 0.075) * nose
    ends = 1 - 0.55 * np.exp(-(WOOD - np.abs(x)) / 0.05)
    shade = corner * lip * base * ends
    col = col * (0.35 + 0.65 * shade)[..., None] * roll[..., None]
    ao = np.clip(ao, 0.5, 1) * shade * np.where(under, 0.45, 1)
    metal = np.zeros((h, w))
    for at in ((-1.13, 0.235), (1.13, 0.235), (-1.13, 0.07), (1.13, 0.07)):
        at = (at[0] + rng.uniform(-0.02, 0.02), at[1] + rng.uniform(-0.008, 0.008))
        nail(col, H, rough, metal, ao, x, s, at, 0.0065)
    return col, H, lean, rough, metal, ao


def timber(rng):
    n = 1024
    cuts = np.linspace(0, n, BANDS + 1).round().astype(int)
    parts = [step(rng, b - a, n) for a, b in zip(cuts, cuts[1:])]
    col, H, lean, rough, metal, ao = (np.concatenate(p) for p in zip(*parts))
    return dict(albedo=col, H=H, lean=lean, texel=(BAND * BANDS / n, 2 * WOOD / n), rough=rough, metal=metal, ao=ao)


def plate(rng, n):
    """One iron shoe, u from its inner edge to the wall and s down from the tread's back: hammered iron with a raised
    rim along the timber, folded over the step's edge, a rivet on its top and one on its front."""
    s = np.repeat((np.arange(n) + 0.5)[:, None] / n * PLATE_L, n, 1)
    x = np.repeat((np.arange(n) + 0.5)[None] / n * PLATE_W, n, 0)
    dents = D.noise(rng, (n, n), 3.0, 4, 16)
    pits = np.clip(D.noise(rng, (n, n), 1.2, 40, 200) - 2.2, 0, 1.5)
    blot = D.noise(rng, (n, n), 3.2, 1, 6)
    fine = D.noise(rng, (n, n), 0.8, 40, 256)
    H = 0.0005 * dents - 0.0004 * pits + 0.00004 * fine
    col = IRON_COLOUR * (1 + 0.09 * blot + 0.05 * dents + 0.05 * fine - 0.15 * pits)[..., None]
    wear = np.zeros((n, n))
    # The rim, 26 mm wide and 4 mm proud, its edges bright.
    rim = F.smooth((0.030 - x) / 0.007)
    H += 0.004 * rim
    wear = np.maximum(wear, 0.8 * np.exp(-((x - 0.022) / 0.004) ** 2))
    wear = np.maximum(wear, 0.9 * np.exp(-(x / 0.005) ** 2))
    col = col + (RIM - col) * (0.55 * rim)[..., None]
    hollow = 1 - 0.5 * np.exp(-np.clip(x - 0.031, 0, None) / 0.009) * (x > 0.03)
    # The fold, worn bright along its edge.
    lean = rounded(s, I_TOP, 0.009, 0.010)
    fold = np.exp(-((s - I_TOP) / 0.006) ** 2)
    wear = np.maximum(wear, fold * np.clip(0.75 + 0.3 * D.noise(rng, (n, n), 2.0, 3, 40), 0, 1))
    rust = F.smooth(D.noise(rng, (n, n), 2.4, 3, 40) * 0.5 - 0.55) * 0.3
    for sc in (0.155, I_TOP + 0.125):
        cx = 0.2 + rng.uniform(-0.006, 0.006)
        d = np.hypot(x - cx, s - sc)
        r = 0.026
        H += 0.012 * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1))
        ring = np.exp(-((d - r - 0.002) / 0.004) ** 2)
        hollow *= 1 - 0.65 * ring
        wear = np.maximum(wear, 0.8 * F.smooth((0.75 * r - np.hypot(x - cx, s - sc + 0.006)) / (0.7 * r)))
        below = s - sc
        run = (below > 0) * np.exp(-below / 0.07) * np.exp(-((x - cx) / 0.016) ** 2) * (d > r * 0.9)
        rust = np.maximum(rust, np.clip(0.8 * ring + 0.8 * run, 0, 1) * (0.55 + 0.35 * dents.clip(-1, 1)))
    rust = np.clip(rust, 0, 0.85) * (1 - wear)
    col = col + (np.array([0.42, 0.47, 0.48]) - col) * (0.55 * wear)[..., None]
    col = col + (RUST * (0.8 + 0.3 * dents.clip(-1, 1))[..., None] - col) * rust[..., None]
    shade = (1 - 0.55 * np.exp(-s / 0.03)) * (1 - 0.5 * np.exp(-(HALF - WOOD - x).clip(0) / 0.03)) * hollow
    col = col * (0.4 + 0.6 * shade)[..., None]
    rough = 0.44 + 0.04 * dents + 0.1 * pits - 0.12 * wear + 0.35 * rust
    return col, H, lean, rough, D.SATIN[0] * (1 - rust), shade


def iron(rng):
    n = 512
    parts = [plate(rng, n) for _ in range(PLATES)]
    col, H, lean, rough, metal, ao = (np.concatenate(p, 1) for p in zip(*parts))
    return dict(albedo=col, H=H, lean=lean, texel=(PLATE_L / n, PLATE_W / n), rough=rough, metal=metal, ao=ao)


PICTURES = {'timber': timber, 'iron': iron}
MATERIALS = {'timber': dict(picture='timber', repeat=None), 'iron': dict(picture='iron', repeat=None)}
# Which of the timber's bands each step wears and whether it is turned end for end, and which plate each end wears:
# no step is the same as the two below it.
WEARS = [(0, 1), (1, 1), (2, -1), (0, -1), (1, -1), (2, 1)]


# --- The stairs -------------------------------------------------------------------------------

def stairs():
    mesh = F.Mesh()
    for k in range(STEPS):
        y, z = riser(k), height(k)
        foot = -1.5 - SUNK if k == 0 else z - RISE
        yb, zb = (riser(k + 1), z) if k < STEPS - 1 else HEAD
        yn, yf = y - NOSE, y - IRON
        band, turn = WEARS[k % len(WEARS)]
        up = np.array([0, yn - yb, z - zb])
        up = np.cross([1.0, 0, 0], -up)
        up /= np.linalg.norm(up)

        def uv(x, s, band=band, turn=turn):
            return (turn * x / (2 * WOOD) + 0.5, (band + 0.003 + 0.994 * s / BAND) / BANDS)

        def strip(a, b, out):
            (ya, za, sa), (yc, zc, sc) = a, b
            mesh.face('timber', [(-WOOD, ya, za), (WOOD, ya, za), (WOOD, yc, zc), (-WOOD, yc, zc)], np.array(out, float),
                      [uv(-WOOD, sa), uv(WOOD, sa), uv(WOOD, sc), uv(-WOOD, sc)])
        rest = z - NOSE_T - UNDER
        strip((yb, zb, 0.0), (yn, z, S_NOSE), up)
        strip((yn, z, S_NOSE), (yn, z - NOSE_T, S_UNDER), (0, -1, 0))
        strip((yn, z - NOSE_T, S_UNDER), (y, rest, S_RISER), (0, -UNDER, -NOSE))
        strip((y, rest, S_RISER), (y, foot, min(S_RISER + rest - foot, BAND)), (0, -1, 0))
        for side in (-1, 1):
            p = (k + (side > 0) + k // 4) % PLATES

            def iv(d, s, p=p):
                return ((p + 0.002 + 0.996 * d / PLATE_W) / PLATES, 0.002 + 0.996 * s / PLATE_L)
            a, b = side * WOOD, side * WALL
            s_foot = min(I_TOP + z - foot, PLATE_L)
            mesh.face('iron', [(a, yb, zb), (b, yb, zb), (b, yf, z), (a, yf, z)], up,
                      [iv(0, 0), iv(PLATE_W, 0), iv(PLATE_W, I_TOP), iv(0, I_TOP)])
            mesh.face('iron', [(a, yf, z), (b, yf, z), (b, yf, foot), (a, yf, foot)], np.array([0, -1.0, 0]),
                      [iv(0, I_TOP), iv(PLATE_W, I_TOP), iv(PLATE_W, s_foot), iv(0, s_foot)])
            # The plate's edge toward the timber, from its front back to the riser, in the rim's own iron.
            mesh.face('iron', [(a, yf, z), (a, y, z), (a, y, foot), (a, yf, foot)], np.array([-side, 0.0, 0]),
                      [iv(0.004, I_TOP), iv(0.026, I_TOP), iv(0.026, s_foot), iv(0.004, s_foot)])
    return mesh


def manifest(pack):
    """The stairs' [[model]] before the first variant table, in place of this script's earlier one; a fingerprint
    already given is kept (pyreal-art fingerprint writes it)."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    m = re.search(r'\[\[model\]\]\nid = "' + ID + r'"\n(fingerprint = "[^"]*"\n)?', t)
    mark = m.group(1) or '' if m else ''
    t = re.sub(r'\[\[model\]\]\nid = "' + ID + r'"\n.*?\n(?=\[\[(?!model\.lod))', '', t, flags=re.S)
    add = f'''[[model]]
id = "{ID}"
{mark}author = "Generated by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

[[model.lod]]
file = "{OUT}/{ID}.gltf"

'''
    at = t.find('\n[[variant')
    open(path, 'w').write(t[:at + 1] + add + t[at + 1:])


if __name__ == '__main__':
    pack = sys.argv[1]
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    F.TOOL, F.OUT, F.MATERIALS = TOOL, OUT, MATERIALS
    if '--no-pictures' not in sys.argv:
        for i, (name, paint) in enumerate(PICTURES.items()):
            save(pack, name, **paint(np.random.default_rng(2682 + i)))
    print(F.write_gltf(os.path.join(pack, OUT, f'{ID}.gltf'), stairs(), weld=True), 'triangles')
    manifest(pack)
