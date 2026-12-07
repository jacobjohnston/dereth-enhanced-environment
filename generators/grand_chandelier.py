# grand_chandelier.py: the grand chandelier over the Town Network hub's fountain, drawn by vault.py into the dome's model.
# Made here from turned and swept shapes: a gilt ceiling rose, chains fanning down to a great dark iron ring with gilt
# lips carrying a ring of candles, gilt arms and scrolls, an upper tier, an open cage on an iron stem, a small lower
# tier and a finial, in worn gilding and dark iron painted here.
# It hangs from the dome's crown where retail's centre lamp lights the hub, which lights it as the other chandeliers are.
import json, os, sys
import numpy as np
import townnet

# The hub's centre lamp (a bare 0x02000365), and where the chandelier hangs: the dome's crown over the fountain.
CENTRE_CELL, CENTRE_SETUP, AT = '0x00070144', '0x02000365', (70.0, -70.0)
# The great ring: its radius, its band's top under the crown, and its candles.
RING_R, RING_Z, RING_CANDLES = 2.1, -2.65, 15
# Chains from the rose to the ring.
CHAINS = 5
# The upper tier: its radius, height and candles.
UP_R, UP_Z, UP_CANDLES = 0.85, -1.62, 10
# The lower tier: its radius, its cups' height and its candles.
LOW_R, LOW_Z, LOW_CANDLES = 0.55, -3.5, 5
# The open cage round retail's lamp (about 3 m under the crown), so its light reaches the dome: top, bottom, bulge.
CAGE_TOP, CAGE_BOT, CAGE_R = -2.5, -3.3, 0.28
# Metres one repeat of the pictures covers, and their size.
TILE, SIDE = 0.4, 1024
def painted(name, stem):
    return {'name': name, 'doubleSided': True,
            'pbrMetallicRoughness': {'baseColorTexture': {'uri': f'{stem}_albedo.png'},
                                     'metallicRoughnessTexture': {'uri': f'{stem}_arm.png'},
                                     'metallicFactor': 1.0, 'roughnessFactor': 1.0},
            'normalTexture': {'uri': f'{stem}_normal.png'}, 'occlusionTexture': {'uri': f'{stem}_arm.png'}}
GOLD, IRON = painted('worn gilt', 'gilt'), painted('dark iron', 'iron')
# Metres of chain one repeat of its picture covers: two links.
CHAIN_REPEAT = 0.212
CHAIN = dict(painted('iron chain', 'chain'), alphaMode='MASK', alphaCutoff=0.5)
# The candles are the other chandeliers' own.
from chandelier import WAX, FLAME
MATERIALS = {'gold': GOLD, 'iron': IRON, 'chain': CHAIN, 'wax': WAX, 'flame': FLAME}


def normals(P, F):
    """Smooth normals by the faces' winding, shared across points at one place unless they turn more than 60 degrees."""
    N = np.zeros_like(P)
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    for k in range(3):
        np.add.at(N, F[:, k], fn)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    _, at = np.unique(np.round(P / 1e-5).astype(np.int64), axis=0, return_inverse=True)
    at = at.ravel()
    out = N.copy()
    for g in np.split(np.argsort(at, kind='stable'), np.flatnonzero(np.diff(np.sort(at))) + 1):
        if len(g) > 1:
            for i in g:
                near = g[N[g] @ N[i] > 0.5]
                s = N[near].sum(0)
                out[i] = s / max(np.linalg.norm(s), 1e-12)
    return out


def mesh(P, F, U=None):
    P, F = np.asarray(P, float), np.asarray(F, np.int64)
    keep = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1) > 1e-12
    F = F[keep]
    return P, normals(P, F), (np.zeros((len(P), 2)) if U is None else np.asarray(U, float)), F


def lathe(prof, sides, at=(0, 0, 0), lobes=0, depth=0.0):
    """A surface of turning: profile (radius, height) pairs about the upright through `at`; `lobes` scallops its radius."""
    a = np.linspace(0, 2 * np.pi, sides + 1)
    P, U, F = [], [], []
    prof = np.asarray(prof, float)
    # Whole repeats round, the profile's own length down.
    turns = max(1, round(2 * np.pi * prof[:, 0].max() / TILE))
    down = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]) / TILE
    for k, (r, z) in enumerate(prof):
        for t in a:
            rr = r * (1 + depth * np.cos(lobes * t)) if lobes else r
            P.append([at[0] + rr * np.cos(t), at[1] + rr * np.sin(t), at[2] + z])
            U.append([t / (2 * np.pi) * turns, down[k]])
    m = sides + 1
    for k in range(len(prof) - 1):
        for j in range(sides):
            a0, a1, b0, b1 = k * m + j, k * m + j + 1, (k + 1) * m + j, (k + 1) * m + j + 1
            F += [[a0, a1, b1], [a0, b1, b0]]
    return mesh(P, F, U)


def frames(path, closed=False):
    """Parallel-transported (tangent, normal, binormal) along a path."""
    path = np.asarray(path, float)
    T = np.gradient(path, axis=0) if not closed else np.roll(path, -1, 0) - np.roll(path, 1, 0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    ref = np.array([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0, 0])
    n = np.cross(T[0], ref); n /= np.linalg.norm(n)
    Ns = [n]
    for i in range(1, len(path)):
        n = Ns[-1] - T[i] * (Ns[-1] @ T[i]); n /= np.linalg.norm(n); Ns.append(n)
    Ns = np.array(Ns)
    return T, Ns, np.cross(T, Ns)


def sweep(path, section, closed=False, up=None, caps=True):
    """A tube along `path`: `section` is a closed list of (across, along-normal) offsets; `up` fixes the section's
    normal to one direction (a strap that stays flat in its plane)."""
    path = np.asarray(path, float)
    T, Ns, Bs = frames(path, closed)
    if up is not None:
        Bs = np.tile(np.asarray(up, float), (len(path), 1))
        Ns = np.cross(Bs, T); Ns /= np.linalg.norm(Ns, axis=1, keepdims=True)
        Bs = np.cross(T, Ns)
    secs = section if isinstance(section[0][0], (list, tuple)) else [section] * len(path)
    s = len(secs[0])
    P = [path[i] + Ns[i] * x + Bs[i] * y for i in range(len(path)) for x, y in secs[i]]
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]) / TILE
    rim = np.linalg.norm(np.diff(np.asarray(secs[0] + secs[0][:1], float), axis=0), axis=1).sum() / TILE
    U = [[along[i], rim * j / s] for i in range(len(path)) for j in range(s)]
    F = []
    rings = len(path) if not closed else len(path) + 1
    for i in range(rings - 1):
        a0, b0 = (i % len(path)) * s, ((i + 1) % len(path)) * s
        for j in range(s):
            k = (j + 1) % s
            F += [[a0 + j, a0 + k, b0 + k], [a0 + j, b0 + k, b0 + j]]
    if caps and not closed:
        n = len(P)
        P += [path[0], path[-1]]
        U += [[along[0], 0], [along[-1], 0]]
        last = (len(path) - 1) * s
        for j in range(s):
            k = (j + 1) % s
            F += [[n, k, j], [n + 1, last + j, last + k]]
    return mesh(P, F, U)


def circle(r, sides):
    return [(r * np.cos(t), r * np.sin(t)) for t in np.linspace(0, 2 * np.pi, sides, endpoint=False)]


def bezier(p0, p1, p2, p3, n):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


def radial(r, z, ang):
    return np.array([r * np.cos(ang), r * np.sin(ang), z])


def spin(P, ang):
    c, s = np.cos(ang), np.sin(ang)
    return P @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])


def chain(a, b, width=0.07):
    """Two crossed strips from a to b carrying the chain picture (cut out), one picture repeat to CHAIN_REPEAT metres."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a; length = np.linalg.norm(d); t = d / length
    side = np.cross(t, [0, 0, 1.0]); side /= np.linalg.norm(side)
    v = length / CHAIN_REPEAT
    out = []
    for w in (side, np.cross(t, side)):
        h = w * width / 2
        P = [a - h, a + h, b + h, b - h]
        out.append(mesh(P, [[0, 1, 2], [0, 2, 3]], [[0, 0], [1, 0], [1, v], [0, v]]))
    return out


def chain_picture(rng, W=64, H=192):
    """One repeat of a chain seen side on: a link face-on, then a link edge-on threaded through it, in rusty iron with
    the gaps cut out (colour with cut-out, occlusion-roughness-metal, normal)."""
    m = 0.07 / W
    x = (np.arange(W) + 0.5) * m - 0.035
    y = (np.arange(H) + 0.5) * m
    X, Y = np.meshgrid(x, y)
    L = CHAIN_REPEAT
    wire, rad, straight = 0.0095, 0.024, 0.032
    hgt = np.full(X.shape, -1.0)
    for c in (L / 4, L / 4 + L, L / 4 - L):
        # The face-on link: a stadium of wire round its centre line.
        dy = np.maximum(np.abs(Y - c) - straight, 0)
        dist = np.abs(np.hypot(X, dy) - rad)
        hgt = np.maximum(hgt, np.where(dist < wire, np.sqrt(np.maximum(wire ** 2 - dist ** 2, 0)), -1))
    for c in (3 * L / 4, 3 * L / 4 - L, 3 * L / 4 + L):
        # The edge-on link: a bar of wire.
        on = (np.abs(X) < wire) & (np.abs(Y - c) < straight + rad + wire * 0.5)
        hgt = np.maximum(hgt, np.where(on, np.sqrt(np.maximum(wire ** 2 - X ** 2, 0)), -1))
    solid = hgt > 0
    A = np.where(solid, hgt, 0)
    sx = (np.roll(A, -1, 1) - np.roll(A, 1, 1)) / (2 * m)
    sy = (np.roll(A, -1, 0) - np.roll(A, 1, 0)) / (2 * m)
    ln = np.sqrt(sx * sx + sy * sy + 1)
    nrm = np.dstack([-sx / ln / 2 + 0.5, sy / ln / 2 + 0.5, 1 / ln / 2 + 0.5])
    rust = np.clip(townnet.noise(rng, X.shape, 3) * 0.45 - 0.05, 0, 1)[..., None]
    rgb = np.array([0.1, 0.092, 0.085]) * (1 - rust) + np.array([0.3, 0.17, 0.09]) * rust
    rgb = rgb * (0.55 + 0.45 * np.clip(A / wire, 0, 1))[..., None]
    arm = np.dstack([0.6 + 0.4 * np.clip(A / wire, 0, 1), 0.55 + 0.3 * rust[..., 0], 0.85 - 0.5 * rust[..., 0]])
    return np.dstack([rgb, solid.astype(float)]), arm, nrm


def scroll(turns=1.2, r0=0.09, n=10):
    """A C-scroll curl in the x-z plane: a spiral tightening inward, its strap standing edge-on to it."""
    t = np.linspace(0, turns * 2 * np.pi, n)
    r = r0 * np.exp(-0.28 * t)
    return np.stack([r * np.sin(t), np.zeros_like(t), -r * np.cos(t)], 1)


def candle(x, y, z, cup=0.07, h=0.18, r=0.028):
    """A flat gilt drip pan with its candle and flame, the pan's foot at z: seen from below, so kept plain."""
    pan = lathe([(0.012, 0.045), (cup, 0.06)], 6, (x, y, z))
    top = z + 0.055
    # The pan hides the candle's foot.
    wax = lathe([(r, 0.0), (r, h), (0.0, h - 0.004)], 5, (x, y, top))
    flame = lathe([(0.0, 0.0), (0.011, 0.015), (0.0, 0.048)], 4, (x, y, top + h + 0.004))
    return pan, wax, flame


def model():
    """The chandelier, the rose's top at z 0 on its axis: {material: [parts]}."""
    out = {'gold': [], 'iron': [], 'chain': [], 'wax': [], 'flame': []}
    G, I = out['gold'], out['iron']
    # The rose: a scalloped gilt dish with a boss.
    dish = [(0.56, 0.0), (0.55, -0.025), (0.5, -0.04), (0.42, -0.05), (0.38, -0.085), (0.26, -0.1), (0.16, -0.12),
            (0.1, -0.17), (0.07, -0.2), (0.04, -0.22)]
    G.append(lathe(dish, 36, lobes=12, depth=0.06))
    G.append(lathe([(0.58, 0.0), (0.585, -0.015), (0.565, -0.03), (0.54, -0.03)], 48))
    G.extend(rose(dish))
    # The stem: iron, with gilt knops.
    I.append(lathe([(0.022, -0.2), (0.022, CAGE_TOP)], 10))
    for z, r in ((-0.48, 0.055), (-1.15, 0.06), (-2.05, 0.06)):
        G.append(lathe([(0.0, z + r), (r * 0.6, z + r * 0.8), (r, z), (r * 0.6, z - r * 0.8), (0.0, z - r)], 14))
    # The corona under the rose: a gilt ring with spikes.
    G.append(sweep([radial(0.32, -0.62, a) for a in np.linspace(0, 2 * np.pi, 30, endpoint=False)], circle(0.016, 6),
                   closed=True))
    for k in range(10):
        ang = 2 * np.pi * (k + 0.5) / 10
        c = radial(0.32, -0.62, ang)
        G.append(lathe([(0.018, 0.0), (0.012, 0.06), (0.0, 0.13)], 5, c))
        G.append(sweep([radial(0.022, -0.62, ang), radial(0.3, -0.62, ang)], circle(0.009, 5)))
    # The great ring: a dark iron band between gilt lips.
    I.append(lathe([(RING_R - 0.03, RING_Z - 0.14), (RING_R + 0.03, RING_Z - 0.14), (RING_R + 0.03, RING_Z - 0.14),
                    (RING_R + 0.03, RING_Z), (RING_R + 0.03, RING_Z), (RING_R - 0.03, RING_Z),
                    (RING_R - 0.03, RING_Z), (RING_R - 0.03, RING_Z - 0.14)], 45))
    for z in (RING_Z, RING_Z - 0.14):
        G.append(sweep([radial(RING_R + 0.008, z, a) for a in np.linspace(0, 2 * np.pi, 45, endpoint=False)],
                       circle(0.024, 6), closed=True))
    # Its candles, and a gilt drop and scroll under the band between them.
    for k in range(RING_CANDLES):
        ang = 2 * np.pi * k / RING_CANDLES
        x, y, _ = radial(RING_R, 0, ang)
        pan, wax, flame = candle(x, y, RING_Z + 0.012)
        G.append(pan); out['wax'].append(wax); out['flame'].append(flame)
        mid = ang + np.pi / RING_CANDLES
        # Turned so none of its faces lies in its scroll's plane.
        P, N_, U_, F_ = lathe([(0.0, 0.0), (0.02, -0.03), (0.032, -0.08), (0.018, -0.13), (0.0, -0.16)], 6)
        G.append((spin(P, mid + np.pi / 6) + radial(RING_R + 0.02, RING_Z - 0.16, mid), spin(N_, mid + np.pi / 6), U_, F_))
        G.append(sweep(spin(scroll() + [RING_R + 0.03, 0, RING_Z - 0.17], mid),
                       [(-0.004, -0.012), (0.004, -0.012), (0.004, 0.012), (-0.004, 0.012)],
                       up=radial(1, 0, mid + np.pi / 2)))
    # The cage: gilt collars and thin ribs, open round the lamp.
    G.append(lathe([(0.022, CAGE_TOP + 0.1), (0.1, CAGE_TOP + 0.02), (0.07, CAGE_TOP - 0.02), (0.06, CAGE_TOP - 0.05)], 16))
    G.append(lathe([(0.06, CAGE_BOT + 0.05), (0.08, CAGE_BOT), (0.1, CAGE_BOT - 0.03), (0.06, CAGE_BOT - 0.06)], 16))
    zs = np.linspace(CAGE_TOP - 0.03, CAGE_BOT + 0.03, 10)
    rs = 0.06 + (CAGE_R - 0.06) * np.sin(np.pi * (zs - zs[0]) / (zs[-1] - zs[0])) ** 0.8
    for k in range(8):
        ang = 2 * np.pi * k / 8
        G.append(sweep([radial(r_, z, ang) for r_, z in zip(rs, zs)], circle(0.011, 4)))
    G.append(sweep([radial(CAGE_R, (CAGE_TOP + CAGE_BOT) / 2, a) for a in np.linspace(0, 2 * np.pi, 32, endpoint=False)],
                   circle(0.012, 5), closed=True))
    # The arms from the cage to the ring, each with a curl at its root, under every third candle.
    for k in range(5):
        ang = 2 * np.pi * (k * 3) / RING_CANDLES
        arm = bezier(np.array([0.09, 0, CAGE_BOT - 0.02]), np.array([0.45 * RING_R, 0, -3.5]), np.array([0.85 * RING_R, 0, -3.25]),
                     np.array([RING_R - 0.02, 0, RING_Z - 0.15]), 18)
        G.append(sweep(spin(arm, ang), circle(0.018, 5)))
        curl = scroll(turns=1.1, r0=0.08, n=12) * [-1, 1, 1] + [0.42, 0, -3.35]
        G.append(sweep(spin(curl, ang), [(-0.004, -0.01), (0.004, -0.01), (0.004, 0.01), (-0.004, 0.01)],
                       up=radial(1, 0, ang + np.pi / 2)))
    # The chains, from the rose's rim to the ring over the arms.
    for k in range(CHAINS):
        ang = 2 * np.pi * (k * RING_CANDLES // CHAINS) / RING_CANDLES + np.pi / RING_CANDLES
        top, bottom = radial(0.48, -0.05, ang), radial(RING_R, RING_Z - 0.07, ang)
        out['chain'].extend(chain(top, bottom))
        G.append(lathe([(0.0, 0.03), (0.028, 0.0), (0.0, -0.03)], 8, bottom + [0, 0, 0.11]))
    # The upper tier: a gilt collar on the stem, arms out to a gilt ring, and its candles.
    G.append(lathe([(0.022, UP_Z + 0.12), (0.07, UP_Z + 0.06), (0.09, UP_Z), (0.07, UP_Z - 0.05), (0.022, UP_Z - 0.1)], 16))
    G.append(sweep([radial(UP_R, UP_Z - 0.02, a) for a in np.linspace(0, 2 * np.pi, 30, endpoint=False)],
                   circle(0.016, 5), closed=True))
    for k in range(UP_CANDLES):
        ang = 2 * np.pi * (k + 0.5) / UP_CANDLES
        if k % 2 == 0:
            arm = bezier(np.array([0.08, 0, UP_Z]), np.array([0.35, 0, UP_Z - 0.2]), np.array([0.7, 0, UP_Z - 0.18]),
                         np.array([UP_R, 0, UP_Z - 0.02]), 12)
            G.append(sweep(spin(arm, ang), circle(0.014, 5)))
        x, y, _ = radial(UP_R, 0, ang)
        pan, wax, flame = candle(x, y, UP_Z - 0.01, cup=0.055, h=0.15, r=0.024)
        G.append(pan); out['wax'].append(wax); out['flame'].append(flame)
    # The lower tier: a small iron ring carried on gilt arms, with its candles.
    I.append(sweep([radial(LOW_R, LOW_Z - 0.01, a) for a in np.linspace(0, 2 * np.pi, 24, endpoint=False)],
                   circle(0.012, 5), closed=True))
    for k in range(LOW_CANDLES):
        ang = 2 * np.pi * (k + 0.5) / LOW_CANDLES
        arm = bezier(np.array([0.08, 0, CAGE_BOT - 0.04]), np.array([0.3, 0, LOW_Z - 0.16]), np.array([0.5, 0, LOW_Z - 0.14]),
                     np.array([LOW_R, 0, LOW_Z - 0.01]), 12)
        G.append(sweep(spin(arm, ang), circle(0.014, 5)))
        x, y, _ = radial(LOW_R, 0, ang)
        pan, wax, flame = candle(x, y, LOW_Z, cup=0.055, h=0.14, r=0.024)
        G.append(pan); out['wax'].append(wax); out['flame'].append(flame)
    # The finial: a gilt ball and a long drop.
    d = CAGE_BOT - 0.06 + 3.2
    G.append(lathe([(0.06, -3.2 + d), (0.09, -3.25 + d), (0.11, -3.32 + d), (0.1, -3.4 + d), (0.07, -3.45 + d),
                    (0.075, -3.5 + d), (0.06, -3.6 + d), (0.035, -3.75 + d), (0.012, -3.88 + d), (0.0, -3.9 + d)], 16))
    G.append(lathe([(0.0, -3.88 + d), (0.022, -3.9 + d), (0.03, -3.93 + d), (0.022, -3.96 + d), (0.0, -3.98 + d)], 10))
    return out


def bead(c, r, sides=4):
    return lathe([(0.0, r), (r, 0.0), (0.0, -r)], sides, c)


def rose(dish):
    """The rose's ornament under its dish: a ring of beads, eight curling acanthus leaves with a boss between each, and
    a cone of leaves where the stem leaves it."""
    rs, zs = np.array(dish)[::-1, 0], np.array(dish)[::-1, 1]
    def under(r, off=0.0):
        return float(np.interp(r, rs, zs)) - off
    out = []
    for r, n, size in ((0.515, 24, 0.016),):
        for k in range(n):
            out.append(bead(radial(r, under(r, 0.008), 2 * np.pi * (k + 0.5) / n), size))
    for k in range(8):
        ang = 2 * np.pi * k / 8
        t = np.linspace(0, 1, 9)
        rr = 0.15 + 0.3 * t
        z = np.array([under(x, 0.012) for x in rr]) - 0.025 * np.sin(np.pi * t)
        # The tip turns down and back on itself.
        tip = t > 0.8
        q = (t[tip] - 0.8) / 0.2
        rr[tip] = rr[tip][0] + 0.04 * np.sin(q * np.pi * 0.9)
        z[tip] = z[tip][0] - 0.04 * (1 - np.cos(q * np.pi * 0.9))
        path = [radial(a, b, ang) for a, b in zip(rr, z)]
        w = 0.015 + 0.06 * np.sin(np.pi * np.clip(t * 1.15, 0, 1)) ** 0.7
        w[-1] = 0.004
        secs = [[(0.0, -x), (0.01, 0.0), (0.0, x), (-0.004, 0.0)] for x in w]
        out.append(sweep(path, secs, up=radial(1, 0, ang + np.pi / 2)))
        out.append(bead(radial(0.37, under(0.37, 0.01), ang + np.pi / 8), 0.024, 4))
    out.append(lathe([(0.075, -0.205), (0.095, -0.24), (0.045, -0.31), (0.024, -0.34)], 16, lobes=8,
                     depth=0.18))
    return out


def picture(rng, kind):
    """Colour, occlusion-roughness-metal and normal pictures, tiling, of worn gilding over iron or of dark iron."""
    S = (SIDE, SIDE)
    big, mid, fine = (townnet.noise(rng, S, w) for w in (90, 22, 3))
    def ramp(x, lo, hi):
        return np.clip((x - lo) / (hi - lo), 0, 1)
    if kind == 'gilt':
        tarnish = ramp(big + 0.45 * mid, -0.2, 1.6)
        # Gilding worn through to the iron under it, at the proud and handled places.
        worn = townnet.blur(ramp(0.5 * big + 0.7 * mid + 0.35 * fine, 1.35, 1.75), 1.2)
        grime = ramp(fine + 0.3 * mid, 1.6, 2.6)
        gold = np.array([0.8, 0.6, 0.29]) * (1 + 0.06 * fine[..., None])
        dull = np.array([0.45, 0.34, 0.18])
        under = np.array([0.17, 0.14, 0.11])
        rgb = gold * (1 - 0.75 * tarnish[..., None]) + dull * 0.75 * tarnish[..., None]
        rgb = rgb * (1 - worn[..., None]) + under * worn[..., None]
        rgb *= 1 - 0.45 * grime[..., None]
        rough = 0.28 + 0.24 * tarnish + 0.3 * worn + 0.15 * grime + 0.03 * fine
        metal = 1 - 0.2 * tarnish - 0.15 * worn - 0.3 * grime
        occ = 1 - 0.18 * tarnish - 0.2 * grime
        hgt = -0.25 * ramp(fine, 1.4, 2.8) - 0.2 * worn + 0.08 * mid
    else:
        rust = ramp(big + 0.6 * mid + 0.25 * fine, 0.9, 2.2)
        pits = ramp(fine, 1.5, 2.8)
        iron = np.array([0.095, 0.088, 0.082]) * (1 + 0.1 * mid[..., None])
        brown = np.array([0.3, 0.17, 0.09]) * (1 + 0.15 * fine[..., None])
        rgb = iron * (1 - rust[..., None]) + brown * rust[..., None]
        rgb *= 1 - 0.35 * pits[..., None]
        rough = 0.5 + 0.3 * rust + 0.1 * pits + 0.03 * fine
        metal = 0.85 - 0.6 * rust
        occ = 1 - 0.25 * pits
        hgt = -0.5 * pits + 0.25 * rust * ramp(mid, 0, 2) + 0.05 * mid
    # Height in millimetres across a texel of TILE metres.
    A = hgt * 0.0006
    m = TILE / SIDE
    sx = (np.roll(A, -1, 1) - np.roll(A, 1, 1)) / (2 * m)
    sy = (np.roll(A, -1, 0) - np.roll(A, 1, 0)) / (2 * m)
    ln = np.sqrt(sx * sx + sy * sy + 1)
    nrm = np.dstack([-sx / ln / 2 + 0.5, sy / ln / 2 + 0.5, 1 / ln / 2 + 0.5])
    return np.clip(rgb, 0, 1), np.dstack([occ, rough, metal]), nrm


def paint(out, seed=4127):
    """The gilt, iron and chain pictures beside the dome's model."""
    rng = np.random.default_rng(seed)
    for kind in ('gilt', 'iron'):
        rgb, arm, nrm = picture(rng, kind)
        townnet.write(os.path.join(out, f'{kind}_albedo.png'), rgb)
        townnet.write(os.path.join(out, f'{kind}_arm.png'), arm)
        townnet.write(os.path.join(out, f'{kind}_normal.png'), nrm)
    for name, a in zip(('albedo', 'arm', 'normal'), chain_picture(rng)):
        townnet.write(os.path.join(out, f'chain_{name}.png'), a)


def merged(parts):
    P, N, U, F, base = [], [], [], [], 0
    for p, n, u, f in parts:
        P.append(p); N.append(n); U.append(u); F.append(f + base); base += len(p)
    return np.concatenate(P), np.concatenate(N), np.concatenate(U), np.concatenate(F)


def hang(lamps_path, room_of, out):
    """The chandelier in the landblock's frame under the dome's crown, by the cell whose model draws it: (cell,
    [(positions, normals, uvs, triangles, material)]), or None when the hub's centre lamp is not in the dump."""
    for line in open(lamps_path):
        l = json.loads(line)
        if l['cell'] == CENTRE_CELL and l['setup'] == CENTRE_SETUP:
            room = room_of(AT[0], AT[1], l['p'][2])
            if room is None:
                return None
            cell, vault, _ = room
            paint(out)
            at = np.array([AT[0], AT[1], vault])
            parts = [merged(v) + (m,) for m, v in model().items()]
            print(f'the grand chandelier: {sum(len(p[3]) for p in parts)} triangles, its rose at {vault:.2f} m',
                  file=sys.stderr)
            return cell, [(p + at, n, u, f, m) for p, n, u, f, m in parts]
    return None


if __name__ == '__main__':
    for m, v in model().items():
        print(m, sum(len(p[3]) for p in v), 'triangles')
