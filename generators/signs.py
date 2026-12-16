# The Town Network's name signs (setups 0x02001979-0x020019A2 and 0x020019E5-0x020019F2) made anew as
# [[variant.local]] models for landblock 0x0007 alone: a tarnished silver plate in a moulded frame with corner
# bosses and the place's name in raised letters, coloured by the hub's wing; the hub's own four signs carry the
# world map's town glyph too. Retail's sign size and place are kept; the plate stands 6 cm off the wall so it
# clears the doorway arches (arches.py). The letters are cut from Cinzel's outlines (fonts/, SIL Open Font
# License); every shape and picture is drawn from code, so no retail vertex or pixel is kept.
# Needs Python with numpy, shapely, fontTools, uharfbuzz and triangle, and ImageMagick (`magick`).
# signs.py <pack folder> [--only 0x020019F0,...]
import json, math, os, re, sys
import numpy as np
import shapely
from shapely.geometry import Polygon, MultiPolygon
from shapely.geometry.polygon import orient
import triangle
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quantise  # noqa: E402
import lean_pictures  # noqa: E402
import forges as F

TOOL = 'signs.py'
OUT = 'signs'
BLOCKS = ['0x0007']
# Each arm of the hub colours its signs' letters (a glTF colour factor, linear): Aluvian north green, Gharu'ndim
# west yellow, Sho east blue; the Annex south and anything not listed keep silver letters.
TINTS = {'aluvian': (0.18, 0.9, 0.24), 'gharundim': (0.74, 0.5, 0.06), 'sho': (0.14, 0.42, 1.0)}
AREAS = {
    'aluvian': '0x0200197A 0x0200197B 0x0200199B 0x0200199C 0x0200199D 0x0200199E 0x0200199F 0x020019A0 0x020019A1 '
               '0x020019A2 0x020019E9 0x020019EF',
    'gharundim': '0x0200197C 0x0200197D 0x0200197E 0x0200197F 0x02001980 0x02001981 0x02001982 0x02001983 0x02001984 '
                 '0x02001985 0x020019F2',
    'sho': '0x02001979 0x02001988 0x02001989 0x0200198A 0x0200198B 0x0200198C 0x0200198D 0x0200198E 0x0200198F '
           '0x02001990 0x0200199A 0x020019E6 0x020019EE',
}
AREA_OF = {id: area for area, ids in AREAS.items() for id in ids.split()}
# The hub's four signs carry the world map's town glyph for their wing above the name (Pyreal's map.rs TownStyle).
EMBLEMS = {'0x020019EF': 'aluvian', '0x020019F2': 'gharundim', '0x020019EE': 'sho', '0x020019F0': 'settlement'}
# The lettering: Cinzel, set bold, and the most metres per font unit, so short names don't grow huge.
FONT = os.path.join(HERE, 'fonts', 'Cinzel-var.ttf')
WEIGHT, NOMINAL = 700, 0.0002
SQUEEZE = 0.78         # the narrowest a long name's letters are set, as a share of their width

# Each sign's setup and the name it carries (the game's own names for the places).
SIGNS = {
    '0x02001979': 'Yanshi', '0x0200197A': 'Stonehold', '0x0200197B': 'Plateau Village', '0x0200197C': 'Yaraq',
    '0x0200197D': 'Samsur', '0x0200197E': 'Al-Arqas', '0x0200197F': "Qalaba'r", '0x02001980': 'Khayyaban',
    '0x02001981': 'Xarabydun', '0x02001982': 'Uziz', '0x02001983': 'Zaikhal', '0x02001984': 'Tufa',
    '0x02001985': 'Al-Jalima', '0x02001986': 'Marketplace', '0x02001987': 'Facility Hub', '0x02001988': 'Shoushi',
    '0x02001989': 'Tou-Tou', '0x0200198A': 'Mayoi', '0x0200198B': 'Nanto', '0x0200198C': 'Lin',
    '0x0200198D': 'Baishi', '0x0200198E': 'Hebian-to', '0x0200198F': 'Kara', '0x02001990': 'Sawato',
    '0x02001991': 'Sanamar', '0x02001992': 'Bluespire', '0x02001993': 'Redspire', '0x02001994': 'Greenspire',
    '0x02001995': 'Westwatch', '0x02001996': 'Ahurenga', '0x02001997': 'Linvak Tukal', '0x02001998': 'Neydisa',
    '0x02001999': 'Eastwatch', '0x0200199A': 'Kryst', '0x0200199B': 'Holtburg', '0x0200199C': 'Arwic',
    '0x0200199D': 'Cragstone', '0x0200199E': 'Rithwic', '0x0200199F': 'Lytelthorpe', '0x020019A0': 'Eastham',
    '0x020019A1': 'Glenden Wood', '0x020019A2': 'Dryreach', '0x020019E5': 'Timaru', '0x020019E6': 'Freehold',
    '0x020019E7': "Oolatonga's Refuge", '0x020019E8': "Danby's Outpost", '0x020019E9': 'Fort Tethana',
    '0x020019EA': 'Fiun Outpost', '0x020019EB': 'Silyun', '0x020019EE': 'Sho', '0x020019EF': 'Aluvian',
    '0x020019F0': 'Annex', '0x020019F2': "Gharu'ndim",
}

# Retail's sign in its setup's frame: x across, z up from its foot, the face toward +y; the wall 11 cm behind.
X0, X1, Z0, Z1 = -0.528, 0.595, 0.0, 0.79
# The plate's back and its field's face; the doorway arches stand 5 cm off the wall (y -0.06 here).
YB, YF = -0.045, -0.035
WALL = -0.112
FW = 0.06              # the frame's width
BEAD = (0.010, 0.0035)  # the bead's inset inside the frame and its radius
BOSS = (0.017, 0.007)  # corner boss radius and height
# Letters: side height, the further height of their tops, and how far outlines may stray when simplified.
LW, LB, TOL = 0.0045, 0.0030, 0.0008
ROUND = 0.9            # how far a letter's edge normals lean out, so a flat top shades as a rounded stroke
FIT = (0.90, 0.44)     # the most the name's ink may cover, metres across and up
BOLD = 0.0004          # how much the letters are thickened, so thin strokes stand as metal


# --- Pictures ---------------------------------------------------------------------------------

def silver(rng):
    """Old silver for the frame: bright where hands and cloths reach the high places, tarnished brown-black
    in the hollows, with patches gone dull and grey."""
    m = F.hammered(rng, 512, 0.5, 10, F.hexc('#b9b8b2'), F.hexc('#56534c'), 1.0, 0.3, -0.5)
    m = F.tarnish(rng, m, '#231d16', 0.85)
    patch = F.smooth(F.noise(rng, m['H'].shape, 2.2, 1, 12) * 0.6 + 0.1)[..., None]
    m['albedo'] = m['albedo'] + (F.hexc('#6d6a62') - m['albedo']) * 0.35 * patch
    m['rough'] = np.clip(m['rough'] + 0.15 * patch[..., 0], 0, 1)
    return m


def plate(rng):
    """The field: silver plate tarnished dark grey, mottled, a little brighter where it was wiped."""
    m = F.hammered(rng, 512, 0.6, 6, F.hexc('#5d5b56'), F.hexc('#34312c'), 1.0, 0.42, -0.6)
    m['H'] = 0.5 + 0.12 * (m['H'] - 0.5)
    m['depth'] = 0.0008
    mottle = F.smooth(F.noise(rng, m['H'].shape, 2.8, 1, 6) * 0.35 + 0.4)[..., None]
    m['albedo'] = m['albedo'] * (0.62 + 0.12 * (1 - mottle)) + F.hexc('#2b241b') * 0.12 * mottle
    m['rough'] = np.clip(m['rough'] + 0.08 * mottle[..., 0], 0, 1)
    return m


def polished(rng):
    """The letters, bead and bosses: the same silver rubbed brighter, as raised work is, tarnish left in patches."""
    m = F.hammered(rng, 512, 0.3, 14, F.hexc('#cfcdc6'), F.hexc('#77736a'), 1.0, 0.24, -0.6)
    m['H'] = 0.5 + 0.2 * (m['H'] - 0.5)
    m = F.tarnish(rng, m, '#3a3128', 0.4)
    return m


def bright(rng):
    """The letters: the polished silver paler and less tarnished, so a wing's colour on them stays bright."""
    m = F.hammered(rng, 512, 0.3, 14, F.hexc('#ecebe6'), F.hexc('#a29e94'), 1.0, 0.22, -0.6)
    m['H'] = 0.5 + 0.2 * (m['H'] - 0.5)
    return F.tarnish(rng, m, '#5a5046', 0.25)


PICTURES = {'silver': silver, 'plate': plate, 'polished': polished, 'bright': bright}
# The letters are a material of their own, so a wing can colour them alone, drawn with the bright pictures.
PICTURE_OF = {'letters': 'bright'}


def save(pack, name, m):
    out = os.path.join(pack, OUT)
    F.OUT = OUT
    F.save(pack, name, m)
    return out


# --- Shapes -----------------------------------------------------------------------------------

class Mesh:
    """Indexed triangles by material: positions (setup frame, z up), normals, picture coordinates."""
    def __init__(self):
        self.parts = {}

    def add(self, mat, p, n, uv, tris):
        part = self.parts.setdefault(mat, ([], [], [], [], [0]))
        base = part[4][0]
        part[0].append(np.asarray(p, np.float64)); part[1].append(np.asarray(n, np.float64))
        part[2].append(np.asarray(uv, np.float64)); part[3].append(np.asarray(tris, np.int64) + base)
        part[4][0] += len(p)

    def triangles(self):
        return sum(sum(len(t) for t in part[3]) for part in self.parts.values())


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def moulding(mesh, mat, rect, profile, repeat):
    """A mitred moulding round rectangle `rect` (x0, x1, z0, z1): `profile` runs from its inner edge outward as
    (inset from rect, height over the field, hard) points; a hard point breaks the shading there."""
    x0, x1, z0, z1 = rect
    d = np.array([p[0] for p in profile]); h = np.array([p[1] for p in profile])
    # Profile normals in (outward, up), averaged at soft points.
    seg = np.stack([-(np.diff(d)), np.diff(h)], 1)
    sn = unit(np.stack([-seg[:, 1], seg[:, 0]], 1))
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(seg, axis=1))])
    sides = [  # outward direction (x, z), corner a, corner b as functions of inset
        ((0, -1), lambda k: (x0 + k, z0 + k), lambda k: (x1 - k, z0 + k)),
        ((1, 0), lambda k: (x1 - k, z0 + k), lambda k: (x1 - k, z1 - k)),
        ((0, 1), lambda k: (x1 - k, z1 - k), lambda k: (x0 + k, z1 - k)),
        ((-1, 0), lambda k: (x0 + k, z1 - k), lambda k: (x0 + k, z0 + k)),
    ]
    for out, ca, cb in sides:
        P, N, UV, T = [], [], [], []
        for i in range(len(seg)):
            for j, (k, hh) in enumerate(((d[i], h[i]), (d[i + 1], h[i + 1]))):
                q = i + j
                if profile[q][2] or q in (0, len(d) - 1):
                    nv = sn[i]
                else:
                    nv = unit(sn[q - 1] + sn[q])
                for c in (ca, cb):
                    x, z = c(k)
                    P.append((x, YF + hh, z))
                    N.append((out[0] * nv[0], nv[1], out[1] * nv[0]))
                    along = x if out[1] else z
                    UV.append((along / repeat, arc[q] / repeat))
            b = 4 * i
            T += [(b, b + 1, b + 3), (b, b + 3, b + 2)]
        mesh.add(mat, P, N, UV, T)


def frame_profile():
    """The frame from the field out: a fillet, a cove, an ogee to the crest, a round and a fall to the plate's edge."""
    pts = [(0.000, 0.000, True), (0.000, 0.004, True), (0.006, 0.006, False), (0.014, 0.010, False),
           (0.022, 0.018, False), (0.031, 0.021, False), (0.041, 0.016, False), (0.052, 0.012, False),
           (0.060, 0.007, True), (0.060, -(YF - YB), True)]
    return [(FW - w, h, hard) for w, h, hard in pts]


def bead_profile():
    inset, r = BEAD
    c = FW + inset
    return [(c + r * math.cos(a), r * math.sin(a), k in (0, 4)) for k, a in enumerate(np.linspace(0, math.pi, 5))]


def boss(mesh, mat, x, z, y, r, h, sides=6):
    """A low domed boss: two rings and a crown point."""
    P, N, UV, T = [], [], [], []
    rings = [(r, 0.0), (r * 0.72, h * 0.75)]
    for rr, hh in rings:
        for k in range(sides):
            a = 2 * math.pi * k / sides
            P.append((x + rr * math.cos(a), y + hh, z + rr * math.sin(a)))
            nr = 0.75 if hh == 0 else 0.45
            N.append(unit(np.array([nr * math.cos(a), 1 - nr, nr * math.sin(a)])))
            UV.append((P[-1][0] / 0.3, P[-1][2] / 0.3))
    P.append((x, y + h, z)); N.append((0, 1, 0)); UV.append((x / 0.3, z / 0.3))
    for k in range(sides):
        a, b = k, (k + 1) % sides
        T += [(a, b + sides, b), (a, a + sides, b + sides), (a + sides, 2 * sides, b + sides)]
    mesh.add(mat, P, N, UV, T)


def post(mesh, mat, x, z, r=0.008, sides=4):
    """A standoff from the wall to the plate's back."""
    P, N, UV, T = [], [], [], []
    for k in range(sides):
        a = 2 * math.pi * (k + 0.5) / sides
        for y in (WALL, YB):
            P.append((x + r * math.cos(a), y, z + r * math.sin(a))); N.append((math.cos(a), 0, math.sin(a)))
            UV.append((k / sides, y / 0.3))
    for k in range(sides):
        a, b = 2 * k, 2 * ((k + 1) % sides)
        T += [(a, b + 1, b), (a, a + 1, b + 1)]
    mesh.add(mat, P, N, UV, T)


# --- Lettering --------------------------------------------------------------------------------

class FlatPen(BasePen):
    """Glyph contours as polylines, curves cut into steps of about `step` font units."""
    def __init__(self, glyphs, step=18):
        super().__init__(glyphs)
        self.contours, self.cur, self.step = [], [], step

    def _moveTo(self, p):
        self.cur = [p]

    def _lineTo(self, p):
        self.cur.append(p)

    def _curve(self, pts, f):
        a = self.cur[-1]
        n = max(2, int(math.ceil(sum(math.dist(p, q) for p, q in zip([a] + pts[:-1], pts)) / self.step)))
        for t in np.linspace(0, 1, n + 1)[1:]:
            self.cur.append(f(t))

    def _qCurveToOne(self, p1, p2):
        p0 = self.cur[-1]
        self._curve([p1, p2], lambda t: tuple((1 - t) ** 2 * np.array(p0) + 2 * (1 - t) * t * np.array(p1) + t * t * np.array(p2)))

    def _curveToOne(self, p1, p2, p3):
        p0 = self.cur[-1]
        self._curve([p1, p2, p3], lambda t: tuple((1 - t) ** 3 * np.array(p0) + 3 * (1 - t) ** 2 * t * np.array(p1)
                                                   + 3 * (1 - t) * t * t * np.array(p2) + t ** 3 * np.array(p3)))

    def _closePath(self):
        if len(self.cur) >= 3:
            self.contours.append(self.cur)
        self.cur = []

    _endPath = _closePath


def glyph_shape(contours):
    """A glyph's filled shape: contours wound like its largest are solid, the others holes."""
    polys = [Polygon(c).buffer(0) for c in contours if len(c) >= 3]
    signed = [Polygon(c).area if Polygon(c).exterior.is_ccw else -Polygon(c).area for c in contours if len(c) >= 3]
    if not polys:
        return Polygon()
    lead = np.sign(signed[int(np.argmax(np.abs(signed)))])
    solid = shapely.unary_union([p for p, s in zip(polys, signed) if np.sign(s) == lead])
    holes = shapely.unary_union([p for p, s in zip(polys, signed) if np.sign(s) != lead])
    return solid.difference(holes)


_FONT = {}


def shaped(text):
    """The text's ink in font units, laid out by HarfBuzz with the face's kerning."""
    if not _FONT:
        tt = TTFont(FONT)
        font = hb.Font(hb.Face(hb.Blob.from_file_path(FONT)))
        if WEIGHT and 'fvar' in tt:
            from fontTools.varLib import instancer
            tt = instancer.instantiateVariableFont(tt, {'wght': WEIGHT})
            font.set_variations({'wght': WEIGHT})
        _FONT['tt'], _FONT['gs'], _FONT['hb'] = tt, tt.getGlyphSet(), font
    tt, gs, font = _FONT['tt'], _FONT['gs'], _FONT['hb']
    buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
    hb.shape(font, buf, {'kern': True, 'liga': True})
    x, parts = 0, []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        pen = FlatPen(gs)
        gs[tt.getGlyphName(info.codepoint)].draw(pen)
        g = glyph_shape(pen.contours)
        if not g.is_empty:
            parts.append(shapely.affinity.translate(g, x + pos.x_offset, pos.y_offset))
        x += pos.x_advance
    return shapely.unary_union(parts)


def lettering(name, cz=None, fit_box=None):
    """The name's ink in plate metres (x across, z up), centred on the field: no taller than NOMINAL allows, a long
    word narrowed down to SQUEEZE before it shrinks, and words on two lines where that sets them taller."""
    box = fit_box or FIT
    def fit(lines):
        inks = [shaped(t) for t in lines]
        gap = 0.0 if len(inks) == 1 else 0.55 * max(b.bounds[3] - b.bounds[1] for b in inks)
        placed, y = [], 0.0
        for ink in inks:
            minx, miny, maxx, maxy = ink.bounds
            placed.append(shapely.affinity.translate(ink, -(minx + maxx) / 2, y - maxy))
            y -= (maxy - miny) + gap
        ink = shapely.unary_union(placed)
        minx, miny, maxx, maxy = ink.bounds
        w, h = maxx - minx, maxy - miny
        sy = min(NOMINAL, box[1] / h)
        sx = max(min(sy, box[0] / w), SQUEEZE * sy)
        if w * sx > box[0]:
            sx = box[0] / w
            sy = sx / SQUEEZE
        return ink, sx, sy
    ink, sx, sy = fit([name])
    words = name.split(' ')
    if len(words) > 1:
        k = min(range(1, len(words)), key=lambda k: abs(len(' '.join(words[:k])) - len(' '.join(words[k:]))))
        two = fit([' '.join(words[:k]), ' '.join(words[k:])])
        if two[2] > sy:
            ink, sx, sy = two
    minx, miny, maxx, maxy = ink.bounds
    cx = (X0 + X1) / 2
    cz = (Z0 + Z1) / 2 if cz is None else cz
    # Seen from the front, the setup's +x is on the left: the name runs toward -x.
    ink = shapely.affinity.affine_transform(ink, [-sx, 0, 0, sy, cx + sx * (minx + maxx) / 2, cz - sy * (miny + maxy) / 2])
    ink = ink.buffer(BOLD, join_style='round', quad_segs=3).simplify(TOL, preserve_topology=True)
    return ink if isinstance(ink, MultiPolygon) else MultiPolygon([ink])


def emblem(style, cz, height):
    """The world map's glyph for a wing (Pyreal's map.rs TownStyle): its solid less its doorway, in the map's units
    (v down), set `height` metres tall at the middle of the plate across and `cz` up."""
    box = lambda x0, y0, x1, y1: shapely.box(x0, y0, x1, y1)
    disc = lambda x, y, r: shapely.Point(x, y).buffer(r, quad_segs=6)
    door = None
    if style == 'aluvian':
        solid = Polygon([(2.5, -0.35), (5.35, 2.5), (5.35, 3.05), (-0.35, 3.05), (-0.35, 2.5)]).union(box(1.0, 2.9, 4.0, 5.0))
        door = box(2.0, 3.0, 3.0, 5.1)
    elif style == 'gharundim':
        solid = shapely.unary_union([box(0.0, 1.2, 5.0, 4.0), box(1.2, 0.0, 3.8, 1.3), disc(1.2, 1.2, 1.2), disc(3.8, 1.2, 1.2)])
        door = box(2.0, 2.5, 3.0, 4.1).union(disc(2.5, 2.5, 0.5))
    elif style == 'sho':
        solid = Polygon([(-0.35, -0.1), (5.35, -0.1), (4.55, 1.05), (0.45, 1.05)]).union(box(1.0, 0.9, 4.0, 4.0))
        door = box(2.0, 2.0, 3.0, 4.1)
    else:
        solid = box(0.0, 1.0, 3.0, 3.0).union(box(1.0, 0.0, 2.0, 1.05))
    if door is not None:
        solid = solid.difference(door)
    minx, miny, maxx, maxy = solid.bounds
    k = height / (maxy - miny)
    # Mirrored across as the letters are, and turned up the right way (the map's v runs down).
    ink = shapely.affinity.affine_transform(solid, [-k, 0, 0, -k, (X0 + X1) / 2 + k * (minx + maxx) / 2, cz + k * (miny + maxy) / 2])
    ink = ink.buffer(0).simplify(TOL, preserve_topology=True)
    return ink if isinstance(ink, MultiPolygon) else MultiPolygon([ink])


def letters(mesh, mat, ink):
    """Raised letters: upright sides and a flat top LW + LB proud, the top's edges shaded as if rounded over."""
    rep = 0.3
    for poly in ink.geoms:
        poly = orient(poly, 1.0)
        if poly.area < 2e-7:
            continue
        rings = [np.array(poly.exterior.coords[:-1])] + [np.array(r.coords[:-1]) for r in poly.interiors]
        # Sides.
        for ring in rings:
            m = len(ring)
            if m < 3:
                continue
            nxt = np.roll(ring, -1, 0)
            d = nxt - ring
            sn = unit(np.stack([d[:, 1], -d[:, 0]], 1))
            prev = np.roll(sn, 1, 0)
            vn = np.where((np.sum(prev * sn, 1) > 0.5)[:, None], unit(prev + sn), sn)
            vn2 = np.where((np.sum(sn * np.roll(sn, -1, 0), 1) > 0.5)[:, None], np.roll(vn, -1, 0), sn)
            P, N, UV, T = [], [], [], []
            for i in range(m):
                a, b = ring[i], nxt[i]
                for (pt, nv) in ((a, vn[i]), (b, vn2[i])):
                    for hh in (-0.0005, LW + LB):
                        P.append((pt[0], YF + hh, pt[1])); N.append((nv[0], 0, nv[1]))
                        UV.append((pt[0] / rep, hh / rep))
                k = 4 * i
                T += [(k, k + 3, k + 2), (k, k + 1, k + 3)]
            mesh.add(mat, P, N, UV, T)
        # Top: flat at the letter's full height, its edge normals leaning out so each stroke shades rounded.
        vs, segs, holes, ns = [], [], [], []
        for ring in rings:
            if len(ring) < 3:
                continue
            d = np.roll(ring, -1, 0) - ring
            sn = unit(np.stack([d[:, 1], -d[:, 0]], 1))
            vn = unit(np.roll(sn, 1, 0) + sn)
            s0 = len(vs)
            vs.extend(ring.tolist()); ns.extend(vn.tolist())
            segs.extend([(s0 + i, s0 + (i + 1) % len(ring)) for i in range(len(ring))])
        for r in poly.interiors:
            holes.append(Polygon(r).representative_point().coords[0])
        tri = {'vertices': np.array(vs), 'segments': np.array(segs)}
        if holes:
            tri['holes'] = np.array(holes)
        t = triangle.triangulate(tri, 'pQ')
        V, TT = t['vertices'], t['triangles']
        out = np.zeros((len(V), 2)); out[:len(ns)] = ns
        P = np.stack([V[:, 0], np.full(len(V), YF + LW + LB), V[:, 1]], 1)
        a, b, c = P[TT[:, 0]], P[TT[:, 1]], P[TT[:, 2]]
        flip = np.cross(b - a, c - a)[:, 1] < 0
        TT[flip] = TT[flip][:, [0, 2, 1]]
        N = unit(np.stack([ROUND * out[:, 0], np.ones(len(V)), ROUND * out[:, 1]], 1))
        mesh.add(mat, P, N, V / rep, TT)


def build(name, id=None):
    mesh = Mesh()
    outer = (X0, X1, Z0, Z1)
    moulding(mesh, 'silver', outer, frame_profile(), 0.4)
    moulding(mesh, 'polished', outer, bead_profile(), 0.3)
    # The field inside the frame.
    fx0, fx1, fz0, fz1 = X0 + FW, X1 - FW, Z0 + FW, Z1 - FW
    mesh.add('plate', [(fx0, YF, fz0), (fx1, YF, fz0), (fx1, YF, fz1), (fx0, YF, fz1)], [(0, 1, 0)] * 4,
             [(fx0 / 0.6, fz0 / 0.6), (fx1 / 0.6, fz0 / 0.6), (fx1 / 0.6, fz1 / 0.6), (fx0 / 0.6, fz1 / 0.6)],
             [(0, 2, 1), (0, 3, 2)])
    for x in (X0 + FW / 2, X1 - FW / 2):
        for z in (Z0 + FW / 2, Z1 - FW / 2):
            boss(mesh, 'polished', x, z, YF + 0.019, *BOSS)
            post(mesh, 'silver', x, z)
    if id in EMBLEMS:
        style = EMBLEMS[id]
        letters(mesh, 'letters', emblem(style, 0.5, 0.21 if style == 'settlement' else 0.29))
        letters(mesh, 'letters', lettering(name, 0.19, (FIT[0], 0.15)))
    else:
        letters(mesh, 'letters', lettering(name))
    return mesh


# --- glTF and the manifest --------------------------------------------------------------------

def write_gltf(path, mesh, tint=None, weld=False):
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
    for mat in sorted(mesh.parts):
        ps, ns, uvs, ts, _ = mesh.parts[mat]
        v, n, uv, t = np.concatenate(ps), np.concatenate(ns), np.concatenate(uvs), np.concatenate(ts)
        pos = (v[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        nor = unit((n[:, [0, 2, 1]] * [1, 1, -1])).astype(np.float32)
        # The setup frame is right-handed with z up; turning it to glTF's y up keeps the winding.
        idx = t.astype(np.uint32).reshape(-1)
        uv = uv.astype(np.float32)
        if weld:
            # Corners alike in place, normal and picture are one vertex, in the order first met.
            rows = np.ascontiguousarray(np.hstack([pos, nor, uv]))
            _, first, back = np.unique(rows.view(np.dtype((np.void, rows.dtype.itemsize * rows.shape[1]))).ravel(),
                                       return_index=True, return_inverse=True)
            order = np.argsort(first)
            rank = np.empty_like(order); rank[order] = np.arange(len(order))
            keep = first[order]
            idx = rank[back.ravel()][idx].astype(np.uint32)
            pos, nor, uv = pos[keep], nor[keep], uv[keep]
            v = pos
        attributes = {
            'POSITION': add(pos, componentType=5126, count=len(v), type='VEC3', min=pos.min(0).tolist(), max=pos.max(0).tolist()),
            'NORMAL': add(nor, componentType=5126, count=len(v), type='VEC3'),
            'TEXCOORD_0': add(uv, componentType=5126, count=len(v), type='VEC2'),
        }
        indices = add(idx, componentType=5125, count=int(idx.size), type='SCALAR')
        materials.append({'name': mat, 'pbrMetallicRoughness': {
            'baseColorTexture': {'index': image(f'{PICTURE_OF.get(mat, mat)}_albedo.png')},
            'metallicRoughnessTexture': {'index': image(f'{PICTURE_OF.get(mat, mat)}_mr.png')},
            'metallicFactor': 1.0, 'roughnessFactor': 1.0},
            'normalTexture': {'index': image(f'{PICTURE_OF.get(mat, mat)}_normal.png')},
            'occlusionTexture': {'index': image(f'{PICTURE_OF.get(mat, mat)}_ao.png')}})
        if tint and mat == 'letters':
            materials[-1]['pbrMetallicRoughness']['baseColorFactor'] = list(tint) + [1.0]
        prims.append({'attributes': attributes, 'indices': indices, 'material': len(materials) - 1})
    doc = {'asset': {'version': '2.0', 'generator': TOOL},
           'scenes': [{'nodes': [0]}], 'scene': 0, 'nodes': [{'mesh': 0}],
           'meshes': [{'primitives': prims}], 'materials': materials,
           'textures': [{'source': i} for i in range(len(images))],
           'images': [{'uri': u} for u in images],
           'buffers': [{'uri': f'{name}.bin', 'byteLength': offset}],
           'bufferViews': views, 'accessors': acc}
    open(os.path.join(os.path.dirname(path), f'{name}.bin'), 'wb').write(b''.join(chunks))
    open(path, 'w').write(json.dumps(doc, indent=1))
    quantise.quantise(path)  # the pack keeps every model quantised
    lean_pictures.lean(path)  # flat pictures as factors, occlusion in the metal-rough picture's red
    return mesh.triangles()


def manifest(pack, ids):
    """The signs' [[variant.local]] tables at the manifest's end, replacing this script's earlier ones."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    t = re.sub(r'\[\[variant\.local\]\]\nid = "0x[0-9A-F]+"\nblocks = \["0x0007"\]\nauthor = "Generated by signs\.py[^\n]*\n'
               r'tool = "signs\.py"\nlicense = "[^\n]*"\n\n\[\[variant\.local\.lod\]\]\nfile = "signs/[^\n]*"\n\n?', '', t)
    add = ''.join(f'''[[variant.local]]
id = "{id}"
blocks = {json.dumps(BLOCKS)}
author = "Generated by signs.py; lettering in Cinzel by The Cinzel Project Authors"
tool = "signs.py"
license = "CC0-1.0"

[[variant.local.lod]]
file = "{OUT}/{id}.gltf"

''' for id in ids)
    open(path, 'w').write(t.rstrip() + '\n\n' + add.rstrip() + '\n')


if __name__ == '__main__':
    pack = sys.argv[1]
    only = None
    if '--only' in sys.argv:
        only = [s.strip().upper().replace('0X', '0x') for s in sys.argv[sys.argv.index('--only') + 1].split(',')]
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    for k, (name, paint) in enumerate(PICTURES.items()):
        save(pack, name, paint(np.random.default_rng(1979 + k)))
    ids = [i for i in SIGNS if not only or i in only]
    total = 0
    for id in ids:
        n = write_gltf(os.path.join(pack, OUT, f'{id}.gltf'), build(SIGNS[id], id), TINTS.get(AREA_OF.get(id)))
        total += n
        print(id, SIGNS[id], n, 'triangles')
    print('signs', len(ids), 'triangles', total)
    if '--no-manifest' not in sys.argv:
        manifest(pack, ids)
