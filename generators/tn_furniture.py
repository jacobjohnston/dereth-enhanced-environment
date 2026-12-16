# The Town Network's furniture built anew for the Town Network alone, as [[variant.local]] entries: the carved
# red tables and chairs, the long plank table, the ring bars, the tap kegs on them and the staircase that stands
# for the plank ramp down to the cellar. Each keeps retail's outline, so the game still stops you where it did;
# the shapes and every picture (mahogany, gilt carving, oak, steel, brass) are drawn from code. The kegs keep the
# game's own pictures, drawn from the player's files on a rounder keg (glTF extras.retail_surface), and take a
# steel tap. Needs Python with numpy, and ImageMagick (`magick`).
# tn_furniture.py <pack folder> [--studio <folder>]
import json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quantise  # noqa: E402
import lean_pictures  # noqa: E402
import forges as F

TOOL = 'tn_furniture.py'
OUT = 'tn_furniture'
BLOCKS = ['0x0007']
# Pieces drawn in other landblocks too: the casks stand in the Facility Hub's entrance.
ALSO = {'0x020000A5': ['0x8A02']}
UP = np.array([0.0, 0.0, 1.0])
# How far a part laid over another stands off it: faces closer than this flicker.
PROUD = 0.004
# How far a foot standing on a relief floor runs on below it, past the deepest the floor's relief is drawn.
SUNK = -0.07


# --- Pictures ---------------------------------------------------------------------------------

# Metres a gilt motif (one twist of its rope) runs along its band.
MOTIF = 0.05


def grain(rng, colour, rough, figure=0.0, rings=70, n=512, depth=0.0006):
    """Wood with its grain along u: fine wandering lines, darker late wood, pores in short dashes, a soft cloud of
    stain and, with `figure`, a ribbon of light and dark across it as quartered mahogany shows."""
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    wander = F.noise(rng, (n, n), 3.0, 1, 4) * 0.012 + F.noise(rng, (n, n), 2.0, 2, 10) * 0.002
    across = (y + wander) % 1.0
    line = rng.standard_normal(4096).cumsum()
    line = line - np.linspace(line[0], line[-1], 4096)
    ring = np.sin(np.interp(across, np.linspace(0, 1, 4096), line) * 0.9 + across * 2 * np.pi * rings)
    late = F.smooth((ring - 0.55) / 0.45)
    pores = (F.noise(rng, (n, n), 0.3, 60, 256) > 1.9) & (np.abs(F.noise(rng, (n, n), 1.0, 2, 30)) < 0.6)
    cloud = F.smooth(F.noise(rng, (n, n), 2.8, 1, 4) * 0.35 + 0.5)
    ribbon = np.sin(across * 2 * np.pi * 4 + F.noise(rng, (n, n), 3.2, 1, 3) * 2.5)
    col = F.hexc(colour) * (1 - 0.35 * late[..., None]) * (0.88 + 0.24 * cloud[..., None])
    col = col * (1 + figure * 0.18 * ribbon[..., None])
    col = np.where(pores[..., None], col * 0.65, col)
    H = 0.5 - 0.15 * late - 0.2 * pores
    return dict(repeat=1.0, depth=depth, albedo=np.clip(col, 0, 1), H=H, wood=True, rough=rough + 0.08 * late, metal=0 * H,
                ao=np.ones_like(H))


def turned(m):
    """A picture with its grain turned to run along v."""
    return {k: (np.ascontiguousarray(np.swapaxes(v, 0, 1)) if isinstance(v, np.ndarray) else v) for k, v in m.items()}


def gilt(rng):
    """Gilded carving laid along a band, one motif a repeat: a twisted rope between two fillets, the gold rubbed
    bright on the high points of each strand and dark in the hollows between."""
    n = 256
    v, u = (np.mgrid[0:n, 0:n] + 0.5) / n
    across = np.clip((v - 0.14) / 0.72, 0, 1)
    strand = np.sin(np.pi * ((u + across * 0.9) % 1.0)) ** 0.6
    swell = np.sqrt(np.clip(1 - (2 * across - 1) ** 2, 0, 1))
    rope = strand * swell * ((v > 0.14) & (v < 0.86))
    fillet = ((v < 0.1) | (v > 0.9)).astype(np.float32) * 0.75
    H = np.maximum(rope, fillet) + 0.03 * F.noise(rng, (n, n), 2.0, 4, 60)
    gold = F.hexc('#d6ab54')
    wear = F.smooth(F.noise(rng, (n, n), 2.4, 2, 20) * 0.3 + 0.5)
    h = np.clip(H, 0, 1)
    col = gold * (0.3 + 0.7 * h[..., None]) * (0.88 + 0.18 * wear[..., None])
    return dict(repeat=MOTIF, depth=0.003, albedo=np.clip(col, 0, 1), H=H, rough=0.5 - 0.2 * h,
                metal=0.6 + 0 * H, ao=0.5 + 0.5 * h)


def brick(rng):
    """Red brick in running bond at the Town Network's walls' size, 15 cm a course, each brick its own fired tone,
    rounded at its arrises, in a grey lime joint."""
    n, repeat = 512, 1.8
    edge, block = F.courses(n, repeat, 0.15, 0.45, rng, True)
    picks = np.array([F.hexc(h) for h in ('#6e2418', '#5c1e15', '#7e2e1f', '#4e1a13', '#86372a')])
    choice = rng.choice(len(picks), block.max() + 1, p=[0.3, 0.25, 0.2, 0.1, 0.15])
    tone = rng.uniform(0.85, 1.1, block.max() + 1)
    mott = F.noise(rng, (n, n), 1.8, 4, 120)
    fine = F.noise(rng, (n, n), 1.0, 60, 250)
    face = F.smooth((edge - 0.008) / 0.015)
    H = np.where(edge < 0.008, 0.0, 0.3 + 0.7 * face) + 0.04 * mott * face - 0.05 * np.clip(fine - 1.2, 0, 1)
    c = picks[choice][block] * tone[block][..., None] * (1 + 0.08 * mott[..., None] + 0.04 * fine[..., None])
    c = np.where((edge < 0.008)[..., None], F.hexc('#55504a') * (1 + 0.1 * fine[..., None]), c)
    return dict(repeat=repeat, depth=0.01, albedo=np.clip(c, 0, 1), H=H, rough=np.where(edge < 0.008, 0.95, 0.82),
                metal=0 * H, ao=np.where(edge < 0.008, 0.6, 0.8 + 0.2 * face))


def weather(rng, m, grey, amount):
    """Wood aged in use: a grey patina in soft patches, fine dirt in the pores and a little paler wear."""
    n = m['H'].shape[0]
    patina = F.smooth(F.noise(rng, (n, n), 2.6, 1, 10) * 0.35 + 0.5)
    fine = F.noise(rng, (n, n), 1.0, 40, 250)
    col = m['albedo'] * (1 + 0.06 * fine[..., None])
    col = col + (F.hexc(grey) - col) * (amount * patina)[..., None]
    m['albedo'] = np.clip(col, 0, 1)
    m['rough'] = np.clip(m['rough'] + 0.1 * patina, 0, 1)
    return m


def staves(rng):
    """Oak staves side by side, ten a repeat, their grain along v: a quiet grain, each stave a little its own tone,
    greyed by age in patches, and a thin dark joint between."""
    m = turned(grain(rng, '#5c432c', 0.74, rings=34))
    n = m['H'].shape[0]
    m['albedo'] = m['albedo'] * 0.6 + np.mean(m['albedo'], axis=(0, 1)) * 0.4
    m = weather(rng, m, '#6a6258', 0.45)
    x = (np.arange(n) + 0.5) / n
    col = (x * 10).astype(int)
    tone = rng.uniform(0.88, 1.06, 10)[col]
    gap = np.minimum((x * 10) % 1, 1 - (x * 10) % 1) / 10
    joint = (np.ones((n, 1), bool) * (gap < 0.0015)[None, :])
    # Wear: dark stains run down the staves, their arrises are rubbed pale, and they are dented and scratched.
    stain = np.fft.ifft2(np.fft.fft2(F.noise(rng, (n, n), 1.2, 2, 80)) * (np.abs(np.fft.fftfreq(n))[:, None] < 0.01)).real
    stain = F.smooth((stain - stain.mean()) / (stain.std() + 1e-9) * 0.4 + 0.1)
    arris = (np.ones((n, 1)) * ((gap > 0.0015) & (gap < 0.006))[None, :]) * F.smooth(F.noise(rng, (n, n), 2.2, 2, 20) * 0.5 + 0.5)
    dent = F.smooth((F.noise(rng, (n, n), 0.6, 20, 120) - 1.6) / 0.5)
    scratch = np.clip(F.noise(rng, (n, n), 0.4, 60, 250) - 2.1, 0, 1)
    wood = m['albedo'] * tone[None, :, None] * (1 - 0.32 * stain[..., None]) * (1 - 0.3 * dent[..., None])
    wood = wood + (F.hexc('#9a8a72') - wood) * (0.35 * arris + 0.4 * scratch)[..., None]
    m['albedo'] = np.where(joint[..., None], F.hexc('#2a1d12'), np.clip(wood, 0, 1))
    m['H'] = m['H'] - 0.25 * dent - 0.1 * scratch
    m['H'] = np.where(joint, 0.0, m['H'] * 0.4 + 0.6 * F.smooth(gap / 0.008)[None, :])
    m['rough'] = np.where(joint, 0.95, m['rough'])
    m['ao'] = np.where(joint, 0.6, 0.92 + 0.08 * F.smooth(gap / 0.008)[None, :] * np.ones((n, 1)))
    m['depth'] = 0.002
    return m


def hoop(rng):
    """An iron hoop as the game's casks wear them, laid along u, one stave a repeat: a smooth strap of cool dark
    iron, faintly mottled and scuffed, a small bright rivet head with a dark ring round it in the middle, and above
    v 0.1 the strip the hoop's bevelled top edge takes, polished bright where hands and light catch it."""
    n = 128
    v, u = (np.mgrid[0:n, 0:n] + 0.5) / n
    strap = np.clip((v - 0.1) / 0.9, 0, 1)
    # A stave is about 0.21 m across and the strap 0.11 m high: the rivet is drawn round in metres.
    d = np.hypot((u - 0.5) * 0.21, (strap - 0.5) * 0.11) / 0.012
    head = np.sqrt(np.clip(1 - d * d, 0, 1))
    ring = np.clip(1 - np.abs(d - 1.35) / 0.4, 0, 1) * (d > 1)
    mott = F.smooth(F.noise(rng, (n, n), 2.8, 1, 8) * 0.3 + 0.5)
    fine = F.noise(rng, (n, n), 1.0, 30, 120)
    scuff = np.clip(F.noise(rng, (n, n), 0.8, 12, 60) - 1.3, 0, 1)
    rust = F.smooth((F.noise(rng, (n, n), 1.4, 6, 50) - 0.5) / 0.7) * (0.55 + 0.45 * F.smooth((strap - 0.5) / 0.5))
    pits = F.smooth((F.noise(rng, (n, n), 0.3, 60, 128) - 1.9) / 0.4)
    # Iron as metal: its colour is what it mirrors, a cool grey dulled by its patina, so it reflects as iron does.
    col = F.hexc('#3e4843') * (0.84 + 0.24 * mott[..., None] + 0.05 * fine[..., None])
    col = col + (F.hexc('#7e8480') - col) * (0.75 * scuff)[..., None]
    col = col * (1 - 0.35 * pits[..., None])
    # Rust in flecks, more of it low on the strap where water runs, and bled round each rivet.
    rust = np.maximum(rust, 0.7 * ring)
    col = col + (F.hexc('#6e4529') - col) * (0.85 * rust)[..., None]
    col = col * (1 - 0.35 * ring[..., None])
    col = np.where((head > 0)[..., None], F.hexc('#8c9292') + (F.hexc('#e4e8e8') - F.hexc('#8c9292')) * head[..., None] ** 4, col)
    edge = v < 0.1
    # The lip rubbed bright unevenly, duller and spotted with rust between.
    shine = F.smooth(F.noise(rng, (n, n), 2.0, 2, 16) * 0.5 + 0.5)
    lip = F.hexc('#5a625e') + (F.hexc('#a9b0ae') - F.hexc('#5a625e')) * shine[..., None]
    lip = lip + (F.hexc('#5a3a24') - lip) * (0.5 * rust * (1 - shine))[..., None]
    col = np.where(edge[..., None], lip, col)
    H = np.where(edge, 0.5, 0.4 + 0.6 * head - 0.15 * ring - 0.1 * pits + 0.05 * rust)
    rough = np.where(edge, 0.45 - 0.25 * shine, np.where(head > 0, 0.25, 0.5 + 0.1 * mott + 0.1 * scuff)) + 0.3 * rust
    metal = 1 - 0.6 * rust
    return dict(repeat=0.21, depth=0.006, albedo=np.clip(col, 0, 1), H=H, rough=rough, metal=metal,
                ao=np.where(edge, 1.0, 0.85 + 0.15 * head) * (1 - 0.4 * ring))


def planks(rng):
    """Long boards side by side, seven a repeat across, their grain along them: darkened and worn by use, scratched
    along the grain, grime gathered in the joints and the middles rubbed paler."""
    m = grain(rng, '#5c3f26', 0.66, rings=45)
    n = m['H'].shape[0]
    m = weather(rng, m, '#57493c', 0.25)
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    row = (y[:, 0] * 7).astype(int)
    tone = rng.uniform(0.86, 1.08, 7)[row]
    gap = np.minimum((y * 7) % 1, 1 - (y * 7) % 1) / 7
    joint = gap < 0.003
    grime = 1 - F.smooth(gap / 0.025)
    rub = F.smooth(F.noise(rng, (n, n), 2.8, 1, 5) * 0.4 + 0.3) * F.smooth(gap / 0.04)
    streak = np.fft.ifft2(np.fft.fft2(F.noise(rng, (n, n), 0.5, 30, 250)) * (np.abs(np.fft.fftfreq(n))[None, :] < 0.012)).real
    scratch = np.clip((streak - streak.mean()) / (streak.std() + 1e-9) - 2.2, 0, 1)
    col = m['albedo'] * tone[:, None, None] * (1 - 0.35 * grime[..., None]) * (1 + 0.18 * rub[..., None])
    col = col + (F.hexc('#8a7258') - col) * (0.5 * scratch)[..., None]
    m['albedo'] = np.where(joint[..., None], F.hexc('#1a110a'), np.clip(col, 0, 1))
    m['H'] = np.where(joint, 0.0, m['H'] - 0.15 * scratch)
    m['rough'] = np.where(joint, 0.95, np.clip(m['rough'] - 0.08 * rub, 0, 1))
    m['ao'] = np.where(joint, 0.5, 1.0 - 0.15 * grime)
    m['repeat'], m['depth'] = 1.34, 0.003
    return m


def mirror(rng, dark, bright, rough):
    """Polished metal for small turned parts: the room's light and shade it would mirror painted round it as bands,
    a sharp highlight in each, so it reads as polished where little is near enough to show in it."""
    n = 256
    v, u = (np.mgrid[0:n, 0:n] + 0.5) / n
    t = (u * 2) % 1.0
    f = 0.15 + 0.55 * (0.5 + 0.5 * np.cos(2 * np.pi * t)) ** 3 + 0.9 * np.exp(-((t - 0.18) / 0.03) ** 2)
    f = np.clip(f + 0.02 * F.noise(rng, (n, n), 2.0, 2, 20), 0, 1)
    col = F.hexc(dark) + (F.hexc(bright) - F.hexc(dark)) * f[..., None]
    H = np.full((n, n), 0.5, np.float32)
    return dict(repeat=0.4, depth=0.0001, albedo=np.clip(col, 0, 1), H=H, rough=np.full((n, n), rough, np.float32),
                metal=np.ones((n, n), np.float32), ao=np.ones((n, n), np.float32))


def metal(rng, colour, rough, streak=1.0):
    """Worked metal, brushed along u: fine streaks in its sheen and a little wear."""
    n = 256
    s = F.noise(rng, (n, n), 1.0, 1, 128)
    s = np.fft.ifft2(np.fft.fft2(s) * (np.abs(np.fft.fftfreq(n))[None, :] < 0.02)).real
    s = (s - s.mean()) / (s.std() + 1e-9)
    blot = F.smooth(F.noise(rng, (n, n), 2.6, 1, 8) * 0.3 + 0.5)
    col = F.hexc(colour) * (0.92 + 0.05 * streak * s[..., None]) * (0.9 + 0.12 * blot[..., None])
    H = 0.5 + 0.02 * s
    return dict(repeat=0.4, depth=0.0002, albedo=np.clip(col, 0, 1), H=H, rough=rough + 0.06 * streak * s + 0.08 * blot,
                metal=0.95 + 0 * H, ao=np.ones_like(H))


PICTURES = {
    # New pictures go at the end: each one's seed is its place here, so the pictures before it stay as they are.
    'mahog': lambda rng: grain(rng, '#7a2e18', 0.42, figure=0.45),
    'mahogv': lambda rng: turned(grain(rng, '#7a2e18', 0.42, figure=0.45)),
    'mahogdk': lambda rng: grain(rng, '#561b0d', 0.38, figure=0.4),
    'gilt': gilt,
    'oak': planks,
    'oakv': lambda rng: turned(weather(rng, grain(rng, '#5c3f26', 0.64, rings=50), '#57493c', 0.25)),
    'darkoak': lambda rng: grain(rng, '#4a2e1a', 0.58, rings=55),
    'darkoakv': lambda rng: turned(grain(rng, '#4a2e1a', 0.58, rings=55)),
    'steel': lambda rng: metal(rng, '#9aa1a8', 0.3),
    'brick': brick,
    'brass': lambda rng: metal(rng, '#b08a3e', 0.28),
    'redwood': lambda rng: grain(rng, '#561b0b', 0.52, figure=0.35),
    'redwoodv': lambda rng: turned(grain(rng, '#561b0b', 0.52, figure=0.35)),
    'staves': staves,
    'iron': F.iron,
    'hoop': hoop,
    'chrome': lambda rng: mirror(rng, '#26292d', '#f2f5f8', 0.1),
    'polbrass': lambda rng: mirror(rng, '#3a2506', '#f0bc58', 0.14),
    'pewter': lambda rng: mirror(rng, '#2e3236', '#aab0b4', 0.32),
    'barwood': lambda rng: grain(rng, '#5e2210', 0.2, figure=0.45),
    'barwooddk': lambda rng: grain(rng, '#40140a', 0.22, figure=0.4),
}
# Pictures no piece draws any more: their places above keep the seeds of those after them.
UNUSED = {'steel', 'iron', 'mahogdk'}
MATERIALS = {
    'mahog': dict(picture='mahog', repeat=1.0),
    'mahogv': dict(picture='mahogv', repeat=1.0),
    'mahogdk': dict(picture='mahogdk', repeat=1.0),
    'redwood': dict(picture='redwood', repeat=1.0),
    'redwoodv': dict(picture='redwoodv', repeat=1.0),
    'gilt': dict(picture='gilt', repeat=None),
    'oak': dict(picture='oak', repeat=1.34),
    'oakv': dict(picture='oakv', repeat=1.0),
    'darkoak': dict(picture='darkoak', repeat=1.0),
    'darkoakv': dict(picture='darkoakv', repeat=1.0),
    'steel': dict(picture='steel', repeat=0.4),
    'brick': dict(picture='brick', repeat=1.8),
    'staves': dict(picture='staves', repeat=1.0),
    'iron': dict(picture='iron', repeat=0.8),
    'hoop': dict(picture='hoop', repeat=None),
    'chrome': dict(picture='chrome', repeat=0.4),
    'polbrass': dict(picture='polbrass', repeat=0.4),
    'pewter': dict(picture='pewter', repeat=0.4),
    # The bar's own, darker and polished: the staircase keeps the mahogany it passed with.
    'barwood': dict(picture='barwood', repeat=1.0),
    'barwooddk': dict(picture='barwooddk', repeat=1.0),
    'brass': dict(picture='brass', repeat=0.4),
    # The keg's own surfaces, by their place in its graphics object: its staves, its heads and its cradle.
    'keg_staves': dict(retail=0, repeat=1.0),
    'keg_heads': dict(retail=1, repeat=1.0),
    'keg_cradle': dict(retail=3, repeat=1.0),
    # The cask's one surface.
    'cask': dict(retail=0, repeat=1.0),
}


# --- Shapes -----------------------------------------------------------------------------------

def earcut(poly):
    """Triangles over a simple polygon (2D, either way round), as index triples."""
    p = [np.asarray(q, float) for q in poly]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))
    idx = list(range(len(p))) if area > 0 else list(range(len(p)))[::-1]
    tris = []
    def inside(q, a, b, c):
        d = lambda u, v, w: (u[0] - w[0]) * (v[1] - w[1]) - (v[0] - w[0]) * (u[1] - w[1])
        return d(q, a, b) > 1e-12 and d(q, b, c) > 1e-12 and d(q, c, a) > 1e-12
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = p[i0], p[i1], p[i2]
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 1e-12:
                continue
            if any(inside(p[j], a, b, c) for j in idx if j not in (i0, i1, i2)):
                continue
            tris.append((i0, i1, i2)); idx.pop(k)
            break
        else:
            break
    if len(idx) == 3:
        tris.append(tuple(idx))
    return tris


def flat(mesh, mat, pts, out, uv=None):
    """A flat polygon of any shape, triangulated by ears."""
    pts = np.asarray(pts, float)
    n = np.asarray(out, float); n /= np.linalg.norm(n)
    t = np.cross(n, [0, 0, 1.0] if abs(n[2]) < 0.9 else [1.0, 0, 0]); t /= np.linalg.norm(t)
    b = np.cross(n, t)
    tri = earcut([(q @ t, q @ b) for q in pts])
    if uv is None:
        uv = F.project(pts, n, MATERIALS[mat]['repeat'] or 1.0)
    for i, j, k in tri:
        mesh.face(mat, pts[[i, j, k]], n, np.asarray(uv)[[i, j, k]])


def slab(mesh, mat, poly, z0, z1, side=None, frame=None):
    """A board cut to `poly` (any outline, in its own u, v), `z0` to `z1` thick along its normal; `frame` lays it
    in the world (origin, u axis, v axis, normal), level and upright by default."""
    o, eu, ev, en = frame or (np.zeros(3), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), UP)
    at = lambda q, z: o + eu * q[0] + ev * q[1] + en * z
    flat(mesh, mat, [at(q, z1) for q in poly], en)
    flat(mesh, mat, [at(q, z0) for q in poly], -en)
    c = np.mean([at(q, (z0 + z1) / 2) for q in poly], 0)
    run = 0.0
    for a, b in zip(poly, poly[1:] + poly[:1]):
        quad = [at(a, z0), at(b, z0), at(b, z1), at(a, z1)]
        e = np.asarray(b, float) - np.asarray(a, float)
        out = eu * e[1] - ev * e[0]
        if np.dot(out, np.mean(quad, 0) - c) < 0:
            out = -out
        L = np.linalg.norm(e)
        # A gilt edge is laid by hand, its motif running round the board.
        uv = [(run / MOTIF, 0.0), ((run + L) / MOTIF, 0.0), ((run + L) / MOTIF, 1.0), (run / MOTIF, 1.0)] \
            if MATERIALS[side or mat]['repeat'] is None else None
        run += L
        mesh.face(side or mat, quad, out, uv)


def loft(mesh, mat, rings, cap=(True, True)):
    """Sides between rings of points (each the same count, going round), and flat caps at the ends."""
    rings = [np.asarray(r, float) for r in rings]
    c = np.mean(np.concatenate(rings), 0)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(len(r0)):
            j = (i + 1) % len(r0)
            quad = [r0[i], r0[j], r1[j], r1[i]]
            mid = np.mean(quad, 0)
            axis = np.mean(r1, 0) - np.mean(r0, 0)
            axis /= np.linalg.norm(axis) + 1e-12
            ring_c = (np.mean(r0, 0) + np.mean(r1, 0)) / 2
            out = mid - ring_c - axis * np.dot(mid - ring_c, axis)
            mesh.face(mat, quad, out)
    if cap[0]:
        flat(mesh, mat, rings[0], np.mean(rings[0], 0) - np.mean(rings[1], 0))
    if cap[1]:
        flat(mesh, mat, rings[-1], np.mean(rings[-1], 0) - np.mean(rings[-2], 0))


def rect(cx, cy, hx, hy, z=0.0):
    return [(cx - hx, cy - hy, z), (cx + hx, cy - hy, z), (cx + hx, cy + hy, z), (cx - hx, cy + hy, z)]


def rounded(hx, hy, r, steps=2):
    """A rectangle round the origin with its corners rounded, going anticlockwise."""
    pts = []
    for cx, cy, a0 in ((hx - r, -hy + r, -90), (hx - r, hy - r, 0), (-hx + r, hy - r, 90), (-hx + r, -hy + r, 180)):
        for k in range(steps + 1):
            a = np.radians(a0 + 90 * k / steps)
            pts.append((cx + r * np.cos(a), cy + r * np.sin(a)))
    return pts


def sweep(mesh, path, profile, mats, closed=True, caps=False, crease=40.0):
    """A moulding run along a level `path` (x, y): `profile` is (out, height) pairs, out along the path's right,
    traced with the solid on its right; `mats` names each profile segment's material (a gilt one is laid by hand,
    its motif along the path). Smooth across the profile where it turns less than `crease` degrees."""
    path = [np.asarray(p, float) for p in path]
    if closed:
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(path, path[1:] + path[:1]))
        if area < 0:
            path = path[::-1]
    P = len(path)
    segs = P if closed else P - 1
    seg_n = []
    for i in range(segs):
        d = path[(i + 1) % P] - path[i]
        d /= np.linalg.norm(d)
        seg_n.append(np.array([d[1], -d[0]]))
    miter = []
    for i in range(P):
        if closed or 0 < i < P - 1:
            a, b = seg_n[i - 1], seg_n[i % segs]
            m = a + b; m /= np.linalg.norm(m)
            miter.append(m / max(np.dot(m, b), 0.3))
        else:
            miter.append(seg_n[0] if i == 0 else seg_n[-1])
    along = [0.0]
    for i in range(segs):
        along.append(along[-1] + np.linalg.norm(path[(i + 1) % P] - path[i]))
    prof = np.asarray(profile, float)
    pt = np.diff(prof, axis=0)
    pl = np.linalg.norm(pt, axis=1)
    pn = np.stack([-pt[:, 1], pt[:, 0]], 1) / pl[:, None]
    ps = np.concatenate([[0], np.cumsum(pl)])
    mats = mats if isinstance(mats, (list, tuple)) else [mats] * len(pt)
    runs = {}
    for j, m in enumerate(mats):
        if MATERIALS[m]['repeat'] is None:
            k = j
            while k > 0 and mats[k - 1] == m:
                k -= 1
            e = j
            while e + 1 < len(mats) and mats[e + 1] == m:
                e += 1
            runs[j] = (ps[k], ps[e + 1])
    cos_lim = np.cos(np.radians(crease))
    def pnorm(j, end):
        k = j - 1 if end == 0 else j + 1
        if 0 <= k < len(pn) and mats[k] == mats[j] and np.dot(pn[j], pn[k]) > cos_lim:
            s = pn[j] + pn[k]
            return s / np.linalg.norm(s)
        return pn[j]
    for i in range(segs):
        i1 = (i + 1) % P
        n2 = seg_n[i]
        n3 = np.array([n2[0], n2[1], 0.0])
        for j in range(len(pt)):
            m = mats[j]
            rep = MATERIALS[m]['repeat']
            corners = []
            for (vi, s_along) in ((i, along[i]), (i1, along[i + 1])):
                for e in (0, 1):
                    d, z = prof[j + e]
                    q = path[vi] + miter[vi] * d
                    nd, nz = pnorm(j, e)
                    if rep is None:
                        a0, a1 = runs[j]
                        uv = (s_along / MOTIF, (ps[j + e] - a0) / (a1 - a0))
                    else:
                        uv = (s_along / rep, -ps[j + e] / rep)
                    corners.append(((q[0], q[1], z), n3 * nd + UP * nz, uv))
            a0b, a0t, a1b, a1t = corners
            for tri in ((a0b, a1b, a1t), (a0b, a1t, a0t)):
                v = np.array([c[0] for c in tri]); nn = np.array([c[1] for c in tri]); uv = np.array([c[2] for c in tri])
                fn = np.cross(v[1] - v[0], v[2] - v[0])
                if np.linalg.norm(fn) < 1e-12:
                    continue
                if np.dot(fn, nn.sum(0)) < 0:
                    v, nn, uv = v[::-1], nn[::-1], uv[::-1]
                mesh.add(m, v, nn, uv)
    if caps and not closed:
        for vi, sign in ((0, -1), (P - 1, 1)):
            d = path[1] - path[0] if vi == 0 else path[-1] - path[-2]
            d = np.array([d[0], d[1], 0.0]) / np.linalg.norm(d)
            pts = [(path[vi][0] + miter[vi][0] * dd, path[vi][1] + miter[vi][1] * dd, z) for dd, z in prof]
            flat(mesh, mats[0] if MATERIALS[mats[0]]['repeat'] else mats[-1], pts, d * sign)


def place(dst, src, R=np.eye(3), t=(0, 0, 0)):
    """Everything in `src` turned by `R` and moved by `t`, added to `dst`."""
    t = np.asarray(t, float)
    for mat, (vs, ns, uvs) in src.parts.items():
        for v, n, uv in zip(vs, ns, uvs):
            dst.add(mat, v @ R.T + t, n @ R.T, uv)


def rot(axis, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    x, y, z = np.asarray(axis, float) / np.linalg.norm(axis)
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def turned_part(mat, profile, sides, R=np.eye(3), t=(0, 0, 0), crease=35.0):
    """A turned part (a lathe `profile` of radius and height), turned by `R` and set at `t`."""
    m = F.Mesh()
    m.lathe(mat, profile, sides, crease=crease)
    out = F.Mesh()
    place(out, m, R, t)
    return out


def tilt_to(a, b):
    """The turn taking the up axis to the direction from `a` to `b`, and the length between."""
    d = np.asarray(b, float) - np.asarray(a, float)
    L = np.linalg.norm(d); d /= L
    axis = np.cross(UP, d)
    if np.linalg.norm(axis) < 1e-9:
        return np.eye(3), L
    return rot(axis, np.degrees(np.arccos(np.clip(d[2], -1, 1)))), L


def leg(mesh, mat, foot, top, profile_r, sides=6):
    """A turned leg from `foot` to `top`, its profile given as (radius, share of its length) pairs."""
    R, L = tilt_to(foot, top)
    place(mesh, turned_part(mat, [(r, f * L) for r, f in profile_r], sides), R, foot)


# --- The carved square table (graphics object 0x01003694) -------------------------------------------

# A carved top's moulding, (out, height) from the top's flat edge: a small round-over, a gilt bevel, a cove and a
# rounded lip, then back under.
def top_profile(z_top, gilt_drop, lip_out):
    g0, g1 = z_top - 0.038, z_top - 0.038 - gilt_drop
    return [(0.0, z_top), (0.007, z_top - 0.004), (0.011, z_top - 0.013), (0.011, g0),
            (0.05, g1), (0.058, g1 - 0.004), (0.066, g1 - 0.014), (0.08, g1 - 0.024), (lip_out - 0.012, g1 - 0.03),
            (lip_out, g1 - 0.038), (lip_out, g1 - 0.05), (lip_out - 0.01, g1 - 0.06), (0.03, g1 - 0.06)]


TOP_MATS = ['redwood'] * 3 + ['gilt'] + ['redwood'] * 8


def carved_top(mesh, hx, hy, z_top, gilt_drop=0.055, lip_out=0.115):
    path = rounded(hx, hy, 0.03, 2)
    prof = top_profile(z_top, gilt_drop, lip_out)
    sweep(mesh, path, prof, TOP_MATS)
    flat(mesh, 'redwood', [(x, y, z_top) for x, y in path], UP)
    under = F.inset(F.ccw(list(path)), -0.03)
    flat(mesh, 'redwood', [(x, y, prof[-1][1]) for x, y in under], -UP)
    return prof[-1][1]


def square_table():
    mesh = F.Mesh()
    under = carved_top(mesh, 0.69, 0.50, 0.81)
    # Retail's legs: a solid end board under each end, its foot a shallow V, and two square legs splayed out from
    # it to the floor, each with its edges taken off.
    board = [(-0.493, 0.28), (-0.269, 0.28), (0.0, 0.32), (0.269, 0.28), (0.493, 0.28), (0.493, under - PROUD),
             (-0.493, under - PROUD)]
    def chamfered(x0, x1, y0, y1, z, c=0.012):
        return [(x0 + c, y0, z), (x1 - c, y0, z), (x1, y0 + c, z), (x1, y1 - c, z), (x1 - c, y1, z), (x0 + c, y1, z),
                (x0, y1 - c, z), (x0, y0 + c, z)]
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 0.535, sx * 0.657))
        slab(mesh, 'redwoodv', board, x0, x1, frame=(np.zeros(3), np.array([0, 1.0, 0]), UP, np.array([1.0, 0, 0])))
        for sy in (-1, 1):
            fx0, fx1 = sorted((sx * 0.568, sx * 0.697))
            fy0, fy1 = sorted((sy * 0.379, sy * 0.55))
            ky0, ky1 = sorted((sy * 0.269, sy * 0.493))
            loft(mesh, 'redwoodv', [chamfered(fx0, fx1, fy0, fy1, 0.0), chamfered(x0, x1, ky0, ky1, 0.28 + PROUD)],
                 cap=(True, False))
    return mesh


# --- The low carved table (setup 0x0200129D) -------------------------------------------------------

def low_table():
    mesh = F.Mesh()
    path = rounded(0.6, 1.2, 0.06, 2)
    # A thick top: its slab, a recessed frieze carved in gilt, and a lower band, as retail's.
    prof = [(-0.005, 0.88), (0.0, 0.875), (0.0, 0.845), (-0.042, 0.835), (-0.042, 0.815), (-0.046, 0.735),
            (-0.042, 0.725), (-0.042, 0.712), (0.0, 0.705), (0.0, 0.655), (-0.008, 0.645), (-0.05, 0.645)]
    mats = ['redwood', 'redwood', 'redwood', 'redwood', 'gilt', 'redwood', 'redwood', 'redwood', 'redwood', 'redwood', 'redwood']
    sweep(mesh, path, prof, mats)
    flat(mesh, 'redwood', [(x, y, 0.88) for x, y in F.inset(F.ccw(list(path)), 0.005)], UP)
    flat(mesh, 'redwood', [(x, y, 0.645) for x, y in F.inset(F.ccw(list(path)), 0.05)], -UP)
    # Each end a trestle cut to retail's outline, 20 cm thick: its feet splayed to the toes, a wing each side with its
    # little hook turned in, and an arch between.
    outline = [(-0.707, 0.0), (-0.53, 0.26), (-0.621, 0.35), (-0.644, 0.53), (-0.571, 0.471), (-0.464, 0.45),
               (-0.414, 0.645 - PROUD), (0.414, 0.645 - PROUD), (0.464, 0.45), (0.571, 0.471), (0.644, 0.53),
               (0.621, 0.35), (0.53, 0.26), (0.707, 0.0), (0.408, 0.0), (0.268, 0.239), (0.0, 0.3), (-0.268, 0.239),
               (-0.408, 0.0)]
    for sy in (-1, 1):
        y0, y1 = sorted((sy * 0.8, sy * 1.0))
        slab(mesh, 'redwoodv', outline, y0, y1, frame=(np.zeros(3), np.array([1.0, 0, 0]), UP, np.array([0, 1.0, 0])))
    return mesh


# --- The long plank table (setup 0x020002FB) ------------------------------------------------------

def long_table():
    mesh = F.Mesh()
    # A thick plank top with breadboard ends, retail's 13 cm.
    mesh.box('oak', -1.44, 1.44, -0.67, 0.67, 0.79, 0.92)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 1.44 + sx * PROUD, sx * 1.5))
        mesh.box('oakv', x0, x1, -0.67, 0.67, 0.795, 0.915)
    # Retail's four legs, square, their outer faces upright and their inner faces widening to the top, and a skirt
    # under the top between them.
    for sx in (-1, 1):
        for sy in (-1, 1):
            foot = [(sx * 1.2, sy * 0.42, 0.0), (sx * 1.32, sy * 0.42, 0.0), (sx * 1.32, sy * 0.52, 0.0),
                    (sx * 1.2, sy * 0.52, 0.0)]
            top = [(sx * 1.12, sy * 0.36, 0.79 - PROUD), (sx * 1.32, sy * 0.36, 0.79 - PROUD),
                   (sx * 1.32, sy * 0.52, 0.79 - PROUD), (sx * 1.12, sy * 0.52, 0.79 - PROUD)]
            loft(mesh, 'oakv', [foot, top], cap=(True, False))
    for sy in (-1, 1):
        y0, y1 = sorted((sy * 0.47, sy * 0.5))
        mesh.box('oak', -1.12 - PROUD, 1.12 + PROUD, y0, y1, 0.66, 0.79 - PROUD, skip=('-x', '+x'))
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 1.27, sx * 1.3))
        mesh.box('oakv', x0, x1, -0.36 - PROUD, 0.36 + PROUD, 0.66, 0.79 - PROUD, skip=('-y', '+y'))
    return mesh


# --- The carved red chair (setup 0x02001267) -------------------------------------------------------

def octagon(r, phase=np.pi / 8):
    return [(r * np.cos(phase + a), r * np.sin(phase + a)) for a in np.arange(8) / 8 * 2 * np.pi]


def chair():
    mesh = F.Mesh()
    # A round seat, thick, its edge rolled over top and bottom.
    ring = np.arange(16) / 16 * 2 * np.pi
    seat = [(0.335 * np.cos(a), 0.335 * np.sin(a)) for a in ring]
    roll = [(-0.04, 0.55)] + [(-0.03 + 0.03 * np.sin(t), 0.52 + 0.03 * np.cos(t)) for t in np.linspace(0.4, np.pi - 0.4, 4)] \
        + [(-0.08, 0.46)]
    sweep(mesh, seat, roll, 'redwood')
    flat(mesh, 'redwood', [(0.295 * np.cos(a), 0.295 * np.sin(a), 0.55) for a in ring], UP)
    flat(mesh, 'redwood', [(0.255 * np.cos(a), 0.255 * np.sin(a), 0.46) for a in ring], -UP)
    # Four turned legs splayed out from under it.
    prof = [(0.03, 0.08), (0.034, 0.3), (0.042, 0.4), (0.036, 0.46), (0.04, 1.0)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            foot, top = np.array([sx * 0.25, sy * 0.235, 0.0]), np.array([sx * 0.19, sy * 0.18, 0.465])
            leg(mesh, 'redwoodv', foot, top, prof, 6)
            leg(mesh, 'gilt', foot, top, [(0.0, 0.0), (0.033, 0.0), (0.031, 0.085)], 6)
    # The back: two posts from the seat and a tall octagonal shield leaning back, a gilt rope round its face and
    # a carved boss in its middle.
    lean = np.radians(10.5)
    eu, ev = np.array([0, 1.0, 0]), np.array([np.sin(lean), 0, np.cos(lean)])
    en = np.cross(eu, ev)
    o = np.array([0.21, 0, 0.70])
    # A rounded back, an oval on a narrow foot.
    shield = [(-0.1, 0.0), (0.1, 0.0)] + [(0.28 * np.cos(t), 0.33 + 0.315 * np.sin(t))
                                         for t in np.radians(np.linspace(-66, 246, 14))]
    slab(mesh, 'redwoodv', shield, -0.035, 0.035, side='gilt', frame=(o, eu, ev, en))
    # A carved boss on each face.
    for k in (-1, 1):
        boss = o + en * k * 0.035 + ev * 0.33
        place(mesh, turned_part('gilt', [(0.06, 0.0), (0.055, 0.012), (0.03, 0.024), (0.0, 0.028)], 6),
              tilt_to(boss, boss + en * k)[0], boss - en * k * PROUD)
    for sy in (-1, 1):
        foot, top = np.array([0.2, sy * 0.15, 0.545]), o + eu * sy * 0.15 + ev * 0.03
        R, L = tilt_to(foot, top)
        place(mesh, turned_part('redwoodv', [(0.022, 0.0), (0.018, L * 0.5), (0.022, L)], 6), R,
              foot)
    return mesh


# --- The ring bar (setup 0x020019A3) ---------------------------------------------------------------

# Retail's outline: the front wall's outer face round the C from one tip to the other, and the counter's.
BODY = [(2.99, -0.71), (3.0, -1.41), (2.86, -1.77), (2.61, -2.06), (2.29, -2.23), (1.87, -2.3), (-1.95, -2.3),
        (-2.37, -2.23), (-2.69, -2.06), (-2.93, -1.77), (-3.07, -1.41), (-3.07, 1.4), (-2.93, 1.76), (-2.69, 2.05),
        (-2.37, 2.22), (-1.95, 2.29), (1.87, 2.29), (2.29, 2.22), (2.61, 2.05), (2.86, 1.76), (3.0, 1.4),
        (2.99, 0.69)]
TOP_OUT = [(3.27, -0.71), (3.27, -1.48), (3.09, -1.92), (2.79, -2.28), (2.4, -2.49), (1.87, -2.58), (-1.95, -2.58),
           (-2.48, -2.49), (-2.86, -2.28), (-3.17, -1.92), (-3.35, -1.48), (-3.35, 1.47), (-3.17, 1.91), (-2.86, 2.27),
           (-2.48, 2.48), (-1.95, 2.57), (1.87, 2.57), (2.4, 2.48), (2.79, 2.27), (3.09, 1.91), (3.27, 1.47),
           (3.27, 0.69)]
TOP_IN = [(2.16, -0.71), (2.15, -1.2), (2.12, -1.29), (2.06, -1.38), (1.97, -1.42), (1.87, -1.43), (-1.95, -1.43),
          (-2.04, -1.42), (-2.14, -1.38), (-2.2, -1.29), (-2.23, -1.2), (-2.23, 1.19), (-2.2, 1.29), (-2.14, 1.37),
          (-2.04, 1.41), (-1.95, 1.42), (1.87, 1.42), (1.97, 1.41), (2.06, 1.37), (2.12, 1.29), (2.15, 1.19),
          (2.16, 0.69)]


def offset_path(path, d):
    """An open level path moved `d` to its right, mitred at its corners and square at its ends."""
    path = [np.asarray(p, float) for p in path]
    segs = [(b - a) / np.linalg.norm(b - a) for a, b in zip(path, path[1:])]
    norms = [np.array([t[1], -t[0]]) for t in segs]
    out = []
    for i, p in enumerate(path):
        if i == 0:
            m = norms[0]
        elif i == len(path) - 1:
            m = norms[-1]
        else:
            m = norms[i - 1] + norms[i]; m /= np.linalg.norm(m)
            m = m / max(np.dot(m, norms[i]), 0.3)
        out.append(p + m * d)
    return out


# The bar's wood, one closed solid: its outline at each height, (out from the front wall's line, height, the band's
# material below it), from the counter's top down to under the floor. As retail's, the counter has two levels: the
# upper counter at 1.27 over its back, stepping down 5 cm to a lower ledge at 1.22 round its front, 21 cm deep.
BAR_LEVELS = [(0.06, 1.27, None), (0.07, 1.264, 'barwood'), (0.074, 1.228, 'barwood'), (0.082, 1.22, 'barwood'),
              (0.272, 1.22, 'barwood'), (0.284, 1.213, 'barwood'), (0.288, 1.197, 'barwood'), (0.282, 1.178, 'barwood'),
              (0.27, 1.172, 'barwood'), (0.03, 1.0, 'barwooddk'), (0.03, 0.965, 'gilt'), (0.0, 0.95, 'barwooddk'),
              (0.0, 0.15, 'barwooddk'), (0.03, 0.11, 'barwooddk'), (0.03, SUNK, 'barwooddk')]
# Under the ledge the counter slopes back down into the front wall, as retail's does, to a gilt bead at its foot.


def bar():
    mesh = F.Mesh()
    # Each level's outline: the front wall's line round the C moved out, then back along the counter's inner edge,
    # which drops straight to the floor; the tips' ends join the two. The outline runs anticlockwise.
    rings = [[np.array([x, y, z]) for x, y in offset_path(BODY[::-1], d) + TOP_IN] for d, z, _ in BAR_LEVELS]
    n = len(rings[0])
    outer = len(BODY)
    for k in range(1, len(rings)):
        mat = BAR_LEVELS[k][2]
        upper, lower = rings[k - 1], rings[k]
        run = 0.0
        for i in range(n):
            j = (i + 1) % n
            quad = [lower[i], lower[j], upper[j], upper[i]]
            if np.linalg.norm(quad[1] - quad[0]) < 1e-6 and np.linalg.norm(quad[2] - quad[3]) < 1e-6:
                continue
            out = np.cross(quad[1] - quad[0], quad[3] - quad[0])
            if np.linalg.norm(out) < 1e-12:
                out = np.cross(quad[2] - quad[3], quad[3] - quad[0])
            # The inner edge and the tips' ends take the plain dark wood, the counter's top band its own.
            m = mat if i < outer - 1 else ('barwood' if BAR_LEVELS[k][1] >= 1.17 - 1e-6 else 'barwooddk')
            L = np.linalg.norm(lower[j][:2] - lower[i][:2])
            uv = [(run / MOTIF, 1.0), ((run + L) / MOTIF, 1.0), ((run + L) / MOTIF, 0.0), (run / MOTIF, 0.0)] \
                if MATERIALS[m]['repeat'] is None else None
            run += L
            mesh.face(m, quad, out, uv)
    flat(mesh, 'barwood', rings[0], UP)
    # Raised panels on the front wall, in each length of it between the corners, their backs just inside the wall.
    for a, b in zip(BODY[::-1], BODY[::-1][1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = np.linalg.norm(b - a)
        if L < 0.3:
            continue
        d = (b - a) / L
        nrm = np.array([d[1], -d[0]])
        count = max(1, int(round(L / 0.62)))
        w = L / count
        for k in range(count):
            c = a + d * (w * (k + 0.5))
            hw = w / 2 - 0.07
            ring = lambda off, inset, z0, z1: [
                (*(c - d * (hw - inset) + nrm * off), z0), (*(c + d * (hw - inset) + nrm * off), z0),
                (*(c + d * (hw - inset) + nrm * off), z1), (*(c - d * (hw - inset) + nrm * off), z1)]
            loft(mesh, 'barwooddk', [ring(-0.002, 0.0, 0.24, 0.9), ring(0.014, 0.035, 0.28, 0.86)], cap=(False, True))
    # A brass foot rail on brackets round the outside, a bracket back to the wall at each of its ends.
    rail = BODY[::-1][1:-1]
    sweep(mesh, rail, [(0.18 + 0.024 * np.cos(a), 0.22 + 0.024 * np.sin(a)) for a in
                       np.linspace(0, 2 * np.pi, 7)][::-1], 'brass', closed=False, caps=True)
    def bracket(p, nrm, d):
        arm = lambda off: [(*(p + nrm * off - d * 0.012), 0.205), (*(p + nrm * off + d * 0.012), 0.205),
                           (*(p + nrm * off + d * 0.012), 0.235), (*(p + nrm * off - d * 0.012), 0.235)]
        loft(mesh, 'brass', [arm(0.0), arm(0.18)], cap=(False, True))
    for a, b in zip(rail, rail[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = np.linalg.norm(b - a)
        d = (b - a) / L; nrm = np.array([d[1], -d[0]])
        if L >= 1.0:
            for f in np.linspace(0, 1, max(2, int(L / 1.2) + 1))[1:-1]:
                bracket(a + d * L * f, nrm, d)
    for end, nxt in ((rail[0], rail[1]), (rail[-1], rail[-2])):
        e, x = np.asarray(end, float), np.asarray(nxt, float)
        d = (x - e) / np.linalg.norm(x - e)
        # Out from the wall: the right of the rail's run, which `d` follows at its first end and runs against at its last.
        nrm = np.array([d[1], -d[0]]) if end is rail[0] else np.array([-d[1], d[0]])
        bracket(e + d * 0.03, nrm, d)
    return mesh


# --- The staircase standing for the plank ramp (graphics object 0x010000D6) ------------------------------

# The ramp: 4 m wide, up 6 m from its foot at y 3 to its head at y -5. Its slope still carries the player, so the
# treads sit on it: each tread's middle on the slope, its nosing a half riser above it.
RISERS, RISE, GOING = 32, 0.1875, 0.25
X_IN, X_OUT = 1.88, 2.0


def stairs():
    mesh = F.Mesh()
    for j in range(1, RISERS):
        z = j * RISE
        y_nose = 3.0 - (j - 0.5) * GOING
        y_back = y_nose - GOING
        mesh.box('darkoak', -X_IN + PROUD, X_IN - PROUD, y_back, y_nose + 0.025, z - 0.04, z)
        mesh.box('darkoak', -X_IN + 2 * PROUD, X_IN - 2 * PROUD, y_nose - 0.02, y_nose, z - RISE, z - 0.04 - PROUD)
    # The last riser, up to the floor above, and a landing board from it to the wall, just under the floor's height.
    yb = 3.0 - (RISERS - 0.5) * GOING
    mesh.box('darkoak', -X_IN + PROUD, X_IN - PROUD, yb - 0.02, yb, 6.0 - RISE, 6.0 - 0.04 - PROUD)
    mesh.box('darkoak', -X_IN + PROUD, X_IN - PROUD, -5.0, yb, 6.0 - 0.04, 6.0 - 0.003)
    # A string each side, a sloping board above the treads' ends, its top capped.
    slope, cap, depth = 0.75, 0.3, 0.35
    zt = lambda y: (3.0 - y) * slope + cap
    zb = lambda y: (3.0 - y) * slope - depth
    side = [(3.15, SUNK), (3.15, zt(3.15)), (-5.0, zt(-5.0)), (-5.0, zb(-5.0)), (3.0 - (depth + SUNK) / slope, SUNK)]
    for sx in (-1, 1):
        x0, x1 = sorted((sx * X_IN, sx * X_OUT))
        slab(mesh, 'darkoakv', side, x0, x1, frame=(np.zeros(3), np.array([0, 1.0, 0]), UP, np.array([1.0, 0, 0])))
        a, b = np.array([sx * (X_IN + X_OUT) / 2, 3.15, zt(3.15)]), np.array([sx * (X_IN + X_OUT) / 2, -5.0, zt(-5.0)])
        cap_ring = lambda p: [p + np.array([dx, 0, dz]) for dx, dz in
                              ((-0.075, PROUD), (0.075, PROUD), (0.075, 0.035), (0.05, 0.05), (-0.05, 0.05),
                               (-0.075, 0.035))]
        loft(mesh, 'mahog', [cap_ring(a), cap_ring(b)])
    # A brick base under each string, from the floor up to the string, standing a little proud of it.
    base = [(3.0 - (depth + SUNK - 0.02) / slope, SUNK + PROUD), (-5.0, zb(-5.0) + 0.02), (-5.0, SUNK + PROUD)]
    for sx in (-1, 1):
        x0, x1 = sorted((sx * (X_IN - 0.025), sx * (X_OUT + 0.03)))
        slab(mesh, 'brick', [(y, z - PROUD) for y, z in base], x0, x1,
             frame=(np.zeros(3), np.array([0, 1.0, 0]), UP, np.array([1.0, 0, 0])))
    # The bannisters: a moulded mahogany handrail on turned balusters stood on each string's capping, between
    # square newel posts at the foot and the head.
    rail_h = 0.95
    zr = lambda y: (3.0 - y) * slope + RISE / 2 + rail_h
    bal = [(0.0, 0.0), (0.03, 0.0), (0.03, 0.06), (0.017, 0.13), (0.032, 0.36), (0.017, 0.6), (0.027, 0.68),
           (0.0, 0.72)]
    for sx in (-1, 1):
        xc = sx * (X_IN + X_OUT) / 2
        y_foot, y_head = 2.95, -4.82
        for y in np.arange(y_foot - 0.3, y_head + 0.2, -1 / 3):
            z0 = zt(y) + 0.05 - 0.01
            h = zr(y) - 0.03 - z0
            place(mesh, turned_part('mahogv', [(r, z * h / 0.72) for r, z in bal], 6), np.eye(3), (xc, y, z0))
        a, b = np.array([xc, y_foot, zr(y_foot)]), np.array([xc, y_head, zr(y_head)])
        rail_ring = lambda p: [p + np.array([dx, 0, dz]) for dx, dz in
                               ((-0.03, -0.035), (0.03, -0.035), (0.04, -0.01), (0.035, 0.015), (0.015, 0.032),
                                (-0.015, 0.032), (-0.035, 0.015), (-0.04, -0.01))]
        loft(mesh, 'mahog', [rail_ring(a), rail_ring(b)])
        for y, z0, z1 in ((y_foot + 0.06, SUNK, zr(y_foot) + 0.12), (y_head - 0.06, 6.0 - 0.6, 6.0 + 1.05)):
            loft(mesh, 'mahogv', [rect(xc, y, 0.08, 0.08, z0), rect(xc, y, 0.08, 0.08, z1 - 0.06)], cap=(False, False))
            loft(mesh, 'mahogv', [rect(xc, y, 0.08, 0.08, z1 - 0.06), rect(xc, y, 0.095, 0.095, z1 - 0.04),
                                  rect(xc, y, 0.095, 0.095, z1), rect(xc, y, 0.07, 0.07, z1 + 0.012)], cap=(False, True))
            place(mesh, turned_part('gilt', [(0.035, 0.0), (0.05, 0.04), (0.04, 0.08), (0.012, 0.1),
                                             (0.0, 0.12)], 8), np.eye(3), (xc, y, z1 + 0.012))
    return mesh


# --- The tap kegs (graphics objects 0x01003D56, 0x010036C1, 0x010036C0, 0x010036C2) -------------------------

# The keg lies along y, its front head at y -0.35 with the tap, its back at 0.34, its middle 0.345 up.
KEG_Y0, KEG_Y1, KEG_Z = -0.35, 0.34, 0.345
KEG_SIDES = 20


def keg_radius(y):
    t = (y - (KEG_Y0 + KEG_Y1) / 2) / ((KEG_Y1 - KEG_Y0) / 2)
    return 0.295 + 0.05 * (1 - t * t)


def keg():
    mesh = F.Mesh()
    # The staves, round and bellied, the game's picture laid as the game lays it: along the keg, and from the top
    # down each side to the bottom, so its label shows on both flanks.
    ys = np.linspace(KEG_Y0, KEG_Y1, 7)
    for i in range(len(ys) - 1):
        for k in range(KEG_SIDES):
            quad = []
            for y in (ys[i], ys[i + 1]):
                for a in (k / KEG_SIDES * 2 * np.pi, (k + 1) / KEG_SIDES * 2 * np.pi):
                    r = keg_radius(y)
                    p = np.array([r * np.sin(a), y, KEG_Z + r * np.cos(a)])
                    dr = (keg_radius(y + 1e-3) - keg_radius(y - 1e-3)) / 2e-3
                    n = np.array([np.sin(a), -dr, np.cos(a)]); n /= np.linalg.norm(n)
                    down = a if a <= np.pi else 2 * np.pi - a
                    uv = (1.0 + (y - KEG_Y0) * 1.383, 0.105 + down / np.pi)
                    quad.append((p, n, uv))
            (p00, n00, u00), (p01, n01, u01), (p10, n10, u10), (p11, n11, u11) = quad
            for tri in (((p00, n00, u00), (p10, n10, u10), (p11, n11, u11)), ((p00, n00, u00), (p11, n11, u11), (p01, n01, u01))):
                v = np.array([t[0] for t in tri]); nn = np.array([t[1] for t in tri]); uv = np.array([t[2] for t in tri])
                if np.dot(np.cross(v[1] - v[0], v[2] - v[0]), nn.sum(0)) < 0:
                    v, nn, uv = v[::-1], nn[::-1], uv[::-1]
                mesh.add('keg_staves', v, nn, uv)
    # The heads, sunk a little inside the chimes, the game's picture laid flat on them.
    for y, inner, out in ((KEG_Y0, KEG_Y0 + 0.02, -1), (KEG_Y1, KEG_Y1 - 0.02, 1)):
        r = keg_radius(y)
        rim = [np.array([r * np.sin(a), y, KEG_Z + r * np.cos(a)]) for a in np.arange(KEG_SIDES) / KEG_SIDES * 2 * np.pi]
        head = [np.array([(r - 0.022) * np.sin(a), inner, KEG_Z + (r - 0.022) * np.cos(a)])
                for a in np.arange(KEG_SIDES) / KEG_SIDES * 2 * np.pi]
        uv = lambda p: (0.5 + p[0] * 1.408, 0.5388 - (p[2] - 0.34) * 1.45)
        for k in range(KEG_SIDES):
            q = [rim[k], rim[(k + 1) % KEG_SIDES], head[(k + 1) % KEG_SIDES], head[k]]
            mesh.face('keg_heads', q, (0, out, 0), [uv(p) for p in q])
        flat(mesh, 'keg_heads', head, (0, out, 0), [uv(p) for p in head])
    # The cradle: two chocks under it, hollowed to its round.
    for yc in (-0.2, 0.2):
        prof = [(-0.21, -0.04), (0.21, -0.04), (0.21, 0.12)]
        for a in np.linspace(np.radians(140), np.radians(220), 6)[::-1]:
            r = keg_radius(yc) + PROUD
            prof.append((r * np.sin(a) * -1, KEG_Z + r * np.cos(a)))
        prof.append((-0.21, 0.12))
        cuv = [(1.0 + (x + 0.21) * 2.4, 1.02 - (z + 0.04) * 3.0) for x, z in prof]
        slab(mesh, 'keg_cradle', prof, -0.045, 0.045, frame=(np.array([0, yc, 0]), np.array([1.0, 0, 0]), UP,
                                                             np.array([0, 1.0, 0])))
    tap(mesh)
    return mesh


def tap(mesh):
    """A chrome tap in the front head: a spigot out of the keg, a turned valve on it with a lever handle standing
    up, and a spout turned down."""
    y0, z = KEG_Y0 + 0.01, 0.27
    place(mesh, turned_part('chrome', [(0.0, 0.0), (0.032, 0.0), (0.032, 0.012), (0.018, 0.02), (0.016, 0.07),
                                      (0.022, 0.08), (0.022, 0.1), (0.0, 0.1)], 8), rot((1, 0, 0), 90), (0, y0, z))
    place(mesh, turned_part('chrome', [(0.0, 0.0), (0.016, 0.0), (0.016, 0.06), (0.019, 0.075), (0.012, 0.09),
                                      (0.0, 0.09)], 8), rot((1, 0, 0), 180), (0, y0 - 0.085, z))
    place(mesh, turned_part('chrome', [(0.0, 0.0), (0.024, 0.0), (0.026, 0.02), (0.014, 0.03), (0.0, 0.03)], 8),
          np.eye(3), (0, y0 - 0.055, z + 0.018))
    # The handle, a wide flat paddle of polished brass as the game's tap has, leaning back a little.
    lean = rot((1, 0, 0), -8)
    base = np.array([0, y0 - 0.055, z + 0.04])
    ring = lambda w, d, h: [base + lean @ np.array(q) for q in
                            ((-w, -d, h), (w, -d, h), (w, d, h), (-w, d, h))]
    loft(mesh, 'polbrass', [ring(0.016, 0.014, 0.0), ring(0.02, 0.016, 0.1), ring(0.04, 0.017, 0.33),
                         ring(0.05, 0.018, 0.43), ring(0.042, 0.016, 0.47), ring(0.025, 0.012, 0.485)])


# --- The casks (setups 0x020000A5 and 0x020000A4) ------------------------------------------------

# Retail's cask stands 1.02 m, 0.81 across at its belly; its three hoops where its picture paints its bands, from these
# shares of its height down from the top to these.
CASK_H, CASK_SIDES = 1.02, 12
BANDS = [(0.045, 0.165), (0.45, 0.57), (0.84, 0.965)]


def cask_radius(z):
    t = (z - CASK_H / 2) / (CASK_H / 2)
    return 0.335 + 0.07 * (1 - t * t)


def cask(open_top=False):
    """The cask round and bellied, of oak staves painted anew, three iron hoops standing proud with their rivets
    painted all round, and its top head sunk inside the chime; under 400 triangles. Its underside stands on the
    floor and is not drawn. Open, as the garbage barrel is, it has no top head: its staves' inner faces run down to
    a floor a little above its foot."""
    mesh = F.Mesh()
    vz = lambda v: CASK_H * (1 - v)
    stops = sorted({0.0, CASK_H, *[vz(v) for b in BANDS for v in b]})
    ang = np.arange(CASK_SIDES + 1) / CASK_SIDES * 2 * np.pi
    def ring_pt(z, a, out=0.0):
        r = cask_radius(z) + out
        return np.array([r * np.cos(a), r * np.sin(a), z])
    def band(mat, z0, z1, out, uvs):
        for k in range(CASK_SIDES):
            a0, a1 = ang[k], ang[k + 1]
            quad = [ring_pt(z0, a0, out), ring_pt(z0, a1, out), ring_pt(z1, a1, out), ring_pt(z1, a0, out)]
            mid = (a0 + a1) / 2
            mesh.face(mat, quad, (np.cos(mid), np.sin(mid), 0.0), [uvs(a, z) for a, z in ((a0, z0), (a1, z0), (a1, z1), (a0, z1))])
    hoops = [(vz(v1), vz(v0)) for v0, v1 in BANDS]
    for z0, z1 in zip(stops, stops[1:]):
        if (z0, z1) not in [(round(a, 9), round(b, 9)) for a, b in hoops] and not any(abs(z0 - a) < 1e-6 for a, _ in hoops):
            # One stave a face: the picture's staves are a tenth of it across, so each face takes one, its joints on
            # the face's edges.
            band('staves', z0, z1, 0.0, lambda a, z: (a / (2 * np.pi) * CASK_SIDES * 0.1, -z))
    # The hoops stand 6 mm proud and run down over the staves to them, so no stave shows under them.
    for z_bot, z_top in hoops:
        circ = 2 * np.pi * cask_radius((z_bot + z_top) / 2)
        # One rivet a stave, in the middle of each face.
        # The strap, its top edge bevelled back to the staves at 45 degrees as the game's bright lip, its bottom square.
        k12 = CASK_SIDES / (2 * np.pi)
        lip = z_top - 0.01
        band('hoop', z_bot, lip, 0.006, lambda a, z: (a * k12, 0.1 + 0.9 * (lip - z) / (lip - z_bot)))
        for k in range(CASK_SIDES):
            a0, a1 = ang[k], ang[k + 1]
            mid = (a0 + a1) / 2
            bevel = [ring_pt(lip, a0, 0.006), ring_pt(lip, a1, 0.006), ring_pt(z_top, a1, -0.004), ring_pt(z_top, a0, -0.004)]
            mesh.face('hoop', bevel, (np.cos(mid), np.sin(mid), 1.0), [(a0 * k12, 0.1), (a1 * k12, 0.1), (a1 * k12, 0.0), (a0 * k12, 0.0)])
            under = [ring_pt(z_bot, a0, -0.004), ring_pt(z_bot, a1, -0.004), ring_pt(z_bot, a1, 0.006), ring_pt(z_bot, a0, 0.006)]
            mesh.face('hoop', under, (0, 0, -1), [(a0 * k12, 0.95), (a1 * k12, 0.95), (a1 * k12, 1.0), (a0 * k12, 1.0)])
    r = cask_radius(CASK_H)
    rim = [np.array([r * np.cos(a), r * np.sin(a), CASK_H]) for a in ang[:-1]]
    if not open_top:
        # The top head, sunk 2 cm, of boards across.
        head = [np.array([(r - 0.025) * np.cos(a), (r - 0.025) * np.sin(a), CASK_H - 0.02]) for a in ang[:-1]]
        uv = lambda p: (p[0], p[1])
        for k in range(CASK_SIDES):
            q = [rim[k], rim[(k + 1) % CASK_SIDES], head[(k + 1) % CASK_SIDES], head[k]]
            mesh.face('staves', q, (0, 0, 1), [uv(p) for p in q])
        flat(mesh, 'staves', head, (0, 0, 1), [uv(p) for p in head])
    else:
        # The staves' top ends, their inner faces down to the floor inside, and that floor.
        t = 0.025
        inner = lambda z: [np.array([(cask_radius(z) - t) * np.cos(a), (cask_radius(z) - t) * np.sin(a), z]) for a in ang[:-1]]
        top, low = inner(CASK_H), inner(0.06)
        for k in range(CASK_SIDES):
            j = (k + 1) % CASK_SIDES
            mid = (ang[k] + ang[k + 1]) / 2
            mesh.face('staves', [rim[k], rim[j], top[j], top[k]], (0, 0, 1),
                      [(ang[k] / (2 * np.pi) * CASK_SIDES * 0.1, 0.0), (ang[k + 1] / (2 * np.pi) * CASK_SIDES * 0.1, 0.0),
                       (ang[k + 1] / (2 * np.pi) * CASK_SIDES * 0.1, t), (ang[k] / (2 * np.pi) * CASK_SIDES * 0.1, t)])
            mesh.face('staves', [top[k], top[j], low[j], low[k]], (-np.cos(mid), -np.sin(mid), 0.0),
                      [(ang[k] / (2 * np.pi) * CASK_SIDES * 0.1, -CASK_H), (ang[k + 1] / (2 * np.pi) * CASK_SIDES * 0.1, -CASK_H),
                       (ang[k + 1] / (2 * np.pi) * CASK_SIDES * 0.1, -0.06), (ang[k] / (2 * np.pi) * CASK_SIDES * 0.1, -0.06)])
        flat(mesh, 'staves', low, (0, 0, 1), [(p[0], p[1]) for p in low])
    return mesh


# --- The tankards and the pitcher (setups 0x020000E8, 0x020000E9, 0x020000EA), everywhere -----------------------

# Each is drawn in its setup's frame, so it stands where the game's stood: the setups shift their one part, and the
# game sets them down a few centimetres into the bars and tables they stand on, as it always has.

def handle(mesh, mat, centre, points, w=0.011, d=0.006):
    """A strap handle through `points` (y out from the body, z), on the body's +y side at `centre`."""
    cx, cy = centre
    rings = []
    pts = [np.array([cx, cy + y, z]) for y, z in points]
    for k, p in enumerate(pts):
        t = pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]
        t /= np.linalg.norm(t)
        n = np.cross(t, [1.0, 0, 0]); n /= np.linalg.norm(n)
        rings.append([p + np.array([-w, 0, 0]) - n * d, p + np.array([w, 0, 0]) - n * d,
                      p + np.array([w, 0, 0]) + n * d, p + np.array([-w, 0, 0]) + n * d])
    loft(mesh, mat, rings, cap=(False, False))


def tankard(centre, foot, top, rb, rt, grip, sides=10, light=False):
    """A pewter tankard, turned: a foot ring, its body tapering from `rb` to `rt`, a rolled lip, its inside and floor,
    and a strap handle out to `grip` on its +y side."""
    mesh = F.Mesh()
    h = top - foot
    r = lambda f: rb + (rt - rb) * f
    prof = [(0.0, 0.0), (rb - 0.004, 0.0), (rb + 0.003, 0.008), (rb, 0.018), (r(0.5) + 0.002, h * 0.5), (r(0.9), h * 0.9),
            (rt + 0.004, h - 0.006), (rt, h), (rt - 0.005, h), (rt - 0.005, h * 0.3), (0.0, h * 0.08)]
    if light:
        prof = [(rb + 0.003, 0.0), (rb, 0.018), (rt + 0.004, h - 0.006), (rt, h), (rt - 0.005, h), (rt - 0.005, h * 0.4),
                (0.0, h * 0.35)]
    place(mesh, turned_part('pewter', prof, sides), np.eye(3), (centre[0], centre[1], foot))
    zt, zb = foot + h * 0.8, foot + h * 0.3
    handle(mesh, 'pewter', centre, [(r(0.8) - 0.004, zt), (r(0.8) + 0.03, zt + 0.012), (grip, zt - 0.03),
                                    (grip - 0.008, (zt + zb) / 2), (r(0.3) + 0.02, zb + 0.005), (r(0.3) - 0.004, zb)])
    return mesh


def tankard_tall():
    return tankard((0.06, -0.019), -0.093, 0.159, 0.08, 0.052, 0.12)


def tankard_straight():
    return tankard((0.06, -0.025), -0.074, 0.159, 0.058, 0.062, 0.128, sides=8, light=True)


def pitcher():
    """A bellied pitcher: a dark wooden foot band, pewter above it, a pulled spout to -y and a handle to +y."""
    mesh = F.Mesh()
    cx, cy, foot = 0.049, -0.163, -0.152
    low = [(0.074, 0.0), (0.09, 0.04), (0.1, 0.11)]
    high = [(0.1, 0.11), (0.102, 0.2), (0.082, 0.33), (0.092, 0.4), (0.084, 0.4), (0.075, 0.32), (0.0, 0.3)]
    place(mesh, turned_part('darkoak', low, 10), np.eye(3), (cx, cy, foot))
    place(mesh, turned_part('pewter', high, 10), np.eye(3), (cx, cy, foot))
    # The spout, a trough pulled out of the lip to -y, drawn both sides.
    base = [(-0.05, -0.07, 0.398), (0.0, -0.09, 0.372), (0.05, -0.07, 0.398)]
    tip = [(-0.024, -0.14, 0.412), (0.0, -0.146, 0.398), (0.024, -0.14, 0.412)]
    for side in (1, -1):
        ring = lambda pts: [np.array([cx + x, cy + y, foot + z - (0 if side > 0 else 0.003)]) for x, y, z in pts][::side]
        mid = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 + 0.006) for a, b in zip(base, tip)]
        rings = [ring(base), ring(mid), ring(tip)]
        for r0, r1 in zip(rings, rings[1:]):
            for i in range(2):
                q = [r0[i], r0[i + 1], r1[i + 1], r1[i]]
                n = np.cross(q[1] - q[0], q[3] - q[0])
                mesh.face('pewter', q, n * side if side > 0 else -n)
    handle(mesh, 'pewter', (cx, cy), [(0.082, foot + 0.33), (0.12, foot + 0.35), (0.168, foot + 0.3),
                                      (0.17, foot + 0.2), (0.12, foot + 0.14), (0.098, foot + 0.13)], w=0.013, d=0.007)
    return mesh


# Drawn everywhere the game draws them, as [[model]] tables.
GLOBAL = {
    '0x020000E8': ('pewter tankard, tapered', tankard_tall),
    '0x020000E9': ('pewter tankard', tankard_straight),
    '0x020000EA': ('pitcher', pitcher),
}


# --- Writing ------------------------------------------------------------------------------------

PIECES = {
    '0x01003694': ('carved square table', square_table),
    '0x0200129D': ('low carved table', low_table),
    '0x020002FB': ('long plank table', long_table),
    '0x02001267': ('carved chair', chair),
    '0x020019A3': ('ring bar', bar),
    '0x010000D6': ('staircase', stairs),
    '0x020000A5': ('cask', cask),
    '0x020000A4': ('garbage barrel, open', lambda: cask(True)),
    '0x01003D56': ('Raoul keg', keg),
    '0x010036C1': ('plain keg', keg),
    '0x010036C0': ('Angry Ale keg', keg),
    '0x010036C2': ('Tusker Spit keg', keg),
}


def write_gltf(path, mesh, weld=False):
    """forges.write_gltf, with materials that draw the object's own retail surface (extras.retail_surface)."""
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
    for mat, (vs, ns, uvs) in mesh.parts.items():
        v, n, uv = np.concatenate(vs), np.concatenate(ns), np.concatenate(uvs)
        pos = (v[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        nor = (n[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        nor /= np.linalg.norm(nor, axis=1, keepdims=True) + 1e-12
        uv = uv.astype(np.float32)
        f = np.arange(len(v), dtype=np.uint32)
        if weld:
            pos, nor, uv, f = F.welded(pos, nor, uv)
            v = pos
        attributes = {
            'POSITION': add(pos, componentType=5126, count=len(v), type='VEC3', min=pos.min(0).tolist(), max=pos.max(0).tolist()),
            'NORMAL': add(nor, componentType=5126, count=len(v), type='VEC3'),
            'TEXCOORD_0': add(uv, componentType=5126, count=len(v), type='VEC2'),
        }
        indices = add(f, componentType=5125, count=int(f.size), type='SCALAR')
        spec = MATERIALS[mat]
        if 'retail' in spec:
            m = {'name': mat, 'extras': {'retail_surface': spec['retail']}}
        else:
            pic = spec['picture']
            m = {'name': mat, 'pbrMetallicRoughness': {
                'baseColorTexture': {'index': image(f'{pic}_albedo.png')},
                'metallicRoughnessTexture': {'index': image(f'{pic}_mr.png')},
                'metallicFactor': 1.0, 'roughnessFactor': 1.0},
                'normalTexture': {'index': image(f'{pic}_normal.png')},
                'occlusionTexture': {'index': image(f'{pic}_ao.png')}}
        prims.append({'attributes': attributes, 'indices': indices, 'material': len(materials)})
        materials.append(m)
    doc = {'asset': {'version': '2.0', 'generator': TOOL},
           'scenes': [{'nodes': [0]}], 'scene': 0, 'nodes': [{'mesh': 0}],
           'meshes': [{'primitives': prims}], 'materials': materials,
           'buffers': [{'uri': f'{name}.bin', 'byteLength': offset}],
           'bufferViews': views, 'accessors': acc}
    if images:
        doc['textures'] = [{'source': i} for i in range(len(images))]
        doc['images'] = [{'uri': u} for u in images]
    open(os.path.join(os.path.dirname(path), f'{name}.bin'), 'wb').write(b''.join(chunks))
    open(path, 'w').write(json.dumps(doc, indent=1))
    quantise.quantise(path)  # the pack keeps every model quantised
    lean_pictures.lean(path)  # flat pictures as factors, occlusion in the metal-rough picture's red
    return sum(len(x) for vs in mesh.parts.values() for x in vs[0]) // 3


def entry(i, kind='variant.local'):
    own = i in PIECES and PIECES[i][1] is keg
    author = 'Generated by tn_furniture.py' + ("; drawn with the game's own pictures" if own else '')
    blocks = f'blocks = [{", ".join(chr(34) + b + chr(34) for b in BLOCKS + ALSO.get(i, []))}]\n' if kind == 'variant.local' else 'draws_on = "any"\n'
    return f'''
[[{kind}]]
id = "{i}"
{blocks}author = "{author}"
tool = "{TOOL}"
license = "CC0-1.0"

[[{kind}.lod]]
file = "{OUT}/{i}.gltf"
'''


def manifest(pack):
    """The pieces' [[variant.local]] entries at the manifest's end, and the [[model]] tables of those drawn
    everywhere before the first variant table, replacing this script's earlier ones; a fingerprint already given is
    kept (pyreal-art fingerprint writes them)."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    prints = {}
    for i in GLOBAL:
        m = re.search(r'\[\[model\]\]\nid = "' + i + r'"\n(fingerprint = "[^"]*"\n)?', t)
        if m and m.group(1):
            prints[i] = m.group(1)
        t = re.sub(r'\[\[model\]\]\nid = "' + i + r'"\n.*?\n(?=\[\[(?!model\.lod))', '', t, flags=re.S)
    add = ''.join(f'''[[model]]
id = "{i}"
{prints.get(i, '')}author = "Generated by tn_furniture.py"
tool = "{TOOL}"
license = "CC0-1.0"

[[model.lod]]
file = "{OUT}/{i}.gltf"

''' for i in GLOBAL)
    at = t.find('\n[[variant')
    t = t[:at + 1] + add + t[at + 1:]
    for i in PIECES:
        t = re.sub(r'\n\[\[variant\.local\]\]\nid = "' + i + r'"\n.*?(?=\n\[\[(?!variant\.local\.lod)|\Z)', '', t,
                   flags=re.S)
    t = t.rstrip('\n') + '\n' + ''.join(entry(i) for i in PIECES)
    open(path, 'w').write(t)


def studio(pack, folder):
    """A pack of these pieces alone as plain models, for the studio, which stands them outside the Town Network."""
    os.makedirs(folder, exist_ok=True)
    link = os.path.join(folder, OUT)
    if not os.path.islink(link):
        os.symlink(os.path.join(os.path.abspath(pack), OUT), link)
    open(os.path.join(folder, 'manifest.toml'), 'w').write(
        '[pack]\nformat = 1\nname = "tn furniture studio"\n' + ''.join(entry(i, 'model') for i in {**PIECES, **GLOBAL}))


if __name__ == '__main__':
    pack = sys.argv[1]
    only = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    F.TOOL, F.OUT, F.MATERIALS = TOOL, OUT, MATERIALS
    if '--no-pictures' not in sys.argv:
        for k, (name, paint) in enumerate(PICTURES.items()):
            if name not in UNUSED:
                F.save(pack, name, paint(np.random.default_rng(3694 + k)))
    for i, (name, build) in {**PIECES, **GLOBAL}.items():
        if only and i not in only:
            continue
        print(i, name, write_gltf(os.path.join(pack, OUT, f'{i}.gltf'), build()), 'triangles')
    manifest(pack)
    if '--studio' in sys.argv:
        studio(pack, sys.argv[sys.argv.index('--studio') + 1])
