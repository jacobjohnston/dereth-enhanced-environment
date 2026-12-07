# townnet.py <retail pictures> <pack folder> [ids...] [--install]: paints the Town Network's brick walls, floors and dais coping anew,
# piece by piece
# where the player's own picture lays them, as weathered red brick with rounded, worn arrises standing proud of
# sunk mortar. Writes each picture's colour, normal, roughness, occlusion and height into <pack>/materials and
# prints its [[material]] block. Only the layout and each brick's mean tone come from the player's picture.
import os, re, subprocess, sys
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import grit as GRIT

# How deep a height map's 0 reaches at the deepest depth mapping, metres (as relief.py has it).
DEEPEST = 0.12
# Each wall picture: the metres it repeats over (width, height) and how many output texels a retail texel becomes.
WALLS = {
    '0x05002EA7': ((5.0, 6.0), 4),
    '0x05002EA9': ((1.667, 1.5), 2),
    '0x05002EAA': ((1.667, 1.5), 2),
    '0x05002EB9': ((2.0, 3.0), 2),
}
# The dais's coping, a soldier course over its top edge and down its face, painted as the walls are.
RIMS = {
    '0x05002EB0': ((1.918, 0.857), 4),
}
# Heights: the brick's face, the mortar between bricks (about 4.5 cm down at High, 2.3 cm at Medium).
FACE, MORTAR = 0.97, 0.6
# How far a worn arris rounds over, and how much more the worst wear eats, as shares of the brick's height.
ROUND, WEAR = 0.07, 0.06
# Retail texels each traced brick grows by: the tracer stops at the joint's dark edge, short of the mortar.
GROW = 1
# The mortar's colour, a dark sandy grey kept near the player's near-black joints.
MORTAR_RGB = np.array([30, 26, 23]) / 255

def read(path):
    w, h = map(int, subprocess.run(['magick', 'identify', '-format', '%w %h', path], capture_output=True, text=True, check=True).stdout.split())
    raw = subprocess.run(['magick', path, '-depth', '8', 'rgb:-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3).astype(np.float32) / 255

def write(path, a):
    a = np.clip(np.nan_to_num(a), 0, 1)
    if a.ndim == 2:
        a = np.dstack([a, a, a])
    if a.shape[2] == 3:
        a = np.dstack([a, np.ones(a.shape[:2], np.float32)])
    h, w = a.shape[:2]
    subprocess.run(['magick', '-define', 'png:exclude-chunks=date,time', '-size', f'{w}x{h}', '-depth', '8', 'rgba:-', path],
                   input=(a * 255 + 0.5).astype(np.uint8).tobytes(), check=True)

def noise(rng, shape, sx, sy=None):
    """Tiling noise of unit spread, blobs about sx texels across and sy up."""
    sy = sx if sy is None else sy
    h, w = shape
    n = rng.standard_normal(shape)
    fy = np.fft.fftfreq(h)[:, None]; fx = np.fft.rfftfreq(w)[None, :]
    a = np.fft.irfft2(np.fft.rfft2(n) * np.exp(-2 * np.pi ** 2 * ((sx * fx) ** 2 + (sy * fy) ** 2)), s=shape)
    return (a / (a.std() + 1e-9)).astype(np.float32)

def blur(a, sx, sy=None):
    sy = sx if sy is None else sy
    h, w = a.shape
    fy = np.fft.fftfreq(h)[:, None]; fx = np.fft.rfftfreq(w)[None, :]
    return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * np.pi ** 2 * ((sx * fx) ** 2 + (sy * fy) ** 2)), s=a.shape).astype(np.float32)

def spans(dark, least):
    """The runs of `dark` (wrapping round) longer than `least`: [(start, end)], end past start."""
    n = len(dark)
    if dark.all() or not dark.any():
        return []
    k = int(np.argmin(dark))                 # start the walk on a light place
    runs, start = [], None
    for i in range(k, k + n + 1):
        d = dark[i % n] if i < k + n else False
        if d and start is None:
            start = i
        elif not d and start is not None:
            if i - start >= least:
                runs.append((start, i))
            start = None
    return runs

def bricks(pic):
    """Each brick the picture lays, course by course: its rectangle in retail texels (past the edge where it wraps)
    and its mean colour."""
    L = pic.mean(2)
    h, w = L.shape
    t = 0.5 * (np.percentile(L, 10) + np.percentile(L, 55))
    dark = L < t * 0.8
    # Bed joints: rows mostly dark. Courses: what lies between them.
    beds = spans(dark.mean(1) > 0.5, 1)
    # The picture's top and bottom edge is a bed joint too: a wall's bottom course and the soldier course over it
    # meet there with no dark row between them.
    if not any(s0 <= 1 or e0 >= h - 1 for s0, e0 in beds):
        beds = sorted(beds + [(0, 0)])
    out = []
    for (a, _), (b, _) in zip(beds, beds[1:] + [(beds[0][0] + h, 0)]):
        ya = [e for s, e in beds if s == a][0]
        yb = b
        if yb - ya < 4:
            continue
        rows = np.arange(ya, yb) % h
        # Head joints: columns dark down most of the course's middle.
        mid = rows[max(0, len(rows) // 5): len(rows) - len(rows) // 5] if len(rows) > 5 else rows
        heads = spans(dark[mid].mean(0) > 0.6, 1)
        if not heads:
            continue
        runs = [(e0, s1) for (s0, e0), (s1, _) in zip(heads, heads[1:] + [(heads[0][0] + w, 0)])]
        # A joint drawn dark, grey, dark leaves a sliver between: that is mortar, not a brick.
        most = max(x1 - x0 for x0, x1 in runs)
        runs = [r for r in runs if r[1] - r[0] >= 0.4 * most]
        # A joint far wider than the others is one of the picture's dark bricks: lay a brick in it.
        gaps = [(a1, b0 + (w if b0 < a1 else 0)) for (_, a1), (b0, _) in zip(runs, runs[1:] + runs[:1])]
        jw = float(np.median([g1 - g0 for g0, g1 in gaps])) if gaps else 0
        runs += [(g0 + round(jw), g1 - round(jw)) for g0, g1 in gaps if g1 - g0 - 2 * jw >= 0.5 * most]
        for x0, x1 in runs:
            cols = np.arange(x0, x1) % w
            core = pic[np.ix_(rows, cols)].reshape(-1, 3)
            lum = core.mean(1)
            out.append(dict(rect=(x0, ya, x1, yb), rgb=core[lum >= np.percentile(lum, 30)].mean(0)))
    return out

def paint(id, pic, metres, scale, seed, laid=None):
    """The brick wall painted anew: colour, height, roughness and occlusion, at `scale` texels a retail texel."""
    rng = np.random.default_rng(seed)
    sh, sw = pic.shape[:2]
    H, W = sh * scale, sw * scale
    mx, my = metres[0] / W, metres[1] / H              # metres a texel, across and up
    tx = lambda m: m / mx; ty = lambda m: m / my       # metres as texels
    # Fields shared by every brick, in metres so they keep their size on any picture.
    mottle = noise(rng, (H, W), tx(0.035), ty(0.035))
    mottle2 = noise(rng, (H, W), tx(0.009), ty(0.009))
    mid = noise(rng, (H, W), tx(0.006), ty(0.006))
    drag = noise(rng, (H, W), tx(0.025), ty(0.0025))       # a wire-cut face's drag marks, running along the brick
    grain = noise(rng, (H, W), tx(0.002), ty(0.002))
    sand = noise(rng, (H, W), tx(0.0025), ty(0.0025))
    wavy = noise(rng, (H, W), tx(0.03), ty(0.03))
    wear = noise(rng, (H, W), tx(0.02), ty(0.02))
    pock = noise(rng, (H, W), tx(0.004), ty(0.004))
    spall = noise(rng, (H, W), tx(0.022), ty(0.022)) + 0.45 * mid
    streak = noise(rng, (H, W), tx(0.08), ty(0.6))
    bloom = noise(rng, (H, W), tx(0.12), ty(0.06))
    hgt = MORTAR + 0.025 * sand - 0.01 * np.abs(grain)
    rgb = np.ones((H, W, 3), np.float32) * MORTAR_RGB * (1 + 0.12 * sand[..., None])
    rough = 0.96 + 0.02 * sand
    inside = np.zeros((H, W), bool)
    face = np.zeros((H, W), np.float32)    # 0 at the joint, 1 well onto the face: where the wear shows
    yy, xx = np.mgrid[0:H, 0:W]
    for b in (laid if laid is not None else bricks(pic)):
        x0, y0, x1, y1 = [(v + g) * scale for v, g in zip(b['rect'], (-GROW, -GROW, GROW, GROW))]
        least = min((y1 - y0) * my, (x1 - x0) * mx)
        R, E = ROUND * least, WEAR * least
        # Each brick its own, but all of them close to where the player's picture has them.
        X = np.arange(x0 - 2, x1 + 2); Y = np.arange(y0 - 2, y1 + 2)
        gy, gx = np.meshgrid(Y, X, indexing='ij')
        iy, ix = gy % H, gx % W
        # Distances to the brick's sides, metres; its corners rounded over.
        dx = np.minimum(gx + 0.5 - x0, x1 - gx - 0.5) * mx
        dy = np.minimum(gy + 0.5 - y0, y1 - gy - 0.5) * my
        rc = R * 1.6
        cx, cy = np.maximum(rc - dx, 0), np.maximum(rc - dy, 0)
        d = np.where((cx > 0) & (cy > 0), rc - np.hypot(cx, cy), np.minimum(dx, dy))
        # Worn arrises: the wear eats the edge unevenly, deepest at the corners, with a chip here and there.
        corner = np.clip(1 - np.minimum(dx, dy) / 0.03, 0, 1) * np.clip(1 - np.maximum(dx, dy) / 0.06, 0, 1)
        eaten = E * (0.35 + 0.45 * np.clip(wear[iy, ix] * 0.5 + 0.5, 0, 1) + 0.6 * corner * rng.uniform(0.3, 1))
        eaten += 0.4 * E * np.clip(pock[iy, ix] - 1.6, 0, None)
        de = d - eaten
        s = np.clip(de / R, 0, 1)
        prof = np.sqrt(1 - (1 - s) ** 2)
        tilt = rng.uniform(-1, 1, 2) * 0.012
        u = (gx - x0) / max(1, x1 - x0) - 0.5; v = (gy - y0) / max(1, y1 - y0) - 0.5
        top = FACE + rng.uniform(-0.02, 0.012) + tilt[0] * u + tilt[1] * v + 0.012 * wavy[iy, ix] + 0.007 * mid[iy, ix] - 0.006 * np.abs(grain[iy, ix])
        # Pits where grit and air burned out in the firing.
        top = top - 0.04 * np.clip(pock[iy, ix] - 2.0, 0, 1) - 0.012 * np.clip(drag[iy, ix] - 0.6, 0, None)
        # Spalled faces: a shallow, ragged scar where the fired skin came away.
        sp = rng.random() < 0.35
        scar = np.clip((spall[iy, ix] - (1.1 if sp else 9)) * 5, 0, 1) * np.clip(de / 0.01, 0, 1)
        top = top - 0.045 * scar
        hb = MORTAR + (top - MORTAR) * prof
        on = de > 0
        cur = hgt[iy, ix]
        take = on & (hb > cur)
        hgt[iy, ix] = np.where(take, hb, cur)
        inside[iy, ix] |= on
        face[iy, ix] = np.where(take, s, face[iy, ix])
        # Colour: the player's tone for this brick, turned toward fired red clay and weathered.
        tone = b['rgb']
        lum = float(tone @ np.array([0.3, 0.55, 0.15]))
        # A brick red of the same brightness, each brick drawn from a kiln's spread: red, orange-red, purple-brown.
        kiln = [np.array([0.6, 0.19, 0.16]), np.array([0.64, 0.26, 0.16]), np.array([0.48, 0.18, 0.19])]
        clay = kiln[rng.choice(3, p=[0.55, 0.25, 0.2])] * (lum / 0.2)
        base = 0.65 * tone + 0.35 * clay
        base = base * rng.uniform(0.92, 1.08) * np.array([1, rng.uniform(0.94, 1.08), rng.uniform(0.9, 1.05)])
        c = base[None, None, :] * (1 - 0.06 * np.clip(drag[iy, ix] - 0.6, 0, None) + 0.1 * mottle[iy, ix] + 0.08 * mottle2[iy, ix] + 0.05 * mid[iy, ix] + 0.08 * sand[iy, ix])[..., None]
        # Dark fire flashing at one end of some bricks.
        if rng.random() < 0.3:
            end = (u + 0.5) if rng.random() < 0.5 else (0.5 - u)
            c = c * (1 - 0.35 * np.clip(end * 3 - 2, 0, 1))[..., None]
        # Worn arrises and scars show paler, dustier clay.
        dust = np.array([0.55, 0.36, 0.3]) * (lum / 0.2) ** 0.6
        k = (0.55 * (1 - s) ** 2 + 0.6 * scar)[..., None]
        c = c * (1 - k) + dust * k
        # Dark specks of iron and pale grains of sand fired in.
        c = c * (1 - 0.35 * np.clip(pock[iy, ix] - 2.2, 0, 1))[..., None]
        rgb[iy, ix] = np.where(take[..., None], c, rgb[iy, ix])
        rough[iy, ix] = np.where(take, 0.86 + 0.05 * scar + 0.03 * grain[iy, ix], rough[iy, ix])
    # Weathering over the whole wall: grime run down from the joints, and a faint bloom of salt here and there.
    rgb *= (1 - 0.12 * np.clip(streak, 0, None))[..., None]
    salt = np.clip(bloom - 1.6, 0, 1) * (0.5 + 0.5 * np.clip(sand, 0, 1))
    rgb = rgb * (1 - 0.18 * salt[..., None]) + np.array([0.42, 0.38, 0.36]) * 0.18 * salt[..., None]
    # Occlusion: sunk joints and the foot of each rounded arris catch less light.
    around = blur(hgt, tx(0.012), ty(0.012))
    occ = np.clip(1 - 2.2 * np.clip(around - hgt, 0, None) - 0.35 * np.clip(FACE - hgt, 0, None), 0.35, 1)
    return rgb, hgt, rough, occ

# Each floor picture: the metres it repeats over, output texels a retail texel, and how it is laid.
FLOORS = {
    '0x05002EA8': ((3.333, 3.333), 2, 'slate'),
    '0x05002EAB': ((3.34, 3.34), 2, 'setts'),
}

def window(H, W, y0, y1, x0, x1):
    Y, X = np.arange(y0, y1), np.arange(x0, x1)
    gy, gx = np.meshgrid(Y, X, indexing='ij')
    return gy, gx, gy % H, gx % W

def slate(pic, metres, scale, seed):
    """Big slate flags, one where each of the picture's tiles lies: cleft faces in shallow layers, worn and chipped
    arrises, set in pale grout a little below them."""
    rng = np.random.default_rng(seed)
    sh, sw = pic.shape[:2]
    H, W = sh * scale, sw * scale
    mx, my = metres[0] / W, metres[1] / H
    tx = lambda m: m / mx; ty = lambda m: m / my
    L = pic.mean(2)
    bright = L > np.percentile(L, 97)
    rows = [((a + b) // 2) for a, b in spans(bright.mean(1) > 0.5, 1)]
    cols = [((a + b) // 2) for a, b in spans(bright.mean(0) > 0.5, 1)]
    grout_rgb = np.array([88, 86, 82]) / 255
    sand = noise(rng, (H, W), tx(0.003)); fine = noise(rng, (H, W), tx(0.0015))
    hgt = 0.86 + 0.02 * sand
    rgb = np.ones((H, W, 3), np.float32) * grout_rgb * (1 + 0.15 * sand[..., None])
    rough = 0.92 + 0.03 * sand
    for (ya, yb) in zip(rows, rows[1:] + [rows[0] + sh]):
        for (xa, xb) in zip(cols, cols[1:] + [cols[0] + sw]):
            gap = 1.0                         # retail texels of grout each side of the line
            y0, y1, x0, x1 = [round(v * scale) for v in (ya + gap, yb - gap, xa + gap, xb - gap)]
            gy, gx, iy, ix = window(H, W, y0, y1, x0, x1)
            dx = np.minimum(gx + 0.5 - x0, x1 - gx - 0.5) * mx
            dy = np.minimum(gy + 0.5 - y0, y1 - gy - 0.5) * my
            d = np.minimum(dx, dy)
            h, w = gy.shape
            # The flag's own fields: cleft layers and a grain running at a slant, as slate splits.
            ang = rng.uniform(0.35, 0.75)
            def streaks(along, across):
                n = noise(rng, (2 * h, 2 * w), tx(along), ty(across))
                from scipy.ndimage import rotate
                n = rotate(n, np.degrees(ang), reshape=False, mode='wrap')
                return n[h // 2: h // 2 + h, w // 2: w // 2 + w]
            grain = 0.6 * streaks(0.06, 0.006) + 0.4 * noise(rng, (h, w), tx(0.01))
            layer = noise(rng, (h, w), tx(0.25)) + 0.5 * noise(rng, (h, w), tx(0.08))
            step = np.floor(layer * 1.6) / 1.6
            terrace = step + 0.6 * np.clip((layer * 1.6 - np.floor(layer * 1.6) - 0.85) / 0.15, 0, 1) / 1.6
            chip = np.clip(noise(rng, (h, w), tx(0.01)) - 1.3, 0, None) * 0.006
            R = 0.006
            de = d - 0.003 * (0.5 + 0.5 * noise(rng, (h, w), tx(0.03))) - chip
            sprof = np.sqrt(1 - (1 - np.clip(de / R, 0, 1)) ** 2)
            top = 0.97 + 0.012 * terrace + 0.004 * grain + 0.003 * fine[iy, ix]
            hb = 0.86 + (top - 0.86) * sprof
            on = de > 0
            hgt[iy, ix] = np.where(on, hb, hgt[iy, ix])
            tone = pic[np.ix_(np.arange(ya + 3, yb - 3) % sh, np.arange(xa + 3, xb - 3) % sw)].reshape(-1, 3).mean(0)
            base = 0.9 * tone * rng.uniform(0.92, 1.08) * np.array([1, rng.uniform(0.98, 1.03), rng.uniform(0.99, 1.06)])
            # Slate's colour: dark grey with paler bands along the grain, rust in its seams, scuffed paler where walked.
            walk = np.clip(noise(rng, (h, w), tx(0.4)) * 0.5, -0.5, 1)
            c = base[None, None] * (1 + 0.07 * grain + 0.025 * terrace + 0.05 * sand[iy, ix] + 0.035 * walk)[..., None]
            rust = np.clip(streaks(0.2, 0.01) - 1.8, 0, 1)
            c = c * (1 - 0.3 * rust[..., None]) + np.array([0.3, 0.2, 0.13]) * 0.3 * rust[..., None]
            c = c * (1 - 0.25 * (1 - sprof))[..., None]
            rgb[iy, ix] = np.where(on[..., None], c, rgb[iy, ix])
            rough[iy, ix] = np.where(on, 0.8 - 0.08 * np.clip(walk, 0, 1) + 0.04 * grain, rough[iy, ix])
    around = blur(hgt, tx(0.01))
    occ = np.clip(1 - 3 * np.clip(around - hgt, 0, None), 0.45, 1)
    return rgb, hgt, rough, occ

def dips(profile, gap, rise):
    """Where a light profile dips to a joint: its local lows at least `gap` apart and `rise` below what is round them."""
    from scipy.signal import find_peaks
    return list(find_peaks(-ndimage.gaussian_filter1d(profile, 0.8), distance=gap, prominence=rise)[0])

def sett_layout(pic):
    """The cobble floor's pieces: (rect in retail texels, mean colour, 'brick' or 'sett'). The frame's header bricks
    and the setts in their columns, each joint where the picture's light dips."""
    L = pic.mean(2)
    sh, sw = L.shape
    red = (pic[..., 0] > pic[..., 1] * 1.8) & (pic[..., 0] > 0.12)
    t = next(i for i in range(sh // 2) if red[i, sw // 5: 4 * sw // 5].mean() < 0.1)
    out = []
    def piece(x0, y0, x1, y1, kind):
        if x1 - x0 < 3 or y1 - y0 < 3:
            return
        core = pic[np.ix_(np.arange(y0, y1) % sh, np.arange(x0, x1) % sw)].reshape(-1, 3)
        out.append(((x0, y0, x1, y1), core.mean(0), kind))
    # The frame: a course of header bricks along each side, joints where the light dips across it.
    for y0, y1 in ((0, t), (sh - t, sh)):
        xs = [0] + dips(L[y0:y1, t:sw - t].mean(0), 8, 0.02) + [sw - 2 * t]
        for a, b in zip(xs, xs[1:]):
            piece(t + a + 1, y0, t + b - 1, y1 - 1, 'brick')
    for x0, x1 in ((0, t), (sw - t, sw)):
        ys = [0] + dips(L[t:sh - t, x0:x1].mean(1), 8, 0.02) + [sh - 2 * t]
        for a, b in zip(ys, ys[1:]):
            piece(x0, t + a + 1, x1 - 1, t + b - 1, 'brick')
    for x0, y0 in ((0, 0), (sw - t, 0), (0, sh - t), (sw - t, sh - t)):
        piece(x0, y0, x0 + t - 1, y0 + t - 1, 'brick')
    # The tiles: square slates in the columns where the light dips between them, each column's joints a tile's
    # width apart from where the picture has its first.
    i0, i1 = t + 4, sh - t - 4
    cols = [i0] + [i0 + c for c in dips(L[i0:i1, i0:i1].mean(0), 8, 0.015)] + [i1]
    for a, b in zip(cols, cols[1:]):
        if b - a < 6:
            continue
        side = b - a
        first = dips(L[i0:i1, a + 1:b - 1].mean(1), 9, 0.012)
        start = i0 + (first[0] % side if first else 0)
        rows = [i0] + list(range(start if start > i0 + 3 else start + side, i1 - 3, side)) + [i1]
        for c, d in zip(rows, rows[1:]):
            piece(a, c, b, d, 'sett')
    return out

def setts(pic, metres, scale, seed):
    """Square slates in the picture's columns inside a frame of header bricks, each set at its own height and tilt,
    in deep dark joints."""
    rng = np.random.default_rng(seed)
    sh, sw = pic.shape[:2]
    H, W = sh * scale, sw * scale
    mx, my = metres[0] / W, metres[1] / H
    tx = lambda m: m / mx
    sand = noise(rng, (H, W), tx(0.003)); fine = noise(rng, (H, W), tx(0.0015))
    speck = noise(rng, (H, W), tx(0.0012)); dirt = noise(rng, (H, W), tx(0.02)); wob = noise(rng, (H, W), tx(0.012))
    hgt = 0.5 + 0.03 * sand
    rgb = np.ones((H, W, 3), np.float32) * np.array([22, 19, 16]) / 255 * (1 + 0.2 * sand[..., None] + 0.1 * dirt[..., None])
    rough = 0.95 + 0.02 * sand
    for (x0, y0, x1, y1), tone, kind in sett_layout(pic):
        x0, y0, x1, y1 = x0 * scale, y0 * scale, x1 * scale, y1 * scale
        gy, gx, iy, ix = window(H, W, y0 - 2, y1 + 2, x0 - 2, x1 + 2)
        dx = np.minimum(gx + 0.5 - x0, x1 - gx - 0.5) * mx
        dy = np.minimum(gy + 0.5 - y0, y1 - gy - 0.5) * my
        least = min((x1 - x0) * mx, (y1 - y0) * my)
        rc = 0.06 * least if kind == 'sett' else 0.1 * least
        cx, cy = np.maximum(rc - dx, 0), np.maximum(rc - dy, 0)
        d = np.where((cx > 0) & (cy > 0), rc - np.hypot(cx, cy), np.minimum(dx, dy))
        if kind == 'brick':
            R = 0.07 * least
            de = d - 0.05 * least * (0.5 + 0.5 * np.clip(wob[iy, ix] * 0.5 + 0.5, 0, 1))
            prof = np.sqrt(1 - (1 - np.clip(de / R, 0, 1)) ** 2)
            hb = 0.5 + (0.95 + rng.uniform(-0.02, 0.01) + 0.006 * fine[iy, ix] - 0.5) * prof
            lum = float(tone @ np.array([0.3, 0.55, 0.15]))
            base = 0.65 * tone + 0.35 * np.array([0.6, 0.19, 0.16]) * (lum / 0.2)
            c = base[None, None] * (1 + 0.1 * dirt[iy, ix] + 0.08 * sand[iy, ix])[..., None]
            c = c * (1 - 0.4 * (1 - np.clip(de / R, 0, 1)) ** 2)[..., None]
            r = 0.86 + 0.03 * sand[iy, ix]
        else:
            # A square slate set a little unevenly: its own height and tilt, cleft flat, its arrises worn round.
            de = d - 0.002 - 0.004 * np.clip(wob[iy, ix] * 0.5 + 0.5, 0, 1)
            R = 0.006
            prof = np.sqrt(1 - (1 - np.clip(de / R, 0, 1)) ** 2)
            u = (gx - x0) / max(1, x1 - x0) - 0.5; v = (gy - y0) / max(1, y1 - y0) - 0.5
            # Set unevenly: each slate slopes its own way, one edge sunk well below the other.
            way, fall = rng.uniform(0, 2 * np.pi), rng.uniform(0.07, 0.15)
            lean = fall * (np.cos(way) * u + np.sin(way) * v)
            top = rng.uniform(0.84, 0.9) + lean + 0.006 * fine[iy, ix] + 0.004 * dirt[iy, ix]
            hb = 0.5 + (top - 0.5) * prof
            base = tone * rng.uniform(0.8, 1.25)
            base = 0.55 * base + 0.45 * base.mean() * np.array([0.97, 1.0, 1.06])
            c = base[None, None] * (1 + 0.08 * speck[iy, ix] + 0.05 * sand[iy, ix] + 0.06 * dirt[iy, ix])[..., None]
            c = c * (1 + 0.25 * (1 - prof) ** 3)[..., None]
            r = 0.7 + 0.08 * sand[iy, ix]
        on = de > 0
        take = on & (hb > hgt[iy, ix])
        hgt[iy, ix] = np.where(take, hb, hgt[iy, ix])
        rgb[iy, ix] = np.where(take[..., None], c, rgb[iy, ix])
        rough[iy, ix] = np.where(take, r, rough[iy, ix])
    around = blur(hgt, tx(0.012))
    occ = np.clip(1 - 2.0 * np.clip(around - hgt, 0, None) - 0.3 * np.clip(0.9 - hgt, 0, None), 0.35, 1)
    return rgb, hgt, rough, occ

def bond(tones, rng, side=512, courses=26, across=9):
    """A plain running bond `side` texels square, `courses` courses of `across` bricks, each brick a tone from
    `tones`: a brick vault's picture, laid as the Town Network's walls are."""
    out = []
    pitch, length = side / courses, side / across
    for r in range(courses):
        y0, y1 = round(r * pitch), round((r + 1) * pitch) - 2
        shift = length / 2 if r % 2 else 0
        for k in range(across):
            x0 = round(shift + k * length) + 2
            x1 = round(shift + (k + 1) * length) - 2
            out.append(dict(rect=(x0, y0, x1, y1), rgb=tones[rng.integers(len(tones))]))
    return out

def vault(src, out, seed=4199):
    """The brick vault's maps, a running bond 4.14 m by 3.9 m, its bricks' tones drawn from the main wall's."""
    rng = np.random.default_rng(seed)
    tones = [b['rgb'] for b in bricks(read(os.path.join(src, '0x05002EA7.png')))]
    metres = (4.14, 3.9)
    laid = bond(tones, rng)
    blank = np.zeros((512, 512, 3), np.float32)
    rgb, hgt, rough, occ = paint('vault', blank, metres, 2, seed, laid)
    os.makedirs(out, exist_ok=True)
    write(f'{out}/brick_albedo.png', np.clip(rgb, 0, 1))
    write(f'{out}/brick_normal.png', normal(hgt, metres))
    # glTF's metal and roughness picture: roughness in green, no metal in blue.
    write(f'{out}/brick_mr.png', np.dstack([np.zeros_like(rough), rough, np.zeros_like(rough)]))
    write(f'{out}/brick_occlusion.png', occ)
    return metres

def tile(src, out, seed=4211, side=1024):
    """The vaults' dark glazed tile, 1.5 m square: ten tiles 15 by 7.5 cm across, twenty courses in a running bond,
    each tile's glaze a little its own, cushioned at the edges, in dark grout."""
    rng = np.random.default_rng(seed)
    metres = (1.5, 1.5)
    H = W = side
    mx, my = metres[0] / W, metres[1] / H
    tx = lambda m: m / mx
    sand = noise(rng, (H, W), tx(0.0015)); wave = noise(rng, (H, W), tx(0.04)); fine = noise(rng, (H, W), tx(0.003))
    grime = noise(rng, (H, W), tx(0.08))
    hgt = 0.9 + 0.01 * sand
    rgb = np.ones((H, W, 3), np.float32) * np.array([0.13, 0.125, 0.12]) * (1 + 0.15 * sand[..., None])
    rough = 0.9 + 0.03 * sand
    courses, across = 20, 10
    pitch, length = H / courses, W / across
    grout = 0.0025                                      # metres of grout each side of a tile
    for r in range(courses):
        y0, y1 = r * pitch, (r + 1) * pitch
        shift = length / 2 if r % 2 else 0
        for k in range(-1, across):
            x0, x1 = shift + k * length, shift + (k + 1) * length
            Y = np.arange(int(y0), int(np.ceil(y1))); X = np.arange(int(x0), int(np.ceil(x1)))
            gy, gx = np.meshgrid(Y, X, indexing='ij')
            iy, ix = gy % H, gx % W
            dx = np.minimum(gx + 0.5 - x0, x1 - gx - 0.5) * mx - grout
            dy = np.minimum(gy + 0.5 - y0, y1 - gy - 0.5) * my - grout
            rc = 0.006
            cx, cy = np.maximum(rc - dx, 0), np.maximum(rc - dy, 0)
            d = np.where((cx > 0) & (cy > 0), rc - np.hypot(cx, cy), np.minimum(dx, dy))
            on = d > 0
            # A cushion: rounded over the last 5 mm, the glaze a touch wavy.
            s_ = np.clip(d / 0.005, 0, 1)
            prof = np.sqrt(1 - (1 - s_) ** 2)
            hb = 0.9 + (0.985 + 0.004 * wave[iy, ix] - 0.9) * prof
            # Each tile's glaze: charcoal, some a little blue or green, a few nearly black.
            base = np.array([0.075, 0.08, 0.088]) * rng.uniform(0.75, 1.2)
            base = base * np.array([1, rng.uniform(0.96, 1.06), rng.uniform(0.95, 1.1)])
            c = base[None, None] * (1 + 0.06 * wave[iy, ix] + 0.04 * fine[iy, ix])[..., None]
            # The glaze thins over the cushion and shows paler at the very edge; a chip now and then shows the body.
            c = c * (1 + 0.35 * (1 - s_) ** 3)[..., None]
            if rng.random() < 0.04:
                cxy = (rng.uniform(x0, x1), rng.choice([y0 + 2, y1 - 2]))
                chip = np.hypot(gx - cxy[0], gy - cxy[1]) < rng.uniform(2, 5)
                c = np.where(chip[..., None], np.array([0.42, 0.38, 0.33]), c)
                hb = np.where(chip, hb - 0.03, hb)
            r_ = 0.3 + 0.05 * np.clip(fine[iy, ix], -1, 1) + 0.25 * (1 - s_)
            take = on & (hb > hgt[iy, ix])
            hgt[iy, ix] = np.where(take, hb, hgt[iy, ix])
            rgb[iy, ix] = np.where(take[..., None], c, rgb[iy, ix])
            rough[iy, ix] = np.where(take, r_, rough[iy, ix])
    # Soot and damp over the whole, heaviest in the grout.
    rgb = rgb * (1 - 0.12 * np.clip(grime, 0, None))[..., None]
    around = blur(hgt, tx(0.004))
    occ = np.clip(1 - 4 * np.clip(around - hgt, 0, None), 0.5, 1)
    os.makedirs(out, exist_ok=True)
    write(f'{out}/tile_albedo.png', np.clip(rgb, 0, 1))
    write(f'{out}/tile_normal.png', normal(hgt, metres))
    write(f'{out}/tile_mr.png', np.dstack([np.zeros_like(rough), np.clip(rough, 0, 1), np.zeros_like(rough)]))
    write(f'{out}/tile_occlusion.png', occ)
    return metres

def normal(hgt, metres):
    H, W = hgt.shape
    mx, my = metres[0] / W, metres[1] / H
    A = (hgt - 1) * DEEPEST
    sx = (np.roll(A, -1, 1) - np.roll(A, 1, 1)) / (2 * mx)
    sy = (np.roll(A, -1, 0) - np.roll(A, 1, 0)) / (2 * my)
    nx, ny = -sx, sy
    l = np.sqrt(nx * nx + ny * ny + 1)
    return np.dstack([nx / l / 2 + 0.5, ny / l / 2 + 0.5, 1 / l / 2 + 0.5])

def make(id, src, pack, seed):
    pic = read(os.path.join(src, f'{id}.png'))
    if id in WALLS or id in RIMS:
        metres, scale = WALLS.get(id) or RIMS[id]
        rgb, hgt, rough, occ = paint(id, pic, metres, scale, seed)
        gname, how = 'clay', 'brick by brick'
    else:
        metres, scale, kind = FLOORS[id]
        rgb, hgt, rough, occ = (slate if kind == 'slate' else setts)(pic, metres, scale, seed)
        gname, how = 'stone', 'flag by flag' if kind == 'slate' else 'stone by stone'
    out = os.path.join(pack, 'materials')
    srgb = np.clip(rgb, 0, 1)
    write(f'{out}/{id}_albedo.png', srgb)
    write(f'{out}/{id}_normal.png', normal(hgt, metres))
    write(f'{out}/{id}_roughness.png', rough)
    write(f'{out}/{id}_occlusion.png', occ)
    write(f'{out}/{id}_height.png', hgt)
    gr = [GRIT.repeats(metres[0]), GRIT.repeats(metres[1])]
    return f'''
[[material]]
texture = "{id}"
base_color = "materials/{id}_albedo.png"
normal = "materials/{id}_normal.png"
roughness = "materials/{id}_roughness.png"
occlusion = "materials/{id}_occlusion.png"
height = "materials/{id}_height.png"
damp = 0.0
grit = "grit/{gname}.png"
grit_repeat = [{gr[0]}, {gr[1]}]
author = "Painted anew {how} by townnet.py, laid as the player's own picture lays them"
tool = "townnet.py"
license = "CC0-1.0"
'''

def install(pack, blocks):
    """Puts each block in place of its picture's [[material]] in pack/manifest.toml, keeping the old block's fingerprint,
    and removes the old block's own files."""
    path = os.path.join(pack, 'manifest.toml')
    text = open(path).read()
    parts = text.split('\n[[')
    for id, block in blocks.items():
        hit = [i for i, p in enumerate(parts) if p.startswith('material]]\n') and f'texture = "{id}"' in p.split('\n')[1]]
        if not hit:
            sys.exit(f'townnet.py: {id} has no [[material]] in {path}')
        old = parts[hit[0]]
        fp = next((l for l in old.split('\n') if l.startswith('fingerprint = ')), None)
        new = block.strip('\n')[2:]
        if fp:
            new = new.replace(f'texture = "{id}"\n', f'texture = "{id}"\n{fp}\n', 1)
        for l in old.split('\n'):
            m = re.match(r'\w+ = "(materials/[^"]+)"', l)
            if m and m[1] not in new and os.path.exists(os.path.join(pack, m[1])):
                os.remove(os.path.join(pack, m[1]))
        parts[hit[0]] = new + ('\n' if old.endswith('\n') else '')
    open(path, 'w').write('\n[['.join(parts))

if __name__ == '__main__':
    args = sys.argv[1:]
    put = '--install' in args
    src, pack, *ids = [a for a in args if a != '--install']
    os.makedirs(os.path.join(pack, 'materials'), exist_ok=True)
    blocks = {}
    every = list(WALLS) + list(FLOORS) + list(RIMS)
    for id in ids or every:
        blocks[id] = make(id, src, pack, 4100 + every.index(id))
        print(blocks[id], flush=True)
    if put:
        install(pack, blocks)
