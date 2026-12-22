# The Rolling Ball of Death drawn round: its sphere 0x01002BA2 (Rolling Death's four setups, three
# more and the Ball of Fire) read from the player's files, every triangle cut alike as orbs.py cuts
# an orb and its points laid on the ball. Each triangle keeps its texture coordinates and is bound to
# its retail surface by index (glTF extras.retail_surface), so the ball keeps the palette the element
# lays on it in every era. No retail point or pixel goes into the pack.
# Needs Python with numpy, and pyreal-art (ART, else on the PATH) with End of Retail's files (DAT).
# balls.py <pack folder>
import json, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import orbs

TOOL = 'balls.py'
BALLS = {'0x01002BA2': 'Rolling Ball of Death, Ball of Fire'}
# At most five times retail's 80 triangles.
orbs.MOST = 400


def bind(path, prims):
    """Binds each primitive to its retail surface by index in place of by id."""
    doc = json.load(open(path))
    doc['asset']['generator'] = TOOL
    for k, m in enumerate(doc['materials']):
        m['extras'] = {'retail_surface': k, 'retail_part': 0}
    open(path, 'w').write(json.dumps(doc, indent=1))


def block(gfx):
    return f'''[[model]]
id = "{gfx}"
foliage = false
wind = 0
trunk = false
author = "Made by {TOOL} from the player's own ball"
tool = "{TOOL}"
license = "CC0-1.0"

[[model.lod]]
file = "balls/{gfx}.gltf"
'''


def main(args):
    pack = args[0]
    os.makedirs(os.path.join(pack, 'balls'), exist_ok=True)
    for gfx, name in BALLS.items():
        prims, mid, r, on, n = orbs.make(gfx)
        if prims is None:
            sys.exit(f'{gfx} ({name}): not round enough ({on:.0%} on its ball, cut {n} times)')
        path = os.path.join(pack, 'balls', f'{gfx}.gltf')
        orbs.gltf(path, prims)
        bind(path, prims)
        tris = sum(len(p['I']) // 3 for p in prims)
        print(f'{gfx} ({name}): ball r {r * 100:.1f} cm, {on:.0%} on it, cut {n} times, {tris} triangles')
    open(os.path.join(pack, 'balls.toml'), 'w').write('\n'.join(block(g) for g in BALLS))


if __name__ == '__main__':
    main(sys.argv[1:])
