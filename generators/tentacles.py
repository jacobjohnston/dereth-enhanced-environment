# The tentacles, tendrils and eye stalks built round, part by part, so the game's motions still bend them: the Slithis
# kind (and the elemental tentacles, the Pumpkin Vine and the Living Tome's arms), T'thuun's with its amber eyes standing
# out, the Iorik's of bone (and the loose bones and the Bone Door's), and the Sath'tik's thin knotted vine.
# Each part keeps the game's outline, size and pivot. A part turns on the one below at a point on its axis, and both
# ends are domes round that point, one inside the other, so no bend opens a gap. Shapes come from measurements of the
# game's parts. Every material names the game's own surface (glTF extras.retail_surface), so the client draws the
# player's own pictures, palettes and swaps under the pack's relief for them, and no picture is kept here.
# A tentacle takes at most five times the game's triangles as a whole.
# Needs Python with numpy.
# tentacles.py <pack folder>
import json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
from snowmen import merge, rows, tri, turned, unit

TOOL = 'tentacles.py'
OUT = 'tentacles'
TAU = 2 * np.pi


def through(xs, ys):
    """A smooth curve through points that never swings past them."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    h = np.diff(xs)
    d = np.diff(ys) / h
    m = np.r_[d[0], [0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d[:-1], d[1:])], d[-1]]

    def at(x):
        x = np.clip(x, xs[0], xs[-1])
        i = np.clip(np.searchsorted(xs, x, 'right') - 1, 0, len(h) - 1)
        t = (x - xs[i]) / h[i]
        return ((1 + 2 * t) * (1 - t) ** 2 * ys[i] + t * (1 - t) ** 2 * h[i] * m[i]
                + t * t * (3 - 2 * t) * ys[i + 1] + t * t * (t - 1) * h[i] * m[i + 1])
    return at


class Limb:
    """One part: a round body along z from its own pivot (0) to the next part's (`end`), a dome round each, or to its
    `tip`. `body` is its radius by height, `path` how far its middle strays (z, x, y)."""

    def __init__(self, body, end, uv, path=(), tip=False, lobes=(0, 0), eyes=(), lumps=0.0, span=(0, 1), seed=1, rooted=False):
        self.r = through(*zip(*body))
        path = [(-1, 0, 0), *path, (2, 0, 0)]
        self.x, self.y = through([p[0] for p in path], [p[1] for p in path]), through([p[0] for p in path], [p[2] for p in path])
        self.span, self.rooted = span, rooted
        self.end, self.tip, self.uv, self.lobes, self.eyes = end, tip, uv, lobes, eyes
        rng = np.random.default_rng(seed)
        self.lumps = lumps, [(rng.integers(1, 4), rng.uniform(4, 9), rng.uniform(0, TAU), rng.uniform(0, TAU)) for _ in range(5)]

    def shape(self, s):
        """The height and radius at `s`: a height between the pivots, degrees below 0 or past 1000 on the domes."""
        if s < 0:
            q = np.radians(s)
            return self.r(0) * np.sin(q), self.r(0) * np.cos(q), 0.0
        if s > 1000:
            q = np.radians(s - 1000)
            return self.end + self.r(self.end) * np.sin(q), self.r(self.end) * np.cos(q), self.end
        return s, self.r(s), s

    def at(self, a, s):
        z, r, on = self.shape(s)
        near, far = self.lobes
        lobe = near * np.exp(-(max(z, 0) / 0.13) ** 2) + far * np.exp(-(min(z - self.end, 0) / 0.13) ** 2)
        k, waves = self.lumps
        lump = k * sum(np.sin(n * a + p) * np.sin(f * z + q) for n, f, p, q in waves) if k and 0 < s < 1000 else 0
        r = r * (1 - lobe * np.cos(2 * a)) * (1 + lump)
        out = np.array([np.cos(a), np.sin(a), 0])
        p = np.array([self.x(on), self.y(on), z]) + r * out
        for u, v, hu, hv, lean, high in self.eyes:
            pu, pv = self.picture(a, s)
            dv = (pv - v) / hv
            d = ((pu - u - lean * (pv - v)) / hu) ** 2 + dv ** 2
            if d < 1:           # level by the pivot, where the foot turns inside the part below
                p = p + out * high * (1 - d) ** 1.2 * (1 if self.rooted else np.clip(z / 0.09, 0, 1))
        return p

    def normal(self, a, s):
        e = 0.03
        if s < 0 or s > 1000:
            lo, hi = s - 4, s + 4
            lo, hi = (max(lo, -88), min(hi, -0.1)) if s < 0 else (max(lo, 1000.1), min(hi, 1088))
        else:
            lo, hi = max(s - 0.02, 0), min(s + 0.02, self.end)
        up = self.at(a, hi) - self.at(a, lo)
        return unit(np.cross(self.at(a + e, s) - self.at(a - e, s), up))

    def picture(self, a, s):
        """The place in the picture, laid across from the game's side and mirrored on the other as the game lays it, but
        spread part of the way round so the edges do not smear. `uv`: middle, width a metre (or, as `wide`, at every
        height, so the grain runs along the limb), facing, how far spread, and v at the pivot and a metre."""
        mid, width, face, spread, v0, v1, wide = self.uv
        z, r, on = self.shape(s)
        v = v0 + v1 * z
        if s < 0 or s > 1000:       # over a dome the picture runs on to its middle, as wide as at the pivot
            r, turned = self.r(on), abs(s) / 90 if s < 0 else (s - 1000) / 90
            pole = v0 + v1 * (on + (r if s > 0 else -r))
            v = v0 + v1 * on
            v += (np.clip(pole, *self.span) - v) * turned
        c = np.cos(a - np.radians(face))
        across = (1 - spread) * c + spread * np.arcsin(np.clip(c, -1, 1)) * 2 / np.pi
        if wide:
            return mid + width * across, v
        stray = self.x(on) * np.cos(np.radians(face)) + self.y(on) * np.sin(np.radians(face))
        return mid + width * (stray + r * across), v

    def draw(self, sides, heights, foot=(-62, -28), head=(1028, 1062)):
        m = F.Mesh()
        ss = [*foot, *heights, *([] if self.tip else head)]
        ang = np.arange(sides + 1) / sides * TAU
        P = [[self.at(a, s) for a in ang] for s in ss]
        N = [[self.normal(a, s) for a in ang] for s in ss]
        U = [[self.picture(a, s) for a in ang] for s in ss]
        rows(m, 'skin', P, N, U)
        low = np.array([self.x(0), self.y(0), -self.r(0)])
        ends = [(0, low, (0, 0, -1.0), -90)]
        if self.tip:
            z = heights[-1] + self.r(heights[-1]) * 1.6
            ends.append((-1, np.array([self.x(z), self.y(z), z]), unit(P[-1][0] + P[-1][sides // 2] - P[-2][0] - P[-2][sides // 2]), heights[-1]))
        else:
            ends.append((-1, np.array([self.x(self.end), self.y(self.end), self.end + self.r(self.end)]), (0, 0, 1.0), 1090))
        for i, p, n, s in ends:
            for j in range(sides):
                mid = (np.add(self.picture(ang[j], s), self.picture(ang[j + 1], s)) / 2) if self.tip and i else self.picture((ang[j] + ang[j + 1]) / 2, s)
                tri(m, 'skin', [p, P[i][j], P[i][j + 1]], [n, N[i][j], N[i][j + 1]], [mid, U[i][j], U[i][j + 1]])
        return m


# --- The kinds -----------------------------------------------------------------------------------

# Where each part turns on the one below, along it, and the bodies: (height, radius) from the game's rings, each
# part's foot a little narrower than the end it sits in.
ENDS = (0.83, 0.918, 0.937, 0.882, 0.923, 0.902, None)
SLITHIS = [
    dict(body=[(0, 0.287), (0.616, 0.262), (0.83, 0.231)]),
    dict(body=[(0, 0.2), (0.11, 0.236), (0.551, 0.222), (0.918, 0.193)]),
    dict(body=[(0, 0.166), (0.1, 0.191), (0.529, 0.163), (0.937, 0.154)]),
    dict(body=[(0, 0.133), (0.08, 0.154), (0.59, 0.119), (0.882, 0.115)], path=[(0, 0, 0), (0.59, 0.02, 0), (0.882, 0, 0)]),
    dict(body=[(0, 0.099), (0.08, 0.114), (0.37, 0.095), (0.69, 0.075), (0.923, 0.077)], path=[(0, 0, 0), (0.37, 0.05, -0.05), (0.69, 0.038, -0.03), (0.923, 0, 0)]),
    dict(body=[(0, 0.066), (0.05, 0.075), (0.3, 0.059), (0.69, 0.042), (0.902, 0.037)], path=[(0, 0, 0), (0.3, 0.015, 0.02), (0.69, -0.033, -0.02), (0.902, 0, 0)]),
    dict(body=[(0, 0.031), (0.05, 0.039), (0.27, 0.031), (0.55, 0.017), (0.84, 0.004)], path=[(0, 0, 0), (0.27, -0.011, 0.02), (0.55, 0.027, -0.03), (0.849, -0.004, 0)], tip=True),
]
IORIK = [
    dict(body=[(0, 0.246), (0.19, 0.147), (0.468, 0.108), (0.7, 0.117), (0.83, 0.16)], lobes=(0.05, 0.09)),
    dict(body=[(0, 0.121), (0.148, 0.094), (0.439, 0.063), (0.732, 0.096), (0.918, 0.157)], lobes=(0.04, 0.1)),
    dict(body=[(0, 0.08), (0.209, 0.061), (0.55, 0.067), (0.822, 0.088), (0.937, 0.118)], lobes=(0.04, 0.1), path=[(0, 0, 0), (0.5, 0.017, 0), (0.937, 0, 0)]),
    dict(body=[(0, 0.075), (0.346, 0.054), (0.691, 0.05), (0.882, 0.093)], lobes=(0.04, 0.1), path=[(0, 0, 0), (0.346, 0.036, 0), (0.691, 0.025, 0), (0.882, 0, 0)]),
    dict(body=[(0, 0.072), (0.406, 0.054), (0.751, 0.05), (0.923, 0.084)], lobes=(0.04, 0.09), path=[(0, 0, 0), (0.406, 0.008, 0), (0.923, 0, 0)]),
    dict(body=[(0, 0.063), (0.429, 0.035), (0.716, 0.048), (0.82, 0.071), (0.902, 0.068)], lobes=(0.03, 0.06)),
    dict(body=[(0, 0.041), (0.295, 0.037), (0.511, 0.027), (0.75, 0.004)], tip=True, path=[(0, 0, 0), (0.295, -0.022, 0.05), (0.511, -0.012, 0.053), (0.764, 0.038, 0.004)]),
]
VINE = [
    dict(body=[(0, 0.15), (0.19, 0.089), (0.468, 0.066), (0.7, 0.071), (0.83, 0.094)]),
    dict(body=[(0, 0.078), (0.148, 0.073), (0.439, 0.048), (0.732, 0.075), (0.918, 0.12)]),
    dict(body=[(0, 0.056), (0.264, 0.04), (0.822, 0.056), (0.937, 0.078)], path=[(0, 0, 0), (0.55, 0.011, 0), (0.937, 0, 0)]),
    dict(body=[(0, 0.061), (0.346, 0.043), (0.691, 0.04), (0.882, 0.074)], path=[(0, 0, 0), (0.346, 0.03, 0), (0.691, 0.021, 0), (0.882, 0, 0)]),
    dict(body=[(0, 0.053), (0.406, 0.037), (0.751, 0.034), (0.923, 0.058)], path=[(0, 0, 0), (0.406, 0.006, 0), (0.923, 0, 0)]),
    dict(body=[(0, 0.044), (0.429, 0.024), (0.716, 0.034), (0.82, 0.05), (0.902, 0.047)]),
    dict(body=[(0, 0.029), (0.295, 0.026), (0.511, 0.019), (0.74, 0.003)], tip=True, path=[(0, 0, 0), (0.295, -0.015, 0.042), (0.506, -0.008, 0.044), (0.752, 0.027, 0.01)]),
]
# The amber eyes in T'thuun's sheet: middle (u, v), half its width and length, its lean, and how far it stands out.
EYES = {0.16: [(0.152, 0.665, 0.062, 0.1, 0.12, 1.0), (0.163, 0.455, 0.066, 0.097, 0.2, 1.0), (0.158, 0.94, 0.05, 0.047, 0.4, 0.6), (0.213, 0.126, 0.055, 0.034, 0, 0.7)],
        0.45: [(0.432, 0.785, 0.075, 0.108, 0.06, 1.0), (0.46, 0.55, 0.075, 0.09, 0.15, 1.0)]}

# How the picture lies on each part, from the game's: middle, width a metre, facing (degrees), v at the pivot, v a metre.
LAID = {
    'slithis': [(0.5, 0.5, 0, 0.778, -0.767), (0.5, 0.5, 0, 0.864, -0.8), (0.5, 0.5, 0, 0.862, -0.791), (0.5, 0.5, 0, 0.894, -0.883),
                (0.5, 0.5, 0, 0.901, -0.917), (0.5, 0.5, 0, 0.945, -1.058), (0.5, 0.35, 0, 0.934, -1.101)],
    'tthuun': [(0.45, 0.13, 90, 0.773, -0.761), (0.45, 0.121, -90, 0.125, 0.812), (0.159, 0.12, 90, 0.862, -0.797), (0.444, 0.113, 90, 0.893, -0.883),
               (0.157, 0.122, 90, 0.926, -0.948), (0.435, 0.129, 90, 0.945, -1.057), (0.161, 0.126, 90, 0.934, -1.101)],
    'iorik': [(0.5, 2.564, 0, 0.776, -0.776), (0.5, 3.107, 0, 0.871, -0.806), (0.493, 3.835, 0, 0.871, -0.806), (0.497, 4.898, 0, 0.896, -0.896),
              (0.65, 4.567, 0, 0.896, -0.896), (0.567, 7.281, 0, 0.942, -1.03), (0.591, 10.795, 0, 0.899, -1.177)],
    'vine': [(0.5, 1.333, 0, v, -1.333) for v in (1.98, 2.113, 2.113, 2.089, 2.114, 2.024, 1.951)],
}
# How far the picture is spread round: the vine's repeats, so it goes round without a smear.
SPREAD = {'slithis': 0.55, 'tthuun': 0.45, 'iorik': 0.45, 'vine': 1.0}
SHAPES = {'slithis': SLITHIS, 'tthuun': SLITHIS, 'iorik': IORIK, 'vine': VINE}
# Each kind's sides and the heights of its rings between the pivots.
CUTS = {
    'slithis': [(18, (0, 0.24, 0.48, 0.67, 0.83)), (16, (0, 0.05, 0.11, 0.33, 0.62, 0.918)), (16, (0, 0.05, 0.1, 0.34, 0.64, 0.937)),
                (16, (0, 0.04, 0.08, 0.3, 0.6, 0.882)), (14, (0, 0.04, 0.09, 0.32, 0.52, 0.72, 0.923)), (12, (0, 0.025, 0.06, 0.3, 0.5, 0.7, 0.902)),
                (10, (0, 0.05, 0.16, 0.28, 0.42, 0.56, 0.7, 0.82))],
    'tthuun': [(16, (0, 0.14, 0.28, 0.42, 0.62, 0.83)), (14, (0, 0.05, 0.11, 0.27, 0.4, 0.52, 0.66, 0.79, 0.918)), (16, (0, 0.05, 0.13, 0.25, 0.38, 0.51, 0.63, 0.78, 0.937)),
               (12, (0, 0.05, 0.12, 0.24, 0.39, 0.52, 0.7, 0.882)), (12, (0, 0.05, 0.15, 0.28, 0.42, 0.55, 0.72, 0.923)), (10, (0, 0.03, 0.17, 0.35, 0.53, 0.72, 0.902)),
               (8, (0, 0.05, 0.2, 0.42, 0.62, 0.82))],
    'iorik': [(16, (0, 0.09, 0.2, 0.42, 0.63, 0.75, 0.83)), (14, (0, 0.13, 0.3, 0.5, 0.7, 0.82, 0.918)), (12, (0, 0.13, 0.32, 0.56, 0.78, 0.937)),
              (12, (0, 0.15, 0.36, 0.58, 0.76, 0.882)), (12, (0, 0.15, 0.4, 0.65, 0.81, 0.923)), (10, (0, 0.2, 0.43, 0.63, 0.76, 0.84, 0.902)),
              (10, (0, 0.15, 0.3, 0.42, 0.54, 0.65, 0.74))],
}
CUTS['vine'] = CUTS['iorik']


def limb(kind, k):
    mid, width, face, v0, v1 = LAID[kind][k]
    spec = dict(SHAPES[kind][k])
    if kind == 'vine':
        width *= np.pi / 2
    uv = (mid, width, face, SPREAD[kind], v0, v1, kind in ('slithis', 'tthuun'))
    if kind == 'tthuun':
        spec['eyes'] = [(u, v, hu, hv, lean, out * 0.15 * spec['body'][1][1]) for near in EYES if abs(near - mid) < 0.05 for u, v, hu, hv, lean, out in EYES[near]]
    if kind == 'vine':
        spec.update(lumps=0.02, span=(-9, 9))
    if kind == 'iorik':         # its sheets are dark past here, where the game's ends are out of sight
        spec['span'] = (0.075, 1)
    sides, heights = CUTS[kind][k]
    return Limb(end=ENDS[k] or heights[-1], uv=uv, seed=40 + k, rooted=k == 0, **spec).draw(sides, heights)


# --- Writing it out ------------------------------------------------------------------------------

# Each kind's parts from the ground up, and the game's triangles for the whole tentacle.
KINDS = {
    'slithis': ((0x010015A4, 0x010015A6, 0x010015A8, 0x010015A9, 0x010015A5, 0x010015A3, 0x010015A7), 412),
    'tthuun': ((0x01004244, 0x01004245, 0x01004246, 0x01004247, 0x01004248, 0x01004249, 0x0100424A), 412),
    'iorik': ((0x01002F0C, 0x01002F0D, 0x01002F10, 0x01002F0E, 0x01002F0B, 0x01002F0F, 0x01002F0A), 370),
    'vine': ((0x01003189, 0x01003188, 0x01003187, 0x01003186, 0x01003185, 0x01003184, 0x01003183), 370),
}
# The still ones dungeons place, which the client draws whole: each part's place and turn (w, x, y, z), and the
# dungeons, where the same setup is a creature elsewhere.
LYING = [((0, 0, 0.1675), (-0.0952, 0.0411, 0.3942, -0.9132)), ((-0.1246, -0.5911, 0.7367), (-0.1619, 0.0767, 0.7272, -0.6627)),
         ((-0.4339, -1.4525, 0.6732), (-0.4416, 0.0632, 0.8387, -0.3124)), ((-1.1653, -1.8914, 0.2842), (-0.5982, 0.1638, 0.7844, -0.0092)),
         ((-1.9961, -1.7311, 0.0335), (-0.7247, 0.163, 0.6692, 0.0193)), ((-2.8851, -1.4894, 0.0807), (-0.746, 0.1623, 0.6455, 0.0245)),
         ((-3.747, -1.2424, 0.1837), (-0.746, 0.1623, 0.6455, 0.0245))]
PLACED = {
    0x02001061: (None, 'vine', range(7), LYING),
    0x02001621: (None, 'iorik', [2], [((0, -0.4427, 0.0775), (0.7187, -0.6953, 0, 0))]),
    0x02001059: (['0x016A', '0x01F2', '0x02D9'], 'vine', range(7), LYING),
}


def write(pack, id, mesh):
    path = os.path.join(pack, OUT, f'0x{id:08X}.gltf')
    F.write_gltf(path, mesh, weld=True, final=False)
    doc = json.load(open(path))
    doc['materials'] = [{'name': 'skin', 'extras': {'retail_part': 0, 'retail_surface': 0}}]
    for k in ('images', 'textures', 'samplers'):
        doc.pop(k, None)
    open(path, 'w').write(json.dumps(doc, indent=1))
    P = np.concatenate(mesh.parts['skin'][0])
    print(f'0x{id:08X} {len(P) // 3} triangles ', P.min(0).round(3), P.max(0).round(3))
    return len(P) // 3


def manifest(pack):
    """The [[model]] tables, replacing this script's earlier ones (keeping their fingerprints), before the first
    variant table, and the placed vines' [[variant.local]] table at the end."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    models = [p for parts, _ in KINDS.values() for p in parts] + [i for i, p in PLACED.items() if not p[0]]
    local = {i: p[0] for i, p in PLACED.items() if p[0]}
    prints = {}
    for kind, ids in (('model', models), (r'variant\.local', local)):
        for id in ids:
            head = rf'^\[\[{kind}\]\]\nid = "0x{id:08X}"\n(fingerprint = "[^"]*"\n)?(?:blocks = [^\n]*\n)?author = "Generated by {TOOL}"\n'
            m = re.search(head, t, re.M)
            if m:
                prints[id] = m.group(1) or ''
                t = re.sub(head + rf'.*?(?=^\[\[(?!{kind}\.lod)|\Z)', '', t, flags=re.S | re.M)
    table = lambda kind, id, blocks='': f'''[[{kind}]]
id = "0x{id:08X}"
{prints.get(id, '')}{blocks}author = "Generated by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

[[{kind}.lod]]
file = "{OUT}/0x{id:08X}.gltf"

'''
    at = t.index('\n[[variant')
    t = t[:at + 1] + ''.join(table('model', id) for id in models) + t[at + 1:]
    t = t.rstrip('\n') + '\n\n' + ''.join(table('variant.local', id, f'blocks = {json.dumps(b)}\n') for id, b in local.items())
    open(path, 'w').write(t.rstrip('\n') + '\n')


if __name__ == '__main__':
    pack = sys.argv[1]
    F.TOOL, F.OUT = TOOL, OUT
    F.MATERIALS = {'skin': dict(picture=None, repeat=1.0)}
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    for kind, (parts, game) in KINDS.items():
        n = sum(write(pack, id, limb(kind, k)) for k, id in enumerate(parts))
        print(f'{kind}: {n} triangles, limit {5 * game}')
        if n > 5 * game:
            sys.exit(f'{kind} is over its limit')
    for id, (_, kind, which, places) in PLACED.items():
        m = F.Mesh()
        for k, (at, q) in zip(which, places):
            merge(m, limb(kind, k), turned(q), 1.0, at)
        write(pack, id, m)
    manifest(pack)
