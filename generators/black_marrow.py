#!/usr/bin/env python3
# The Black Marrow Reliquary (setup 0x020012E4) and the Ancient Reliquaries that share its model. Its brick
# (0x05002790) and lock plate (0x050024D2) keep the player's own pictures and take their relief from Gemini's height
# and normal panels (black_marrow/*.webp, each the height beside the normal, cut from Gemini's sheets with their colour
# panel left out). The brick is also 678 dungeon walls, and the lock plate 109 dungeon statics. Its black panels
# (0x050025DD) are painted anew as polished obsidian with grey smoke in it. Its skull niche is skeleton_vault.py's.
# Needs Python with numpy and scipy, and ImageMagick (`magick`).
#   black_marrow.py <pack folder>    writes its maps and four [[material]] blocks; a second run changes nothing.
import os, re, subprocess, sys

import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'black_marrow')
TOOL = 'black_marrow.py'
# How deep the client's deepest relief reaches, metres (a height map's 0), as relief.py's.
DEEPEST = 0.12
# Each picture: its sheet, the maps' size, its relief at most this deep (metres), whether it tiles (walls), its
# roughness, how damp, its grit and repeats, whether a metal, and the player's picture's average colour (fallback).
LOOK = {
    '0x05002790': dict(sheet='brick', size=(512, 512), deep=DEEPEST, tiles=True, rough=0.86, damp=0.0,
                       grit='rock', grit_repeat=(2, 3), metal=False, colour=(0.298, 0.188, 0.102),
                       fingerprint='picture 128x128 41db9bee80c79180'),
    '0x050024D2': dict(sheet='lock', size=(256, 256), deep=0.005, tiles=False, rough=0.3, damp=0.0,
                       grit='metal', grit_repeat=(1, 1), metal=True, colour=(0.557, 0.420, 0.204),
                       fingerprint='picture 64x64 007f477f7e6f0100'),
}
OBSIDIAN = '0x050025DD'
OBSIDIAN_PRINT = 'picture 64x64 00201050fbdf1e0a'
# The player's smoky picture's 50, 90 and 98% texels, which the painting keeps.
SMOKE = (0.0, 0.129, 0.29)
CREDIT = 'author = "Relief generated with Gemini; laid by black_marrow.py"\ntool = "black_marrow.py"\nlicense = "CC0-1.0"\n'
PAINTED = 'author = "Painted by black_marrow.py"\ntool = "black_marrow.py"\nlicense = "CC0-1.0"\n'


def load(p):
    w, h = map(int, subprocess.run(['magick', 'identify', '-format', '%w %h', p], capture_output=True, text=True, check=True).stdout.split())
    out = subprocess.run(['magick', p, '-depth', '8', 'rgb:-'], capture_output=True, check=True).stdout
    return np.frombuffer(out, np.uint8).reshape(h, w, 3).astype(np.float64) / 255


def write(path, a):
    a = a if a.ndim == 3 else np.dstack([a, a, a])
    h, w, c = a.shape
    if c == 3:
        a = np.dstack([a, np.ones((h, w))])
    subprocess.run(['magick', '-define', 'png:exclude-chunks=date,time', '-size', f'{w}x{h}', '-depth', '8', 'rgba:-', path],
                   input=(np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes(), check=True)


def resized(a, w, h):
    """Averaged down to w by h."""
    k = a.shape[1] / w
    s = (k / 2, k / 2) + ((0,) if a.ndim == 3 else ())
    a = ndimage.gaussian_filter(a, s, mode='nearest')
    zoom = (h / a.shape[0], w / a.shape[1]) + ((1,) if a.ndim == 3 else ())
    return ndimage.zoom(a, zoom, order=1, mode='nearest', grid_mode=True)


def seamless(a, band=12):
    """The edges eased toward each other, so the picture repeats with no seam."""
    a = a.copy()
    for axis in (0, 1):
        n = a.shape[axis]
        first, last = np.take(a, [0], axis), np.take(a, [n - 1], axis)
        d = ndimage.gaussian_filter(last - first, (2, 2, 0)[:a.ndim], mode='wrap') / 2
        ramp = np.clip(1 - np.arange(n) / band, 0, 1)
        shape = [1] * a.ndim
        shape[axis] = n
        a = a + d * ramp.reshape(shape) - d * ramp[::-1].reshape(shape)
    return a


def relief(id, look):
    """The height, normal, occlusion and roughness maps from the picture's Gemini panels."""
    sheet = load(os.path.join(SRC, look['sheet'] + '.webp'))
    pw = (sheet.shape[1] - 1) // 2
    H, N = sheet[:, :pw].mean(-1), sheet[:, pw + 1:2 * pw + 1] * 2 - 1
    lo, hi = np.percentile(H, [0.5, 99.5])
    H = np.clip((H - lo) / (hi - lo), 0, 1)
    w, h = look['size']
    H, N = resized(H, w, h), resized(N, w, h)
    if look['tiles']:
        H, N = seamless(H), seamless(N)
    N = N / np.linalg.norm(N, axis=-1, keepdims=True)
    hgt = 1 - (1 - np.clip(H, 0, 1)) * look['deep'] / DEEPEST
    # Shade in the hollows, from how far each texel lies under its surroundings.
    under = np.clip(ndimage.gaussian_filter(H, w / 40, mode='wrap' if look['tiles'] else 'nearest') - H, 0, 1)
    occ = np.clip(1 - 1.2 * under, 0.6, 1)
    # Rougher in the hollows; a metal's raised parts worn smooth.
    rough = np.clip(look['rough'] + (0.2 if look['metal'] else 0.08) * (1 - H) - (0.05 if look['metal'] else 0.0), 0, 1)
    return hgt, N / 2 + 0.5, occ, rough


def periodic_noise(rng, n, sigma):
    """Smooth noise that repeats, sigma texels across, standard deviation one."""
    f = np.fft.fftfreq(n)
    k = np.exp(-2 * (np.pi * sigma) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2))
    a = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * k))
    return (a - a.mean()) / a.std()


def obsidian(n=256):
    """Black glass with thin veils of grey smoke drawn through it, and the shallow shell-shaped ripples of a polished
    break: its colour, normal and roughness."""
    rng = np.random.default_rng(25)
    yy, xx = np.mgrid[0:n, 0:n] / n
    # Smoke: the ridges of noise run mostly up the picture, wandered sideways and in depth, thinned to veils.
    wy, wx = periodic_noise(rng, n, 28) * 0.05 * n, periodic_noise(rng, n, 28) * 0.05 * n
    base = ndimage.gaussian_filter(rng.standard_normal((n, n)), (9, 4), mode='wrap')
    base = (base - base.mean()) / base.std()
    rows, cols = np.mgrid[0:n, 0:n].astype(float)
    veil = ndimage.map_coordinates(base, [rows + wy, cols + wx], order=1, mode='grid-wrap')
    ridge = np.clip(1 - np.abs(veil) / 1.2, 0, 1) ** 6
    smoke = ridge * np.clip(periodic_noise(rng, n, 22) * 0.7 + 0.35, 0, 1)
    # The smoke's 90 and 98% as the player's picture's; the glass between it black with a cool tinge.
    p90, p98 = np.percentile(smoke, [90, 98])
    v = np.interp(smoke, [0, p90, p98, max(smoke.max(), p98 + 1e-6)], [0.012, SMOKE[1], SMOKE[2], 0.42])
    colour = np.dstack([v * 0.96, v * 0.98, v * 1.04 + 0.004])
    # Shallow ripples about a few centres, as on a polished break, and a slow swell.
    A = np.zeros((n, n))
    for cx, cy in rng.random((6, 2)):
        dx, dy = (xx - cx + 0.5) % 1 - 0.5, (yy - cy + 0.5) % 1 - 0.5
        r = np.sqrt(dx * dx + dy * dy)
        A += np.sin(r * 60 + rng.uniform(0, 6.3)) * np.exp(-r * 5)
    A = A * 0.0012 + periodic_noise(rng, n, 30) * 0.004
    gx, gy = np.gradient(A, 1 / n)
    nx, ny = -gx, gy
    l = np.sqrt(nx * nx + ny * ny + 1)
    normal = np.dstack([nx / l, ny / l, 1 / l]) / 2 + 0.5
    rough = np.clip(0.06 + 0.12 * smoke, 0, 1)
    return colour, normal, rough


def block(id, look):
    k = 'metal = true\nbrighten = 1\n' if look['metal'] else ''
    return (f'[[material]]\ntexture = "{id}"\nfingerprint = "{look["fingerprint"]}"\n'
            f'base_color = "materials/{id}_fallback.png"\nkeep_retail_picture = true\n'
            f'normal = "materials/{id}_normal.png"\nroughness = "materials/{id}_roughness.png"\n'
            f'occlusion = "materials/{id}_occlusion.png"\nheight = "materials/{id}_height.png"\n'
            f'damp = {look["damp"]}\ngrit = "grit/{look["grit"]}.png"\n'
            f'grit_repeat = [{look["grit_repeat"][0]}, {look["grit_repeat"][1]}]\n{k}{CREDIT}')


def obsidian_block():
    id = OBSIDIAN
    printed = f'fingerprint = "{OBSIDIAN_PRINT}"\n' if OBSIDIAN_PRINT else ''
    return (f'[[material]]\ntexture = "{id}"\n{printed}'
            f'base_color = "materials/{id}_obsidian.png"\nnormal = "materials/{id}_normal.png"\n'
            f'roughness = "materials/{id}_roughness.png"\n{PAINTED}')


def main(args):
    pack = args[0]
    out = os.path.join(pack, 'materials')
    for id, look in LOOK.items():
        hgt, nrm, occ, rough = relief(id, look)
        write(f'{out}/{id}_height.png', hgt)
        write(f'{out}/{id}_normal.png', nrm)
        write(f'{out}/{id}_occlusion.png', occ)
        write(f'{out}/{id}_roughness.png', rough)
        write(f'{out}/{id}_fallback.png', np.tile(np.array(look['colour']), (4, 4, 1)))
        old = f'{out}/{id}_metal.png'
        if os.path.exists(old):
            os.remove(old)
    colour, normal, rough = obsidian()
    write(f'{out}/{OBSIDIAN}_obsidian.png', colour)
    write(f'{out}/{OBSIDIAN}_normal.png', normal)
    write(f'{out}/{OBSIDIAN}_roughness.png', rough)
    # Each block in its place, the obsidian after the lock plate's, so the manifest's other entries keep their order.
    path = os.path.join(pack, 'manifest.toml')
    text = open(path).read()
    blocks = re.split(r'\n(?=\[\[)', text)
    texture = lambda b: (re.search(r'^texture = "(0x[0-9A-F]{8})"$', b, re.M) or [None, None])[1] if b.startswith('[[material]]') else None
    made, kept = {**{id: block(id, look) for id, look in LOOK.items()}, OBSIDIAN: obsidian_block()}, []
    for b in blocks:
        t = texture(b)
        if t == OBSIDIAN:
            continue
        if t in made:
            tail = b[len(b.rstrip('\n')):]
            kept.append(made[t].rstrip('\n') + tail)
            if t == '0x050024D2':
                kept[-1] = kept[-1].rstrip('\n') + '\n\n' + made[OBSIDIAN].rstrip('\n') + tail
        else:
            kept.append(b)
    open(path, 'w').write('\n'.join(kept))
    for id in [*LOOK, OBSIDIAN]:
        print(id, 'written')


if __name__ == '__main__':
    main(sys.argv[1:])
