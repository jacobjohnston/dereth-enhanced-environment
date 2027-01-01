#!/usr/bin/env python3
# Marks the models of tables/near-only.tsv with `far = false`, so the packer makes them no far
# picture and Pyreal draws them near the player alone, and takes the mark off every other model.
# Run after the generators that write models. A second run changes nothing.
#
# near_only.py [<manifest.toml>]
import os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
MANIFEST = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'pack', 'manifest.toml')
MARK = 'far = false'

near = {line.split('\t')[0].upper() for line in open(os.path.join(ROOT, 'tables', 'near-only.tsv'))
        if line.strip() and not line.startswith('#')}

blocks = re.split(r'(?m)^(?=\[)', open(MANIFEST).read())
marked, found = 0, set()
for k, block in enumerate(blocks):
    if not re.match(r'\[\[(model|variant\.(model|look|dated|bare|local))\]\]', block):
        continue
    block = block.replace(MARK + '\n', '')
    m = re.search(r'(?m)^id = "([^"]*)"\n', block)
    if m and m.group(1).upper() in near:
        block = block[:m.end()] + MARK + '\n' + block[m.end():]
        found.add(m.group(1).upper())
        marked += 1
    blocks[k] = block
open(MANIFEST, 'w').write(''.join(blocks))
print(f'{marked} models near only')
for i in sorted(near - found):
    print(f'  {i} is not a model of the pack')
