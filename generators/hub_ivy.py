# hub_ivy.py <pack folder> [--install]: ivy and cave moss hanging from the walls of the Facility Hub's entrance room.
# Ivy hangs down the plaster from the cornice in strands, deeper where it grows thick, and pale moss hangs a little
# off the wall where the ivy is thin; both are layers laid over the plaster (hub_overlay.py), not modelled. The
# doorway and the corners round the torches' flames stay clear. One model in cell 0x8A020212's own frame, added by a
# [[variant.cell]] that hides nothing, so it stops nobody. Pictures are drawn here from noise and curves alone. Needs
# Python with numpy and scipy, and ImageMagick (`magick`). tube(), leaf() and fan() are hub_halls.py's still.
# hub_posters.py draws this ivy into the room's one model with its posters and papers; its --install replaces this one's.
import json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F

TOOL = 'hub_ivy.py'
CELL, ENV, SHAPE = '0x8A020212', '0x0D000103', 0
OUT = 'cells/8A02'
NAME = '0212-ivy'
UP = np.array([0.0, 0.0, 1.0])
# The room in its own frame: walls 4.5 out each way, the plaster's top 3 up, the dado rail 0.94 up.
HALF, TOP, RAIL = 4.5, 3.0, 0.94
# The doorway in the wall at y 4.5, and the torches in the corners, their flames 1.9 up.
DOOR = 1.9
TORCH = 0.75
TORCH_TOP = 2.7


# --- Pictures ---------------------------------------------------------------------------------


IVY_TONES = [('#12230c', '#28401a'), ('#1a3211', '#365226'), ('#2c4a18', '#56772f'), ('#4a4818', '#77712c')]


def strands(rng):
    """The entrance's ivy hanging in strands, 0.6 m to a repeat, in the four tones of its old leaves."""
    import hub_overlay as O
    return O.ivymat(rng, kinds=('ivy', 'ivy', 'ivy', 'heart'), tones=IVY_TONES, rep=0.6, strands=5)


def hanging_moss(rng):
    """Pale cave moss and roots hanging in fibres, 0.5 m to a repeat, tufted along them; each strand stands at a
    height of its own, so the moss gives out down the wall strand by strand."""
    n = 512
    out = dict(albedo=np.zeros((n, n, 3), np.float32), alpha=np.zeros((n, n), np.float32),
               H=np.zeros((n, n), np.float32), rough=np.full((n, n), 0.9, np.float32))
    for k in range(60):
        x, stand = (k + rng.uniform(0.1, 0.9)) * n / 60, rng.uniform(0.2, 1.0)
        phase, wob = rng.uniform(0, 6), rng.uniform(25, 60)
        for y in range(n):
            cx = x + 3 * np.sin(y / wob + phase)
            r = 1.2 + 1.3 * abs(np.sin(y / rng.uniform(6, 11) + phase)) ** 3
            xs = np.arange(int(cx - r - 1), int(cx + r + 2))
            d = np.abs(xs - cx) / r
            on = d < 1
            xs = xs[on] % n
            col = F.hexc('#4a5434') + (F.hexc('#9aa47a') - F.hexc('#4a5434')) * (0.4 + 0.5 * (1 - d[on]))[:, None]
            out['albedo'][y, xs] = col
            out['alpha'][y, xs] = 1.0
            out['H'][y, xs] = stand * (0.8 + 0.2 * np.sqrt(1 - d[on] ** 2))
    return dict(repeat=0.5, depth=0.002, metal=np.zeros((n, n), np.float32), ao=0.6 + 0.4 * out['H'], **out)


PICTURES = {'ivy_strands': strands, 'ivy_hangmoss': hanging_moss}
MATERIALS = {
    'ivystrands': dict(picture='ivy_strands', repeat=0.6, cut=0.5, cover=True),
    'hangmoss': dict(picture='ivy_hangmoss', repeat=0.5, cut=0.5, cover=True),
}
# How far off the plaster each layer stands, metres.
CLOSE, OUTER = 0.004, 0.02
# Rectangles on the walls kept clear, as hub_posters.py's frames: (centre, along the wall, half wide, half tall).
AWAY = []


# --- Shapes -----------------------------------------------------------------------------------

def walls():
    """Each wall the ivy may grow on: a point on it, its run along the wall, and its normal into the room."""
    return [(np.array([-HALF, 0, 0]), np.array([0, 1.0, 0]), np.array([1.0, 0, 0])),
            (np.array([HALF, 0, 0]), np.array([0, -1.0, 0]), np.array([-1.0, 0, 0])),
            (np.array([0, -HALF, 0]), np.array([-1.0, 0, 0]), np.array([0, 1.0, 0])),
            (np.array([0, HALF, 0]), np.array([1.0, 0, 0]), np.array([0, -1.0, 0]))]


def clear(p):
    """Whether a point on the walls is clear of the doorway and of the torches' flames, their edges kept bare."""
    if p[1] > HALF - 0.05 and abs(p[0]) <= DOOR + 1e-6:
        return False
    corner = min(np.hypot(abs(p[0]) - HALF, abs(p[1]) - HALF), 9)
    return not (corner <= TORCH + 1e-6 and p[2] <= TORCH_TOP + 1e-6)


def tube(mesh, mat, path, radius, sides=5, every=1):
    """A stem along a path, tapering by `radius` (one per point), through every `every`th point and the last."""
    keep = list(range(0, len(path), every))
    keep += [len(path) - 1] if keep[-1] != len(path) - 1 else []
    P = np.asarray(path, float)[keep]
    radius = np.broadcast_to(np.asarray(radius, float), (len(path),))[keep]
    t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    n0 = np.cross(t[0], [0.3, 0.2, 1.0]); n0 /= np.linalg.norm(n0)
    ns = [n0]
    for i in range(1, len(P)):
        nn = ns[-1] - t[i] * np.dot(ns[-1], t[i]); ns.append(nn / (np.linalg.norm(nn) + 1e-12))
    ns = np.array(ns); bs = np.cross(t, ns)
    ang = np.arange(sides + 1) / sides * 2 * np.pi
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    rep = MATERIALS[mat]['repeat']
    for i in range(len(P) - 1):
        for k in range(sides):
            ids = ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k))
            d = [np.cos(ang[kk]) * ns[ii] + np.sin(ang[kk]) * bs[ii] for ii, kk in ids]
            v = [P[ii] + radius[ii] * dd for (ii, kk), dd in zip(ids, d)]
            uv = [(along[ii] / rep, kk / sides) for ii, kk in ids]
            for tri in ((0, 1, 2), (0, 2, 3)):
                mesh.add(mat, np.array([v[q] for q in tri]), np.array([d[q] for q in tri]), np.array([uv[q] for q in tri]))


# An ivy leaf's outline, in its own frame (x across, y from its stalk to its tip), its size one: five lobes.
OUTLINE = []
for a in np.linspace(-np.pi, np.pi, 13)[:-1]:
    lobe = 0.42 + 0.58 * np.abs(np.cos(2.5 * a)) ** 1.6
    r = lobe * (0.55 + 0.45 * np.cos(a / 2) ** 2)
    OUTLINE.append((np.sin(a) * r * 0.5, 0.42 + np.cos(a) * r * 0.5))
OUTLINE = np.array(OUTLINE)


def fan(mesh, mat, mid, pts, muv, uv, f):
    """A leaf's triangles from `mid` round its outline `pts`, facing `f`; each corner's normal the mean of the
    triangles it touches leant toward `f`, so the leaf's corners are shared."""
    m = len(pts)
    tris = [(mid, pts[k], pts[(k + 1) % m]) for k in range(m)]
    fn = [np.cross(b - a, c - a) for a, b, c in tris]
    fn = [n * np.sign(np.dot(n, f) or 1) for n in fn]
    fn = [n / (np.linalg.norm(n) + 1e-12) for n in fn]
    lean = lambda n: (n / (np.linalg.norm(n) + 1e-12)) * 0.6 + f * 0.4
    nm = lean(np.sum(fn, 0))
    npt = [lean(fn[k - 1] + fn[k]) for k in range(m)]
    for k in range(m):
        k1 = (k + 1) % m
        tri, tuv, tn = [mid, pts[k], pts[k1]], [muv, uv[k], uv[k1]], [nm, npt[k], npt[k1]]
        if np.dot(np.cross(pts[k] - mid, pts[k1] - mid), f) < 0:
            tri, tuv, tn = tri[::-1], tuv[::-1], tn[::-1]
        mesh.add(mat, np.array(tri), np.array(tn), np.array(tuv))


def framed(p, into):
    """Whether a point on a wall lies within one of the rectangles kept clear (AWAY), with a hand's width round it."""
    for centre, along, hw, hh in AWAY:
        if abs(np.dot(p - centre, into)) < 0.1 and abs(np.dot(p - centre, along)) < hw + 0.15 \
                and abs(p[2] - centre[2]) < hh + 0.15:
            return True
    return False


def overlay():
    """The ivy and moss over each wall's plaster as layers: (material, positions, normals, coordinates, shares,
    triangles) in the room's frame, half metres along a wall and quarter metres up it, none where the wall is bare."""
    rng = np.random.default_rng(8212)
    parts = []
    # Grid lines on the doorway's and the torch corners' edges too, so the share is none right at each edge and
    # does not run on past a door frame or into a flame.
    xs = np.unique(np.round(np.concatenate([np.arange(-HALF, HALF + 1e-6, 0.5), [-DOOR, DOOR],
                                            [-(HALF - TORCH), HALF - TORCH]]), 6))
    zs = np.unique(np.round(np.concatenate([np.linspace(RAIL, TOP, 9), [TORCH_TOP]]), 6))
    for origin, run, into in walls():
        # Patchy: thicker in some stretches of the wall than others, the ivy hanging deeper there.
        a, b = rng.uniform(0.6, 1.1), rng.uniform(0, 6)
        X, Z = np.meshgrid(xs, zs)
        dense = F.smooth(np.sin(X * a + b) * 0.6 + 0.5)
        P = origin + X[..., None] * run + Z[..., None] * UP
        clearing = np.array([[1.0 if clear(p) and not framed(p, into) else 0.0 for p in row] for row in P])
        ivy = np.clip(0.5 + (Z - (TOP - (0.1 + 1.3 * dense ** 1.5))) / 0.4, 0, 1) * clearing
        moss = np.clip(0.5 + (Z - (TOP - (0.05 + 0.3 * np.clip(1.0 - 1.4 * dense, 0, 1)))) / 0.2, 0, 1) * clearing
        for mat, share, lift in (('ivystrands', ivy, CLOSE), ('hangmoss', moss, OUTER)):
            pts, cov, tris = [], [], []
            for j in range(len(zs) - 1):
                for i in range(len(xs) - 1):
                    if share[j:j + 2, i:i + 2].max() <= 0.002:
                        continue
                    base = len(pts)
                    for dj, di in ((0, 0), (0, 1), (1, 1), (1, 0)):
                        pts.append(P[j + dj, i + di] + into * lift)
                        cov.append(share[j + dj, i + di])
                    face = np.cross(pts[base + 1] - pts[base], pts[base + 3] - pts[base])
                    quad = [(base, base + 1, base + 2), (base, base + 2, base + 3)]
                    if np.dot(face, into) < 0:
                        quad = [(t[0], t[2], t[1]) for t in quad]
                    # Only a triangle with share at one of its own corners: the quad's other half may be bare.
                    tris += [t for t in quad if max(cov[k] for k in t) > 0.002]
            if not pts:
                continue
            pts = np.array(pts)
            rep = MATERIALS[mat]['repeat']
            uv = np.stack([pts @ run, -pts[:, 2]], 1) / rep
            parts.append((mat, pts, np.repeat(into[None], len(pts), 0), uv, np.array(cov), np.array(tris, np.int64)))
    return parts


# --- Writing ------------------------------------------------------------------------------------

BLOCK = f'''[[variant.cell]]
cell = "{CELL}"
environment = "{ENV}"
shape = {SHAPE}
hide = []
author = "Ivy and hanging moss made by hub_ivy.py over the Facility Hub entrance room's walls"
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
    import hub_overlay as O
    pack = sys.argv[1]
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    F.TOOL, F.OUT = TOOL, OUT
    if '--no-pictures' not in sys.argv:
        for k, (name, paint) in enumerate(PICTURES.items()):
            O.save(pack, name, paint(np.random.default_rng(8213 + k)))
    n = O.write(os.path.join(pack, OUT, f'{NAME}.gltf'), overlay(), MATERIALS, TOOL)
    print(NAME, n, 'triangles')
    if '--install' in sys.argv:
        install(pack)
