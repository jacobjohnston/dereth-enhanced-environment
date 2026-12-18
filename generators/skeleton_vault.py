#!/usr/bin/env python3
# The Skeletal Falatacot Reliquaries' pictures (setups 0x0200169A, 0x0200169B) painted anew with Gemini, each laid
# as a [[material]] in place of the game's picture wherever it is drawn. The developer had Gemini reimagine each
# picture from the game's own; each sheet in skeleton_vault/ holds its colour, height and normal panels side by side,
# in the game picture's layout. The colours are matched to the game's (MATCH), the height kept shallow to each
# picture's depth (LOOK), and a picture that repeats is cut where its sides match best so it tiles.
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
#   skeleton_vault.py <pack folder>     writes <pack>/skeleton_vault/ and the manifest's blocks; a second run changes nothing.
import os, re, subprocess, sys
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = 'skeleton_vault.py'
OUT = 'skeleton_vault'
CREDIT = f'author = "Generated with Gemini; laid by {TOOL}"\ntool = "{TOOL}"\nlicense = "CC0-1.0"\n'
# How deep the client's deepest relief reaches, metres (a height map's 0), as relief.py's DEEPEST.
DEEPEST = 0.12
# Each picture: its sheet, its maps' size, how deep its relief reaches (metres), its roughness on top and in its
# depths, how damp it is (the game picture's earlier material's), and which sides it repeats across (x, y).
LOOK = {
    '0x05002D3F': ('skulls', (1024, 1024), 0.06, (0.62, 0.92), 0.0, (True, True)),    # the skull pile
    '0x05002706': ('brick', (1024, 1024), 0.03, (0.84, 0.95), 0.0, (True, True)),     # mossy green brick
    '0x05002355': ('runes', (1024, 1024), 0.025, (0.82, 0.92), 0.0, (False, False)),  # the green rune panel
    '0x05002619': ('niche', (512, 1024), 0.12, (0.84, 0.95), 0.85, (True, False)),    # the skeleton in its niche
}
# The game's colours: each channel's 2, 10, 50, 90 and 98% texels in the picture each stands for.
MATCH = {
    '0x05002D3F': [[0.086, 0.094, 0.086], [0.125, 0.129, 0.125], [0.212, 0.212, 0.204], [0.376, 0.369, 0.345], [0.494, 0.478, 0.447]],
    '0x05002706': [[0.0, 0.008, 0.0], [0.031, 0.016, 0.0], [0.094, 0.094, 0.031], [0.259, 0.271, 0.129], [0.388, 0.412, 0.224]],
    '0x05002355': [[0.004, 0.0, 0.0], [0.004, 0.0, 0.0], [0.114, 0.224, 0.027], [0.345, 0.361, 0.067], [0.592, 0.525, 0.133]],
    '0x05002619': [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.063, 0.047, 0.031], [0.224, 0.141, 0.063], [0.322, 0.22, 0.11]],
}
# Pictures whose red paint glows (the runes), and how much redder than green and blue a texel must be to glow fully.
GLOW = {'0x05002355': (0.08, 0.22)}
# Texels cut from each panel's sides (Gemini's seams between panels); the texels a repeating picture's far side may
# overlap its near one, and how many its join is feathered across.
TRIM, OVERLAP, FEATHER = 3, (24, 140), 6


def sheet(name):
    """A sheet's colour, height and normal panels at their own size, stacked as nine channels."""
    path = os.path.join(HERE, OUT, f'{name}.jpg')
    sw, sh = map(int, subprocess.run(['magick', 'identify', '-format', '%w %h', path], capture_output=True, text=True,
                                     check=True).stdout.split())
    a = np.frombuffer(subprocess.run(['magick', path, '-depth', '8', 'rgb:-'], capture_output=True, check=True).stdout,
                      np.uint8).reshape(sh, sw, 3).astype(np.float32) / 255
    pw = sw // 3
    return np.concatenate([a[TRIM:sh - TRIM, k * pw + TRIM:(k + 1) * pw - TRIM] for k in range(3)], axis=-1)


def tiled(a, axis):
    """Made to repeat across `axis`: its far side laid over its near one where the two match best (OVERLAP), the
    join cut along the path where they differ least and feathered, and the far side's overlap dropped."""
    a = np.moveaxis(a, axis, 1)
    w = a.shape[1]
    look = lambda b: np.concatenate([b[..., :3], b[..., 3:4]], axis=-1)
    errs = {o: float(((look(a[:, :o]) - look(a[:, w - o:])) ** 2).mean()) for o in range(OVERLAP[0], OVERLAP[1] + 1)}
    o = min(errs, key=errs.get)
    near, far = a[:, :o], a[:, w - o:]
    E = ((look(near) - look(far)) ** 2).sum(-1)
    # The cheapest path down the overlap, one texel across at most each row: far to its left, near to its right.
    cost = E.copy()
    for r in range(1, len(cost)):
        prev = cost[r - 1]
        cost[r] += np.minimum(prev, np.minimum(np.r_[np.inf, prev[:-1]], np.r_[prev[1:], np.inf]))
    path = np.empty(len(cost), int)
    path[-1] = int(np.argmin(cost[-1]))
    for r in range(len(cost) - 2, -1, -1):
        j = path[r + 1]
        lo, hi = max(j - 1, 0), min(j + 2, o)
        path[r] = lo + int(np.argmin(cost[r, lo:hi]))
    x = np.arange(o)[None, :]
    k = np.clip((x - path[:, None]) / FEATHER + 0.5, 0, 1)[..., None]   # 0 far, 1 near
    out = a[:, :w - o].copy()
    out[:, :o] = far * (1 - k) + near * k
    return np.moveaxis(out, 1, axis)


def resized(a, w, h):
    return np.clip(ndimage.zoom(a, (h / a.shape[0], w / a.shape[1], 1), order=3), 0, 1)


def panels(name, w, h, wrap):
    """A sheet's colour, height and normal panels, made to repeat across the sides `wrap` names, at w x h."""
    a = sheet(name)
    for axis, on in ((1, wrap[0]), (0, wrap[1])):
        if on:
            a = tiled(a, axis)
    a = resized(a, w, h)
    return a[..., :3], a[..., 3:6], a[..., 6:]


def matched(colour, t):
    """Each channel's texels moved to the game picture's at its 2, 10, 50, 90 and 98% texels."""
    t = np.array(t)
    out = np.empty_like(colour)
    for c in range(3):
        q = np.percentile(colour[..., c], [2, 10, 50, 90, 98])
        q = np.maximum.accumulate(q + np.arange(5) * 1e-4)
        out[..., c] = np.interp(colour[..., c], q, t[:, c])
    return np.clip(out, 0, 1)


def write(path, a):
    h, w, c = a.shape
    subprocess.run(['magick', '-define', 'png:exclude-chunks=date,time', '-size', f'{w}x{h}', '-depth', '8', 'rgb:-', path],
                   input=(np.clip(np.nan_to_num(a), 0, 1) * 255 + 0.5).astype(np.uint8).tobytes(), check=True)


def grey(path, a):
    write(path, np.dstack([a, a, a]))


def pictures(pack, id):
    name, (w, h), depth, (r_top, r_deep), damp, (wx, wy) = LOOK[id]
    colour, height, normal = panels(name, w, h, (wx, wy))
    colour = matched(colour, MATCH[id])
    H = ndimage.gaussian_filter(height.mean(-1), 0.6)
    lo, hi = np.percentile(H, [1, 99])
    H = np.clip((H - lo) / (hi - lo), 0, 1)
    n = normal * 2 - 1
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-6
    out = os.path.join(pack, OUT)
    write(f'{out}/{id}_albedo.png', colour)
    write(f'{out}/{id}_normal.png', n * 0.5 + 0.5)
    grey(f'{out}/{id}_height.png', 1 - (1 - H) * depth / DEEPEST)
    grey(f'{out}/{id}_roughness.png', r_top + (r_deep - r_top) * (1 - H))
    grey(f'{out}/{id}_occlusion.png', 0.62 + 0.38 * H)
    glow = ''
    if id in GLOW:
        lo, hi = GLOW[id]
        red = colour[..., 0] - np.maximum(colour[..., 1], colour[..., 2])
        grey(f'{out}/{id}_glow.png', ndimage.gaussian_filter(np.clip((red - lo) / (hi - lo), 0, 1), 1.0))
        glow = f'glow_map = "{OUT}/{id}_glow.png"\n'
    return f'''[[material]]
texture = "{id}"
{{print}}base_color = "{OUT}/{id}_albedo.png"
normal = "{OUT}/{id}_normal.png"
roughness = "{OUT}/{id}_roughness.png"
occlusion = "{OUT}/{id}_occlusion.png"
height = "{OUT}/{id}_height.png"
{glow}damp = {damp}
{CREDIT}'''


def manifest(pack, blocks):
    """Each picture's block in place of its earlier [[material]] (an older era's variant blocks are left), keeping
    the fingerprint that block gave."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    for id, block in blocks.items():
        found = list(re.finditer(r'^\[\[material\]\]\ntexture = "' + id + r'"\n.*?\n(?=\n*\[\[|\Z)', t, re.S | re.M))
        if len(found) != 1:
            sys.exit(f'{id}: {len(found)} [[material]] blocks, not one')
        m = found[0]
        p = re.search(r'^fingerprint = "[^"]*"\n', m.group(0), re.M)
        t = t[:m.start()] + block.replace('{print}', p.group(0) if p else '') + t[m.end():]
    open(path, 'w').write(t)


if __name__ == '__main__':
    pack = sys.argv[1]
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    blocks = {id: pictures(pack, id) for id in LOOK}
    manifest(pack, blocks)
    for id in LOOK:  # relief.py's maps of the game's picture, now unused
        for k in ('fallback', 'normal', 'roughness', 'occlusion', 'height', 'damp'):
            p = os.path.join(pack, 'materials', f'{id}_{k}.png')
            if os.path.exists(p):
                os.remove(p)
