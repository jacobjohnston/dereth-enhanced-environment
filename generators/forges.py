# The five crafting forges built anew as dwarven forges: the Lockpick, Fletching, Salvaging, Alchemy
# and Cooking Forges (setups 0x02001248 to 0x0200124C), in retail's outline and size. Granite blocks,
# fired brick, hammered iron and bronze, glowing coals and an alchemist's green brew. Their shapes are
# drawn from measurements alone and their pictures from code, so no retail vertex or pixel is kept.
# Needs Python with numpy, and ImageMagick (`magick`).
# forges.py <pack folder>
import json, os, re, subprocess, sys, zlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quantise  # noqa: E402
import lean_pictures  # noqa: E402

TOOL = 'forges.py'
OUT = 'forges'


# --- Pictures ---------------------------------------------------------------------------------

def hexc(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def noise(rng, shape, beta, lo, hi):
    """Noise that repeats across the picture, its power falling with frequency, between bands in cycles."""
    h, w = shape
    fy, fx = np.meshgrid(np.fft.fftfreq(h) * h, np.fft.fftfreq(w) * w, indexing='ij')
    r = np.hypot(fy, fx)
    amp = np.where((r >= max(lo, 1)) & (r <= hi), 1 / np.maximum(r, 1) ** (beta / 2), 0)
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal(shape)) * amp).real
    return ((a - a.mean()) / (a.std() + 1e-9)).astype(np.float32)


def cells(rng, count, n):
    """Repeating Worley cells: distance to the nearest seed and to the edge, in cells, and which seed."""
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    grid = np.stack(np.meshgrid(np.arange(count), np.arange(count)), -1).reshape(-1, 2)
    seeds = (rng.random((count * count, 2)) * 0.8 + 0.1 + grid) / count
    first = np.full((n, n), 9.0, np.float32); second = first.copy(); which = np.zeros((n, n), np.int32)
    for i, (sx, sy) in enumerate(seeds):
        d = np.hypot(((x - sx + 0.5) % 1) - 0.5, ((y - sy + 0.5) % 1) - 0.5).astype(np.float32)
        closer = d < first
        second = np.where(closer, first, np.minimum(second, d))
        which = np.where(closer, i, which)
        first = np.where(closer, d, first)
    return first * count, (second - first) * count, which


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def courses(n, repeat, height, lengths, rng, bond):
    """Blocks laid in courses across a repeating square: each pixel's distance to its block's edge, in
    metres, and the block it lies in. `lengths` gives each course's blocks, or `bond` halves a fixed one."""
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * repeat
    rows = int(round(repeat / height))
    edge = np.zeros((n, n), np.float32); block = np.zeros((n, n), np.int32)
    for c in range(rows):
        on = (y >= c * height) & (y < (c + 1) * height)
        if bond:
            joints = np.arange(0, repeat, lengths) + (lengths / 2 if c % 2 else 0)
        else:
            parts = []
            while sum(parts) < repeat - 0.3:
                parts.append(rng.uniform(*lengths))
            parts = np.array(parts) * repeat / sum(parts)
            joints = (np.concatenate([[0], np.cumsum(parts)[:-1]]) + rng.uniform(0, repeat)) % repeat
        joints = np.sort(joints % repeat)
        dx = np.abs(((x[on][:, None] - joints[None, :]) + repeat / 2) % repeat - repeat / 2)
        dy = np.minimum(y[on] - c * height, (c + 1) * height - y[on])
        edge[on] = np.minimum(dx.min(1), dy)
        k = np.searchsorted(joints, x[on]) % len(joints)
        block[on] = c * 100 + k
    return edge, block


def granite(rng):
    """Dark blue-grey granite in dressed blocks of four lengths, a quarter metre high, thin dark joints."""
    n, repeat = 1024, 2.0
    edge, block = courses(n, repeat, 0.25, (0.38, 0.8), rng, False)
    tone = rng.uniform(0.86, 1.08, block.max() + 1)[block]
    face = smooth((edge - 0.006) / 0.03)
    lumps = noise(rng, (n, n), 2.6, 2, 40)
    fine = noise(rng, (n, n), 1.0, 80, 500)
    H = np.where(edge < 0.006, 0.0, 0.35 + 0.65 * face) + 0.05 * lumps * face
    base = hexc('#3b3f44') * tone[..., None] * (1 + 0.1 * lumps[..., None])
    dark = np.clip(fine - 1.1, 0, 1)[..., None]
    pale = np.clip(-fine - 1.5, 0, 1)[..., None]
    warm = np.clip(noise(rng, (n, n), 0.8, 120, 500) - 1.6, 0, 1)[..., None]
    c = base * (1 - 0.7 * dark) + hexc('#8c8e92') * pale * 0.6 + (hexc('#6c5a50') - base) * warm * 0.5
    c = np.where((edge < 0.006)[..., None], hexc('#33312d'), c)
    rough = np.where(edge < 0.006, 0.95, 0.72 + 0.06 * fine)
    ao = np.where(edge < 0.006, 0.55, 0.75 + 0.25 * face)
    return dict(repeat=repeat, depth=0.012, albedo=c, H=H, rough=rough, metal=0 * H, ao=ao, edge=edge, joint=0.006)


def brick(rng):
    """Fired brick, deep red-brown to burnt, a quarter metre long and three inches high, in running bond."""
    n, repeat = 512, 1.2
    edge, block = courses(n, repeat, 0.075, 0.24, rng, True)
    picks = np.array([hexc(h) for h in ('#5a2e24', '#43271f', '#2f1f1b', '#66402c', '#4e2a20')])
    choice = rng.choice(len(picks), block.max() + 1, p=[0.32, 0.25, 0.13, 0.15, 0.15])
    tone = rng.uniform(0.85, 1.1, block.max() + 1)
    mott = noise(rng, (n, n), 1.8, 4, 120)
    fine = noise(rng, (n, n), 1.0, 60, 250)
    face = smooth((edge - 0.005) / 0.012)
    H = np.where(edge < 0.005, 0.0, 0.3 + 0.7 * face) + 0.04 * mott * face - 0.05 * np.clip(fine - 1.2, 0, 1)
    c = picks[choice][block] * tone[block][..., None] * (1 + 0.08 * mott[..., None] + 0.04 * fine[..., None])
    c = np.where((edge < 0.005)[..., None], hexc('#4a443c') * (1 + 0.1 * fine[..., None]), c)
    rough = np.where(edge < 0.005, 0.95, 0.82)
    ao = np.where(edge < 0.005, 0.6, 0.8 + 0.2 * face)
    return dict(repeat=repeat, depth=0.01, albedo=c, H=H, rough=rough, metal=0 * H, ao=ao, edge=edge, joint=0.005)


def greenbrick(rng):
    """Grey-green stone bricks of three lengths, a tenth of a metre high, in thick white grout."""
    n, repeat = 512, 1.2
    edge, block = courses(n, repeat, 0.1, (0.18, 0.4), rng, False)
    picks = np.array([hexc(h) for h in ('#55706a', '#48615b', '#60786e', '#3e534e', '#5a6c60')])
    choice = rng.choice(len(picks), block.max() + 1)
    tone = rng.uniform(0.88, 1.1, block.max() + 1)
    mott = noise(rng, (n, n), 1.8, 4, 120)
    fine = noise(rng, (n, n), 1.0, 60, 250)
    grout = edge < 0.007
    face = smooth((edge - 0.007) / 0.015)
    H = np.where(grout, 0.1, 0.35 + 0.65 * face) + 0.05 * mott * face
    c = picks[choice][block] * tone[block][..., None] * (1 + 0.1 * mott[..., None] + 0.05 * fine[..., None])
    c = np.where(grout[..., None], hexc('#cfcab9') * (1 + 0.05 * fine[..., None]), c)
    rough = np.where(grout, 0.95, 0.8)
    ao = np.where(grout, 0.75, 0.85 + 0.15 * face)
    return dict(repeat=repeat, depth=0.01, albedo=c, H=H, rough=rough, metal=0 * H, ao=ao, edge=edge, joint=0.007)


def oak(rng):
    """Oak boards a sixth of a metre wide, butted at staggered ends, their grain along them."""
    n, repeat = 512, 1.28
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * repeat
    width = repeat / 8
    row = (y // width).astype(int)
    ends = rng.uniform(0, repeat, 8)
    lengths = rng.uniform(0.6, 1.2, 8)
    along = (x - ends[row]) % repeat
    board = row * 10 + (along // lengths[row]).astype(int)
    gap = np.minimum(np.minimum(y % width, width - y % width), np.minimum(along % lengths[row], lengths[row] - along % lengths[row]))
    grain = noise(rng, (n, n), 2.0, 2, 200)
    streak = np.fft.ifft2(np.fft.fft2(grain) * (np.abs(np.fft.fftfreq(n))[None, :] < 0.01)).real
    streak = (streak - streak.mean()) / (streak.std() + 1e-9)
    tone = rng.uniform(0.85, 1.12, board.max() + 1)[board]
    c = hexc('#6a4a30') * tone[..., None] * (1 + 0.12 * streak[..., None])
    open_ = gap < 0.004
    c = np.where(open_[..., None], hexc('#1e140c'), c)
    H = np.where(open_, 0.0, 0.6 + 0.4 * smooth((gap - 0.004) / 0.01)) + 0.03 * streak
    return dict(repeat=repeat, depth=0.004, albedo=c, H=H, wood=True, rough=np.where(open_, 0.95, 0.7 + 0.05 * streak),
                metal=0 * H, ao=np.where(open_, 0.5, 1.0), edge=gap, joint=0.004)


def hammered(rng, n, repeat, count, colour, low, metal, rough, patina, spots=0.0):
    """Hammered metal: shallow round dents, polished ridges between them, darker where it sinks."""
    first, edge, _ = cells(rng, count, n)
    dent = np.clip(first / 0.6, 0, 1) ** 2 * 0.6
    wave = noise(rng, (n, n), 2.8, 1, 12)
    fine = noise(rng, (n, n), 1.0, 60, 250)
    H = 0.6 * dent + 0.15 * wave + 0.02 * fine
    H = (H - H.min()) / (H.max() - H.min())
    c = colour * (0.94 + 0.1 * dent[..., None]) + (low - colour) * (1 - H[..., None]) * 0.25
    r = np.clip(noise(rng, (n, n), 2.4, 2, 20) * 0.6 - 0.35 + patina, 0, 1)
    if spots:
        r = np.maximum(r, np.clip(noise(rng, (n, n), 1.6, 8, 40) * 0.8 - 1.2 + spots, 0, 1) * (1 - H))
    return dict(repeat=repeat, depth=0.003, albedo=c, H=H, rough=np.clip(rough + 0.08 * fine, 0, 1),
                metal=np.full((n, n), metal, np.float32), ao=0.85 + 0.15 * H, wear=r)


def iron(rng):
    m = hammered(rng, 512, 0.8, 22, hexc('#5a5753'), hexc('#34302c'), 0.85, 0.38, -0.3)
    rust = m['wear'][..., None] * 0.75
    m['albedo'] = m['albedo'] * (1 - rust) + hexc('#5b3b26') * rust
    m['metal'] = m['metal'] * (1 - rust[..., 0])
    m['rough'] = m['rough'] + 0.4 * rust[..., 0]
    return m


def bronze(rng):
    m = hammered(rng, 512, 0.5, 14, hexc('#b08a52'), hexc('#5e4428'), 1.0, 0.3, -0.25, spots=0.35)
    green = m['wear'][..., None] * 0.8
    m['albedo'] = m['albedo'] * (1 - green) + hexc('#4f7f68') * green
    m['metal'] = m['metal'] * (1 - green[..., 0])
    m['rough'] = m['rough'] + 0.5 * green[..., 0]
    return m


def glowing(rng, count, crust, hot, depth):
    """Lumps of crust over a glow showing in the cracks between them, some lumps hot through."""
    n, repeat = 512, 0.6
    first, edge, which = cells(rng, count, n)
    heat = rng.random(count * count) ** 0.8
    lump = np.sqrt(1 - np.clip(first / 0.75, 0, 1) ** 2)
    fine = noise(rng, (n, n), 1.2, 30, 200)
    glow = np.exp(-(edge / 0.06) ** 2) * (0.6 + 0.4 * heat[which]) + 0.45 * heat[which] * np.clip(fine + 0.3, 0, 1)
    glow = np.clip(glow, 0, 1)[..., None]
    ramp = np.where(glow > 0.6, hot[1] + (hot[2] - hot[1]) * (glow - 0.6) / 0.4, hot[0] + (hot[1] - hot[0]) * glow / 0.6)
    body = crust + (hot[0] - crust) * (0.35 + 0.65 * heat[which] * lump)[..., None]
    c = body * (0.8 + 0.3 * fine[..., None]) * (1 - glow) + ramp * glow
    H = 0.7 * lump + 0.05 * fine
    return dict(repeat=repeat, depth=depth, albedo=c, H=H, rough=np.full((n, n), 0.9, np.float32),
                metal=0 * H, ao=0.7 + 0.3 * lump)


def coals(rng):
    return glowing(rng, 24, hexc('#3a0c04'), (hexc('#d02a04'), hexc('#ff7018'), hexc('#ffe090')), 0.02)


def brew(rng):
    """The alchemist's brew: a green swirl, brighter where it turns, with bubbles."""
    n, repeat = 512, 0.6
    swirl = noise(rng, (n, n), 2.6, 2, 30)
    warp = noise(rng, (n, n), 2.4, 2, 20)
    band = np.abs(np.sin((swirl + 0.6 * warp) * 3.0))
    first, _, which = cells(rng, 10, n)
    size = 0.18 + 0.2 * rng.random(100)[which]
    ring = np.exp(-((first - size) / 0.05) ** 2) * (rng.random(100)[which] > 0.45)
    lit = np.clip(0.45 + 0.55 * (1 - band) ** 3 + 0.8 * ring, 0, 1)[..., None]
    c = hexc('#127a24') + (hexc('#8cff7a') - hexc('#127a24')) * lit
    H = 0.5 + 0.1 * swirl + 0.4 * ring
    return dict(repeat=repeat, depth=0.004, albedo=c, H=H, rough=np.full((n, n), 0.08, np.float32),
                metal=0 * H, ao=np.ones((n, n), np.float32))


def segdist(X, Y, a, b):
    ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay
    t = np.clip(((X - ax) * dx + (Y - ay) * dy) / max(dx * dx + dy * dy, 1e-12), 0, 1)
    return np.hypot(X - ax - t * dx, Y - ay - t * dy)


def polysdf(X, Y, pts):
    """Signed distance to a polygon: below zero inside."""
    d = np.full(X.shape, 9.0, np.float32); inside = np.zeros(X.shape, bool)
    for a, b in zip(pts, pts[1:] + pts[:1]):
        d = np.minimum(d, segdist(X, Y, a, b))
        if (a[1] > Y).any() or (b[1] > Y).any():
            cross = ((a[1] > Y) != (b[1] > Y)) & (X < (b[0] - a[0]) * (Y - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
            inside ^= cross
    return np.where(inside, -d, d)


def plaque(rng, w, h, emblem):
    """A bronze plaque w by h metres: a raised frame, an engraved line within it, and its emblem raised."""
    nx = 1024; ny = int(round(nx * h / w))
    Y, X = (np.mgrid[0:ny, 0:nx] + 0.5) * (w / nx)
    rim = np.minimum(np.minimum(X, w - X), np.minimum(Y, h - Y))
    hammer = noise(rng, (ny, nx), 2.2, 4, 80)
    H = 0.5 + 0.02 * hammer
    H = np.where((rim > 0.008) & (rim < 0.026), 0.92, H)
    H = np.where(rim <= 0.008, 0.6 + 0.3 * rim / 0.008, H)
    H = np.where(np.abs(rim - 0.04) < 0.003, 0.3, H)
    raised = np.zeros_like(H, bool); sunk = np.zeros_like(H, bool)
    cx, cy = w / 2, h / 2
    def diamond(x, y, s):
        return polysdf(X, Y, [(x, y - s), (x + s, y), (x, y + s), (x - s, y)])
    if emblem == 'keyhole':
        boss = np.hypot(X - cx, Y - cy) - 0.1
        raised |= boss < 0
        hole = np.minimum(np.hypot(X - cx, Y - cy + 0.025) - 0.03,
                          polysdf(X, Y, [(cx - 0.012, cy - 0.02), (cx + 0.012, cy - 0.02), (cx + 0.026, cy + 0.07), (cx - 0.026, cy + 0.07)]))
        sunk |= hole < 0
        ring = np.abs(np.hypot(X - cx, Y - cy) - 0.085) < 0.004
        for x in (0.2 * w, 0.8 * w):
            raised |= diamond(x, cy, 0.055) < 0
            sunk |= diamond(x, cy, 0.022) < 0
    else:
        y = cy
        shaft = polysdf(X, Y, [(0.16 * w, y - 0.011), (0.84 * w, y - 0.011), (0.84 * w, y + 0.011), (0.16 * w, y + 0.011)])
        head = polysdf(X, Y, [(0.82 * w, y - 0.065), (0.93 * w, y), (0.82 * w, y + 0.065), (0.85 * w, y)])
        raised |= (shaft < 0) | (head < 0)
        for k in range(3):
            x = 0.12 * w + k * 0.045
            for s in (-1, 1):
                raised |= polysdf(X, Y, [(x, y), (x + 0.03, y), (x - 0.02, y + s * 0.07), (x - 0.05, y + s * 0.07)]) < 0
        ring = np.zeros_like(raised)
        for x in (0.06 * w, 0.94 * w):
            raised |= diamond(x, y, 0.045) < 0
            sunk |= diamond(x, y, 0.016) < 0
    H = np.where(raised, 1.0, H)
    H = np.where(ring, 0.25, H)
    H = np.where(sunk, 0.05, H)
    polish = np.clip((H - 0.6) / 0.4, 0, 1)[..., None]
    deep = np.clip((0.45 - H) / 0.4, 0, 1)[..., None]
    c = hexc('#9a7746') * (1 + 0.06 * hammer[..., None])
    c = c + (hexc('#d2aa6a') - c) * polish * 0.7
    c = c + (hexc('#3a2a18') - c) * deep
    c = np.where(sunk[..., None], hexc('#120d09'), c)
    rough = np.clip(0.35 - 0.12 * polish[..., 0] + 0.4 * deep[..., 0], 0, 1)
    metal = np.where(sunk, 0.0, 1.0).astype(np.float32)
    return dict(repeat=None, depth=0.004, albedo=c, H=H, rough=rough, metal=metal, ao=0.75 + 0.25 * H)


# --- Weathering ------------------------------------------------------------------------------

def weather(rng, m, grime, chip=None, dirt=0.3, fade=0.0, chips=0.0, joint_grime=0.0):
    """Years of use on a picture: grime gathered in its joints and along block edges, soot and
    water stains in broad patches, chipped arrises showing paler stone, and a little sun fade."""
    a, H = m['albedo'], m['H']
    n = H.shape
    grime = hexc(grime)
    stain = smooth(noise(rng, n, 2.6, 1, 8) * 0.45 + 0.1)[..., None]
    streak = smooth(noise(rng, n, 2.0, 2, 30) * 0.5 - 0.2)[..., None]
    a = a + (grime - a) * (dirt * stain + 0.4 * dirt * streak)
    if 'edge' in m:
        edge, joint = m['edge'], m['joint']
        near = np.exp(-np.clip(edge - joint, 0, None) / 0.012)[..., None]
        a = a + (grime - a) * near * dirt * 0.6
        a = np.where((edge < joint)[..., None], a + (grime - a) * joint_grime, a)
        if chips:
            jag = noise(rng, n, 1.6, 20, 160)
            bite = (edge - joint < 0.004 + 0.006 * np.clip(jag, 0, None)) & (edge >= joint) & (jag > 1.4 - chips)
            H = np.where(bite, H * 0.55, H)
            if chip is not None:
                a = np.where(bite[..., None], a + (hexc(chip) - a) * 0.45, a)
            m['rough'] = np.where(bite, np.minimum(m['rough'] + 0.1, 1), m['rough'])
            m['ao'] = np.where(bite, m['ao'] * 0.9, m['ao'])
    if fade:
        grey = a.mean(-1, keepdims=True)
        a = a + (grey * 1.05 - a) * fade
    m['albedo'], m['H'] = np.clip(a, 0, 1), H
    m['rough'] = np.clip(m['rough'] + 0.05 * dirt * stain[..., 0], 0, 1)
    return m


def tarnish(rng, m, colour, amount):
    """Old metal: dull patches and dark tarnish settled in its low places."""
    low = np.clip(0.55 - m['H'], 0, 1)[..., None] / 0.55
    patch = smooth(noise(rng, m['H'].shape, 2.4, 1, 10) * 0.5)[..., None]
    t = amount * (0.6 * low + 0.4 * patch)
    m['albedo'] = m['albedo'] + (hexc(colour) - m['albedo']) * t
    m['rough'] = np.clip(m['rough'] + 0.25 * t[..., 0], 0, 1)
    return m


# How each picture has aged; the coals and the brew stay as they are.
AGED = {
    'granite': lambda r, m: weather(r, m, '#24211d', chip='#7c7f83', dirt=0.28, chips=0.5, joint_grime=0.3),
    'brick': lambda r, m: weather(r, m, '#1d1714', chip='#8a5a44', dirt=0.32, chips=0.6, joint_grime=0.35, fade=0.06),
    'greenbrick': lambda r, m: weather(r, m, '#2c2f28', chip='#8e9b91', dirt=0.3, chips=0.5, joint_grime=0.4, fade=0.05),
    'oak': lambda r, m: weather(r, m, '#2a2219', dirt=0.25, fade=0.22, joint_grime=0.3),
    'iron': lambda r, m: tarnish(r, m, '#3a2618', 0.35),
    'bronze': lambda r, m: tarnish(r, m, '#3f5a46', 0.35),
    'keyhole': lambda r, m: tarnish(r, m, '#34442f', 0.6),
    'arrow': lambda r, m: tarnish(r, m, '#34442f', 0.6),
}


def write(path, a):
    h, w, c = a.shape
    subprocess.run(['magick', '-define', 'png:exclude-chunks=date,time', '-size', f'{w}x{h}', '-depth', '8', 'rgba:-', path],
                   input=(np.clip(np.nan_to_num(a), 0, 1) * 255 + 0.5).astype(np.uint8).tobytes(), check=True)


WOOD_LINES = 0.6     # how much of its darkness wood's grain, pores and scratches keep (the developer's)


def blurred(a, s, wrap):
    """A Gaussian blur `s` pixels across, round the picture's edges when it tiles, else mirrored at them."""
    p = int(3 * s) + 1
    b = np.pad(a, p, mode='wrap' if wrap else 'reflect')
    fy, fx = np.fft.fftfreq(b.shape[0]), np.fft.rfftfreq(b.shape[1])
    k = np.exp(-2 * (np.pi * s) ** 2 * (fy[:, None] ** 2 + fx[None, :] ** 2))
    return np.fft.irfft2(np.fft.rfft2(b) * k, b.shape)[p:-p, p:-p]


def lighter_lines(albedo, k, wrap):
    """Wood's colour with whatever is darker than the wood round it, its grain, pores and scratches, keeping `k` of
    that darkness."""
    lum = albedo.mean(-1)
    r = lum / np.maximum(blurred(lum, albedo.shape[1] / 90, wrap), 1e-4)
    return np.clip(albedo * (np.where(r < 1, 1 - k * (1 - r), r) / np.maximum(r, 1e-4))[..., None], 0, 1)


def knotted(albedo, H, name, knot):
    """One or two subtle knots in a wood picture laid once over its piece, placed by its name: a dark heart drawn out
    along the grain and a faint ring round it. `knot` is a knot's half width across the grain and half length along
    it in the picture's pixels, and whether the grain runs along u."""
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    h, w = H.shape
    across, along, along_u = knot
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    for _ in range(rng.integers(1, 3)):
        cy, cx = rng.uniform(0.2, 0.8) * h, rng.uniform(0.2, 0.8) * w
        s = rng.uniform(0.8, 1.25)
        d = np.hypot((x - cx) / (s * (along if along_u else across)), (y - cy) / (s * (across if along_u else along)))
        heart = smooth((1 - d) / 0.45)
        ring = np.exp(-((d - 1.45) / 0.4) ** 2)
        albedo = albedo * ((1 - 0.42 * heart) * (1 - 0.16 * ring))[..., None]
        H = H - 0.4 * H.std() * heart
    return albedo, H


def save(pack, name, m):
    """A picture's colour, normal, roughness and metal (glTF's green and blue) and occlusion files; a wood picture
    (`wood` set) with its lines kept at WOOD_LINES, and a knot or two when it gives their size (`knot`)."""
    out = os.path.join(pack, OUT)
    H = m['H'].astype(np.float32)
    albedo = m['albedo']
    if m.get('knot'):
        albedo, H = knotted(albedo, H, name, m['knot'])
        H = H.astype(np.float32)
    h, w = H.shape
    one = np.ones((h, w), np.float32)
    texel = (m['repeat'] or 1.0) / w
    k = m['depth'] / texel
    dx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / 2
    dy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / 2
    nx, ny = -dx * k, dy * k
    l = np.sqrt(nx * nx + ny * ny + 1)
    albedo = lighter_lines(albedo, WOOD_LINES, m['repeat'] is not None) if m.get('wood') else albedo
    write(f'{out}/{name}_albedo.png', np.dstack([albedo, m.get('alpha', one)]))
    write(f'{out}/{name}_normal.png', np.dstack([nx / l / 2 + 0.5, ny / l / 2 + 0.5, 1 / l / 2 + 0.5, one]))
    write(f'{out}/{name}_mr.png', np.dstack([one, m['rough'], m['metal'], one]))
    ao = np.clip(m['ao'], 0, 1)
    write(f'{out}/{name}_ao.png', np.dstack([ao, ao, ao, one]))


# Each material: its pictures, metres a repeat covers (None: laid by hand), and what the glTF adds ('cut': cut out
# below that alpha, the picture's alpha its own `alpha`).
PICTURES = {'granite': granite, 'brick': brick, 'greenbrick': greenbrick, 'oak': oak, 'iron': iron, 'bronze': bronze, 'coals': coals, 'brew': brew,
            'keyhole': lambda rng: plaque(rng, 1.0, 0.3, 'keyhole'), 'arrow': lambda rng: plaque(rng, 1.24, 0.42, 'arrow')}
MATERIALS = {
    'granite': dict(picture='granite', repeat=2.0),
    'brick': dict(picture='brick', repeat=1.2),
    'soot': dict(picture='brick', repeat=1.2, colour=[0.12, 0.1, 0.09]),
    'greenbrick': dict(picture='greenbrick', repeat=1.2),
    'oak': dict(picture='oak', repeat=1.28),
    'iron': dict(picture='iron', repeat=0.8),
    'bronze': dict(picture='bronze', repeat=0.5),
    'coals': dict(picture='coals', repeat=0.6, glow=1.0),
    # Pyreal swirls and boils the brew and turns its colour once round the rainbow in 30 seconds.
    'brew': dict(picture='brew', repeat=0.6, glow=1.0, brew=dict(swirl=1.0, boil=0.7, rainbow=30.0)),
    'keyhole': dict(picture='keyhole', repeat=None),
    'arrow': dict(picture='arrow', repeat=None),
}


# --- Shapes -----------------------------------------------------------------------------------

UP = np.array([0.0, 0.0, 1.0])


def newell(p):
    n = np.zeros(3)
    for a, b in zip(p, np.roll(p, -1, 0)):
        n += [(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])]
    return n / (np.linalg.norm(n) + 1e-12)


def project(p, n, repeat):
    """Picture coordinates laid on a face: level faces from above, the rest along their level line and
    up their slope, so courses keep their height round a corner."""
    if abs(n[2]) > 0.7:
        return np.stack([p[:, 0], -p[:, 1]], 1) / repeat
    t = np.array([-n[1], n[0], 0.0]); t /= np.linalg.norm(t)
    b = np.cross(n, t)
    return np.stack([p @ t, -(p @ b)], 1) / repeat


class Mesh:
    def __init__(self):
        self.parts = {}

    def add(self, mat, v, n, uv):
        part = self.parts.setdefault(mat, ([], [], []))
        part[0].append(np.asarray(v, float)); part[1].append(np.asarray(n, float)); part[2].append(np.asarray(uv, float))

    def face(self, mat, pts, out, uv=None):
        p = np.array(pts, float)
        n = newell(p)
        if not n.any():
            return
        if np.dot(n, out) < 0:
            p, n = p[::-1], -n
            uv = None if uv is None else np.asarray(uv)[::-1]
        if uv is None:
            uv = project(p, n, MATERIALS[mat]['repeat'] or 1.0)
        idx = np.array([(0, i, i + 1) for i in range(1, len(p) - 1)]).ravel()
        self.add(mat, p[idx], np.repeat(n[None], len(idx), 0), np.asarray(uv)[idx])

    def box(self, mat, x0, x1, y0, y1, z0, z1, skip=()):
        c = [[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]]
        faces = {'-z': ((0, 1, 2, 3), (0, 0, -1)), '+z': ((4, 5, 6, 7), (0, 0, 1)), '-y': ((0, 1, 5, 4), (0, -1, 0)),
                 '+y': ((3, 2, 6, 7), (0, 1, 0)), '-x': ((0, 3, 7, 4), (-1, 0, 0)), '+x': ((1, 2, 6, 5), (1, 0, 0))}
        for k, (ids, out) in faces.items():
            if k not in skip:
                self.face(mat, [c[i] for i in ids], np.array(out, float))

    def prism(self, side, poly, z0, z1, top=None, bottom=None, sides=None):
        for i, (a, b) in enumerate(zip(poly, poly[1:] + poly[:1])):
            if sides is not None and i not in sides:
                continue
            out = np.array([b[1] - a[1], a[0] - b[0], 0.0])
            self.face(side, [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], out)
        if top:
            self.face(top, [(x, y, z1) for x, y in poly], UP)
        if bottom:
            self.face(bottom, [(x, y, z0) for x, y in poly], -UP)

    def lathe(self, mat, profile, sides, centre=(0.0, 0.0), phase=0.0, crease=35.0):
        """A round body turned from `profile`, (radius, height) from its foot; smooth round, creased
        where the profile turns more than `crease` degrees."""
        prof = np.array(profile, float)
        seg = np.diff(prof, axis=0)
        sn = np.stack([seg[:, 1], -seg[:, 0]], 1)
        sn /= np.linalg.norm(sn, axis=1, keepdims=True)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(seg, axis=1))])
        repeat = MATERIALS[mat]['repeat'] or 1.0
        wide = prof[:, 0].max()
        ang = phase + np.arange(sides + 1) / sides * 2 * np.pi
        cos_lim = np.cos(np.radians(crease))
        for j in range(len(seg)):
            ends = []
            for e, k in ((j, j - 1), (j + 1, j + 1)):
                nb = sn[k] if 0 <= k < len(seg) else None
                nn = sn[j] if nb is None or np.dot(sn[j], nb) < cos_lim else (sn[j] + nb) / np.linalg.norm(sn[j] + nb)
                ends.append((prof[e], nn, s[e]))
            for i in range(sides):
                quad = []
                for a in (ang[i], ang[i + 1]):
                    ca, sa = np.cos(a), np.sin(a)
                    for (r, z), (nr, nz), sv in ends:
                        quad.append(((centre[0] + r * ca, centre[1] + r * sa, z), (nr * ca, nr * sa, nz),
                                     ((a - phase) * wide / repeat, -sv / repeat)))
                a0b, a0t, a1b, a1t = quad
                for tri in ((a0b, a1b, a1t), (a0b, a1t, a0t)):
                    v = np.array([q[0] for q in tri]); n = np.array([q[1] for q in tri]); uv = np.array([q[2] for q in tri])
                    fn = np.cross(v[1] - v[0], v[2] - v[0])
                    if np.linalg.norm(fn) < 1e-12:
                        continue
                    if np.dot(fn, n.sum(0)) < 0:
                        v, n, uv = v[::-1], n[::-1], uv[::-1]
                    self.add(mat, v, n, uv)

    def disc(self, mat, centre, r, z, sides, phase=0.0, rise=0.0):
        """A round lid at height z, its middle raised by `rise`."""
        cx, cy = centre
        ring = [(cx + r * np.cos(phase + a), cy + r * np.sin(phase + a), z) for a in np.arange(sides) / sides * 2 * np.pi]
        mid = (cx, cy, z + rise)
        for a, b in zip(ring, ring[1:] + ring[:1]):
            self.face(mat, [mid, a, b], UP)

    def rivet(self, mat, p, n, r=0.016):
        """A rivet head, a low six-sided cone, standing out of the surface at p along n."""
        n = np.asarray(n, float); n /= np.linalg.norm(n)
        t = np.cross(n, [0, 0, 1.0] if abs(n[2]) < 0.9 else [1.0, 0, 0]); t /= np.linalg.norm(t)
        b = np.cross(n, t)
        p = np.asarray(p, float)
        a = np.arange(7) / 6 * 2 * np.pi
        tip = p + n * r * 0.7
        for i in range(6):
            q = [p + r * (np.cos(a[i]) * t + np.sin(a[i]) * b), p + r * (np.cos(a[i + 1]) * t + np.sin(a[i + 1]) * b), tip]
            self.face(mat, q, np.mean(q, 0) - p + n * 0.01)


def ccw(poly):
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))
    return poly if area > 0 else poly[::-1]


def inset(poly, d):
    """A convex outline moved in by d metres (out, where d is below zero)."""
    lines = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        e = np.subtract(b, a); e /= np.linalg.norm(e)
        nin = np.array([-e[1], e[0]])
        lines.append((np.add(a, nin * d), e))
    out = []
    for (p0, e0), (p1, e1) in zip([lines[-1]] + lines[:-1], lines):
        m = np.array([e0, -e1]).T
        t = np.linalg.solve(m, p1 - p0)
        out.append(tuple(p0 + e0 * t[0]))
    return out


def radial(poly, a, c=(0.0, 0.0)):
    """Where a ray from c at angle a leaves a convex outline."""
    d = np.array([np.cos(a), np.sin(a)])
    best = None
    for p, q in zip(poly, poly[1:] + poly[:1]):
        e = np.subtract(q, p)
        m = np.array([d, -e]).T
        if abs(np.linalg.det(m)) < 1e-12:
            continue
        t, u = np.linalg.solve(m, np.subtract(p, c))
        if t > 0 and -1e-9 <= u <= 1 + 1e-9 and (best is None or t < best):
            best = t
    return np.add(c, d * best)


def circle(r, n, phase=0.0, c=(0.0, 0.0)):
    return [(c[0] + r * np.cos(phase + k * 2 * np.pi / n), c[1] + r * np.sin(phase + k * 2 * np.pi / n)) for k in range(n)]


def octagon(r, phase=0.0, c=(0.0, 0.0)):
    return circle(r, 8, phase, c)


def ring(mesh, mat, outer, inner, z_out, z_in, c=(0.0, 0.0)):
    """The level (or sloping) band between two outlines round c, met at every corner of each."""
    angles = sorted({np.arctan2(y - c[1], x - c[0]) % (2 * np.pi) for x, y in outer + inner})
    for a, b in zip(angles, angles[1:] + [angles[0] + 2 * np.pi]):
        if b - a < 1e-6:
            continue
        o0, o1, i0, i1 = radial(outer, a, c), radial(outer, b, c), radial(inner, a, c), radial(inner, b, c)
        mesh.face(mat, [(*i0, z_in), (*o0, z_out), (*o1, z_out), (*i1, z_in)], UP)


HALF = ccw([(1.5, 0.0), (-1.5, 0.0), (-1.06, -1.5), (1.06, -1.5)])
ROUND = ccw([(1.5, 0.0), (1.06, 1.06), (0.0, 1.5), (-1.06, 1.06), (-1.5, 0.0), (-1.06, -1.5), (1.06, -1.5)])


def front_edge(poly):
    return min(range(len(poly)), key=lambda i: poly[i][1] + poly[(i + 1) % len(poly)][1])


def base(mesh, poly, front, top_ring=None, brick='brick', top='iron'):
    """The plinth, the brick body with its front (a plaque or the firebox's mouth), a granite band and
    the iron plate over it; `top_ring` leaves the plate a band round that inner outline."""
    mesh.prism('granite', poly, 0.0, 0.22)
    body = inset(poly, 0.06)
    for a, b, c_, d in zip(poly, poly[1:] + poly[:1], body[1:] + body[:1], body):
        mesh.face('granite', [(*a, 0.22), (*b, 0.22), (*c_, 0.22), (*d, 0.22)], UP)
    f = front_edge(body)
    mesh.prism(brick, body, 0.22, 0.82, sides=[i for i in range(len(body)) if i != f])
    a, b = body[f], body[(f + 1) % len(body)]
    yf, xa, xb = a[1], min(a[0], b[0]), max(a[0], b[0])
    out = np.array([0.0, -1.0, 0.0])
    if front == 'mouth':
        for x0, x1, z0, z1 in ((xa, -0.5, 0.22, 0.82), (0.5, xb, 0.22, 0.82), (-0.5, 0.5, 0.22, 0.37), (-0.5, 0.5, 0.67, 0.82)):
            mesh.face(brick, [(x0, yf, z0), (x1, yf, z0), (x1, yf, z1), (x0, yf, z1)], out)
        back = yf + 0.45
        mesh.face('soot', [(-0.5, yf, 0.37), (-0.5, back, 0.37), (-0.5, back, 0.67), (-0.5, yf, 0.67)], np.array([1.0, 0, 0]))
        mesh.face('soot', [(0.5, yf, 0.37), (0.5, back, 0.37), (0.5, back, 0.67), (0.5, yf, 0.67)], np.array([-1.0, 0, 0]))
        mesh.face('soot', [(-0.5, yf, 0.67), (0.5, yf, 0.67), (0.5, back, 0.67), (-0.5, back, 0.67)], -UP)
        mesh.face('soot', [(-0.5, back, 0.37), (0.5, back, 0.37), (0.5, back, 0.67), (-0.5, back, 0.67)], out)
        mesh.face('coals', [(-0.5, yf, 0.39), (0.5, yf, 0.39), (0.5, back, 0.39), (-0.5, back, 0.39)], UP)
        mesh.face('soot', [(-0.5, yf, 0.37), (0.5, yf, 0.37), (0.5, yf, 0.39), (-0.5, yf, 0.39)], out)
        y0, y1 = yf - 0.025, yf
        mesh.box('iron', -0.6, 0.6, y0, y1, 0.67, 0.74, skip=('+y',))
        mesh.box('iron', -0.6, 0.6, y0, y1, 0.31, 0.37, skip=('+y',))
        mesh.box('iron', -0.6, -0.5, y0, y1, 0.37, 0.67, skip=('+y', '+z', '-z'))
        mesh.box('iron', 0.5, 0.6, y0, y1, 0.37, 0.67, skip=('+y', '+z', '-z'))
        for x in (-0.55, 0.55):
            mesh.rivet('iron', (x, y0, 0.705), out)
    else:
        mesh.face(brick, [(xa, yf, 0.22), (xb, yf, 0.22), (xb, yf, 0.82), (xa, yf, 0.82)], out)
        plate(mesh, 'keyhole', -0.5, 0.5, 0.37, 0.67, yf)
    mesh.prism('granite', poly, 0.82, 0.94)
    lid = inset(poly, -0.015)
    if top_ring is None:
        mesh.prism(top, lid, 0.94, 1.0, top=top, bottom=top)
        f = front_edge(lid)
        a, b = lid[f], lid[(f + 1) % len(lid)]
        for t in np.linspace(0.1, 0.9, 5) if top == 'iron' else ():
            mesh.rivet('iron', (a[0] + (b[0] - a[0]) * t, a[1] - 0.0, 0.97), (0, -1, 0))
    else:
        mesh.prism('iron', lid, 0.94, 1.0, bottom='iron')
        ring(mesh, 'iron', lid, top_ring, 1.0, 1.0)


def plate(mesh, mat, x0, x1, z0, z1, y, thick=0.02):
    """A bronze plaque standing out of the face at y (facing -y), its picture laid across its front."""
    yf = y - thick
    uv = [(0, 1), (1, 1), (1, 0), (0, 0)]
    mesh.face(mat, [(x0, yf, z0), (x1, yf, z0), (x1, yf, z1), (x0, yf, z1)], np.array([0, -1.0, 0]), uv=uv)
    mesh.box('bronze', x0, x1, yf, y, z0, z1, skip=('-y', '+y'))
    for x in (x0 + 0.025, x1 - 0.025):
        for z in (z0 + 0.025, z1 - 0.025):
            mesh.rivet('bronze', (x, yf, z), (0, -1, 0), r=0.012)


def wall(mesh, port):
    """The bench's back wall: a granite sill, the wall with a slot at each end (and the Lockpick
    Forge's round port, lined with an iron ring), and a granite cap bound with two iron straps."""
    mesh.box('granite', -1.41, 1.41, -0.32, 0.0, 1.0, 1.2, skip=('-z',))
    yf, yb, z0, z1 = -0.24, 0.0, 1.2, 2.0
    sz0, sz1 = 1.3, 1.9
    cols = [-1.31, -1.1, -0.9, -0.4, 0.4, 0.9, 1.1, 1.31]
    for y, out in ((yf, np.array([0, -1.0, 0])), (yb, np.array([0, 1.0, 0]))):
        for x0, x1 in zip(cols, cols[1:]):
            if (x0, x1) in ((-1.1, -0.9), (0.9, 1.1)):
                mesh.face('granite', [(x0, y, z0), (x1, y, z0), (x1, y, sz0), (x0, y, sz0)], out)
                mesh.face('granite', [(x0, y, sz1), (x1, y, sz1), (x1, y, z1), (x0, y, z1)], out)
            elif (x0, x1) == (-0.4, 0.4) and port:
                c, r = (0.0, 1.6), 0.28
                for a, b in zip(np.arange(16) / 16 * 2 * np.pi, np.arange(1, 17) / 16 * 2 * np.pi):
                    sq = [radial([(-0.4, 1.2), (0.4, 1.2), (0.4, 2.0), (-0.4, 2.0)], t, c) for t in (a, b)]
                    mesh.face('granite', [(c[0] + r * np.cos(a), y, c[1] + r * np.sin(a)), (sq[0][0], y, sq[0][1]),
                                          (sq[1][0], y, sq[1][1]), (c[0] + r * np.cos(b), y, c[1] + r * np.sin(b))], out)
            else:
                mesh.face('granite', [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], out)
    for s in (-1, 1):
        mesh.face('granite', [(s * 1.31, yf, z0), (s * 1.31, yb, z0), (s * 1.31, yb, z1), (s * 1.31, yf, z1)], np.array([s, 0, 0.0]))
        xi, xo = s * 0.9, s * 1.1
        mesh.face('granite', [(xi, yf, sz0), (xi, yb, sz0), (xi, yb, sz1), (xi, yf, sz1)], np.array([s, 0, 0.0]))
        mesh.face('granite', [(xo, yf, sz0), (xo, yb, sz0), (xo, yb, sz1), (xo, yf, sz1)], np.array([-s, 0, 0.0]))
        mesh.face('granite', [(xi, yf, sz0), (xo, yf, sz0), (xo, yb, sz0), (xi, yb, sz0)], UP)
        mesh.face('granite', [(xi, yf, sz1), (xo, yf, sz1), (xo, yb, sz1), (xi, yb, sz1)], -UP)
    if port:
        c, r = (0.0, 1.6), 0.28
        a = np.arange(17) / 16 * 2 * np.pi
        for t0, t1 in zip(a, a[1:]):
            p = [(c[0] + r * np.cos(t), c[1] + r * np.sin(t)) for t in (t0, t1)]
            mesh.face('iron', [(p[0][0], yf - 0.015, p[0][1]), (p[1][0], yf - 0.015, p[1][1]), (p[1][0], yb + 0.015, p[1][1]), (p[0][0], yb + 0.015, p[0][1])],
                      np.array([-np.cos((t0 + t1) / 2), 0, -np.sin((t0 + t1) / 2)]))
            for y, out in ((yf, -1.0), (yb, 1.0)):
                ro = 0.35
                q = [(c[0] + rr * np.cos(t), c[1] + rr * np.sin(t)) for rr, t in ((r, t0), (ro, t0), (ro, t1), (r, t1))]
                yy = y + out * 0.015
                mesh.face('iron', [(x, yy, z) for x, z in q], np.array([0, out, 0]))
                mesh.face('iron', [(q[1][0], y, q[1][1]), (q[2][0], y, q[2][1]), (q[2][0], yy, q[2][1]), (q[1][0], yy, q[1][1])],
                          np.array([np.cos((t0 + t1) / 2), 0, np.sin((t0 + t1) / 2)]))
        for t in np.arange(6) / 6 * 2 * np.pi + np.pi / 6:
            mesh.rivet('iron', (c[0] + 0.315 * np.cos(t), yf - 0.015, c[1] + 0.315 * np.sin(t)), (0, -1, 0), r=0.013)
    mesh.box('granite', -1.5, 1.5, -0.34, 0.02, 2.0, 2.2)
    for x in (-0.6, 0.6):
        mesh.box('iron', x - 0.05, x + 0.05, -0.355, 0.035, 1.99, 2.215, skip=('-z',))
        mesh.rivet('iron', (x, -0.355, 2.1), (0, -1, 0), r=0.013)


def crucible(mesh, filling, body, c=(0.0, 0.06)):
    """The sunk hearth, the iron crucible with its bronze belly band and lip, its filling, and three
    iron struts from the rim to its shoulder."""
    inner = octagon(1.3, np.pi / 8)
    floor = octagon(0.85, np.pi / 8)
    ring(mesh, body, inner, floor, 1.0, 0.92)
    mesh.face(body, [(x, y, 0.92) for x, y in floor], UP)
    lip = 'bronze'
    mesh.lathe('iron', [(0.46, 0.92), (0.56, 1.05), (0.66, 1.37), (0.48, 1.68)], 12, c)
    mesh.lathe('bronze', [(0.655, 1.29), (0.675, 1.30), (0.675, 1.43), (0.645, 1.44)], 12, c)
    mesh.lathe(lip, [(0.48, 1.68), (0.58, 1.71), (0.58, 1.79), (0.44, 1.83), (0.38, 1.79)], 12, c)
    if filling == 'coals':
        mesh.disc('coals', c, 0.38, 1.79, 12, rise=0.12)
    else:
        mesh.disc('brew', c, 0.38, 1.80, 12, rise=0.01)
    for a in (0.0, np.pi / 2, np.pi):
        ca, sa = np.cos(a), np.sin(a)
        prof = [(1.34, 1.0), (0.72, 1.66), (0.56, 1.71), (0.63, 1.40), (1.06, 1.0)]
        th = 0.035
        side = np.array([-sa, ca, 0.0])
        pts = [np.array([c[0] + r * ca, c[1] + r * sa, z]) for r, z in prof]
        for s in (-1, 1):
            mesh.face('iron', [p + side * th * s for p in pts], side * s)
        for p, q in zip(pts, pts[1:] + pts[:1]):
            e = q - p
            out = np.cross(e, side); out = out if np.dot(out, (p + q) / 2 - np.mean(pts, 0)) > 0 else -out
            mesh.face('iron', [p - side * th, q - side * th, q + side * th, p + side * th], out)
        for s in (-1, 1):
            for r, z in ((1.12, 1.08),):
                mesh.rivet('iron', np.array([c[0] + r * ca, c[1] + r * sa, z]) + side * th * s, side * s, r=0.012)


def oven(mesh):
    """The Cooking Forge's beehive oven: a granite drum, a brick dome, an iron collar and a granite
    chimney, and an arched doorway on its front with an iron door bound in bronze."""
    mesh.lathe('granite', [(1.25, 1.0), (1.23, 1.18)], 12, phase=np.pi / 12)
    t = np.linspace(0, np.arccos(0.62 / 1.23), 5)
    mesh.lathe('brick', [(1.23 * np.cos(a), 1.18 + 0.9 * np.sin(a)) for a in t], 12, phase=np.pi / 12, crease=60)
    top = 1.18 + 0.9 * np.sin(t[-1])
    mesh.lathe('iron', [(0.62, top), (0.72, top + 0.03), (0.70, top + 0.1), (0.44, top + 0.16)], 12, phase=np.pi / 12)
    mesh.lathe('granite', [(0.44, top + 0.16), (0.32, top + 0.36), (0.36, top + 0.38), (0.26, top + 0.38)], 8, phase=np.pi / 8)
    mesh.disc('soot', (0.0, 0.0), 0.26, top + 0.37, 8, phase=np.pi / 8)
    # The doorway: an arch standing out of the dome, granite round its mouth and brick over it.
    def arch(w, spring, k=10):
        side = [(-w, 1.18), (-w, spring)]
        top_ = [(-w * np.cos(a), spring + w * np.sin(a)) for a in np.linspace(0, np.pi, k)[1:-1]]
        return side + top_ + [(w, spring), (w, 1.18)]
    outer, inner = arch(0.48, 1.6, 8), arch(0.34, 1.55, 8)
    yf, yd, yb = -1.38, -1.25, -0.55
    front = np.array([0, -1.0, 0])
    for (a, b), (c_, d) in zip(zip(outer, outer[1:]), zip(inner, inner[1:])):
        mesh.face('granite', [(a[0], yf, a[1]), (b[0], yf, b[1]), (d[0], yf, d[1]), (c_[0], yf, c_[1])], front)
        mid = np.array([(a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2 - 1.4])
        mesh.face('brick', [(a[0], yf, a[1]), (b[0], yf, b[1]), (b[0], yb, b[1]), (a[0], yb, a[1])], mid)
        mid = -np.array([(c_[0] + d[0]) / 2, 0, (c_[1] + d[1]) / 2 - 1.4])
        mesh.face('granite', [(c_[0], yf, c_[1]), (d[0], yf, d[1]), (d[0], yd, d[1]), (c_[0], yd, c_[1])], mid)
    centre = (0.0, yd, 1.38)
    for a, b in zip(inner, inner[1:]):
        mesh.face('iron', [centre, (a[0], yd, a[1]), (b[0], yd, b[1])], front)
    mesh.face('iron', [centre, (inner[-1][0], yd, inner[-1][1]), (inner[0][0], yd, inner[0][1])], front)
    for z in (1.3, 1.62):
        w = 0.34 if z < 1.55 else np.sqrt(0.34 ** 2 - (z - 1.55) ** 2)
        mesh.box('bronze', -w, w, yd - 0.015, yd, z - 0.035, z + 0.035, skip=('+y',))
        for x in (-w + 0.05, w - 0.05):
            mesh.rivet('bronze', (x, yd - 0.015, z), (0, -1, 0), r=0.011)
    mesh.rivet('bronze', (0.2, yd - 0.015, 1.45), (0, -1, 0), r=0.03)
    mesh.box('granite', -0.52, 0.52, -1.42, -0.9, 1.0, 1.18, skip=('-z',))


FORGES = {
    '0x02001248': dict(name='Lockpick Forge', outline='half', front='plaque', wall='port'),
    '0x02001249': dict(name='Fletching Forge', outline='half', front='mouth', wall='arrow', brick='greenbrick', worktop='oak'),
    '0x0200124A': dict(name='Salvaging Forge', outline='round', front='mouth', top='coals'),
    '0x0200124B': dict(name='Cooking Forge', outline='round', front='mouth', top='oven'),
    '0x0200124C': dict(name='Alchemy Forge', outline='round', front='mouth', top='brew', brick='greenbrick'),
}


def build(spec):
    mesh = Mesh()
    poly = HALF if spec['outline'] == 'half' else ROUND
    if spec['outline'] == 'half':
        base(mesh, poly, spec['front'], brick=spec.get('brick', 'brick'), top=spec.get('worktop', 'iron'))
        wall(mesh, spec['wall'] == 'port')
        if spec['wall'] == 'arrow':
            plate(mesh, 'arrow', -0.62, 0.62, 1.42, 1.84, -0.24)
    elif spec['top'] == 'oven':
        base(mesh, poly, spec['front'], top_ring=circle(1.2, 12, np.pi / 12))
        oven(mesh)
    else:
        base(mesh, poly, spec['front'], top_ring=octagon(1.3, np.pi / 8), brick=spec.get('brick', 'brick'))
        crucible(mesh, spec['top'], spec.get('brick', 'brick'))
    return mesh


# --- glTF and the manifest --------------------------------------------------------------------

def welded(pos, nor, uv):
    """Corners alike in place, normal and picture as one vertex, in the order first met: the vertices and the
    triangles' indices."""
    rows = np.ascontiguousarray(np.hstack([pos, nor, uv]))
    _, first, back = np.unique(rows.view(np.dtype((np.void, rows.dtype.itemsize * rows.shape[1]))).ravel(),
                               return_index=True, return_inverse=True)
    order = np.argsort(first)
    rank = np.empty_like(order); rank[order] = np.arange(len(order))
    keep = first[order]
    return pos[keep], nor[keep], uv[keep], rank[back.ravel()].astype(np.uint32)


def write_gltf(path, mesh, weld=False, final=True):
    """final=False: the caller rewrites the model's materials after and makes it lean itself."""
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
    for mat, (vs, ns, uvs) in mesh.parts.items():
        v, n, uv = np.concatenate(vs), np.concatenate(ns), np.concatenate(uvs)
        pos = (v[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        nor = (n[:, [0, 2, 1]] * [1, 1, -1]).astype(np.float32)
        nor /= np.linalg.norm(nor, axis=1, keepdims=True) + 1e-12
        uv = uv.astype(np.float32)
        f = np.arange(len(v), dtype=np.uint32)
        if weld:
            pos, nor, uv, f = welded(pos, nor, uv)
            v = pos
        attributes = {
            'POSITION': add(pos, componentType=5126, count=len(v), type='VEC3', min=pos.min(0).tolist(), max=pos.max(0).tolist()),
            'NORMAL': add(nor, componentType=5126, count=len(v), type='VEC3'),
            'TEXCOORD_0': add(uv, componentType=5126, count=len(v), type='VEC2'),
        }
        indices = add(f, componentType=5125, count=int(f.size), type='SCALAR')
        spec = MATERIALS[mat]
        pic = spec['picture']
        m = {'name': mat, 'pbrMetallicRoughness': {
            'baseColorTexture': {'index': image(f'{pic}_albedo.png')},
            'metallicRoughnessTexture': {'index': image(f'{pic}_mr.png')},
            'metallicFactor': 1.0, 'roughnessFactor': 1.0},
            'normalTexture': {'index': image(f'{pic}_normal.png')},
            'occlusionTexture': {'index': image(f'{pic}_ao.png')}}
        if 'colour' in spec:
            m['pbrMetallicRoughness']['baseColorFactor'] = spec['colour'] + [1.0]
        if 'glow' in spec:
            m['emissiveFactor'] = [spec['glow']] * 3
        if 'cut' in spec:
            m['alphaMode'], m['alphaCutoff'] = 'MASK', spec['cut']
        if 'brew' in spec:
            m['extras'] = {'brew': spec['brew']}
        if 'cut' in spec:
            m.update(alphaMode='MASK', alphaCutoff=spec['cut'], doubleSided=True)
        prims.append({'attributes': attributes, 'indices': indices, 'material': len(materials)})
        materials.append(m)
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
    if final:
        lean_pictures.lean(path)  # flat pictures as factors, occlusion in the metal-rough picture's red
    return sum(len(x) for vs in mesh.parts.values() for x in vs[0]) // 3


def manifest(pack):
    """The forges' [[model]] tables, replacing this script's earlier ones, before the first variant table."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    for id in FORGES:
        t = re.sub(r'\[\[model\]\]\nid = "' + id + r'"\n.*?\n(?=\[\[(?!model\.lod))', '', t, flags=re.S)
    add = ''.join(f'''[[model]]
id = "{id}"
author = "Generated by forges.py"
tool = "forges.py"
license = "CC0-1.0"

[[model.lod]]
file = "{OUT}/{id}.gltf"

''' for id in FORGES)
    at = t.find('\n[[variant')
    t = t[:at + 1] + add + t[at + 1:] if at >= 0 else t.rstrip() + '\n\n' + add
    open(path, 'w').write(t)

if __name__ == '__main__':
    pack = sys.argv[1]
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    rng = np.random.default_rng(1248)
    for k, (name, paint) in enumerate(PICTURES.items()):
        m = paint(rng)
        if name in AGED:
            m = AGED[name](np.random.default_rng(9000 + k), m)
        save(pack, name, m)
    for id, spec in FORGES.items():
        print(id, spec['name'], write_gltf(os.path.join(pack, OUT, f'{id}.gltf'), build(spec)), 'triangles')
    manifest(pack)
