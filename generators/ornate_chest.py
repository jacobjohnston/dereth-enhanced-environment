#!/usr/bin/env python3
# The Lady of Aerlinthe's Ornate Chest (setup 0x02000F7A) built anew in retail's outline: a body ([[variant.skin]])
# of two parts, the chest (part_00) and its lid (part_01, hinged along the back top edge where retail's lid part
# stands), so the game still opens it. Its iron panels are set in between modelled corner posts, a top rim and a
# base band; the five-sided lid has straps over its ends and lips along its feet; four sapphires stand on the lock
# plate. Its front, side, lid and lock pictures come from ornate_chest/*.webp, generated with Gemini: each sheet's
# colour, normal, height and roughness panels laid over a whole face, stretched so their posts, rim, band and
# frame lie on the modelled ones, the colours matched to the game's, inside as well as out as retail lays them.
# The turquoise is drawn as polished stone and the rest as metal.
#   python3 ornate_chest.py pack      writes pack/ornate_chest/ and the manifest's row; a second run changes nothing.
import argparse, json, os, re, subprocess, sys

import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lean_pictures
import townnet

SETUP = '0x02000F7A'
CREDIT = 'author = "Generated with Gemini; modelled by ornate_chest.py"\ntool = "ornate_chest.py"\nlicense = "CC0-1.0"\n'
# Setup space in metres (x right, y back, z up); the chest part's origin and the lid's hinge, as retail's parts stand.
BODY_AT, HINGE = np.array([0, 0, 0.298]), np.array([0, 0.249, 0.445])
X, Y, BOT, TOP = 0.448, 0.249, -0.002, 0.445     # retail's box
IX, IY, FLOOR = 0.419, 0.219, 0.038              # retail's inner walls and floor
BASE, RIM, BEV = 0.066, 0.388, 0.008             # the panels run between the base band and the rim, set in BEV
POST, CH = 0.10, 0.012                           # the corner posts' width on each face and their chamfer
# The lid across its depth (y, z), closed: retail's five faces from the front foot to the back foot.
PROF = np.array([(-0.249, 0.445), (-0.2015, 0.5725), (-0.077, 0.636), (0.077, 0.636), (0.2015, 0.5725), (0.249, 0.445)])
SW, SH, LH, LIPW, T, ET = 0.074, 0.005, 0.004, 0.07, 0.02, 0.025  # strap width and rise, lip rise and width, shell and end thickness
XI = X - SW
LOCK = (0.099, 0.287, 0.443, 0.008)              # half width, foot, top, how far it stands out
STONE, STONE_AT = (0.0092, 0.0074), (0.0699, 0.0548)  # the sapphires' half width and height, and where they sit
ATLAS = 2048
SAPPHIRE = [0.02, 0.05, 0.26, 1]                 # linear
# Gemini's sheets (2000 square): colour top left, normal top right, height bottom left, roughness bottom right.
QUAD = {'alb': (0, 0), 'nrm': (1000, 0), 'hgt': (0, 1000), 'rough': (1000, 1000)}
# The game's colours: each channel's 2, 10, 50, 90 and 98% texels, of its iron and of its jade, in the picture each
# sheet stands for (the lock has no jade).
MATCH = {
    'lock': {'iron': [[0.0, 0.0, 0.0], [0.051, 0.047, 0.055], [0.314, 0.314, 0.329], [0.624, 0.624, 0.635], [0.834, 0.832, 0.839]]},
    'side': {'iron': [[0.0, 0.0, 0.0], [0.008, 0.031, 0.035], [0.114, 0.114, 0.145], [0.463, 0.459, 0.533], [0.659, 0.655, 0.71]],
             'jade': [[0.0, 0.141, 0.171], [0.0, 0.208, 0.225], [0.0, 0.416, 0.353], [0.165, 0.706, 0.647], [0.369, 0.902, 0.839]]},
    'front': {'iron': [[0.0, 0.012, 0.016], [0.031, 0.047, 0.059], [0.157, 0.149, 0.176], [0.44, 0.436, 0.514], [0.659, 0.655, 0.71]],
              'jade': [[0.0, 0.141, 0.171], [0.0, 0.208, 0.22], [0.0, 0.396, 0.345], [0.31, 0.596, 0.576], [0.38, 0.631, 0.606]]},
    'lid': {'iron': [[0.008, 0.031, 0.035], [0.043, 0.059, 0.075], [0.184, 0.212, 0.271], [0.306, 0.353, 0.427], [0.643, 0.675, 0.714]],
            'jade': [[0.0, 0.176, 0.173], [0.012, 0.267, 0.252], [0.069, 0.498, 0.473], [0.235, 0.935, 0.859], [0.365, 0.949, 0.886]]},
}


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def along(prof):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])


L_LID = along(PROF)[-1]
# Each region: the sheet it comes from, its size in metres, how much finer than the rest it is laid, and where the
# sheet's parts fall: (metres across, fraction of the sheet) knots across and down.
FACE_V = ([0, TOP - RIM, TOP - BASE, TOP - BOT], [0, 0.125, 0.856, 1])
REGIONS = {
    'front': ('front', 2 * X, TOP - BOT, 1.0, ([0, POST, 2 * X - POST, 2 * X], [0, 0.125, 0.875, 1]), FACE_V),
    'side': ('side', 2 * Y, TOP - BOT, 1.8, ([0, POST, 2 * Y - POST, 2 * Y], [0, 0.125, 0.875, 1]), FACE_V),
    'lid': ('lid', 2 * X, L_LID, 1.0, ([0, SW, 2 * X - SW, 2 * X], [0, 0.083, 0.917, 1]), ([0, LIPW, L_LID - LIPW, L_LID], [0, 0.1, 0.9, 1])),
    'lock': ('lock', 2 * LOCK[0], LOCK[2] - LOCK[1], 4.5, ([0, 2 * LOCK[0]], [0, 1]), ([0, LOCK[2] - LOCK[1]], [0, 1])),
}
GUTTER = 8
# The side's emblem glows softly (the developer's review, 12-17; 0.7 from the in-game check): its turquoise inside this
# box of the sheet (y0, y1, x0, x1 of 1000), brighter where it is paler, a full texel at GLOW (glTF emissiveTexture and
# emissiveFactor).
EMBLEM, GLOW = {'side': (150, 675, 205, 795)}, 0.7


# --- geometry: faces with picture places in metres within an atlas region ----------------------------------------

class Mesh:
    def __init__(self):
        self.faces = []   # (material, part, points, normals, uv metres, region)

    def face(self, mat, part, pts, out, uv, region=None, normals=None):
        """A flat convex polygon facing `out`, its points' picture places `uv` (metres, v down the picture)."""
        P = np.asarray(pts, float)
        n = unit(out)
        U = np.asarray(uv, float)
        if np.cross(P[1] - P[0], P[2] - P[0]) @ n < 0:
            P, U = P[::-1], U[::-1]
            normals = None if normals is None else list(normals)[::-1]
        N = np.tile(n, (len(P), 1)) if normals is None else np.asarray(normals, float)
        self.faces.append((mat, part, P, N, U, region))

    def tris(self):
        return sum(len(f[2]) - 2 for f in self.faces)

    def mirrored(self):
        """Faces whose picture runs backwards on them (their normal map would turn the wrong way)."""
        bad = []
        for mat, part, P, N, U, region in self.faces:
            d1, d2, t1, t2 = P[1] - P[0], P[2] - P[0], U[1] - U[0], U[2] - U[0]
            det = t1[0] * t2[1] - t1[1] * t2[0]
            if mat == 'sapphire' or abs(det) < 1e-12:
                continue
            tu, tv = (d1 * t2[1] - d2 * t1[1]) / det, (d2 * t1[0] - d1 * t2[0]) / det
            if np.cross(tu, -tv) @ N[0] < 0:
                bad.append((mat, region, P.mean(0).round(3).tolist()))
        return bad


def body(m):
    """The chest part: base band, panels, posts, rim, the inside and the lock plate, each face laid with its face's
    picture as if the picture were cast straight onto the wall."""
    z = np.array([0, 0, 1.0])
    walls = {'front': ((0, -Y, 0), (1, 0, 0), (0, -1, 0), X), 'back': ((0, Y, 0), (-1, 0, 0), (0, 1, 0), X),
             'right': ((X, 0, 0), (0, 1, 0), (1, 0, 0), Y), 'left': ((-X, 0, 0), (0, -1, 0), (-1, 0, 0), Y)}
    BB, RB = BASE - BEV, RIM + BEV
    for name, (c, u, n, hw) in walls.items():
        c, u, n = np.array(c, float), np.array(u, float), np.array(n, float)
        P = lambda a, h, o=0.0: c + a * u + h * z + o * n
        reg = 'front' if hw == X else 'side'
        cast = lambda pts: [((p - c) @ u + hw, TOP - p[2]) for p in pts]
        def wall(pts, out):
            m.face('chest', 0, pts, out, cast(pts), reg)
        wall([P(-hw, BB), P(hw, BB), P(hw, BASE, -BEV), P(-hw, BASE, -BEV)], n + z)       # the base band's bevel
        wall([P(-hw, BOT), P(hw, BOT), P(hw, BB), P(-hw, BB)], n)                         # the base band
        wall([P(-hw, BASE, -BEV), P(hw, BASE, -BEV), P(hw, RIM, -BEV), P(-hw, RIM, -BEV)], n)   # the panel
        wall([P(-hw, RIM, -BEV), P(hw, RIM, -BEV), P(hw, RB), P(-hw, RB)], n - z)         # the rim's bevel
        wall([P(-hw, RB), P(hw, RB), P(hw, TOP), P(-hw, TOP)], n)                         # the rim
        for s in (-1, 1):
            a0, a1 = sorted((s * (hw - POST), s * (hw - CH)))
            wall([P(a0, BB), P(a1, BB), P(a1, RB), P(a0, RB)], n)                          # a post's face
            # The post's step back to the panel, laid with the post's inner edge.
            a = s * (hw - POST)
            pts = [P(a, BB, -BEV), P(a, BB), P(a, RB), P(a, RB, -BEV)]
            edge = 2 * hw - POST if s > 0 else POST - BEV
            m.face('chest', 0, pts, -s * u, [(edge + (o + BEV if s > 0 else -o), TOP - p[2])
                                             for p, o in zip(pts, (-BEV, 0, 0, -BEV))], reg)
        a = hw - CH
        wall([P(a, BB), P(hw, BB, -CH), P(hw, RB, -CH), P(a, RB)], unit(u + n))              # the chamfer
        # The wall's top, laid with the rim's top edge.
        iw = IX if hw == X else IY
        d = (Y - IY) if hw == X else (X - IX)
        pts = [P(-hw, TOP), P(hw, TOP), P(iw, TOP, -d), P(-iw, TOP, -d)]
        m.face('chest', 0, pts, z, [((p - c) @ u + hw, 0.3 * (d + (p - c) @ n)) for p in pts], reg)
        # The inside wall, facing in, laid with the wall's picture as retail's is.
        P2 = [P(-iw, FLOOR, -d), P(iw, FLOOR, -d), P(iw, TOP, -d), P(-iw, TOP, -d)]
        m.face('chest', 0, P2, -n, [(hw - (p - c) @ u, TOP - p[2]) for p in P2], reg)
    # The floor, laid with the lid picture as retail's is, and the bottom with its plain middle.
    Pf = [(-IX, -IY, FLOOR), (IX, -IY, FLOOR), (IX, IY, FLOOR), (-IX, IY, FLOOR)]
    m.face('chest', 0, Pf, z, [((p[0] + IX) / (2 * IX) * 2 * X, (IY - p[1]) / (2 * IY) * L_LID) for p in Pf], 'lid')
    Pb = [(-X, -Y, BOT), (X, -Y, BOT), (X, Y, BOT), (-X, Y, BOT)]
    m.face('chest', 0, Pb, -z, middle(Pb, -z, (1, 0, 0)), 'lid')
    # The lock plate, standing out from the front: its face the lock picture, its sides the picture's bevelled border.
    hw, z0, z1, out = LOCK
    yf, yb = -Y - out, -Y + BEV
    m.face('chest', 0, [(-hw, yf, z0), (hw, yf, z0), (hw, yf, z1), (-hw, yf, z1)], (0, -1, 0),
           [(0, z1 - z0), (2 * hw, z1 - z0), (2 * hw, 0), (0, 0)], 'lock')
    k = 0.003 / (yb - yf)
    for pts, nrm in (([(-hw, yb, z0), (hw, yb, z0), (hw, yf, z0), (-hw, yf, z0)], (0, 0, -1)),
                     ([(-hw, yf, z1), (hw, yf, z1), (hw, yb, z1), (-hw, yb, z1)], (0, 0, 1)),
                     ([(-hw, yb, z0), (-hw, yf, z0), (-hw, yf, z1), (-hw, yb, z1)], (-1, 0, 0)),
                     ([(hw, yf, z0), (hw, yb, z0), (hw, yb, z1), (hw, yf, z1)], (1, 0, 0))):
        if nrm[2] < 0:
            uv = [(p[0] + hw, (z1 - z0) - k * (yb - p[1])) for p in pts]
        elif nrm[2] > 0:
            uv = [(p[0] + hw, k * (yb - p[1])) for p in pts]
        elif nrm[0] < 0:
            uv = [(k * (yb - p[1]), z1 - p[2]) for p in pts]
        else:
            uv = [(2 * hw - k * (yb - p[1]), z1 - p[2]) for p in pts]
        m.face('chest', 0, pts, nrm, uv, 'lock')
    zc = (z0 + z1) / 2
    for sx in (-1, 1):
        for sz in (-1, 1):
            stone(m, np.array([sx * STONE_AT[0], yf, zc + sz * STONE_AT[1]]))


def middle(P, n, right, k=0.6):
    """Places in the plain middle of the lid picture for a face facing `n`, `right` along its picture's width."""
    right, n = unit(right), unit(n)
    down = -np.cross(n, right)
    c = np.mean(np.asarray(P, float), 0)
    return [(X + k * (p - c) @ right, L_LID / 2 + k * (p - c) @ down) for p in np.asarray(P, float)]


def stone(m, at, sides=8):
    """A low cabochon sapphire on the lock plate: a fan of facets over a round dome, as wide as the picture's."""
    rise = 0.006
    apex = at + [0, -rise, 0]
    rim = lambda a: at + np.array([STONE[0] * np.cos(a), 0, STONE[1] * np.sin(a)])
    nr = lambda a: unit([np.cos(a) * 0.8, -0.6, np.sin(a) * 0.8])
    for k in range(sides):
        a0, a1 = 2 * np.pi * k / sides, 2 * np.pi * (k + 1) / sides
        m.face('sapphire', 0, [rim(a0), rim(a1), apex], nr((a0 + a1) / 2), [(0, 0)] * 3,
               normals=[nr(a0), nr(a1), [0, -1.0, 0]])


def offset(prof, h, foot=TOP):
    """The profile moved `h` out from its faces (in when negative), its ends brought down to `foot`."""
    d = [unit(prof[i + 1] - prof[i]) for i in range(len(prof) - 1)]
    nrm = [np.array([-v[1], v[0]]) for v in d]
    lines = [(prof[i] + h * nrm[i], d[i]) for i in range(len(d))]
    def meet(l1, l2):
        (p1, d1), (p2, d2) = l1, l2
        t = np.linalg.solve(np.array([d1, -d2]).T, p2 - p1)
        return p1 + t[0] * d1
    pts = [meet(lines[0], (np.array([0, foot]), np.array([1.0, 0])))]
    pts += [meet(lines[i], lines[i + 1]) for i in range(len(lines) - 1)]
    pts.append(meet(lines[-1], (np.array([0, foot]), np.array([1.0, 0]))))
    return np.array(pts), nrm


def lid(m):
    """The lid part: its shell between the lips, the end straps and ends, the lips, and its inside. Its top is laid
    with the lid picture unrolled over it, back foot at the picture's top and front foot at its foot, as retail's."""
    p3 = lambda x, q: np.array([x, q[0], q[1]])
    _, nrm = offset(PROF, 0)
    s = L_LID - along(PROF)        # each profile point's place down the picture
    dAB, dFE = unit(PROF[1] - PROF[0]), unit(PROF[4] - PROF[5])
    A2, F2 = PROF[0] + LIPW * dAB, PROF[5] + LIPW * dFE
    shell = np.array([A2, *PROF[1:5], F2])
    sv = np.array([L_LID - LIPW, *s[1:5], LIPW])
    for i in range(5):
        q0, q1 = shell[i], shell[i + 1]
        m.face('chest', 1, [p3(-XI, q0), p3(XI, q0), p3(XI, q1), p3(-XI, q1)], np.array([0, *nrm[i]]),
               [(X - XI, sv[i]), (X + XI, sv[i]), (X + XI, sv[i + 1]), (X - XI, sv[i + 1])], 'lid')
    # The lips along the front and back feet: the picture's frame along those edges.
    for top, dn, nn, v_foot, v_top, v_step in ((A2, dAB, nrm[0], L_LID, L_LID - LIPW, L_LID - LIPW - LH),
                                              (F2, dFE, nrm[4], 0.0, LIPW, LIPW + LH)):
        lo_top = top + LH * nn
        lo = lo_top + dn * (TOP - lo_top[1]) / dn[1]
        m.face('chest', 1, [p3(-XI, lo), p3(XI, lo), p3(XI, lo_top), p3(-XI, lo_top)], np.array([0, *nn]),
               [(X - XI, v_foot), (X + XI, v_foot), (X + XI, v_top), (X - XI, v_top)], 'lid')
        m.face('chest', 1, [p3(-XI, lo_top), p3(XI, lo_top), p3(XI, top), p3(-XI, top)], np.array([0, *dn]),
               [(X - XI, v_top), (X + XI, v_top), (X + XI, v_step), (X - XI, v_step)], 'lid')
    # The straps over the ends: the picture's frame along its sides; their inner sides take the frame's inner edge.
    S, _ = offset(PROF, SH)
    for sx in (-1, 1):
        xa, xb = sx * XI, sx * X
        for i in range(5):
            m.face('chest', 1, [p3(xa, S[i]), p3(xb, S[i]), p3(xb, S[i + 1]), p3(xa, S[i + 1])], np.array([0, *nrm[i]]),
                   [(X + xa, s[i]), (X + xb, s[i]), (X + xb, s[i + 1]), (X + xa, s[i + 1])], 'lid')
            u_in, u_out = (2 * X - SW - SH, 2 * X - SW) if sx > 0 else (SW + SH, SW)
            m.face('chest', 1, [p3(xa, PROF[i]), p3(xa, PROF[i + 1]), p3(xa, S[i + 1]), p3(xa, S[i])], (-sx, 0, 0),
                   [(u_in, s[i]), (u_in, s[i + 1]), (u_out, s[i + 1]), (u_out, s[i])], 'lid')
        # The end, laid with the middle of the lid picture (as retail lays it).
        y0, y1, top = S[0][0], S[-1][0], S[:, 1].max()
        place = lambda q: (2 * X * (0.1 + 0.8 * ((q[0] - y0) / (y1 - y0) if sx > 0 else (y1 - q[0]) / (y1 - y0))),
                           L_LID * (0.2 + 0.6 * (top - q[1]) / (top - TOP)))
        for i in range(1, 5):
            tri = [S[0], S[i], S[i + 1]]
            m.face('chest', 1, [p3(xb, q) for q in tri], (sx, 0, 0), [place(q) for q in tri], 'lid')
    # The inside: the shell's underside laid with the lid picture as retail's two-sided lid shows it, the ends' inner
    # faces and the rim it closes on with its plain middle.
    I, _ = offset(PROF, -T)
    xe = X - ET
    si = L_LID * (1 - along(I) / along(I)[-1])
    for i in range(5):
        P = [p3(-xe, I[i]), p3(xe, I[i]), p3(xe, I[i + 1]), p3(-xe, I[i + 1])]
        m.face('chest', 1, P, -np.array([0, *nrm[i]]),
               [(X + xe * k, si[j]) for k, j in ((1, i), (-1, i), (-1, i + 1), (1, i + 1))], 'lid')
    for sx in (-1, 1):
        for i in range(1, 5):
            P = [p3(sx * xe, q) for q in (I[0], I[i], I[i + 1])]
            m.face('chest', 1, P, (-sx, 0, 0), middle(P, (-sx, 0, 0), (0, -sx, 0)), 'lid')
    yo0, yo1, yi0, yi1 = S[0][0], S[-1][0], I[0][0], I[-1][0]
    rims = [[(-X, yo0), (X, yo0), (xe, yi0), (-xe, yi0)], [(X, yo1), (-X, yo1), (-xe, yi1), (xe, yi1)],
            [(X, yo0), (X, yo1), (xe, yi1), (xe, yi0)], [(-X, yo1), (-X, yo0), (-xe, yi0), (-xe, yi1)]]
    for r in rims:
        P = [np.array([x, y, TOP]) for x, y in r]
        m.face('chest', 1, P, (0, 0, -1), middle(P, (0, 0, -1), (1, 0, 0)), 'lid')


# --- the atlas from Gemini's sheets ----------------------------------------------------------------------------------

def load(p):
    w, h = map(int, subprocess.run(['magick', 'identify', '-format', '%w %h', p], capture_output=True, text=True, check=True).stdout.split())
    out = subprocess.run(['magick', p, '-depth', '8', 'rgb:-'], capture_output=True, check=True).stdout
    return np.frombuffer(out, np.uint8).reshape(h, w, 3).astype(np.float32) / 255


def sheet(name):
    """A sheet's four panels, its colour matched to the game's picture, iron and jade apart."""
    a = load(os.path.join(HERE, 'ornate_chest', name + '.webp'))
    p = {k: a[y:y + 1000, x:x + 1000].copy() for k, (x, y) in QUAD.items()}
    a, q = p['alb'], [2, 10, 50, 90, 98]
    j = jade_of(a) if 'jade' in MATCH[name] else np.zeros(a.shape[:2], np.float32)
    out = np.zeros_like(a)
    # Iron by its brightness alone, in the game's iron tint (Gemini's iron runs warm); jade channel by channel.
    t = np.array(MATCH[name]['iron'])
    lum = a.mean(2)
    tint = t[3] / t[3].mean()
    out += ((1 - j) * np.interp(lum, np.percentile(lum[j < 0.5], q), t.mean(1)))[..., None] * tint
    if 'jade' in MATCH[name]:
        t = np.array(MATCH[name]['jade'])
        for c in range(3):
            out[..., c] += j * np.interp(a[..., c], np.percentile(a[..., c][j >= 0.5], q), t[:, c])
    p['alb'] = out
    return p


def jade_of(a):
    """How much each texel is jade: teal, its red well under its green and blue."""
    return np.clip((np.minimum(a[..., 1], a[..., 2]) - a[..., 0] - 0.08) / 0.08, 0, 1)


def pack_regions():
    """Shelf-pack the regions into the atlas at the finest density that fits: {name: (x0, y0, w, h, px per metre)}."""
    best = None
    for key in (lambda k: -REGIONS[k][2] * REGIONS[k][3], lambda k: -REGIONS[k][1] * REGIONS[k][3]):
        order = sorted(REGIONS, key=key)
        ppm = 2600.0
        while True:
            out, x, y, shelf, ok = {}, 0, 0, 0, True
            for k in order:
                _, w_m, h_m, f, _, _ = REGIONS[k]
                w, h = int(np.ceil(w_m * ppm * f)), int(np.ceil(h_m * ppm * f))
                if x + w + 2 * GUTTER > ATLAS:
                    x, y, shelf = 0, y + shelf, 0
                if w + 2 * GUTTER > ATLAS or y + h + 2 * GUTTER > ATLAS:
                    ok = False
                    break
                out[k] = (x + GUTTER, y + GUTTER, w, h, ppm * f)
                x += w + 2 * GUTTER
                shelf = max(shelf, h + 2 * GUTTER)
            if ok:
                break
            ppm *= 0.98
        if best is None or ppm > best[1]:
            best = (out, ppm)
    return best[0]


def region(k, w, h, ppm, sheets):
    """A region's colour, arm, normal and glow: its sheet sampled through the knots, the turquoise gemstone, the rest
    metal, and the emblem lit."""
    name, w_m, h_m, f, (ux, uf), (vx, vf) = REGIONS[k]
    p = sheets[name]
    u = np.interp((np.arange(w) + 0.5) / ppm, ux, uf) * 1000 - 0.5
    v = np.interp((np.arange(h) + 0.5) / ppm, vx, vf) * 1000 - 0.5
    vv, uu = np.meshgrid(v, u, indexing='ij')
    take = lambda a: ndimage.map_coordinates(a, [vv, uu], order=1, mode='nearest')
    alb = np.dstack([take(p['alb'][..., c]) for c in range(3)])
    nrm = np.dstack([take(p['nrm'][..., c]) * 2 - 1 for c in range(3)])
    hgt, rough = take(p['hgt'].mean(2)), take(p['rough'].mean(2))
    nrm[..., 2] = np.maximum(nrm[..., 2], 0.05)
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    jade = jade_of(alb)
    # The turquoise is polished gemstone, the rest metal.
    metal = 1 - jade
    r = np.clip(0.3 + 0.45 * rough, 0, 1) * (1 - jade) + np.clip(0.04 + 0.08 * rough, 0, 1) * jade
    s = max(ppm * 0.006, 1.5)
    occ = 1 - 0.5 * np.clip((ndimage.gaussian_filter(hgt, s) - hgt) * 4, 0, 1)
    glow = np.zeros_like(jade)
    if name in EMBLEM:
        y0, y1, x0, x1 = EMBLEM[name]
        box = np.zeros((1000, 1000), np.float32)
        box[y0:y1, x0:x1] = 1
        lum = alb.mean(2)
        glow = jade * take(box) * np.clip(lum / max(float(np.percentile(lum[jade > 0.5], 95)), 1e-3), 0, 1)
    return np.clip(alb, 0, 1), np.dstack([occ, r, metal]), nrm * 0.5 + 0.5, np.dstack([glow] * 3)


def atlas(layout):
    sheets = {n: sheet(n) for n in ('front', 'side', 'lid', 'lock')}
    out = [np.zeros((ATLAS, ATLAS, 3), np.float32) for _ in range(4)]
    out[2][:] = (0.5, 0.5, 1.0)
    for k in sorted(layout):
        x0, y0, w, h, ppm = layout[k]
        for o, a in zip(out, region(k, w, h, ppm, sheets)):
            o[y0 - GUTTER:y0 + h + GUTTER, x0 - GUTTER:x0 + w + GUTTER] = np.pad(a, ((GUTTER, GUTTER), (GUTTER, GUTTER), (0, 0)), mode='edge')
    return out


# --- the glTF ------------------------------------------------------------------------------------------------------

def gltf(m, layout, name):
    """glTF text and buffer: each material one primitive, its points on joint part_00 (the chest) or part_01 (the
    lid), each in its part's own space, glTF's height on its second axis."""
    buf, views, accs, prims = bytearray(), [], [], []

    def add(arr, fmt, comp, kind, target=None, bounds=False):
        off = len(buf)
        b = np.ascontiguousarray(arr).astype(fmt).tobytes()
        buf.extend(b)
        while len(buf) % 4:
            buf.append(0)
        views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(b)} | ({'target': target} if target else {}))
        acc = {'bufferView': len(views) - 1, 'componentType': comp, 'count': len(arr), 'type': kind}
        if bounds:
            acc['min'] = [round(float(v), 6) for v in arr.min(axis=0)]
            acc['max'] = [round(float(v), 6) for v in arr.max(axis=0)]
        accs.append(acc)
        return len(accs) - 1

    up = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], axis=1)
    names = ['chest', 'sapphire']
    for k, mat in enumerate(names):
        P, N, U, J, I = [], [], [], [], []
        base = 0
        for fm, part, pts, nrm, uv, reg in m.faces:
            if fm != mat:
                continue
            P.append(pts - (BODY_AT if part == 0 else HINGE))
            N.append(nrm)
            if reg is None:
                U.append(uv)
            else:
                x0, y0, w, h, ppm = layout[reg]
                U.append(np.stack([(x0 + uv[:, 0] * ppm) / ATLAS, (y0 + uv[:, 1] * ppm) / ATLAS], 1))
            J.append(np.full(len(pts), part))
            I += [[base, base + j, base + j + 1] for j in range(1, len(pts) - 1)]
            base += len(pts)
        P, N, U, J = (np.concatenate(a) for a in (P, N, U, J))
        attrs = {'POSITION': add(up(P), '<f4', 5126, 'VEC3', 34962, True),
                 'NORMAL': add(up(N), '<f4', 5126, 'VEC3', 34962),
                 'TEXCOORD_0': add(U, '<f4', 5126, 'VEC2', 34962),
                 'JOINTS_0': add(np.stack([J, 0 * J, 0 * J, 0 * J], 1), '<u2', 5123, 'VEC4', 34962),
                 'WEIGHTS_0': add(np.tile([1.0, 0, 0, 0], (len(P), 1)), '<f4', 5126, 'VEC4', 34962)}
        prims.append({'attributes': attrs, 'indices': add(np.array(I).reshape(-1), '<u4', 5125, 'SCALAR', 34963), 'material': k})
    images = [{'uri': f'{m_}_{c}.png'} for m_ in names[:1] for c in ('albedo', 'arm', 'normal', 'glow')]
    tex = lambda m_, c: {'index': names.index(m_) * 4 + ('albedo', 'arm', 'normal', 'glow').index(c)}
    mats = [{'name': m_, 'pbrMetallicRoughness': {'baseColorTexture': tex(m_, 'albedo'), 'metallicRoughnessTexture': tex(m_, 'arm'),
                                                  'metallicFactor': 1.0, 'roughnessFactor': 1.0},
             'normalTexture': tex(m_, 'normal'), 'occlusionTexture': tex(m_, 'arm'),
             'emissiveTexture': tex(m_, 'glow'), 'emissiveFactor': [GLOW] * 3} for m_ in names[:1]]
    mats.append({'name': 'sapphire', 'pbrMetallicRoughness': {'baseColorFactor': SAPPHIRE, 'metallicFactor': 0.0, 'roughnessFactor': 0.06}})
    binds = add(np.tile(np.eye(4, dtype=np.float32).reshape(1, 16), (2, 1)), '<f4', 5126, 'MAT4')
    glt = lambda p: [round(float(p[0]), 4), round(float(p[2]), 4), round(float(-p[1]), 4)]
    doc = {'asset': {'version': '2.0', 'generator': 'ornate_chest.py'}, 'scene': 0, 'scenes': [{'nodes': [0, 1, 2]}],
           'nodes': [{'name': 'part_00', 'translation': glt(BODY_AT)}, {'name': 'part_01', 'translation': glt(HINGE)},
                     {'name': 'chest', 'mesh': 0, 'skin': 0}],
           'skins': [{'joints': [0, 1], 'inverseBindMatrices': binds}],
           'meshes': [{'primitives': prims}], 'materials': mats,
           'textures': [{'source': i} for i in range(len(images))], 'images': images,
           'accessors': accs, 'bufferViews': views, 'buffers': [{'uri': name + '.bin', 'byteLength': len(buf)}]}
    return json.dumps(doc, indent=1) + '\n', bytes(buf)


def main(pack):
    out = os.path.join(pack, 'ornate_chest')
    os.makedirs(out, exist_ok=True)
    m = Mesh()
    body(m)
    lid(m)
    bad = m.mirrored()
    assert not bad, f'pictures laid backwards on {bad}'
    layout = pack_regions()
    for c, a in zip(('albedo', 'arm', 'normal', 'glow'), atlas(layout)):
        townnet.write(os.path.join(out, f'chest_{c}.png'), a)
    text, data = gltf(m, layout, 'ornate_chest')
    open(os.path.join(out, 'ornate_chest.gltf'), 'w').write(text)
    open(os.path.join(out, 'ornate_chest.bin'), 'wb').write(data)
    lean_pictures.lean(os.path.join(out, 'ornate_chest.gltf'))  # flat pictures as factors, occlusion in the metal-rough picture's red
    # The row, in place of the last run's or after the last body's, every other line as it stands.
    path = os.path.join(pack, 'manifest.toml')
    text = open(path).read()
    row = f'[[variant.skin]]\nsetup = "{SETUP}"\nfile = "ornate_chest/ornate_chest.gltf"\n{CREDIT}'
    mine = re.search(r'(?m)^\[\[variant\.skin\]\]\nsetup = "%s"\n(?:(?!\[).*\n)*?license = .*\n' % SETUP, text)
    if mine:
        text = text[:mine.start()] + row + text[mine.end():]
    else:
        last = list(re.finditer(r'(?m)^\[\[variant\.skin\]\]\n(?:(?!\[).*\n)*?license = .*\n', text))[-1]
        text = text[:last.end()] + '\n' + row + text[last.end():]
    open(path, 'w').write(text)
    print(f'{out}: the ornate chest, {m.tris()} triangles')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('pack', nargs='?', default='pack')
    main(ap.parse_args().pack)
