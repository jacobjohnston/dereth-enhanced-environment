// Shapes EZ-Tree cannot grow, and the pictures they are drawn with, all made from code. Each maker
// takes a size, a level of detail and a random source, and returns parts: { name, look, opaque, mesh }.
import zlib from 'node:zlib';

const TAU = Math.PI * 2;
const add = (a, b, s = 1) => [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const unit = (a) => {
  const l = Math.hypot(...a) || 1;
  return [a[0] / l, a[1] / l, a[2] / l];
};

export function seeded(seed) {
  let rng = seed >>> 0 || 1;
  return () => {
    rng ^= rng << 13;
    rng ^= rng >>> 17;
    rng ^= rng << 5;
    rng >>>= 0;
    return rng / 2 ** 32;
  };
}

const newMesh = () => ({ position: [], normal: [], uv: [], index: [] });

// A tube through `points`, its radius `radius(t)`, its picture running on along it. `rib` and `ribs`
// flute its sides; `facet` gives each side a flat face.
function sweep(mesh, points, radius, sides, { rib = 0, ribs = 0, wraps = 1, perMeter = 1 / 3.4, facet = false, u0 = 0, v0 = 0 } = {}) {
  const n = points.length;
  const tangent = (k) => unit(add(points[Math.min(k + 1, n - 1)], points[Math.max(k - 1, 0)], -1));
  let t0 = tangent(0);
  let e = unit(cross(t0, Math.abs(t0[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0]));
  const rings = [];
  let v = v0;
  for (let k = 0; k < n; k++) {
    const t = tangent(k);
    e = unit(add(e, t, -dot(e, t)));
    const f = cross(t, e);
    if (k > 0) v += Math.hypot(...add(points[k], points[k - 1], -1)) * perMeter;
    const r = radius(k / (n - 1));
    const ring = [];
    for (let j = 0; j <= sides; j++) {
      const a = (j / sides) * TAU;
      const d = [0, 1, 2].map((c) => Math.cos(a) * e[c] + Math.sin(a) * f[c]);
      ring.push({ p: add(points[k], d, r * (1 + rib * Math.cos(ribs * a))), n: d, u: u0 + (j / sides) * wraps, v });
    }
    rings.push(ring);
    t0 = t;
  }
  for (let k = 0; k + 1 < n; k++) {
    for (let j = 0; j < sides; j++) {
      const cell = [rings[k][j], rings[k + 1][j], rings[k][j + 1], rings[k + 1][j + 1]];
      if (facet) {
        const fn = unit(cross(add(cell[2].p, cell[0].p, -1), add(cell[1].p, cell[0].p, -1)));
        const base = mesh.position.length / 3;
        for (const c of cell) {
          mesh.position.push(...c.p);
          mesh.normal.push(...fn);
          mesh.uv.push(c.u, c.v);
        }
        mesh.index.push(base, base + 2, base + 1, base + 2, base + 3, base + 1);
      }
    }
  }
  if (facet) return;
  const base = mesh.position.length / 3;
  for (const ring of rings) {
    for (const c of ring) {
      mesh.position.push(...c.p);
      mesh.normal.push(...c.n);
      mesh.uv.push(c.u, c.v);
    }
  }
  const row = sides + 1;
  for (let k = 0; k + 1 < n; k++) {
    for (let j = 0; j < sides; j++) {
      const p = base + k * row + j;
      mesh.index.push(p, p + 1, p + row, p + 1, p + row + 1, p + row);
    }
  }
}

// A surface turned about the height axis: `profile` is [radius, height] pairs, `wobble(a)` scales the
// radius round it, and `uv(r, a, y)` places the picture.
function lathe(mesh, profile, sides, wobble, uv) {
  const base = mesh.position.length / 3;
  const n = profile.length;
  for (let k = 0; k < n; k++) {
    const [r, y] = profile[k];
    const before = profile[Math.max(k - 1, 0)];
    const after = profile[Math.min(k + 1, n - 1)];
    const nr = after[1] - before[1];
    const ny = before[0] - after[0];
    const l = Math.hypot(nr, ny) || 1;
    for (let j = 0; j <= sides; j++) {
      const a = (j / sides) * TAU;
      const rr = r * wobble(a);
      mesh.position.push(Math.cos(a) * rr, y, Math.sin(a) * rr);
      mesh.normal.push((Math.cos(a) * nr) / l, ny / l, (Math.sin(a) * nr) / l);
      mesh.uv.push(...uv(rr, a, y));
    }
  }
  const row = sides + 1;
  for (let k = 0; k + 1 < n; k++) {
    for (let j = 0; j < sides; j++) {
      const p = base + k * row + j;
      mesh.index.push(p, p + row, p + 1, p + 1, p + row, p + row + 1);
    }
  }
}

// A leaf or petal along `spine`, its stalk end first, `width(t)` across and folded a little along
// its middle, drawn with the picture's `region` foot to tip. `up` is the way its face looks.
function ribbon(mesh, spine, width, region, up, fold = 0.12) {
  const n = spine.length;
  const base = mesh.position.length / 3;
  for (let k = 0; k < n; k++) {
    const t = k / (n - 1);
    const along = unit(add(spine[Math.min(k + 1, n - 1)], spine[Math.max(k - 1, 0)], -1));
    const side = unit(cross(along, up));
    const face = unit(cross(side, along));
    const w = width(t);
    const v = region.y1 + (region.y0 - region.y1) * t;
    for (const s of [-1, 0, 1]) {
      const p = add(add(spine[k], side, s * w * 0.5), face, s === 0 ? -w * fold : 0);
      mesh.position.push(...p);
      mesh.normal.push(...unit(add(face, side, s * 0.35)));
      mesh.uv.push(region.x0 + ((s + 1) / 2) * (region.x1 - region.x0), v);
    }
  }
  for (let k = 0; k + 1 < n; k++) {
    for (const j of [0, 1]) {
      const p = base + k * 3 + j;
      mesh.index.push(p, p + 1, p + 3, p + 1, p + 4, p + 3);
    }
  }
}

// A pair of leaf cards at `at`, crossed and tilted so they face the sky.
export function cards(mesh, at, size, random) {
  const yaw = random() * Math.PI * 2;
  for (const q of [0, Math.PI / 2]) {
    const tilt = 0.25 + random() * 0.85;
    const a = yaw + q;
    const w = [Math.cos(a), 0, Math.sin(a)];
    const h = [Math.sin(a) * Math.cos(tilt), Math.sin(tilt), -Math.cos(a) * Math.cos(tilt)];
    const n = unit(add(cross(w, h), [0, 1, 0], 0.5));
    const base = mesh.position.length / 3;
    for (const [u, v] of [[0, 1], [1, 1], [1, 0], [0, 0]]) {
      mesh.position.push(...add(add(at, w, (u - 0.5) * size), h, (0.5 - v) * size));
      mesh.normal.push(...n);
      mesh.uv.push(u, v);
    }
    mesh.index.push(base, base + 1, base + 2, base, base + 2, base + 3);
  }
}

// A crossed pair of leaf cards at `at`, each tilted between `lo` and `hi` radians from level: near 0
// they lie flat, below 0 they hang from `at` toward the ground.
function tilted(mesh, at, size, random, lo, hi, single = false) {
  const yaw = random() * Math.PI * 2;
  for (const q of single ? [0] : [0, Math.PI / 2]) {
    const tilt = lo + random() * (hi - lo);
    const a = yaw + q;
    const w = [Math.cos(a), 0, Math.sin(a)];
    const h = [Math.sin(a) * Math.cos(tilt), Math.sin(tilt), -Math.cos(a) * Math.cos(tilt)];
    const n = unit(add(cross(w, h), [0, 1, 0], 0.5));
    // A hanging card hangs from its top edge; a flat one lies about its middle.
    const from = tilt < 0 ? add(at, h, size * 0.5) : at;
    const base = mesh.position.length / 3;
    for (const [u, v] of [[0, 1], [1, 1], [1, 0], [0, 0]]) {
      mesh.position.push(...add(add(from, w, (u - 0.5) * size), h, (0.5 - v) * size));
      mesh.normal.push(...n);
      mesh.uv.push(u, v);
    }
    mesh.index.push(base, base + 1, base + 2, base, base + 2, base + 3);
  }
}

const atlas = (x, y, w, h) => ({ x0: x / 2048, y0: y / 2048, x1: (x + w) / 2048, y1: (y + h) / 2048 });
const FERN = atlas(30, 930, 561, 1091);
const LONG = atlas(107, 95, 268, 785);
const WHOLE = { x0: 0, y0: 0, x1: 1, y1: 1 };

// How rough each kind of plant's skin is: wax on lily pads and holly, a satin on petals, dry reeds
// near dull. None below 0.42, under which Pyreal mirrors a room in it as in ice.
const GLOSS = { wax: 0.45, broad: 0.48, satin: 0.58, fern: 0.74, stem: 0.55, grass: 0.66, dry: 0.82 };
const leaves = (tint) => ({ color: 'Plant_Leaves.png', tint, cutoff: 0.25 });
const generated = (color, tint, extra = {}) => ({ color, tint, normal: 'Gen_Grit_Normal.png', ...extra });
const BARK = { color: 'Conifer_Bark.png', normal: 'Conifer_Bark_Normal.png', tint: [0.3, 0.25, 0.2, 1] };

// A leaf or frond arching out from `from` toward `a`, rising at `rise` and falling away by `droop`.
function arch(from, a, long, rise, droop, rows) {
  const out = [];
  for (let k = 0; k <= rows; k++) {
    const t = k / rows;
    out.push([
      from[0] + Math.cos(a) * long * t * (1 - 0.15 * t * droop),
      from[1] + long * (rise * t - droop * t * t),
      from[2] + Math.sin(a) * long * t * (1 - 0.15 * t * droop),
    ]);
  }
  return out;
}

export function palm({ across, tall, trunk, fronds = 15, lean = 0.1, bark = [1, 1, 1, 1], fan = false, leaf = [0.62, 0.8, 0.4, 1], pruned = false }, lod, random) {
  const wood = newMesh();
  const crown = newMesh();
  const a0 = random() * TAU;
  const top = tall - across * 0.16;
  const points = [];
  const rings = Math.max(3, Math.round(9 * lod.seg));
  for (let k = 0; k <= rings; k++) {
    const t = k / rings;
    const off = across * lean * t * t;
    points.push([Math.cos(a0) * off, -0.8 + (top + 0.8) * t, Math.sin(a0) * off]);
  }
  sweep(wood, points, (t) => trunk * (0.62 + 0.38 * (1 - t) + 0.7 * (1 - t) ** 8), Math.max(5, Math.round(12 * lod.seg)), { wraps: 2, perMeter: 0.5 });
  foot(wood, trunk, lod.seg, a0);
  const head = points[points.length - 1];
  const count = Math.max(4, Math.round(fronds * lod.keep));
  const rows = Math.max(3, Math.round(9 * lod.seg));
  for (let i = 0; i < count; i++) {
    const a = ((i + random() * 0.6) / count) * TAU;
    const long = (across / 2) * (0.92 + random() * 0.14);
    const rise = 0.15 + ((i * 7) % count) / count * 0.75;
    if (fan) {
      ribbon(crown, arch(head, a, long, 0.1 + rise * 0.3, 0.45, rows), () => long * 0.44 * lod.grow ** 0.5, LONG, [0, 1, 0]);
    } else {
      ribbon(crown, arch(head, a, long, rise, 0.9, rows), (t) => long * 0.5 * lod.grow ** 0.5 * (0.8 + 0.2 * t), FERN, [0, 1, 0]);
    }
  }
  return [
    { name: 'Trunk', look: generated(pruned ? 'Gen_PalmPruned.png' : 'Gen_PalmBark.png', bark), opaque: true, mesh: wood },
    { name: 'Fronds', look: leaves(leaf), mesh: crown },
  ];
}

export function jungle({ across, tall, blades = 11, wide = 0.42, stem = 0.28, rise: lift = 0.28, droop = 0.62, leaf = [0.3, 0.62, 0.24, 1] }, lod, random) {
  const wood = newMesh();
  const crown = newMesh();
  const head = [(random() - 0.5) * stem, tall * lift, (random() - 0.5) * stem];
  sweep(wood, [[0, -0.6, 0], [head[0] * 0.3, tall * 0.1, head[2] * 0.3], head], (t) => stem * (1.5 - t), Math.max(4, Math.round(8 * lod.seg)));
  foot(wood, stem, lod.seg, 1);
  const count = Math.max(3, Math.round(blades * lod.keep));
  const rows = Math.max(3, Math.round(8 * lod.seg));
  for (let i = 0; i < count; i++) {
    const a = ((i + random() * 0.7) / count) * TAU;
    const long = (across / 2) * (0.85 + random() * 0.2);
    // A parabola through the plant's height that falls to `droop` of the head's height at its tip.
    const high = (tall - head[1]) * (0.5 + random() * 0.3);
    const end = -head[1] * droop * (0.6 + random() * 0.4);
    const r = ((2 * high) / long) * (1 + Math.sqrt(1 - end / high));
    const d = r - end / long;
    const spine = Array.from({ length: rows + 1 }, (_, k) => {
      const t = k / rows;
      return [head[0] + Math.cos(a) * long * t, head[1] + long * (r * t - d * t * t), head[2] + Math.sin(a) * long * t];
    });
    ribbon(crown, spine, () => long * wide * 1.4 * lod.grow ** 0.5, WHOLE, [0, 1, 0]);
  }
  return [
    { name: 'Stem', look: BARK, opaque: true, mesh: wood },
    { name: 'Leaves', look: { color: 'Gen_Mottled.png', tint: leaf, cutoff: 0.4 }, mesh: crown },
  ];
}

// A squat, tapering trunk ringed with the scales of old leaf bases, under a crown of arching fronds
// that fall nearly to the ground.
export function cycad({ across, tall, trunk, crest, bark = [0.4, 0.15, 0.08, 1], leaf = [0.7, 0.95, 0.45, 1], fronds = 11 }, lod, random) {
  const wood = newMesh();
  const crown = newMesh();
  const seed = random() * TAU;
  // Each scale ring flares out at its foot and tucks in under the next; the crest rounds over the top.
  const bands = Math.max(3, Math.round(9 * lod.seg));
  const girth = (y) => trunk * (1 - 0.3 * Math.max(0, y) / crest + 0.08 * Math.sin((Math.max(0, y) / crest) * Math.PI));
  const profile = [[0.01, -0.5], [trunk * 1.05, -0.45]];
  for (let k = 0; k < bands; k++) {
    const y0 = (crest * k) / bands;
    const y1 = (crest * (k + 1)) / bands;
    profile.push([girth(y0) * (lod.seg > 0.5 ? 1.08 : 1), y0], [girth(y1) * 0.94, y1 - (y1 - y0) * 0.12]);
  }
  const head = tall * 0.8;
  profile.push([girth(crest) * 0.7, crest + (head - crest) * 0.5], [0.01, head]);
  const lobes = (a) => 1 + 0.05 * Math.cos(4 * a + seed) + 0.03 * Math.cos(7 * a + seed * 2);
  lathe(wood, profile, Math.max(6, Math.round(14 * lod.seg)), lobes, (r, a, y) => [(a / TAU) * 3, y * 0.9]);
  const count = Math.max(4, Math.round(fronds * lod.keep));
  const rows = Math.max(3, Math.round(9 * lod.seg));
  for (let i = 0; i < count; i++) {
    const a = ((i + random() * 0.6) / count) * TAU;
    // Older fronds arch out and fall to the ground's edge; the young ones stand higher and shorter.
    const young = ((i * 5) % count) / count;
    const droop = 1.2 - young * 0.4;
    const long = ((across / 2) * (0.88 + random() * 0.14) * (1 - young * 0.25)) / (1 - 0.15 * droop);
    const rise = droop - (head - tall * 0.3 * (1 + young)) / long;
    const from = [Math.cos(a) * trunk * 0.15, head - 0.05, Math.sin(a) * trunk * 0.15];
    ribbon(crown, arch(from, a, long, rise, droop, rows), (t) => long * 0.42 * lod.grow ** 0.5 * (0.75 + 0.25 * Math.sin(Math.PI * t)), FERN, [0, 1, 0]);
  }
  return [
    { name: 'Trunk', look: generated('Gen_PalmBark.png', bark), opaque: true, mesh: wood },
    { name: 'Fronds', look: leaves(leaf), mesh: crown },
  ];
}

export function mushroom({ across, tall, stem, depth, cap, flesh }, lod) {
  const stalk = newMesh();
  const top = newMesh();
  const under = newMesh();
  const R = across / 2;
  const rim = tall - depth * 0.72;
  const sides = Math.max(8, Math.round(28 * lod.seg));
  const rows = Math.max(3, Math.round(9 * lod.seg));
  const wobble = (a) => 1 + 0.05 * Math.sin(3 * a + 1) + 0.055 * Math.abs(Math.sin(4 * a + 2));
  const points = [];
  for (let k = 0; k <= 5; k++) points.push([0, -0.8 + (rim + depth * 0.3 + 0.8) * (k / 5), 0]);
  sweep(stalk, points, (t) => stem * (0.82 + 0.75 * (1 - t) ** 4), Math.max(6, Math.round(14 * lod.seg)), { wraps: 2, perMeter: 0.25 });
  const profile = [[R * 0.9, rim - depth * 0.1]];
  for (let k = 0; k <= rows; k++) {
    const a = (k / rows) * (Math.PI / 2);
    profile.push([R * Math.cos(a) ** 0.6, rim + depth * 0.72 * Math.sin(a) ** 1.1]);
  }
  profile[profile.length - 1][0] = 0.001;
  const planar = (r, a) => [0.5 + (0.48 * (r / R) * Math.cos(a)), 0.5 + (0.48 * (r / R) * Math.sin(a))];
  lathe(top, profile, sides, wobble, planar);
  lathe(under, [[stem * 0.7, rim + depth * 0.32], [R * 0.5, rim + depth * 0.12], [R * 0.9, rim - depth * 0.1]], sides, wobble, planar);
  return [
    { name: 'Stem', look: generated('Gen_Stem.png', flesh), opaque: true, mesh: stalk },
    { name: 'Cap', look: generated('Gen_Cap.png', cap), opaque: true, mesh: top },
    { name: 'Gills', look: generated('Gen_Gills.png', flesh), opaque: true, mesh: under },
  ];
}

export function cactus({ across, tall, radius, arms }, lod, random) {
  const skin = newMesh();
  const sides = Math.max(6, Math.round(24 * lod.seg));
  const options = { rib: lod.seg > 0.5 ? 0.075 : 0, ribs: 10, wraps: 5, perMeter: 0.5 };
  const round = (r) => (t) => r * Math.min(1, Math.sqrt(Math.max(0.02, (1 - t) / 0.12)));
  const rows = Math.max(4, Math.round(10 * lod.seg));
  const body = [];
  for (let k = 0; k <= rows; k++) body.push([0, -0.8 + (tall + 0.8) * (k / rows), 0]);
  sweep(skin, body, round(radius), sides, options);
  const a0 = random() * TAU;
  const armPaths = [];
  for (let k = 0; k < arms; k++) {
    const a = a0 + (k / arms) * TAU;
    const y = tall * (0.38 + 0.14 * k);
    const out = across / 2 - radius * 0.7;
    const up = tall * (0.3 - 0.04 * k);
    const at = (r, h) => [Math.cos(a) * r, h, Math.sin(a) * r];
    const path = [at(0, y), at(out * 0.45, y + 0.02), at(out * 0.8, y + radius * 0.25), at(out, y + radius * 0.9), at(out, y + up * 0.55), at(out, y + up * 0.85), at(out, y + up)];
    sweep(skin, path, round(radius * 0.62), Math.max(6, Math.round(16 * lod.seg)), options);
    armPaths.push([path, radius * 0.62]);
  }
  const thorns = newMesh();
  if (lod.seg > 0.5) {
    const every = lod.seg > 0.9 ? 0.3 : 0.62;
    const ribsOn = lod.seg > 0.9 ? 10 : 5;
    spinesOn(thorns, body, radius, every, ribsOn, random);
    for (const [path, r] of armPaths) spinesOn(thorns, path, r, every, ribsOn, random);
  }
  return [
    { name: 'Skin', look: generated('Gen_Cactus.png', [1, 1, 1, 1]), opaque: true, mesh: skin },
    { name: 'Spines', look: generated('Gen_Stem.png', [0.86, 0.8, 0.48, 1]), opaque: true, mesh: thorns },
  ];
}

// Short sharp spines along the ribs of the tube through `path`, every `every` meters.
function spinesOn(mesh, path, radius, every, ribs, random) {
  for (let k = 0; k + 1 < path.length; k++) {
    const d = add(path[k + 1], path[k], -1);
    const long = Math.hypot(...d);
    const t = unit(d);
    const e = unit(cross(t, Math.abs(t[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0]));
    const f = cross(t, e);
    const count = Math.max(1, Math.floor(long / every));
    for (let n = 0; n < count; n++) {
      const at = add(path[k], t, ((n + 0.5) * long) / count);
      if (at[1] < 0) continue;
      for (let r = 0; r < ribs; r++) {
        const a = ((r + (n % 2) * 0.5) / ribs) * TAU;
        const out = [0, 1, 2].map((c) => Math.cos(a) * e[c] + Math.sin(a) * f[c]);
        const from = add(at, out, radius * 1.03);
        const point = unit(add(add(out, t, 0.35), [random() - 0.5, random() - 0.5, random() - 0.5], 0.25));
        sweep(mesh, [from, add(from, point, Math.max(0.1, radius * 0.34))], (q) => Math.max(0.012, radius * 0.035) * (1 - q) + 0.001, 3);
      }
    }
  }
}

export function reed({ across, tall, blades = 5 }, lod, random) {
  const crown = newMesh();
  const count = Math.max(2, Math.round(blades * Math.max(lod.keep, 0.5)));
  const rows = Math.max(3, Math.round(8 * lod.seg));
  for (let i = 0; i < count; i++) {
    const a = ((i + random() * 0.5) / count) * TAU;
    const long = (across / 2) * (0.7 + random() * 0.35);
    const high = tall * (0.75 + random() * 0.25);
    const spine = [];
    for (let k = 0; k <= rows; k++) {
      const t = k / rows;
      spine.push([Math.cos(a) * long * t * t, -0.4 + (high + 0.4) * (t - 0.06 * t * t), Math.sin(a) * long * t * t]);
    }
    ribbon(crown, spine, () => across * 0.16 * lod.grow ** 0.5, LONG, [Math.cos(a), 0.1, Math.sin(a)]);
  }
  return [{ name: 'Leaves', look: leaves([0.42, 0.68, 0.36, 1]), mesh: crown }];
}

export function flower({ across, tall, picture }, lod, random) {
  const wood = newMesh();
  const crown = newMesh();
  const a0 = random() * TAU;
  const head = [Math.cos(a0) * across * 0.1, tall * 0.84, Math.sin(a0) * across * 0.1];
  const points = [];
  const rows = Math.max(3, Math.round(8 * lod.seg));
  for (let k = 0; k <= rows; k++) {
    const t = k / rows;
    points.push([head[0] * t * t, -0.5 + (head[1] + 0.5) * t, head[2] * t * t]);
  }
  sweep(wood, points, (t) => across * 0.032 * (1.5 - t * 0.7), Math.max(4, Math.round(7 * lod.seg)), { wraps: 1 });
  const petalsMesh = newMesh();
  const count = lod.seg > 0.5 ? 8 : 5;
  for (let i = 0; i < count; i++) {
    const a = (i / count) * TAU;
    const long = across / 2;
    ribbon(petalsMesh, arch(head, a, long, 0.62, 0.32, Math.max(3, rows - 2)), () => long * 0.5, WHOLE, [0, 1, 0], 0.1);
  }
  for (let i = 0; i < 2; i++) {
    const a = a0 + Math.PI * i + 1;
    ribbon(crown, arch(points[Math.round(rows * 0.3)], a, across * 0.45, 1.1, 0.85, rows), () => across * 0.13, LONG, [0, 1, 0]);
  }
  const heart = newMesh();
  const hr = across * 0.07;
  lathe(heart, [[hr, -hr * 0.4], [hr * 0.8, hr * 0.5], [0.01, hr]], 8, () => 1, (r, a, y) => [a / TAU, y]);
  for (let i = 0; i < heart.position.length; i += 3) {
    heart.position[i] += head[0];
    heart.position[i + 1] += head[1];
    heart.position[i + 2] += head[2];
  }
  return [
    { name: 'Heart', look: generated('Gen_Stem.png', [1, 0.8, 0.16, 1]), opaque: true, mesh: heart },
    { name: 'Stalk', look: generated('Gen_Stem.png', [0.2, 0.5, 0.16, 1]), opaque: true, mesh: wood },
    { name: 'Petals', look: { color: picture, tint: [1, 1, 1, 1], cutoff: 0.4 }, mesh: petalsMesh },
    { name: 'Leaves', look: leaves([0.4, 0.66, 0.34, 1]), mesh: crown },
  ];
}

// A tree of faceted ice: a leaning spike on a broken foot, with prongs and a few icicles.
export function crystal({ across, tall, prongs = 4 }, lod, random) {
  const ice = newMesh();
  const look = generated('Gen_Ice.png', [0.3, 0.62, 1, 1], { rough: 0.18 });
  const sides = lod.seg > 0.5 ? 6 : 4;
  const a0 = random() * TAU;
  const lean = across * 0.26;
  const main = [];
  for (let k = 0; k <= 4; k++) {
    const t = k / 4;
    main.push([Math.cos(a0) * lean * t + (k % 2 ? 0.15 : -0.1), -0.6 + (tall + 0.6) * t, Math.sin(a0) * lean * t]);
  }
  const girth = Math.max(across * 0.1, tall * 0.045);
  sweep(ice, main, (t) => girth * (1.15 - t) ** 1.2 + 0.01, sides, { facet: true, perMeter: 0.14 });
  for (let k = 0; k < prongs; k++) {
    const a = a0 + (k / prongs) * TAU + random();
    const from = main[1 + (k % 2)];
    const long = (across / 2) * (0.75 + random() * 0.3);
    const rise = tall * (0.16 + random() * 0.28);
    const end = [from[0] + Math.cos(a) * long, from[1] + rise, from[2] + Math.sin(a) * long];
    const mid = [(from[0] + end[0]) / 2, from[1] + rise * 0.35, (from[2] + end[2]) / 2];
    sweep(ice, [from, mid, end], (t) => girth * 0.8 * (1 - t) ** 1.1 + 0.01, Math.max(4, sides - 1), { facet: true, perMeter: 0.14 });
    if (lod.seg > 0.5) {
      for (let c = 0; c < 3; c++) {
        const s = 0.35 + 0.2 * c;
        const top = [from[0] + (end[0] - from[0]) * s, from[1] + rise * s * 0.7, from[2] + (end[2] - from[2]) * s];
        sweep(ice, [top, [top[0], top[1] - tall * (0.05 + random() * 0.08), top[2]]], (t) => girth * 0.13 * (1 - t) + 0.005, 3, { facet: true, perMeter: 0.14 });
      }
    }
  }
  const base = newMesh();
  lathe(base, [[across * 0.2, -0.6], [across * 0.17, tall * 0.05], [across * 0.08, tall * 0.11], [0.01, tall * 0.13]], sides + 1, (a) => 0.8 + 0.3 * Math.sin(a * 3 + a0), (r, a, y) => [a / TAU, y * 0.14]);
  return [
    { name: 'Ice', look, opaque: true, mesh: ice },
    { name: 'Foot', look: generated('Gen_Ice.png', [0.82, 0.92, 1, 1], { rough: 0.3 }), opaque: true, mesh: base },
  ];
}

// A great coral: thick arms forking into broad spotted paddles.
export function coral({ across, tall, tint }, lod, random) {
  const body = newMesh();
  const crown = newMesh();
  const sides = Math.max(4, Math.round(10 * lod.seg));
  const rows = Math.max(3, Math.round(6 * lod.seg));
  const paddles = Math.max(1, Math.round(4 * lod.keep));
  const grow = (from, dir, long, radius, level) => {
    const bend = unit(add(dir, [(random() - 0.5) * 0.5, 0.15, (random() - 0.5) * 0.5]));
    const mid = add(from, dir, long * 0.5);
    const end = add(mid, bend, long * 0.5);
    sweep(body, [from, mid, end], (t) => radius * (1 - t * 0.3), sides, { wraps: 2, perMeter: 0.3 });
    if (level === 0) {
      for (let k = 0; k < paddles; k++) {
        const a = (k / paddles) * TAU + random();
        const size = across * 0.26 * (0.75 + random() * 0.45);
        ribbon(crown, arch(end, a, size, 1.7 + random() * 0.9, 0.4, rows), () => size * 0.5 * lod.grow ** 0.5, WHOLE, [Math.cos(a) * 0.4, 0.8, Math.sin(a) * 0.4], 0.06);
      }
      return;
    }
    const forks = level === 2 ? 4 : 3;
    for (let k = 0; k < forks; k++) {
      const a = (k / forks) * TAU + random();
      const next = unit(add(bend, [Math.cos(a), 0.3, Math.sin(a)], 0.42));
      grow(end, next, long * 0.72, radius * 0.62, level - 1);
    }
  };
  grow([0, -1, 0], [0, 1, 0], tall * 0.32, across * 0.055, 2);
  foot(body, across * 0.055, lod.seg, 4);
  return [
    { name: 'Coral', look: generated('Gen_Coral.png', tint, { rough: 0.55 }), opaque: true, mesh: body },
    { name: 'Paddles', look: { color: 'Gen_Paddle.png', tint, cutoff: 0.4, rough: 0.55 }, mesh: crown },
  ];
}

// Pictures, each worked out from nothing, so the pack needs no file for them.
export const SIZE = 512;

export function noiseOf(seed) {
  const random = seeded(seed);
  const cells = 32;
  const grid = Float32Array.from({ length: cells * cells }, () => random());
  const smooth = (t) => t * t * (3 - 2 * t);
  const once = (u, v, f) => {
    const x = (((u * f) % f) + f) % f;
    const y = (((v * f) % f) + f) % f;
    const xi = Math.floor(x);
    const yi = Math.floor(y);
    const at = (i, j) => grid[((j % f) * Math.floor(cells / f) + (i % f) * cells * Math.floor(cells / f)) % grid.length];
    const fx = smooth(x - xi);
    const fy = smooth(y - yi);
    const a = at(xi, yi) + (at(xi + 1, yi) - at(xi, yi)) * fx;
    const b = at(xi, yi + 1) + (at(xi + 1, yi + 1) - at(xi, yi + 1)) * fx;
    return a + (b - a) * fy;
  };
  return (u, v) => (once(u, v, 4) * 0.5 + once(u, v, 8) * 0.3 + once(u, v, 16) * 0.2);
}

// Fine grain, tiling: pits and specks far smaller than a picture's own features.
function grainOf(seed) {
  const once = (f, salt) => {
    const cell = (i, j) => {
      let h = (((i % f) + f) % f) * 73856093 ^ (((j % f) + f) % f) * 19349663 ^ (seed + salt) * 83492791;
      h ^= h >>> 13;
      h = Math.imul(h, 0x5bd1e995);
      h ^= h >>> 15;
      return (h >>> 0) / 2 ** 32;
    };
    return (u, v) => {
      const x = u * f;
      const y = v * f;
      const xi = Math.floor(x);
      const yi = Math.floor(y);
      const sx = x - xi;
      const sy = y - yi;
      const a = cell(xi, yi) + (cell(xi + 1, yi) - cell(xi, yi)) * sx;
      const b = cell(xi, yi + 1) + (cell(xi + 1, yi + 1) - cell(xi, yi + 1)) * sx;
      return a + (b - a) * sy;
    };
  };
  const [coarse, mid, fine] = [once(48, 1), once(112, 2), once(256, 3)];
  return (u, v) => coarse(u, v) * 0.34 + mid(u, v) * 0.36 + fine(u, v) * 0.3;
}
export const GRAIN = grainOf(211);

export function png(pixel, grit = 0.62, wide = SIZE, high = SIZE) {
  const raw = Buffer.alloc((wide * 4 + 1) * high);
  for (let y = 0; y < high; y++) {
    const row = y * (wide * 4 + 1);
    for (let x = 0; x < wide; x++) {
      const u = (x + 0.5) / wide;
      const v = (y + 0.5) / high;
      const p = pixel(u, v);
      // Every picture takes the grain, so nothing comes out looking like clean plastic.
      const speck = 1 + grit * (GRAIN(u, v) - 0.5) * 2;
      for (let c = 0; c < 3; c++) p[c] = (p[c] ?? 1) * speck;
      for (let c = 0; c < 4; c++) {
        raw[row + 1 + x * 4 + c] = Math.max(0, Math.min(255, Math.round((p[c] ?? 1) * 255)));
      }
    }
  }
  const chunk = (type, data) => {
    const body = Buffer.concat([Buffer.from(type), data]);
    const out = Buffer.alloc(body.length + 8);
    out.writeUInt32BE(data.length, 0);
    body.copy(out, 4);
    out.writeUInt32BE(zlib.crc32(body), body.length + 4);
    return out;
  };
  const head = Buffer.alloc(13);
  head.writeUInt32BE(wide, 0);
  head.writeUInt32BE(high, 4);
  head[8] = 8;
  head[9] = 6;
  return Buffer.concat([
    Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
    chunk('IHDR', head),
    chunk('IDAT', zlib.deflateSync(raw, { level: 9 })),
    chunk('IEND', Buffer.alloc(0)),
  ]);
}

const mix = (a, b, t) => a + (b - a) * t;
const mixed = (a, b, t) => [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t), 1];

// A petal: dark at its foot, its colour toward its tip, veined, and cut to a point.
function petal(foot, tip, seed) {
  const noise = noiseOf(seed);
  return () => png((u, v) => {
    const up = 1 - v;
    const half = 0.5 * Math.sin(Math.PI * Math.min(1, up ** 0.62)) ** 0.7;
    const off = Math.abs(u - 0.5);
    const vein = 0.86 + 0.14 * Math.cos((off * 46) + noise(u, v) * 2);
    const c = mixed(foot, tip, up ** 1.2 * (0.72 + noise(u, v) * 0.5));
    return [c[0] * vein, c[1] * vein, c[2] * vein, off < half ? 1 : 0];
  });
}

export const PICTURES = {
  'Gen_PalmBark.png': () => {
    const noise = noiseOf(11);
    return png((u, v) => {
      const ring = 0.84 + 0.16 * Math.sin(v * Math.PI * 2 * 14 + noise(u, 0.3) * 3) ** 2;
      const g = ring * (0.76 + noise(u, v) * 0.36);
      return [g * 0.8, g * 0.78, g * 0.72, 1];
    });
  },
  'Gen_Cap.png': () => {
    const noise = noiseOf(13);
    return png((u, v) => {
      const r = Math.hypot(u - 0.5, v - 0.5) * 2;
      const band = 0.5 + 0.5 * Math.sin(r * 24 + noise(u, v) * 3);
      const crust = Math.abs(Math.sin(r * 24 + noise(u, v) * 3)) < 0.16 ? 0.5 : 1;
      const blotch = 0.56 + 0.88 * noise(u * 2 + 0.3, v * 2);
      const g = (0.5 + 0.5 * band) * blotch * crust;
      return [g, g, g * 0.88, 1];
    });
  },
  'Gen_Gills.png': () => {
    const noise = noiseOf(17);
    return png((u, v) => {
      const a = Math.atan2(v - 0.5, u - 0.5);
      const g = (0.42 + 0.38 * Math.cos(a * 110)) * (0.65 + noise(u, v) * 0.7);
      return [g * 0.9, g * 0.82, g * 0.68, 1];
    });
  },
  'Gen_Stem.png': () => {
    const noise = noiseOf(19);
    return png((u, v) => {
      const g = (0.62 + 0.2 * Math.sin(u * TAU * 22 + noise(u, v) * 5)) * (0.55 + noise(u * 2, v * 2) * 0.9);
      return [g, g * 0.96, g * 0.86, 1];
    });
  },
  'Gen_Cactus.png': () => {
    const noise = noiseOf(23);
    return png((u, v) => {
      const groove = 0.66 + 0.34 * Math.cos(u * TAU * 2);
      const areole = Math.cos(u * TAU * 2) > 0.72 && Math.sin(v * TAU * 16) > 0.7 ? 1 : 0;
      const g = groove * (0.72 + noise(u, v) * 0.5);
      return [mix(g * 0.46, 0.86, areole), mix(g * 0.46, 0.82, areole), mix(g * 0.16, 0.52, areole), 1];
    });
  },
  'Gen_Ice.png': () => {
    const noise = noiseOf(29);
    return png((u, v) => {
      const streak = noise(u * 0.5, v * 3);
      const crack = Math.abs(noise(u * 2, v) - 0.5) < 0.012 ? 1.5 : 1;
      const g = (0.62 + streak * 0.5) * crack;
      return [g * 0.8, g * 0.94, 1, 1];
    });
  },
  'Gen_Coral.png': () => {
    const noise = noiseOf(31);
    return png((u, v) => {
      const pit = Math.sin(u * TAU * 16 + noise(u, v) * 4) * Math.sin(v * TAU * 16 + noise(v, u) * 4);
      const g = (0.6 + 0.34 * pit) * (0.62 + noise(u * 2, v * 2) * 0.76);
      return [g, g, g, 1];
    });
  },
  'Gen_Petal_Magenta.png': petal([0.72, 0.2, 0.66], [1, 0.3, 0.9], 37),
  'Gen_Petal_Crimson.png': petal([0.66, 0.08, 0.18], [0.95, 0.14, 0.26], 41),
};

// The rounded ball of roots a trunk stands in. It reaches well below the ground, so a tree on a
// slope stays planted on its low side, and spreads at most about half the trunk again at the ground.
export function foot(mesh, trunk, seg = 1, seed = 1, wraps = 2) {
  const R = trunk * 1.45;
  const H = trunk * 2.4;
  const d = Math.max(trunk * 1.7, Math.min(1.1, trunk * 5));
  const profile = [[0.01, -d], [R * 0.55, -d * 0.85], [R * 0.85, -d * 0.45], [R, -d * 0.08], [R * 0.92, H * 0.1], [R * 0.7, H * 0.38], [R * 0.54, H * 0.7], [trunk * 0.85, H]];
  const lobes = (a) => 1 + 0.1 * Math.cos(5 * a + seed) + 0.05 * Math.cos(9 * a + seed * 2);
  const from = mesh.normal.length;
  lathe(mesh, profile, Math.max(6, Math.round(16 * seg)), lobes, (r, a, y) => [(a / TAU) * wraps, y / 3.4]);
  for (let i = from; i < mesh.normal.length; i += 3) {
    const n = unit([mesh.normal[i], mesh.normal[i + 1] * 0.3, mesh.normal[i + 2]]);
    mesh.normal.splice(i, 3, ...n);
  }
  seatFoot(mesh, from, mesh.position, mesh.index, from / 3);
}

// Draws a foot (`foot`'s vertices from `from` on) in to the trunk it stands under: at each height it
// narrows toward the trunk's own middle and width, measured from `trunk`'s triangles (those on
// vertices under `upTo`), fully by its top, so the two meet with no ledge, sleeve or bulge, and it
// follows a leaning trunk. Under the ground it keeps its spread.
export function seatFoot(foot, from, trunk, index, upTo = Infinity) {
  let top = 0;
  for (let i = from + 1; i < foot.position.length; i += 3) top = Math.max(top, foot.position[i]);
  if (top <= 0) return;
  let reach = 0;
  for (let i = from; i < foot.position.length; i += 3) reach = Math.max(reach, Math.hypot(foot.position[i], foot.position[i + 2]));
  const rings = [];
  for (let k = 1; k <= 12; k++) {
    const y = (top * k) / 12;
    const pts = [];
    for (let t = 0; t + 2 < index.length; t += 3) {
      const tri = [index[t], index[t + 1], index[t + 2]];
      if (tri.some((v) => v >= upTo)) continue;
      for (const [a, b] of [[tri[0], tri[1]], [tri[1], tri[2]], [tri[2], tri[0]]]) {
        const ya = trunk[a * 3 + 1], yb = trunk[b * 3 + 1];
        if ((ya - y) * (yb - y) >= 0) continue;
        const f = (y - ya) / (yb - ya);
        const x = trunk[a * 3] + (trunk[b * 3] - trunk[a * 3]) * f;
        const z = trunk[a * 3 + 2] + (trunk[b * 3 + 2] - trunk[a * 3 + 2]) * f;
        if (Math.hypot(x, z) <= reach * 1.6 + 0.5) pts.push([x, z]);
      }
    }
    if (pts.length < 3) continue;
    const cx = pts.reduce((s, p) => s + p[0], 0) / pts.length;
    const cz = pts.reduce((s, p) => s + p[1], 0) / pts.length;
    const d = pts.map((p) => Math.hypot(p[0] - cx, p[1] - cz)).sort((m, n) => m - n);
    rings.push([y, cx, cz, d[Math.floor(0.9 * (d.length - 1))]]);
  }
  if (!rings.length) return;
  const at = (y) => {
    if (y <= rings[0][0]) return rings[0];
    for (let k = 1; k < rings.length; k++) {
      if (y <= rings[k][0]) {
        const [y0, ...a] = rings[k - 1], [y1, ...b] = rings[k], f = (y - y0) / (y1 - y0);
        return [y, a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f];
      }
    }
    return rings[rings.length - 1];
  };
  for (let i = from; i < foot.position.length; i += 3) {
    const y = foot.position[i + 1];
    if (y <= 0) continue;
    const [, cx, cz, r] = at(y);
    const u = Math.min(1, y / top);
    const keep = 1 - u * u * (3 - 2 * u);
    const dx = foot.position[i] - cx, dz = foot.position[i + 2] - cz;
    const d = Math.hypot(dx, dz);
    const inner = r * 0.97;
    if (d <= inner || d < 1e-6) continue;
    const k = (inner + (d - inner) * keep) / d;
    foot.position[i] = cx + dx * k;
    foot.position[i + 2] = cz + dz * k;
  }
}

// A foot alone, as its own part, for a tree grown elsewhere.
export function footMesh(trunk, seg, seed) {
  const mesh = newMesh();
  foot(mesh, trunk, seg, seed);
  return mesh;
}

// Colours each vertex of `mesh` by `fn(normal)`; the picture is multiplied by them.
function shade(mesh, fn) {
  mesh.color = [];
  for (let i = 0; i < mesh.normal.length; i += 3) {
    mesh.color.push(...fn(mesh.normal[i + 1], mesh.position[i + 1], mesh.position[i], mesh.position[i + 2]), 1);
  }
}

// A crown of crossed leaf cards over a flattened dome from `low` to `top`, as thick as `layers`
// makes it, the cards no bigger than `largest`.
function canopy(mesh, { rim, low, top, lod, random, seed = 1, largest = 2.4, layers = 3.2, power = 3 }) {
  const size = Math.min(largest, rim * 0.34);
  const count = Math.max(40, Math.min(900, Math.round(((Math.PI * rim * rim) / (size * size)) * layers)));
  const kept = Math.round(count * lod.keep);
  for (let c = 0; c < kept; c++) {
    const r = rim * Math.sqrt(random());
    const a = random() * TAU;
    const fall = r / rim;
    const clump = Math.sin(a * 5 + seed) * Math.sin(r * 0.55 + seed) * (top - low) * 0.09;
    const under = random() < 0.28 ? -(top - low) * (0.1 + random() * 0.16) : 0;
    const y = top - (top - low) * fall ** power + clump + under;
    cards(mesh, [Math.cos(a) * r, y, Math.sin(a) * r], size * lod.grow ** 0.8 * (0.8 + random() * 0.4), random);
  }
}

// A solid mass of leaves inside a crown, an ellipsoid about `y`.
function leafMass(mesh, rim, y, high, seed) {
  const profile = [];
  for (let k = 0; k <= 7; k++) {
    const a = -Math.PI / 2 + (k / 7) * Math.PI;
    profile.push([Math.max(0.01, rim * Math.cos(a)), y + high * Math.sin(a)]);
  }
  const lumps = (a) => 1 + 0.025 * Math.sin(5 * a + seed) + 0.02 * Math.sin(11 * a + seed);
  lathe(mesh, profile, 16, lumps, (r, a, h) => [0.5 + (0.5 * r * Math.cos(a)) / rim, 0.5 + (0.5 * r * Math.sin(a)) / rim + h * 0.02]);
}

const massLook = (look) => ({ color: 'Gen_LeafMass.png', tint: look.mass ?? look.tint });

// Leaf cards over the upper surface of a leaf mass, a little outside it, none under `floor`.
function shellCards(mesh, { rim, y, high, floor, size, count, lod, random }) {
  const kept = Math.round(count * lod.keep);
  for (let c = 0; c < kept; c++) {
    const up = random() * 2 - 1;
    const a = random() * TAU;
    const out = Math.sqrt(1 - up * up);
    const at = 1.02 + random() * 0.16;
    const py = y + high * up * at;
    if (py < floor) continue;
    cards(mesh, [Math.cos(a) * out * rim * at, py, Math.sin(a) * out * rim * at], size * lod.grow ** 0.8 * (0.8 + random() * 0.4), random);
  }
}

// Limbs radiating from a trunk at `from`..`to` of its height, curving as they go.
function limbs(mesh, { count, from, to, reach, trunk, lift, random, sides = 5, head = [0, 0, 0] }) {
  for (let k = 0; k < count; k++) {
    const a = ((k + random() * 0.7) / count) * TAU;
    const y = from + (to - from) * random();
    const long = reach * (0.62 + random() * 0.38);
    const bend = long * 0.12 * (random() - 0.5);
    const at = (t) => [
      head[0] * (y / to) + Math.cos(a) * long * t - Math.sin(a) * bend * Math.sin(t * Math.PI),
      y + lift * long * (t - 0.5 * t * t) * (1 + (random() - 0.5) * 0.1),
      head[2] * (y / to) + Math.sin(a) * long * t + Math.cos(a) * bend * Math.sin(t * Math.PI),
    ];
    sweep(mesh, [at(0), at(0.33), at(0.66), at(1)], (t) => trunk * 0.32 * (1 - t * 0.8), sides);
  }
}

const flared = (trunk, flare = 1) => (t) => trunk * (0.55 + 0.45 * (1 - t) + flare * (1 - t) ** 6);

// A tree with a bare, pale, flared trunk and a wide flat crown.
export function parasol({ across, tall, trunk, lean = 0, bark, leaves: look, low = 0.66 }, lod, random) {
  const wood = newMesh();
  const crown = newMesh();
  const a0 = random() * TAU;
  const rings = Math.max(4, Math.round(9 * lod.seg));
  const head = [Math.cos(a0) * across * lean, 0, Math.sin(a0) * across * lean];
  const points = [];
  for (let k = 0; k <= rings; k++) {
    const t = k / rings;
    points.push([head[0] * t * t, -0.8 + (tall * 0.74 + 0.8) * t, head[2] * t * t]);
  }
  const sides = Math.max(5, Math.round(12 * lod.seg));
  sweep(wood, points, flared(trunk), sides, { wraps: 2 });
  foot(wood, trunk, lod.seg, a0);
  limbs(wood, { count: 9, from: tall * Math.min(0.56, low + 0.1), to: tall * 0.74, reach: across / 2, trunk, lift: 0.3, random, head });
  // `low`: the share of its height its crown's rim comes down to.
  canopy(crown, { rim: across / 2, low: tall * low, top: tall, lod, random, seed: a0, power: 2.4, layers: 5 });
  return [
    { name: 'Bark', look: bark, opaque: true, mesh: wood },
    { name: 'Leaves', look, mesh: crown },
  ];
}

// A short trunk under a dense, low dome of leaves.
export function dome({ across, tall, trunk, bark, leaves: look }, lod, random) {
  const wood = newMesh();
  const crown = newMesh();
  const s = random() * TAU;
  sweep(wood, [[0, -0.8, 0], [0, tall * 0.2, 0], [0, tall * 0.5, 0]], flared(trunk), Math.max(5, Math.round(12 * lod.seg)), { wraps: 2 });
  foot(wood, trunk, lod.seg, s);
  limbs(wood, { count: 8, from: tall * 0.28, to: tall * 0.5, reach: across * 0.42, trunk, lift: 0.5, random });
  const mass = newMesh();
  leafMass(mass, across * 0.44, tall * 0.5, tall * 0.42, s);
  shellCards(crown, { rim: across * 0.44, y: tall * 0.5, high: tall * 0.42, floor: tall * 0.12, size: across * 0.075, count: 1100, lod, random });
  return [
    { name: 'Mass', look: massLook(look), opaque: true, mesh: mass },
    { name: 'Bark', look: bark, opaque: true, mesh: wood },
    { name: 'Leaves', look, mesh: crown },
  ];
}

// An elm: a clear trunk forking into limbs that rise as a vase, under a broad crown whose edge droops.
export function elm({ across, tall, trunk, bark, leaves: look, low }, lod, random) {
  // `low`: the share of its height its crown comes down to, lower than an elm's own.
  const floor = low ?? 0.52;
  const y = low ? tall * (0.98 + low) / 2 : tall * 0.74;
  const high = low ? tall * (0.98 - low) / 2 : tall * 0.24;
  const wood = newMesh();
  const crown = newMesh();
  const s = random() * TAU;
  const fork = tall * 0.36;
  const sides = Math.max(5, Math.round(12 * lod.seg));
  sweep(wood, [[0, -0.8, 0], [0, fork * 0.6, 0], [0, fork * 1.1, 0]], flared(trunk, 0.6), sides, { wraps: 2 });
  foot(wood, trunk, lod.seg, s);
  const forks = 5;
  for (let k = 0; k < forks; k++) {
    const a = ((k + random() * 0.5) / forks) * TAU;
    const out = (r, h) => [Math.cos(a) * across * r, tall * h, Math.sin(a) * across * r];
    const start = 0.3 + random() * 0.05;
    sweep(wood, [[0, tall * start, 0], out(0.07, 0.48), out(0.17, 0.62), out(0.3, 0.72)],
      (t) => trunk * 0.5 * (1 - t * 0.78), Math.max(4, sides - 4));
  }
  limbs(wood, { count: 10, from: tall * 0.5, to: tall * 0.7, reach: across * 0.42, trunk: trunk * 0.7, lift: 0.28, random });
  shellCards(crown, { rim: across * 0.44, y, high, floor: tall * floor, size: across * 0.095, count: 900, lod, random });
  shellCards(crown, { rim: across * 0.32, y: low ? y : tall * 0.76, high: low ? high * 0.7 : tall * 0.15, floor: tall * (floor + 0.04), size: across * 0.08, count: 700, lod, random });
  // The drooping edge, thin enough to see the sky through.
  const kept = Math.round(130 * lod.keep);
  for (let c = 0; c < kept; c++) {
    const a = random() * TAU;
    const r = across * (0.36 + random() * 0.12);
    cards(crown, [Math.cos(a) * r, tall * (floor - 0.02 + random() * 0.18), Math.sin(a) * r], across * 0.06 * lod.grow ** 0.8, random);
  }
  return [
    { name: 'Bark', look: bark, opaque: true, mesh: wood },
    { name: 'Leaves', look, mesh: crown },
  ];
}

// A tall bare trunk with a dense crown on top, and leaves nowhere else.
export function crowned({ across, tall, trunk, bark, leaves: look, flare = 0.9, droop = false }, lod, random) {
  const wood = newMesh();
  const crown = newMesh();
  const s = random() * TAU;
  // `droop`: a short flared trunk under tiers of leaves that hang down, from a third of its height.
  if (droop) {
    const rings = Math.max(4, Math.round(9 * lod.seg));
    const points = Array.from({ length: rings + 1 }, (_, k) => [0, -0.8 + (tall * 0.9 + 0.8) * (k / rings), 0]);
    sweep(wood, points, (t) => trunk * (0.25 + 0.3 * (1 - t) + flare * (1 - t) ** 4), Math.max(5, Math.round(12 * lod.seg)), { wraps: 2 });
    foot(wood, trunk * 0.8, lod.seg, s);
    const tiers = 4;
    for (let k = 0; k < tiers; k++) {
      const f = k / (tiers - 1);
      const y = tall * (0.42 + 0.48 * f);
      const reach = (across / 2) * (0.95 - 0.5 * f);
      const arms = Math.max(4, Math.round((7 - k) * Math.max(lod.seg, 0.6)));
      for (let a = 0; a < arms; a++) {
        const q = s + (a / arms) * TAU + k * 0.6 + random() * 0.4;
        const end = [Math.cos(q) * reach, y + tall * 0.05, Math.sin(q) * reach];
        sweep(wood, [[0, y - tall * 0.06, 0], [end[0] * 0.5, y + tall * 0.06, end[2] * 0.5], end], (t) => trunk * 0.22 * (1 - t * 0.7), 4);
        const count = Math.max(3, Math.round(11 * lod.keep));
        for (let c = 0; c < count; c++) {
          const t = 0.35 + 0.65 * random();
          const at = [end[0] * t + (random() - 0.5) * reach * 0.3, y + tall * 0.05 * t + (random() - 0.5) * tall * 0.04, end[2] * t + (random() - 0.5) * reach * 0.3];
          tilted(crown, at, across * 0.16 * lod.grow ** 0.7 * (0.8 + random() * 0.4), random, -1.25, -0.55);
        }
      }
    }
    // A cap of leaves over the top tier.
    shellCards(crown, { rim: across * 0.18, y: tall * 0.92, high: tall * 0.06, floor: tall * 0.86, size: across * 0.14, count: 50, lod, random });
    return [
      { name: 'Bark', look: bark, opaque: true, mesh: wood },
      { name: 'Leaves', look, mesh: crown },
    ];
  }
  const rings = Math.max(4, Math.round(9 * lod.seg));
  const points = [];
  for (let k = 0; k <= rings; k++) points.push([0, -0.8 + (tall * 0.84 + 0.8) * (k / rings), 0]);
  sweep(wood, points, (t) => trunk * (0.3 + 0.3 * (1 - t) + flare * (1 - t) ** 6), Math.max(5, Math.round(12 * lod.seg)), { wraps: 2 });
  foot(wood, trunk * 0.8, lod.seg, s);
  limbs(wood, { count: 7, from: tall * 0.66, to: tall * 0.84, reach: across * 0.42, trunk: trunk * 0.5, lift: 0.5, random, sides: 4 });
  shellCards(crown, { rim: across * 0.42, y: tall * 0.84, high: tall * 0.1, floor: tall * 0.7, size: across * 0.2, count: 170, lod, random });
  // A layer inside, so the crown is leaves all through.
  shellCards(crown, { rim: across * 0.27, y: tall * 0.84, high: tall * 0.07, floor: tall * 0.7, size: across * 0.15, count: 130, lod, random });
  return [
    { name: 'Bark', look: bark, opaque: true, mesh: wood },
    { name: 'Leaves', look, mesh: crown },
  ];
}

// A dense clump of leaves on a few stems; `leafy` below 1 thins it to a few clumps on stems reaching
// `reach` of its height, as the older young trees are.
export function shrub({ across, tall, bark, leaves: look, leafy = 1, stems = 4, reach = 0.6, lobes = 0 }, lod, random) {
  const wood = newMesh();
  const crown = newMesh();
  // `lobes`: an upright bush of that many leafy clumps on bare stems, its crown from a fifth of its
  // height, as retail's bushes are.
  if (lobes) {
    const floor = tall * 0.2;
    for (let k = 0; k < lobes; k++) {
      const a = (k / lobes) * TAU + random() * 0.8;
      const out = across * (k === 0 ? 0 : 0.16 + 0.1 * random());
      const r = across * (0.13 + 0.06 * random());
      const h = tall * (0.12 + 0.05 * random());
      // Spread from the crown's floor to its top, so the bush is leafy all the way up.
      const cy = floor + h * 0.7 + ((k * 5) % lobes / Math.max(1, lobes - 1)) * (tall - floor - 1.7 * h);
      const at = [Math.cos(a) * out, cy, Math.sin(a) * out];
      sweep(wood, [[at[0] * 0.1, -0.5, at[2] * 0.1], [at[0] * 0.5, floor, at[2] * 0.5], at], (t) => Math.max(0.04, across * 0.022) * (1 - t * 0.6), 4);
      const clump = newMesh();
      shellCards(clump, { rim: r, y: 0, high: h, floor: -h * 0.85, size: Math.min(1, across * 0.16), count: Math.round(90 * leafy), lod, random });
      merge(crown, clump, at);
    }
    foot(wood, Math.max(0.02, across * 0.05), lod.seg, 1);
    return [
      { name: 'Bark', look: bark, opaque: true, mesh: wood },
      { name: 'Leaves', look, mesh: crown },
    ];
  }
  for (let k = 0; k < stems; k++) {
    const a = (k / stems) * TAU;
    sweep(wood, [[0, -0.5, 0], [Math.cos(a) * across * 0.1, tall * 0.25, Math.sin(a) * across * 0.1], [Math.cos(a) * across * 0.22, tall * reach, Math.sin(a) * across * 0.22]], (t) => Math.max(0.05, across * 0.03) * (1 - t * 0.7), 4);
  }
  foot(wood, Math.max(0.02, across * 0.05), lod.seg, 1);
  shellCards(crown, { rim: across * 0.4, y: tall * 0.54, high: tall * 0.42, floor: tall * 0.1, size: Math.min(1.5, across * 0.3), count: Math.round(210 * leafy), lod, random });
  shellCards(crown, { rim: across * 0.25, y: tall * 0.54, high: tall * 0.28, floor: tall * 0.1, size: Math.min(1.2, across * 0.24), count: Math.round(150 * leafy), lod, random });
  return [
    { name: 'Bark', look: bark, opaque: true, mesh: wood },
    { name: 'Leaves', look, mesh: crown },
  ];
}

// A dead tree with no leaves, snapped into sharp spikes: burnt black, and with `ash` a pale coat on
// everything that faces up.
export function snag({ across, tall, trunk, spikes = 9, fork = false, ash = 0, char = 0.018, dust = 0, tint }, lod, random) {
  const wood = newMesh();
  const a0 = random() * TAU;
  const sides = Math.max(5, Math.round(11 * lod.seg));
  const high = fork ? 0.4 : 0.92;
  const rings = Math.max(4, Math.round(8 * lod.seg));
  const points = [];
  for (let k = 0; k <= rings; k++) {
    const t = k / rings;
    points.push([(random() - 0.5) * trunk * 0.3 * t, -0.8 + (tall * high + 0.8) * t, (random() - 0.5) * trunk * 0.3 * t]);
  }
  // A forked trunk narrows to its spikes' bases, which rise from inside it toward its rim, so it ends in them with no ledge.
  sweep(wood, points, (t) => (fork ? trunk * (0.42 + 0.58 * (1 - t) ** 0.8) : trunk * ((1 - t) ** 0.8 * 0.95 + 0.02)) + trunk * 0.5 * (1 - t) ** 6, sides, { rib: 0.05, ribs: 7, wraps: 2 });
  foot(wood, trunk * 0.9, lod.seg, a0);
  const spike = (from, dir, long, radius, level) => {
    const path = [from];
    let at = from;
    let d = dir;
    for (let s = 0; s < 3; s++) {
      d = unit(add(d, [(random() - 0.5) * 0.7, 0.12, (random() - 0.5) * 0.7]));
      at = add(at, d, long / 3);
      path.push(at);
    }
    sweep(wood, path, (t) => radius * (1 - t) + 0.008, Math.max(3, Math.round(sides * 0.5)), { wraps: 1 });
    if (level > 0) {
      const forks = 2;
      for (let f = 0; f < forks; f++) {
        const a = random() * TAU;
        spike(path[1 + f], unit(add(d, [Math.cos(a), 0.35, Math.sin(a)], 0.85)), long * 0.45, radius * 0.45, level - 1);
      }
    }
  };
  const count = Math.max(3, Math.round(spikes * Math.max(lod.keep, 0.45)));
  for (let k = 0; k < count; k++) {
    const a = a0 + (k * 2.4) + random() * 0.5;
    const t = fork ? 1 : 0.3 + 0.65 * (k / count);
    const base = points[Math.round(rings * (fork ? 0.8 : t))];
    const from = fork ? [base[0] + Math.cos(a) * trunk * 0.3, base[1], base[2] + Math.sin(a) * trunk * 0.3] : base;
    const reach = (across / 2) * (fork ? 0.8 : 1.05 - 0.55 * t) * (0.75 + random() * 0.3);
    const lift = fork ? 2.4 + random() * 1.4 : 0.2 + random() * 0.5;
    const dir = unit([Math.cos(a), lift, Math.sin(a)]);
    const radius = trunk * (fork ? 0.36 : 0.2);
    const climb = fork ? (tall * (1 - high) * (0.7 + random() * 0.3)) / Math.max(0.5, dir[1]) : reach / Math.hypot(dir[0], dir[2]);
    spike(from, dir, climb, radius, lod.seg > 0.6 ? 1 : 0);
  }
  shade(wood, (up, y) => {
    const low = y < trunk * 3 ? 0.15 : 1;
    const coat = Math.max(0, Math.min(1, (up + 0.4) / 0.6)) * ash * low;
    const g = char + dust * Math.max(0, up);
    return [g + (0.42 - g) * coat, g * 0.94 + (0.41 - g * 0.94) * coat, g * 0.88 + (0.39 - g * 0.88) * coat];
  });
  // The client draws no vertex colours, so `tint` gives the wood its colour.
  return [{ name: 'Wood', look: { color: 'Gen_Char.png', tint: tint ?? [1, 1, 1, 1] }, opaque: true, mesh: wood }];
}

PICTURES['Gen_Char.png'] = () => {
  const noise = noiseOf(59);
  return png((u, v) => {
    const ridge = Math.abs(noise(u, v * 0.5) - 0.5) * 2;
    const g = (0.58 + 0.42 * Math.min(1, ridge * 9)) * (0.72 + noise(v, u) * 0.56);
    return [g, g, g, 1];
  });
};

// A green stalk on a broad flared foot, growing out of water, with flat umbrellas of leaves.
export function stalk({ across, tall, trunk, leaf = [0.15, 0.34, 0.13, 1] }, lod, random) {
  const wood = newMesh();
  const crown = newMesh();
  const rows = Math.max(4, Math.round(9 * lod.seg));
  const a0 = random() * TAU;
  const points = [];
  for (let k = 0; k <= rows; k++) {
    const t = k / rows;
    points.push([Math.cos(a0) * across * 0.06 * t * t, -0.8 + (tall * 0.8 + 0.8) * t, Math.sin(a0) * across * 0.06 * t * t]);
  }
  const options = { rib: 0.05, ribs: 7, wraps: 2, perMeter: 0.2 };
  const sides = Math.max(5, Math.round(12 * lod.seg));
  const stalkR = (t) => trunk * (0.11 + 0.14 * (1 - t) + 0.8 * (1 - t) ** 5);
  sweep(wood, points, stalkR, sides, options);
  foot(wood, trunk * 0.55, lod.seg, a0);
  const heads = [points[rows]];
  for (let k = 0; k < 2; k++) {
    const a = a0 + 2 + k * 2.4;
    const from = points[Math.round(rows * 0.6)];
    const end = [from[0] + Math.cos(a) * across * 0.3, tall * (0.72 + 0.1 * k), from[2] + Math.sin(a) * across * 0.3];
    sweep(wood, [from, [(from[0] + end[0]) / 2, (from[1] + end[1]) / 2 + tall * 0.03, (from[2] + end[2]) / 2], end], () => trunk * 0.14, Math.max(4, sides - 4), options);
    heads.push(end);
  }
  const blades = Math.max(4, Math.round(8 * lod.keep ** 0.6));
  heads.forEach((head) => {
    for (let i = 0; i < blades; i++) {
      const a = (i / blades) * TAU + random();
      const long = across * 0.34 * (0.85 + random() * 0.3);
      ribbon(crown, arch(head, a, long, 0.14, 0.22, Math.max(3, Math.round(6 * lod.seg))), () => long * 0.42 * lod.grow ** 0.5, LONG, [0, 1, 0]);
    }
  });
  return [
    { name: 'Stalk', look: generated('Gen_Stalk.png', [1, 1, 1, 1]), opaque: true, mesh: wood },
    { name: 'Leaves', look: leaves(leaf), mesh: crown },
  ];
}

// A low, gnarled thing: a stout foot throwing out thick twisting arms, arching over or reaching up,
// with tufts of dark leaves on those that have them.
export function gnarl({ across, tall, trunk, arms = 6, arching = false, tufts = 0, bark }, lod, random) {
  const wood = newMesh();
  const crown = newMesh();
  const sides = Math.max(4, Math.round(10 * lod.seg));
  const a0 = random() * TAU;
  const head = [0, tall * 0.26, 0];
  sweep(wood, [[0, -0.8, 0], [0, tall * 0.12, 0], head], (t) => trunk * (0.72 + 0.28 * (1 - t) + 0.5 * (1 - t) ** 5), sides, { rib: 0.1, ribs: 5, wraps: 2 });
  foot(wood, trunk, lod.seg, a0);
  for (let k = 0; k < arms; k++) {
    const a = a0 + (k / arms) * TAU + random() * 0.5;
    const reach = (across / 2) * (0.7 + random() * 0.35);
    const path = [head];
    const twist = (random() - 0.5) * 1.6;
    for (let s = 1; s <= 6; s++) {
      const t = s / 6;
      const turn = a + twist * t;
      const r = reach * t;
      const y = arching
        ? head[1] + (tall - head[1]) * Math.sin(Math.PI * Math.min(1, t * 0.86)) * (0.8 + random() * 0.15) - head[1] * 0.2 * t
        : head[1] + (tall - head[1]) * t ** 0.8 * (0.82 + random() * 0.18);
      path.push([Math.cos(turn) * r + (random() - 0.5) * trunk * 0.4, y, Math.sin(turn) * r + (random() - 0.5) * trunk * 0.4]);
    }
    sweep(wood, path, (t) => trunk * 0.5 * (1 - t * 0.86), Math.max(4, sides - 3), { rib: 0.08, ribs: 3, wraps: 1 });
    const count = Math.round(tufts * lod.keep);
    for (let c = 0; c < count; c++) {
      const p = path[3 + Math.floor(random() * 4)];
      cards(crown, [p[0] + (random() - 0.5) * across * 0.1, p[1] + (random() - 0.2) * tall * 0.08, p[2] + (random() - 0.5) * across * 0.1], across * 0.13 * lod.grow ** 0.8, random);
    }
  }
  const parts = [{ name: 'Bark', look: bark, opaque: true, mesh: wood }];
  if (crown.index.length) parts.push({ name: 'Leaves', look: { color: 'Leaves_oak.png', tint: [0.12, 0.13, 0.22, 1], cutoff: 0.3 }, mesh: crown });
  return parts;
}

PICTURES['Gen_Stalk.png'] = () => {
  const noise = noiseOf(61);
  return png((u, v) => {
    const streak = noise(u, v * 0.25);
    const g = 0.55 + streak * 0.75;
    return [g * 0.3, g * 0.42, g * 0.14, 1];
  });
};
PICTURES['Gen_Paddle.png'] = () => {
  const noise = noiseOf(67);
  return png((u, v) => {
    const up = 1 - v;
    // Serrated edges, and a skin thick with pale speckles over dark pits.
    const tooth = 0.05 * Math.abs(Math.sin(up * TAU * 11));
    const half = 0.5 * Math.sin(Math.PI * Math.min(1, 0.06 + up * 0.94) ** 0.8) ** 0.6 - tooth;
    const x = u * 34 + (Math.floor(v * 34) % 2) * 0.5;
    const y = v * 34;
    const r = Math.hypot(x - Math.floor(x) - 0.5, y - Math.floor(y) - 0.5);
    const speck = r < 0.3 ? 1.7 : r < 0.44 ? 0.34 : 1;
    const g = (0.62 + noise(u * 2, v * 2) * 0.6) * speck;
    return [g, g, g, Math.abs(u - 0.5) < half ? 1 : 0];
  }, 0.75);
};

PICTURES['Gen_LeafMass.png'] = () => {
  const noise = noiseOf(71);
  return png((u, v) => {
    const g = 0.16 + 0.42 * noise(u * 2, v * 2) * (0.6 + noise(v, u) * 0.8);
    return [g, g, g, 1];
  });
};

// Shifts everything in `mesh` from vertex `from` on by `by`.
function moved(mesh, from, by) {
  for (let i = from; i < mesh.position.length; i += 3) {
    mesh.position[i] += by[0];
    mesh.position[i + 1] += by[1];
    mesh.position[i + 2] += by[2];
  }
}

// An alien seed pod: a lumpy egg with a furred husk breaking open round flames of blotched flesh,
// its tips drawn out, dark ribs running up it from the ground.
export function pod({ across, tall, picture }, lod, random) {
  const body = newMesh();
  const flames = newMesh();
  const ribs = newMesh();
  const R = across / 2;
  const s = random() * TAU;
  const profile = [[0.01, -0.5], [R * 0.6, -0.08], [R * 0.93, tall * 0.14], [R, tall * 0.28], [R * 0.9, tall * 0.44], [R * 0.68, tall * 0.6], [R * 0.4, tall * 0.74], [0.01, tall * 0.86]];
  const lumps = (a) => 1 + 0.1 * Math.cos(3 * a + s) + 0.05 * Math.cos(5 * a + s * 2) + 0.04 * Math.abs(Math.sin(4 * a));
  const heightUv = (a, y) => [a / TAU, Math.max(0.002, Math.min(0.998, 1 - y / tall))];
  lathe(body, profile, Math.max(7, Math.round(14 * lod.seg)), lumps, (r, a, y) => heightUv(a, y));
  const sides = lod.seg > 0.5 ? 6 : 4;
  const tips = [[s + 0.4, 0.32, 1], [s + 2.5, 0.44, 0.84], [s + 4.4, 0.42, 0.72]];
  for (const [a, out, high] of tips) {
    const from = [Math.cos(a) * R * out, tall * 0.5, Math.sin(a) * R * out];
    const top = [Math.cos(a) * R * out * 0.75, tall * high, Math.sin(a) * R * out * 0.75];
    const mid = [(from[0] + top[0]) / 2 + Math.cos(a) * R * 0.08, (from[1] + top[1]) / 2, (from[2] + top[2]) / 2 + Math.sin(a) * R * 0.08];
    sweep(flames, [from, mid, top], (t) => R * 0.5 * (1 - t) ** 0.75 + 0.005, sides);
  }
  for (let i = 0; i < flames.position.length / 3; i++) {
    flames.uv[i * 2 + 1] = Math.max(0.002, Math.min(0.998, 1 - flames.position[i * 3 + 1] / tall));
  }
  const at = (a, y) => {
    let r = 0.01;
    for (let k = 0; k + 1 < profile.length; k++) {
      const [r0, y0] = profile[k];
      const [r1, y1] = profile[k + 1];
      if (y >= y0 && y <= y1) r = r0 + ((r1 - r0) * (y - y0)) / Math.max(0.001, y1 - y0);
    }
    return [Math.cos(a) * r * lumps(a) * 1.01, y, Math.sin(a) * r * lumps(a) * 1.01];
  };
  const count = lod.seg > 0.5 ? 7 : 4;
  for (let k = 0; k < count; k++) {
    const a = s + (k / count) * TAU + random() * 0.3;
    const end = 0.42 + random() * 0.32;
    const path = [];
    for (let q = 0; q <= 6; q++) path.push(at(a + 0.25 * Math.sin(q), -0.1 + tall * end * (q / 6)));
    sweep(ribs, path, (t) => across * 0.034 * (1 - t * 0.7), 3);
  }
  const look = { color: picture, normal: 'Gen_Pod_Normal.png', tint: [1, 1, 1, 1], rough: 0.85 };
  return [
    { name: 'Body', look, opaque: true, mesh: body },
    { name: 'Flames', look, opaque: true, mesh: flames },
    { name: 'Ribs', look: { ...BARK, tint: [0.012, 0.012, 0.03, 1] }, opaque: true, mesh: ribs },
  ];
}

// A tree of bat's wings: a straight trunk running on into a spike, and four pairs of arched arms,
// each pair holding a dark membrane that frays into hanging strands.
export function wingTree({ across, tall, trunk }, lod) {
  const wood = newMesh();
  const wings = newMesh();
  // Four arms a quarter turn apart, an X seen from above, reaching the model's corners.
  const long = (across / 2) * 1.33;
  const head = tall * 0.68;
  const rise = tall * 0.21;
  const rings = Math.max(4, Math.round(9 * lod.seg));
  const stem = [];
  for (let k = 0; k <= rings; k++) stem.push([0, -0.8 + (tall + 0.8) * (k / rings), 0]);
  sweep(wood, stem, (t) => trunk * (1 - t) ** 0.8 + 0.01, Math.max(5, Math.round(11 * lod.seg)), { rib: 0.05, ribs: 7, wraps: 2 });
  foot(wood, trunk * 0.72, lod.seg, 0.8);
  const rows = Math.max(4, Math.round(11 * lod.seg));
  for (let w = 0; w < 4; w++) {
    const a = Math.PI / 4 + (w * Math.PI) / 2;
    const dir = [Math.cos(a), Math.sin(a)];
    const out = (r, y) => [dir[0] * r, y, dir[1] * r];
    // Each arm climbs from the trunk to its peak and hooks over at the end.
    const arm = (t) => out(long * t, head + rise * (Math.min(1, t / 0.86) ** 0.8 - 0.3 * Math.max(0, t - 0.86) / 0.14));
    const line = Array.from({ length: rows + 1 }, (_, k) => arm(k / rows));
    sweep(wood, line, (t) => trunk * 0.24 * (1 - t * 0.55), 6, { wraps: 1, rib: 0.16, ribs: 3 });
    // Its web hangs beneath it, longest toward the end, in the plane of the arm.
    const side = [-dir[1], dir[0]];
    const layers = lod.seg > 0.9 ? [trunk * 0.07, -trunk * 0.07] : [0];
    layers.forEach((shift, l) => {
      const base = wings.position.length / 3;
      for (let k = 0; k <= rows; k++) {
        const t = 0.06 + 0.94 * (k / rows);
        const top = arm(t);
        const hang = tall * (0.05 + 0.42 * t ** 1.3) * (1 - 0.3 * Math.max(0, t - 0.86) / 0.14);
        for (let r = 0; r <= 3; r++) {
          mesh3(wings, top[0] + side[0] * shift, top[1] - (hang * r) / 3, top[2] + side[1] * shift, side, (t * long) / 4.4 + w * 0.29 + l * 0.37, r / 3);
        }
      }
      for (let k = 0; k < rows; k++) {
        for (let r = 0; r < 3; r++) {
          const p = base + k * 4 + r;
          wings.index.push(p, p + 4, p + 1, p + 1, p + 4, p + 5);
        }
      }
    });
  }
  charRoots(wood, tall * 0.16, 0.42);
  return [
    { name: 'Bark', look: ALIEN_BARK, opaque: true, mesh: wood },
    { name: 'Membrane', look: { color: 'Gen_Wing.png', tint: [1, 1, 1, 1], cutoff: 0.4 }, mesh: wings },
  ];
}

// Chars the wood of `mesh` from the ground up to about `high`, unevenly round the trunk.
function charRoots(mesh, high, floor = 0.26) {
  shade(mesh, (up, y, x, z) => {
    const a = Math.atan2(z, x);
    const top = high * (1 + 0.16 * Math.sin(a * 5) + 0.1 * Math.sin(a * 11 + 1));
    const t = Math.max(0, Math.min(1, (y - top * 0.45) / (top * 0.55)));
    const g = floor + (1 - floor) * t * t * (3 - 2 * t);
    return [g, g * (0.96 + 0.04 * t), g * (0.92 + 0.08 * t)];
  });
}

function mesh3(mesh, x, y, z, side, u, v) {
  mesh.position.push(x, y, z);
  const n = unit([side[0], 0.5, side[1]]);
  mesh.normal.push(n[0], n[1], n[2]);
  mesh.uv.push(u, v);
}

const ALIEN_BARK = { color: 'Conifer_Bark.png', normal: 'Conifer_Bark_Normal.png', tint: [0.46, 0.31, 0.13, 1] };

// A tree of upright limbs rising from a splayed foot, each ending in a shaggy dark puff.
export function puffTree({ across, tall, trunk }, lod, random) {
  const wood = newMesh();
  const crown = newMesh();
  const R = across / 2;
  const a0 = random() * TAU;
  const fork = tall * 0.34;
  sweep(wood, [[0, -0.8, 0], [0, fork * 0.5, 0], [0, fork, 0]], (t) => trunk * (0.72 + 0.28 * (1 - t) + 0.55 * (1 - t) ** 4), Math.max(5, Math.round(12 * lod.seg)), { rib: 0.1, ribs: 5, wraps: 2 });
  foot(wood, trunk * 0.95, lod.seg, a0);
  const limbs = 5;
  for (let k = 0; k < limbs; k++) {
    const a = a0 + (k / limbs) * TAU + random() * 0.4;
    const r = R * (0.42 + random() * 0.32);
    const high = tall * (0.76 + 0.16 * ((k * 3) % limbs) / limbs);
    const at = (t) => [Math.cos(a) * r * t ** 0.8, fork * 0.8 + (high - fork * 0.8) * t, Math.sin(a) * r * t ** 0.8];
    const path = Array.from({ length: 6 }, (_, q) => at(q / 5));
    sweep(wood, path, (t) => trunk * 0.46 * (1 - t * 0.74), 5, { wraps: 1 });
    const puffs = Math.max(4, Math.round(16 * lod.keep));
    for (let c = 0; c < puffs; c++) {
      const t = 0.5 + 0.56 * random();
      const p = at(Math.min(1, t));
      const spread = across * 0.13 * (0.4 + 0.6 * Math.sin(Math.min(1, (t - 0.5) / 0.56) * Math.PI));
      const q = random() * TAU;
      cards(crown, [p[0] + Math.cos(q) * spread * random(), p[1] + (t > 1 ? tall * 0.05 : 0), p[2] + Math.sin(q) * spread * random()], across * 0.2 * lod.grow ** 0.7 * (0.8 + random() * 0.4), random);
    }
  }
  charRoots(wood, tall * 0.2);
  return [
    { name: 'Bark', look: ALIEN_BARK, opaque: true, mesh: wood },
    { name: 'Puffs', look: { color: 'Gen_Shag.png', tint: [1, 1, 1, 1], cutoff: 0.4 }, mesh: crown },
  ];
}

// An alien take on a Joshua tree: a dark trunk swollen like a bulb, forking into upturned arms, each
// carrying a round glossy clump.
export function clumpTree({ across, tall, trunk, leaf = [0.26, 0.5, 0.3, 1], bark = [0.2, 0.09, 0.055, 1] }, lod, random) {
  const wood = newMesh();
  const crown = newMesh();
  const sides = Math.max(5, Math.round(11 * lod.seg));
  const a0 = random() * TAU;
  const fork = tall * 0.3;
  const stem = Array.from({ length: 7 }, (_, k) => [(random() - 0.5) * trunk * 0.1 * (k / 6), -0.8 + (fork + 0.8) * (k / 6), (random() - 0.5) * trunk * 0.1 * (k / 6)]);
  // The trunk and its first limb are one tube, so no crack opens where they meet.
  const dir0 = unit([Math.cos(a0) * 0.08, 1, Math.sin(a0) * 0.08]);
  const mid0 = add(stem[6], dir0, tall * 0.1);
  const end0 = add(mid0, unit(add(dir0, [0, 1, 0], 0.42)), tall * 0.11);
  sweep(wood, [...stem, mid0, end0], (t) => {
    const k = t * 8;
    return k <= 6
      ? trunk * (0.52 + 0.8 * Math.sin(Math.PI * Math.min(1, 0.3 + (k / 6) * 0.85)) ** 3 * (1 - (k / 6) * 0.5))
      : trunk * 0.56 * (1 - ((k - 6) / 2) * 0.28);
  }, sides, { rib: 0.08, ribs: 6, wraps: 2, perMeter: 0.4 });
  foot(wood, trunk * 0.62, lod.seg, a0);
  const clump = (at, rim) => {
    const count = Math.max(6, Math.round(90 * lod.keep));
    for (let c = 0; c < count; c++) {
      const up = random() * 1.5 - 0.5;
      const a = random() * TAU;
      // Some of the leaves lie further in, so the clump is leaves all through.
      const o = Math.sqrt(Math.max(0, 1 - Math.min(1, up * up))) * rim * (c % 3 === 0 ? 0.55 : 1.04);
      cards(crown, [at[0] + Math.cos(a) * o, at[1] + up * rim * 0.88, at[2] + Math.sin(a) * o], rim * 0.56 * lod.grow ** 0.7, random);
    }
  };
  const arm = (from, dir, long, radius, level) => {
    const up = unit(add(dir, [0, 1, 0], 0.42));
    const mid = add(from, dir, long * 0.5);
    const end = add(mid, up, long * 0.55);
    // A limb starts inside the one it grows from, so its foot shows no gap; the first is the trunk's own.
    if (level < 2) sweep(wood, [add(from, dir, -radius), mid, end], (t) => radius * (1 - t * 0.28), Math.max(4, sides - 3), { wraps: 1, perMeter: 0.5 });
    if (level === 0) {
      clump(add(end, [0, across * 0.07, 0]), across * (0.12 + random() * 0.05));
      return;
    }
    const forks = level === 2 ? 3 : 2;
    const a1 = random() * TAU;
    for (let k = 0; k < forks; k++) {
      const a = a1 + (k / forks) * TAU;
      arm(end, unit([Math.cos(a), 0.4 + random() * 0.4, Math.sin(a)]), long * (0.72 + random() * 0.14), radius * 0.66, level - 1);
    }
  };
  arm(stem[6], unit([Math.cos(a0) * 0.08, 1, Math.sin(a0) * 0.08]), tall * 0.2, trunk * 0.56, 2);
  return [
    { name: 'Bark', look: { ...ALIEN_BARK, tint: bark }, opaque: true, mesh: wood },
    { name: 'Leaves', look: { color: 'Leaves_oak.png', tint: leaf, cutoff: 0.3 }, mesh: crown },
  ];
}

// A tree grown along a measured skeleton, in the world's axes (x east, y north, z up, metres): `trunk`
// and each of `limbs` are [x, y, z, radius] points (the trunk's first points make its flare), and each of
// `clumps` is a leaf mass [x, y, z, half sizes x, y, z, and optionally the highest a card may reach].
export function fittedTree({ trunk, limbs, clumps, leaf = [0.26, 0.5, 0.3, 1], bark = [0.2, 0.09, 0.055, 1] }, lod, random) {
  const wood = newMesh();
  const crown = newMesh();
  const sides = Math.max(5, Math.round(11 * lod.seg));
  const at = ([x, y, z]) => [x, z, -y];
  // Far off, every other measured ring is enough.
  const thin = (pts) => (lod.seg >= 0.6 ? pts : pts.filter((_, i) => i % 2 === 0 || i === pts.length - 1));
  const tube = (all, n, opts) => {
    const pts = thin(all);
    sweep(wood, pts.map(at), (t) => pts[Math.round(t * (pts.length - 1))][3], n, opts);
  };
  tube(trunk, sides, { rib: 0.08, ribs: 6, wraps: 2, perMeter: 0.4 });
  for (const l of limbs) tube(l, Math.max(4, sides - 4), { wraps: 1, perMeter: 0.5 });
  for (const [x, y, z, sx, sy, sz, top = Infinity] of clumps) {
    const count = Math.max(8, Math.round(40 * lod.keep * Math.cbrt(sx * sy * sz)));
    const size = Math.min(sx, sy, sz) * 0.55 * lod.grow ** 0.7;
    for (let c = 0; c < count; c++) {
      // Most cards lie near the mass's skin, some further in, so it is leaves all through.
      const u = random() * 2 - 1;
      const a = random() * TAU;
      const s = Math.sqrt(1 - u * u) * (c % 3 === 0 ? 0.45 : 0.82);
      const h = Math.min(z + u * sz * 0.82, top - size * 0.5);
      cards(crown, at([x + Math.cos(a) * s * sx, y + Math.sin(a) * s * sy, h]), size, random);
    }
  }
  return [
    { name: 'Bark', look: { ...ALIEN_BARK, tint: bark }, opaque: true, mesh: wood },
    { name: 'Leaves', look: { color: 'Leaves_oak.png', tint: leaf, cutoff: 0.3 }, mesh: crown },
  ];
}

// A pod's whole skin by height: furred husk, its zigzag edge, then blotched flesh of `low` to
// `high`, and at the very top `tip`.
function podSkin(seed, low, high, tip) {
  const noise = noiseOf(seed);
  return () => png((u, v) => {
    const up = 1 - v;
    const tooth = Math.abs(((u * 4 + 0.3) % 1) - 0.5) * 2;
    const line = 0.3 + 0.2 * tooth + (noise(u, 0.5) - 0.5) * 0.04;
    if (up < line) {
      const fur = 0.58 + 0.62 * noise(u * 3, v * 0.5) * Math.abs(Math.sin(u * TAU * 46 + noise(u, v) * 7));
      const edge = Math.max(0, 1 - (line - up) / 0.035);
      const g = fur * (1 - 0.82 * edge) * (0.68 + 0.5 * up);
      return [g * 0.42, g * 0.28, g * 0.3, 1];
    }
    // Blotched flesh, split by soft wandering creases, with fine fibres running up it.
    const warp = noise(u * 2 + 0.3, v * 2) * 0.09;
    const blotch = noise(u * 3 + warp, v * 2 + warp);
    const crease = Math.min(1, (Math.abs(noise(u * 2 + warp, v * 2 - warp) - 0.5) * 2) / 0.09);
    const fibre = 0.86 + 0.14 * Math.sin(u * TAU * 24 + noise(u, v) * 7);
    const spot = noise(u * 4, v * 4) > 0.64 ? 0.22 : 0;
    const c = mixed(low, high, Math.min(1, Math.max(0, (blotch - 0.34) * 2.6) + spot));
    const g = (0.2 + 0.8 * crease) * fibre * Math.min(1, Math.max(0.16, (up - line) / 0.035));
    const out = [c[0] * g, c[1] * g, c[2] * g, 1];
    const t = Math.max(0, Math.min(1, (up - 0.84) / 0.08));
    return [mix(out[0], tip[0], t), mix(out[1], tip[1], t), mix(out[2], tip[2], t), 1];
  });
}

PICTURES['Gen_Pod_Crimson.png'] = podSkin(83, [0.22, 0.03, 0.09], [0.72, 0.1, 0.27], [0.33, 0.25, 0.22]);
PICTURES['Gen_Pod_Amber.png'] = podSkin(89, [0.3, 0.2, 0.04], [0.88, 0.5, 0.08], [0.34, 0.46, 0.17]);
PICTURES['Gen_Wing.png'] = () => {
  const noise = noiseOf(97);
  const wander = noiseOf(101);
  return png((u, v) => {
    // A dark web between the arms, that frays below them into wisps: clumps of their own lengths,
    // each thinning and wandering toward its end.
    const reach = 0.46 + 0.72 * noise(u * 8, 0.3) ** 1.2;
    const f = Math.max(0, (v - 0.2) / Math.max(0.05, reach - 0.2));
    const x = u + (wander(u * 3, v * 2) - 0.5) * 0.05 * (0.3 + f);
    const wisp = Math.abs(Math.sin(x * TAU * 37));
    const clump = noise(x * 12, v * 3);
    const hole = v < 0.2 && noise(u * 16, v * 16) > 0.76;
    const gone = hole || f >= 1 || wisp > 1 - f * 0.58 || clump < 0.16 + f * 0.2;
    const g = 0.5 + 1.1 * noise(u * 16, v * 8);
    return [g * 0.1, g * 0.11, g * 0.27, gone ? 0 : 1];
  }, 0.9);
};
PICTURES['Gen_Shag.png'] = () => {
  const noise = noiseOf(103);
  return png((u, v) => {
    const dx = u - 0.5;
    const dy = v - 0.5;
    const a = Math.atan2(dy, dx);
    const r = Math.hypot(dx, dy) * 2;
    const spikes = 0.52 + 0.46 * Math.abs(Math.sin(a * 13 + noise(u, v) * 3)) ** 3 + 0.14 * noise(u * 2, v * 2);
    const strand = Math.abs(Math.sin(a * 41)) > 0.45 || r < 0.32;
    const g = 0.75 + 0.5 * noise(u * 3, v * 3);
    return [g * 0.2, g * 0.2, g * 0.42, r < spikes && strand ? 1 : 0];
  });
};

// A stem through `path`, flared at its foot.
function stemOf(mesh, path, radius, lod, picture = {}) {
  sweep(mesh, path, (t) => radius * (0.7 + 0.8 * (1 - t) ** 5), Math.max(4, Math.round(8 * lod.seg)), { wraps: 1, perMeter: 0.8, ...picture });
}

function curved(from, a, lean, high, rows) {
  return Array.from({ length: rows + 1 }, (_, k) => {
    const t = k / rows;
    return [from[0] + Math.cos(a) * lean * t * t, from[1] + (high - from[1]) * t, from[2] + Math.sin(a) * lean * t * t];
  });
}

// A knobbed stalk carrying an open blossom, and long curling feelers rising from its heart.
export function blossom({ across, tall, petal: picture }, lod, random) {
  const stalk = newMesh();
  const petals = newMesh();
  const feelers = newMesh();
  const a0 = random() * TAU;
  const rows = Math.max(4, Math.round(9 * lod.seg));
  const path = curved([0, -0.3, 0], a0, across * 0.06, tall * 0.68, rows);
  const girth = across * 0.075;
  sweep(stalk, path, (t) => girth * (0.72 + 1.2 * (1 - t) ** 4 + 0.26 * Math.sin(t * 27)), Math.max(5, Math.round(10 * lod.seg)), { wraps: 2, perMeter: 2 });
  const head = path[rows];
  const count = lod.seg > 0.5 ? 6 : 4;
  for (let i = 0; i < count; i++) {
    const a = a0 + (i / count) * TAU + random() * 0.3;
    const long = across * 0.46 * (0.85 + random() * 0.3);
    ribbon(petals, arch(head, a, long, 1.7, 1.05, Math.max(3, rows - 3)), (t) => long * 0.56 * Math.sin(Math.PI * (0.12 + 0.82 * t)), WHOLE, [0, 1, 0], 0.16);
  }
  // Two stout feelers rise near upright from its heart, then hook out and down to a purple point.
  const tips = newMesh();
  const steps = Math.max(6, Math.round(12 * lod.seg));
  for (let i = 0; i < 2; i++) {
    const a = a0 + i * Math.PI + 0.9;
    const reach = across * 0.42;
    const curl = Array.from({ length: steps + 1 }, (_, k) => {
      const t = k / steps;
      const out = reach * (0.08 * t + 0.92 * Math.max(0, (t - 0.45) / 0.55) ** 1.3);
      const up = head[1] + (tall * 1.12 - head[1]) * Math.sin(Math.min(1, t / 0.62) * Math.PI * 0.5) - tall * 0.26 * Math.max(0, (t - 0.68) / 0.32) ** 1.5;
      return [head[0] + Math.cos(a) * out, up, head[2] + Math.sin(a) * out];
    });
    const cut = Math.round(steps * 0.66);
    sweep(feelers, curl.slice(0, cut + 1), (t) => across * 0.034 * (1 - t * 0.45), Math.max(4, Math.round(6 * lod.seg)));
    sweep(tips, curl.slice(cut), (t) => across * 0.034 * 0.55 * (1 - t) + 0.002, Math.max(4, Math.round(6 * lod.seg)));
  }
  return [
    { name: 'Stalk', look: generated('Gen_Stem.png', [0.72, 0.56, 0.1, 1]), opaque: true, mesh: stalk },
    { name: 'Petals', look: { color: picture, tint: [1, 1, 1, 1], cutoff: 0.4 }, mesh: petals },
    { name: 'Feelers', look: generated('Gen_Stem.png', [0.05, 0.045, 0.06, 1]), opaque: true, mesh: feelers },
    { name: 'Tips', look: generated('Gen_Stem.png', [0.36, 0.08, 0.42, 1]), opaque: true, mesh: tips },
  ];
}

// A banded stalk with three great spade-shaped blades hanging from its tip.
export function bladed({ across, tall, leaf, stalkTint = [0.3, 0.26, 0.1, 1] }, lod, random) {
  const stalk = newMesh();
  const blades = newMesh();
  const a0 = random() * TAU;
  const rows = Math.max(3, Math.round(7 * lod.seg));
  const path = curved([0, -0.3, 0], a0, across * 0.12, tall * 0.86, rows);
  sweep(stalk, path, (t) => across * 0.2 * (0.42 + 0.8 * (1 - t) ** 3), Math.max(4, Math.round(8 * lod.seg)), { wraps: 2, perMeter: 1 });
  // The blades meet in a peak over the stalk's tip, hiding it, and hang nearly straight down.
  const head = add(path[rows], [0, tall * 0.13, 0]);
  const leafRows = Math.max(4, Math.round(10 * lod.seg));
  for (let i = 0; i < 3; i++) {
    const a = a0 + i * 2.09 + (random() - 0.5) * 0.5;
    const reach = across * (0.4 + 0.1 * random());
    const drop = tall * (0.72 - i * 0.08);
    const spine = Array.from({ length: leafRows + 1 }, (_, k) => {
      const t = k / leafRows;
      const out = reach * Math.sin(Math.min(1, t * 1.25) * (Math.PI / 2));
      return [head[0] + Math.cos(a) * out, head[1] - drop * t ** 1.3, head[2] + Math.sin(a) * out];
    });
    const wide = across * (1.0 + 0.15 * random());
    ribbon(blades, spine, (t) => wide * (t < 0.38 ? 0.04 + 0.96 * Math.sin((t / 0.38) * (Math.PI / 2)) : ((1 - t) / 0.62) ** 0.85), WHOLE, [Math.cos(a), 0.3, Math.sin(a)]);
  }
  return [
    { name: 'Stalk', look: generated('Gen_PalmBark.png', stalkTint), opaque: true, mesh: stalk },
    { name: 'Blades', look: { color: 'Gen_Mottled.png', tint: leaf, cutoff: 0.4 }, mesh: blades },
  ];
}

// A flat star of spotted paddles in two layers, hugging the ground.
export function star({ across, tall, tint }, lod, random) {
  const crown = newMesh();
  const rows = Math.max(3, Math.round(5 * lod.seg));
  for (const [count, reach, rise, turn] of [[9, 1, 0.35, 0], [7, 0.72, 0.85, 0.4]]) {
    for (let i = 0; i < count; i++) {
      const a = turn + (i / count) * TAU + random() * 0.15;
      const long = (across / 2) * reach * (0.9 + random() * 0.15);
      ribbon(crown, arch([0, -0.05, 0], a, long, rise + ((tall * 0.5) / long) * reach, 0.4, rows), () => long * 0.42, WHOLE, [0, 1, 0], 0.1);
    }
  }
  return [{ name: 'Paddles', look: { color: 'Gen_Paddle.png', tint, cutoff: 0.4, rough: 0.6 }, mesh: crown }];
}

// A soft banded bulb, crowned with a ring of spikes.
export function anemone({ across, tall, tint }, lod, random) {
  const bulb = newMesh();
  const spikes = newMesh();
  const R = across / 2;
  const high = tall * 0.8;
  const s = random() * TAU;
  lathe(bulb, [[0.01, -0.3], [R * 0.74, -0.05], [R, high * 0.3], [R * 0.98, high * 0.66], [R * 0.72, high * 0.92], [R * 0.36, high], [0.01, high]], Math.max(7, Math.round(16 * lod.seg)), (a) => 1 + 0.06 * Math.cos(3 * a + s) + 0.03 * Math.cos(7 * a), (r, a, y) => [a / TAU, Math.max(0.01, Math.min(0.99, 1 - y / high + 0.12 * Math.sin(a * 3 + s) * 0.3))]);
  const count = lod.seg > 0.5 ? 18 : 9;
  for (let k = 0; k < count; k++) {
    const a = (k / count) * TAU + random() * 0.2;
    const r = R * (0.34 + 0.26 * (k % 2));
    const from = [Math.cos(a) * r, high * 0.92, Math.sin(a) * r];
    const to = [Math.cos(a) * r * 1.2, tall * (0.92 + random() * 0.08), Math.sin(a) * r * 1.2];
    sweep(spikes, [from, to], (t) => across * 0.032 * (1 - t) + 0.004, 3);
  }
  return [
    { name: 'Bulb', look: generated('Gen_Bands.png', tint, { rough: 0.45 }), opaque: true, mesh: bulb },
    { name: 'Spikes', look: generated('Gen_Stem.png', tint), opaque: true, mesh: spikes },
  ];
}

// A tangle of thin crooked twigs, in `clumps` clumps, each forking on its way up.
export function tuft({ across, tall, tint, clumps = 1, blades = 70, splay = 0.08 }, lod, random) {
  const twigs = newMesh();
  const each = Math.max(5, Math.round(blades * 1.8 * lod.seg ** 1.4));
  const girth = lod.grow ** 0.8 * Math.max(0.009, tall * 0.0074);
  const rows = lod.seg > 0.6 ? 4 : 3;
  for (let c = 0; c < clumps; c++) {
    const a1 = random() * TAU;
    const off = clumps > 1 ? (across / 2) * 0.68 : 0;
    const ring = (c / clumps) * TAU + a1 * 0.1;
    const at = [Math.cos(ring) * off, -0.12, Math.sin(ring) * off];
    const span = clumps > 1 ? across * 0.11 : across / 2;
    for (let i = 0; i < each; i++) {
      const a = random() * TAU;
      const r = span * Math.sqrt(random()) * 0.76;
      const from = [at[0] + Math.cos(a) * r, -0.12, at[2] + Math.sin(a) * r];
      const high = tall * (0.3 + 0.62 * random() ** 1.5);
      const out = span * (0.05 + splay * (0.5 + random()));
      const path = [from];
      let dx = 0;
      let dz = 0;
      for (let q = 1; q <= rows; q++) {
        const t = q / rows;
        dx += (random() - 0.5) * span * 0.3;
        dz += (random() - 0.5) * span * 0.3;
        path.push([from[0] + Math.cos(a) * out * t * t + dx, from[1] + (high + 0.12) * t, from[2] + Math.sin(a) * out * t * t + dz]);
      }
      sweep(twigs, path, (t) => girth * (1 - t * 0.75), 3, { wraps: 1, perMeter: 2.2 });
      if (lod.seg > 0.6) {
        for (let f = 0; f < 2; f++) {
          const b = random() * TAU;
          const fork = path[1 + Math.floor(random() * (rows - 1))];
          const mid = add(fork, [Math.cos(b), 0.7, Math.sin(b)], tall * (0.05 + 0.08 * random()));
          const tip = add(mid, [Math.cos(b + 0.8), 1.2, Math.sin(b + 0.8)], tall * (0.03 + 0.08 * random()));
          sweep(twigs, [fork, mid, tip], (t) => girth * 0.6 * (1 - t * 0.7), 3, { wraps: 1, perMeter: 2.2 });
        }
      }
    }
  }
  return [{ name: 'Twigs', look: generated('Gen_Stem.png', tint), opaque: true, mesh: twigs }];
}

// A low, shaggy bush of arching ragged fronds, its lowest hanging to the ground.
export function frond({ across, tall, tint = [1, 1, 1, 1], fronds = 42 }, lod, random) {
  const crown = newMesh();
  const core = newMesh();
  const count = Math.max(6, Math.round(fronds * lod.seg));
  const rows = Math.max(2, Math.round(6 * lod.seg));
  for (let i = 0; i < count; i++) {
    const a = (i * 2.4) + random() * 0.5;
    const up = i / (count - 1);
    const from = [Math.cos(a) * across * 0.05, tall * (0.14 + 0.3 * up), Math.sin(a) * across * 0.05];
    const long = (across / 2) * (0.84 + 0.2 * random()) * (1.08 - 0.2 * up);
    ribbon(crown, arch(from, a, long, 0.15 + 0.95 * up + 0.2 * random(), 1 + 0.4 * up, rows), (t) => long * 0.62 * lod.grow ** 0.5 * (1 - 0.2 * t), WHOLE, [0, 1, 0], 0.16);
    if (lod.seg > 0.5) sweep(core, [[from[0] * 0.3, -0.1, from[2] * 0.3], from], () => across * 0.016, 3, { wraps: 1 });
  }
  return [
    { name: 'Fronds', look: { color: 'Gen_Frond.png', tint, cutoff: 0.4 }, mesh: crown },
    { name: 'Core', look: generated('Gen_Stem.png', [0.22, 0.13, 0.08, 1]), opaque: true, mesh: core },
  ];
}

// `parts` laid into `into` by name, moved by `at` and scaled by `scale` about their foot.
function gather(into, parts, at, scale) {
  for (const p of parts) {
    let g = into.find((q) => q.name === p.name);
    if (!g) {
      g = { ...p, mesh: newMesh() };
      into.push(g);
    }
    const base = g.mesh.position.length / 3;
    for (let i = 0; i < p.mesh.position.length; i += 3) {
      g.mesh.position.push(at[0] + p.mesh.position[i] * scale, at[1] + p.mesh.position[i + 1] * scale, at[2] + p.mesh.position[i + 2] * scale);
    }
    g.mesh.normal.push(...p.mesh.normal);
    g.mesh.uv.push(...p.mesh.uv);
    if (p.mesh.color) (g.mesh.color ??= []).push(...p.mesh.color);
    g.mesh.index.push(...p.mesh.index.map((k) => k + base));
  }
  return into;
}

// A fern: fronds of the leaf sheet's fern arching up and out from one crown, the inner ones
// steepest.
export function fern({ across, tall, fronds = 16, tint = [1, 1, 0.82, 1] }, lod, random) {
  const crown = newMesh();
  const count = Math.max(5, Math.round(fronds * lod.seg));
  const rows = Math.max(3, Math.round(7 * lod.seg));
  for (let i = 0; i < count; i++) {
    const a = i * 2.4 + random() * 0.4;
    const inner = 1 - i / count;
    const long = (across / 2) * (0.78 + 0.27 * random());
    const rise = Math.min(4, (tall / long) * (0.55 + 0.85 * inner));
    const droop = 0.5 + 0.6 * (1 - inner);
    ribbon(crown, arch([0, -0.03, 0], a, long, rise, droop, rows), (t) => long * 0.56 * lod.grow ** 0.5 * (0.55 + 0.45 * Math.sin(Math.PI * Math.min(1, t * 1.2))), FERN, [0, 1, 0], 0.14);
  }
  return [{ name: 'Fronds', look: leaves(tint), mesh: crown }];
}

// A clump of `count` ferns over a patch `across` wide, the middle one tallest.
export function ferns({ across, tall, count = 5, tint }, lod, random) {
  const out = [];
  const n = Math.max(2, Math.round(count * (lod.seg > 0.5 ? 1 : 0.6)));
  for (let k = 0; k < n; k++) {
    const a = k * 2.4 + random() * 0.6;
    const r = k === 0 ? 0 : across * (0.18 + 0.2 * random());
    const scale = k === 0 ? 1 : 0.62 + 0.26 * random();
    const one = fern({ across: across * 0.45, tall, tint }, lod, random);
    gather(out, one, [Math.cos(a) * r, 0, Math.sin(a) * r], scale);
  }
  return out;
}

// A few tall stems, each holding one trumpet of `petal` petals, over strap leaves at their foot.
export function lilies({ across, tall, stems = 3, petal: picture }, lod, random) {
  const stalks = newMesh();
  const petals = newMesh();
  const hearts = newMesh();
  const blades = newMesh();
  const rows = Math.max(3, Math.round(8 * lod.seg));
  const sides = Math.max(3, Math.round(6 * lod.seg));
  for (let s = 0; s < stems; s++) {
    const a = s * 2.2 + random() * 0.8;
    const high = tall * (0.78 + 0.18 * random()) * (s === 0 ? 1 : 0.88);
    const lean = across * (0.18 + 0.12 * random());
    const path = curved([Math.cos(a) * across * 0.04, -0.1, Math.sin(a) * across * 0.04], a, lean, high, rows);
    sweep(stalks, path, (t) => across * 0.022 * (1.2 - 0.5 * t), sides, { wraps: 1, perMeter: 3 });
    // The trumpet opens up and out, its six petals curling back at their tips.
    const head = path[rows];
    const face = a + 0.3;
    const count = lod.seg > 0.5 ? 6 : 4;
    for (let i = 0; i < count; i++) {
      const b = face + (i / count) * TAU;
      const long = across * (0.24 + 0.05 * random());
      ribbon(petals, arch(head, b, long, 1.15, 1.25, Math.max(3, rows - 3)), (t) => long * 0.42 * Math.sin(Math.PI * (0.1 + 0.85 * t)), WHOLE, [0, 1, 0], 0.18);
    }
    if (lod.seg > 0.4) {
      for (let i = 0; i < 4; i++) {
        const b = face + i * 1.6;
        const tip = add(head, [Math.cos(b) * across * 0.05, across * 0.16, Math.sin(b) * across * 0.05]);
        sweep(hearts, [head, tip], () => across * 0.006, 3);
      }
    }
  }
  const leafCount = Math.max(4, Math.round(9 * lod.seg));
  for (let i = 0; i < leafCount; i++) {
    const a = i * 2.4 + random() * 0.5;
    const long = tall * (0.32 + 0.16 * random());
    ribbon(blades, arch([0, -0.05, 0], a, long, 1.6, 1.1, Math.max(3, rows - 2)), (t) => long * 0.13 * (1 - t * 0.8), LONG, [0, 1, 0]);
  }
  return [
    { name: 'Stalks', look: generated('Gen_Stem.png', [0.22, 0.46, 0.16, 1]), opaque: true, mesh: stalks },
    { name: 'Petals', look: { color: picture, tint: [1, 1, 1, 1], cutoff: 0.4 }, mesh: petals },
    { name: 'Hearts', look: generated('Gen_Stem.png', [0.9, 0.72, 0.2, 1]), opaque: true, mesh: hearts },
    { name: 'Leaves', look: leaves([0.36, 0.6, 0.3, 1]), mesh: blades },
  ];
}

// A lupin's spike: a stalk thick with small `petal` flowers over its upper part, smaller toward
// the tip, from a ring of fingered leaves at its foot.
export function spike({ across, tall, petal: picture }, lod, random) {
  const stalk = newMesh();
  const florets = newMesh();
  const blades = newMesh();
  const a0 = random() * TAU;
  const rows = Math.max(4, Math.round(10 * lod.seg));
  const path = curved([0, -0.1, 0], a0, across * 0.08, tall, rows);
  sweep(stalk, path, (t) => across * 0.05 * (1.3 - 0.8 * t), Math.max(3, Math.round(6 * lod.seg)), { wraps: 1, perMeter: 3 });
  // Whorls of florets from a quarter of the way up to near the tip.
  const whorls = Math.max(6, Math.round(28 * lod.seg));
  for (let w = 0; w < whorls; w++) {
    const t = 0.25 + 0.72 * (w / (whorls - 1));
    const k = t * rows;
    const lo = path[Math.floor(k)];
    const hi = path[Math.min(rows, Math.ceil(k))];
    const f = k - Math.floor(k);
    const at = [lo[0] + (hi[0] - lo[0]) * f, lo[1] + (hi[1] - lo[1]) * f, lo[2] + (hi[2] - lo[2]) * f];
    const size = across * 0.34 * (1.2 - 0.85 * (t - 0.25) / 0.72) * (0.85 + 0.3 * random());
    const around = lod.seg > 0.5 ? 6 : 4;
    for (let i = 0; i < around; i++) {
      const b = a0 + w * 0.7 + (i / around) * TAU + (random() - 0.5) * 0.6;
      ribbon(florets, arch(at, b, size, 0.7, 0.8, 2), (u) => size * 0.95 * Math.sin(Math.PI * (0.15 + 0.8 * u)), WHOLE, [0, 1, 0], 0.22);
    }
  }
  // Fingered leaves lying out from the foot, each a fan of narrow leaflets.
  const fans = Math.max(3, Math.round(6 * lod.seg));
  for (let i = 0; i < fans; i++) {
    const a = a0 + (i / fans) * TAU + random() * 0.4;
    const reach = across * (0.32 + 0.1 * random());
    const at = [Math.cos(a) * reach * 0.6, tall * 0.08, Math.sin(a) * reach * 0.6];
    sweep(stalk, [[0, -0.02, 0], at], () => across * 0.012, 3);
    const fingers = lod.seg > 0.5 ? 7 : 4;
    for (let j = 0; j < fingers; j++) {
      const b = a + (j - (fingers - 1) / 2) * 0.42;
      const long = reach * 0.55;
      ribbon(blades, arch(at, b, long, 0.25, 0.6, 3), (t) => long * 0.24 * Math.sin(Math.PI * (0.08 + 0.84 * t)), LONG, [0, 1, 0]);
    }
  }
  return [
    { name: 'Stalk', look: generated('Gen_Stem.png', [0.26, 0.42, 0.18, 1]), opaque: true, mesh: stalk },
    { name: 'Florets', look: { color: picture, tint: [1, 1, 1, 1], cutoff: 0.4 }, mesh: florets },
    { name: 'Leaves', look: leaves([0.3, 0.52, 0.26, 1]), mesh: blades },
  ];
}

// A bed of embers lying `rise` over its foot: a shallow mound heaped with lumps of coal. Its
// colour's alpha marks it to the shader, which glows it from the picture's red.
export function emberBed({ across, rise, tall = 0.12 }, lod, random) {
  const bed = newMesh();
  const R = across / 2;
  const sides = Math.max(8, Math.round(22 * lod.seg));
  const uvOf = (r, a) => [0.5 + (0.48 * r * Math.cos(a)) / R, 0.5 + (0.48 * r * Math.sin(a)) / R];
  lathe(bed, [[R, rise - 0.02], [R * 0.75, rise + tall * 0.55], [R * 0.4, rise + tall * 0.9], [0.01, rise + tall]], sides, () => 1, uvOf);
  const lumps = Math.max(8, Math.round(50 * lod.seg ** 1.5));
  for (let i = 0; i < lumps; i++) {
    const a = random() * TAU;
    const r = R * 0.92 * Math.sqrt(random());
    const y = rise + tall * (1 - (r / R) ** 2) * 0.8;
    const size = R * (0.07 + random() * 0.09);
    const c = [Math.cos(a) * r, y, Math.sin(a) * r];
    nodule(bed, c, size, random, 5);
  }
  return [{ name: 'Embers', look: generated('Gen_Ember.png', [1, 1, 1, 0.25]), opaque: true, mesh: bed }];
}

// A heap of straw: a broad, lumpy mound sloping to the floor, its top a little off its middle and its
// edge uneven. The straw is in its picture, with a few strands sticking out of its wall and shoulders and
// lying round its foot. Its tint is linear, as glTF's colour factor is: retail's golden straw over the
// picture's pale straw. It gives off no light of its own: retail's hay is lit like the ground round it.
// `foot`, when given, is the radius its mound stops at, with a steep wall under it, as retail's barrel does.
// `slope` and `round` shape its profile (higher `slope` keeps it full further out, `round` under 1
// softens its shoulders), `lumpy` scales its lumps, `ragged` how uneven its edge is, `aside` how far
// its top sits off its middle and `straws` how many strands stick out.
export function haystack({ across, tall, foot, slope = 2.2, round = 0.8, lumpy = 1, ragged = 1, aside = 0.12, straws = 1, tint = [0.87, 0.7, 0.23, 1], heapTint = [0.74, 0.67, 0.36, 1] }, lod, random) {
  const mound = newMesh();
  const straw = newMesh();
  const R = across / 2;
  const a0 = random() * TAU;
  const lumps = noiseOf(217);
  const edge = (a) => 0.86 + ragged * (0.08 * Math.sin(a * 2 + a0) + 0.05 * Math.sin(a * 5 + a0 * 3));
  // The top sits off the middle, toward angle a0.
  const top = [Math.cos(a0) * R * aside, Math.sin(a0) * R * aside];
  const footAt = (a) => foot * (edge(a) / 0.86);
  const height = (x, z, whole = false) => {
    const a = Math.atan2(z, x);
    if (foot && !whole && Math.hypot(x, z) > footAt(a) * 1.005) return 0;
    const r = Math.hypot(x - top[0], z - top[1]) / (R * edge(a));
    const dome = Math.max(0, 1 - r ** slope) ** round;
    const lump = 1 + lumpy * (0.22 * (lumps(x * 0.9 + 3.1, z * 0.9 + 1.7) - 0.5) + 0.1 * (lumps(x * 2.3, z * 2.3) - 0.5));
    return tall * dome * lump;
  };
  const surface = (x, z) => {
    const e = 0.02;
    return unit([-(height(x + e, z, true) - height(x - e, z, true)) / (2 * e), 1, -(height(x, z + e, true) - height(x, z - e, true)) / (2 * e)]);
  };
  const rings = Math.max(6, Math.round(14 * lod.seg));
  const sides = Math.max(10, Math.round(30 * lod.seg));
  const wall = foot ? 2 : 0;
  const base = mound.position.length / 3;
  // The dome's rings, then (with a `foot`) the lip again and rows down its wall, and last a skirt tucked under the floor.
  const rows = rings + (foot ? wall + 2 : 1);
  for (let k = 0; k < rows; k++) {
    for (let j = 0; j <= sides; j++) {
      const a = (j / sides) * TAU;
      let x, y, z, n, u, v;
      if (k < rings) {
        const reach = (k / (rings - 1)) ** 0.8;
        const r = (foot ? footAt(a) : R * edge(a)) * reach;
        x = Math.cos(a) * r + top[0] * (1 - reach);
        z = Math.sin(a) * r + top[1] * (1 - reach);
        y = height(x, z);
        n = surface(x, z);
        [u, v] = [x / 1.1, z / 1.1];
      } else if (foot) {
        // Down the wall, tucking in a little; the picture is unrolled outward from the lip.
        const rim = footAt(a);
        const w = k - rings;
        const lip = height(Math.cos(a) * rim, Math.sin(a) * rim);
        const t = w / (wall + 1);
        const r = rim * (1 - 0.08 * t);
        x = Math.cos(a) * r;
        z = Math.sin(a) * r;
        y = lip * (1 - t) - 0.04 * t;
        n = unit([Math.cos(a), -0.1, Math.sin(a)]);
        [u, v] = [(Math.cos(a) * (rim + lip - y)) / 1.1, (Math.sin(a) * (rim + lip - y)) / 1.1];
      } else {
        const r = R * edge(a) * 1.04;
        x = Math.cos(a) * r;
        z = Math.sin(a) * r;
        y = -0.04;
        n = surface(x, z);
        [u, v] = [x / 1.1, z / 1.1];
      }
      mound.position.push(x, y, z);
      mound.normal.push(...n);
      mound.uv.push(u, v);
    }
  }
  const row = sides + 1;
  for (let k = 0; k < rows - 1; k++) {
    for (let j = 0; j < sides; j++) {
      const p = base + k * row + j;
      // Wound to face out and up, as its normals do; two-sided, a mound wound inward is lit from behind.
      mound.index.push(p, p + 1, p + row, p + 1, p + row + 1, p + row);
    }
  }
  // Bunches of straw sticking out of the heap where they show against the sky and the floor: its wall and
  // shoulders, and loose straw round its foot. Each bunch is a card of a few straws (Gen_StrawCard.png),
  // crossed where it sticks out and lying flat on the floor.
  const span = foot ? (foot * 2) / 0.89 : across;
  const strands = Math.max(16, Math.round(120 * straws * (span / 3.3) ** 2 * lod.seg ** 1.5));
  const wide = () => 0.07 + random() * 0.05;
  let laid = 0;
  const bunch = (path, w, flat) => {
    const width = (t) => w * (1 - t * 0.3);
    if (flat) return ribbon(straw, path, width, WHOLE, [0, 1, 0], 0);
    const along = unit(add(path[path.length - 1], path[0], -1));
    const side = Math.abs(along[1]) > 0.95 ? [1, 0, 0] : unit(cross(along, [0, 1, 0]));
    ribbon(straw, path, width, WHOLE, unit(cross(side, along)), 0);
    ribbon(straw, path, width, WHOLE, side, 0);
  };
  const stick = (from, out, long, lift, hang, rise = 0.25) => {
    const turn = random() * TAU;
    const d0 = unit(add(add([Math.cos(turn), 0, Math.sin(turn)], out, rise), [0, -hang, 0]));
    const p1 = add(add(from, d0, long * 0.5), out, lift * 0.6);
    const d1 = unit(add(add(d0, [0, -0.4, 0]), [(random() - 0.5) * 0.6, 0, (random() - 0.5) * 0.6]));
    const p2 = add(add(p1, d1, long * 0.5), out, lift * 0.4);
    const root = add(from, out, -0.02);
    const tip = [p2[0], Math.max(0.01, p2[1]), p2[2]];
    bunch([root, add(root, add(tip, root, -1), 0.5), tip], wide(), false);
  };
  for (let i = 0; i < strands; i++) {
    const a = random() * TAU;
    const kind = random();
    const rim = foot ? footAt(a) : R * edge(a) * 0.95;
    const long = 0.2 + random() * 0.35;
    if (kind < 0.25) {
      // Loose straw lying round the foot.
      const r = rim * (0.98 + random() * 0.3);
      const turn = random() * TAU;
      const x = Math.cos(a) * r;
      const z = Math.sin(a) * r;
      // Each flat card at its own height, 2 mm apart, so crossing straws never share one.
      const y = 0.012 + 0.002 * (laid++ % 10);
      const mid = [x + Math.cos(turn) * long * 0.5, y, z + Math.sin(turn) * long * 0.5];
      bunch([[x, y, z], mid, [mid[0] + Math.cos(turn + 0.3) * long * 0.5, y, mid[2] + Math.sin(turn + 0.3) * long * 0.5]], wide(), true);
    } else if (foot && kind < 0.65) {
      // Sticking out of the wall.
      const lip = height(Math.cos(a) * rim * 0.995, Math.sin(a) * rim * 0.995);
      const y = 0.05 + (lip - 0.05) * random() ** 0.8;
      const r = rim * (0.92 + 0.08 * (y / lip));
      stick([Math.cos(a) * r, y, Math.sin(a) * r], [Math.cos(a), 0.1, Math.sin(a)], long, 0.03 + random() * 0.05, 0.6);
    } else {
      // Poking up out of the shoulders (or, with no `foot`, the heap's face).
      const f = Math.sqrt(random() * 0.6 + 0.4);
      const x = Math.cos(a) * rim * f + top[0] * (1 - f);
      const z = Math.sin(a) * rim * f + top[1] * (1 - f);
      const n = surface(x, z);
      stick([x, Math.max(0.006, height(x, z)), z], n, long * 0.8, 0.03 + random() * 0.05, 0.2, 0.9);
    }
  }
  const tone = noiseOf(213);
  shade(straw, (up, y, x, z) => {
    const g = 0.82 + 0.3 * tone(x * 1.3 + 0.5, z * 1.3 + y * 0.7);
    return [g, g * (0.98 + 0.04 * tone(z * 3, x * 3)), g * 0.96];
  });
  const heap = heapTint;
  return [
    { name: 'Heap', look: { color: 'Gen_Hay.png', tint: heap, normal: 'Gen_Hay_Normal.png' }, opaque: true, mesh: mound },
    { name: 'Straw', look: { color: 'Gen_StrawCard.png', tint: [tint[0] * 0.78, tint[1] * 0.76, tint[2] * 0.7, 1], cutoff: 0.4 }, mesh: straw },
  ];
}

// A small warty lump added to `mesh` at `at`.
function nodule(mesh, at, r, random = () => 0.5, sides = 7) {
  const from = mesh.position.length;
  const w = random() * TAU;
  lathe(mesh, [[0.01, -r], [r * 0.9, -r * 0.5], [r, r * 0.1], [r * 0.72, r * 0.72], [0.01, r * 0.92]], sides, (a) => 0.84 + 0.2 * Math.sin(a * 3 + w), (x, a, y) => [(a / TAU) * 2, 0.5 + (0.5 * y) / r]);
  moved(mesh, from, at);
}

const NODULE = generated('Gen_Wart.png', [1, 1, 1, 1]);
const DARK_STEM = generated('Gen_Blue_Stem.png', [1, 1, 1, 1]);

// A crooked, knobbled blue-black stem with a long ridged pink bud on top, warts round its neck.
export function budStalk({ across, tall }, lod, random) {
  const stem = newMesh();
  const bud = newMesh();
  const knots = newMesh();
  const a0 = random() * TAU;
  const rows = Math.max(4, Math.round(11 * lod.seg));
  const neck = tall * 0.63;
  const bow = across * 0.24;
  const path = Array.from({ length: rows + 1 }, (_, k) => {
    const t = k / rows;
    const off = bow * Math.sin(t * Math.PI * 1.35) + (k && k < rows ? (random() - 0.5) * across * 0.05 : 0);
    return [Math.cos(a0) * off, -0.25 + (neck + 0.25) * t, Math.sin(a0) * off];
  });
  sweep(stem, path, (t) => across * 0.21 * (0.82 + 0.75 * (1 - t) ** 7 + 0.15 * Math.sin(t * 27) + 0.09 * Math.sin(t * 61)), Math.max(5, Math.round(9 * lod.seg)), { wraps: 2, perMeter: 1.2, rib: 0.17, ribs: 4 });
  const head = path[rows];
  const lean = a0 + 2.2;
  const long = tall * 0.39;
  const budRows = Math.max(4, Math.round(9 * lod.seg));
  const spine = Array.from({ length: budRows }, (_, k) => {
    const t = k / (budRows - 1);
    return [head[0] + Math.cos(lean) * across * 0.34 * t * t, head[1] - tall * 0.015 + long * t, head[2] + Math.sin(lean) * across * 0.34 * t * t];
  });
  const R = across * 0.43;
  sweep(bud, spine, (t) => 0.004 + R * Math.sin(Math.PI * (0.06 + 0.94 * t) ** 0.6) ** 0.9 * (1 - t * 0.12), Math.max(5, Math.round(8 * lod.seg)), { wraps: 1, perMeter: 1 / long, rib: 0.13, ribs: 5, facet: lod.seg > 0.6 });
  if (lod.seg > 0.4) {
    const warts = Math.round(8 * lod.seg);
    for (let k = 0; k < warts; k++) {
      const a = a0 + k * 2.4;
      const out = across * (0.26 + 0.13 * random());
      nodule(knots, [head[0] + Math.cos(a) * out, head[1] - tall * 0.03 + (random() - 0.5) * across * 0.34, head[2] + Math.sin(a) * out], across * (0.1 + 0.07 * random()), random);
    }
  }
  return [
    { name: 'Stem', look: DARK_STEM, opaque: true, mesh: stem },
    { name: 'Bud', look: generated('Gen_Bud.png', [1, 1, 1, 1]), opaque: true, mesh: bud },
    { name: 'Nodules', look: NODULE, opaque: true, mesh: knots },
  ];
}

// A twisted blue-black stem under a flat bat-wing web: pale ribs out to five uneven points with a
// clutch of warts on each, the skin slack and scooped between them.
export function webbed({ across, tall }, lod, random) {
  const stem = newMesh();
  const web = newMesh();
  const ribs = newMesh();
  const knots = newMesh();
  const R = across / 2;
  const a0 = random() * TAU;
  const top = tall * 0.95;
  const droop = Math.min(R * 0.42, tall * 0.34);
  const rows = Math.max(4, Math.round(9 * lod.seg));
  const path = Array.from({ length: rows + 1 }, (_, k) => {
    const t = k / rows;
    const off = across * 0.055 * Math.sin(t * Math.PI);
    return [Math.cos(a0) * off, -0.25 + (top + 0.25) * t, Math.sin(a0) * off];
  });
  sweep(stem, path, (t) => across * 0.058 * (0.86 + 0.8 * (1 - t) ** 6 + 0.1 * Math.sin(t * 25)), Math.max(5, Math.round(9 * lod.seg)), { wraps: 2, perMeter: 1.2, rib: 0.16, ribs: 4 });
  const points = 5;
  const tips = Array.from({ length: points }, (_, k) => ({ a: a0 + ((k + (random() - 0.5) * 0.3) / points) * TAU, long: R * (0.84 + 0.2 * random()) }));
  const on = (tip, r) => [Math.cos(tip.a) * tip.long * r, top - droop * r ** 1.35, Math.sin(tip.a) * tip.long * r];
  const rings = lod.seg > 0.6 ? 4 : 2;
  const planar = (p) => [0.5 + (0.48 * p[0]) / R, 0.5 + (0.48 * p[2]) / R];
  tips.forEach((tip, k) => {
    const next = tips[(k + 1) % points];
    const grid = [];
    for (let q = 0; q <= rings; q++) {
      const r = q / rings;
      const a = on(tip, r);
      const b = on(next, r);
      // The edge between two points scoops well in, the skin sagging as it goes.
      const m = add(add(a, b, 1).map((c) => c / 2), [0, 0, 0], 0);
      const pull = 1 - 0.46 * r ** 2.2;
      grid.push([a, [m[0] * pull, top - droop * (r * pull) ** 1.35 - droop * 0.14 * r, m[2] * pull], b]);
    }
    for (let q = 0; q < rings; q++) {
      for (let c = 0; c < 2; c++) {
        const quad = [grid[q][c], grid[q + 1][c], grid[q][c + 1], grid[q + 1][c + 1]];
        // Each panel is flat, for an angular, leathery surface.
        // Across its corners, as a panel at the hub has one edge of no length.
        const n = unit(cross(add(quad[2], quad[1], -1), add(quad[3], quad[0], -1)));
        const up = n[1] < 0 ? n.map((v) => -v) : n;
        const base = web.position.length / 3;
        for (const p of quad) {
          web.position.push(...p);
          web.normal.push(...up);
          web.uv.push(...planar(p));
        }
        web.index.push(base, base + 2, base + 1, base + 2, base + 3, base + 1);
      }
    }
    if (lod.seg > 0.3) {
      const line = Array.from({ length: 5 }, (_, q) => add(on(tip, q / 4), [0, across * 0.012, 0], 1));
      sweep(ribs, line, (t) => across * 0.022 * (1 - t * 0.6), 4, { wraps: 1 });
    }
    if (lod.seg > 0.4) {
      const at = on(tip, 1);
      for (let n = 0; n < 4; n++) {
        const b = random() * TAU;
        nodule(knots, add(at, [Math.cos(b), (random() - 0.6) * 0.8, Math.sin(b)], across * 0.036 * (n ? 1 : 0)), across * (0.024 + 0.018 * random()), random);
      }
    }
  });
  if (lod.seg > 0.4) nodule(knots, [0, top + across * 0.01, 0], across * 0.04, random);
  return [
    { name: 'Stem', look: DARK_STEM, opaque: true, mesh: stem },
    { name: 'Web', look: { color: 'Gen_Web.png', tint: [1, 1, 1, 1], normal: 'Gen_Grit_Normal.png', cutoff: 0.4 }, mesh: web },
    { name: 'Ribs', look: generated('Gen_Stem.png', [0.86, 0.6, 0.62, 1]), opaque: true, mesh: ribs },
    { name: 'Nodules', look: NODULE, opaque: true, mesh: knots },
  ];
}

PICTURES['Gen_Pod_Green.png'] = podSkin(107, [0.05, 0.12, 0.04], [0.3, 0.42, 0.1], [0.26, 0.3, 0.14]);
PICTURES['Gen_Petal_Orange.png'] = petal([0.75, 0.5, 0.1], [0.95, 0.58, 0.08], 109);
PICTURES['Gen_Petal_Red.png'] = petal([0.75, 0.25, 0.06], [0.9, 0.2, 0.05], 113);
PICTURES['Gen_Petal_Purple.png'] = petal([0.38, 0.14, 0.72], [0.56, 0.22, 0.95], 127);
PICTURES['Gen_Bands.png'] = () => {
  const noise = noiseOf(149);
  return png((u, v) => {
    const b = 0.5 + 0.5 * Math.sin(v * TAU * 3.5 + noise(u, v) * 3);
    const g = 0.42 + 0.58 * b ** 0.8;
    const s = b ** 3 * 0.7;
    return [mix(g, 1, s), mix(g, 1, s), mix(g, 1, s), 1];
  });
};
PICTURES['Gen_Web.png'] = () => {
  const noise = noiseOf(151);
  const blot = noiseOf(157);
  return png((u, v) => {
    const dx = u - 0.5;
    const dy = v - 0.5;
    const a = Math.atan2(dy, dx) + (noise(u, v) - 0.5) * 0.3;
    const r = Math.hypot(dx, dy) * 2;
    // Leathery skin, blotched dark and pale, with fine veins running out from the hub and a few
    // torn pinholes toward its edge.
    const vein = Math.abs(Math.sin(a * 17)) < 0.09 + 0.07 * blot(u * 3, v * 3);
    const cross = Math.abs(Math.sin(r * 33 + noise(u * 2, v * 2) * 6)) < 0.05;
    const patch = blot(u * 2, v * 2) * 0.6 + blot(u * 8, v * 8) * 0.4;
    const g = 0.42 + 1.12 * Math.max(0, patch - 0.2);
    let c = [g * 0.66, g * 0.4, g * 0.44];
    if (vein) c = c.map((x) => x * 0.56);
    if (cross) c = [c[0] * 1.22 + 0.05, c[1] * 1.2 + 0.05, c[2] * 1.2 + 0.05];
    const torn = r > 0.62 && blot(u * 16, v * 16) > 0.74;
    return [c[0], c[1], c[2], torn ? 0 : 1];
  }, 0.85);
};
PICTURES['Gen_Ember.png'] = () => {
  const noise = noiseOf(233);
  return png((u, v) => {
    const crack = 1 - Math.abs(2 * noise(u * 9, v * 9) - 1);
    const fine = 1 - Math.abs(2 * noise(u * 23 + 3, v * 23 + 5) - 1);
    const patch = noise(u * 3 + 7, v * 3 + 1);
    const heat = Math.min(1, 0.16 + 0.75 * crack ** 5 + 0.35 * fine ** 8 + 0.4 * patch ** 3);
    return [heat, heat * 0.2, heat * 0.05, 1];
  }, 0.75);
};
// A few loose straws fanning out from a shared foot at the bottom, each its own length and slant, on a clear
// ground: a bunch sticking out of a hay heap.
PICTURES['Gen_StrawCard.png'] = () => {
  const random = seeded(4423);
  const noise = noiseOf(229);
  const straws = [];
  for (let i = 0; i < 5; i++) {
    const end = 0.08 + 0.84 * ((i + 0.5) / 5) + (random() - 0.5) * 0.12;
    const x = 0.42 + random() * 0.16;
    straws.push({ x, lean: end - x, half: 0.022 + 0.012 * random(), tip: random() * 0.45, tone: 0.8 + 0.3 * random(), bow: (random() - 0.5) * 0.12 });
  }
  return png((u, v) => {
    for (const s of straws) {
      if (v < s.tip) continue;
      const t = (1 - v) / (1 - s.tip);
      const d = Math.abs(u - s.x - s.lean * t - s.bow * t * (1 - t) * 4) / s.half;
      if (d >= 1) continue;
      const g = s.tone * (0.72 + 0.28 * Math.sqrt(1 - d * d)) * (0.92 + 0.16 * noise(u * 4, v * 40));
      return [g, g * 0.97, g * 0.84, 1];
    }
    return [0.8, 0.78, 0.67, 0];
  }, 0.3, 128, 512);
};
// A pile of straw seen from above: thousands of strands lying every which way, the later ones on top, over dark gaps.
const STRAW = 512;
let strawField;
function strawed() {
  if (strawField) return strawField;
  const random = seeded(4417);
  const colour = new Float32Array(STRAW * STRAW * 3);
  const rise = new Float32Array(STRAW * STRAW);
  for (let i = 0; i < STRAW * STRAW; i++) colour.set([0.14, 0.11, 0.06], i * 3);
  const count = 800;
  for (let i = 0; i < count; i++) {
    let x = random() * STRAW;
    let y = random() * STRAW;
    const angle = random() * Math.PI;
    const long = STRAW * (0.18 + 0.32 * random());
    const wide = STRAW * (0.009 + 0.008 * random());
    const bend = (random() - 0.5) * 0.6;
    const layer = i / count;
    const tone = 0.95 + 0.1 * random();
    const warm = 1 + 0.22 * random();
    for (let s = 0; s < long; s++) {
      const t = s / long;
      const a = angle + bend * (t - 0.5);
      x += Math.cos(a);
      y += Math.sin(a);
      const half = wide * (0.3 + 0.7 * Math.min(1, 5 * t, 5 * (1 - t))) * 0.5;
      const band = 1 + 0.1 * Math.sin(s * 0.3 + i);
      const reach = Math.ceil(half) + 1;
      for (let dy = -reach; dy <= reach; dy++) {
        for (let dx = -reach; dx <= reach; dx++) {
          const d = Math.hypot(dx + (x % 1) * 0, dy) / Math.max(half, 0.5);
          if (d >= 1) continue;
          const cx = (((Math.floor(x) + dx) % STRAW) + STRAW) % STRAW;
          const cy = (((Math.floor(y) + dy) % STRAW) + STRAW) % STRAW;
          const k = cy * STRAW + cx;
          const round = Math.sqrt(1 - d * d);
          const h = layer * 0.5 + round * 0.5;
          if (h <= rise[k]) continue;
          rise[k] = h;
          const g = tone * band * (0.55 + 0.45 * layer ** 0.7) * (0.85 + 0.15 * round);
          colour.set([g * 0.95, g * (0.8 + 0.3 * (warm - 1)), g * (0.45 + 0.3 * (warm - 1))], k * 3);
        }
      }
    }
  }
  strawField = { colour, rise };
  return strawField;
}
PICTURES['Gen_Hay.png'] = () => {
  const { colour } = strawed();
  return png((u, v) => {
    const k = (Math.floor(v * STRAW) * STRAW + Math.floor(u * STRAW)) * 3;
    return [colour[k], colour[k + 1], colour[k + 2], 1];
  }, 0.12, STRAW, STRAW);
};
PICTURES['Gen_Hay_Normal.png'] = () => {
  const { rise } = strawed();
  const at = (x, y) => rise[(((y % STRAW) + STRAW) % STRAW) * STRAW + (((x % STRAW) + STRAW) % STRAW)];
  return png((u, v) => {
    const x = Math.floor(u * STRAW);
    const y = Math.floor(v * STRAW);
    const n = unit([-(at(x + 1, y) - at(x - 1, y)) * 3, (at(x, y + 1) - at(x, y - 1)) * 3, 1]);
    return [n[0] * 0.5 + 0.5, n[1] * 0.5 + 0.5, n[2] * 0.5 + 0.5, 1];
  }, 0, STRAW, STRAW);
};
PICTURES['Gen_Bud.png'] = () => {
  const noise = noiseOf(173);
  const blot = noiseOf(179);
  return png((u, v) => {
    const flow = noise(u * 2, v * 2) * 4;
    const streak = blot(u * 16, v * 2 + flow * 0.1);
    const crease = Math.abs(Math.sin(u * TAU * 2.5 + flow * 0.5)) < 0.1;
    const patch = blot(u * 4, v * 4);
    const g = (0.38 + 0.62 * streak ** 1.4 + 0.4 * patch) * (crease ? 0.6 : 1);
    const pale = Math.max(0, (v - 0.84) / 0.16);
    return [g * 0.52 + pale * 0.4, g * 0.27 + pale * 0.42, g * 0.33 + pale * 0.38, 1];
  }, 0.85);
};
PICTURES['Gen_Blue_Stem.png'] = () => {
  const noise = noiseOf(181);
  return png((u, v) => {
    const fibre = noise(u * 24 + noise(u, v) * 0.3, v * 2);
    const streak = fibre > 0.62 ? (fibre - 0.62) * 3.2 : 0;
    const g = 0.5 + 0.9 * noise(u * 8, v * 8);
    return [g * 0.06 + streak * 0.3, g * 0.075 + streak * 0.34, g * 0.2 + streak * 0.62, 1];
  }, 0.8);
};
PICTURES['Gen_Wart.png'] = () => {
  const noise = noiseOf(191);
  return png((u, v) => {
    const n = noise(u * 8, v * 8);
    const pit = noise(u * 16, v * 16) < 0.38;
    const g = (0.3 + 1.0 * n ** 1.3) * (pit ? 0.34 : 1);
    return [g * 0.2, g * 0.38, g * 0.17, 1];
  }, 0.85);
};
// A ragged frond: a dark stalk and barbs of their own lengths, pale strands among dark.
PICTURES['Gen_Frond.png'] = () => {
  const noise = noiseOf(193);
  const random = seeded(197);
  const lengths = Float32Array.from({ length: 64 }, () => 0.55 + 0.5 * random());
  const shades = Float32Array.from({ length: 64 }, () => random());
  return png((u, v) => {
    const up = 1 - v;
    const off = Math.abs(u - 0.5) * 2;
    const at = up - off * 0.32 + (noise(u, v) - 0.5) * 0.015;
    const b = (Math.floor(at * 64) % 64 + 64) % 64;
    const across = (at * 64) % 1;
    const half = Math.sin(Math.PI * Math.min(1, 0.04 + up * 0.97) ** 0.55) * lengths[b];
    const thin = 0.12 + 0.62 * off;
    const gap = (u < 0.5 ? across : (across + 0.5) % 1) < thin * 0.82;
    if (off < 0.06) return [0.2, 0.12, 0.08, up < 0.97 ? 1 : 0];
    const pale = shades[b] > 0.66;
    const g = (pale ? 0.72 : 0.2 + 0.2 * shades[b]) * (0.6 + 0.8 * noise(u * 8, v * 8));
    return [g * 0.74, g * 0.48, g * 0.33, off < half && !gap ? 1 : 0];
  }, 0.75);
};
// A broad pointed leaf, dark and heavily mottled, with a pale rib and veins.
PICTURES['Gen_Mottled.png'] = () => {
  const noise = noiseOf(163);
  return png((u, v) => {
    const up = 1 - v;
    const off = Math.abs(u - 0.5);
    const half = 0.5 * Math.sin(Math.PI * Math.min(1, 0.05 + up * 0.95) ** 0.72) ** 0.55 - 0.018 * Math.abs(Math.sin(up * TAU * 14));
    const rib = off < 0.022;
    const vein = Math.abs(Math.sin((up - off * 0.9) * TAU * 7)) < 0.09;
    const patch = noise(u * 2 + off, v * 3);
    const pale = patch > 0.56 ? 0.8 : patch < 0.42 ? 0 : 0.28;
    const g = 0.28 + 0.72 * pale;
    const light = rib ? 1 : vein ? g + 0.32 : g;
    return [light, light, light * 0.82, off < half ? 1 : 0];
  }, 0.8);
};

// A pod's relief: creases and swellings that catch the light.
function podHeight(u, v, noise) {
  const fibre = Math.sin(u * TAU * 24 + noise(u, v) * 7) * 0.05;
  const crease = Math.min(1, (Math.abs(noise(u * 2, v * 2) - 0.5) * 2) / 0.09);
  return noise(u * 3, v * 3) * 0.75 + crease * 0.32 + fibre;
}
PICTURES['Gen_Grit_Normal.png'] = () => {
  const e = 1 / 512;
  return png((u, v) => {
    const dx = GRAIN(u + e, v) - GRAIN(u - e, v);
    const dy = GRAIN(u, v + e) - GRAIN(u, v - e);
    const n = unit([-dx * 16, dy * 16, 1]);
    return [n[0] * 0.5 + 0.5, n[1] * 0.5 + 0.5, n[2] * 0.5 + 0.5, 1];
  }, 0);
};
PICTURES['Gen_Pod_Normal.png'] = () => {
  const noise = noiseOf(157);
  const e = 1 / 256;
  return png((u, v) => {
    const dx = podHeight(u + e, v, noise) - podHeight(u - e, v, noise);
    const dy = podHeight(u, v + e, noise) - podHeight(u, v - e, noise);
    const pit = GRAIN(u + e, v) - GRAIN(u - e, v);
    const pit2 = GRAIN(u, v + e) - GRAIN(u, v - e);
    const n = unit([-dx * 7 - pit * 5, dy * 7 + pit2 * 5, 1]);
    return [n[0] * 0.5 + 0.5, n[1] * 0.5 + 0.5, n[2] * 0.5 + 0.5, 1];
  }, 0);
};

// A trunk leaning as `lean` turns it, forking at `fork` of its height into `lobes` limbs, each
// crowned by a dome of long strands of narrow leaves hanging toward the ground.
export function weeper({ across, tall, trunk, bark, leaves: look, lobes = 2, fork = 0.36, hang = 0.42 }, lod, random) {
  const wood = newMesh();
  const crown = newMesh();
  const a0 = random() * TAU;
  const sides = Math.max(5, Math.round(12 * lod.seg));
  const split = [Math.cos(a0) * across * 0.04, tall * fork, Math.sin(a0) * across * 0.04];
  sweep(wood, [[0, -0.8, 0], [split[0] * 0.3, tall * fork * 0.5, split[2] * 0.3], split], flared(trunk, 0.7), sides, { wraps: 2 });
  foot(wood, trunk, lod.seg, a0);
  const rows = Math.max(3, Math.round(7 * lod.seg));
  for (let k = 0; k < lobes; k++) {
    const a = a0 + Math.PI / 2 + (k / lobes) * TAU + (random() - 0.5) * 0.4;
    const out = across * (0.24 + random() * 0.05);
    const rise = tall * (0.72 + random() * 0.08);
    const rim = across * (0.22 + random() * 0.04);
    const head = [split[0] + Math.cos(a) * out, rise, split[2] + Math.sin(a) * out];
    const bend = [split[0] + Math.cos(a) * out * 0.45, tall * (fork + 0.18), split[2] + Math.sin(a) * out * 0.45];
    sweep(wood, [split, bend, head], (t) => trunk * 0.62 * (1 - t * 0.6), Math.max(4, sides - 3), { wraps: 2 });
    limbs(wood, { count: 5, from: rise - rim * 0.2, to: rise, reach: rim * 0.9, trunk: trunk * 0.35, lift: 0.4, random, sides: 4, head: [head[0], 0, head[2]] });
    // The strands: hung from the dome's upper surface, falling outward and down.
    const count = Math.max(14, Math.round(280 * lod.keep));
    for (let c = 0; c < count; c++) {
      const up = random() * 1.5 - 0.5;
      const q = random() * TAU;
      const side = Math.sqrt(Math.max(0, 1 - up * up));
      const from = [head[0] + Math.cos(q) * side * rim, head[1] + up * rim * 0.7, head[2] + Math.sin(q) * side * rim];
      const long = tall * hang * (0.45 + 0.55 * random()) * (0.4 + 0.6 * side);
      const outward = rim * (0.12 + 0.3 * side);
      const spine = Array.from({ length: rows + 1 }, (_, s) => {
        const t = s / rows;
        return [from[0] + Math.cos(q) * outward * Math.sin(t * 1.4), from[1] + rim * 0.12 * Math.sin(t * Math.PI) - long * t * t, from[2] + Math.sin(q) * outward * Math.sin(t * 1.4)];
      });
      ribbon(crown, spine, (t) => across * 0.05 * lod.grow ** 0.6 * (0.7 + 0.3 * Math.sin(Math.PI * Math.min(1, t + 0.2))), WHOLE, [Math.cos(q), 0, Math.sin(q)], 0.05);
    }
  }
  return [
    { name: 'Bark', look: bark, opaque: true, mesh: wood },
    { name: 'Leaves', look, mesh: crown },
  ];
}

// A strand of narrow leaves along a thin stem, the leaves angled toward its free end at the top.
PICTURES['Gen_Willow.png'] = () => {
  const noise = noiseOf(211);
  const random = seeded(223);
  const tilts = Float32Array.from({ length: 40 }, () => 0.42 + 0.26 * random());
  const lengths = Float32Array.from({ length: 40 }, () => 0.3 + 0.16 * random());
  const shades = Float32Array.from({ length: 40 }, () => random());
  const gap = 1 / 18;
  return png((u, v) => {
    const off = u - 0.5;
    if (Math.abs(off) < 0.012 && v > 0.03) return [0.34, 0.42, 0.18, 1];
    const side = off < 0 ? 0 : 1;
    for (let k = Math.floor(v / gap) - 1; k <= Math.floor(v / gap) + 9; k++) {
      const i = ((k * 2 + side) % 40 + 40) % 40;
      const base = k * gap + side * gap * 0.5;
      const a = tilts[i];
      // Along the leaf from its foot on the stem, and across it.
      const dx = Math.abs(off);
      const dy = base - v;
      const s = dx * Math.sin(a) + dy * Math.cos(a);
      const w = dx * Math.cos(a) - dy * Math.sin(a);
      const len = lengths[i];
      if (s < 0 || s > len) continue;
      const half = 0.05 * Math.sin(Math.PI * Math.min(1, s / len)) ** 0.8;
      if (Math.abs(w) > half) continue;
      const rib = Math.abs(w) < 0.005 ? 0.16 : 0;
      const g = (0.6 + 0.3 * shades[i]) * (0.82 + 0.36 * noise(u * 4, v * 4)) + rib;
      return [g * 0.62, g * 0.82, g * 0.36, 1];
    }
    return [0.3, 0.4, 0.16, 0];
  }, 0.5);
};

// `from`'s triangles added to `into`, moved by `by`.
function merge(into, from, by) {
  const base = into.position.length / 3;
  for (let i = 0; i < from.position.length; i += 3) into.position.push(from.position[i] + by[0], from.position[i + 1] + by[1], from.position[i + 2] + by[2]);
  into.normal.push(...from.normal);
  into.uv.push(...from.uv);
  into.index.push(...from.index.map((k) => k + base));
}

// A short trunk under a dense round crown that comes low, with fruit hung on its surface.
export function fruitTree({ across, tall, trunk, bark, leaves: look, fruit = 32, size = 0.15, low = 0.24, leafy = 1, mass: solid = true }, lod, random) {
  const wood = newMesh();
  const crown = newMesh();
  const mass = newMesh();
  const apples = newMesh();
  const s = random() * TAU;
  const rim = across * 0.46;
  const y = tall * (1 + low) / 2;
  const high = tall * (1 - low) / 2;
  sweep(wood, [[0, -0.8, 0], [0, tall * 0.22, 0], [0, tall * 0.5, 0]], flared(trunk), Math.max(5, Math.round(12 * lod.seg)), { wraps: 2 });
  foot(wood, trunk, lod.seg, s);
  limbs(wood, { count: 7, from: tall * 0.3, to: tall * 0.5, reach: rim * 0.85, trunk, lift: 0.6, random });
  // A crown of a few overlapping lobes, so it does not read as one ball.
  const lobes = [[0, high * 0.15, 0, 0.72]];
  for (let k = 0; k < 5; k++) {
    const q = s + k * 1.26 + random() * 0.5;
    lobes.push([Math.cos(q) * rim * 0.5, (random() - 0.45) * high * 0.7, Math.sin(q) * rim * 0.5, 0.5 + random() * 0.14]);
  }
  for (const [x, dy, z, k] of lobes) {
    const part = newMesh();
    // A sparser crown has a smaller mass inside, so the sky shows through its edge.
    // `mass: false` leaves out the solid mass inside, so no ball shows through the leaves.
    if (solid) leafMass(part, rim * 0.82 * k * (0.3 + 0.7 * leafy), y + dy, high * 0.8 * k * (0.3 + 0.7 * leafy), s + x);
    for (let i = 0; i < part.position.length; i += 3) {
      part.position[i] += x;
      part.position[i + 2] += z;
    }
    merge(mass, part, [0, 0, 0]);
    const cardsHere = newMesh();
    shellCards(cardsHere, { rim: rim * 0.86 * k, y: y + dy, high: high * 0.86 * k, floor: tall * low, size: across * 0.11, count: Math.round(620 * k * leafy), lod, random });
    merge(crown, cardsHere, [x, 0, z]);
  }
  // Fruit hangs on a lobe's leafy surface, where no other lobe covers it, and never under the crown.
  const shell = lobes.map(([x, dy, z, k]) => [x, y + dy, z, rim * 0.86 * k, high * 0.86 * k]);
  const inside = (p, [x, cy, z, r, h]) => ((p[0] - x) / r) ** 2 + ((p[1] - cy) / h) ** 2 + ((p[2] - z) / r) ** 2 < 0.92;
  const count = Math.round(fruit * lod.keep);
  const sides = lod.seg > 0.5 ? 7 : 5;
  for (let c = 0, tries = 0; c < count && tries < count * 20; tries++) {
    const [x, cy, z, lr, lh] = shell[Math.floor(random() * shell.length)];
    const up = random() * 1.1 - 0.6;
    const q = random() * TAU;
    const out = Math.sqrt(Math.max(0, 1 - up * up));
    const at = [x + Math.cos(q) * out * lr * 1.01, cy + up * lh * 1.01, z + Math.sin(q) * out * lr * 1.01];
    if (at[1] < tall * low + lh * 0.25 || shell.some((o) => o[0] !== x && inside(at, o))) continue;
    c++;
    const r = size * (0.85 + random() * 0.3);
    const from = apples.position.length / 3;
    lathe(apples, [[0.01, -r * 0.9], [r * 0.8, -r * 0.6], [r, 0], [r * 0.85, r * 0.6], [0.01, r * 0.75]], sides, () => 1, (rr, a, h) => [a / TAU, 0.5 - h / (r * 2.2)]);
    for (let i = from * 3; i < apples.position.length; i += 3) {
      apples.position[i] += at[0];
      apples.position[i + 1] += at[1];
      apples.position[i + 2] += at[2];
    }
  }
  return [
    { name: 'Mass', look: massLook(look), opaque: true, mesh: mass },
    { name: 'Bark', look: bark, opaque: true, mesh: wood },
    { name: 'Leaves', look, mesh: crown },
    { name: 'Fruit', look: generated('Gen_Apple.png', [1, 1, 1, 1], { rough: 0.55 }), opaque: true, mesh: apples },
  ];
}

// An apple's skin: red, blushed and streaked, paler toward its foot, with fine pale dots.
PICTURES['Gen_Apple.png'] = () => {
  const noise = noiseOf(227);
  return png((u, v) => {
    const streak = noise(u * 6, v * 0.8);
    const blush = Math.min(1, Math.max(0, (v - 0.55) * 2.4 + (noise(u * 2, v) - 0.5)));
    const dot = noise(u * 32, v * 32) > 0.8 ? 0.18 : 0;
    const r = 0.62 + 0.2 * streak;
    return [mix(r, 0.82, blush * 0.5) + dot, mix(0.08 + 0.06 * streak, 0.62, blush) + dot, mix(0.06, 0.18, blush) + dot * 0.6, 1];
  }, 0.3);
};

// A thin trunk lifting flat pads of broad leaves in tiers, the lowest spreading widest.
export function tiers({ across, tall, trunk, bark, leaves: look, levels = 3 }, lod, random) {
  const wood = newMesh();
  const crown = newMesh();
  const a0 = random() * TAU;
  const sides = Math.max(5, Math.round(12 * lod.seg));
  const rings = Math.max(4, Math.round(8 * lod.seg));
  const lean = [Math.cos(a0) * across * 0.02, 0, Math.sin(a0) * across * 0.02];
  const points = Array.from({ length: rings + 1 }, (_, k) => {
    const t = k / rings;
    return [lean[0] * t * t, -0.8 + (tall * 0.86 + 0.8) * t, lean[2] * t * t];
  });
  sweep(wood, points, flared(trunk, 0.8), sides, { wraps: 2 });
  foot(wood, trunk, lod.seg, a0);
  const rows = Math.max(3, Math.round(6 * lod.seg));
  // A pad: a flattened disc of crossed broad-leaf cards, its rim drooping a little.
  const pad = (centre, reach, leaves) => {
    const count = Math.max(6, Math.round(leaves * lod.keep));
    for (let i = 0; i < count; i++) {
      const a = random() * TAU;
      const r = reach * Math.sqrt(random());
      const y = centre[1] - (r / reach) ** 2 * reach * 0.22 + (random() - 0.5) * reach * 0.14;
      cards(crown, [centre[0] + Math.cos(a) * r, y, centre[2] + Math.sin(a) * r], reach * 0.42 * lod.grow ** 0.8 * (0.8 + random() * 0.4), random);
    }
  };
  // Each tier a ring of limbs ending in pads, under a pad at the top.
  for (let level = 0; level < levels; level++) {
    const f = level / Math.max(1, levels - 1);
    const y = tall * (0.62 + 0.3 * f);
    const reach = (across / 2) * (0.92 - 0.42 * f);
    const limbsHere = Math.max(3, Math.round((7 - level * 2) * Math.max(0.6, lod.seg)));
    for (let k = 0; k < limbsHere; k++) {
      const a = a0 + (k / limbsHere) * TAU + level * 0.7 + random() * 0.5;
      const long = reach * (0.62 + 0.3 * random());
      // The limb leaves the trunk a little under its pad.
      const from = points[Math.min(rings, Math.round((rings * (y - tall * 0.1 + 0.8)) / (tall * 0.86 + 0.8)))];
      const end = [from[0] + Math.cos(a) * long, y + tall * 0.04 * random(), from[2] + Math.sin(a) * long];
      const mid = [(from[0] + end[0]) / 2, Math.max(from[1], end[1]) + tall * 0.03, (from[2] + end[2]) / 2];
      sweep(wood, [from, mid, end], (t) => trunk * 0.38 * (1 - t * 0.7), Math.max(4, sides - 5));
      pad(end, across * (0.17 - 0.04 * f), 30);
    }
  }
  pad(points[rings], across * 0.17, 36);
  return [
    { name: 'Bark', look: bark, opaque: true, mesh: wood },
    { name: 'Leaves', look, mesh: crown },
  ];
}

// A broad leaf: oval to a drawn-out point, with a pale midrib and paired veins.
PICTURES['Gen_BroadLeaf.png'] = () => {
  const noise = noiseOf(229);
  return png((u, v) => {
    const up = 1 - v;
    const off = Math.abs(u - 0.5);
    const half = 0.48 * Math.sin(Math.PI * Math.min(1, 0.02 + up * 0.98) ** 0.75) ** 0.9;
    const rib = off < 0.014;
    const vein = Math.abs(((up - off * 1.1) * 11) % 1 - 0.5) < 0.05 && off < half * 0.9;
    const g = (0.72 + 0.3 * noise(u * 3, v * 3)) * (vein ? 1.14 : 1) * (1 - 0.18 * (off / 0.5));
    if (rib) return [0.8, 0.86, 0.52, up < 0.98 ? 1 : 0];
    return [g * 0.56, g * 0.76, g * 0.32, off < half ? 1 : 0];
  }, 0.4);
};

// A tiny upright evergreen: a few narrow columns of dark needles.
export function sprig({ across, tall, leaves: look, columns = 3 }, lod, random) {
  const crown = newMesh();
  const wood = newMesh();
  const count = Math.max(2, Math.round(columns * Math.max(lod.keep, 0.6)));
  for (let k = 0; k < count; k++) {
    const a = random() * TAU;
    const r = across * 0.22 * (k === 0 ? 0 : 0.6 + 0.4 * random());
    const high = tall * (k === 0 ? 1 : 0.72 + 0.22 * random());
    const at = [Math.cos(a) * r, 0, Math.sin(a) * r];
    const spine = Array.from({ length: 5 }, (_, s) => [at[0] * (1 + s * 0.06), -0.04 + (high + 0.04) * (s / 4), at[2] * (1 + s * 0.06)]);
    sweep(wood, spine, (t) => across * 0.035 * (1 - t * 0.8), 4);
    for (const q of [0, Math.PI / 2]) {
      const face = [Math.cos(a + q), 0, Math.sin(a + q)];
      ribbon(crown, spine, (t) => across * 0.42 * (0.55 + 0.45 * Math.sin(Math.PI * (0.15 + 0.7 * t))), WHOLE, face, 0.1);
    }
  }
  return [
    { name: 'Stem', look: BARK, opaque: true, mesh: wood },
    { name: 'Needles', look, mesh: crown },
  ];
}

// A swollen, ribbed body like a gourd, throwing out knobbed tendrils that arch up and fall back to
// curl near the ground, with a few small leaves along them.
export function vine({ across, tall, trunk, arms = 7, bark, leaf = [0.32, 0.08, 0.05, 1] }, lod, random) {
  const wood = newMesh();
  const crown = newMesh();
  const a0 = random() * TAU;
  const sides = Math.max(6, Math.round(14 * lod.seg));
  // A tall ribbed body, its arms from its upper half, as retail's stump is.
  const body = tall * 0.55;
  const profile = [[0.01, -0.6], [trunk * 1.6, -0.5], [trunk * 1.9, body * 0.1], [trunk * 1.75, body * 0.4], [trunk * 1.4, body * 0.72], [trunk * 1.0, body * 0.92], [trunk * 0.6, body]];
  const ribs = (a) => 1 + 0.12 * Math.abs(Math.cos(3.5 * a + a0)) - 0.06;
  lathe(wood, profile, sides, ribs, (r, a, y) => [(a / TAU) * 3, y / 2.2]);
  const rows = Math.max(5, Math.round(12 * lod.seg));
  for (let k = 0; k < arms; k++) {
    const a = a0 + (k / arms) * TAU + (random() - 0.5) * 0.5;
    const reach = (across / 2) * (0.7 + random() * 0.25);
    const top = tall * (0.82 + random() * 0.18);
    const twist = (random() - 0.5) * 1.2;
    const from = [Math.cos(a) * trunk * 1.2, body * (0.55 + 0.4 * random()), Math.sin(a) * trunk * 1.2];
    const path = Array.from({ length: rows + 1 }, (_, s) => {
      const t = s / rows;
      const turn = a + twist * t;
      const r = reach * Math.sin(t * Math.PI * 0.5) ** 0.6;
      // Up and out, over the top, then down to a curl near the ground.
      const h = from[1] + (top - from[1]) * Math.sin(Math.min(1, t * 1.6) * Math.PI * 0.5) - (top - tall * 0.66) * Math.max(0, (t - 0.6) / 0.4) ** 1.6;
      const curl = t > 0.85 ? (t - 0.85) / 0.15 : 0;
      return [Math.cos(turn) * r - Math.cos(turn) * reach * 0.12 * curl, h + reach * 0.08 * curl, Math.sin(turn) * r - Math.sin(turn) * reach * 0.12 * curl];
    });
    // Knobbed: the radius swells at each joint.
    sweep(wood, path, (t) => trunk * 0.7 * (1 - t * 0.75) * (1 + 0.28 * Math.max(0, Math.sin(t * Math.PI * 9)) ** 3) + 0.01, Math.max(4, sides - 6), { rib: 0.06, ribs: 4, wraps: 1 });
    const count = Math.round(6 * lod.keep);
    for (let c = 0; c < count; c++) {
      const p = path[2 + Math.floor(random() * (rows - 3))];
      cards(crown, [p[0], p[1] + across * 0.01, p[2]], across * 0.07 * lod.grow ** 0.7, random);
    }
  }
  const parts = [{ name: 'Bark', look: bark, opaque: true, mesh: wood }];
  if (crown.index.length) parts.push({ name: 'Leaves', look: { color: 'Leaves_oak.png', tint: leaf, cutoff: 0.3 }, mesh: crown });
  return parts;
}

// A dead tree or bush, bare to the twigs, its colour all in its bark's tint. `stems` above 1 makes a
// bush of stems from the ground; `level` grows its limbs near level from all up the trunk, as a dead
// pine's are; `lean` tips the trunk; `snapped` breaks its top; `moss` lays clumps on its limbs.
export function deadwood({ across, tall, trunk, bark, stems = 1, depth = 3, level = false, lean = 0, toward, uprooted = 0, snapped = false, moss = 0, limbs: count = 7, mossLook }, lod, random) {
  const wood = newMesh();
  const tufts = newMesh();
  const soil = newMesh();
  const turn = random() * TAU;
  // `toward` fixes the way it leans, as an angle from glTF's x toward its z: 0 falls east.
  const a0 = toward ?? turn;
  const sides = Math.max(5, Math.round(11 * lod.seg));
  const deep = Math.max(1, depth - (lod.seg < 0.5 ? 2 : lod.seg < 0.9 ? 1 : 0));
  const twig = (from, dir, long, radius, d) => {
    const path = [from];
    let at = from;
    let w = dir;
    for (let s = 0; s < 3; s++) {
      w = unit(add(w, [(random() - 0.5) * 0.55, 0.06, (random() - 0.5) * 0.55]));
      at = add(at, w, long / 3);
      path.push(at);
    }
    sweep(wood, path, (t) => radius * (1 - t * 0.6) + 0.006, d >= deep - 1 ? 3 : Math.max(3, Math.round(sides * 0.5)), { wraps: 1 });
    if (moss && d <= 1 && random() < moss) {
      const p = path[1 + Math.floor(random() * 2)];
      for (let c = 0; c < 3; c++) cards(tufts, [p[0] + (random() - 0.5) * long * 0.2, p[1] + radius * 1.5, p[2] + (random() - 0.5) * long * 0.2], Math.max(0.35, long * 0.32) * lod.grow ** 0.6, random);
    }
    if (d >= deep) return;
    const forks = d === 0 ? 3 : 2 + (random() < 0.5 ? 1 : 0);
    for (let f = 0; f < forks; f++) {
      const a = random() * TAU;
      const p = path[1 + Math.min(2, Math.floor(random() * 3))];
      twig(p, unit(add(w, [Math.cos(a), level ? 0.05 : 0.45, Math.sin(a)], 0.9)), long * 0.58, radius * 0.55, d + 1);
    }
  };
  for (let st = 0; st < stems; st++) {
    const b = a0 + (st / stems) * TAU;
    const spread = stems > 1 ? across * 0.08 : 0;
    const tip = snapped ? 0.82 : 1;
    const rings = Math.max(4, Math.round(9 * lod.seg));
    // An uprooted tree stands on its root plate, tipped with it: the plate's low edge stays buried.
    const lift = uprooted && st === 0 ? Math.max(0, (uprooted * lean) / Math.hypot(1, lean) - 0.25) : 0;
    const high = tall * (stems > 1 ? 0.5 : level ? 0.95 : 0.55) * tip - lift;
    const points = Array.from({ length: rings + 1 }, (_, k) => {
      const t = k / rings;
      const off = (uprooted ? lean * high * t : lean * high * t ** 1.3) + spread * t;
      const y = uprooted ? lift - uprooted * 0.2 * (1 - t) ** 3 + high * t : -0.8 + (high + 0.8) * t;
      return [Math.cos(b) * off + (random() - 0.5) * trunk * 0.25 * t, y, Math.sin(b) * off + (random() - 0.5) * trunk * 0.25 * t];
    });
    const r = stems > 1 ? trunk : trunk;
    const stemR = (t) => r * ((1 - t) * (snapped ? 0.55 : 0.82) + (snapped ? 0.42 : 0.12)) + r * 0.45 * (1 - t) ** 6;
    sweep(wood, points, stemR, sides, { rib: 0.05, ribs: 7, wraps: 2 });
    if (snapped) {
      // The jagged break at its top.
      const top = points[rings];
      for (let k = 0; k < 4; k++) {
        const q = b + k * 1.7;
        sweep(wood, [top, [top[0] + Math.cos(q) * r * 0.25, top[1] + tall * (0.04 + random() * 0.07), top[2] + Math.sin(q) * r * 0.25]], (t) => r * 0.3 * (1 - t) + 0.01, 3);
      }
    }
    if (st === 0 && uprooted) rootPlate(wood, soil, [0, lift, 0], unit([Math.cos(b) * lean, 1, Math.sin(b) * lean]), b, uprooted, trunk, lod, random);
    else if (st === 0) foot(wood, trunk * 0.95, lod.seg, a0);
    const per = Math.max(3, Math.round(count * Math.max(lod.keep, 0.5)));
    for (let k = 0; k < per; k++) {
      const a = b + k * 2.4 + random() * 0.6;
      const t = level ? 0.28 + 0.7 * (k / per) : stems > 1 ? 0.35 + 0.6 * (k / per) : 0.55 + 0.45 * (k / per);
      const from = points[Math.min(rings, Math.round(rings * t))];
      const up = level ? 0.08 + random() * 0.18 : 0.6 + random() * 0.6;
      const dir = unit([Math.cos(a), up, Math.sin(a)]);
      const reach = (across / 2) * (level ? 1.05 - 0.6 * t : 0.6 + 0.25 * random());
      twig(from, dir, reach / Math.max(0.3, Math.hypot(dir[0], dir[2])) * (level ? 0.7 : 0.62), r * (level ? 0.22 : 0.36), 0);
    }
  }
  const parts = [{ name: 'Wood', look: bark, opaque: true, mesh: wood }];
  if (soil.index.length) parts.push({ name: 'Soil', look: { ...bark, tint: [0.3, 0.22, 0.15, 1] }, opaque: true, mesh: soil });
  if (tufts.index.length) parts.push({ name: 'Moss', look: mossLook ?? { color: 'Gen_Moss.png', tint: [1, 1, 1, 1], cutoff: 0.4 }, mesh: tufts });
  return parts;
}

// The root plate of a tree that has fallen over, centred at `c` and tipped square to the trunk's
// foot `d`: a ball of earth under it and torn roots fanning out of the trunk over it, `R` across.
function rootPlate(wood, soil, c, d, b, R, trunk, lod, random) {
  const level = [Math.cos(b), 0, Math.sin(b)];
  const e1 = unit(add(level, d, -dot(level, d)));
  const e2 = cross(d, e1);
  const at = (a, out, up) => add(add(c, add([0, 0, 0].map((_, i) => Math.cos(a) * e1[i] + Math.sin(a) * e2[i]), [0, 0, 0], 0), out), d, up);
  const ball = [[-0.3, 0.15], [-0.22, 0.6], [-0.1, 0.84], [0.02, 0.9], [0.1, 0.62]].map(([up, r]) => [add(c, d, up * R), r * R]);
  ball.push([add(c, d, trunk * 0.9), trunk * 0.95]);
  const rs = ball.map((q) => q[1]);
  const radius = (t) => {
    const x = t * (rs.length - 1);
    const k = Math.min(rs.length - 2, Math.floor(x));
    return rs[k] + (rs[k + 1] - rs[k]) * (x - k);
  };
  sweep(soil, ball.map((q) => q[0]), radius, Math.max(7, Math.round(15 * lod.seg)), { rib: 0.16, ribs: 7, wraps: Math.max(2, Math.round((TAU * R * 0.8) / 3.4)) });
  const n = Math.max(5, Math.round(10 * lod.seg));
  const sides = Math.max(4, Math.round(7 * lod.seg));
  for (let k = 0; k < n; k++) {
    const a = (k / n) * TAU + (random() - 0.5) * 0.5;
    const reach = R * (0.85 + random() * 0.35);
    const path = [0, 0.25, 0.5, 0.75, 1].map((s) => at(a + (random() - 0.5) * 0.15 * s, s === 0 ? trunk * 0.5 : trunk * 0.4 + s * reach, s === 0 ? trunk * 1.2 : trunk * 0.3 - R * 0.14 * s * s + (random() - 0.5) * trunk * 0.3 * s));
    sweep(wood, path, (t) => trunk * (0.48 * (1 - t) ** 1.5 + 0.07), sides, { wraps: 1 });
    if (lod.seg >= 0.5) {
      const from = path[2];
      const s = random() < 0.5 ? -1 : 1;
      const twig = [0, 0.5, 1].map((q) => add(add(from, [0, 0, 0].map((_, i) => (Math.cos(a + s * 0.7) * e1[i] + Math.sin(a + s * 0.7) * e2[i]) * q * reach * 0.35), 1), d, -R * 0.12 * q));
      sweep(wood, twig, (t) => trunk * (0.16 * (1 - t) + 0.04), 3, { wraps: 1 });
    }
  }
}

// A clump of moss seen from the side: a ragged dark mass, its fringe hanging in wisps.
PICTURES['Gen_Moss.png'] = () => {
  const noise = noiseOf(233);
  return png((u, v) => {
    const dx = u - 0.5;
    const dy = v - 0.42;
    const r = Math.hypot(dx * 1.1, dy * (dy > 0 ? 0.7 : 1.4)) * 2;
    const edge = 0.62 + 0.3 * noise(u * 4, v * 4) + (dy > 0 ? 0.25 * Math.abs(Math.sin(u * TAU * 9 + noise(u, v) * 4)) : 0);
    const g = 0.55 + 0.6 * noise(u * 8, v * 8);
    return [g * 0.3, g * 0.34, g * 0.13, r < edge ? 1 : 0];
  }, 0.7);
};

// A short trunk bent and twisted, carrying dense flat pads of leaves at several heights, the lowest
// reaching out furthest.
// heading turns the trunk's lean to match retail's collision (radians in the model's x, z plane).
export function bonsai({ across, tall, trunk, bark, leaves: look, pads = 7, lean = 0.24, flat = false, heading }, lod, random) {
  const wood = newMesh();
  const crown = newMesh();
  const turned = random() * TAU;
  const a0 = heading ?? turned;
  const rings = Math.max(4, Math.round(9 * lod.seg));
  const sides = Math.max(5, Math.round(12 * lod.seg));
  const top = tall * 0.58;
  const points = Array.from({ length: rings + 1 }, (_, k) => {
    const t = k / rings;
    const off = across * lean * Math.sin(t * Math.PI * 0.85);
    const turn = a0 + t * 1.2;
    return [Math.cos(turn) * off, -0.8 + (top + 0.8) * t, Math.sin(turn) * off];
  });
  const centre = (y) => {
    const k = Math.min(rings - 1e-6, Math.max(0, (rings * (y + 0.8)) / (top + 0.8)));
    const i = Math.floor(k), f = k - i;
    return [points[i][0] + (points[i + 1][0] - points[i][0]) * f, points[i][2] + (points[i + 1][2] - points[i][2]) * f];
  };
  // The trunk stands on the model's middle where it meets the ground.
  const [gx, gz] = centre(0);
  for (const p of points) {
    p[0] -= gx;
    p[2] -= gz;
  }
  sweep(wood, points, flared(trunk, 0.8), sides, { wraps: 2, rib: 0.06, ribs: 5 });
  foot(wood, trunk, lod.seg, a0);
  const at = (y) => points[Math.min(rings, Math.max(0, Math.round((rings * (y + 0.8)) / (top + 0.8))))];
  for (let k = 0; k < pads; k++) {
    const f = k / Math.max(1, pads - 1);
    const b = a0 + k * 2.4 + random() * 0.5;
    const y = tall * (0.32 + 0.6 * f);
    const out = across * (0.3 - 0.16 * f) * (0.8 + 0.3 * random());
    const from = at(Math.min(top, y - tall * 0.12));
    const centre = [from[0] + Math.cos(b) * out, y, from[2] + Math.sin(b) * out];
    sweep(wood, [from, [(from[0] + centre[0]) / 2, (from[1] + centre[1]) / 2 + tall * 0.03, (from[2] + centre[2]) / 2], centre], (t) => trunk * 0.4 * (1 - t * 0.6), Math.max(4, sides - 5));
    const pad = newMesh();
    const rim = across * (0.24 - 0.08 * f);
    if (flat) {
      // A thin layer of leaves lying near level, its rim dipping a little.
      const count = Math.round(420 * (1 - 0.35 * f) * lod.keep);
      for (let c = 0; c < count; c++) {
        const a = random() * TAU;
        const r = rim * Math.sqrt(random());
        const edge = (r / rim) ** 2;
        tilted(pad, [Math.cos(a) * r, -tall * 0.06 * edge + (random() - 0.5) * tall * 0.05, Math.sin(a) * r], across * 0.1 * lod.grow ** 0.8 * (0.8 + random() * 0.4), random, -0.1 - 0.4 * edge, 0.2);
      }
    } else {
      shellCards(pad, { rim, y: 0, high: tall * 0.08, floor: -tall * 0.06, size: across * 0.09, count: Math.round(300 * (1 - 0.35 * f)), lod, random });
    }
    merge(crown, pad, centre);
  }
  return [
    { name: 'Bark', look: bark, opaque: true, mesh: wood },
    { name: 'Leaves', look, mesh: crown },
  ];
}

// A pruned palm's trunk: the stubs of cut fronds in crossing rows, dark in the clefts between them.
PICTURES['Gen_PalmPruned.png'] = () => {
  const noise = noiseOf(239);
  return png((u, v) => {
    const a = (((u * 4 + v * 9) % 1) + 1) % 1;
    const b = (((u * 4 - v * 9) % 1) + 1) % 1;
    const cleft = Math.min(Math.abs(a - 0.5), Math.abs(b - 0.5)) * 2;
    const stub = Math.min(1, cleft * 3.2) ** 0.7;
    const g = (0.22 + 0.7 * stub) * (0.8 + 0.4 * noise(u * 3, v * 3));
    return [g * 0.86, g * 0.8, g * 0.68, 1];
  });
};

// A treasure heap: a mound of coins on retail's footprint (setup 0x02000EC4, metres before the
// object's own scale; glTF's z is south), loose coins and cut gems over it, and by `style` a crown
// and sceptre ('crown'), a tipped goblet, coin stacks and rings ('spill') or an open casket and a
// string of pearls ('casket'). `top` is the mound's height, retail's 0.54.
export function hoard({ style = 'crown', top: tall = 0.52, coins = 380, gems = 10 }, lod, random) {
  let top = tall;
  const C = [-0.285, 0];
  const A = [0.655, 0.8];
  // Each take's heap: where its peak stands, how far it spreads and how tall it rises.
  const HEAPS = { crown: [[-0.08, 0.02], 1, top], spill: [[-0.12, 0.05], 0.78, 0.4], casket: [[-0.4, 0], 1, 0.3],
    purse: [[-0.4, 0], 0.82, 0.2], sack: [[-0.42, 0.02], 0.82, 0.24], pack: [[-0.45, 0], 0.82, 0.22] };
  const [peak, spread, rise] = HEAPS[style];
  top = rise;
  const lumps = noiseOf(311);
  // How far from the peak to the footprint's edge along direction (ux, uz), the edge a little ragged.
  const reach = (ux, uz) => {
    const dx = peak[0] - C[0];
    const dz = peak[1] - C[1];
    const a = (ux / A[0]) ** 2 + (uz / A[1]) ** 2;
    const b = 2 * ((dx * ux) / A[0] ** 2 + (dz * uz) / A[1] ** 2);
    const c = (dx / A[0]) ** 2 + (dz / A[1]) ** 2 - 1;
    const t = (-b + Math.sqrt(b * b - 4 * a * c)) / (2 * a);
    const w = Math.atan2(uz, ux);
    return spread * t * (0.96 + 0.04 * Math.sin(w * 3 + 1.3) + 0.02 * Math.sin(w * 7 + 0.4));
  };
  const height = (x, z) => {
    const dx = x - peak[0];
    const dz = z - peak[1];
    const d = Math.hypot(dx, dz);
    if (d < 1e-6) return top;
    const r = d / reach(dx / d, dz / d);
    if (r >= 1) return 0;
    const dome = (1 - r ** 1.9) ** 0.75;
    const lump = 1 + 0.12 * (lumps(x * 1.7 + 3.1, z * 1.7 + 1.7) - 0.5) + 0.06 * (lumps(x * 4.1, z * 4.1) - 0.5);
    return top * dome * lump;
  };
  const surfaceNormal = (x, z) => {
    const e = 0.01;
    const gx = (height(x + e, z) - height(x - e, z)) / (2 * e);
    const gz = (height(x, z + e) - height(x, z - e)) / (2 * e);
    return unit([-gx, 1, -gz]);
  };
  const inside = (spill = 1) => {
    for (;;) {
      const x = (random() * 2 - 1) * A[0] * spill;
      const z = (random() * 2 - 1) * A[1] * spill;
      if ((x / A[0]) ** 2 + (z / A[1]) ** 2 <= spill * spill) return [C[0] + x, C[1] + z];
    }
  };

  // The mound, rings round its peak out to the edge and a skirt under the floor.
  const heap = newMesh();
  const rings = Math.max(5, Math.round(18 * lod.seg));
  const sides = Math.max(8, Math.round(36 * lod.seg));
  for (let k = 0; k <= rings; k++) {
    for (let j = 0; j <= sides; j++) {
      const a = (j / sides) * TAU;
      const u = [Math.cos(a), Math.sin(a)];
      const f = k < rings ? (k / (rings - 1)) ** 0.85 : 1.03;
      const d = reach(u[0], u[1]) * f;
      const x = peak[0] + u[0] * d;
      const z = peak[1] + u[1] * d;
      const y = k < rings ? Math.max(0.004, height(x, z)) : -0.03;
      heap.position.push(x, y, z);
      heap.normal.push(...surfaceNormal(x, z));
      heap.uv.push(x / 0.6, z / 0.6);
    }
  }
  for (let k = 0; k < rings; k++) {
    for (let j = 0; j < sides; j++) {
      const p = k * (sides + 1) + j;
      heap.index.push(p, p + 1, p + sides + 1, p + 1, p + sides + 2, p + sides + 1);
    }
  }

  // Loose coins lying over it, some tipped on their neighbours, a few slid onto the floor; far
  // levels keep few, where the heap's picture of coins carries it.
  const coin = newMesh();
  const R = 0.028;
  const T = 0.006;
  const kept = Math.round(coins * 0.8 * lod.keep ** 2);
  const cs = Math.max(5, Math.round(6 * lod.seg));
  for (let i = 0; i < kept; i++) {
    const out = random() < (style === 'spill' ? 0.22 : 0.08);
    const [x, z] = out ? inside(1.08) : inside(0.97 * spread);
    const y = out ? 0 : height(x, z);
    const n = out ? [0, 1, 0] : tilt(surfaceNormal(x, z), 0.5 * random() ** 2, random() * TAU);
    disc(coin, [x + n[0] * (T / 2 + 0.002), y + n[1] * (T / 2 + 0.002), z + n[2] * (T / 2 + 0.002)], n, R * (0.85 + random() * 0.3), T, cs, random() * TAU);
  }

  // Cut gems, each drawn from its own colour's band of the gem picture (GEMS).
  const gem = newMesh();
  const COLOURS = [0, 1, 2, 3, 4, 5, 6];
  const placeGem = (x, z, r, colour, lie = 0.6) => {
    const n = tilt(surfaceNormal(x, z), lie * random(), random() * TAU);
    const y = height(x, z);
    cutGem(gem, [x + n[0] * r * 0.3, y + n[1] * r * 0.3, z + n[2] * r * 0.3], n, r, colour, random() * TAU);
  };
  for (let i = 0; i < gems; i++) {
    const [x, z] = inside(0.9);
    placeGem(x, z, 0.022 + random() * 0.018, COLOURS[i % COLOURS.length]);
  }
  const silver = newMesh();
  const gold = newMesh();
  const parts = [];
  const NAVY = 7;

  if (style === 'crown') {
    // A silver circlet tipped on the slope where retail's crown sits, five points each set with a
    // dark blue stone; a gold sceptre with a teal grip and a dark blue crystal head; two large stones.
    const at = [-0.56, 0, 0.3];
    at[1] = height(at[0], at[2]) - 0.02;
    const up = unit(add(surfaceNormal(at[0], at[2]), [0, 1, 0], 1.2));
    const from = silver.position.length;
    const band = Math.max(10, Math.round(28 * lod.seg));
    lathe(silver, [[0.125, 0], [0.13, 0.012], [0.13, 0.075], [0.125, 0.09], [0.112, 0.09], [0.108, 0.075], [0.108, 0.012], [0.112, 0]], band, () => 1, (r, a, y) => [(a / TAU) * 4, y * 6]);
    for (let p = 0; p < 5; p++) {
      const a = (p / 5) * TAU;
      const base = [Math.cos(a) * 0.12, 0.085, Math.sin(a) * 0.12];
      crownPoint(silver, base, 0.034, 0.12, a);
      cutGem(gem, [base[0], base[1] + 0.125, base[2]], [0, 1, 0], 0.017, NAVY, a);
    }
    placed(silver, from, at, up, 0.7);
    // The stones on the points went in with the gems: move them with the circlet.
    placedGems(gem, 5, at, up, 0.7);
    // The sceptre.
    const foot = [-0.43, height(-0.43, -0.28) - 0.06, -0.28];
    const head = [-0.6, 0.5, -0.38];
    const axis = unit([head[0] - foot[0], head[1] - foot[1], head[2] - foot[2]]);
    const len = Math.hypot(head[0] - foot[0], head[1] - foot[1], head[2] - foot[2]);
    const g = gold.position.length;
    const rs = Math.max(6, Math.round(12 * lod.seg));
    lathe(gold, [[0.012, 0], [0.012, len * 0.35], [0.02, len * 0.37], [0.012, len * 0.39], [0.012, len * 0.86], [0.03, len * 0.92], [0.034, len * 0.97], [0.02, len]], rs, () => 1, (r, a, y) => [a / TAU, y * 4]);
    placed(gold, g, foot, axis, 0);
    const grip = newMesh();
    lathe(grip, [[0.0135, len * 0.42], [0.0145, len * 0.6], [0.0135, len * 0.8]], rs, () => 1, (r, a, y) => [a / TAU, y * 4]);
    placed(grip, 0, foot, axis, 0);
    cutGem(gem, add(foot, axis, len + 0.03), axis, 0.03, NAVY, 0.3, 1.8);
    cutGem(gem, add(foot, axis, len * 0.37), axis, 0.012, COLOURS[0], 0);
    parts.push({ name: 'Grip', look: { color: 'Gen_Gem.png', tint: [0.04, 0.42, 0.45, 1], rough: 0.12 }, opaque: true, mesh: grip });
    placeGem(-0.14, 0.52, 0.05, COLOURS[1], 0.4);
    placeGem(0.14, 0.58, 0.04, COLOURS[6], 0.4);
  } else if (style === 'spill') {
    // A gold goblet tipped on its side at the heap's front, coins run out of its mouth, stacks of
    // coins standing about the heap's foot, and two gold rings each set with a stone.
    const g = gold.position.length;
    const ls = Math.max(8, Math.round(20 * lod.seg));
    lathe(gold, [[0.07, 0], [0.07, 0.008], [0.016, 0.02], [0.013, 0.08], [0.03, 0.1], [0.075, 0.15], [0.085, 0.21], [0.08, 0.215], [0.07, 0.15], [0.03, 0.108]], ls, () => 1, (r, a, y) => [(a / TAU) * 2, y * 4]);
    const cupAt = [-0.86, 0.08, -0.36];
    const mouth = unit([0.75, 0.1, 0.65]);
    placed(gold, g, cupAt, mouth, 0);
    for (let i = 0; i < Math.round(30 * lod.keep); i++) {
      const t = random() ** 0.7;
      const x = cupAt[0] + mouth[0] * (0.22 + t * 0.3) + (random() - 0.5) * (0.06 + t * 0.12);
      const z = cupAt[2] + mouth[2] * (0.22 + t * 0.3) + (random() - 0.5) * (0.06 + t * 0.12);
      const y = Math.max(height(x, z), 0);
      disc(coin, [x, y + T, z], tilt(y > 0 ? surfaceNormal(x, z) : [0, 1, 0], 0.5 * random(), random() * TAU), R, T, cs, random() * TAU);
    }
    const stacks = [[-0.8, 0.42, 7], [-0.62, 0.62, 4], [-0.18, 0.7, 5], [0.24, -0.55, 6]];
    for (const [x, z, n] of stacks) {
      const y0 = Math.max(0, height(x, z) - 0.01);
      const lean = tilt([0, 1, 0], 0.06, random() * TAU);
      for (let k = 0; k < n; k++) {
        const c = add([x + (random() - 0.5) * 0.006, y0 + T / 2, z + (random() - 0.5) * 0.006], lean, k * T * 1.05);
        disc(coin, c, lean, R * 0.97, T, cs, random() * TAU);
      }
    }
    for (const [x, z, colour] of [[-0.78, 0.1, COLOURS[2]], [-0.35, -0.48, COLOURS[0]]]) {
      const y = Math.max(0, height(x, z));
      const n = tilt(y > 0 ? surfaceNormal(x, z) : [0, 1, 0], 0.25, random() * TAU);
      const r0 = gold.position.length;
      const rs = Math.max(8, Math.round(16 * lod.seg));
      lathe(gold, [[0.03, 0], [0.034, 0.006], [0.034, 0.014], [0.03, 0.02], [0.026, 0.014], [0.026, 0.006]], rs, () => 1, (r, a, yy) => [a / TAU, yy * 20]);
      placed(gold, r0, [x, y + 0.004, z], n, 0);
      cutGem(gem, add([x, y + 0.004, z], n, 0.03), n, 0.014, colour, 0);
    }
  } else if (style === 'casket') {
    // An iron-bound casket tipped onto its front at the back of the heap, its lid knocked off,
    // the coins run out of its mouth into a lower heap before it; a string of pearls over its rim.
    // Built along z with its front toward -x, then tipped and set in place.
    const wood = newMesh();
    const iron = newMesh();
    const lid = newMesh();
    const L = 0.54;
    const D = 0.34;
    const H = 0.28;
    const th = 0.022;
    box(wood, [0, th / 2, 0], [D, th, L]);
    box(wood, [-D / 2 + th / 2, H / 2, 0], [th, H, L]);
    box(wood, [D / 2 - th / 2, H / 2, 0], [th, H, L]);
    box(wood, [0, H / 2, -L / 2 + th / 2], [D, H, th]);
    box(wood, [0, H / 2, L / 2 - th / 2], [D, H, th]);
    for (const z of [-L * 0.3, L * 0.3]) {
      box(iron, [-D / 2 - 0.003, H / 2, z], [0.006, H + 0.004, 0.03]);
      box(iron, [D / 2 + 0.003, H / 2, z], [0.006, H + 0.004, 0.03]);
    }
    box(iron, [-D / 2 - 0.006, H * 0.7, 0], [0.008, 0.07, 0.06]);
    // The lid, knocked off its hinges, leant against the heap's side; its straps outward.
    const lidIron = newMesh();
    box(lid, [0, th / 2, 0], [D, th, L]);
    for (const z of [-L * 0.3, L * 0.3]) box(lidIron, [0, th + 0.003, z], [D + 0.004, 0.006, 0.03]);
    for (const m of [lid, lidIron]) {
      turn(m, 0, [0, 1, 0], 0.4, [0, 0, 0]);
      turn(m, 0, [1, 0, 0], -0.5, [0, 0, 0]);
      moved(m, 0, [-0.22, 0.1, 0.46]);
    }
    // Coins heaped in its mouth and pearls over its front rim, in the casket's own frame.
    const fromCoin = coin.position.length;
    for (let i = 0; i < Math.round(80 * lod.keep); i++) {
      const x = (random() - 0.5) * (D - 0.05);
      const z = (random() - 0.5) * (L - 0.05);
      const y = H * 0.9 + 0.06 * (1 - (2 * x / D) ** 2) * (1 - (2 * z / L) ** 2) + random() * 0.015;
      disc(coin, [x, y, z], tilt([0, 1, 0], 0.45 * random(), random() * TAU), R, T, cs, random() * TAU);
    }
    const pearl = newMesh();
    const n = Math.round(24 * Math.max(0.5, lod.keep));
    for (let i = 0; i < n; i++) {
      const t = i / (n - 1);
      const z = -0.16 + t * 0.26;
      const sag = Math.sin(t * Math.PI);
      ball(pearl, [-D / 2 - 0.012 - 0.03 * sag, H + 0.01 - 0.13 * sag, z], 0.011, Math.max(4, Math.round(8 * lod.seg)));
    }
    // Tipped onto its front, its mouth toward the heap, its front edge 0.12 m in front of the middle.
    const at = [-0.12 + D / 2, 0, -0.08];
    for (const [m, from] of [[wood, 0], [iron, 0], [lid, 0], [coin, fromCoin], [pearl, 0]]) {
      turn(m, from, [0, 0, 1], 1.2, [-D / 2, 0, 0]);
      turn(m, from, [0, 1, 0], 0.25, [-D / 2, 0, 0]);
      moved(m, from, at);
    }
    parts.push(
      { name: 'Wood', look: generated('Gen_CasketWood.png', [0.34, 0.19, 0.09, 1], { rough: 0.7 }), opaque: true, mesh: wood },
      { name: 'Lid', look: generated('Gen_CasketWood.png', [0.34, 0.19, 0.09, 1], { rough: 0.7 }), opaque: true, mesh: lid },
      { name: 'Iron', look: { color: 'Gen_Coin.png', tint: [0.16, 0.15, 0.14, 1], rough: 0.45, metal: 0.8 }, opaque: true, mesh: iron },
      { name: 'LidIron', look: { color: 'Gen_Coin.png', tint: [0.16, 0.15, 0.14, 1], rough: 0.45, metal: 0.8 }, opaque: true, mesh: lidIron },
      { name: 'Pearls', look: { color: 'Gen_Gem.png', tint: [0.85, 0.82, 0.76, 1], rough: 0.22 }, opaque: true, mesh: pearl },
    );
    placeGem(-0.5, 0.4, 0.045, COLOURS[1], 0.4);
    placeGem(-0.6, -0.36, 0.04, COLOURS[0], 0.4);
  } else if (style === 'purse') {
    // Two leather purses: one fallen on its side, its drawstring loose and coins run out of its
    // mouth into the heap; the other still tied, sitting up against the heap's back.
    const leather = newMesh();
    const cord = newMesh();
    const open = bag(leather, { long: 0.4, girth: 0.155, neck: 0.72, gather: 0.55, flare: 0.95, crease: 0.08, seed: 3 }, lod);
    drawstring(cord, open, 0.006, lod);
    const fromCoin = coin.position.length;
    mouthCoins(coin, open, Math.round(14 * lod.keep), R, T, cs, random);
    for (const [m, from] of [[leather, 0], [cord, 0], [coin, fromCoin]]) {
      squash(m, from, 0.8, 1, 1);
      turn(m, from, [0, 0, 1], 1.4, [0, 0, 0]);
      turn(m, from, [0, 1, 0], -0.35, [0, 0, 0]);
      moved(m, from, [0.12, height(0.02, -0.05) + 0.1, -0.05]);
    }
    const tied = newMesh();
    const shut = bag(tied, { long: 0.28, girth: 0.11, neck: 0.7, gather: 0.25, flare: 0.5, crease: 0.1, seed: 5 }, lod);
    const tie = newMesh();
    drawstring(tie, shut, 0.005, lod);
    for (const m of [tied, tie]) {
      turn(m, 0, [1, 0, 0], 0.3, [0, 0, 0]);
      moved(m, 0, [-0.2, Math.max(0, height(-0.2, 0.5)) - 0.04, 0.5]);
    }
    merge(leather, tied, [0, 0, 0]);
    merge(cord, tie, [0, 0, 0]);
    parts.push(
      { name: 'Leather', look: generated('Gen_Leather.png', [0.2, 0.09, 0.035, 1], { rough: 0.62 }), opaque: true, mesh: leather },
      { name: 'Cord', look: generated('Gen_Leather.png', [0.12, 0.07, 0.035, 1], { rough: 0.8 }), opaque: true, mesh: cord },
    );
    placeGem(-0.6, 0.25, 0.04, COLOURS[4], 0.4);
    placeGem(-0.55, -0.05, 0.035, COLOURS[2], 0.4);
  } else if (style === 'sack') {
    // A burlap sack slumped on its side at the heap's back, its neck untied and the coins run out
    // of it; the rope that tied it lies loose beside.
    const cloth = newMesh();
    const rope = newMesh();
    const sack = bag(cloth, { long: 0.78, girth: 0.25, neck: 0.8, gather: 0.5, flare: 0.78, crease: 0.07, seed: 7 }, lod);
    const fromCoin = coin.position.length;
    mouthCoins(coin, sack, Math.round(22 * lod.keep), R, T, cs, random);
    for (const [m, from] of [[cloth, 0], [coin, fromCoin]]) {
      squash(m, from, 0.72, 1, 1);
      turn(m, from, [0, 0, 1], 1.42, [0, 0, 0]);
      turn(m, from, [0, 1, 0], 0.35, [0, 0, 0]);
      moved(m, from, [0.3, 0.17, 0.12]);
    }
    const loose = [];
    for (let k = 0; k <= 12; k++) {
      const t = k / 12;
      loose.push([-0.55 + t * 0.5, 0.012, 0.42 + 0.12 * Math.sin(t * 7) + 0.1 * t]);
    }
    loose.forEach((p) => (p[1] = Math.max(0.012, height(p[0], p[2]) + 0.01)));
    sweep(rope, loose, () => 0.011, Math.max(4, Math.round(7 * lod.seg)), { wraps: 1, perMeter: 3 });
    parts.push(
      { name: 'Burlap', look: generated('Gen_Burlap.png', [0.42, 0.3, 0.16, 1], { rough: 0.95 }), opaque: true, mesh: cloth },
      { name: 'Rope', look: generated('Gen_Burlap.png', [0.36, 0.28, 0.17, 1], { rough: 0.9 }), opaque: true, mesh: rope },
    );
    placeGem(-0.62, 0.3, 0.045, COLOURS[0], 0.4);
    placeGem(-0.45, -0.32, 0.04, COLOURS[5], 0.4);
  } else {
    // An adventurer's rucksack dropped on its back at the heap's back, its flap thrown open and
    // the coins run out of it, its straps under it and a bedroll still buckled across its foot.
    const canvas = newMesh();
    const strap = newMesh();
    const iron = newMesh();
    const roll = newMesh();
    const body = bag(canvas, { long: 0.5, girth: 0.21, neck: 0.92, gather: 0.86, flare: 0.92, square: 0.75, crease: 0.04, seed: 11 }, lod);
    // The flap, sewn along the back of the mouth, thrown open and lying before it in the back's plane.
    const flap = newMesh();
    box(flap, [0, body.long + 0.15, -body.girth * 0.93], [0.3, 0.3, 0.008]);
    merge(strap, flap, [0, 0, 0]);
    // Two shoulder straps down the back, and the bedroll across the foot.
    for (const x of [-0.08, 0.08]) {
      const pts = [];
      for (let k = 0; k <= 8; k++) {
        const t = k / 8;
        pts.push([x, 0.06 + t * 0.36, -body.girth * 0.95 - 0.03 * Math.sin(t * Math.PI)]);
      }
      sweep(strap, pts, () => 0.012, 4, { wraps: 1, perMeter: 3 });
      box(iron, [x, 0.08, -body.girth * 0.95], [0.04, 0.008, 0.012]);
    }
    const r0 = roll.position.length;
    lathe(roll, [[0.001, -0.22], [0.075, -0.215], [0.08, -0.2], [0.08, 0.2], [0.075, 0.215], [0.001, 0.22]], Math.max(8, Math.round(16 * lod.seg)), () => 1, (r, a, y) => [(a / TAU) * 2, y * 2]);
    turn(roll, r0, [0, 0, 1], Math.PI / 2, [0, 0, 0]);
    moved(roll, r0, [0, -0.07, -0.02]);
    const fromCoin = coin.position.length;
    mouthCoins(coin, body, Math.round(18 * lod.keep), R, T, cs, random);
    for (const [m, from] of [[canvas, 0], [strap, 0], [iron, 0], [roll, 0], [coin, fromCoin]]) {
      squash(m, from, 1, 1, 0.8);
      turn(m, from, [1, 0, 0], -1.3, [0, 0, 0]);
      turn(m, from, [0, 1, 0], Math.PI / 2 + 0.3, [0, 0, 0]);
      moved(m, from, [0.15, 0.17, 0.02]);
    }
    parts.push(
      { name: 'Canvas', look: generated('Gen_Burlap.png', [0.3, 0.27, 0.17, 1], { rough: 0.9 }), opaque: true, mesh: canvas },
      { name: 'Straps', look: generated('Gen_Leather.png', [0.16, 0.08, 0.035, 1], { rough: 0.6 }), opaque: true, mesh: strap },
      { name: 'Bedroll', look: generated('Gen_Burlap.png', [0.22, 0.08, 0.05, 1], { rough: 0.95 }), opaque: true, mesh: roll },
      { name: 'Buckles', look: { color: 'Gen_Coin.png', tint: [0.16, 0.15, 0.14, 1], rough: 0.45, metal: 0.8 }, opaque: true, mesh: iron },
    );
    placeGem(-0.6, 0.3, 0.045, COLOURS[3], 0.4);
    placeGem(-0.5, -0.35, 0.04, COLOURS[1], 0.4);
  }
  const made = [
    { name: 'Heap', look: { color: 'Gen_CoinBed.png', tint: GOLD_BED, rough: 0.45 }, opaque: true, mesh: heap },
    { name: 'Coins', look: { color: 'Gen_Coin.png', tint: GOLD, rough: 0.3, metal: 0.6 }, opaque: true, mesh: coin },
    { name: 'Gold', look: { color: 'Gen_Coin.png', tint: GOLD, rough: 0.25, metal: 0.7 }, opaque: true, mesh: gold },
    { name: 'Silver', look: { color: 'Gen_Coin.png', tint: [0.9, 0.9, 0.88, 1], rough: 0.25, metal: 0.8 }, opaque: true, mesh: silver },
    { name: 'Gems', look: { color: 'Gen_Gems.png', tint: [1, 1, 1, 1], rough: 0.05 }, opaque: true, mesh: gem },
    ...parts,
  ];
  // Retail's part lies a quarter turn about its setup: its mesh's east is the setup's north.
  for (const p of made) turn(p.mesh, 0, [0, 1, 0], Math.PI / 2, [0, 0, 0]);
  return made;
}

// The heap's gold, linear: over the coin bed picture, about retail's yellow; the coins' a little paler.
const GOLD_BED = [1, 0.68, 0.1, 1];
const GOLD = [1, 0.72, 0.22, 1];

// `n` tipped by `by` radians toward the heading `w`.
function tilt(n, by, w) {
  const a = unit(Math.abs(n[1]) < 0.9 ? cross(n, [0, 1, 0]) : cross(n, [1, 0, 0]));
  const b = cross(n, a);
  const d = add(a.map((v) => v * Math.cos(w)), b, Math.sin(w));
  return unit(add(n.map((v) => v * Math.cos(by)), d, Math.sin(by)));
}

// Two axes square to `n`, turned `spin` about it.
function across(n, spin) {
  const a0 = unit(Math.abs(n[1]) < 0.9 ? cross(n, [0, 1, 0]) : cross(n, [1, 0, 0]));
  const b0 = cross(n, a0);
  const a = add(a0.map((v) => v * Math.cos(spin)), b0, Math.sin(spin));
  return [a, cross(n, a)];
}

// A coin at `c` facing `n`, `r` round and `t` thick: its face drawn with the coin picture, its edge
// with the picture's rim.
function disc(mesh, c, n, r, t, sides, spin) {
  const [a, b] = across(n, spin);
  const top = add(c, n, t / 2);
  const low = add(c, n, -t / 2);
  const base = mesh.position.length / 3;
  mesh.position.push(...top);
  mesh.normal.push(...n);
  mesh.uv.push(0.5, 0.5);
  for (let j = 0; j <= sides; j++) {
    const w = (j / sides) * TAU;
    const d = add(a.map((v) => v * Math.cos(w)), b, Math.sin(w));
    mesh.position.push(...add(top, d, r));
    mesh.normal.push(...n);
    mesh.uv.push(0.5 + 0.48 * Math.cos(w), 0.5 + 0.48 * Math.sin(w));
  }
  for (let j = 0; j < sides; j++) mesh.index.push(base, base + 1 + j, base + 2 + j);
  const edge = mesh.position.length / 3;
  for (let j = 0; j <= sides; j++) {
    const w = (j / sides) * TAU;
    const d = add(a.map((v) => v * Math.cos(w)), b, Math.sin(w));
    mesh.position.push(...add(top, d, r), ...add(low, d, r));
    mesh.normal.push(...d, ...d);
    mesh.uv.push(0.02, j / sides, 0.04, j / sides);
  }
  for (let j = 0; j < sides; j++) {
    const p = edge + j * 2;
    mesh.index.push(p, p + 1, p + 2, p + 2, p + 1, p + 3);
  }
}

// A cut stone at `c`, its table facing `n`, `r` across its girdle and `long` times as deep below
// it, every facet flat; `colour` is laid on its vertices.
function cutGem(mesh, c, n, r, band, spin, long = 1) {
  const [a, b] = across(n, spin);
  const k = 8;
  const ring = (rr, h, off) => Array.from({ length: k }, (_, j) => {
    const w = ((j + off) / k) * TAU;
    return add(add(c, n, h * r), add(a.map((v) => v * Math.cos(w)), b, Math.sin(w)), rr * r);
  });
  const table = ring(0.55, 0.42, 0.5);
  const girdle = ring(1, 0, 0);
  const culet = add(c, n, -0.95 * r * long);
  const tableTop = add(c, n, 0.42 * r);
  // Each facet takes its own spot along the band, so neighbouring facets differ in shade.
  let facet = 0;
  const tri = (p, q0, s0) => {
    // Every facet wound to face away from the stone's middle.
    let [q, s] = [q0, s0];
    let f = unit(cross([q[0] - p[0], q[1] - p[1], q[2] - p[2]], [s[0] - p[0], s[1] - p[1], s[2] - p[2]]));
    const mid = [(p[0] + q[0] + s[0]) / 3 - c[0], (p[1] + q[1] + s[1]) / 3 - c[1], (p[2] + q[2] + s[2]) / 3 - c[2]];
    if (dot(f, mid) < 0) {
      [q, s] = [s, q];
      f = f.map((x) => -x);
    }
    const base = mesh.position.length / 3;
    const v = ((facet++ * 0.37) % 1) * 0.9 + 0.05;
    for (const p0 of [p, q, s]) {
      mesh.position.push(...p0);
      mesh.normal.push(...f);
      mesh.uv.push((band + 0.5) / GEMS.length, v);
    }
    mesh.index.push(base, base + 1, base + 2);
  };
  for (let j = 0; j < k; j++) {
    const j1 = (j + 1) % k;
    tri(tableTop, table[j1], table[j]);
    tri(table[j], table[j1], girdle[j1]);
    tri(table[j], girdle[j1], girdle[j]);
    tri(girdle[j], girdle[j1], culet);
  }
}

// The stones' colours, each a band of Gen_Gems.png: ruby, emerald, sapphire, amethyst, topaz,
// teal, pink and a dark blue.
const GEMS = [[0.75, 0.06, 0.12], [0.08, 0.6, 0.24], [0.1, 0.24, 0.78], [0.5, 0.2, 0.72], [0.92, 0.6, 0.12], [0.12, 0.64, 0.68], [0.92, 0.32, 0.68], [0.1, 0.14, 0.45]];

// A pointed spike on a crown's rim: a four-sided pyramid from `base`, `w` wide and `h` tall.
function crownPoint(mesh, base, w, h, a) {
  const out = [Math.cos(a), 0, Math.sin(a)];
  const side = [-Math.sin(a), 0, Math.cos(a)];
  const tip = add(base, [0, 1, 0], h);
  const q = [add(base, side, w / 2), add(base, out, w / 4), add(base, side, -w / 2), add(base, out, -w / 4)];
  for (let j = 0; j < 4; j++) {
    let p = q[j];
    let s = q[(j + 1) % 4];
    let f = unit(cross([s[0] - p[0], s[1] - p[1], s[2] - p[2]], [tip[0] - p[0], tip[1] - p[1], tip[2] - p[2]]));
    if (dot(f, [p[0] + s[0] - 2 * base[0], 0, p[2] + s[2] - 2 * base[2]]) < 0) {
      [p, s] = [s, p];
      f = f.map((x) => -x);
    }
    const i = mesh.position.length / 3;
    mesh.position.push(...p, ...s, ...tip);
    mesh.normal.push(...f, ...f, ...f);
    mesh.uv.push(0, 0, 1, 0, 0.5, 1);
    mesh.index.push(i, i + 1, i + 2);
  }
}

// An axis-aligned box centred on `c`, `s` its sides, each face its own normal.
function box(mesh, c, s) {
  const h = s.map((v) => v / 2);
  const faces = [[[1, 0, 0], [0, 1, 0], [0, 0, 1]], [[-1, 0, 0], [0, 1, 0], [0, 0, -1]], [[0, 1, 0], [0, 0, 1], [1, 0, 0]], [[0, -1, 0], [0, 0, -1], [1, 0, 0]], [[0, 0, 1], [0, 1, 0], [-1, 0, 0]], [[0, 0, -1], [0, 1, 0], [1, 0, 0]]];
  for (const [n, u, v] of faces) {
    const centre = c.map((x, i) => x + n[i] * h[i]);
    const du = u.map((x, i) => x * h[i]);
    const dv = v.map((x, i) => x * h[i]);
    const i0 = mesh.position.length / 3;
    for (const [su, sv] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
      const p = centre.map((x, i) => x + du[i] * su + dv[i] * sv);
      mesh.position.push(...p);
      mesh.normal.push(...n);
      mesh.uv.push((p[0] + p[2]) * 3 * Math.abs(u[0] + u[2]) + p[1] * 3 * Math.abs(u[1]), (p[0] + p[2]) * 3 * Math.abs(v[0] + v[2]) + p[1] * 3 * Math.abs(v[1]));
    }
    const fn = cross(du, dv);
    if (dot(fn, n) > 0) mesh.index.push(i0, i0 + 1, i0 + 2, i0, i0 + 2, i0 + 3);
    else mesh.index.push(i0, i0 + 2, i0 + 1, i0, i0 + 3, i0 + 2);
  }
}

// A small round bead at `c`.
function ball(mesh, c, r, sides) {
  const from = mesh.position.length;
  const rows = Math.max(3, Math.round(sides / 2));
  const profile = Array.from({ length: rows + 1 }, (_, k) => {
    const t = (k / rows) * Math.PI;
    return [Math.max(0.0005, Math.sin(t) * r), -Math.cos(t) * r];
  });
  lathe(mesh, profile, sides, () => 1, (rr, a, y) => [a / TAU, 0.5 + y / (2 * r)]);
  moved(mesh, from, c);
}

// Turns `mesh` from position index `from` by `angle` about `axis` through `pivot`.
function turn(mesh, from, axis, angle, pivot) {
  const k = unit(axis);
  const rot = (v) => {
    const c = Math.cos(angle);
    const s = Math.sin(angle);
    const kv = cross(k, v);
    const d = dot(k, v) * (1 - c);
    return [v[0] * c + kv[0] * s + k[0] * d, v[1] * c + kv[1] * s + k[1] * d, v[2] * c + kv[2] * s + k[2] * d];
  };
  for (let i = from; i < mesh.position.length; i += 3) {
    const p = rot([mesh.position[i] - pivot[0], mesh.position[i + 1] - pivot[1], mesh.position[i + 2] - pivot[2]]);
    mesh.position[i] = p[0] + pivot[0];
    mesh.position[i + 1] = p[1] + pivot[1];
    mesh.position[i + 2] = p[2] + pivot[2];
    const n = rot([mesh.normal[i], mesh.normal[i + 1], mesh.normal[i + 2]]);
    mesh.normal[i] = n[0];
    mesh.normal[i + 1] = n[1];
    mesh.normal[i + 2] = n[2];
  }
}

// Stands what `mesh` holds from position index `from` (made upright about the origin) at `at`, its
// up along `up`, turned `spin` about it.
function placed(mesh, from, at, up, spin) {
  const u = unit(up);
  const axis = cross([0, 1, 0], u);
  const s = Math.hypot(...axis);
  if (spin) turn(mesh, from, [0, 1, 0], spin, [0, 0, 0]);
  if (s > 1e-6) turn(mesh, from, axis, Math.atan2(s, u[1]), [0, 0, 0]);
  moved(mesh, from, at);
}

// The last `count` stones cut into `mesh` (laid about the origin), stood with the crown that holds them.
function placedGems(mesh, count, at, up, spin) {
  const from = mesh.position.length - count * 8 * 4 * 3 * 3;
  placed(mesh, from, at, up, spin);
}

// A coin's face: a raised rim, a groove inside it and a sun of eight rays stamped in its field.
PICTURES['Gen_Coin.png'] = () => {
  const noise = noiseOf(331);
  return png((u, v) => {
    const dx = u - 0.5;
    const dy = v - 0.5;
    const r = Math.hypot(dx, dy) * 2;
    const a = Math.atan2(dy, dx);
    let g = 0.8 + 0.12 * noise(u * 3, v * 3);
    if (r > 0.86) g = 0.95;
    else if (r > 0.8) g = 0.6;
    else if (r < 0.2) g = 0.95 - r;
    else if (r < 0.62 && Math.abs(Math.sin(a * 4)) < 0.22 * (1 - r)) g = 0.98;
    else if (Math.abs(r - 0.68) < 0.02) g = 0.7;
    return [g, g, g, 1];
  }, 0.12);
};

// Coins heaped edge over edge: each lit by its own tilt, its rim bright, dark between them.
PICTURES['Gen_CoinBed.png'] = () => {
  const random = seeded(377);
  const discs = Array.from({ length: 900 }, () => ({ u: random(), v: random(), r: 0.035 + random() * 0.02, lit: 0.55 + random() * 0.45, tu: random() - 0.5, tv: random() - 0.5 }));
  return png((u, v) => {
    let best = null;
    for (let i = discs.length - 1; i >= 0; i--) {
      const d = discs[i];
      let du = u - d.u;
      let dv = v - d.v;
      du -= Math.round(du);
      dv -= Math.round(dv);
      const r = Math.hypot(du, dv) / d.r;
      if (r < 1) {
        best = [d, r, du / d.r, dv / d.r];
        break;
      }
    }
    if (!best) return [0.25, 0.22, 0.18, 1];
    const [d, r, du, dv] = best;
    const slope = 0.85 + 0.3 * (du * d.tu + dv * d.tv);
    const rim = r > 0.86 ? 1.12 : r > 0.8 ? 0.7 : 1;
    const g = d.lit * slope * rim * (r > 0.96 ? 0.55 : 1);
    return [g, g, g, 1];
  }, 0.25);
};

// A pearl's or an enamel's body: pale, a little clouded, its colour from the material's tint.
PICTURES['Gen_Gem.png'] = () => {
  const noise = noiseOf(341);
  return png((u, v) => {
    const g = 0.86 + 0.14 * noise(u * 2, v * 2);
    return [g, g, g, 1];
  }, 0.1);
};

// Oak boards for a casket: grain along their length, dark seams between them.
PICTURES['Gen_CasketWood.png'] = () => {
  const noise = noiseOf(353);
  return png((u, v) => {
    const board = Math.floor(v * 4);
    const seam = Math.abs(v * 4 - Math.round(v * 4)) < 0.03 ? 0.4 : 1;
    const grain = 0.86 + 0.14 * Math.sin(v * 160 + noise(u * 2 + board, v) * 8 + board * 3);
    const g = (0.7 + 0.3 * noise(u * 3, v * 3 + board)) * grain * seam;
    return [g, g * 0.9, g * 0.8, 1];
  }, 0.4);
};

// The stones' colours side by side, each band clouded from dark at its foot to bright at its head.
PICTURES['Gen_Gems.png'] = () => {
  const noise = noiseOf(359);
  return png((u, v) => {
    const c = GEMS[Math.min(GEMS.length - 1, Math.floor(u * GEMS.length))];
    const g = 0.55 + 0.65 * v + 0.2 * (noise(u * 4, v * 4) - 0.5);
    return [c[0] * g, c[1] * g, c[2] * g, 1];
  }, 0.05);
};

// A soft bag along +y from its foot at the origin to its open mouth at `long`: `girth` round at
// its widest, gathered at `neck` of its length to `gather` of that and flared to `flare` at the
// mouth, its cloth creased most about the neck; `square` from 0 to 1 squares its sides (a
// rucksack). Wound outward. Gives back its shape for drawstring() and mouthCoins().
function bag(mesh, { long, girth, neck = 0.78, gather = 0.45, flare = 0.8, square = 0, crease = 0.06, seed = 1 }, lod) {
  const noise = noiseOf(seed);
  const rings = Math.max(6, Math.round(24 * lod.seg));
  const sides = Math.max(8, Math.round(28 * lod.seg));
  const shape = [[0, 0.05], [0.05, 0.62], [0.16, 0.9], [0.42, 1], [neck - 0.12, 0.9], [neck, gather], [1, flare]];
  const at = (t) => {
    let k = 0;
    while (k < shape.length - 2 && t > shape[k + 1][0]) k++;
    const [t0, r0] = shape[k];
    const [t1, r1] = shape[k + 1];
    const u = Math.min(1, Math.max(0, (t - t0) / (t1 - t0)));
    return r0 + (r1 - r0) * u * u * (3 - 2 * u);
  };
  const e = 1 - 0.75 * square;
  const base = mesh.position.length / 3;
  const grid = [];
  for (let k = 0; k <= rings; k++) {
    const t = k / rings;
    const near = Math.exp(-(((t - neck) / 0.12) ** 2));
    for (let j = 0; j <= sides; j++) {
      const a = (j / sides) * TAU;
      const c = Math.cos(a);
      const sn = Math.sin(a);
      const fold = crease * (0.4 + 1.6 * near) * (2 * (noise((j % sides) / sides * 3 + seed * 0.1, t * 1.5) - 0.5) + 0.6 * Math.sin(a * 9 + seed));
      const r = girth * at(t) * (1 + fold);
      grid.push([Math.sign(c) * Math.abs(c) ** e * r, t * long, Math.sign(sn) * Math.abs(sn) ** e * r]);
      mesh.uv.push((a / TAU) * 3, t * long * 3);
    }
  }
  const row = sides + 1;
  for (let k = 0; k <= rings; k++) {
    for (let j = 0; j <= sides; j++) {
      const p = grid[k * row + j];
      const up = grid[Math.min(rings, k + 1) * row + j];
      const down = grid[Math.max(0, k - 1) * row + j];
      const next = grid[k * row + ((j + 1) % sides)];
      const prev = grid[k * row + ((j + sides - 1) % sides)];
      let n = unit(cross([up[0] - down[0], up[1] - down[1], up[2] - down[2]], [next[0] - prev[0], next[1] - prev[1], next[2] - prev[2]]));
      if (dot(n, [p[0], 0, p[2]]) < 0) n = n.map((v) => -v);
      if (k === 0) n = [0, -1, 0];
      mesh.position.push(...p);
      mesh.normal.push(...n);
    }
  }
  for (let k = 0; k < rings; k++) {
    for (let j = 0; j < sides; j++) {
      const p = base + k * row + j;
      mesh.index.push(p, p + row, p + 1, p + 1, p + row, p + row + 1);
    }
  }
  return { long, girth, neck, gather, flare };
}

// A cord drawn round a bag's neck (bag()), `thick` through, its two ends hung down its side.
function drawstring(mesh, b, thick, lod) {
  const r = b.girth * b.gather * 1.04;
  const y = b.neck * b.long;
  const loop = [];
  for (let k = 0; k <= 16; k++) {
    const a = (k / 16) * TAU;
    loop.push([Math.cos(a) * r, y + 0.004 * Math.sin(a * 3), Math.sin(a) * r]);
  }
  const sides = Math.max(4, Math.round(6 * lod.seg));
  sweep(mesh, loop, () => thick, sides, { wraps: 1, perMeter: 4 });
  for (const off of [-0.25, 0.25]) {
    const end = [];
    for (let k = 0; k <= 6; k++) {
      const t = k / 6;
      const a = off + t * 0.1;
      end.push([Math.cos(a) * (r + t * 0.02), y - t * b.long * 0.35, Math.sin(a) * (r + t * 0.02)]);
    }
    sweep(mesh, end, () => thick, sides, { wraps: 1, perMeter: 4 });
  }
}

// `count` coins heaped in a bag's open mouth (bag()), in the bag's own frame.
function mouthCoins(coin, b, count, R, T, sides, random) {
  for (let i = 0; i < count; i++) {
    const a = random() * TAU;
    const r = Math.sqrt(random()) * b.girth * b.flare * 0.8;
    const y = b.long * (0.86 + random() * 0.14);
    disc(coin, [Math.cos(a) * r, y, Math.sin(a) * r], tilt([0, -1, 0], 0.4 + random(), random() * TAU), R, T, sides, random() * TAU);
  }
}

// Scales what `mesh` holds from position index `from` by sx, sy and sz, its normals with it.
function squash(mesh, from, sx, sy, sz) {
  for (let i = from; i < mesh.position.length; i += 3) {
    mesh.position[i] *= sx;
    mesh.position[i + 1] *= sy;
    mesh.position[i + 2] *= sz;
    const n = unit([mesh.normal[i] / sx, mesh.normal[i + 1] / sy, mesh.normal[i + 2] / sz]);
    mesh.normal[i] = n[0];
    mesh.normal[i + 1] = n[1];
    mesh.normal[i + 2] = n[2];
  }
}

// Leather: a fine pebbled grain, darker creases running across it and worn, paler patches.
PICTURES['Gen_Leather.png'] = () => {
  const noise = noiseOf(367);
  const wear = noiseOf(373);
  return png((u, v) => {
    const pebble = 0.88 + 0.12 * noise(u * 16, v * 16);
    // Creases wander: where the coarse noise crosses its middle, in every direction.
    const crease = Math.abs(wear(u * 4 + 0.3, v * 4) - 0.5) < 0.012 ? 0.72 : 1;
    const g = pebble * crease * (0.85 + 0.35 * wear(u * 1.5, v * 1.5));
    return [g, g * 0.97, g * 0.94, 1];
  }, 0.3);
};

// Burlap: a coarse open weave of uneven threads, slubs in them and dark gaps between.
PICTURES['Gen_Burlap.png'] = () => {
  const noise = noiseOf(379);
  return png((u, v) => {
    const n = 40;
    const wu = Math.abs(Math.sin(u * Math.PI * n + noise(u, v * 3) * 2));
    const wv = Math.abs(Math.sin(v * Math.PI * n + noise(u * 3, v) * 2));
    const over = Math.floor(u * n) % 2 === Math.floor(v * n) % 2 ? wu : wv;
    const gap = wu < 0.18 && wv < 0.18 ? 0.35 : 1;
    const g = (0.62 + 0.38 * over) * gap * (0.82 + 0.3 * noise(u * 6, v * 6));
    return [g, g * 0.95, g * 0.86, 1];
  }, 0.25);
};

// Bedding: the sleeping mat and the bedroll. Their cloth, fur and leather are worked out here,
// each as a picture, a normal map and a map of occlusion (red) and roughness (green).
const smooth01 = (t) => {
  const x = Math.min(1, Math.max(0, t));
  return x * x * (3 - 2 * x);
};
const fract = (x) => x - Math.floor(x);

// One material's fields, worked out once: `field(u, v)` gives { c, h, rough, ao } at a texel.
function fields(field, wide = SIZE, high = SIZE) {
  let made = null;
  return () => {
    if (made) return made;
    const n = wide * high;
    made = { c: new Float32Array(n * 3), h: new Float32Array(n), rough: new Float32Array(n), ao: new Float32Array(n) };
    for (let y = 0; y < high; y++) {
      for (let x = 0; x < wide; x++) {
        const k = y * wide + x;
        const f = field((x + 0.5) / wide, (y + 0.5) / high);
        made.c.set(f.c, k * 3);
        made.h[k] = f.h;
        made.rough[k] = f.rough;
        made.ao[k] = f.ao;
      }
    }
    return made;
  };
}

// Writes `name`.png, `name`_Normal.png and `name`_ORM.png from a material's fields; `depth` sets
// how steep its height reads and `grit` how much of the common grain its colour takes.
function cloth(name, field, depth, grit = 0.25, wide = SIZE, high = SIZE) {
  const f = fields(field, wide, high);
  const at = (u, v) => {
    const x = ((Math.floor(u * wide) % wide) + wide) % wide;
    const y = ((Math.floor(v * high) % high) + high) % high;
    return y * wide + x;
  };
  const [eu, ev] = [1 / wide, 1 / high];
  PICTURES[`${name}.png`] = () => png((u, v) => {
    const k = at(u, v);
    return [f().c[k * 3], f().c[k * 3 + 1], f().c[k * 3 + 2], 1];
  }, grit, wide, high);
  PICTURES[`${name}_Normal.png`] = () => png((u, v) => {
    const h = f().h;
    const dx = h[at(u + eu, v)] - h[at(u - eu, v)];
    const dy = h[at(u, v + ev)] - h[at(u, v - ev)];
    const n = unit([-dx * depth, dy * depth, 1]);
    return [n[0] * 0.5 + 0.5, n[1] * 0.5 + 0.5, n[2] * 0.5 + 0.5, 1];
  }, 0, wide, high);
  PICTURES[`${name}_ORM.png`] = () => png((u, v) => {
    const k = at(u, v);
    return [f().ao[k], f().rough[k], 0, 1];
  }, 0, wide, high);
  return (tint = [1, 1, 1, 1]) => ({ color: `${name}.png`, normal: `${name}_Normal.png`, orm: `${name}_ORM.png`, tint });
}

// Hair lying in locks that follow a slow flow round the picture: each lock a long teardrop, its
// root end fuller; the lock lying uppermost at a texel is the one seen. Returns the lock and where
// in it the texel lies (t along it from root to tip, b across it).
function lockField(seed, { cells = 22, per = 4, long = 0.12, wide = 0.02, swirl = 0.9 }) {
  const random = seeded(seed);
  const flow = noiseOf(seed + 7);
  const locks = [];
  for (let j = 0; j < cells; j++) {
    for (let i = 0; i < cells; i++) {
      for (let k = 0; k < per; k++) {
        const x = (i + random()) / cells;
        const y = (j + random()) / cells;
        const a = Math.PI / 2 + swirl * (flow(x, y) - 0.5) * 2 + (random() - 0.5) * 0.25;
        locks.push({ i, j, x, y, ca: Math.cos(a), sa: Math.sin(a), long: long * (0.7 + 0.6 * random()), wide: wide * (0.75 + 0.5 * random()), z: random(), tone: random() });
      }
    }
  }
  const grid = [];
  for (const l of locks) (grid[l.j * cells + l.i] ??= []).push(l);
  const reach = Math.ceil(long * 0.8 * cells);
  return (u, v) => {
    const ci = Math.floor(u * cells);
    const cj = Math.floor(v * cells);
    let best = null;
    let top = -1;
    for (let dj = -reach; dj <= reach; dj++) {
      for (let di = -reach; di <= reach; di++) {
        const list = grid[(((cj + dj) % cells) + cells) % cells * cells + (((ci + di) % cells) + cells) % cells];
        for (const l of list ?? []) {
          let dx = u - l.x;
          let dy = v - l.y;
          dx -= Math.round(dx);
          dy -= Math.round(dy);
          const along = dx * l.ca + dy * l.sa;
          const across = -dx * l.sa + dy * l.ca;
          const t = along / l.long + 0.5;
          if (t <= 0 || t >= 1) continue;
          const w = l.wide * Math.sin(Math.PI * t) ** 0.5 * (1.2 - 0.5 * t);
          const b = across / w;
          if (Math.abs(b) >= 1) continue;
          const lift = (1 - b * b) * (0.5 + 0.5 * t);
          if (l.z + lift * 0.5 > top) {
            top = l.z + lift * 0.5;
            best = { t, b, lift, l, along, across };
          }
        }
      }
    }
    return best;
  };
}

// The end of the bedroll: its fur, wool and linen rolled together in a spiral, seen end on. The
// rim (radius 1 in the picture's disc) rises one layer each turn from angle 0, as the roll's skin does.
export const ROLL_PITCH = 0.28;
const ROLL_END = cloth('Gen_RollEnd', (() => {
  const ends = noiseOf(467);
  const wool = noiseOf(471);
  const soil = noiseOf(473);
  return (u, v) => {
    const x = (u - 0.5) / 0.48;
    const y = (v - 0.5) / 0.48;
    // The layers wander: rolled by hand, not on a lathe.
    const r = Math.hypot(x, y) + 0.035 * (ends(u * 2 + 0.4, v * 2) - 0.5);
    const phi = fract(Math.atan2(y, x) / TAU);
    const rim = 1 - ROLL_PITCH + ROLL_PITCH * phi;
    if (r < 0.13) return { c: [0.08, 0.07, 0.06], h: 0, rough: 1, ao: 0.3 };
    // How far into its turn, from the rim inward: fur, then linen, then wool, then the gap.
    const fray = 0.06 * (GRAIN(u * 3, v * 3) - 0.5);
    const s = fract((rim - Math.min(r, rim)) / ROLL_PITCH + fray);
    const hair = 0.75 + 0.5 * ends(u * 24, v * 24) * GRAIN(u, v);
    // Grime, heaviest round the outside where hands and floors reach it.
    const dirt = smooth01((soil(u * 3, v * 3) - 0.4) * 2.5) * 0.7 + 0.35 * smooth01((r - 0.55) * 2.5);
    const k = 1 - 0.4 * Math.min(1, dirt);
    const worn = (f) => ({ ...f, c: [f.c[0] * k * 1.02, f.c[1] * k, f.c[2] * k * 0.9], rough: Math.min(1, f.rough + 0.08 * dirt) });
    if (s < 0.2) {
      const b = s / 0.2;
      const g = (0.24 + 0.2 * hair) * (0.8 + 0.2 * Math.sin(Math.PI * b));
      return worn({ c: [g * 1.06, g * 0.98, g * 0.88], h: 0.6 + 0.4 * Math.sin(Math.PI * b) * hair, rough: 0.9, ao: 0.6 + 0.4 * Math.sin(Math.PI * b) });
    }
    if (s < 0.66) {
      const b = (s - 0.2) / 0.46;
      const fold = 0.88 + 0.12 * Math.sin(Math.PI * b) + 0.05 * Math.sin(b * 19);
      const g = 1.04 * fold * (0.94 + 0.12 * wool(u * 20 + 3, v * 20));
      return worn({ c: [0.66 * g, 0.6 * g, 0.47 * g], h: 0.4 + 0.4 * Math.sin(Math.PI * b), rough: 0.85, ao: 0.75 + 0.25 * Math.sin(Math.PI * b) });
    }
    if (s < 0.94) {
      const b = (s - 0.66) / 0.28;
      const g = (0.92 + 0.2 * wool(u * 12, v * 12)) * (0.85 + 0.15 * Math.sin(Math.PI * b));
      return worn({ c: [0.52 * g, 0.455 * g, 0.42 * g], h: 0.45 + 0.35 * Math.sin(Math.PI * b), rough: 0.95, ao: 0.7 + 0.3 * Math.sin(Math.PI * b) });
    }
    return { c: [0.1, 0.09, 0.08], h: 0, rough: 1, ao: 0.35 };
  };
})(), 6, 0.2);

// A sheet over a grid: `at(i / nu, j / nv)` gives a point and its picture's [u, v]; normals come
// from the grid, turned toward `up(p)`.
function sheet(mesh, nu, nv, at, up) {
  const base = mesh.position.length / 3;
  const P = [];
  const T = [];
  for (let j = 0; j <= nv; j++) {
    for (let i = 0; i <= nu; i++) {
      const [p, t] = at(i / nu, j / nv);
      P.push(p);
      T.push(t);
    }
  }
  const row = nu + 1;
  const g = (i, j) => P[Math.min(nv, Math.max(0, j)) * row + Math.min(nu, Math.max(0, i))];
  for (let j = 0; j <= nv; j++) {
    for (let i = 0; i <= nu; i++) {
      const p = P[j * row + i];
      let n = unit(cross(add(g(i, j + 1), g(i, j - 1), -1), add(g(i + 1, j), g(i - 1, j), -1)));
      if (dot(n, up(p)) < 0) n = n.map((c) => -c);
      mesh.position.push(...p);
      mesh.normal.push(...n);
      mesh.uv.push(...T[j * row + i]);
    }
  }
  for (let j = 0; j < nv; j++) {
    for (let i = 0; i < nu; i++) {
      const p = base + j * row + i;
      mesh.index.push(p, p + row, p + 1, p + 1, p + row, p + row + 1);
    }
  }
}

// Winds every triangle counter-clockwise seen from the side its normals face, as pack models must be.
function windOut(mesh) {
  const P = mesh.position;
  const N = mesh.normal;
  const I = mesh.index;
  for (let t = 0; t < I.length; t += 3) {
    const [a, b, c] = [I[t], I[t + 1], I[t + 2]];
    const pa = [P[a * 3], P[a * 3 + 1], P[a * 3 + 2]];
    const face = cross(add([P[b * 3], P[b * 3 + 1], P[b * 3 + 2]], pa, -1), add([P[c * 3], P[c * 3 + 1], P[c * 3 + 2]], pa, -1));
    const n = [0, 1, 2].map((k) => N[a * 3 + k] + N[b * 3 + k] + N[c * 3 + k]);
    if (dot(face, n) < 0) {
      I[t + 1] = c;
      I[t + 2] = b;
    }
  }
  return mesh;
}

// Spacing denser toward both ends of -1..1, where cloth turns down over an edge.
const edgeward = (t) => Math.sin((t * 2 - 1) * Math.PI / 2);

// The sleeping mat, laid out as the original game's is: very dirty quilted padding at the head, the
// pelt over the rest fur up, its top end folded back so its skin side shows as a creased band whose
// ragged edge hangs over the fur. `u` runs across the mat and `v` from its head to its foot.
const MAT_LONG = 2.22;
const MAT_WIDE = 1.14;
const MAT_SEAM = 0.445;
// A ragged skin edge's shreds: strung unevenly along it, in clumps and with gaps, each its own
// width and length, slanting, some split at the tip; between them notches where the fur pushes up.
// Returns how far the edge hangs past its line at `u` (0..1 along it), in metres, `scale` times the
// mat's own.
function shredsOf(seed, notchSeed, rag, scale = 1) {
  const random = seeded(seed);
  const drips = [];
  let u = 0.02;
  while (u < 0.98) {
    const long = random() < 0.25 ? 0.05 + 0.06 * random() : 0.008 + 0.035 * random() ** 1.4;
    drips.push({ u, w: 0.007 + 0.03 * random() ** 1.3, d: long, lean: (random() - 0.5) * 0.9, split: random() < 0.3 ? 0.3 + 0.4 * random() : 0, round: 0.4 + 0.9 * random() });
    u += random() < 0.3 ? 0.012 + 0.02 * random() : 0.035 + 0.07 * random();
  }
  const notched = seeded(notchSeed);
  const notches = Array.from({ length: 9 }, () => ({ u: 0.06 + 0.88 * notched(), w: 0.006 + 0.012 * notched(), d: 0.015 + 0.03 * notched() }));
  return (u) => {
    let e = 0.01 * Math.sin(u * TAU * 2.3 + 1) + 0.016 * (rag(u * 3, 0.3) - 0.5) + 0.006 * (rag(u * 17, 0.8) - 0.5);
    for (const d of drips) {
      // A shred leans, so its tip sits off its root; a split one parts into two tips.
      const t0 = (u - d.u) / d.w;
      if (Math.abs(t0) > 1 + Math.abs(d.lean)) continue;
      let best = 0;
      for (let k = 0; k <= 12; k++) {
        const down = k / 12;
        const t = (t0 - d.lean * down) / (1 - 0.75 * down);
        if (Math.abs(t) >= 1) continue;
        const cleft = d.split && down > 1 - d.split && Math.abs(t) < 0.22 * (down - 1 + d.split) / d.split;
        if (!cleft) best = down;
      }
      if (best > 0) e = Math.max(e, d.d * best ** d.round);
    }
    for (const n of notches) {
      const t = (u - n.u) / n.w;
      if (Math.abs(t) < 1) e -= n.d * (1 - t * t);
    }
    return e * MAT_LONG * scale;
  };
}
const matRag = noiseOf(617);
const matShreds = shredsOf(613, 619, matRag);
// Where the skin's ragged edge lies down the mat at `u`, its corners curled up off the fur.
function matEdge(u) {
  return 0.668 + matShreds(u) / MAT_LONG - 0.13 * smooth01((Math.abs(u - 0.5) - 0.39) / 0.09);
}
// How far in from the pelt's own ragged sides, in parts of the mat's width.
const matSide = (u, v) => Math.min(u, 1 - u) - (0.03 + 0.012 * (matRag(0.7, v * 4) - 0.5) + 0.008 * (matRag(u < 0.5 ? 0.2 : 0.9, v * 15) - 0.5));
// Which part a point of the mat is: 0 padding, 1 the skin band, 2 the fur.
function matPart(u, v) {
  if (v < MAT_SEAM || matSide(u, v) < 0) return 0;
  return v < matEdge(u) ? 1 : 2;
}

// The pelt bedding's three parts, painted from where a texel lies in metres: `X` across the pelt,
// `Y` along it, `vig` how much its handled edges darken it.
const PELT = (() => {
  const felt = noiseOf(619);
  const grime = noiseOf(631);
  const stain = noiseOf(641);
  const skin = noiseOf(643);
  const tone = noiseOf(647);
  const lock = lockField(653, { cells: 16, per: 5, long: 0.1, wide: 0.03, swirl: 1.2 });
  const hair = noiseOf(659);
  return {
    // Felted padding quilted in diamonds, filthy: grime worked into broad patches, darker stains.
    // `gap`: metres past the seam where the skin begins; `clean` scales the grime and stains.
    padding(X, Y, vig, gap, clean = 1) {
      const q = Math.min(Math.abs(fract((X + Y) / 0.16) - 0.5), Math.abs(fract((X - Y) / 0.16) - 0.5));
      const stitch = smooth01((0.035 - q) / 0.02);
      const f = felt(X * 3, Y * 3);
      // Scales chosen so no patch or stain repeats across the mat.
      const dirt = smooth01((grime(X * 0.85 + 0.3, Y * 0.85) - 0.3) * 1.5) * clean;
      const blot = smooth01((stain(X * 0.88 + 0.13, Y * 0.88) - 0.6) * 5) * (0.6 + 0.4 * stain(X * 3.1, Y * 3.1)) * clean;
      const seam = Math.exp(-(((gap + 0.01332) / 0.01332) ** 2));
      const g = (0.8 + 0.22 * f) * (1 - 0.04 * stitch) * (1 - 0.25 * dirt) * (1 - 0.3 * blot) * vig * (1 - 0.6 * seam);
      return {
        c: [0.57 * g, 0.49 * g * (1 - 0.03 * dirt), 0.46 * g * (1 - 0.08 * dirt - 0.08 * blot)],
        h: 0.35 + 0.25 * f - 0.05 * stitch - 0.3 * seam,
        rough: 0.93 + 0.05 * dirt,
        ao: (0.8 + 0.2 * f) * (1 - 0.1 * stitch) * (1 - 0.6 * seam),
      };
    },
    // The pelt's skin side: rawhide, creased down from the fold, stained and greyed, its edge darker.
    // `down`: 0 at the fold to 1 at the ragged edge; `gap` metres past the fold's seam; `pore` grain.
    hide(X, Y, vig, down, gap, pore, clean = 1) {
      const crease = Math.sin(X * TAU / 0.07 + 3 * skin(X * 2, 0.4)) * (1 - 0.6 * down) + 0.5 * Math.sin(X * TAU / 0.031 + 5 * skin(X * 4, 0.7));
      const fold = Math.exp(-(((gap - 0.02664) / 0.02664) ** 2));
      const edge = smooth01((down - 0.82) / 0.18);
      const st = smooth01((skin(X * 0.9 + 1, Y * 0.9) - 0.55) * 4) * (0.5 + 0.5 * skin(X * 3.3, Y * 3.3)) * clean;
      const g = (0.92 + 0.06 * crease + 0.1 * fold) * (1 - 0.1 * st) * (1 - 0.3 * edge) * vig;
      return {
        c: [0.69 * g, 0.63 * g, 0.5 * g * (1 - 0.06 * st)],
        h: 0.7 + 0.08 * crease + 0.25 * fold + 0.05 * pore - 0.2 * edge,
        rough: 0.62 + 0.15 * st + 0.1 * edge,
        ao: (0.85 + 0.1 * crease) * (1 - 0.25 * edge),
      };
    },
    // Fur: grizzled grey-brown, lighter tips speckling it, matted and dusty. `gap`: metres past the
    // skin's ragged edge, which shades the fur just under it.
    fur(X, Y, vig, gap, clean = 1) {
      const m = lock(X / 0.5, Y / 0.5);
      const under = Math.exp(-((gap / 0.02664) ** 2));
      const dirt = smooth01((grime(X * 1.3, Y * 1.3 + 0.5) - 0.35) * 1.5) * clean;
      let g = 0.15;
      let h = 0.35;
      let rough = 0.95;
      let ao = 0.55;
      if (m) {
        const streak = hair(m.along * 5 + m.l.x, m.across * 55 + m.l.y);
        g = (0.25 + 0.19 * m.t ** 1.5 + 0.09 * m.l.tone) * (0.72 + 0.5 * streak) * (0.9 + 0.2 * tone(X, Y));
        if (m.t > 0.75 && m.l.tone > 0.6) g *= 1.3;
        h = 0.45 + 0.35 * m.lift + 0.1 * streak;
        rough = 0.85 - 0.18 * m.t * m.lift;
        ao = 0.6 + 0.4 * Math.min(1, m.lift * (0.7 + 0.5 * m.t));
      }
      g *= (1 - 0.25 * dirt) * (1 - 0.45 * under) * vig;
      return { c: [g * 1.04, g * 0.97, g * 0.88], h: h - 0.25 * under, rough: Math.min(1, rough + 0.05 * dirt), ao: ao * (1 - 0.4 * under) };
    },
  };
})();

const MAT = cloth('Gen_MatPelt', (u, v) => {
  const X = u * MAT_WIDE;
  const Y = v * MAT_LONG;
  // The whole mat darkens toward its edges, as a worn thing does where it is handled and trodden.
  const rim = Math.min(X, MAT_WIDE - X, Y, MAT_LONG - Y);
  const vig = 0.55 + 0.45 * smooth01(rim / 0.07);
  const part = matPart(u, v);
  const seam = MAT_SEAM * MAT_LONG;
  if (part === 0) return PELT.padding(X, Y, vig, Y - seam);
  const edge = matEdge(u);
  if (part === 1) return PELT.hide(X, Y, vig, (v - MAT_SEAM) / Math.max(0.05, edge - MAT_SEAM), Y - seam, GRAIN(u * 3, v * 6));
  return PELT.fur(X, Y, vig, Y - edge * MAT_LONG);
}, 5, 0.2, 512, 1024);

// The bed's pelt, which aged_furniture.py lays over the bed's mattress: the mat's, its skin's edge a third as
// shredded, and the whole half as dirty and less darkened at its edges.
const bedShreds = shredsOf(613, 619, matRag, 0.35);
const bedEdge = (u) => 0.668 + bedShreds(u) / MAT_LONG - 0.13 * smooth01((Math.abs(u - 0.5) - 0.39) / 0.09);
export const BED_PELT = cloth('Gen_BedPelt', (u, v) => {
  const X = u * MAT_WIDE;
  const Y = v * MAT_LONG;
  const rim = Math.min(X, MAT_WIDE - X, Y, MAT_LONG - Y);
  const vig = 0.75 + 0.25 * smooth01(rim / 0.07);
  const seam = MAT_SEAM * MAT_LONG;
  const edge = bedEdge(u);
  if (v < MAT_SEAM) return PELT.padding(X, Y, vig, Y - seam, 0.5);
  if (v < edge) return PELT.hide(X, Y, vig, (v - MAT_SEAM) / Math.max(0.05, edge - MAT_SEAM), Y - seam, GRAIN(u * 3, v * 6), 0.5);
  return PELT.fur(X, Y, vig, Y - edge * MAT_LONG, 0.5);
}, 5, 0.2, 512, 1024);

// The mat itself: retail's slab, its sides rounded down to the floor, the fur standing proud of the
// padding and the skin band lying on the fur, its ragged edge a step down onto it. The picture lies
// over the top as the original's does. The world's head end (+y) is glTF's -z.
export function bedMat({ long = MAT_LONG - 0.02, wide = MAT_WIDE - 0.002, top = 0.028 }, lod, random) {
  const A = wide / 2;
  const B = long / 2;
  const G = (x, s, h) => [x, h, -s];
  const lumps = noiseOf(661);
  const clumps = noiseOf(673);
  const uvOf = (x, s) => [(x + MAT_WIDE / 2) / MAT_WIDE, (MAT_LONG / 2 - s) / MAT_LONG];
  // How much of the part `k` lies round a point, softened over a few centimetres so the geometry
  // follows the picture's shapes without their finest jags.
  const share = (u, v, k) => {
    let n = 0;
    for (const [du, dv] of [[0, 0], [0.012, 0], [-0.012, 0], [0, 0.006], [0, -0.006]]) n += matPart(u + du, v + dv) === k ? 1 : 0;
    return n / 5;
  };
  const height = (x, s) => {
    const rc = 0.07;
    const qx = Math.abs(x) - A + rc;
    const qs = Math.abs(s) - B + rc;
    const dist = Math.hypot(Math.max(qx, 0), Math.max(qs, 0)) + Math.min(Math.max(qx, qs), 0) - rc;
    if (dist >= 0) return -0.004;
    // A rounded edge: a quarter round about 2.5 cm across, the slab lumpy as old stuffing is.
    const round = Math.sqrt(Math.max(0, 1 - (1 - smooth01(-dist / 0.03)) ** 2));
    const [u, v] = uvOf(x, s);
    const fur = share(u, v, 2);
    const band = share(u, v, 1);
    const fold = band * Math.exp(-(((v - MAT_SEAM - 0.012) / 0.014) ** 2));
    const body = top * (1 + 0.15 * (lumps(x * 0.8 + 0.2, s * 0.8) - 0.5));
    const pelt = fur * (0.011 + 0.006 * (clumps(x * 2, s * 2) - 0.5)) + band * 0.017 + fold * 0.007;
    return (body + pelt) * round - 0.004 * (1 - round);
  };
  const mesh = newMesh();
  // As few rows as keep its rounded edge and the band's step: the picture's maps carry the rest.
  const nu = Math.max(4, Math.round(12 * lod.seg));
  // Rows closer together where the band and its ragged edge lie.
  const vs = [];
  const nv = Math.max(6, Math.round(16 * lod.seg));
  for (let j = 0; j <= nv; j++) vs.push(edgeward(j / nv));
  const extra = Math.round(6 * lod.seg);
  for (let j = 0; j < extra; j++) vs.push(1 - 2 * (MAT_SEAM - 0.01 + (0.33 * (j + 0.5)) / extra));
  vs.sort((a, b) => a - b);
  sheet(mesh, nu, vs.length - 1, (fu, fv) => {
    const u = edgeward(fu);
    const v = vs[Math.round(fv * (vs.length - 1))];
    const m = Math.max(Math.abs(u), Math.abs(v));
    const pn = (Math.abs(u) ** 10 + Math.abs(v) ** 10) ** 0.1 || 1;
    const x = A * u * m / pn;
    const s = B * v * m / pn;
    return [G(x, s, m >= 0.999 ? -0.004 : height(x, s)), uvOf(x, s)];
  }, () => [0, 1, 0]);
  return [{ name: 'Mat', look: MAT(), opaque: true, mesh: windOut(mesh) }];
}

// The bedroll: the same bedding rolled up, laid as the original game's is. Round it from the
// outer turn's lip: the dirty padding at the mat's head end, the skin band folded over with its
// shreds hanging onto the fur, then fur the rest of the way. `u` runs along the roll and `v` round it.
const ROLL_LONG = 1.18;
const ROLL_ROUND = 0.8;
const ROLL_SEAM = 0.11;
const rollShreds = shredsOf(709, 711, noiseOf(713), 0.3);
const rollEdge = (u) => 0.175 + rollShreds(u) / ROLL_ROUND;
// Which part a point of the roll is: 0 padding, 1 the skin band, 2 the fur.
function rollPart(u, v) {
  if (v < ROLL_SEAM) return 0;
  return v < rollEdge(u) ? 1 : 2;
}
const ROLL = cloth('Gen_RollPelt', (u, v) => {
  const X = u * ROLL_LONG;
  const Y = v * ROLL_ROUND;
  // Darker toward its ends and along the lip's cut edge.
  const rim = Math.min(X, ROLL_LONG - X, 0.02 + Y * 1.5);
  const vig = 0.55 + 0.45 * smooth01(rim / 0.07);
  const part = rollPart(u, v);
  const seam = ROLL_SEAM * ROLL_ROUND;
  if (part === 0) return PELT.padding(X, Y, vig, Y - seam);
  const edge = rollEdge(u);
  if (part === 1) return PELT.hide(X, Y, vig, (v - ROLL_SEAM) / Math.max(0.05, edge - ROLL_SEAM), Y - seam, GRAIN(u * 3, v * 2));
  return PELT.fur(X, Y, vig, Y - edge * ROLL_ROUND);
}, 5, 0.2, 512, 512);

// The roll itself: retail's, rounder than its flat six sides, its ends rounded and showing the
// spiral, the outer turn ending in a low lip. The skin band stands a little proud of the fur, as on
// the mat. Collision stays the original's.
export function bedRoll({ x0 = -0.6, x1 = 0.58, ry = 0.135, rz = 0.12, edge = 1.25, lip = 0.06 }, lod, random) {
  const seg = lod.seg;
  const G = (x, y, z) => [x, z, -y];
  const L = (x1 - x0) / 2;
  const xc = (x0 + x1) / 2;
  const zc = rz + 0.004;
  const share = (u, v, k) => {
    let n = 0;
    for (const [du, dv] of [[0, 0], [0.012, 0], [-0.012, 0], [0, 0.01], [0, -0.01]]) n += rollPart(u + du, v + dv) === k ? 1 : 0;
    return n / 5;
  };
  // The roll's radius at `phi` round from the lip (0..1) and at x: a layer lower at the lip's foot,
  // rounded at the ends, the skin band and its fold a little proud.
  const scale = (phi, x) => {
    let k = 1 - lip * (1 - phi);
    const over = Math.max(0, Math.abs(x - xc) - (L - 0.035)) / 0.035;
    k *= Math.sqrt(1 - 0.35 * over * over);
    const u = (x - x0) / (x1 - x0);
    const band = share(u, phi, 1);
    const fold = band * Math.exp(-(((phi - ROLL_SEAM - 0.03) / 0.03) ** 2));
    return k + (0.004 * share(u, phi, 0) + 0.007 * band + 0.004 * fold) / rz;
  };
  const point = (phi, x, k = scale(phi, x)) => {
    const a = edge + phi * TAU;
    const y = ry * k * Math.cos(a);
    let z = rz * k * Math.sin(a);
    if (z < 0) z = Math.max(-zc + 0.004, z * 0.95);
    return [x, y, zc + z];
  };
  const body = newMesh();
  // As few sides and rings as keep it round, with a ring near each end for its rounded edge.
  const na = Math.max(8, Math.round(14 * seg));
  const xs = [];
  const along = Math.max(2, Math.round(4 * seg));
  for (let i = 0; i <= along; i++) xs.push(x0 + (x1 - x0) * i / along);
  if (seg > 0.3) xs.push(x0 + 0.03, x1 - 0.03);
  xs.sort((a, b) => a - b);
  const nx = xs.length - 1;
  sheet(body, na, nx, (phi, f) => {
    const x = xs[Math.round(f * nx)];
    return [G(...point(phi, x)), [(x - x0) / (x1 - x0), phi]];
  }, (p) => G(0, -p[2], p[1] - zc));
  // The lip where the outer turn ends: the padding's cut edge.
  sheet(body, 1, nx, (w, f) => {
    const x = xs[Math.round(f * nx)];
    const p = add(point(0, x), add(point(1, x), point(0, x), -1), w);
    return [G(...p), [(x - x0) / (x1 - x0), 0.002]];
  }, () => G(0, -Math.sin(edge), Math.cos(edge)));
  // The two ends, the spiral picture laid so its rim follows the roll's skin.
  const ends = newMesh();
  const rings = Math.max(1, Math.round(2 * seg));
  for (const side of [-1, 1]) {
    const x = side < 0 ? x0 : x1;
    const base = ends.position.length / 3;
    for (let i = 0; i <= rings; i++) {
      const rr = i / rings;
      for (let j = 0; j <= na; j++) {
        const phi = j / na;
        const rim = point(phi, x);
        const pr = rr * (1 - ROLL_PITCH + ROLL_PITCH * phi);
        const bulge = 0.01 * (1 - rr * rr) + 0.003 * Math.sin(rr * 19 + phi * 6);
        ends.position.push(...G(x + side * bulge, rim[1] * rr, zc + (rim[2] - zc) * rr));
        ends.normal.push(...unit(G(side, 0, 0)));
        ends.uv.push(0.5 + 0.48 * pr * Math.cos(phi * TAU), 0.5 + 0.48 * pr * Math.sin(phi * TAU));
      }
    }
    const row = na + 1;
    for (let i = 0; i < rings; i++) {
      for (let j = 0; j < na; j++) {
        const p = base + i * row + j;
        ends.index.push(p, p + row, p + 1, p + 1, p + row, p + row + 1);
      }
    }
  }
  return [
    { name: 'Roll', look: ROLL(), opaque: true, mesh: windOut(body) },
    { name: 'Ends', look: ROLL_END(), opaque: true, mesh: windOut(ends) },
  ];
}

// The mesh makers holiday.mjs builds its decorations with.
export { newMesh, sweep, lathe, ribbon, ball, box, turn, moved, merge, squash, petal, TAU, add, cross, dot, unit };

// One card at `at` facing out along `out`, turned a random way about it.
function facing(mesh, at, out, size, random) {
  const n = unit(out);
  const e = unit(cross(n, Math.abs(n[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0]));
  const f = cross(n, e);
  const a = random() * TAU;
  const w = add(add([0, 0, 0], e, Math.cos(a)), f, Math.sin(a));
  const h = add(add([0, 0, 0], e, -Math.sin(a)), f, Math.cos(a));
  const base = mesh.position.length / 3;
  for (const [u, v] of [[0, 1], [1, 1], [1, 0], [0, 0]]) {
    mesh.position.push(...add(add(at, w, (u - 0.5) * size), h, (0.5 - v) * size));
    mesh.normal.push(...n);
    mesh.uv.push(u, v);
  }
  mesh.index.push(base, base + 1, base + 2, base, base + 2, base + 3);
}

// A low, round flowering bush hugging the ground: leafy twigs over a dark heart, dotted with
// clusters of `bloom` flowers over its upper half.
export function mound({ across, tall, sink = 0.2, leaves: look, heart, bloom, clusters = 26 }, lod, random) {
  const core = newMesh();
  const crown = newMesh();
  const blooms = newMesh();
  // The leaves reach past the dome by half a twig, so the whole bush keeps retail's spread.
  const rx = across * 0.44;
  const ry = tall * 0.8;
  const lobe = [1 + (random() - 0.5) * 0.16, 1 + (random() - 0.5) * 0.16];
  const shell = (a, up) => [Math.cos(a) * Math.sqrt(1 - up * up) * rx * lobe[0], up * ry, Math.sin(a) * Math.sqrt(1 - up * up) * rx * lobe[1]];
  // The heart: a squat dome under the leaves, so no light shows through the bush.
  const lat = Math.max(2, Math.round(3 * lod.seg));
  const lon = Math.max(6, Math.round(10 * lod.seg));
  const base = core.position.length / 3;
  for (let i = 0; i <= lat; i++) {
    const up = -sink / ry + (1 + sink / ry) * (i / lat);
    for (let j = 0; j <= lon; j++) {
      const a = (j / lon) * TAU;
      const p = shell(a, Math.min(0.999, up));
      core.position.push(p[0] * 0.84, p[1] * 0.86, p[2] * 0.84);
      core.normal.push(...unit([p[0] / rx, p[1] / ry, p[2] / rx]));
      core.uv.push(j / lon * 2, i / lat);
    }
  }
  for (let i = 0; i < lat; i++) {
    for (let j = 0; j < lon; j++) {
      const p = base + i * (lon + 1) + j;
      core.index.push(p, p + lon + 1, p + 1, p + 1, p + lon + 1, p + lon + 2);
    }
  }
  // Leafy twigs over the dome, thicker toward its foot so its edge sits soft on the ground: crossed
  // pairs near, one card grown 1.25 for each farther off, as the slimmed trees draw theirs.
  const single = lod.seg < 1;
  const kept = Math.round(100 * lod.keep);
  for (let c = 0; c < kept; c++) {
    const up = -0.12 + 1.1 * random() ** 0.8;
    const a = random() * TAU;
    const p = shell(a, Math.min(0.98, up));
    const at = 0.94 + random() * 0.16;
    tilted(crown, [p[0] * at, p[1] * at, p[2] * at], across * 0.25 * (single ? 1.25 : 1) * lod.grow ** 0.8 * (0.8 + random() * 0.4), random, 0.1, 0.7, single);
  }
  // Clusters of flowers on the upper half, each a few blooms facing out of the bush.
  const groups = Math.max(4, Math.round(clusters * lod.keep));
  for (let g = 0; g < groups; g++) {
    const a = random() * TAU;
    const up = 0.12 + 0.84 * random() ** 0.8;
    const count = lod.seg > 0.5 ? 2 + Math.floor(random() * 3) : 2;
    for (let k = 0; k < count; k++) {
      const p = shell(a + (random() - 0.5) * 0.5, Math.min(0.97, up + (random() - 0.5) * 0.24));
      const out = [p[0] / rx, p[1] / ry + 0.5, p[2] / rx];
      facing(blooms, add(p, unit(out), across * (0.035 + random() * 0.025)), out, across * 0.056 * lod.grow ** 0.5 * (0.8 + random() * 0.4), random);
    }
  }
  return [
    { name: 'Heart', look: { color: 'Gen_LeafMass.png', tint: heart }, opaque: true, mesh: core },
    { name: 'Leaves', look, mesh: crown },
    { name: 'Blooms', look: { color: bloom, tint: [1, 1, 1, 1], cutoff: 0.45 }, mesh: blooms },
  ];
}

// A clump of broad pointed blades rising from the ground and bending out at their tips.
export function sprout({ across, tall, blades = 9, leaf }, lod, random) {
  const crown = newMesh();
  const count = Math.max(4, Math.round(blades * (0.5 + 0.5 * lod.keep)));
  const rows = Math.max(2, Math.round(4 * lod.seg));
  const a0 = random() * TAU;
  for (let i = 0; i < count; i++) {
    const a = a0 + ((i + random() * 0.6) / count) * TAU;
    const high = tall * (0.62 + 0.38 * random()) * (i % 3 === 0 ? 1 : 0.82);
    const lean = (across / 2) * (0.5 + 0.5 * random());
    const from = [Math.cos(a) * across * 0.06, -0.08, Math.sin(a) * across * 0.06];
    const spine = Array.from({ length: rows + 1 }, (_, k) => {
      const t = k / rows;
      return [from[0] + Math.cos(a) * lean * t ** 1.8, from[1] + (high + 0.08) * Math.sin(t * Math.PI * 0.46), from[2] + Math.sin(a) * lean * t ** 1.8];
    });
    const wide = across * (0.3 + 0.1 * random()) * lod.grow ** 0.3;
    ribbon(crown, spine, (t) => wide * (t < 0.2 ? 0.55 + 0.45 * t / 0.2 : ((1 - t) / 0.8) ** 0.9), WHOLE, [Math.cos(a), 0.2, Math.sin(a)], 0.2);
  }
  return [{ name: 'Blades', look: { color: 'Gen_Blade.png', tint: leaf, cutoff: 0.4 }, mesh: crown }];
}

// A five-petalled flower seen face on, `deep` at its heart running to `pale` at the tips, round a
// `eye` coloured centre.
function bloom(deep, pale, eye, seed) {
  const noise = noiseOf(seed);
  return () => png((u, v) => {
    const x = u - 0.5;
    const y = v - 0.5;
    const r = Math.hypot(x, y) * 2;
    const a = Math.atan2(y, x) + noise(u, v) * 0.12;
    const lobe = Math.abs(Math.cos(a * 2.5));
    const edge = 0.5 + 0.46 * lobe ** 0.55;
    if (r > edge) return [0, 0, 0, 0];
    if (r < 0.2) {
      const dot = Math.sin(u * 90 + noise(u * 3, v * 3) * 6) * Math.sin(v * 90) > 0.4 ? 0.75 : 1;
      const g = (1 - r * 1.4) * dot;
      return [eye[0] * g + 0.1, eye[1] * g + 0.08, eye[2] * g, 1];
    }
    const t = (r - 0.2) / (edge - 0.2);
    const vein = 0.88 + 0.12 * Math.cos(a * 46 + noise(u, v) * 3);
    const rim = t > 0.9 ? 0.86 : 1;
    const crease = lobe < 0.12 ? 0.7 : 1;
    const c = mixed(deep, pale, t ** 0.8 * (0.8 + noise(u * 2, v * 2) * 0.4));
    const k = vein * rim * crease;
    return [c[0] * k, c[1] * k, c[2] * k, 1];
  });
}
PICTURES['Gen_Bloom_Violet.png'] = bloom([0.34, 0.04, 0.42], [0.74, 0.3, 0.86], [0.92, 0.8, 0.3], 251);
PICTURES['Gen_Bloom_Gold.png'] = bloom([0.82, 0.38, 0.04], [1, 0.8, 0.22], [0.5, 0.22, 0.05], 257);
// A smooth blade with a pale midrib and fine lengthwise veins, its whole width solid.
PICTURES['Gen_Blade.png'] = () => {
  const noise = noiseOf(263);
  return png((u, v) => {
    const off = Math.abs(u - 0.5);
    const rib = off < 0.025 ? 1.22 : 1;
    const vein = 0.9 + 0.1 * Math.cos(off * 120 + noise(u, v) * 1.5);
    const g = (0.78 + noise(u * 2, v * 4) * 0.36) * vein * rib * (0.85 + 0.15 * (1 - v));
    return [g, g, g * 0.86, off < 0.48 ? 1 : 0];
  });
};

// A flat strip along `spine`, `width(t)` across, drawn with the picture's `region` foot to tip; its
// normals lean up so a strip seen edge-on still takes the sky's light.
function strip(mesh, spine, width, region, up) {
  const n = spine.length;
  const base = mesh.position.length / 3;
  for (let k = 0; k < n; k++) {
    const t = k / (n - 1);
    const along = unit(add(spine[Math.min(k + 1, n - 1)], spine[Math.max(k - 1, 0)], -1));
    const side = unit(cross(along, up));
    const face = unit(add(unit(cross(side, along)), [0, 1, 0], 0.5));
    const w = width(t);
    const v = region.y1 + (region.y0 - region.y1) * t;
    for (const s of [-1, 1]) {
      mesh.position.push(...add(spine[k], side, s * w * 0.5));
      mesh.normal.push(...face);
      mesh.uv.push(s < 0 ? region.x0 : region.x1, v);
    }
  }
  for (let k = 0; k + 1 < n; k++) {
    const p = base + k * 2;
    mesh.index.push(p, p + 1, p + 2, p + 1, p + 3, p + 2);
  }
}

// End of Retail's swamp cattails: strips of painted blades fanning from a few clumps along the
// clump's length, rising from under the water, and brown cattails on stalks above them. `at` is
// retail's middle (east, north) and `long` its length north to south.
export function cattails({ across, long, tall, at = [0, 0], clumps = 3, strips = 26, heads = 8 }, lod, random) {
  const blades = newMesh();
  const tails = newMesh();
  const rows = Math.max(1, Math.round(3 * lod.seg));
  const middles = Array.from({ length: clumps }, (_, c) => {
    const t = clumps > 1 ? c / (clumps - 1) - 0.5 : 0;
    return [at[0] + (random() - 0.5) * across * 0.25, -(at[1] + t * long * 0.62 + (random() - 0.5) * long * 0.1)];
  });
  const count = Math.max(clumps * 2, Math.round(strips * lod.keep));
  for (let i = 0; i < count; i++) {
    const [cx, cz] = middles[i % clumps];
    const a = random() * TAU;
    const r = across * 0.16 * Math.sqrt(random());
    const from = [cx + Math.cos(a) * r, -0.45, cz + Math.sin(a) * r];
    const high = tall * (0.45 + 0.45 * random());
    // Outer blades lean out the most, as retail's fan.
    const lean = high * (0.2 + 0.45 * random()) * (0.5 + r / (across * 0.16));
    const spine = Array.from({ length: rows + 1 }, (_, k) => {
      const t = k / rows;
      return [from[0] + Math.cos(a) * lean * t * t, from[1] + (high + 0.45) * t * (1 - 0.12 * t * t), from[2] + Math.sin(a) * lean * t * t];
    });
    const wide = tall * (0.22 + 0.08 * random()) * lod.grow ** 0.35;
    const half = random() < 0.5 ? 0 : 0.5;
    const facing = random() < 0.7 ? [Math.cos(a), 0, Math.sin(a)] : [-Math.sin(a), 0, Math.cos(a)];
    strip(blades, spine, (t) => wide * (1 - 0.3 * t), { x0: half, y0: 0, x1: half + 0.5, y1: 1 }, facing);
  }
  const stalks = Math.max(1, Math.round(heads * lod.keep));
  const sides = lod.seg > 0.6 ? 4 : 3;
  for (let i = 0; i < stalks; i++) {
    const [cx, cz] = middles[i % clumps];
    const a = random() * TAU;
    const r = across * 0.1 * Math.sqrt(random());
    const from = [cx + Math.cos(a) * r, -0.4, cz + Math.sin(a) * r];
    const high = tall * (0.5 + 0.22 * random());
    const lean = high * (0.1 + 0.15 * random());
    const top = [from[0] + Math.cos(a) * lean, high, from[2] + Math.sin(a) * lean];
    const way = unit(add(top, from, -1));
    // A hotdog head, its ends rounded, and the stalk running on through it as a thin spike.
    const head = tall * (0.08 + 0.02 * random());
    const foot = add(top, way, -head);
    const tip = add(top, way, tall * 0.035);
    const stem = tall * 0.01 * lod.grow ** 0.5;
    strip(tails, [from, tip], (t) => stem * (1 - 0.6 * t), { x0: 0.2, y0: 0.55, x1: 0.8, y1: 0.98 }, [-Math.sin(a), 0, Math.cos(a)]);
    const girth = tall * 0.012 * lod.grow ** 0.3;
    const ends = lod.seg > 0.6 ? [0, 0.14, 0.86, 1] : [0, 1];
    sweep(tails, ends.map((f) => add(foot, way, head * f)), (t) => girth * (t === 0 || t === 1 ? (ends.length > 2 ? 0.6 : 1) : 1), sides, { perMeter: 0.44 / head, v0: 0.02 });
  }
  return [
    { name: 'Blades', look: { color: 'Gen_Swamp_Blades.png', tint: [1, 1, 1, 1], cutoff: 0.4 }, mesh: blades },
    { name: 'Cattails', look: { color: 'Gen_Cattail.png', tint: [1, 1, 1, 1] }, opaque: true, mesh: tails },
  ];
}

// The swamp's dry reed tuft: bent strips of painted straw-brown blades fanning from one foot.
export function dryTuft({ across, tall, at = [0, 0], strips = 8 }, lod, random) {
  const blades = newMesh();
  const rows = lod.seg > 0.6 ? 2 : 1;
  const count = Math.max(3, Math.round(strips * (0.4 + 0.6 * lod.keep)));
  const a0 = random() * TAU;
  for (let i = 0; i < count; i++) {
    const a = a0 + ((i + random() * 0.5) / count) * TAU;
    const from = [at[0] + Math.cos(a) * across * 0.05, -0.2, -at[1] + Math.sin(a) * across * 0.05];
    const high = tall * (0.7 + 0.3 * random());
    const out = (across / 2) * (0.35 + 0.4 * random());
    const spine = Array.from({ length: rows + 1 }, (_, k) => {
      const t = k / rows;
      return [from[0] + Math.cos(a) * out * t ** 1.6, from[1] + (high + 0.2) * t, from[2] + Math.sin(a) * out * t ** 1.6];
    });
    const wide = across * (0.36 + 0.1 * random()) * lod.grow ** 0.3;
    const half = i % 2 ? 0 : 0.5;
    strip(blades, spine, (t) => wide * (1 - 0.3 * t), { x0: half, y0: 0, x1: half + 0.5, y1: 1 }, [-Math.sin(a), 0, Math.cos(a)]);
  }
  return [{ name: 'Blades', look: { color: 'Gen_Dry_Blades.png', tint: [1, 1, 1, 1], cutoff: 0.4 }, mesh: blades }];
}

// Tapering blades side by side, in two halves a strip draws one of: each blade's foot `foot`, its
// body `body` and some tips `tip`, leaning and a few bent over; clear between them.
function bladeStrips(foot, body, tip, { seed, per = 6, bent = 0.2, wide = 0.11 }) {
  const random = seeded(seed);
  const noise = noiseOf(seed + 1);
  const blades = [];
  for (const h of [0, 0.5]) {
    for (let i = 0; i < per; i++) {
      blades.push({
        x: h + 0.05 + 0.4 * (i + 0.2 + random() * 0.6) / per,
        lean: (random() - 0.5) * 0.16,
        top: 0.55 + 0.43 * random(),
        w: wide * (0.6 + 0.5 * random()) / 2,
        bend: random() < bent ? 0.6 + random() * 0.25 : 2,
        shade: 0.8 + 0.3 * random(),
        tipped: random(),
        h,
      });
    }
  }
  return () => png((u, v) => {
    const up = 1 - v;
    for (let k = blades.length - 1; k >= 0; k--) {
      const b = blades[k];
      if (u < b.h || u > b.h + 0.5 || up > b.top) continue;
      const t = up / b.top;
      // A bent blade folds over past `bend` and hangs on down toward its side.
      const drop = t > b.bend ? ((t - b.bend) / (1 - b.bend)) ** 2 * 0.22 : 0;
      const cx = b.x + b.lean * t * t + drop * Math.sign(b.lean || 1);
      const half = b.w * (1 - t) ** 0.8;
      const off = u - cx;
      if (Math.abs(off) > half) continue;
      const side = off < 0 ? 0.82 : 1;
      const rib = Math.abs(off) < half * 0.12 ? 1.12 : 1;
      const vein = 0.92 + 0.08 * Math.cos((off / (half + 1e-4)) * 9 + noise(u, v) * 2);
      const c = t < 0.25 ? mixed(foot, body, t / 0.25) : t > 0.75 && b.tipped < 0.45 ? mixed(body, tip, (t - 0.75) / 0.25) : body;
      const k2 = side * rib * vein * b.shade * (0.88 + noise(u * 3, v * 2) * 0.24);
      return [c[0] * k2, c[1] * k2, c[2] * k2, 1];
    }
    return [0, 0, 0, 0];
  }, 0.4, 256, 512);
}
// Retail's swamp green: dark and brownish at the water, mid green, a few tips yellowed.
PICTURES['Gen_Swamp_Blades.png'] = bladeStrips([0.15, 0.22, 0.08], [0.34, 0.58, 0.19], [0.6, 0.62, 0.25], { seed: 271, per: 13, bent: 0.18, wide: 0.06 });
// Retail's dry tuft: straw and ochre over a dark foot, some blades burnt orange.
PICTURES['Gen_Dry_Blades.png'] = bladeStrips([0.14, 0.1, 0.03], [0.48, 0.37, 0.12], [0.66, 0.38, 0.12], { seed: 277, per: 8, bent: 0.3, wide: 0.1 });
// A cattail: velvet brown head above, its olive stalk below.
PICTURES['Gen_Cattail.png'] = () => {
  const noise = noiseOf(281);
  return png((u, v) => {
    if (v < 0.5) {
      const g = 0.85 + noise(u * 4, v * 8) * 0.3;
      return [0.3 * g, 0.19 * g, 0.1 * g, 1];
    }
    const g = 0.9 + noise(u * 2, v * 6) * 0.2;
    return [0.32 * g, 0.38 * g, 0.16 * g, 1];
  }, 0.5, 128, 256);
};

// An upright bush leafy to the ground, widest a third of the way up and drawn to a point, as a
// flame: leafy twigs over a dark heart of its shape.
export function upright({ across, tall, sink = 0.5, leaves: look, heart }, lod, random) {
  const core = newMesh();
  const crown = newMesh();
  const R = across / 2;
  const rows = Math.max(3, Math.round(6 * lod.seg));
  const sides = Math.max(5, Math.round(8 * lod.seg));
  const radius = (t) => R * Math.sin(Math.PI * (0.12 + 0.88 * t ** 0.75));
  const lean = [(random() - 0.5) * across * 0.12, (random() - 0.5) * across * 0.12];
  const at = (t, a, r) => [Math.cos(a) * r + lean[0] * t * t, -sink + (tall + sink) * t, Math.sin(a) * r + lean[1] * t * t];
  const base = core.position.length / 3;
  for (let i = 0; i <= rows; i++) {
    const t = i / rows;
    for (let j = 0; j <= sides; j++) {
      const a = (j / sides) * TAU;
      core.position.push(...at(t, a, radius(t) * 0.7));
      core.normal.push(Math.cos(a), 0.3, Math.sin(a));
      core.uv.push((j / sides) * 2, t * 3);
    }
  }
  for (let i = 0; i < rows; i++) {
    for (let j = 0; j < sides; j++) {
      const p = base + i * (sides + 1) + j;
      core.index.push(p, p + sides + 1, p + 1, p + 1, p + sides + 1, p + sides + 2);
    }
  }
  // Twigs spread by the area of the bush's side, so the wide middle is as full as the point: crossed
  // pairs near, one card grown 1.25 for each farther off, as the slimmed trees draw theirs.
  const single = lod.seg < 1;
  const kept = Math.round(130 * across * Math.sqrt(tall) / 4 * lod.keep);
  for (let c = 0; c < kept; c++) {
    let t = random();
    while (random() > radius(t) / R) t = random();
    const a = random() * TAU;
    const p = at(t, a, radius(t) * (0.9 + random() * 0.22));
    tilted(crown, p, across * 0.3 * (single ? 1.25 : 1) * lod.grow ** 0.8 * (0.8 + random() * 0.4) * (1 - 0.4 * t), random, 0.2, 1.1, single);
  }
  return [
    { name: 'Heart', look: { color: 'Gen_LeafMass.png', tint: heart }, opaque: true, mesh: core },
    { name: 'Leaves', look, mesh: crown },
  ];
}

// A clipped topiary on a short trunk: tiers of close-cut leaves over a dark heart, the top tier drawn up
// to a point. `tiers`: [middle, below, above, radius] in metres, foot first; `leaf` sets how close the leaf cards
// lie, `cover` how much larger than that each is drawn.
export function topiary({ tiers, trunk = 0.04, sink = 0.05, bark, leaves: look, heart, leaf = 0.07, thick = 2.2, cover = 1 }, lod, random) {
  const wood = newMesh();
  const core = newMesh();
  const crown = newMesh();
  const last = tiers.length - 1;
  const radius = (y) => {
    let r = 0;
    tiers.forEach(([mid, below, above, rim], k) => {
      const t = (y - mid) / (y < mid ? below : above);
      if (Math.abs(t) >= 1) return;
      r = Math.max(r, k === last && t > 0 ? rim * (1 - t) * (1 + 0.45 * t) : rim * Math.sqrt(1 - t * t));
    });
    return r;
  };
  const low = tiers[0][0] - tiers[0][1];
  const high = tiers[last][0] + tiers[last][2];
  const slope = (y) => (radius(y + 0.004) - radius(y - 0.004)) / 0.008;
  // The heart, a little inside the leaves so no light shows through; the leaves hide its facets.
  const rows = Math.max(8, Math.round(16 * lod.seg));
  const sides = Math.max(6, Math.round(10 * lod.seg));
  const base = core.position.length / 3;
  for (let i = 0; i <= rows; i++) {
    const y = low + (high - low) * (i / rows);
    const r = radius(y) * 0.9;
    const s = slope(y);
    for (let j = 0; j <= sides; j++) {
      const a = (j / sides) * TAU;
      const rr = r * (1 + 0.03 * Math.sin(5 * a + y * 23) * Math.sin(3 * a - y * 11));
      core.position.push(Math.cos(a) * rr, y, Math.sin(a) * rr);
      core.normal.push(...unit([Math.cos(a), -s, Math.sin(a)]));
      core.uv.push((j / sides) * 2, (y - low) / (high - low) * 3);
    }
  }
  for (let i = 0; i < rows; i++) {
    for (let j = 0; j < sides; j++) {
      const p = base + i * (sides + 1) + j;
      core.index.push(p, p + sides + 1, p + 1, p + 1, p + sides + 1, p + sides + 2);
    }
  }
  // Leaves cut close: cards lying on the surface and facing out of it, laid evenly in rows down the
  // profile and round each row, each nudged a little, so the coat has no bald patches.
  const length = [0];
  for (let i = 1; i <= 400; i++) {
    const y0 = low + (high - low) * ((i - 1) / 400);
    const y1 = low + (high - low) * (i / 400);
    length.push(length[i - 1] + Math.hypot(y1 - y0, radius(y1) - radius(y0)));
  }
  const total = length[400];
  const step = leaf / Math.sqrt(thick * lod.keep);
  const size = leaf * cover * lod.grow ** 0.8;
  const rowsOf = Math.max(2, Math.round(total / step));
  for (let i = 0; i < rowsOf; i++) {
    const at = ((i + 0.5 + (random() - 0.5) * 0.4) / rowsOf) * total;
    const k = Math.min(399, length.findIndex((l) => l >= at));
    const y = low + (high - low) * (k / 400);
    const r = radius(y);
    const round = Math.max(1, Math.round((TAU * r) / step));
    const turn = random() * TAU;
    for (let j = 0; j < round; j++) {
      const a = turn + ((j + (random() - 0.5) * 0.5) / round) * TAU;
      const out = unit([Math.cos(a) + (random() - 0.5) * 0.4, -slope(y) + (random() - 0.5) * 0.4, Math.sin(a) + (random() - 0.5) * 0.4]);
      const lift = 0.004 + random() * 0.008;
      facing(crown, [Math.cos(a) * (r + lift), y, Math.sin(a) * (r + lift)], out, size * (0.85 + random() * 0.3), random);
    }
  }
  sweep(wood, [[0, -sink, 0], [0, low * 0.5, 0], [0, low + 0.12, 0]], (t) => trunk * (1.15 - 0.3 * t), Math.max(5, Math.round(8 * lod.seg)));
  return [
    { name: 'Heart', look: { color: 'Gen_LeafMass.png', tint: heart }, opaque: true, mesh: core },
    { name: 'Bark', look: bark, opaque: true, mesh: wood },
    { name: 'Leaves', look, mesh: crown },
  ];
}

// A round deck of logs laid north to south (metres, its walking surface at 0): logs of radius `log` out to
// `deck`, parted round a `hole` for a trunk, a curved log rim at `rim` standing `lip` above the deck and bound
// with rope in `ties` places, rope lashed across the logs at `lashings` (metres north), joists under the logs,
// and `braces` poles from under the deck at `from` down to [radius, height] in the trunk.
export function logDeck({ deck, hole, rim, lip = 0.1, log = 0.3, rimLog = 0.5, joist = 0.22, lashings = [], ties = 16, braces = [], from = 4.1, to = [0.9, -6.3], tint = [0.85, 0.72, 0.42, 1], rope = [0.1, 0.075, 0.05, 1] }, lod, random) {
  const cord = newMesh();
  // Three shades of wood, each log drawn in one, so the deck isn't one colour.
  const shades = [[1, 1, 1], [0.78, 0.76, 0.74], [1.14, 1.06, 0.94]];
  const woods = shades.map(() => newMesh());
  const pick = () => woods[Math.floor(random() * woods.length)];
  // A quarter turn: the logs run north to south and the rope crosses them, as retail's picture does.
  const at = ([x, y, z]) => [-y, z, -x];
  const sides = Math.max(5, Math.round(8 * lod.seg));
  // Rope only where it can be seen: full near, lighter to 120 m, none past.
  const roped = lod.seg >= 0.6;
  const near = lod.seg >= 0.9;
  // Each log's bark starts at its own place and scale in the picture.
  const grain = (perMeter) => ({ u0: random(), v0: random() * 8, perMeter: perMeter * (0.8 + random() * 0.45) });
  const along = (a, b, r, wobble) => {
    const len = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
    // The logs are nearly straight, so a ring every 4 m holds their bow.
    const n = Math.max(2, Math.round((len / 4) * lod.seg) + 1);
    const ph = random() * TAU;
    const pts = Array.from({ length: n }, (_, k) => {
      const t = k / (n - 1);
      const w = wobble * Math.sin(t * Math.PI * 1.7 + ph) * (k > 0 && k < n - 1 ? 1 : 0.4);
      return at([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + w, a[2] + (b[2] - a[2]) * t - Math.abs(w) * 0.3]);
    });
    sweep(pick(), pts, () => r, sides, { rib: 0.03, ribs: 5, wraps: 1, ...grain(0.35) });
  };
  const tops = [];
  // The logs, side by side, each its own girth and bow, their tops at the walking surface.
  for (let y = -deck + log; y <= deck - log; y += log * 1.96) {
    const r = log * (0.9 + random() * 0.14);
    const z = -r - random() * 0.015;
    const c = Math.sqrt(deck * deck - y * y);
    // They stop under the middle of the collar round the hole, so its log hides their ends.
    const h = hole + 0.15;
    const runs = Math.abs(y) < h ? [[-c, -Math.sqrt(h * h - y * y)], [Math.sqrt(h * h - y * y), c]] : [[-c, c]];
    for (const [x0, x1] of runs) if (x1 - x0 > 0.3) along([x0, y, z], [x1, y, z], r, 0.02);
    tops.push([y, r]);
  }
  // Rope over each log's top and down between them, across the logs.
  const tie = (pts) => pts.length > 2 && sweep(cord, pts, () => 0.075, 3, { wraps: 1, perMeter: LAY });
  for (const x of roped ? lashings : []) {
    let pts = [];
    for (const [y, r] of tops) {
      // A rope that meets the hole stops there and starts again past it.
      if (Math.hypot(x, y) > deck - 0.3 || Math.hypot(x, y) < hole + 0.4) {
        tie(pts);
        pts = [];
        continue;
      }
      // Near, over each log's round top; farther off, over its top and down into the gap past it.
      if (near) pts.push(at([x, y - r * 0.7, -r * 0.3]), at([x, y, 0.06]), at([x, y + r * 0.7, -r * 0.3]));
      else pts.push(at([x, y, 0.06]), at([x, y + log * 0.98, -r * 0.5]));
    }
    tie(pts);
  }
  // Joists under them, across the logs, clear of the hole.
  for (const x of [-9, -5.5, 5.5, 9]) {
    const c = Math.sqrt(deck * deck - x * x) - 0.3;
    along([x, -c, -2 * log - joist], [x, c, -2 * log - joist], joist, 0.02);
  }
  // The rim and the collar round the hole: logs bent to a circle.
  const ring = (R, r, z) => {
    const n = Math.max(12, Math.round(R * 4 * lod.seg));
    const pts = Array.from({ length: n + 1 }, (_, k) => at([Math.cos((k / n) * TAU) * R, Math.sin((k / n) * TAU) * R, z]));
    sweep(pick(), pts, () => r, sides, { rib: 0.04, ribs: 5, wraps: 2, ...grain(0.3) });
  };
  ring(rim, rimLog, lip - rimLog);
  // Rope bound round the rim log every so often, two turns side by side.
  const around = near ? 6 : 5;
  for (let k = 0; k < (roped ? ties : 0); k++) {
    const th = ((k + 0.5) / ties) * TAU;
    const u = [Math.cos(th), Math.sin(th)];
    // Two turns near, one thicker turn farther off.
    for (const off of near ? [-0.08, 0.08] : [0]) {
      const pts = Array.from({ length: around + 1 }, (_, j) => {
        const f = (j / around) * TAU;
        const d = (rimLog + 0.05) * Math.cos(f);
        return at([u[0] * (rim + d) - u[1] * off, u[1] * (rim + d) + u[0] * off, lip - rimLog + (rimLog + 0.05) * Math.sin(f)]);
      });
      sweep(cord, pts, () => (near ? 0.06 : 0.09), 3, { wraps: 1, perMeter: LAY });
    }
  }
  ring(hole + 0.15, 0.3, -0.12);
  for (const a of braces) {
    const d = [Math.cos((a * Math.PI) / 180), Math.sin((a * Math.PI) / 180)];
    along([d[0] * from, d[1] * from, -2 * log - joist], [d[0] * to[0], d[1] * to[0], to[1]], 0.18, 0.04);
  }
  return [
    ...woods
      .map((mesh, k) => ({ name: `Logs${k || ''}`, look: { ...BARK, tint: [...tint.slice(0, 3).map((c, i) => c * shades[k][i]), 1] }, opaque: true, mesh }))
      .filter((part) => part.mesh.index.length),
    ...(cord.index.length ? [{ name: 'Rope', look: ropeLook(rope), opaque: true, mesh: cord }] : []),
  ];
}

// A walkway of logs laid across it to match logDeck (x along, y across, metres): logs of radius `log` out to
// `half` either side, their tops at the walking heights `walk` ([x, z] pairs), lashed with rope at `lashings`
// (metres across), two stringers under them at `under`, `posts` ([x, top] pairs) at `postAt` either side, and
// rope `rails` (lines of [x, z]) at `railAt` either side. Each of `joins` ([seam x, outward 1 or -1]) is where the
// next piece meets this one, turned end to end: this piece builds its half of the joint up to the seam and the
// next piece's half meets it there.
export function logBridge({ walk, half = 2.3, log = 0.25, lashings = [-1.2, 1.2], stringer = 0.16, under = 1.75, posts = [], postAt = 1.85, post = 0.22, rails = [], railAt = 2.0, joins = [], tint = [0.85, 0.72, 0.42, 1], rope = [0.1, 0.075, 0.05, 1] }, lod, random) {
  const cord = newMesh();
  // The deck's three shades, each log drawn in one, and a darker fourth for the joints' timbers.
  const shades = [[1, 1, 1], [0.78, 0.76, 0.74], [1.14, 1.06, 0.94], [0.58, 0.5, 0.42]];
  const woods = shades.map(() => newMesh());
  const pick = () => woods[Math.floor(random() * 3)];
  const at = ([x, y, z]) => [x, z, -y];
  const sides = Math.max(5, Math.round(8 * lod.seg));
  const roped = lod.seg >= 0.6;
  const near = lod.seg >= 0.9;
  const grain = (perMeter) => ({ u0: random(), v0: random() * 8, perMeter: perMeter * (0.8 + random() * 0.45) });
  const height = (x) => {
    const k = Math.max(0, walk.findIndex(([wx], i) => i > 0 && x <= wx) - 1);
    const [a, b] = [walk[k], walk[Math.min(k + 1, walk.length - 1)]];
    return b[0] === a[0] ? a[1] : a[1] + ((b[1] - a[1]) * (Math.min(Math.max(x, a[0]), b[0]) - a[0])) / (b[0] - a[0]);
  };
  // A disc closing a log's end, facing `n`.
  const cap = (mesh, c, n, r) => {
    const e = unit(cross(n, Math.abs(n[2]) > 0.9 ? [1, 0, 0] : [0, 0, 1]));
    const f = cross(n, e);
    const base = mesh.position.length / 3;
    mesh.position.push(...at(c));
    mesh.normal.push(...at(n));
    mesh.uv.push(0.5, 0.5);
    for (let j = 0; j <= sides; j++) {
      const a = (j / sides) * TAU;
      mesh.position.push(...at(add(c, add(e.map((v) => v * Math.cos(a)), f, Math.sin(a)), r)));
      mesh.normal.push(...at(n));
      mesh.uv.push(0.5 + 0.12 * Math.cos(a), 0.5 + 0.12 * Math.sin(a));
    }
    for (let j = 0; j < sides; j++) mesh.index.push(base, base + 1 + j, base + 2 + j);
  };
  // A log from `a` to `b`: near with a slight bow, and its ends closed where they can be seen.
  const timber = (a, b, r, bow = 0.02, m = pick()) => {
    const w = (random() - 0.5) * bow;
    const mid = add(a, b).map((v) => v / 2);
    mid[2] += w;
    sweep(m, (near ? [a, mid, b] : [a, b]).map(at), () => r, sides, { rib: 0.03, ribs: 5, wraps: 1, ...grain(0.35) });
    if (!roped) return;
    const d = unit(add(b, a, -1));
    cap(m, b, d, r);
    cap(m, a, d.map((v) => -v), r);
  };
  const x0 = walk[0][0];
  const x1 = walk[walk.length - 1][0];
  const tops = [];
  // The logs across, side by side, each its own girth and length, their tops at the walking heights.
  for (let x = x0 + log; x <= x1 - log * 0.9; x += log * 1.96) {
    const r = log * (0.9 + random() * 0.14);
    const z = height(x) - r;
    timber([x, -half + (random() - 0.5) * 0.16, z], [x, half + (random() - 0.5) * 0.16, z], r);
    tops.push([x, r, height(x)]);
  }
  // Rope over each log's top and down between them, along the walkway.
  for (const y of roped ? lashings : []) {
    const pts = [];
    for (const [x, r, top] of tops) {
      if (near) pts.push(at([x - r * 0.7, y, top - r * 0.3]), at([x, y, top + 0.05]), at([x + r * 0.7, y, top - r * 0.3]));
      else pts.push(at([x, y, top + 0.05]), at([x + log * 0.98, y, top - r * 0.5]));
    }
    if (pts.length > 2) sweep(cord, pts, () => 0.06, 3, { wraps: 1, perMeter: LAY });
  }
  // Two stringers under the logs, following the walk.
  const low = (x) => height(x) - 2 * log - stringer;
  for (const y of [-under, under]) {
    const xs = [x0 + 0.15, ...walk.map(([x]) => x).filter((x) => x > x0 + 0.15 && x < x1 - 0.15), x1 - 0.15];
    const pts = xs.map((x) => at([x, y, low(x)]));
    const m = pick();
    sweep(m, pts, () => stringer, sides, { rib: 0.03, ribs: 5, wraps: 1, ...grain(0.35) });
    if (roped) {
      cap(m, [x1 - 0.15, y, low(x1 - 0.15)], [1, 0, 0], stringer);
      cap(m, [x0 + 0.15, y, low(x0 + 0.15)], [-1, 0, 0], stringer);
    }
  }
  // Posts either side, from under the stringers to their tops.
  for (const [x, top] of posts) for (const y of [-postAt, postAt]) timber([x, y, low(x) - stringer], [x, y, top], post * (0.92 + random() * 0.16), 0);
  // Rope rails either side, sagging a little between the points they're tied at.
  for (const line of rails) {
    for (const y of [-railAt, railAt]) {
      const pts = [];
      line.forEach(([x, z], i) => {
        if (i === 0) return pts.push(at([x, y, z]));
        const [px, pz] = line[i - 1];
        const n = near ? 4 : 2;
        for (let k = 1; k <= n; k++) {
          const t = k / n;
          pts.push(at([px + (x - px) * t, y, pz + (z - pz) * t - 0.12 * Math.sin(t * Math.PI) * Math.min(1, Math.abs(x - px) / 4)]));
        }
      });
      sweep(cord, pts, () => 0.055, near ? 4 : 3, { wraps: 1, perMeter: LAY });
    }
  }
  // Near, each rail is tied round the post it meets: one turn of rope.
  for (const line of near ? rails : []) {
    for (const [x, z] of line) {
      if (!posts.some(([px]) => Math.abs(px - x) < 0.01)) continue;
      for (const y of [-postAt, postAt]) {
        const pts = Array.from({ length: 7 }, (_, j) => {
          const a = (j / 6) * TAU;
          return at([x + Math.cos(a) * (post + 0.04), y + Math.sin(a) * (post + 0.04), z + 0.03 * Math.sin(a)]);
        });
        sweep(cord, pts, () => 0.045, 3, { wraps: 1, perMeter: LAY });
      }
    }
  }
  // The joints, each a feature of its own: a header across the deck's end with its top just proud of the walk,
  // a sleeper across under the seam that the join posts stand on, rope bound round the header at each lashing,
  // and each join post banded twice with a tie across to the next piece's post.
  const rh = 0.13;
  const rs = 0.15;
  for (const [seam, out] of joins) {
    const top = height(seam - out * rh) + 0.015;
    const hx = seam - out * rh;
    timber([hx, -half - 0.15, top - rh], [hx, half + 0.15, top - rh], rh, 0.01, woods[3]);
    const sz = low(seam) - stringer - rs;
    timber([seam - out * rs, -half - 0.25, sz], [seam - out * rs, half + 0.25, sz], rs, 0.01, woods[3]);
    if (!roped) continue;
    for (const y of lashings) {
      const R = rh + 0.03;
      const pts = [];
      for (let j = 0; j <= 16; j++) {
        const f = (j / 16) * TAU * 2;
        pts.push(at([hx + out * R * Math.cos(f), y - 0.06 + 0.12 * (j / 16), top - rh + R * Math.sin(f)]));
      }
      sweep(cord, pts, () => 0.04, 3, { wraps: 1, perMeter: LAY });
    }
    for (const [px, ptop] of posts) {
      if (Math.abs(seam - px) > 0.6) continue;
      for (const y of [-postAt, postAt]) {
        for (const z of [height(px) + 0.3, ptop - 0.22]) {
          const R = post + 0.035;
          const w = post * 0.7;
          const pts = [at([seam, y - w, z])];
          for (let j = 0; j <= 10; j++) {
            const a = -Math.PI / 2 - (j / 10) * Math.PI;
            pts.push(at([px + out * R * Math.cos(a), y + R * Math.sin(a), z]));
          }
          pts.push(at([seam, y + w, z]));
          sweep(cord, pts, () => 0.045, 3, { wraps: 1, perMeter: LAY });
        }
      }
    }
  }
  return [
    ...woods
      .map((mesh, k) => ({ name: `Logs${k || ''}`, look: { ...BARK, tint: [...tint.slice(0, 3).map((c, i) => c * shades[k][i]), 1] }, opaque: true, mesh }))
      .filter((part) => part.mesh.index.length),
    ...(cord.index.length ? [{ name: 'Rope', look: ropeLook(rope), opaque: true, mesh: cord }] : []),
  ];
}

// Rope laid of three strands twisting round it (u round, v along: two full turns to the picture), each strand
// rounded and fine-fibred, dark in the grooves between them.
const ROPE = [128, 256];
const ropeRise = (u, v) => {
  const s = (((u * 3 + v * 2) % 1) + 1) % 1;
  const strand = Math.sin(Math.PI * s) ** 0.55;
  const fibre = 0.5 + 0.5 * Math.sin((u * 3 - v * 2) * TAU * 7 + s * 9);
  return strand * (0.88 + 0.12 * fibre);
};
PICTURES['Gen_Rope.png'] = () => {
  const noise = noiseOf(331);
  return png((u, v) => {
    const g = (0.22 + 0.78 * ropeRise(u, v)) * (0.86 + 0.28 * noise(u * 4, v * 8));
    return [g, g * 0.86, g * 0.64, 1];
  }, 0.3, ...ROPE);
};
PICTURES['Gen_Rope_Normal.png'] = () => {
  const [eu, ev] = [1 / ROPE[0], 1 / ROPE[1]];
  return png((u, v) => {
    const n = unit([-(ropeRise(u + eu, v) - ropeRise(u - eu, v)) * 2.2, (ropeRise(u, v + ev) - ropeRise(u, v - ev)) * 2.2, 1]);
    return [n[0] * 0.5 + 0.5, n[1] * 0.5 + 0.5, n[2] * 0.5 + 0.5, 1];
  }, 0, ...ROPE);
};
// The rope's look: `tint` darkens or warms the painted hemp.
const ropeLook = (tint) => generated('Gen_Rope.png', tint, { normal: 'Gen_Rope_Normal.png', rough: 0.92 });
// Along a rope 0.12 m across, the picture's two turns span about 0.84 m.
const LAY = 1.2;

// The meadow plants of End of Retail: a flowering bush, a spray of pink umbels and a spotted flower.

// Leaves on a twig running up the picture: each leaf's foot, way, length and half width, seeded.
function twigLeaves(seed, { pairs, long, wide, top = 0.1 }) {
  const random = seeded(seed);
  const out = [];
  for (let i = 0; i < pairs; i++) {
    const t = i / (pairs - 1);
    for (const s of [-1, 1]) {
      out.push({ x: 0.5 + 0.03 * Math.sin(t * 5), y: 0.94 - (0.94 - top - long * 0.5) * t - 0.03 * random(), a: s * (1.35 - 0.7 * t) * (0.75 + 0.5 * random()), long: long * (0.8 + 0.3 * random()) * (1 - 0.25 * t), wide, shade: 0.72 + 0.5 * random() });
    }
  }
  out.push({ x: 0.5, y: top + long * 0.75, a: 0.05, long: long * 0.8, wide, shade: 1.1 });
  return out;
}

// A holly twig: toothed, glossy leaves with a pale midrib. Clear texels keep the leaf's green, so no
// dark edge comes in at a distance.
const HOLLY = twigLeaves(307, { pairs: 7, long: 0.25, wide: 0.058 });
// The topmost leaf at a point: `t` along it, `off` its middle in half widths, `edge` its half width there.
function hollyAt(u, v) {
  for (let i = HOLLY.length - 1; i >= 0; i--) {
    const l = HOLLY[i];
    const [dx, dy] = [u - l.x, l.y - v];
    const t = (dx * Math.sin(l.a) + dy * Math.cos(l.a)) / l.long;
    if (t < 0 || t > 1) continue;
    const off = (dx * Math.cos(l.a) - dy * Math.sin(l.a)) / l.wide;
    const teeth = 1 - 0.3 * Math.abs(((t * 4.5) % 1) - 0.25);
    const edge = Math.sin(Math.PI * t ** 0.8) ** 0.75 * teeth;
    if (Math.abs(off) <= edge) return { l, t, off, edge };
  }
  return null;
}
PICTURES['Gen_Bower.png'] = () => {
  const noise = noiseOf(293);
  return png((u, v) => {
    const p = hollyAt(u, v);
    if (p) {
      const { l, t, off, edge } = p;
      const rib = Math.abs(off) < 0.07 ? 1.45 : 1;
      const vein = 0.93 + 0.1 * Math.cos((t * 7 - Math.abs(off) * 1.6) * TAU);
      const gloss = 1 + 0.4 * Math.exp(-(((off - 0.4) / 0.22) ** 2)) * Math.sin(Math.PI * t);
      const k = l.shade * rib * vein * gloss * (Math.abs(off) > edge * 0.86 ? 0.75 : 1) * (0.86 + noise(u * 2, v * 2) * 0.28);
      return [0.19 * k, 0.34 * k, 0.14 * k, 1];
    }
    if (v > 0.2 && Math.abs(u - 0.5 - 0.03 * Math.sin((0.94 - v) * 6)) < 0.008) return [0.26, 0.18, 0.1, 1];
    return [0.15, 0.27, 0.11, 0];
  }, 0.4);
};
// Each leaf folded up a little about its sunk rib and rolled down at its rim.
PICTURES['Gen_Bower_Normal.png'] = () => png((u, v) => {
  const p = hollyAt(u, v);
  if (!p) return facet(0, 0);
  const roll = p.off < 0 ? -1 : 1;
  const x = roll * (0.75 * (Math.abs(p.off) / p.edge) ** 2 - 0.3) + 0.12 * Math.sin((p.t * 7 - Math.abs(p.off) * 1.6) * TAU);
  return facet(x * Math.cos(p.l.a), -x * Math.sin(p.l.a));
}, 0, 256, 256);

// One flat head of tiny five-petalled florets, seen from above.
function floret(x, y, r) {
  const d = Math.hypot(x, y) / r;
  if (d > 1) return null;
  const lobe = Math.abs(Math.cos(Math.atan2(y, x) * 2.5));
  if (d > 0.55 + 0.45 * lobe ** 0.6) return null;
  return d < 0.24 ? [0.96, 0.86, 0.6, 1] : mixed([0.5, 0.14, 0.42], [0.88, 0.54, 0.74], Math.min(1, d * 1.15) * (0.7 + 0.3 * lobe));
}
PICTURES['Gen_Umbel.png'] = () => {
  const random = seeded(311);
  const all = Array.from({ length: 30 }, (_, i) => {
    const r = 0.42 * Math.sqrt((i + 0.5) / 30) * (0.85 + 0.2 * random());
    return { x: 0.5 + r * Math.cos(i * 2.4), y: 0.5 + r * Math.sin(i * 2.4), r: 0.062 + 0.026 * random(), shade: 0.6 + 0.5 * random(), turn: random() * TAU };
  });
  return png((u, v) => {
    for (const f of all) {
      const [dx, dy] = [u - f.x, v - f.y];
      const c = floret(dx * Math.cos(f.turn) - dy * Math.sin(f.turn), dx * Math.sin(f.turn) + dy * Math.cos(f.turn), f.r);
      if (c) return [c[0] * f.shade, c[1] * f.shade, c[2] * f.shade, 1];
    }
    const [x, y] = [u - 0.5, v - 0.5];
    const ray = Math.abs(Math.sin(Math.atan2(y, x) * 5)) * Math.hypot(x, y);
    return ray < 0.012 && Math.hypot(x, y) < 0.36 ? [0.4, 0.42, 0.3, 1] : [0.62, 0.34, 0.52, 0];
  }, 0.3, 256, 256);
};

// A spray: silvery stems fanning from its foot, each to one of these tips, with small dark leaves low
// on them and a head of pink florets seen from the side at each end.
const SPRAY = [[0.1, 0.3], [0.27, 0.13], [0.42, 0.24], [0.56, 0.09], [0.72, 0.2], [0.9, 0.33]];
const sprayAt = (tip, t) => [0.5 + (tip[0] - 0.5) * t ** 1.35, 1 - (1 - tip[1]) * t];
PICTURES['Gen_Spray.png'] = () => {
  const random = seeded(313);
  const heads = SPRAY.flatMap(([x, y]) => Array.from({ length: 16 }, () => ({ x: x + (random() - 0.5) * 0.14, y: y + (random() - 0.6) * 0.045, r: 0.018 + 0.01 * random(), shade: 0.75 + 0.4 * random() })));
  const blades = SPRAY.flatMap((tip) => Array.from({ length: 6 }, (_, i) => {
    const [x, y] = sprayAt(tip, 0.1 + 0.13 * i + 0.05 * random());
    return { x, y, a: (i % 2 ? -1 : 1) * (0.6 + 0.6 * random()), long: 0.12 + 0.05 * random(), shade: 0.7 + 0.5 * random() };
  }));
  return png((u, v) => {
    for (const h of heads) {
      const c = floret(u - h.x, (v - h.y) * 1.5, h.r);
      if (c) return [c[0] * h.shade, c[1] * h.shade, c[2] * h.shade, 1];
    }
    for (const b of blades) {
      const [dx, dy] = [u - b.x, b.y - v];
      const t = (dx * Math.sin(b.a) + dy * Math.cos(b.a)) / b.long;
      const off = (dx * Math.cos(b.a) - dy * Math.sin(b.a)) / 0.026;
      if (t > 0 && t < 1 && Math.abs(off) < Math.sin(Math.PI * t ** 0.8)) {
        const k = b.shade * (Math.abs(off) < 0.12 ? 1.35 : 1);
        return [0.16 * k, 0.31 * k, 0.14 * k, 1];
      }
    }
    for (const tip of SPRAY) {
      const t = (1 - v) / (1 - tip[1]);
      if (t > 1) continue;
      const off = Math.abs(u - sprayAt(tip, t)[0]);
      if (off < 0.0085 - 0.003 * t) return [0.5 + 0.1 * t, 0.5 + 0.02 * t, 0.42 + 0.12 * t, 1];
    }
    return v < 0.4 ? [0.6, 0.4, 0.52, 0] : [0.3, 0.34, 0.24, 0];
  }, 0.3);
};

// A long pointed petal, its foot at the bottom: `deep` at the foot and rim, `pale` down its flanks,
// `spot` freckles running up the middle.
function freckled(deep, pale, rim, spot, seed) {
  const noise = noiseOf(seed);
  const random = seeded(seed + 1);
  const spots = Array.from({ length: 15 }, (_, i) => ({ x: 0.5 + (random() - 0.5) * 0.3 * (1 - i / 22), y: 0.88 - 0.045 * i, r: 0.02 + 0.014 * random() }));
  return () => png((u, v) => {
    const t = 1 - v;
    const edge = 0.47 * Math.sin(Math.PI * Math.min(1, 0.12 + 0.88 * t ** 0.8)) ** 0.95;
    const off = Math.abs(u - 0.5) / Math.max(edge, 1e-4);
    if (off > 1) return [...rim, 0];
    if (spots.some((s) => Math.hypot(u - s.x, (v - s.y) * 1.6) < s.r)) return [...spot, 1];
    const c = mixed(mixed(deep, pale, Math.min(1, t * 1.7)), rim, Math.max(0, (off - 0.76) / 0.24) ** 1.8 * 0.7);
    const k = (off < 0.05 ? 0.8 : 1) * (0.93 + 0.07 * Math.cos(off * 26 + noise(u, v) * 2)) * (0.9 + noise(u * 2, v) * 0.2);
    return [c[0] * k, c[1] * k, c[2] * k, 1];
  }, 0.3, 256, 256);
}
PICTURES['Gen_Petal_Tiger.png'] = freckled([0.42, 0.16, 0.02], [1, 0.47, 0.05], [0.78, 0.13, 0.02], [0.78, 0.86, 0.3], 317);
PICTURES['Gen_Petal_Lemon.png'] = freckled([0.4, 0.42, 0.02], [0.98, 0.94, 0.12], [0.88, 0.62, 0.04], [0.72, 0.2, 0.04], 331);

// A twig card growing from `at` along `way`, turned about it by `turn` from lying across `out`.
function twig(mesh, at, way, out, size, turn) {
  const h = unit(way);
  const e = unit(cross(h, out));
  const f = cross(e, h);
  const w = add(e.map((x) => x * Math.cos(turn)), f, Math.sin(turn));
  let n = cross(w, h);
  if (dot(n, add(out, [0, 1, 0], 0.6)) < 0) n = n.map((x) => -x);
  n = unit(add(add(n, out, 0.35), [0, 1, 0], 0.8));
  const base = mesh.position.length / 3;
  for (const [u, v] of [[0, 1], [1, 1], [1, 0], [0, 0]]) {
    mesh.position.push(...add(add(at, w, (u - 0.5) * size * 0.9), h, (1 - v) * size));
    mesh.normal.push(...n);
    mesh.uv.push(u, v);
  }
  mesh.index.push(base, base + 1, base + 2, base, base + 2, base + 3);
}

// A narrow bush leafy to the ground, a skirt of twigs at its foot and a loose tuft at its top, set
// all over with small `bloom` flowers. Its dark heart lets no light through.
const BOWER = [[0, 0.78], [0.12, 0.66], [0.26, 0.46], [0.6, 0.56], [0.84, 0.5], [1, 0.14]];
const bowerWide = (t) => {
  const i = Math.max(1, BOWER.findIndex(([at]) => at >= t));
  const [[t0, r0], [t1, r1]] = [BOWER[i - 1], BOWER[i]];
  return mix(r0, r1, (t - t0) / (t1 - t0));
};
export function bower({ across, tall, sink = 0.1, leaves: look, heart, bloom, twigs = 160, flowers = 36 }, lod, random) {
  const core = newMesh();
  const crown = newMesh();
  const blooms = newMesh();
  const R = across / 2;
  const lean = [(random() - 0.5) * across * 0.2, (random() - 0.5) * across * 0.2];
  const at = (t, a, r) => [Math.cos(a) * r + lean[0] * t * t, tall * 0.76 * t, Math.sin(a) * r + lean[1] * t * t];
  const rows = lod.seg > 0.6 ? 4 : 2;
  const sides = lod.seg > 0.6 ? 6 : 4;
  const rings = Array.from({ length: rows + 1 }, (_, i) => [R * 0.44 * bowerWide(i / rows), i === 0 ? -sink : tall * 0.72 * (i / rows)]);
  lathe(core, rings, sides, () => 1, (r, a, y) => [(a / TAU) * 2, y * 2]);
  const kept = Math.round(twigs * lod.keep);
  for (let i = 0; i < kept; i++) {
    const t = ((i + random()) / kept) ** 1.05;
    const a = i * 2.4 + random() * 0.7;
    const out = [Math.cos(a), 0, Math.sin(a)];
    // Most hang out and down over one another as shingles; the rest, and all at the top, reach up.
    const up = t > 0.82 ? 1.2 + random() * 1.6 : random() < 0.62 ? -0.5 - random() * 0.9 : 0.5 + random() * 0.9;
    const size = across * 0.37 * lod.grow ** 0.25 * (0.75 + random() * 0.45);
    const from = at(t, a, R * bowerWide(t) * 0.42);
    if (up < 0) from[1] = Math.max(from[1], size * 0.55);
    // Two in five stand edge on to the bush, so its outline is as leafy as its face.
    twig(crown, from, [out[0], up, out[2]], out, size, (i % 5 < 2 ? 1.2 : 0) + (random() - 0.5));
  }
  const count = Math.round(flowers * lod.keep);
  for (let i = 0; i < count; i++) {
    const t = 0.05 + 0.88 * ((i + random()) / count);
    const a = i * 2.4 + random() * 1.2;
    const out = [Math.cos(a), 0.35, Math.sin(a)];
    facing(blooms, at(t, a, R * (bowerWide(t) * 0.92 + 0.12)), out, across * 0.075 * lod.grow ** 0.5 * (0.8 + random() * 0.4), random);
  }
  return [
    { name: 'Heart', look: { color: 'Gen_LeafMass.png', tint: heart }, opaque: true, mesh: core },
    { name: 'Leaves', look, mesh: crown },
    { name: 'Blooms', look: { color: bloom, tint: [1, 1, 1, 1], cutoff: 0.45, rough: GLOSS.satin }, mesh: blooms },
  ];
}

// A wiry clump of silvery stems bending out from one foot, each spray's stems topped by flat heads of
// pink florets.
export function umbels({ across, tall, sprays = 15 }, lod, random) {
  const stems = newMesh();
  const heads = newMesh();
  const count = Math.max(5, Math.round(sprays * (0.3 + 0.7 * lod.keep)));
  const rows = lod.seg > 0.6 ? 2 : 1;
  const a0 = random() * TAU;
  for (let i = 0; i < count; i++) {
    const a = a0 + i * 2.4 + random() * 0.4;
    const share = Math.sqrt((i + 0.4) / count);
    const reach = across * 0.3 * share;
    const high = tall * (1.06 - 0.38 * share ** 2) * (0.92 + random() * 0.14);
    const foot = [Math.cos(a) * across * 0.16 * share, -0.04, Math.sin(a) * across * 0.16 * share];
    const point = (t) => [foot[0] + Math.cos(a) * reach * t ** 1.5, foot[1] + (high + 0.04) * Math.sin(t * Math.PI * 0.5) ** 0.92, foot[2] + Math.sin(a) * reach * t ** 1.5];
    const side = [-Math.sin(a), 0, Math.cos(a)];
    const wide = across * 0.52 * lod.grow ** 0.25;
    strip(stems, Array.from({ length: rows + 1 }, (_, k) => point(k / rows)), () => wide, WHOLE, [Math.cos(a), 0, Math.sin(a)]);
    if (lod.seg < 0.3) continue;
    for (const [k, tip] of SPRAY.entries()) {
      if (lod.seg < 1 && k % 2) continue;
      const p = add(point(1 - tip[1]), side, (tip[0] - 0.5) * wide);
      const out = [Math.cos(a) * share * 0.8 + (random() - 0.5) * 0.5, 1, Math.sin(a) * share * 0.8 + (random() - 0.5) * 0.5];
      facing(heads, p, out, across * 0.085 * lod.grow ** 0.5 * (0.65 + random() * 0.6), random);
    }
  }
  return [
    { name: 'Stems', look: { color: 'Gen_Spray.png', tint: [1, 1, 1, 1], cutoff: 0.35, rough: GLOSS.grass }, mesh: stems },
    { name: 'Heads', look: { color: 'Gen_Umbel.png', tint: [1, 1, 1, 1], cutoff: 0.4, rough: 0.75 }, mesh: heads },
  ];
}

// One low flower open on the ground: four long freckled petals cupped about a round heart, their
// points turned down, and four sepals between them.
export function freckle({ across, tall, petal: picture, heart, sepal = [0.3, 0.5, 0.16, 1] }, lod, random) {
  const petals = newMesh();
  const eye = newMesh();
  const green = newMesh();
  const long = across / 2;
  const rows = lod.seg > 0.6 ? 3 : 2;
  for (let i = 0; i < 4; i++) {
    const a = (i / 4) * TAU + (random() - 0.5) * 0.24;
    const high = tall * (0.92 + random() * 0.2);
    const spine = Array.from({ length: rows + 1 }, (_, k) => {
      const t = k / rows;
      return [Math.cos(a) * long * (0.04 + 0.96 * t), 0.012 + high * Math.sin(Math.PI * 0.74 * t ** 0.8), Math.sin(a) * long * (0.04 + 0.96 * t)];
    });
    const wide = long * 0.62 * (0.92 + random() * 0.16);
    if (lod.seg > 0.6) ribbon(petals, spine, () => wide, WHOLE, [0, 1, 0], 0.14);
    else strip(petals, spine, () => wide, WHOLE, [0, 1, 0]);
    if (lod.seg < 1) continue;
    const b = a + TAU / 8;
    strip(green, [[0, 0.01, 0], [Math.cos(b) * long * 0.62, 0.035, Math.sin(b) * long * 0.62]], (t) => long * 0.24 * (1 - t * 0.9), LONG, [0, 1, 0]);
  }
  if (lod.seg > 0.6) {
    const r = across * 0.075;
    lathe(eye, [[r * 0.8, tall * 0.1], [r, tall * 0.42], [0.002, tall * 0.68]], 5, () => 1, (_, a, y) => [a / TAU, y * 4]);
  }
  return [
    { name: 'Petals', look: { color: picture, tint: [1, 1, 1, 1], cutoff: 0.4, rough: GLOSS.satin }, mesh: petals },
    { name: 'Heart', look: generated('Gen_Stem.png', heart, { rough: GLOSS.stem }), opaque: true, mesh: eye },
    { name: 'Sepals', look: { ...leaves(sepal), rough: GLOSS.broad }, mesh: green },
  ];
}

// End of Retail's ferns, water lilies, reeds and other plants. Places are given as the game has them:
// east, north and up in metres, and `az` degrees from east toward north.
const gameAt = (x, y, z) => [x, z, -y];

// A leaf's spine from its foot: up to `peak` above it at `at` metres out, then down to `tip` at `reach`.
function leafSpine([x, y, z], az, { reach, peak, at, tip }, rows, from = 0) {
  const a = (az * Math.PI) / 180;
  return Array.from({ length: rows + 1 }, (_, k) => {
    const r = reach * (from + (1 - from) * (k / rows)) ** 1.15;
    const high = r <= at ? peak * Math.sin((r / at) * (Math.PI / 2)) ** 0.9 : mix(peak, tip, ((r - at) / (reach - at)) ** 1.7);
    return gameAt(x + Math.cos(a) * r, y + Math.sin(a) * r, z + high);
  });
}

// Fern leaves, each [foot, az, { reach, peak, at, tip }, width], and `more` small ones among them.
export function bracken({ leaves: all, more = 0, stalks = 0, rows: finest = 6, tint = [1, 1, 1, 1] }, lod, random) {
  const crown = newMesh();
  const stems = newMesh();
  const near = lod.seg > 0.6;
  const rows = lod.seg === 1 ? finest : near ? 4 : 2;
  const one = (foot, az, way, wide, n) => {
    const spine = leafSpine(foot, az, way, n);
    // One seen from above turns its face up; one standing near upright turns it to its back.
    const up = way.peak > way.reach * 2 ? [-Math.cos((az * Math.PI) / 180), 0.3, Math.sin((az * Math.PI) / 180)] : [0, 1, 0];
    if (lod.seg === 1) ribbon(crown, spine, () => wide, WHOLE, up, 0.13);
    else strip(crown, spine, () => wide, WHOLE, up);
    if (lod.seg === 1 && stalks) {
      const low = leafSpine(foot, az, way, 12).slice(0, 4).map((p) => add(p, [0, 1, 0], -stalks * 0.4));
      sweep(stems, [low[0], low[2], low[3]], (t) => stalks * (1 - 0.5 * t), 3, { wraps: 1, perMeter: 1 });
    }
  };
  for (const [foot, az, way, wide] of all) one(foot, az, way, wide * (0.96 + 0.08 * random()), rows);
  const small = Math.round(more * (lod.seg === 1 ? 1 : near ? 1 : lod.seg > 0.3 ? 0.4 : 0));
  for (let i = 0; i < small; i++) {
    const [foot, az, way, wide] = all[i % all.length];
    const k = 0.42 + 0.26 * random();
    const turn = az + 40 + 35 * random() + 90 * Math.floor(i / all.length);
    const rise = 1 + 0.45 * random();
    one(foot, turn, { reach: way.reach * k, peak: way.peak * k * rise, at: Math.min(way.at, way.reach * 0.75) * k, tip: way.peak * k * rise * 0.7 }, wide * k, Math.max(1, Math.round(rows * 0.6)));
  }
  return [
    { name: 'Fronds', look: { color: 'Gen_Fern.png', normal: 'Gen_Fern_Normal.png', tint, cutoff: 0.35, rough: GLOSS.fern }, mesh: crown },
    { name: 'Stalks', look: generated('Gen_Stem.png', [0.2, 0.26, 0.07, 1], { rough: GLOSS.stem }), opaque: true, mesh: stems },
  ];
}

// A bank of ivy under ferns: long low mounds [east, north, half width, half length, foot, top], with
// leafy twigs over them, and `clumps` of ferns.
export function fernBank({ mounds, picture = 'Gen_LeafMass.png', leaves: look, heart = [1, 1, 1, 1], twigs = 60, ferns: all, ...fern }, lod, random) {
  const core = newMesh();
  const ivy = newMesh();
  for (const [x, y, w, l, foot, top] of mounds) {
    const sides = Math.max(8, Math.round(16 * lod.seg));
    const lumps = [random() * TAU, random() * TAU];
    const wobble = (a) => 1 + 0.07 * Math.sin(3 * a + lumps[0]) + 0.05 * Math.sin(5 * a + lumps[1]);
    const profile = lod.seg > 0.6 ? [[1, 0], [0.94, 0.55], [0.62, 0.92], [0, 1]] : [[1, 0], [0.8, 0.8], [0, 1]];
    const base = core.position.length;
    lathe(core, profile.map(([r, h]) => [r, foot + (top - foot) * h]), sides, wobble, () => [0, 0]);
    for (let i = base; i < core.position.length; i += 3) {
      core.uv[(i / 3) * 2] = core.position[i] * w * 0.42;
      core.uv[(i / 3) * 2 + 1] = core.position[i + 2] * l * 0.42;
      core.position[i] = x + core.position[i] * w;
      core.position[i + 2] = -y + core.position[i + 2] * l;
    }
    const count = Math.round(twigs * lod.keep);
    for (let i = 0; i < count; i++) {
      const a = i * 2.4 + random();
      const r = Math.sqrt((i + 0.5) / count) * 0.97;
      const high = foot + (top - foot) * Math.sqrt(Math.max(0, 1 - r ** 2.6));
      const at = [x + Math.cos(a) * r * w * wobble(a), high + 0.03, -y + Math.sin(a) * r * l * wobble(a)];
      tilted(ivy, at, 0.8 * lod.grow ** 0.4 * (0.8 + 0.4 * random()), random, 0.2, 0.95, true);
    }
  }
  return [
    { name: 'Heart', look: { color: picture, tint: heart, ...(picture === 'Gen_Ivy.png' && { normal: 'Gen_Ivy_Normal.png', rough: GLOSS.broad }) }, opaque: true, mesh: core },
    { name: 'Ivy', look, mesh: ivy },
    ...bracken({ ...fern, leaves: all }, lod, random),
  ];
}

// Broad leaves, each [foot, az, { reach, peak, at, tip }, width], drawn with `picture`, over a trunk
// where one is given: its [height, radius] rings.
export function broadleaf({ leaves: all, picture = 'Gen_Canna.png', tint = [1, 1, 1, 1], rows: finest = 5, fold = 0.16, trunk, bark, normal = 'Gen_Blade_Normal.png', rough = GLOSS.broad }, lod, random) {
  const crown = newMesh();
  const stem = newMesh();
  const rows = lod.seg === 1 ? finest : lod.seg > 0.6 ? Math.ceil(finest * 0.6) : 2;
  for (const [foot, az, way, wide] of all) {
    const spine = leafSpine(foot, az, way, rows);
    if (lod.seg > 0.6) ribbon(crown, spine, () => wide, WHOLE, [0, 1, 0], fold);
    else strip(crown, spine, () => wide, WHOLE, [0, 1, 0]);
  }
  if (trunk) lathe(stem, trunk.map(([h, r]) => [r, h]), lod.seg === 1 ? 9 : lod.seg > 0.4 ? 6 : 4, (a) => 1 + 0.05 * Math.sin(a * 3), (_, a, y) => [(a / TAU) * 3, y * 0.6]);
  return [
    { name: 'Leaves', look: { color: picture, normal, tint, cutoff: 0.4, rough }, mesh: crown },
    { name: 'Trunk', look: generated('Gen_PalmBark.png', bark ?? [1, 1, 1, 1]), opaque: true, mesh: stem },
  ];
}

// How much of its picture the pad fills, so the corners past its round stay on the picture.
const PAD_SHARE = 0.86;
// A floating leaf, dished up to its middle, its notch to the south, and its flower where `petals` names a picture.
export function lilyPad({ across, tall, float = 0.012, petals: picture, bloom: size = 0.62, stamen = [0.95, 0.72, 0.2, 1] }, lod, random) {
  const pad = newMesh();
  const R = across / 2;
  const rings = lod.seg > 0.6 ? [[0.52, tall * 0.62, 6], [1, 0, 6]] : [[1, 0, lod.seg > 0.4 ? 8 : 6]];
  const put = (r, a, y) => {
    const [x, z] = [Math.cos(a) * r, Math.sin(a) * r];
    pad.position.push(x * R, y + float, z * R);
    pad.normal.push(...unit([x * 0.12, 1, z * 0.12]));
    pad.uv.push(0.5 + (x / 2) * PAD_SHARE, 0.5 + (z / 2) * PAD_SHARE);
  };
  put(0, 0, tall);
  let start = 1;
  rings.forEach(([r, y, n], k) => {
    // The outer corners stand past the round, which the picture cuts.
    for (let i = 0; i <= n; i++) put(r / Math.cos(Math.PI / n), (i / n) * TAU, y);
    if (k === 0) for (let i = 0; i < n; i++) pad.index.push(0, start + i + 1, start + i);
    else for (let i = 0; i < n; i++) {
      const [p, q] = [start - (n + 1) + i, start + i];
      pad.index.push(p, p + 1, q, p + 1, q + 1, q);
    }
    start += n + 1;
  });
  const parts = [{ name: 'Pad', look: { color: 'Gen_LilyPad.png', normal: 'Gen_LilyPad_Normal.png', tint: [1, 1, 1, 1], cutoff: 0.5, rough: GLOSS.wax }, mesh: pad }];
  if (picture) parts.push(...lotus({ across: size, tall: size * 0.3, petal: picture, stamen, at: [0, tall + float, 0] }, lod, random));
  return parts;
}

// An open water lily: two rings of pointed petals cupped about a tuft of stamens, on a stem where `stem` is given.
export function lotus({ across, tall, petal: picture, stamen, royal, at = [0, 0, 0], stem = 0, girth = 0.012 }, lod, random) {
  const petals = newMesh();
  const heart = newMesh();
  const stalk = newMesh();
  const near = lod.seg > 0.6;
  const head = add(at, [0, 1, 0], stem);
  const rings = lod.seg > 0.4 ? [[8, 0.5, 0.36, 0], [5, 0.36, 0.85, 0.5]] : [[6, 0.5, 0.5, 0]];
  for (const [n, long, lift, turn] of rings) {
    for (let i = 0; i < n; i++) {
      const a = ((i + turn) / n) * TAU + (random() - 0.5) * 0.12;
      const reach = across * long * (0.94 + random() * 0.1);
      const wide = reach * (n > 6 ? 0.62 : 0.72);
      const spine = [0.08, 0.6, 1].slice(near ? 0 : 1).map((t) => add(head, [Math.cos(a) * reach * t, tall * lift * t ** 1.5 + 0.004, Math.sin(a) * reach * t]));
      if (!near) spine.unshift(add(head, [0, 0.004, 0]));
      strip(petals, near ? spine : [spine[0], spine[2]], () => wide, WHOLE, [0, 1, 0]);
    }
  }
  if (near) {
    const r = across * 0.13;
    const base = heart.position.length;
    lathe(heart, [[r * 0.75, 0], [r, tall * 0.42], [0.001, tall * 0.66]], 5, () => 1, (q, a, y) => [(a / TAU) * 4, 1 - y / (tall * 0.66)]);
    for (let i = base; i < heart.position.length; i += 3) for (const c of [0, 1, 2]) heart.position[i + c] += head[c] + (c === 1 ? 0.006 : 0);
  }
  if (stem) sweep(stalk, [at, add(at, [girth * 0.3, stem * 0.5, 0]), head], () => girth, near ? 6 : 3, { wraps: 1, perMeter: 8 });
  return [
    { name: 'Petals', look: { color: picture, tint: [1, 1, 1, 1], cutoff: 0.4, rough: GLOSS.satin }, mesh: petals },
    { name: 'Stamens', look: { color: royal ? 'Gen_Stamens_Royal.png' : 'Gen_Stamens.png', tint: stamen }, opaque: true, mesh: heart },
    { name: 'Stem', look: generated('Gen_Stem.png', [0.24, 0.72, 0.06, 1], { rough: GLOSS.stem }), opaque: true, mesh: stalk },
  ];
}

// Painted strips standing about one foot: `strips` leaning out by `lean` of their height, `cross` more
// across the middle, and `heads` cattails above them.
export function reedClump({ across, deep = across, tall, picture, strips = 12, cross: inner = 4, lean = 0.35, wide = 0.34, open = 0.5, heads = 0, tail = [1, 1, 1, 1], sink = 0.08, rough = GLOSS.dry }, lod, random) {
  const blades = newMesh();
  const tails = newMesh();
  const rows = lod.seg > 0.6 ? 2 : 1;
  const a0 = random() * TAU;
  const outer = Math.max(3, Math.round(strips * lod.keep ** 0.8));
  const middle = Math.max(1, Math.round(inner * lod.keep));
  for (let i = 0; i < outer + middle; i++) {
    const a = a0 + i * 2.4 + (random() - 0.5) * 0.5;
    const out = i < outer;
    const r = out ? open * (0.7 + 0.3 * random()) : 0.12 * random();
    const from = [Math.cos(a) * across * 0.5 * r, -sink, Math.sin(a) * deep * 0.5 * r];
    const high = tall * (0.74 + 0.26 * random());
    const bend = high * lean * (out ? 0.6 + 0.5 * random() : 0.2);
    const spine = Array.from({ length: rows + 1 }, (_, k) => {
      const t = k / rows;
      return [from[0] + Math.cos(a) * bend * t ** 1.4, from[1] + (high + sink) * t, from[2] + Math.sin(a) * bend * t ** 1.4];
    });
    const w = across * wide * (0.85 + 0.3 * random()) * lod.grow ** 0.3;
    const half = i % 2 ? 0 : 0.5;
    // Two in three face out; the rest stand edge on, so it is as thick from every side.
    const face = i % 3 === 2 ? [-Math.sin(a), 0, Math.cos(a)] : [Math.cos(a), 0, Math.sin(a)];
    strip(blades, spine, () => w, { x0: half, y0: 0, x1: half + 0.5, y1: 1 }, face);
  }
  const count = Math.round(heads * lod.keep ** 0.6);
  for (let i = 0; i < count; i++) {
    const a = a0 + i * 2.4;
    const from = [Math.cos(a) * across * 0.1, -sink, Math.sin(a) * deep * 0.1];
    const top = [Math.cos(a) * across * (0.12 + 0.1 * random()), tall * (0.62 + 0.36 * random()), Math.sin(a) * deep * 0.2];
    const way = unit(add(top, from, -1));
    const long = tall * 0.1;
    strip(tails, [from, add(top, way, tall * 0.03)], () => tall * 0.007 * lod.grow ** 0.5, { x0: 0.2, y0: 0.55, x1: 0.8, y1: 0.98 }, [-Math.sin(a), 0, Math.cos(a)]);
    sweep(tails, [add(top, way, -long), top], () => tall * 0.011 * lod.grow ** 0.3, 3, { perMeter: 0.44 / long, v0: 0.02 });
  }
  return [
    { name: 'Blades', look: { color: picture, tint: [1, 1, 1, 1], cutoff: 0.35, rough }, mesh: blades },
    { name: 'Tails', look: { color: 'Gen_Cattail.png', tint: tail }, opaque: true, mesh: tails },
  ];
}

// Tall marsh grass in tufts at `spots` [east, north, how tall], with `heads` cattails among them.
export function marsh({ spots, strips, spread, sink, heads = 0 }, lod, random) {
  const out = [];
  const share = heads / spots.length;
  spots.forEach(([x, y, high], i) => {
    const one = reedClump({ across: spread * 2.4, tall: high, picture: 'Gen_Marsh_Grass.png', strips, cross: 2, lean: 0.24, wide: 0.52, open: 0.5, heads: Math.round(share * (i + 1)) - Math.round(share * i), sink, rough: GLOSS.grass }, lod, random);
    gather(out, one, gameAt(x, y, 0), 1);
  });
  return out;
}

// A bunch of buttercups: leafy stems bending out from one foot, open flowers at their tips and up them.
export function posy({ across, tall, stems = 4, flowers = 10, blades = 2 }, lod, random) {
  const green = newMesh();
  const blooms = newMesh();
  const count = Math.max(3, Math.round(stems * (0.4 + 0.6 * lod.keep)));
  const each = Math.max(1, Math.round((flowers * lod.keep) / count));
  const a0 = random() * TAU;
  for (let i = 0; i < count; i++) {
    const a = a0 + (i / count) * TAU + (random() - 0.5) * 0.5;
    const high = tall * (i ? 0.62 + 0.3 * random() : 0.93);
    const lean = (across / 2) * (i ? 0.45 + 0.35 * random() : 0.15);
    const foot = [Math.cos(a) * 0.02, -0.04, Math.sin(a) * 0.02];
    const top = [Math.cos(a) * lean, high, Math.sin(a) * lean];
    const wide = across * 0.62 * lod.grow ** 0.2;
    strip(green, [foot, top], () => wide, { x0: 0, y0: 0, x1: 0.5, y1: 1 }, i % 2 ? [Math.cos(a), 0, Math.sin(a)] : [-Math.sin(a), 0, Math.cos(a)]);
    for (let k = 0; k < each; k++) {
      const b = a + (random() - 0.5) * 2.4;
      const p = k ? add(add(foot, add(top, foot, -1), 0.92 - 0.24 * k), [Math.cos(b), 0, Math.sin(b)], across * 0.12) : top;
      facing(blooms, p, [Math.cos(b), 0.75, Math.sin(b)], across * 0.23 * lod.grow ** 0.35 * (0.85 + 0.25 * random()), random);
    }
  }
  if (lod.seg > 0.4) {
    for (let i = 0; i < blades; i++) {
      const a = a0 + 0.5 + (i / blades) * TAU;
      const long = across * 0.46;
      strip(green, [[0, 0.01, 0], [Math.cos(a) * long * 0.6, long * 0.42, Math.sin(a) * long * 0.6], [Math.cos(a) * long, long * 0.24, Math.sin(a) * long]], () => across * 0.24, { x0: 0.5, y0: 0, x1: 1, y1: 1 }, [0, 1, 0]);
    }
  }
  return [
    { name: 'Stems', look: { color: 'Gen_Posy.png', tint: [1, 1, 1, 1], cutoff: 0.35, rough: GLOSS.stem }, mesh: green },
    { name: 'Blooms', look: { color: 'Gen_Buttercup.png', tint: [1, 1, 1, 1], cutoff: 0.45, rough: GLOSS.wax }, mesh: blooms },
  ];
}

// One tall picture on a snaking line across the north, and the same through it over its upper part, so
// it has a side to every view.
export function standing({ across, tall, picture, sway = 0.13 }, lod) {
  const mesh = newMesh();
  const rows = lod.seg > 0.6 ? 3 : 2;
  const line = Array.from({ length: rows + 1 }, (_, k) => {
    const t = k / rows;
    return [across * sway * [0.4, -1, 1, -0.5][lod.seg > 0.6 ? k : [0, 2, 3][k]], tall * t, across * 0.06 * Math.sin(t * Math.PI)];
  });
  strip(mesh, line, () => across, WHOLE, [0, 0, 1]);
  const v = 1 - 1 / rows;
  strip(mesh, line.slice(1), () => across, { x0: 0, y0: 0, x1: 1, y1: v }, [1, 0, 0.2]);
  return [{ name: 'Stalk', look: { color: picture, tint: [1, 1, 1, 1], cutoff: 0.4, rough: GLOSS.stem }, mesh }];
}

// Petals about `out` at `at`: each `long` from the middle, `wide` across, lifting `cup` of its length.
function petalRing(mesh, at, out, { n, long, wide, cup, turn = 0, start = 0.1, bow = 0 }, rows, random, fold = 0) {
  const w = unit(out);
  const e = unit(cross(w, Math.abs(w[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0]));
  const f = cross(w, e);
  for (let i = 0; i < n; i++) {
    const a = ((i + turn) / n) * TAU + (random() - 0.5) * 0.16;
    const reach = long * (0.94 + 0.1 * random());
    const way = add([0, 1, 2].map((c) => e[c] * Math.cos(a)), f, Math.sin(a));
    const spine = Array.from({ length: rows + 1 }, (_, k) => {
      const t = start + (1 - start) * (k / rows);
      return add(add(at, way, reach * t), w, reach * (cup * t + bow * Math.sin(Math.PI * t)));
    });
    if (fold) ribbon(mesh, spine, () => wide, WHOLE, w, fold);
    else strip(mesh, spine, () => wide, WHOLE, w);
  }
}

// A low dome of `radius` facing `out`, its picture seen flat on.
function button(mesh, at, out, radius, rise, sides, rings) {
  const w = unit(out);
  const e = unit(cross(w, Math.abs(w[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0]));
  const f = cross(w, e);
  const base = mesh.position.length / 3;
  const put = (r, a) => {
    const d = add([0, 1, 2].map((c) => e[c] * Math.cos(a)), f, Math.sin(a));
    mesh.position.push(...add(add(at, d, radius * r), w, rise * Math.sqrt(Math.max(0, 1 - r * r))));
    mesh.normal.push(...unit(add(w, d, r * 0.9)));
    mesh.uv.push(0.5 + Math.cos(a) * r * 0.49, 0.5 + Math.sin(a) * r * 0.49);
  };
  put(0, 0);
  for (let k = 1; k <= rings; k++) for (let i = 0; i <= sides; i++) put(k / rings, (i / sides) * TAU);
  for (let i = 0; i < sides; i++) mesh.index.push(base, base + 1 + i, base + 2 + i);
  for (let k = 1; k < rings; k++) {
    for (let i = 0; i < sides; i++) {
      const p = base + 1 + (k - 1) * (sides + 1) + i;
      mesh.index.push(p, p + sides + 1, p + 1, p + 1, p + sides + 1, p + sides + 2);
    }
  }
}

// One great flower on a stalk, facing south: `rings` of petals about its disc, `leaves` up the stalk
// and a little mound at its foot.
export function bigFlower({ tall, head, petal: picture, disc, discTint = [1, 1, 1, 1], leaf, leafTint = [1, 1, 1, 1], leaves: all, stem, stemLook, mound, moundLook, rings }, lod, random) {
  const petals = newMesh();
  const middle = newMesh();
  const green = newMesh();
  const stalk = newMesh();
  const earth = newMesh();
  const near = lod.seg > 0.6;
  const at = gameAt(0, head[0], head[1]);
  const out = unit([0, 0.12, 1]);
  const path = [[0, -0.02, 0], [0.006, tall * 0.3, 0], [-0.008, tall * 0.62, 0.004], [0, head[1] - 0.05, at[2] * 0.42], add(at, out, -0.012)];
  sweep(stalk, near ? path : [path[0], path[2], path[4]], (t) => stem * (1.15 - 0.4 * t), lod.seg === 1 ? 7 : near ? 5 : 3, { wraps: 1, perMeter: 3 });
  rings.forEach((r, k) => {
    if (!near && k > 1) return;
    const n = lod.seg > 0.4 ? r.n : Math.ceil(r.n * 0.6);
    petalRing(petals, add(at, out, 0.004 * (k + 1)), out, { ...r, n, wide: r.wide * (r.n / n) }, lod.seg === 1 ? 2 : 1, random);
  });
  button(middle, add(at, out, 0.01), out, disc[0], disc[1], lod.seg === 1 ? 12 : near ? 8 : 5, lod.seg === 1 ? 3 : 1);
  for (const [foot, az, way, wide] of all) {
    const spine = leafSpine(foot, az, way, lod.seg === 1 ? 4 : 2);
    if (lod.seg === 1) ribbon(green, spine, () => wide, WHOLE, [0, 1, 0], 0.16);
    else strip(green, spine, () => wide, WHOLE, [0, 1, 0]);
  }
  if (mound) lathe(earth, [[mound, 0], [mound * 0.72, mound * 0.24], [0.002, mound * 0.34]], lod.seg === 1 ? 10 : 6, (a) => 1 + 0.08 * Math.sin(a * 3 + 1), (r, a, y) => [0.5 + Math.cos(a) * r * 3, 0.5 + Math.sin(a) * r * 3]);
  return [
    { name: 'Petals', look: { color: picture, tint: [1, 1, 1, 1], cutoff: 0.4, rough: GLOSS.satin }, mesh: petals },
    { name: 'Disc', look: { ...disc[2], tint: discTint }, opaque: true, mesh: middle },
    { name: 'Leaves', look: { color: leaf, normal: 'Gen_Blade_Normal.png', tint: leafTint, cutoff: 0.4, rough: GLOSS.broad }, mesh: green },
    { name: 'Stalk', look: stemLook, opaque: true, mesh: stalk },
    { name: 'Mound', look: moundLook ?? {}, opaque: true, mesh: earth },
  ].filter((p) => p.mesh.index.length);
}

// A bouquet standing to face south: open flowers [east, north, up, look] of `size` over broad leaves
// [east, north, up, degrees the leaf points round the face].
export function bouquet({ size, flowers, wrap }, lod, random) {
  const petals = {};
  const hearts = newMesh();
  const green = newMesh();
  const near = lod.seg > 0.6;
  for (const [x, y, z, colour] of flowers) {
    const at = gameAt(x, y, z);
    const out = unit([x * 0.9 + (random() - 0.5) * 0.2, 0.15 + (z - 0.15) * 0.7, 1]);
    petals[colour] ??= newMesh();
    petalRing(petals[colour], at, out, { n: 4, long: size / 2, wide: size * 0.31, cup: 0.05, bow: 0.22, turn: 0.5 * random(), start: 0.02 }, near ? 3 : 1, random, lod.seg === 1 ? 0.14 : 0);
    if (near) button(hearts, add(at, out, 0.008), out, size * 0.085, size * 0.09, 6, 1);
  }
  for (const [x, y, z, way, long, wide] of wrap) {
    const a = (way * Math.PI) / 180;
    const d = [Math.cos(a), Math.sin(a), 0];
    const from = add(gameAt(x, y, z), d, -long * 0.5);
    const rows = lod.seg === 1 ? 3 : near ? 2 : 1;
    const spine = Array.from({ length: rows + 1 }, (_, k) => add(add(from, d, (long * k) / rows), [0, 0, 1], -0.05 * Math.sin((k / rows) * Math.PI * 0.7)));
    if (near) ribbon(green, spine, () => wide, WHOLE, [0, 0, 1], 0.12);
    else strip(green, spine, () => wide, WHOLE, [0, 0, 1]);
  }
  return [
    ...Object.entries(petals).map(([colour, mesh]) => ({ name: colour, look: { color: `Gen_Petal_${colour}.png`, tint: [1, 1, 1, 1], cutoff: 0.4, rough: GLOSS.satin }, mesh })),
    { name: 'Hearts', look: generated('Gen_Stem.png', [0.86, 0.3, 0.05, 1], { rough: GLOSS.stem }), opaque: true, mesh: hearts },
    { name: 'Leaves', look: { color: 'Gen_Canna.png', normal: 'Gen_Blade_Normal.png', tint: [0.75, 0.9, 0.8, 1], cutoff: 0.4, rough: GLOSS.broad }, mesh: green },
  ].filter((p) => p.mesh.index.length);
}

// A ball on its own middle: a pod, squashed by `flat`.
function orb(mesh, at, radius, sides, rows, flat = 1) {
  const base = mesh.position.length;
  lathe(mesh, Array.from({ length: rows + 1 }, (_, k) => {
    const a = -Math.PI / 2 + (k / rows) * Math.PI;
    return [Math.max(0.002, Math.cos(a) * radius), Math.sin(a) * radius * flat];
  }), sides, () => 1, (_, a, y) => [(a / TAU) * 2, y / radius]);
  for (let i = base; i < mesh.position.length; i += 3) for (const c of [0, 1, 2]) mesh.position[i + c] += at[c];
}

// A bent trunk under one webbed parasol: `ribs` run from its top to their ends, a skin sagging between
// each two and scalloped at its hem, and a warty pod hangs from every end.
export function parasolTree({ trunk, girth, ribs, pod = 0.27, bark, skin }, lod, random) {
  const stem = newMesh();
  const web = newMesh();
  const bones = newMesh();
  const pods = newMesh();
  const near = lod.seg > 0.6;
  const line = trunk.map(([x, y, z]) => gameAt(x, y, z));
  const top = line[line.length - 1];
  // The trunk's bends, rounded: points between each two along a smooth line.
  const smooth = [];
  const steps = lod.seg === 1 ? 2 : 1;
  for (let k = 0; k + 1 < line.length; k++) {
    const [a, b, c, d] = [line[Math.max(k - 1, 0)], line[k], line[k + 1], line[Math.min(k + 2, line.length - 1)]];
    for (let j = 0; j < steps; j++) {
      const t = j / steps;
      smooth.push([0, 1, 2].map((i) => 0.5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t * t + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t ** 3)));
    }
  }
  smooth.push(top);
  sweep(stem, smooth, (t) => mix(girth[1], girth[2], t) + (girth[0] - girth[1]) * (1 - t) ** 9, lod.seg === 1 ? 7 : near ? 6 : 4, { wraps: 2, perMeter: 0.5, rib: 0.07, ribs: 4 });
  const ends = ribs.map(([x, y, z]) => gameAt(x, y, z)).sort((a, b) => Math.atan2(a[2] - top[2], a[0] - top[0]) - Math.atan2(b[2] - top[2], b[0] - top[0]));
  const rows = lod.seg === 1 ? 5 : near ? 3 : 2;
  const cols = lod.seg === 1 ? 4 : 2;
  const along = (end, t) => add([0, 1, 2].map((i) => mix(top[i], end[i], t)), [0, 1, 0], 0.3 * Math.sin(Math.PI * t));
  ends.forEach((end, i) => {
    const next = ends[(i + 1) % ends.length];
    const base = web.position.length / 3;
    const at = (s, t) => {
      const u = t * (1 - 0.26 * Math.sin(Math.PI * s) * t);
      const p = [0, 1, 2].map((c) => mix(along(end, u)[c], along(next, u)[c], s));
      return add(p, [0, 1, 0], -0.16 * Math.sin(Math.PI * s) * u);
    };
    for (let k = 0; k <= rows; k++) {
      for (let j = 0; j <= cols; j++) {
        const [s, t] = [j / cols, 0.03 + (0.97 * k) / rows];
        const n = unit(cross(add(at(s, t + 0.02), at(s, t - 0.02), -1), add(at(s + 0.02, t), at(s - 0.02, t), -1)));
        web.position.push(...at(s, t));
        web.normal.push(...(n[1] < 0 ? n.map((c) => -c) : n));
        web.uv.push(s, t);
      }
    }
    for (let k = 0; k < rows; k++) {
      for (let j = 0; j < cols; j++) {
        const p = base + k * (cols + 1) + j;
        web.index.push(p, p + 1, p + cols + 1, p + 1, p + cols + 2, p + cols + 1);
      }
    }
    if (lod.seg > 0.4) {
      const n = near ? 4 : 2;
      sweep(bones, Array.from({ length: n + 1 }, (_, k) => along(end, k / n)), (t) => girth[2] * (0.75 - 0.4 * t), 3, { wraps: 1, perMeter: 0.6 });
    }
    orb(pods, add(end, [0, 1, 0], -pod * 0.45), pod * (0.92 + 0.16 * random()), lod.seg === 1 ? 6 : 4, near ? 3 : 2, 0.85);
  });
  return [
    { name: 'Trunk', look: generated('Gen_Wart_Bark.png', bark, { rough: 0.85 }), opaque: true, mesh: stem },
    { name: 'Skin', look: { color: 'Gen_Parasol.png', tint: skin, cutoff: 0.1, rough: GLOSS.satin }, mesh: web },
    { name: 'Ribs', look: generated('Gen_Stem.png', [0.42, 0.24, 0.3, 1], { rough: GLOSS.stem }), opaque: true, mesh: bones },
    { name: 'Pods', look: generated('Gen_Warty.png', [1, 1, 1, 1], { rough: GLOSS.broad }), opaque: true, mesh: pods },
  ];
}

// The plant that watches: a scaly bulb with an open eye, and four jointed arms ending in small jaws.
export function watcher({ reach, tall, at = [0, 0, 0] }, lod, random) {
  const skin = newMesh();
  const eye = newMesh();
  const jaws = newMesh();
  const near = lod.seg > 0.6;
  const R = reach * 0.3;
  const base = skin.position.length;
  lathe(skin, [[R * 0.8, 0.002], [R, tall * 0.28], [R * 0.72, tall * 0.62], [0.002, tall * 0.72]], lod.seg === 1 ? 10 : 6, () => 1, (r, a, y) => [(a / TAU) * 3, y * 8]);
  button(eye, [0, tall * 0.7 + 0.003, 0.004], [0, 1, 0.12], R * 0.62, tall * 0.14, lod.seg === 1 ? 10 : 6, 1);
  for (let i = 0; i < 4; i++) {
    const a = Math.PI / 4 + (i / 4) * TAU + (random() - 0.5) * 0.12;
    const d = [Math.cos(a), 0, Math.sin(a)];
    const p = (r, y) => [d[0] * r, y, d[2] * r];
    const arm = [p(R * 0.7, tall * 0.4), p(reach * 0.42, tall * 0.98), p(reach * 0.62, tall * 0.92), p(reach * 0.86, tall * 0.2)];
    sweep(skin, near ? arm : [arm[0], arm[1], arm[3]], (t) => reach * (0.05 - 0.018 * t), lod.seg === 1 ? 5 : 3, { wraps: 1, perMeter: 8 });
    if (lod.seg > 0.4) {
      for (const s of [-1, 0, 1]) strip(jaws, [p(reach * 0.8, tall * 0.24), add(p(reach, 0.012), [-d[2], 0, d[0]], s * reach * 0.13)], (t) => reach * 0.14 * (1 - 0.85 * t), WHOLE, [0, 1, 0]);
    }
  }
  return gather([], [
    { name: 'Skin', look: generated('Gen_Scale.png', [1, 1, 1, 1], { rough: 0.48 }), opaque: true, mesh: skin },
    { name: 'Eye', look: { color: 'Gen_Eye.png', tint: [1, 1, 1, 1], rough: 0.14 }, opaque: true, mesh: eye },
    { name: 'Jaws', look: generated('Gen_Stem.png', [0.46, 0.14, 0.1, 1], { rough: 0.48 }), opaque: true, mesh: jaws },
  ], gameAt(...at), 1);
}

// A flower lying on the floor, its picture dished a little.
export function fallen({ across, tall, picture }) {
  const mesh = newMesh();
  const R = across / 2;
  for (const [x, y, z] of [[0, tall, 0], [-R, 0.004, R], [R, 0.004, R], [R, 0.004, -R], [-R, 0.004, -R]]) {
    mesh.position.push(x, y, z);
    mesh.normal.push(...unit([x * 0.6, R, z * 0.6]));
    mesh.uv.push(0.5 + x / across, 0.5 + z / across);
  }
  mesh.index.push(0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 1);
  return [{ name: 'Flower', look: { color: picture, tint: [1, 1, 1, 1], cutoff: 0.4, rough: GLOSS.satin }, mesh }];
}

// Their pictures.

// A fern leaf, its bare stalk at the bottom: toothed leaflets either side of the rib, longest low down,
// each lobed, paler at its tips.
const FERN_FOOT = 0.13;
const FERN_LEAFLETS = (() => {
  const random = seeded(409);
  const pairs = 21;
  return [0, 1].map(() => Array.from({ length: pairs }, (_, i) => ({ t: (i + 0.15 + 0.12 * random()) / pairs, tilt: 0.24 + 0.4 * (i / pairs) + 0.08 * (random() - 0.5), k: 0.92 + 0.1 * random(), shade: 0.82 + 0.34 * random() })));
})();
// Where a point of the frond lies: on its rib, or on a leaflet `l`, `along` it and `off` its middle.
function fernAt(u, v) {
  const up = 1 - v;
  const t0 = (up - FERN_FOOT) / (1 - FERN_FOOT);
  const x = u - 0.5;
  const out = Math.abs(x);
  const rib = 0.011 * (1 - 0.75 * Math.max(0, t0));
  if (out < rib && up < 0.985) return { t0, rib: x / rib };
  if (t0 <= -0.03) return null;
  for (const l of FERN_LEAFLETS[x < 0 ? 0 : 1]) {
    // Each leaflet runs out and up, bowed a little toward the tip.
    const long = (0.485 * Math.min(1, 0.55 + 3.2 * l.t) * (1 - l.t) ** 0.82 + 0.012) * l.k;
    const along = out / long;
    if (along > 1) continue;
    const middle = l.t + Math.tan(l.tilt) * out * 0.75 + 0.05 * out * along;
    const off = (t0 - middle) * (1 - FERN_FOOT) * 1.5;
    const tooth = 0.62 + 0.38 * Math.abs(Math.sin(along * Math.PI * long * 23 + (off > 0 ? 0.6 : 0)));
    const half = (0.037 * (1 - l.t * 0.42)) * (1 - along ** 1.8) ** 0.75 * tooth;
    if (Math.abs(off) <= half) return { t0, l, along, off, half, tooth };
  }
  return null;
}
PICTURES['Gen_Fern.png'] = () => {
  const noise = noiseOf(401);
  return png((u, v) => {
    const p = fernAt(u, v);
    if (!p) return [0.32, 0.45, 0.16, 0];
    if (!p.l) {
      const g = 0.75 + 0.4 * (1 - Math.abs(p.rib));
      return p.t0 < 0 ? [0.3 * g, 0.27 * g, 0.12 * g, 1] : [0.36 * g, 0.4 * g, 0.16 * g, 1];
    }
    const k = p.l.shade * (Math.abs(p.off) < 0.0028 ? 1.3 : 1) * (0.72 + 0.28 * p.tooth) * (p.off > 0 ? 1.08 : 0.9) * (0.84 + 0.32 * noise(u * 2, v * 3));
    const c = mixed([0.2, 0.33, 0.12], [0.45, 0.55, 0.2], Math.min(1, p.along * 0.5 + (Math.abs(p.off) / p.half) * 0.36));
    return [c[0] * k, c[1] * k, c[2] * k, 1];
  }, 0.35, 512, 768);
};
const facet = (x, y) => unit([x, y, 1]).map((c) => c * 0.5 + 0.5).concat(1);
// The rib round, each leaflet rolled down from its middle.
PICTURES['Gen_Fern_Normal.png'] = () => png((u, v) => {
  const p = fernAt(u, v);
  if (!p) return facet(0, 0);
  if (!p.l) return facet(p.rib * 0.8, 0);
  const roll = (p.off / p.half) * 0.55;
  return facet(roll * Math.sin(p.l.tilt) * (u < 0.5 ? 1 : -1), roll * Math.cos(p.l.tilt));
}, 0, 256, 384);
// A broad leaf's relief: its middle rib sunk, side veins slanting from it, the blade puffed between.
PICTURES['Gen_Blade_Normal.png'] = () => {
  const rise = (u, v) => {
    const off = Math.abs(u - 0.5);
    return 0.0042 * Math.cos(((1 - v) * 2.2 - off * 2.6) * TAU * 7) - 0.03 * Math.exp(-((off / 0.02) ** 2)) - 0.25 * off * off;
  };
  const e = 1 / 512;
  return png((u, v) => facet(-(rise(u + e, v) - rise(u - e, v)) * 128, (rise(u, v + e) - rise(u, v - e)) * 128), 0, 256, 256);
};

// A broad leaf, foot at the bottom: glossy, a pale midrib and veins sweeping up from it.
PICTURES['Gen_Canna.png'] = () => {
  const noise = noiseOf(419);
  return png((u, v) => {
    const up = 1 - v;
    const off = u - 0.5;
    const half = 0.47 * Math.sin(Math.PI * Math.min(1, 0.012 + 0.988 * up ** 0.85)) ** 0.7 * (up > 0.72 ? 1 - ((up - 0.72) / 0.28) ** 2 * 0.35 : 1);
    const d = Math.abs(off) / Math.max(half, 1e-4);
    if (d > 1) return [0.05, 0.24, 0.12, 0];
    const vein = 0.5 + 0.5 * Math.cos((up * 2.2 - Math.abs(off) * 2.6) * TAU * 7);
    const gloss = Math.exp(-(((d - 0.45) / 0.3) ** 2)) * (off < 0 ? 0.55 : 0.32);
    const g = (0.72 + 0.16 * vein + gloss) * (0.82 + 0.36 * noise(u * 1.5, v * 3)) * (d > 0.94 ? 0.7 : 1);
    if (Math.abs(off) < 0.018 * (1.2 - up)) return [0.2 * g, 0.52 * g, 0.26 * g, 1];
    return [0.07 * g, 0.42 * g, 0.18 * g, 1];
  }, 0.25);
};

// A long leaf barred light and dark green, its rim gold.
PICTURES['Gen_Banded.png'] = () => {
  const noise = noiseOf(421);
  return png((u, v) => {
    const up = 1 - v;
    const off = Math.abs(u - 0.5);
    const half = 0.48 * Math.sin(Math.PI * Math.min(1, 0.05 + 0.95 * up)) ** 0.75;
    if (off > half) return [0.4, 0.4, 0.16, 0];
    const rim = half - off;
    if (rim < 0.022) return [0.62, 0.55, 0.24, 1];
    if (off < 0.012) return [0.46, 0.56, 0.24, 1];
    const wave = Math.sin((up * 5.2 - off * 1.5 + 0.35 * noise(u * 1.5, v * 2)) * TAU);
    const band = Math.max(0, Math.min(1, 0.5 + 1.5 * wave));
    const g = (0.84 + 0.1 * Math.cos(off * 190)) * (0.8 + 0.4 * noise(u * 2, v * 4));
    const c = mixed([0.05, 0.16, 0.06], [0.3, 0.44, 0.13], band);
    return [c[0] * g, c[1] * g, c[2] * g, 1];
  }, 0.35, 256, 512);
};

// A lily pad from above, its notch at the bottom: veins forking out from the notch's head to the rim.
const PAD = 512;
const padVeins = (() => {
  const random = seeded(431);
  const lines = [];
  for (let i = 0; i < 17; i++) {
    const a = Math.PI / 2 + 0.34 + (i / 16) * (TAU - 0.68);
    const bow = (random() - 0.5) * 0.24;
    lines.push({ a, from: 0.03, to: 0.95, bow, w: 0.016 });
    for (const s of [-1, 1]) {
      const at = 0.42 + 0.2 * random();
      lines.push({ a: a + s * 0.02, from: at, to: 0.97, bow: bow + s * 0.36, w: 0.009, at });
    }
  }
  return lines;
})();
// How near the point is to a vein, 0 to 1, and how far out it lies.
function padAt(u, v) {
  const [x, y] = [((u - 0.5) * 2) / PAD_SHARE, ((v - 0.5) * 2) / PAD_SHARE];
  const r = Math.hypot(x, y);
  const a = Math.atan2(y, x);
  let vein = 0;
  for (const l of padVeins) {
    if (r < l.from || r > l.to) continue;
    const t = l.at ? (r - l.at) / (1 - l.at) : r;
    let d = a - (l.a + l.bow * t * t * (l.at ? 0.55 : 1));
    d -= Math.round(d / TAU) * TAU;
    vein = Math.max(vein, 1 - Math.abs(d * r) / (l.w * (1.25 - 0.75 * r)));
  }
  return { r, a, x, y, vein: Math.max(0, vein) };
}
const padEdge = (a) => 0.962 + 0.012 * Math.sin(a * 9 + 1) + 0.008 * Math.sin(a * 23);
PICTURES['Gen_LilyPad.png'] = () => {
  const noise = noiseOf(433);
  return png((u, v) => {
    const p = padAt(u, v);
    // The notch opens from just south of the middle to the rim.
    const notch = p.y > 0.04 && Math.abs(p.x + 0.02 * Math.sin(p.y * 5)) < 0.3 * (p.y - 0.04) ** 1.15 + 0.004;
    if (p.r > padEdge(p.a) || notch) return [0.16, 0.34, 0.12, 0];
    const patch = noise(u * 1.5, v * 1.5);
    const c = mixed([0.5, 0.55, 0.3], [0.16, 0.56, 0.16], Math.min(1, p.r * 1.1 + (patch - 0.5) * 0.9));
    // Dark along a vein, pale where the leaf rises beside it.
    const pale = mixed(c, [0.76, 0.8, 0.52], Math.max(0, padAt(u + 0.012, v + 0.012).vein ** 0.6 - p.vein) * 0.75);
    const lit = mixed(pale, [0.07, 0.17, 0.05], p.vein ** 0.6 * 0.95);
    const rim = p.r > padEdge(p.a) - 0.045 ? 0.45 : 1;
    const g = rim * (0.68 + 0.6 * noise(u * 4, v * 4));
    return [lit[0] * g, lit[1] * g, lit[2] * g, 1];
  }, 0.3, PAD, PAD);
};
// Ground ivy: small three-lobed leaves lying over each other, dark between them, repeating.
const IVY = (() => {
  const random = seeded(541);
  return Array.from({ length: 420 }, (_, i) => ({ x: random(), y: random(), a: random() * TAU, size: 0.036 + 0.02 * random(), shade: (0.45 + 0.6 * (i / 420)) * (0.8 + 0.4 * random()), warm: random(), tip: [random() - 0.5, random() - 0.5] }));
})();
// The topmost leaf at a point, `a` round it and `r` out of its `reach`.
function ivyAt(u, v) {
  for (let i = IVY.length - 1; i >= 0; i--) {
    const l = IVY[i];
    const [dx, dy] = [u - l.x, v - l.y].map((d) => d - Math.round(d));
    const r = Math.hypot(dx, dy);
    if (r > l.size) continue;
    const a = Math.atan2(dy, dx) - l.a;
    const reach = l.size * (0.56 + 0.3 * Math.cos(3 * a) + 0.14 * Math.cos(a));
    if (r <= reach) return { l, a, r, reach, dx, dy };
  }
  return null;
}
PICTURES['Gen_Ivy.png'] = () => png((u, v) => {
  const p = ivyAt(u, v);
  if (!p) return [0.035, 0.08, 0.05, 1];
  const g = p.l.shade * (Math.abs(Math.sin(1.5 * p.a)) * p.r < 0.0022 ? 1.35 : 0.8 + 0.35 * (p.r / p.reach));
  const c = mixed([0.13, 0.42, 0.24], [0.26, 0.52, 0.2], p.l.warm);
  return [c[0] * g, c[1] * g, c[2] * g, 1];
}, 0.3, 512, 512);
// Each leaf tipped its own way and rounded down to its rim.
PICTURES['Gen_Ivy_Normal.png'] = () => png((u, v) => {
  const p = ivyAt(u, v);
  return p ? facet(p.l.tip[0] * 0.7 + (p.dx / p.l.size) * 0.5, -p.l.tip[1] * 0.7 - (p.dy / p.l.size) * 0.5) : facet(0, 0);
}, 0, 256, 256);
PICTURES['Gen_LilyPad_Normal.png'] = () => {
  // Veins sunk, the leaf puffed between them and rippled, so the sun breaks up on it.
  const noise = noiseOf(557);
  const rise = (u, v) => 0.9 * noise(u * 2, v * 2) + 0.5 * noise(u * 5, v * 5) - padAt(u, v).vein ** 0.6;
  const e = 1.5 / 256;
  return png((u, v) => {
    const n = unit([-(rise(u + e, v) - rise(u - e, v)) * 0.9, (rise(u, v + e) - rise(u, v - e)) * 0.9, 1]);
    return [n[0] * 0.5 + 0.5, n[1] * 0.5 + 0.5, n[2] * 0.5 + 0.5, 1];
  }, 0, 256, 256);
};

// A smooth pointed petal, finely veined foot to tip, `rim` at its edge.
function silk(foot, body, rim, seed, slim = 1) {
  const noise = noiseOf(seed);
  return () => png((u, v) => {
    const up = 1 - v;
    const half = 0.48 * slim * Math.sin(Math.PI * Math.min(1, 0.16 + 0.84 * up ** 1.05)) ** 0.85;
    const d = Math.abs(u - 0.5) / Math.max(half, 1e-4);
    if (d > 1) return [...rim, 0];
    const vein = 0.93 + 0.07 * Math.cos(((u - 0.5) / (0.35 + 0.65 * half * 2)) * TAU * 11 + noise(u, v) * 2);
    const c = mixed(mixed(foot, body, Math.min(1, up * 1.9) ** 0.8), rim, Math.max(0, (d - 0.72) / 0.28) ** 2 * 0.8);
    const g = vein * (0.92 + 0.16 * noise(u * 2, v * 2)) * (d < 0.05 ? 0.9 : 1);
    return [c[0] * g, c[1] * g, c[2] * g, 1];
  }, 0.12, 256, 256);
}
PICTURES['Gen_Petal_Ivory.png'] = silk([0.78, 0.76, 0.5], [0.95, 0.94, 0.88], [0.86, 0.85, 0.78], 439);
PICTURES['Gen_Petal_Lilac.png'] = silk([0.52, 0.4, 0.72], [0.8, 0.7, 0.92], [0.72, 0.36, 0.62], 443);
PICTURES['Gen_Petal_Sun.png'] = silk([0.66, 0.2, 0.02], [0.96, 0.52, 0.03], [0.88, 0.36, 0.02], 449, 0.9);
PICTURES['Gen_Petal_Frost.png'] = silk([0.04, 0.24, 0.72], [0.36, 0.8, 0.96], [0.9, 1, 1], 457);
PICTURES['Gen_Petal_Fuchsia.png'] = freckled([0.5, 0.03, 0.2], [0.94, 0.12, 0.42], [0.72, 0.06, 0.36], [0.98, 0.84, 0.3], 461);

// Stamens side by side, gold below and `purple` at their tips where the look's tint leaves them so.
PICTURES['Gen_Stamens.png'] = () => {
  const noise = noiseOf(463);
  return png((u, v) => {
    const k = Math.floor(u * 14);
    const s = Math.abs((u * 14) % 1 - 0.5) * 2;
    const g = (1.1 - 0.75 * s ** 2) * (0.8 + 0.4 * noise(k / 14, 0.3)) * (v > 0.85 ? 0.7 : 1);
    return [g, g * (0.86 + 0.1 * v), g * (0.62 + 0.3 * (1 - v)), 1];
  }, 0.3, 128, 128);
};
PICTURES['Gen_Stamens_Royal.png'] = () => {
  const noise = noiseOf(467);
  return png((u, v) => {
    const k = Math.floor(u * 14);
    const s = Math.abs((u * 14) % 1 - 0.5) * 2;
    const c = mixed([0.42, 0.16, 0.72], [0.98, 0.62, 0.06], Math.max(0, Math.min(1, (v - 0.28 - 0.2 * noise(k / 14, 0.1)) * 6)));
    const g = 1.12 - 0.7 * s ** 2;
    return [c[0] * g, c[1] * g, c[2] * g, 1];
  }, 0.3, 128, 128);
};

// A sunflower's face: florets on a spiral, green and gold at its middle, dark round it.
PICTURES['Gen_SunDisc.png'] = () => {
  const seeds = Array.from({ length: 420 }, (_, i) => {
    const r = 0.49 * Math.sqrt((i + 0.5) / 420);
    return [0.5 + r * Math.cos(i * 2.39996), 0.5 + r * Math.sin(i * 2.39996), r];
  });
  return png((u, v) => {
    let near = 1;
    for (const [x, y] of seeds) near = Math.min(near, Math.hypot(u - x, v - y));
    const r = Math.hypot(u - 0.5, v - 0.5) * 2;
    const dot = Math.max(0, 1 - near / 0.0165);
    const c = r < 0.42 ? mixed([0.78, 0.68, 0.2], [0.86, 0.46, 0.07], r / 0.42) : mixed([0.56, 0.26, 0.04], [0.98, 0.56, 0.08], Math.max(0, (r - 0.55) / 0.45));
    const g = 0.55 + 0.75 * dot ** 0.7;
    return [c[0] * g, c[1] * g, c[2] * g, 1];
  }, 0.25, 256, 256);
};
// The frost flower's: the same spiral in blues.
PICTURES['Gen_FrostDisc.png'] = () => {
  const seeds = Array.from({ length: 160 }, (_, i) => {
    const r = 0.49 * Math.sqrt((i + 0.5) / 160);
    return [0.5 + r * Math.cos(i * 2.39996), 0.5 + r * Math.sin(i * 2.39996)];
  });
  return png((u, v) => {
    let near = 1;
    for (const [x, y] of seeds) near = Math.min(near, Math.hypot(u - x, v - y));
    const g = Math.max(0, 1 - near / 0.028) ** 0.7;
    const c = mixed([0.12, 0.2, 0.62], [0.82, 0.94, 1], g);
    return [c[0], c[1], c[2], 1];
  }, 0.2, 128, 128);
};
// A frosted feather of a leaf: barbs of pale ice off a white rib.
PICTURES['Gen_Frostleaf.png'] = () => {
  const noise = noiseOf(479);
  return png((u, v) => {
    const up = 1 - v;
    const off = Math.abs(u - 0.5);
    const barb = (up - off * 0.9) * 15;
    const saw = 0.72 + 0.28 * Math.abs(((barb % 1) + 1) % 1 - 0.35);
    const half = 0.47 * Math.sin(Math.PI * Math.min(1, 0.1 + 0.9 * up ** 0.9)) ** 0.7 * saw;
    if (off > half) return [0.4, 0.72, 0.95, 0];
    if (off < 0.02 * (1.1 - up)) return [0.92, 0.98, 1, 1];
    const line = 0.5 + 0.5 * Math.cos(barb * TAU);
    const c = mixed([0.1, 0.45, 0.9], [0.78, 1, 1], line * 0.75 + 0.35 * noise(u * 3, v * 3));
    return [c[0], c[1], c[2], 1];
  }, 0.2, 256, 256);
};

PICTURES['Gen_Buttercup.png'] = bloom([0.86, 0.72, 0.02], [1, 1, 0.16], [0.78, 0.66, 0.06], 487);
// Buttercup greens: a branching leafy stem on the left half, one notched leaf on the right.
PICTURES['Gen_Posy.png'] = () => {
  const noise = noiseOf(491);
  const random = seeded(499);
  const twigs = [[0.25, 1, 0.25, 0.02], [0.25, 0.62, 0.09, 0.2], [0.25, 0.48, 0.41, 0.1], [0.25, 0.76, 0.42, 0.42]];
  const blades = Array.from({ length: 9 }, (_, i) => ({ x: 0.25, y: 0.97 - 0.075 * i - 0.02 * random(), a: (i % 2 ? 1 : -1) * (0.7 + 0.35 * random()), long: 0.3 - 0.016 * i, w: 0.036, shade: 0.8 + 0.35 * random() }));
  return png((u, v) => {
    if (u >= 0.5) {
      const [x, up] = [(u - 0.75) * 4, 1 - v];
      const half = 0.94 * Math.sin(Math.PI * Math.min(1, 0.05 + 0.95 * up)) ** 0.8 * (0.8 + 0.2 * Math.abs(Math.sin(up * 22)));
      const d = Math.abs(x) / Math.max(half, 1e-4);
      if (d > 1) return [0.18, 0.42, 0.08, 0];
      const g = (d < 0.07 ? 1.35 : 1) * (0.86 + 0.14 * Math.cos((up * 3 - Math.abs(x) * 0.6) * TAU * 3)) * (0.8 + 0.4 * noise(u * 2, v * 2));
      return [0.2 * g, 0.44 * g, 0.09 * g, 1];
    }
    for (const b of blades) {
      const [dx, dy] = [(u - b.x) * 1, (b.y - v) * 1.6];
      const t = (dx * Math.sin(b.a) + dy * Math.cos(b.a)) / b.long;
      const off = (dx * Math.cos(b.a) - dy * Math.sin(b.a)) / b.w;
      if (t > 0 && t < 1 && Math.abs(off) < Math.sin(Math.PI * t ** 0.75) ** 0.8) {
        const k = b.shade * (Math.abs(off) < 0.14 ? 1.35 : 1) * (off > 0 ? 1.08 : 0.88);
        return [0.2 * k, 0.43 * k, 0.09 * k, 1];
      }
    }
    for (const [x0, y0, x1, y1] of twigs) {
      const t = (y0 - v) / (y0 - y1);
      if (t < 0 || t > 1) continue;
      const cx = mix(x0, x1, Math.sin(t * Math.PI * 0.5));
      if (Math.abs(u - cx) < 0.013 - 0.004 * t) return [0.26, 0.45, 0.12, 1];
    }
    return [0.2, 0.42, 0.09, 0];
  }, 0.3, 256, 512);
};

// Fine crooked stems side by side, in two halves a strip draws one of: `thin` ones each forking and
// some bent over, over a tangle at the foot.
function thicket({ seed, foot, body, tip, stems = 13, tangle = 26, thin = 0.0065, heads }) {
  const [W, H] = [256, 512];
  const random = seeded(seed);
  const cell = new Float32Array(W * H * 2).fill(-1);
  const draw = (pts, w, shade, z) => {
    for (let k = 0; k + 1 < pts.length; k++) {
      const [a, b] = [pts[k], pts[k + 1]];
      const n = Math.ceil(Math.hypot((b[0] - a[0]) * W, (b[1] - a[1]) * H) * 2);
      for (let j = 0; j <= n; j++) {
        const [x, y] = [mix(a[0], b[0], j / n) * W, mix(a[1], b[1], j / n) * H];
        const r = w * W * (1 - 0.6 * ((k + j / n) / (pts.length - 1)));
        for (let q = Math.floor(x - r); q <= Math.ceil(x + r); q++) {
          const d = (q + 0.5 - x) / Math.max(r, 0.5);
          const [px, py] = [q, Math.floor(y)];
          if (Math.abs(d) > 1 || px < 0 || px >= W || py < 0 || py >= H) continue;
          const i = (py * W + px) * 2;
          if (z < cell[i + 1]) continue;
          cell[i] = shade * (1.12 - 0.5 * Math.abs(d + 0.35));
          cell[i + 1] = z;
        }
      }
    }
  };
  for (const h of [0, 0.5]) {
    const keep = (x) => Math.max(h + 0.012, Math.min(h + 0.488, x));
    for (let i = 0; i < stems + tangle; i++) {
      const low = i >= stems;
      const top = low ? 0.06 + 0.36 * random() ** 1.4 : 0.6 + 0.38 * random() ** 0.8;
      let x = h + 0.06 + 0.38 * random();
      const lean = (random() - 0.5) * (low ? 0.5 : 0.2);
      const pts = [];
      const n = low ? 4 : 7;
      const over = !low && random() < 0.3;
      for (let k = 0; k <= n; k++) {
        const t = k / n;
        const drop = over && t > 0.75 ? (t - 0.75) * 1.1 : 0;
        pts.push([keep(x + lean * t + (over && t > 0.75 ? Math.sign(lean) * (t - 0.75) * 0.4 : 0) + (random() - 0.5) * 0.022), 1 - top * t + drop * top]);
      }
      const shade = 0.6 + 0.6 * random();
      draw(pts, thin * (low ? 0.8 : 1), shade * (low ? 0.75 : 1), i % 7);
      const forks = low ? 1 : 3;
      for (let f = 0; f < forks; f++) {
        const from = pts[1 + Math.floor(random() * (n - 2))];
        const way = random() < 0.5 ? -1 : 1;
        const long = low ? 0.08 : 0.07 + 0.1 * random();
        draw([from, [keep(from[0] + way * long * 0.55), from[1] - long * 0.5], [keep(from[0] + way * long * 0.8), from[1] - long * 1.15]], thin * 0.7, shade * 0.9, i % 7);
      }
      if (heads && !low && random() < heads) draw([[pts[n][0], pts[n][1] + 0.05], pts[n]], thin * 2.1, shade * 1.25, 8);
    }
  }
  return () => png((u, v) => {
    const i = (Math.floor(v * H) * W + Math.floor(u * W)) * 2;
    const up = 1 - v;
    const c = up < 0.3 ? mixed(foot, body, up / 0.3) : mixed(body, tip, (up - 0.3) / 0.7);
    const g = Math.max(0, cell[i]);
    return cell[i + 1] < 0 ? [c[0] * 0.8, c[1] * 0.8, c[2] * 0.8, 0] : [c[0] * g, c[1] * g, c[2] * g, 1];
  }, 0.25, W, H);
}
PICTURES['Gen_Red_Reeds.png'] = thicket({ seed: 503, foot: [0.24, 0.05, 0.05], body: [0.62, 0.13, 0.13], tip: [0.84, 0.3, 0.27], stems: 9, tangle: 44, thin: 0.009, heads: 0.35 });
PICTURES['Gen_Brown_Reeds.png'] = thicket({ seed: 509, foot: [0.22, 0.13, 0.08], body: [0.42, 0.26, 0.16], tip: [0.62, 0.42, 0.29], stems: 4, tangle: 12, thin: 0.011 });
PICTURES['Gen_Brush.png'] = thicket({ seed: 521, foot: [0.16, 0.09, 0.06], body: [0.36, 0.21, 0.15], tip: [0.5, 0.32, 0.24], stems: 34, tangle: 60, thin: 0.0085 });
PICTURES['Gen_Marsh_Grass.png'] = bladeStrips([0.12, 0.24, 0.06], [0.3, 0.56, 0.16], [0.5, 0.66, 0.26], { seed: 523, per: 9, bent: 0.3, wide: 0.034 });

// A climbing fern's leaf: toothed leaflets in pairs off a red-brown stem.
PICTURES['Gen_Climber.png'] = () => {
  const noise = noiseOf(541);
  const random = seeded(547);
  const all = [];
  for (let i = 0; i < 9; i++) {
    for (const s of [-1, 1]) all.push({ x: 0.5, y: 0.95 - 0.093 * i - 0.02 * random(), a: s * (1.12 - 0.05 * i + 0.16 * (random() - 0.5)), long: (0.47 - 0.026 * i) * (0.92 + 0.12 * random()), w: 0.074, shade: 0.78 + 0.4 * random() });
  }
  all.push({ x: 0.5, y: 0.2, a: 0, long: 0.27, w: 0.08, shade: 1.1 });
  return png((u, v) => {
    for (let i = all.length - 1; i >= 0; i--) {
      const l = all[i];
      const [dx, dy] = [u - l.x, (l.y - v) * 1.6];
      const t = (dx * Math.sin(l.a) + dy * Math.cos(l.a)) / l.long;
      if (t < 0.02 || t > 1) continue;
      const off = (dx * Math.cos(l.a) - dy * Math.sin(l.a)) / l.w;
      const tooth = 0.6 + 0.4 * Math.abs((((t * 6 + 0.1) % 1) + 1) % 1);
      if (Math.abs(off) > Math.sin(Math.PI * t ** 0.62) ** 0.7 * tooth) continue;
      const rib = Math.abs(off) < 0.07;
      const g = l.shade * (off > 0 ? 1.1 : 0.82) * (0.86 + 0.14 * Math.cos((t * 6 - Math.abs(off)) * TAU)) * (0.84 + 0.32 * noise(u * 2, v * 2));
      return rib ? [0.3 * g, 0.64 * g, 0.44 * g, 1] : [0.07 * g, 0.46 * g, 0.29 * g, 1];
    }
    if (Math.abs(u - 0.5) < 0.012 && v > 0.12) return [0.34, 0.22, 0.13, 1];
    return [0.06, 0.38, 0.24, 0];
  }, 0.3, 320, 512);
};

// A broad snaking green stem set with small three-petalled yellow flowers from foot to tip.
PICTURES['Gen_Vinestalk.png'] = () => {
  const noise = noiseOf(557);
  const random = seeded(563);
  const line = (up) => 0.5 + 0.022 * Math.sin(up * 9);
  const flowers = Array.from({ length: 13 }, (_, i) => {
    const up = 0.045 + 0.074 * i;
    const s = i % 2 ? 1 : -1;
    const girth = 0.085 * Math.sin(Math.PI * Math.min(1, 0.08 + up * 0.94)) ** 0.6;
    return { x: line(up) + s * (girth + 0.055 + 0.03 * random()), y: 1 - up, r: 0.068 + 0.022 * random(), turn: random() * TAU, up, s };
  });
  return png((u, v) => {
    const up = 1 - v;
    for (const f of flowers) {
      const [dx, dy] = [u - f.x, (v - f.y) * 2];
      const r = Math.hypot(dx, dy) / f.r;
      if (r > 1) continue;
      const a = Math.atan2(dy, dx) + f.turn;
      const lobe = Math.abs(Math.cos(a * 1.5));
      if (r > 0.3 + 0.7 * lobe ** 0.5) continue;
      if (r < 0.2) return [0.72, 0.42, 0.04, 1];
      const g = (0.72 + 0.34 * r) * (0.9 + 0.1 * Math.cos(a * 18)) * (lobe < 0.2 ? 0.75 : 1);
      return [1 * g, 0.95 * g, 0.1 * g, 1];
    }
    for (const f of flowers) {
      const t = (u - line(f.up)) / (f.x - line(f.up));
      if (t > 0 && t < 1 && Math.abs(v - mix(f.y + 0.02, f.y, t)) < 0.004) return [0.24, 0.42, 0.1, 1];
    }
    const half = 0.085 * Math.sin(Math.PI * Math.min(1, 0.08 + up * 0.94)) ** 0.6;
    const off = (u - line(up)) / half;
    if (Math.abs(off) > 1 || up > 0.985) return [0.3, 0.46, 0.1, 0];
    const g = (1.05 - 0.45 * Math.abs(off - 0.2)) * (0.9 + 0.1 * Math.cos(off * 14)) * (0.82 + 0.36 * noise(u * 2, v * 5));
    return [0.36 * g, 0.58 * g, 0.17 * g, 1];
  }, 0.25, 256, 512);
};

// One gore of the parasol, hub at the top: a mauve skin with branching veins, dark toward the ribs.
PICTURES['Gen_Parasol.png'] = () => {
  const noise = noiseOf(569);
  return png((u, v) => {
    const s = Math.min(u, 1 - u) * 2;
    const vein = Math.abs(((v * 1.6 - s * 0.55 + 0.06 * noise(u, v)) * 6) % 1 - 0.5) < 0.035 + 0.02 * (1 - s) ? 1 : 0;
    const fine = Math.abs(noise(u * 3, v * 2) - 0.5) < 0.012 ? 1 : 0;
    const c = mixed([0.24, 0.08, 0.14], [0.52, 0.27, 0.36], Math.min(1, 0.15 + s * 1.1));
    const g = (0.72 + 0.5 * noise(u * 2, v * 3)) * (0.75 + 0.3 * v);
    const w = vein ? 0.45 : fine ? 0.3 : 0;
    return [mix(c[0], 0.74, w) * g, mix(c[1], 0.5, w) * g, mix(c[2], 0.56, w) * g, 1];
  }, 0.35, 256, 512);
};
// The parasol tree's bark: blue-black, knotted fibres. And its pods' rind: green, set with pale violet warts.
PICTURES['Gen_Wart_Bark.png'] = () => {
  const noise = noiseOf(571);
  return png((u, v) => {
    const fibre = 0.5 + 0.5 * Math.cos(u * TAU * 9 + noise(u, v) * 9);
    const knot = Math.max(0, 1 - Math.abs(noise(u * 2, v * 2) - 0.5) / 0.05);
    const g = 0.35 + 0.5 * fibre + 0.35 * knot;
    return [0.2 * g, 0.22 * g, 0.36 * g, 1];
  }, 0.5, 256, 256);
};
PICTURES['Gen_Warty.png'] = () => {
  const noise = noiseOf(577);
  const random = seeded(587);
  const warts = Array.from({ length: 26 }, () => ({ x: random(), y: random(), r: 0.03 + 0.045 * random() }));
  return png((u, v) => {
    for (const w of warts) {
      const dx = u - w.x - Math.round(u - w.x);
      const dy = v - w.y - Math.round(v - w.y);
      const d = Math.hypot(dx, dy) / w.r;
      if (d < 1) {
        const lit = 0.55 + 0.6 * Math.max(0, 1 - Math.hypot(dx + w.r * 0.35, dy + w.r * 0.35) / w.r);
        return [0.56 * lit, 0.52 * lit, 0.78 * lit, 1];
      }
      if (d < 1.25) return [0.05, 0.1, 0.05, 1];
    }
    const g = 0.45 + 1.0 * noise(u * 3, v * 3);
    return [0.2 * g, 0.36 * g, 0.19 * g, 1];
  }, 0.5, 256, 256);
};
// The watcher's scaly hide, and its eye from above: brown lids round a green iris slit down its middle.
PICTURES['Gen_Scale.png'] = () => {
  const noise = noiseOf(593);
  return png((u, v) => {
    const row = Math.floor(v * 12);
    const x = ((u * 10 + (row % 2) * 0.5) % 1) - 0.5;
    const y = (v * 12) % 1;
    const scale = Math.max(0, 1 - Math.hypot(x * 1.5, y - 0.4) * 1.25);
    const g = (0.35 + 0.95 * scale) * (0.75 + 0.5 * noise(u * 2, v * 2));
    return [0.2 * g, 0.42 * g, 0.13 * g, 1];
  }, 0.35, 256, 256);
};
PICTURES['Gen_Eye.png'] = () => {
  const noise = noiseOf(599);
  return png((u, v) => {
    const [x, y] = [(u - 0.5) * 2, (v - 0.5) * 2];
    const lid = Math.abs(y) / Math.max(0.42 * (1 - x * x) ** 0.8, 1e-4);
    const r = Math.hypot(x, y);
    if (Math.abs(x) > 0.9 || lid > 1.5) {
      const g = 0.6 + 0.7 * noise(u * 4, v * 4);
      return [0.2 * g, 0.4 * g, 0.13 * g, 1];
    }
    if (lid > 0.98) return [0.52, 0.3, 0.14, 1];
    if (r < 0.34) {
      if (Math.abs(x) < 0.055 * (1 - (r / 0.34) ** 2)) return [0.01, 0.02, 0.01, 1];
      const g = 0.7 + 0.45 * Math.cos(Math.atan2(y, x) * 26);
      return [0.34 * g + r * 0.3, 0.72 * g, 0.12 * g, 1];
    }
    return [0.09, 0.12, 0.05, 1];
  }, 0.2, 256, 256);
};

// A flower fallen on the floor, from above: three pointed petals gold to red at their feet, and three
// small curled ones between them about a green heart.
PICTURES['Gen_Fallen.png'] = () => {
  const noise = noiseOf(601);
  return png((u, v) => {
    const [x, y] = [(u - 0.5) * 2, (v - 0.5) * 2];
    const r = Math.hypot(x, y);
    const a = Math.atan2(y, x) + Math.PI / 2;
    const near = (turn) => {
      let d = a - turn;
      d -= Math.round(d / (TAU / 3)) * (TAU / 3);
      return [r * Math.cos(d), r * Math.sin(d)];
    };
    if (r < 0.1) return [0.62, 0.66, 0.14, 1];
    const [t2, o2] = near(TAU / 6);
    if (t2 > 0 && t2 < 0.44) {
      const half = 0.12 * Math.sin(Math.PI * Math.min(1, 0.2 + (t2 / 0.44) * 0.8)) ** 0.6;
      if (Math.abs(o2) < half) {
        const g = 0.75 + 0.35 * (1 - Math.abs(o2) / half);
        return t2 > 0.33 ? [0.72 * g, 0.2 * g, 0.12 * g, 1] : [1 * g, 0.84 * g, 0.24 * g, 1];
      }
    }
    const [t, o] = near(0);
    const k = t / 0.97;
    if (k < 0 || k > 1) return [0.9, 0.6, 0.1, 0];
    const half = 0.27 * Math.sin(Math.PI * Math.min(1, 0.14 + 0.86 * k ** 0.85)) ** 0.9;
    const d = Math.abs(o) / Math.max(half, 1e-4);
    if (d > 1) return [0.9, 0.6, 0.1, 0];
    const c = k < 0.4 ? mixed([0.9, 0.2, 0.08], [1, 0.74, 0.08], k / 0.4) : mixed([1, 0.8, 0.1], [1, 0.97, 0.8], ((k - 0.4) / 0.6) ** 1.6);
    const g = (0.88 + 0.12 * Math.cos(d * 13)) * (d > 0.9 ? 0.78 : 1) * (0.86 + 0.28 * noise(u * 2, v * 2)) * (d < 0.05 ? 0.82 : 1);
    return [c[0] * g, c[1] * g, c[2] * g, 1];
  }, 0.2, 256, 256);
};
