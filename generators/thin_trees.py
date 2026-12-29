#!/usr/bin/env python3
# Draws every tree with about a third fewer triangles and the same look, after slim_trees.py. At each
# level it finds what shows least from all round, then redraws the branches from fewer rings and sides
# where that moves them least, leaves out the leaf cards that show least and hide no wood, and grows the
# cards kept until the crown covers what it did. Leaf strips and fronds are redrawn from fewer rows. A
# branch that ended in an open cut is drawn in to a point, and a round tree's leaf card that cut through a
# limb, which then seemed sawn off along a straight line, is moved to its side. The cards that show least are
# set as sprigs on its limbs where, from under the tree, they go in behind the leaves.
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
# Each band's thirds from the trunk out, and their shares: seen from under the tree, the inner cards cover the wood.
RINGS = (1.0, 1.1, 0.9)
# What a cell of wood hidden counts for beside a cell shown, the rounds that trade a card for one that hides
# more, and the share of the cards a round trades at most.
HIDES, ROUNDS, TRADE = 2, 4, 0.1
# A tip set on a trunk or fork that others grow from near its end, in end widths.
TIP = 2.0
# Trees whose branches ran flat above the leaves hung from them, and how far each branch leans down, by its reach.
LEAN = {'0x020012FC': 0.175}
# The wood a card may not cut through, as shares of the card's half height and of the tree's height, and the
# farthest it moves, in half heights.
LIMB, STOUT, ASIDE = 0.03, 0.003, 1.0
# Where a player stands under a crown to find where its limbs go in behind the leaves: (share of the crown's
# reach, bearing); the share of the cards set there as sprigs, and how far apart those stand, in half heights.
UNDER = [(r, a + 15 * n) for n, r in enumerate((0.2, 0.45, 0.8)) for a in range(0, 360, 45)]
EYE, SPRIGS, APART = 1.7, 0.12, 0.6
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

    def draw(self, sheets, under=None):
        """Each cell's nearest sheet: `sheets` is (key, positions, uvs, triangles, alpha or None, limit).
        `under`, a list, takes the sheet behind it."""
        near, who = [-1e9] * (self.nu * self.nw), [-1] * (self.nu * self.nw)
        deep = [-1e9] * (self.nu * self.nw)
        if under is not None:
            under[:] = who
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
                        front = z > near[base + px]
                        if not front and (under is None or z <= deep[base + px]):
                            continue
                        if alpha is not None:
                            tu = (iu + s * (ju - iu) + t * (ku - iu)) % 1.0
                            tv = (iv + s * (jv - iv) + t * (kv - iv)) % 1.0
                            if alpha[min(ALPHA - 1, int(tv * ALPHA)) * ALPHA + min(ALPHA - 1, int(tu * ALPHA))] < lim:
                                continue
                        if not front:
                            if who[base + px] != key:
                                deep[base + px], under[base + px] = z, key
                            continue
                        if under is not None and who[base + px] != key:
                            deep[base + px], under[base + px] = near[base + px], who[base + px]
                        near[base + px], who[base + px] = z, key
        return who


class Eye(View):
    """The crown as a player under it sees it, looking up past the trunk."""

    def __init__(self, spot, lo, hi):
        out, b = spot[0] * max(hi[0], -lo[0], hi[2], -lo[2]), math.radians(spot[1])
        self.at = (out * math.sin(b), lo[1] + EYE, out * math.cos(b))
        way = [-self.at[0], 0.45 * (hi[1] - lo[1]), -self.at[2]]
        size = math.hypot(*way)
        f = [x / size for x in way]
        side = math.hypot(f[0], f[2])
        self.right = (-f[2] / side, 0.0, f[0] / side)
        r = self.right
        self.top = (r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0])
        self.ahead, self.u, self.w, self.n = f, (1, 0, 0), (0, 1, 0), (0, 0, 1)
        self.u0 = self.w0 = -1.5
        self.nu = self.nw = 2 * CELLS
        self.cell = 3 / self.nu

    def seen(self, p):
        d = [p[k] - self.at[k] for k in range(3)]
        z = self.dot(d, self.ahead)
        return (self.dot(d, self.right) / z, self.dot(d, self.top) / z, -1 / z) if z > 0.3 else None

    def draw(self, sheets, under=None):
        flat, moved = {}, []
        for key, pos, uv, tris, alpha, lim in sheets:
            to = flat.setdefault(id(pos), {})
            for t in tris:
                for v in t:
                    if v not in to:
                        to[v] = self.seen(pos[v])
            moved.append((key, to, uv, [t for t in tris if all(to[v] for v in t)], alpha, lim))
        return super().draw(moved, under)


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
        self.tip, self.last = None, 0

    def end(self, others):
        """Closes a branch's open cut: 'point' draws its last ring in, 'cap' sets a tip on it where another
        branch grows from its last stretch; none where another carries it on."""
        e, w = self.mid[-1], self.wide[-1]
        if not self.closed or self.wide[0] < w or w < 0.005:
            return
        way = lambda a, b: [(b[k] - a[k]) / (math.dist(a, b) or 1e-9) for k in range(3)]
        on = way(self.mid[-2], e)
        for o in others:
            if o is self or not o.closed:
                continue
            foot = o.mid[0]
            along = sum(a * b for a, b in zip(on, way(foot, o.mid[1])))
            if math.dist(foot, e) < 0.3 * w and o.wide[0] > 0.8 * w and along > 0.7:
                return
            for i, (a, b) in enumerate(zip(self.mid, self.mid[1:])):
                span = math.dist(a, b) or 1e-9
                f = min(1, max(0, sum((foot[k] - a[k]) * (b[k] - a[k]) for k in range(3)) / span ** 2))
                if math.dist(foot, [a[k] + (b[k] - a[k]) * f for k in range(3)]) < self.wide[i] and i + f > self.last:
                    self.last = i + f
        self.tip = 'cap' if self.last > self.kept[-2] else 'point'
        if self.tip == 'point':
            self.wide[-1] = 0.0

    def tris(self):
        return 2 * self.sides * (len(self.kept) - 1) + self.sides * {None: 0, 'point': -1, 'cap': 1}[self.tip]

    def next(self):
        """The cheapest cut: (what it moves for each triangle saved, the change)."""
        best = None
        if self.closed and self.sides > self.least[0]:
            r = sum(self.wide) / len(self.wide)
            move = r * (math.cos(math.pi / self.sides) - math.cos(math.pi / (self.sides - 1)))
            best = (move * self.long / (2 * (len(self.kept) - 1)), ('side', None))
        if len(self.kept) > self.least[1]:
            for a, b, c in zip(self.kept, self.kept[1:], self.kept[2:]):
                if self.tip == 'point' and c == self.kept[-1] and self.last > a:
                    continue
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
        if self.tip == 'point':
            for v in rows[-1]:
                p['position'][v] = list(self.mid[-1])
        elif self.tip == 'cap':
            a, b, w = self.mid[self.kept[-2]], self.mid[-1], self.wide[-1]
            span = math.dist(a, b) or 1e-9
            on = (p['uv'][rows[-1][0]][1] - p['uv'][rows[-2][0]][1]) / span * TIP * w
            row = []
            for v in rows[-1]:
                p['position'].append([b[k] + (b[k] - a[k]) / span * TIP * w for k in range(3)])
                p['normal'].append(list(p['normal'][v]))
                p['uv'].append([p['uv'][v][0], p['uv'][v][1] + on])
                row.append(len(p['position']) - 1)
            rows.append(row)
        out = stitch(rows, self.way)
        if self.tip:
            # The last row is one point: the second triangle of each of its quads has no width.
            ring = 2 * (len(rows[-1]) - 1)
            out = out[:-ring] + out[-ring::2]
        return out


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
    """The `keep` cards that show and cover most, every height of the crown and every third of it from the
    trunk out losing about its share of the rest, and the top, whose small cards show little but make its
    tip, losing less."""
    high = lambda q: sum(prims[q['prim']]['position'][v][1] for v in {v for t in q['tris'] for v in t}) / 4
    def out_from(q):
        vs = {v for t in q['tris'] for v in t}
        P = prims[q['prim']]['position']
        return math.hypot(*(sum(P[v][k] for v in vs) / len(vs) for k in (0, 2)))

    up = sorted(range(len(cards)), key=lambda i: (-high(cards[i]), i))
    drop, out = len(cards) - keep, set()
    if drop <= 0:
        return cards
    size = math.ceil(len(cards) / BANDS)
    bands, most = [], []
    for k in range(0, len(up), size):
        band = sorted(up[k:k + size], key=lambda i: (out_from(cards[i]), i))
        third = math.ceil(len(band) / len(RINGS))
        for n, m in enumerate(RINGS):
            if band[n * third:(n + 1) * third]:
                bands.append(band[n * third:(n + 1) * third])
                most.append(min(1, drop / len(cards) * (TOP if k == 0 else 1.15 * m)))
    shares = [sorted(b, key=lambda i: (cards[i]['worth'], i)) for b in bands]
    scale = drop / (sum(len(b) * m for b, m in zip(shares, most)) or 1)
    for b, m in zip(shares, most):
        out.update(b[:int(len(b) * m * min(1, scale))])
    # What the rounding leaves, or gives, lies in the lower bands.
    for i in sorted((i for b in shares[len(RINGS):] or shares for i in b), key=lambda i: (cards[i]['worth'], i)):
        if len(out) >= drop:
            break
        out.add(i)
    for n, b in enumerate(bands):
        for i in b:
            cards[i]['band'] = n
    return [q for i, q in enumerate(cards) if i not in out]


def cover_wood(parts, cards, kept, views, first, sheets):
    """Trades kept cards for left-out ones where the wood shows that a card hid."""
    kept, at = {id(q) for q in kept}, {id(q): i for i, q in enumerate(parts)}
    wood = [q['alpha'] is None for q in parts]
    for _ in range(ROUNDS):
        bare, worth, under = {}, {}, []
        now = [(i, *rest) for i, *rest in sheets(parts) if parts[i]['alpha'] is None or 'band' not in parts[i] or id(parts[i]) in kept]
        for v, was in zip(views, first):
            who = v.draw(now, under)
            for a, b, c in zip(was, who, under):
                if b >= 0:
                    if wood[b]:
                        if a >= 0 and not wood[a]:
                            bare[a] = bare.get(a, 0) + 1
                    else:
                        worth[b] = worth.get(b, 0) + 1 + (HIDES if c >= 0 and wood[c] else 0)
        spare = {}
        for q in cards:
            if id(q) in kept:
                spare.setdefault(q['band'], []).append((worth.get(at[id(q)], 0), at[id(q)]))
        for b in spare.values():
            b.sort(reverse=True)
        traded = 0
        for i, n in sorted(bare.items(), key=lambda x: (-x[1], x[0])):
            q = parts[i]
            b = spare.get(q.get('band'))
            if traded >= TRADE * len(kept):
                break
            if id(q) in kept or q.get('cuts') or not b or b[-1][0] >= (1 + HIDES) * n:
                continue
            kept.discard(id(parts[b.pop()[1]]))
            kept.add(id(q))
            traded += 1
        if not traded:
            break
    return [q for q in cards if id(q) in kept]


def crossing(card, limbs):
    """The first limb a card cuts through and the least move that clears it: (None or a vector)."""
    c, axes, half = card
    n = [axes[0][1] * axes[1][2] - axes[0][2] * axes[1][1], axes[0][2] * axes[1][0] - axes[0][0] * axes[1][2],
         axes[0][0] * axes[1][1] - axes[0][1] * axes[1][0]]
    reach = math.hypot(*half)
    for a, b, ra, rb in limbs:
        if max(ra, rb) < LIMB * half[1] or any(min(a[k], b[k]) - c[k] > reach + ra or c[k] - max(a[k], b[k]) > reach + ra for k in range(3)):
            continue
        # The limb's axis in the card's own frame, clipped to its sheet.
        A, B = ([sum((q[k] - c[k]) * x[k] for k in range(3)) for x in (*axes, n)] for q in (a, b))
        f0, f1 = 0.0, 1.0
        for k in (0, 1):
            d = B[k] - A[k]
            for edge, way in ((-0.95 * half[k], 1), (0.95 * half[k], -1)):
                p, q = way * d, way * (A[k] - edge)
                if abs(p) < 1e-9:
                    if q < 0:
                        f1 = -1.0
                elif p > 0:
                    f0 = max(f0, -q / p)
                else:
                    f1 = min(f1, q / -p)
        if f0 >= f1:
            continue
        ends = [A[2] + (B[2] - A[2]) * f for f in (f0, f1)]
        thick = max(ra + (rb - ra) * f for f in (f0, f1))
        if thick < LIMB * half[1] or min(ends) > thick * 0.9 or max(ends) < -thick * 0.9:
            continue
        moves = [(max(ends) + thick, n), (min(ends) - thick, n)]
        for k in (0, 1):
            along = [A[k] + (B[k] - A[k]) * f for f in (f0, f1)]
            moves += [(max(along) + 0.95 * half[k] + thick, axes[k]), (min(along) - 0.95 * half[k] - thick, axes[k])]
        by, way = min(moves, key=lambda m: abs(m[0]))
        return [by * way[k] for k in range(3)]
    return None


def clear(parts, prims):
    """Moves the leaf cards that cut through a limb to its side; the cards cut and those that still are."""
    wood = []
    for q in parts:
        g = grid(q['tris']) if q['alpha'] is None and q['name'] == 'Bark' else None
        if g:
            t = Tube(prims[q['prim']], *g, (3, 2), 0)
            if t.closed:
                wood.append(t)
    if len(wood) > 3:
        for t in wood:
            t.end(wood)
    stout = STOUT * max(v[1] for p in prims for v in p['position'])
    limbs = [(t.mid[i], t.mid[i + 1], t.wide[i], t.wide[i + 1]) for t in wood for i in range(len(t.mid) - 1)
             if t.wide[i] > stout]
    cut = stuck = 0
    for q in parts:
        if q['alpha'] is None or q['name'] != 'Leaves' or len(q['tris']) != 2:
            continue
        P, vs = prims[q['prim']]['position'], sorted({v for t in q['tris'] for v in t})
        a, b, c = (P[v] for v in q['tris'][0])
        sides = sorted(([y[k] - x[k] for k in range(3)] for x, y in ((a, b), (b, c), (c, a))), key=lambda e: math.hypot(*e))[:2]
        half = [math.hypot(*e) / 2 for e in sides]
        if len(vs) != 4 or min(half) < 1e-6:
            continue
        axes = [[x / (2 * h) for x in e] for e, h in zip(sides, half)]
        was = mid = [sum(P[v][k] for v in vs) / 4 for k in range(3)]
        for _ in range(4):
            move = crossing((mid, axes, half), limbs)
            if move is None:
                break
            mid = [mid[k] + move[k] for k in range(3)]
        by = [mid[k] - was[k] for k in range(3)]
        if by == [0, 0, 0]:
            continue
        cut += 1
        if move is not None or math.hypot(*by) > ASIDE * half[1]:
            stuck += 1
            q['cuts'] = True
            continue
        for v in vs:
            P[v] = [P[v][k] + by[k] for k in range(3)]
    return cut, stuck


def sprigs(kept, tubes, parts, prims, views, sheets):
    """Sets the cards that show least on the limbs as sprigs where, from under the tree, a limb goes in behind
    the leaves, so it doesn't stop short at their edge; how many."""
    # The card's picture stands on its twig: its foot goes on the limb.
    def frame(q):
        p, vs = prims[q['prim']], sorted({v for t in q['tris'] for v in t})
        P, U = p['position'], p['uv']
        us, ts = [U[v][0] for v in vs], [U[v][1] for v in vs]
        if len(vs) != 4 or max(us) - min(us) < 0.5 or max(ts) - min(ts) < 0.5:
            return None
        return p, vs, max(math.dist(P[a], P[b]) for a in vs for b in vs) / 2 / math.sqrt(2), min(us), max(us), min(ts), max(ts)

    leaf = [q for q in kept if q['name'] == 'Leaves' and frame(q)]
    if not leaf:
        return 0
    half = sorted(frame(q)[2] for q in leaf)[len(leaf) // 2]
    middle = lambda q: [sum(prims[q['prim']]['position'][v][k] for v in {v for t in q['tris'] for v in t}) / 4 for k in range(3)]
    floor = sorted(middle(q)[1] for q in leaf)[len(leaf) // 20]
    ids = {id(q) for q in kept}
    now = [x for x in sheets(parts) if parts[x[0]]['alpha'] is None or len(parts[x[0]]['tris']) != 2 or id(parts[x[0]]) in ids]
    at, spots = {id(q): i for i, q in enumerate(parts)}, []
    wood = {i for i, q in enumerate(parts) if q['alpha'] is None}
    whos = [(v, v.draw(now)) for v in views]
    for n, q in enumerate(tubes):
        t, found = q['tube'], []
        if q['alpha'] is not None or q['name'] != 'Bark' or not t.closed or t.long < half or math.hypot(
                *(t.mid[-1][k] - t.mid[0][k] for k in (0, 2))) < 0.3 * t.long:
            continue
        line, step = [], half / 8
        for i, (a, b) in enumerate(zip(t.mid, t.mid[1:])):
            many = max(1, int(math.dist(a, b) / step))
            line += [([a[k] + (b[k] - a[k]) * j / many for k in range(3)], t.wide[i] + (t.wide[i + 1] - t.wide[i]) * j / many,
                      [(b[k] - a[k]) / (math.dist(a, b) or 1e-9) for k in range(3)]) for j in range(many)]
        for v, who in whos:
            see = []
            for pt, _, _ in line:
                x, y, _ = v.seen(pt) or (9, 9, 0)
                x, y = int((x - v.u0) / v.cell), int((y - v.w0) / v.cell)
                see.append(who[y * v.nu + x] in wood if 0 <= x < v.nu and 0 <= y < v.nw else None)
            # A limb is bare near its foot and below the crown.
            for j in range(max(4, int(0.4 * len(see))), len(see) - 4):
                if line[j][0][1] < floor:
                    continue
                if None not in see[j - 4:j + 4] and sum(see[j - 4:j]) >= 3 and sum(see[j:j + 4]) <= 1 and see[j - 1] and not see[j]:
                    found.append(j)
        spots += [(sum(abs(j - o) <= 2 for o in found), n, j, line[j]) for j in set(found)]
    chosen = []
    for s in sorted(spots, key=lambda s: (-s[0] * s[3][1], s[1], s[2])):
        if all(math.dist(s[3][0], c[3][0]) > APART * half for c in chosen):
            chosen.append(s)
    spare = sorted((q for q in leaf if q.get('band', 0) >= len(RINGS)), key=lambda q: (q['worth'], at[id(q)]))
    chosen = chosen[:min(int(SPRIGS * len(kept)), len(spare))]
    givers = spare[:len(chosen)]
    rest = [(middle(q), q) for q in leaf if not any(q is g for g in givers)]
    unit = lambda a: [x / (math.hypot(*a) or 1e-9) for x in a]
    for n, ((_, _, _, (pt, w, on)), q) in enumerate(zip(chosen, givers)):
        p, vs, h, u0, u1, t0, t1 = frame(q)
        side = unit([on[2], 0, -on[0]])
        # Along the limb, a little down and to either side by turns, and facing the ground.
        up = unit([on[k] + (0.45 if n % 2 else -0.45) * side[k] - (0.35 if k == 1 else 0) for k in range(3)])
        face = unit([-up[1] * up[k] + (1 if k == 1 else 0) + 0.25 * side[k] * (-1) ** (n // 2) for k in range(3)])
        face = unit([face[k] - sum(a * b for a, b in zip(face, up)) * up[k] for k in range(3)])
        right = [up[1] * face[2] - up[2] * face[1], up[2] * face[0] - up[0] * face[2], up[0] * face[1] - up[1] * face[0]]
        foot = [pt[k] - on[k] * 0.6 * h - (1.1 * w if k == 1 else 0) for k in range(3)]
        like = min(rest, key=lambda r: math.dist(r[0], foot))[1]
        shade = [0, 0, 0]
        for v in {v for t in like['tris'] for v in t}:
            shade = [a + b for a, b in zip(shade, prims[like['prim']]['normal'][v])]
        for v in vs:
            a, b = (p['uv'][v][0] - u0) / (u1 - u0) - 0.5, (t1 - p['uv'][v][1]) / (t1 - t0)
            p['position'][v] = [foot[k] + 2 * h * (a * right[k] + b * up[k]) for k in range(3)]
            p['normal'][v] = unit(shade)
    return len(chosen)


def lean(prims, bark, by):
    """Leans the branches of a tree standing at the origin down into their leaves; the trunk stays."""
    for p in prims:
        if p['material'] not in bark:
            continue
        for tris in pieces(p):
            vs, P = {v for t in tris for v in t}, p['position']
            if max(math.hypot(P[v][0], P[v][2]) for v in vs) > 1.5 * min(1, max(P[v][1] for v in vs)):
                for v in vs:
                    P[v] = [P[v][0], P[v][1] - by * math.hypot(P[v][0], P[v][2]), P[v][2]]


def thin(path, cut):
    doc, prims = whole(path)
    if MARK in doc['asset'].get('generator', ''):
        return None
    leans = LEAN.get(os.path.basename(path).split('_')[0])
    if leans:
        lean(prims, {i for i, m in enumerate(doc['materials']) if m.get('name') == 'Bark'}, leans)
    before = sum(len(p['index']) for p in prims) // 3
    want = math.floor(before * (1 - cut))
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
    if not any('Conifer' in image for image in pics):
        clear(parts, prims)
    views = [View(v, lo, hi) for v in VIEWS]
    sheets = lambda ps: [(i, prims[q['prim']]['position'], prims[q['prim']]['uv'], q['tris'], q['alpha'], q['lim'])
                         for i, q in enumerate(ps)]
    seen, hides, first, under = [0] * len(parts), [0] * len(parts), [], []
    for v in views:
        first.append(v.draw(sheets(parts), under))
        for k, b in zip(first[-1], under):
            if k >= 0:
                seen[k] += 1
                hides[k] += b >= 0 and parts[b]['alpha'] is None
    cards, tubes, still = [], [], 0
    for i, q in enumerate(parts):
        q['seen'], q['worth'] = seen[i], 0 if q.get('cuts') else seen[i] + HIDES * hides[i]
        g = grid(q['tris'])
        if q['alpha'] is not None and len(q['tris']) == 2:
            cards.append(q)
        elif g and (len(g[0]) > 2 or len(g[0][0]) > 4 or q['alpha'] is None and q['name'] == 'Bark'):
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
    # A palm's trunk ends under its fronds, and what isn't bark is whole as it is.
    wood = [q['tube'] for q in tubes if q['alpha'] is None and q['name'] == 'Bark']
    if len(wood) > 3:
        for t in wood:
            t.end(wood)
    ended = len(wood) > 3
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
        # A branch the twig left out carried on ends in a cut of its own.
        left = [q['tube'] for q in tubes if q['alpha'] is None and q['name'] == 'Bark' and id(q) not in gone]
        for t in left if ended and gone else []:
            if t.tip is None:
                t.end(left)
    rest = sum((q['tube'].tris() if 'tube' in q else len(q['tris'])) for q in parts
               if id(q) not in gone and not (q['alpha'] is not None and len(q['tris']) == 2))
    keep = max(math.ceil(len(cards) * (1 - CARDS)), min(len(cards), (want - rest) // 2))
    kept = spread(cards, keep, prims)
    if 0 < keep < len(cards):
        kept = cover_wood(parts, cards, kept, views, first, sheets)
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
    if ended and not any('Conifer' in image for image in pics):
        sprigs(kept, [q for q in tubes if id(q) not in gone], parts, prims, [Eye(v, lo, hi) for v in UNDER], sheets)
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
