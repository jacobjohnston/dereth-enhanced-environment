# hub_plates.py <cell polygons.jsonl> <pack folder> [--install]: the Facility Hub's level plates made anew in the Town
# Network signs' style (signs.py): a plate in a moulded frame with corner bosses, its number in raised Cinzel letters,
# the metal rising with the levels it stands for: 10 and 15 bronze, 20 and 25 silver, 30 and 35 gold, 40 and 45
# platinum. Retail spells each number with two digit tiles that other rooms share (0x010028F0-F9), so each plate is
# drawn in its room's own model ([[variant.cell]], hiding nothing) where its two tiles stood, and the tiles draw a
# speck hidden behind it in the hub alone ([[variant.local]]). Every shape and picture is drawn from code.
# The polygons come from the dump hub_halls.py reads. Needs signs.py's Python (numpy, scipy, shapely, fontTools,
# uharfbuzz, triangle) and ImageMagick (`magick`).
import json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import signs as S
import hub_halls as H

TOOL = 'hub_plates.py'
OUT = 'cells/8A02'
BLOCKS = ['0x8A02']
UP = np.array([0.0, 0.0, 1.0])

# Retail's digit tiles: the tens (0x010028F9 one, F7 two, F0 three, F2 four) and the ones (F5 five, F6 zero).
TILES = ['0x010028F0', '0x010028F2', '0x010028F5', '0x010028F6', '0x010028F7', '0x010028F9']
# Each room's two numbers: its cell, the wall's facing (landblock x), the tiles' line (x), and each number with the
# middle of its two tiles (y, z), landblock metres.
ROOMS = {
    0x8A0201DA: ('bronze', -1, 81.567, [('15', -56.744), ('10', -63.196)]),
    0x8A0201FD: ('silver', -1, 111.567, [('25', -56.744), ('20', -63.196)]),
    0x8A0201AD: ('gold', 1, 38.433, [('35', -56.744), ('30', -63.196)]),
    0x8A02018B: ('platinum', 1, 8.433, [('45', -56.744), ('40', -63.196)]),
}
TILE_Z = 1.9775

# A number plate: a little wider than retail's two tiles (0.4 x 0.3 m) so the frame leaves the digits their size.
PLATE = dict(w=0.44, h=0.32, fw=0.034, fit=(0.31, 0.185), nominal=0.00027)
METALS = ['bronze', 'silver', 'gold', 'platinum']


# --- Pictures ---------------------------------------------------------------------------------

# Each metal: its worn colour and low colour, the tarnish in its hollows and how much, its roughness; the raised
# work's rubbed colour; the field's darker colour.
LOOKS = {
    'bronze': dict(c='#cc8448', low='#5e3418', tarnish='#3a4a30', t=0.4, rough=0.42, hi='#f6b878', field='#6a4022'),
    'silver': dict(c='#b4b2ac', low='#55524c', tarnish='#221d17', t=0.65, rough=0.4, hi='#ecebe6', field='#3a3834'),
    'gold': dict(c='#f0bc44', low='#8a6014', tarnish='#5a4210', t=0.25, rough=0.36, hi='#ffe488', field='#7a5612'),
    'platinum': dict(c='#e4ebf4', low='#9aa2ae', tarnish='#6a7280', t=0.1, rough=0.32, hi='#ffffff', field='#283042'),
}


# How much of each part shines as metal; the rest takes the lamplight as colour, so each metal reads in the hub's dim light.
METAL = {'frame': 0.6, 'field': 0.3, 'raised': 0.7}


def frame_pic(rng, k):
    L = LOOKS[k]
    m = F.hammered(rng, 512, 0.5, 10, F.hexc(L['c']), F.hexc(L['low']), METAL['frame'], L['rough'], -0.5)
    return F.tarnish(rng, m, L['tarnish'], L['t'])


def field_pic(rng, k):
    L = LOOKS[k]
    m = F.hammered(rng, 512, 0.6, 6, F.hexc(L['field']), F.hexc(L['low']) * 0.6, METAL['field'], L['rough'] + 0.14, -0.6)
    m['H'] = 0.5 + 0.12 * (m['H'] - 0.5)
    m['depth'] = 0.0006
    mottle = F.smooth(F.noise(rng, m['H'].shape, 2.8, 1, 6) * 0.35 + 0.4)[..., None]
    m['albedo'] = m['albedo'] * (0.85 + 0.15 * (1 - mottle))
    return m


def raised_pic(rng, k):
    L = LOOKS[k]
    m = F.hammered(rng, 512, 0.3, 14, F.hexc(L['hi']), F.hexc(L['c']), METAL['raised'], L['rough'] - 0.06, -0.6)
    m['H'] = 0.5 + 0.2 * (m['H'] - 0.5)
    return F.tarnish(rng, m, L['tarnish'], L['t'] * 0.35)


PICTURES = {f'plate_{k}_{part}': (lambda rng, k=k, f=f: f(rng, k)) for k in LOOKS
            for part, f in (('frame', frame_pic), ('field', field_pic), ('raised', raised_pic))}


# --- Shapes -----------------------------------------------------------------------------------

def setup(w, h, fw, depth=0.012):
    """signs.py's measures for a plate w x h with a frame fw wide, its back on the wall (y 0) and its face toward +y."""
    k = fw / 0.06
    S.X0, S.X1, S.Z0, S.Z1 = -w / 2, w / 2, 0.0, h
    S.WALL, S.YB = 0.0, 0.004
    S.YF = S.YB + depth
    S.FW = fw
    S.BEAD = (0.010 * k, 0.0035 * k)
    S.BOSS = (0.017 * k, 0.007 * k)
    S.LW, S.LB, S.TOL, S.BOLD = 0.0035, 0.0025, 0.0005, 0.0003
    return k


def profile(k):
    """signs.py's frame moulding scaled to this frame's width."""
    pts = [(0.000, 0.000, True), (0.000, 0.004, True), (0.006, 0.006, False), (0.014, 0.010, False),
           (0.022, 0.018, False), (0.031, 0.021, False), (0.041, 0.016, False), (0.052, 0.012, False),
           (0.060, 0.007, True)]
    pts = [(w * k, hh * k, hard) for w, hh, hard in pts] + [(0.060 * k, -(S.YF - S.YB), True)]
    return [(S.FW - w, hh, hard) for w, hh, hard in pts]


def body(mesh, frame, field, raised):
    """The plate in its metal: frame, bead, field, corner bosses and standoffs."""
    outer = (S.X0, S.X1, S.Z0, S.Z1)
    k = S.FW / 0.06
    S.moulding(mesh, frame, outer, profile(k), 0.4)
    S.moulding(mesh, raised, outer, S.bead_profile(), 0.3)
    fx0, fx1, fz0, fz1 = S.X0 + S.FW, S.X1 - S.FW, S.Z0 + S.FW, S.Z1 - S.FW
    mesh.add(field, [(fx0, S.YF, fz0), (fx1, S.YF, fz0), (fx1, S.YF, fz1), (fx0, S.YF, fz1)], [(0, 1, 0)] * 4,
             [(fx0 / 0.6, fz0 / 0.6), (fx1 / 0.6, fz0 / 0.6), (fx1 / 0.6, fz1 / 0.6), (fx0 / 0.6, fz1 / 0.6)],
             [(0, 2, 1), (0, 3, 2)])
    corners = [(x, z) for x in (S.X0 + S.FW / 2, S.X1 - S.FW / 2) for z in (S.Z0 + S.FW / 2, S.Z1 - S.FW / 2)]
    for x, z in corners:
        S.boss(mesh, raised, x, z, S.YF + 0.019 * k, *S.BOSS)
        S.post(mesh, frame, x, z, r=0.006)


def number_plate(text, metal):
    mesh = S.Mesh()
    setup(PLATE['w'], PLATE['h'], PLATE['fw'])
    S.NOMINAL, S.SQUEEZE = PLATE['nominal'], 0.9
    names = {p: f'plate_{metal}_{p}' for p in ('frame', 'field', 'raised')}
    body(mesh, names['frame'], names['field'], names['raised'])
    S.letters(mesh, names['raised'], S.lettering(text, None, PLATE['fit']))
    return mesh


# --- Placing ----------------------------------------------------------------------------------

def wall_behind(cell, at, n):
    """The nearest of the cell's polygons straight behind `at` (landblock metres), seen along -n: its distance."""
    best = None
    for poly in cell['polys']:
        w = H.world(cell, poly)
        nrm = np.cross(w[1] - w[0], w[2] - w[0])
        if np.linalg.norm(nrm) < 1e-9:
            continue
        nrm /= np.linalg.norm(nrm)
        den = np.dot(nrm, -n)
        if abs(den) < 0.5:
            continue
        t = np.dot(nrm, w[0] - at) / den
        if t < -0.05 or t > 1.0:
            continue
        p = at - n * t
        # Inside the polygon: on the same side of every edge.
        s = [np.dot(np.cross(w[(i + 1) % len(w)] - w[i], p - w[i]), nrm) for i in range(len(w))]
        if min(s) >= -1e-6 or max(s) <= 1e-6:
            best = t if best is None or t < best else best
    return best


def place(mesh, cell, foot, n, into):
    """Moves a plate (x across, face +y, z up, its foot at 0) to `foot` on the wall facing `n`, in the cell's frame."""
    xs = np.cross(n, UP)
    M = np.stack([xs, n, UP], 1)
    R = H.quat(cell['q'], np.eye(3)).T
    for mat, (ps, ns, uvs, ts, _) in mesh.parts.items():
        base = 0
        for p, nn, uv, t in zip(ps, ns, uvs, ts):
            w = p @ M.T + foot
            into.add(mat, (w - cell['o']) @ R, (nn @ M.T) @ R, uv, t - base)
            base += len(p)
    return into


def build(polys, pack):
    allc = H.cells(polys)
    made = []
    for c, (metal, face, x, numbers) in ROOMS.items():
        cell, n = allc[c], np.array([face, 0.0, 0.0])
        out = S.Mesh()
        for text, y in numbers:
            at = np.array([x, y, TILE_Z])
            d = wall_behind(cell, at, n)
            wall = at - n * (d if d is not None else 0.1)
            plate = number_plate(text, metal)
            place(plate, cell, wall - UP * PLATE['h'] / 2, n, out)
            print(f'0x{c:08X} {text} {metal}, wall {d if d is None else round(d, 3)} m behind the tiles')
        made.append((c, out, f'{c & 0xFFFF:04x}-plates'))
    result = []
    for c, mesh, file in made:
        tri = S.write_gltf(os.path.join(pack, OUT, f'{file}.gltf'), mesh, weld=True)
        env, shape = allc[c]['env'].split('/')
        result.append((c, env, int(shape), file, tri))
        print(f'{file}: {tri} triangles')
    hidden(pack)
    return result


def hidden(pack):
    """The digit tiles' stand-in: one speck of the field 9 cm behind the tile's face, inside the plate."""
    mesh = S.Mesh()
    mesh.add('plate_bronze_field', [(0, 0.09, 0), (0.001, 0.09, 0), (0, 0.09, 0.001)], [(0, -1, 0)] * 3,
             [(0, 0), (0.01, 0), (0, 0.01)], [(0, 2, 1)])
    S.write_gltf(os.path.join(pack, OUT, 'plate-tile-hidden.gltf'), mesh, weld=True)


# --- The manifest -----------------------------------------------------------------------------

def install(pack, made):
    path = os.path.join(pack, 'manifest.toml')
    text = open(path).read()
    # Each of this script's tables, its lines unbroken by a blank one, so no other table is taken with it.
    text = re.sub(r'\[\[variant\.(?:cell|local)\]\]\n(?:[^\n]+\n)*?tool = "hub_plates\.py"\n(?:[^\n]+\n)*?'
                  r'\[\[variant\.(?:cell|local)\.lod\]\]\nfile = "[^"]*"\n\n?', '', text)
    add = ''
    for c, env, shape, file, _ in made:
        add += f'''[[variant.cell]]
cell = "0x{c:08X}"
environment = "{env}"
shape = {shape}
hide = []
author = "Level plates made by {TOOL} in the Facility Hub; lettering in Cinzel by The Cinzel Project Authors"
tool = "{TOOL}"
license = "CC0-1.0"
[[variant.cell.lod]]
file = "{OUT}/{file}.gltf"

'''
    for id in TILES:
        add += f'''[[variant.local]]
id = "{id}"
blocks = {json.dumps(BLOCKS)}
author = "A speck hidden behind the Facility Hub's level plates, made by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"
[[variant.local.lod]]
file = "{OUT}/plate-tile-hidden.gltf"

'''
    open(path, 'w').write(text.rstrip('\n') + '\n\n' + add.rstrip('\n') + '\n')


if __name__ == '__main__':
    polys, pack = sys.argv[1], sys.argv[2]
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    F.OUT = OUT
    if '--no-pictures' not in sys.argv:
        for k, (name, paint) in enumerate(PICTURES.items()):
            F.save(pack, name, paint(np.random.default_rng(4500 + k)))
    made = build(polys, pack)
    if '--install' in sys.argv:
        install(pack, made)
