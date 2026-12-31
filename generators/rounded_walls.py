#!/usr/bin/env python3
# Marks the materials of the walls in tables/rounded-walls.tsv with `rounds = true`, whose outside
# corners Pyreal's Natural Edges rounds, and takes the mark off every other material.
# Run after the generators that write materials. A second run changes nothing.
#
# rounded_walls.py [<manifest.toml>]
import os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
MANIFEST = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'pack', 'manifest.toml')
MARK = 'rounds = true'

walls = {}
for line in open(os.path.join(ROOT, 'tables', 'rounded-walls.tsv')):
    if line.strip() and not line.startswith('#'):
        picture, print_ = line.rstrip('\n').split('\t')
        walls.setdefault(picture.upper(), set()).add(print_)


def strings(block, key):
    m = re.search(rf'^{key} = (\[.*?\]|"[^"]*")', block, re.M | re.S)
    return re.findall(r'"([^"]*)"', m.group(1)) if m else []


blocks = re.split(r'(?m)^(?=\[)', open(MANIFEST).read())
marked, found = 0, set()
for k, block in enumerate(blocks):
    if not re.match(r'\[\[(variant\.)?material\]\]', block):
        continue
    block = block.replace(MARK + '\n', '')
    prints = strings(block, 'fingerprint')
    for i, picture in enumerate(strings(block, 'texture')):
        want = walls.get(picture.upper(), set())
        if (prints[i] in want) if i < len(prints) else want:
            found |= {(picture.upper(), p) for p in (prints[i:i + 1] or want)}
            block = re.sub(r'(?m)^(base_color = )', MARK + r'\n\1', block, count=1)
            marked += 1
            break
    blocks[k] = block
open(MANIFEST, 'w').write(''.join(blocks))
missing = sorted((p, f) for p, fs in walls.items() for f in fs if (p, f) not in found)
print(f'{marked} materials round, {len(missing)} walls without a material of their own')
for p, f in missing:
    print(f'  {p} {f}')
