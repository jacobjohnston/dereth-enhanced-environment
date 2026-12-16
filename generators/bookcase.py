# The wooden bookcase (setup 0x02000183) built anew for the Town Network alone, as a [[variant.local]]: retail's
# outer box kept to the centimetre (the game still stops you at it), its three shelves open through to the other side,
# and every book standing, leaning or lying where the game's picture paints one, as a solid book with a rounded
# spine, covers and a page block. The book places are the measurements shelves.py took; the shapes and every
# picture (spines, covers, pages, stained wood, iron) are drawn from code, so no retail vertex or pixel is kept.
# contents_light and book's light form are the books aged_furniture.py draws everywhere else, in its bookcase with a
# closed back.
# Needs Python with numpy, and ImageMagick (`magick`).
# bookcase.py <pack folder>
import os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
from shelves import shelf_books

TOOL = 'bookcase.py'
OUT = 'bookcase'
ID = '0x02000183'
BLOCKS = ['0x0007']

# Retail's box in the setup's resting frame: the front at y 0.02, the back at 0.415, the foot 9 cm below the origin.
X0, X1, YF, YB, Z0, Z1 = -0.825, 0.824, 0.02, 0.415, -0.09, 1.91
W, H = X1 - X0, Z1 - Z0


# How far the iron plates stand off the wood, and the gap between books that touch: faces closer than this flicker.
PROUD, GAP = 0.006, 0.0015


def px(f):
    return X0 + f * W


def pz(f):
    return Z1 - f * H


# --- Pictures ---------------------------------------------------------------------------------

# Leather of each book: its colour, its bands' metal and whether it carries a label.
# Where a column's fore-edge begins, in parts of its lower half.
EDGE_AT = 0.85
LEATHER = ['#25356c', '#4a2c66', '#2d4a30', '#6a2020', '#5a3a20', '#9a7a4a', '#221d20', '#1f4f55',
           '#8a4a5a', '#1c2448', '#4a4a22', '#5a2848', '#c8b890', '#7a3a1c', '#3a4248', '#4a1416']
COLS = len(LEATHER)


def books(rng):
    """The book atlas: one column a book's look, its spine above (bands, a label, gilt marks), its cover below
    (grained leather, a gilt rule round its edge) and at the foot its fore-edge (aged, browned, sprinkled red or
    gilt), the sheets running down the column."""
    n = 1024
    a = np.zeros((n, n, 3), np.float32); Hh = np.zeros((n, n), np.float32)
    rough = np.zeros((n, n), np.float32); metal = np.zeros((n, n), np.float32); ao = np.ones((n, n), np.float32)
    cw, half = n // COLS, n // 2
    grain = F.noise(rng, (n, n), 1.2, 30, 300)
    blot = F.noise(rng, (n, n), 2.6, 2, 24)
    gold = F.hexc('#c9a24a')
    for c, hexv in enumerate(LEATHER):
        r = np.random.default_rng(700 + c)
        base = F.hexc(hexv) * 0.62
        xs = slice(c * cw, (c + 1) * cw)
        u = (np.arange(cw) + 0.5) / cw
        for top, ys in ((True, slice(0, half)), (False, slice(half, n))):
            v = (np.arange(half) + 0.5) / half
            if not top:
                v = v / EDGE_AT
            V, U = np.meshgrid(v, u, indexing='ij')
            g, b = grain[ys, xs], blot[ys, xs]
            col = base * (1 + 0.06 * g[..., None] + 0.1 * b[..., None])
            # Rubbed paler at the corners and edges where hands take it.
            edge = np.minimum(np.minimum(U, 1 - U), np.minimum(V, 1 - V))
            wear = np.clip(1 - edge / 0.06, 0, 1) * (0.5 + 0.5 * np.clip(g, 0, 1))
            col = col + (col * 1.5 + 0.05 - col) * 0.25 * wear[..., None]
            h = 0.5 + 0.02 * g
            ro = 0.55 + 0.1 * b
            mt = np.zeros_like(h)
            if top:
                # The spine: rounded across, raised bands, a label between the upper bands, gilt marks.
                h = h + 0.35 * np.sqrt(np.clip(1 - (2 * U - 1) ** 2, 0, 1))
                count = r.integers(2, 6)
                marks = np.sort(r.uniform(0.08, 0.92, count)) if r.random() < 0.3 else np.linspace(0.12, 0.88, count)
                on = np.zeros_like(h, bool)
                for m in marks:
                    on |= np.abs(V - m) < 0.008 + 0.004 * r.random()
                if r.random() < 0.6:
                    lab = r.uniform(0.18, 0.3)
                    lab_col = F.hexc(['#6a1414', '#141414', '#2a3a20', '#c8b890'][r.integers(4)])
                    inl = (V > lab) & (V < lab + 0.12) & (U > 0.14) & (U < 0.86)
                    col = np.where(inl[..., None], lab_col * (1 + 0.05 * g[..., None]), col)
                    rule = inl & ((np.abs(V - lab) < 0.006) | (np.abs(V - lab - 0.12) < 0.006))
                    on |= rule
                    # Lettering too small to read: short gilt strokes in two rows.
                    for row in (lab + 0.04, lab + 0.08):
                        strokes = (np.abs(V - row) < 0.007) & (np.sin(U * r.uniform(30, 55) + r.uniform(0, 6)) > 0.3) & (U > 0.22) & (U < 0.78)
                        on |= strokes
                col = np.where(on[..., None], gold * (0.85 + 0.15 * g[..., None]), col)
                h = np.where(on, h + 0.15, h)
                ro = np.where(on, 0.35, ro); mt = np.where(on, 0.9, mt)
            else:
                # The cover: a gilt rule a little in from its edges.
                rule = (np.abs(edge - 0.07) < 0.006) & (r.random() < 0.7)
                col = np.where(rule[..., None], gold * 0.9, col)
                h = np.where(rule, h - 0.1, h)
                ro = np.where(rule, 0.4, ro); mt = np.where(rule, 0.85, mt)
            a[ys, xs], Hh[ys, xs], rough[ys, xs], metal[ys, xs] = np.clip(col, 0, 1), h, ro, mt
        # The fore-edge.
        ys = slice(half + int(half * EDGE_AT), n)
        rows = ys.stop - ys.start
        U = np.broadcast_to(u, (rows, cw))
        sheets = np.sin(U * np.pi * 2 * r.uniform(14, 22) + F.noise(r, (rows, cw), 2.0, 1, 4) * 0.8)
        style = c % 4
        paper = F.hexc(['#8f8265', '#6e5c42', '#8a7a5c', '#8f8265'][style])
        col = paper * (1 - 0.07 * np.clip(sheets, 0, 1)[..., None]) * (0.9 + 0.1 * np.clip(grain[ys, xs], -1, 1)[..., None])
        mt = np.zeros((rows, cw), np.float32); ro = np.full((rows, cw), 0.85, np.float32)
        if style == 2:
            speck = F.noise(r, (rows, cw), 0.2, 8, 32) > 1.2
            col = np.where(speck[..., None], F.hexc('#6a1c14'), col * F.hexc('#c08070'))
        if style == 3:
            col = F.hexc('#a8843a') * (0.9 + 0.08 * sheets[..., None])
            mt[:] = 0.85; ro[:] = 0.4
        a[ys, xs], Hh[ys, xs], rough[ys, xs], metal[ys, xs] = np.clip(col, 0, 1), 0.5 + 0.05 * sheets, ro, mt
    return dict(repeat=None, depth=0.0015, albedo=a, H=Hh, rough=rough, metal=metal, ao=ao)


def pages(rng):
    """A page block's edge: cream sheets in fine rows, browned towards the outside."""
    n = 256
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    sheet = F.noise(rng, (n, n), 1.0, 60, 128)
    rows = np.sin(y * np.pi * 2 * 48 + 0.6 * F.noise(rng, (n, n), 2.0, 1, 6))
    col = F.hexc('#968866') * (1 - 0.06 * np.clip(rows, 0, 1)[..., None] + 0.03 * sheet[..., None])
    brown = F.smooth(F.noise(rng, (n, n), 2.6, 1, 6) * 0.5 + 0.1)
    col = col + (F.hexc('#9a8058') - col) * 0.35 * brown[..., None]
    H = 0.5 + 0.2 * rows
    return dict(repeat=None, depth=0.0006, albedo=col, H=H, rough=0.85 + 0 * H, metal=0 * H, ao=1 - 0.1 * np.clip(-rows, 0, 1))


def stained(rng):
    """Dark stained wood, its grain running along u: fine lines across it that wander slowly along it, darker
    late wood, pores in short dashes and a soft cloud of stain."""
    n, repeat = 512, 1.0
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    wander = F.noise(rng, (n, n), 3.0, 1, 4) * 0.012 + F.noise(rng, (n, n), 2.0, 2, 10) * 0.002
    across = (y + wander) % 1.0
    line = rng.standard_normal(4096).cumsum()
    line = np.interp(np.linspace(0, 1, 4096), np.linspace(0, 1, 4096), line - np.linspace(line[0], line[-1], 4096))
    rings = np.sin(np.interp(across, np.linspace(0, 1, 4096), line) * 0.9 + across * 2 * np.pi * 70)
    late = F.smooth((rings - 0.55) / 0.45)
    pores = (F.noise(rng, (n, n), 0.3, 60, 256) > 1.9) & (np.abs(F.noise(rng, (n, n), 1.0, 2, 30)) < 0.6)
    cloud = F.smooth(F.noise(rng, (n, n), 2.8, 1, 4) * 0.35 + 0.5)
    col = F.hexc('#3f2615') * (1 - 0.4 * late[..., None]) * (0.85 + 0.3 * cloud[..., None])
    col = np.where(pores[..., None], col * 0.6, col)
    H = 0.5 - 0.15 * late - 0.2 * pores
    return dict(repeat=repeat, depth=0.0008, albedo=np.clip(col, 0, 1), H=H, wood=True, rough=0.58 + 0.1 * late, metal=0 * H,
                ao=np.ones_like(H))


def turned(m):
    """A picture with its grain turned to run along v."""
    return {k: (np.ascontiguousarray(np.swapaxes(v, 0, 1)) if isinstance(v, np.ndarray) else v) for k, v in m.items()}


PICTURES = {'books': books, 'pages': pages, 'wood': stained, 'woodv': lambda rng: turned(stained(rng)),
            'iron': F.iron}
MATERIALS = {
    'books': dict(picture='books', repeat=None),
    'pages': dict(picture='pages', repeat=None),
    'wood': dict(picture='wood', repeat=1.0),
    'woodv': dict(picture='woodv', repeat=1.0),
    'iron': dict(picture='iron', repeat=0.8),
}


# --- Shapes -----------------------------------------------------------------------------------

def carcass(mesh):
    """The frame: stiles with their grain upright, rails and shelf boards with it across, a back panel, iron corner
    plates and bolts along the rails, as the picture paints them."""
    s0, s1 = px(0.13), px(0.87)
    # Nothing under the foot is drawn: it stands on the floor.
    mesh.box('woodv', X0, s0, YF, YB, Z0, Z1, skip=('-z',))
    mesh.box('woodv', s1, X1, YF, YB, Z0, Z1, skip=('-z',))
    rails = [(pz(0.065), Z1), (pz(0.375), pz(0.31)), (pz(0.685), pz(0.62)), (Z0, pz(0.925))]
    for z0, z1 in rails:
        mesh.box('wood', s0, s1, YF, YB, z0, z1, skip=('-x', '+x') + (('-z',) if z0 == Z0 else ()))
    # Open through to the other side, so the frame is dressed alike on both: iron plates over the corners, front
    # or back and side, and bolts along the rails.
    # Each plate stands 6 mm off the wood it covers, and its inner edge ends inside the stile, so no face of it lies
    # in a face of the wood (two faces in one plane flicker).
    for face, y0, y1, n in ((YF, YF - PROUD, YF + 0.12, -1), (YB, YB - 0.12, YB + PROUD, 1)):
        for xa, xb, side in ((X0 - PROUD, s0 - PROUD, X0), (s1 + PROUD, X1 + PROUD, X1)):
            for za, zb in ((pz(0.065), Z1 + PROUD), (Z0, pz(0.93))):
                mesh.box('iron', xa, xb, y0, y1, za, zb, skip=('-y' if n > 0 else '+y',) + (('-z',) if za == Z0 else ()))
        for zf in (0.03, 0.343, 0.653, 0.963):
            for xf in (0.26, 0.51, 0.76):
                mesh.rivet('iron', (px(xf), face, pz(zf)), (0, n, 0), r=0.018)


def book(mesh, rng, look, origin, along, across, length, thick, depth, ends, light=False, covers=(True, True), mat='books'):
    """One book: its spine (rounded) to the front, covers on both sides and its page block behind the spine, the
    pages between the covers at the ends drawn (`ends`: 'top', or 'both' for one lying or leaning). `light`, the
    light form drawn everywhere: no fore-edge (only an open back shows it), a flat spine, the pages alone at the
    ends, and only the `covers` a neighbour does not hide. `mat` names its atlas of looks."""
    o, L, T, D = np.asarray(origin, float), np.asarray(along, float), np.asarray(across, float), np.array([0.0, 1.0, 0.0])
    p = lambda l, t, d: o + l * L + t * T + d * D
    u0, u1 = look / COLS, (look + 1) / COLS
    cover = 0.5 + 0.5 * EDGE_AT
    c = min(0.003, thick * 0.12)
    bulge = min(0.004, thick * 0.15)
    # The spine in two faces, raised along its middle.
    mid = lambda l: o + l * L + thick / 2 * T - bulge * D
    um = (u0 + u1) / 2
    if light:
        mesh.face(mat, [p(0, 0, 0), p(0, thick, 0), p(length, thick, 0), p(length, 0, 0)], -D, [(u0, 0.5), (u1, 0.5), (u1, 0), (u0, 0)])
    else:
        mesh.face(mat, [p(0, 0, 0), mid(0), mid(length), p(length, 0, 0)], -T - D, [(u0, 0.5), (um, 0.5), (um, 0), (u0, 0)])
        mesh.face(mat, [mid(0), p(0, thick, 0), p(length, thick, 0), mid(length)], T - D, [(um, 0.5), (u1, 0.5), (u1, 0), (um, 0)])
    # Covers.
    for (t, out), shown in zip(((0, -T), (thick, T)), covers):
        if not shown:
            continue
        mesh.face(mat, [p(0, t, 0), p(0, t, depth), p(length, t, depth), p(length, t, 0)], out,
                  [(u0, cover), (u1, cover), (u1, 0.5), (u0, 0.5)])
    # The fore-edge, seen through the open back: the column's foot, its sheets running along the book.
    e0 = 0.5 + 0.5 * EDGE_AT + 0.004
    if not light:
        mesh.face(mat, [p(c, c, depth), p(c, thick - c, depth), p(length - c, thick - c, depth), p(length - c, c, depth)], D,
                  [(u0, 1), (u1, 1), (u1, e0), (u0, e0)])
    for l, out in ((length, L), (0.0, -L)) if ends == 'both' else ((length, L),):
        # The covers' edges and the pages between them, flush (a few millimetres' recess no one sees in play).
        rim = [(u0, 0.5), (u0 + 0.002, 0.5), (u0 + 0.002, 0.49), (u0, 0.49)]
        if light:
            mesh.face('pages', [p(l, 0, 0), p(l, thick, 0), p(l, thick, depth), p(l, 0, depth)], out,
                      [(0, 0), (0, thick / 0.02), (depth / 0.2, thick / 0.02), (depth / 0.2, 0)])
            continue
        mesh.face(mat, [p(l, 0, 0), p(l, c, 0), p(l, c, depth), p(l, 0, depth)], out, rim)
        mesh.face(mat, [p(l, thick - c, 0), p(l, thick, 0), p(l, thick, depth), p(l, thick - c, depth)], out, rim)
        mesh.face('pages', [p(l, c, 0), p(l, thick - c, 0), p(l, thick - c, depth), p(l, c, depth)], out,
                  [(0, 0), (0, thick / 0.02), (depth / 0.2, thick / 0.02), (depth / 0.2, 0)])


def contents(mesh, rng):
    """The books, where the picture paints them: each upright on its shelf's floor, the tomes and books lying across
    the tops, and those leaning, each its own look."""
    floors = {0.305: pz(0.31), 0.607: pz(0.62), 0.915: pz(0.925)}
    looks = iter(rng.permutation(np.tile(np.arange(COLS), 8)))
    front = lambda: YF + 0.012 + rng.uniform(0, 0.022)
    deep = lambda: rng.uniform(0.17, 0.25)
    shelf_of = lambda yf: min(floors, key=lambda f: abs(f - yf) if f >= yf - 0.03 else 9)
    uprights = [(x0, x0 + w, top + h, top) for kind, x0, top, w, h, _ in (b for b in shelf_books() if b[0] == 'spine')]

    def resting(xa, xb, y):
        """The height a book lying from xa to xb (parts of the picture) at y rests at: the tallest upright under it."""
        floor = shelf_of(y)
        under = [pz(top) for x0, x1, f, top in uprights if shelf_of(f) == floor and x1 > xa and x0 < xb]
        return max(under, default=floors[floor])

    for kind, *rest in shelf_books():
        if kind == 'spine':
            x0, top, w, h, _ = rest
            floor = shelf_of(top + h)
            # Clear of each other and of the stiles at the shelf's ends.
            a_, b_ = max(px(x0) + GAP / 2, px(0.13) + 2 * GAP), min(px(x0 + w) - GAP / 2, px(0.87) - 2 * GAP)
            book(mesh, rng, next(looks), (a_, front(), floors[floor]), (0, 0, 1), (1, 0, 0),
                 (floor - top) * H, b_ - a_, deep(), 'top')
        elif kind == 'box':
            x0, y0, w, h, _ = rest
            # A tome lying flat, its spine to the front.
            book(mesh, rng, next(looks), (px(x0), front(), pz(y0 + h)), (1, 0, 0), (0, 0, 1), w * W, h * H, 0.26, 'both')
        else:
            (xa, ya), (xb, yb), w, _ = rest
            if abs(ya - yb) < 1e-6:
                # Lying across the books below it.
                thick = max(w * H, 0.02)
                x0, x1 = min(xa, xb), max(xa, xb)
                book(mesh, rng, next(looks), (px(x0), front(), resting(x0, x1, ya) + 0.003), (1, 0, 0), (0, 0, 1),
                     abs(xb - xa) * W, thick, deep(), 'both')
            else:
                # Leaning: from its foot on the shelf to its top against its neighbour.
                (fx, fy), (tx, ty) = ((xa, ya), (xb, yb)) if ya > yb else ((xb, yb), (xa, ya))
                floor = floors[shelf_of(fy)]
                foot, head = np.array([px(fx), floor]), np.array([px(tx), pz(ty)])
                run = head - foot
                length = float(np.linalg.norm(run)) * 1.04
                Lx, Lz = run / np.linalg.norm(run)
                along, across = (Lx, 0, Lz), (Lz, 0, -Lx)
                thick = max(w * W, 0.024)
                # The lower corner of the cover facing the floor stands on it.
                o = np.array([foot[0], 0, foot[1]]) - (thick / 2) * np.array(across)
                lift = -min(0.0, o[2] - floor, o[2] + thick * across[2] - floor)
                book(mesh, rng, next(looks), (o[0], front(), o[2] + lift), along, across, length, thick, deep(), 'both')


def contents_light(mesh, rng):
    """contents' books in the light form drawn everywhere (see book)."""
    floors = {0.305: pz(0.31), 0.607: pz(0.62), 0.915: pz(0.925)}
    looks = iter(rng.permutation(np.tile(np.arange(COLS), 8)))
    front = lambda: YF + 0.012 + rng.uniform(0, 0.022)
    deep = lambda: rng.uniform(0.17, 0.25)
    shelf_of = lambda yf: min(floors, key=lambda f: abs(f - yf) if f >= yf - 0.03 else 9)
    uprights = [(x0, x0 + w, top + h, top) for kind, x0, top, w, h, _ in (b for b in shelf_books() if b[0] == 'spine')]

    def resting(xa, xb, y):
        """The height a book lying from xa to xb (parts of the picture) at y rests at: the tallest upright under it."""
        floor = shelf_of(y)
        under = [pz(top) for x0, x1, f, top in uprights if shelf_of(f) == floor and x1 > xa and x0 < xb]
        return max(under, default=floors[floor])

    # The upright books first, every one on one front and back line: where each stands, and which covers its
    # neighbours hide (one within a centimetre and as tall: the slit between is dark either way).
    stood = []
    for kind, *rest in shelf_books():
        if kind == 'spine':
            x0, top, w, h, _ = rest
            floor = shelf_of(top + h)
            # Clear of each other and of the stiles at the shelf's ends.
            a_, b_ = max(px(x0) + GAP / 2, px(0.13) + 2 * GAP), min(px(x0 + w) - GAP / 2, px(0.87) - 2 * GAP)
            y = YF + 0.022
            stood.append(dict(look=next(looks), a=a_, b=b_, y=y, floor=floors[floor], tall=(floor - top) * H,
                              deep=YF + 0.28 - y))
    for s_ in stood:
        hides = lambda n: (n is not s_ and n['floor'] == s_['floor'] and n['tall'] >= s_['tall'] - 0.002 and n['y'] <= s_['y'] + 0.001)
        left = any(hides(n) and 0 <= s_['a'] - n['b'] < 0.01 for n in stood)
        right = any(hides(n) and 0 <= n['a'] - s_['b'] < 0.01 for n in stood)
        book(mesh, rng, s_['look'], (s_['a'], s_['y'], s_['floor']), (0, 0, 1), (1, 0, 0), s_['tall'], s_['b'] - s_['a'],
             s_['deep'], 'top', True, (not left, not right))
    for kind, *rest in shelf_books():
        if kind == 'spine':
            continue
        elif kind == 'box':
            x0, y0, w, h, _ = rest
            # A tome lying flat, its spine to the front.
            book(mesh, rng, next(looks), (px(x0), front(), pz(y0 + h)), (1, 0, 0), (0, 0, 1), w * W, h * H, 0.26, 'both', True)
        else:
            (xa, ya), (xb, yb), w, _ = rest
            if abs(ya - yb) < 1e-6:
                # Lying across the books below it.
                thick = max(w * H, 0.02)
                x0, x1 = min(xa, xb), max(xa, xb)
                book(mesh, rng, next(looks), (px(x0), front(), resting(x0, x1, ya) + 0.003), (1, 0, 0), (0, 0, 1),
                     abs(xb - xa) * W, thick, deep(), 'both', True)
            else:
                # Leaning: from its foot on the shelf to its top against its neighbour.
                (fx, fy), (tx, ty) = ((xa, ya), (xb, yb)) if ya > yb else ((xb, yb), (xa, ya))
                floor = floors[shelf_of(fy)]
                foot, head = np.array([px(fx), floor]), np.array([px(tx), pz(ty)])
                run = head - foot
                length = float(np.linalg.norm(run)) * 1.04
                Lx, Lz = run / np.linalg.norm(run)
                along, across = (Lx, 0, Lz), (Lz, 0, -Lx)
                thick = max(w * W, 0.024)
                # The lower corner of the cover facing the floor stands on it.
                o = np.array([foot[0], 0, foot[1]]) - (thick / 2) * np.array(across)
                lift = -min(0.0, o[2] - floor, o[2] + thick * across[2] - floor)
                book(mesh, rng, next(looks), (o[0], front(), o[2] + lift), along, across, length, thick, deep(), 'both', True)


def build():
    mesh = F.Mesh()
    rng = np.random.default_rng(183)
    carcass(mesh)
    contents(mesh, rng)
    return mesh


# --- The manifest -------------------------------------------------------------------------------

def manifest(pack):
    """The bookcase's [[variant.local]] at the manifest's end, replacing this script's earlier one; a kind
    variants.py leaves where it is."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    t = re.sub(r'\[\[variant\.local\]\]\nid = "' + ID + r'"\n.*?(?=\n\[\[(?!variant\.local\.lod)|\Z)', '', t, flags=re.S)
    blocks = ', '.join(f'"{b}"' for b in BLOCKS)
    t = t.rstrip('\n') + f'''

[[variant.local]]
id = "{ID}"
blocks = [{blocks}]
author = "Generated by bookcase.py"
tool = "bookcase.py"
license = "CC0-1.0"

[[variant.local.lod]]
file = "{OUT}/{ID}.gltf"
'''
    open(path, 'w').write(t)


if __name__ == '__main__':
    pack = sys.argv[1]
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    F.TOOL, F.OUT, F.MATERIALS = TOOL, OUT, MATERIALS
    for k, (name, paint) in enumerate(PICTURES.items()):
        F.save(pack, name, paint(np.random.default_rng(1830 + k)))
    print(ID, 'bookcase', F.write_gltf(os.path.join(pack, OUT, f'{ID}.gltf'), build()), 'triangles')
    manifest(pack)
