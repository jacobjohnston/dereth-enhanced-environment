#!/usr/bin/env python3
# Draws every tree with about a third fewer triangles and the same look, after slim_trees.py. At each
# level it finds what shows least from all round, then redraws the branches from fewer rings and sides
# where that moves them least, leaves out the leaf cards that show least, and grows the cards kept until
# the crown covers what it did. Leaf strips and fronds are redrawn from fewer rows.
# Run after slim_trees.py and before twins.py and shadow_trees.py. Needs Python and ImageMagick (`magick`).
# A second run changes nothing.
#
# thin_trees.py <pack folder> [--cut 0.35] [<id>...]   the ids default to every model in TREES
import json, math, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quantise  # noqa: E402
import slim_trees  # noqa: E402
from slim_trees import compact, pieces, read, write  # noqa: E402

MARK = 'thinned by thin_trees.py'
CUT = 0.35
TREES = """258 257 256 2D3 2D9 2DA 2DB 2D8 1C39 129A 129B 12FE 3A2 3A3 3A4 3A7 12FB 3A1 F06 246 240 62C 62B 4BE 12FF
322 3EE 3EF 3ED 7D4 7D9 3EB 3EA 2D7 251 325 2DC 12FC 12FD 9D A35 A67 F8E A38 10C7 10CD 10C5 4C7 AB6 71F 847 BAC
BAD_eor BAE_eor 4B1 7DA 214 325_eor 3A1_eor BC9 BC9_bare BD1 BD1_bare C65 C67 12FB_giant""".split()
# The views what shows is measured from: (height, bearing) in degrees, below the land's level for a tree
# looked up into.
VIEWS = [(4, a) for a in range(0, 360, 45)] + [(-30, a) for a in (20, 110, 200, 290)] + [(35, a) for a in (65, 155, 245, 335)]
CELLS = 170
ALPHA = 256
# The most a card grows, and the most of a level's cards left out.
GROW, CARDS = 1.3, 0.5
# The crown's bands of equal cards from the top down, and the top one's share of the usual loss.
BANDS, TOP = 12, 0.35
# The fewest sides and rings by part: the trunk, the fruit and the crown's dark middle keep more.
LEAST = {'trunk': (9, 5), 'Fruit': (5, 4), 'Mass': (8, 5), 'Glass': (8, 5), 'Caps': (5, 2), 'Bulb': (5, 3)}


def model(t):
    head, _, look = t.partition('_')
    return '0x' + head.rjust(8, '0').replace('0000', '0200', 1) + ('_' + look if look else '')


def grid(tris):
    """The rows of vertices `tris` draws as a sheet of quads, and which way its quads are cut, or None."""
    if len(tris) % 2:
        return None
    for way in (0, 1):
        quads = []
        for i in range(0, len(tris), 2):
            s, t = tris[i], tris[i + 1]
            a, b, c, d = (s[0], s[1], s[2], t[2]) if way == 0 else (s[0], s[2], s[1], t[1])
            if not {b, c, d} == set(t) :
                break
            quads.append((a, c, b, d))
        if len(quads) * 2 != len(tris):
            continue
        n = 1
        while n < len(quads) and quads[n][0] == quads[n - 1][1]:
            n += 1
        if len(quads) % n:
            continue
        rows = [[q[0] for q in quads[:n]] + [quads[n - 1][1]]]
        good = True
        for r in range(0, len(quads), n):
            row = quads[r:r + n]
            good &= [q[0] for q in row] + [row[-1][1]] == rows[-1]
            rows.append([q[2] for q in row] + [row[-1][3]])
        if good and len({v for r in rows for v in r}) == sum(map(len, rows)):
            return rows, way
    return None


def alpha_of(path):
    raw = subprocess.run(['magick', path, '-alpha', 'extract', '-resize', f'{ALPHA}x{ALPHA}!', '-depth', '8', 'gray:-'],
                         check=True, capture_output=True).stdout
    assert len(raw) == ALPHA * ALPHA, path
    return raw


class View:
    """The model from one side, `CELLS` cells over its height, the nearest piece kept in each."""

    def __init__(self, way, lo, hi):
        e, b = (math.radians(x) for x in way)
        self.n = (math.cos(e) * math.sin(b), math.sin(e), math.cos(e) * math.cos(b))
        self.u = (math.cos(b), 0.0, -math.sin(b))
        n, u = self.n, self.u
        self.w = (n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0])
        self.cell = max(hi[k] - lo[k] for k in range(3)) / CELLS
        pad = [0.12 * (hi[k] - lo[k]) for k in range(3)]
        box = [(x, y, z) for x in (lo[0] - pad[0], hi[0] + pad[0]) for y in (lo[1] - pad[1], hi[1] + pad[1])
               for z in (lo[2] - pad[2], hi[2] + pad[2])]
        us, ws = [self.dot(self.u, c) for c in box], [self.dot(self.w, c) for c in box]
        self.u0, self.w0 = min(us), min(ws)
        self.nu, self.nw = int((max(us) - self.u0) / self.cell) + 2, int((max(ws) - self.w0) / self.cell) + 2

    @staticmethod
    def dot(a, b):
        return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

    def draw(self, sheets):
        """Each cell's nearest sheet: `sheets` is (key, positions, uvs, triangles, alpha or None)."""
        near, who = [-1e9] * (self.nu * self.nw), [-1] * (self.nu * self.nw)
        u, w, n, c, nu = self.u, self.w, self.n, self.cell, self.nu
        for key, pos, uv, tris, alpha, lim in sheets:
            at = {}
            for t in tris:
                for v in t:
                    if v not in at:
                        x, y, z = pos[v]
                        at[v] = ((x * u[0] + y * u[1] + z * u[2] - self.u0) / c,
                                 (x * w[0] + y * w[1] + z * w[2] - self.w0) / c, x * n[0] + y * n[1] + z * n[2])
            for i, j, k in tris:
                (ax, ay, az), (bx, by, bz), (cx, cy, cz) = at[i], at[j], at[k]
                d = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
                if abs(d) < 1e-9:
                    continue
                (iu, iv), (ju, jv), (ku, kv) = uv[i][:2], uv[j][:2], uv[k][:2]
                x0, x1 = max(0, math.ceil(min(ax, bx, cx) - 0.5)), min(nu - 1, math.floor(max(ax, bx, cx) - 0.5))
                y0, y1 = max(0, math.ceil(min(ay, by, cy) - 0.5)), min(self.nw - 1, math.floor(max(ay, by, cy) - 0.5))
                for py in range(y0, y1 + 1):
                    y = py + 0.5 - ay
                    base = py * nu
                    for px in range(x0, x1 + 1):
                        x = px + 0.5 - ax
                        s = (x * (cy - ay) - y * (cx - ax)) / d
                        t = (y * (bx - ax) - x * (by - ay)) / d
                        if s < 0 or t < 0 or s + t > 1:
                            continue
                        z = az + s * (bz - az) + t * (cz - az)
                        if z <= near[base + px]:
                            continue
                        if alpha is not None:
                            tu = (iu + s * (ju - iu) + t * (ku - iu)) % 1.0
                            tv = (iv + s * (jv - iv) + t * (kv - iv)) % 1.0
                            if alpha[min(ALPHA - 1, int(tv * ALPHA)) * ALPHA + min(ALPHA - 1, int(tu * ALPHA))] < lim:
                                continue
                        near[base + px], who[base + px] = z, key
        return who


class Tube:
    """A branch as rows of vertices, redrawn from fewer sides and rows."""

    def __init__(self, p, rows, way, least, shown):
        self.p, self.rows, self.way, self.least = p, rows, way, least
        P = p['position']
        self.mid = [[sum(P[v][k] for v in r[:-1]) / (len(r) - 1) for k in range(3)] for r in rows]
        self.wide = [sum(math.dist(P[v], m) for v in r[:-1]) / (len(r) - 1) for r, m in zip(rows, self.mid)]
        self.long = sum(math.dist(a, b) for a, b in zip(self.mid, self.mid[1:]))
        self.closed = math.dist(P[rows[0][0]], P[rows[0][-1]]) < 1e-3 * (1 + self.wide[0])
        self.sides, self.kept, self.weight = len(rows[0]) - 1, list(range(len(rows))), 0.1 + shown

    def tris(self):
        return 2 * self.sides * (len(self.kept) - 1)

    def next(self):
        """The cheapest cut: (what it moves for each triangle saved, the change)."""
        best = None
        if self.closed and self.sides > self.least[0]:
            r = sum(self.wide) / len(self.wide)
            move = r * (math.cos(math.pi / self.sides) - math.cos(math.pi / (self.sides - 1)))
            best = (move * self.long / (2 * (len(self.kept) - 1)), ('side', None))
        if len(self.kept) > self.least[1]:
            for a, b, c in zip(self.kept, self.kept[1:], self.kept[2:]):
                span = math.dist(self.mid[a], self.mid[c]) or 1e-6
                f = min(1, math.dist(self.mid[a], self.mid[b]) / span)
                off = math.dist(self.mid[b], [self.mid[a][k] + (self.mid[c][k] - self.mid[a][k]) * f for k in range(3)])
                off += abs(self.wide[b] - self.wide[a] - (self.wide[c] - self.wide[a]) * f)
                cost = off * span / (2 * self.sides)
                if best is None or cost < best[0]:
                    best = (cost, ('row', b))
        return best and (best[0] * self.weight, best[1])

    def apply(self, change):
        if change[0] == 'side':
            self.sides -= 1
        else:
            self.kept.remove(change[1])

    def build(self):
        """The branch's triangles, new vertices added to its wood for a changed number of sides."""
        p, full = self.p, len(self.rows[0]) - 1
        if self.closed and len(self.kept) < len(self.rows):
            # The bark may turn back at a ring: run it on along the branch, so a ring gone stretches nothing.
            uv = p['uv']
            steps = [uv[b[0]][1] - uv[a[0]][1] for a, b in zip(self.rows, self.rows[1:])]
            way, at = (-1 if next((s for s in steps if s), 1) < 0 else 1), uv[self.rows[0][0]][1]
            for row, step in zip(self.rows[1:], steps):
                at += way * abs(step)
                for v in row:
                    uv[v] = [uv[v][0], at]
        if self.sides == full:
            rows = [self.rows[r] for r in self.kept]
        else:
            # As wide on average as it was: fewer sides stand a little farther out.
            mean = lambda n: n * math.sin(math.pi / n)
            grow = mean(full) / mean(self.sides)
            rows = []
            for r in self.kept:
                old, m, row = self.rows[r], self.mid[r], []
                for j in range(self.sides + 1):
                    at = j * full / self.sides
                    i = min(full - 1, int(at))
                    f = at - i
                    mix = lambda key: [a + (b - a) * f for a, b in zip(p[key][old[i]], p[key][old[i + 1]])]
                    pt = mix('position')
                    # Back out to the round the old ring lay on, then to the new one.
                    out = [math.dist(p['position'][old[i + e]], m) for e in (0, 1)]
                    want, have = out[0] + (out[1] - out[0]) * f, math.dist(pt, m) or 1e-9
                    pt = [m[k] + (pt[k] - m[k]) * grow * want / have for k in range(3)]
                    nm = mix('normal')
                    ln = math.sqrt(sum(x * x for x in nm)) or 1
                    p['position'].append(pt)
                    p['normal'].append([x / ln for x in nm])
                    p['uv'].append(mix('uv'))
                    row.append(len(p['position']) - 1)
                rows.append(row)
        return stitch(rows, self.way)


def stitch(rows, way):
    out = []
    for r, s in zip(rows, rows[1:]):
        for a, c, b, d in zip(r, r[1:], s, s[1:]):
            out += [(a, b, c), (c, b, d)] if way == 0 else [(a, c, b), (c, d, b)]
    return out


def whole(path):
    """`read` for every node: a dressed tree's decorations, a second mesh, join its first."""
    doc, prims = read(path)
    for i, node in enumerate(doc['nodes'][1:], 1):
        doc['nodes'][0], doc['meshes'][0], first = node, doc['meshes'][node['mesh']], (doc['nodes'][0], doc['meshes'][0])
        flat = path + f'.{i}.tmp'
        json.dump(doc, open(flat, 'w'))
        prims += read(flat)[1]
        os.remove(flat)
        doc['nodes'][0], doc['meshes'][0] = first
    del doc['nodes'][1:], doc['meshes'][1:]
    doc['scenes'][doc.get('scene', 0)]['nodes'] = [0]
    return doc, prims


def spread(cards, keep, prims):
    """The `keep` cards that show most, every height of the crown losing about its share of the rest
    and the top, whose small cards show little but make its tip, losing less."""
    high = lambda q: sum(prims[q['prim']]['position'][v][1] for v in {v for t in q['tris'] for v in t}) / 4
    up = sorted(range(len(cards)), key=lambda i: (-high(cards[i]), i))
    drop, out = len(cards) - keep, set()
    if drop <= 0:
        return cards
    size = math.ceil(len(cards) / BANDS)
    bands = [up[k:k + size] for k in range(0, len(up), size)]
    most = [min(1, drop / len(cards) * (TOP if k == 0 else 1.15)) for k in range(len(bands))]
    shares = [sorted(b, key=lambda i: (cards[i]['seen'], i)) for b in bands]
    scale = drop / (sum(len(b) * m for b, m in zip(shares, most)) or 1)
    for b, m in zip(shares, most):
        out.update(b[:int(len(b) * m * min(1, scale))])
    # What the rounding leaves, or gives, lies in the lower bands.
    for i in sorted((i for b in shares[1:] or shares for i in b), key=lambda i: (cards[i]['seen'], i)):
        if len(out) >= drop:
            break
        out.add(i)
    return [q for i, q in enumerate(cards) if i not in out]


def thin(path, cut):
    doc, prims = whole(path)
    if MARK in doc['asset'].get('generator', ''):
        return None
    before = sum(len(p['index']) for p in prims) // 3
    want = round(before * (1 - cut))
    folder = os.path.dirname(path)
    lo = [min(v[k] for p in prims for v in p['position']) for k in range(3)]
    hi = [max(v[k] for p in prims for v in p['position']) for k in range(3)]
    pics, parts = {}, []
    for pi, p in enumerate(prims):
        m = doc['materials'][p['material']]
        alpha, lim = None, 0
        if m.get('alphaMode', 'OPAQUE') != 'OPAQUE':
            image = doc['images'][doc['textures'][m['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]['uri']
            alpha = pics.setdefault(image, None) or alpha_of(os.path.join(folder, image))
            pics[image], lim = alpha, 255 * m.get('alphaCutoff', 0.5)
        for tris in pieces(p):
            parts.append({'prim': pi, 'tris': tris, 'alpha': alpha, 'lim': lim, 'name': m.get('name', '')})
    views = [View(v, lo, hi) for v in VIEWS]
    sheets = lambda ps: [(i, prims[q['prim']]['position'], prims[q['prim']]['uv'], q['tris'], q['alpha'], q['lim'])
                         for i, q in enumerate(ps)]
    seen, shows = [0] * len(parts), 0
    for v in views:
        for k in v.draw(sheets(parts)):
            if k >= 0:
                seen[k] += 1
                shows += parts[k]['alpha'] is not None
    cards, tubes, still = [], [], 0
    for i, q in enumerate(parts):
        q['seen'] = seen[i]
        g = grid(q['tris'])
        if q['alpha'] is not None and len(q['tris']) == 2:
            cards.append(q)
        elif g and (len(g[0]) > 2 or len(g[0][0]) > 4):
            P = prims[q['prim']]['position']
            area = sum(math.dist(P[t[0]], P[t[1]]) * math.dist(P[t[0]], P[t[2]]) for t in q['tris'])
            share = min(1.0, seen[i] * views[0].cell ** 2 / len(views) / (area / 6 + 1e-9))
            foot = min(P[v][1] for v in g[0][0] + g[0][-1]) < lo[1] + 0.05 * (hi[1] - lo[1])
            thick = len(g[0][0]) - 1 >= 6 and foot
            least = (LEAST['trunk'] if thick else LEAST.get(q['name'].rstrip('0123456789').split('Glass')[0] or 'Glass', (3, 2))) if q['alpha'] is None else (99, 3)
            q['tube'] = Tube(prims[q['prim']], *g, least, share)
            tubes.append(q)
        else:
            still += len(q['tris'])
    # The wood's own share first, cheapest first; then the cards; then what is still owed.
    shape = lambda: sum(q['tube'].tris() for q in tubes)

    def trim(goal):
        import heapq
        heap = [(n[0], i, n[1]) for i, q in enumerate(tubes) for n in [q['tube'].next()] if n]
        heapq.heapify(heap)
        total = shape()
        while heap and total > goal:
            _, i, change = heapq.heappop(heap)
            t = tubes[i]['tube']
            total -= t.tris()
            t.apply(change)
            total += t.tris()
            n = t.next()
            if n:
                heapq.heappush(heap, (n[0], i, n[1]))
        return total

    trim(shape() * (1 - cut))
    # The thinnest branches a crown hides go too where the wood still owes.
    gone = set()
    if cards:
        twigs = [q for q in parts if q['alpha'] is None and q['name'] == 'Bark']
        size_of = lambda q: q['tube'].tris() if 'tube' in q else len(q['tris'])
        owed = sum(map(size_of, twigs)) - (1 - cut) * sum(len(q['tris']) for q in twigs)
        for q in sorted(twigs, key=lambda q: q['seen']):
            if owed <= 0 or len(q['tris']) > 32:
                continue
            gone.add(id(q))
            owed -= size_of(q)
    rest = sum((q['tube'].tris() if 'tube' in q else len(q['tris'])) for q in parts
               if id(q) not in gone and not (q['alpha'] is not None and len(q['tris']) == 2))
    keep = max(math.ceil(len(cards) * (1 - CARDS)), min(len(cards), (want - rest) // 2))
    kept = spread(cards, keep, prims)
    grow = 1.0
    if cards and keep < len(cards):
        solid = [q for q in parts if q['alpha'] is not None and len(q['tris']) != 2]
        few = views[::3]
        cover = lambda ps: sum(k >= 0 for v in few for k in v.draw(sheets(ps)))
        goal = cover(cards + solid)
        base = {}
        for q in kept:
            P = prims[q['prim']]['position']
            vs = sorted({v for t in q['tris'] for v in t})
            base[id(q)] = (P, vs, [P[v] for v in vs], [sum(P[v][k] for v in vs) / len(vs) for k in range(3)])

        def size(g):
            for P, vs, was, c in base.values():
                for v, x in zip(vs, was):
                    P[v] = [c[k] + (x[k] - c[k]) * g for k in range(3)]
        a, b = 1.0, GROW
        for _ in range(5):
            grow = (a + b) / 2
            size(grow)
            if cover(kept + solid) < goal:
                a = grow
            else:
                b = grow
    kept = {id(q) for q in kept}
    out = []
    for pi, p in enumerate(prims):
        tris = []
        for q in parts:
            if q['prim'] != pi or id(q) in gone:
                continue
            if 'tube' in q:
                tris += q['tube'].build()
            elif not (q['alpha'] is not None and len(q['tris']) == 2) or id(q) in kept:
                tris += q['tris']
        if tris:
            out.append(compact(p, tris))
    slim_trees.MARK, was = MARK, slim_trees.MARK
    try:
        write(path, doc, out)
    finally:
        slim_trees.MARK = was
    return before, sum(len(p['index']) for p in out) // 3, grow


def job(a):
    return a[1], a[2], thin(os.path.join(a[0], 'trees', f'{a[1]}_lod{a[2]}.gltf'), a[3])


def main():
    args, cut = sys.argv[2:], CUT
    if '--cut' in args:
        i = args.index('--cut')
        cut = float(args[i + 1])
        del args[i:i + 2]
    ids = args or [model(t) for t in TREES]
    todo = [(sys.argv[1], i, lod, cut) for lod in range(4) for i in ids
            if os.path.exists(os.path.join(sys.argv[1], 'trees', f'{i}_lod{lod}.gltf'))]
    done = {}
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 4) // 2)) as pool:
        for i, lod, r in pool.map(job, todo):
            done.setdefault(i, []).append(r)
    for i in ids:
        rs = [r for r in done.get(i, []) if r]
        print(f'{i}: ' + (', '.join(f'{a} to {b} (x{g:.2f})' for a, b, g in rs) or 'already thinned'))


if __name__ == '__main__':
    main()
