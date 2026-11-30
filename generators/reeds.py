# The cave reeds painted anew (0x020003F7's clump, picture 0x0500127E, the same in every era): a clump
# of dry reed blades drawn at four times retail's texels from curves and noise alone, in place of the
# player's blocky cut-out picture. The model's crossed cards each take half the picture from the
# clump's middle outward, roots on the bottom edge, so the blades rise from the bottom across its
# width. Each blade takes one of the player's picture's colour groups (its mean colours, found by
# clustering), and its brightness is matched, as chest.py does, so no retail pixel is copied. The cut-away ground takes
# its nearest blade's colour, so filtering draws no dark rim round a blade.
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
# reeds.py <pack folder> <the player's pictures>
import os, subprocess, sys
import numpy as np
from scipy import ndimage

TOOL = 'reeds.py'
ID = '0x0500127E'
# How many texels of the new picture to one of retail's, and the supersampling of each texel.
SCALE, SS = 4, 3
SEED = 1127
# Blades: how many, their root width and length (parts of the picture), and how many fold over.
BLADES = 18
WIDTH = (0.06, 0.11)
LENGTH = (0.6, 1.08)
FOLDED = 0.2
# The share of blades each colour group takes, darkest group first.
GROUP_SHARE = (0.2, 0.16, 0.27, 0.14, 0.23)
# A rusted blade's colour beside its group's, red, green and blue.
RUST = np.array([1.2, 0.82, 0.55])
# Dark at the root, as deep in a clump; lighter toward the tip.
ROOT_DARK = 0.5
LUMA = np.array([0.2126, 0.7152, 0.0722])


def read_rgba(path):
    w, h = map(int, subprocess.run(['magick', 'identify', '-format', '%w %h', path], capture_output=True,
                                   text=True, check=True).stdout.split())
    raw = subprocess.run(['magick', path, '-depth', '8', 'rgba:-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 4).astype(np.float64)


def write_rgba(path, a):
    h, w = a.shape[:2]
    subprocess.run(['magick', '-define', 'png:exclude-chunks=date,time', '-size', f'{w}x{h}', '-depth', '8',
                    'rgba:-', path], input=np.clip(np.rint(a), 0, 255).astype(np.uint8).tobytes(), check=True)


def ramp(retail):
    """The player's picture's five colour groups (k-means of its kept texels, darkest first), and the
    10th, 50th and 90th percentiles of its brightness."""
    rgb = retail[..., :3].reshape(-1, 3)
    kept = rgb[rgb.sum(1) > 12]
    luma = kept @ LUMA
    c = np.percentile(kept, [10, 30, 50, 70, 90], axis=0)
    for _ in range(40):
        group = ((kept[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        c = np.array([kept[group == k].mean(0) if (group == k).any() else c[k] for k in range(len(c))])
    return c[np.argsort(c @ LUMA)], np.percentile(luma, [10, 50, 90])


def noise(rng, n, octaves=3):
    """Smooth 1-D noise over n samples, -1 to 1."""
    out = np.zeros(n)
    for o in range(octaves):
        k = 4 * 2 ** o
        out += np.interp(np.linspace(0, k, n), np.arange(k + 1), rng.uniform(-1, 1, k + 1)) / 2 ** o
    return out / 1.75


def blade(rng, size):
    """One blade's centreline (points in texels, root first), half widths along it, and its tone."""
    # Roots across the bottom, thicker toward the clump's middle; tall blades stand nearer it.
    x0 = np.clip(rng.normal(0.52, 0.3), 0.03, 0.97)
    length = rng.uniform(*LENGTH) * (1.0 - 0.25 * abs(x0 - 0.52))
    lean = rng.normal(0.0, 0.32) + 0.5 * (0.52 - x0) * rng.uniform(0.0, 1.0)
    bend = rng.normal(0.0, 0.25)
    n = 96
    t = np.linspace(0, 1, n)
    # A gentle arc: it leans, then bends further toward its tip.
    ang = lean + bend * t ** 1.6
    folded = rng.uniform() < FOLDED
    if folded:
        # Snapped part way up: above the kink it hangs over, falling.
        k = rng.uniform(0.45, 0.75)
        side = np.sign(lean) or 1.0
        ang = np.where(t > k, ang + side * rng.uniform(1.4, 2.0), ang)
    step = length / (n - 1)
    dx = np.sin(ang) * step
    dy = -np.cos(ang) * step
    x = x0 + np.concatenate([[0], np.cumsum(dx[:-1])])
    y = 1.02 + np.concatenate([[0], np.cumsum(dy[:-1])])
    w = rng.uniform(*WIDTH) * 0.5
    # Narrow at its root, broadest a fifth of the way up, tapering to a point.
    half = w * (1 - t) ** 0.7 * (0.6 + 0.4 * np.clip(t / 0.2, 0, 1))
    tone = {
        'group': rng.choice(len(GROUP_SHARE), p=GROUP_SHARE),
        'dry': rng.uniform(0.0, 1.0),
        'rust': rng.uniform() < 0.12,
        'fold': rng.choice([-1.0, 1.0]),
        'streak': rng.uniform(0.4, 1.0),
        'depth': rng.uniform(0.75, 1.0),
    }
    return np.stack([x * size, y * size], 1), half * size, tone


def along(p, pts, half, chunk=8192):
    """Each point's distance from a centreline, how far along it (0 at the root, 1 at the tip) and
    which side of it, -1 to 1 of the half width there."""
    a, b = pts[:-1], pts[1:]
    ab = b - a
    ll = np.maximum((ab * ab).sum(-1), 1e-9)
    dist, tt, side = (np.empty(len(p)) for _ in range(3))
    for k in range(0, len(p), chunk):
        q = p[k:k + chunk, None, :]
        u = np.clip(((q - a) * ab).sum(-1) / ll, 0, 1)
        d2 = ((q - (a + u[..., None] * ab)) ** 2).sum(-1)
        seg = d2.argmin(1)
        i = np.arange(len(seg))
        dist[k:k + chunk] = np.sqrt(d2[i, seg])
        tt[k:k + chunk] = (seg + u[i, seg]) / len(ab)
        side[k:k + chunk] = np.sign(ab[seg, 0] * (q[i, 0, 1] - a[seg, 1]) - ab[seg, 1] * (q[i, 0, 0] - a[seg, 0]))
    hw = np.interp(tt, np.linspace(0, 1, len(half)), half)
    return dist, tt, side * np.clip(dist / np.maximum(hw, 1e-6), 0, 1)


def paint(retail, size):
    rng = np.random.default_rng(SEED)
    colours, (p10, p50, p90) = ramp(retail)
    n = size * SS
    rgb = np.zeros((n, n, 3))
    alpha = np.zeros((n, n))
    blades = sorted((blade(rng, n) for _ in range(BLADES)), key=lambda b: b[2]['depth'])
    for pts, half, tone in blades:
        lo = np.floor(pts.min(0) - half.max() - 2).astype(int).clip(0, n - 1)
        hi = np.ceil(pts.max(0) + half.max() + 2).astype(int).clip(0, n - 1)
        if (hi <= lo).any():
            continue
        yy, xx = np.mgrid[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
        dist, tt, s = along(np.stack([xx + 0.5, yy + 0.5], -1).reshape(-1, 2), pts, half)
        hw = np.interp(tt, np.linspace(0, 1, len(half)), half)
        inside = dist <= hw
        if not inside.any():
            continue
        # Its group's colour, rusted on some; a dry blade paler toward its tip.
        own = colours[tone['group']] * (RUST if tone['rust'] else 1.0)
        top = own + (colours[-1] - own) * 0.4 * tone['dry']
        c = own + (top - own) * np.clip(tt, 0, 1)[:, None]
        # Folded along its midrib: one half catches more light; the rib itself pale.
        shade = 1.0 + 0.16 * tone['fold'] * np.sign(s) * np.abs(s) ** 0.5
        shade *= 1.0 + 0.12 * np.exp(-(s / 0.12) ** 2)
        # Fine veins along it and blotches of age.
        vein = np.sin(s * np.pi * 7 + tone['streak'] * 9) * 0.05
        blotch = np.interp(tt, np.linspace(0, 1, 64), noise(rng, 64)) * 0.08
        shade *= 1.0 + vein + blotch
        shade *= ROOT_DARK + (1 - ROOT_DARK) * np.clip(tt * 1.4, 0, 1) ** 0.5
        shade *= tone['depth']
        c = c * shade[:, None]
        sl = (slice(lo[1], hi[1] + 1), slice(lo[0], hi[0] + 1))
        box = rgb[sl].reshape(-1, 3)
        abox = alpha[sl].reshape(-1)
        box[inside] = c[inside]
        abox[inside] = 1.0
        rgb[sl] = box.reshape(rgb[sl].shape)
        alpha[sl] = abox.reshape(alpha[sl].shape)
    # Down to the picture's texels: colour averaged over the kept samples, alpha their share.
    a = alpha.reshape(size, SS, size, SS).mean((1, 3))
    c = (rgb * alpha[..., None]).reshape(size, SS, size, SS, 3).sum((1, 3))
    c = c / np.maximum(alpha.reshape(size, SS, size, SS).sum((1, 3)), 1e-9)[..., None]
    # Retail's brightness: its kept texels' 10th, 50th and 90th percentiles.
    kept = a >= 0.5
    luma = c[kept] @ LUMA
    q10, q50, q90 = np.percentile(luma, [10, 50, 90])
    gain = (p90 - p10) / max(q90 - q10, 1e-6)
    target = (c @ LUMA - q50) * gain + p50
    c = c * (np.maximum(target, 1) / np.maximum(c @ LUMA, 1))[..., None]
    # The cut-away ground takes its nearest blade's colour.
    _, near = ndimage.distance_transform_edt(~kept, return_indices=True)
    c = c[near[0], near[1]]
    return np.dstack([c, a * 255])


def main():
    pack, pictures = sys.argv[1], sys.argv[2]
    retail = read_rgba(os.path.join(pictures, f'{ID}.png'))
    size = retail.shape[1] * SCALE
    out = os.path.join(pack, 'materials', f'{ID}_albedo.png')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    write_rgba(out, paint(retail, size))
    print(out)


if __name__ == '__main__':
    main()
