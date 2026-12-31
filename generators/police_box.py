# The Police Box (setup 0x020009ED, in the 2005 files alone) as thedocinabox's "TARDIS" (Sketchfab, CC-BY-4.0), in the
# game's outline and size. The model's 4,426 triangles are laid again as flat faces from its measurements, its panels
# and mouldings carried into the normal picture; the window openings stay cut in. Its pictures keep their wood grain,
# lettering and notice, repainted: deep blue paint with light wear, a black plinth, bright white panes and a gleaming
# blue lamp. The glow picture's strength is times the surface's own colour. Lights go with it for the lamp and windows.
# Needs Python with numpy, and ImageMagick (`magick`).
# police_box.py <pack folder> <the model's glTF folder (textures/)> [--no-pictures]
import json, os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import lean_pictures

TOOL, OUT, ID = 'police_box.py', 'police_box', '0x020009ED'
CREDIT = ('author = "thedocinabox (TARDIS, sketchfab.com/3d-models/cd194a82d4ce4e1188caa2b6d01d4c18); '
          'remodelled, repainted and lit by police_box.py"\n'
          f'tool = "{TOOL}"\nlicense = "CC-BY-4.0"\n')
# The model's units to metres, the game's box being 1.8 m wide and 3.38 m tall.
KX, KZ = 1.8 / 102.54, 3.38 / 199.43
SIZE = 2048

# --- Pictures ---------------------------------------------------------------------------------

BLUE = np.array([24, 58, 148]) / 255      # the paint, from the developer's photographs
GRIME = np.array([22, 34, 66]) / 255      # what gathers in its corners
DUST = np.array([96, 122, 166]) / 255     # rubbed edges and rails
SCUFF = np.array([176, 188, 202]) / 255   # the undercoat where it is knocked
PANE = np.array([0.95, 0.97, 1.00])       # the windows' glass, lit from behind
LAMP = np.array([0.16, 0.72, 0.98])       # the lamp's, and paler where its ribs gather the light
RIB = np.array([0.74, 0.96, 1.00])
# The three doors' columns across the picture and their panels down it, the window last.
COLUMNS = [(0.0350, 0.1681), (0.2341, 0.3672), (0.4322, 0.5653)]
PANELS = [(0.2963, 0.4478), (0.4740, 0.6227), (0.6467, 0.7979)]
WINDOW = (0.8230, 0.9728)


def read(path):
    raw = subprocess.run(['magick', path, '-alpha', 'off', '-resize', f'{SIZE}x{SIZE}!', '-depth', '8', 'rgb:-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(SIZE, SIZE, 3) / 255.0


def step(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def noise(rng, lo, hi):
    """Smooth noise of features between `lo` and `hi` texels, about -1 to 1."""
    f = np.hypot(np.fft.fftfreq(SIZE)[:, None], np.fft.rfftfreq(SIZE)[None])
    band = np.exp(-(f * lo * 0.6) ** 2) - np.exp(-(f * hi * 0.6) ** 2)
    a = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((SIZE, SIZE))) * band, s=(SIZE, SIZE))
    return a / (2 * a.std())


def pictures(pack, model):
    rng = np.random.default_rng(9190)
    t = lambda n: read(os.path.join(model, 'textures', f'phongE2_{n}.png'))
    dif, nrm, occ = t('diffuse'), t('normal'), t('occlusion')[..., 0]
    v, u = np.meshgrid(*[(np.arange(SIZE) + 0.5) / SIZE] * 2, indexing='ij')
    lum = dif @ [0.3, 0.59, 0.11]
    warm = dif[..., 0] - dif[..., 2]

    def inside(x0, x1, y0, y1):
        """How far within a rectangle of the picture, in texels; negative outside."""
        return np.minimum(np.minimum(u - x0, x1 - u), np.minimum(v - y0, y1 - v)) * SIZE

    # The paint: the model's grain about its own mean, bare wood and soot left out and painted over.
    bare = step(warm, 0.02, 0.10) * step(lum, 0.30, 0.42)
    sound = np.clip(1 - bare - step(warm, -0.04, 0.02) * step(-lum, -0.36, -0.28), 0, 1) + 1e-3
    mean = F.blurred(lum * sound, 14, True) / F.blurred(sound, 14, True)
    grain = np.clip(lum / mean - 1, -0.6, 0.45) * sound
    cloud, mottle, fleck = noise(rng, 90, 700), noise(rng, 40, 160), noise(rng, 3, 9)
    brush = noise(rng, 2, 10)
    brush = F.blurred(np.repeat(brush[::12], 12, 0)[:SIZE], 2, True)          # the brush's strokes, down the boards
    col = BLUE * (1 + 0.55 * grain + 0.07 * cloud + 0.015 * mottle + 0.02 * brush)[..., None]
    rough = 0.56 - 0.10 * grain + 0.05 * cloud
    ao = 0.35 + 0.65 * occ
    H = np.zeros((SIZE, SIZE))
    grime = 0.45 * (1 - occ)
    dust = 0.07 + 0.02 * cloud
    # The doors' panels, sunk 1.6 cm in the picture with a bevelled edge, dirt in the corners, the rails rubbed.
    for a, b in COLUMNS:
        for lo, hi in PANELS:
            d = inside(a, b, lo, hi)
            H -= 0.016 * np.clip((d + 1) / 11, 0, 1)
            within = d > 0
            foot = np.exp(-np.clip((v - lo) * SIZE - 10, 0, None) / 26)
            head = np.exp(-np.clip((hi - v) * SIZE - 10, 0, None) / 16)
            grime = np.maximum(grime, within * np.clip(
                0.55 * np.exp(-np.clip(d - 8, 0, None) / 6) + 0.42 * foot + 0.22 * head, 0, 1) * (0.7 + 0.45 * mottle).clip(0.2, 1.2))
            ao = np.where(within, ao * (1 - 0.32 * np.exp(-np.clip(d - 7, 0, None) / 14)), ao)
            dust = np.maximum(dust, 0.55 * np.exp(-((d + 4) / 4) ** 2) * (0.7 + 0.5 * mottle))
    # The posts', centre boards' and frames' long edges rubbed pale.
    for x in (0.6250, 0.6640, 0.7070, 0.7180, 0.6720, 0.6820):
        dust = np.maximum(dust, 0.6 * np.exp(-((u - x) * SIZE / 4) ** 2) * step(v, 0.285, 0.30) * (0.6 + 0.6 * mottle))
    grime = np.clip(grime, 0, 0.8)[..., None]
    dust = np.clip(dust, 0, 0.6)[..., None]
    col = col + (DUST - col) * dust
    col = col + (GRIME - col) * grime
    # A few knocks through to the undercoat, where the model's paint had come away.
    near = F.blurred(bare, 5, True)
    knock = step(fleck + 0.5 * mottle + 0.9 * near, 1.25, 1.5) * step(near, 0.05, 0.3) * 0.75
    knock = np.maximum(knock, 0.5 * step(fleck + 0.4 * mottle, 1.62, 1.8))
    col = col + (SCUFF - col) * knock[..., None]
    rough = np.clip(rough + 0.22 * grime[..., 0] + 0.12 * knock, 0.35, 0.95)
    metal = np.zeros((SIZE, SIZE))
    glow = np.zeros((SIZE, SIZE))
    slope = 0.6 * (nrm[..., :2] * 2 - 1) * (1 - 0.6 * bare)[..., None]

    def over(mask, colour, r=None, m=0.0, flat=0.0):
        nonlocal col, rough, metal, slope
        k = mask[..., None]
        col = col + (colour - col) * k
        if r is not None:
            rough = rough + (r - rough) * mask
        metal = metal + (m - metal) * mask
        slope = slope * (1 - (1 - flat) * k)

    # The windows: the model's own frosted glass, sooty in its corners, between thin blue bars, lit from behind.
    zv = lambda z: 0.00513 * z + 0.22613
    for a, b in COLUMNS:
        w = (b - a) / 25.94
        for i, (p, q) in enumerate(((0.58, 7.52), (10.24, 16.64), (18.73, 25.38))):
            p, q = a + p * w, a + q * w
            for j, (lo, hi) in enumerate(((116.95, 129.82), (132.18, 144.91))):
                d = inside(p, q, zv(lo), zv(hi))
                pane = step(d, -1, 1)
                # Where wood or paint had crept over the glass, the glass round it.
                clear = (step(lum, 0.35, 0.5) * step(-np.abs(warm), -0.12, -0.05) * (d > 0)) + 1e-3
                whole = F.blurred(lum * clear, 9, True) / F.blurred(clear, 9, True)
                glass = lum * clear + whole * (1 - np.clip(clear, 0, 1))
                H -= 0.004 * np.clip((d + 3) / 5, 0, 1)
                frost = np.clip((glass - 0.28) / 0.62, 0, 1)[..., None]
                over(pane, PANE * (0.62 + 0.38 * frost), 0.22, 0, 0.5)
                lit = (0.94, 0.86, 1.0, 0.90, 1.0, 0.88)[i + 3 * j]
                glow = np.maximum(glow, pane * lit * (0.42 + 0.58 * frost[..., 0]))
        # The light spilt over the bars and the wood round the window.
        d = np.clip(-inside(a, b, *WINDOW), 0, None)
        glow = np.maximum(glow, 0.15 * np.exp(-d / 26) * (d < 150))
    # The signs: white letters on black, softly lit.
    d = inside(0.0300, 0.5650, 0.2045, 0.2535)
    letters = step(lum, 0.45, 0.62) * (d > 3) * (warm < 0.2)
    over(step(d, -1, 1), np.array([0.045, 0.047, 0.055]) * (1 + 0.25 * mottle)[..., None], 0.42, 0, 0.35)
    over(letters, np.array([0.88, 0.88, 0.86]), 0.5)
    H -= 0.006 * np.clip((d + 2) / 6, 0, 1)
    glow = np.maximum(glow, letters * 0.10)
    # The notice, its paper cream and its letters kept; the badge.
    d = inside(0.7660, 0.9670, 0.4850, 0.6950)
    paper = np.clip((lum - 0.12) / 0.78, 0, 1)
    over(step(d, -6, -4), np.array([0.90, 0.86, 0.78]) * (0.06 + 0.94 * paper ** 0.8)[..., None], 0.55, 0, 0.3)
    r = np.hypot(u - 0.8120, v - 0.3710) * SIZE
    ink = np.clip((lum - 0.08) / 0.75, 0, 1)
    over(step(-r, -152, -148), np.array([0.9, 0.9, 0.87]) * (0.04 + 0.96 * ink)[..., None], 0.4, 0, 0.3)
    over(step(r, 134, 137) * step(-r, -152, -148), np.array([0.05, 0.05, 0.06]), 0.4)
    # The plinth, black paint gone dusty.
    d = inside(0.4500, 0.6850, 0.0700, 0.1355)
    tar = np.array([0.095, 0.095, 0.105]) * (1 + 0.5 * grain + 0.25 * mottle)[..., None]
    over(step(d, -1, 1), tar + np.array([0.20, 0.19, 0.18]) * np.clip(0.35 + 0.5 * cloud + 0.4 * fleck, 0, 1)[..., None] * 0.5, 0.86, 0, 0.8)
    # The lamp: ribbed glass lit blue between dark bars, its bars and cap; the steel lock and handles.
    dark = np.array([0.05, 0.30, 0.46])                        # the housing, lit through
    over(step(inside(0.6230, 0.6990, 0.1370, 0.2880), -1, 1), dark, 0.4, 0.6, 0.2)
    over(step(inside(0.6885, 0.7200, 0.0050, 0.2130), -1, 1), dark, 0.4, 0.6, 0.2)
    for part in ((0.6230, 0.6990, 0.1370, 0.2880), (0.6885, 0.7200, 0.0050, 0.2130)):
        glow = np.maximum(glow, 0.2 * step(inside(*part), -1, 1))
    d = inside(0.7190, 0.9925, 0.0100, 0.2880)
    rib = 0.5 + 0.5 * np.cos((v - 0.018) / 0.265 * 2 * np.pi * 9)
    bar = sum(np.exp(-((v - y) * SIZE / 7) ** 2) for y in (0.018, 0.106, 0.195, 0.283)).clip(0, 1)
    over(step(d, -1, 1), LAMP + (RIB - LAMP) * (0.5 + 0.5 * rib)[..., None], 0.12)
    over(step(bar, 0.4, 0.6) * (d > 0), dark, 0.4, 0.6)
    glow = np.maximum(glow, step(d, -1, 1) * (1 - 0.75 * step(bar, 0.4, 0.6)))
    H += (d > 0) * 0.0015 * rib
    steel = np.array([0.66, 0.67, 0.68])
    for part in ((0.9560, 0.9980, 0.2870, 0.4550), (0.9120, 0.9980, 0.4050, 0.4550)):
        over(step(inside(*part), -1, 1), steel, 0.34, 0.9)
    ao = np.maximum(ao, step(glow, 0.05, 0.3))

    texel = KX / 0.00513 / SIZE
    dy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / 2 / texel
    dx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / 2 / texel
    nx, ny = slope[..., 0] - dx, slope[..., 1] + dy
    n = np.sqrt(nx * nx + ny * ny + 1)
    one = np.ones((SIZE, SIZE))
    out = os.path.join(pack, OUT)
    os.makedirs(out, exist_ok=True)
    F.write(f'{out}/box_albedo.png', np.dstack([col, one]))
    F.write(f'{out}/box_normal.png', np.dstack([nx / n / 2 + 0.5, ny / n / 2 + 0.5, 1 / n / 2 + 0.5, one]))
    F.write(f'{out}/box_orm.png', np.dstack([ao, rough, metal, one]))
    F.write(f'{out}/box_glow.png', np.dstack([glow, glow, glow, one]))


# --- The box ----------------------------------------------------------------------------------

class Side:
    """One of the four sides: `a` across it as seen from outside, `d` out from the middle, `z` up, in model units."""

    def __init__(self, mesh, k):
        self.mesh, c, s = mesh, *[(1, 0), (0, 1), (-1, 0), (0, -1)][k]
        self.across, self.out = np.array([c, s, 0.0]), np.array([s, -c, 0.0])

    def at(self, a, d, z):
        return (self.across * a + self.out * d) * KX + np.array([0, 0, z * KZ])

    def quad(self, pts, facing, uv):
        """`facing` in the side's own (a, d, z)."""
        n = self.across * facing[0] + self.out * facing[1] + np.array([0, 0, 1.0]) * facing[2]
        self.mesh.face('box', [self.at(*p) for p in pts], n, uv)

    def front(self, a0, a1, z0, z1, d, uv):
        p = [(a0, z0), (a1, z0), (a1, z1), (a0, z1)]
        self.quad([(a, d, z) for a, z in p], (0, 1, 0), [uv(a, z) for a, z in p])

    def shelf(self, a0, a1, d0, d1, z0, z1, up, uv, b0=None, b1=None):
        """A level or sloping face from (d0, z0) in to (d1, z1), `b0` to `b1` wide at its inner edge."""
        b0, b1 = a0 if b0 is None else b0, a1 if b1 is None else b1
        p = [(a0, d0, z0), (a1, d0, z0), (b1, d1, z1), (b0, d1, z1)]
        self.quad(p, (0, z0 != z1 and abs(z1 - z0) or 0, up * abs(d1 - d0)), [uv(a, d) for a, d, _ in p])

    def cheek(self, a, d0, d1, z0, z1, facing, uv):
        p = [(d0, z0), (d1, z0), (d1, z1), (d0, z1)]
        self.quad([(a, d, z) for d, z in p], (facing, 0, 0), [uv(d, z) for d, z in p])


DOOR = [lambda a, z: (0.20583 - 0.00513 * abs(a), 0.00513 * z + 0.22613),
        lambda a, z: (0.40490 - 0.00513 * abs(a), 0.00513 * z + 0.22613),
        lambda a, z: (0.40913 + 0.00513 * (abs(a) - 1.62), 0.00513 * z + 0.22613)]


def door(s, sign, uv):
    """One door, its window opening cut 2 cm in; `sign` its side of the middle."""
    o = (0.0, 37.29, 8.01, 149.25)
    h = (7.35, 33.29, 116.34, 145.52)
    D, IN = 45.66, 44.46
    ring = lambda r: [(r[0], r[2]), (r[1], r[2]), (r[1], r[3]), (r[0], r[3])]
    a, b = ring(o), ring(h)
    for i in range(4):
        j = (i + 1) % 4
        p = [a[i], a[j], b[j], b[i]]
        s.quad([(sign * x, D, z) for x, z in p], (0, 1, 0), [uv(x, z) for x, z in p])
        # The opening's edge wears the paint just outside it.
        n = [(0, 1), (-1, 0), (0, -1), (1, 0)][i]
        deep = [(x - n[0] * 1.2, z - n[1] * 1.2) for x, z in (b[i], b[j])]
        s.quad([(sign * b[i][0], D, b[i][1]), (sign * b[j][0], D, b[j][1]), (sign * b[j][0], IN, b[j][1]), (sign * b[i][0], IN, b[i][1])],
               (sign * n[0], 0, n[1]), [uv(*b[i]), uv(*b[j]), uv(*deep[1]), uv(*deep[0])])
    s.quad([(sign * x, IN, z) for x, z in b], (0, 1, 0), [uv(x, z) for x, z in b])


def disc(s, a, z, r, d, n, uv):
    ang = np.arange(n) / n * 2 * np.pi
    p = [(a + r * np.cos(t), z + r * np.sin(t) * KX / KZ) for t in ang]
    q = [uv(np.cos(t), np.sin(t)) for t in ang]
    s.quad([(x, d, y) for x, y in p], (0, 1, 0), q)


def bar(s, a0, a1, d0, d1, z0, z1, uv, ends=True):
    s.front(a0, a1, z0, z1, d1, lambda a, z: uv((a - a0) / (a1 - a0), (z - z0) / (z1 - z0)))
    side = lambda d, z: uv(0.5 + 0.5 * (d - d0) / (d1 - d0), (z - z0) / (z1 - z0))
    s.cheek(a0, d0, d1, z0, z1, -1, side)
    s.cheek(a1, d0, d1, z0, z1, 1, side)
    if ends:
        s.shelf(a0, a1, d1, d0, z1, z1, 1, lambda a, d: uv(0.5, 0.98))
        s.shelf(a0, a1, d1, d0, z0, z0, -1, lambda a, d: uv(0.5, 0.02))


def turned(mesh, rings, sides, uv):
    """A turned body with smooth sides from `rings`, (radius, height)."""
    for (r0, z0), (r1, z1) in zip(rings, rings[1:]):
        out = np.array([(z1 - z0) * KZ, (r0 - r1) * KX])
        out = out / np.linalg.norm(out)
        for i in range(sides):
            t = [(i + e) / sides * 2 * np.pi for e in (0, 1)]
            p = [(r0, t[0], z0, 0, 0), (r0, t[1], z0, 1, 0), (r1, t[1], z1, 1, 1), (r1, t[0], z1, 0, 1)]
            v = np.array([[r * np.cos(a) * KX, r * np.sin(a) * KX, z * KZ] for r, a, z, _, _ in p])
            n = np.array([[np.cos(a) * out[0], np.sin(a) * out[0], out[1]] for _, a, _, _, _ in p])
            q = np.array([uv(i, e, f) for _, _, _, e, f in p])
            idx = [k for tri in ((0, 1, 2), (0, 2, 3)) for k in tri
                   if np.linalg.norm(np.cross(v[tri[1]] - v[tri[0]], v[tri[2]] - v[tri[0]])) > 1e-9]
            mesh.add('box', v[idx], n[idx], q[idx])


def box():
    mesh = F.Mesh()
    half = lambda u0, k, reach: (lambda a: u0 + k * (a + reach) / 2)
    for k in range(4):
        s = Side(mesh, k)
        left, right = [(0, 1), (2, 0), (0, 2), (1, 2)][k]
        door(s, -1, DOOR[left])
        door(s, 1, DOOR[right])
        # The frame round the doors, and the board where they meet.
        for g in (-1, 1):
            f = lambda a, z: (0.8560 - 0.0047 * abs(a), 0.0047 * z + 0.26704)
            s.front(*sorted((g * 36.89, g * 39.09)), 7.97, 151.49, 46.92, f)
            s.cheek(g * 36.89, 45.66, 46.92, 7.97, 149.05, -g, lambda d, z: (0.6826 + 0.0047 * (46.92 - d), 0.0047 * z + 0.26704))
        over = half(0.2132, 0.00619, 36.89)
        s.front(-36.89, 36.89, 149.05, 151.49, 46.92, lambda a, z: (over(a), 0.00619 * z - 0.82144))
        s.shelf(-36.89, 36.89, 46.92, 45.66, 149.05, 149.05, -1, lambda a, d: (over(a), 0.1012 - 0.0062 * (46.92 - d)))
        bar(s, -1.44, 1.44, 45.66, 47.33, 7.97, 149.05, lambda x, y: (0.7045 + 0.0165 * x, 0.2905 + 0.7015 * y), ends=False)
        # The corner post at this side's right.
        post = lambda z: 0.2905 + (z - 7.97) * 0.6965 / 156.33
        s.front(38.79, 47.68, 7.97, 164.3, 47.68, lambda a, z: (0.6255 + 0.0385 * (a - 38.79) / 8.89, post(z)))
        s.cheek(47.68, 38.79, 47.68, 7.97, 164.3, 1, lambda d, z: (0.6255 + 0.0385 * (d - 38.79) / 8.89, post(z)))
        s.cheek(38.79, 43.5, 47.68, 7.97, 164.3, -1, lambda d, z: (0.6245 - 0.0049 * (47.68 - d) * 0.8, post(z)))
        s.quad([(43.5, 38.79, 7.97), (47.68, 38.79, 7.97), (47.68, 38.79, 164.3), (43.5, 38.79, 164.3)], (0, -1, 0),
               [(0.6095, post(7.97)), (0.6240, post(7.97)), (0.6240, post(164.3)), (0.6095, post(164.3))])
        s.shelf(38.79, 47.68, 47.68, 38.79, 164.3, 164.3, 1, lambda a, d: (0.6260 + 0.0040 * (a - 38.79), 0.9400 + 0.0045 * (d - 38.79)))
        # The sign's box.
        su = lambda a: 0.0066 * a + 0.29339
        s.front(-42.7, 42.7, 151.58, 162.34, 49.89, lambda a, z: (su(a), 0.00665 * z - 0.8184))
        for z, up in ((162.34, 1), (151.58, -1)):
            s.shelf(-42.7, 42.7, 49.89, 43.69, z, z, up, lambda a, d: (su(a), 0.0066 * d - 0.1391))
        for g in (-1, 1):
            s.cheek(g * 42.7, 43.69, 49.89, 151.58, 162.34, g, lambda d, z: (0.5950 + 0.0036 * (d - 43.69), 0.00661 * z - 0.81084))
        # The two steps under the roof, the blocks at the lower one's corners, and the roof.
        one, two = half(0.0134, 0.00414, 44.3), half(0.0134, 0.00405, 41.81)
        s.front(-44.3, 44.3, 150.69, 165.4, 44.3, lambda a, z: (one(a), 0.00414 * z - 0.56389))
        s.shelf(-44.3, 44.3, 44.3, 41.81, 165.4, 165.4, 1, lambda a, d: (one(a), 0.1215 + 0.0041 * (44.3 - d)), -41.81, 41.81)
        s.front(-41.81, 41.81, 164.07, 170.76, 41.81, lambda a, z: (two(a), 0.00405 * z - 0.65292))
        s.shelf(-41.81, 41.81, 41.81, 39.96, 170.76, 170.76, 1, lambda a, d: (two(a), 0.0400 + 0.0041 * (41.81 - d)), -39.96, 39.96)
        block = lambda z: 0.00739 * z - 0.30662
        s.front(38.22, 43.55, 162.51, 169.6, 43.55, lambda a, z: (block(z), 0.3530 + 0.0066 * (a - 38.22)))
        s.cheek(43.55, 38.22, 43.55, 162.51, 169.6, 1, lambda d, z: (block(z), 0.3530 + 0.0066 * (d - 38.22)))
        s.shelf(38.22, 43.55, 43.55, 38.22, 169.6, 169.6, 1, lambda a, d: (0.9000 + 0.0070 * (a - 38.22), 0.3530 + 0.0066 * (d - 38.22)))
        s.cheek(38.22, 41.81, 43.55, 165.4, 169.6, -1, lambda d, z: (block(z), 0.3530 + 0.0066 * (d - 38.22)))
        s.quad([(43.55, 38.22, 165.4), (41.81, 38.22, 165.4), (41.81, 38.22, 169.6), (43.55, 38.22, 169.6)], (0, -1, 0),
               [(block(z), 0.3530 + 0.0066 * (a - 38.22)) for a, z in ((43.55, 165.4), (41.81, 165.4), (41.81, 169.6), (43.55, 169.6))])
        s.front(-39.96, 39.96, 170.56, 177.0, 39.96, lambda a, z: (0.00554 * z - 0.21027, 0.7690 + 0.0028 * (a + 39.96)))
        roof = lambda a, d: (0.9968 - 0.00560 * d, 0.9930 - 0.0056 * abs(a))
        for g in (-1, 1):
            s.shelf(*sorted((0.0, g * 39.96)), 39.96, 4.1, 177.0, 180.2, 1, roof, *sorted((0.0, g * 4.1)))
        # The plinth.
        foot = half(0.4570, 0.00430, 51.27)
        s.front(-51.27, 51.27, 0.0, 5.6, 51.27, lambda a, z: (foot(a), 0.00434 * z + 0.0772))
        s.shelf(-51.27, 51.27, 51.27, 47.9, 5.6, 7.97, 1, lambda a, d: (foot(a), 0.1040 + 0.0050 * (51.27 - d)), -47.9, 47.9)
        s.shelf(-47.9, 47.9, 47.9, 44.6, 7.97, 7.97, 1, lambda a, d: (foot(a), 0.1205 + 0.0040 * (47.9 - d)), -44.6, 44.6)
        # The lamp's four bars.
        bar(s, -0.48, 0.48, 4.2, 5.4, 182.6, 195.6, lambda x, y: (0.6950 + 0.0200 * x, 0.0150 + 0.1900 * y), ends=False)
        if k == 0:
            # The notice, the badge, the lock and the handles.
            plate = lambda a, z: (0.7680 + (a + 32.3) / 24.0 * 0.1970, 0.4870 + (z - 83.0) / 27.4 * 0.2060)
            s.front(-32.3, -8.3, 83.0, 110.4, 46.05, plate)
            for g, a in ((-1, -32.3), (1, -8.3)):
                s.cheek(a, 45.66, 46.05, 83.0, 110.4, g, lambda d, z, a=a: plate(a, z))
            for g, z in ((-1, 83.0), (1, 110.4)):
                s.shelf(-32.3, -8.3, 46.05, 45.66, z, z, g, lambda a, d, z=z: plate(a, z))
            disc(s, 20.38, 96.2, 3.9, 45.84, 16, lambda x, y: (0.8120 + 0.0722 * x, 0.3710 + 0.0722 * y))
            disc(s, 5.08, 79.95, 1.5, 45.84, 8, lambda x, y: (0.9390 + 0.0170 * x, 0.4300 + 0.0170 * y))
            grip = lambda x, y: (0.9650 + 0.0260 * x, 0.2900 + 0.1400 * y)
            bar(s, 3.4, 4.3, 45.66, 47.5, 93.4, 106.9, grip)
            bar(s, -4.6, -3.7, 45.66, 47.1, 91.9, 101.4, grip)
    turned(mesh, [(5.2, 179.8), (4.3, 183.1)], 8, lambda i, e, f: (0.6520 + 0.0300 * e, 0.2180 + 0.0300 * f))
    turned(mesh, [(4.39, 183.1), (4.39, 195.6)], 8, lambda i, e, f: (0.7234 + 0.0657 * (i % 4 + e), 0.0180 + 0.2650 * f))
    turned(mesh, [(4.0, 195.45), (5.6, 195.46), (5.2, 197.0), (0.0, 199.43)], 8,
           lambda i, e, f: (0.6300 + 0.0300 * e, 0.1500 + 0.0400 * f))
    return mesh


def manifest(pack):
    """The box's [[model]] and lights, in place of this script's earlier ones; a fingerprint already given is kept."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    m = re.search(r'\[\[model\]\]\nid = "' + ID + r'"\n(fingerprint = "[^"]*"\n)?', t)
    mark = m.group(1) or '' if m else ''
    t = re.sub(r'\[\[model\]\]\nid = "' + ID + r'"\n.*?\n(?=\[\[(?!model\.lod))', '', t, flags=re.S)
    t = re.sub(r'\[\[light\]\]\nobject = "' + ID + r'"\n.*?\n(?=\[)', '', t, flags=re.S)
    t = re.sub(r'\[\[variant\.light\]\]\nobject = "' + ID + r'"\n.*?\n(?=\[|\Z)', '', t, flags=re.S)
    model = f'''[[model]]
id = "{ID}"
{mark}{CREDIT}
[[model.lod]]
file = "{OUT}/{ID}.gltf"

'''
    lamp = dict(offset='[0.0, 0.0, 3.21]', kelvin=12000, colour='[0.08, 0.60, 1.0]', brightness=260, size=0.12, reach=12.0, haze=4.0, presence=1.0)
    panes = [dict(offset=f'[{x}, {y}, 2.22]', kelvin=7500, colour='[0.72, 0.88, 1.0]', brightness=8, size=0.5, reach=5.0, haze=0.0)
             for x, y in ((0.0, -1.9), (1.9, 0.0), (0.0, 1.9), (-1.9, 0.0))]

    def light(table, at):
        rows = ''.join(f'{k} = {v}\n' for k, v in at.items())
        return f'[[{table}]]\nobject = "{ID}"\nwhere = "both"\n{rows}author = "Generated by {TOOL}"\ntool = "{TOOL}"\nlicense = "CC0-1.0"\n\n'
    at = t.find('\n[[variant')
    t = t[:at + 1] + model + light('light', {k: v for k, v in lamp.items() if k != 'colour'}) + t[at + 1:]
    open(path, 'w').write(t.rstrip('\n') + '\n\n' + ''.join(light('variant.light', l) for l in [lamp] + panes).rstrip('\n') + '\n')


if __name__ == '__main__':
    pack, model = sys.argv[1:3]
    F.TOOL, F.OUT, F.MATERIALS = TOOL, OUT, {'box': dict(picture='box', repeat=None)}
    if '--no-pictures' not in sys.argv:
        pictures(pack, model)
    path = os.path.join(pack, OUT, f'{ID}.gltf')
    print(F.write_gltf(path, box(), weld=True, final=False), 'triangles')
    doc = json.load(open(path))
    at = {i['uri']: k for k, i in enumerate(doc['images'])}
    mat = doc['materials'][0]
    for old in ('box_mr.png', 'box_ao.png'):
        doc['images'][at[old]]['uri'] = 'box_orm.png' if old == 'box_mr.png' else 'box_glow.png'
    mat['occlusionTexture'] = {'index': mat['pbrMetallicRoughness']['metallicRoughnessTexture']['index']}
    mat['emissiveTexture'] = {'index': at['box_ao.png']}
    mat['emissiveFactor'] = [1.0, 1.0, 1.0]
    json.dump(doc, open(path, 'w'), indent=1)
    lean_pictures.lean(path)
    manifest(pack)
