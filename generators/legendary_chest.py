#!/usr/bin/env python3
# The Legendary Chest (setup 0x02000F34: the Legendary and Gauntlet loot chests, Oswald's Chest) in the Ornate Chest's
# Gemini sheets (ornate_chest/*.webp), on the game's own model. Retail draws the two chests from the same design, the
# Legendary's in green where the Ornate's is turquoise: each sheet is laid over the whole picture it redraws, the
# turquoise matched to the Legendary's green and the iron to its iron, channel by channel as ornate_chest.py does.
# The green is polished stone, the rest metal.
#   python3 legendary_chest.py pack      writes pack/materials/ and the pictures' [[material]] rows; a second run
#                                        changes nothing.
import argparse, os, re, sys

import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ornate_chest
import townnet

CREDIT = 'author = "Generated with Gemini; laid by legendary_chest.py"\ntool = "legendary_chest.py"\nlicense = "CC0-1.0"\n'
# Each picture: the sheet that redraws it, its fingerprint, its size here, and its relief at most this many mm deep.
PICTURES = {'0x05002114': ('lock', 'picture 32x32 0043c3c383cb21ff', 256, 3.0),
            '0x05002115': ('lid', 'picture 64x64 7e01819d9d89007f', 512, 6.5),
            '0x05002116': ('front', 'picture 64x64 ffff91919181817c', 512, 6.0),
            '0x05002117': ('side', 'picture 64x64 ffff81999981803c', 512, 6.0)}
# The game's colours: each channel's 2, 10, 50, 90 and 98% texels, of its iron and of its green, in each picture.
MATCH = {
    'lock': {'iron': [[0.0, 0.0, 0.0], [0.024, 0.024, 0.024], [0.322, 0.322, 0.325], [0.631, 0.627, 0.631], [0.835, 0.835, 0.835]],
             'jade': [[0.128, 0.221, 0.081], [0.161, 0.271, 0.102], [0.29, 0.451, 0.204], [0.651, 0.773, 0.592], [0.799, 0.882, 0.776]]},
    'front': {'iron': [[0.0, 0.0, 0.0], [0.02, 0.031, 0.008], [0.106, 0.137, 0.133], [0.274, 0.294, 0.294], [0.498, 0.522, 0.515]],
              'jade': [[0.035, 0.106, 0.004], [0.059, 0.141, 0.016], [0.176, 0.329, 0.106], [0.478, 0.643, 0.396], [0.604, 0.71, 0.561]]},
    'side': {'iron': [[0.0, 0.0, 0.0], [0.012, 0.02, 0.008], [0.09, 0.118, 0.11], [0.29, 0.31, 0.314], [0.529, 0.545, 0.545]],
             'jade': [[0.043, 0.11, 0.004], [0.063, 0.151, 0.024], [0.19, 0.341, 0.122], [0.453, 0.624, 0.373], [0.596, 0.706, 0.557]]},
    'lid': {'iron': [[0.0, 0.0, 0.0], [0.004, 0.008, 0.0], [0.094, 0.122, 0.122], [0.301, 0.325, 0.325], [0.536, 0.549, 0.549]],
            'jade': [[0.035, 0.106, 0.004], [0.059, 0.137, 0.016], [0.173, 0.29, 0.125], [0.392, 0.548, 0.322], [0.509, 0.711, 0.424]]},
}
DEEPEST = 0.12                                  # metres of relief at black, at the deepest depth mapping (relief.py)
# The side's emblem glows softly (the developer's review, 12-17): its turquoise inside this box of the sheet (y0, y1, x0,
# x1 of 1000), brighter where it is paler, a full texel at GLOW (Pyreal's glow_map).
EMBLEM, GLOW = {'side': (150, 675, 205, 795)}, 0.4


def jade_of(a):
    """How much each texel is turquoise: its green and blue together over its red, the pale highlights and gems too,
    and not the dark iron."""
    j = np.clip(((a[..., 1] + a[..., 2]) / 2 - a[..., 0] - 0.03) / 0.05, 0, 1)
    j *= np.clip((np.maximum(a[..., 1], a[..., 2]) - 0.16) / 0.1, 0, 1)  # the dark iron stays iron
    j *= np.clip((a[..., 1] / np.maximum(a[..., 2], 1e-3) - 0.7) / 0.15, 0, 1)  # and the blue steel of the lid
    return np.clip(ndimage.grey_dilation(j, size=3) * 0.5 + j * 0.5, 0, 1)


def sheet(name):
    """A sheet's four panels, its turquoise in the Legendary's green and its iron in its iron."""
    a = ornate_chest.load(os.path.join(HERE, 'ornate_chest', name + '.webp'))
    p = {k: a[y:y + 1000, x:x + 1000].copy() for k, (x, y) in ornate_chest.QUAD.items()}
    a, q = p['alb'], [2, 10, 50, 90, 98]
    j = jade_of(a)
    t = np.array(MATCH[name]['iron'])
    lum = a.mean(2)
    out = ((1 - j) * np.interp(lum, np.percentile(lum[j < 0.5], q), t.mean(1)))[..., None] * (t[3] / t[3].mean())
    t = np.array(MATCH[name]['jade'])
    for c in range(3):
        out[..., c] += j * np.interp(a[..., c], np.percentile(a[..., c][j >= 0.5], q), t[:, c])
    p['alb'], p['jade'] = out, j
    return p


def pictures(name, side, mm):
    """Colour, normal, roughness, occlusion, height and metal pictures `side` square from a sheet."""
    p = sheet(name)
    z = side / 1000
    take = lambda a: ndimage.zoom(a, z, order=1) if a.ndim == 2 else np.dstack([ndimage.zoom(a[..., c], z, order=1) for c in range(a.shape[2])])
    alb, jade = take(p['alb']), take(p['jade'])
    nrm = take(p['nrm']) * 2 - 1
    nrm[..., 2] = np.maximum(nrm[..., 2], 0.05)
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    hgt, rough = take(p['hgt'].mean(2)), take(p['rough'].mean(2))
    hgt = (hgt - hgt.min()) / max(hgt.max() - hgt.min(), 1e-3)
    k = min(1.0, mm / 1000 / DEEPEST / max(1 - float(np.percentile(hgt, 0.5)), 1e-3))
    hgt = 1 - (1 - hgt) * k
    r = np.clip(0.3 + 0.45 * rough, 0, 1) * (1 - jade) + np.clip(0.04 + 0.08 * rough, 0, 1) * jade
    s = max(side * 0.006, 1.5)
    occ = 1 - 0.5 * np.clip((ndimage.gaussian_filter(hgt, s) - hgt) * 4, 0, 1)
    out = {'albedo': np.clip(alb, 0, 1), 'normal': nrm * 0.5 + 0.5, 'roughness': r, 'occlusion': occ,
           'height': np.clip(hgt, 0, 1), 'metal': 1 - jade}
    if name in EMBLEM:
        y0, y1, x0, x1 = EMBLEM[name]
        box = np.zeros((1000, 1000), np.float32)
        box[y0:y1, x0:x1] = 1
        lum = alb.mean(2)
        out['glow'] = jade * take(box) * np.clip(lum / max(float(np.percentile(lum[jade > 0.5], 95)), 1e-3), 0, 1)
    return out


def main(pack):
    out = os.path.join(pack, 'materials')
    path = os.path.join(pack, 'manifest.toml')
    text = open(path).read()
    for tex, (name, fp, side, mm) in PICTURES.items():
        made = pictures(name, side, mm)
        for kind, a in made.items():
            townnet.write(os.path.join(out, f'{tex}_{kind}.png'), a)
        row = (f'[[material]]\ntexture = "{tex}"\nfingerprint = "{fp}"\n'
               + ''.join(f'{k} = "materials/{tex}_{v}.png"\n' for k, v in (('base_color', 'albedo'), ('normal', 'normal'),
                         ('roughness', 'roughness'), ('occlusion', 'occlusion'), ('height', 'height'), ('metal_map', 'metal')))
               + (f'glow_map = "materials/{tex}_glow.png"\nglow = {GLOW}\n' if 'glow' in made else '')
               + f'brighten = 2\ndamp = 0.0\ngrit = "grit/metal.png"\ngrit_repeat = [1, 1]\n{CREDIT}')
        # In place of the picture's row, every other line as it stands.
        mine = re.search(r'(?m)^\[\[material\]\]\ntexture = "%s"\n(?:(?!\[).*\n)*?license = .*\n' % tex, text)
        text = text[:mine.start()] + row + text[mine.end():]
        print(f'{tex}: the Legendary Chest\'s {name}')
    open(path, 'w').write(text)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('pack', nargs='?', default='pack')
    main(ap.parse_args().pack)
