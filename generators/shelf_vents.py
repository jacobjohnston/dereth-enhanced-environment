# Aerfalle Keep's lava vents on both open sides of the spire ledge in the lava hall (0x01F5). The game vents only
# its north face: smoke plumes, glowing haze, hanging flames, embers and a red light up the shaft north of it, from
# the lava floor past the ledge's top (cells 0x01F501DF, 0x01F50208, 0x01F50243), and a few on the top by its north
# edge (0x01F50244). Its east face had none. Each is copied mirrored across the ledge's corner (5, -125) into the
# cell it lands in, as `statics` of a [[variant.cell]] hiding nothing. Lava drapes off the ledge's lava top along the
# whole of both faces and gathers into three streams of different sizes a face, each ending in a pool on the floor,
# cut by height into the cells it passes; the top's cell, which holds no fall, draws one speck inside the ledge's
# solid stone, as a [[variant.cell]] must draw a model. The lava's picture is painted from code to match the lava
# Pyreal draws live on the top (gbuffer.wgsl's `lava`): dark rounded crust plates split by glowing seams, melting to
# streaked orange down the falls. Pyreal runs it down the falls (`extras.scroll`); others draw it still.
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
# shelf_vents.py <pack folder> [--install]
import json, math, os, re, struct, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quantise
import lean_pictures
import forges as F

TOOL = 'shelf_vents.py'
OUT = 'cells/01F5'
CORNER = (5.0, -125.0)  # the ledge's north-east corner, landblock metres
# The cells the copies and falls land in: environment, shape, and frame origin and turn (degrees).
CELLS = {
    0x01F501DF: ('0x0D000044', 0, (0.0, -120.0, -6.0), 90.0),
    0x01F50208: ('0x0D000050', 0, (0.0, -120.0, 0.0), 90.0),
    0x01F50243: ('0x0D0000A0', 0, (0.0, -120.0, 6.0), 0.0),
    0x01F501E2: ('0x0D0000D8', 0, (10.0, -130.0, -6.0), 0.0),
    0x01F5020B: ('0x0D0000E4', 0, (10.0, -130.0, 0.0), 0.0),
    0x01F50247: ('0x0D00006B', 0, (10.0, -130.0, 6.0), 0.0),
    0x01F50244: ('0x0D000094', 0, (0.0, -130.0, 6.0), 90.0),
}
# The top's cell holds no fall: its speck's place inside the ledge's stone, in its frame.
SPECK = (0x01F50244, (0.0, 0.0, -3.0))
# The ledge: its faces' heights (floor, a cell's floor midway, stone top) and its lava sheet's height (part
# 0x0100192A of 0x0200068F at the top's origin, 0.5 m up).
FLOOR, MID, TOP, LAVA = -6.0, 0.0, 6.0, 6.5
# Each face: the cells by height (floor to mid, mid to top, above), where its edge lies and its outward way.
FACES = {
    'north': dict(cells=(0x01F501DF, 0x01F50208, 0x01F50243), out=(0.0, 1.0), along=(1.0, 0.0)),
    'east': dict(cells=(0x01F501E2, 0x01F5020B, 0x01F50247), out=(1.0, 0.0), along=(0.0, 1.0)),
}
# Each face's streams along its edge, in the north edge's x (the east edge's y is x - 130, mirrored across the
# corner): the stretch of edge each drains, from the shaft's wall to just past the corner where the faces' sheets
# meet, and where its stream falls and how wide (metres).
STREAMS = [(-4.95, -0.7, -2.7, 1.5), (-0.7, 1.6, 0.6, 0.55), (1.6, 5.25, 3.4, 1.05)]
# How far below the lip the sheet has gathered into its streams (metres of flow).
GATHER = 3.5
# The north vents as the game places them: setup, landblock x, y, z and the quaternion's w and z.
NORTH = [
    # 0x01F501DF, the lava floor
    ('0x02000694', 3.27677, -120.954, -5.995, 0.00743736, 0.999972),  # smoke plume
    ('0x02000694', -3.12469, -121.772, -5.995, 0.00743736, 0.999972),
    ('0x02000694', 0.378252, -117.654, -5.995, 0.00743736, 0.999972),
    ('0x02000696', 2.90619, -119.437, -5.995, 0.00743736, 0.999972),  # glowing haze
    ('0x02000696', -2.16225, -120.197, -5.995, 0.00743736, 0.999972),
    ('0x02000691', 0.787716, -122.349, -4.55163, -0.0561995, 0.99842),  # hanging flames
    ('0x02000691', -2.71546, -123.727, -2.76292, -0.0561995, 0.99842),
    ('0x02000691', 1.64941, -122.073, -1.59767, 0.00109957, 0.999999),
    ('0x0200067E', -1.50728, -122.945, -3.79388, -0.0561995, 0.99842),  # embers
    ('0x0200067E', 3.17652, -123.785, -3.79388, -0.0561995, 0.99842),
    ('0x0200067E', -4.4927, -122.287, -1.59767, 0.00109957, 0.999999),
    # 0x01F50208, up the face
    ('0x02000691', 2.13694, -123.48, 3.70449, -0.0192375, 0.999815),
    ('0x02000691', -0.0364331, -123.653, 3.04411, -0.00248405, 0.999997),
    ('0x02000691', -4.6175, -123.302, 3.04411, -0.00248405, 0.999997),
    ('0x0200067E', -2.77307, -123.714, 3.04411, -0.00248405, 0.999997),
    ('0x0200067E', 2.29058, -124.487, 3.04411, -0.00248405, 0.999997),
    ('0x0200067E', -4.32761, -124.509, 0.398, -0.0446722, 0.999002),
    ('0x0200067E', 0.361429, -124.482, 0.74575, -0.0446722, 0.999002),
    ('0x02000691', 3.21687, -124.48, 0.44584, -0.0561995, 0.99842),
    ('0x02000691', -1.84056, -124.506, 0.217221, -0.0561995, 0.99842),
    ('0x020007FD', 0.0, -120.0, 2.5, -0.707107, -0.707107),  # red light
    # 0x01F50243, at the ledge's top
    ('0x02000694', -2.978, -123.535, 6.5, 0.999909, -0.013526),
    ('0x02000696', 1.47, -123.655, 6.5, 0.999909, -0.013526),
    ('0x0200067E', 0.772, -124.701, 6.005, 0.011746, -0.999931),
    ('0x02000691', -1.474, -124.753, 6.005, 0.011746, -0.999931),
    # 0x01F50244, on the top by its north edge (its plume in the middle copies onto itself and is left out)
    ('0x02000696', -3.28808, -126.625, 7.0, -0.0383443, -0.999265),
    ('0x02000694', 1.77908, -126.567, 6.67705, 0.000438411, -1.0),
    ('0x0200067E', 0.848116, -126.289, 6.005, 0.0097326, 0.999953),
    ('0x02000691', -2.05958, -126.21, 6.005, 0.0097326, 0.999953),
]


def cell_of(x, y, z):
    """The copy's cell: the ledge's top above its stone, else the column east of it by height."""
    if x < CORNER[0]:
        return 0x01F50244
    return 0x01F501E2 if z < 0 else 0x01F5020B if z < 6 else 0x01F50247


def east():
    """Each north vent mirrored across the line through the corner at 45 degrees, by cell, in the cell's frame:
    (x, y) from the corner becomes (y, x), and a turn t becomes 270 - t, so what faced the north wall faces the east."""
    out = {c: [] for c in CELLS}
    for id, x, y, z, w, qz in NORTH:
        dx, dy = x - CORNER[0], y - CORNER[1]
        wx, wy = CORNER[0] + dy, CORNER[1] + dx
        c = cell_of(wx, wy, z)
        _, _, o, turn = CELLS[c]
        t = math.radians(-turn)
        lx, ly = wx - o[0], wy - o[1]
        at = (lx * math.cos(t) - ly * math.sin(t), lx * math.sin(t) + ly * math.cos(t), z - o[2])
        out[c].append((id, at, (270.0 - math.degrees(2 * math.atan2(qz, w)) - turn) % 360.0))
    return out


def speck(pack, cell):
    """The cell's model: one millimetre triangle inside the ledge's stone, never seen."""
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    name = f'{cell & 0xFFFF:04x}-speck'
    x, y, z = SPECK[1]
    # glTF is y up: the cell's (x, y, z) is (x, z, -y).
    pos = [(x, z, -y), (x, z, -y - 0.001), (x + 0.001, z, -y)]
    nor = [(0.0, -1.0, 0.0)] * 3
    raw = b''.join(struct.pack('<3f', *p) for p in pos) + b''.join(struct.pack('<3f', *n) for n in nor)
    raw += struct.pack('<3H', 0, 1, 2) + b'\0\0'
    doc = {'asset': {'version': '2.0', 'generator': TOOL}, 'scenes': [{'nodes': [0]}], 'scene': 0,
           'nodes': [{'mesh': 0}],
           'meshes': [{'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1}, 'indices': 2, 'material': 0}]}],
           'materials': [{'name': 'speck', 'pbrMetallicRoughness': {
               'baseColorFactor': [0.05, 0.02, 0.02, 1.0], 'metallicFactor': 0.0, 'roughnessFactor': 1.0}}],
           'buffers': [{'uri': f'{name}.bin', 'byteLength': len(raw)}],
           'bufferViews': [{'buffer': 0, 'byteOffset': 0, 'byteLength': 36, 'target': 34962},
                           {'buffer': 0, 'byteOffset': 36, 'byteLength': 36, 'target': 34962},
                           {'buffer': 0, 'byteOffset': 72, 'byteLength': 6, 'target': 34963}],
           'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': 3, 'type': 'VEC3',
                          'min': [min(p[k] for p in pos) for k in range(3)],
                          'max': [max(p[k] for p in pos) for k in range(3)]},
                         {'bufferView': 1, 'componentType': 5126, 'count': 3, 'type': 'VEC3'},
                         {'bufferView': 2, 'componentType': 5123, 'count': 3, 'type': 'SCALAR'}]}
    open(os.path.join(pack, OUT, f'{name}.bin'), 'wb').write(raw)
    path = os.path.join(pack, OUT, f'{name}.gltf')
    open(path, 'w').write(json.dumps(doc, indent=1))
    quantise.quantise(path)  # the pack keeps every model quantised
    lean_pictures.lean(path)  # flat pictures as factors, occlusion in the metal-rough picture's red
    return f'{OUT}/{name}.gltf'


# --- Lava falls --------------------------------------------------------------------------------

# Pyreal's live lava (gbuffer.wgsl, linear): its crust's deep, body and top, the molten ramp from dull through red
# and orange to yellow (its orange and yellow brighter here, as a material's glow is fainter than the lava's own),
# its plates' size, and its seams' half width closed and open and their rim (metres), a little wider here.
DEEP, BODY, CRUSTTOP = (0.004, 0.0018, 0.0015), (0.011, 0.0035, 0.0045), (0.028, 0.012, 0.009)
DULL, RED, ORANGE, YELLOW = (0.12, 0.006, 0.003), (0.3, 0.005, 0.002), (0.85, 0.3, 0.01), (1.0, 0.82, 0.25)
PLATE, SEAM, RIM = 0.75, (0.02, 0.06), 0.05
# The falls' pictures run down their flow this many picture-widths a second (glTF `extras.scroll`), whole repeats
# in Pyreal's ten-minute clock; laid down the picture's second axis.
SCROLL = 0.2
DOWN = np.array([0.0, 1.0])
ACROSS = np.array([1.0, 0.0])
# Metres a picture-width covers: across, along the flow on the top, and down the falls (a little drawn out).
WIDE, SLOW, FAST = 3.0, 3.0, 4.5


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def ramp(t, keys, cols):
    return np.stack([np.interp(t, keys, np.array(cols)[:, k]) for k in range(3)], -1)


# The pictures down a fall, by the share of the top's crust plates melted through: the top's own pattern on the
# tongue that reaches back over the top, held still as the top's crust is, and all orange from the edge's roll down
# (0.45 metres of flow from the fall's start half a metre in on the top), running down the fall.
MELTS = [('lava-crust', 0.0, 0.0), ('lava-molten', 1.0, 0.45)]


def lava_picture(rng, level):
    """The top's lava as Pyreal draws it: rounded plates of dark mottled crust, the seams between them molten,
    hottest down their middles, each seam open its own amount, now and then a plate thinned to a dull red; with
    `level` of the plates melted through to orange. Repeats both ways, WIDE metres, every level's plates alike."""
    n = 1024
    count = round(WIDE / PLATE)
    first, edge, which = F.cells(rng, count, n)
    d = edge * PLATE / 2  # metres to the seam
    k = count * count
    opened = rng.random(k)[which]
    half = SEAM[0] + (SEAM[1] - SEAM[0]) * opened
    core = 1 - F.smooth((d - 0.4 * half) / (0.6 * half))
    rim = 1 - F.smooth((d - half) / RIM)
    molten = np.maximum(F.smooth(core / 0.4), 0.6 * rim)
    hot = 0.15 + (0.4 + 0.45 * opened - 0.15) * core
    fine = F.noise(rng, (n, n), 1.3, 40, 300)
    mottle = F.noise(rng, (n, n), 2.0, 3, 30)
    thin = (rng.random(k)[which] > 0.82) * F.smooth((mottle + 0.3) / 1.2) * 0.6
    hot = np.where(thin > molten, np.maximum(hot, 0.1 + 0.2 * thin), hot)
    molten = np.maximum(molten, thin)
    grain = np.clip(0.5 + 0.25 * fine + 0.15 * mottle, 0, 1)
    top = F.smooth((d - half) / 0.3)
    crust = np.array(DEEP) + (ramp(F.smooth((grain - 0.35) / 0.45), [0, 1], [BODY, CRUSTTOP]) - np.array(DEEP)) * top[..., None]
    crust *= (0.8 + 0.4 * grain)[..., None]
    # The plates melted through: orange, stirred red and yellow, their old seams still the hottest; the next to go
    # thinned to a dull red glow, so a plate going from one picture to the next steps through it.
    life = rng.random(k)[which]
    gone = (life < level).astype(np.float32)
    worn = ((life >= level) & (life < level + 0.3) & (level > 0)).astype(np.float32)
    swirl = F.noise(rng, (n, n), 2.4, 2, 24)
    hot = np.where(gone > 0, np.maximum(hot, np.clip(0.55 + 0.1 * swirl + 0.04 * fine, 0.4, 0.72)), hot)
    hot = np.where(worn > 0, np.maximum(hot, 0.2 + 0.08 * mottle), hot)
    # Streaks down the flow through the melted plates, yellow and deep red, so the run reads from afar.
    hot = np.where(gone > 0, np.clip(hot + 0.22 * streaks(rng, n), 0.3, 0.9), hot)
    molten = np.maximum(np.maximum(molten, gone), 0.75 * worn)
    c = crust + (ramp(hot, [0.0, 0.35, 0.7, 1.0], [DULL, RED, ORANGE, YELLOW]) - crust) * np.clip(molten, 0, 1)[..., None]
    dome = top * (1 - 0.6 * (first * PLATE / 0.6) ** 2) * (1 - gone) * (1 - 0.5 * worn)
    H = 0.7 * np.clip(dome, 0, 1) + 0.04 * fine
    return dict(repeat=WIDE, depth=0.03, albedo=srgb(c).astype(np.float32), H=H.astype(np.float32),
                rough=(0.35 + 0.55 * (1 - molten)).astype(np.float32), metal=0 * H,
                ao=(0.7 + 0.3 * np.clip(dome, 0, 1)).astype(np.float32))


def streaks(rng, n):
    """Noise drawn out down the picture's second axis, repeating both ways: about -1 to 1."""
    f = np.fft.fftfreq(n) * n
    fy, fx = np.meshgrid(f, f, indexing='ij')
    keep = (np.abs(fx) >= 4) & (np.abs(fx) <= 28) & (np.abs(fy) <= 2)
    spec = keep * (rng.normal(size=(n, n)) + 1j * rng.normal(size=(n, n))) / np.maximum(np.abs(fx), 1)
    s = np.real(np.fft.ifft2(spec))
    return s / (2.0 * s.std())


def fall_rows(rng):
    """A fall's path in its face's plane, top to bottom: (out from the face, height, outward normal's out and up,
    metres of flow from the top, thickness, width share). It starts on the lava top half a metre in, rolls over
    the edge, bows a little out as it drops and spreads into its pool on the floor."""
    rows = []
    for o in np.linspace(-0.5, -0.05, 4):  # on the top, rising off the sheet
        k = (o + 0.5) / 0.45
        rows.append((o, LAVA + 0.025, 0.0, 1.0, k, 1.0))
    R, oc = 0.3, -0.05
    zc = LAVA + 0.025 - R
    for th in np.linspace(0, math.pi / 2, 7)[1:]:  # over the edge
        rows.append((oc + R * math.sin(th), zc + R * math.cos(th), math.sin(th), math.cos(th), 1.0, 1.0))
    zs = sorted(set(np.round(np.linspace(zc, FLOOR + 0.03, 26), 4)) | {TOP, MID}, reverse=True)[1:]
    for z in zs:  # down the face
        d = zc - z
        rows.append((R + oc + 0.03 * d, z, 1.0, 0.03, 1.0, 1 + 0.35 * max(0, 1 - (z - FLOOR) / 0.8)))  # spreading where it lands
    out = []
    flow = 0.0
    for i, r in enumerate(rows):
        if i:
            flow += math.hypot(r[0] - rows[i - 1][0], r[1] - rows[i - 1][1])
        out.append(r[:4] + (flow, r[4], r[5]))
    return out


def lift(z):
    """The pool's height over the floor at `z` of its radius: a low swell with a steep rim dipping under it."""
    return 0.09 * np.sqrt(np.clip(1 - z ** 6, 0, 1)) - 0.02


def falls(rng):
    """Every face's sheet and streams' triangles by cell: landblock corners and picture places. Each stream's part
    of the sheet starts as wide as the stretch of edge it drains, the parts side by side, and narrows to its stream
    as it falls, so the sheet parts into its streams."""
    tris = {}

    def put(cell, quad, flow):
        band = max(i for i, m in enumerate(MELTS) if flow >= m[2])
        tris.setdefault(cell, {}).setdefault(band, []).append(quad)

    up = np.array((0.0, 0.0, 1.0))
    rows = fall_rows(rng)
    for face, f in FACES.items():
        o_dir, a_dir = np.array(f['out'] + (0.0,)), np.array(f['along'] + (0.0,))
        def at(e):  # a point on the face's top edge, by the north edge's x
            return np.array((e, -125.0, 0.0)) if face == 'north' else np.array((5.0, e - 130.0, 0.0))
        for lo, hi, mid, width in STREAMS:
            phase = rng.random(4) * 6.28
            cols = max(4, round((hi - lo) / 0.35))
            uvh, grid = 0.0, []
            for i, (o, z, no, nz, flow, share, spread) in enumerate(rows):
                if i:
                    uvh += (flow - rows[i - 1][4]) / (SLOW if z > LAVA - 0.2 else FAST)
                g = F.smooth((flow - 0.9) / GATHER)
                c0, w0 = (lo + hi) / 2, hi - lo
                w = (w0 + (width - w0) * g) * spread * (1 + g * (0.1 * math.sin(flow * 1.3 + phase[0]) + 0.06 * math.sin(flow * 3.7 + phase[1])))
                c = c0 + (mid - c0) * g + g * 0.06 * math.sin(flow * 0.8 + phase[2])
                thick = (0.05 + 0.07 * g) * share
                n = no * o_dir + nz * up
                ring = []
                for k in range(cols + 1):
                    u = k / cols
                    s = (u - 0.5) * w
                    # A sheet's part is flat across till it parts; a stream rounds.
                    shape = max(0.0, 1 - (2 * u - 1) ** 2) ** (0.12 + 0.5 * g)
                    bulge = thick * (1 + 0.3 * g * math.sin(flow * 2.3 + 5 * s + phase[3])) * shape
                    p = at(c + s) + o * o_dir + z * up + bulge * n
                    ring.append((p, uvh * DOWN + ((lo + u * (hi - lo)) / WIDE) * ACROSS))
                grid.append(ring)
            for i in range(len(grid) - 1):
                zmid = (rows[i][1] + rows[i + 1][1]) / 2
                cell = f['cells'][0 if zmid < MID else 1 if zmid < TOP else 2]
                fmid = (rows[i][4] + rows[i + 1][4]) / 2
                for k in range(cols):
                    put(cell, [grid[i][k], grid[i + 1][k], grid[i + 1][k + 1], grid[i][k + 1]], fmid)
            # The pool: an ellipse reaching back to the face, a polar grid lifted by `lift`.
            ro, ra = 0.7 + 0.3 * width, 0.5 * width + 0.5
            centre = at(mid) + ro * o_dir + FLOOR * up
            rings, segs = 6, 18
            pts = {}
            for j in range(rings + 1):
                r = j / rings
                for m in range(segs):
                    th = 2 * math.pi * m / segs
                    wob = 1 + 0.08 * math.sin(3 * th + phase[0]) * r
                    lo_, la = r * wob * ro * math.cos(th), r * wob * ra * math.sin(th)
                    p = centre + lo_ * o_dir + la * a_dir + float(lift(r)) * up
                    pts[j, m] = (p, ((lo_ + ro) / WIDE) * DOWN + ((mid + la) / WIDE) * ACROSS)
            for j in range(rings):
                for m in range(segs):
                    q = [pts[j, m], pts[j + 1, m], pts[j + 1, (m + 1) % segs], pts[j, (m + 1) % segs]]
                    put(f['cells'][0], q if j else q[:3] + [q[0]], 99.0)
    return tris


def local(cell, p):
    """Landblock metres to the cell's frame, then to glTF's (y up)."""
    _, _, o, turn = CELLS[cell]
    t = math.radians(-turn)
    x, y = p[0] - o[0], p[1] - o[1]
    x, y = x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t)
    return (x, p[2] - o[2], -y)


def falls_model(pack, cell, bands):
    """The cell's pieces of the falls as one glTF, a primitive for each picture: each quad two triangles, lit on
    both faces."""
    name = f'{cell & 0xFFFF:04x}-falls'
    chunks, views, acc, offset = [], [], [], 0
    def add(data, target, **a):
        nonlocal offset
        b = data.tobytes()
        chunks.append(b + b'\0' * (-len(b) % 4))
        views.append({'buffer': 0, 'byteOffset': offset, 'byteLength': len(b), 'target': target})
        offset += len(chunks[-1])
        acc.append({'bufferView': len(views) - 1, **a})
        return len(acc) - 1
    prims, materials, images, count = [], [], [], 0
    for band in sorted(bands):
        pos, uvs, idx = [], [], []
        for q in bands[band]:
            base = len(pos)
            for p, uv in q:
                pos.append(local(cell, p))
                uvs.append(tuple(uv))
            for a, b, c in ([(0, 1, 2), (0, 2, 3)] if q[3] is not q[0] else [(0, 1, 2)]):
                idx += [base + a, base + b, base + c]
        pos = np.array(pos, np.float32)
        idx = np.array(idx, np.uint32).reshape(-1, 3)
        # Normals from the triangles round each corner, alike corners welded first.
        key = {tuple(np.round(p, 4)): i for i, p in enumerate(pos)}
        same = np.array([key[tuple(np.round(p, 4))] for p in pos])
        nor = np.zeros_like(pos)
        fn = np.cross(pos[idx[:, 1]] - pos[idx[:, 0]], pos[idx[:, 2]] - pos[idx[:, 0]])
        for c in range(3):
            np.add.at(nor, same[idx[:, c]], fn)
        nor = nor[same]
        nor /= np.linalg.norm(nor, axis=1, keepdims=True) + 1e-12
        attributes = {
            'POSITION': add(pos, 34962, componentType=5126, count=len(pos), type='VEC3', min=pos.min(0).tolist(), max=pos.max(0).tolist()),
            'NORMAL': add(nor.astype(np.float32), 34962, componentType=5126, count=len(pos), type='VEC3'),
            'TEXCOORD_0': add(np.array(uvs, np.float32), 34962, componentType=5126, count=len(pos), type='VEC2'),
        }
        prims.append({'attributes': attributes, 'material': len(materials),
                      'indices': add(idx.ravel(), 34963, componentType=5125, count=int(idx.size), type='SCALAR')})
        first = len(images)
        images += [f'{MELTS[band][0]}_{k}.png' for k in ('albedo', 'mr', 'normal', 'ao')]
        materials.append({'name': MELTS[band][0], 'pbrMetallicRoughness': {
            'baseColorTexture': {'index': first}, 'metallicRoughnessTexture': {'index': first + 1},
            'metallicFactor': 1.0, 'roughnessFactor': 1.0},
            'normalTexture': {'index': first + 2}, 'occlusionTexture': {'index': first + 3},
            'emissiveFactor': [1.0, 1.0, 1.0], 'doubleSided': True,
            **({'extras': {'scroll': [0.0, -SCROLL]}} if MELTS[band][1] > 0 else {})})
        count += len(idx)
    doc = {'asset': {'version': '2.0', 'generator': TOOL}, 'scenes': [{'nodes': [0]}], 'scene': 0,
           'nodes': [{'mesh': 0}], 'meshes': [{'primitives': prims}], 'materials': materials,
           'textures': [{'source': i} for i in range(len(images))], 'images': [{'uri': u} for u in images],
           'buffers': [{'uri': f'{name}.bin', 'byteLength': offset}], 'bufferViews': views, 'accessors': acc}
    open(os.path.join(pack, OUT, f'{name}.bin'), 'wb').write(b''.join(chunks))
    path = os.path.join(pack, OUT, f'{name}.gltf')
    open(path, 'w').write(json.dumps(doc, indent=1))
    quantise.quantise(path)  # the pack keeps every model quantised
    lean_pictures.lean(path)  # flat pictures as factors, occlusion in the metal-rough picture's red
    return f'{OUT}/{name}.gltf', count


def lava(pack):
    """The lava's picture and each cell's falls: the cells' model files."""
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    F.OUT = OUT
    for name, level, _ in MELTS:  # the same seed, so every level's plates lie alike
        F.save(pack, name, lava_picture(np.random.default_rng(1824), level))
    files = {}
    for cell, bands in falls(np.random.default_rng(244)).items():
        files[cell], n = falls_model(pack, cell, bands)
        print(f'{cell:#010X} falls {n} triangles')
    return files


def install(pack, files):
    path = os.path.join(pack, 'manifest.toml')
    text = open(path).read()
    # This script's tables, each's lines unbroken by a blank one, so no other table is taken with them.
    text = re.sub(r'\[\[variant\.cell\]\]\n(?:[^\n]+\n)*?tool = "shelf_vents\.py"\n(?:[^\n]+\n)*?'
                  r'\[\[variant\.cell\.lod\]\]\nfile = "[^"]*"\n\n?', '', text)
    add = ''
    placed = east()
    for cell in sorted(CELLS):
        env, shape = CELLS[cell][:2]
        statics = ', '.join(f'{{ id = "{id}", at = [{at[0]:.3f}, {at[1]:.3f}, {at[2]:.3f}], turn = {turn:.1f} }}'
                            for id, at, turn in placed[cell])
        statics = f'statics = [{statics}]\n' if statics else ''
        add += f'''[[variant.cell]]
cell = "0x{cell:08X}"
environment = "{env}"
shape = {shape}
hide = []
{statics}author = "Aerfalle Keep's ledge vented on its east face as on its north, and lava falls off both, by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"
[[variant.cell.lod]]
file = "{files[cell]}"

'''
    open(path, 'w').write(text.rstrip('\n') + '\n\n' + add.rstrip('\n') + '\n')


if __name__ == '__main__':
    pack = sys.argv[1]
    files = lava(pack)
    files[SPECK[0]] = speck(pack, SPECK[0])
    for cell, placed in east().items():
        for id, at, turn in placed:
            print(f'{cell:#010X}', id, ' '.join(f'{v:.3f}' for v in at), f'{turn:.1f}')
    if '--install' in sys.argv:
        install(pack, files)
