# The gear lever (setup 0x02000261, the "Lever" switches of Aerfalle Keep and 140 other places) built anew part by
# part, so the game still animates it: pulling it swings the arm (0x010007B2) forward about its axle and turns the
# eight-spoked bronze wheel (0x010006B5) half round on the iron housing (0x010006B4). The housing is a rolled iron
# frame with eight rivets round a rusted iron panel; the wheel is retail's star modelled in polished bronze; the arm
# is an oak axle with steel end bands and an oak handle with a steel ferrule. Each part keeps retail's outline, place
# and hue and stays under five times retail's triangles (LIMITS; the wheel has its own); colours are carried onto the game's own, measured
# from its pictures. Shapes are drawn from measurements and pictures from code, so no retail vertex or pixel is kept.
# Needs Python with numpy, and ImageMagick (`magick`).
# gear_lever.py <pack folder>
import os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F

TOOL = 'gear_lever.py'
OUT = 'lever'
HOUSING, ARM, GEAR = '0x010006B4', '0x010007B2', '0x010006B5'
LIMITS = {HOUSING: 50, ARM: 130, GEAR: 300}  # five times retail's 10 and 26; the wheel is modelled (the developer's)

# The housing in the setup's space (its front faces -y, its back against the wall): rectangles (half width, half
# height, y) from the wall to the recessed panel. Retail's frustum runs from the wall's 0.2772 x 0.246 to the
# front's 0.22 x 0.2; here the frame rolls over between them.
RINGS = [(0.2772, 0.246, 0.0505), (0.246, 0.215, -0.034), (0.226, 0.195, -0.0505), (0.186, 0.166, -0.0505),
         (0.178, 0.158, -0.040)]
SMOOTH = (1, 2)            # rings whose edges are rounded over
PW, PH = 0.2772, 0.246     # the housing picture covers the back rectangle, seen from the front
RIVET_E, RIVET_R = 0.0712, 0.011   # rivets' distance in from the frame's outer edge, and their radius

# The wheel in its own space (it turns about y, its front towards -y): retail's simple star, measured from its
# picture, modelled in polished bronze: four straight spokes to the edge, four diagonal ones ending in short cross
# bars, all meeting in a big domed hub, every bar a rounded rod. Its back stands just off the housing's recessed panel
# (y 0.0175 here), so it turns half sunk in the frame's opening.
YB = 0.014                                 # the wheel's back
SPOKE_R, SPOKE_W = 0.142, 0.034            # the straight spokes' reach and width
DIAG_REACH, DIAG_W, T_LEN, T_W = 0.13, 0.032, 0.06, 0.024
HUB_R, HUB_H = 0.042, 0.03
ROUND = 0.85                               # a rod stands this much of its half width proud

# The arm in its own space (it swings about x through the origin): the axle along x round AXIS, the handle up z.
AXIS = (-0.031, 0.0)       # (y, z) of the axle's and handle's middle line
AX0, AX1, BAND = -0.1855, 0.215, 0.074
R_BAND, R_WOOD, STEP = 0.054, 0.048, 0.006
HX = -0.166                # the handle's middle along the axle
H0, H1, FERRULE = 0.03, 0.455, 0.5126
R_FOOT, R_TOP, R_FERRULE = 0.017, 0.040, 0.0435


# --- Pictures ---------------------------------------------------------------------------------

Q = [2, 10, 50, 90, 98]
# The game's own colours (sRGB percentiles Q, measured from its pictures): the housing's rusted panel and black
# frame, the bronze gear, the handle's and axle's wood and the steel bands.
RUST = [[0.031, 0.043, 0.016], [0.098, 0.067, 0.016], [0.263, 0.184, 0.067], [0.416, 0.275, 0.118], [0.498, 0.337, 0.165]]
IRON = [0.02, 0.032, 0.05, 0.095, 0.15]
BRONZE = [[0.086, 0.043, 0.016], [0.086, 0.043, 0.016], [0.235, 0.118, 0.024], [0.51, 0.369, 0.184], [0.739, 0.548, 0.385]]
# Bronze's own colour as a metal (sRGB): the game's spokes at their brightest.
BRONZE_F0 = np.array([0.6, 0.4, 0.21], np.float32)
# The rusted panel a shade under the game's, so the wheel stands out of it as the game's does.
PANEL_SHADE = 0.7
WOOD = [[0.098, 0.067, 0.016], [0.153, 0.094, 0.02], [0.341, 0.224, 0.133], [0.616, 0.475, 0.333], [0.714, 0.584, 0.424]]
STEEL = [0.4, 0.47, 0.58, 0.68, 0.76]


def matched(m, target, mask=None):
    """m's channels moved, by a piecewise line through its percentiles Q, onto the target's."""
    m = np.asarray(m, np.float32)
    t = np.asarray(target, np.float32)
    sel = m if mask is None else m[mask]
    if m.ndim == 2:
        src = np.percentile(sel, Q) + np.arange(5) * 1e-6
        return np.interp(m, src, t).astype(np.float32)
    out = np.empty_like(m)
    for c in range(3):
        src = np.percentile(sel[..., c], Q)
        out[..., c] = np.interp(m[..., c], src + np.arange(5) * 1e-6, t[:, c])
    return out


def grid(n, w, h):
    """Each texel's place across a picture laid over w by h metres, x right and z up, from its middle."""
    v, u = (np.mgrid[0:n, 0:n] + 0.5) / n
    return (u - 0.5) * w, (0.5 - v) * h


def blur(a, s):
    k = np.exp(-0.5 * (np.arange(-3 * s, 3 * s + 1) / s) ** 2)
    k /= k.sum()
    for ax in (0, 1):
        a = np.apply_along_axis(lambda r: np.convolve(np.pad(r, 3 * s, mode='edge'), k, 'valid'), ax, a)
    return a


def housing(rng):
    n = 512
    X, Z = grid(n, 2 * PW, 2 * PH)
    e = np.minimum(PW - np.abs(X), PH - np.abs(Z))          # in from the outer edge
    inner = RINGS[4][0]
    e_open = PW - RINGS[3][0]
    panel = (np.abs(X) < inner) & (np.abs(Z) < RINGS[4][1])
    # Rust: broad blotches, flakes lifting at their edges, ochre flecks and dark pits.
    blot = F.noise(rng, (n, n), 2.6, 2, 24)
    flake = F.noise(rng, (n, n), 1.6, 20, 120)
    fleck = F.noise(rng, (n, n), 0.6, 80, 256)
    t = 0.55 * blot + 0.3 * flake + 0.35 * fleck
    near = np.minimum(inner - np.abs(X), RINGS[4][1] - np.abs(Z))
    grime = np.exp(-np.clip(near, 0, None) / 0.04)                 # dark where the frame meets it
    r = np.hypot(X, Z)
    swept = np.exp(-((r - 0.128) / 0.01) ** 2) * 0.5               # the gear's ends have rubbed a faint ring
    t = t - 1.8 * grime + 0.6 * swept
    rust = matched(np.dstack([t, t * 0.97 + 0.1 * blot, t * 0.9 - 0.15 * fleck]), RUST, panel) * PANEL_SHADE
    # Black iron: a faint hammered mottle, its rolled edges and rivet crowns rubbed brighter.
    ham = F.noise(rng, (n, n), 2.6, 2, 24)
    roll = np.exp(-((e - 0.041) / 0.012) ** 2) + 0.6 * np.exp(-((e - e_open) / 0.004) ** 2)
    rivets = np.zeros((n, n), np.float32)
    rx, rz = PW - RIVET_E, PH - RIVET_E
    for cx, cz in [(sx * rx, sz * rz) for sx in (-1, 0, 1) for sz in (-1, 0, 1) if sx or sz]:
        d = np.hypot(X - cx, Z - cz) / RIVET_R
        rivets = np.maximum(rivets, np.sqrt(np.clip(1 - d * d, 0, 1)))
    tone = 0.3 * ham + 0.8 * roll + 1.6 * rivets ** 2
    iron_v = matched(tone, IRON, ~panel)
    hue = np.array([0.93, 0.98, 1.07])                              # the game's iron leans blue-grey
    iron = np.clip(np.maximum(iron_v, 0.24 * rivets ** 1.5)[..., None] * hue, 0, 1)
    albedo = np.where(panel[..., None], rust, iron)
    H = np.where(panel, 0.35 + 0.12 * blot + 0.08 * flake - 0.1 * (fleck < -1.2), 0.6 + 0.01 * ham)
    H = np.maximum(H, 0.6 + 0.4 * rivets)
    rough = np.where(panel, 0.86 - 0.1 * swept, 0.3 - 0.08 * roll - 0.1 * rivets + 0.04 * ham)
    metal = np.where(panel, 0.15 + 0.3 * swept, 0.82)
    ao = np.where(panel, 1 - 0.45 * grime, 1.0 - 0.25 * np.exp(-((e - e_open) / 0.003) ** 2))
    return dict(repeat=2 * PW, depth=0.004, albedo=albedo, H=H, rough=np.clip(rough, 0, 1), metal=metal, ao=ao)


def bronze(rng):
    """Polished bronze: one warm metal colour, faintly mottled, a little duller in patches."""
    n = 256
    patch = F.noise(rng, (n, n), 2.4, 1, 10)
    cast = F.noise(rng, (n, n), 1.4, 12, 80)
    tone = 1 + 0.05 * patch + 0.03 * cast
    albedo = np.clip(BRONZE_F0 * tone[..., None], 0, 1)
    return dict(repeat=0.2, depth=0.0004, albedo=albedo, H=np.full((n, n), 0.5, np.float32),
                rough=np.clip(0.3 + 0.06 * patch, 0, 1), metal=np.ones((n, n), np.float32), ao=np.ones((n, n), np.float32))


def wood(rng):
    """Oak worn by hands: grain running down the picture (v), darker streaks, a slight polish."""
    n = 512
    v, u = (np.mgrid[0:n, 0:n] + 0.5) / n
    warp = F.noise(rng, (n, n), 3.0, 1, 6)
    rings = np.sin(2 * np.pi * (u * 56 + 0.18 * warp + 0.04 * F.noise(rng, (n, n), 2.0, 2, 16)))
    late = np.clip(rings, 0, 1) ** 8
    streak = blur(F.noise(rng, (n, n), 1.0, 30, 200), 1)
    streak = np.apply_along_axis(lambda c: np.convolve(np.pad(c, 24, mode='wrap'), np.ones(49) / 49, 'valid'), 0, streak)
    pores = F.noise(rng, (n, n), 0.4, 120, 256)
    t = -0.35 * late + 0.9 * streak + 0.2 * warp - 0.2 * (pores < -1.5)
    col = np.dstack([t, t * 0.98, t * 0.94])
    albedo = matched(col, WOOD)
    H = 0.5 - 0.25 * late + 0.1 * streak - 0.12 * (pores < -1.5)
    return dict(repeat=0.4, depth=0.0012, albedo=albedo, H=H, wood=True, rough=np.clip(0.74 + 0.08 * late - 0.05 * streak, 0, 1),
                metal=np.zeros((n, n), np.float32), ao=1 - 0.15 * late)


def steel(rng):
    """Worn steel: fine turning marks round the band (u), dull patches, dirt in the scratches."""
    n = 256
    v, u = (np.mgrid[0:n, 0:n] + 0.5) / n
    turn = F.noise(rng, (n, n), 0.8, 40, 128)
    turn = np.apply_along_axis(lambda r: np.convolve(np.pad(r, 16, mode='wrap'), np.ones(33) / 33, 'valid'), 1, turn)
    dull = F.noise(rng, (n, n), 2.4, 1, 10)
    scratch = F.noise(rng, (n, n), 0.4, 60, 128)
    t = 0.5 * turn + 0.35 * dull - 0.3 * (scratch < -1.6)
    tone = matched(t, STEEL)
    albedo = np.clip(np.dstack([tone * 0.98, tone * 0.99, tone]), 0, 1)
    return dict(repeat=0.3, depth=0.0006, albedo=albedo, H=0.5 + 0.2 * turn, metal=np.full((n, n), 0.5, np.float32),
                rough=np.clip(0.33 + 0.12 * dull + 0.1 * (scratch < -1.6), 0, 1), ao=np.ones((n, n), np.float32))


PICTURES = {'lever_housing': housing, 'lever_bronze': bronze, 'lever_wood': wood, 'lever_steel': steel}
MATERIALS = {
    'housing': dict(picture='lever_housing', repeat=None),
    'bronze': dict(picture='lever_bronze', repeat=0.2),
    'wood': dict(picture='lever_wood', repeat=0.4, colour=[0.68, 0.54, 0.46]),
    # Both woods redder and the axle's darker, as the game's are under its light (linear factors).
    'axle': dict(picture='lever_wood', repeat=0.4, colour=[0.56, 0.47, 0.42]),
    'steel': dict(picture='lever_steel', repeat=0.3),
}


# --- Shapes -----------------------------------------------------------------------------------

def housing_uv(p):
    return np.stack([(p[:, 0] + PW) / (2 * PW), (PH - p[:, 2]) / (2 * PH)], 1)


def build_housing():
    mesh = F.Mesh()
    corners = lambda hx, hz, y: np.array([[-hx, y, -hz], [hx, y, -hz], [hx, y, hz], [-hx, y, hz]])
    rings = [corners(*r) for r in RINGS]
    # Each band's outward normal per side, then each ring's normal per side (shared where it is rounded).
    band_n = []
    for a, b in zip(rings, rings[1:]):
        ns = []
        for s in range(4):
            q = np.array([a[s], a[(s + 1) % 4], b[(s + 1) % 4], b[s]])
            n = F.newell(q)
            ns.append(n if n[1] < 0 else -n)       # every face of it looks forward
        band_n.append(ns)
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for s in range(4):
            q = [a[s], a[(s + 1) % 4], b[(s + 1) % 4], b[s]]
            n = band_n[i][s]
            na = (n + band_n[i - 1][s]) if i in SMOOTH and i > 0 else n
            nb = (n + band_n[i + 1][s]) if (i + 1) in SMOOTH else n
            na, nb = na / np.linalg.norm(na), nb / np.linalg.norm(nb)
            P = np.array(q); N = np.array([na, na, nb, nb]); U = housing_uv(P)
            for t in ((0, 1, 2), (0, 2, 3)):
                tri(mesh, 'housing', P[list(t)], N[list(t)], U[list(t)])
    p = rings[-1]
    U = housing_uv(p)
    for t in ((0, 1, 2), (0, 2, 3)):
        tri(mesh, 'housing', p[list(t)], [0, -1.0, 0], U[list(t)])
    return mesh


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


def rod(mesh, a, b, w, ends, facets=4):
    """A rounded rod from a to b across the wheel's face, its back on the wheel's back: a half ellipse in section,
    smooth round; `ends` closes it at a and at b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.linalg.norm(b - a); s = np.array([-d[1], d[0]])
    r, h = w / 2, w / 2 * ROUND
    th = np.linspace(0, np.pi, facets + 1)
    off = [(np.cos(t) * r, np.sin(t) * h) for t in th]
    nor = [np.array([np.cos(t) / r, np.sin(t) / h]) for t in th]
    at = lambda c, k: np.array([c[0] + s[0] * off[k][0], YB - off[k][1], c[1] + s[1] * off[k][0]])
    n3 = lambda k: np.array([s[0] * nor[k][0], -nor[k][1], s[1] * nor[k][0]])
    L = np.linalg.norm(b - a); rep = MATERIALS['bronze']['repeat']
    for k in range(facets):
        P = np.array([at(a, k), at(b, k), at(b, k + 1), at(a, k + 1)])
        N = np.array([n3(k), n3(k), n3(k + 1), n3(k + 1)])
        U = np.array([(0, k), (L, k), (L, k + 1), (0, k + 1)]) * [1 / rep, r * np.pi / facets / rep]
        for t in ((0, 1, 2), (0, 2, 3)):
            tri(mesh, 'bronze', P[list(t)], N[list(t)], U[list(t)])
    for c, out, on in ((a, -d, ends[0]), (b, d, ends[1])):
        if on:
            ring = [at(c, k) for k in range(facets + 1)]
            U = [(o[0] / rep, o[1] / rep) for o in off]
            for k in range(1, facets):
                tri(mesh, 'bronze', [ring[0], ring[k], ring[k + 1]], [out[0], 0, out[1]], [U[0], U[k], U[k + 1]])


def dome(mesh, R, H, sides, rings=3):
    """The hub: a smooth dome on the wheel's back."""
    rep = MATERIALS['bronze']['repeat']
    ph = np.pi / 8 + np.arange(sides + 1) / sides * 2 * np.pi
    el = np.linspace(0, np.pi / 2, rings + 1)
    def at(i, k):
        c, s = np.cos(ph[i]), np.sin(ph[i])
        rr, yy = R * np.cos(el[k]), H * np.sin(el[k])
        n = np.array([c * np.cos(el[k]) / R, -np.sin(el[k]) / H, s * np.cos(el[k]) / R])
        p = np.array([c * rr, YB - yy, s * rr])
        return p, n, (p[0] / rep, -p[2] / rep)
    for i in range(sides):
        for k in range(rings):
            q = [at(i, k), at(i + 1, k), at(i + 1, k + 1), at(i, k + 1)]
            for t in ((0, 1, 2), (0, 2, 3)):
                tri(mesh, 'bronze', [q[j][0] for j in t], [q[j][1] for j in t], [q[j][2] for j in t])


def build_gear():
    mesh = F.Mesh()
    for k in range(2):      # the straight spokes, two rods right across
        d = np.array([np.cos(k * np.pi / 2), np.sin(k * np.pi / 2)]) * SPOKE_R
        rod(mesh, -d, d, SPOKE_W, (True, True))
    for k in range(4):
        a = np.pi / 4 + k * np.pi / 2
        d = np.array([np.cos(a), np.sin(a)]); s = np.array([-d[1], d[0]])
        rod(mesh, d * 0.02, d * DIAG_REACH, DIAG_W, (False, False))
        c = d * (DIAG_REACH + T_W / 2 - 0.004)
        rod(mesh, c - s * T_LEN / 2, c + s * T_LEN / 2, T_W, (True, True), facets=3)
    dome(mesh, HUB_R, HUB_H, 8)
    return mesh


def lathe(mesh, prof, sides, frame, phase=0.0, caps=()):
    """A round body turned from `prof`, [(along, radius, material, smooth)], along the frame's first axis, round
    its other two from its origin. Picture: u round, v along, in each material's repeats. `caps`: the profile's
    ends closed flat (0 the first, -1 the last)."""
    o, ax, b1, b2 = (np.asarray(x, float) for x in frame)
    ang = phase + np.arange(sides + 1) / sides * 2 * np.pi
    for j in range(len(prof) - 1):
        (s0, r0, mat, _), (s1, r1, _, _) = prof[j], prof[j + 1]
        rep = MATERIALS[mat]['repeat']
        slope = np.arctan2(r0 - r1, s1 - s0)
        for i in range(sides):
            quad = []
            for k in (i, i + 1):
                rad = np.cos(ang[k]) * b1 + np.sin(ang[k]) * b2
                for s, r in ((s0, r0), (s1, r1)):
                    n = rad * np.cos(slope) + ax * np.sin(slope)
                    quad.append((o + ax * s + rad * r, n, ((ang[k] - phase) * max(r0, r1) / rep, -s / rep)))
            a0, a1, b0_, b1_ = quad
            for t in ((a0, b0_, b1_), (a0, b1_, a1)):
                tri(mesh, mat, [q[0] for q in t], [q[1] for q in t], [q[2] for q in t])
    for end in caps:
        s, r, mat, _ = prof[end]
        out = -ax if end == 0 else ax
        rep = MATERIALS[mat]['repeat']
        ring = [o + ax * s + (np.cos(x) * b1 + np.sin(x) * b2) * r for x in ang[:-1]]
        uv = [((np.cos(x) * r) / rep, (np.sin(x) * r) / rep) for x in ang[:-1]]
        for k in range(1, sides - 1):
            tri(mesh, mat, [ring[0], ring[k], ring[k + 1]], out, [uv[0], uv[k], uv[k + 1]])


def build_arm():
    mesh = F.Mesh()
    y, z = AXIS
    # The axle along x: steel bands at both ends, oak between, each step a short bevel.
    prof = [(AX0, R_BAND, 'steel', 0), (AX0 + BAND, R_BAND, 'steel', 0), (AX0 + BAND + STEP, R_WOOD, 'axle', 0),
            (AX1 - BAND - STEP, R_WOOD, 'steel', 0), (AX1 - BAND, R_BAND, 'steel', 0), (AX1, R_BAND, 'steel', 0)]
    lathe(mesh, prof, 8, ((0, y, z), (1, 0, 0), (0, 1, 0), (0, 0, 1)), phase=np.pi / 8, caps=(0, -1))
    # The handle up z from inside the left band: oak swelling to the grip, a steel ferrule and a domed cap.
    hp = [(H0, R_FOOT, 'wood', 0), (H1, R_TOP, 'steel', 0), (FERRULE, R_FERRULE, 'steel', 0)]
    lathe(mesh, hp, 6, ((HX, y, 0), (0, 0, 1), (1, 0, 0), (0, 1, 0)), phase=np.pi / 6)
    top = np.array([HX, y, FERRULE + 0.007])
    a = np.pi / 6 + np.arange(7) / 6 * 2 * np.pi
    for i in range(6):
        P = [np.array([HX + R_FERRULE * np.cos(a[k]), y + R_FERRULE * np.sin(a[k]), FERRULE]) for k in (i, i + 1)] + [top]
        N = [np.array([np.cos(a[k]) * 0.5, np.sin(a[k]) * 0.5, 0.87]) for k in (i, i + 1)] + [np.array([0, 0, 1.0])]
        U = [((p[0] - HX) / 0.3, (p[1] - y) / 0.3) for p in P]
        tri(mesh, 'steel', P, N, U)
    return mesh


def triangles(mesh):
    return sum(len(x) for vs in mesh.parts.values() for x in vs[0]) // 3


PARTS = {HOUSING: build_housing, ARM: build_arm, GEAR: build_gear}


def manifest(pack):
    """The lever's [[model]] tables, replacing this script's earlier ones (keeping their fingerprints), before
    the first variant table."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    prints = {}
    for id in PARTS:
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

''' for id in PARTS)
    at = t.find('\n[[variant')
    t = t[:at + 1] + add + t[at + 1:] if at >= 0 else t.rstrip() + '\n\n' + add.rstrip() + '\n'
    open(path, 'w').write(t)


if __name__ == '__main__':
    pack = sys.argv[1]
    F.TOOL, F.OUT, F.MATERIALS = TOOL, OUT, MATERIALS
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    for k, (name, paint) in enumerate(PICTURES.items()):
        F.save(pack, name, paint(np.random.default_rng(261 + k)))
    for id, build in PARTS.items():
        mesh = build()
        n = triangles(mesh)
        print(id, n, 'triangles, limit', LIMITS[id])
        if n > LIMITS[id]:
            sys.exit(f'{id} has {n} triangles, over {LIMITS[id]}')
        F.write_gltf(os.path.join(pack, OUT, f'{id}.gltf'), mesh, weld=True)
    manifest(pack)
