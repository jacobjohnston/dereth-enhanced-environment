// Builds the trees pack: trees generated with EZ-Tree, fitted to the retail objects they replace,
// and ground cover from the Quaternius Stylized Nature MegaKit.
// Bundle with esbuild, `--alias:eztree=<EZ-Tree repo>/src/lib`, then run:
//   node <bundle> <pack folder> <picture folder> <kit glTF folder> [--only <id>,<id>]
// Afterward run clump_cover.py (see COVER), then foliage.py <pack folder>, which finishes the
// pictures copied here.
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { Tree } from 'eztree/index.js';
import * as shapes from './shapes.mjs';
import * as holiday from './holiday.mjs';
import pine from 'eztree/presets/pine_large.json';
import oak from 'eztree/presets/oak_medium.json';
import ashLarge from 'eztree/presets/ash_large.json';
import ash from 'eztree/presets/ash_medium.json';
import aspen from 'eztree/presets/aspen_medium.json';
import bush from 'eztree/presets/bush_1.json';

const [pack, pictures, kit] = process.argv.slice(2);
const out = path.join(pack, 'trees');
// `--only <id>,<id>`: grow those models alone into the pack folder, leaving the rest of it, and
// write their manifest blocks to <pack>/regrown.toml.
const only = process.argv.includes('--only') ? process.argv[process.argv.indexOf('--only') + 1].split(',') : null;

// How far below the ground a trunk starts, so it stays planted on a slope.
const SINK = 0.6;
// Where a conifer's lowest branches start up its trunk: low, so its needles come near the ground as
// retail's do. Lower, the long bare branches under the needles show as a cone of bark.
const START = 0.15;
// A conifer's branches' angle from the trunk's axis, a little below level.
const ANGLE = 105;
const SWEEP = Math.sin((ANGLE * Math.PI) / 180);
// How much wider a trunk is at the ground, and how much of the trunk's height the flare reaches.
const FLARE = 0.3;
const FLARE_SHARE = 0.15;

const BROWN = { color: 'Conifer_Bark.png', normal: 'Conifer_Bark_Normal.png', tint: [0.52, 0.36, 0.24, 1] };
const ELM_GREY = { color: 'Conifer_Bark.png', normal: 'Conifer_Bark_Normal.png', tint: [0.47, 0.44, 0.41, 1] };
const PALE = { color: 'Pale_Bark.png', normal: 'Pale_Bark_Normal.png', tint: [0.8, 0.78, 0.72, 1] };
const GREEN = { color: 'Conifer_Needles.png', tint: [0.72, 0.8, 0.5, 1], cutoff: 0.3 };
const AUTUMN = { color: 'Conifer_Needles_Autumn.png', tint: [0.8, 0.78, 0.7, 1], cutoff: 0.3 };
const TEAL = { color: 'Conifer_Needles_Teal.png', tint: [0.7, 0.85, 0.85, 1], cutoff: 0.3 };
// Snow lies on a share of the cards, more toward the top; `snow` is the needles under it.
const SNOW = { color: 'Conifer_Needles_Snow.png', tint: [1, 1, 1, 1], cutoff: 0.3, snow: { color: 'Conifer_Needles.png', tint: [0.36, 0.38, 0.42, 1], cutoff: 0.3 } };
const OAK = { color: 'Leaves_oak.png', tint: [0.72, 0.78, 0.5, 1], cutoff: 0.3, mass: [0.3, 0.46, 0.2, 1] };
const ASH = { color: 'Leaves_ash.png', tint: [0.78, 0.85, 0.55, 1], cutoff: 0.3, mass: [0.3, 0.46, 0.22, 1] };
const YELLOW = { color: 'Leaves_ash_yellow.png', tint: [1, 1, 0.78, 1], cutoff: 0.3, mass: [0.56, 0.54, 0.16, 1] };
const REDWOOD = { color: 'Conifer_Bark.png', normal: 'Conifer_Bark_Normal.png', tint: [0.74, 0.37, 0.24, 1] };
const CREAM = { color: 'Pale_Bark.png', normal: 'Pale_Bark_Normal.png', tint: [1, 0.97, 0.86, 1] };
const GNARLED = { color: 'Conifer_Bark.png', normal: 'Conifer_Bark_Normal.png', tint: [0.46, 0.33, 0.2, 1] };
const ASHEN = { color: 'Conifer_Bark.png', normal: 'Conifer_Bark_Normal.png', tint: [0.46, 0.43, 0.38, 1] };
const OLIVE = { color: 'Leaves_oak.png', tint: [0.72, 0.68, 0.34, 1], cutoff: 0.3, mass: [0.36, 0.38, 0.16, 1] };
const DARK = { color: 'Leaves_oak.png', tint: [0.42, 0.5, 0.3, 1], cutoff: 0.3, mass: [0.16, 0.28, 0.14, 1] };
const CHAR = { color: 'Conifer_Bark.png', normal: 'Conifer_Bark_Normal.png', tint: [0.2, 0.17, 0.15, 1] };
const GREY = { color: 'Conifer_Bark.png', normal: 'Conifer_Bark_Normal.png', tint: [0.42, 0.36, 0.3, 1] };
const VIVID = { color: 'Leaves_ash.png', tint: [0.86, 1, 0.56, 1], cutoff: 0.3 };
const LIME = { color: 'Leaves_ash.png', tint: [1, 1, 0.5, 1], cutoff: 0.3 };
const BANYAN_BARK = { color: 'Pale_Bark.png', normal: 'Pale_Bark_Normal.png', tint: [0.5, 0.45, 0.39, 1] };
const SWAMP = { color: 'Conifer_Bark.png', normal: 'Conifer_Bark_Normal.png', tint: [0.3, 0.25, 0.2, 1] };
const ASPEN = { color: 'Leaves_aspen.png', tint: [1, 0.72, 0.42, 1], cutoff: 0.3 };
const RUSSET = { color: 'Leaves_aspen.png', tint: [0.07, 0.026, 0.022, 1], cutoff: 0.3, mass: [0.035, 0.013, 0.011, 1] };
const RICH = { color: 'Leaves_oak.png', tint: [0.2, 0.36, 0.13, 1], cutoff: 0.3, mass: [0.06, 0.15, 0.05, 1] };
const FIR = { color: 'Conifer_Needles.png', tint: [0.26, 0.38, 0.3, 1], cutoff: 0.3 };
// Snow lying on a snowy conifer's foot.
const SNOW_FOOT = { color: 'Pale_Bark.png', normal: 'Pale_Bark_Normal.png', tint: [0.95, 0.96, 1, 1] };
const WILLOW = { color: 'Gen_Willow.png', tint: [0.7, 0.75, 0.7, 1], cutoff: 0.35 };
const BROAD = { color: 'Gen_BroadLeaf.png', tint: [0.8, 0.85, 0.7, 1], cutoff: 0.35 };
const APPLE = { color: 'Leaves_oak.png', tint: [0.194, 0.211, 0.236, 1], cutoff: 0.3, mass: [0.074, 0.118, 0.11, 1] };
const CHARRED = { color: 'Gen_Char.png', normal: 'Gen_Grit_Normal.png', tint: [1, 1, 1, 1] };

// `look` with its tint, and the mass under its leaves, multiplied by `by`: the ratio measured between
// end of retail's crown and the pack's, so the leaves take retail's colour (the developer's review, 2026-11-20).
const toned = (look, by) => {
  const times = (c) => [...c.slice(0, 3).map((v, k) => Math.min(1, Math.round(v * by[k] * 1000) / 1000)), 1];
  return { ...look, tint: times(look.tint), ...(look.mass ? { mass: times(look.mass) } : {}) };
};

// Needles in end of retail's own colour: the grey needle picture (grey_needles.py) times retail's
// crown colour (linear, over its needles' area) over the picture's mean, twice as bright, so lit by
// the client they read as retail's dark green at a distance (needle colour round, 2026-11-21).
const NEEDLE_GREY_MEAN = 0.1513;
const NEEDLE_GAIN = 2;
const crown = (c) => ({
  color: 'Conifer_Needles_Grey.png',
  tint: [...c.map((v) => Math.min(1, Math.round((v / NEEDLE_GREY_MEAN) * NEEDLE_GAIN * 1000) / 1000)), 1],
  cutoff: 0.3,
});

// Each retail conifer: id, across, tall, the trunk's radius at its foot, its needles, its bark, and
// how: where its branches start when not at START, or the floor of its crown read from end of
// retail's (the developer's second review, 2026-11-21), snow on its foot, and the other trees of a group.
const CONIFERS = [
  ['0x02000258', 16.1, 23.96, 1.0, crown([0.05, 0.0532, 0.0128]), BROWN, { floor: 0.2 }],
  ['0x02000257', 4.6, 6.75, 0.25, crown([0.0274, 0.0399, 0.0119]), BROWN, { floor: 0.19, wider: 0.68, taper: 0.7 }],
  ['0x02000256', 9.2, 13.5, 0.8, crown([0.0274, 0.0399, 0.0119]), BROWN, { floor: 0.17 }],
  ['0x020002D3', 13.4, 35.82, 1.4, crown([0.024, 0.0292, 0.0085]), BROWN, { floor: 0.14 }],
  ['0x020002D9', 13.4, 35.82, 1.4, toned(AUTUMN, [0.23, 0.228, 0.291]), BROWN, { floor: 0.17 }],
  ['0x020002DA', 23.5, 62.69, 2.4, crown([0.0339, 0.0186, 0.0069])],
  ['0x020002DB', 13.4, 44.42, 1.4, crown([0.0084, 0.0275, 0.0272]), BROWN, { floor: 0.13 }],
  ['0x020002D8', 13.4, 33.42, 1.4, crown([0.0109, 0.0259, 0.0147]), BROWN, { floor: 0.14 }],
  ['0x020003A2', 4.6, 6.75, 0.45, toned(SNOW, [0.72, 0.78, 0.84]), BROWN, { floor: 0.15, wider: 0.68, taper: 0.7, reseed: 11, children: 64, snowy: 0.4 }],
  ['0x020003A3', 9.2, 13.5, 0.8, toned(SNOW, [0.419, 0.463, 0.547]), BROWN, { floor: 0.18, wider: 0.6, taper: 0.75 }],
  ['0x020003A4', 16.1, 23.96, 1.0, toned(SNOW, [0.448, 0.473, 0.527]), BROWN, { floor: 0.15, snowFoot: true }],
  ['0x020003A7', 13.4, 33.42, 1.4, toned(SNOW, [0.581, 0.655, 0.74])],
  ['0x020012FB', 13.4, 35.82, 1.4, toned(SNOW, [0.768, 0.803, 0.858]), BROWN, { floor: 0.1, snowFoot: true }],
  ['0x0200129A', 12, 54.07, 2.0, crown([0.0483, 0.0687, 0.0213]), REDWOOD, { floor: 0.46 }],
  ['0x0200129B', 10, 40.57, 1.8, crown([0.0421, 0.0543, 0.0173]), REDWOOD, { floor: 0.33 }],
  ['0x020012FE', 6.5, 21.49, 0.8, crown([0.0475, 0.0642, 0.0205]), REDWOOD, { floor: 0.45, children: 16 }],
  ['0x02001C39', 13, 32, 1.2, crown([0.0277, 0.0399, 0.0122]), BROWN, { floor: 0.2, group: [[-3, -9, 0.82], [2, 9, 0.92]] }],
  // The older tall pine and fir, which end of retail drew another way (the remodelled props review).
  ['0x020003A1', 10.4, 56.0, 1.2, TEAL, BROWN, { older: true, start: 0.1 }],
  ['0x02000F06', 14.8, 29.6, 1.0, FIR, BROWN, { older: true, start: 0.2 }],
];

// Each retail round tree: id, across, tall, the EZ-Tree preset, its bark and leaves, the radius of
// its trunk at its foot where it follows retail's, and how many times the preset's leaves it has.
// The two-lobed ashes and the leafy oak are shaped models now (the developer's review, 2026-11-20).
const ROUND = [
  // The small oak, the sapling and the spreading bush are shaped models now (the developer's second review,
  // 2026-11-21); their rows stay so the rows after them keep their seeds.
  ['0x02000246', 'shaped'],
  ['0x02000240', 'shaped'],
  ['0x0200062C', 'shaped'],
  // 0.4.4's bright orange (the developer, 2026-11-21).
  ['0x0200062B', 7.9, 11.25, aspen, PALE, ASPEN, undefined, 3.2, 1.45],
  ['0x020002F6', 'shaped'],
];

// Each retail banyan: id, across, tall, and the radius its limbs and roots are sized from.
const BANYANS = [
  // Scaled to retail's height as drawn (the developer's sizes review, 2026-11-21).
  ['0x020003EE', 32.8 * 0.76, 39.25 * 0.76, 1.33 * 0.76],
  ['0x020003EF', 32.8 * 0.92, 25.68 * 0.92, 1.33 * 0.92],
  ['0x020003ED', 32.8 * 0.64, 19.9 * 0.64, 1.33 * 0.64],
];
// Each level: sides of the wood, how many roots reach the ground and how many hang, the share of
// leaf cards kept and how much those grow.
const BANYAN_LEVELS = [
  { sides: 10, rootSides: 5, pillars: 11, strands: 14, keep: 1, grow: 1 },
  { sides: 7, rootSides: 4, pillars: 8, strands: 5, keep: 0.5, grow: 1.35 },
  { sides: 5, rootSides: 3, pillars: 4, strands: 0, keep: 0.28, grow: 1.8 },
  { sides: 4, rootSides: 3, pillars: 2, strands: 0, keep: 0.14, grow: 2.5 },
];
// How far below the ground a root reaches, so it stays planted on a slope, meters.
const ROOT_SINK = 3.5;
// The trunk's girth, metres: its stems stand within about this of its axis, so with the inner trunk it
// is as wide as retail's trunk (2.2 m across, 3.1 m at its foot).
const BANYAN_GIRTH = 1.5;
// The inner trunk's radius, a share of the girth, so the stems round it are near its size.
const BANYAN_CORE = 0.36;
// Where retail's trunk stands from the tree's middle, measured from its mesh: glTF x and z, metres.
const BANYAN_AT = [0.4, -0.59];

const GREEN_CAP = [0.34, 0.46, 0.24, 1];
const PALE_CAP = [0.74, 0.66, 0.56, 1];
const FLESH = [0.46, 0.42, 0.3, 1];
const mush = (across, tall, stem, depth, cap) => ({ across, tall, stem, depth, cap, flesh: FLESH });

// The Halaetan Isles' flowering mounds: leafy twigs in retail's green over a darker heart.
const MOUND = { color: 'Leaves_oak.png', tint: [0.4, 0.54, 0.27, 1], cutoff: 0.3 };
const MOUND_HEART = [0.08, 0.16, 0.05, 1];
// The meadows' flowering bush: holly over a darker heart.
const HOLLY = { color: 'Gen_Bower.png', normal: 'Gen_Bower_Normal.png', tint: [1, 1, 1, 1], cutoff: 0.35, rough: 0.42 };
const HOLLY_HEART = [0.1, 0.19, 0.07, 1];
// Clipped box: small dark leaves cut close over a darker heart.
const TOPIARY = { color: 'Leaves_oak.png', tint: [0.25, 0.44, 0.2, 1], cutoff: 0.3 };
const TOPIARY_HEART = [0.18, 0.34, 0.13, 1];

// Everything else, each from a maker in shapes.mjs: id, maker, its size.
// A shaped model drawn only on the record it was made for, not on every era's.
const OLDER = { older: true };
// End of Retail's own record of an id that has an OLDER row: drawn on that record alone, from files of its own.
const EOR = { eor: true };

// The giant tree's crown, dressed: metres up and how far its outside stands from the trunk there.
const GIANT_CROWN = [[2.5, 9.2], [5, 9.0], [7, 8.8], [9, 8.6], [11, 7.9], [13, 7.3], [15, 6.8], [17, 6.0], [19, 5.4], [21, 4.9], [23, 4.3], [25, 3.6], [27, 3.2], [29, 2.7], [31, 2.1], [32.5, 1.0]];
const crownAt = (up) => {
  const i = Math.max(1, GIANT_CROWN.findIndex(([h]) => h >= up));
  const [[h0, r0], [h1, r1]] = [GIANT_CROWN[i - 1], GIANT_CROWN[i]];
  return r0 + ((r1 - r0) * (up - h0)) / (h1 - h0);
};

// Where and when the giant holiday tree stands in for its spruce, and its own lamps (east, north, up).
const GIANT_TREE = {
  block: '0x72D2', at: [76.32, 188.14], from: '11-thu-4+1', until: '12-30',
  // Coloured lamps in rings every 4 m up to 20 m, about 5 m apart round each ring and each ring turned
  // half a step from the last, 3 m inside the crown's outside; then three at 23 m, three at 26.5 m and
  // one in the trunk at 29.5 m. Pyreal lights every outdoor lamp alike whatever its lumens, so this
  // spacing keeps the crown evenly lit (the developer's review). Red, green, blue and gold in turn.
  // Up, way round (degrees), lumens, colour, metres from the trunk.
  lights: [4, 8, 12, 16, 20].flatMap((up, ring) => {
    const out = Math.max(crownAt(up) - 3, 0.4 * crownAt(up));
    const n = Math.max(2, Math.round((2 * Math.PI * out) / 5));
    return Array.from({ length: n }, (_, i) => [up, (360 / n) * (i + (ring % 2) / 2), out]);
  }).concat([30, 150, 270].map((round) => [23, round, 2.6]), [90, 210, 330].map((round) => [26.5, round, 1.6]), [[29.5, 0, 0]])
    .map(([up, round, out], k) => [up, round, 120, [[1, 0.06, 0.04], [0.08, 0.85, 0.12], [0.12, 0.28, 1], [1, 0.66, 0.1]][k % 4], out])
    .concat([[33, 0, 45, [1, 0.82, 0.2], 0]]),
};

// Pack models dressed for a season: the pack's own model of the id, its levels as they are, with
// holiday.mjs's decorations beside them, written under <id>_<look>. The holiday season's giant tree
// is the one great spruce by the Giant Snowman, from the day after Thanksgiving (the fourth Thursday
// of November) to December 30, its crown carried down its trunk to 2.5 m (the developer's review).
const DRESSED = [['0x020012FB', 'giant', 'dressSpruce', { style: 'crisp' }, GIANT_TREE, 2.5]];

// The house and town pines (the Woodsman's stall by Holtburg): the pack's own small forest pine, snowy
// or green, drawn at retail's size. Id, the pine it copies, across, tall, and the pine a snowy one is
// drawn as away from the snow (a [[variant.bare]]; the developer's review, 2026-11-28).
const RESIZED = [
  ['0x02000BC9', '0x020003A2', 2.4, 2.8, '0x02000257'],
  ['0x02000BD1', '0x020003A2', 2.4, 4.32, '0x02000257'],
  ['0x02000C65', '0x02000257', 2.4, 2.8],
  ['0x02000C67', '0x02000257', 2.4, 4.32],
];

// End of Retail's ferns, leaf by leaf: [foot (east, north, up), degrees from east toward north, how far it reaches,
// how high it rises and where, how high its tip ends, its width], in metres.
const frond = (x, y, z, az, reach, peak, at, tip, wide) => [[x, y, z], az, { reach, peak, at, tip }, wide];
const FERN_SMALL = [frond(0, 0, 0, -90, 0.77, 0.49, 0.45, 0.42, 0.55), frond(0, 0, 0, -12, 0.9, 0.26, 0.42, 0.09, 0.55), frond(0, 0, 0, 102, 0.68, 0.64, 0.95, 0.6, 0.55)];
const FERN_LARGE = [frond(-0.03, -0.01, 0, -137, 2.27, 0.57, 0.99, 0.12, 1.37), frond(-0.04, -0.06, 0, 80, 2.18, 0.87, 1.43, 0.62, 1.37), frond(-0.05, 0, 0, -31, 2.21, 0.8, 1.47, 0.51, 1.37),
  frond(0.12, -0.02, 0, 49, 1.61, 1.68, 2.2, 1.6, 1.37), frond(-0.06, -0.01, 0, -69, 1.71, 1.56, 2.3, 1.5, 1.37), frond(-0.01, -0.03, 0, 143, 1.68, 1.6, 2.3, 1.5, 1.37)];
const FERN_LONE = [frond(0, 0, -0.2, -88, 0.42, 2.62, 0.75, 2.2, 1.27)];
const FERN_CLUMP = [frond(0, 0.03, 0, -90, 1.93, 1.23, 1.13, 1.15, 1.37), frond(0.1, 0.12, 0, 54, 2.22, 0.77, 1.49, 0.49, 1.31), frond(-0.1, 0.02, -0.05, -161, 2.22, 0.78, 1.48, 0.48, 1.36), frond(-0.07, 0.14, 0, 132, 1.37, 0.87, 0.8, 0.82, 0.97)];
// Nine about the foot of the rock, five the clump's size and four two thirds again as large.
const FERN_ROCK = [[0, -2.33, -102, 1], [-1.4, -1.65, -148, 1.65], [-1.44, 0.78, 139, 1], [-0.69, 1.97, 93, 1.65], [0.62, 1.93, 72, 1], [2.25, 1.06, -5, 1.65], [2.11, 1.8, 43, 1], [2.51, -0.05, -53, 1.65], [-1.78, -0.19, -172, 1]]
  .map(([x, y, az, k]) => frond(x, y, 0, az, 1.93 * k, 1.23 * k, 1.13 * k, 1.1 * k, 1.37 * k));
// The ivy bank's ten clumps: east, north, up, and how far each is turned from the clump above.
const BANK_FERNS = [[1, 0.05, 0.57, 0], [2.83, -1.35, -0.04, 169], [1.78, 4.92, -0.04, 246], [0.27, 3.02, 0.75, 246], [0.27, -3.43, 0.75, -68], [1.55, -5.4, 0.75, -7], [2.8, -7, 0.42, 167], [-1.6, -6.9, 0.42, 65], [-0.2, 7.64, -0.04, -32], [-1.9, 1.48, -0.04, 48]]
  .flatMap(([x, y, z, turn]) => FERN_CLUMP.map(([, az, way, wide]) => [[x, y, z], az + turn, way, wide]));

const SHAPED = [
  ['0x0100069A', 'haystack', { across: 1.7, tall: 0.4 }],
  // As tall as retail's mound, whose shape the game walks on, and no wider than its barrel.
  ['0x0200040F', 'haystack', { across: 4.8, tall: 2.5, foot: 1.58, slope: 2.6, round: 1, lumpy: 0.35, ragged: 0.35, aside: 0.03, straws: 0.6 }],
  // Drawn by braziers.py since 2026-12; the row stays so the rows after it keep their seeds.
  ['0x02000285', 'emberBed', { across: 1.25, rise: 2.04, tall: 0.26 }],
  // Drawn by drudge_hideout.py since 2026-12; the row stays so the rows after it keep their seeds.
  ['0x02000354', 'emberBed', { across: 0.86, rise: 0.17, tall: 0.1 }],
  ['0x020007D4', 'tiers', { across: 41.8, tall: 28.69, trunk: 0.85, bark: CREAM, leaves: toned(BROAD, [0.962, 1, 0.747]) }],
  ['0x020007D9', 'bonsai', { across: 17.1, tall: 15.36, trunk: 0.6, bark: { ...PALE, tint: [0.9, 0.89, 0.85, 1] }, leaves: toned(VIVID, [0.73, 0.547, 1]), flat: true, lean: 0.14, heading: 0.45 }],
  ['0x020003EB', 'bonsai', { across: 17.1, tall: 15.36, trunk: 0.6, bark: GNARLED, leaves: toned(VIVID, [0.744, 0.554, 1]), lean: 0.14, heading: 0.45 }],
  ['0x020003EA', 'bonsai', { across: 22.9, tall: 20.48, trunk: 0.82, bark: { ...PALE, tint: [0.9, 0.89, 0.85, 1] }, leaves: toned(VIVID, [0.723, 0.534, 1]), flat: true, lean: 0.12, heading: 0.45 }],
  ['0x020002D7', 'elm', { across: 26.5, tall: 17.63, trunk: 1.34, bark: ELM_GREY, leaves: toned(OAK, [0.351, 0.362, 0.962]), low: 0.06 }],
  ['0x02000251', 'elm', { across: 53, tall: 35.27, trunk: 1.83, bark: ELM_GREY, leaves: toned(OAK, [0.328, 0.344, 0.868]), low: 0.01 }],
  ['0x020002DC', 'elm', { across: 26.5, tall: 17.63, trunk: 0.95, bark: ELM_GREY, leaves: toned(OAK, [0.296, 0.316, 0.719]), low: 0.01 }],
  ['0x020012FC', 'crowned', { across: 8.5, tall: 8.04, trunk: 0.8, bark: CREAM, leaves: toned(YELLOW, [0.561, 0.57, 0.169]), droop: true }],
  ['0x020012FD', 'crowned', { across: 8.5, tall: 18.38, trunk: 0.8, bark: CREAM, leaves: toned(YELLOW, [0.562, 0.606, 0.708]) }],
  ['0x0200009D', 'crowned', { across: 8.5, tall: 18.38, trunk: 0.8, bark: CREAM, leaves: toned(YELLOW, [0.481, 0.477, 0.389]) }],
  ['0x020002F2', 'shrub', { across: 3.6, tall: 3.84, bark: BROWN, leaves: toned(OAK, [0.19, 0.143, 0.324]), lobes: 8, leafy: 0.6 }],
  ['0x020002F5', 'shrub', { across: 3.5, tall: 3.85, bark: BROWN, leaves: toned(ASH, [0.205, 0.312, 0.564]), lobes: 8 }],
  ['0x020002F4', 'shrub', { across: 4.9, tall: 3.85, bark: BROWN, leaves: toned(OAK, [0.171, 0.248, 0.608]), lobes: 8 }],
  ['0x02001C36', 'shrub', { across: 3.6, tall: 3.84, bark: BROWN, leaves: toned(OAK, [0.197, 0.146, 0.322]) }],
  ['0x02001C34', 'shrub', { across: 4.3, tall: 7.8, bark: BROWN, leaves: toned(OLIVE, [0.231, 0.192, 0.509]) }],
  ['0x02001C31', 'shrub', { across: 4.7, tall: 5.63, bark: BROWN, leaves: toned(OAK, [0.165, 0.131, 0.372]) }],
  ['0x020002F3', 'shrub', { across: 3.0, tall: 6.55, bark: BROWN, leaves: toned(DARK, [0.162, 0.207, 0.447]) }],
  // `seed`: the seed it was first grown from, before rows above it moved its place.
  ['0x02000A35', 'clumpTree', { across: 14.2, tall: 26.8, trunk: 2.2, leaf: [0.035, 0.083, 0.026, 1] }, { seed: 11621 }],
  ['0x020004C7', 'deadwood', { across: 8.85, tall: 9.75, trunk: 0.42, depth: 4, limbs: 8, bark: { ...CHARRED, tint: [0.046, 0.046, 0.044, 1] } }],
  ['0x02000AB6', 'snag', { across: 9, tall: 26.48, trunk: 1.9, spikes: 6, fork: true, tint: [0.024, 0.023, 0.021, 1] }],
  // Fallen trees on their root plates, leaning east as retail's do.
  ['0x0200071F', 'deadwood', { across: 9.1, tall: 12.4, trunk: 0.6, level: true, lean: 0.6, toward: 0, uprooted: 1.8, snapped: true, limbs: 14, depth: 2, moss: 0.7, bark: { ...BROWN, tint: [0.587, 0.374, 0.309, 1] } }],
  ['0x02000847', 'deadwood', { across: 18.1, tall: 18.79, trunk: 0.95, level: true, lean: 0.18, toward: 0, uprooted: 2, snapped: true, limbs: 16, depth: 3, moss: 0.5, bark: { ...BROWN, tint: [0.401, 0.228, 0.239, 1] } }],
  // Drawn as retail draws it (the developer's third review, 2026-11-21).
  ['0x020007BC', 'retail'],
  ['0x02000BAC', 'deadwood', { across: 3.6, tall: 3.84, trunk: 0.07, stems: 4, limbs: 4, depth: 3, bark: { ...GREY, tint: [0.078, 0.078, 0.095, 1] } }],
  ['0x020004B1', 'palm', { across: 5.35, tall: 9.97, trunk: 0.34, leaf: [0.763, 1, 0.17, 1], bark: [1, 0.98, 0.93, 1] }],
  ['0x020007DA', 'palm', { across: 12.7, tall: 14.2, trunk: 0.24, fronds: 7, fan: true, leaf: [0.373, 0.524, 1, 1], bark: [0.42, 0.38, 0.24, 1], lean: 0.04 }],
  ['0x02000214', 'palm', { across: 9.6, tall: 8.48, trunk: 0.62, fronds: 18, lean: 0.03, bark: [0.3, 0.22, 0.15, 1], leaf: [0.166, 0.779, 0.356, 1] }],
  ['0x02000E71', 'jungle', { across: 8.7, tall: 5.96, blades: 5, wide: 0.2, stem: 0.42, rise: 0.36, droop: 0.72, leaf: [0.225, 0.466, 0.237, 1] }],
  ['0x02000E72', 'jungle', { across: 10, tall: 6.54, blades: 7, wide: 0.24, stem: 0.46, rise: 0.34, droop: 0.72, leaf: [0.129, 0.369, 0.092, 1] }],
  ['0x02000A38', 'stalk', { across: 7.5, tall: 10.6, trunk: 1.15, leaf: [0.36, 0.22, 0.12, 1] }],
  ['0x020010C7', 'wingTree', { across: 6.32, tall: 5.72, trunk: 0.72 }],
  ['0x020010CD', 'wingTree', { across: 6.32, tall: 8.87, trunk: 0.86 }],
  ['0x020010C5', 'puffTree', { across: 13.2, tall: 20, trunk: 1.5 }],
  ['0x02000B3B', 'mushroom', mush(7.43, 6.4, 0.5, 2.4, GREEN_CAP)],
  ['0x02000B39', 'mushroom', mush(7.25, 4.46, 0.5, 1.5, GREEN_CAP)],
  ['0x02000B38', 'mushroom', mush(4.94, 7.78, 0.32, 1.3, GREEN_CAP)],
  ['0x02000B3A', 'mushroom', mush(7.5, 7.36, 0.57, 2.6, GREEN_CAP)],
  ['0x02000C68', 'mushroom', mush(4.59, 7.78, 0.3, 1.2, PALE_CAP)],
  ['0x02000C69', 'mushroom', mush(7.25, 4.46, 0.5, 1.5, PALE_CAP)],
  ['0x02000C6B', 'mushroom', mush(7.43, 6.4, 0.8, 2.4, PALE_CAP)],
  ['0x02000C6A', 'mushroom', mush(7.5, 7.36, 0.75, 2.6, PALE_CAP)],
  ['0x02000247', 'cactus', { across: 2.6, tall: 7.63, radius: 0.42, arms: 2 }],
  ['0x0200032C', 'cactus', { across: 5.6, tall: 11.4, radius: 0.72, arms: 2 }],
  ['0x02000CA4', 'pod', { across: 2.18, tall: 3.44, picture: 'Gen_Pod_Crimson.png' }],
  ['0x02000CA6', 'pod', { across: 2.3, tall: 4.48, picture: 'Gen_Pod_Amber.png' }],
  ['0x02000583', 'reed', { across: 3.5, tall: 8.75 }],
  ['0x020004C1', 'flower', { across: 6.34, tall: 13.02, picture: 'Gen_Petal_Magenta.png' }],
  ['0x020004C2', 'flower', { across: 4.1, tall: 12.1, picture: 'Gen_Petal_Crimson.png' }],
  ['0x020007E1', 'crystal', { across: 6.5, tall: 15.49, prongs: 2 }],
  ['0x020007E4', 'crystal', { across: 8.6, tall: 10.8, prongs: 3 }],
  ['0x020007E2', 'crystal', { across: 12.4, tall: 17.78, prongs: 5 }],
  ['0x020007E3', 'crystal', { across: 9.2, tall: 17.74, prongs: 3 }],
  // The sea ferns, sea stars and anemones are drawn as retail draws them (the developer's review, 2026-11-20);
  // their rows stay so the rows after them keep their seeds. anemone.py paints the anemones' pictures.
  ['0x020014A8', 'retail'],
  ['0x020014A5', 'retail'],
  ['0x020014A7', 'retail'],
  ['0x02000CA5', 'pod', { across: 1.7, tall: 2.29, picture: 'Gen_Pod_Green.png' }],
  // The drooping flowers are drawn as retail draws them (the developer's second review, 2026-11-21).
  ['0x02000A37', 'retail'],
  ['0x02000B2F', 'retail'],
  ['0x02000B2D', 'retail'],
  ['0x02000B2E', 'retail'],
  ['0x020004BC', 'bladed', { across: 0.61, tall: 1.5, leaf: [0.66, 0.74, 0.14, 1] }],
  ['0x020004BB', 'bladed', { across: 0.61, tall: 1.5, leaf: [0.14, 0.42, 0.1, 1], stalkTint: [0.2, 0.05, 0.05, 1] }],
  ['0x020014AF', 'retail'],
  ['0x020014B0', 'retail'],
  ['0x020014B2', 'retail'],
  ['0x020014B4', 'retail'],
  ['0x020010C8', 'budStalk', { across: 0.27, tall: 1.66 }],
  ['0x020010CE', 'budStalk', { across: 0.27, tall: 1.06 }],
  ['0x020010C9', 'webbed', { across: 1.38, tall: 1.67 }],
  ['0x020010CF', 'webbed', { across: 1.38, tall: 0.8 }],
  ['0x020010C6', 'tuft', { across: 1, tall: 2, tint: [0.66, 0.46, 0.34, 1], blades: 46 }],
  ['0x020010CC', 'tuft', { across: 1, tall: 2, tint: [0.82, 0.07, 0.09, 1] }],
  ['0x020010C4', 'tuft', { across: 1, tall: 2, tint: [0.54, 0.36, 0.25, 1], blades: 16 }],
  ['0x020010D0', 'tuft', { across: 4.73, tall: 2, tint: [0.62, 0.43, 0.32, 1], clumps: 4, blades: 18 }],
  ['0x020010CB', 'frond', { across: 1.5, tall: 1.25 }],
  ['0x02000A59', 'sprig', { across: 0.4, tall: 0.42, leaves: { color: 'Conifer_Needles.png', tint: [0.962, 1, 1, 1], cutoff: 0.3 } }],
  ['0x020004B2', 'cycad', { across: 4.4, tall: 2.43, trunk: 0.58, crest: 1.72 }],
  // The 1999 and 2005 plants End of Retail drew as other plants under the same ids (the developer's
  // review of the remodelled props, 2026-11-20): drawn only on the older records, so End of
  // Retail keeps its own. The graphics objects are the same plants scattered by themselves.
  ['0x02000253', 'fern', { across: 1.3, tall: 1.05 }, OLDER],
  ['0x01000B74', 'fern', { across: 1.3, tall: 1.05 }, OLDER],
  ['0x02000254', 'ferns', { across: 5.0, tall: 3.0, count: 6 }, OLDER],
  ['0x01000B78', 'ferns', { across: 5.0, tall: 3.0, count: 6 }, OLDER],
  ['0x020007A2', 'lilies', { across: 0.66, tall: 0.88, stems: 3, petal: 'Gen_Petal_Red.png' }, OLDER],
  ['0x020007A3', 'spike', { across: 0.57, tall: 1.6, petal: 'Gen_Petal_Purple.png' }, OLDER],
  ['0x020007A4', 'spike', { across: 0.57, tall: 1.6, petal: 'Gen_Petal_Magenta.png' }, OLDER],
  // Round 2: the older young tree, its red-brown twin and the giant tree, grown again.
  ['0x020002F1', 'shrub', { across: 4.3, tall: 7.75, bark: BROWN, leaves: ASH, leafy: 0.3, stems: 6, reach: 0.85 }, OLDER],
  ['0x02000BAD', 'shrub', { across: 4.3, tall: 7.75, bark: BROWN, leaves: RUSSET, leafy: 0.3, stems: 6, reach: 0.85 }, OLDER],
  ['0x02000BAE', 'shrub', { across: 8.0, tall: 4.78, bark: BROWN, leaves: RUSSET, leafy: 0.35, stems: 7, reach: 0.8 }, OLDER],
  ['0x02000325', 'elm', { across: 13.4, tall: 12.9, trunk: 0.6, bark: BROWN, leaves: RICH, low: 0.22 }, OLDER],
  // The developer's review of the pack's trees, 2026-11-20: the two-lobed ashes as weeping trees of a new
  // leaf, and the leafy oak as the fruit tree it is.
  ['0x020004BE', 'weeper', { across: 13.5, tall: 21.3, trunk: 0.75, hang: 0.22, bark: ASHEN, leaves: { ...WILLOW, tint: [0.527, 0.604, 0.401, 1] } }],
  ['0x020012FF', 'weeper', { across: 13.5, tall: 21.3, trunk: 0.75, hang: 0.22, bark: ASHEN, leaves: { ...WILLOW, tint: [0.488, 0.238, 0.153, 1] } }],
  // The developer's second review, 2026-11-21: the small oak, the sapling and the spreading bush as dense
  // crowns of lobes, from a little above the ground.
  ['0x02000246', 'fruitTree', { across: 5, tall: 8.05, trunk: 0.3, bark: BROWN, leaves: toned(OAK, [0.283, 0.229, 0.49]), fruit: 0, low: 0.1 }],
  ['0x02000240', 'fruitTree', { across: 3.9, tall: 5.63, trunk: 0.24, bark: BROWN, leaves: toned(OAK, [0.214, 0.179, 0.447]), fruit: 0, low: 0.1 }],
  ['0x020002F6', 'fruitTree', { across: 8.9, tall: 4.76, trunk: 0.3, bark: BROWN, leaves: toned(OLIVE, [0.22, 0.188, 0.501]), fruit: 0, low: 0.2, leafy: 0.45 }],
  ['0x0200062C', 'fruitTree', { across: 7.9, tall: 11.25, trunk: 0.3, bark: PALE, leaves: toned(ASH, [0.358, 0.27, 0.248]), fruit: 0, low: 0.35 }],
  ['0x02000322', 'fruitTree', { across: 8.85, tall: 9.75, trunk: 0.42, bark: BROWN, leaves: toned(APPLE, [0.634, 0.778, 1]), leafy: 0.6, mass: false }],
  // End of Retail's bare trees on the young tree's and the spreading bush's shapes, as bare as the gnarled
  // stump 0x02000BAC (the giant tree report, 2026-11-24).
  ['0x02000BAD', 'deadwood', { across: 4.3, tall: 7.75, trunk: 0.12, stems: 1, limbs: 7, depth: 3, bark: { ...GREY, tint: [0.078, 0.078, 0.095, 1] } }, EOR],
  ['0x02000BAE', 'deadwood', { across: 8.0, tall: 4.78, trunk: 0.12, stems: 3, limbs: 6, depth: 3, bark: { ...GREY, tint: [0.078, 0.078, 0.095, 1] } }, EOR],
  // The clump tree's red-trunked kin.
  ['0x02000A67', 'clumpTree', { across: 15.1, tall: 20, trunk: 2.2, leaf: [0.035, 0.083, 0.026, 1], bark: [0.36, 0.11, 0.06, 1] }],
  // The treehouse tree at 2B12, grown along its measured trunk and limbs with leaves where its retail
  // clumps are, so its platform's hole and deck fit.
  ['0x02000F8E', 'fittedTree', {
    // Widths measured every 1.5 m: wide at the foot, narrowest above the low limb, wider again under the five
    // crown limbs, which rise out of its top from 23 m; the trunk runs on as the middle one.
    trunk: [[-0.08, 0.62, -1.2, 2.95], [-0.08, 0.62, 0, 2.82], [-0.09, 0.46, 1.55, 2.72], [-0.08, 0.4, 3.05, 2.58],
      [-0.07, 0.35, 4.55, 2.45], [0.15, 0.24, 6.05, 2.32], [0.32, 0.01, 7.55, 2.19], [0.33, -0.01, 9.05, 2.07],
      [0.4, -0.13, 10.55, 2.04], [0.3, 0, 12.05, 1.9], [0.25, 0.06, 13.5, 1.75], [0.23, 0.11, 14.75, 1.64],
      [0.21, 0.15, 16.25, 1.68], [0.19, 0.2, 17.75, 1.72], [0.17, 0.24, 19.25, 1.76], [0.14, 0.28, 20.75, 1.8],
      [0.12, 0.33, 22.25, 1.83], [0.1, 0.37, 23.75, 1.87], [0.09, 0.4, 24.6, 1.82], [0.08, 0.25, 25.4, 1.55], [0.05, -0.09, 26.2, 1.15],
      [0.19, -0.3, 27.5, 0.89], [0.37, -0.4, 28.25, 0.79], [0.32, -0.51, 29, 0.69], [0.54, -0.82, 29.75, 0.54],
      [0.74, -1.18, 32, 0.41], [1.07, -1.76, 35.75, 0.2], [1.27, -2.12, 38, 0.07], [1.38, -2.3, 39.18, 0.02]],
    limbs: [
      [[0.9, -1, 13.4, 0.9], [2.75, -3.09, 14.75, 0.75], [3.69, -4.07, 15.5, 0.55], [4.48, -4.58, 16.25, 0.52],
        [5.13, -5.05, 17, 0.5], [5.79, -5.51, 17.75, 0.49], [6.03, -5.98, 18.5, 0.27], [6.35, -6.37, 20, 0.18],
        [6.67, -6.76, 21.5, 0.09], [7.01, -7.17, 23.06, 0.02]],
      [[5.8, -5.55, 17.9, 0.4], [7.01, -5.54, 18.5, 0.27], [8.2, -5.32, 19.25, 0.17], [9.39, -5.1, 20, 0.06], [10, -4.98, 20.39, 0.02]],
      [[-0.72, 0.18, 23.2, 1], [-0.99, 0.11, 24.6, 0.8], [-1.4, 0.01, 26, 0.61], [-1.87, 0.05, 27.5, 0.47], [-2.34, 0.09, 29, 0.33],
        [-2.82, 0.13, 30.5, 0.19], [-3.29, 0.16, 32, 0.05], [-3.47, 0.18, 32.58, 0.02]],
      [[0.06, -0.47, 23.2, 1], [0.04, -0.76, 24.6, 0.88], [0, -1.6, 26, 0.83], [0, -2.52, 27.5, 0.71], [0, -2.7, 28.25, 0.53], [0, -3.02, 29, 0.4],
        [-0.02, -3.47, 30.5, 0.3], [-0.04, -3.92, 32, 0.21], [-0.05, -4.37, 33.5, 0.11], [-0.07, -4.87, 35.18, 0.02]],
      [[0.05, 1.1, 23.2, 0.95], [0.03, 1.3, 24.6, 0.85], [0, 1.51, 26, 0.78], [0, 2.38, 27.5, 0.64], [0, 3.24, 29, 0.45], [0, 3.91, 30.5, 0.43],
        [0, 4.57, 32, 0.41], [-0.51, 4.79, 32.75, 0.25], [-1, 4.85, 33.5, 0.19], [-1.5, 4.92, 34.25, 0.13],
        [-2, 4.98, 35, 0.08], [-2.67, 5.06, 36.02, 0.02]],
      [[0, 4.5, 31.9, 0.35], [0.34, 4.75, 32.75, 0.26], [0.8, 4.76, 34.25, 0.17], [1.27, 4.77, 35.75, 0.08], [1.73, 4.78, 37.22, 0.02]],
      [[0.9, 0.18, 23.2, 1], [1.17, 0.1, 24.6, 0.8], [1.51, 0, 26, 0.71], [1.94, 0, 27.5, 0.61], [2.6, 0, 28.25, 0.41], [2.96, 0.02, 29, 0.31],
        [3.49, 0.06, 30.5, 0.19], [4.02, 0.1, 32, 0.08], [4.4, 0.14, 33.07, 0.02]],
      [[0.3, -0.45, 29.3, 0.55], [0.12, -0.35, 29.75, 0.53], [-0.07, -0.35, 31.25, 0.43], [-0.34, -0.36, 33.5, 0.28],
        [-0.62, -0.36, 35.75, 0.13], [-0.86, -0.37, 37.76, 0.02]]],
    clumps: [[9.21, -4.99, 19.55, 2.19, 2.19, 2.33, 23.9], [6.23, -6.64, 21.68, 2.18, 3.05, 2.18, 23.9],
      [-3.58, -0.22, 29.86, 2.31, 3.55, 2.72], [4.07, 0.26, 30.28, 3.23, 3.19, 2.79], [0.25, -4.98, 32.46, 3.12, 2.78, 2.73],
      [-1.65, 4.58, 35.11, 2.37, 2.24, 2.07], [1.28, 5.07, 35.83, 2.83, 2.28, 2.48], [-0.93, -1.26, 36.21, 3.16, 2.64, 1.98],
      [1.23, -1.55, 37.47, 2.58, 2.73, 2.04]],
    leaf: [0.035, 0.083, 0.026, 1], bark: [0.42, 0.12, 0.06, 1] }],
  // The treasure some creatures leave instead of a corpse, on retail's footprint and as tall: six
  // looks, each object drawn as one of them (a `look` row is a [[variant.look]] of the first).
  ['0x02000EC4', 'hoard', { style: 'crown' }],
  ['0x02000EC4', 'hoard', { style: 'spill' }, { look: 'spill' }],
  ['0x02000EC4', 'hoard', { style: 'casket' }, { look: 'casket' }],
  ['0x02000EC4', 'hoard', { style: 'purse' }, { look: 'purse' }],
  ['0x02000EC4', 'hoard', { style: 'sack' }, { look: 'sack' }],
  ['0x02000EC4', 'hoard', { style: 'pack' }, { look: 'pack' }],
  // The holiday decorations (holiday.mjs), in the crisp look the developer chose (2026-11-28).
  ['0x0200176A', 'xmasTree', { style: 'crisp' }],
  ['0x02001769', 'presents', { style: 'crisp' }],
  ['0x02000E8D', 'orb', { style: 'crisp' }],
  ['0x0200165F', 'strand', { style: 'crisp' }],
  ['0x02000BCA', 'wreath', { style: 'crisp' }],
  ['0x01003F5A', 'wreath', { style: 'crisp' }],
  // The sleeping mat and the bedroll, each under its setup and under the graphics object placed alone;
  // a floor prop seen by the dozen, so its levels step down within a room's length.
  ['0x02000270', 'bedMat', {}, { seed: 7741, distances: [8, 20, 45] }],
  ['0x01000C00', 'bedMat', {}, { seed: 7741, distances: [8, 20, 45] }],
  ['0x02000277', 'bedRoll', {}, { seed: 7753, distances: [6, 15, 35] }],
  ['0x01000C02', 'bedRoll', {}, { seed: 7753, distances: [6, 15, 35] }],
  // The flowering mounds and blade tufts of End of Retail's Halaetan Isles, some 30,000 of them, so
  // their levels step down within a stone's throw.
  ['0x02001293', 'mound', { across: 1.7, tall: 0.71, sink: 0.24, leaves: MOUND, heart: MOUND_HEART, bloom: 'Gen_Bloom_Violet.png' }, { distances: [15, 35, 80] }],
  ['0x02001294', 'mound', { across: 1.7, tall: 0.53, sink: 0.08, leaves: MOUND, heart: MOUND_HEART, bloom: 'Gen_Bloom_Gold.png' }, { distances: [15, 35, 80] }],
  ['0x02001292', 'sprout', { across: 0.55, tall: 0.64, blades: 13, leaf: [0.24, 0.64, 0.12, 1] }, { distances: [12, 30, 60] }],
  // The Town Network's clipped topiaries, three tiers to a point as retail's, there alone (`local`, a [[variant.local]]).
  ['0x02001967', 'topiary', { across: 0.5, tall: 1.51, tiers: [[0.5, 0.3, 0.3, 0.25], [0.93, 0.23, 0.23, 0.2], [1.24, 0.2, 0.27, 0.16]], trunk: 0.05, bark: BROWN, leaves: TOPIARY, heart: TOPIARY_HEART, leaf: 0.06, thick: 3.5, cover: 1.25 }, { local: ['0x0007'], distances: [12, 30, 60] }],
  // The treehouse platform (a building's shell, at 2B12 and on the canopy trees at F681 and F682): a round deck
  // of logs over retail's 12-sided one, its walking surface and rim where retail's are.
  ['0x01002C94', 'logDeck', { deck: 11.8, hole: 3.1, rim: 12.05, lip: 0.11, lashings: [-8.5, -4.8, 0, 4.8, 8.5], braces: [0, 90, 180, 270], tall: 1 }, { distances: [40, 120, 300] }],
  // Oolutanga's rope walkways between its platforms: logs laid across to match the deck, their tops where
  // retail's slats are, on stringers, with log posts and rope rails where retail's are. The pieces meet end to
  // end, turned, so each builds half of every joint: a header, a sleeper and lashed posts.
  ['0x02000E58', 'logBridge', { walk: [[-6, 0], [-5.5, 0], [-4.2, -0.12], [-3.05, -0.24], [-1.76, -0.37], [-0.6, -0.48], [6, -0.48]], posts: [[-5.7, 4.2], [0, 0.7], [5.7, 0.69]], rails: [[[-5.7, 2.6], [0, 0.45], [5.7, 0.41]], [[-5.7, 0.49], [0, -0.18], [5.7, -0.29]]], joins: [[6, 1]], tall: 1 }, { distances: [30, 90, 200] }],
  // The short piece between two long ones, its joints reaching over the gaps retail leaves either side of it.
  ['0x02000E5B', 'logBridge', { walk: [[-1, -0.48], [1, -0.48]], posts: [[-0.83, 0.69], [0.83, 0.69]], rails: [[[-0.83, 0.41], [0.83, 0.41]], [[-0.83, -0.29], [0.83, -0.29]]], joins: [[-1.13, -1], [1.13, 1]], tall: 1 }, { distances: [30, 90, 200] }],
  // End of Retail's swamp cattails and dry reed tufts (some 18,000 and 6,700), at retail's middles.
  ['0x020003D3', 'cattails', { across: 5, long: 8, tall: 5.6, at: [-1, 0] }, { distances: [20, 50, 110] }],
  ['0x020003F7', 'dryTuft', { across: 2.9, tall: 2.25, at: [0.4, 0] }, { distances: [12, 30, 70] }],
  // End of Retail's meadow flowers, some 618,000 of them: the pink umbels, the tall bush in violet and in
  // gold, and the orange and yellow flowers low in the grass. The first three share ids with older plants.
  ['0x020007A2', 'umbels', { across: 0.89, tall: 0.72 }, { ...EOR, distances: [8, 22, 50] }],
  ['0x020007A3', 'bower', { across: 0.6, tall: 0.99, leaves: HOLLY, heart: HOLLY_HEART, bloom: 'Gen_Bloom_Violet.png' }, { ...EOR, distances: [10, 25, 55] }],
  ['0x020007A4', 'bower', { across: 0.6, tall: 0.93, leaves: HOLLY, heart: HOLLY_HEART, bloom: 'Gen_Bloom_Gold.png' }, { ...EOR, distances: [10, 25, 55], seed: 47351 }],
  ['0x020007A5', 'freckle', { across: 0.46, tall: 0.14, petal: 'Gen_Petal_Tiger.png', heart: [0.5, 0.74, 0.14, 1] }, { distances: [8, 20, 45] }],
  ['0x020007A6', 'freckle', { across: 0.46, tall: 0.14, petal: 'Gen_Petal_Lemon.png', heart: [0.86, 0.32, 0.08, 1] }, { distances: [8, 20, 45] }],
  // End of Retail's other plants, each leaf and stem where retail's is: [foot (east, north, up), degrees from
  // east toward north, its rise and reach, its width]. The small fern and the large one, some 500,000 of them.
  ['0x02001063', 'bracken', { tall: 0.6, leaves: FERN_SMALL, more: 3, rows: 5 }, { distances: [8, 20, 45] }],
  ['0x02001064', 'bracken', { tall: 1.6, leaves: FERN_LARGE, more: 6, stalks: 0.02 }, { distances: [14, 35, 80] }],
  ['0x02001067', 'bracken', { tall: 1.6, leaves: FERN_LARGE, more: 6, stalks: 0.02 }, { distances: [14, 35, 80], seed: 24197 }],
  // End of Retail's ferns under the ids of 1999's and 2005's: one great upright leaf, and a spreading clump.
  ['0x02000253', 'bracken', { tall: 2.2, leaves: FERN_LONE, more: 2, stalks: 0.02, rows: 7 }, { ...EOR, distances: [14, 35, 80] }],
  ['0x01000B74', 'bracken', { tall: 2.2, leaves: FERN_LONE, more: 2, stalks: 0.02, rows: 7 }, { ...EOR, distances: [14, 35, 80], seed: 24459 }],
  ['0x02000254', 'bracken', { tall: 1.25, leaves: FERN_CLUMP, more: 7, stalks: 0.02 }, { ...EOR, distances: [14, 35, 80] }],
  ['0x01000B78', 'bracken', { tall: 1.25, leaves: FERN_CLUMP, more: 7, stalks: 0.02 }, { ...EOR, distances: [14, 35, 80], seed: 24721 }],
  ['0x02001C37', 'fernBank', { tall: 2, mounds: [[0.38, -4.02, 3.6, 4.9, -0.64, 0.6], [0.58, 3.42, 2.55, 5.75, -0.44, 0.8]], picture: 'Gen_Ivy.png', heart: [0.6, 0.62, 0.6, 1], twigs: 0, ferns: BANK_FERNS, rows: 4 }, { distances: [30, 80, 160] }],
  // The lily pads: at 4 triangles in retail, 18 near and then 8.
  ['0x020003D1', 'lilyPad', { across: 2, tall: 0.07 }, { distances: [12, 30, 70] }],
  ['0x020003D2', 'lilyPad', { across: 2, tall: 0.07, petals: 'Gen_Petal_Ivory.png' }, { distances: [12, 30, 70] }],
  ['0x02001964', 'lotus', { across: 0.24, tall: 0.036, petal: 'Gen_Petal_Lilac.png', stamen: [1, 1, 1, 1], royal: true, stem: 0.1 }, { distances: [4, 10, 25] }],
  ['0x020003F8', 'posy', { across: 1, tall: 1.3 }, { distances: [12, 30, 70] }],
  ['0x010032CD', 'reedClump', { across: 1, deep: 0.8, tall: 2, picture: 'Gen_Red_Reeds.png', strips: 11, cross: 4, lean: 0.12, wide: 0.6 }, { distances: [14, 35, 80] }],
  ['0x010032C9', 'reedClump', { across: 1, deep: 0.8, tall: 1.95, picture: 'Gen_Brown_Reeds.png', strips: 5, cross: 1, lean: 0.16, wide: 0.6, open: 0.3, heads: 4, tail: [0.35, 0.3, 0.3, 1] }, { distances: [14, 35, 80] }],
  ['0x020010CA', 'reedClump', { across: 0.8, deep: 0.7, tall: 0.36, picture: 'Gen_Brush.png', strips: 18, cross: 10, lean: 0.3, wide: 0.46, open: 0.75, sink: 0.03 }, { distances: [8, 20, 45] }],
  // The marsh grass Holtburg's edge grows in, three tufts and a long bed with cattails.
  ['0x01003888', 'marsh', { tall: 5, spots: [[-3.1, 0.9, 3.2], [-1.6, 2.3, 4.7], [-0.9, 0.1, 5.2], [1.2, -0.6, 5.1]], strips: 6, spread: 0.62, sink: 0.6 }, { distances: [20, 50, 110] }],
  ['0x01003889', 'marsh', { tall: 3.4, spots: [[-2.3, -4, 3.2], [-1.3, -1.9, 3.3], [-2.1, 0, 2.7], [0.8, -0.3, 3.3], [-1.2, 1.9, 3.3], [0, 3.9, 3.2]], strips: 4, spread: 0.95, sink: 0.15, heads: 5 }, { distances: [20, 50, 110] }],
  ['0x0200009E', 'broadleaf', { tall: 1.53, leaves: [28, 90, 152, 208, 270, 332].map((az) => [[0, 0, 0], az, { reach: 1.46, peak: 1.06, at: 0.86, tip: 0.84 }, 0.44]).concat([0, 62, 118, 180, 242, 298].map((az) => [[0, 0, 0], az, { reach: 1.2, peak: 1.5, at: 0.66, tip: 1.3 }, 0.42])) }, { distances: [14, 35, 80] }],
  ['0x020001DF', 'broadleaf', { tall: 0.14, leaves: [90, 210, 330].map((az) => [[0, 0, 0.012], az, { reach: 0.56, peak: 0.13, at: 0.3, tip: 0.05 }, 0.52]), rows: 2, fold: 0.01 }, { distances: [10, 25, 55] }],
  ['0x020007BF', 'broadleaf', { tall: 6.1, picture: 'Gen_Banded.png', rows: 7, fold: 0.12, trunk: [[-0.3, 0.44], [0, 0.42], [0.9, 0.52], [1.8, 0.6], [2.8, 0.52], [3.7, 0.4], [4.5, 0.24], [4.75, 0.02]], bark: [0.3, 0.32, 0.13, 1],
    leaves: [[150, 4.25, -4.1], [270, 4.5, -3.9], [210, 4.05, -3.8], [30, 4.8, -3.4], [330, 5.4, -2.8], [90, 3.8, -2]].map(([az, reach, tip]) => [[0, 0, 4.5], az, { reach, peak: 1.5, at: 1.7, tip }, 1.9]).concat([60, 180, 300].map((az) => [[0, 0, 4.5], az, { reach: 3, peak: 1.65, at: 1.4, tip: -0.6 }, 1.4])) }, { distances: [25, 60, 150] }],
  ['0x01000A6F', 'broadleaf', { tall: 1.86, picture: 'Gen_Climber.png', normal: null, rough: 0.55, rows: 3, fold: 0.1, leaves: [[90, 0.92, 1.8], [270, 0.92, 1.84], [0, 0.6, 1.5], [180, 0.6, 1.62], [45, 0.42, 1.76]].map(([az, reach, peak]) => [[0, 0, -0.03], az, { reach, peak, at: reach, tip: peak }, 0.86]) }, { distances: [12, 30, 70] }],
  ['0x020003F9', 'standing', { across: 0.98, tall: 2.09, picture: 'Gen_Vinestalk.png' }, { distances: [14, 35, 80] }],
  ['0x02001135', 'parasolTree', { across: 5.5, tall: 6.67, trunk: [[-0.04, 0, -0.35], [0.02, 0, 0.44], [0.08, -0.14, 2.14], [-0.1, -0.24, 3.6], [0.2, 0.2, 5.2], [0.64, 0.71, 6.67]], girth: [0.38, 0.23, 0.07], ribs: [[1.94, 2.38, 4.69], [-0.65, 2.38, 4.69], [3.19, 0.17, 4.97], [-1.9, 0.17, 4.97], [1.89, -2.05, 5.23], [-0.6, -2.05, 5.23]], bark: [1, 1, 1, 1], skin: [1, 1, 1, 1] }, { distances: [20, 50, 120] }],
  // The sunflower, and the frost flower of the same build.
  ['0x02000C85', 'bigFlower', { tall: 1.13, head: [-0.155, 1.13], petal: 'Gen_Petal_Sun.png', rings: [{ n: 17, long: 0.165, wide: 0.042, cup: 0.12 }, { n: 15, long: 0.148, wide: 0.042, cup: 0.3, turn: 0.5 }], disc: [0.098, 0.034, { color: 'Gen_SunDisc.png' }], leaf: 'Gen_Canna.png', leafTint: [1.4, 1, 0.45, 1],
    leaves: [[[0, 0, 0.55], 20, { reach: 0.24, peak: 0.3, at: 0.17, tip: 0.24 }, 0.14], [[0, 0, 0.6], 165, { reach: 0.23, peak: 0.26, at: 0.16, tip: 0.18 }, 0.13]], stem: 0.026, stemLook: { color: 'Gen_Stem.png', normal: 'Gen_Grit_Normal.png', tint: [0.09, 0.3, 0.06, 1] }, mound: 0.13, moundLook: { color: 'Gen_Hay.png', tint: [0.5, 0.36, 0.2, 1] } }, { distances: [8, 20, 45] }],
  ['0x02000E8F', 'bigFlower', { tall: 1.14, head: [-0.17, 1.14], petal: 'Gen_Petal_Frost.png', rings: [{ n: 8, long: 0.19, wide: 0.08, cup: 0.14 }, { n: 8, long: 0.12, wide: 0.06, cup: 0.4, turn: 0.5 }], disc: [0.05, 0.022, { color: 'Gen_FrostDisc.png', rough: 0.4 }], leaf: 'Gen_Frostleaf.png', leafTint: [0.85, 1, 1, 1],
    leaves: [[[0, 0, 0.53], 45, { reach: 0.26, peak: 0.32, at: 0.26, tip: 0.32 }, 0.13], [[0, 0, 0.56], 165, { reach: 0.2, peak: 0.29, at: 0.2, tip: 0.29 }, 0.12], [[0, 0, 0.4], 262, { reach: 0.25, peak: 0.1, at: 0.14, tip: 0.05 }, 0.11], [[0, 0, 0.09], -4, { reach: 0.35, peak: 0.17, at: 0.2, tip: 0.02 }, 0.12], [[0, 0, 0.1], 182, { reach: 0.33, peak: 0.23, at: 0.22, tip: 0.12 }, 0.12]], stem: 0.024, stemLook: { color: 'Gen_Ice.png', tint: [0.62, 1, 1, 1], rough: 0.35 }, mound: 0.13, moundLook: { color: 'Gen_Ice.png', tint: [0.34, 0.8, 1, 1], rough: 0.4 } }, { distances: [8, 20, 45] }],
  ['0x02000C6E', 'freckle', { across: 0.45, tall: 0.12, petal: 'Gen_Petal_Fuchsia.png', heart: [0.86, 0.3, 0.05, 1] }, { distances: [8, 20, 45] }],
  // Two bouquets standing to face south, as retail stands them.
  ['0x02000C72', 'bouquet', { across: 1, tall: 0.96, size: 0.5, flowers: [[-0.22, -0.09, 0.24, 'Tiger'], [-0.03, -0.08, -0.05, 'Tiger'], [0.21, -0.08, 0.27, 'Tiger'], [0.21, -0.1, 0.05, 'Lemon'], [-0.02, -0.08, 0.36, 'Lemon'], [-0.18, -0.1, 0.05, 'Lemon'], [-0.01, -0.18, 0.14, 'Fuchsia']], wrap: [[-0.3, 0.03, 0.15, 172, 0.42, 0.42], [0.01, 0.05, 0.43, 88, 0.42, 0.42], [0.3, 0.04, 0.12, 8, 0.42, 0.42], [0, 0.06, -0.13, 270, 0.42, 0.42]] }, { distances: [8, 20, 45] }],
  ['0x02000C73', 'bouquet', { across: 1, tall: 0.96, size: 0.46, flowers: [[-0.17, 0.02, 0.02, 'Tiger'], [0.22, 0.03, 0.26, 'Tiger'], [0.19, 0.01, 0.01, 'Lemon'], [-0.13, 0.03, 0.31, 'Lemon'], [0, -0.09, 0.14, 'Fuchsia']], wrap: [[-0.28, 0.12, 0.15, 172, 0.42, 0.42], [0.02, 0.14, 0.43, 88, 0.42, 0.42], [0.32, 0.13, 0.12, 8, 0.42, 0.42], [0.02, 0.15, -0.13, 270, 0.42, 0.42]] }, { distances: [8, 20, 45] }],
  // The watching plant, which retail stands four metres west of its own origin.
  ['0x020004B0', 'watcher', { across: 0.5, reach: 0.34, tall: 0.09, at: [-4, 0, 0] }, { distances: [6, 15, 35] }],
  ['0x01000DF0', 'fallen', { across: 0.42, tall: 0.03, picture: 'Gen_Fallen.png' }, { distances: [8, 20, 45] }],
];
// Each level: the share of its sides and rows kept, of its leaves kept, and how much those grow.
const SHAPE_LEVELS = [
  { seg: 1, keep: 1, grow: 1 },
  { seg: 0.65, keep: 0.6, grow: 1.5 },
  { seg: 0.42, keep: 0.36, grow: 2.4 },
  { seg: 0.28, keep: 0.2, grow: 4 },
];

const TREE_LEVELS = [
  { detail: {}, distance: 60 },
  { detail: { sectionStride: 2, segmentFactor: 0.75, leafStride: 2, leafScale: 1.25 }, distance: 180 },
  { detail: { sectionStride: 3, segmentFactor: 0.5, leafStride: 3, leafScale: 1.7, billboard: 'single' }, distance: 500 },
  { detail: { sectionStride: 8, segmentFactor: 0.25, leafStride: 9, leafScale: 3.0, billboard: 'single' } },
];

// The grass's tint: over foliage.py's grass picture, the original game's olive grassland.
const GREENS = [0.8, 0.66, 0.34, 1];
// Each kind of ground cover. Grounds: 1 Grassland, 3 LushGrass, 4 Marsh, 9 PatchyGrassland,
// 21 forestfloor, 28 Moss, 29 DarkMoss. Afterward `clump_cover.py <pack> grass 4 3 2` makes each
// grass plant a clump of tufts.
const COVER = [
  { name: 'grass', source: 'Grass_Common_Tall', tall: 0.5, tint: GREENS, ground: [1, 3, 9, 28], density: 2.5, scale: [0.7, 1.3], reach: 38 },
  { name: 'wispy', source: 'Grass_Wispy_Tall', tall: 0.7, tint: GREENS, ground: [1, 3, 4, 9], density: 0.3, scale: [0.7, 1.3], reach: 38 },
  { name: 'floor', source: 'Grass_Common_Short', tall: 0.3, tint: [0.42, 0.5, 0.3, 1], ground: [21, 29], density: 1.6, scale: [0.7, 1.3], reach: 32 },
  { name: 'clover', source: 'Clover_1', tall: 0.22, tint: [0.85, 0.95, 0.6, 1], ground: [3, 21, 28], density: 0.2, scale: [0.7, 1.4], reach: 30 },
  { name: 'fern', source: 'Fern_1', tall: 0.42, tint: [1, 1, 0.8, 1], ground: [3, 21, 29], density: 0.1, scale: [0.7, 1.4], reach: 45 },
  { name: 'flowers', source: 'Flower_3_Group', tall: 0.5, tint: [0.85, 0.85, 0.75, 1], ground: [1, 3], density: 0.012, scale: [0.8, 1.2], reach: 40 },
];
// The share of a plant's blades each of its levels keeps, and how far along its reach each ends.
const COVER_LEVELS = [
  { keep: 1, reach: 0.35 },
  { keep: 0.5, reach: 0.65 },
  { keep: 0.22, reach: 1 },
];

const CREDITS = {
  shape: 'author = "Generated by shapes.mjs; leaves by Quaternius; bark by ambientCG"\ntool = "shapes.mjs"\nlicense = "MIT; leaves and bark CC0-1.0"\n',
  // A shape drawn with ambientCG's bark and pictures made in shapes.mjs.
  logs: 'author = "Generated by shapes.mjs; bark by ambientCG"\ntool = "shapes.mjs"\nlicense = "CC0-1.0"\n',
  // A shape drawn only with pictures made in shapes.mjs.
  made: 'author = "Generated by shapes.mjs"\ntool = "shapes.mjs"\nlicense = "CC0-1.0"\n',
  // A pack tree dressed by holiday.mjs.
  dressed: 'author = "EZ-Tree by Daniel Greenheck; bark by ambientCG; decorations generated by holiday.mjs"\ntool = "EZ-Tree, fitted to the retail sizes by gen_pack.mjs; holiday.mjs"\nlicense = "MIT; bark CC0-1.0"\n',
  // The holiday decorations, drawn only with pictures made in holiday.mjs.
  // A rock drawn by boulders.py and rockgen.py with bushes of EZ-Tree's leaves.
  // The same rock with ferns drawn in shapes.mjs.
  rockFern: 'author = "Generated by boulders.py, rockgen.py and shapes.mjs"\ntool = "boulders.py, rockgen.py, gen_pack.mjs"\nlicense = "CC0-1.0"\n',
  rockBush: 'author = "Generated by boulders.py, rockgen.py and shapes.mjs; leaves from EZ-Tree by Daniel Greenheck"\ntool = "boulders.py, rockgen.py, gen_pack.mjs"\nlicense = "MIT; rock CC0-1.0"\n',
  // A shape drawn with EZ-Tree's leaves and pictures made in shapes.mjs.
  mound: 'author = "Generated by shapes.mjs; leaves from EZ-Tree by Daniel Greenheck"\ntool = "shapes.mjs"\nlicense = "MIT"\n',
  // A shape drawn with EZ-Tree's leaves and ambientCG's bark.
  leafy: 'author = "Generated by shapes.mjs; leaves from EZ-Tree by Daniel Greenheck; bark by ambientCG"\ntool = "shapes.mjs"\nlicense = "MIT; bark CC0-1.0"\n',
  holiday: 'author = "Generated by holiday.mjs"\ntool = "holiday.mjs"\nlicense = "CC0-1.0"\n',
  tree: 'author = "EZ-Tree by Daniel Greenheck; bark by ambientCG"\ntool = "EZ-Tree, fitted to the retail sizes by gen_pack.mjs"\nlicense = "MIT; bark CC0-1.0"\n',
  cover: 'author = "Quaternius"\ntool = "Stylized Nature MegaKit, reduced by gen_pack.mjs"\nlicense = "CC0-1.0"\n',
};

const used = new Set();

function material(name, m, opaque) {
  used.add(m.color);
  if (m.normal) used.add(m.normal);
  if (m.orm) used.add(m.orm);
  return {
    name,
    m,
    json: {
      name,
      doubleSided: true,
      ...(opaque ? {} : { alphaMode: 'MASK', alphaCutoff: m.cutoff ?? 0.2 }),
      // A bulb glows in its own colour: Pyreal 0.4.1 draws it self-lit, older readers plain.
      ...(m.emissive ? { emissiveFactor: m.emissive } : m.glow ? { emissiveFactor: [m.glow, m.glow, m.glow] } : {}),
      pbrMetallicRoughness: {
        baseColorTexture: { index: 0 },
        baseColorFactor: m.tint,
        metallicFactor: m.metal ?? 0.0,
        roughnessFactor: m.rough ?? 1.0,
      },
    },
  };
}

// Write `parts` ({ material, position, normal, uv, color?, index }) as a glTF file `name`.
function write(name, parts) {
  const chunks = [];
  const views = [];
  const accessors = [];
  let bytes = 0;
  const add = (array, target, type, componentType, extra = {}) => {
    const b = Buffer.from(array.buffer, array.byteOffset, array.byteLength);
    const pad = (4 - (b.length % 4)) % 4;
    views.push({ buffer: 0, byteOffset: bytes, byteLength: b.length, target });
    chunks.push(b, Buffer.alloc(pad));
    bytes += b.length + pad;
    const count = array.length / { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[type];
    accessors.push({ bufferView: views.length - 1, componentType, count, type, ...extra });
    return accessors.length - 1;
  };
  const images = [];
  const picture = (file) => {
    if (!images.includes(file)) images.push(file);
    return { index: images.indexOf(file) };
  };
  const materials = [];
  const primitives = parts.filter((p) => p.index.length > 0).map((p) => {
    const min = [Infinity, Infinity, Infinity];
    const max = [-Infinity, -Infinity, -Infinity];
    for (let i = 0; i < p.position.length; i += 3) {
      for (let k = 0; k < 3; k++) {
        min[k] = Math.min(min[k], p.position[i + k]);
        max[k] = Math.max(max[k], p.position[i + k]);
      }
    }
    const json = structuredClone(p.material.json);
    json.pbrMetallicRoughness.baseColorTexture = picture(p.material.m.color);
    if (p.material.m.normal) json.normalTexture = { ...picture(p.material.m.normal), scale: 1.3 };
    // Occlusion in red and roughness in green, one picture for both as glTF allows.
    if (p.material.m.orm) {
      json.pbrMetallicRoughness.metallicRoughnessTexture = picture(p.material.m.orm);
      json.occlusionTexture = picture(p.material.m.orm);
    }
    materials.push(json);
    const attributes = {
      POSITION: add(p.position, 34962, 'VEC3', 5126, { min, max }),
      NORMAL: add(p.normal, 34962, 'VEC3', 5126),
      TEXCOORD_0: add(p.uv, 34962, 'VEC2', 5126),
    };
    if (p.color) attributes.COLOR_0 = add(p.color, 34962, 'VEC4', 5126);
    return {
      material: materials.length - 1,
      attributes,
      indices: add(p.index, 34963, 'SCALAR', 5125),
    };
  });
  const doc = {
    asset: { version: '2.0', generator: 'gen_pack.mjs' },
    scene: 0,
    scenes: [{ nodes: [0] }],
    nodes: [{ mesh: 0 }],
    meshes: [{ primitives }],
    materials,
    images: images.map((uri) => ({ uri })),
    textures: images.map((_, source) => ({ source })),
    buffers: [{ uri: `${name}.bin`, byteLength: bytes }],
    bufferViews: views,
    accessors,
  };
  fs.writeFileSync(path.join(out, `${name}.bin`), Buffer.concat(chunks));
  fs.writeFileSync(path.join(out, `${name}.gltf`), JSON.stringify(doc, null, 1));
  return primitives.reduce((sum, p) => sum + accessors[p.indices].count / 3, 0);
}

function conifer(tall, across, trunk, seed, start = START, older = false, floor, children, wider = 0.46) {
  const o = structuredClone(pine);
  o.seed = seed;
  o.bark.textured = false;
  o.bark.textureScale = { x: 4, y: 1 };
  o.branch.length[0] = tall;
  o.branch.length[1] = across / 2 / SWEEP / (1 - start);
  o.branch.radius[0] = trunk;
  o.branch.radius[1] = Math.max(0.06, trunk * 0.18);
  o.branch.children[0] = Math.round(Math.max(28, tall * 3));
  o.branch.start[1] = start;
  o.branch.angle[1] = ANGLE;
  o.branch.sections[0] = Math.max(4, Math.round(tall / 3.4));
  o.branch.sections[1] = 4;
  o.branch.segments[0] = 12;
  o.branch.segments[1] = 4;
  // Needles all along each branch, as thick as retail's crowns; the older models keep their own.
  o.leaves.count = older ? (tall < 10 ? 10 : 13) : tall < 10 ? 15 : 20;
  if (!older) o.leaves.start = 0;
  o.leaves.size = Math.min(2.2, Math.max(0.7, across * 0.13));
  // A crown with a floor read from retail's: more, shorter-needled branches from that floor up, so the
  // needles close into a cone where fewer, larger tufts read as a spiral up the trunk.
  // Its cone is as wide as retail's, `wider` of its height, and its branches near level.
  if (floor !== undefined) {
    const wide = Math.min(across, tall * wider);
    o.branch.start[1] = floor;
    o.branch.angle[1] = 96;
    o.branch.length[1] = wide / 2 / (1 - floor);
    o.branch.children[0] = children ?? Math.round(Math.max(48, tall * 4.5));
    o.leaves.count = tall < 15 ? 22 : 18;
    o.leaves.size = Math.min(2.4, Math.max(0.7, wide * 0.16));
  }
  return o;
}

// A generated tree's two parts, flared at the foot and sunk into the ground; a tree `fit` to
// `across` by `tall` is stretched to it.
function treeParts(geometry, bark, leaves, flareTall, fit, level, seed, under, trim) {
  const of = (g, m, flare) => ({
    material: m,
    position: Float32Array.from(g.getAttribute('position').array),
    normal: Float32Array.from(g.getAttribute('normal').array),
    uv: Float32Array.from(g.getAttribute('uv').array),
    index: Uint32Array.from(g.index.array),
    flare,
  });
  const parts = [of(geometry.branches, bark, true), of(geometry.leaves, leaves, false)];
  if (parts[0].position.length / 3 > 65535 || parts[1].position.length / 3 > 65535) {
    throw new Error('too many vertices for EZ-Tree\'s indices');
  }
  const stretch = fit ? fitting(parts, fit) : [1, 1, 1];
  let high = 0;
  let footR = 0;
  for (let i = 0; i < parts[0].position.length; i += 3) {
    high = Math.max(high, parts[0].position[i + 1] * stretch[1]);
  }
  for (let i = 0; i < parts[0].position.length; i += 3) {
    if (parts[0].position[i + 1] * stretch[1] < high * 0.02) {
      footR = Math.max(footR, Math.hypot(parts[0].position[i] * stretch[0], parts[0].position[i + 2] * stretch[2]));
    }
  }
  for (const p of parts) {
    for (let i = 0; i < p.position.length; i += 3) {
      for (let k = 0; k < 3; k++) p.position[i + k] *= stretch[k];
      const up = p.flare ? Math.max(0, 1 - p.position[i + 1] / flareTall) : 0;
      p.position[i] *= 1 + FLARE * up * up;
      p.position[i + 2] *= 1 + FLARE * up * up;
      p.position[i + 1] -= SINK;
    }
    // three.js counts a picture's second coordinate from its foot, glTF from its top.
    for (let i = 1; i < p.uv.length; i += 2) p.uv[i] = 1 - p.uv[i];
  }
  if (trim) {
    parts[1] = cone(parts[1], high, trim);
    parts[0] = pruned(parts[0], high, trim.floor, Math.max(0.3, footR * 1.3));
  }
  if (under) parts.push(...snowOn(parts.splice(1, 1)[0], high, seed, under, trim?.snowy ?? 0));
  // Sized from the trunk under its flare, so the flare is not spread twice.
  const ball = shapes.footMesh(Math.max(0.12, footR / (1 + FLARE)), [1, 0.65, 0.42, 0.28][level], seed);
  // The root ball drawn in to the trunk it stands under, so the two meet with no ledge.
  shapes.seatFoot(ball, 0, parts[0].position, parts[0].index);
  parts.push({
    material: trim?.foot ?? bark,
    position: Float32Array.from(ball.position),
    normal: Float32Array.from(ball.normal),
    uv: Float32Array.from(ball.uv),
    index: Uint32Array.from(ball.index),
  });
  return parts;
}

// A conifer's cards shaped to a cone: each grown a little at the foot of the crown and shrunk toward
// its top by `taper`, so it ends in a point, and none reaching under `floor` of its height.
function cone(part, high, { floor = 0, taper = 1 }) {
  const n = part.position.length / 3;
  const gone = new Uint8Array(Math.ceil(n / 4));
  for (let q = 0; q < gone.length; q++) {
    const c = [0, 0, 0];
    const k = Math.min(4, n - q * 4);
    for (let v = 0; v < k; v++) for (let a = 0; a < 3; a++) c[a] += part.position[(q * 4 + v) * 3 + a] / k;
    const up = (c[1] + SINK) / high;
    const s = 1.2 - taper * Math.max(0, Math.min(1, up)) ** 1.3;
    let low = Infinity;
    for (let v = 0; v < k; v++) for (let a = 0; a < 3; a++) {
      const i = (q * 4 + v) * 3 + a;
      part.position[i] = c[a] + (part.position[i] - c[a]) * s;
      if (a === 1) low = Math.min(low, (part.position[i] + SINK) / high);
    }
    if (low < floor) gone[q] = 1;
  }
  const index = [];
  for (let t = 0; t < part.index.length; t += 3) {
    if (!gone[Math.floor(part.index[t] / 4)]) index.push(part.index[t], part.index[t + 1], part.index[t + 2]);
  }
  return { ...part, index: Uint32Array.from(index) };
}

// The wood under a crown's floor cut away but for the trunk, so no bare branch hangs below it.
function pruned(part, high, floor, trunk) {
  const keep = (v) => (part.position[v * 3 + 1] + SINK) / high >= floor * 0.95 || Math.hypot(part.position[v * 3], part.position[v * 3 + 2]) < trunk;
  const index = [];
  for (let t = 0; t < part.index.length; t += 3) {
    if (keep(part.index[t]) || keep(part.index[t + 1]) || keep(part.index[t + 2])) index.push(part.index[t], part.index[t + 1], part.index[t + 2]);
  }
  return { ...part, index: Uint32Array.from(index) };
}

// A conifer's cards as two parts, since the client draws no vertex colours: snow on a share of them,
// rising toward the top of the tree, and bare needles on the rest; `more` adds to the share.
function snowOn(part, high, seed, under, more = 0) {
  const random = shapes.seeded(seed);
  const n = part.position.length / 3;
  const snowy = new Uint8Array(Math.ceil(n / 4));
  for (let q = 0; q < snowy.length; q++) {
    let y = 0;
    for (let v = 0; v < 4; v++) y += part.position[(Math.min(n - 1, q * 4 + v)) * 3 + 1] / 4;
    snowy[q] = random() < Math.max(0.3, Math.min(0.95, 0.35 + more + (y / high) * 0.5)) ? 1 : 0;
  }
  const split = (want, material) => {
    const remap = new Map();
    const index = [];
    for (let t = 0; t < part.index.length; t += 3) {
      if (snowy[Math.floor(part.index[t] / 4)] !== want) continue;
      for (let k = 0; k < 3; k++) {
        const v = part.index[t + k];
        if (!remap.has(v)) remap.set(v, remap.size);
        index.push(remap.get(v));
      }
    }
    const pick = (array, width) => {
      const out = new Float32Array(remap.size * width);
      for (const [from, to] of remap) for (let k = 0; k < width; k++) out[to * width + k] = array[from * width + k];
      return out;
    };
    return { material, position: pick(part.position, 3), normal: pick(part.normal, 3), uv: pick(part.uv, 2), index: Uint32Array.from(index) };
  };
  return [split(0, under), split(1, part.material)];
}

function fitting(parts, [across, tall]) {
  const lo = [Infinity, Infinity, Infinity];
  const hi = [-Infinity, -Infinity, -Infinity];
  for (const p of parts) {
    for (let i = 0; i < p.position.length; i += 3) {
      for (let k = 0; k < 3; k++) {
        lo[k] = Math.min(lo[k], p.position[i + k]);
        hi[k] = Math.max(hi[k], p.position[i + k]);
      }
    }
  }
  const wide = (hi[0] - lo[0] + hi[2] - lo[2]) / 2;
  return [across / wide, tall / hi[1], across / wide];
}

function buildTree(id, options, barkLook, leafLook, flareTall, fit, trunk, seed = 1, trim) {
  let tree = new Tree();
  tree.options.copy(options);
  if (trunk) {
    // Stretching it to the retail size stretches its trunk: grow it so the trunk comes out right.
    const g = tree.createGeometry({});
    const measured = { position: g.branches.getAttribute('position').array };
    const leaves = { position: g.leaves.getAttribute('position').array };
    const [across] = fitting([measured, leaves], fit);
    const grown = structuredClone(options);
    grown.branch.radius[0] = trunk / across;
    tree = new Tree();
    tree.options.copy(grown);
  }
  const bark = material('Bark', barkLook, true);
  const leaves = material('Leaves', leafLook, false);
  const under = leafLook.snow ? material('Needles', leafLook.snow, false) : null;
  const how = trim && { ...trim, foot: trim.snowFoot ? material('Snow', SNOW_FOOT, true) : undefined };
  // A group grows more trees from other seeds, each scaled and moved: [x, z, scale].
  const others = (trim?.group ?? []).map(([x, z, k], g) => {
    const t = new Tree();
    t.options.copy({ ...structuredClone(tree.options), seed: tree.options.seed + 31 * (g + 1) });
    return { t, x, z, k };
  });
  const files = [];
  const counts = TREE_LEVELS.map((level, i) => {
    const name = `${id}_lod${i}`;
    files.push(name);
    const parts = treeParts(tree.createGeometry(level.detail), bark, leaves, flareTall, fit, i, seed, under, how);
    for (const { t, x, z, k } of others) {
      for (const p of treeParts(t.createGeometry(level.detail), bark, leaves, flareTall, fit, i, seed, under, how)) {
        for (let v = 0; v < p.position.length; v += 3) {
          p.position[v] = p.position[v] * k + x;
          p.position[v + 1] = (p.position[v + 1] + SINK) * k - SINK;
          p.position[v + 2] = p.position[v + 2] * k + z;
        }
        parts.push(p);
      }
    }
    return write(name, parts);
  });
  console.log(`${id}: ${counts.join(', ')} triangles`);
  return files;
}

// One tube into `wood` along `path`, its radius falling from `from` to `to`: a ring at each point,
// carried along the path so it never twists, shared by the spans either side, its bark running on.
function addRun(wood, path, from, to, sides) {
  const n = path.length;
  const sub = (p, q) => [p[0] - q[0], p[1] - q[1], p[2] - q[2]];
  const unit = (v) => { const l = Math.hypot(...v) || 1; return v.map((x) => x / l); };
  const cross = (p, q) => [p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0]];
  const along = [0];
  for (let k = 1; k < n; k++) along.push(along[k - 1] + Math.hypot(...sub(path[k], path[k - 1])));
  const long = along[n - 1];
  const slope = (to - from) / long;
  const wraps = Math.max(1, Math.round(from * 4));
  const d0 = unit(sub(path[1], path[0]));
  let e = unit(cross(d0, Math.abs(d0[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0]));
  const base = wood.position.length / 3;
  for (let k = 0; k < n; k++) {
    const d = unit(sub(path[Math.min(n - 1, k + 1)], path[Math.max(0, k - 1)]));
    const dot = e[0] * d[0] + e[1] * d[1] + e[2] * d[2];
    e = unit([e[0] - d[0] * dot, e[1] - d[1] * dot, e[2] - d[2] * dot]);
    const f = cross(d, e);
    const r = from + slope * along[k];
    for (let j = 0; j <= sides; j++) {
      const t = (j / sides) * Math.PI * 2;
      const c = [0, 1, 2].map((i) => Math.cos(t) * e[i] + Math.sin(t) * f[i]);
      wood.position.push(path[k][0] + c[0] * r, path[k][1] + c[1] * r, path[k][2] + c[2] * r);
      wood.normal.push(...unit([c[0] - d[0] * slope, c[1] - d[1] * slope, c[2] - d[2] * slope]));
      wood.uv.push((j / sides) * wraps, along[k] / 3.4);
    }
  }
  for (let k = 0; k < n - 1; k++) {
    for (let j = 0; j < sides; j++) {
      const p = base + k * (sides + 1) + j;
      const q = p + sides + 1;
      wood.index.push(p, p + 1, q, p + 1, q + 1, q);
    }
  }
}

// A banyan of one level: a trunk of fused stems, heavy limbs spreading near level under a wide
// flattened crown, and aerial roots dropping from the limbs, the thickest down into the ground.
function banyanParts(across, tall, trunk, seed, level, bark, leaves) {
  let rng = seed >>> 0 || 1;
  const random = () => {
    rng ^= rng << 13;
    rng ^= rng >>> 17;
    rng ^= rng << 5;
    rng >>>= 0;
    return rng / 2 ** 32;
  };
  const wood = { position: [], normal: [], uv: [], index: [] };
  const crown = { position: [], normal: [], uv: [], index: [] };
  // One tube along a smooth curve through `points`, its radius falling from `from` to `to`, with a
  // few rings a span, so a bend leaves no crease across the wood.
  const run = (points, from, to, sides) => {
    const per = sides >= 7 ? 4 : sides >= 5 ? 3 : 1;
    const path = [];
    for (let k = 0; k < points.length - 1; k++) {
      const p0 = points[Math.max(0, k - 1)], p1 = points[k], p2 = points[k + 1], p3 = points[Math.min(points.length - 1, k + 2)];
      for (let s = 0; s < per; s++) {
        const t = s / per;
        path.push([0, 1, 2].map((j) => 0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3)));
      }
    }
    path.push(points[points.length - 1]);
    addRun(wood, path, from, to, sides);
  };
  const stems = level.sides >= 7 ? 9 : level.sides >= 5 ? 5 : 0;
  // With no stems the inner trunk alone is as wide as the trunk.
  const core = BANYAN_GIRTH * (stems ? BANYAN_CORE : 0.7);
  shapes.foot(wood, core, level.sides / 10, seed);
  const fork = tall * 0.5;
  // The stems share the middle's strength, so they lean in and fuse as they rise.
  run([[0, -1, 0], [0, fork * 0.6, 0], [0, fork, 0], [0, tall * 0.72, 0]], core, core * 0.9, level.sides);
  for (let k = 0; k < stems; k++) {
    const a = ((k + random() * 0.6) / Math.max(stems, 1)) * Math.PI * 2;
    const out = BANYAN_GIRTH * (0.58 + random() * 0.2);
    const up = fork * (0.75 + random() * 0.3);
    const at = (r, y) => [Math.cos(a) * r, y, Math.sin(a) * r];
    run([at(out * 1.35, -1), at(out * 0.8, up * 0.3), at(core * 1.2, up * 0.7), at(core * 0.8, up)],
      BANYAN_GIRTH * (0.2 + random() * 0.08), BANYAN_GIRTH * 0.1, Math.max(4, level.sides - 3));
  }
  // The limbs, each rising a little and then running level, with the places roots drop from.
  const anchors = [];
  const limbs = 11;
  for (let k = 0; k < limbs; k++) {
    const a = ((k + random() * 0.7) / limbs) * Math.PI * 2;
    const from = fork * (0.82 + random() * 0.5);
    const long = (across / 2) * (0.62 + random() * 0.34);
    const rise = tall * 0.05 * (0.6 + random());
    const at = (t, side = 0) => [
      Math.cos(a) * long * t - Math.sin(a) * side,
      from + rise * Math.min(1, t * 2.2) - rise * 0.5 * t * t,
      Math.sin(a) * long * t + Math.cos(a) * side,
    ];
    const bend = long * 0.1 * (random() - 0.5);
    const wave = long * 0.05;
    const dip = (p, by) => [p[0], p[1] + wave * by * (random() - 0.3), p[2]];
    const points = [at(0), dip(at(0.25, bend), 1), dip(at(0.5, -bend), 1.4), dip(at(0.75, bend), 1.4), at(1, -bend * 0.5)];
    run(points, Math.min(trunk * 0.42, core * 0.55), trunk * 0.07, Math.max(4, level.sides - 3));
    for (const t of [0.35, 0.55, 0.75, 0.95]) anchors.push({ at: at(t, bend * (0.5 - t)), t });
    if (level.sides < 5) continue;
    // Its side boughs, which the crown hides from most views.
    for (const t of [0.42, 0.7]) {
      const start = at(t);
      const turn = a + (random() < 0.5 ? -1 : 1) * (0.7 + random() * 0.5);
      const reach = long * 0.42 * (0.7 + random() * 0.5);
      const end = [start[0] + Math.cos(turn) * reach, start[1] + rise * 0.3, start[2] + Math.sin(turn) * reach];
      const sag = [(start[0] + end[0]) / 2 + (random() - 0.5) * reach * 0.3, start[1] + rise * (random() - 0.2), (start[2] + end[2]) / 2 + (random() - 0.5) * reach * 0.3];
      run([start, sag, end], trunk * 0.17, trunk * 0.045, 3);
      anchors.push({ at: end, t: t + 0.25 });
      anchors.push({ at: [(start[0] + end[0]) / 2, (start[1] + end[1]) / 2, (start[2] + end[2]) / 2], t });
    }
  }
  // Shuffled, so the roots a lower level keeps stand all round the tree.
  for (let i = anchors.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [anchors[i], anchors[j]] = [anchors[j], anchors[i]];
  }
  const anchor = (k) => anchors[k % anchors.length].at;
  const wander = (p, by) => [p[0] + (random() - 0.5) * by, p[1], p[2] + (random() - 0.5) * by];
  for (let k = 0; k < level.pillars; k++) {
    const top = anchor(k);
    const drop = top[1] + ROOT_SINK;
    const girth = trunk * (0.035 + 0.13 * random() * random());
    const mid = (t) => wander([top[0], top[1] - drop * t, top[2]], trunk * 0.8);
    run([top, mid(0.3), mid(0.65), mid(0.85), wander([top[0], -ROOT_SINK, top[2]], trunk * 0.6)],
      girth * 0.55, girth * 1.25, level.rootSides);
  }
  for (let k = 0; k < level.strands; k++) {
    const top = anchor(level.pillars + k);
    const end = top[1] * (0.18 + random() * 0.6);
    const fall = top[1] - end;
    const mid = (t) => wander([top[0], top[1] - fall * t, top[2]], 0.6);
    run([top, mid(0.5), [top[0], end, top[2]]], 0.05 + random() * 0.05, 0.015, 3);
  }
  // The crown: a flattened dome of crossed leaf cards, thicker toward its top, and a thin skirt of
  // them under its rim.
  const rim = across / 2;
  const low = tall * 0.6;
  const cards = 520;
  for (let c = 0; c < cards; c++) {
    const r = rim * Math.sqrt(random()) * (0.98 + random() * 0.04);
    const a = random() * Math.PI * 2;
    const x = Math.cos(a) * r;
    const z = Math.sin(a) * r;
    const fall = r / rim;
    // Clumps: the surface rises and falls about the crown, so it does not read as one smooth lid.
    const clump = Math.sin(a * 5 + seed) * Math.sin(r * 0.55 + seed) * tall * 0.035;
    const layer = random() < 0.3 ? -tall * (0.05 + random() * 0.09) : 0;
    const cy = tall * 0.97 - (tall * 0.97 - low) * fall * fall * fall + clump + layer;
    if (random() >= level.keep) continue;
    shapes.cards(crown, [x, cy, z], Math.min(across * 0.11, 3.2) * level.grow * (0.75 + random() * 0.5), random);
  }
  // The whole tree moved so its trunk stands where retail's does.
  for (const p of [wood, crown]) {
    for (let i = 0; i < p.position.length; i += 3) {
      p.position[i] += BANYAN_AT[0];
      p.position[i + 2] += BANYAN_AT[1];
    }
  }
  const part = (p, m) => ({
    material: m,
    position: Float32Array.from(p.position),
    normal: Float32Array.from(p.normal),
    uv: Float32Array.from(p.uv),
    index: Uint32Array.from(p.index),
  });
  return [part(wood, bark), part(crown, leaves)];
}

function buildBanyan(id, across, tall, trunk, seed) {
  const bark = material('Bark', BANYAN_BARK, true);
  const leaves = material('Leaves', VIVID, false);
  const files = [];
  const counts = BANYAN_LEVELS.map((level, i) => {
    const name = `${id}_lod${i}`;
    files.push(name);
    return write(name, banyanParts(across, tall, trunk, seed, level, bark, leaves));
  });
  console.log(`${id}: ${counts.join(', ')} triangles`);
  return files;
}

function buildShaped(id, maker, size, seed) {
  const files = [];
  const counts = SHAPE_LEVELS.map((level, i) => {
    const name = `${id}_lod${i}`;
    files.push(name);
    const made = (shapes[maker] ?? holiday[maker])(size, level, shapes.seeded(seed));
    const parts = made
      .filter((p) => p.mesh.index.length > 0)
      .map((p) => ({
        material: material(p.name, p.look, p.opaque),
        position: Float32Array.from(p.mesh.position),
        normal: Float32Array.from(p.mesh.normal),
        uv: Float32Array.from(p.mesh.uv),
        color: p.mesh.color ? Float32Array.from(p.mesh.color) : null,
        index: Uint32Array.from(p.mesh.index),
      }));
    return write(name, parts);
  });
  console.log(`${id} ${maker}: ${counts.join(', ')} triangles`);
  return files;
}

const COMPONENTS = { 5126: Float32Array, 5125: Uint32Array, 5123: Uint16Array, 5121: Uint8Array };

// An accessor's values as floats: normalised integers as glTF reads them, in their view's stride.
function floatsOf(doc, bin, i) {
  const a = doc.accessors[i];
  const v = doc.bufferViews[a.bufferView];
  const w = WIDTHS[a.type];
  const size = { 5126: 4, 5125: 4, 5122: 2, 5123: 2, 5120: 1, 5121: 1 }[a.componentType];
  const stride = v.byteStride ?? size * w;
  const at = (v.byteOffset ?? 0) + (a.byteOffset ?? 0);
  const one = {
    5126: (o) => bin.readFloatLE(o),
    5125: (o) => bin.readUInt32LE(o),
    5122: (o) => (a.normalized ? Math.max(bin.readInt16LE(o) / 32767, -1) : bin.readInt16LE(o)),
    5123: (o) => (a.normalized ? bin.readUInt16LE(o) / 65535 : bin.readUInt16LE(o)),
    5120: (o) => (a.normalized ? Math.max(bin.readInt8(o) / 127, -1) : bin.readInt8(o)),
    5121: (o) => (a.normalized ? bin.readUInt8(o) / 255 : bin.readUInt8(o)),
  }[a.componentType];
  const out = new Float32Array(a.count * w);
  for (let k = 0; k < a.count; k++) for (let c = 0; c < w; c++) out[k * w + c] = one(at + k * stride + c * size);
  return out;
}

// A level's primitives in metres, the scene's first node's scale and move applied: each with its
// material's index and name.
function levelParts(doc, bin) {
  const node = doc.nodes[doc.scenes[0].nodes[0]];
  const [s, t] = [node.scale ?? [1, 1, 1], node.translation ?? [0, 0, 0]];
  return doc.meshes[node.mesh].primitives.map((p) => {
    const position = floatsOf(doc, bin, p.attributes.POSITION);
    for (let k = 0; k < position.length; k++) position[k] = position[k] * s[k % 3] + t[k % 3];
    return {
      material: p.material,
      name: doc.materials[p.material].name,
      position,
      normal: floatsOf(doc, bin, p.attributes.NORMAL),
      uv: floatsOf(doc, bin, p.attributes.TEXCOORD_0),
      index: Uint32Array.from(floatsOf(doc, bin, p.indices)),
    };
  });
}

// A tree's crown filled where it grows thin: in each `band` metres of its height, a way round
// (an eighth of a turn) holding under `thin` of the band's mean of needles takes the needles and
// branches (not the trunk) of the band's fullest way round, turned to it. The fill, as parts of the
// model's own materials named as theirs, so the crown carried down copies it too.
function fillCrown(parts, band = 3, ways = 8, thin = 0.45) {
  const leaves = parts.filter((p) => p.name === 'Leaves');
  let [cx, cz, n, y0, r0] = [0, 0, 0, Infinity, 0];
  for (const p of leaves) {
    for (let k = 0; k < p.position.length; k += 3) {
      cx += p.position[k];
      cz += p.position[k + 2];
      n += 1;
      y0 = Math.min(y0, p.position[k + 1]);
    }
  }
  [cx, cz] = [cx / n, cz / n];
  for (const p of leaves) for (let k = 0; k < p.position.length; k += 3) r0 = Math.max(r0, Math.hypot(p.position[k] - cx, p.position[k + 2] - cz));
  const trunk = 0.12 * r0;
  const cell = (p, v) => {
    const c = [0, 1, 2].map((i) => (p.position[3 * v[0] + i] + p.position[3 * v[1] + i] + p.position[3 * v[2] + i]) / 3);
    const a = Math.atan2(c[2] - cz, c[0] - cx) + Math.PI;
    return [Math.floor((c[1] - y0) / band), Math.floor((a / (2 * Math.PI)) * ways) % ways];
  };
  // Every needle and branch triangle by its cell; how many needles each cell holds.
  const cells = new Map();
  const count = new Map();
  for (const p of parts) {
    const leaf = p.name === 'Leaves';
    if (!leaf && !p.name.startsWith('Bark')) continue;
    for (let t = 0; t < p.index.length; t += 3) {
      const v = [p.index[t], p.index[t + 1], p.index[t + 2]];
      if (!leaf && v.some((q) => Math.hypot(p.position[3 * q] - cx, p.position[3 * q + 2] - cz) < trunk)) continue;
      const [b, w] = cell(p, v);
      const key = `${b}:${w}`;
      if (!cells.has(key)) cells.set(key, []);
      cells.get(key).push([p, v]);
      if (leaf) count.set(key, (count.get(key) ?? 0) + 1);
    }
  }
  const bands = Math.max(...[...cells.keys()].map((k) => Number(k.split(':')[0]))) + 1;
  const made = new Map();
  for (let b = 0; b < bands; b++) {
    const row = Array.from({ length: ways }, (_, w) => count.get(`${b}:${w}`) ?? 0);
    const mean = row.reduce((x, y) => x + y, 0) / ways;
    if (mean < 20) continue;
    const full = row.indexOf(Math.max(...row));
    row.forEach((c, w) => {
      if (c >= thin * mean) return;
      const turn = ((w - full) * 2 * Math.PI) / ways;
      const [co, sn] = [Math.cos(turn), Math.sin(turn)];
      for (const [p, v] of cells.get(`${b}:${full}`) ?? []) {
        if (!made.has(p)) made.set(p, { material: p.material, name: p.name, position: [], normal: [], uv: [], index: [] });
        const m = made.get(p);
        for (const q of v) {
          const [x, y, z] = [p.position[3 * q] - cx, p.position[3 * q + 1], p.position[3 * q + 2] - cz];
          const [nx, ny, nz] = [p.normal[3 * q], p.normal[3 * q + 1], p.normal[3 * q + 2]];
          // Turned the other way from atan2's sense, glTF's y being up and its z south.
          m.position.push(x * co - z * sn + cx, y, x * sn + z * co + cz);
          m.normal.push(nx * co - nz * sn, ny, nx * sn + nz * co);
          m.uv.push(p.uv[2 * q], p.uv[2 * q + 1]);
          m.index.push(m.index.length);
        }
      }
    });
  }
  return [...made.values()].map((m) => ({ ...m, position: Float32Array.from(m.position), normal: Float32Array.from(m.normal), uv: Float32Array.from(m.uv), index: Uint32Array.from(m.index) }));
}

// A tree's crown carried down its trunk to `down` metres above its foot: its lowest `band` metres
// of needles and branches (not the trunk) copied lower in overlapping steps, each step widened as
// the crown's outline widens going down and turned about the trunk, so the copies don't repeat.
// The copies, as parts of their own material, and every needle point after.
function lowerCrown(parts, down, band = 6) {
  const leaves = parts.filter((p) => p.name === 'Leaves');
  let [cx, cz, n] = [0, 0, 0];
  for (const p of leaves) {
    for (let k = 0; k < p.position.length; k += 3) {
      cx += p.position[k];
      cz += p.position[k + 2];
      n += 1;
    }
  }
  [cx, cz] = [cx / n, cz / n];
  const rOf = (x, z) => Math.hypot(x - cx, z - cz);
  // The crown's foot (the lowest metre a twentieth of the needles' metres hold) and its outline.
  const counts = new Map();
  const reach = new Map();
  for (const p of leaves) {
    for (let k = 0; k < p.position.length; k += 3) {
      const m = Math.floor(p.position[k + 1]);
      counts.set(m, (counts.get(m) ?? 0) + 1);
      reach.set(m, Math.max(reach.get(m) ?? 0, rOf(p.position[k], p.position[k + 2])));
    }
  }
  const metres = [...counts.keys()].sort((a, b) => a - b);
  const most = Math.max(...counts.values());
  const foot = metres.find((m) => counts.get(m) >= most / 20);
  // The outline's slope over the band, metres out per metre down, and the outline below it.
  const r0 = reach.get(foot + 1) ?? reach.get(foot);
  const r1 = reach.get(foot + band) ?? r0;
  const slope = Math.max(0, (r0 - r1) / (band - 1));
  const R = (y) => (y >= foot + 1 ? Math.max(0.5, r0 - slope * (y - foot - 1)) : r0 + slope * (foot + 1 - y));
  const steps = Math.max(1, Math.ceil((foot - down) / (band * 0.6)));
  const trunk = 0.12 * r0;
  const out = [];
  for (const p of parts) {
    const leaf = p.name === 'Leaves';
    if (!leaf && !p.name.startsWith('Bark')) continue;
    // The band's triangles: needles, and branches clear of the trunk.
    const tris = [];
    for (let t = 0; t < p.index.length; t += 3) {
      const v = [p.index[t], p.index[t + 1], p.index[t + 2]];
      const ys = v.map((q) => p.position[3 * q + 1]);
      if (Math.min(...ys) < foot || Math.max(...ys) > foot + band) continue;
      if (!leaf && v.some((q) => rOf(p.position[3 * q], p.position[3 * q + 2]) < trunk)) continue;
      tris.push(v);
    }
    if (tris.length === 0) continue;
    for (let s = 1; s <= steps; s++) {
      const drop = ((foot - down) * s) / steps;
      const turn = s * 2.4;
      const [c, sn] = [Math.cos(turn), Math.sin(turn)];
      const made = { material: p.material, position: [], normal: [], uv: [], index: [] };
      const seen = new Map();
      for (const v of tris) {
        for (const q of v) {
          if (!seen.has(q)) {
            const [x, y, z] = [p.position[3 * q] - cx, p.position[3 * q + 1], p.position[3 * q + 2] - cz];
            const wide = R(y - drop) / R(y);
            const [rx, rz] = [(x * c - z * sn) * wide, (x * sn + z * c) * wide];
            const [nx, ny, nz] = [p.normal[3 * q], p.normal[3 * q + 1], p.normal[3 * q + 2]];
            made.position.push(rx + cx, y - drop, rz + cz);
            made.normal.push(nx * c - nz * sn, ny, nx * sn + nz * c);
            made.uv.push(p.uv[2 * q], p.uv[2 * q + 1]);
            seen.set(q, seen.size);
          }
          made.index.push(seen.get(q));
        }
      }
      out.push(made);
    }
  }
  const points = [...leaves.flatMap((p) => [...p.position]), ...out.filter((m) => parts.find((p) => p.material === m.material)?.name === 'Leaves').flatMap((m) => m.position)];
  return { added: out, leaves: Float32Array.from(points) };
}

// The pack's own model `id` as written in the pack's trees (each level, quantised or not) with
// holiday.mjs's `maker` laid over it as a second node: the maker is handed the near level's needle
// points in metres. `down`, where named, carries its crown down its trunk to that height first
// (lowerCrown). Written as <id>_<look>_lodN, beside the model's own files.
// `from`'s levels written again as `name`'s, their nodes stretched to `across` by `tall` (its near level's size).
function resizedKept(name, from, across, tall) {
  const read = (i) => JSON.parse(fs.readFileSync(path.join(out, `${from}_lod${i}.gltf`), 'utf8'));
  const near = read(0);
  const [lo, hi] = [[Infinity, Infinity, Infinity], [-Infinity, -Infinity, -Infinity]];
  for (const node of near.nodes.filter((n) => n.mesh !== undefined)) {
    const [t, k] = [node.translation ?? [0, 0, 0], node.scale ?? [1, 1, 1]];
    for (const prim of near.meshes[node.mesh].primitives) {
      const a = near.accessors[prim.attributes.POSITION];
      const q = a.normalized ? [5120, 5122].includes(a.componentType) ? (a.componentType === 5120 ? 127 : 32767) : 1 : 1;
      for (let c = 0; c < 3; c++) {
        lo[c] = Math.min(lo[c], t[c] + (k[c] * a.min[c]) / q);
        hi[c] = Math.max(hi[c], t[c] + (k[c] * a.max[c]) / q);
      }
    }
  }
  const wide = Math.max(hi[0] - lo[0], hi[2] - lo[2]);
  const by = [across / wide, tall / hi[1], across / wide];
  return TREE_LEVELS.map((_, i) => {
    const doc = read(i);
    const level = `${name}_lod${i}`;
    fs.copyFileSync(path.join(out, doc.buffers[0].uri), path.join(out, `${level}.bin`));
    doc.buffers[0].uri = `${level}.bin`;
    for (const node of doc.nodes) {
      if (node.translation) node.translation = node.translation.map((v, c) => v * by[c]);
      node.scale = (node.scale ?? [1, 1, 1]).map((v, c) => v * by[c]);
    }
    fs.writeFileSync(path.join(out, `${level}.gltf`), JSON.stringify(doc));
    return level;
  });
}

function dressKept(id, look, maker, size, down) {
  const levels = TREE_LEVELS.map((_, i) => {
    const doc = JSON.parse(fs.readFileSync(path.join(out, `${id}_lod${i}.gltf`), 'utf8'));
    const bin = fs.readFileSync(path.join(out, doc.buffers[0].uri));
    const own = levelParts(doc, bin);
    // Its thin patches filled first, so the crown carried down is full too.
    const fill = down === undefined ? [] : fillCrown(own);
    const parts = [...own, ...fill];
    const crown = down === undefined ? null : lowerCrown(parts, down);
    const leaves = crown?.leaves ?? Float32Array.from(parts.filter((p) => p.name === 'Leaves').flatMap((p) => [...p.position]));
    return { doc, bin, added: [...fill, ...(crown?.added ?? [])], leaves };
  });
  // Every level is dressed alike, from the near level's needles.
  const { leaves } = levels[0];
  return levels.map(({ doc: d, bin: b, added }, i) => {
    const name = `${id}_${look}_lod${i}`;
    const made = holiday[maker](leaves, size, SHAPE_LEVELS[i], shapes.seeded(9001))
      .filter((p) => p.mesh.index.length > 0);
    const docOut = structuredClone(d);
    const chunks = [b, Buffer.alloc((4 - (b.length % 4)) % 4)];
    let bytes = b.length + chunks[1].length;
    const add = (array, target, type, componentType, extra = {}) => {
      const buf = Buffer.from(array.buffer, array.byteOffset, array.byteLength);
      const pad = (4 - (buf.length % 4)) % 4;
      docOut.bufferViews.push({ buffer: 0, byteOffset: bytes, byteLength: buf.length, target });
      chunks.push(buf, Buffer.alloc(pad));
      bytes += buf.length + pad;
      docOut.accessors.push({ bufferView: docOut.bufferViews.length - 1, componentType, count: array.length / WIDTHS[type], type, ...extra });
      return docOut.accessors.length - 1;
    };
    const image = (file) => {
      used.add(file);
      let k = docOut.images.findIndex((im) => im.uri === file);
      if (k < 0) {
        docOut.images.push({ uri: file });
        docOut.textures.push({ source: docOut.images.length - 1 });
        k = docOut.images.length - 1;
      }
      return docOut.textures.findIndex((tx) => tx.source === k);
    };
    const primitive = (material, mesh) => {
      const position = Float32Array.from(mesh.position);
      const min = [0, 1, 2].map((c) => Math.min(...position.filter((_, q) => q % 3 === c)));
      const max = [0, 1, 2].map((c) => Math.max(...position.filter((_, q) => q % 3 === c)));
      return {
        material,
        attributes: {
          POSITION: add(position, 34962, 'VEC3', 5126, { min, max }),
          NORMAL: add(Float32Array.from(mesh.normal), 34962, 'VEC3', 5126),
          TEXCOORD_0: add(Float32Array.from(mesh.uv), 34962, 'VEC2', 5126),
        },
        indices: add(Uint32Array.from(mesh.index), 34963, 'SCALAR', 5125),
      };
    };
    // The crown carried down, in the model's own bark and needles.
    const primitives = added.map((m) => primitive(m.material, m));
    for (const p of made) {
      const json = material(p.name, p.look, p.opaque).json;
      json.pbrMetallicRoughness.baseColorTexture = { index: image(p.look.color) };
      docOut.materials.push(json);
      primitives.push(primitive(docOut.materials.length - 1, p.mesh));
    }
    docOut.meshes.push({ primitives });
    docOut.nodes.push({ mesh: docOut.meshes.length - 1 });
    docOut.scenes[0].nodes.push(docOut.nodes.length - 1);
    docOut.buffers = [{ uri: `${name}.bin`, byteLength: bytes }];
    fs.writeFileSync(path.join(out, `${name}.bin`), Buffer.concat(chunks));
    fs.writeFileSync(path.join(out, `${name}.gltf`), JSON.stringify(docOut, null, 1));
    return name;
  });
}
const WIDTHS = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };

// A kit model's primitives as arrays, its height at `tall` and its foot just under the ground.
function readKit(source, tall) {
  const doc = JSON.parse(fs.readFileSync(path.join(kit, `${source}.gltf`), 'utf8'));
  const bin = fs.readFileSync(path.join(kit, doc.buffers[0].uri));
  const read = (i) => {
    const a = doc.accessors[i];
    const v = doc.bufferViews[a.bufferView];
    const n = WIDTHS[a.type] * a.count;
    const Kind = COMPONENTS[a.componentType];
    const start = bin.byteOffset + (v.byteOffset ?? 0) + (a.byteOffset ?? 0);
    return Kind.from(new Kind(bin.buffer.slice(start, start + n * Kind.BYTES_PER_ELEMENT)));
  };
  // A colour stored in whole numbers is a share of their range.
  const unit = (i) => {
    const whole = { 5126: 1, 5123: 65535, 5121: 255 }[doc.accessors[i].componentType];
    return Float32Array.from(read(i), (v) => Math.min(1, 0.72 + (0.5 * v) / whole));
  };
  const prims = doc.meshes[0].primitives.map((p) => ({
    name: doc.materials[p.material].name,
    position: Float32Array.from(read(p.attributes.POSITION)),
    normal: Float32Array.from(read(p.attributes.NORMAL)),
    uv: Float32Array.from(read(p.attributes.TEXCOORD_0)),
    color: p.attributes.COLOR_0 === undefined ? null : unit(p.attributes.COLOR_0),
    index: Uint32Array.from(read(p.indices)),
  }));
  let low = Infinity;
  let high = -Infinity;
  for (const p of prims) {
    for (let i = 1; i < p.position.length; i += 3) {
      low = Math.min(low, p.position[i]);
      high = Math.max(high, p.position[i]);
    }
  }
  const s = tall / (high - low);
  for (const p of prims) {
    for (let i = 0; i < p.position.length; i += 3) {
      p.position[i] *= s;
      p.position[i + 1] = (p.position[i + 1] - low) * s - 0.03;
      p.position[i + 2] *= s;
    }
    // Lit as the ground under it is lit, whichever way each blade faces.
    for (let i = 0; i < p.normal.length; i += 3) {
      p.normal[i] = 0;
      p.normal[i + 1] = 1;
      p.normal[i + 2] = 0;
    }
  }
  return prims;
}

// `p` with `keep` of its separate blades, chosen by `seed`.
function thin(p, keep, seed) {
  if (keep >= 1) return p;
  const n = p.position.length / 3;
  const parent = Int32Array.from({ length: n }, (_, i) => i);
  const find = (x) => {
    while (parent[x] !== x) {
      parent[x] = parent[parent[x]];
      x = parent[x];
    }
    return x;
  };
  for (let t = 0; t < p.index.length; t += 3) {
    parent[find(p.index[t + 1])] = find(p.index[t]);
    parent[find(p.index[t + 2])] = find(p.index[t]);
  }
  let rng = seed >>> 0 || 1;
  const random = () => {
    rng ^= rng << 13;
    rng ^= rng >>> 17;
    rng ^= rng << 5;
    rng >>>= 0;
    return rng / 2 ** 32;
  };
  const kept = new Map();
  const keeps = (root) => {
    if (!kept.has(root)) kept.set(root, random() < keep);
    return kept.get(root);
  };
  const remap = new Map();
  const index = [];
  const take = (v) => {
    if (!remap.has(v)) remap.set(v, remap.size);
    return remap.get(v);
  };
  for (let t = 0; t < p.index.length; t += 3) {
    if (keeps(find(p.index[t]))) index.push(take(p.index[t]), take(p.index[t + 1]), take(p.index[t + 2]));
  }
  const pick = (array, width) => {
    if (!array) return null;
    const out = new Float32Array(remap.size * width);
    for (const [from, to] of remap) {
      for (let k = 0; k < width; k++) out[to * width + k] = array[from * width + k];
    }
    return out;
  };
  return {
    ...p,
    position: pick(p.position, 3),
    normal: pick(p.normal, 3),
    uv: pick(p.uv, 2),
    color: pick(p.color, 4),
    index: Uint32Array.from(index),
  };
}

function buildCover(c, k) {
  const prims = readKit(c.source, c.tall);
  const look = (name) => ({
    color: { Grass: 'Plant_Grass.png', Leaves: 'Plant_Leaves.png', Flowers: 'Plant_Flowers.png' }[name],
    tint: name === 'Flowers' ? [1, 1, 1, 1] : c.tint,
    cutoff: 0.25,
  });
  const levels = COVER_LEVELS.map((level, i) => {
    const name = `cover_${c.name}_lod${i}`;
    const parts = prims.map((p, j) => ({
      ...thin(p, level.keep, 7919 * (k + 1) + 31 * j + i),
      material: material(p.name, look(p.name), false),
    }));
    const count = write(name, parts.filter((p) => p.index.length > 0));
    return { name, count, distance: Math.round(c.reach * level.reach) };
  });
  console.log(`cover ${c.name}: ${levels.map((l) => l.count).join(', ')} triangles`);
  return levels;
}

if (!only) fs.rmSync(out, { recursive: true, force: true });
fs.mkdirSync(out, { recursive: true });
let manifest = '[pack]\nname = "Enhanced Environment Models"\nformat = 2\n';
// How much the wind moves each maker's shapes; rigid things stand still.
// The least scale a maker's shapes are drawn at: a treasure pile the server sets at 0.4 is drawn at 0.8.
const LEAST = { hoard: 0.8 };
// The makers that grow a trunk or stem a character walks into: trees, dead trees, mushrooms, cacti
// and the like. Bushes, mounds and low plants have none, nor anything that does not grow.
const GROWTH = new Set(['tiers', 'bonsai', 'elm', 'crowned', 'clumpTree', 'deadwood', 'snag', 'palm', 'jungle', 'stalk', 'wingTree', 'puffTree', 'mushroom', 'cactus', 'flower', 'cycad', 'weeper', 'fruitTree', 'fittedTree', 'xmasTree', 'topiary', 'parasolTree']);
// Rows of a maker that grows none but for these: the banded palm.
const TRUNKS = new Set(['0x020007BF']);
// Rows of a growth maker that make a bush: the spreading bush.
const BUSHES = new Set(['0x020002F6']);
const WIND = { bracken: 0.7, fernBank: 0, lilyPad: 0, lotus: 0, posy: 0.8, broadleaf: 0.6, standing: 0.4, parasolTree: 0.3, bigFlower: 0.5, bouquet: 0, fallen: 0, watcher: 0, bower: 0.5, freckle: 0.6, logDeck: 0, logBridge: 0, fittedTree: 0, topiary: 0, mound: 0.4, giantFir: 0.3, xmasTree: 0, presents: 0, orb: 0, strand: 0, wreath: 0, haystack: 0, emberBed: 0, hoard: 0, bedMat: 0, bedRoll: 0, mushroom: 0, cactus: 0, pod: 0, crystal: 0, snag: 0, deadwood: 0, coral: 0.2, anemone: 0.15, gnarl: 0.3, vine: 0.2, cattails: 1.5 };
// Models kept as 0.4.4's gen_pack.mjs (141f440b) grew them, with today's foot (the developer's reviews, 2026-11-21);
// their rows here would grow them differently, so they are grown only when named in `--only`.
// Retail's bushes there: mid green with yellowed tips, over a darker heart.
const BUSH = { color: 'Leaves_oak.png', tint: [0.5, 0.6, 0.3, 1], cutoff: 0.3 };
const BUSH_HEART = [0.1, 0.18, 0.06, 1];
// Retail objects of a rock and bushes, End of Retail's record alone: the rock as boulders.py drew it
// from retail's rock part into generators/rocks (`<rock>_lod<n>`, three levels), and upright bushes
// where retail's stand, each at its stem (east, north) in metres. The rock: `pyreal-art mesh 0x01000AF4`
// (End of Retail) saved as 0x0200035F_rock.json, then `boulders.py <folder> <meshes>
// 0x0200035F_rock:0x050025F6_stone`, its trees/ files moved here.
const ROCK_BUSHES = [
  // The Halaetan Isles' boulder with two bushes; its rock's picture is rockgen.py's 0x050025F6_stone.
  ['0x0200035F', '0x0200035F_rock', [
    { at: [-2.05, 2.82], across: 4.4, tall: 6.2, sink: 0.5, leaves: BUSH, heart: BUSH_HEART },
    { at: [-0.7, -2.86], across: 3.8, tall: 2.9, sink: 0.5, leaves: BUSH, heart: BUSH_HEART },
  ]],
  // The rock with nine ferns about its foot (0x010031AF's rock part, grown at 0.29, 0.19 and 0.13 of
  // boulders.py's finest grid), some 27,000 of them.
  ['0x02001065', '0x02001065_rock', [{ at: [0, 0], maker: 'bracken', leaves: FERN_ROCK, more: 5, stalks: 0.022, rows: 4 }]],
];
const ROCK_LEVELS = [{ shape: 0, distance: 60 }, { shape: 1, distance: 200 }, { shape: 3 }];

function buildRockBush(id, rock, bushes, seed) {
  return ROCK_LEVELS.map((level, i) => {
    const name = `${id}_lod${i}`;
    const rocks = path.join(pack, '..', 'generators', 'rocks');
    const doc = JSON.parse(fs.readFileSync(path.join(rocks, `${rock}_lod${i}.gltf`), 'utf8'));
    const bin = fs.readFileSync(path.join(rocks, doc.buffers[0].uri));
    const parts = levelParts(doc, bin).map((p) => {
      const m = doc.materials[p.material];
      const uri = (t) => doc.images[doc.textures[t.index].source].uri;
      return {
        material: { name: m.name, m: { color: uri(m.pbrMetallicRoughness.baseColorTexture), normal: m.normalTexture && uri(m.normalTexture) }, json: { name: m.name, doubleSided: false, pbrMetallicRoughness: { ...m.pbrMetallicRoughness } } },
        position: p.position,
        normal: p.normal,
        uv: p.uv,
        color: null,
        index: p.index,
      };
    });
    bushes.forEach(({ at, maker = 'upright', ...size }, k) => {
      for (const b of shapes[maker](size, SHAPE_LEVELS[level.shape], shapes.seeded(seed + 31 * k))) {
        if (b.mesh.index.length === 0) continue;
        const position = Float32Array.from(b.mesh.position);
        for (let v = 0; v < position.length; v += 3) {
          position[v] += at[0];
          position[v + 2] -= at[1];
        }
        parts.push({ material: material(b.name, b.look, b.opaque), position, normal: Float32Array.from(b.mesh.normal), uv: Float32Array.from(b.mesh.uv), color: null, index: Uint32Array.from(b.mesh.index) });
      }
    });
    const count = write(name, parts);
    console.log(`${name}: ${count} triangles`);
    return name;
  });
}

const KEPT = ['0x02000240', '0x02000246', '0x02000251', '0x020002D7', '0x020002DC', '0x020007D4', '0x020002F3', '0x02001C36',
  '0x020003A3', '0x020003A4', '0x020003A7', '0x020012FB', '0x020004BE', '0x020002D9'];
const wanted = (id) => (only ? only.includes(id) : !KEPT.includes(id));
// The ids written so far: a later row for one is written under [variant], as variants.py settles it.
const written = new Set();
const treeEntry = (id, files, credit = CREDITS.tree, foliage = true, wind = 1, older = false, alike = false, least = 0, dated = null, bare = false, distances = null, blocks = null, trunk = true) => {
  // Every era draws the plants, whatever shape its own files give them, but those made for an
  // older record or End of Retail's alone; `pyreal-art fingerprint` names that record from its era's files.
  // An `alike` entry is another look for the objects the id's first entry draws: a [[variant.look]].
  // A `dated` entry stands in for one placed object on some days: a [[variant.dated]]. A `bare`
  // entry is drawn for the id's placed objects away from the snow: a [[variant.bare]].
  // A `blocks` entry is drawn for the id's statics in those landblocks alone: a [[variant.local]].
  const table = dated ? 'variant.dated' : blocks ? 'variant.local' : bare ? 'variant.bare' : alike ? 'variant.look' : written.has(id) ? 'variant.model' : 'model';
  if (!dated && !bare && !blocks) written.add(id);
  // `least`: the least scale a server's object is drawn at (least_scale), where it names one.
  // `trunk` false: no collision with what is drawn, for something walked on.
  manifest += `\n[[${table}]]\nid = "${id}"\ndraws_on = "${older ? 'matching' : 'any'}"\nfoliage = ${foliage}\nwind = ${wind}\n${trunk ? 'trunk = true\n' : ''}${least ? `least_scale = ${least}\n` : ''}${credit}`;
  if (dated) manifest += `block = "${dated.block}"\nat = [${dated.at.join(', ')}]\nfrom = "${dated.from}"\nuntil = "${dated.until}"\n`;
  if (blocks) manifest += `blocks = [${blocks.map((b) => `"${b}"`).join(', ')}]\n`;
  files.forEach((file, i) => {
    manifest += `\n[[${table}.lod]]\nfile = "trees/${file}.gltf"\n`;
    const far = distances ? distances[i] : TREE_LEVELS[i].distance;
    if (far) manifest += `distance = ${far.toFixed(1)}\n`;
  });
  // Each lamp reaches 8 m, so neighbouring pools meet rather than leaving dark needles between.
  for (const [up, round, lumens, colour, out] of dated?.lights ?? []) {
    const [x, y] = [out * Math.cos((round * Math.PI) / 180), out * Math.sin((round * Math.PI) / 180)];
    manifest += `\n[[${table}.light]]\noffset = [${x.toFixed(2)}, ${y.toFixed(2)}, ${up.toFixed(1)}]\nkelvin = 3000\ncolour = [${colour.join(', ')}]\nbrightness = ${lumens}\nsize = 0.6\nreach = 8.0\nhaze = 0.2\nauthor = "Dereth"\ntool = "By hand"\nlicense = "CC0-1.0"\n`;
  }
};
CONIFERS.forEach(([id, across, tall, trunk, needles, bark = BROWN, how = {}], i) => {
  if (!wanted(id)) return;
  const trim = how.floor === undefined ? undefined : { floor: how.floor, taper: how.taper, snowFoot: how.snowFoot, group: how.group, snowy: how.snowy };
  // `how.reseed` grows it from another seed, where its own grows lopsided.
  const seed = 258 + 97 * i + (how.reseed ?? 0);
  treeEntry(id, buildTree(id, conifer(tall, across, trunk, seed, how.start, how.older, how.floor, how.children, how.wider), bark, needles, tall * FLARE_SHARE, undefined, undefined, seed, trim), CREDITS.tree, true, 1, how.older);
});
ROUND.forEach(([id, across, tall, preset, bark, leaves, trunk, thicker = 1, bigger = 1], i) => {
  if (across === 'shaped' || !wanted(id)) return;
  const o = structuredClone(preset);
  o.seed = 4001 + 211 * i;
  o.bark.textured = false;
  o.leaves.count = Math.round(o.leaves.count * thicker);
  o.leaves.size *= bigger;
  treeEntry(id, buildTree(id, o, bark, leaves, tall * FLARE_SHARE, [across, tall], trunk, 4001 + 211 * i));
});
BANYANS.forEach(([id, across, tall, trunk], i) => {
  if (!wanted(id)) return;
  treeEntry(id, buildBanyan(id, across, tall, trunk, 7013 + 443 * i));
});
SHAPED.forEach(([id, maker, size, how = {}], i) => {
  // An EOR row is grown under `<id>_eor`, so `--only` names it apart from the id's OLDER row; a
  // `look` row under `<id>_<look>`.
  const name = how.look ? `${id}_${how.look}` : how.eor ? `${id}_eor` : id;
  if (maker === 'retail' || !wanted(name)) return;
  // Plants small enough to skip the sun lit through them and the distant trees' farther blocks.
  const small = ['blossom', 'bladed', 'star', 'anemone', 'budStalk', 'webbed', 'tuft', 'frond', 'fern', 'ferns', 'lilies', 'spike', 'haystack', 'emberBed', 'hoard', 'presents', 'orb', 'strand', 'wreath', 'bedMat', 'bedRoll'].includes(maker) || size.tall < 3;
  treeEntry(id, buildShaped(name, maker, size, how.seed ?? 9001 + 131 * i), holiday[maker] ? CREDITS.holiday : maker === 'mound' ? CREDITS.mound : maker === 'topiary' ? CREDITS.leafy : ['logDeck', 'logBridge'].includes(maker) ? CREDITS.logs : ['hoard', 'bedMat', 'bedRoll', 'sprout', 'cattails', 'dryTuft', 'bower', 'umbels', 'bracken', 'fernBank', 'lilyPad', 'lotus', 'posy', 'reedClump', 'marsh', 'standing', 'parasolTree', 'bigFlower', 'bouquet', 'fallen', 'watcher', 'broadleaf'].includes(maker) ? CREDITS.made : CREDITS.shape, !small, WIND[maker] ?? 1, how.older || how.eor, !!how.look && !how.dated, LEAST[maker] ?? 0, how.dated, false, how.distances, how.local, (GROWTH.has(maker) || TRUNKS.has(id)) && !BUSHES.has(id));
});
ROCK_BUSHES.forEach(([id, rock, bushes], i) => {
  if (!wanted(id)) return;
  const files = buildRockBush(id, rock, bushes, 6007 + 97 * i);
  treeEntry(id, files, bushes[0].maker === 'bracken' ? CREDITS.rockFern : CREDITS.rockBush, bushes[0].maker !== 'bracken', 0, true, false, 0, null, false, bushes[0].maker === 'bracken' ? [22, 60] : ROCK_LEVELS.map((l) => l.distance), null, false);
});
RESIZED.forEach(([id, from, across, tall, bare]) => {
  if (!wanted(id)) return;
  treeEntry(id, resizedKept(id, from, across, tall), CREDITS.tree, true, 1);
  if (bare) treeEntry(id, resizedKept(`${id}_bare`, bare, across, tall), CREDITS.tree, true, 1, false, false, 0, null, true);
});
DRESSED.forEach(([id, look, maker, size, dated, down]) => {
  if (!wanted(`${id}_${look}`)) return;
  treeEntry(id, dressKept(id, look, maker, size, down), CREDITS.dressed, true, 1, false, false, 0, dated);
});
COVER.forEach((c, k) => {
  if (only) return;
  const levels = buildCover(c, k);
  manifest += `\n[[ground_cover]]\nground = [${c.ground.join(', ')}]\ndensity = ${c.density}\nscale = [${c.scale.join(', ')}]\n${CREDITS.cover}`;
  for (const l of levels) {
    manifest += `\n[[ground_cover.lod]]\nfile = "trees/${l.name}.gltf"\ndistance = ${l.distance}.0\n`;
  }
});
fs.writeFileSync(path.join(pack, only ? 'regrown.toml' : 'manifest.toml'), manifest);
for (const picture of used) {
  const make = shapes.PICTURES[picture] ?? holiday.PICTURES[picture];
  if (make) {
    fs.writeFileSync(path.join(out, picture), make());
  } else if (!only || !fs.existsSync(path.join(out, picture))) {
    fs.copyFileSync(path.join(pictures, picture), path.join(out, picture));
    // At most 1024 texels a side, as lean_pictures.py keeps model pictures (width and height from the PNG header).
    const head = fs.readFileSync(path.join(out, picture)).subarray(16, 24);
    if (Math.max(head.readUInt32BE(0), head.readUInt32BE(4)) > 1024) {
      execFileSync('magick', [path.join(out, picture), '-filter', 'Lanczos', '-resize', '1024x1024>', '-define',
        'png:exclude-chunks=date,time', path.join(out, picture)]);
    }
  }
}
