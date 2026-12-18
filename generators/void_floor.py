# The violet rock of the Temple of Stirring Shadows and its kin as a void: the player's own picture seen in layers far
# below a smooth surface, drifting slowly (Pyreal's `void_depth`, `void_drift`, `void_tile` and `void_rect`). The floor,
# the ceiling and the rock walls, whose stone trim stays on the surface.
# void_floor.py <pack folder> <the player's pictures, as PNGs named by id>    a second run changes nothing.
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fallback

# Each picture's fingerprint, the metres its near layer lies down (its far layers lie at no distance at all), the repeats a second its layers drift, the metres
# one repeat covers across, and the part of the picture that is rock (left, top, width, height), all of it if none.
VOIDS = {'0x05002712': ('picture 256x256 207c38783f3eb900', 0.3, 0.005, 3.0, None),       # floor
         '0x05002713': ('picture 256x256 b034180838b99df4', 0.3, 0.005, 3.0, None),       # ceiling
         '0x05002715': ('picture 128x256 ff4081598183c111', 0.3, 0.005, 2.0, [0, 0, 1, 0.905]),    # trim below
         '0x05002717': ('picture 128x256 00383a912438ffff', 0.3, 0.005, 2.0, [0, 0.191, 1, 0.809])}  # trim above


def block(id, print_, depth, drift, tile, rect):
    return (f'[[material]]\ntexture = "{id}"\nfingerprint = "{print_}"\nbase_color = "materials/{id}_fallback.png"\n'
            f'keep_retail_picture = true\nvoid_depth = {depth}\nvoid_drift = {drift}\nvoid_tile = {tile}\n'
            + (f'void_rect = {rect}\n' if rect else '') + 'author = "Worked out from the player\'s own picture by void_floor.py"\ntool = "void_floor.py"\nlicense = "CC0-1.0"\n')


def main(pack, pictures):
    path = os.path.join(pack, 'manifest.toml')
    text = open(path).read()
    for id, (print_, *void) in VOIDS.items():
        fallback.write(os.path.join(pack, 'materials', f'{id}_fallback.png'), fallback.average(os.path.join(pictures, f'{id}.png')))
        row = block(id, print_, *void)
        mine = re.search(r'(?m)^\[\[material\]\]\ntexture = "%s"\n(?:(?!\[\[).*\n)*?license = .*\n' % id, text)
        if mine:
            text = text[:mine.start()] + row + text[mine.end():]
            continue
        # Beside its neighbours, before the first material for a later picture.
        later = next(m for m in re.finditer(r'(?m)^\[\[material\]\]\ntexture = "(0x[0-9A-F]{8})"\n', text) if m.group(1) > id)
        text = text[:later.start()] + row + '\n' + text[later.start():]
    open(path, 'w').write(text)


if __name__ == '__main__':
    main(*sys.argv[1:3])
