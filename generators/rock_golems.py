# The rock golems' boulders as broken stone: flat fracture faces with ledges, chipped and scooped edges and uneven
# bulk, for the granite, iron, gold, platinum, copper, mud, coral and sand golems, which all wear these ten shapes, and
# the magma, fire, repair and smithing golems, whose own ten parts have the same shapes under other pictures (TWINS).
# Each boulder keeps the game's place, pivot, size and outline, from how far the game's reaches each way (REACH), so
# the golem's motions still move its parts. Every material names the game's own surface (glTF extras.retail_surface),
# so each golem's pictures and palette still dress it, and no picture is kept here.
# A golem takes at most five times the game's triangles as a whole; its large boulders take more, its small ones less.
# Needs Python with numpy.
# rock_golems.py <pack folder>
import heapq, json, os, re, sys
from multiprocessing import Pool
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forges as F

TOOL = 'rock_golems.py'
OUT = 'rock_golems'
LIMIT = 2775        # five times the game's 555 triangles

# Each of the game's boulders, measured: how far it reaches in 42 even ways (mm from its part's pivot); its main faces, as
# the way each looks (degrees round from +x and up) and how far out it lies (mm); and the box its picture is laid across
# (m). Then how it is broken.
PARTS = {
    0x01001AFB: [
        dict(reach=[382, 565, 563, 710, 738, 674, 375, 617, 394, 275, 169, 236, 345, 348, 357, 445, 586, 804,
               701, 851, 742, 816, 593, 326, 408, 348, 275, 234, 111, 307, 230, 416, 609, 677, 814, 446, 647,
               160, 265, 283, 102, 459],
             faces=[(-73, -19, 196), (73, -20, 178), (111, -11, 258), (-113, -10, 297), (-47, -44, 81),
                    (78, 16, 450), (-21, -10, 326), (-20, 39, 708), (32, 37, 666), (106, 20, 473),
                    (-159, 57, 720), (-158, -5, 376), (138, 50, 660), (14, -10, 338), (-143, -24, 292),
                    (-108, 35, 657), (25, -52, 92), (162, -5, 384)],
             box=[-0.445, -0.446, -0.275, 0.459, 0.375, 0.851], seed=1, triangles=420, eyes=(0.0, -0.3, 0.65)),
    ],
    0x01001AE5: [
        dict(reach=[173, -7, -11, -217, -168, -166, 226, 19, 231, 376, 428, 511, 245, 436, 253, 45, 73, -169,
               -89, -315, -316, -338, -171, 80, -92, 334, 498, 342, 494, 325, 346, -41, -92, -243, -271, -97,
               -272, 167, 123, 162, 392, 137],
             faces=[(-97, -17, 11), (114, -24, 326), (-40, 31, -203), (44, 19, 64), (-37, -3, 27),
                    (-141, -33, 164), (-103, 12, -192), (117, 12, 88), (-149, 18, -170), (-88, -64,
                    371), (-11, 88, -318), (-150, 57, -323), (95, -53, 490)],
             box=[-0.045, 0.097, -0.498, 0.137, 0.226, -0.315], seed=2, triangles=70),
        dict(reach=[-85, -265, -295, -419, -374, -285, 8, -154, 137, 253, 373, 554, 81, 440, 237, -76, 81,
               -213, 55, -360, -319, -217, -113, 197, 113, 507, 666, 653, 629, 379, 581, 350, 222, 70, -113,
               262, -87, 559, 437, 523, 695, 327],
             faces=[(160, 3, -159), (23, -14, 355), (107, -7, 10), (-123, -3, 122), (-42, -12, 447),
                    (128, 50, -427), (91, 18, -169), (-103, 27, -46), (-82, -79, 670), (10, -51, 634),
                    (-177, -39, 306), (66, 63, -349)],
             box=[0.076, -0.262, -0.666, 0.327, 0.008, -0.36], seed=3, triangles=110),
        dict(reach=[208, 70, 226, 130, 244, 52, 331, 328, 420, 315, 423, 401, 115, 272, 145, 45, 426, 345,
               438, 213, 110, 207, 40, 88, 131, 256, 416, 366, 494, 473, 551, 318, 394, 250, 334, 237, 173,
               337, 263, 453, 481, 508],
             faces=[(150, 1, 31), (29, -12, 453), (-147, -2, 13), (-63, -14, 291), (74, -17, 358), (-39,
                    -9, 383), (30, 25, 399), (78, 23, 293), (-71, 19, 231), (55, -67, 425), (47, 80,
                    212), (179, -64, 265), (180, 52, 63), (-42, 21, 334), (-60, -58, 396)],
             box=[-0.045, -0.237, -0.416, 0.508, 0.331, 0.213], seed=4, triangles=230),
    ],
    0x01001ADE: [
        dict(reach=[-114, -348, -479, -615, -610, -421, -62, -395, 8, 369, 441, 783, 201, 728, 505, -11,
               -130, -464, -164, -603, -501, -416, -170, 386, 192, 842, 1035, 977, 832, 360, 674, 342, 55,
               -82, -350, 313, -181, 752, 645, 572, 946, 222],
             faces=[(-138, 16, -126), (46, 3, -28), (-118, -21, 486), (-29, 7, 176), (148, 2, -155),
                    (120, -39, 485), (-14, -15, 464), (57, -42, 612), (141, 33, -518), (-47, -48, 906)],
             box=[0.011, -0.313, -1.035, 0.222, -0.062, -0.603], seed=5, triangles=100),
        dict(reach=[186, 48, 6, -38, -25, -8, 208, 21, 205, 465, 498, 725, 354, 674, 515, 155, 100, 6, 65,
               -35, -44, -35, 38, 344, 186, 668, 846, 715, 703, 384, 550, 194, 90, 21, 0, 195, 6, 448, 415,
               374, 697, 276],
             faces=[(56, 13, 62), (-52, 14, 55), (-42, -12, 278), (-159, -1, 143), (40, -12, 301), (129,
                    -12, 259), (156, -1, 149), (-118, -24, 345), (84, 13, 70), (117, -37, 504), (-66,
                    -33, 468), (-85, 13, 68), (-142, 30, -33), (138, 29, -23), (59, -40, 559)],
             box=[-0.155, -0.195, -0.846, 0.276, 0.208, -0.035], seed=6, triangles=230),
    ],
    0x01001AE8: [
        dict(reach=[287, 253, 133, 106, 42, 194, 188, 58, 84, 352, 261, 397, 395, 460, 451, 380, -32, -41,
               -66, 5, 91, 22, 227, 378, 229, 453, 449, 377, 287, 81, 145, 49, -48, 28, -51, 152, 94, 231,
               308, 66, 277, -34],
             faces=[(29, -2, -27), (-33, -2, -36), (156, 31, 178), (-130, 26, 121), (108, 20, 141),
                    (102, -17, 263), (-117, -21, 272), (151, -30, 413), (-136, -33, 363), (1, 65, -62),
                    (133, 71, 34)],
             box=[-0.38, -0.152, -0.449, -0.034, 0.188, 0.005], seed=7, triangles=130),
    ],
    0x01001AE1: [
        dict(reach=[300, 327, 247, 224, 159, 293, 255, 141, 138, 360, 285, 377, 406, 421, 421, 353, -17, 27,
               -72, 98, 167, 64, 251, 307, 172, 383, 347, 293, 260, 102, 96, -12, -111, -5, -30, 74, 103,
               140, 235, 10, 204, -38],
             faces=[(-30, 11, -120), (34, 10, -14), (-153, 0, 268), (122, 1, 283), (-107, 8, 85), (-21,
                    -10, -50), (-144, -28, 309), (-101, -19, 146), (23, -10, 22), (123, -29, 358),
                    (-149, 55, 156), (141, 50, 225), (-2, 77, 35), (-7, -65, 241), (126, -76, 372)],
             box=[-0.353, -0.074, -0.347, -0.038, 0.255, 0.098], seed=8, triangles=130),
        dict(reach=[282, 169, -3, -171, -242, 47, 245, -106, 188, 572, 546, 817, 495, 826, 672, 370, -60,
               -333, -160, -339, -169, -236, 150, 511, 249, 836, 928, 798, 745, 372, 506, 188, -44, -106,
               -323, 254, 2, 551, 545, 379, 755, 144],
             faces=[(41, 42, -287), (-45, 39, -253), (32, 7, 39), (-36, 8, 42), (143, -36, 635), (95,
                    -21, 435), (-115, -28, 512), (152, -7, 388), (111, 7, 169), (-128, -1, 260), (15,
                    -32, 498), (56, -63, 799), (178, 77, -317), (162, 45, -101), (-73, -56, 762)],
             box=[-0.37, -0.254, -0.928, 0.144, 0.245, -0.339], seed=9, triangles=220),
    ],
    0x01001ADB: [
        dict(reach=[287, 284, 371, 352, 418, 296, 303, 369, 303, 177, 218, 101, 199, 74, 152, 263, 334, 395,
               303, 399, 317, 328, 227, 142, 126, 39, 32, 31, 108, 187, 156, 183, 267, 257, 361, 169, 217,
               103, 61, 125, 74, 218],
             faces=[(24, -11, 189), (-28, -12, 134), (149, -51, 68), (146, 39, 297), (81, 24, 332),
                    (-93, 28, 198), (0, 30, 290), (160, 13, 228), (86, -73, 46), (47, -47, 104), (108,
                    -21, 200), (-138, 37, 227), (-51, -44, 45), (45, 50, 382), (-122, -10, 84), (-86,
                    -71, 11), (-141, -45, 28)],
             box=[-0.263, -0.169, -0.032, 0.218, 0.303, 0.399], seed=10, triangles=210),
    ],
    0x01001AF5: [
        dict(reach=[40, -84, -43, -151, -80, -149, 117, 36, 168, 181, 276, 319, 35, 211, 68, -67, 131, -19,
               85, -123, -155, -96, -90, 26, 28, 209, 338, 313, 364, 282, 334, 150, 114, 12, -19, 105, -53,
               265, 172, 266, 360, 212],
             faces=[(157, -22, 23), (-155, -18, 7), (17, 4, 180), (-45, -2, 166), (63, -7, 179), (-27,
                    4, 168), (161, -3, -56), (27, 42, 22), (173, 50, -176), (-65, 36, -10), (86, 31,
                    -5), (0, -52, 359), (2, -82, 350)],
             box=[0.067, -0.105, -0.338, 0.212, 0.117, -0.123], seed=11, triangles=70),
    ],
    0x01001AEF: [
        dict(reach=[-208, -328, -277, -303, -202, -305, -73, -90, 115, 148, 330, 488, -41, 385, 191, -186,
               135, -21, 187, -140, -206, -36, -171, 152, 107, 505, 686, 703, 652, 414, 640, 443, 294, 161,
               77, 309, -29, 674, 476, 628, 781, 407],
             faces=[(-33, 11, 329), (31, 4, 205), (-140, 7, -83), (103, -3, -139), (-110, 12, 46), (149,
                    1, -273), (-100, -71, 688), (-5, -31, 641), (95, -66, 531)],
             box=[0.186, -0.309, -0.686, 0.407, -0.073, -0.14], seed=12, triangles=110),
        dict(reach=[216, 103, 125, 88, 129, 85, 228, 166, 249, 409, 473, 561, 229, 487, 304, 155, 203, 185,
               214, 145, 82, 152, 101, 198, 216, 481, 653, 550, 576, 357, 452, 252, 194, 188, 185, 226, 118,
               469, 367, 391, 570, 275],
             faces=[(58, 11, 146), (-39, 10, 177), (-68, 8, 171), (-148, -21, 185), (22, -10, 270),
                    (158, -20, 196), (-7, -11, 283), (-143, 37, 41), (140, 29, 55)],
             box=[-0.155, -0.226, -0.653, 0.275, 0.228, 0.145], seed=13, triangles=230),
    ],
    0x01001AF7: [
        dict(reach=[263, 231, 131, 103, 16, 221, 188, 38, 110, 345, 297, 422, 344, 450, 400, 336, -41, -73,
               -80, -25, 95, -4, 217, 322, 205, 438, 439, 402, 346, 147, 220, 74, -51, 9, -82, 152, 83, 268,
               302, 132, 337, 17],
             faces=[(30, 6, -13), (-35, 5, -23), (104, -15, 247), (-120, -19, 242), (153, -25, 351),
                    (-141, -22, 302), (103, 20, 128), (-118, 17, 118), (29, 26, -67), (151, 17, 236),
                    (31, 79, -71), (-179, -82, 435), (1, -72, 387)],
             box=[-0.336, -0.152, -0.439, 0.017, 0.188, -0.025], seed=14, triangles=130),
    ],
    0x01001AF2: [
        dict(reach=[8, 58, -167, -51, -219, 141, -191, -310, -298, 271, 84, 453, 379, 640, 665, 370, -334,
               -282, -261, -123, 84, 11, 303, 660, 494, 820, 685, 761, 333, -107, 164, 233, -95, 72, -147,
               414, 211, 583, 738, 220, 529, -185],
             faces=[(-27, 8, -103), (39, -1, -328), (168, 7, 215), (-143, 11, 353), (105, 5, -170),
                    (-112, 13, 319), (115, -84, 649)],
             box=[-0.37, -0.414, -0.685, -0.185, -0.191, -0.123], seed=15, triangles=110),
        dict(reach=[284, 282, 253, 201, 146, 232, 240, 127, 149, 546, 457, 649, 504, 702, 652, 376, 65, 55,
               68, 93, 153, 118, 209, 494, 348, 696, 675, 664, 567, 316, 448, 200, 55, 118, 49, 300, 195,
               486, 594, 306, 560, 155],
             faces=[(-145, 9, 211), (136, -1, 283), (-22, 8, 60), (-47, -14, 237), (53, 5, 67), (-86,
                    11, 169), (167, 13, 248), (-125, -75, 664), (-45, 23, 45), (-49, -66, 587), (124,
                    -75, 667), (47, -66, 595), (-164, 66, 119)],
             box=[-0.376, -0.3, -0.675, 0.155, 0.24, 0.093], seed=16, triangles=250),
    ],
}
CHEST = 0x01001AFB      # the front of it is its second surface, the picture with the face
# The magma golems' parts, each with the part whose shape, picture layout and order of surfaces it shares.
TWINS = {0x01001AD7: 0x01001AFB, 0x01001AC1: 0x01001AE5, 0x01001ABA: 0x01001ADE, 0x01001AC4: 0x01001AE8, 0x01001ABD: 0x01001AE1,
         0x01001AB7: 0x01001ADB, 0x01001AD1: 0x01001AF5, 0x01001ACB: 0x01001AEF, 0x01001AD3: 0x01001AF7, 0x01001ACE: 0x01001AF2}


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def sphere(n):
    """An icosahedron with its faces cut `n` ways: unit points and triangles, facing out."""
    g = (1 + 5 ** 0.5) / 2
    V = unit([(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g),
              (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)])
    T = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    seen, P, out = {}, [], []
    def at(a, b, c, i, j):
        p = unit((V[a] * (n - i - j) + V[b] * i + V[c] * j) / n)
        k = tuple(np.round(p, 6) + 0.0)
        if k not in seen:
            seen[k] = len(P)
            P.append(p)
        return seen[k]
    for a, b, c in T:
        for i in range(n):
            for j in range(n - i):
                out.append((at(a, b, c, i, j), at(a, b, c, i + 1, j), at(a, b, c, i, j + 1)))
                if i + j < n - 1:
                    out.append((at(a, b, c, i + 1, j), at(a, b, c, i + 1, j + 1), at(a, b, c, i, j + 1)))
    return np.array(P), np.array(out)


# The 42 ways REACH is measured in.
WAYS = sphere(2)[0]


# --- Breaking a boulder --------------------------------------------------------------------------

def broken(look, U, near):
    """The boulder's middle and size, and how far its broken surface stands from there along each of the ways `U`, in
    parts of its size. A cut that would pull the outline in by more than `hold` is made shallower, or left out."""
    rng = np.random.default_rng(look['seed'])
    h = np.asarray(look['reach'], float) / 1000
    c = np.linalg.lstsq(WAYS, h, rcond=None)[0]
    h = h - WAYS @ c
    size = h.mean()
    h /= size
    hold = h - 0.1
    dots = U @ WAYS.T
    far = np.where(dots > 0.05, h / np.maximum(dots, 0.05), np.inf).min(1) * 1.03

    def level(n, at):
        dot = U @ n
        return np.where(dot > 0.05, at / np.maximum(dot, 0.05), 9.0)

    def cut(far, shape, depth):
        for share in (1.0, 0.75, 0.5, 0.3):
            new = np.minimum(far, shape(depth * share))
            if ((new[:, None] * U @ WAYS.T).max(0) >= hold).all():
                return new
        return far

    # The way its eyes look, if it has any: the stone round them is left whole.
    calm = unit(np.array(look['eyes']) - c) if 'eyes' in look else np.zeros(3)
    # Its faces, each split flat a little off the game's, many with a ledge where the split jumped a layer.
    owner = np.full(len(U), -1)
    for i, (round_, up, out) in enumerate(look['faces']):
        a, e = np.radians(round_), np.radians(up)
        n0 = np.array([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)])
        n = unit(n0 + rng.normal(size=3) * 0.05 * (1 - max(n0 @ calm, 0)))
        at = (out / 1000 - c @ n) / size
        t = unit(np.cross(n, rng.normal(size=3)))
        shift, sway, turn, drop = rng.uniform(-0.3, 0.3), rng.uniform(2, 4), rng.uniform(0, 6), rng.uniform(0.08, 0.14)
        ledge = rng.random() < 0.7 and not n @ calm > 0.7
        def face(depth):
            lie = level(n, at - depth)
            if ledge:
                line = lie * (U @ t) - shift - 0.1 * np.sin(lie * (U @ np.cross(n, t)) * sway + turn)
                lie = lie * (1 - np.clip(line / 0.05, 0, 1) * drop)
            return lie
        new = cut(far, face, rng.uniform(-0.03, 0.04))
        owner = np.where(new < far, i, owner)
        far = new
    # Spalls knocked off its edges: flat, or dished as a shell is.
    P = far[:, None] * U
    edge = np.nonzero((owner[near] != owner[:, None]).any(1) & (U @ calm < 0.8))[0]
    spots = []
    for i in rng.permutation(edge):
        if len(spots) < 14 and all(np.linalg.norm(P[i] - P[j]) > 0.42 for j in spots):
            spots.append(i)
    for i in spots:
        out = unit(U[i] + rng.normal(size=3) * 0.3)
        ball = rng.uniform(0.9, 2.0)
        dished = rng.random() < 0.45
        def chip(bite):
            if not dished:
                return level(out, P[i] @ out - bite)
            q = P[i] + out * (ball - bite)
            b = U @ q
            d = b * b - (q @ q - ball * ball)
            hit = b - np.sqrt(np.maximum(d, 0))
            return np.where((d > 0) & (hit > 0), hit, 9.0)
        far = cut(far, chip, rng.uniform(0.08, 0.19))
    return c, size, far


def simplified(P, T, count):
    """The mesh with its edges folded away, cheapest first, down to `count` triangles (Garland and Heckbert's quadrics)."""
    P = P.copy()
    T = [list(map(int, t)) for t in T]
    n = np.cross(P[[t[1] for t in T]] - P[[t[0] for t in T]], P[[t[2] for t in T]] - P[[t[0] for t in T]])
    area = np.linalg.norm(n, axis=1)
    n /= area[:, None]
    plane = np.c_[n, -(n * P[[t[0] for t in T]]).sum(1)]
    K = plane[:, :, None] * plane[:, None, :] * area[:, None, None]
    Q = np.zeros((len(P), 4, 4))
    for k in range(3):
        np.add.at(Q, [t[k] for t in T], K)
    round_ = [set() for _ in P]
    for i, t in enumerate(T):
        for v in t:
            round_[v].add(i)
    stamp, heap, alive = [0] * len(P), [], len(T)

    def cost(pairs):
        a, b = np.array(pairs).T
        q = Q[a] + Q[b]
        small = 1e-4 * np.trace(q[:, :3, :3], axis1=1, axis2=2)[:, None]
        mid = (P[a] + P[b]) / 2
        gap = np.linalg.norm(P[a] - P[b], axis=1)
        x = np.linalg.solve(q[:, :3, :3] + np.eye(3) * small[:, None], (small * mid - q[:, :3, 3])[:, :, None])[:, :, 0]
        x = np.where((np.linalg.norm(x - mid, axis=1) > gap)[:, None], mid, x)
        v = np.c_[x, np.ones(len(x))]
        e = np.einsum('ij,ijk,ik->i', v, q, v) + 1e-9 * gap ** 2
        for i, (c, d) in enumerate(pairs):
            heapq.heappush(heap, (float(e[i]), c, d, stamp[c], stamp[d], tuple(x[i])))

    cost(sorted({tuple(sorted((t[i], t[i - 1]))) for t in T for i in range(3)}))
    while alive > count and heap:
        _, a, b, sa, sb, x = heapq.heappop(heap)
        if stamp[a] != sa or stamp[b] != sb:
            continue
        x = np.array(x)
        shared = round_[a] & round_[b]
        if len(shared) != 2:
            continue
        ring = lambda v: {w for i in round_[v] for w in T[i]} - {v}
        if len(ring(a) & ring(b)) != 2:
            continue
        # No triangle may turn over or thin to a sliver.
        good = True
        for v in (a, b):
            for i in round_[v] - shared:
                p = [P[w] for w in T[i]]
                q = [x if w == v else P[w] for w in T[i]]
                m, k = np.cross(p[1] - p[0], p[2] - p[0]), np.cross(q[1] - q[0], q[2] - q[0])
                longest = max(np.sum((q[j] - q[j - 1]) ** 2) for j in range(3))
                if m @ k < 0.35 * np.linalg.norm(m) * np.linalg.norm(k) or np.linalg.norm(k) < 0.09 * longest:
                    good = False
                    break
            if not good:
                break
        if not good:
            continue
        P[a], Q[a] = x, Q[a] + Q[b]
        for i in shared:
            for w in T[i]:
                round_[w].discard(i)
            T[i] = None
        alive -= 2
        for i in round_[b]:
            T[i][T[i].index(b)] = a
            round_[a].add(i)
        round_[b] = set()
        stamp[a] += 1
        stamp[b] += 1
        cost([(min(a, w), max(a, w)) for w in sorted(ring(a))])
    return P, np.array([t for t in T if t])


# --- Dressing it ---------------------------------------------------------------------------------

CREASE, SOFT = np.cos(np.radians((20, 55)))      # faces meeting more gently than this share their light; round the eyes


def lit(P, T, eyes=None):
    """Each triangle's corners' normals, shared by the faces that meet gently there."""
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    f = unit(n)
    touch = [[] for _ in P]
    for i, t in enumerate(T):
        for v in t:
            touch[v].append(i)
    soft = np.zeros(len(P), bool) if eyes is None else np.linalg.norm(P - eyes, axis=1) < 0.36
    return np.array([[unit(sum(n[j] for j in touch[v] if f[j] @ f[i] > (SOFT if soft[v] else CREASE))) for v in t] for i, t in enumerate(T)])


def dressed(mesh, P, T, box, face, eyes):
    """Lays the game's picture on it as the game does, from the front across the boulder's own box, but turned round
    onto its sides and over its top and foot, where the game's smears. `face` is the front's own picture, if any."""
    lo, hi = np.asarray(box[0], float), np.asarray(box[1], float)
    n, mid = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), P[T].mean(1)
    # The way the stone round each triangle looks, so a small chip is laid as its surroundings are.
    away = np.linalg.norm(mid[:, None] - mid[None], axis=2) / (0.14 * np.linalg.norm(hi - lo))
    f = unit(np.exp(-away ** 2) @ n)
    N = lit(P, T, eyes)
    for i, t in enumerate(T):
        p = (P[t] - lo) / (hi - lo)
        u, v = p[:, 0], 1 - p[:, 2]
        front = face and f[i][1] < -0.15 and abs(f[i][2]) < 0.8
        if not front and abs(f[i][0]) > 0.72:
            u = p[:, 1] if f[i][0] > 0 else 1 - p[:, 1]
        elif not front and abs(f[i][2]) > 0.72:
            v = 0.03 + 0.6 * p[:, 1] if f[i][2] > 0 else 0.97 - 0.5 * p[:, 1]
        mesh.add(face if front else 'rock0', P[t], N[i], np.clip(np.c_[u, v], 0.01, 0.99))


def boulder(look):
    U, T = sphere(21)
    near = np.argsort(-(U @ U.T), axis=1)[:, 1:7]
    c, size, far = broken(look, U, near)
    P, T = simplified(U * far[:, None], T, look['triangles'])
    return P * size + c, T


# --- Writing it out ------------------------------------------------------------------------------

def surfaced(path):
    """Gives the written model's materials the game's own surfaces, by their place in the part's list."""
    doc = json.load(open(path))
    for m in doc['materials']:
        place = int(m['name'][-1])
        m.clear()
        m.update({'name': f'rock{place}', 'extras': {'retail_part': 0, 'retail_surface': place}})
    for k in ('images', 'textures', 'samplers'):
        doc.pop(k, None)
    open(path, 'w').write(json.dumps(doc, indent=1))


def manifest(pack):
    """The [[model]] tables, replacing this script's earlier ones (keeping their fingerprints), before the first
    variant table."""
    path = os.path.join(pack, 'manifest.toml')
    t = open(path).read()
    prints = {}
    files = {**{id: id for id in PARTS}, **TWINS}
    for id in files:
        head = rf'^\[\[model\]\]\nid = "0x{id:08X}"\n(fingerprint = "[^"]*"\n)?author = "Generated by {TOOL}"\n'
        m = re.search(head, t, re.M)
        if m:
            prints[id] = m.group(1) or ''
            t = re.sub(head + r'.*?(?=^\[\[(?!model\.lod)|\Z)', '', t, flags=re.S | re.M)
    add = ''.join(f'''[[model]]
id = "0x{id:08X}"
{prints.get(id, '')}author = "Generated by {TOOL}"
tool = "{TOOL}"
license = "CC0-1.0"

[[model.lod]]
file = "{OUT}/0x{of:08X}.gltf"

''' for id, of in files.items())
    at = t.index('\n[[variant')
    open(path, 'w').write(t[:at + 1] + add + t[at + 1:])


if __name__ == '__main__':
    pack = sys.argv[1]
    F.TOOL, F.OUT = TOOL, OUT
    F.MATERIALS = {n: dict(picture=None, repeat=1.0) for n in ('rock0', 'rock1')}
    os.makedirs(os.path.join(pack, OUT), exist_ok=True)
    jobs = [look for boulders in PARTS.values() for look in boulders]
    with Pool(min(6, os.cpu_count())) as pool:
        made = iter(pool.map(boulder, jobs, chunksize=1))
    total = 0
    for id, boulders in PARTS.items():
        mesh = F.Mesh()
        for look in boulders:
            dressed(mesh, *next(made), (look['box'][:3], look['box'][3:]), 'rock1' if id == CHEST else None, look.get('eyes'))
        n = sum(len(x) for vs in mesh.parts.values() for x in vs[0]) // 3
        V = np.concatenate([x for vs in mesh.parts.values() for x in vs[0]])
        print(f'0x{id:08X} {n} triangles ', V.min(0).round(2), V.max(0).round(2))
        total += n
        path = os.path.join(pack, OUT, f'0x{id:08X}.gltf')
        F.write_gltf(path, mesh, weld=True, final=False)
        surfaced(path)
    print(total, 'triangles, limit', LIMIT)
    if total > LIMIT:
        sys.exit('over the limit')
    manifest(pack)
