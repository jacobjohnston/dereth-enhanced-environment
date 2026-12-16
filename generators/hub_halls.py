# hub_halls.py <cell polygons.jsonl> <pack folder> [--only west|east] [--install]: the Facility Hub's two long halls
# turning toward where they lead as you walk them, on down their stairs and into the portal rooms below. West, toward
# the Olthoi, the Olthoi hive's own walls and floors, drawn from the player's files (glTF extras.retail_surface_id),
# spread over the stone, breaking up into flecks at their edges. East, toward the jungle, moss gathers in the joints
# and low on the walls, and ivy, philodendron, creepers and vines grow in clumps down and up the walls, with lianas
# and roots. How far each place is to walk from its hall's start sets how far it has grown; what is seen only from a
# portal room grows as the room does, and each room holds what is nearer its own stairs. One model per cell, in the
# cell's own frame, added by a [[variant.cell]] that hides nothing, so it stops nobody.
# The polygons come from a dump of the block's cells (one JSON object a polygon: cell, env "0x0D.../shape", pic,
# portal, o and q the cell's frame, pts in the cell's frame), made from the player's own files. Needs Python with
# numpy and scipy, ImageMagick (`magick`), and Blender (`hub_decimate.py`) to thin the growth.
# The pack's halls are now hub_overlay.py's, which lays the growth over the stone as layers; it reads how far the
# growth has come, and the moss, from here.
import heapq, json, os, re, subprocess, sys, tempfile
from collections import defaultdict
import numpy as np
from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import lean_pictures
import hub_ivy as I

TOOL = 'hub_halls.py'
BLOCK = 0x8A02
OUT = 'cells/8A02'
UP = np.array([0.0, 0.0, 1.0])
BLENDER = os.environ.get('BLENDER', '/Applications/Blender.app/Contents/MacOS/Blender')
# The halls in the landblock's frame: their line (y -45 to -35, floor -6) and where each runs from the junction to
# its far end, metres east.
HALLS = {'west': (55.0, 25.0), 'east': (65.0, 95.0)}
# Where the growth may reach, in the landblock's frame: the halls' level down to the portal room's floor.
REACH = dict(x=(15.0, 105.0), y=(-65.0, 5.0), z=(-12.1, -1.9))
# How far the growth has come by metres walked from a hall's start (its end, its stairs' foot, the portal room's far
# side); how wide the bare strip is where the two sides meet.
WALKED, GROWN, MEET = (0.0, 30.0, 46.0, 100.0), (0.0, 0.7, 0.88, 1.0), 3.0
# Metres down a hall its ceiling over the portal room takes to grow in as the room has.
EASE = 8.0
# The growth's grid, metres; how far it stands off the stone at least; how far the thinning keeps of it.
LIFT, KEEP = 0.002, 0.08
# Which sides lay modelled growth over their surfaces: the jungle's ivy, lianas and roots; the hive is its surface alone.
MODELLED = {'west': False, 'east': True}
# The growth's grid in the halls and on their stairs, and in the portal room, metres.
GRID = {'hall': 0.03, 'room': 0.05, 'top': 0.05}


# --- Pictures ---------------------------------------------------------------------------------

def flesh(rng):
    """The hive's flesh: grainy plum rock, mauve where it swells and near black in its pits, flecked pink and grey,
    with a wet sheen where it is smoothest."""
    n = 512
    lump = F.noise(rng, (n, n), 2.6, 3, 28)
    grain = F.noise(rng, (n, n), 0.6, 60, 250)
    fleck = F.noise(rng, (n, n), 0.3, 120, 256)
    pit = np.exp(-(np.abs(F.noise(rng, (n, n), 1.8, 8, 60)) / 0.05) ** 2)
    col = F.hexc('#1c1220') + (F.hexc('#563550') - F.hexc('#1c1220')) * F.smooth(lump * 0.32 + 0.5 + 0.12 * grain)[..., None]
    col = col + (F.hexc('#9a6a86') - col) * (np.clip(fleck - 1.6, 0, 1) * 0.8)[..., None]
    col = col + (F.hexc('#7c7a86') - col) * (np.clip(-fleck - 1.9, 0, 1) * 0.7)[..., None]
    col = col * (1 - 0.6 * pit[..., None])
    H = 0.5 + 0.3 * lump + 0.06 * grain - 0.25 * pit
    rough = np.clip(0.62 - 0.3 * F.smooth(lump * 0.5) + 0.2 * pit, 0.25, 1)
    return dict(repeat=0.6, depth=0.004, albedo=np.clip(col, 0, 1), H=H, rough=rough, metal=0 * H,
                ao=0.7 + 0.3 * F.smooth(lump * 0.5 + 0.5) - 0.3 * pit)


def mossy(rng):
    """Moss over stone, two metres to a repeat so it never shows its seam: deep olive cushions, darker where wet,
    yellow green where dry, brown where it has died back, near black in the hollows between."""
    n = 1024
    tuft = F.noise(rng, (n, n), 0.9, 60, 300)
    clump = F.noise(rng, (n, n), 2.4, 6, 50)
    wet = F.smooth(F.noise(rng, (n, n), 2.8, 2, 8) * 0.6)
    dry = F.smooth(F.noise(rng, (n, n), 2.8, 2, 10) * 0.6 - 0.2)
    dead = F.smooth(F.noise(rng, (n, n), 2.4, 3, 14) * 0.6 - 0.35)
    col = F.hexc('#10170a') + (F.hexc('#3a4c1e') - F.hexc('#10170a')) * F.smooth(tuft * 0.3 + 0.45 + 0.3 * clump)[..., None]
    col = col + (F.hexc('#0c1408') - col) * (wet * 0.5)[..., None]
    col = col + (F.hexc('#6c7a2c') - col) * (dry * 0.45 * F.smooth(tuft * 0.4 + 0.5))[..., None]
    col = col + (F.hexc('#3e3220') - col) * (dead * 0.7)[..., None]
    col = col * (0.55 + 0.45 * F.smooth(clump * 0.5 + 0.6))[..., None]
    H = 0.5 + 0.25 * tuft + 0.3 * clump
    return dict(repeat=2.0, depth=0.008, albedo=np.clip(col, 0, 1), H=H, rough=np.clip(0.95 - 0.25 * wet, 0, 1),
                metal=0 * H, ao=0.55 + 0.45 * F.smooth(tuft * 0.4 + 0.5 + 0.4 * clump))


def bark(rng):
    """Lianas and roots: grey brown bark in long fibres along u, darker in its furrows."""
    n = 256
    fib = F.noise(rng, (n, n), 1.0, 10, 80)
    fib = np.repeat(fib[:, :1], n, 1) * 0.7 + F.noise(rng, (n, n), 2.0, 3, 40) * 0.3
    col = F.hexc('#2e261c') + (F.hexc('#6a5a40') - F.hexc('#2e261c')) * F.smooth(fib * 0.4 + 0.5)[..., None]
    H = 0.5 + 0.3 * fib
    return dict(repeat=0.4, depth=0.002, albedo=col, H=H, rough=np.full((n, n), 0.85, np.float32), metal=0 * H, ao=np.ones_like(H))


def tubing(rng):
    """The hive's tubes and ribs: glossy blue black, steel grey where the light catches its swells, fine wrinkles
    across."""
    n = 512
    tone = F.noise(rng, (n, n), 2.4, 2, 20)
    wrinkle = np.repeat(F.noise(rng, (n, 1), 1.2, 30, 120), n, 1) * 0.7 + F.noise(rng, (n, n), 1.0, 20, 120) * 0.3
    col = F.hexc('#0a0b11') + (F.hexc('#2b3140') - F.hexc('#0a0b11')) * F.smooth(tone * 0.35 + 0.45)[..., None]
    col = col + (F.hexc('#5d6676') - col) * (np.clip(tone - 1.2, 0, 1) * 0.6)[..., None]
    col = col * (0.88 + 0.12 * wrinkle[..., None])
    H = 0.5 + 0.12 * tone + 0.1 * wrinkle
    rough = np.clip(0.16 + 0.08 * F.smooth(-tone * 0.5 + 0.5), 0, 1)
    return dict(repeat=0.3, depth=0.002, albedo=np.clip(col, 0, 1), H=H, rough=rough, metal=0 * H, ao=0.9 + 0.1 * wrinkle)


def jungle_leaves(rng):
    """Eight jungle leaves in a four by two atlas, each filling its square: dark glossy, mid green, teal, pale new
    growth, olive, yellowing, bronze and one browning at its edges; a pale midrib and veins, darker at the rim."""
    n = 256
    tones = [('#0d1f0b', '#22401a'), ('#18300f', '#3a5a22'), ('#0f2620', '#2c5446'), ('#3a5a18', '#7a9a3a'),
             ('#2a3412', '#55602a'), ('#4a4c14', '#8a8430'), ('#3a2412', '#6e4a22'), ('#2a3a12', '#6a6a2a')]
    out = {k: np.zeros((2 * n, 4 * n) + sh, np.float32) for k, sh in (('albedo', (3,)), ('H', ()), ('rough', ()), ('metal', ()), ('ao', ()))}
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    px, py = x - 0.5, 1 - y
    for k, (dark, light) in enumerate(tones):
        mid = np.exp(-(px / 0.012) ** 2)
        side = np.zeros((n, n), np.float32)
        for y0 in np.linspace(0.12, 0.8, 6):
            d = np.abs(py - y0 - np.abs(px) * 0.9)
            side = np.maximum(side, np.exp(-(d / 0.01) ** 2) * (np.abs(px) < 0.45))
        vein = np.maximum(mid, 0.6 * side)
        mottle = F.smooth(F.noise(rng, (n, n), 2.6, 2, 20) * 0.35 + 0.5)
        rim = np.clip(np.abs(px) / 0.45, 0, 1) ** 2
        col = F.hexc(dark) + (F.hexc(light) - F.hexc(dark)) * (0.3 + 0.55 * mottle)[..., None]
        col = col * (1 - 0.3 * rim)[..., None]
        col = col + (F.hexc('#c4cc90') - col) * (vein * 0.35)[..., None]
        if k == 7:
            col = col + (F.hexc('#4a3218') - col) * (rim * 0.8)[..., None]
        j, i = divmod(k, 4)
        sl = (slice(j * n, (j + 1) * n), slice(i * n, (i + 1) * n))
        out['albedo'][sl] = np.clip(col, 0, 1); out['H'][sl] = 0.5 + 0.25 * vein - 0.15 * rim
        out['rough'][sl] = (0.28 if k in (0, 2) else 0.45) + 0.1 * mottle
        out['ao'][sl] = 0.85 + 0.15 * (1 - vein)
    return dict(repeat=None, depth=0.0015, **out)


# New pictures go at the end: each one's seed is its place here.
PICTURES = {'hive_flesh': flesh, 'jungle_moss': mossy, 'jungle_bark': bark, 'hive_tube': tubing, 'jungle_leaves': jungle_leaves}
MATERIALS = {
    'flesh': dict(picture='hive_flesh', repeat=0.6),
    'tube': dict(picture='hive_tube', repeat=0.3),
    # The Olthoi hive's own walls and floors, drawn from the player's files (glTF extras.retail_surface_id):
    # rock wormed with tubes, and plain hive rock.
    'hive_wall': dict(picture='hive_flesh', repeat=4.6, retail_id='0x080003F9'),
    'hive_floor': dict(picture='hive_flesh', repeat=3.1, retail_id='0x080003FA'),
    'moss': dict(picture='jungle_moss', repeat=2.0),
    'jleaves': dict(picture='jungle_leaves', repeat=None),
    'bark': dict(picture='jungle_bark', repeat=0.4),
    # The entrance room's ivy pictures, beside these in the same folder.
    'leaves': dict(picture='ivy_leaves', repeat=None),
    'stems': dict(picture='ivy_stems', repeat=0.2),
}
TWO_SIDED = {'leaves', 'jleaves'}


# --- The cells --------------------------------------------------------------------------------

def quat(q, p):
    w, x, y, z = q
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                  [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                  [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
    return p @ R.T


def cells(path):
    """Each cell of the block: its environment and shape, its frame, and its polygons that are drawn (not portals)."""
    out = {}
    for line in open(path):
        d = json.loads(line)
        c = int(d['cell'], 16)
        if c >> 16 != BLOCK:
            continue
        cell = out.setdefault(c, dict(env=d['env'], o=np.array(d['o'], float), q=d['q'], polys=[], doors=[]))
        (cell['doors'] if d['portal'] else cell['polys']).append(np.array(d['pts'], float))
    for cell in out.values():
        cell['centre'] = np.concatenate(cell['polys']).mean(0) if cell['polys'] else np.zeros(3)
        boxes = [world(cell, p) for p in cell['doors']]
        cell['doors'] = [tuple(np.round(b.mean(0), 1)) for b in boxes]
        cell['boxes'] = {d: (b.min(0), b.max(0)) for d, b in zip(cell['doors'], boxes)}
        pts = np.concatenate([world(cell, p) for p in cell['polys']]) if cell['polys'] else np.zeros((1, 3))
        cell['lo'], cell['hi'] = pts.min(0), pts.max(0)
    return out


def world(cell, p):
    return quat(cell['q'], p) + cell['o']


def hall_of(cell):
    """Which hall a cell lies in, if either: by where its polygons lie in the landblock."""
    pts = np.concatenate([world(cell, p) for p in cell['polys']]) if cell['polys'] else None
    if pts is None:
        return None
    lo, hi = pts.min(0), pts.max(0)
    if lo[1] < -45.6 or hi[1] > -34.4 or lo[2] < -6.6 or hi[2] > -1.4 or hi[2] - lo[2] < 0.2:
        return None
    for name, (a, b) in HALLS.items():
        if min(a, b) - 0.01 <= lo[0] and hi[0] <= max(a, b) + 0.01:
            return name
    return None


def kind_of(cell):
    """A cell the growth reaches: in a hall, or below the halls' level (their stairs and the portal room), or at their
    level past the junction's ends; none for the junction and all else."""
    if hall_of(cell):
        return 'hall'
    lo, hi = cell['lo'], cell['hi']
    if not cell['polys'] or any(lo[i] < REACH[k][0] or hi[i] > REACH[k][1] for i, k in enumerate('xyz')):
        return None
    if lo[2] < -6.1:
        return 'room' if hi[2] < -5.9 else 'hall'
    # The rest at the halls' level may be the portal room's upper half, seen only from the room (walks()).
    return 'hall' if hi[0] <= 36 or lo[0] >= 84 else 'top'


def walks(allc, todo):
    """Metres walked to each doorway of the cells the growth reaches, from each hall's start, through doorways only
    of those cells: {side: {doorway: metres}}."""
    at = defaultdict(list)
    for c in todo:
        for d in allc[c]['doors']:
            at[d].append(c)
    # Openings from the halls' level straight down into the portal room are seen through, not walked: only the
    # stairs lead down.
    level = lambda c: kind_of(allc[c]) in ('hall', 'top') and allc[c]['lo'][2] >= -6.1
    for c in todo:
        allc[c]['ways'] = [] if kind_of(allc[c]) == 'top' else [
            d for d in allc[c]['doors']
            if not (any(level(k) for k in at[d]) and any(kind_of(allc[k]) == 'room' for k in at[d]))]
    for d in list(at):
        at[d] = [c for c in at[d] if d in allc[c]['ways']]
    out = {}
    for name, (a, _) in HALLS.items():
        dist, heap = {}, []
        for d, cs in at.items():
            if abs(d[0] - a) < 0.15 and any(hall_of(allc[c]) == name for c in cs) and len(cs) == 1:
                heapq.heappush(heap, (0.0, d))
        while heap:
            m, d = heapq.heappop(heap)
            if d in dist:
                continue
            dist[d] = m
            for c in at[d]:
                for e in allc[c]['ways']:
                    if e not in dist:
                        heapq.heappush(heap, (m + float(np.linalg.norm(np.subtract(e, d))), e))
        # Openings down into the portal room, by metres walked to them through the room: what faces down through
        # them is seen from the room and grows as it does.
        for r in todo:
            room = allc[r]
            if kind_of(room) != 'room':
                continue
            for d in room['doors']:
                if d in room['ways']:
                    continue
                lo, hi = room['boxes'][d]
                for k in todo:
                    if not level(k):
                        continue
                    for e in allc[k]['doors']:
                        if abs(e[2] - d[2]) < 0.06 and all(lo[i] - 0.06 <= e[i] <= hi[i] + 0.06 for i in (0, 1)):
                            below = float(walked(room, dist, np.array(e)))
                            if below < 1e5:
                                allc[k].setdefault('below', {}).setdefault(name, {})[e] = below
        out[name] = dist
    return out


def walked(cell, dist, wp):
    """Metres walked to points of a cell from a hall's start, by the nearest of its doorways."""
    best = np.full(wp.shape[:-1], 1e6)
    for d in cell['ways']:
        if d in dist:
            best = np.minimum(best, dist[d] + np.linalg.norm(wp - np.array(d), axis=-1))
    return best


def from_below(cell, name, wp):
    """Metres walked to points of a cell from the portal room under it: through the room's openings into it, or
    straight up from the room's ceiling where it lies over the room."""
    best = np.full(wp.shape[:-1], 1e6)
    for d, m in cell.get('below', {}).get(name, {}).items():
        best = np.minimum(best, m + np.linalg.norm(wp - np.array(d), axis=-1))
    for room in cell.get('under', []):
        lo, hi = room['lo'], room['hi']
        at = wp.copy()
        at[..., 0] = np.clip(at[..., 0], lo[0], hi[0]); at[..., 1] = np.clip(at[..., 1], lo[1], hi[1]); at[..., 2] = hi[2]
        best = np.minimum(best, walked(room, room['walks'][name], at) + np.linalg.norm(wp - at, axis=-1))
    return best


def progress(cell, name, wp, down=False):
    """How far the growth has come at points of a cell, 0 to 1: by metres walked from its hall's start, and none
    within the strip where the other side's growth is as near; what faces `down` into the portal room grows as the
    room does."""
    other_name = 'east' if name == 'west' else 'west'
    grown = lambda mine, other: np.interp(mine, WALKED, GROWN) * (mine < 1e5) * np.clip((other - mine) / MEET, 0, 1)
    if cell['kind'] == 'top':
        return grown(from_below(cell, name, wp), from_below(cell, other_name, wp))
    mine, other = walked(cell, cell['walks'][name], wp), walked(cell, cell['walks'][other_name], wp)
    t = grown(mine, other)
    if down and (cell.get('below', {}).get(name) or cell.get('under')):
        # A hall's ceiling over the portal room grows as the room does, eased in over the hall's first metres.
        ease = F.smooth(mine / EASE) * (mine < 1e5)
        t = np.maximum(t, grown(from_below(cell, name, wp), from_below(cell, other_name, wp)) * ease)
    return t


# --- Growth over the stone ----------------------------------------------------------------------

class Field:
    """Smooth noise in the landblock's frame, the same wherever a cell's polygons meet: sums of waves in random
    directions."""
    def __init__(self, rng, count, scale):
        self.k = rng.normal(0, 1, (count, 3)); self.k /= np.linalg.norm(self.k, axis=1, keepdims=True)
        self.k *= (2 * np.pi / scale) * rng.uniform(0.5, 2.0, (count, 1))
        self.ph = rng.uniform(0, 2 * np.pi, count)
        self.a = 1 / np.sqrt(count)

    def __call__(self, p):
        return np.sin(p @ self.k.T + self.ph).sum(-1) * self.a * np.sqrt(2)


def plane(poly, centre):
    """A polygon's normal into its room, and two axes along it: level and up a wall, east and north on a floor."""
    n = F.newell(poly)
    if np.dot(n, centre - poly.mean(0)) < 0:
        n = -n
    if abs(n[2]) > 0.7:
        e1 = np.array([1.0, 0, 0]); e1 -= n * np.dot(e1, n); e1 /= np.linalg.norm(e1)
    else:
        e1 = np.cross(UP, n); e1 /= np.linalg.norm(e1)
    return n, e1, np.cross(n, e1)


def inside(px, py, poly2):
    """Which of the points lie inside the polygon (2D, any convexity)."""
    res = np.zeros(px.shape, bool)
    for (x0, y0), (x1, y1) in zip(poly2, np.roll(poly2, -1, 0)):
        cross = ((y0 > py) != (y1 > py)) & (px < (x1 - x0) * (py - y0) / (y1 - y0 + 1e-12) + x0)
        res ^= cross
    return res


def growth(name, cell, poly, fields, rng):
    """The growth over one polygon: its grid of heights (0 where none), the grid's frame, and the progress there."""
    n, e1, e2 = plane(poly, cell['centre'])
    GRID = globals()['GRID'][cell['kind']]
    o = poly[0]
    p2 = np.stack([(poly - o) @ e1, (poly - o) @ e2], 1)
    lo, hi = p2.min(0), p2.max(0)
    nu, nv = int(np.ceil((hi[0] - lo[0]) / GRID)), int(np.ceil((hi[1] - lo[1]) / GRID))
    if nu < 2 or nv < 2:
        return None
    gu = lo[0] + (np.arange(nu) + 0.5) * GRID
    gv = lo[1] + (np.arange(nv) + 0.5) * GRID
    U, V = np.meshgrid(gu, gv)
    ins = inside(U, V, p2)
    local = o + U[..., None] * e1 + V[..., None] * e2
    wp = world(cell, local.reshape(-1, 3)).reshape(local.shape)
    t = progress(cell, name, wp, quat(cell['q'], n)[2] < -0.3)
    # Distance to the polygon's edges: growth creeps out of the corners and joints first.
    edge = nd.distance_transform_edt(ins) * GRID
    wn = quat(cell['q'], n)
    floor = wn[2] > 0.7
    ceiling = wn[2] < -0.7
    big, fine, worm = fields
    grow = -0.95 + 1.75 * t + 0.55 * np.exp(-edge / 0.35) + 0.45 * big(wp) + 0.15 * fine(wp)
    # The portal room's floor stays clear but at its edges.
    grow -= (0.35 + 0.6 * (cell['kind'] == 'room')) * floor
    if floor:
        # Floors only creep in from the walls, their fronts rounded.
        grow = nd.gaussian_filter(np.where(ins, grow, -1.0), 2.5) - 0.15 * (1 - np.exp(-edge / 0.6))
    if name == 'east':
        # Moss in the joints and low on the walls where it is damp, in patches of all sizes; the stone shows between.
        low = np.exp(-(wp[..., 2] - cell['lo'][2]) / 0.9) * (abs(wn[2]) < 0.3)
        grow += 0.35 * low - 0.5 - 0.35 * np.clip(fine(wp * 1.4) - 0.2, 0, 1) - 0.25 * np.clip(big(wp * 0.6), 0, 1)
    elif not floor:
        # The hive's front dissolves into the stone in soft flecks several centimetres across.
        speck = nd.gaussian_filter(rng.normal(0, 1, grow.shape), 1.6)
        grow += 0.3 * speck / (speck.std() + 1e-9) * np.exp(-np.abs(grow) / 0.25) - 0.1 * fine(wp)
    mask = ins & (grow > 0)
    lab, k = nd.label(mask)
    if k:
        sizes = nd.sum(mask, lab, range(1, k + 1))
        mask = np.isin(lab, 1 + np.where(sizes >= (12 if name == 'east' or floor else 4))[0])
    if not mask.any():
        return None
    dt = nd.distance_transform_edt(mask) * GRID
    chitin = np.zeros(mask.shape, bool)
    if name == 'west':
        # The hive's own rock over the stone, swelling in lumps as it matures; the ribs and coils are modelled on
        # their own (ribs(), coil()).
        mature = np.clip((grow - 0.05) / 0.5, 0, 1)
        lump = F.smooth(big(wp * 2.2) * 0.5 + 0.5)
        H = (0.004 + 0.012 * lump * mature + 0.003 * np.clip(fine(wp * 2), 0, 1)) * np.sqrt(np.clip(dt / 0.06, 0, 1))
        cap = 0.02 if floor else 0.04
    else:
        lump = F.smooth(fine(wp * 2.5) * 0.5 + 0.5)
        H = 0.003 + 0.014 * np.sqrt(np.clip(dt / 0.1, 0, 1)) * (0.5 + 0.5 * lump) * np.clip(0.5 + t, 0, 1.2)
        cap = 0.01 if floor else 0.02
    H = np.where(mask, np.minimum(H, cap), 0)
    return dict(H=H, mask=mask, chitin=chitin & mask, o=o, n=n, e1=e1, e2=e2, u0=lo[0], v0=lo[1], t=t, wp=wp, grid=GRID)


def surface_obj(g, path, repeat, base_mat):
    """The growth as a welded OBJ in the cell's frame: a grid over its texels, straight sides down to the stone where
    it ends, laid with its picture in metres along the polygon."""
    H, mask, GRID = g['H'], g['mask'], g['grid']
    nv, nu = H.shape
    k = mask.astype(np.float32)
    Hs = nd.gaussian_filter(H * k, 0.7) / np.maximum(nd.gaussian_filter(k, 0.7), 1e-6) * k
    pad, kp = np.pad(Hs, 1), np.pad(k, 1)
    corner = (pad[:-1, :-1] + pad[1:, :-1] + pad[:-1, 1:] + pad[1:, 1:]) / np.maximum(kp[:-1, :-1] + kp[1:, :-1] + kp[:-1, 1:] + kp[1:, 1:], 1)
    used = (kp[:-1, :-1] + kp[1:, :-1] + kp[:-1, 1:] + kp[1:, 1:]) > 0
    jj, ii = np.mgrid[0:nv + 1, 0:nu + 1]
    u = g['u0'] + ii * GRID; v = g['v0'] + jj * GRID
    top = g['o'] + u[..., None] * g['e1'] + v[..., None] * g['e2'] + (LIFT + corner)[..., None] * g['n']
    base = g['o'] + u[..., None] * g['e1'] + v[..., None] * g['e2'] + 0.0005 * g['n']
    vid = -np.ones((nv + 1, nu + 1), int); vid[used] = np.arange(1, used.sum() + 1)
    bid = -np.ones((nv + 1, nu + 1), int)
    lines = [f'v {p[0]:.4f} {p[1]:.4f} {p[2]:.4f}' for p in top[used]]
    vts = [f'vt {a / repeat:.4f} {b / repeat:.4f}' for a, b in zip(u[used], v[used])]
    faces, ribs = [], []
    for sel, out in ((mask & ~g['chitin'], faces), (g['chitin'], ribs)):
        j, i = np.where(sel)
        a, b, c, d = vid[j, i], vid[j, i + 1], vid[j + 1, i + 1], vid[j + 1, i]
        out += list(zip(a, b, c)) + list(zip(a, c, d))
    count = len(lines)
    def bottom(y, x):
        nonlocal count
        if bid[y, x] < 0:
            p = base[y, x]; count += 1; bid[y, x] = count
            lines.append(f'v {p[0]:.4f} {p[1]:.4f} {p[2]:.4f}')
            vts.append(f'vt {u[y, x] / repeat:.4f} {v[y, x] / repeat:.4f}')
        return bid[y, x]
    km = np.pad(mask, 1)
    for (dj, di), (p0, p1) in (((-1, 0), ((0, 0), (0, 1))), ((1, 0), ((1, 1), (1, 0))),
                               ((0, -1), ((1, 0), (0, 0))), ((0, 1), ((0, 1), (1, 1)))):
        open_ = ~km[1 + dj:1 + dj + nv, 1 + di:1 + di + nu] & mask
        for y, x in zip(*np.where(open_)):
            q0, q1 = (y + p0[0], x + p0[1]), (y + p1[0], x + p1[1])
            t0, t1, b0, b1 = vid[q0], vid[q1], bottom(*q0), bottom(*q1)
            out = di * g['e1'] + dj * g['e2']
            if np.dot(np.cross(base[q1] - top[q0], base[q0] - top[q0]), out) < 0:
                faces += [(t0, b1, b0), (t0, t1, b1)]
            else:
                faces += [(t0, b0, b1), (t0, b1, t1)]
    # Face the triangles out of the stone.
    with open(path, 'w') as f:
        f.write('\n'.join(lines) + '\n' + '\n'.join(vts) + '\n')
        for mat, tris in ((base_mat, faces), ('tube', ribs)):
            if tris:
                f.write(f'usemtl {mat}\n' + '\n'.join(f'f {a}/{a} {b}/{b} {c}/{c}' for a, b, c in tris) + '\n')
    return len(faces) + len(ribs)


def load_obj(path):
    """An OBJ's triangles by material, as positions, normals and coordinates, each turned to face as its normals do."""
    v, vt, vn, tris = [], [], [], defaultdict(list)
    mat = None
    for line in open(path):
        p = line.split()
        if not p:
            continue
        if p[0] == 'v':
            v.append([float(x) for x in p[1:4]])
        elif p[0] == 'vt':
            vt.append([float(x) for x in p[1:3]])
        elif p[0] == 'vn':
            vn.append([float(x) for x in p[1:4]])
        elif p[0] == 'usemtl':
            mat = p[1]
        elif p[0] == 'f':
            tris[mat].append([[int(x) - 1 for x in c.split('/')] for c in p[1:4]])
    v, vt, vn = np.array(v), np.array(vt), np.array(vn)
    out = {}
    for mat, ts in tris.items():
        T3 = np.array(ts)
        P, N, UV = v[T3[..., 0]], vn[T3[..., 2]], vt[T3[..., 1]]
        fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        flip = (fn * N.sum(1)).sum(1) < 0
        P[flip] = P[flip][:, ::-1]; N[flip] = N[flip][:, ::-1]; UV[flip] = UV[flip][:, ::-1]
        out[mat] = list(zip(P, N, UV))
    return out


# --- What grows out of it ------------------------------------------------------------------------

def wall_lines(cell, poly):
    """A wall polygon's foot and head, as lines in the cell's frame, with its normal into the room."""
    wp = world(cell, poly)
    z0, z1 = wp[:, 2].min(), wp[:, 2].max()
    foot = poly[np.abs(wp[:, 2] - z0) < 0.02]
    head = poly[np.abs(wp[:, 2] - z1) < 0.02]
    return foot, head, plane(poly, cell['centre'])[0]


def conduit(mesh, rng, a, b, into, r):
    """A ribbed hive tube along a joint, wandering a little, swelling in rings."""
    L = np.linalg.norm(b - a)
    if L < 0.2:
        return
    k = max(int(L / 0.03), 3)
    s = np.linspace(0, 1, k)
    side = np.cross(into, (b - a) / L)
    wob = rng.normal(0, 1, (k, 2)).cumsum(0) * 0.004
    path = [a + (b - a) * si + into * (r + 0.004 + w[0]) + side * w[1] for si, w in zip(s, wob)]
    radius = r * (1 + 0.22 * np.abs(np.sin(s * L / 0.045 * np.pi)) ** 0.5)
    I.tube(mesh, 'tube', path, radius, sides=8)


def coil(mesh, rng, cell, poly, length, r):
    """A ribbed hive tube wandering over a wall, curling on itself now and then, kept on the polygon."""
    n, e1, e2 = plane(poly, cell['centre'])
    o = poly[0]
    p2 = np.stack([(poly - o) @ e1, (poly - o) @ e2], 1)
    uv = p2.min(0) + rng.random(2) * (p2.max(0) - p2.min(0))
    if not inside(np.array([uv[0]]), np.array([uv[1]]), p2)[0]:
        return
    step, a, turn, curl = 0.0175, rng.uniform(0, 2 * np.pi), rng.normal(0, 1.5), 0.0
    path = []
    for _ in range(int(length / step)):
        if curl <= 0 and rng.random() < 0.012:
            curl, turn = rng.uniform(0.35, 0.8), rng.choice([-1, 1]) * rng.uniform(8, 13)
        curl -= step
        if curl <= 0:
            turn = np.clip(turn * 0.97 + rng.normal(0, 0.5), -4, 4)
        a += turn * step
        q = uv + step * np.array([np.cos(a), np.sin(a)])
        if not inside(np.array([q[0]]), np.array([q[1]]), p2)[0]:
            break
        uv = q
        path.append(o + uv[0] * e1 + uv[1] * e2 + n * (r + 0.01))
    if len(path) < 8:
        return
    s = np.arange(len(path)) * step
    taper = np.clip(np.minimum(s, s[-1] - s) / 0.12, 0.25, 1)
    I.tube(mesh, 'tube', path, r * taper * (0.85 + 0.3 * np.abs(np.sin(np.pi * s / 0.07)) ** 0.5), sides=8)


def root(mesh, rng, a, b, into, r):
    """A root along a joint, wandering and knotted, in bark."""
    L = np.linalg.norm(b - a)
    if L < 0.2:
        return
    k = max(int(L / 0.04), 3)
    s = np.linspace(0, 1, k)
    side = np.cross(into, (b - a) / L)
    wob = rng.normal(0, 1, (k, 2)).cumsum(0) * 0.006
    path = [a + (b - a) * si + into * (r + 0.004 + abs(w[0])) + side * w[1] for si, w in zip(s, wob)]
    radius = r * (1 + 0.35 * np.exp(-((s * L / 0.6) % 1 - 0.5) ** 2 / 0.01))
    I.tube(mesh, 'bark', path, radius, sides=5)


def drip(mesh, rng, top, length):
    """Resin hanging from the ceiling, thick at its root and drawn to a thread, a bead at its end."""
    k = max(int(length / 0.025), 4)
    s = np.linspace(0, 1, k)
    path = [top - UP * length * si + rng.normal(0, 0.003, 3) * si for si in s]
    radius = 0.022 * (1 - s) ** 1.5 + 0.003 + 0.006 * np.exp(-((s - 1) / 0.06) ** 2)
    I.tube(mesh, 'tube', path, radius, sides=7)


def outline(kind):
    """A leaf's outline in its own frame (x across, y from its stalk to its tip), its length one."""
    if kind == 'ivy':
        return I.OUTLINE
    ys = np.linspace(0, 1, 9)[1:-1]
    if kind == 'heart':
        w = 0.46 * np.sin(np.pi * (0.22 + 0.78 * ys)) ** 0.9
        right = [(0.3, 0.0)] + list(zip(w, ys))
        base = (0.0, 0.1)
    elif kind == 'lance':
        w = 0.15 * np.sin(np.pi * ys) ** 0.8
        right, base = list(zip(w, ys)), (0.0, 0.0)
    else:
        w = 0.34 * np.sin(np.pi * ys ** 0.8) ** 0.75 * (1 - 0.6 * np.clip((ys - 0.8) / 0.2, 0, 1))
        right, base = list(zip(w, ys)), (0.0, 0.0)
    pts = [base] + right + [(0.0, 1.0)] + [(-x, y) for x, y in reversed(right)]
    return np.array(pts)


SHAPES = {k: outline(k) for k in ('ivy', 'heart', 'lance', 'oval')}
# Kinds of plant on the jungle's walls: leaf shape, leaf length (m), metres between leaves, stem radius, tones and
# their weights (the atlas's eight), how far a leaf droops at its tip.
PLANTS = {
    'ivy': dict(shape='ivy', size=(0.05, 0.11), every=0.04, stem=0.004, tones=[0, 1, 3, 4], weight=[3, 4, 2, 2], droop=0.1),
    'philodendron': dict(shape='heart', size=(0.14, 0.32), every=0.13, stem=0.008, tones=[0, 2, 1], weight=[4, 3, 2], droop=0.35),
    'creeper': dict(shape='lance', size=(0.07, 0.16), every=0.05, stem=0.004, tones=[3, 4, 5, 1], weight=[3, 3, 2, 2], droop=0.25),
    'vine': dict(shape='oval', size=(0.08, 0.2), every=0.08, stem=0.006, tones=[1, 4, 5, 6, 7], weight=[4, 3, 2, 1, 1], droop=0.3),
}


def jleaf(mesh, at, face, down, size, tone, shape, droop, rng):
    """A jungle leaf on its stalk at `at`, its face toward `face`, its tip toward `down`, `size` metres long, folded
    along its midrib and drooping at its tip; `tone` picks its square of the atlas."""
    f = face / np.linalg.norm(face)
    d = down - f * np.dot(down, f); d /= np.linalg.norm(d)
    sd = np.cross(f, d)
    j, i = divmod(tone, 4)
    shape = SHAPES[shape]
    width = max(np.abs(shape[:, 0]).max(), 1e-3)
    bend = lambda x, y: f * size * (0.1 * (1 - min(abs(x) / width, 1)) - droop * max(y - 0.35, 0) ** 2)
    pts = [at + sd * x * size + d * y * size + bend(x, y) for x, y in shape]
    mid = at + d * size * 0.45 + bend(0, 0.45)
    uv = [((i + 0.5 + x) / 4, (j + 1 - y * 0.98) / 2) for x, y in shape]
    muv = ((i + 0.5) / 4, (j + 1 - 0.45 * 0.98) / 2)
    I.fan(mesh, 'jleaves', mid, pts, muv, uv, f)


def plant_leaf(mesh, rng, plant, at, face, down, age):
    """One leaf of a plant, larger the older the stem is where it grows (`age` 0 at the tip, 1 at the root)."""
    lo, hi = PLANTS[plant]['size']
    size = (lo + (hi - lo) * (0.25 + 0.75 * age)) * rng.uniform(0.75, 1.25)
    w = np.array(PLANTS[plant]['weight'], float)
    tone = int(rng.choice(PLANTS[plant]['tones'], p=w / w.sum()))
    jleaf(mesh, at, face, down, size, tone, PLANTS[plant]['shape'], PLANTS[plant]['droop'] * rng.uniform(0.5, 1.5), rng)


def liana(mesh, rng, top, length, into):
    """A liana or root hanging from the ceiling, swinging out off the wall, with a few leaves."""
    k = max(int(length / 0.08), 4)
    s = np.linspace(0, 1, k)
    swing = rng.normal(0, 1, 3) * 0.08; swing[2] = 0
    path = [top - UP * length * si + swing * np.sin(si * np.pi) + into * 0.05 * si for si in s]
    I.tube(mesh, 'bark', path, np.linspace(0.02, 0.007, k) * rng.uniform(0.6, 1.4), sides=5)
    plant = rng.choice(['vine', 'philodendron', 'creeper'], p=[0.5, 0.2, 0.3])
    every = PLANTS[plant]['every'] * rng.uniform(0.8, 2.5)
    for si in np.arange(0.15, 1, every / max(length, 0.1)):
        p = top - UP * length * si + swing * np.sin(si * np.pi) + into * 0.05 * si
        d = rng.normal(0, 1, 3); d[2] = -abs(d[2]) - 0.5
        plant_leaf(mesh, rng, plant, p + rng.normal(0, 0.02, 3), rng.normal(0, 1, 3) + into, d, 1 - si)


def ivy_down(mesh, rng, cell, poly, start, length, plant='ivy', up=False):
    """A plant's stem down a wall from `start` (up it from its foot if `up`), wandering and kept on the polygon, its
    leaves on stalks, larger toward its root."""
    n, e1, e2 = plane(poly, cell['centre'])
    o = poly[0]
    p2 = np.stack([(poly - o) @ e1, (poly - o) @ e2], 1)
    P = PLANTS[plant]
    step = 0.035
    lean = e2 if up else -e2
    every = P['every'] * rng.uniform(0.7, 2.2)
    p = start.copy(); path = [p.copy()]
    heading = lean.copy()
    wander = rng.uniform(0.15, 0.45)
    steps = int(length / step)
    since = 0.0
    for k in range(steps):
        heading = heading + e1 * rng.normal(0, wander) + lean * 0.15
        heading -= n * np.dot(heading, n); heading /= np.linalg.norm(heading)
        q = p + heading * step
        if not inside(np.array([(q - o) @ e1]), np.array([(q - o) @ e2]), p2)[0]:
            break
        p = q; path.append(p + n * 0.006)
        since += step
        if since >= every * rng.uniform(0.6, 1.4):
            since = 0.0
            side = e1 * rng.choice([-1, 1])
            age = 1 - k / max(steps, 1)
            plant_leaf(mesh, rng, plant, p + n * rng.uniform(0.02, 0.06) + side * 0.015,
                       n + UP * rng.uniform(-0.2, 0.6) + side * rng.uniform(0, 0.7),
                       (UP if up and rng.random() < 0.5 else -UP) + side * rng.uniform(0.2, 0.9), age)
    if len(path) > 2:
        r = P['stem'] * rng.uniform(0.7, 1.4)
        I.tube(mesh, 'stems', path, np.linspace(r, r * 0.5, len(path)), sides=4, every=2)


def extras(name, cell, rng, mesh):
    """The growth standing out of a cell's stone: the hive's tubes and drips, the jungle's ivy, lianas and roots."""
    floor_z, ceil_z = cell['lo'][2], cell['hi'][2]
    tall = (ceil_z - floor_z) / 3.0
    for poly in cell['polys']:
        wn = quat(cell['q'], plane(poly, cell['centre'])[0])
        wp = world(cell, poly)
        t = float(progress(cell, name, wp.mean(0), wn[2] < -0.3))
        if abs(wn[2]) < 0.3 and len(poly) >= 3:
            foot, head, into = wall_lines(cell, poly)
            span = np.linalg.norm(wp[:, :2].max(0) - wp[:, :2].min(0))
            if name == 'west' and t > 0.3:
                area = span * (wp[:, 2].max() - wp[:, 2].min())
                for _ in range(min(int(rng.poisson(area * 0.35 * (t - 0.3) / 0.7)), 12)):
                    coil(mesh, rng, cell, poly, rng.uniform(0.5, 2.0) * min(tall, 1.5), rng.uniform(0.012, 0.028) * (0.7 + t))
            if name == 'west' and t > 0.2 and len(foot) >= 2 and span > 0.5:
                for line in (foot, head):
                    lz = world(cell, line)[:, 2].mean()
                    if min(abs(lz - floor_z), abs(lz - ceil_z)) > 0.1:
                        continue
                    if rng.random() < t:
                        conduit(mesh, rng, line[0], line[-1], into, rng.uniform(0.025, 0.05) * (0.6 + t))
            if name == 'east' and t > 0.15 and len(foot) >= 2 and span > 0.5:
                # Roots along the foot of the wall and under the ceiling, thick and knotted.
                for line in (foot, head):
                    lz = world(cell, line)[:, 2].mean()
                    if min(abs(lz - floor_z), abs(lz - ceil_z)) <= 0.1 and rng.random() < t:
                        root(mesh, rng, line[0], line[-1], into, rng.uniform(0.018, 0.035) * (0.6 + t))
            if name == 'east' and len(head) >= 2 and span > 0.5:
                kinds, weights = list(PLANTS), np.array([4, 2, 2, 3], float)
                for _ in range(int(rng.poisson(span * 0.7 * t))):
                    plant = rng.choice(kinds, p=weights / weights.sum())
                    centre = rng.uniform(0.05, 0.95)
                    for _ in range(int(rng.integers(1, 7))):
                        a = np.clip(centre + rng.normal(0, 0.06 * 3 / max(span, 1)), 0.02, 0.98)
                        if rng.random() < 0.25 and len(foot) >= 2:
                            start = foot[0] + (foot[-1] - foot[0]) * a + UP * 0.03 + into * 0.006
                            ivy_down(mesh, rng, cell, poly, start, rng.uniform(0.3, 1.6) * (0.4 + t) * tall, plant, up=True)
                        else:
                            start = head[0] + (head[-1] - head[0]) * a - UP * 0.03 + into * 0.006
                            ivy_down(mesh, rng, cell, poly, start, rng.uniform(0.3, 2.8) ** 1.3 * (0.4 + t) * tall, plant)
        elif wn[2] < -0.7:
            n, e1, e2 = plane(poly, cell['centre'])
            o = poly[0]
            p2 = np.stack([(poly - o) @ e1, (poly - o) @ e2], 1)
            area = 0.5 * abs(np.sum(p2[:, 0] * np.roll(p2[:, 1], -1) - np.roll(p2[:, 0], -1) * p2[:, 1]))
            count = rng.poisson(area * (1.6 if name == 'west' else 1.2) * max(t - (0.45 if name == 'west' else 0.25), 0))
            for _ in range(int(count)):
                uv = p2.min(0) + rng.random(2) * (p2.max(0) - p2.min(0))
                if not inside(np.array([uv[0]]), np.array([uv[1]]), p2)[0]:
                    continue
                top = o + uv[0] * e1 + uv[1] * e2 + n * 0.004
                if name == 'west':
                    drip(mesh, rng, top, rng.uniform(0.08, 0.5) * (0.5 + t) * min(tall, 1.5))
                else:
                    liana(mesh, rng, top, rng.uniform(0.3, 1.4) * (0.4 + t) * tall, np.array([0, 0, 0.0]) + rng.normal(0, 0.2, 3))


# --- The hive's ribs ------------------------------------------------------------------------------

# The halls' corridor in the landblock's frame: its walls' y and its floor's and ceiling's z.
CORRIDOR = (-41.667, -38.333, -6.0, -3.0)


def rib_line(off, rc=0.22, step=0.035):
    """A rib's line across the corridor, (y, z): up one wall, round onto the ceiling, across, round and down the
    other, `off` out of the stone; points `step` apart."""
    y0, y1, z0, z1 = CORRIDOR
    pts = [(y0 + off, z0), (y0 + off, z1 - off - rc)]
    pts += [(y0 + off + rc + rc * np.cos(a), z1 - off - rc + rc * np.sin(a)) for a in np.linspace(np.pi, np.pi / 2, 9)[1:]]
    pts += [(y1 - off - rc, z1 - off)]
    pts += [(y1 - off - rc + rc * np.cos(a), z1 - off - rc + rc * np.sin(a)) for a in np.linspace(np.pi / 2, 0, 9)[1:]]
    pts += [(y1 - off, z0)]
    P = np.array(pts)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    S = np.arange(0, s[-1], step)
    return np.stack([np.interp(S, s, P[:, 0]), np.interp(S, s, P[:, 1])], 1), S


def ribs(name, rng):
    """The hive's ribcage down a hall, in the landblock's frame: a rib every 0.6 m, each segmented like a spine; near
    the junction stubs out of the floor's corners, climbing further down the hall until they meet over the ceiling."""
    a, b = HALLS[name]
    out = []
    x = a + np.sign(b - a) * 1.2
    while (x - b) * np.sign(b - a) < 0:
        xr = x + rng.uniform(-0.08, 0.08)
        t = float(np.interp(abs(xr - a), WALKED, GROWN))
        r0 = 0.032 + 0.022 * t
        line, S = rib_line(r0 * 0.9)
        L = S[-1]
        phase = rng.uniform(0, 2 * np.pi, 3)
        reach = [np.clip(1.5 * t - 0.15 + rng.normal(0, 0.12), 0, 1.1) * L / 2 for _ in range(2)]
        if sum(reach) >= L * 0.97:
            spans = [(0, len(S))]
        else:
            spans = [(0, int(np.searchsorted(S, reach[0]))), (int(np.searchsorted(S, L - reach[1])), len(S))]
        for i0, i1 in spans:
            if i1 - i0 < 4:
                continue
            s = S[i0:i1]
            wob = 0.04 * np.sin(2 * np.pi * s / 1.7 + phase[0]) + 0.015 * np.sin(2 * np.pi * s / 0.5 + phase[1])
            path = np.stack([xr + wob, line[i0:i1, 0], line[i0:i1, 1]], 1)
            seg = 0.8 + 0.45 * np.abs(np.sin(np.pi * s / 0.085 + phase[2])) ** 0.5
            taper = np.ones_like(s)
            if i0 > 0:
                taper = np.minimum(taper, np.clip((s - s[0]) / 0.25, 0.15, 1))
            if i1 < len(S):
                taper = np.minimum(taper, np.clip((s[-1] - s) / 0.25, 0.15, 1))
            out.append((xr, path, r0 * seg * taper))
        x += 0.62 * np.sign(b - a)
    return out


def corridor_cell(allc, todo, name, x):
    """The hall's corridor cell that holds `x` metres east."""
    for c, h in todo:
        if h != name:
            continue
        cell = allc[c]
        if cell['kind'] != 'hall' or cell['lo'][2] < -6.1:
            continue
        lo, hi = cell['lo'], cell['hi']
        if lo[0] - 0.01 <= x <= hi[0] + 0.01 and lo[1] <= CORRIDOR[0] + 0.05 and hi[1] >= CORRIDOR[1] - 0.05:
            return c
    return None


# --- Building -----------------------------------------------------------------------------------

def build(path, pack, only=None):
    allc = cells(path)
    reach = [c for c, cell in sorted(allc.items()) if kind_of(cell)]
    paths = walks(allc, reach)
    todo = []
    for c in reach:
        allc[c]['kind'], allc[c]['walks'] = kind_of(allc[c]), paths
    rooms = [allc[c] for c in reach if allc[c]['kind'] == 'room']
    for c in reach:
        cell = allc[c]
        if cell['kind'] == 'hall' and cell['lo'][2] >= -6.1:
            # The portal room under a hall's floor: what faces down from the hall is seen from it.
            cell['under'] = [r for r in rooms if r['hi'][2] <= cell['lo'][2] + 0.1 and
                             min(r['hi'][0], cell['hi'][0]) - max(r['lo'][0], cell['lo'][0]) > 0.5 and
                             min(r['hi'][1], cell['hi'][1]) - max(r['lo'][1], cell['lo'][1]) > 0.5]
    for c in reach:
        cell = allc[c]
        ctr = cell['lo'] * 0.5 + cell['hi'] * 0.5
        near = {k: float((from_below if cell['kind'] == 'top' else walked)(cell, paths[k], ctr) if cell['kind'] != 'top'
                         else from_below(cell, k, ctr)) for k in HALLS}
        name = min(near, key=near.get)
        if near[name] < 1e5 and (not only or name == only):
            todo.append((c, name))
    work = tempfile.mkdtemp(prefix='hub_halls_')
    jobs, parts = [], {}
    for c, name in todo:
        cell = allc[c]
        rng = np.random.default_rng(c)
        fields = (Field(np.random.default_rng(90 if name == 'west' else 91), 24, 1.6),
                  Field(np.random.default_rng(92 if name == 'west' else 93), 24, 0.35),
                  Field(np.random.default_rng(95), 24, 0.7))
        for k, poly in enumerate(cell['polys']):
            g = growth(name, cell, poly, fields, rng)
            if g is None:
                continue
            mat = 'moss' if name == 'east' else 'hive_floor' if quat(cell['q'], g['n'])[2] > 0.7 else 'hive_wall'
            src = os.path.join(work, f'{c:08x}-{k}.obj')
            surface_obj(g, src, MATERIALS[mat]['repeat'], mat)
            jobs += [src, src[:-4] + '-thin.obj']
            parts.setdefault(c, []).append((src[:-4] + '-thin.obj', mat, g['n']))
        mesh = F.Mesh()
        if MODELLED[name]:
            extras(name, cell, rng, mesh)
        parts.setdefault(c, []).append(mesh)
    if MODELLED['west'] and (not only or only == 'west'):
        for xr, path, radius in ribs('west', np.random.default_rng(94)):
            c = corridor_cell(allc, todo, 'west', xr)
            if c is None:
                continue
            cell = allc[c]
            w = F.Mesh()
            I.tube(w, 'tube', path, radius, sides=8)
            R = quat(cell['q'], np.eye(3)).T
            local = F.Mesh()
            for mat, (vs, ns, uvs) in w.parts.items():
                for v, nn, uv in zip(vs, ns, uvs):
                    local.add(mat, (v - cell['o']) @ R, nn @ R, uv)
            parts.setdefault(c, []).append(local)
    for i in range(0, len(jobs), 40):
        subprocess.run([BLENDER, '-b', '-P', os.path.join(HERE, 'hub_decimate.py'), '--', str(KEEP)] + jobs[i:i + 40],
                       check=True, capture_output=True)
    made = []
    for c, name in todo:
        mesh = F.Mesh()
        for part in parts.get(c, []):
            if isinstance(part, F.Mesh):
                for mat, (vs, ns, uvs) in part.parts.items():
                    for v, n, uv in zip(vs, ns, uvs):
                        if np.isfinite(v).all() and np.isfinite(n).all():
                            mesh.add(mat, v, n, uv)
            else:
                obj, mat, n = part
                for m, tris in load_obj(obj).items():
                    for v, nn, uv in tris:
                        mesh.add(m if m in MATERIALS else mat, v, nn, uv)
        if not mesh.parts:
            continue
        env, shape = allc[c]['env'].split('/')
        file = f'{c & 0xFFFF:04x}-{name}'
        n = F.write_gltf(os.path.join(pack, OUT, f'{file}.gltf'), mesh, weld=True, final=False)
        doc = json.load(open(os.path.join(pack, OUT, f'{file}.gltf')))
        for k, m in enumerate(doc['materials']):
            if m['name'] in TWO_SIDED:
                m['doubleSided'] = True
            if 'retail_id' in MATERIALS[m['name']]:
                doc['materials'][k] = {'name': m['name'], 'extras': {'retail_surface_id': MATERIALS[m['name']]['retail_id']}}
        used = sorted({t['index'] for m in doc['materials'] for t in [m.get('normalTexture'), m.get('occlusionTexture'),
                       *(m.get('pbrMetallicRoughness') or {}).values()] if isinstance(t, dict) and 'index' in t})
        keep = {old: new for new, old in enumerate(used)}
        for m in doc['materials']:
            for t in [m.get('normalTexture'), m.get('occlusionTexture'), *(m.get('pbrMetallicRoughness') or {}).values()]:
                if isinstance(t, dict) and 'index' in t:
                    t['index'] = keep[t['index']]
        doc['images'] = [doc['images'][doc['textures'][i]['source']] for i in used]
        doc['textures'] = [{'source': i} for i in range(len(used))]
        if not doc['images']:
            del doc['images'], doc['textures']
        open(os.path.join(pack, OUT, f'{file}.gltf'), 'w').write(json.dumps(doc, indent=1))
        lean_pictures.lean(os.path.join(pack, OUT, f'{file}.gltf'))  # flat pictures as factors, occlusion in the metal-rough picture's red
        made.append((c, env, int(shape), name, file, n))
        print(f'0x{c:08X} {name} {n} triangles')
    return made


def block(c, env, shape, name, file):
    what = 'Hive flesh and tubes' if name == 'west' else 'Moss, ivy and lianas'
    return f'''[[variant.cell]]
cell = "0x{c:08X}"
environment = "{env}"
shape = {shape}
hide = []
author = "{what} made by {TOOL} on the Facility Hub's {name} side"
tool = "{TOOL}"
license = "CC0-1.0"
[[variant.cell.lod]]
file = "{OUT}/{file}.gltf"
'''


def install(pack, made, only=None):
    path = os.path.join(pack, 'manifest.toml')
    text = open(path).read()
    names = [only] if only else list(HALLS)
    for name in names:
        text = re.sub(r'\[\[variant\.cell\]\]\ncell = "0x[0-9A-F]+"\nenvironment = "[^"]+"\nshape = \d+\nhide = \[\]\n(?:statics = [^\n]*\n)?'
                      r'author = "[^"\n]*the Facility Hub\'s ' + name + r' (?:hall|side)"\ntool = "[^"]*"\nlicense = "[^"]*"\n'
                      r'\[\[variant\.cell\.lod\]\]\nfile = "[^"]*"\n\n?', '', text)
    text = text.rstrip('\n') + '\n\n' + '\n'.join(block(*m[:5]) for m in made)
    open(path, 'w').write(text)


if __name__ == '__main__':
    polys, pack = sys.argv[1], sys.argv[2]
    only = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else None
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    F.TOOL, F.OUT, F.MATERIALS = TOOL, OUT, MATERIALS
    I.MATERIALS = MATERIALS
    if '--no-pictures' not in sys.argv:
        for k, (name, paint) in enumerate(PICTURES.items()):
            if name.startswith('hive_') and not MODELLED['west']:
                continue
            F.save(pack, name, paint(np.random.default_rng(8300 + k)))
    made = build(polys, pack, only)
    print(len(made), 'cells,', sum(m[5] for m in made), 'triangles')
    if '--install' in sys.argv:
        install(pack, made, only)
