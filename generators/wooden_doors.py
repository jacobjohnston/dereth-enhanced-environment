# The game's plank doors with iron fittings built anew, part by part, so each leaf still swings on retail's hinge,
# all in one wood, one forged strap hinge and one ring knocker: the dungeon double door (setup 0x0200024F, leaf
# 0x0100097C drawn twice, and its frame 0x0100097D, which the barred prison door 0x02000281 shares), the Aluvian
# house doors (0x0200027C and 0x02000311, leaf 0x01000A46; 0x020019FF, leaf 0x010044B5 and its handle 0x010044B6
# on each face) and the Arwic gate (0x02000422, leaf 0x01001192 drawn twice). Each leaf is a slab of weathered
# painted oak boards in retail's outline and size, with strap hinges where retail's are, a kick band and the
# knocker on both faces; the frame is a stone arch with its voussoirs and walling painted, a proud keystone and a
# timber beam across the top. Each door stays under its LIMITS: joints, nails, grain and carving are in the
# pictures, whose colours are carried onto the game's own (board middles and ends, iron and stone, measured from
# its pictures). Shapes are drawn from measurements and pictures from code, so no retail vertex or pixel is kept;
# the strap hinge is cut from the developer's generated picture (wooden_doors/hinge.webp).
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
# wooden_doors.py <pack folder>
import os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import weathering as Wx
import aged_furniture as A

TOOL = 'wooden_doors.py'
OUT = 'doors'
FRAME, KNOB = '0x0100097D', '0x010044B6'

# The dungeon leaf in its own space: x from the hinge edge (-HX) to the meeting edge (+HX), its foot at Z0; its
# top follows the frame's arch, ARCH_TO_LEAF higher in the leaf's space than in the frame's. The strap hinge is
# drawn from a hinge edge at -HX and moved to each leaf's.
HX, Z0 = 0.833, -1.367
ARCH_TO_LEAF = 2.58 - 1.367
# The frame: the arch springs at +-SX and BOT, the beam runs from CORNICE to TOP.
SX, BOT, TOP = 1.666, -0.415, 0.415
# Measured points of retail's arch (half width from the middle, height).
ARCH_POINTS = [(1.666, -0.415), (0.958, -0.001), (0.0, 0.149)]
APEX = -0.06         # the arch's slope at its middle, a shallow point

IRON = 0.009         # strap and band thickness; they sink 2 mm into the wood they lie on
SINK = 0.002
GAP = 0.008          # the leaf's top below the arch's soffit
# The strap hinge is the developer's generated picture (wooden_doors/hinge.webp): a pierced, studded disc with a
# rosette boss, two horns, a railed bar with three collars and a fleur-de-lis point, from a knuckle at the edge.
# It is laid as a cut-out card along retail's strap, its point HINGE_TIP from the hinge edge, and the knuckle
# squeezed to the cross plate's height. Its pixels: the knuckle's outer edge, the bar's middle row, the point.
HINGE_PICTURE = os.path.join(HERE, 'wooden_doors', 'hinge.webp')
PIC_EDGE, PIC_MID, PIC_TIP, PIC_KNUCKLE = 1954, 852, 101, 598
HINGE_TIP = 1.1
CROSS = (0.106, 0.25)            # the knuckle's width from the edge and its body's half height, caps beyond it
SQUEEZED = 0.109                 # the picture squeezed to the knuckle's height nearer the edge than this
KNUCKLE = 0.27                   # the knuckle's half height with its caps
LIFT = 0.004                     # the card above the wood
PLATE = 0.008                    # the disc's plate above the wood; the bar's 2 mm lower
BAR = [(0.38, 0.045), (0.56, 0.045), (0.56, 0.07), (0.832, 0.07), (0.836, 0.044), (0.875, 0.044)]   # its top edge
BOSS_R = 0.104                   # the disc's raised boss
COLLARS = (0.403, 0.608, 0.851)  # the bar's collars from the hinge edge
DISC = (0.209, 0.002, 0.195)     # the disc's middle from the hinge edge and bar, and its plate's radius
FACE_LIMIT = 750                 # the most triangles one face's iron may have near (the developer's)
STRAP_BOX = (-HX - 0.012, -HX + HINGE_TIP + 0.012, 0.29)   # the strap picture's span along it and half height
BOSS = -HX + 0.207               # the disc's middle
RIVETS = ()
KICK = (0.03, 0.19)              # the kick band's foot and top above the leaf's foot
ROSETTE, RING_R, RING_T = 0.1, 0.13, 0.02
FACE = 0.245         # the frame's faces
CORNICE = 0.33       # the beam's underside
RING = 0.2           # the voussoirs' depth from the soffit, painted
VOUSSOIRS = 5        # a side's stones between the springing and the keystone
KEY = 0.1            # half the keystone's length along the soffit
COURSE, STONE_LEN = 0.165, 0.45   # the walling over the arch


# --- The game's colours -------------------------------------------------------------------------

# Measured from the game's pictures (sRGB). The boards: 0x05000D25's middle rows, a little darker, and its top
# and foot rows, where the picture darkens each board to its ends. The iron: the brightness of its straps and
# ring at Q. The frame's stone: 0x05002A96's channels at Q. Its beam: 0x05002A95's top rows, middle and ends.
Q = [2, 10, 50, 90, 98]
WOOD = ((0.31, 0.215, 0.098), (0.13, 0.085, 0.03))
# Each leaf's boards carried onto its own retail picture's wood at Q (its iron left out), per channel: 0x05000D25,
# which the dungeon door, the Aluvian house doors and the Arwic gate draw, and 0x05002F96, the big house door's.
WOODQ = {'0x05000D25': [[0.098, 0.063, 0.031], [0.129, 0.098, 0.031], [0.259, 0.161, 0.063], [0.353, 0.259, 0.129], [0.388, 0.29, 0.129]],
         '0x05002F96': [[0.114, 0.063, 0.031], [0.161, 0.094, 0.031], [0.278, 0.165, 0.082], [0.388, 0.255, 0.149], [0.42, 0.286, 0.192]]}
KNOT = (0.012, 0.03)     # a knot's half width across the grain and half length along it
STAINS = 0.2       # water marks, water runs and dirt on the boards, a fifth of their first strength (the developer's)
BEAM = ((0.17, 0.095, 0.03), (0.075, 0.04, 0.015))
IRONQ = [0.01, 0.021, 0.086, 0.171, 0.238]
IRON_HUE = np.array([0.96, 1.065, 0.963])   # the knocker's iron colour over its grey
SATIN = (0.45, 0.4)      # the hinges' and knockers' metal and middle roughness: semi-glossy black iron
STONEQ = [[0.031, 0.03, 0.02], [0.035, 0.035, 0.025], [0.094, 0.1, 0.07], [0.21, 0.195, 0.145], [0.3, 0.285, 0.215]]


def knots(src, dst):
    """A rising map through (src, dst) knots, carried on past the ends at the end segments' slopes."""
    src = np.maximum.accumulate(np.asarray(src, float) + np.arange(len(src)) * 1e-6)
    dst = np.asarray(dst, float)
    lo = (dst[1] - dst[0]) / (src[1] - src[0])
    hi = (dst[-1] - dst[-2]) / (src[-1] - src[-2])
    return lambda x: np.where(x < src[0], dst[0] + (x - src[0]) * lo,
                              np.where(x > src[-1], dst[-1] + (x - src[-1]) * hi, np.interp(x, src, dst)))


def matched(m, target):
    """The picture's colour carried channel by channel onto the game's texels at Q."""
    a, t = m['albedo'], np.array(target)
    out = np.empty_like(a)
    for c in range(3):
        out[..., c] = knots(np.percentile(a[..., c], Q), t[:, c])(a[..., c])
    m['albedo'] = np.clip(out, 0, 1)
    return m


def satin(m, shine=None):
    """Semi-glossy metal: SATIN's metal, its roughness about SATIN's, or matte in the hollows and smooth where `shine` is high."""
    r = m['rough']
    r = SATIN[1] + 0.4 * (r - r.mean()) if shine is None else SATIN[1] + 0.15 - 0.35 * shine
    m.update(metal=np.full(r.shape, SATIN[0]), rough=np.clip(r, 0.22, 0.56))
    return m


def bright(m, target):
    """The picture's brightness carried onto the game's at Q, its hue kept."""
    a = m['albedo']
    lum = a.mean(-1)
    to = knots(np.percentile(lum, Q), target)(lum)
    m['albedo'] = np.clip(a * (np.maximum(to, 0) / np.maximum(lum, 1e-4))[..., None], 0, 1)
    return m


# --- Pictures ---------------------------------------------------------------------------------

def noise(rng, shape, beta, lo, hi):
    """forges' noise for a picture that isn't square: its bands in cycles across the longer side."""
    h, w = shape
    n = max(h, w)
    fy, fx = np.meshgrid(np.fft.fftfreq(h) * n, np.fft.fftfreq(w) * n, indexing='ij')
    r = np.hypot(fy, fx)
    amp = np.where((r >= max(lo, 1)) & (r <= hi), 1 / np.maximum(r, 1) ** (beta / 2), 0)
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal(shape)) * amp).real
    return ((a - a.mean()) / (a.std() + 1e-9)).astype(np.float32)


def drawn(a, k, axis):
    """`a` drawn out along one axis over k pixels, wrapping."""
    n = a.shape[axis]
    ker = np.zeros(n)
    ker[:k] = 1 / k
    ker = np.roll(ker, -(k // 2))
    shape = [-1 if i == axis else 1 for i in range(a.ndim)]
    return np.fft.ifft(np.fft.fft(a, axis=axis) * np.fft.fft(ker).reshape(shape), axis=axis).real


def grid(h, w):
    """Each pixel's (v, u), 0 to 1 down and across."""
    v, u = np.mgrid[0:h, 0:w].astype(np.float64)
    return (v + 0.5) / h, (u + 0.5) / w


def timber(rng, n, m, across, edges, wood, ends_k=0.36, v=None, stains=1.0):
    """Weathered timber, its grain down axis 0 (n pixels) and boards across axis 1 (m pixels over `across` m, split
    at `edges`): each board the game's middle colour darkening to its ends, its soft early wood worn away between
    raised late-wood lines, water stains run down from its top, checks along the grain (most at its ends), worn
    ragged joints, each board its own tone, greyed unevenly; `v`, when given, each pixel's place from the boards' top
    (0) to their foot (1), and `stains` the water stains' strength. Returns colour, height, roughness, occlusion, and each pixel's x (m) and v (0 to 1)."""
    vg, u = grid(n, m)
    v = vg if v is None else v
    x = u * across
    nb = len(edges) - 1
    k = np.clip(np.searchsorted(edges, x, 'right') - 1, 0, nb - 1)
    bw = np.diff(edges)[k]
    t = (x - edges[k]) / bw
    gap = np.minimum(t, 1 - t) * bw
    rings = (rng.uniform(26, 36, nb) * np.diff(edges))[k]
    phase = rng.uniform(0, 1, nb)[k]
    bow = rng.uniform(-1.5, 1.5, nb)[k]
    wander = noise(rng, (n, m), 3.4, 1, 4) * 0.25 + noise(rng, (n, m), 2.2, 4, 30) * 0.05
    line = np.abs(np.sin((t * rings + phase + bow * (v - 0.5) ** 2 + wander) * np.pi))
    late = F.smooth((0.45 - line) / 0.45)
    streak = drawn(noise(rng, (n, m), 1.0, 6, 300), 140, 0)
    streak = (streak - streak.mean()) / (streak.std() + 1e-9)
    pores = drawn((noise(rng, (n, m), 0.3, 60, 400) > 1.6).astype(float), 9, 0)
    middle, ends = (np.array(c) for c in wood)
    along = F.smooth(np.minimum(v, 1 - v) / ends_k) ** 1.3
    tone = rng.uniform(0.82, 1.08, nb)[k]
    grey = F.smooth(drawn(noise(rng, (n, m), 2.4, 2, 20), 60, 0) * 0.6 + 0.1) * rng.uniform(0.12, 0.3, nb)[k]
    # Early wood worn hollow and dark between the late-wood lines; dirt in the hollows and along the grain.
    factor = (1 - 0.38 * late) * (0.82 + 0.18 * late) * (1 + 0.1 * streak) * (1 - 0.4 * pores)
    # Water stains run down the grain from the top, long and dark.
    stain = np.clip(drawn(noise(rng, (n, m), 1.0, 10, 300), 200, 0) * 0.8 - 0.3, 0, 1) * (0.45 + 0.55 * np.exp(-v / 0.4))
    col = (ends + (middle - ends) * along[..., None]) * (factor * tone * (1 - 0.4 * stains * stain))[..., None]
    lum = col.mean(-1, keepdims=True)
    col = col + (lum * np.array([1.0, 0.97, 0.9]) - col) * grey[..., None]
    # The weathering kept, its middles carried back to the game's.
    mid = along > 0.95
    col = col * (middle * 0.95 / col[mid].mean(0))
    H = 0.35 + 0.3 * late + 0.06 * streak - 0.25 * pores
    # Checks: thin splits along the grain, each opening toward its middle, many starting at a board's end.
    crack = np.zeros((n, m))
    for _ in range(int(14 * nb + 6)):
        kk = rng.integers(nb)
        cx = edges[kk] + rng.uniform(0.12, 0.88) * (edges[kk + 1] - edges[kk])
        ln = rng.uniform(0.04, 0.28)
        v0 = rng.choice([rng.uniform(-0.05, 0.02), rng.uniform(0.98 - ln, 1.05 - ln), rng.uniform(0.1, 0.9 - ln)], p=[0.35, 0.35, 0.3])
        rel = (v - v0) / ln
        open_ = np.clip(np.sin(np.pi * np.clip(rel, 0, 1)), 0, 1) ** 0.7
        wob = 0.004 * np.sin(v * rng.uniform(20, 60) + rng.uniform(0, 6))
        w = 0.0006 + 0.0022 * open_
        crack = np.maximum(crack, np.exp(-((x - cx - wob) / w) ** 2) * (open_ > 0.02))
    # Worn, ragged joints between boards.
    edge = 0.0025 + 0.0018 * np.clip(drawn(noise(rng, (n, m), 2.0, 4, 80), 20, 0), -1, 1.5)
    groove = F.smooth(gap / 0.014)
    joint = gap < edge
    col = col * (0.7 + 0.3 * groove)[..., None] * (1 - 0.75 * crack)[..., None]
    col = np.where(joint[..., None], ends * 0.35, col)
    H = np.where(joint, 0.0, H * (0.25 + 0.75 * groove) * (1 - 0.8 * crack))
    rough = np.clip(0.88 + 0.06 * (1 - late) + 0.04 * crack, 0, 1)
    ao = np.where(joint, 0.4, (0.72 + 0.28 * groove) * (1 - 0.4 * crack))
    return col, H, rough, ao, x, v


RUST = np.array([0.15, 0.07, 0.025])


def aged_boards(rng, leaf, col, H, ao, x, z):
    """The boards aged as the game paints its doors, with the pack's own wood weathering: each board darker along its
    edges and its own tone, a faint dried water mark or two (weathering.py's damp), shade round the hinges and
    knocker, and faint dirt in soft patches (aged_furniture.py's)."""
    n = col.shape[0]
    was = col.reshape(-1, 3).mean(0)
    xb = x - leaf.xh
    k = np.clip(np.searchsorted(leaf.edges, xb, 'right') - 1, 0, len(leaf.edges) - 2)
    gap = np.minimum(xb - leaf.edges[k], leaf.edges[k + 1] - xb)
    beside = 0.72 + 0.28 * F.smooth(gap / 0.04)
    tone = rng.uniform(0.86, 1.1, len(leaf.edges) - 1)[k]
    col = col * (beside * tone)[..., None]
    ao = ao * (0.85 + 0.15 * beside)
    # Dried water marks, where rain has stood on the boards and dried.
    zlo, zhi = leaf.floor + 0.5, float(leaf.top(leaf.xm)) - 0.4
    for _ in range(rng.integers(1, 3)):
        s = rng.uniform(0.45, 0.75)
        cx, cz = rng.uniform(leaf.xh + 0.3, leaf.xm - 0.3), rng.uniform(zlo, max(zlo, zhi))
        d = bilinear(Wx.damp(rng), ((x - cx) / s + 0.5) * Wx.N, ((cz - z) / s + 0.5) * Wx.N)
        col = col * (1 - 0.42 * STAINS * d)[..., None]
    # The wood shaded round the iron, as retail paints it: a soft halo round each hinge's outline and round the
    # knocker's plate, and a fainter one where its ring hangs and swings.
    px = (x.max() - x.min()) / n
    iron = np.zeros((n, n))
    for zc in leaf.straps:
        iron = np.maximum(iron, hinge_sample(x - leaf.xh, z - zc)[1])
    halo = np.clip(Wx.nd.gaussian_filter(iron, 0.025 / px) * 1.8, 0, 1)
    rx, rz = leaf.knock
    halo = np.maximum(halo, F.smooth((1.9 - np.hypot(x - rx, z - rz) / ROSETTE) / 0.9))
    swing = np.hypot((x - rx) / (RING_R * 1.2), (z - rz + RING_R) / (RING_R * 1.3))
    halo = np.maximum(halo, 0.55 * F.smooth((1.2 - swing) / 0.5))
    col = col * (1 - 0.38 * halo)[..., None]
    ao = ao * (1 - 0.2 * halo)
    m = A.aged(rng, dict(albedo=col, H=H, rough=np.zeros((n, n))), 0.14 * STAINS)
    # Aged, not darkened: away from the iron the boards keep the game's colour on the whole.
    col = m['albedo'] * (was / m['albedo'][halo < 0.05].mean(0))
    return col, H, ao


def boards(rng, leaf):
    """A leaf's oak boards (u across, v down from its top), laid once over each face and weathered: rust bled
    down the grain from the straps, rivets and knocker, the foot dark with damp, hand grime round the knocker and
    along the meeting edge, and scuffs low down where it is kicked."""
    n = 1024
    # Laid straight down from the leaf's highest point (as its faces take it), ageing from its own top.
    vg, u = grid(n, n)
    z = leaf.ztop - vg * (leaf.ztop - leaf.z0)
    top = leaf.top(leaf.xh + u * leaf.w)
    col, H, rough, ao, x, v = timber(rng, n, n, leaf.w, leaf.edges, WOOD, v=(top - z) / (top - leaf.z0), stains=STAINS)
    x = x + leaf.xh
    col, H, ao = aged_boards(rng, leaf, col, H, ao, x, z)
    runs = np.clip(drawn(noise(rng, (n, n), 1.0, 20, 400), 90, 0) * 0.9 - 0.15, 0, 1)
    rust = np.zeros((n, n))
    lower = [(px, pz) for px, pz in strap_outline(0.0, leaf.xh) if pz <= 0]
    lx, lz = np.array(sorted(lower)).T
    for zc in leaf.straps:
        below = zc + np.interp(x, lx, lz) - z
        rust += (x < lx.max() - 0.02) * (below > 0) * np.exp(-below / 0.26) * runs
        for rx in RIVETS + (BOSS,):
            rust += 0.7 * (below > 0) * np.exp(-((x - rx - leaf.dx) / 0.01) ** 2) * np.exp(-below / 0.45)
    rx, rz = leaf.knock
    below = rz - ROSETTE - z
    rust += (np.abs(x - rx) < ROSETTE * 0.9) * (below > 0) * np.exp(-below / 0.3) * runs
    rust = np.clip(rust, 0, 1)
    col = col * (1 - 0.6 * rust)[..., None] + RUST * (0.6 * rust)[..., None]
    lowf = drawn(noise(rng, (n, n), 2.6, 2, 30), 80, 0)
    damp = F.smooth((leaf.floor + 0.38 + 0.1 * lowf - z) / 0.32)
    mz = leaf.z0 + 0.55 * (leaf.top(leaf.xm) - leaf.z0)
    hand = np.exp(-(((x - rx) / 0.2) ** 2 + ((z - rz + 0.14) / 0.28) ** 2)) + 0.7 * np.exp(-(((x - leaf.xm) / 0.12) ** 2 + ((z - mz) / 0.45) ** 2))
    hand = hand * (0.7 + 0.3 * noise(rng, (n, n), 2.0, 4, 60))
    col = col * ((1 - 0.4 * damp) * (1 - 0.25 * hand))[..., None]
    rough = np.clip(rough + 0.05 * damp - 0.2 * hand, 0, 1)
    for _ in range(16):
        cx, cz = rng.uniform(leaf.xh + 0.05, leaf.xm - 0.05), rng.uniform(leaf.floor + 0.25, leaf.floor + 1.0)
        ang, ln = rng.uniform(-0.5, 0.5), rng.uniform(0.03, 0.12)
        d = F.segdist(x, z, (cx, cz), (cx + ln * np.cos(ang), cz + ln * np.sin(ang)))
        mark = np.exp(-(d / 0.0015) ** 2)
        col = col * (1 + 0.12 * mark)[..., None]
        H = H - 0.15 * mark
    col = matched(dict(albedo=np.clip(col, 0, 1)), WOODQ[leaf.pic])['albedo']
    knot = (KNOT[0] / (leaf.w / n), KNOT[1] / ((leaf.ztop - leaf.z0) / n), False)
    return dict(repeat=None, depth=0.006, albedo=col, H=H, wood=True, knot=knot, rough=rough, metal=np.zeros((n, n)), ao=ao)


def beam_s(X, y, z):
    """Where a point of the beam falls across its picture: metres round its section from the middle of its top,
    over its front and back along its underside."""
    fr = beam_front(X)
    y = np.abs(y)
    return np.where(z >= TOP - 1e-6, y, np.where(z <= CORNICE + 1e-6, fr + (TOP - CORNICE) + (fr - y), fr + (TOP - z)))


def beam_front(X):
    """The beam's front, coming out to a point over the keystone, as retail's hood does."""
    return 0.31 + 0.15 * (1 - np.abs(X) / SX)


BEAM_ACROSS = 0.8


def beam(rng):
    """The timber beam over the arch laid once along it (u along, v round its section): one weathered timber at
    the game's beam colours, darker to its ends, a bolt head near each end of its front with rust bled down."""
    m, n = 512, 2048
    col, H, rough, ao, s, v = timber(rng, n, m, BEAM_ACROSS, np.array([0.0, BEAM_ACROSS]), BEAM, 0.25)
    col, H, rough, ao, s, v = (a.swapaxes(0, 1) for a in (col, H, rough, ao, s, v))
    X = -SX + v * 2 * SX
    zmid = (CORNICE + TOP) / 2
    bolt = np.zeros_like(H)
    rust = np.zeros_like(H)
    for bx in (-SX + 0.09, SX - 0.09):
        sb = beam_front(bx) + (TOP - zmid)
        d = np.hypot(X - bx, s - sb) / 0.022
        bolt = np.maximum(bolt, np.where(d < 1, np.sqrt(np.clip(1 - d * d, 0, 1)), 0))
        rust += np.exp(-np.clip(d - 1, 0, None) / 1.2) * (d > 1) * (s > sb - 0.01)
    col = col * (1 - 0.4 * np.clip(rust, 0, 1))[..., None] + RUST * (0.4 * np.clip(rust, 0, 1))[..., None]
    col = np.where((bolt > 0)[..., None], np.array([0.07, 0.075, 0.07]) * (0.6 + 0.8 * bolt)[..., None], col)
    H = np.where(bolt > 0, 0.7 + 0.3 * bolt, H)
    return dict(repeat=None, depth=0.006, albedo=np.clip(col, 0, 1), H=H, wood=True, rough=np.where(bolt > 0, 0.5, rough),
                metal=np.where(bolt > 0, 0.45, 0.0), ao=ao)


def forged(rng, w, h, count):
    """Hammered black iron w by h, its dents `count` across."""
    m = F.hammered(rng, w, None, count, F.hexc('#3d433d'), F.hexc('#151815'), 0.45, 0.5, -0.2)
    m = {k: (a[:h] if isinstance(a, np.ndarray) and a.shape[:2] == (w, w) else a) for k, a in m.items()}
    return calm(F.tarnish(rng, m, '#2b3a2e', 0.35), 0.35)


def calm(m, k):
    """The picture's colour drawn k of the way from its mean: dents and tarnish quiet, so its shading carries the
    game's dark and light."""
    mean = m['albedo'].reshape(-1, 3).mean(0)
    m['albedo'] = mean + k * (m['albedo'] - mean)
    return m


def rivets(X, Z, H, at, r):
    """Domed rivet heads at the points `at`, raised in H, and the shadow round each."""
    shade = np.ones_like(H)
    for px, pz in at:
        d = np.hypot(X - px, Z - pz) / r
        H = np.maximum(H, np.where(d < 1, 0.62 + 0.36 * np.sqrt(np.clip(1 - d * d, 0, 1)), 0))
        shade = shade * (1 - 0.35 * np.exp(-((d - 1.15) / 0.25) ** 2))
    return H, shade


def blur(a, s):
    """A Gaussian blur s pixels across, the picture's edges carried on past them."""
    p = int(3 * s) + 1
    b = np.pad(a, p, mode='edge')
    fy, fx = np.fft.fftfreq(b.shape[0]), np.fft.rfftfreq(b.shape[1])
    k = np.exp(-2 * (np.pi * s) ** 2 * (fy[:, None] ** 2 + fx[None, :] ** 2))
    return np.fft.irfft2(np.fft.rfft2(b) * k, b.shape)[p:-p, p:-p]


def read_hinge():
    """The hinge picture's sRGB grey times its cover, and its cover."""
    w, h = map(int, subprocess.run(['magick', 'identify', '-format', '%w %h', HINGE_PICTURE], capture_output=True,
                                   text=True, check=True).stdout.split())
    raw = subprocess.run(['magick', HINGE_PICTURE, '-depth', '8', 'rgba:-'], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(h, w, 4).astype(np.float64) / 255
    return a[..., :3].mean(2) * a[..., 3], a[..., 3]


def bilinear(img, px, py):
    h, w = img.shape
    x0 = np.clip(np.floor(px).astype(int), 0, w - 2)
    y0 = np.clip(np.floor(py).astype(int), 0, h - 2)
    fx, fy = np.clip(px - x0, 0, 1), np.clip(py - y0, 0, 1)
    v = (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy)
         + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)
    return np.where((px < 0) | (px > w - 1) | (py < 0) | (py > h - 1), 0.0, v)


def hinge_sample(R, Z):
    """The hinge picture's grey and cover at R from the hinge edge and Z above the bar's middle (metres): turned to
    run from the edge, the knuckle (R < SQUEEZED) squeezed to KNUCKLE."""
    ga, a = HINGE_PIXELS
    s = HINGE_TIP / (PIC_EDGE - PIC_TIP)
    squeeze = PIC_KNUCKLE * s / KNUCKLE
    px = PIC_EDGE - R / s
    py = PIC_MID - np.where(R < SQUEEZED, Z * squeeze, Z) / s
    cover = bilinear(a, px, py)
    return bilinear(ga, px, py) / np.maximum(cover, 1e-6), cover


def hinge_card():
    """The card the hinge is cut from, round its picture's cover (R, Z from the hinge edge and bar), a few mm clear:
    at each station the most of the cover's top and foot over the spans either side, so no cover lies outside it."""
    R, Z = np.meshgrid(np.arange(0.0, HINGE_TIP + 0.012, 0.001), np.arange(-0.3, 0.3, 0.001))
    on = hinge_sample(R, Z)[1] > 0.02
    top = np.where(on, Z, -1).max(0)
    foot = np.where(on, Z, 1).min(0)
    st = [0.0, SQUEEZED, 0.2, 0.3, 0.38, 0.45, 0.52, 0.6, 0.66, 0.75, 0.83, 0.9, 1.0, HINGE_TIP + 0.011]
    r = R[0]
    span = [(r >= a) & (r <= b) for a, b in zip(st, st[1:])]
    up = [max(top[span[i]].max() for i in (k - 1, k) if 0 <= i < len(span)) + 0.004 for k in range(len(st))]
    down = [min(foot[span[i]].min() for i in (k - 1, k) if 0 <= i < len(span)) - 0.004 for k in range(len(st))]
    return [(x, z) for x, z in zip(st, up)] + [(x, z) for x, z in zip(st[::-1], down[::-1])]


HINGE_PIXELS = read_hinge()
HINGE_CARD = hinge_card()


def strap_outline(zc, xh=-HX):
    """The hinge's card from a hinge edge at xh, at height zc."""
    return [(xh + x, zc + z) for x, z in HINGE_CARD]


def strap_uv(x, dz):
    x0, x1, h = STRAP_BOX
    return ((x - x0) / (x1 - x0), (h - dz) / (2 * h))


def strap(rng):
    """The strap hinge laid once along it from the developer's picture: its grey as the iron's colour, darkened to
    the knocker's, its cover cut out, and relief from it: a bevel inside the outline, and the picture's own forms,
    its light standing proud of the dark round it. Semi-glossy metal, its highlights the smoothest."""
    w, h = 2048, 1024
    x0, x1, hh = STRAP_BOX
    v, u = grid(h, w)
    X, Z = x0 + u * (x1 - x0), hh - v * 2 * hh
    g, a = hinge_sample(X + HX, Z)
    edge = np.sqrt(np.clip((blur(a, 3.0) - 0.5) * 2, 0, 1))
    form = np.clip((blur(g, 1.5) - blur(g, 14.0)) / 0.15, -1, 1)
    H = 0.003 * edge + 0.003 * form * edge
    shine = np.clip((g - 0.12) / 0.5, 0, 1)
    # Its light and dark carried onto the knocker's iron at Q, in the knocker's faint green.
    dark = knots(np.percentile(g[a > 0.5], Q), IRONQ)(g)
    return satin(dict(repeat=None, depth=1.0, H=H, albedo=np.clip(dark[..., None] * IRON_HUE, 0, 1), alpha=a,
                      ao=0.75 + 0.25 * edge, rough=shine), shine)


def band(rng):
    """The kick band laid once along it: bevelled top and foot, a row of rivets."""
    w, h = 1024, 128
    m = forged(rng, w, h, 50)
    v, u = grid(h, w)
    X, Z = -HX + u * 2 * HX, KICK[1] - v * (KICK[1] - KICK[0])
    inside = F.smooth(np.minimum(Z - KICK[0], KICK[1] - Z) / 0.012)
    H = 0.25 + 0.4 * inside + 0.1 * m['H']
    H, shade = rivets(X, Z, H, [(x, sum(KICK) / 2) for x in np.linspace(-HX + 0.07, HX - 0.07, 9)], 0.018)
    m.update(repeat=None, depth=0.004, H=H, albedo=m['albedo'] * (0.6 + 0.4 * inside * shade)[..., None],
             ao=0.65 + 0.35 * inside * shade)
    return bright(m, IRONQ)


def rosette_outline(c):
    a = (np.arange(16) + 0.5) / 16 * 2 * np.pi
    return [(c[0] + ROSETTE * np.cos(t), c[1] + ROSETTE * np.sin(t)) for t in a]


def rosette_uv(c):
    return lambda x, z: ((x - c[0]) / (2 * ROSETTE) + 0.5, (c[1] - z) / (2 * ROSETTE) + 0.5)


def rosette(rng):
    """The knocker's back plate laid once over it: a bevelled rim, eight embossed petals and a ring round the boss."""
    n = 256
    m = forged(rng, n, n, 10)
    v, u = grid(n, n)
    X, Z = (u - 0.5) * 2 * ROSETTE, (0.5 - v) * 2 * ROSETTE
    sd = F.polysdf(X, Z, rosette_outline((0.0, 0.0)))
    rim = F.smooth(-sd / 0.008)
    r, a = np.hypot(X, Z), np.arctan2(Z, X)
    petal = F.smooth((ROSETTE * (0.55 + 0.32 * np.abs(np.cos(4 * a)) ** 0.7) - r) / 0.01) * F.smooth((r - 0.032) / 0.006)
    collar = np.exp(-((r - 0.036) / 0.005) ** 2)
    H = 0.2 + 0.3 * rim + 0.3 * petal + 0.25 * collar + 0.08 * m['H']
    m.update(repeat=None, depth=0.003, H=H, albedo=m['albedo'] * (0.65 + 0.2 * rim + 0.15 * petal)[..., None],
             ao=0.7 + 0.15 * rim + 0.15 * petal)
    return satin(bright(m, IRONQ))


def iron(rng):
    """Black forged iron, hammered, a grey-green bloom in its low places."""
    m = F.hammered(rng, 512, 0.5, 18, F.hexc('#3d433d'), F.hexc('#151815'), 0.45, 0.5, -0.2)
    return satin(bright(calm(F.tarnish(rng, m, '#2b3a2e', 0.35), 0.6), IRONQ))


def dressed(rng, dist, block, arris=None):
    """Dressed stone from each pixel's distance to its block's joints (metres) and its block: each block its own
    tone, pocked and mottled, moss in damp patches, dark mortar joints, at the game's frame stone's colours.
    `arris`, a distance to a free edge, rounds and darkens the stone towards it."""
    shape = dist.shape
    _, inv = np.unique(block, return_inverse=True)
    tone = rng.uniform(0.88, 1.1, inv.max() + 1)[inv.reshape(shape)]
    mott = noise(rng, shape, 2.2, 3, 80)
    fine = noise(rng, shape, 1.0, 100, 900)
    pits = np.clip(noise(rng, shape, 0.6, 150, 900) - 1.6, 0, 1)
    face = F.smooth((dist - 0.003) / 0.02)
    col = F.hexc('#3a3c32') * (tone * (1 + 0.12 * mott + 0.05 * fine))[..., None]
    damp = F.smooth(noise(rng, shape, 2.6, 1, 8) * 0.5)
    moss = F.smooth(noise(rng, shape, 2.0, 2, 30) * 0.9 - 0.5 + 0.6 * damp) * (0.6 + 0.4 * (1 - face))
    col = col + (F.hexc('#2e3a1a') - col) * 0.45 * moss[..., None]
    col = col * ((1 - 0.3 * damp) * (1 - 0.35 * pits) * (0.8 + 0.2 * face))[..., None]
    H = 0.25 + 0.5 * face + 0.08 * mott - 0.15 * pits + 0.05 * moss
    ao = 0.75 + 0.25 * face
    if arris is not None:
        edge = F.smooth(arris / 0.015)
        H = H * (0.6 + 0.4 * edge)
        col = col * (0.85 + 0.15 * edge)[..., None]
    joint = dist < 0.003
    col = np.where(joint[..., None], F.hexc('#1d1d18'), col)
    H = np.where(joint, 0.0, H)
    ao = np.where(joint, 0.45, ao)
    m = dict(repeat=None, depth=0.006, albedo=np.clip(col, 0, 1), H=H, rough=np.clip(0.84 + 0.06 * fine + 0.06 * moss, 0, 1),
             metal=np.zeros(shape), ao=ao)
    return matched(m, STONEQ)


def stone(rng):
    """The keystone's stone, repeating, without joints."""
    n = 512
    m = dressed(rng, np.ones((n, n)), np.zeros((n, n), int))
    m['repeat'] = 1.0
    return m


# --- The arch ----------------------------------------------------------------------------------

def arch_curve():
    """A cubic through retail's arch points, rising to a shallow point at the middle (slope APEX there)."""
    (x1, z1), (x2, z2), (x3, z3) = ARCH_POINTS
    a = np.array([[1, x3, x3 ** 2, x3 ** 3], [0, 1, 2 * x3, 3 * x3 ** 2], [1, x2, x2 ** 2, x2 ** 3], [1, x1, x1 ** 2, x1 ** 3]], float)
    return np.linalg.solve(a, [z3, APEX, z2, z1])


CURVE = arch_curve()


def arch(X):
    """The soffit's height at half width X from the middle (the frame's space)."""
    X = np.abs(np.asarray(X, float))
    return CURVE[0] + CURVE[1] * X + CURVE[2] * X ** 2 + CURVE[3] * X ** 3


def arch_out(X):
    """The way out of the arch (into the stone) at half widths X: the right half's (x, z)."""
    X = np.abs(np.asarray(X, float))
    d = CURVE[1] + 2 * CURVE[2] * X + 3 * CURVE[3] * X ** 2
    l = np.sqrt(d * d + 1)
    return -d / l, 1 / l


XS = np.linspace(0, SX, 4001)
SA = np.concatenate([[0], np.cumsum(np.hypot(np.diff(XS), np.diff(arch(XS))))])
L = SA[-1]           # the soffit's length from a springing to the apex


def s_of(X):
    """Length along the soffit from the springing at half width X."""
    return L - np.interp(np.abs(X), XS, SA)


def X_of(s):
    return np.interp(L - np.asarray(s, float), SA, XS)


def foot(X, z):
    """The nearest soffit point's half width and the distance out from it, for points (X, z) of a face."""
    Xf = np.array(X, float)
    for _ in range(5):
        nx, nz = arch_out(Xf)
        d = (X - Xf) * nx + (z - arch(Xf)) * nz
        Xf = np.clip(X - d * nx, 0, SX + 0.3)
    nx, nz = arch_out(Xf)
    return Xf, (X - Xf) * nx + (z - arch(Xf)) * nz


CUTS = np.linspace(0, L - KEY, VOUSSOIRS + 1)


def ring_joints(s):
    """Distance along the soffit to the nearest joint between voussoirs, and each one's stone."""
    d = np.min(np.abs(s[..., None] - CUTS[1:]), -1)
    return d, np.searchsorted(CUTS, s)


def face_uv(x, z):
    return ((x + SX) / (2 * SX), (CORNICE - z) / (CORNICE - BOT))


def archface(rng):
    """The frame's face laid once over it: the arch's voussoirs round the soffit, their joints running out from
    it, the keystone at the middle, coursed walling between the arch's back and the beam, shade under it."""
    h, w = 512, 2048
    v, u = grid(h, w)
    x, z = -SX + u * 2 * SX, CORNICE - v * (CORNICE - BOT)
    Xf, d = foot(np.abs(x), z)
    s = s_of(Xf)
    dj, k = ring_joints(s)
    ring = (d <= RING) & (s >= 0)
    rows = np.floor((z - BOT) / COURSE).astype(int)
    fz = (z - BOT) / COURSE - rows
    shift = rng.uniform(0, STONE_LEN, rows.max() + 2)[rows]
    fx = (x - shift) / STONE_LEN
    wall = np.minimum(np.minimum(fz, 1 - fz) * COURSE, np.minimum(fx % 1, 1 - fx % 1) * STONE_LEN)
    dist = np.where(ring, np.minimum(dj, RING - d), np.minimum(wall, np.abs(d - RING)))
    block = np.where(ring, k + (x < 0) * 20, 100 + rows * 100 + np.floor(fx).astype(int) + 50)
    m = dressed(rng, dist, block, np.maximum(d, 0))
    under = F.smooth((CORNICE - z) / 0.05)
    m['albedo'] = m['albedo'] * (0.75 + 0.25 * under)[..., None]
    m['ao'] = m['ao'] * (0.7 + 0.3 * under)
    return m


def soffit_uv(s_full, y):
    return (s_full / (2 * L), (FACE - y) / (2 * FACE))


def soffit(rng):
    """The arch's underside laid once along it: the voussoirs' joints across it, its arrises softened."""
    h, w = 256, 1024
    v, u = grid(h, w)
    s_full, y = u * 2 * L, FACE - v * 2 * FACE
    dj, k = ring_joints(np.minimum(s_full, 2 * L - s_full))
    return dressed(rng, dj, k + (s_full > L) * 20, FACE - np.abs(y))


PICTURES = {'door_boards': boards, 'door_strap': strap, 'door_band': band, 'door_rosette': rosette, 'door_iron': iron,
            'door_archface': archface, 'door_soffit': soffit, 'door_stone': stone, 'door_beam': beam}
MATERIALS = {
    'boards': dict(picture='door_boards', repeat=None),
    'strap': dict(picture='door_strap', repeat=None, cut=0.5),
    'knuckle': dict(picture='door_strap', repeat=None),
    'band': dict(picture='door_band', repeat=None),
    'rosette': dict(picture='door_rosette', repeat=None),
    'iron': dict(picture='door_iron', repeat=0.5),
    'archface': dict(picture='door_archface', repeat=None),
    'soffit': dict(picture='door_soffit', repeat=None),
    'stone': dict(picture='door_stone', repeat=1.0),
    'beam': dict(picture='door_beam', repeat=None),
}


# --- Shapes -----------------------------------------------------------------------------------

def tri(mesh, mat, pts, n, uv):
    pts = np.asarray(pts, float); n = np.asarray(n, float); uv = np.asarray(uv, float)
    if n.ndim == 1:
        n = np.repeat(n[None], 3, 0)
    fn = np.cross(pts[1] - pts[0], pts[2] - pts[0])
    if np.linalg.norm(fn) < 1e-14:
        return
    if np.dot(fn, n.sum(0)) < 0:
        pts, n, uv = pts[::-1], n[::-1], uv[::-1]
    mesh.add(mat, pts, n, uv)


def earclip(p):
    """Triangles of a simple outline (2D, either winding), as index triples."""
    p = [tuple(q) for q in p]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))
    idx = list(range(len(p))) if area > 0 else list(range(len(p)))[::-1]
    out = []
    def inside(q, a, b, c):
        d = lambda u, v, w: (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0])
        return d(a, b, q) > 1e-12 and d(b, c, q) > 1e-12 and d(c, a, q) > 1e-12
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = p[i0], p[i1], p[i2]
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 1e-14:
                continue
            if any(inside(p[j], a, b, c) for j in idx if j not in (i0, i1, i2)):
                continue
            out.append((i0, i1, i2)); idx.pop(k)
            break
        else:
            break
    if len(idx) == 3:
        out.append(tuple(idx))
    return out


def flat(mesh, mat, pts, out, uv):
    """A flat outline (3D points on one plane, maybe concave) facing `out`."""
    pts = np.asarray(pts, float); uv = np.asarray(uv, float)
    n = F.newell(pts)
    if np.dot(n, out) < 0:
        n = -n
    t = np.cross(n, [0, 0, 1.0] if abs(n[2]) < 0.9 else [1.0, 0, 0]); t /= np.linalg.norm(t)
    b = np.cross(n, t)
    two = np.stack([pts @ t, pts @ b], 1)
    for i, j, k in earclip(two):
        tri(mesh, mat, pts[[i, j, k]], n, uv[[i, j, k]])


def quad(mesh, mat, a, b, c, d, out, uv):
    flat(mesh, mat, [a, b, c, d], out, uv)


def plate(mesh, mat, outline, y0, y1, uvf, skip=lambda a, b: False):
    """A plate laid on a face: the outline (x, z) from y0 to y1, its front at y1 facing +y, its picture laid by
    `uvf(x, z)`; its sides take the picture just inside their edge. Sides `skip(a, b)` names are left out."""
    o = F.ccw([tuple(map(float, p)) for p in outline])
    cen = np.mean(o, 0)
    flat(mesh, mat, [(x, y1, z) for x, z in o], (0, 1, 0), [uvf(x, z) for x, z in o])
    for a, b in zip(o, o[1:] + o[:1]):
        if skip(a, b):
            continue
        e = np.subtract(b, a)
        nrm = np.array([e[1], -e[0]]) / np.linalg.norm(e)
        ai, bi = (np.add(p, (cen - p) / np.linalg.norm(cen - p) * 0.004) for p in (a, b))
        quad(mesh, mat, (a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1]), (nrm[0], 0, nrm[1]),
             [uvf(*a), uvf(*b), uvf(*bi), uvf(*ai)])


def boss(mesh, mat, c, r, h, seg=6):
    """A low pointed boss on the face at c, standing h out along +y."""
    c = np.asarray(c, float)
    a = np.arange(seg + 1) / seg * 2 * np.pi
    apex = c + [0, h, 0]
    for i in range(seg):
        p0, p1 = (c + [r * np.cos(a[j]), 0, r * np.sin(a[j])] for j in (i, i + 1))
        n0, n1 = (np.array([np.cos(a[j]) * h, r, np.sin(a[j]) * h]) for j in (i, i + 1))
        tri(mesh, mat, [p0, p1, apex], [n0, n1, (n0 + n1) / 2], [(p0[0] / 0.5, p0[2] / 0.5), (p1[0] / 0.5, p1[2] / 0.5), (c[0] / 0.5, c[2] / 0.5)])


def torus(mesh, mat, c, R, r, axis_u, axis_v, seg, sides, b0=0.0):
    """A ring centred at c lying in the plane of axis_u and axis_v, its section `sides` round from angle b0."""
    c = np.asarray(c, float); u = np.asarray(axis_u, float); v = np.asarray(axis_v, float)
    w = np.cross(u, v)
    A = np.arange(seg + 1) / seg * 2 * np.pi
    B = b0 + np.arange(sides + 1) / sides * 2 * np.pi
    def at(a, b):
        d = np.cos(a) * u + np.sin(a) * v
        n = np.cos(b) * d + np.sin(b) * w
        return c + R * d + r * n, n
    for i in range(seg):
        for j in range(sides):
            q = [at(A[i], B[j]), at(A[i + 1], B[j]), at(A[i + 1], B[j + 1]), at(A[i], B[j + 1])]
            P = np.array([x[0] for x in q]); N = np.array([x[1] for x in q])
            uv = np.array([[i / seg, j / sides], [(i + 1) / seg, j / sides], [(i + 1) / seg, (j + 1) / sides], [i / seg, (j + 1) / sides]])
            tri(mesh, mat, P[[0, 1, 2]], N[[0, 1, 2]], uv[[0, 1, 2]])
            tri(mesh, mat, P[[0, 2, 3]], N[[0, 2, 3]], uv[[0, 2, 3]])


def mirrored(mesh, into):
    """Every triangle of `mesh` mirrored through y = 0, added to `into`."""
    for mat, (vs, ns, uvs) in mesh.parts.items():
        for v, n, uv in zip(vs, ns, uvs):
            v = v * [1, -1, 1]; n = n * [1, -1, 1]
            for k in range(0, len(v), 3):
                into.add(mat, v[k:k + 3][::-1], n[k:k + 3][::-1], uv[k:k + 3][::-1])


def merge(mesh, into):
    for mat, (vs, ns, uvs) in mesh.parts.items():
        for v, n, uv in zip(vs, ns, uvs):
            into.add(mat, v, n, uv)


def lathe(mesh, mat, c, prof, seg, uvf, sharp=()):
    """A shape turned round c on the face, standing out along +y: `prof` (r, y) from its foot to its crown (r 0
    closes it), smooth round it and along it but at the profile points `sharp`; its picture laid from the front by
    uvf(x, z), the top of an upright band drawn 3 mm in so it is no line."""
    c = np.asarray(c, float)
    P = np.asarray(prof, float)
    A = np.arange(seg + 1) / seg * 2 * np.pi
    band = []
    for (r0, y0), (r1, y1) in zip(P, P[1:]):
        e = np.array([r1 - r0, y1 - y0]) / np.hypot(r1 - r0, y1 - y0)
        band.append(np.array([e[1], -e[0]]))
    def normal(i, k):
        if P[i, 0] == 0:
            return np.array([0.0, 1.0])
        n = band[k] if i in sharp or i == 0 or i == len(P) - 1 else band[i - 1] + band[i]
        return n / np.linalg.norm(n)
    for k in range(len(P) - 1):
        ring = []
        for i in (k, k + 1):
            r, y = P[i]
            ru = r - 0.003 if i == k + 1 and P[k, 0] == P[k + 1, 0] else r
            nr, ny = normal(i, k)
            ring.append([(c + [r * np.cos(a), y, r * np.sin(a)], np.array([nr * np.cos(a), ny, nr * np.sin(a)]),
                          uvf(c[0] + ru * np.cos(a), c[2] + ru * np.sin(a))) for a in A])
        for j in range(seg):
            q = [ring[0][j], ring[0][j + 1], ring[1][j + 1], ring[1][j]]
            for idx in ((0, 1, 2), (0, 2, 3)) if P[k + 1, 0] > 0 else ((0, 1, 2),):
                tri(mesh, mat, [q[m][0] for m in idx], [q[m][1] for m in idx], [q[m][2] for m in idx])


def ridge(mesh, mat, x0, x1, zc, w, y0, h, uvf, ends=True):
    """A rounded ridge along x from x0 to x1 on the face, w either side of zc, from y0 up h at its crest, its
    section a half ellipse in four facets; its ends closed when `ends`."""
    k = np.array([-1.0, -0.6, 0.0, 0.6, 1.0])
    zs, ys = zc + k * w, y0 + h * np.sqrt(1 - k ** 2)
    ns = [np.array([0.0, s / h, q / w]) for s, q in zip(np.sqrt(1 - k ** 2), k)]
    ns = [n / np.linalg.norm(n) for n in ns]
    for i in range(4):
        P = [(x0, ys[i], zs[i]), (x1, ys[i], zs[i]), (x1, ys[i + 1], zs[i + 1]), (x0, ys[i + 1], zs[i + 1])]
        N = [ns[i], ns[i], ns[i + 1], ns[i + 1]]
        U = [uvf(p[0], p[2]) for p in P]
        tri(mesh, mat, P[:3], N[:3], U[:3]); tri(mesh, mat, [P[0], P[2], P[3]], [N[0], N[2], N[3]], [U[0], U[2], U[3]])
    if ends:
        for x, s in ((x0, -1), (x1, 1)):
            pts = [(x, y, z) for y, z in zip(ys, zs)]
            flat(mesh, mat, pts, (s, 0, 0), [uvf(x - s * (y - y0), z) for _, y, z in pts])


def barrel(mesh, mat, x0, x1, z0, z1, y0, h, uvf, facets=6):
    """A half barrel lying along z from z0 to z1 on the face, across x0 to x1 and h proud of y0, its ends closed."""
    a = np.linspace(0, np.pi, facets + 1)
    xc, rx = (x0 + x1) / 2, (x1 - x0) / 2
    pts = [(xc + rx * np.cos(t), y0 + h * np.sin(t)) for t in a]
    ns = [np.array([np.cos(t) / rx, np.sin(t) / h, 0.0]) for t in a]
    ns = [n / np.linalg.norm(n) for n in ns]
    for i in range(facets):
        P = [(pts[i][0], pts[i][1], z0), (pts[i][0], pts[i][1], z1), (pts[i + 1][0], pts[i + 1][1], z1),
             (pts[i + 1][0], pts[i + 1][1], z0)]
        N = [ns[i], ns[i], ns[i + 1], ns[i + 1]]
        U = [uvf(p[0], p[2]) for p in P]
        tri(mesh, mat, P[:3], N[:3], U[:3]); tri(mesh, mat, [P[0], P[2], P[3]], [N[0], N[2], N[3]], [U[0], U[2], U[3]])
    for z, s in ((z0, -1), (z1, 1)):
        cap = [(x, y, z) for x, y in pts]
        flat(mesh, mat, cap, (0, 0, s), [uvf(x, z - s * (y - y0)) for x, y, _ in cap])


def hinge(mesh, leaf, zc, detail):
    """One strap hinge on the face at +t: the picture cut out on a card, the disc and the bar on plates proud of
    it, the disc's boss domed, the bar a rounded rod through three collars, the knuckle a half barrel at the
    edge. Far off, the card and a flat knuckle."""
    t, xh = leaf.t, leaf.xh
    uvf = lambda x, z: strap_uv(x - leaf.dx, z - zc)
    card = strap_outline(zc, xh)
    flat(mesh, 'strap', [(x, t + LIFT, z) for x, z in card], (0, 1, 0), [uvf(x, z) for x, z in card])
    hc = CROSS[1]
    if not detail:
        plate(mesh, 'knuckle', [(xh, zc - hc), (xh + CROSS[0], zc - hc), (xh + CROSS[0], zc + hc), (xh, zc + hc)],
              t - SINK, t + IRON + 0.004, uvf, lambda a, b: a[0] == xh and b[0] == xh)
        return
    dx, dz, r = DISC
    disc = [(xh + dx + r * np.cos(a), zc + dz + r * np.sin(a)) for a in (np.arange(16) + 0.5) / 16 * 2 * np.pi]
    plate(mesh, 'strap', disc, t + 0.002, t + PLATE, uvf)
    bar = [(xh + x, zc + z) for x, z in BAR] + [(xh + x, zc - z) for x, z in BAR[::-1]]
    plate(mesh, 'knuckle', bar, t + 0.002, t + PLATE - 0.002, uvf)
    lathe(mesh, 'knuckle', (xh + dx, 0.0, zc + dz), [(BOSS_R, t + PLATE - 0.002), (BOSS_R, t + PLATE + 0.003),
          (0.03, t + PLATE + 0.008), (0.022, t + PLATE + 0.017), (0.0, t + PLATE + 0.021)], 8, uvf, sharp=(1,))
    ridge(mesh, 'knuckle', xh + COLLARS[0], xh + COLLARS[-1], zc, 0.031, t + PLATE - 0.003, 0.011, uvf, ends=False)
    for c in COLLARS:
        ridge(mesh, 'knuckle', xh + c - 0.015, xh + c + 0.015, zc, 0.042, t + PLATE - 0.003, 0.015, uvf)
    barrel(mesh, 'knuckle', xh, xh + CROSS[0], zc - hc, zc + hc, t - SINK, 0.024, uvf)


# --- The leaves ---------------------------------------------------------------------------------

class Leaf:
    """A leaf in its own space: its hinge edge at xh and meeting edge at xm, its foot at z0 and its top `top(x)`,
    drawn through the points `tops(detail)` (from xm to xh); its faces at yc +- t. Its straps' heights, its
    knocker's boss (`knocker` False when the knocker is a part of its own, painted for at `knock`), and its
    boards about BOARD wide. `floor`, where the ground meets it when it stands lower than its foot: its kick band,
    damp and scuffs go there."""
    def __init__(self, mat, xh, xm, z0, top, tops, t, yc=0.0, straps=None, knock=None, knocker=True, floor=None,
                 pic='0x05000D25'):
        self.mat, self.xh, self.xm, self.z0, self.top, self.tops, self.t, self.yc = mat, xh, xm, z0, top, tops, t, yc
        self.pic = pic
        self.ztop = float(np.max(top(np.linspace(xh, xm, 401))))
        self.w, self.dx = xm - xh, xh + HX
        self.floor = z0 if floor is None else floor
        height = max(float(top(xh)), float(top(xm))) - self.floor
        self.straps = straps or (self.floor + 0.23 * height, min(self.floor + 0.69 * height, top(xh) - 0.3))
        self.knock = knock or (xh + 0.8 * self.w, self.floor + 0.55 * (top(xm) - self.floor))
        self.knocker = knocker
        count = max(4, round(self.w / BOARD))
        widths = np.random.default_rng(int(self.w * 1000)).uniform(0.94, 1.06, count)
        self.edges = np.concatenate([[0], np.cumsum(widths / widths.sum() * self.w)])

    def uv(self, x, z):
        """The boards' picture straight down from the leaf's highest point, so any triangle takes it truly."""
        return ((x - self.xh) / self.w, (self.ztop - z) / (self.ztop - self.z0))


BOARD = 0.28


def arch_top(x):
    """The dungeon leaf's top at x: the arch over its place beside the middle, less the gap."""
    return arch(HX - np.asarray(x, float)) + ARCH_TO_LEAF - GAP


def flat_top(z):
    return lambda x: np.full_like(np.asarray(x, float), z)


ARWIC = ([-0.984, -0.187, 0.984], [0.62, 1.516, 1.94])
LEAVES = {
    '0x0100097C': Leaf('boards', -HX, HX, Z0, arch_top, lambda d: np.linspace(HX, -HX, (7 if d else 4) + 1), 0.092,
                       straps=(-0.74, 0.52), knock=(0.5, 0.2)),
    '0x01000A46': Leaf('boards_aluvian', 0.0, 1.9, -1.25, flat_top(1.25), lambda d: [1.9, 0.0], 0.066),
    '0x01001192': Leaf('boards_arwic', -0.984, 0.984, -1.94, lambda x: np.interp(x, *ARWIC), lambda d: ARWIC[0][::-1], 0.06,
                       floor=-1.365),   # the gate stands its leaves 1.365 m up, their feet underground
    '0x010044B5': Leaf('boards_house', -0.954, 0.971, -1.236, flat_top(1.255), lambda d: [0.971, -0.954], 0.1305, yc=-0.0035,
                       knock=(0.716, 0.055), knocker=False, pic='0x05002F96'),
}
for _leaf in LEAVES.values():
    if _leaf.mat != 'boards':
        PICTURES['door_' + _leaf.mat] = lambda rng, leaf=_leaf: boards(rng, leaf)
        MATERIALS[_leaf.mat] = dict(picture='door_' + _leaf.mat, repeat=None)
PICTURES['door_boards'] = lambda rng: boards(rng, LEAVES['0x0100097C'])
# The house door's handle, a part on each face: its boss in the part's space, and the leaf's face there.
KNOB_AT, KNOB_FACE = (0.0, 0.12), 0.009


def slab(mesh, leaf, detail):
    """The boards as one slab in the leaf's outline: the faces take the boards' picture, its edges a board's side
    and its top and foot the boards' dark ends."""
    xs = list(leaf.tops(detail))
    t, z0 = leaf.t, leaf.z0
    outline = [(leaf.xh, z0), (leaf.xm, z0)] + [(x, float(leaf.top(x))) for x in xs]
    for s in (1, -1):
        flat(mesh, leaf.mat, [(x, s * t, z) for x, z in outline], (0, s, 0), [leaf.uv(x, z) for x, z in outline])
    U = lambda x: (x - leaf.xh) / leaf.w
    for xa, xb in zip(xs, xs[1:]):
        za, zb = float(leaf.top(xa)), float(leaf.top(xb))
        quad(mesh, leaf.mat, (xa, -t, za), (xa, t, za), (xb, t, zb), (xb, -t, zb), (0, 0, 1),
             [(U(xa), 0.004), (U(xa), 0.012), (U(xb), 0.012), (U(xb), 0.004)])
    quad(mesh, leaf.mat, (leaf.xh, -t, z0), (leaf.xh, t, z0), (leaf.xm, t, z0), (leaf.xm, -t, z0), (0, 0, -1),
         [(0.0, 0.996), (0.0, 0.988), (1.0, 0.988), (1.0, 0.996)])
    for x, sgn, u0 in ((leaf.xh, -1, 0.03), (leaf.xm, 1, 0.91)):
        top = float(leaf.top(x))
        quad(mesh, leaf.mat, (x, -t, z0), (x, t, z0), (x, t, top), (x, -t, top), (sgn, 0, 0),
             [(u0, 1.0), (u0 + 0.06, 1.0), (u0 + 0.06, 0.0), (u0, 0.0)])


def knocker(mesh, c, face, ring_seg):
    """The ring knocker on a face at y = face: its round back plate with a rounded rim, the domed boss on its neck, and
    the round ring hanging from the boss; `ring_seg` the ring's segments and sides."""
    rx, rz = c
    y0, y2 = face - SINK, face + 0.008
    seg, sides = ring_seg
    lathe(mesh, 'rosette', (rx, 0.0, rz), [(ROSETTE, y0), (ROSETTE, y2 - 0.004), (0.86 * ROSETTE, y2), (0.0, y2)],
          14 if seg > 6 else 8, rosette_uv(c), sharp=(1, 2))
    lathe(mesh, 'iron', (rx, 0.0, rz), [(0.02, y2 - 0.001), (0.02, y2 + 0.006), (0.034, y2 + 0.018), (0.022, y2 + 0.034),
          (0.0, y2 + 0.04)], 8 if seg > 6 else 4, lambda x, z: (x / 0.5, z / 0.5), sharp=(1,))
    torus(mesh, 'iron', (rx, y2 + 0.003 + 0.5 * RING_T, rz - RING_R + 0.012), RING_R, RING_T, (1, 0, 0), (0, 0, 1),
          seg, sides, -np.pi / 2)


def iron_face(mesh, leaf, ring_seg, detail):
    """One face's iron, lying on the boards at +t: the strap hinges, the kick band and the ring knocker."""
    t = leaf.t
    y0, y1 = t - SINK, t + IRON
    for zc in leaf.straps:
        hinge(mesh, leaf, zc, detail)
    k0, k1 = leaf.floor + KICK[0], leaf.floor + KICK[1]
    plate(mesh, 'band', [(leaf.xh + 0.004, k0), (leaf.xm - 0.004, k0), (leaf.xm - 0.004, k1), (leaf.xh + 0.004, k1)],
          y0, y1, lambda x, z: ((x - leaf.xh) / leaf.w, (k1 - z) / (k1 - k0)))
    if leaf.knocker:
        knocker(mesh, leaf.knock, t, ring_seg)


def triangles(mesh):
    return sum(len(v) for vs, _, _ in mesh.parts.values() for v in vs) // 3


def shifted(mesh, dy):
    out = F.Mesh()
    for mat, (vs, ns, uvs) in mesh.parts.items():
        for v, n, uv in zip(vs, ns, uvs):
            out.add(mat, v + [0, dy, 0], n, uv)
    return out


def build_leaf(leaf, detail):
    mesh = F.Mesh()
    slab(mesh, leaf, detail)
    face = F.Mesh()
    iron_face(face, leaf, (12, 5) if detail else (6, 3), detail)
    n = triangles(face)
    print(leaf.mat, 'iron on a face', n, 'triangles', file=sys.stderr) if detail else None
    if detail and n > FACE_LIMIT:
        sys.exit(f'a face of the leaf at {leaf.xh} has {n} triangles of iron, over {FACE_LIMIT}')
    merge(face, mesh)
    mirrored(face, mesh)
    return shifted(mesh, leaf.yc) if leaf.yc else mesh


def build_knob(detail):
    """The house door's knocker, one part on each face: drawn on the face at y = KNOB_FACE (+y), then turned out
    to -y, where the part faces away from the leaf."""
    face = F.Mesh()
    knocker(face, KNOB_AT, KNOB_FACE, (12, 5) if detail else (6, 3))
    mesh = F.Mesh()
    mirrored(face, mesh)
    return mesh


# --- The frame ---------------------------------------------------------------------------------

def build_frame(detail):
    """The arch's two faces and its soffit, the ends against the walls, the timber beam and the keystone."""
    mesh = F.Mesh()
    seg = 8 if detail else 5
    ss = np.linspace(0, L, seg + 1)
    Xk = X_of(ss)
    Zk = arch(Xk)
    for side in (1, -1):
        outline = [(side * X, Z) for X, Z in zip(Xk, Zk)] + [(0.0, CORNICE), (side * SX, CORNICE)]
        for f in (1, -1):
            flat(mesh, 'archface', [(x, f * FACE, z) for x, z in outline], (0, f, 0), [face_uv(x, z) for x, z in outline])
        nx, nz = arch_out(Xk)
        for i in range(seg):
            P = [(side * Xk[j], y, Zk[j]) for j, y in ((i, -FACE), (i + 1, -FACE), (i + 1, FACE), (i, FACE))]
            N = [(-side * nx[j], 0, -nz[j]) for j in (i, i + 1, i + 1, i)]
            sf = [L - (L - ss[j]) * side for j in (i, i + 1, i + 1, i)]
            UV = [soffit_uv(s, p[1]) for s, p in zip(sf, P)]
            tri(mesh, 'soffit', [P[0], P[1], P[2]], [N[0], N[1], N[2]], [UV[0], UV[1], UV[2]])
            tri(mesh, 'soffit', [P[0], P[2], P[3]], [N[0], N[2], N[3]], [UV[0], UV[2], UV[3]])
        quad(mesh, 'stone', (side * SX, -FACE, BOT), (side * SX, FACE, BOT), (side * SX, FACE, CORNICE), (side * SX, -FACE, CORNICE),
             (side, 0, 0), [(-FACE, -BOT), (FACE, -BOT), (FACE, -CORNICE), (-FACE, -CORNICE)])
    # The timber beam across the top, its front coming out to a point over the keystone.
    prof = lambda X: [(FACE, CORNICE), (beam_front(X), CORNICE), (beam_front(X), TOP), (0.0, TOP)]
    buv = lambda X, y, z: ((X + SX) / (2 * SX), float(beam_s(X, y, z)) / BEAM_ACROSS)
    Xs = [-SX, 0.0, SX]
    for f in (1, -1):
        for i in range(2):
            A, B = prof(Xs[i]), prof(Xs[i + 1])
            for j in range(3):
                pa = [(Xs[i], f * A[j][0], A[j][1]), (Xs[i], f * A[j + 1][0], A[j + 1][1]),
                      (Xs[i + 1], f * B[j + 1][0], B[j + 1][1]), (Xs[i + 1], f * B[j][0], B[j][1])]
                mid = np.mean(pa, 0)
                out = mid - [mid[0], 0, (CORNICE + TOP) / 2]
                quad(mesh, 'beam', *pa, out, [buv(*p) for p in pa])
    for X in (-SX, SX):
        P = prof(X)
        pts = [(X, y, z) for y, z in P[:-1]] + [(X, 0.0, TOP)] + [(X, -y, z) for y, z in P[:-1][::-1]]
        flat(mesh, 'beam', pts, (np.sign(X), 0, 0), [(0.002 + 0.006 * (p[2] - CORNICE) / (TOP - CORNICE), 0.5 + p[1] / 1.6) for p in pts])
    # The keystone, standing out of both faces and dropping a little below the soffit.
    key = F.Mesh()
    xk = float(X_of(L - KEY))
    drop = 0.03
    pts = [(-xk, float(arch(xk)) - drop), (0.0, float(arch(0.0)) - drop), (xk, float(arch(xk)) - drop),
           (xk + 0.05, CORNICE + 0.01), (-xk - 0.05, CORNICE + 0.01)]
    plate(key, 'stone', pts, FACE - 0.005, FACE + 0.04, lambda x, z: (x + 0.37, 0.21 - z),
          lambda a, b: a[1] > CORNICE and b[1] > CORNICE)
    merge(key, mesh)
    mirrored(key, mesh)
    return mesh


# --- glTF and the manifest --------------------------------------------------------------------

LODS = {**{id: (lambda d, leaf=leaf: build_leaf(leaf, d)) for id, leaf in LEAVES.items()}, FRAME: build_frame, KNOB: build_knob}
# Each door's parts and the most triangles it may have near: FACE_LIMIT for each face's iron (the developer's), and
# 200 for its boards and frame.
DOORS = {
    '0x0200024F': (['0x0100097C', '0x0100097C', FRAME], 4 * FACE_LIMIT + 200),
    '0x020019FF': (['0x010044B5', KNOB, KNOB], 2 * FACE_LIMIT + 200),
    '0x0200027C': (['0x01000A46'], 2 * FACE_LIMIT + 200),
    '0x02000311': (['0x01000A46'], 2 * FACE_LIMIT + 200),
    '0x02000422': (['0x01001192', '0x01001192'], 4 * FACE_LIMIT + 200),
}
NEAR = 30.0       # metres the detailed level is drawn to


def manifest(pack):
    """The doors' [[model]] tables, replacing this script's earlier ones (keeping their fingerprints), before
    the first variant table."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    prints = {}
    for id in LODS:
        m = re.search(r'\[\[model\]\]\nid = "' + id + r'"\n(fingerprint = "[^"]*"\n)?', t)
        if m and m.group(1):
            prints[id] = m.group(1)
        t = re.sub(r'^\[\[model\]\]\nid = "' + id + r'"\n.*?(?=^\[\[(?!model\.lod)|\Z)', '', t, flags=re.S | re.M)
    add = ''.join(f'''[[model]]
id = "{id}"
{prints.get(id, '')}author = "Generated by {TOOL}, its hinge from a picture generated by the developer"
tool = "{TOOL}"
license = "CC0-1.0"

[[model.lod]]
file = "{OUT}/{id}_lod0.gltf"
distance = {NEAR}

[[model.lod]]
file = "{OUT}/{id}_lod1.gltf"

''' for id in LODS)
    at = t.find('\n[[variant')
    t = t[:at + 1] + add + t[at + 1:] if at >= 0 else t.rstrip() + '\n\n' + add.rstrip() + '\n'
    open(path, 'w').write(t)


if __name__ == '__main__':
    pack = sys.argv[1]
    F.TOOL, F.OUT, F.MATERIALS = TOOL, OUT, MATERIALS
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    for k, (name, paint) in enumerate(PICTURES.items()):
        F.save(pack, name, paint(np.random.default_rng(2470 + k)))
    counts = {}
    for id, build in LODS.items():
        for lod, detail in ((0, True), (1, False)):
            counts[id, lod] = F.write_gltf(os.path.join(pack, OUT, f'{id}_lod{lod}.gltf'), build(detail), weld=True)
            print(id, f'lod{lod}', counts[id, lod], 'triangles')
    for setup, (parts, limit) in DOORS.items():
        n = sum(counts[p, 0] for p in parts)
        print('door', setup, n, 'triangles, limit', limit)
        if n >= limit:
            sys.exit(f'the door {setup} has {n} triangles, at or over {limit}')
    manifest(pack)
