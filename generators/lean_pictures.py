#!/usr/bin/env python3
# Keeps the pack's model pictures small on the GPU, saying the same thing in fewer pictures as glTF allows:
# a metal-rough picture that is one value everywhere becomes the material's metallicFactor and
# roughnessFactor, an occlusion picture that is white everywhere and a normal picture that is flat
# everywhere are left out, and an occlusion picture beside a metal-rough picture of its size is written
# into that picture's red (glTF's unused channel, occlusion-roughness-metal), which both then name.
# Pyreal reads roughness and metal from the picture alone where there is one, so a factor takes the
# picture's value. A picture over CAP texels a side is shrunk to CAP on its longer side (the developer's
# review, 2026-12-16), except under KEEP. Pictures no model names any more are removed when the script ends.
# The generators' writers call lean(path) after each model; a second run changes nothing.
# lean_pictures.py <pack folder>    the same over every model in the folder
import atexit, json, os, subprocess, sys

import numpy as np

# Texels whose channels lie within this of each other are one value.
SAME = 1
# The most texels a model picture keeps on a side, and the pack folders kept at their full size.
CAP, KEEP = 1024, ('giant_head/',)
_pixels, _dropped, _roots = {}, set(), set()


def pixels(path):
    """The picture at `path` as 8-bit RGBA, read once while it stays unchanged."""
    s = os.stat(path)
    key = (path, s.st_mtime_ns, s.st_size)
    if key not in _pixels:
        w, h = map(int, subprocess.run(['magick', 'identify', '-format', '%w %h', path + '[0]'],
                                       capture_output=True, text=True, check=True).stdout.split())
        raw = subprocess.run(['magick', path + '[0]', '-depth', '8', 'rgba:-'], capture_output=True, check=True).stdout
        _pixels[key] = np.frombuffer(raw, np.uint8).reshape(h, w, 4)
    return _pixels[key]


def flat(a, channels):
    return all(int(a[..., c].max()) - int(a[..., c].min()) <= SAME for c in channels)


def write_rgb(path, a):
    h, w = a.shape[:2]
    subprocess.run(['magick', '-define', 'png:exclude-chunks=date,time', '-size', f'{w}x{h}', '-depth', '8',
                    'rgb:-', f'PNG24:{path}'], input=np.ascontiguousarray(a[..., :3]).tobytes(), check=True)


def capped(path):
    """Shrinks the picture at `path` to CAP on its longer side, as gen_pack.mjs does; True if it did."""
    if max(pixels(path).shape[:2]) <= CAP:
        return False
    subprocess.run(['magick', path, '-filter', 'Lanczos', '-resize', f'{CAP}x{CAP}>', '-define',
                    'png:exclude-chunks=date,time', path], check=True)
    return True


def root_of(path):
    """The pack folder a model lies in: the nearest folder above it holding manifest.toml."""
    d = os.path.dirname(os.path.abspath(path))
    while not os.path.isfile(os.path.join(d, 'manifest.toml')):
        up = os.path.dirname(d)
        if up == d:
            return os.path.dirname(os.path.abspath(path))
        d = up
    return d


def lean(path):
    """Rewrites the model at `path` with its flat pictures as factors and its occlusion in its metal-rough picture,
    and shrinks its pictures over CAP."""
    doc = json.load(open(path))
    here = os.path.dirname(os.path.abspath(path))
    images, textures = doc.get('images', []), doc.get('textures', [])
    def file(ref):
        uri = images[textures[ref['index']]['source']].get('uri', '')
        return None if uri.startswith('data:') or not uri else os.path.normpath(os.path.join(here, uri))
    # Pictures over CAP first, so a picture another model already shrank still pairs with its occlusion.
    root, changed, cut = root_of(path), False, False
    for r in refs(doc.get('materials', [])):
        at = file(r)
        if at and os.path.isfile(at) and not os.path.relpath(at, root).replace(os.sep, '/').startswith(KEEP):
            cut = capped(at) or cut
    for m in doc.get('materials', []):
        pbr = m.get('pbrMetallicRoughness', {})
        mr, occ, nrm = pbr.get('metallicRoughnessTexture'), m.get('occlusionTexture'), m.get('normalTexture')
        mr_at = file(mr) if mr and mr.get('texCoord', 0) == 0 else None
        occ_at = file(occ) if occ and occ.get('texCoord', 0) == 0 else None
        if mr_at:
            a = pixels(mr_at)
            if flat(a, [1, 2]) and (occ_at != mr_at or flat(a, [0])):
                pbr['roughnessFactor'] = round(float(a[..., 1].mean()) / 255, 6)
                pbr['metallicFactor'] = round(float(a[..., 2].mean()) / 255, 6)
                del pbr['metallicRoughnessTexture']
                _dropped.add(mr_at)
                if occ_at == mr_at and a[..., 0].min() >= 255 - SAME:
                    del m['occlusionTexture']
                mr = mr_at = None
                changed = True
        if 'occlusionTexture' in m and occ_at:
            a = pixels(occ_at)
            if a[..., 0].min() >= 255 - SAME:
                del m['occlusionTexture']
                _dropped.add(occ_at)
                changed = True
            elif mr_at and occ_at != mr_at and a.shape[:2] == pixels(mr_at).shape[:2]:
                orm = pixels(mr_at).copy()
                if not np.array_equal(orm[..., 0], a[..., 0]):
                    orm[..., 0] = a[..., 0]
                    write_rgb(mr_at, orm)
                m['occlusionTexture'] = {**occ, 'index': mr['index']}
                _dropped.add(occ_at)
                changed = True
        if nrm and nrm.get('texCoord', 0) == 0 and 'height' not in (m.get('extras') or {}):
            at = file(nrm)
            a = pixels(at) if at else None
            if a is not None and flat(a, [0, 1, 2]) and abs(int(a[..., 0].mean()) - 128) <= SAME \
                    and abs(int(a[..., 1].mean()) - 128) <= SAME and a[..., 2].min() >= 255 - SAME:
                del m['normalTexture']
                _dropped.add(at)
                changed = True
    if changed:
        renumber(doc)
        json.dump(doc, open(path, 'w'), indent=1)
        if not _roots:
            atexit.register(prune)
        _roots.add(root_of(path))
    return changed or cut


def renumber(doc):
    """Leaves out the textures and pictures no material names any more, and renumbers the rest."""
    images, textures = doc.get('images', []), doc.get('textures', [])
    used = sorted({r['index'] for r in refs(doc.get('materials', []))})
    tex_at = {t: i for i, t in enumerate(used)}
    keep_images = sorted({textures[t]['source'] for t in used})
    img_at = {s: i for i, s in enumerate(keep_images)}
    for r in refs(doc.get('materials', [])):
        r['index'] = tex_at[r['index']]
    doc['textures'] = [{**textures[t], 'source': img_at[textures[t]['source']]} for t in used]
    doc['images'] = [images[s] for s in keep_images]
    for k in ('textures', 'images'):
        if not doc[k]:
            del doc[k]


def refs(node):
    """Every texture reference under `node`: a material's own and its extras' (a height picture)."""
    if isinstance(node, dict):
        if isinstance(node.get('index'), int) and set(node) <= {'index', 'texCoord', 'scale', 'strength', 'extensions'}:
            yield node
        for v in node.values():
            yield from refs(v)
    elif isinstance(node, list):
        for v in node:
            yield from refs(v)


def prune():
    """Removes the pictures lean left out that no model or manifest line in their pack names."""
    named = set()
    for root in _roots:
        man = os.path.join(root, 'manifest.toml')
        if os.path.isfile(man):
            text = open(man).read()
            named |= {os.path.normpath(os.path.join(root, s)) for s in __import__('re').findall(r'"([\w./-]+\.png)"', text)}
        for d, _, files in os.walk(root):
            for f in files:
                if f.endswith('.gltf'):
                    doc = json.load(open(os.path.join(d, f)))
                    named |= {os.path.normpath(os.path.join(d, i['uri'])) for i in doc.get('images', []) if 'uri' in i}
    for p in sorted(_dropped - named):
        if os.path.isfile(p) and any(p.startswith(r + os.sep) for r in _roots):
            os.remove(p)
    _dropped.clear()


if __name__ == '__main__':
    pack = sys.argv[1]
    n = 0
    for d, _, files in sorted(os.walk(pack)):
        for f in sorted(files):
            if f.endswith('.gltf') and lean(os.path.join(d, f)):
                n += 1
    print(f'{n} models made lean')
