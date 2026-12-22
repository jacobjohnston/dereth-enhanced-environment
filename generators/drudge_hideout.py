# The Drudge Hideout's props built anew, each drawn everywhere the game places it and keeping retail's outline,
# footprint and hue within five times retail's triangles: the cooking gear 0x02000345 (a tripod of lashed poles, a
# rope, an iron bail and a pot of gruel that simmers by glTF extras.brew) and the fire pit 0x02000354 under it, with
# an ember light of its own. Shapes come from measurements of the game's models. Every picture is painted from code in the game's colours
# (each channel's 2, 10, 50, 90 and 98% texels, measured once and kept in MATCH), so no pixel of the game's is kept.
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
# drudge_hideout.py <pack folder>
import os, re, subprocess, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import lean_pictures
import braziers as Bz
import aged_furniture as A

TOOL = 'drudge_hideout.py'
OUT = 'drudge'
UP = np.array([0.0, 0.0, 1.0])

# --- Colours ----------------------------------------------------------------------------------

# The game's colours (sRGB): each channel's 2, 10, 50, 90 and 98% texels in the picture named.
MATCH = {
    # The tripod's poles, 0x050010C6 above its iron feet, and the feet below.
    'legwood': [[0.086, 0.043, 0.016], [0.153, 0.09, 0.02], [0.263, 0.173, 0.043], [0.416, 0.278, 0.161], [0.42, 0.337, 0.165]],
    'legshoe': [[0.086, 0.098, 0.078], [0.125, 0.145, 0.149], [0.255, 0.298, 0.255], [0.373, 0.455, 0.384], [0.447, 0.525, 0.467]],
    # The pot's sides, 0x050010C4, and its bail and foot, 0x050010C3.
    'potiron': [[0.086, 0.098, 0.078], [0.173, 0.208, 0.165], [0.337, 0.349, 0.322], [0.467, 0.522, 0.471], [0.6, 0.655, 0.588]],
    'bail': [[0.118, 0.145, 0.149], [0.188, 0.216, 0.18], [0.294, 0.341, 0.322], [0.447, 0.494, 0.467], [0.502, 0.557, 0.486]],
    # The rope it hangs by, 0x0500272A, and the gruel, 0x050010C7.
    'cookrope': [[0.224, 0.173, 0.063], [0.306, 0.243, 0.125], [0.42, 0.365, 0.255], [0.58, 0.525, 0.388], [0.647, 0.588, 0.451]],
    'gruel': [[0.357, 0.275, 0.098], [0.42, 0.337, 0.161], [0.549, 0.459, 0.184], [0.631, 0.549, 0.259], [0.725, 0.569, 0.322]],
}
A.MATCH.update(MATCH)
# The tripod's poles: the middle of a pole and its darker foot, from 0x050010C6.
A.WOOD['tripod'] = ((0.36, 0.24, 0.075), (0.13, 0.08, 0.025))

# --- Pictures ---------------------------------------------------------------------------------


# A metal's colour is what it reflects, so iron drawn as metal is painted this much lighter than the game's flat
# iron, or the dungeons' dark rooms leave it black (the lantern's metal, 2026-12).
METAL_LIFT = 2.1
# The pot, bail and feet start lighter than the bands, and their room's ember light falls on them.
POT_LIFT = 1.45


def toned(m, key, lift=1.0):
    """The picture's brightness (the mean of its channels) scaled so its middle is the game's middle texel for `key`
    (times `lift`), its own hue and its own contrast kept: matching every percentile stretched a quiet picture into
    blotches."""
    lum = m['albedo'].mean(-1)
    target = np.array(A.MATCH[key]).mean(-1)[2] * lift
    m['albedo'] = np.clip(m['albedo'] * target / max(np.median(lum), 1e-4), 0, 1)
    return m


def hammered(rng, key, rivets=0, grooves=()):
    """Hammered iron round a pot or a rod (u round, v along): broad shallow dents, a little rust in patches, with
    `grooves` turned round it at those shares of its height and with `rivets`, a riveted band near its top with
    that many brass rivets each tile; the game's brightness for `key`, lifted as metal, in its grey-green."""
    n = 256
    v, u = (np.mgrid[0:n, 0:n] + 0.5) / n
    dents = F.noise(rng, (n, n), 2.6, 3, 24)
    fine = F.noise(rng, (n, n), 1.0, 30, 120)
    rust = np.clip(F.noise(rng, (n, n), 2.6, 2, 16) - 1.8, 0, 1) * 0.6
    H = 0.5 + 0.08 * dents + 0.02 * fine
    shade = 0.92 + 0.06 * dents + 0.03 * fine
    for g in grooves:
        w = np.exp(-((v - g) / 0.018) ** 2)
        H -= 0.25 * w
        shade = shade * (1 - 0.45 * w) + 0.25 * np.exp(-((v - g + 0.03) / 0.012) ** 2)
    col = F.hexc('#5a675e') * shade[..., None]
    col = col * (1 - 0.4 * rust[..., None]) + np.array([0.3, 0.16, 0.07]) * 0.4 * rust[..., None]
    metal = np.full((n, n), 0.85) - 0.6 * rust
    m = dict(repeat=None, depth=0.003, albedo=np.clip(col, 0, 1), H=H, rough=np.clip(0.5 + 0.06 * dents + 0.35 * rust, 0, 1),
             metal=metal, ao=np.full((n, n), 1.0))
    m = toned(m, key, POT_LIFT)
    if rivets:
        band = F.smooth((v - 0.1) / 0.02) * (1 - F.smooth((v - 0.28) / 0.02))
        m['H'] = m['H'] + 0.08 * band
        for k in range(rivets):
            d = np.hypot((u - (k + 0.5) / rivets) * rivets / 2, v - 0.19) / 0.05
            on = d < 1
            dome = np.sqrt(np.clip(1 - d * d, 0, 1))
            m['H'] = np.where(on, np.maximum(m['H'], 0.7 + 0.3 * dome), m['H'])
            m['albedo'] = np.where(on[..., None], np.array([0.78, 0.6, 0.3]) * (0.7 + 0.4 * dome)[..., None], m['albedo'])
            m['rough'] = np.where(on, 0.35, m['rough'])
            m['metal'] = np.where(on, 1.0, m['metal'])
    return m


def scorched(rng, m):
    """A pot long over the fire (v 0 at its rim, 1 at its bottom): soot from its bottom up in a ragged edge, dull and
    flaking, a band of heat-tinted bronze and blue above it, scratches round it, its rim worn bright and the rest
    dulled."""
    n = m['H'].shape[0]
    v, u = (np.mgrid[0:n, 0:n] + 0.5) / n
    edge = 0.42 + 0.07 * F.noise(rng, (n, n), 2.4, 2, 14) + 0.015 * F.noise(rng, (n, n), 1.2, 20, 80)
    soot = F.smooth((v - edge) / 0.12)
    flake = np.clip(F.noise(rng, (n, n), 1.4, 12, 60) - 1.2, 0, 1) * soot
    tint = np.exp(-((v - edge + 0.07) / 0.05) ** 2) * (1 - soot)
    hue = 0.5 + 0.5 * np.tanh(F.noise(rng, (n, n), 2.8, 2, 10))
    heat = np.array([0.55, 0.38, 0.2]) * hue[..., None] + np.array([0.26, 0.3, 0.42]) * (1 - hue[..., None])
    scratch = np.clip(F.noise(rng, (n, n // 8), 1.0, 2, 40) - 2.0, 0, 1)
    scratch = np.repeat(scratch, 8, axis=1) * (1 - soot)
    rim = F.smooth((0.05 - v) / 0.05)
    lum = m['albedo'].mean(-1, keepdims=True)
    col = m['albedo'] * (1 - 0.55 * tint[..., None]) + heat * lum * 1.3 * 0.55 * tint[..., None]
    col = col * (1 + 0.35 * scratch[..., None] + 0.3 * rim[..., None])
    black = np.array([0.045, 0.04, 0.035]) * (1 + 0.6 * F.noise(rng, (n, n), 1.8, 4, 40)[..., None] * 0.3)
    col = col * (1 - 0.9 * soot[..., None]) + black * 0.9 * soot[..., None]
    col = col * (1 - flake[..., None]) + m['albedo'] * 0.55 * flake[..., None]
    m['albedo'] = np.clip(col, 0, 1)
    m['H'] = m['H'] + 0.06 * soot * F.noise(rng, (n, n), 1.0, 20, 90) - 0.05 * flake - 0.03 * scratch
    m['rough'] = np.clip((m['rough'] + 0.2) * (1 - soot) + 0.95 * soot - 0.25 * scratch - 0.2 * rim, 0, 1)
    m['metal'] = np.clip(m['metal'] * (1 - 0.95 * soot) * (1 - 0.3 * tint), 0, 1)
    return m


def pole(rng):
    """A tripod pole laid by hand round it (u) and along it (v): round wood with its bark gone, grain running along
    it, darker towards its foot as the game's poles are."""
    m = A.board(rng, 'tripod', 0.3)
    n = m['H'].shape[0]
    m['albedo'] = np.transpose(m['albedo'], (1, 0, 2)); m['H'] = m['H'].T; m['ao'] = np.ones((n, n))
    v = (np.arange(n) + 0.5) / n
    m['albedo'] = m['albedo'] * (1 - 0.45 * F.smooth((0.45 - v) / 0.45))[:, None, None]
    m['knot'] = None
    return A.matched(m, 'legwood')


def cookrope(rng):
    """The rope the pot hangs by: three strands, as the pack's other ropes, in the game's rope colours."""
    return A.matched(A.rope(rng), 'cookrope')


def gruel(rng):
    """Thick gruel seen from above: a smooth porridge in soft swells, a few swollen grains and husks in it, a skin
    a little darker in the hollows, in the game's yellow-brown."""
    n = 256
    swell = F.smooth(F.noise(rng, (n, n), 3.0, 2, 12) * 0.4 + 0.5)
    grains = np.clip(F.noise(rng, (n, n), 0.5, 30, 100) - 2.1, 0, 1)
    husks = np.clip(F.noise(rng, (n, n), 0.5, 30, 100) - 2.3, 0, 1)
    H = 0.7 * swell + 0.2 * grains
    shade = 0.86 + 0.18 * swell + 0.25 * grains - 0.35 * husks
    col = np.array([0.55, 0.46, 0.19]) * shade[..., None]
    m = dict(repeat=0.5, depth=0.003, albedo=np.clip(col, 0, 1), H=H, rough=np.clip(0.3 + 0.25 * husks, 0, 1),
             metal=np.zeros((n, n)), ao=0.88 + 0.12 * swell)
    return toned(m, 'gruel')


PICTURES = {
    'pole': (pole, 4),
    'legshoe': (lambda rng: hammered(rng, 'legshoe'), 5),
    'pot': (lambda rng: scorched(rng, hammered(rng, 'potiron', grooves=(0.42, 0.68))), 6),
    'bail': (lambda rng: hammered(rng, 'bail'), 7),
    'cookrope': (cookrope, 8),
    'gruel': (gruel, 9),
}
MATERIALS = {
    'pole': dict(picture='pole', repeat=None),
    'legshoe': dict(picture='legshoe', repeat=None),
    'pot': dict(picture='pot', repeat=None),
    'bail': dict(picture='bail', repeat=None),
    'cookrope': dict(picture='cookrope', repeat=None),
    # Simmering: slowly stirred, bubbles rising and bursting, no colour change.
    'gruel': dict(picture='gruel', repeat=0.5, brew=dict(swirl=0.15, boil=0.45)),
    'coals': dict(picture='coals', repeat=0.6, glow=1.0),
    # The pit's stone, the fire bowls' granular stone in the colours of the game's pit picture 0x05000E21.
    'pitstone': dict(picture='pitstone', repeat=1.0),
}

# --- The cooking gear -------------------------------------------------------------------------

APEX = np.array([0.0, -0.01, 2.99])
FEET = [np.array([-0.81, 0.455, 0.0]), np.array([0.81, 0.455, 0.0]), np.array([0.0, -0.95, 0.0])]
POT = np.array([0.0, -0.02])


def rod(mesh, mat, pts, r, sides, rs=None, length=1.0, cap=False, phase=0.0):
    """A round rod through `pts`, `sides` sides, its radius r (or rs, one a point), its picture laid once round it
    and `length` along it; closed at its last point with `cap`."""
    pts = [np.asarray(p, float) for p in pts]
    rs = rs or [r] * len(pts)
    run = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])])])
    rings = []
    for k, p in enumerate(pts):
        t = pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]
        t /= np.linalg.norm(t)
        s = np.cross(t, UP if abs(t[2]) < 0.95 else np.array([1.0, 0, 0])); s /= np.linalg.norm(s)
        d = np.cross(s, t)
        ang = phase + np.arange(sides + 1) / sides * 2 * np.pi
        rings.append([p + rs[k] * (np.cos(x) * s + np.sin(x) * d) for x in ang])
    for k in range(len(pts) - 1):
        for i in range(sides):
            q = [rings[k][i], rings[k][i + 1], rings[k + 1][i + 1], rings[k + 1][i]]
            v0, v1 = run[k] / run[-1] * length, run[k + 1] / run[-1] * length
            mesh.face(mat, q, np.mean(q, 0) - (pts[k] + pts[k + 1]) / 2, [(i / sides, v0), ((i + 1) / sides, v0), ((i + 1) / sides, v1), (i / sides, v1)])
    if cap:
        mesh.face(mat, rings[-1][:-1], pts[-1] - pts[-2])


def cooking():
    """The cooking gear 0x02000345: three poles lashed where they cross at the game's apex, shod in iron, a rope down
    to a bundle of it wound round the bail of an iron pot on the game's outline, and gruel in the pot that simmers."""
    mesh = F.Mesh()
    for f in FEET:
        up = APEX - f
        top = APEX + up / np.linalg.norm(up) * 0.16
        shoe = f + up / np.linalg.norm(up) * 0.45
        rod(mesh, 'legshoe', [f, shoe], 0.0, 6, rs=[0.1, 0.092])
        rod(mesh, 'pole', [shoe - up / np.linalg.norm(up) * 0.02, top], 0.0, 6, rs=[0.084, 0.04], length=1, cap=True)
    # The lashing round the three where they cross.
    rod(mesh, 'cookrope', [APEX - [0, 0, 0.2], APEX + [0, 0, 0.02]], 0.105, 6, length=0.6)
    # The bail: an arc from the pot's ears across its middle up to the rope.
    ear = np.array([0.22, 0.33]); ear = ear / np.linalg.norm(ear) * 0.45
    # The rope down to a bundle of it wound round the bail's top, so the pot hangs from it.
    rod(mesh, 'cookrope', [APEX - [0, 0, 0.18], [0.0, -0.02, 1.69]], 0.014, 5, length=8)
    along = np.array([*(ear / np.linalg.norm(ear)), 0.0])
    top = np.array([*POT, 1.67])
    rod(mesh, 'cookrope', [top - along * 0.08, top, top + along * 0.08], 0.0, 5, rs=[0.018, 0.036, 0.018], length=1.5)
    arc = [np.array([*(POT + ear * np.cos(a)), 1.19 + 0.48 * np.sin(a)]) for a in np.linspace(0, np.pi, 8)]
    rod(mesh, 'bail', arc, 0.009, 3, length=4)
    # The pot: a flared iron body on the game's outline, a rolled rim, its inside wall down past the gruel, and the
    # gruel lying 4 cm under the rim, its swell below the rim.
    prof = [(0.0, 0.52), (0.2, 0.57), (0.32, 0.74), (0.405, 1.0), (0.47, 1.2), (0.44, 1.215), (0.415, 1.12)]
    mesh_lathe(mesh, 'pot', prof, 10, POT)
    mesh.disc('gruel', tuple(POT), 0.428, 1.15, 10, rise=0.025)
    return mesh


def mesh_lathe(mesh, mat, prof, sides, centre):
    """A round body turned from `prof`, (radius, height) pairs, its picture laid once round it and once up it."""
    ang = np.arange(sides + 1) / sides * 2 * np.pi
    run = np.concatenate([[0], np.cumsum([np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(prof, prof[1:])])])
    for k in range(len(prof) - 1):
        (r0, z0), (r1, z1) = prof[k], prof[k + 1]
        for i in range(sides):
            pts = [(centre[0] + r * np.cos(a), centre[1] + r * np.sin(a), z) for (r, z) in ((r0, z0), (r1, z1)) for a in (ang[i], ang[i + 1])]
            q = [pts[0], pts[1], pts[3], pts[2]]
            if r0 == 0:
                q = [pts[0], pts[3], pts[2]]
            mid = np.mean(q, 0)
            out = np.array([mid[0] - centre[0], mid[1] - centre[1], 0.0])
            # The rim's inside faces in.
            if r1 < r0 and z1 <= z0:
                out = -out
            elif r1 < r0:
                out = out + np.array([0, 0, 1.0])
            v0, v1 = 1 - run[k] / run[-1], 1 - run[k + 1] / run[-1]
            uv = [(i / sides, v0), ((i + 1) / sides, v0), ((i + 1) / sides, v1), (i / sides, v1)]
            if r0 == 0:
                uv = [uv[0], uv[2], uv[3]]
            mesh.face(mat, q, out, uv)


# --- The fire pit ---------------------------------------------------------------------------

# The game's pit: a ring of stone from 0.62 m out on the floor to 0.5 m at its top, 0.25 m up, round its coals.
# The coals' heap: how far out its edge runs under the stones, and the height of that edge, metres.
COALS_R, COALS_FOOT = 0.43, 0.16
# Its boulders: how many round the ring, how far out their middles stand, and their half sizes round the ring, out
# from it and up, metres. They close over the game's ring everywhere.
BOULDERS, RING, HALF = 10, 0.47, (0.24, 0.17, 0.26)


def boulder(mesh, rng, centre, heading, half):
    """A rounded boulder sunk in the floor: an icosahedron stretched to `half` (round, out, up), its points pushed in
    and out a little, smooth-shaded; its five faces wholly under the floor left out."""
    t = (1 + 5 ** 0.5) / 2
    top, bot = np.array([0, 0, 1.0]), np.array([0, 0, -1.0])
    up = [np.array([0.894 * np.cos(k * 2 * np.pi / 5), 0.894 * np.sin(k * 2 * np.pi / 5), 0.447]) for k in range(5)]
    lo = [np.array([0.894 * np.cos((k + 0.5) * 2 * np.pi / 5), 0.894 * np.sin((k + 0.5) * 2 * np.pi / 5), -0.447]) for k in range(5)]
    tris = [(top, up[k], up[(k + 1) % 5]) for k in range(5)]
    tris += [(up[k], lo[k], up[(k + 1) % 5]) for k in range(5)] + [(up[(k + 1) % 5], lo[k], lo[(k + 1) % 5]) for k in range(5)]
    c, s_ = np.cos(heading), np.sin(heading)
    rot = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]])
    scale = np.array(half)
    bump = {}
    def place(p):
        key = tuple(np.round(p, 3))
        if key not in bump:
            bump[key] = 1 + rng.uniform(-0.12, 0.12)
        q = p * bump[key]
        # A flatter top, as river stones and field stones are.
        q = q * [1, 1, 0.72 if p[2] > 0.9 else 0.95 if p[2] > 0.4 else 1]
        world = centre + rot @ (q * scale)
        normal = rot @ (p / scale); normal /= np.linalg.norm(normal)
        return world, normal
    for tri in tris:
        pts, ns = zip(*(place(p) for p in tri))
        pts, ns = np.array(pts), np.array(ns)
        n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        if np.dot(n, pts.mean(0) - centre) < 0:
            pts, ns = pts[::-1], ns[::-1]
            n = -n
        uv = F.project(pts, n / np.linalg.norm(n), MATERIALS['pitstone']['repeat'])
        mesh.add('pitstone', pts, ns, uv)


def pit():
    """The fire pit 0x02000354 built anew as a natural ring of rounded stones on the game's footprint, closing over
    the game's own ring, and the glowing coals heaped inside, their edge running under the stones."""
    mesh = F.Mesh()
    # The heap's edge runs under the stones' inner faces, so the coals meet the stones all round.
    outline = [(COALS_R * np.cos(a), COALS_R * np.sin(a)) for a in np.arange(12) / 12 * 2 * np.pi]
    Bz.mound(mesh, outline, COALS_FOOT, (0.0, 0.0, 0.38), rise=0.75, seed=354, steps=((0.78, 0.5), (0.42, 0.85)))
    rng = np.random.default_rng(3541)
    for k in range(BOULDERS):
        a = (k + rng.uniform(-0.12, 0.12)) / BOULDERS * 2 * np.pi
        size = rng.uniform(0.9, 1.1)
        half = (HALF[0] * size, HALF[1] * rng.uniform(0.95, 1.05), HALF[2] * size)
        boulder(mesh, rng, np.array([RING * np.cos(a), RING * np.sin(a), 0.1]), a + np.pi / 2 + rng.uniform(-0.2, 0.2),
                (half[0], half[1], half[2]))
    return mesh


# --- The seed bag and the book ---------------------------------------------------------------

# The developer's Gemini pictures (drudge_hideout/): the sack's colour, height and normal panels side by side on the
# game's layout, the book's cover with its spine strip on the left and the spine on its own, each cut down to 512.
GEMINI = os.path.join(HERE, 'drudge_hideout')
# The game's mean colour (sRGB) of the seed bag 0x05000F90, the cover's cloth 0x05000ACE and the spine 0x05000ACD.
MEAN = {'sack': (0.404, 0.36, 0.16), 'cloth': (0.11, 0.15, 0.172), 'spine': (0.299, 0.332, 0.438)}


def load(name, crop=None, grey=False):
    """A picture of drudge_hideout/ (cut to `crop`, a magick geometry) as floats 0..1."""
    args = ['magick', os.path.join(GEMINI, name)] + (['-crop', crop, '+repage'] if crop else [])
    w, h = map(int, subprocess.run(args + ['-format', '%w %h', 'info:'], capture_output=True, text=True, check=True).stdout.split())
    raw = subprocess.run(args + ['-colorspace', 'gray' if grey else 'sRGB', '-depth', '16', '-endian', 'MSB', 'gray:-' if grey else 'rgb:-'],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, '>u2').astype(np.float32) / 65535
    return a.reshape(h, w) if grey else a.reshape(h, w, 3)


def meaned(albedo, key, where=None):
    """Each channel scaled so its mean (over `where`) is the game's for `key`, within a third either way."""
    w = np.ones(albedo.shape[:2], bool) if where is None else where
    gain = np.clip(np.array(MEAN[key]) / np.maximum(albedo[w].mean(0), 1e-4), 0.67, 1.5)
    return np.clip(albedo * gain, 0, 1)


def brass(a):
    """How much each texel is brass or gold leaf: warm and bright."""
    warm = a[..., 0] - a[..., 2]
    return F.smooth((warm - 0.08) / 0.12) * F.smooth((a.mean(-1) - 0.2) / 0.15)


def sackcloth(rng):
    """The seed bag's burlap and its tie from the Gemini sheet: its colour panel in the game's mean colour, its
    height panel as the height."""
    col = meaned(load('sack.jpg', '512x1024+0+0'), 'sack')
    H = load('sack.jpg', '512x1024+512+0', grey=True)
    rope = F.smooth((H - 0.62) / 0.12) * np.exp(-((np.arange(1024)[:, None] / 1024 - 0.33) / 0.12) ** 2)
    return dict(repeat=None, depth=0.006, albedo=col, H=H, rough=np.clip(0.88 - 0.1 * rope, 0, 1),
                metal=np.zeros_like(H), ao=0.75 + 0.25 * F.smooth(H / 0.6))


def cover(rng):
    """The book's cloth cover from the Gemini picture, its board's part (right of the spine strip): the cloth in the
    game's mean colour, the brass corners metal and standing 1 mm proud."""
    a = load('book_cover.jpg', '432x512+80+0')
    b = brass(a)
    cloth = b < 0.2
    a = a * b[..., None] + meaned(a, 'cloth', cloth) * (1 - b[..., None])
    soft = ndimage.gaussian_filter(b, 1.5)
    H = 0.4 + 0.5 * soft + 0.06 * (a.mean(-1) - 0.15)
    return dict(repeat=None, depth=0.002, albedo=a, H=H, rough=0.85 - 0.5 * b, metal=b, ao=0.85 + 0.15 * soft)


def spine(rng):
    """The book's leather spine from the Gemini picture (along it u, round it v) in the game's mean colour, its gold
    leaf metal and pressed a little in."""
    a = load('book_spine.jpg')
    g = brass(a)
    a = a * g[..., None] + meaned(a, 'spine', g < 0.2) * (1 - g[..., None])
    H = 0.5 - 0.15 * ndimage.gaussian_filter(g, 1.0) + 0.1 * (a.mean(-1) - 0.3)
    return dict(repeat=None, depth=0.0015, albedo=a, H=H, rough=0.6 - 0.3 * g, metal=g, ao=np.ones_like(H))


def pages(rng):
    """The page block's edges (along them u, across the leaves v): cream leaves, a line at each, yellowed and
    greyed toward the boards, in the game's 0x05000DFB tone."""
    w, h = 256, 64
    v = (np.arange(h) + 0.5) / h
    leaf = 0.5 + 0.5 * np.cos(v * 2 * np.pi * 26 + 0.6 * F.noise(rng, (h, 1), 2.0, 1, 8)[:, 0])[:, None]
    wave = F.noise(rng, (h, w), 2.2, 1, 12)
    lines = np.clip(leaf + 0.15 * wave, 0, 1)
    dirt = F.smooth(np.abs(v - 0.5)[:, None] * 2 - 0.55) / 1 * 0.5 + 0.08 * np.clip(F.noise(rng, (h, w), 2.0, 2, 20), 0, None)
    col = np.array([0.6, 0.565, 0.43]) * (0.86 + 0.14 * lines[..., None]) * (1 - 0.35 * dirt[..., None])
    return dict(repeat=None, depth=0.0006, albedo=np.clip(col, 0, 1), H=0.5 + 0.5 * lines * 0.4, rough=np.full((h, w), 0.8),
                metal=np.zeros((h, w)), ao=0.9 + 0.1 * lines)


PICTURES.update({'sack': (sackcloth, 10), 'cover': (cover, 11), 'spine': (spine, 12), 'pages': (pages, 13)})
MATERIALS.update({'sack': dict(picture='sack', repeat=None), 'cover': dict(picture='cover', repeat=None),
                  'spine': dict(picture='spine', repeat=None), 'pages': dict(picture='pages', repeat=None)})

# The game's bag, measured: its picture laid front to back (x -0.25..0.25 across it) and down it by height, the
# tie at 0.61 m on v 0.26. Each ring: height, half widths (x, y) and how far its middle leans to +y, metres.
SACK_V = ([0.0, 0.28, 0.61, 0.82], [1.0, 0.66, 0.26, 0.0])
SACK = [(0.012, 0.19, 0.165, 0.0), (0.13, 0.243, 0.205, 0.0), (0.28, 0.25, 0.21, 0.0), (0.41, 0.185, 0.155, 0.0),
        (0.51, 0.11, 0.095, 0.005), (0.575, 0.05, 0.046, 0.01), (0.612, 0.03, 0.028, 0.012), (0.71, 0.08, 0.045, 0.07),
        (0.8, 0.11, 0.05, 0.11)]
# The neck's mouth turned in, and how far the gathered cloth inside it sinks, metres.
SACK_LIP, SACK_SINK = (0.785, 0.092, 0.036, 0.11), 0.07


def sack():
    """The seed bag 0x02000181: a burlap sack on the game's outline, round and lumpy where it is filled, tied at
    the neck under a ragged tuft whose mouth turns in over the gathered cloth, smooth-shaded."""
    mesh = F.Mesh()
    rng = np.random.default_rng(1810)
    n = 10
    ang = np.arange(n) / n * 2 * np.pi
    rings = SACK + [SACK_LIP]
    lump = 1 + rng.uniform(-0.045, 0.045, (len(rings), n))
    lump[-3:] = 1
    rag = rng.uniform(-0.014, 0.014, n)
    P = np.zeros((len(rings), n, 3))
    for k, (z, rx, ry, cy) in enumerate(rings):
        P[k, :, 0] = rx * np.cos(ang) * lump[k]
        P[k, :, 1] = cy + ry * np.sin(ang) * lump[k]
        P[k, :, 2] = z + (rag if k >= len(rings) - 2 else 0)
    # Smooth normals across the outside; the turned-in lip faces in and up.
    N = np.zeros_like(P)
    for k in range(len(rings) - 1):
        a = P[min(k + 1, len(rings) - 2)] - P[max(k - 1, 0)]
        t = np.roll(P[k], -1, 0) - np.roll(P[k], 1, 0)
        N[k] = np.cross(t, a)
    N[-1] = -N[-2] * [1, 1, 0] + [0, 0, 0.6 * np.linalg.norm(N[-2], axis=1).mean()]
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    def uv(p):
        return np.stack([(p[:, 0] + 0.25) / 0.5, np.interp(p[:, 2], *SACK_V)], 1)
    for k in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            q = np.array([P[k, i], P[k, j], P[k + 1, j], P[k + 1, i]]); m = np.array([N[k, i], N[k, j], N[k + 1, j], N[k + 1, i]])
            for t in ((0, 1, 2), (0, 2, 3)):
                tri, nt = q[list(t)], m[list(t)]
                if np.dot(np.cross(tri[1] - tri[0], tri[2] - tri[0]), nt.sum(0)) < 0:
                    tri, nt = tri[::-1], nt[::-1]
                mesh.add('sack', tri, nt, uv(tri))
    # The bottom, flat on the floor, and the gathered cloth sunk inside the mouth.
    for ring, mid, up in ((P[0], np.array([0.0, 0.0, 0.0]), -1.0), (P[-1], np.array([0.0, SACK_LIP[3], SACK_LIP[0] - SACK_SINK]), 1.0)):
        for i in range(n):
            tri = np.array([mid, ring[i], ring[(i + 1) % n]])
            nrm = np.cross(tri[1] - tri[0], tri[2] - tri[0])
            if nrm[2] * up < 0:
                tri = tri[::-1]
            mesh.add('sack', tri, np.repeat([[0, 0, up]], 3, 0), uv(tri))
    return mesh


# The game's book: x from its spine at -0.13 to its fore-edge at 0.14, y +-0.19, z -0.02 to 0.04 (metres). Its
# boards' thickness and how far they stand out past the leaves.
BOOK = (-0.13, 0.14, 0.19, -0.02, 0.04)
BOARD, LIP = 0.004, 0.004


def book():
    """The closed book 0x02000153: two cloth boards with brass corners standing a little past the leaves, the page
    block between them with its fore-edge sunk a little, and a rounded leather spine, on the game's box."""
    mesh = F.Mesh()
    x0, x1, y, z0, z1 = BOOK
    hinge = x0 + 0.012
    # The boards: the cover picture over each face, from the hinge to the fore-edge.
    for lo, hi, out in ((z0, z0 + BOARD, -1), (z1 - BOARD, z1, 1)):
        face = hi if out > 0 else lo
        c = [(hinge, -y, face), (x1, -y, face), (x1, y, face), (hinge, y, face)]
        mesh.face('cover', c, np.array([0, 0, out], float), [(0, 1), (1, 1), (1, 0), (0, 0)] if out > 0 else [(0, 0), (1, 0), (1, 1), (0, 1)])
        inner = lo if out > 0 else hi
        mesh.face('cover', [(hinge, -y, inner), (x1, -y, inner), (x1, y, inner), (hinge, y, inner)], np.array([0, 0, -out], float),
                  [(0, 0.02), (0.02, 0.02), (0.02, 0.0), (0, 0)])
        edge = [(0.0, 0.0), (0.02, 0.0), (0.02, 0.02), (0.0, 0.02)]
        mesh.face('cover', [(x1, -y, lo), (x1, y, lo), (x1, y, hi), (x1, -y, hi)], np.array([1.0, 0, 0]), edge)
        for s in (-1, 1):
            mesh.face('cover', [(hinge, s * y, lo), (x1, s * y, lo), (x1, s * y, hi), (hinge, s * y, hi)], np.array([0, s, 0.0]), edge)
    # The leaves: the fore-edge in two strips sunk 3 mm at its middle, the head and the tail.
    pz0, pz1, px1, py = z0 + BOARD, z1 - BOARD, x1 - LIP, y - LIP
    zm = (pz0 + pz1) / 2
    for (za, xa), (zb, xb), va, vb in (((pz0, px1), (zm, px1 - 0.003), 1.0, 0.5), ((zm, px1 - 0.003), (pz1, px1), 0.5, 0.0)):
        mesh.face('pages', [(xa, -py, za), (xa, py, za), (xb, py, zb), (xb, -py, zb)], np.array([1.0, 0, 0]),
                  [(0, va), (1, va), (1, vb), (0, vb)])
    for s in (-1, 1):
        prof = [(hinge, pz0), (px1, pz0), (px1 - 0.003, zm), (px1, pz1), (hinge, pz1)]
        pts = [(x, s * py, z) for x, z in prof]
        uvs = [((x - hinge) / (px1 - hinge), (pz1 - z) / (pz1 - pz0)) for x, z in prof]
        mesh.face('pages', pts, np.array([0, s, 0.0]), uvs)
    # The spine: a rounded back from board to board, the spine picture along it and round it, its ends closed.
    arc = [(hinge - (hinge - x0) * np.sin(a), zm - (z1 - zm) * np.cos(a)) for a in np.linspace(0, np.pi, 5)]
    for k in range(4):
        (xa, za), (xb, zb) = arc[k], arc[k + 1]
        mesh.face('spine', [(xa, -y, za), (xa, y, za), (xb, y, zb), (xb, -y, zb)], np.array([xa + xb - 2 * hinge, 0, za + zb - 2 * zm]),
                  [(0, 1 - k / 4), (1, 1 - k / 4), (1, 1 - (k + 1) / 4), (0, 1 - (k + 1) / 4)])
    for s in (-1, 1):
        mesh.face('spine', [(hinge, s * y, zm)] + [(x, s * y, z) for x, z in arc[:3]], np.array([0, s, 0.0]),
                  [(0.02, 0.5)] + [(0.0, 1 - k / 4) for k in range(3)])
        mesh.face('spine', [(hinge, s * y, zm)] + [(x, s * y, z) for x, z in arc[2:]], np.array([0, s, 0.0]),
                  [(0.02, 0.5)] + [(0.0, 1 - k / 4) for k in range(2, 5)])
    return mesh


# The coals' own light, in place of the game's lamp 0.635 m over the pit (its intensity 100, as the wall brazier's):
# lumens, metres it reaches, and metres from the game's lamp.
PIT_LIGHT = ('0x02000354', 100000, 8.0, (0.0, 0.0, -0.25))

# --- The pieces ---------------------------------------------------------------------------------

MODELS = {
    '0x02000345': (cooking, 295),
    '0x02000354': (pit, 230),
    '0x02000181': (sack, 200),
    '0x02000153': (book, 60),
}
# Models drawn on the developer's Gemini pictures.
GEMINI_MODELS = {'0x02000181', '0x02000153'}


def triangles(mesh):
    return sum(len(x) for vs in mesh.parts.values() for x in vs[0]) // 3


def manifest(pack):
    """The [[model]] tables, replacing this script's and shapes.mjs's earlier ones for these ids (keeping their
    fingerprints), before the first variant table; the pit's light after the pack's other [[light]] tables."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    prints = {}
    for id in MODELS:
        m = re.search(r'\[\[model\]\]\nid = "' + id + r'"\n(fingerprint = "[^"]*"\n)?', t)
        if m and m.group(1):
            prints[id] = m.group(1)
        t = re.sub(r'^\[\[model\]\]\nid = "' + id + r'"\n.*?(?=^\[\[(?!model\.lod))', '', t, flags=re.S | re.M)
    add = ''.join(f'''[[model]]
id = "{id}"
{prints.get(id, '')}draws_on = "any"
author = "{'Generated with Gemini; laid by ' + TOOL if id in GEMINI_MODELS else 'Generated by ' + TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

[[model.lod]]
file = "{OUT}/{id}.gltf"

''' for id in MODELS)
    at = t.find('\n[[variant')
    t = t[:at + 1] + add + t[at + 1:]
    t = re.sub(r'\[\[light\]\]\n(?:(?!\n\n).)*?tool = "' + TOOL + r'"\n.*?\n\n', '', t, flags=re.S)
    i, power, reach, off = PIT_LIGHT
    light = f'''[[light]]
object = "{i}"
where = "both"
offset = [{off[0]:.2f}, {off[1]:.2f}, {off[2]:.2f}]
kelvin = 1500
brightness = {power}
size = 0.5
reach = {reach}
flicker = "embers"
haze = 1.5
presence = 1.0
author = "Generated by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

'''
    last = [m.end() for m in re.finditer(r'\[\[light\]\]\n.*?\n\n', t, flags=re.S)][-1]
    t = t[:last] + light + t[last:]
    open(path, 'w').write(t)


if __name__ == '__main__':
    pack = sys.argv[1]
    F.TOOL, F.OUT, F.MATERIALS = TOOL, OUT, MATERIALS
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    for name, (paint, k) in PICTURES.items():
        F.save(pack, name, paint(np.random.default_rng(3540 + k)))
    F.save(pack, 'coals', Bz.coals(np.random.default_rng(6104)))
    stone = Bz.stone(np.random.default_rng(6101))
    # Without the fire bowl's darkening (its stone stands in firelight); a ring of stones on the floor keeps the game's tone.
    stone['albedo'] = np.clip(stone['albedo'] / 0.82, 0, 1)
    F.save(pack, 'pitstone', stone)
    for id, (build, limit) in MODELS.items():
        mesh = build()
        n = triangles(mesh)
        print(id, n, 'triangles, limit', limit)
        if n > limit:
            sys.exit(f'{id} has {n} triangles, over {limit}')
        path = os.path.join(pack, OUT, f'{id}.gltf')
        F.write_gltf(path, mesh, weld=True, final=False)
        lean_pictures.lean(path)  # flat pictures as factors, occlusion in the metal-rough picture's red
    manifest(pack)
