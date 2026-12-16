# vault.py <cell polygons.jsonl> <retail pictures> <pack folder> [--lamps <lamps.jsonl> <chandelier folder>] [--install]:
# vaults the Town Network's ceilings.
# Each room's flat ceiling (picture 0x05002EAC) becomes a shallow vault of dark glazed tile, about a metre tall,
# springing from the tops of its walls: a barrel along a hall, corridor or alcove, and over the hub a shallow dome
# about two metres tall, springing from its corners. Tile infill closes each vault above the old wall tops. One model per cell, in the cell's own frame, drawn by Pyreal in place of the
# ceiling's polygons ([[variant.cell]]); the retail ceiling still stops the player. A passage's model also carries the
# brick arches arches.py makes over its doorways. With --lamps (a dump of the block's cells' lamps, one JSON object a
# lamp: cell, setup, p in the landblock's frame), chandelier.py hangs a chandelier from the vault over each bare lamp.
# The polygons come from a dump of the block's cells (one JSON object a polygon: cell, env "0x0D.../shape", pic,
# o and q the cell's frame, pts in the cell's frame), made from the player's own files.
import json, os, re, sys
from collections import defaultdict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quantise  # noqa: E402
import lean_pictures  # noqa: E402
import townnet
import arches
import chandelier
import grand_chandelier

TOOL = 'vault.py'
CEILING = '0x05002EAC'
BLOCK = '0x0007'
# How far a vault's flat triangles may stray from its curve, metres; the most a vault rises, and the most as a share
# of its span.
TOL, RISE, SHARE = 0.005, 1.0, 0.3
# How much the hub's dome rises.
DOME = 2.0
OUT = 'cells/0007'

def rot(q, v):
    w, x, y, z = q; u = np.array([x, y, z])
    return v + 2 * np.cross(u, np.cross(u, v) + w * v)

def unrot(q, v):
    w, x, y, z = q
    return rot((w, -x, -y, -z), v)

def ceilings(path):
    """The flat or gently sloped ceiling polygons, in the landblock's frame, with their cells."""
    by_cell = defaultdict(list)
    for line in open(path):
        d = json.loads(line)
        if d['pic'] != CEILING or len(d['pts']) < 3:
            continue
        w = np.array([rot(d['q'], np.array(p)) + np.array(d['o']) for p in d['pts']])
        by_cell[d['cell']].append(dict(cell=d['cell'], env=d['env'], o=np.array(d['o']), q=d['q'], w=w, portal=d['portal']))
    out = []
    for ps in by_cell.values():
        # A coffer over a room's corner opens onto it through a drawn portal: that opening is the ceiling's shape.
        opening = [p for p in ps if p['portal']]
        out += opening or ps
    return out

def key(p):
    return (round(p[0], 2), round(p[1], 2), round(p[2], 1))

def rooms(polys):
    """Polygons in rooms: those at one spring height joined by a shared edge. Ceilings over stairs and below the
    floor are left as they are."""
    use = [p for p in polys if p['w'][:, 2].min() >= 2.5]
    edges = defaultdict(list)
    for i, p in enumerate(use):
        n = len(p['w'])
        for k in range(n):
            a, b = key(p['w'][k]), key(p['w'][(k + 1) % n])
            edges[tuple(sorted((a, b)))].append(i)
    parent = list(range(len(use)))
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for ids in edges.values():
        for j in ids[1:]:
            if abs(use[j]['w'][:, 2].min() - use[ids[0]]['w'][:, 2].min()) < 1.0:
                parent[root(j)] = root(ids[0])
    groups = defaultdict(list)
    for i in range(len(use)):
        groups[root(i)].append(i)
    return use, list(groups.values()), edges

def rise(span):
    return min(RISE, SHARE * span)

def arc(t, lo, hi):
    """The height of a segmental arch over lo..hi at t: part of a circle, rising `rise` at its middle."""
    c, h = (lo + hi) / 2, (hi - lo) / 2
    r = rise(hi - lo)
    R = (h * h + r * r) / (2 * r)
    u = np.clip(t - c, -h, h)
    return np.sqrt(np.maximum(R * R - u * u, 0)) - (R - r), None

class Vault:
    """One room's vault: its spring height, its extent, and how it runs. A passage behind an arched doorway (`door`,
    the doorway's normal) runs away from the doorway and takes the arch's curve, a brick's lip above its underside."""
    def __init__(self, polys, group, big, door=None):
        w = np.concatenate([polys[i]['w'] for i in group])
        self.h = float(w[:, 2].min())
        self.lo, self.hi = w[:, :2].min(0), w[:, :2].max(0)
        span = self.hi - self.lo
        self.door = door is not None
        if self.door:
            self.kind = 'x' if abs(door[0]) > abs(door[1]) else 'y'
        elif min(span) > 20 and abs(span[0] - span[1]) < 2:
            # A sail dome: part of a sphere through the room's farthest corners, rising DOME at its middle.
            self.kind = 'dome'
            self.c = (self.lo + self.hi) / 2
            far = np.hypot(*(w[:, :2] - self.c).T).max()
            self.R = (far * far + DOME * DOME) / (2 * DOME)
        elif abs(span[0] - span[1]) > 0.5:
            self.kind = 'x' if span[0] > span[1] else 'y'      # the barrel runs along x or along y
        else:
            # An alcove runs out from the big room it opens off.
            c = (self.lo + self.hi) / 2
            near = min(big, key=lambda b: np.abs(np.clip(c, b.lo, b.hi) - c).sum())
            d = np.clip(c, near.lo, near.hi) - c
            self.kind = 'x' if abs(d[0]) > abs(d[1]) else 'y'
    def arc(self, t, lo, hi):
        """The barrel's height above the old ceiling at t across lo..hi."""
        if not self.door:
            return arc(t, lo, hi)[0]
        half = (hi - lo) / 2
        R = (half * half + arches.RISE ** 2) / (2 * arches.RISE)
        u = np.clip(t - (lo + hi) / 2, -half, half)
        return np.sqrt(np.maximum((R + arches.PROUD) ** 2 - u * u, 0)) - R
    def spacing(self):
        """Metres between points along x and along y, as far apart as the curve allows: a barrel is straight along
        its length."""
        def chord(lo, hi):
            h, r = (hi - lo) / 2, (arches.RISE if self.door else rise(hi - lo))
            R = (h * h + r * r) / (2 * r)
            return np.sqrt(8 * R * TOL)
        if self.kind == 'x':
            return np.inf, chord(self.lo[1], self.hi[1])
        if self.kind == 'y':
            return chord(self.lo[0], self.hi[0]), np.inf
        s = np.sqrt(8 * self.R * TOL)
        return s, s
    def cuts(self, a, b):
        """How many pieces the edge a-b is cut into, the same from either cell that holds it."""
        sx, sy = self.spacing()
        e = np.abs(np.asarray(b[:2]) - np.asarray(a[:2]))
        return max(1, int(np.ceil(np.hypot(e[0] / sx, e[1] / sy) - 1e-6)))
    def at(self, x, y):
        """Height of the vault at (x, y), and which barrel's surface it is ('x' runs along x)."""
        ax = self.arc(y, self.lo[1], self.hi[1])     # the barrel along x rises across y
        ay = self.arc(x, self.lo[0], self.hi[0])
        if self.kind == 'x':
            return self.h + ax, np.full(np.shape(x), 'x')
        if self.kind == 'y':
            return self.h + ay, np.full(np.shape(x), 'y')
        if self.kind == 'dome':
            r2 = (np.asarray(x) - self.c[0]) ** 2 + (np.asarray(y) - self.c[1]) ** 2
            z = np.sqrt(np.maximum(self.R * self.R - r2, 0)) - (self.R - DOME)
            return self.h + np.maximum(z, 0), np.full(np.shape(x), 'd')
        return self.h + np.maximum(ax, ay), np.where(ax >= ay, 'x', 'y')
    def arclen(self, t, along):
        """Metres round the barrel's arch from its springing on the low side to t."""
        lo, hi = (self.lo[1], self.hi[1]) if along == 'x' else (self.lo[0], self.hi[0])
        ts = np.linspace(lo, hi, 400)
        z = self.arc(ts, lo, hi)
        s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(ts), np.diff(z)))])
        return np.interp(t, ts, s)

def grid(poly, v):
    """Points and triangles covering a convex ceiling polygon, its edges cut as the vault's curve needs, so a
    neighbour cutting the same edge meets it point for point."""
    pts = poly[:, :2]
    n = len(pts)
    if n == 4:
        a, b, c, d = pts
        mu, mv = v.cuts(a, b), v.cuts(a, d)
        u, w = np.meshgrid(np.linspace(0, 1, mu + 1), np.linspace(0, 1, mv + 1), indexing='ij')
        P = ((1 - u) * (1 - w))[..., None] * a + (u * (1 - w))[..., None] * b + (u * w)[..., None] * c + ((1 - u) * w)[..., None] * d
        P = P.reshape(-1, 2)
        idx = lambda i, j: i * (mv + 1) + j
        tris = []
        for i in range(mu):
            for j in range(mv):
                tris += [(idx(i, j), idx(i + 1, j), idx(i + 1, j + 1)), (idx(i, j), idx(i + 1, j + 1), idx(i, j + 1))]
        return P, np.array(tris)
    # A triangle (the hub's corners, under the dome): a barycentric grid, cut as finely as its shortest edge needs.
    a, b, c = pts[:3]
    m = min(v.cuts(a, b), v.cuts(b, c), v.cuts(c, a))
    P, at = [], {}
    for i in range(m + 1):
        for j in range(m + 1 - i):
            at[(i, j)] = len(P)
            P.append(a + (b - a) * i / m + (c - a) * j / m)
    tris = []
    for i in range(m):
        for j in range(m - i):
            tris.append((at[(i, j)], at[(i + 1, j)], at[(i, j + 1)]))
            if j + i + 1 < m:
                tris.append((at[(i + 1, j)], at[(i + 1, j + 1)], at[(i, j + 1)]))
    return np.array(P), np.array(tris)

def edge_cuts(v, poly, a, b):
    """How many pieces grid() cuts a ceiling polygon's edge a-b into."""
    if len(poly['w']) == 4:
        return v.cuts(a, b)
    w = poly['w']
    return min(v.cuts(w[k], w[(k + 1) % 3]) for k in range(3))

TILE = (1.5, 1.5)

def surface(v, poly):
    """The vault over one ceiling polygon: points, normals, picture coordinates and triangles, landblock frame, each
    point shared by the triangles round it."""
    P, T = grid(poly['w'], v)
    z, which = v.at(P[:, 0], P[:, 1])
    pts = np.column_stack([P, z])
    # Normals from the surface's slope, facing down into the room.
    e = 1e-3
    zx = (v.at(P[:, 0] + e, P[:, 1])[0] - v.at(P[:, 0] - e, P[:, 1])[0]) / (2 * e)
    zy = (v.at(P[:, 0], P[:, 1] + e)[0] - v.at(P[:, 0], P[:, 1] - e)[0]) / (2 * e)
    nrm = np.column_stack([zx, zy, -np.ones(len(P))])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    # Tiles laid along each barrel, courses counted round its arch; flat across the dome.
    if v.kind == 'x':
        uv = np.column_stack([P[:, 0] / TILE[0], v.arclen(P[:, 1], 'x') / TILE[1]])
    elif v.kind == 'y':
        uv = np.column_stack([P[:, 1] / TILE[0], v.arclen(P[:, 0], 'y') / TILE[1]])
    else:
        uv = P / np.array(TILE)
    return pts, nrm, uv, T

def infill(v, poly, edge):
    """Brick between the old wall top along one edge of a ceiling polygon and the vault above it, facing in."""
    a, b = edge
    L = np.linalg.norm(b[:2] - a[:2])
    m = edge_cuts(v, poly, a, b)
    ts = np.linspace(0, 1, m + 1)
    base = a + (b - a) * ts[:, None]
    top, _ = v.at(base[:, 0], base[:, 1])
    if (top - base[:, 2]).max() < 0.02:
        return None
    middle = poly['w'][:, :2].mean(0)
    d = (b - a)[:2] / L
    n = np.array([-d[1], d[0], 0.0])
    if (middle - a[:2]) @ n[:2] < 0:
        n = -n
    pts, uv = [], []
    for k in range(m + 1):
        pts += [base[k], np.array([base[k][0], base[k][1], max(top[k], base[k][2])])]
        s = (base[k][:2] - np.zeros(2)) @ d
        uv += [(s / TILE[0], base[k][2] / TILE[1]), (s / TILE[0], max(top[k], base[k][2]) / TILE[1])]
    tris = []
    for k in range(m):
        i = 2 * k
        tris += [(i, i + 2, i + 3), (i, i + 3, i + 1)]
    return np.array(pts), np.tile(n, (len(pts), 1)), np.array(uv), np.array(tris)

def facing(p, n, t):
    """Triangles wound so their front faces along their normals."""
    t = t.copy()
    for k, (a, b, c) in enumerate(t):
        f = np.cross(p[b] - p[a], p[c] - p[a])
        if f @ (n[a] + n[b] + n[c]) < 0:
            t[k] = (a, c, b)
    return t

def inside(pt, w):
    """Whether (x, y) lies in the polygon's outline seen from above."""
    x, y = pt; c = False
    for (x0, y0), (x1, y1) in zip(w[:, :2], np.roll(w[:, :2], -1, 0)):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c

def floors(path):
    """The level polygons facing up, in the landblock's frame."""
    out = []
    for line in open(path):
        d = json.loads(line)
        w = np.array([rot(d['q'], np.array(p)) + np.array(d['o']) for p in d['pts']])
        if len(w) >= 3 and np.ptp(w[:, 2]) < 0.05 and np.cross(w[1] - w[0], w[2] - w[0])[2] > 0:
            out.append(w)
    return out

def build(polys_path, src, pack, lamps=None, fittings=None):
    polys = ceilings(polys_path)
    use, groups, edges = rooms(polys)
    vaults = {}
    big = []
    # The passages behind arched doorways, by the doorway's normal.
    mouths = {c: e['faces'][0][1] for c, e in arches.doorways(polys_path).items() if not e['through']}
    order = sorted(groups, key=lambda g: -len(g))
    for g in order:
        span = np.ptp(np.concatenate([use[i]['w'][:, :2] for i in g]), 0)
        print(f"room of {len(g)} ceilings, {span[0]:.1f} by {span[1]:.1f} m at {min(use[i]['w'][:, 2].min() for i in g):.1f} m", file=sys.stderr)
        if min(span) > 6:
            big.append(Vault(use, g, []))
            for i in g:
                vaults[i] = big[-1]
    for g in order:
        if g[0] not in vaults:
            door = next((mouths[use[i]['cell']] for i in g if use[i]['cell'] in mouths), None)
            v = Vault(use, g, big, door)
            for i in g:
                vaults[i] = v
    # Each cell's pieces, in the landblock's frame.
    pieces = defaultdict(list)
    for i, p in enumerate(use):
        v = vaults[i]
        pieces[p['cell']].append(surface(v, p))
        n = len(p['w'])
        for k in range(n):
            a, b = p['w'][k], p['w'][(k + 1) % n]
            if len(edges[tuple(sorted((key(a), key(b))))]) > 1:
                continue
            fill = infill(v, p, (a, b))
            if fill is not None:
                pieces[p['cell']].append(fill)
    out = os.path.join(pack, OUT)
    os.makedirs(out, exist_ok=True)
    townnet.tile(src, out)
    # The doorways' arches join their passages' models.
    doors = arches.build(polys_path)
    arches.write_pictures(src, pack)
    # The chandeliers join the models of the ceilings over their lamps.
    hung, grand = {}, None
    if lamps:
        level = floors(polys_path)
        def room_of(x, y, z):
            over = [i for i, p in enumerate(use) if p['w'][:, 2].min() > z and inside((x, y), p['w'])]
            under = [w[0, 2] for w in level if w[0, 2] < z and inside((x, y), w)]
            if not over or not under:
                return None
            i = min(over, key=lambda i: use[i]['w'][:, 2].min())
            return use[i]['cell'], float(vaults[i].at(x, y)[0]), max(under)
        grand = grand_chandelier.hang(lamps, room_of, out)
        hung = chandelier.hang(lamps, fittings, out, room_of,
                               {(grand_chandelier.CENTRE_CELL, grand_chandelier.CENTRE_SETUP)} if grand else ())
        if grand:
            hung[grand[0]] += grand[1]
    frame = {p['cell']: (p['o'], p['q'], p['env']) for p in use}
    frame.update({c: d['frame'] for c, d in doors.items() if c not in frame})
    blocks = []
    for cell in sorted(set(pieces) | set(doors)):
        o, q, env = frame[cell]
        prims, hide = [], []
        if cell in pieces:
            P, N, U, T = [], [], [], []
            base = 0
            for p, n, uv, t in pieces[cell]:
                P.append(p); N.append(n); U.append(uv); T.append(facing(p, n, t) + base)
                base += len(p)
            prims.append((TILE_MATERIAL, (np.concatenate(P), np.concatenate(N), np.concatenate(U), np.concatenate(T))))
            hide.append(CEILING)
        if cell in doors:
            prims.append((arches.MATERIAL, doors[cell]['mesh']))
            hide += doors[cell]['hide']
        for p, n, uv, t, m in hung.get(cell, []):
            prims.append((({**chandelier.MATERIALS, **grand_chandelier.MATERIALS}[m], None), (p, n, uv, t)))
        # Into the cell's own frame.
        local = [(m, (np.array([unrot(q, x - o) for x in P_]), np.array([unrot(q, x) for x in N_]), U_, T_))
                 for m, (P_, N_, U_, T_) in prims]
        name = cell[-4:].lower()
        write_gltf(os.path.join(out, f'{name}.gltf'), local)
        e, shape = env.split('/')
        hides = ', '.join(f'"{h}"' for h in hide)
        blocks.append(f'''
[[variant.cell]]
cell = "{cell}"
environment = "{e}"
shape = {shape}
hide = [{hides}]
author = "{AUTHOR[(cell in pieces, cell in doors)]}{GRAND if grand and cell == grand[0] else CHANDELIER if cell in hung else ''}"
tool = "{' '.join(t for t, m in (('vault.py', cell in pieces), ('arches.py', cell in doors), ('townnet.py', True), ('chandelier.py', cell in hung and not (grand and cell == grand[0])), ('grand_chandelier.py', grand and cell == grand[0])) if m)}"
license = "CC0-1.0"
[[variant.cell.lod]]
file = "{OUT}/{name}.gltf"
''')
    return blocks

AUTHOR = {
    (True, False): "Vaulted by vault.py over the room's own ceiling, in tiles painted by townnet.py",
    (True, True): "Vaulted by vault.py over the room's own ceiling and its doorways arched by arches.py, in tiles and bricks painted by townnet.py",
    (False, True): "Its doorway arched by arches.py in bricks painted by townnet.py",
}
CHANDELIER = "; its chandelier Poly Haven's Chandelier_02 (CC0) by chandelier.py"
GRAND = "; its grand chandelier made by grand_chandelier.py"
TILE_MATERIAL = ('vault tile', ['tile_albedo.png', 'tile_normal.png', 'tile_mr.png', 'tile_occlusion.png'])

def write_gltf(path, prims):
    """A model of one or more parts, each (material, (points, normals, coordinates, triangles)); a material is its
    name and its colour, normal, metal-roughness and occlusion pictures beside the model, or a glTF material whose
    pictures are named by `uri` (chandelier.py's)."""
    name = os.path.splitext(os.path.basename(path))[0]
    chunks, views, acc = [], [], []
    offset = 0
    def add(data, **a):
        nonlocal offset
        chunks.append(data.tobytes())
        views.append({'buffer': 0, 'byteOffset': offset, 'byteLength': len(chunks[-1])})
        offset += len(chunks[-1])
        acc.append({'bufferView': len(views) - 1, **a})
        return len(acc) - 1
    primitives, materials, textures, images = [], [], [], []
    def picture(uri):
        if {'uri': uri} not in images:
            images.append({'uri': uri}); textures.append({'source': len(images) - 1})
        return {'index': [t['source'] for t in textures].index(images.index({'uri': uri}))}
    def material(mname, pictures):
        """The material's index, each made once a model."""
        if isinstance(mname, dict):
            mat = json.loads(json.dumps(mname))
            pbr = mat['pbrMetallicRoughness']
            for k in ('baseColorTexture', 'metallicRoughnessTexture'):
                if k in pbr:
                    pbr[k] = picture(pbr[k]['uri'])
            for k in ('normalTexture', 'occlusionTexture'):
                if k in mat:
                    mat[k] = picture(mat[k]['uri'])
        else:
            t = [picture(u) for u in pictures]
            mat = {'name': mname,
                   'pbrMetallicRoughness': {'baseColorTexture': t[0], 'metallicRoughnessTexture': t[2],
                                            'metallicFactor': 1.0, 'roughnessFactor': 1.0},
                   'normalTexture': t[1], 'occlusionTexture': t[3]}
        if mat not in materials:
            materials.append(mat)
        return materials.index(mat)
    for (mname, pictures), (v, n, uv, f) in prims:
        # The client's models stand z up; glTF stands y up.
        pos = (v[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        nor = (n[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        attributes = {
            'POSITION': add(pos, componentType=5126, count=len(v), type='VEC3', min=pos.min(0).tolist(), max=pos.max(0).tolist()),
            'NORMAL': add(nor, componentType=5126, count=len(v), type='VEC3'),
            'TEXCOORD_0': add(uv.astype(np.float32), componentType=5126, count=len(v), type='VEC2'),
        }
        indices = add(f.astype(np.uint32).ravel(), componentType=5125, count=int(f.size), type='SCALAR')
        primitives.append({'attributes': attributes, 'indices': indices, 'material': material(mname, pictures)})
    doc = {'asset': {'version': '2.0', 'generator': TOOL},
           'scenes': [{'nodes': [0]}], 'scene': 0, 'nodes': [{'mesh': 0}],
           'meshes': [{'primitives': primitives}],
           'materials': materials, 'textures': textures, 'images': images,
           'buffers': [{'uri': f'{name}.bin', 'byteLength': offset}],
           'bufferViews': views, 'accessors': acc}
    open(os.path.join(os.path.dirname(path), f'{name}.bin'), 'wb').write(b''.join(chunks))
    open(path, 'w').write(json.dumps(doc, indent=1))
    quantise.quantise(path)  # the pack keeps every model quantised
    lean_pictures.lean(path)  # flat pictures as factors, occlusion in the metal-rough picture's red

def install(pack, blocks):
    """The [[variant.cell]] blocks in place of those vault.py wrote before for the same cells, where the first of them
    stood (at the manifest's end when there were none); other generators' cells stay."""
    path = os.path.join(pack, 'manifest.toml')
    text = open(path).read()
    ours = {re.search(r'cell = "(\w+)"', b).group(1) for b in blocks}
    old = re.compile(r'\n\[\[variant\.cell\]\]\ncell = "(\w+)"\n(?:(?!\n\[\[(?!variant\.cell\.lod\]\])).)*', re.S)
    first = next((m for m in old.finditer(text) if m.group(1) in ours), None)
    if not first:
        open(path, 'w').write(text.rstrip('\n') + '\n' + ''.join(blocks))
        return
    head = text[:first.start()]
    tail = old.sub(lambda m: '' if m.group(1) in ours else m.group(0), text[first.start():])
    open(path, 'w').write(head + ''.join(blocks) + tail)

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--install']
    lamps = fittings = None
    if '--lamps' in args:
        k = args.index('--lamps'); lamps, fittings = args[k + 1:k + 3]; del args[k:k + 3]
    blocks = build(*args, lamps, fittings)
    if '--install' in sys.argv:
        install(args[2], blocks)
    print(f'{len(blocks)} cells vaulted')
