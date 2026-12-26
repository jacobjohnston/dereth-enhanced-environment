# The Skeletons' skull and jaw from danielmclogan's "Skeleton animated"
# (sketchfab.com/3d-models/9210377c7a514cf6b48a31b9d3991ff3, CC BY 4.0), a little larger than the game's own, on a plain
# neck. The rest of the Skeleton is the game's. Each material names the game's own surface (glTF extras.retail_surface), which
# wears the bone picture's [[material]]: color, height and normal generated with Gemini (skeletons/bones.jpeg), its plain
# bone painted here, and a tinted copy for each palette a kind of Skeleton lays over it.
# The loose skulls wear the model's own painting instead (skeletons/painting.jpeg), toned to the game's bone.
# Needs Python with numpy, and ImageMagick.
# skeletons.py <pack folder>            the head, the loose skulls, the pictures and their tables, from skeletons/
# build() also makes every other bone, laid on the game's joint to joint, for the Trunk of Bones (trunk_of_bones.py).
# skeletons.py --source <model folder>  source.npz and painting.jpeg again, from the model's glTF download
import heapq, json, os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F
import quantise

TOOL = 'skeletons.py'
OUT = 'skeletons'
SOURCE, SHEET = (os.path.join(HERE, 'skeletons', f) for f in ('source.npz', 'painting.jpeg'))
AUTHOR = 'danielmclogan (Skeleton animated, sketchfab.com/3d-models/9210377c7a514cf6b48a31b9d3991ff3); cut and fitted by skeletons.py'

# The game's parts in order, and the place of the solid bone surface in each one's list. rest.json holds where each
# stands at rest (glTF axes, the Skeleton facing -z).
PARTS = [(0x01003B50, 0), (0x01003B40, 0), (0x01003B5D, 0), (0x01003B46, 0), (0x01003B63, 0), (0x01003B43, 0),
         (0x01003B60, 0), (0x01003B47, 0), (0x01003B64, 0), (0x01003B5A, 0), (0x01003B4A, 0), (0x01003B56, 0),
         (0x01003B48, 0), (0x01003B4D, 0), (0x01003B58, 0), (0x01003B49, 0), (0x01003B65, 1)]
PELVIS, TORSO, HEAD = 0, 9, 16
# The loose skulls: what is left of the head, the turn about z, the scale and the place in the setup.
SKULLS = {0x02000305: ('skull', 0, 1, (0, 0, 0)), 0x0200035D: ('skull', 0, 1, (0, 0, 0)), 0x02000E18: ('skull', 180, 1, (0, 0, 0)),
          0x02001743: ('skull', 180, 1, (0, 0, 0)), 0x01000AC2: ('skull', 0, 1, (0, 0, 0)), 0x01000AC0: ('skull', 0, 1, (0, 0, 0)),
          0x01000ABA: ('cranium', 0, 1, (0, 0, 0))}
# How many of a loose skull's triangles are kept near, farther and far, and to what distances they are drawn.
SKULL, SKULL_TO = (300, 180, 90), (7.0, 18.0, None)
REST = json.load(open(os.path.join(HERE, 'skeletons', 'rest.json')))

# How many of the skull and jaw's 1,094 triangles are kept near and far (the jaw's cuts and the neck add 170), and where
# the far shape takes over, metres.
COUNTS, AWAY = (700, 260), 12.0

# The bone picture, its size in the pack and how much of Gemini's relief it keeps (the developer's choice, softer).
PICTURE, PRINT, WIDE, RELIEF, SIDE = '0x05002B9C', 'picture 256x256 0001000000f0feff', 1024, .55, 256.0
# What the palettes the Skeletons' clothing lays make of bone from black to white, in steps of 32; the first two
# are bone's own colors.
DYES = {'bone': ('0x04001DEA 0x04001DEF', None),
        'red': ('0x04001DEB', '000000 2B0C0C 581819 862525 B2352F CC5A4B DA8D7F E8BEB2 F6E8E0'),
        'green': ('0x04001DEC', '000000 132613 264E24 397538 4B994D 68B470 92CD9A B6E9C2 DEFCE8'),
        'black': ('0x04001DED', '000000 000000 000000 000000 040404 171717 2E2E2E 454545 5C5C5C'),
        'grey': ('0x04001DEE', '000000 1A1A1A 373737 545454 707070 8B8B8B ADADAD CCCCCC EAEAEA'),
        'teal': ('0x04001DF6', '000000 000000 06150E 13422B 1F6C47 2E9564 45C185 75D1A6 AADDC2')}
# Under this line (texels) the skull's cheeks end and the picture is cut out where it is black.
CHEEKS = [(0, 66), (11, 66), (28, 58), (46, 70), (68, 71), (87, 50), (100, 66), (152, 67)]
# The lower teeth and the vertebrae, solid between their dark lines too.
WHOLE = [(41, 73, 75, 107), (242, 252, 119, 247)]
# The plain bone's square of the picture, which bones.jpeg leaves empty (left, foot; it lies in the top right corner), its
# light in steps from darkest to lightest, and the color each light has.
PLAIN = (153, 106)
LIGHTS = (.28, .40, .50, .59, .67, .74, .81, .88, .95)
HUES = '2B1C0A 6B4E28 8F7244 A78E5E B9A676 C8B98E D6CAA6 E4DBC0 F6F2E4'
# How much of its cracks the skull loses, across (texels) and down: nearly all on the forehead, less round the sides.
MEND, BROW = ((0, .45), (14, .6), (30, .9), (84, .9), (100, .6), (152, .45)), ((2, 0), (3, 1), (28, 1), (33, 0))
# The model's painting: its size in the pack, how it is toned to the game's bone, and its relief.
PAINTING, PAINT_WIDE, TONE, DEEP = 'bones', 1024, ((1.2, 1.21, 1.06), 1.7), 1.2
# The teeth painted on it, which the model has none of: degrees round the jaw to a tooth, how far back they go, and the
# source's heights of each row's root and tip.
TOOTH, BACK, ROWS = 9.0, 54, ((65.75, 64.8), (64.65, 65.45))



def texels(tris):
    """Each triangle's square of texels: its number, the square, which of them it covers and their weights in it."""
    for k, q in enumerate(tris):
        x0, y0 = np.maximum(q.min(0).astype(int) - 1, 0); x1, y1 = q.max(0).astype(int) + 2
        y, x = np.mgrid[y0:y1, x0:x1] + .5; (e, f), d = q[1:] - q[0], np.stack([x, y], -1) - q[0]
        det = e[0] * f[1] - e[1] * f[0]
        if abs(det) > 1e-9:
            u, v = (d[..., 0] * f[1] - d[..., 1] * f[0]) / det, (e[0] * d[..., 1] - e[1] * d[..., 0]) / det
            yield k, np.s_[y0:y1, x0:x1], (u >= 0) & (v >= 0) & (u + v <= 1), np.stack([1 - u - v, u, v], -1)


def source(folder):
    g = json.load(open(os.path.join(folder, 'scene.gltf')))
    b = open(os.path.join(folder, 'scene.bin'), 'rb').read()
    kinds, sizes = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}, {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

    def read(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; t = np.dtype(kinds[a['componentType']]); n = sizes[a['type']]
        return np.ndarray((a['count'], n), t, b, v.get('byteOffset', 0) + a.get('byteOffset', 0),
                          (v.get('byteStride', t.itemsize * n), t.itemsize)).copy()
    p = g['meshes'][0]['primitives'][0]; at = p['attributes']; skin = g['skins'][0]
    names = [re.sub(r'^Bip01_|_\d+$', '', g['nodes'][j]['name']) for j in skin['joints']]
    joints = np.linalg.inv(read(skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1))[:, :3, 3]
    uv = read(at['TEXCOORD_0'])
    J, W = read(at['JOINTS_0']), read(at['WEIGHTS_0'])
    np.savez_compressed(SOURCE, p=read(at['POSITION']).astype('f4'), n=read(at['NORMAL']).astype('f4'), uv=uv.astype('f4'),
                        t=read(p['indices']).reshape(-1, 3).astype('u2'), j=J[np.arange(len(J)), W.argmax(1)].astype('u1'),
                        names=np.array(names), joints=joints.astype('f4'))
    file = os.path.join(folder, 'textures', 'Skeleton_Body_baseColor.png'); wide = 2048
    raw = subprocess.run(['magick', file, '-alpha', 'off', '-depth', '8', 'rgb:-'], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(wide, wide, 3).astype(float); on = np.zeros((wide, wide), bool)
    for _, at, held, _ in texels(uv[read(p['indices']).reshape(-1, 3)] * wide):
        on[at] |= held
    fill, b, w = a.copy(), a * on[..., None], on.astype(float)       # the bones' edges run on over the black round them
    for s in (2, 6, 20, 80):
        k = F.blurred(w, s, True); soft = np.dstack([F.blurred(b[..., c], s, True) for c in range(3)]) / np.maximum(k, 1e-6)[..., None]
        new = ~on & (k > .004); fill[new] = soft[new]; on |= new
    fill[~on] = a[w > 0].mean(0)
    subprocess.run(['magick', '-size', f'{wide}x{wide}', '-depth', '8', 'rgb:-', '-strip', '-quality', '93', SHEET],
                   input=np.clip(fill, 0, 255).astype(np.uint8).tobytes(), check=True)


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def groups(n, tris):
    """Each triangle's group, of those joined through shared points."""
    up = np.arange(n)
    def root(x):
        while up[x] != x:
            up[x] = up[up[x]]; x = up[x]
        return x
    for a, b, c in tris:
        up[root(a)] = root(b); up[root(b)] = root(c)
    return np.array([root(a) for a in tris[:, 0]])


def simpler(p, n, t, weld, chart, count, worth):
    """The source's triangles brought down to `count`, the least visible corners first. A corner moves onto one beside
    it in the same piece of the source's layout, so what is left keeps its place, normal and layout. `worth` is how
    much each welded point's shape matters. Gives the triangles and which of the old ones they are."""
    t = t.copy(); live = np.ones(len(t), bool); P = np.zeros((weld.max() + 1, 3)); P[weld] = p
    Q, W = np.zeros((len(P), 4, 4)), np.zeros(len(P)); near = [set() for _ in P]
    for i, c in enumerate(weld[t]):
        f = np.cross(P[c[1]] - P[c[0]], P[c[2]] - P[c[0]]); area = np.linalg.norm(f)
        for v in c:
            near[v].add(i)
        if area > 1e-9:
            f = np.r_[f / area, -f @ P[c[0]] / area]
            Q[c] += area * np.outer(f, f); W[c] += area
    piece, here = np.zeros(len(p), int), {}
    piece[t] = chart[:, None]
    for i in np.unique(t):
        here.setdefault((weld[i], piece[i]), []).append(i)
    stamp = np.zeros(len(P), int); heap = []

    def offer(a, b):
        d = np.r_[P[b], 1]; q = d @ Q[a] @ d / max(W[a], 1e-9)
        heapq.heappush(heap, ((max(q, 0) + 1e-4 * np.sum((P[a] - P[b]) ** 2)) * worth[a], a, b, stamp[a], stamp[b]))

    def around(a):
        return {v for i in near[a] for v in weld[t[i]]} - {a}
    for a in range(len(P)):
        for b in around(a):
            offer(a, b)
    left = len(t)
    while heap and left > count:
        _, a, b, sa, sb = heapq.heappop(heap)
        if stamp[a] != sa or stamp[b] != sb or not near[a]:
            continue
        gone = near[a] & near[b]; stay = near[a] - gone
        if len(gone) != 2 or len(around(a) & around(b)) != 2:
            continue
        moves = {}
        for i in stay:
            c = weld[t[i]]; k = int(np.flatnonzero(c == a)[0]); old = P[c]; new = old.copy(); new[k] = P[b]
            f, g = (np.cross(q[1] - q[0], q[2] - q[0]) for q in (old, new))
            size = np.linalg.norm(g); to = here.get((b, chart[i]))
            if to is None or size < 1e-6 or f @ g < .35 * np.linalg.norm(f) * size:
                break
            moves[i] = k, max(to, key=lambda v: n[v] @ n[t[i][k]])
        else:
            for i, (k, v) in moves.items():
                t[i][k] = v; near[b].add(i)
            for i in gone:
                live[i] = False
                for v in weld[t[i]]:
                    near[v].discard(i)
            near[a] = set(); left -= len(gone); Q[b] += Q[a]; W[b] += W[a]; stamp[[a, b]] += 1
            worth[b] = max(worth[a], worth[b])
            for v in around(b):
                offer(b, v); offer(v, b)
    return t[live], np.flatnonzero(live)


def frame(axis, front):
    d = unit(axis); f = unit(np.asarray(front, float) - d * np.dot(front, d))
    return np.stack([d, f, np.cross(d, f)])


def along(a0, a1, b0, b1, wide, end=1.0):
    """Lays the bone from a0 to a1 along b0 to b1, `wide` metres to the source's unit across it."""
    a0, a1, b0, b1 = (np.asarray(x, float) for x in (a0, a1, b0, b1))
    A, B = frame(a1 - a0, AHEAD), frame(b1 - b0, AHEAD)
    long = np.linalg.norm(b1 - b0) / np.linalg.norm(a1 - a0) * end
    return lambda p: b0 + ((p - a0) @ A.T * [long, wide, wide]) @ B


AHEAD = (0, 0, -1)
TALL = .0275        # metres to the source's unit
SPINE = [(0, -.086), (38.57, .962), (58.08, 1.492), (64.86, 1.601), (80.0, 1.844)]    # its heights, the neck short as the game's
LOW, HIGH = 47.0, 63.6   # where the spine passes from the pelvis to the chest and on to the head, at the joints they turn on


def turned(p):
    """The source faces +z and the game's Skeleton -z."""
    return np.asarray(p, float) * [-1, 1, -1]


def pelvis(p):
    return np.stack([p[:, 0] * TALL, .962 + (p[:, 1] - 38.57) * TALL, (p[:, 2] + .53) * TALL], 1)


def chest(p):
    x = np.abs(p[:, 0]); wide = np.where(x < 5, x * .0285, 5 * .0285 + (x - 5) * .0365)
    lean = np.clip((p[:, 1] - 41) / 8, 0, 1)
    return np.stack([np.sign(p[:, 0]) * wide, np.interp(p[:, 1], *zip(*SPINE)), (p[:, 2] + .53 * (1 - lean) - 1.2 * lean) * TALL], 1)


# Metres to the source's unit across, up and along at the game's size, and how much larger the skull is than that, from
# its middle (the developer's choice).
FIT, GROWN = np.array([.0238, .0223, .0258]), 1.1


def fitted(p):
    """The skull in the place of the game's own."""
    return (p - [0, 68.13, 1.14]) * FIT * GROWN + [0, 1.712, -.0155]


def skull(p):
    return np.stack([p[:, 0] * .0255, 1.82 + (p[:, 1] - 72.97) * .027, (p[:, 2] - 1.14) * .027 - .0155], 1)


# The front of the source's spine by height, and where it goes: the neck straighter, as the game's.
FRONT = [(40.79, 1.7), (41.91, 1.49), (44.92, .7), (46.33, .72), (47.71, .97), (53.75, 2.75), (56.2, 2.68), (59.11, 2.0),
         (62.89, .93), (64.32, .75), (66.25, 1.16)]
EVEN = [(40.79, 1.7), (41.91, 1.49), (44.92, .9), (46.33, .95), (47.71, 1.2), (53.75, 2.6), (56.2, 2.5), (59.11, 2.05),
        (62.89, 1.5), (66.25, 1.25)]


def spine(p):
    """The spine, the chest's until it meets the skull. The spikes down its back are shortened, the neck's most: its
    height is squeezed to the game's, which would sharpen them."""
    y = p[:, 1]; d = p[:, 2] - np.interp(y, *zip(*FRONT))
    d = np.minimum(d, 1.3) + np.maximum(d - 1.3, 0) * np.interp(y, [50, 57, 60], [.75, .45, .3])
    p = np.stack([p[:, 0], y, np.interp(y, *zip(*EVEN)) + d * np.interp(y, [55, 60], [1, .85])], 1)
    a, b = chest(p), skull(p); k = np.clip((y[:, None] - 62.0) / 4, 0, 1)
    return a + (b - a) * k


def limbs(j, side):
    """The maps of one side's limb bones, by the source's joint: the game's part and how its points move there."""
    at = lambda n: turned(j[f'{side}_{n}'])
    leg, arm = (1, 10) if side == 'L' else (5, 13)
    rest = lambda k: np.array(REST[k]['at'])
    hip, knee, heel, ball = rest(leg), rest(leg + 1), rest(leg + 2), rest(leg + 3)
    ankle = np.array([heel[0], .1, heel[2] - .02])
    shoulder, wrist = rest(arm), rest(arm + 2)
    elbow = np.array([shoulder[0] * 1.29, 1.163, .03])
    s = np.sign(hip[0])
    foot = lambda p: (p - at('Foot')) * [.0265, .0234, .0285] + ankle
    thigh = along(at('Thigh'), at('Calf'), hip, knee, .029)
    fingers = at('Hand') + turned([2.4 if side == 'L' else -2.4, -6.4, .4])
    tips = wrist + [0, -.17, -.035]
    return {'Thigh': (leg, thigh), 'Calf': (leg + 1, along(at('Calf'), at('Foot'), knee, ankle, .029)),
            'Foot': (leg + 2, foot), 'Toe0': (leg + 3, foot),
            'UpperArm': (arm, along(at('UpperArm'), at('Forearm'), shoulder, elbow, .029)),
            'Forearm': (arm + 1, along(at('Forearm'), at('Hand'), elbow, wrist, .029)),
            'Hand': (arm + 2, along(at('Hand'), fingers, wrist, tips, .029))}


def face(p, tris):
    """The skull's corners on the game's painted face: from the front across the face, round the head behind it. The
    source's eyes, nose and tooth line meet the painted ones. The far side takes the near side's painting, as the
    game's own skull does."""
    x, y, z = p.T; across = np.abs(x)
    v_front = np.interp(y, [64.85, 65.2, 66.35, 67.6, 70, 72.97], [69.5, 66, 50, 37, 20, 8])
    v_side = np.interp(y, [64.85, 67.6, 70, 72.97], [60, 34, 18, 8])
    u_front = across * np.interp(y, [64.85, 66.4], [14, 8.2])
    u_side = np.interp(np.degrees(np.arctan2(across, 1.14 - z)), [0, 47, 107, 147, 180], [0, 28, 50, 80, 92])
    k = np.clip((np.degrees(np.arctan2(across, 1.14 - z)) - 42) / 20, 0, 1)
    u, v = u_front + (u_side - u_front) * k, v_front + (v_side - v_front) * k
    side = np.where((u[tris].max(1) < 44)[:, None], np.sign(x)[tris], 1)
    return np.stack([57 + side * u[tris], v[tris]], 2) / SIDE


TURN = 20       # degrees round the jaw to a run of three painted teeth


def split(corners, field):
    """Triangles cut where a field is 0. `corners` is (n, 3, anything), `field` takes it and gives (n, 3)."""
    out = []
    for c, f in zip(corners, field(corners)):
        if f.max() < 1e-6 or f.min() > -1e-6 or np.sum(np.abs(f) > 1e-6) < 2:
            out.append(c); continue
        for keep in (f, -f):
            ring = []
            for a in range(3):
                b = (a + 1) % 3
                if keep[a] >= 0:
                    ring.append(c[a])
                if keep[a] * keep[b] < 0:
                    ring.append(c[a] + (c[b] - c[a]) * keep[a] / (keep[a] - keep[b]))
            out += [np.array([ring[0], ring[k], ring[k + 1]]) for k in range(1, len(ring) - 1)]
    return np.array(out)


def jaw(p):
    return skull(p)


def chin(corners):
    """The lower jaw's corners, cut where the painting turns: the game's painted teeth along the rim and its painted
    chin below them, and the hinges behind on the plain bone, seen from the side or, on their edges, from the front."""
    def at(corners, turn):
        a = np.radians(turn)
        for s in (-1, 1):
            corners = split(corners, lambda c: s * c[..., 0] * np.cos(a) - (.6 - c[..., 2]) * np.sin(a))
        return corners
    corners = split(corners, lambda c: c[..., 1] - GUM)
    rim = corners[..., 1].mean(1) > GUM
    corners = np.concatenate([at(at(corners[rim], TURN), 2 * TURN), at(corners[~rim], 3 * TURN)])
    x, y, z = np.moveaxis(corners[..., :3], 2, 0)
    turn = np.degrees(np.arctan2(np.abs(x), .6 - z)) / TURN
    side = np.where(x.mean(1) < 0, -1, 1)[:, None]
    u = 57 + side * np.interp(turn, [0, 3, 6], [0, 13.5, 2])
    v = np.interp(y, [63.3, GUM, 66.5], [104, 87, 95])
    teeth = (y.mean(1) > GUM) & (turn.mean(1) < 2)
    u[teeth] = (57 + side * 12.4 * (1 - np.abs(turn - 1)))[teeth]
    v[teeth] = np.interp(y[teeth], [GUM, 65], [81.6, 75.6])
    hinge = turn.mean(1) > HINGE
    m = np.abs(corners[hinge][..., 6:9].mean(1))
    flat = np.where((m[:, 0] > m[:, 2])[:, None], z[hinge], np.abs(x[hinge]) - 4)
    for q, a, (low, high) in ((u, flat, CRACKED[:2]), (v, -y[hinge], CRACKED[2:])):
        q[hinge] = (low + high) / 2 + 8 * (a - (a.min() + a.max()) / 2)
    return corners, np.stack([u, v], 2) / SIDE


GUM = 64.45     # the height the lower teeth start at
HINGE = 2.0     # how far round the jaw its hinges start, in TURNs
CRACKED = (203, 241, 9, 48)     # the most cracked of the plain bone, for the hinges


def painted(mesh, corners, q):
    mesh.add('bone', corners[..., 3:6].reshape(-1, 3), unit(corners[..., 6:].reshape(-1, 3)), q.reshape(-1, 2))


def stalk(mesh):
    """The neck down to the game's chest: four flat sides, the painted vertebrae cut out on each."""
    ring = lambda y, z, wide, deep: [np.array(q) for q in ((0, y - deep, z), (wide, y, z), (0, y + deep, z), (-wide, y, z))]
    top, foot = ring(.014, .088, .024, .022), ring(.039, -.064, .025, .026)
    for k in range(4):
        a, b, c, d = top[k], top[(k + 1) % 4], foot[(k + 1) % 4], foot[k]
        n = unit(np.cross(d - a, b - a)); n = n * np.sign(n @ (a + b - [0, .036, .12]) or 1)
        u = [(251.3, 238)[(k + e) % 2] / SIDE for e in (0, 1)]; high, low = 119.5 / SIDE, 142 / SIDE
        mesh.add('neck', np.array([a, d, c, a, c, b]), np.tile(n, (6, 1)),
                 np.array([(u[0], high), (u[0], low), (u[1], low), (u[0], high), (u[1], low), (u[1], high)]))


def build(count=None, parts=None, alone=False, theirs=False):
    """Each part's mesh, cut to `count` triangles in all; with `parts`, of the bones those parts hold alone, the head
    `alone` as it is fitted and without its neck. They lie on the model's own painting, or the head on `theirs`."""
    d = np.load(SOURCE); p, n, uv, t, names = turned(d['p']), turned(d['n']), d['uv'].astype(float), d['t'].astype(int), list(d['names'])
    joint = dict(zip(names, d['joints']))
    weld = np.unique(np.round(p, 4), axis=0, return_inverse=True)[1].ravel()
    bone, chart = groups(weld.max() + 1, weld[t]), groups(len(p), t)
    size = np.bincount(bone)
    maps = {f'{s}_{k}': v for s in 'LR' for k, v in limbs(joint, s).items()}

    def homes(b):
        """The parts a bone goes to, with its triangles there and how it is laid."""
        k = np.flatnonzero(bone == b); v = np.unique(t[k]); low, high = p[v].min(0), p[v].max(0)
        held = names[np.bincount(d['j'][v]).argmax()]
        held = re.sub(r'_Finger.*', '_Hand', held)
        if high[1] - low[1] > 20 and low[1] > 38:       # the spine
            y = p[t[k]][:, :, 1]
            return [(PELVIS, k[y.min(1) < LOW], spine), (TORSO, k[(y.max(1) > LOW - 1) & (y.min(1) < HIGH + .6)], spine),
                    (HEAD, k[y.max(1) > HIGH], spine)]
        if held.startswith('Head'):
            return [(HEAD, k, skull if size[b] > 400 else jaw)]
        if held == 'Pelvis':
            return [(PELVIS, k, pelvis)]
        # A bone that hangs on two joints goes where its middle is.
        return [(maps[held][0], k, maps[held][1]) if held in maps else (TORSO, k, chest)]
    if parts:
        t, bone, chart = (a[np.isin(bone, [b for b in np.unique(bone) if any(h[0] in parts and not (alone and h[2] is spine) for h in homes(b))])] for a in (t, bone, chart))
    if count:
        # What shows most: the jaw, the skull, the neck and the thin top ribs. The spine below them shows least.
        worth = np.ones(weld.max() + 1)
        for b in np.unique(bone):
            v = np.unique(t[bone == b]); low, high = p[v, 1].min(), p[v, 1].max()
            worth[weld[v]] = (np.where(p[v, 1] > 57, 4, .5) if high - low > 20 else (2 if size[b] > 400 else 6) if low > 62.5 else
                              3 if low > 55 and np.abs(p[v, 0]).max() < 6 else 1)
        t, kept = simpler(p, n, t, weld, chart, count, worth); bone, chart = bone[kept], chart[kept]
    jobs = {}        # part -> [(triangles, map)]
    for b in np.unique(bone):
        for part, k, f in homes(b):
            if (not parts or part in parts) and not (alone and f is spine):
                jobs.setdefault(part, []).append((k, f))
    out = {}
    for part, pieces in jobs.items():
        mesh = F.Mesh(); x, y, z, w = REST[part]['turn']
        R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        for k, f in pieces:
            if not len(k):
                continue
            lay = fitted if alone else f
            J = np.stack([(lay(p + h) - lay(p - h)) / .02 for h in np.eye(3) * .01], 2)      # how it stretches there
            N = unit(np.einsum('nji,nj->ni', np.linalg.pinv(J), n))
            P, N = (lay(p) - REST[part]['at']) @ R, N @ R
            P, N = (a[:, [0, 2, 1]] * [1, -1, 1] for a in (P, N))        # the game's axes
            if theirs and f is jaw:
                painted(mesh, *chin(np.concatenate([p, P, N], 1)[t[k]]))
                continue
            q = face(p, t[k]) if theirs else uv[t[k]]
            mesh.add('bone', P[t[k]].reshape(-1, 3), N[t[k]].reshape(-1, 3), q.reshape(-1, 2))
        out[part] = mesh
    if HEAD not in out:
        return out
    # The head again without its neck, and without its jaw.
    vs, ns, uvs = out[HEAD].parts['bone']; heads = [f for k, f in jobs[HEAD] if len(k)]
    for name, kinds in (('skull', (skull, jaw)), ('cranium', (skull,))):
        out[name] = F.Mesh()
        for k, f in enumerate(heads):
            if f in kinds:
                out[name].add('bone', vs[k], ns[k], uvs[k])
    return out


def moved(mesh, turn, scale, at):
    vs, ns, uvs = mesh.parts['bone']; turn = np.array(turn, float)
    return np.concatenate(vs) @ turn.T * scale + at, np.concatenate(ns) @ turn.T, np.concatenate(uvs)


def loose(pack):
    """The loose skulls, from the Skeleton's."""
    for level, count in enumerate(SKULL):
        meshes = build(count, {HEAD}, alone=True)
        for id, (what, turn, scale, at) in SKULLS.items():
            c, q = np.cos(np.radians(turn)), np.sin(np.radians(turn)); one = F.Mesh()
            one.add('bone', *moved(meshes[what], [[c, -q, 0], [q, c, 0], [0, 0, 1]], scale, at))
            total = write(pack, id, None, one, level)
        print(f'skull {level}:', total, 'triangles')


def write(pack, id, place, mesh, level):
    path = os.path.join(pack, OUT, f'0x{id:08X}_lod{level}.gltf')
    count = F.write_gltf(path, mesh, weld=True, final=False)
    doc = json.load(open(path))
    doc['materials'] = [{'name': m['name'], 'extras': {'retail_surface': 1 - (place or 0) if m['name'] == 'neck' else place}}
                        for m in doc['materials']]
    for k in ('images', 'textures', 'samplers'):
        doc.pop(k, None)
    if place is None:       # a loose skull, in worlds without the bone picture too
        doc['images'] = [{'uri': f'{PAINTING}{k}.png'} for k in ('', '_normal')]
        doc['textures'] = [{'source': k} for k in range(2)]
        doc['materials'] = [{'name': 'bone', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 0.0,
                             'roughnessFactor': .66}, 'normalTexture': {'index': 1}}]
    open(path, 'w').write(json.dumps(doc, indent=1))
    quantise.quantise(path)
    return count


def teeth(a):
    """The painting with a row of teeth on the front of each jaw, by where each texel lies on the head."""
    d = np.load(SOURCE); p, n, t = turned(d['p']), turned(d['n']), d['t'].astype(int)
    weld = np.unique(np.round(p, 4), axis=0, return_inverse=True)[1].ravel(); bone = groups(weld.max() + 1, weld[t])
    for (root, tip), upper in zip(ROWS, (True, False)):
        k = np.flatnonzero((np.bincount(bone)[bone] > 400) == upper)
        k = k[(p[t[k]][..., 1].min(1) > 62) & (np.sum(n[t[k]].mean(1) * (p[t[k]].mean(1) * [1, 0, 1] - [0, 0, .6]), 1) > 0)]
        for i, at, held, w in texels(d['uv'][t[k]].astype(float) * len(a)):
            x, y, z = np.moveaxis(w @ p[t[k[i]]], -1, 0); turn = np.degrees(np.arctan2(np.abs(x), .6 - z))
            edge = np.abs((turn / TOOTH) % 1 - .5) * 2           # 0 down the middle of a tooth, 1 between two
            down = (y - root) / (tip - root) + .16 * edge ** 2   # 0 at the gum, 1 at the tip
            row = held & (turn < BACK) & (down > -.6) & (down < 1.3)
            shade = np.interp(edge, [0, .55, .8, 1], [1.1, 1.03, .78, .42]) * np.interp(down, [0, .2, .85, 1], [.84, 1, 1.04, .84])
            root_of = np.interp(edge, [0, .6, 1], [1.04, .97, .84])          # the bone over the roots
            shade = np.where(down > 0, shade, root_of) * np.interp(down, [-.16, -.02, .12], [1, .72, 1])
            k_ = np.interp(turn, [BACK - 12, BACK], [1, 0]) * np.interp(down, [-.6, -.1], [0, 1])
            base = np.array([.60, .54, .42]) * np.where(down > 0, 1, .92)[..., None]
            made = a[at] * .35 + base * .65
            a[at] = np.where(row[..., None], a[at] + (made * shade[..., None] - a[at]) * k_[..., None], a[at])
    return a


def painting(pack):
    """The model's painting toned to the game's bone, with teeth, and a normal from its own light and dark."""
    raw = subprocess.run(['magick', SHEET, '-resize', f'{PAINT_WIDE}x{PAINT_WIDE}!', '-depth', '8', 'rgb:-'], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(PAINT_WIDE, PAINT_WIDE, 3) / 255; tint, steep = TONE
    a = teeth(a)
    light = a.mean(-1); k = (np.maximum(light, 1e-3) / .42) ** (steep - 1)
    h = F.blurred(light, PAINT_WIDE / 1400, True) - F.blurred(light, PAINT_WIDE / 60, True)
    gy, gx = np.gradient(h * DEEP * PAINT_WIDE / 256)
    n = unit(np.dstack([-gx, gy, np.ones_like(h)]))
    full = np.ones_like(h)
    F.write(os.path.join(pack, OUT, f'{PAINTING}.png'), np.dstack([np.clip(a * k[..., None] * tint, 0, 1), full]))
    F.write(os.path.join(pack, OUT, f'{PAINTING}_normal.png'), np.dstack([n * .5 + .5, full]))


def lumps(rng, shape, tall, wide):
    """Smooth noise in lumps `tall` by `wide` texels."""
    p = int(3 * max(tall, wide)) + 2; a = np.pad(rng.normal(size=shape), p, mode='wrap')
    fy, fx = np.fft.fftfreq(a.shape[0]), np.fft.rfftfreq(a.shape[1])
    a = np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * np.pi ** 2 * ((tall * fy[:, None]) ** 2 + (wide * fx) ** 2)), a.shape)[p:-p, p:-p]
    return a / a.std()


def plates(rng, shape, wide, tall, bends):
    """Broken plates `wide` texels across and `tall` times as long: how far each texel is from an edge, and its plate's shade."""
    y, x = np.mgrid[:shape[0], :shape[1]] + .5
    for lump, by in bends:
        y, x = y + lumps(rng, shape, lump, lump) * by, x + lumps(rng, shape, lump, lump) * by
    y = y / tall; high = shape[0] / tall; count = int((high + 160) * (shape[1] + 160) / wide ** 2)
    at = np.stack([rng.uniform(-80, high + 80, count), rng.uniform(-80, shape[1] + 80, count)], 1)
    d = np.stack([(y - a) ** 2 + (x - b) ** 2 for a, b in at]); two = np.argpartition(d, 1, 0)[:2]
    a, b = np.take_along_axis(d, two, 0); first = np.where(a > b, two[1], two[0]); between = np.linalg.norm(at[two[0]] - at[two[1]], axis=-1)
    return np.abs(b - a) / (2 * np.maximum(between, 1e-6)), rng.random(count)[first] - .5


def plain(high, wide, seed=59):
    """The plain bone's color, height and normal: worn plates, their edges partly open, with pits and chips."""
    rng = np.random.default_rng(seed); shape = high, wide; soft = F.smooth
    of = lambda tall, across=None: lumps(rng, shape, tall, across or tall)
    broad, grain, speck = .6 * of(70, 40) + .4 * of(22, 16), of(22, 1.8), of(.9)
    mottle = .6 * of(6, 5) + .4 * of(2.5, 2.2)
    edge, shade = plates(rng, shape, 62, 1.5, ((14, 3.5), (5, 1.6), (1.8, .8)))
    small, tone = plates(rng, shape, 25, 1.25, ((8, 2.5), (2.5, 1.1)))
    worn, open_ = soft(.5 + .55 * of(34, 26)), soft(.62 + .6 * of(22, 20))
    crack = np.maximum(np.clip(1 - edge / (.8 + 1.3 * soft(.4 + .6 * of(16))), 0, 1) * open_,
                       .62 * np.clip(1 - small / .95, 0, 1) * soft(.35 + .8 * of(18, 14)) * (.35 + .65 * worn))
    chip = soft((of(7, 6) + .5 * of(2.2) - 1.35) * 1.8) * soft(1.2 - edge / 9)
    pits = np.clip((of(1.5, 1.4) - 2.1) * 1.6, 0, 1) * worn
    h = (.60 + .045 * broad + .004 * grain + .018 * mottle + .07 * shade + .035 * tone * worn - .10 * chip - .34 * crack - .16 * pits
         - .05 * np.clip(1 - edge / 7, 0, 1) * open_)
    gy, gx = np.gradient(F.blurred(h, .8, False)); lit = np.clip((gy + .55 * gx) * 9, -1, 1)     # painted light from above
    light = (.60 + .075 * broad + .006 * grain + .035 * mottle + .012 * speck + .05 * shade - .07 * chip - .34 * crack - .17 * pits
             + np.where(lit > 0, .16, .07) * lit - .09 * F.blurred(crack, 5, False) - .05 * worn)
    light = np.interp(light, np.quantile(light, [0, .02, .12, .3, .5, .7, .88, .98, 1]), LIGHTS)
    hues = np.array([list(bytes.fromhex(c)) for c in HUES.split()]) / 255
    color = np.dstack([np.interp(light, hues @ [.299, .587, .114], hues[:, c]) for c in range(3)])
    warm = np.clip(.5 * of(30, 24) + .5 * of(9, 8), -2, 2)[..., None] * [.016, 0, -.035]
    return np.clip(color + warm * light[..., None], 0, 1), h, unit(np.dstack([-9 * gx, 9 * gy, np.ones(shape)]))


def mended(color, height, n):
    """The skull's top with its cracks filled from the bone round them, as far as MEND and BROW say."""
    k = WIDE // 256; high, wide = 34 * k, 152 * k; top = np.s_[:high, :wide]
    y, x = np.mgrid[:high, :wide] / k; much = np.interp(x, *zip(*MEND)) * np.interp(y, *zip(*BROW))
    light = color[top] @ [.299, .587, .114]
    def widest(a, reach, of):
        for axis in (0, 1):
            a = of.reduce([np.roll(a, s, axis) for s in range(-reach, reach + 1)])
        return a
    shut = widest(widest(light, 5, np.maximum), 5, np.minimum)           # the light with what is thin and dark closed
    crack = widest(np.clip((shut - light - .045) / .05, 0, 1), 1, np.maximum); crack = F.blurred(crack, 1, False)
    keep = 1 - np.clip(crack, 0, 1) + 1e-4; share = (much * np.clip(crack * 1.3, 0, 1))[..., None]
    def filled(a):
        near, far = (np.dstack([F.blurred(a[..., c] * keep, s, False) for c in range(a.shape[2])]) / F.blurred(keep, s, False)[..., None] for s in (3.5, 9))
        some = np.clip(F.blurred(keep, 3.5, False) * 2.5 - .25, 0, 1)[..., None]
        return near * some + far * (1 - some)
    rng = np.random.default_rng(7); grain = (.012 * lumps(rng, light.shape, 3, 3) + .012 * lumps(rng, light.shape, .8, .8))[..., None]
    for a in (color, height[..., None], n):
        a[top] += (filled(a[top]) + (grain if a is color else 0) - a[top]) * share


def pictures(pack):
    """The bone picture's maps from Gemini's sheet (color, height and normal side by side) and the plain bone, its tinted copies, and
    their [[material]] tables in place of monsters.py's."""
    def panel(k):
        raw = subprocess.run(['magick', os.path.join(HERE, 'skeletons', 'bones.jpeg'), '-crop', f'1152x1152+{1152 * k}+0', '+repage',
                              '-filter', 'Lanczos', '-resize', f'{WIDE}x{WIDE}!', '-depth', '8', 'rgb:-'], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.uint8).reshape(WIDE, WIDE, 3).astype(float) / 255
    color, height, n = panel(0), panel(1).mean(-1), panel(2) * 2 - 1
    light = color @ [.299, .587, .114]
    y, x = (np.mgrid[:WIDE, :WIDE] + .5) * SIDE / WIDE
    cheek = (x < 152) & (y < np.interp(x, *np.transpose(CHEEKS)))
    whole = cheek | (x > 152) & (y < 106)
    for left, right, top, low in WHOLE:
        whole |= (x > left) & (x < right) & (y > top) & (y < low)
    solid = np.where(whole, 1, np.clip((F.blurred(color.max(-1), 1, False) - .03) / .05, 0, 1))
    mended(color, height, n)
    left, foot = (round(v * WIDE / SIDE) for v in PLAIN); c, h, m = plain(foot, WIDE - left)
    color[:foot, left:], height[:foot, left:], n[:foot, left:] = c, h, m
    light = color @ [.299, .587, .114]
    n = unit(n * [RELIEF, RELIEF, 1])
    grey = lambda a: np.dstack([a, a, a, np.ones_like(a)])
    at = os.path.join(pack, 'materials')
    F.write(f'{at}/{PICTURE}_normal.png', np.dstack([n * .5 + .5, np.ones_like(light)]))
    F.write(f'{at}/{PICTURE}_height.png', grey(.93 + .07 * height))
    F.write(f'{at}/{PICTURE}_roughness.png', grey(.72 - .16 * np.clip((light - .2) / .6, 0, 1)))
    F.write(f'{at}/{PICTURE}_occlusion.png', grey(.85 + .15 * np.clip(height * 1.6, 0, 1)))
    for name, (_, ramp) in DYES.items():
        dyed = color
        if ramp:
            ramp = np.array([list(bytes.fromhex(c)) for c in ramp.split()]) / 255
            dyed = np.dstack([np.interp(light * 255, np.arange(9) * 32, ramp[:, c]) for c in range(3)])
        F.write(f'{at}/{PICTURE}_{name}.png', np.dstack([dyed, solid]))
    path = os.path.join(pack, 'manifest.toml'); t = open(path).read()
    table = r'^\[\[%smaterial\]\]\ntexture = "' + PICTURE + r'"\n.*?(?=^\[\[|\Z)'; tables = []
    for name, palette in ((k, v[0]) for k, v in DYES.items()):
        tables.append(f"""[[{'variant.' if tables else ''}material]]
texture = "{PICTURE}"
fingerprint = "{PRINT}"
palettes = {json.dumps(palette.split())}
base_color = "materials/{PICTURE}_{name}.png"
normal = "materials/{PICTURE}_normal.png"
roughness = "materials/{PICTURE}_roughness.png"
occlusion = "materials/{PICTURE}_occlusion.png"
height = "materials/{PICTURE}_height.png"
damp = 0.0
grit = "grit/clay.png"
grit_repeat = [1, 1]
author = "Generated with Gemini, the plain bone painted by {TOOL}; cut out and tinted by it"
tool = "{TOOL}"
license = "CC0-1.0"

""")
    t = re.sub(table % r'variant\.', '', t, flags=re.S | re.M)
    t = re.sub(table % '', lambda _: tables[0], t, flags=re.S | re.M)
    # The tinted copies go after the last variant, as variants.py keeps a picture's repeats.
    last = [m.end() for m in re.finditer(r'^\[\[variant\.material\]\]\n.*?(?=^\[\[|\Z)', t, re.S | re.M)][-1]
    open(path, 'w').write(t[:last].rstrip('\n') + '\n\n' + ''.join(tables[1:]) + t[last:])


def manifest(pack):
    """The [[model]] tables, replacing this script's earlier ones (keeping their fingerprints), before the first
    variant table."""
    path = os.path.join(pack, 'manifest.toml'); t = open(path).read(); add = ''
    for id, levels in [(PARTS[HEAD][0], (AWAY, None))] + [(id, SKULL_TO) for id in SKULLS]:
        m = re.search(rf'^\[\[model\]\]\nid = "0x{id:08X}"\n(fingerprint = "[^"]*"\n)?.*?(?=^\[\[(?!model\.lod))', t, re.S | re.M)
        kept = m and m.group(1) or ''
        if m:
            t = t.replace(m.group(0), '', 1)
        add += f"""[[model]]
id = "0x{id:08X}"
{kept}author = "{AUTHOR}"
tool = "{TOOL}"
license = "CC-BY-4.0"

"""
        for k, away in enumerate(levels):
            add += f'[[model.lod]]\nfile = "{OUT}/0x{id:08X}_lod{k}.gltf"\n' + (f'distance = {away}\n' if away else '') + '\n'
    at = t.index('\n[[variant')
    open(path, 'w').write(t[:at + 1] + add + t[at + 1:])


if __name__ == '__main__':
    if sys.argv[1] == '--source':
        source(sys.argv[2]); sys.exit()
    pack = sys.argv[1]
    F.TOOL, F.OUT, F.MATERIALS = TOOL, OUT, {k: dict(picture=None, repeat=1.0) for k in ('bone', 'neck')}
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    for level, count in enumerate(COUNTS):
        head = build(count, {HEAD}, alone=True, theirs=True)[HEAD]; stalk(head)
        print(f'level {level}:', write(pack, *PARTS[HEAD], head, level), 'triangles')
    loose(pack)
    manifest(pack)
    pictures(pack)
    painting(pack)
