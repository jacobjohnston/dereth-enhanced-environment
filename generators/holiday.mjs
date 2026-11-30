// The holiday decorations, each in one of two looks: `cosy` (wool, felt, kraft paper, painted wood
// and warm candlelight) or `crisp` (glossy glass baubles, foil, satin, tinsel and gold). Built in
// glTF's space, y up; a retail place (east, north, up) is `g(x, y, z)`. Every picture is painted here.
import {
  png, noiseOf, newMesh, sweep, lathe, ribbon, ball, box, turn, moved, merge, petal, TAU, add, cross, unit,
} from './shapes.mjs';

const g = (x, y, z) => [x, z, -y];
const plain = (tint, rough = 0.8, metal = 0) => ({ color: 'Gen_Holiday_Plain.png', tint, rough, metal });

// A card from `at` out along `dir` (`long`), `wide` across, its face toward `up`, bent down by `droop`.
function card(mesh, at, dir, long, wide, up, droop = 0.15, region = { x0: 0, y0: 0, x1: 1, y1: 1 }) {
  const spine = [];
  for (let k = 0; k <= 3; k++) {
    const t = k / 3;
    spine.push(add(add(at, dir, long * t), [0, -1, 0], droop * long * t * t));
  }
  ribbon(mesh, spine, (t) => wide * (0.55 + 0.45 * Math.sin(Math.PI * Math.min(1, 0.25 + t))), region, up, 0.05);
}

// A triangle wound to face `n`, every corner taking `n`.
function tri(mesh, a, b, c, n) {
  const f = cross(add(b, a, -1), add(c, a, -1));
  const [p, q] = f[0] * n[0] + f[1] * n[1] + f[2] * n[2] >= 0 ? [b, c] : [c, b];
  const base = mesh.position.length / 3;
  mesh.position.push(...a, ...p, ...q);
  mesh.normal.push(...n, ...n, ...n);
  mesh.uv.push(0.5, 0.5, 0, 0, 1, 0);
  mesh.index.push(base, base + 1, base + 2);
}

// A flat shape `t` thick about `c` in the plane of `a` and `b`, its outline `rim` (points in that
// plane), its rim edges bevelled so it reads as cut card or wood.
function slab(mesh, c, a, b, rim, t) {
  const n = unit(cross(a, b));
  for (const s of [1, -1]) {
    const face = n.map((v) => v * s);
    const top = add(c, n, (s * t) / 2);
    for (let k = 0; k < rim.length; k++) {
      const p = add(rim[k], n, (s * t) / 2);
      const q = add(rim[(k + 1) % rim.length], n, (s * t) / 2);
      tri(mesh, top, p, q, face);
    }
  }
  for (let k = 0; k < rim.length; k++) {
    const p = rim[k];
    const q = rim[(k + 1) % rim.length];
    const out = unit(add(add(p, q), c, -2));
    const p1 = add(p, n, t / 2);
    const p2 = add(p, n, -t / 2);
    const q1 = add(q, n, t / 2);
    const q2 = add(q, n, -t / 2);
    tri(mesh, p1, p2, q1, out);
    tri(mesh, q1, p2, q2, out);
  }
}

// A five-pointed star in the plane of `a` and `b` about `c`, `r` to its points, `t` thick.
function star(mesh, c, a, b, r, t) {
  const rim = Array.from({ length: 10 }, (_, k) => {
    const w = (k / 10) * TAU + Math.PI / 2;
    const rr = k % 2 ? r * 0.45 : r;
    return add(add(c, a, Math.cos(w) * rr), b, Math.sin(w) * rr);
  });
  slab(mesh, c, a, b, rim, t);
}

// A heart in the plane of `a` (across) and `b` (up) about `c`, `r` high, `t` thick: a felt ornament.
function heart(mesh, c, a, b, r, t) {
  const rim = Array.from({ length: 24 }, (_, k) => {
    const w = (k / 24) * TAU;
    const x = 16 * Math.sin(w) ** 3;
    const y = 13 * Math.cos(w) - 5 * Math.cos(2 * w) - 2 * Math.cos(3 * w) - Math.cos(4 * w);
    return add(add(c, a, (x / 17) * r), b, (y / 17) * r);
  });
  slab(mesh, c, a, b, rim, t);
}

// A round bauble at `c` hanging from its cap: `r` round, a metal cap and a loop above it; `facets`
// gives the glass flat faces.
function bauble(glass, cap, c, r, lod, facets = 0) {
  // Small ones need fewer sides: 8 round at 3 cm, 10 at a giant tree's 36 cm.
  const sides = facets || Math.max(8, Math.round(Math.min(10, 6 + 40 * r) * lod.seg));
  const from = glass.position.length;
  const rows = facets ? 6 : Math.max(5, Math.round(Math.min(6, 4 + 10 * r) * lod.seg));
  const profile = Array.from({ length: rows + 1 }, (_, k) => {
    const t = (k / rows) * Math.PI;
    return [Math.max(0.0004, Math.sin(t) * r), -Math.cos(t) * r];
  });
  lathe(glass, profile, sides, () => 1, (rr, a, y) => [a / TAU, 0.5 + y / (2 * r)]);
  if (facets) {
    // Each facet's corners take its middle's normal, so the light breaks on it.
    for (let i = from; i < glass.position.length; i += 3) {
      const p = [glass.position[i], glass.position[i + 1], glass.position[i + 2]];
      const a = Math.round((Math.atan2(p[2], p[0]) / TAU) * facets + 0.5) - 0.5;
      const w = (a / facets) * TAU;
      const h = Math.round(Math.asin(Math.max(-1, Math.min(1, p[1] / r))) / (Math.PI / 6) + 0.5) - 0.5;
      const e = h * (Math.PI / 6);
      const n = [Math.cos(e) * Math.cos(w), Math.sin(e), Math.cos(e) * Math.sin(w)];
      glass.normal[i] = n[0];
      glass.normal[i + 1] = n[1];
      glass.normal[i + 2] = n[2];
    }
  }
  moved(glass, from, c);
  const c0 = cap.position.length;
  lathe(cap, [[0.0004, r * 1.32], [r * 0.24, r * 1.3], [r * 0.26, r * 1.12], [r * 0.3, r * 0.92], [r * 0.0004, r * 0.9]], 6, () => 1, (rr, a, y) => [a / TAU, y]);
  moved(cap, c0, c);
  const loop = [];
  for (let k = 0; k <= 5; k++) {
    const w = (k / 5) * Math.PI;
    loop.push(add(c, [Math.cos(w) * r * 0.16, r * 1.32 + Math.sin(w) * r * 0.22, 0]));
  }
  sweep(cap, loop, () => r * 0.035, 3);
}

// A bow of ribbon at `c`: two loops and two tails, `w` wide, its face toward `front`, lying across `side`.
function bow(mesh, c, side, front, size, w) {
  const up = unit(cross(front, side));
  for (const s of [1, -1]) {
    const loop = [];
    for (let k = 0; k <= 10; k++) {
      const a = (k / 10) * TAU;
      const x = s * size * (0.5 - 0.5 * Math.cos(a)) * 1.05;
      const y = size * 0.42 * Math.sin(a);
      loop.push(add(add(c, side, x), up, y + size * 0.05 * Math.sin(a / 2)));
    }
    ribbon(mesh, loop, () => w, { x0: 0, y0: 0, x1: 1, y1: 1 }, front, 0.02);
    const tail = [];
    for (let k = 0; k <= 4; k++) {
      const t = k / 4;
      tail.push(add(add(c, side, s * size * 0.5 * t), up, -size * 1.1 * t));
    }
    ribbon(mesh, tail, (t) => w * (1 - 0.2 * t), { x0: 0, y0: 0, x1: 1, y1: 1 }, front, 0.02);
  }
  ball(mesh, c, w * 0.55, 8);
}

// The fir, made of drooping sprig cards in whorls round a dark core, its outline `radius(h)` at
// height h above `base` and up to `tall`.
function firBody(parts, { tall, base, radius, needles, k = 1 }, lod, random) {
  const core = newMesh();
  const sprigs = newMesh();
  const trunk = newMesh();
  const steps = 10;
  lathe(core, Array.from({ length: steps + 1 }, (_, k) => {
    const h = base + ((tall * 0.97 - base) * k) / steps;
    return [Math.max(0.002, radius(h) * 0.62), h];
  }), Math.max(6, Math.round(14 * lod.seg)), () => 1, (r, a, y) => [(a / TAU) * 3, y * 2]);
  lathe(trunk, [[0.0004, -0.02], [tall * 0.03, -0.02], [tall * 0.025, base + 0.15], [0.0004, base + 0.15]], 8, () => 1, (r, a, y) => [a / TAU, y]);
  // `k` scales the sprigs and the whorls' spacing for a tree far larger than a room's.
  const whorls = Math.round((tall - base) / (0.085 * k));
  for (let w = 0; w < whorls; w++) {
    const h = base + ((tall - base) * (w + random() * 0.5)) / whorls;
    const R = radius(h);
    if (R < 0.02) continue;
    const count = Math.max(3, Math.round((7 + (R * 34) / k) * lod.keep));
    const spin = random() * TAU;
    for (let j = 0; j < count; j++) {
      const a = spin + (j / count) * TAU + (random() - 0.5) * 0.4;
      const out = [Math.cos(a), 0, Math.sin(a)];
      const from = [out[0] * R * 0.2, h + 0.02, out[2] * R * 0.2];
      const long = R * (0.95 + random() * 0.25);
      const dir = unit([out[0], 0.08, out[2]]);
      const side = [-out[2], 0, out[0]];
      const up = unit(add([0, 1, 0], side, (random() - 0.5) * 0.5));
      const wide = Math.min(0.42 * k, 0.08 * k + long * 0.4);
      card(sprigs, from, dir, long, wide, up, 0.24);
      if (lod.keep > 0.5) card(sprigs, add(from, [0, -0.02, 0]), dir, long * 0.8, wide * 0.8, unit(add(side, [0, 0.3, 0])), 0.2);
    }
  }
  parts.push(
    { name: 'FirCore', look: { color: 'Gen_Fir_Mass.png', tint: needles, rough: 0.9 }, opaque: true, mesh: core },
    { name: 'FirTrunk', look: { color: 'Gen_Holiday_Plain.png', tint: [0.2, 0.12, 0.07, 1], rough: 0.95 }, opaque: true, mesh: trunk },
    { name: 'FirSprigs', look: { color: 'Gen_Fir_Sprig.png', tint: needles, rough: 0.85, cutoff: 0.4 }, opaque: false, mesh: sprigs },
  );
}

// Where retail's Little Pine Tree burns its lights and sparkles (its emitters), east, north and up.
const TREE_LIGHTS = [[-0.33, 0, 1.1], [0.39, 0.39, 0.31], [0.5, 0, 0.31], [0, 0.41, 0.8], [0.1, 0, 1.7], [0.1, 0.1, 1.55],
  [-0.44, 0, 0.65], [-0.2, 0.2, 1.25], [0.47, 0, 0.48], [-0.28, -0.28, 0.95], [0.34, -0.34, 0.65], [0, 0.22, 1.4],
  [-0.1, -0.1, 1.55], [0, -0.41, 0.8], [0.28, -0.28, 0.95], [0.31, 0.31, 0.8], [0, -0.22, 1.4], [0.33, 0, 1.1],
  [-0.34, 0.34, 0.65], [0.37, 0.37, 0.48], [-0.39, -0.39, 0.31], [0.28, 0, 1.25]];

// The golden angle: each point a spiral lays turns this far round from the last, so no two line up.
const GOLDEN = Math.PI * (3 - Math.sqrt(5));

// `count` points spread evenly over the outside of a tree whose outline is `radius(h)` from `h0`
// to `h1`: each takes an equal share of its outer area, turned the golden angle from the last, so
// they keep the same gap all over it and the narrow top holds few. Each is [height, angle, radius].
function spiral(count, h0, h1, radius, turn = 0) {
  const steps = 400;
  const area = [0];
  for (let k = 1; k <= steps; k++) {
    const [a, b] = [h0 + ((h1 - h0) * (k - 1)) / steps, h0 + ((h1 - h0) * k) / steps];
    const slant = Math.hypot(b - a, radius(b) - radius(a));
    area.push(area[k - 1] + Math.PI * (radius(a) + radius(b)) * slant);
  }
  const out = [];
  let j = 0;
  for (let k = 0; k < count; k++) {
    const want = ((k + 0.5) / count) * area[steps];
    while (j < steps && area[j + 1] < want) j += 1;
    const f = (want - area[j]) / Math.max(1e-9, area[j + 1] - area[j]);
    const h = h0 + ((h1 - h0) * (j + f)) / steps;
    out.push([h, turn + k * GOLDEN, radius(h)]);
  }
  return out;
}

// Each of `points` given one of `kinds` kinds: the one its nearest neighbours already placed have
// least, so no two alike hang side by side.
function mixed(points, kinds, near) {
  const kind = [];
  points.forEach((p, k) => {
    const count = new Array(kinds).fill(0);
    points.slice(0, k).forEach((q, j) => {
      const d = Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]);
      if (d < near) count[kind[j]] += (near - d) / near;
    });
    // Ties go to the kind its place in the list gives, so the kinds still turn round.
    const score = count.map((c, i) => c + ((i - k + kinds * 64) % kinds) * 1e-6);
    kind.push(score.indexOf(Math.min(...score)));
  });
  return kind;
}

// A tinsel garland along `path`: a thin thread, and metallic strands `fringe` long standing out
// all round it, drawn as two crossed strips of cut strands.
function tinsel(thread, strands, path, fringe) {
  sweep(thread, path, () => fringe * 0.12, 4);
  const n = path.length;
  for (const turnBy of [0, Math.PI / 2]) {
    const spine = [];
    let e = null;
    const ups = [];
    for (let k = 0; k < n; k++) {
      const t = unit(add(path[Math.min(n - 1, k + 1)], path[Math.max(0, k - 1)], -1));
      if (!e) e = unit(cross(t, [0, 1, 0]));
      e = unit(add(e, t, -(e[0] * t[0] + e[1] * t[1] + e[2] * t[2])));
      const f = cross(t, e);
      ups.push(add(e.map((x) => x * Math.cos(turnBy)), f, Math.sin(turnBy)));
      spine.push(path[k]);
    }
    const base = strands.position.length / 3;
    let v = 0;
    for (let k = 0; k < n; k++) {
      if (k > 0) v += Math.hypot(...add(path[k], path[k - 1], -1)) / (fringe * 2);
      const t = unit(add(path[Math.min(n - 1, k + 1)], path[Math.max(0, k - 1)], -1));
      const across = unit(cross(t, ups[k]));
      for (const sgn of [-1, 1]) {
        strands.position.push(...add(path[k], across, sgn * fringe));
        strands.normal.push(...ups[k]);
        strands.uv.push(sgn < 0 ? 0 : 1, v);
      }
    }
    for (let k = 0; k + 1 < n; k++) {
      const p = base + 2 * k;
      strands.index.push(p, p + 1, p + 2, p + 1, p + 3, p + 2);
    }
  }
}

// The decorated tree's dressing: ornaments, a garland wound round it, a star on top and its skirt.
// `low` is the share of its height the ornaments and garland start at.
function dress(parts, { tall, radius, style, lights, ornaments, skirt, star: topper = true, size = 1, bulb = 0, low = 0.25 }, lod, random) {
  const o = (tall / 1.8) * size;
  const glass = newMesh();
  const caps = newMesh();
  const felt = newMesh();
  const wood = newMesh();
  const bulbs = newMesh();
  const garland = newMesh();
  const garland2 = newMesh();
  const top = newMesh();
  const cloth = newMesh();
  const cosy = style === 'cosy';
  // Bulbs where retail's lights burn, so its sparkles sit on them; crisp ones glow in colours,
  // none beside another of its colour.
  const lightAt = lights.map(([x, y, z]) => g(x, y, z));
  const lightColour = mixed(lightAt, BULBS.length, tall * 0.25);
  const coloured = BULBS.map(newMesh);
  lightAt.forEach((p, k) => ball(cosy ? bulbs : coloured[lightColour[k]], p, bulb || (cosy ? 0.016 : 0.013), 6));
  // Ornaments spread evenly over its outside, between where it starts and the star.
  const glassBy = Array.from({ length: 4 }, newMesh);
  const spots = spiral(ornaments, low * tall, 0.88 * tall, (h) => radius(h) * 0.97, 0.4)
    .map(([h, a, R]) => [Math.cos(a) * R, h, Math.sin(a) * R, a]);
  const kinds = mixed(spots, cosy ? 3 : 4, Math.sqrt((4 * tall * radius(tall / 2)) / ornaments) * 2.2);
  spots.forEach((at3, k) => {
    if (lod.keep < 0.99 && (k * 0.618) % 1 >= lod.keep) return;
    const at = at3.slice(0, 3);
    const a = at3[3];
    const kind = kinds[k];
    if (cosy) {
      const out = [Math.cos(a), 0, Math.sin(a)];
      const side = [-out[2], 0, out[0]];
      if (kind === 0) heart(felt, add(at, [0, -0.035, 0]), side, [0, 1, 0], 0.03 * o, 0.012 * size);
      else if (kind === 1) star(wood, add(at, [0, -0.035, 0]), side, [0, 1, 0], 0.035 * o, 0.008 * size);
      else bauble(glassBy[0], caps, add(at, [0, -0.04, 0]), 0.026 * o, lod);
    } else {
      bauble(glassBy[kind], caps, add(at, [0, -0.045, 0]), (0.032 + 0.01 * ((k * 0.618) % 1)) * o, lod);
    }
  });
  // A garland wound twice and a half round it, sagging between where it rests.
  const turns = 2.5 + 2 * (0.25 - low);
  const path = [];
  const n = Math.round(160 * lod.seg * Math.max(1, tall / 6));
  const t2 = (tall / 1.8) ** 0.7;
  for (let k = 0; k <= n; k++) {
    const t = k / n;
    const h = tall * (low - 0.07 + (0.91 - low) * t);
    const a = t * turns * TAU;
    const sag = 0.035 * Math.abs(Math.sin(a * 3));
    const R = radius(h - sag) * 1.0 + 0.01;
    path.push([Math.cos(a) * R, h - sag, Math.sin(a) * R]);
  }
  if (cosy) {
    // Popcorn and cranberries strung on a thread.
    for (let k = 0; k < path.length; k += lod.keep > 0.5 ? 1 : 2) ball(k % 3 ? garland : garland2, path[k], (k % 3 ? 0.011 : 0.009) * t2, 5);
  } else {
    tinsel(garland2, garland, path, 0.018 * t2);
  }
  if (topper) {
    if (cosy) star(top, [0, tall + 0.04 * t2, 0], [1, 0, 0], [0, 1, 0], 0.1 * tall / 1.8, 0.02 * t2);
    else {
      star(top, [0, tall + 0.05 * t2, 0], [1, 0, 0], [0, 1, 0], 0.11 * tall / 1.8, 0.025 * t2);
      ball(top, [0, tall + 0.05 * t2, 0.0], 0.022 * tall / 1.8, 8);
    }
  }
  if (skirt) {
    // A blanket wrapped round its foot, folds running down it.
    lathe(cloth, [[0.03, 0.15], [0.12, 0.14], [0.2, 0.1], [0.25, 0.05], [0.26, 0.012], [0.24, 0.002], [0.0004, 0.002]],
      Math.max(10, Math.round(28 * lod.seg)), (a) => 1 + 0.07 * Math.sin(a * 9) + 0.03 * Math.sin(a * 4 + 1), (r, a, y) => [(a / TAU) * 4, r * 4]);
  }
  const paints = cosy
    ? [{ name: 'Felt', look: { color: 'Gen_Felt.png', tint: [0.62, 0.05, 0.05, 1], rough: 0.95 }, mesh: felt },
      { name: 'PaintedWood', look: { color: 'Gen_Holiday_Plain.png', tint: [0.75, 0.55, 0.3, 1], rough: 0.7 }, mesh: wood },
      { name: 'Glass', look: plain([0.55, 0.06, 0.05, 1], 0.35, 0.1), mesh: glassBy[0] },
      { name: 'Bulbs', look: plain([1, 0.82, 0.5, 1], 0.4), mesh: bulbs },
      { name: 'Popcorn', look: { color: 'Gen_Felt.png', tint: [0.95, 0.9, 0.78, 1], rough: 0.95 }, mesh: garland },
      { name: 'Cranberry', look: plain([0.45, 0.02, 0.05, 1], 0.35), mesh: garland2 },
      { name: 'Straw', look: { color: 'Gen_Holiday_Plain.png', tint: [0.86, 0.66, 0.3, 1], rough: 0.8 }, mesh: top },
      { name: 'Blanket', look: { color: 'Gen_Wool.png', tint: [0.25, 0.4, 0.75, 1], rough: 0.95 }, mesh: cloth }]
    : [{ name: 'GlassRed', look: plain([0.6, 0.02, 0.03, 1], 0.08, 1), mesh: glassBy[0] },
      { name: 'GlassGold', look: plain([1, 0.7, 0.25, 1], 0.1, 1), mesh: glassBy[1] },
      { name: 'GlassSilver', look: plain([0.9, 0.92, 0.95, 1], 0.06, 1), mesh: glassBy[2] },
      { name: 'GlassGreen', look: plain([0.05, 0.35, 0.12, 1], 0.08, 1), mesh: glassBy[3] },
      ...bulbLooks(coloured),
      { name: 'Tinsel', look: { color: 'Gen_Tinsel.png', tint: [1, 0.75, 0.3, 1], rough: 0.25, metal: 1, cutoff: 0.45 }, mesh: garland, cut: true },
      { name: 'Thread', look: plain([1, 0.72, 0.25, 1], 0.3, 1), mesh: garland2 },
      { name: 'Star', look: plain([1, 0.72, 0.22, 1], 0.18, 1), mesh: top },
      { name: 'Satin', look: plain([0.12, 0.22, 0.7, 1], 0.3, 0.15), mesh: cloth }];
  paints.push({ name: 'Caps', look: plain([0.85, 0.65, 0.3, 1], 0.3, 1), mesh: caps });
  for (const p of paints) parts.push({ name: p.name, look: p.look, mesh: p.mesh, opaque: !p.cut });
}

// The Little Pine Tree (setup 0x0200176A): 1.79 m, decorated, a blanket round its foot.
export function xmasTree({ style = 'cosy', tall = 1.786, across = 1.12 }, lod, random) {
  const radius = (h) => (h > tall ? 0 : (across / 2) * 1.02 * ((tall - h) / (tall - 0.22)) ** 0.9);
  const parts = [];
  firBody(parts, { tall, base: 0.2, radius, needles: style === 'cosy' ? [0.5, 0.7, 0.5, 1] : [0.42, 0.66, 0.58, 1] }, lod, random);
  dress(parts, { tall, radius, style, lights: TREE_LIGHTS, ornaments: style === 'cosy' ? 30 : 34, skirt: true }, lod, random);
  return parts;
}


// Bulbs' colours, linear, each glowing: red, green, blue, gold and magenta.
const BULBS = [[1, 0.06, 0.04], [0.08, 0.85, 0.12], [0.12, 0.28, 1], [1, 0.66, 0.1], [0.85, 0.1, 0.75]];
const bulbLooks = (meshes) => meshes.map((mesh, k) => ({
  name: `Bulb${k}`, look: { ...plain([...BULBS[k], 1], 0.15, 0), glow: 1 }, opaque: true, mesh,
}));

// The giant holiday tree: the pack's own great snowy spruce (its needles' points `leaves`, glTF
// space, metres) dressed to scale, for the one that stands in for it in the holiday season. The
// balls follow a golden-angle spiral over its outside, each on the outermost needles where it
// falls, so they keep an even gap and the narrow top holds few; coloured bulbs follow a second
// spiral between them, and a tinsel garland winds round it.
export function dressSpruce(leaves, { style = 'crisp' }, lod) {
  const n = leaves.length / 3;
  let [x0, z0, y0, y1] = [0, 0, Infinity, -Infinity];
  for (let k = 0; k < n; k++) {
    x0 += leaves[3 * k] / n;
    z0 += leaves[3 * k + 2] / n;
    y0 = Math.min(y0, leaves[3 * k + 1]);
    y1 = Math.max(y1, leaves[3 * k + 1]);
  }
  const tall = y1 - y0;
  const scale = tall / 32;
  // The outline: how far out the needles reach in each metre of height (their 95th part), and the
  // outermost needle in each metre and each of 24 ways round.
  const bands = Math.ceil(tall);
  const SECTORS = 24;
  const reach = Array.from({ length: bands }, () => []);
  const outermost = new Map();
  const band = (y) => Math.min(bands - 1, Math.max(0, Math.floor(y - y0)));
  const sector = (a) => ((Math.round((a / TAU) * SECTORS) % SECTORS) + SECTORS) % SECTORS;
  for (let k = 0; k < n; k++) {
    const p = [leaves[3 * k], leaves[3 * k + 1], leaves[3 * k + 2]];
    const r = Math.hypot(p[0] - x0, p[2] - z0);
    reach[band(p[1])].push(r);
    const key = band(p[1]) * SECTORS + sector(Math.atan2(p[2] - z0, p[0] - x0));
    if (!(outermost.get(key)?.[1] >= r)) outermost.set(key, [p, r]);
  }
  const outline = reach.map((rs) => (rs.sort((a, b) => a - b), rs.length ? rs[Math.floor(rs.length * 0.95)] : 0));
  const R = (y) => {
    const f = Math.min(bands - 1.001, Math.max(0, y - y0 - 0.5));
    const i = Math.floor(f);
    return outline[i] + (outline[Math.min(bands - 1, i + 1)] - outline[i]) * (f - i);
  };
  // The outermost needle near height y and way a, pushed `out` further.
  const on = (y, a, out) => {
    const hit = outermost.get(band(y) * SECTORS + sector(a));
    if (!hit || hit[1] < 0.7 * R(y)) return null;
    const [p, r] = hit;
    const k = (r + out) / Math.max(r, 1e-3);
    return [x0 + (p[0] - x0) * k, p[1], z0 + (p[2] - z0) * k];
  };
  // Dressed from where its crown starts (its needles reaching a third of their widest): baubles and
  // tinsel nearly to its top, bulbs right up under the star.
  const widest = Math.max(...outline);
  const crown = outline.findIndex((r) => r >= widest / 3);
  const [low, high, tip] = [y0 + Math.max(crown + 0.5, 0.05 * tall), y0 + 0.94 * tall, y0 + 0.985 * tall];
  let area = 0;
  for (let y = low; y < high; y += 0.25) area += TAU * R(y) * 0.25;
  const ballR = 0.36 * scale;
  const spots = spiral(Math.round(area / (3.4 * scale * scale)), low, high, R, 0.4)
    .map(([y, a]) => on(y, a, ballR * 0.7))
    .filter(Boolean);
  const kinds = mixed(spots, 4, 2.2 * Math.sqrt(3.4) * scale);
  const glass = Array.from({ length: 4 }, newMesh);
  const caps = newMesh();
  const keep = (k) => lod.keep >= 0.99 || (k * 0.618) % 1 < lod.keep;
  spots.forEach((p, k) => {
    if (keep(k)) bauble(glass[kinds[k]], caps, [p[0], p[1] - ballR * 1.2, p[2]], ballR * (0.85 + 0.3 * ((k * 0.618) % 1)), lod);
  });
  let tipArea = 0;
  for (let y = low; y < tip; y += 0.25) tipArea += TAU * R(y) * 0.25;
  const lit = spiral(Math.round(tipArea / (1.7 * scale * scale)), low, tip, R, 0.4 + GOLDEN / 2)
    .map(([y, a]) => on(y, a, 0.06 * scale))
    .filter((p) => p && !spots.some((q) => Math.hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2]) < 2.2 * ballR));
  const colour = mixed(lit, BULBS.length, 2.6 * scale);
  const bulbs = BULBS.map(newMesh);
  lit.forEach((p, k) => {
    if (keep(k)) ball(bulbs[colour[k]], p, 0.2 * scale, 6);
  });
  // A tinsel garland wound four times round it, resting on the needles and sagging between.
  const path = [];
  const steps = Math.round(420 * lod.seg);
  for (let k = 0; k <= steps; k++) {
    const t = k / steps;
    const y = low + (high - low) * t;
    const a = t * 4 * TAU;
    const sag = 0.35 * scale * Math.abs(Math.sin(a * 2.5));
    const r = R(y - sag) + 0.1 * scale;
    path.push([x0 + Math.cos(a) * r, y - sag, z0 + Math.sin(a) * r]);
  }
  const strands = newMesh();
  const thread = newMesh();
  tinsel(thread, strands, path, 0.24 * scale);
  const top = newMesh();
  star(top, [x0, y1 + 1.1 * scale, z0], [1, 0, 0], [0, 1, 0], 1.3 * scale, 0.3 * scale);
  ball(top, [x0, y1 + 1.1 * scale, z0], 0.26 * scale, 8);
  void style;
  return [
    { name: 'GlassRed', look: plain([0.6, 0.02, 0.03, 1], 0.08, 1), opaque: true, mesh: glass[0] },
    { name: 'GlassGold', look: plain([1, 0.7, 0.25, 1], 0.1, 1), opaque: true, mesh: glass[1] },
    { name: 'GlassSilver', look: plain([0.9, 0.92, 0.95, 1], 0.06, 1), opaque: true, mesh: glass[2] },
    { name: 'GlassGreen', look: plain([0.05, 0.35, 0.12, 1], 0.08, 1), opaque: true, mesh: glass[3] },
    { name: 'Caps', look: plain([0.85, 0.65, 0.3, 1], 0.3, 1), opaque: true, mesh: caps },
    ...bulbLooks(bulbs),
    { name: 'Tinsel', look: { color: 'Gen_Tinsel.png', tint: [1, 0.75, 0.3, 1], rough: 0.25, metal: 1, cutoff: 0.45 }, opaque: false, mesh: strands },
    { name: 'Thread', look: plain([1, 0.72, 0.25, 1], 0.3, 1), opaque: true, mesh: thread },
    { name: 'Star', look: { ...plain([1, 0.68, 0.04, 1], 0.3, 0), glow: 1 }, opaque: true, mesh: top },
  ];
}

// A round wreath (the Big Wreath 0x02000BCA and the Holiday Hearth's 0x01003F5A): fir round a ring,
// red flowers on it and a bow at its foot; its back against the wall at north 0, its face south.
export function wreath({ style = 'cosy', outer = 0.3 }, lod, random) {
  const R = outer * 0.68;
  const r = outer * 0.25;
  const back = 0.005;
  const c = [0, 0, back + r * 0.8];
  const parts = [];
  const core = newMesh();
  const sprigs = newMesh();
  const holly = newMesh();
  const berries = newMesh();
  const petals = newMesh();
  const cones = newMesh();
  const ribbonMesh = newMesh();
  const shine = [newMesh(), newMesh()];
  const ring = [];
  const n = Math.max(12, Math.round(36 * lod.seg));
  for (let k = 0; k <= n; k++) {
    const a = (k / n) * TAU;
    ring.push([c[0] + Math.cos(a) * R, c[1] + Math.sin(a) * R, c[2]]);
  }
  sweep(core, ring, () => r * 0.8, Math.max(6, Math.round(10 * lod.seg)), { wraps: 2, perMeter: 4 });
  // Sprigs laid round the ring, all leaning the same way round it, face out of the wall.
  const count = Math.round(110 * lod.keep);
  for (let k = 0; k < count; k++) {
    const a = (k / count) * TAU + random() * 0.05;
    const across = (random() - 0.5) * 2;
    const at = [c[0] + Math.cos(a) * (R + across * r * 0.7), c[1] + Math.sin(a) * (R + across * r * 0.7), c[2] + r * 0.4 * (1 - across * across)];
    const along = [-Math.sin(a), Math.cos(a), 0];
    const outward = [Math.cos(a), Math.sin(a), 0];
    const dir = unit(add(add(along, outward, across * 0.6), [0, 0, 1], 0.25));
    const up = unit(add([0, 0, 1], outward, across * 0.5));
    card(sprigs, at, dir, r * (1.5 + random() * 0.5), r * 1.1, up, 0.05);
  }
  // Red flowers round it, where retail's blossoms are: top, both sides above and below, and the foot's sides.
  const flowers = [90, 25, -35, 155, 215].map((d) => (d * Math.PI) / 180);
  for (const a of flowers) {
    const fc = [c[0] + Math.cos(a) * R, c[1] + Math.sin(a) * R, c[2] + r * 1.05];
    const spin = random() * TAU;
    const petalsN = style === 'cosy' ? 6 : 8;
    for (const [ring2, len, lift] of [[0, 1, 0], [0.5, 0.7, 0.006]]) {
      for (let j = 0; j < petalsN; j++) {
        const w = spin + ((j + ring2) / petalsN) * TAU;
        const d = [Math.cos(w), Math.sin(w), 0.15];
        const spine = [add(fc, [0, 0, lift]), add(add(fc, d, outer * 0.17 * len), [0, 0, lift + 0.004])];
        spine.splice(1, 0, add(add(fc, d, outer * 0.09 * len), [0, 0, lift + 0.009]));
        ribbon(petals, spine, (t) => outer * 0.075 * len * Math.sin(Math.PI * Math.min(1, 0.15 + t * 0.9)), { x0: 0, y0: 0, x1: 1, y1: 1 }, [0, 0, 1], 0.12);
      }
    }
    for (let j = 0; j < 5; j++) ball(berries, add(fc, [Math.cos(j * 1.3) * 0.008, Math.sin(j * 1.3) * 0.008, 0.01]), outer * 0.012, 5);
  }
  if (style === 'cosy') {
    // Holly leaves and berries between the flowers, and pine cones.
    for (let k = 0; k < 8; k++) {
      const a = ((k + 0.5) / 8) * TAU + 0.2;
      const at = [c[0] + Math.cos(a) * R, c[1] + Math.sin(a) * R, c[2] + r * 0.95];
      for (const s of [1, -1]) {
        const w = a + s * 0.9;
        card(holly, at, unit([Math.cos(w), Math.sin(w), 0.3]), outer * 0.16, outer * 0.08, [0, 0, 1], 0.02);
      }
      for (let j = 0; j < 3; j++) ball(berries, add(at, [Math.cos(j * 2.1) * 0.012, Math.sin(j * 2.1) * 0.012, 0.012]), outer * 0.02, 6);
    }
    for (const a of [0.6, 2.5, 4.0, 5.3]) {
      const at = [c[0] + Math.cos(a) * (R + r * 0.3), c[1] + Math.sin(a) * (R + r * 0.3), c[2] + r * 0.6];
      const from = cones.position.length;
      lathe(cones, [[0.0004, -0.035], [0.016, -0.025], [0.022, -0.005], [0.018, 0.015], [0.0004, 0.03]].map(([x, y]) => [x * outer / 0.3, y * outer / 0.3]), 8,
        (w) => 1 + 0.12 * Math.sin(w * 6), (rr, w, y) => [w / TAU, y * 8]);
      turn(cones, from, [0, 0, 1], a + Math.PI / 2, [0, 0, 0]);
      moved(cones, from, at);
    }
  } else {
    // Glass baubles nestled round it.
    for (let k = 0; k < 12; k++) {
      const a = ((k + 0.3) / 12) * TAU;
      const at = [c[0] + Math.cos(a) * (R + (k % 2 ? 0.4 : -0.4) * r), c[1] + Math.sin(a) * (R + (k % 2 ? 0.4 : -0.4) * r), c[2] + r * 0.9];
      ball(shine[k % 2], at, outer * (0.035 + 0.01 * (k % 3)), 10);
    }
  }
  bow(ribbonMesh, [c[0], c[1] - R - r * 0.2, c[2] + r * 1.1], [1, 0, 0], [0, 0, 1], outer * 0.32, outer * 0.08);
  const cosy = style === 'cosy';
  parts.push(
    { name: 'Core', look: { color: 'Gen_Fir_Mass.png', tint: [0.8, 1, 0.75, 1], rough: 0.9 }, opaque: true, mesh: core },
    { name: 'Sprigs', look: { color: 'Gen_Fir_Sprig.png', tint: [0.85, 1, 0.8, 1], rough: 0.85, cutoff: 0.4 }, opaque: false, mesh: sprigs },
    { name: 'Petals', look: { color: 'Gen_Poinsettia.png', tint: cosy ? [0.95, 0.85, 0.85, 1] : [1, 1, 1, 1], rough: cosy ? 0.85 : 0.35, cutoff: 0.4 }, opaque: false, mesh: petals },
    { name: 'Berries', look: plain(cosy ? [0.5, 0.02, 0.03, 1] : [0.95, 0.7, 0.15, 1], 0.3, cosy ? 0 : 0.6), opaque: true, mesh: berries },
    { name: 'Bow', look: cosy ? { color: 'Gen_Tartan.png', tint: [1, 1, 1, 1], rough: 0.9 } : plain([0.85, 0.6, 0.2, 1], 0.28, 0.75), opaque: true, mesh: ribbonMesh },
  );
  if (cosy) {
    parts.push(
      { name: 'Holly', look: { color: 'Gen_Holly.png', tint: [1, 1, 1, 1], rough: 0.4, cutoff: 0.45 }, opaque: false, mesh: holly },
      { name: 'Cones', look: { color: 'Gen_Holiday_Plain.png', tint: [0.3, 0.17, 0.08, 1], rough: 0.9 }, opaque: true, mesh: cones },
    );
  } else {
    parts.push(
      { name: 'GlassRed', look: plain([0.6, 0.02, 0.03, 1], 0.08, 1), opaque: true, mesh: shine[0] },
      { name: 'GlassGold', look: plain([1, 0.72, 0.25, 1], 0.1, 1), opaque: true, mesh: shine[1] },
    );
  }
  return parts;
}

// Retail's Pile of Presents (0x02001769): its 24 half-metre boxes, where they stand (east, north, ground),
// turned (degrees) and wrapped in one of five papers.
const PILE = [[-1.158, 0.191, 0, 11.1, 4], [-1.087, -1.098, 0, -68, 2], [-0.867, -1.727, 0, -43.9, 1], [-0.782, 0.877, 0, -160, 0],
  [-0.6, -0.64, 0, -90, 4], [-0.56, 0, 0, -90, 3], [-0.31, -1.35, 0, -90, 3], [0, 0, 0, 180, 0], [0, -0.56, 0, -90, 2],
  [0, 0.56, 0, 0, 4], [0.305, 1.308, 0, -122, 3], [0.319, -1.123, 0, -70, 0], [0.613, 0.702, 0, 22, 2], [0.659, -0.005, 0, 151.1, 1],
  [-0.896, 0.208, 0.51, 0, 1], [-0.75, -0.71, 0.51, 90, 2], [-0.723, -1.281, 0.51, 180, 0], [-0.506, 0.807, 0.51, 26, 0],
  [-0.225, -0.396, 0.51, 7, 4], [-0.15, 0.29, 0.51, -90, 3], [-0.148, -0.991, 0.51, -167.1, 1], [0.35, -0.26, 0.51, -90, 2],
  [0.372, 0.92, 0.51, -8, 0], [-0.35, -0.33, 1.02, -90, 3]];

// Each paper's ribbon: retail's colours, red, green, yellow, green, red.
const RIBBONS = [[0.7, 0.03, 0.04, 1], [0.04, 0.4, 0.1, 1], [0.95, 0.72, 0.1, 1], [0.04, 0.4, 0.1, 1], [0.7, 0.03, 0.04, 1]];

// A wrapped present `s` across, its paper `paper`, two ribbons round it and a bow on top.
function present(papers, ribbons, c, s, yaw, k, lod, style) {
  const p0 = papers[k].position.length;
  box(papers[k], [0, s / 2, 0], [s * 0.995, s * 0.995, s * 0.995]);
  const r0 = ribbons[k].position.length;
  const w = s * 0.17;
  const t = s * 0.012;
  box(ribbons[k], [0, s / 2, 0], [w, s + 2 * t, s + 2 * t]);
  box(ribbons[k], [0, s / 2, 0], [s + 2 * t, s + 2 * t, w]);
  bow(ribbons[k], [0, s + t + s * 0.1, 0], [1, 0, 0], unit([0, 0.45, 1]), s * (style === 'cosy' ? 0.4 : 0.48), w * 0.95);
  for (const [m, from] of [[papers[k], p0], [ribbons[k], r0]]) {
    turn(m, from, [0, 1, 0], (yaw * Math.PI) / 180, [0, 0, 0]);
    moved(m, from, c);
  }
  void lod;
}

export function presents({ style = 'cosy' }, lod) {
  const papers = Array.from({ length: 5 }, newMesh);
  const ribbons = Array.from({ length: 5 }, newMesh);
  for (const [x, y, z, yaw, k] of PILE) present(papers, ribbons, g(x, y, z + 0.005), 0.49, yaw, k, lod, style);
  const cosy = style === 'cosy';
  const parts = [];
  for (let k = 0; k < 5; k++) {
    parts.push({ name: `Paper${k}`, look: { color: `Gen_Paper_${style}_${k}.png`, tint: [1, 1, 1, 1], rough: cosy ? 0.85 : 0.18, metal: cosy ? 0 : 0.12 }, opaque: true, mesh: papers[k] });
    parts.push({ name: `Ribbon${k}`, look: cosy ? { color: 'Gen_Velvet.png', tint: RIBBONS[k], rough: 0.95 } : plain(RIBBONS[k], 0.25, 0.3), opaque: true, mesh: ribbons[k] });
  }
  return parts;
}

// Retail's Holiday Lights (0x02000E8D, a ball 0.14 m round) and the strand's balls (0x01003F59, 0.043 m).
export function orb({ style = 'cosy', r = 0.14 }, lod) {
  const glass = newMesh();
  const cap = newMesh();
  bauble(glass, cap, [0, -r * 0.08, 0], r * 0.9, lod, style === 'cosy' ? 0 : 12);
  return [
    { name: 'Glass', look: style === 'cosy' ? plain([0.1, 0.2, 0.75, 1], 0.4, 0.3) : plain([0.25, 0.45, 1, 1], 0.05, 1), opaque: true, mesh: glass },
    { name: 'Cap', look: plain([0.9, 0.68, 0.3, 1], 0.3, 1), opaque: true, mesh: cap },
  ];
}

// Retail's strand of Holiday Lights (0x0200165F): five balls 2 m apart along 8 m, and twelve lights
// hung between them on two dips of the wire.
const STRAND_BALLS = [-4, -2, 0, 2, 4];
const STRAND_LIGHTS = [[-1, -0.65], [1, -0.65], [-3, -0.65], [3, -0.65], [-0.5, -0.4], [-1.5, -0.4], [0.5, -0.4], [1.5, -0.4], [-3.5, -0.4], [-2.5, -0.4], [2.5, -0.4], [3.5, -0.4]];
export function strand({ style = 'cosy' }, lod) {
  const glass = newMesh();
  const cap = newMesh();
  const wire = newMesh();
  const bulbs = newMesh();
  for (const x of STRAND_BALLS) bauble(glass, cap, g(x, 0, -0.06), 0.043, lod, style === 'cosy' ? 0 : 10);
  // The wire hangs between the balls, through the lights.
  const pts = [];
  for (let k = 0; k <= 160; k++) {
    const x = -4 + (8 * k) / 160;
    const t = ((x + 4) % 2) / 2;
    pts.push(g(x, 0.01, -0.68 * Math.sin(Math.PI * t) ** 1.2 + 0.02));
  }
  sweep(wire, pts, () => 0.006, 4);
  for (const [x, z] of STRAND_LIGHTS) {
    const at = g(x, 0, z - 0.02);
    lathe(bulbs, [[0.0004, -0.03], [0.012, -0.022], [0.016, -0.005], [0.01, 0.01], [0.0004, 0.012]], 8, () => 1, (rr, a, y) => [a / TAU, y]);
    moved(bulbs, bulbs.position.length - 5 * 9 * 3, at);
  }
  const cosy = style === 'cosy';
  return [
    { name: 'Glass', look: cosy ? plain([0.1, 0.2, 0.75, 1], 0.4, 0.3) : plain([0.25, 0.45, 1, 1], 0.05, 1), opaque: true, mesh: glass },
    { name: 'Cap', look: plain([0.9, 0.68, 0.3, 1], 0.3, 1), opaque: true, mesh: cap },
    { name: 'Wire', look: plain(cosy ? [0.08, 0.2, 0.06, 1] : [0.6, 0.6, 0.62, 1], 0.5, cosy ? 0 : 0.8), opaque: true, mesh: wire },
    { name: 'Bulbs', look: plain(cosy ? [1, 0.8, 0.5, 1] : [1, 0.97, 0.9, 1], 0.15, 0.1), opaque: true, mesh: bulbs },
  ];
}

const mixc = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);

// The pictures, all painted here.
export const PICTURES = {
  'Gen_Holiday_Plain.png': () => {
    const noise = noiseOf(701);
    return png((u, v) => {
      const s = 0.93 + 0.07 * noise(u * 3, v * 3);
      return [s, s, s, 1];
    }, 0.15);
  },
  // A sprig: a twig up its middle and needles off both sides, shorter toward its tip.
  'Gen_Fir_Sprig.png': () => {
    const noise = noiseOf(709);
    return png((u, v) => {
      const s = 1 - v;
      const d = u - 0.5;
      // Needles in pairs off the twig, angled toward the tip: each a stroke from the twig out.
      const half = 0.47 * (1 - s ** 3) + 0.03;
      const twig = Math.abs(d) < 0.02 * (1 - 0.6 * s);
      const k = s * 22 - Math.abs(d) * 16;
      const stroke = Math.abs(((k % 1) + 1) % 1 - 0.5) < 0.22;
      const reach = half * (0.8 + 0.35 * Math.abs(Math.sin(k * 2.3 + noise(u * 3, v * 3) * 4)));
      const needle = Math.abs(d) < reach && stroke;
      const t = Math.abs(d) / half;
      const green = mixc([0.06, 0.2, 0.1], [0.2, 0.46, 0.24], t * (0.65 + 0.55 * noise(u * 8, v * 8)));
      if (twig) return [0.26, 0.16, 0.08, 1];
      return [...green, needle ? 1 : 0];
    }, 0.25);
  },
  'Gen_Fir_Mass.png': () => {
    const noise = noiseOf(719);
    return png((u, v) => {
      const streak = 0.5 + 0.5 * Math.sin(u * TAU * 60 + noise(u * 2, v * 2) * 8) * Math.sin(v * TAU * 40);
      const c = mixc([0.05, 0.13, 0.06], [0.14, 0.3, 0.13], streak * (0.6 + 0.6 * noise(u * 6, v * 6)));
      return [...c, 1];
    }, 0.3);
  },
  // A holly leaf: wavy spiked edge, glossy dark green, a pale midrib.
  'Gen_Holly.png': () => {
    const noise = noiseOf(733);
    return png((u, v) => {
      const s = 1 - v;
      const d = Math.abs(u - 0.5);
      const body = 0.42 * Math.sin(Math.PI * Math.min(1, s * 1.05)) ** 0.8;
      const spikes = 0.06 * Math.abs(Math.sin(s * Math.PI * 4.5));
      const rib = d < 0.012;
      const c = rib ? [0.55, 0.6, 0.3] : mixc([0.02, 0.16, 0.05], [0.06, 0.3, 0.1], d / 0.42 * (0.7 + 0.4 * noise(u * 6, v * 6)));
      return [...c, d < body - 0.04 + spikes ? 1 : 0];
    }, 0.15);
  },
  'Gen_Poinsettia.png': petal([0.62, 0.02, 0.04], [1, 0.08, 0.08], 739),
  'Gen_Felt.png': () => {
    const noise = noiseOf(743);
    return png((u, v) => {
      const f = 0.86 + 0.14 * noise(u * 24, v * 24) * noise(u * 7 + 0.3, v * 7);
      return [f, f, f, 1];
    }, 0.5);
  },
  'Gen_Velvet.png': () => {
    const noise = noiseOf(751);
    return png((u, v) => {
      const f = 0.82 + 0.18 * noise(u * 3, v * 12);
      return [f, f, f, 1];
    }, 0.3);
  },
  // Knitted wool: rows of V stitches.
  'Gen_Wool.png': () => {
    const noise = noiseOf(757);
    return png((u, v) => {
      const cu = (u * 24) % 1;
      const cv = (v * 32 + Math.abs(cu - 0.5) * 0.9) % 1;
      const stitch = 0.6 + 0.4 * Math.sin(Math.PI * cv) * Math.sin(Math.PI * cu) ** 0.5;
      const f = stitch * (0.85 + 0.25 * noise(u * 6, v * 6));
      return [f, f, f, 1];
    }, 0.35);
  },
  // A red and green tartan with thin cream lines.
  'Gen_Tartan.png': () => png((u, v) => {
    const band = (x) => ((x * 8) % 1 < 0.5 ? 1 : 0);
    const thin = (x) => ((x * 8 + 0.25) % 1 < 0.06 ? 1 : 0);
    const red = [0.62, 0.05, 0.05];
    const green = [0.05, 0.25, 0.1];
    const a = band(u);
    const b = band(v);
    const weave = ((Math.floor(u * 512) + Math.floor(v * 512)) % 4) < 2 ? a : b;
    let c = mixc(green, red, (a + b) / 2 * 0.6 + weave * 0.4);
    if (thin(u) || thin(v)) c = mixc(c, [0.9, 0.85, 0.7], 0.6);
    return [...c, 1];
  }, 0.2),
  // Tinsel: fine metallic strands running out from the strip's middle to uneven lengths, gaps between.
  'Gen_Tinsel.png': () => {
    const noise = noiseOf(761);
    return png((u, v) => {
      const row = Math.floor(v * 96);
      const reach = 0.28 + 0.22 * ((Math.sin(row * 12.9898) * 43758.5453) % 1 + 1) % 1;
      const strand = ((v * 96) % 1) < 0.55;
      const shine = 0.55 + 0.45 * Math.abs(Math.sin(u * TAU * 3 + row * 1.7 + noise(u, v) * 4));
      return [shine, shine, shine, strand && Math.abs(u - 0.5) < reach ? 1 : 0];
    }, 0.3);
  },
};

// The presents' papers, retail's five drawn anew in each look, each keeping its ribbon's colour:
// cosy ones printed on soft paper (kraft with stars, tartan, green with dots, candy stripes,
// mustard with sprigs); crisp ones bright, glossy and sharp-edged, retail's own stripes.
const CREAM = [0.92, 0.87, 0.74];
const RED = [0.72, 0.04, 0.04];
const GREEN = [0.05, 0.4, 0.12];
const GOLD = [0.92, 0.68, 0.08];
const tartan = (u, v, a, b) => {
  const band = (x) => ((x * 6) % 1 < 0.5 ? 1 : 0);
  const thin = (x) => ((x * 6 + 0.25) % 1 < 0.05 ? 1 : 0);
  let c = mixc(b, a, (band(u) + band(v)) / 2);
  if (thin(u) || thin(v)) c = mixc(c, CREAM, 0.7);
  return c;
};
const COSY = [
  (u, v) => {
    const cu = (u * 7) % 1;
    const cv = (v * 7 + (Math.floor(u * 7) % 2) * 0.5) % 1;
    const a = Math.atan2(cv - 0.5, cu - 0.5);
    const r = Math.hypot(cu - 0.5, cv - 0.5);
    const starred = r < 0.16 * (0.62 + 0.38 * Math.cos(a * 5));
    return starred ? CREAM : [0.55, 0.38, 0.22];
  },
  (u, v) => tartan(u, v, RED, [0.35, 0.02, 0.03]),
  (u, v) => (Math.hypot(((u * 9) % 1) - 0.5, ((v * 9 + (Math.floor(u * 9) % 2) * 0.5) % 1) - 0.5) < 0.16 ? CREAM : [0.06, 0.3, 0.12]),
  (u, v) => (((u + v) * 6) % 1 < 0.38 ? RED : CREAM),
  (u, v) => {
    const cu = (u * 6) % 1;
    const cv = (v * 6) % 1;
    const sprig = Math.abs(cu - 0.5) < 0.03 && cv > 0.2 && cv < 0.8 || Math.abs(Math.abs(cu - 0.5) - (cv - 0.25) * 0.5) < 0.035 && cv > 0.3 && cv < 0.75;
    return sprig ? GREEN : [0.85, 0.62, 0.15];
  },
];
const CRISP = [
  (u, v) => (((u + v) * 5) % 1 < 0.5 ? GREEN : [0.97, 0.97, 0.95]),
  (u, v) => (((u + v) * 5) % 1 < 0.5 ? RED : [0.97, 0.97, 0.95]),
  (u, v) => (((u + v) * 5) % 1 < 0.5 ? RED : GREEN),
  (u, v) => (Math.abs(((u * 12) % 1) - 0.5) + Math.abs(((v * 12) % 1) - 0.5) < 0.45 ? RED : [0.6, 0.02, 0.03]),
  (u, v) => (((u + v) * 5) % 1 < 0.5 ? GOLD : GREEN),
];
COSY.forEach((paint, k) => {
  PICTURES[`Gen_Paper_cosy_${k}.png`] = () => {
    const noise = noiseOf(800 + k);
    return png((u, v) => [...paint(u, v).map((x) => x * (0.9 + 0.1 * noise(u * 30, v * 30))), 1], 0.35);
  };
});
CRISP.forEach((paint, k) => {
  PICTURES[`Gen_Paper_crisp_${k}.png`] = () => png((u, v) => [...paint(u, v), 1], 0.05);
});
