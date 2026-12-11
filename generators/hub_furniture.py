# The Facility Hub's furniture built anew for the Facility Hub alone, as [[variant.local]] entries: the wall
# torches first. Each keeps retail's outline and the place its flame and light burn, so the game's own flame
# and lamp stand where they did; the shapes and every picture (wrought iron, turned ash, pitch-soaked wrapping
# with embers in it) are drawn from code. Needs Python with numpy, and ImageMagick (`magick`).
# hub_furniture.py <pack folder> [--only ID,...] [--no-pictures] [--studio <folder>]
import os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import tn_furniture as T

TOOL = 'hub_furniture.py'
OUT = 'hub_furniture'
BLOCKS = ['0x8A02']
UP = np.array([0.0, 0.0, 1.0])


# --- Pictures ---------------------------------------------------------------------------------

def wrought(rng):
    """Black wrought iron: hammered, worn bright on its edges by handling, rust in its hollows."""
    m = F.hammered(rng, 512, 0.25, 12, F.hexc('#7a7672'), F.hexc('#2e2b29'), 0.9, 0.32, -0.25)
    rust = m['wear'][..., None] * 0.6
    m['albedo'] = m['albedo'] * (1 - rust) + F.hexc('#4a2a18') * rust
    m['metal'] = m['metal'] * (1 - rust[..., 0])
    m['rough'] = np.clip(m['rough'] + 0.35 * rust[..., 0], 0, 1)
    return m


def handle(rng):
    """A turned ash handle, its grain along its length, darkened by smoke and hands."""
    m = T.turned(T.weather(rng, T.grain(rng, '#4e3522', 0.66, rings=36), '#221a14', 0.45))
    m['repeat'] = 0.3
    return m


def wrapping(rng):
    """Cloth wound round the torch's head and soaked in pitch, charred black, embers glowing in the cracks
    between its turns and through the burnt cloth."""
    n = 512
    v, u = (np.mgrid[0:n, 0:n] + 0.5) / n
    turns = 6
    # The cloth wound slantwise and unevenly: each turn a band rising round the head, its edge wandering.
    wander = F.noise(rng, (n, n), 3.0, 1, 6) * 0.09 + F.noise(rng, (n, n), 1.8, 6, 40) * 0.025
    s = (v * turns + u + wander) % 1.0
    band = np.minimum(s, 1 - s) * 2
    fray = F.noise(rng, (n, n), 1.4, 20, 160)
    lump = F.noise(rng, (n, n), 2.6, 2, 24)
    heat = F.smooth(F.noise(rng, (n, n), 2.4, 2, 20) * 0.6 + 0.3)
    crack = np.exp(-(band / (0.08 + 0.08 * heat)) ** 2) * heat
    burnt = np.clip(fray * 0.45 + heat * 0.9 - 1.0, 0, 1)
    glow = np.clip(crack + burnt, 0, 1) ** 1.3
    char = F.hexc('#16110d') * (0.7 + 0.5 * F.smooth(lump * 0.4 + 0.5))[..., None]
    ash = F.hexc('#3a3532') * F.smooth(fray * 0.5 - 0.3)[..., None]
    char = char + ash * (1 - heat[..., None]) * 0.6
    ramp = np.where(glow[..., None] > 0.5, F.hexc('#ff8a2a') + (F.hexc('#ffd080') - F.hexc('#ff8a2a')) * ((glow[..., None] - 0.5) * 2) ** 2,
                    F.hexc('#6a1404') + (F.hexc('#ff8a2a') - F.hexc('#6a1404')) * glow[..., None] * 2)
    c = char * (1 - glow[..., None]) + ramp * glow[..., None]
    H = 0.55 * F.smooth(band * 1.6) + 0.12 * lump + 0.06 * fray
    return dict(repeat=0.16, depth=0.004, albedo=np.clip(c, 0, 1), H=H, rough=np.full((n, n), 0.95, np.float32),
                metal=0 * H, ao=0.6 + 0.4 * F.smooth(band * 2))


def oak(rng):
    """Old oak furniture, brown and smoke-darkened, its grain along u."""
    m = T.weather(rng, T.grain(rng, '#62411f', 0.58, rings=48), '#3a2c1e', 0.2)
    m['repeat'] = 0.9
    return m


# New pictures go at the end: each one's seed is its place here.
PICTURES = {'wrought': wrought, 'handle': handle, 'wrapping': wrapping, 'oak': oak, 'oakv': lambda rng: T.turned(oak(rng))}
MATERIALS = {
    'wrought': dict(picture='wrought', repeat=0.25),
    'handle': dict(picture='handle', repeat=0.3),
    'wrapping': dict(picture='wrapping', repeat=0.16, glow=1.6),
    'oak': dict(picture='oak', repeat=0.9),
    'oakv': dict(picture='oakv', repeat=0.9),
    'oakdark': dict(picture='oak', repeat=0.9, colour=[0.3, 0.27, 0.25]),
}


# --- Shapes -----------------------------------------------------------------------------------

def frames(path):
    """A frame at each point of a path, carried along it without twisting: tangent, normal, binormal."""
    P = np.asarray(path, float)
    t = np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    n0 = np.cross(t[0], UP if abs(t[0][2]) < 0.9 else np.array([1.0, 0, 0]))
    n0 /= np.linalg.norm(n0)
    ns = [n0]
    for i in range(1, len(P)):
        n = ns[-1] - t[i] * np.dot(ns[-1], t[i])
        ns.append(n / np.linalg.norm(n))
    ns = np.array(ns)
    return P, t, ns, np.cross(t, ns)


def tube(mesh, mat, path, radius, sides=8, square=False, caps=True):
    """A bar bent along a path: round, or square with its corners turned along the bend. `radius` may be one
    number or one per point."""
    P, t, n, b = frames(path)
    r = np.broadcast_to(np.asarray(radius, float), (len(P),))
    ang = np.arange(sides + 1) / sides * 2 * np.pi + (np.pi / 4 if square else 0)
    rep = MATERIALS[mat]['repeat']
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    rings, norms = [], []
    for i in range(len(P)):
        k = r[i] * (np.sqrt(2) if square else 1)
        d = np.cos(ang)[:, None] * n[i] + np.sin(ang)[:, None] * b[i]
        rings.append(P[i] + k * d)
        norms.append(d)
    for i in range(len(P) - 1):
        for j in range(sides):
            if square:
                mid = (ang[j] + ang[j + 1]) / 2
                fn0 = np.cos(mid) * n[i] + np.sin(mid) * b[i]
                fn1 = np.cos(mid) * n[i + 1] + np.sin(mid) * b[i + 1]
                nn = [fn0, fn0, fn1, fn1]
            else:
                nn = [norms[i][j], norms[i][j + 1], norms[i + 1][j + 1], norms[i + 1][j]]
            quad = [rings[i][j], rings[i][j + 1], rings[i + 1][j + 1], rings[i + 1][j]]
            uv = [(along[i] / rep, j / sides * 2 * np.pi * r[i] / rep), (along[i] / rep, (j + 1) / sides * 2 * np.pi * r[i] / rep),
                  (along[i + 1] / rep, (j + 1) / sides * 2 * np.pi * r[i] / rep), (along[i + 1] / rep, j / sides * 2 * np.pi * r[i] / rep)]
            for tri in ((0, 1, 2), (0, 2, 3)):
                v = np.array([quad[q] for q in tri]); nv = np.array([nn[q] for q in tri])
                fn = np.cross(v[1] - v[0], v[2] - v[0])
                if np.linalg.norm(fn) < 1e-14:
                    continue
                u = np.array([uv[q] for q in tri])
                if np.dot(fn, nv.sum(0)) < 0:
                    v, nv, u = v[::-1], nv[::-1], u[::-1]
                mesh.add(mat, v, nv, u)
    if caps:
        T.flat(mesh, mat, rings[0][:-1], -t[0])
        T.flat(mesh, mat, rings[-1][:-1], t[-1])


def scroll(c, r0, r1, a0, a1, steps, plane):
    """Points of a spiral in a plane through `c` (its two axes), its radius running from r0 to r1."""
    eu, ev = plane
    a = np.linspace(a0, a1, steps)
    r = np.linspace(r0, r1, steps)
    return [c + rr * (np.cos(aa) * eu + np.sin(aa) * ev) for aa, rr in zip(a, r)]


# --- The wall torch (setup 0x020001E5) ---------------------------------------------------------
#
# Retail's stands in a room's corner, turned to face out of it: the corner's walls meet 0.246 behind it, its
# torch 0.11 out in front, its flame at 0.40 up and its light at 0.575; its bracket reaches down to -0.25 and
# its torch to -0.37.

APEX = 0.246
AXIS = np.array([0.0, -0.11])
# Half the plate, from the fold out along a wall: (out, up).
LEAF = [(0.0, -0.25), (0.026, -0.19), (0.04, -0.12), (0.028, -0.06), (0.022, 0.0), (0.03, 0.06), (0.048, 0.12),
        (0.054, 0.16), (0.04, 0.2), (0.018, 0.215), (0.022, 0.245), (0.0, 0.285)]


def leaf_frame(side):
    """The plate's frame on one of the corner's walls: out along the wall, up, and out into the room."""
    along = np.array([side, -1.0, 0.0]) / np.sqrt(2)
    into = np.array([-side, -1.0, 0.0]) / np.sqrt(2)
    return np.array([0.0, APEX, 0.0]) + into * 0.002, along, UP, into


def torch(far=False):
    """The wall torch; `far`, its level seen from past LODS's metres: fewer sides and points, no beads or rivets."""
    mesh = F.Mesh()
    ax, ay = AXIS
    # The back plate folded into the corner, a leaf on each wall, with a forged bead round each and rivets.
    for side in (1, -1):
        o, eu, ev, en = leaf_frame(side)
        T.slab(mesh, 'wrought', LEAF, 0.0, 0.01, frame=(o, eu, ev, en))
        if far:
            continue
        bead = [o + eu * (u * 0.78 + 0.004) + ev * (0.02 + (z - 0.02) * 0.9) + en * 0.011 for u, z in LEAF]
        tube(mesh, 'wrought', bead, 0.003, sides=3, caps=False)
        for u, z in ((0.028, 0.13), (0.016, -0.17)):
            mesh.rivet('wrought', o + eu * u + ev * z + en * 0.01, en, r=0.008)
    back = APEX - 0.012
    # The arm out to the lower collar, and a brace under it ending in a scroll against the fold.
    lo, hi = 0.0, 0.22
    tube(mesh, 'wrought', [(0, back, lo + 0.03), (0, (back + ay) / 2, lo + 0.012), (0, ay + 0.04, lo)], 0.0075,
         sides=4, square=True)
    brace = [np.array([0, ay + 0.04, lo - 0.006])]
    brace += [np.array([0, ay + 0.04 + (back - 0.06 - ay) * f, lo - 0.006 - 0.11 * np.sin(f * np.pi / 2)]) for f in np.linspace(0.15, 1, 7)]
    tube(mesh, 'wrought', brace, 0.005, sides=4, square=True, caps=False)
    curl = scroll(brace[-1] + np.array([0, 0.028, 0.0]), 0.028, 0.006, np.pi, np.pi * 3.2, 4 if far else 8,
                  (np.array([0, 1.0, 0]), UP))
    tube(mesh, 'wrought', [brace[-1]] + curl[1:], np.linspace(0.005, 0.0035, len(curl)), sides=4, square=True)
    # A second, lighter arm to the upper collar.
    tube(mesh, 'wrought', [(0, back, hi - 0.03), (0, (back + ay) / 2, hi - 0.008), (0, ay + 0.05, hi)], 0.0055,
         sides=4, square=True)
    # The collars round the torch, and the cup at its head: a ring with six prongs curling out round the
    # wrapping.
    for z, r in ((lo, 0.039), (hi, 0.05)):
        ring = [(ax + r * np.cos(a), ay + r * np.sin(a), z) for a in np.linspace(0, 2 * np.pi, 7 if far else 10)]
        tube(mesh, 'wrought', ring, 0.0075, sides=3 if far else 4, caps=False)
    for k in range(6):
        a = k / 6 * 2 * np.pi + np.pi / 6
        d = np.array([np.cos(a), np.sin(a), 0.0])
        c = np.array([ax, ay, hi])
        prong = [c + d * (0.05 + 0.016 * f ** 1.5) + UP * (0.09 * f) for f in np.linspace(0, 1, 2 if far else 4)]
        if not far:
            prong += scroll(prong[-1] + d * 0.013, 0.013, 0.004, np.pi, np.pi * 2.3, 3, (d, UP))[1:]
        tube(mesh, 'wrought', prong, np.linspace(0.006, 0.0035, len(prong)), sides=4, square=True)
    # The handle, turned and tapering to its butt, and the head wound with cloth swelling round the top.
    shaft = [(0.0, -0.37), (0.014, -0.366), (0.02, -0.35), (0.025, -0.2), (0.03, 0.0), (0.034, 0.24)]
    T.place(mesh, T.turned_part('handle', [(r, z) for r, z in shaft], 4 if far else 6), np.eye(3), (ax, ay, 0))
    head = [(0.034, 0.232), (0.046, 0.248), (0.054, 0.28), (0.055, 0.318), (0.049, 0.348), (0.036, 0.367), (0.017, 0.378), (0.0, 0.38)]
    T.place(mesh, T.turned_part('wrapping', head, 5 if far else 8, crease=60), np.eye(3), (ax, ay, 0))
    return mesh


def beam(mesh, mat, a, b, hw, hd, ch=0.008, caps=True):
    """A squared timber from a to b, `hw` half as wide across (level, where it can be) and `hd` half as deep,
    its long edges chamfered by `ch`."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = (b - a) / np.linalg.norm(b - a)
    s = np.cross(t, UP)
    s = s / np.linalg.norm(s) if np.linalg.norm(s) > 0.2 else np.array([1.0, 0, 0])
    s = s - t * np.dot(s, t); s /= np.linalg.norm(s)
    d = np.cross(s, t)
    c = min(ch, hw * 0.5, hd * 0.5)
    ring = [(hw - c, hd), (-hw + c, hd), (-hw, hd - c), (-hw, -hd + c), (-hw + c, -hd), (hw - c, -hd), (hw, -hd + c), (hw, hd - c)]
    r0 = [a + s * u + d * v for u, v in ring]
    r1 = [b + s * u + d * v for u, v in ring]
    for i in range(len(ring)):
        j = (i + 1) % len(ring)
        mid = (np.asarray(ring[i]) + np.asarray(ring[j])) / 2
        mesh.face(mat, [r0[i], r0[j], r1[j], r1[i]], s * mid[0] + d * mid[1])
    if caps:
        T.flat(mesh, mat, r0, -t)
        T.flat(mesh, mat, r1, t)


def strap(mesh, mat, path, hw, ht, out):
    """Flat iron laid along a path on a face whose outward normal is `out`: `hw` half as wide (one number or one
    per point), `ht` thick, square in section."""
    P = np.asarray(path, float)
    out = np.asarray(out, float) / np.linalg.norm(out)
    w = np.broadcast_to(np.asarray(hw, float), (len(P),))
    t = np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    side = np.cross(out, t)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    lo = [(P[i] - side[i] * w[i], P[i] + side[i] * w[i]) for i in range(len(P))]
    hi = [(p + out * ht, q + out * ht) for p, q in lo]
    for i in range(len(P) - 1):
        mesh.face(mat, [hi[i][0], hi[i + 1][0], hi[i + 1][1], hi[i][1]], out)
        mesh.face(mat, [lo[i][0], lo[i + 1][0], hi[i + 1][0], hi[i][0]], -side[i])
        mesh.face(mat, [lo[i][1], hi[i][1], hi[i + 1][1], lo[i + 1][1]], side[i])
    for i, sgn in ((0, -1), (len(P) - 1, 1)):
        mesh.face(mat, [lo[i][0], lo[i][1], hi[i][1], hi[i][0]], t[i] * sgn)


def nails(mesh, path, out, every, r=0.011, ht=0.0):
    """Round-headed nails along a path every `every` metres, standing on iron `ht` thick."""
    P = np.asarray(path, float)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    for s in np.arange(every / 2, L[-1], every):
        p = np.array([np.interp(s, L, P[:, k]) for k in range(3)])
        mesh.rivet('wrought', p + np.asarray(out) * ht, out, r=r)


# --- The plank table (setup 0x0200011F) --------------------------------------------------------------
#
# Retail's is 1.82 by 0.8, its top 0.92 up, on four splayed legs from (0.66, 0.27) at the floor to (0.6, 0.22).

def table():
    mesh = F.Mesh()
    rng = np.random.default_rng(11)
    # The top: four boards along it with open joints over a dark bed, breadboard ends across them.
    mesh.box('oakdark', -0.82, 0.82, -0.395, 0.395, 0.855, 0.912)
    edges = [-0.4, -0.2, 0.0, 0.2, 0.4]
    for y0, y1 in zip(edges, edges[1:]):
        mesh.box('oak', -0.82, 0.82, y0 + 0.003, y1 - 0.003, 0.857, 0.92 - rng.random() * 0.003)
    for sgn in (-1, 1):
        x0, x1 = sorted((sgn * 0.82, sgn * 0.91))
        mesh.box('oakv', x0, x1, -0.4, 0.4, 0.852, 0.92)
    # The aprons under the top, and the legs, splayed as retail's, chamfered.
    for sgn in (-1, 1):
        mesh.box('oak', -0.58, 0.58, sgn * 0.235 - 0.016, sgn * 0.235 + 0.016, 0.74, 0.855)
        mesh.box('oakv', sgn * 0.6 - 0.016, sgn * 0.6 + 0.016, -0.2, 0.2, 0.74, 0.855)
    for sx in (-1, 1):
        for sy in (-1, 1):
            beam(mesh, 'oakv', (sx * 0.66, sy * 0.27, T.SUNK + 0.06), (sx * 0.6, sy * 0.235, 0.855), 0.05, 0.045, ch=0.012)
    # A stretcher between each end's legs, and a long one between those, pegged through.
    for sx in (-1, 1):
        beam(mesh, 'oak', (sx * 0.651, -0.26, 0.16), (sx * 0.651, 0.26, 0.16), 0.022, 0.035)
    beam(mesh, 'oak', (-0.651, 0, 0.2), (0.651, 0, 0.2), 0.025, 0.045)
    for sx in (-1, 1):
        mesh.rivet('wrought', (sx * 0.651, -0.03, 0.2), (0, -1, 0), r=0.012)
        mesh.rivet('wrought', (sx * 0.651, 0.03, 0.2), (0, 1, 0), r=0.012)
    # Iron straps over the top's corners, down its edges, nailed.
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * 0.91, sy * 0.4
            top = 0.92 + 0.0005
            path = [(cx - sx * 0.16, cy - sy * 0.025, top), (cx - sx * 0.025, cy - sy * 0.025, top), (cx - sx * 0.025, cy - sy * 0.16, top)]
            strap(mesh, 'wrought', path, 0.022, 0.004, UP)
            nails(mesh, path[:2], UP, 0.07, r=0.009, ht=0.004)
            nails(mesh, path[1:], UP, 0.07, r=0.009, ht=0.004)
            for side in ((sx, 0), (0, sy)):
                out = np.array([side[0], side[1], 0.0])
                along = np.array([-sx, 0, 0]) if side[1] else np.array([0, -sy, 0])
                p0 = np.array([cx, cy, 0.0]) + out * 0.0005
                strap(mesh, 'wrought', [p0 + along * 0.022 + UP * 0.92, p0 + along * 0.022 + UP * 0.86], 0.02, 0.004, out)
    return mesh


# --- The chair (setup 0x02000121) --------------------------------------------------------------
#
# Retail's is 0.58 across, its seat 0.41 to 0.5 up, its back leaning back to y 0.34 at 1.13 up.

def chair():
    mesh = F.Mesh()
    lean = lambda z: 0.2 + (z - 0.44) * 0.09 / 0.68
    for sx in (-1, 1):
        beam(mesh, 'oakv', (sx * 0.255, -0.22, T.SUNK + 0.06), (sx * 0.235, -0.2, 0.44), 0.028, 0.028, ch=0.008)
        beam(mesh, 'oakv', (sx * 0.255, 0.225, T.SUNK + 0.06), (sx * 0.235, 0.2, 0.44), 0.03, 0.03, ch=0.008)
        beam(mesh, 'oakv', (sx * 0.235, 0.2, 0.44), (sx * 0.235, lean(1.12), 1.12), 0.03, 0.03, ch=0.008)
        beam(mesh, 'oak', (sx * 0.245, -0.2, 0.13), (sx * 0.245, 0.21, 0.13), 0.016, 0.022)
    beam(mesh, 'oak', (-0.24, -0.205, 0.2), (0.24, -0.205, 0.2), 0.016, 0.022)
    # The seat: three boards across, over rails.
    for y0, y1 in ((-0.255, -0.095), (-0.092, 0.065), (0.068, 0.205)):
        mesh.box('oak', -0.275, 0.275, y0, y1, 0.44, 0.485)
    for sgn in (-1, 1):
        mesh.box('oak', -0.205, 0.205, sgn * 0.19 - 0.014, sgn * 0.19 + 0.014, 0.385, 0.44)
        mesh.box('oakv', sgn * 0.22 - 0.012, sgn * 0.22 + 0.012, -0.17, 0.17, 0.385, 0.44)
    # The back: a broad top rail and a lower one, three slats between, iron bands round the top rail's ends.
    beam(mesh, 'oak', (-0.265, lean(1.06), 1.06), (0.265, lean(1.06), 1.06), 0.022, 0.06)
    beam(mesh, 'oak', (-0.205, lean(0.66), 0.66), (0.205, lean(0.66), 0.66), 0.016, 0.03)
    for x in (-0.11, 0.0, 0.11):
        beam(mesh, 'oakv', (x, lean(0.69), 0.69), (x, lean(1.0), 1.0), 0.035, 0.011, ch=0.004)
    for sx in (-1, 1):
        beam(mesh, 'wrought', (sx * 0.27, lean(1.06), 1.06), (sx * 0.225, lean(1.06), 1.06), 0.025, 0.064, ch=0.003)
        for z in (1.03, 1.09):
            mesh.rivet('wrought', (sx * 0.247, lean(z) - 0.026, z), (0, -1, -0.13), r=0.008)
    return mesh


PIECES = {
    '0x020001E5': ('wall torch', torch),
    '0x0200011F': ('plank table', table),
    '0x02000121': ('chair', chair),
}


# --- Writing ------------------------------------------------------------------------------------

# Pieces with a far level, drawn past this many metres: their builder's `far` form.
LODS = {'0x020001E5': 9.0}


def entry(i, kind='variant.local'):
    author = f'Generated by {TOOL}'
    blocks = f'blocks = [{", ".join(chr(34) + b + chr(34) for b in BLOCKS)}]\n' if kind == 'variant.local' else 'draws_on = "any"\n'
    return f'''
[[{kind}]]
id = "{i}"
{blocks}author = "{author}"
tool = "{TOOL}"
license = "CC0-1.0"

''' + lods(i, kind)


def lods(i, kind):
    """A piece's level tables: its near level, and where it has one, its far level past LODS's metres."""
    if i not in LODS:
        return f'[[{kind}.lod]]\nfile = "{OUT}/{i}.gltf"\n'
    return (f'[[{kind}.lod]]\ndistance = {LODS[i]}\nfile = "{OUT}/{i}.gltf"\n'
            f'\n[[{kind}.lod]]\nfile = "{OUT}/{i}_far.gltf"\n')


def manifest(pack):
    """The pieces' [[variant.local]] entries at the manifest's end, replacing this script's earlier ones."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    for i in PIECES:
        t = re.sub(r'\n\[\[variant\.local\]\]\nid = "' + i + r'"\nblocks = \["0x8A02"\]\n.*?(?=\n\[\[(?!variant\.local\.lod)|\Z)',
                   '', t, flags=re.S)
    t = t.rstrip('\n') + '\n' + ''.join(entry(i) for i in PIECES)
    open(path, 'w').write(t)


def studio(pack, folder):
    """A pack of these pieces alone as plain models, for the studio, which stands them outside the hub."""
    os.makedirs(folder, exist_ok=True)
    link = os.path.join(folder, OUT)
    if not os.path.islink(link):
        os.symlink(os.path.join(os.path.abspath(pack), OUT), link)
    open(os.path.join(folder, 'manifest.toml'), 'w').write(
        '[pack]\nformat = 1\nname = "hub furniture studio"\n' + ''.join(entry(i, 'model') for i in PIECES))


if __name__ == '__main__':
    pack = sys.argv[1]
    only = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    F.TOOL, F.OUT, F.MATERIALS = TOOL, OUT, MATERIALS
    T.MATERIALS = MATERIALS
    if '--no-pictures' not in sys.argv:
        for k, (name, paint) in enumerate(PICTURES.items()):
            F.save(pack, name, paint(np.random.default_rng(8020 + k)))
    for i, (name, build) in PIECES.items():
        if only and i not in only:
            continue
        print(i, name, F.write_gltf(os.path.join(pack, OUT, f'{i}.gltf'), build(), weld=True), 'triangles')
        if i in LODS:
            print(i, name, 'far', F.write_gltf(os.path.join(pack, OUT, f'{i}_far.gltf'), build(far=True), weld=True),
                  'triangles')
    manifest(pack)
    if '--studio' in sys.argv:
        studio(pack, sys.argv[sys.argv.index('--studio') + 1])
