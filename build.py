#!/usr/bin/env python3
# Packs pack/ into dist/enhanced-environment.dat with ee-pack (packer/), after checking that everything
# in it says who made it, with what and under which license, and that none of it is the original game's art.
#   python3 build.py [--check] [--provenance-only] [--layout N]
# --check: say whether dist/enhanced-environment.dat is what pack/ packs into, and write nothing.
# --layout: 1, each record stored as it is (the default), or 2, each compressed with zstd.
import json, os, posixpath, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.join(HERE, 'pack')
PACKER = os.path.join(HERE, 'packer')
OUT = os.path.join(HERE, 'dist', 'enhanced-environment.dat')

# What an entry's tool must name: a generator in generators/, or a hand.
HAND = 'By hand'
# The client's own tool a kind of entry is made with instead, from the player's own game files.
CLIENT = {'fall': 'engine-view --bake-falls'}
# The licenses an entry may carry: ours, and those of the outside work the README credits.
LICENSES = {'CC0-1.0', 'MIT', 'CC-BY-4.0'}
# What an author must not be: the original game's art is the player's, not ours to ship.
REFUSED = re.compile(r'retail|turbine|asheron', re.I)
# Folders whose files are kept for entries to come, though nothing names them yet.
KEPT = ('grit/',)


def entries(path):
    """The manifest's tables, each with its sub-tables ([[model.lod]] under `lod`) and a variant's kind
    without `variant.` (marked `variant`): its plain layout only."""
    out, cur, target = [], None, None
    for line in open(path):
        line = line.split(' #')[0].rstrip()
        if not line.strip():
            continue
        sub = re.match(r'^\[\[(?:variant\.\w+|(?!variant\.)\w+)\.(\w+)\]\]$', line)
        m = sub or re.match(r'^\[\[?((?:variant\.)?\w+)\]\]?$', line)
        if sub:
            # A table's own sub-tables: its [[model.lod]] levels, a dated stand-in's lights.
            target = {}
            cur.setdefault(sub.group(1), []).append(target)
        elif m:
            kind = m.group(1)
            cur = target = {'kind': kind.removeprefix('variant.'), 'variant': kind.startswith('variant.')}
            out.append(cur)
        else:
            k, _, v = line.partition('=')
            v = v.strip()
            try:
                target[k.strip()] = json.loads(v) if v[:1] in '"[' else v
            except ValueError:
                # A list of inline tables (a cell's `statics`) is kept as its text.
                target[k.strip()] = v
    return out


def drawn_as_eor():
    """The older eras' pictures Pyreal draws as End of Retail's, as (era, picture): tables/drawn-as-eor.tsv."""
    out = set()
    for line in open(os.path.join(HERE, 'tables', 'drawn-as-eor.tsv')):
        if line.strip() and not line.startswith('#'):
            out |= {tuple(x.split(':')) for x in line.rstrip('\n').split('\t')[4].split() if x != '-'}
    return out


def glazed():
    """End of Retail's flat pictures whose tables/recipes.tsv row gives them a gloss (glaze=K)."""
    out = set()
    for line in open(os.path.join(HERE, 'tables', 'recipes.tsv')):
        f = line.rstrip('\n').split('\t')
        if line.strip() and not line.startswith('#') and any(x.startswith('glaze=') for x in f[4:]):
            out.add(f[0])
    return out


def provenance():
    """Why the pack may not be shipped, one line a reason."""
    why = []
    es = entries(os.path.join(PACK, 'manifest.toml'))
    eor = drawn_as_eor()
    gloss = glazed()
    pack = next((e for e in es if e['kind'] == 'pack'), {})
    if pack.get('format') != '1':
        why.append('manifest: [pack] must be format = 1')
    named = {'manifest.toml'}
    checked = set()
    # Dereth refuses a pack whose [[model]] or [[material]] tables name an id twice.
    seen = set()
    for e in es:
        if e['kind'] == 'pack':
            continue
        label = f"{'variant ' if e['variant'] else ''}{e['kind']} {e.get('id') or e.get('texture') or e.get('surface') or e.get('object') or e.get('ground') or e.get('file')}"
        if e['kind'] in ('model', 'material') and not e['variant']:
            ids = e.get('id') or e.get('texture')
            for i in ids if isinstance(ids, list) else [ids]:
                if (e['kind'], i) in seen:
                    why.append(f'{e["kind"]} {i}: listed twice in [[{e["kind"]}]], which Dereth refuses; '
                               f'run generators/variants.py to move the repeat under [[variant.{e["kind"]}]]')
                seen.add((e['kind'], i))
        tool, author, lic = e.get('tool'), e.get('author'), e.get('license')
        if not (tool and author and lic):
            why.append(f'{label}: no author, tool or license')
            continue
        if REFUSED.search(author):
            why.append(f'{label}: its author is the original game: {author!r}')
        named_licenses = set(re.findall(r'[A-Za-z0-9.-]+-\d\.\d|MIT', lic))
        if not named_licenses or not named_licenses <= LICENSES:
            why.append(f'{label}: license {lic!r}, not one of {sorted(LICENSES)}')
        scripts = re.findall(r'[\w-]+\.(?:py|mjs)', tool)
        if tool not in (HAND, CLIENT.get(e['kind'])) and (not scripts or not all(
                os.path.isfile(os.path.join(HERE, 'generators', s)) for s in scripts)):
            why.append(f'{label}: its tool {tool!r} names no script in generators/')
        if e['kind'] in ('material', 'solid') and 'base_color' not in e:
            why.append(f'{label}: no base_color, which format 1 needs')
        era = re.match(r'materials/(\d{4})/', e.get('base_color', ''))
        if e['kind'] == 'material' and era and (era[1], e.get('texture')) in eor:
            why.append(f'{label}: Pyreal draws End of Retail\'s picture for it in {era[1]} (tables/drawn-as-eor.tsv)')
        if (e['kind'] == 'material' and tool == 'relief.py' and not float(e.get('damp') or 0)
                and not {'normal', 'height', 'metal', 'metal_map', 'damp_map'} & set(e)
                and not (not era and e.get('texture') in gloss)):
            why.append(f'{label}: adds nothing to the retail picture, which the client draws as it is')
        for k, v in e.items():
            if isinstance(v, str) and re.match(r'^[\w./-]+\.(png|gltf|bin|fall)$', v):
                named.add(v)
        # A model's levels and a body (a [[skin]]) are glTF files whose buffers and pictures lie beside them.
        gltfs = [lod['file'] for lod in e.get('lod', [])] + ([e['file']] if e['kind'] == 'skin' and 'file' in e else [])
        for file in gltfs:
            named.add(file)
            doc = json.load(open(os.path.join(PACK, file)))
            # quantise.py stores every normal in bytes, and leaves a body with a skeleton as it is.
            if (file not in checked and len(doc.get('buffers', [])) == 1 and not (doc.get('skins') or doc.get('animations'))
                    and any(doc['accessors'][i]['componentType'] == 5126 for m in doc.get('meshes', [])
                            for p in m['primitives'] for k, i in p['attributes'].items() if k in ('NORMAL', 'TANGENT'))):
                why.append(f'{label}: {file} is not quantised; run generators/quantise.py pack')
            checked.add(file)
            # Pack paths are spelled with '/', as the manifest spells them, on every system.
            d = posixpath.dirname(file)
            for ref in [b['uri'] for b in doc.get('buffers', [])] + [i.get('uri', '') for i in doc.get('images', [])]:
                if not ref or ref.startswith('data:'):
                    why.append(f'{label}: {file} carries data inside it, not in a file of the pack')
                    continue
                named.add(posixpath.normpath(posixpath.join(d, ref)))
    for f in sorted(named):
        if not os.path.isfile(os.path.join(PACK, f)):
            why.append(f'{f}: named, but not in pack/')
    for root, _, files in os.walk(PACK):
        for name in files:
            f = os.path.relpath(os.path.join(root, name), PACK).replace(os.sep, '/')
            if f not in named and not f.startswith(KEPT) and name != '.DS_Store':
                why.append(f'{f}: in pack/ but nothing names it')
    return why


def unsynced(folder):
    """Make `folder`, kept out of Dropbox's sync on a Mac: what is built there is made again at will."""
    os.makedirs(folder, exist_ok=True)
    if sys.platform == 'darwin':
        subprocess.run(['xattr', '-w', 'com.apple.fileprovider.ignore#P', '1', folder], capture_output=True)


def packer():
    """The packer, built from packer/ in release when it is not already."""
    unsynced(os.path.join(PACKER, 'target'))
    # Run in packer/, so rustup takes the toolchain packer/rust-toolchain.toml names.
    built = subprocess.run(['cargo', 'build', '--release', '--locked', '--manifest-path',
                            os.path.join(PACKER, 'Cargo.toml'), '--message-format=json-render-diagnostics'],
                           cwd=PACKER, stdout=subprocess.PIPE, check=True, text=True)
    for line in built.stdout.splitlines():
        message = json.loads(line)
        if message.get('reason') == 'compiler-artifact' and message.get('executable'):
            return message['executable']
    sys.exit('build.py: cargo built no ee-pack')


def main(args):
    layout = args[args.index('--layout') + 1] if '--layout' in args else '1'
    why = provenance()
    if why:
        print('The pack is not shipped as it stands:', *why, sep='\n  ', flush=True)
        return 1
    print('provenance: every entry is generated or made by hand, and credited', flush=True)
    if '--provenance-only' in args:
        return 0
    unsynced(os.path.dirname(OUT))
    command = [packer(), PACK, '--out', OUT, '--layout', layout] + (['--check'] if '--check' in args else [])
    return subprocess.run(command).returncode


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
