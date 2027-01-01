# Enhanced Environment pack: reviewed and worked-on assets

Ledger of every asset in the art pack that has been worked on or reviewed, so later sessions don't redo it.
Built 2026-11-21 from pack main fbaee071 (version 0.5), the full commit history, the tables, the manifest and the
review notes and verdicts. Add to it as new rounds are reviewed.

Dates are the developer's local dates. "Card" is one entry on a review page. Ids are retail file ids; `0x05..` are
pictures, `0x01..`/`0x02..` models. A range such as `0x0500222A-223A` means every id from the first to the last.

Props the developer calls complete without a model of their own are listed in `docs/COMPLETE.tsv`; a prop with a
`[[model]]` is complete by that.

## Counts

| Area | Worked on | Reviewed by the developer | Not reviewed or open |
|---|---|---|---|
| Trees and plants | 102 plant cards (90 still pack models in 0.5, 12 back on retail's model) plus 13 older-era plant models, 4 sway entries, 43 boulder models | 102 of 102 over 10 rounds (all passed by 2026-11-21); older plants over 3 checks | Boulders, ground cover, hay and ember beds never reviewed; older plants' last fix (018f49fe) not re-shown |
| Armour and clothing | 1,234 rows in `tables/armor.tsv` (1,233 armor.py materials) | Armour rounds 1-4 and clothing rounds 1-4 all good | Clothing round 5 (33 pictures) and the White Rabbit Mask rework: no verdict found |
| Props and items | Prop texture rounds 1-14: about 450 cards; relief kept to size, glaze, glass, crystal, metal, clear maps, the champagne painted anew, the hay heaps; the wooden doors built anew; iron doors, books, arms, chest, stone head and boulder, statue, torch pillars | All fourteen prop rounds and their reworks, the red crystal obelisk's core, the bookshelves and the five wooden doors | Round 15 not started (after rank 1177 in props.tsv) |
| Room and ground textures | 348 room materials in review set, ground round, dungeon rounds 27-30, sand, wall, floor and ceiling rounds 30-61 | Rounds 1-61 all good at the end: 529 of 667 prop-free End of Retail walls, floors and ceilings (98.6% of their drawn area) | 26 automatic and 112 with no material; every other relief.py material is automatic and unreviewed |

Legend for verdict columns: `g` looks right, `r` needs work (note given), `u` shown and left unmarked,
blank not in that round, `s` shown in round 5 (that round was dropped, see below), `back` or `keep` is the developer's
keep pick (back to 0.4.4 model, or keep 0.4.45 model).

## 1. Trees and plants

Scope: the 102 pack `[[model]]` plants drawn in every era (`draws_on = "any"`), made by gen_pack.mjs (EZ-Tree),
shapes.mjs and cactus.py. Review page "Pack Trees Review", with a separate keep picks page. Each card: retail beside the pack at Holtburg; from round 6 also 0.4.4 and a red overlay of retail's shape.

### Rounds

| Round | Date | Cards | Result | Pack commit |
|---|---|---|---|---|
| Before | 2026-11-14 to 11-20 | all | 0.1 to 0.4.4 models; trunk-taper for 4BE and 12FF (c9bdec53) | v0.4.0, 141f440b (0.4.4) |
| 1 | 11-20 | 102 | 35 good, 24 needs work, 43 unmarked. Rule: good untouched; noted rebuilt; unmarked get EoR leaf colour and retail crown height; taller than retail is fine | eb36a304 |
| 2 | 11-20 | 67 | 30 good, 34 needs work, 3 unmarked | b7682e37 |
| 3 | 11-20 | 37 | 29 good, 8 needs work | ed253a2d |
| 4 | 11-20 | 8 | all good: every card passed at 0.4.45 | (then trunk fits efeeb015, f08e073c, 77171f64, e318f41e) |
| Keep picks | 11-21 | 65 | 26 back to 0.4.4 model, 39 keep 0.4.45 (12 with notes) | 9140bdef |
| 5 | 11-21 | 41 | roots-as-trunk (roots.py) shown; the developer rejected roots and all trunk fitting ("go back before we ever widened tree bases") | 380ac331, c5ff9f3c, then dropped in 22cb4085, d5a1b014 |
| 6 | 11-21 | 62 | 31 good, 31 needs work (sizes against retail, 0.4.4 returns) | 2d070e17 |
| 7 | 11-21 | 31 | 18 good, 13 needs work (match retail height, snowy back to 0.4.4) | c98a22b3 |
| 8 | 11-21 | 13 | all good; the developer asked for a build | c98a22b3 (tree-picks) |
| 9 | 11-21 | 2 | 4BE and 2D9 rolled back to 0.4.4, approved; yellow twin 12FF kept as is | 15ec42da (tree-rollback-044) |
| 10 | 11-21 | 1 | red birch 62B leaves back to 0.4.4's bright orange, approved | 703efe54 (tree-birch-044) |
| 0.5 | 11-21 | | squashed into a95f7082 | fbaee071 |
| Needle colour | 11-21 | 11 | Far crowns read near-black (the developer: "distant tree cards got a bit blobby"). Needles moved to a grey picture coloured as end of retail's crown, twice as bright; not yet shown to the developer | d723cadd, e9b788ec (fix/needle-colour) |
| Tree triangles | 11-22 | 22 | Same look with fewer triangles (`slim_trees.py`): every branch from half its rings; the conifers' middle level with one needle card for each crossed pair, grown 1.25; their far level without the branches the needles hide. Near levels and the round trees keep both cards of a pair, since one card alone showed thinner. About a third fewer triangles in view in a forest at Ultra. Not yet shown to the developer | ba69435d (review/tree-triangles) |
| Banyan trunks | 11-23 | 3 | 3ED, 3EE, 3EF: each stem, limb and root is now one smooth tube, so the bends show no lines (they were short separate tubes with a crack at every joint). Inner trunk slimmed to 55%, the developer's pick from mockups at 100%, 75% and 55%, so the stems round it are near its size; then the whole trunk, stems and inner trunk together, sized to retail's (about 3 m across at its foot, 2.2 m above), and the tree moved so the trunk stands where retail's does (0.4 m east, 0.59 m north of the middle). Height, spread and triangles unchanged | 35e3985c, fef8400f, 491444ba, 7df4ebdd (banyan-trunks) |
| Giant tree | 11-24 | 18 | End of Retail's trees and plants that reuse a pack model's parts under another id, found from a report of the giant tree at 0xBB80 (`twins.py`): 325 is the giant elm 251 at 1.5x; 3A1 the giant spruce 2DA in teal needles; F06, 2F1, 1C35, 1003, 1C3A, 7BE, 7DB, AC0, AC4, AC6, AC8 and AC9 as their twins. BAD and BAE are bare grey deadwood on End of Retail's record; A67 and F8E red-barked clump trees. Clump trees' trunk and first limb are one tube, with no crack at the fork (A35 too, on its first seed). The developer: keep. Braziers 104, 286, 287, 5B5, 625-62A wait on Pyreal's `lays_over` | d513391d, 54be21db, 25195ff4 (giant-tree) |
| Halaetan Isles mounds | 11-30 | 3 | From a report on Corcosi Island above Sanamar (0x33DD): the flowering mounds 1293 (violet) and 1294 (gold) and the blade tuft 1292, retail's models until now, made anew in shapes.mjs (`mound`, `sprout`) with newly painted flower and blade pictures, at retail's spread and height. About 30,000 grow on the Isles, so their levels step down at 15, 35 and 80 m (tuft 12, 30, 60). Slimmed as the other plants: crossed twig pairs near, one card grown 1.25 for each farther off, fewer blade rows; mounds 616, 246, 132, 84 triangles, tuft 208, 120, 72, 64. End of Retail only: older files have no such ids. Not yet shown to the developer | (trees-33dd) |
| Boulder with bushes | 11-30 | 1 | 35F, the bush beside the boulder at the centre of the same report: End of Retail's record (a 9.7 m rock and two bushes, 6.2 m and 2.9 m tall) drawn anew as one model, since a static's parts can't be swapped alone. The rock is boulders.py's from retail's rock part (`generators/rocks`) in rockgen.py's new granite 0x050025F6_stone; the bushes are `upright` flames of leafy twigs over a dark heart, leafy to the ground, where retail's stand, slimmed as the mounds (3200, 972, 402 triangles; the rock on boulders.py's slimmed levels). About 26,000 across the world. 1999 and 2005 keep their own 35F (another model). The rock's small loose stones are lost to boulders.py's grid. Not yet shown to the developer | (trees-33dd) |
| Swamp cattails and dry tufts | 12-19 | 2 | From a report in the End of Retail swamp at 0x0EB9: the cattail clump 3D3 (about 18,000, most in standing water) and the dry reed tuft 3F7 (about 6,700), retail's flat cards until now, made anew in shapes.mjs (`cattails`, `dryTuft`) with newly painted blade and cattail pictures. Cattails: blade strips fanning out from three clumps along retail's length from under the water, and hotdog heads with the stalk running on as a spike (the developer: the first heads "look like cones"), 364 triangles (retail 73), wind 1.5. Tuft: bent straw strips, 32 triangles (retail 8), wind 1. No trunk on either. Both sway outdoors only, as all pack models. The developer: both pass | 83fc92fd, bb270f07 (swamp-plants) |
| Tree triangles, second pass | 12-27 | 57 | The developer asked for about 35% off every tree. `thin_trees.py`: at each level the leaf cards that show least from all round go, every height of the crown losing about its share and the tip less, the cards kept grow by up to 1.16 until the crown covers what it did, and branches and fronds are redrawn from fewer sides and rows. 35% fewer at all four levels of every tree, the giant holiday tree included (84,525 to 54,941 near). The shadow shapes are as they were. Passed by the developer on a before and after page ("Merge and build"), not yet judged moving in the game | (tree-triangles-2) |
| Bare branch ends | 12-28 | 66 | The developer, on the second pass: branches ended in cuts, and a cypress in the swamp at 0x3F31 looked "particularly bad". Three faults, two of them older than that pass. A round tree's branches ended in open cuts: each is now drawn in to a point, with a short tip where others grow from near its end. Large leaf cards cut through limbs, which then seemed sawn off: each is moved to the limb's side, and where a limb goes in behind the leaves, seen from under the tree, the cards that show least hang from it as sprigs. The second pass had left out most of the cards near the trunk: the loss is now even from the trunk out, and a card that hides wood counts for more. The cypress 12FC's branches, which ran flat above their own leaves, lean down into them. All in `thin_trees.py`, run again from 0.7.0's models, at the second pass's triangles. The dead trees keep their snapped ends. Judged against 0.7.0. Passed by the developer on sheets beside 0.7.0 ("Merge it"), not yet judged moving in the game. On the oak 2D7 the largest limb and two thin ones still end a little bluntly | (branch-ends) |
| Meadow flowers | 12-30 | 5 | From a report in Zaikhal (0x8090): the pink umbels 7A2, the tall bush in violet 7A3 and in gold 7A4, and the orange and yellow flowers 7A5 and 7A6, about 618,000 in End of Retail and retail's flat cards until now. Made anew in shapes.mjs (`umbels`, `bower`, `freckle`) with newly painted holly, spray, umbel and petal pictures, at retail's size and colours, swaying, in four levels (umbels 240 to 14 triangles, bush 440 to 94, flowers 76 to 16; retail 126, 88, 16). 7A2 to 7A4 are `[[variant.model]]` entries on End of Retail's records alone, since 2005 draws other plants under those ids; 7A5 and 7A6 are the same flowers in 2005. gen_pack.mjs `--only` for shaped rows needs no EZ-Tree: an alias folder with an empty `Tree` class and `{}` presets bundles it. Passed 12-30 | (meadow-flowers) |
| Remaining plants | 12-30 | 31 | Every End of Retail plant that still drew retail's model, about 560,000 placed, made anew in shapes.mjs at retail's size and colours, at most 5 times its triangles near and mostly under it from the second or third level: ferns 1063, 1064, 1067 and End of Retail's own 253, 254, B74, B78 (`bracken`), the rock with ferns 1065 (its rock from boulders.py), the ivy bank 1C37 (`fernBank`), lily pad 3D1 and water lily 3D2, purple lily 1964, yellow flowers 3F8 and their stalk 3F9, red reeds 32CD, brown cattails 32C9, brush 10CA, marsh grass 3888 and 3889, broad leaves 9E and 1DF, banded palm 7BF, climbing fern A6F, parasol tree 1135, sunflower C85, frost flower E8F, fuchsia flower C6E, bouquets C72 and C73, fallen flower DF0, watching plant 4B0. 253, 254, B74, B78 and 1065 draw on End of Retail's records alone. The vase of frost flowers E94 keeps its model: its flower picture 0x050020A5 already has a material. Leaves have a sheen by kind for this batch and the meadow flowers (`GLOSS`: wax on lily pads and holly, satin petals, dull ferns and reeds), none smoother than 0.42, below which Pyreal mirrors rooms in it; leaf relief in Gen_Blade, Fern, Ivy, Bower and LilyPad_Normal. Passed 12-30 | (meadow-flowers) |
| Near-only plants and small objects | 12-31 | 55 | From a report of buildings missing in towns: the packer gave every model a far picture, so Pyreal drew flowers and ferns for miles and ran out of room for what stands near. The developer, on numbered sheets of everything 1 to 4 m high: keep the far picture on anything above 3 m, but not on 254, the tall spiky plants of the older worlds. The 55 are listed in `tables/near-only.tsv` and marked `far = false` by `near_only.py`. Pyreal versions that do not know the mark draw the pictures as before | (near-only) |

### Per tree

| Id | Name | Maker | R1 | R2 | R3 | R4 | Pick | R5 | R6 | R7 | R8 | R9-10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0x02000258 | Large pine | EZ-Tree conifer | u | r | g |  | back | s | r | r | g |  |
| 0x02000257 | Young pine | EZ-Tree conifer | u | r | g |  | back | s | r | r | g |  |
| 0x02000256 | Middle pine | EZ-Tree conifer | u | r | g |  | back | s | r | r | g |  |
| 0x020002D3 | Tall spruce | EZ-Tree conifer | u | r | g |  | back | s | r | r | g |  |
| 0x020002D9 | Tall spruce, autumn | EZ-Tree conifer | u | r | g |  | back | s | r | r | g | g |
| 0x020002DA | Giant spruce, autumn | EZ-Tree conifer | u | g |  |  | back | s | r | r | g |  |
| 0x020002DB | Tall fir, teal | EZ-Tree conifer | u | r | g |  | back | s | r | r | g |  |
| 0x020002D8 | Fir, teal | EZ-Tree conifer | u | r | g |  | back | s | r | r | g |  |
| 0x02001C39 | Spruce pair | EZ-Tree conifer | u | r | g |  | keep | s | g |  |  |  |
| 0x0200129A | Redwood | EZ-Tree conifer | u | r | g |  | keep | s | g |  |  |  |
| 0x0200129B | Redwood, shorter | EZ-Tree conifer | u | r | g |  | keep | s | g |  |  |  |
| 0x020012FE | Young redwood | EZ-Tree conifer | u | r | g |  | keep | s | g |  |  |  |
| 0x020003A2 | Small pine, snowy | EZ-Tree conifer | u | r | g |  | keep | s | g |  |  |  |
| 0x020003A3 | Middle pine, snowy | EZ-Tree conifer | u | r | g |  | back | s | r | r | g |  |
| 0x020003A4 | Large pine, snowy | EZ-Tree conifer | u | r | g |  | back | s | r | r | g |  |
| 0x020003A7 | Tall spruce, snowy | EZ-Tree conifer | u | g |  |  | back | s | r | r | g |  |
| 0x020012FB | Spruce, snowy | EZ-Tree conifer | u | r | g |  | back | s | r | r | g |  |
| 0x02000246 | Small oak | EZ-Tree broadleaf | u | r | g |  | back | s | r | g |  |  |
| 0x02000240 | Oak sapling | EZ-Tree broadleaf | u | r | g |  | back | s | r | g |  |  |
| 0x0200062C | Birch | EZ-Tree broadleaf | u | r | g |  | back | s | g |  |  |  |
| 0x0200062B | Birch, red | EZ-Tree broadleaf | u | g |  |  | back | s | g |  |  | g |
| 0x020002F6 | Spreading bush | EZ-Tree broadleaf | u | r | r | g | back | s | g |  |  |  |
| 0x020004BE | Two-lobed ash | EZ-Tree broadleaf | r | g |  |  | back | s | g |  |  | g |
| 0x020012FF | Two-lobed ash, yellow | EZ-Tree broadleaf | r | g |  |  | back | s | g |  |  |  |
| 0x02000322 | Leafy oak | EZ-Tree broadleaf | r | r | g |  | keep | s | r | g |  |  |
| 0x020003EE | Banyan, tall | Banyan maker | g |  |  |  |  |  | r | g |  |  |
| 0x020003EF | Banyan | Banyan maker | g |  |  |  |  |  | r | r | g |  |
| 0x020003ED | Banyan, low | Banyan maker | g |  |  |  |  |  | r | g |  |  |
| 0x020007D4 | Great parasol tree | Parasol maker | r | g |  |  | back | s | r | g |  |  |
| 0x020007D9 | Bent parasol tree | Parasol maker | u | r | r | g | keep |  | g |  |  |  |
| 0x020003EB | Parasol tree | Parasol maker | u | r | g |  | keep |  | g |  |  |  |
| 0x020003EA | Parasol tree, larger | Parasol maker | u | r | r | g | keep |  | g |  |  |  |
| 0x020002D7 | Elm | Elm maker | u | g |  |  | back | s | r | g |  |  |
| 0x02000251 | Giant elm | Elm maker | u | r | g |  | back | s | r | g |  |  |
| 0x020002DC | Elm, slender | Elm maker | u | r | g |  | back | s | r | g |  |  |
| 0x020012FC | Crowned tree | Crowned tree maker | u | u | r | g | back | s | g |  |  |  |
| 0x020012FD | Crowned tree, tall | Crowned tree maker | u | g |  |  | back | s | g |  |  |  |
| 0x0200009D | Crowned tree, older weeping | Crowned tree maker | u | g |  |  |  |  | g |  |  |  |
| 0x02000A35 | Clump tree | Clump tree maker | u | g |  |  |  |  | g |  |  |  |
| 0x02000A38 | Stalk tree | Stalk tree maker | u | g |  |  | keep | s | g |  |  |  |
| 0x020010C7 | Wing tree | Wing tree maker | g |  |  |  |  |  | g |  |  |  |
| 0x020010CD | Wing tree, tall | Wing tree maker | g |  |  |  |  |  | g |  |  |  |
| 0x020010C5 | Puff tree | Puff tree maker | g |  |  |  |  |  | g |  |  |  |
| 0x020002F2 | Round shrub | Shrub maker | u | r | r | g | keep |  | g |  |  |  |
| 0x020002F5 | Round shrub, ash | Shrub maker | u | r | r | g | keep |  | r | g |  |  |
| 0x020002F4 | Wide shrub | Shrub maker | u | r | r | g | keep |  | g |  |  |  |
| 0x02001C36 | Shrub, End of Retail | Shrub maker | u | u | g |  | keep |  | r | g |  |  |
| 0x02001C34 | Tall shrub | Shrub maker | u | g |  |  | keep |  | g |  |  |  |
| 0x02001C31 | Shrub, dark | Shrub maker | u | u | g |  | keep |  | r | g |  |  |
| 0x020002F3 | Column shrub | Shrub maker | u | g |  |  | keep |  | r | g |  |  |
| 0x02000A59 | Tiny shrub | Shrub maker | r | g |  |  | keep |  |  |  |  |  |
| 0x020007BC | Gnarled stump | Gnarled tree maker | r | r | r | g | keep |  |  |  |  |  |
| 0x02000BAC | Dead bush | Gnarled tree maker | r | g |  |  | keep |  | g |  |  |  |
| 0x020004C7 | Burnt tree | Dead tree maker | r | g |  |  | keep | s | g |  |  |  |
| 0x02000AB6 | Black claw | Dead tree maker | r | g |  |  | keep | s | g |  |  |  |
| 0x0200071F | Leaning dead pine | Dead tree maker | r | g |  |  | keep | s | r | g |  |  |
| 0x02000847 | Large dead tree | Dead tree maker | r | g |  |  | keep | s | r | g |  |  |
| 0x020004B1 | Palm | Palm maker | u | r | g |  | back | s | r | g |  |  |
| 0x020007DA | Fan palm | Palm maker | u | g |  |  | keep | s | g |  |  |  |
| 0x02000214 | Broad palm | Palm maker | u | g |  |  | keep | s | g |  |  |  |
| 0x02000E71 | Jungle plant | Jungle plant maker | r | g |  |  | keep |  | g |  |  |  |
| 0x02000E72 | Jungle plant, wide | Jungle plant maker | r | g |  |  | keep |  | g |  |  |  |
| 0x020004B2 | Cycad | Cycad maker | g |  |  |  |  |  |  |  |  |  |
| 0x020004BC | Leaf stalk, yellow-green | Bladed plant maker | g |  |  |  |  |  |  |  |  |  |
| 0x020004BB | Leaf stalk, dark | Bladed plant maker | g |  |  |  |  |  |  |  |  |  |
| 0x02000583 | Reed | Reed maker | g |  |  |  |  |  |  |  |  |  |
| 0x02000A37 | Drooping flower, orange | Blossom maker | r | r | g |  | keep |  |  |  |  |  |
| 0x02000B2F | Drooping flower, red | Blossom maker | r | r | g |  | keep |  |  |  |  |  |
| 0x02000B2D | Drooping flower, magenta | Blossom maker | r | r | g |  | keep |  |  |  |  |  |
| 0x02000B2E | Drooping flower, purple | Blossom maker | r | r | g |  | keep |  |  |  |  |  |
| 0x020004C1 | Tall flower, magenta | Flower maker | g |  |  |  |  |  |  |  |  |  |
| 0x020004C2 | Tall flower, crimson | Flower maker | g |  |  |  |  |  |  |  |  |  |
| 0x02000CA4 | Pod, crimson | Pod maker | g |  |  |  |  |  |  |  |  |  |
| 0x02000CA6 | Pod, amber | Pod maker | g |  |  |  |  |  |  |  |  |  |
| 0x02000CA5 | Pod, green | Pod maker | g |  |  |  |  |  |  |  |  |  |
| 0x020010C8 | Bud stalk | Bud stalk maker | g |  |  |  |  |  |  |  |  |  |
| 0x020010CE | Bud stalk, short | Bud stalk maker | g |  |  |  |  |  |  |  |  |  |
| 0x020010C9 | Webbed plant | Webbed plant maker | g |  |  |  |  |  |  |  |  |  |
| 0x020010CF | Webbed plant, low | Webbed plant maker | g |  |  |  |  |  |  |  |  |  |
| 0x020010C6 | Twig tuft | Tuft maker | g |  |  |  |  |  |  |  |  |  |
| 0x020010CC | Twig tuft, red | Tuft maker | g |  |  |  |  |  |  |  |  |  |
| 0x020010C4 | Twig tuft, thin | Tuft maker | g |  |  |  |  |  |  |  |  |  |
| 0x020010D0 | Twig tufts, four | Tuft maker | g |  |  |  |  |  |  |  |  |  |
| 0x020010CB | Brown frond | Frond maker | g |  |  |  |  |  |  |  |  |  |
| 0x02000B3B | Green mushroom, broad | Mushroom maker | g |  |  |  |  |  |  |  |  |  |
| 0x02000B39 | Green mushroom, flat | Mushroom maker | g |  |  |  |  |  |  |  |  |  |
| 0x02000B38 | Green mushroom, tall | Mushroom maker | g |  |  |  |  |  |  |  |  |  |
| 0x020003D3 | Swamp cattails | Cattail maker | g |  |  |  |  |  |  |  |  |  |
| 0x020003F7 | Dry reed tuft | Dry tuft maker | g |  |  |  |  |  |  |  |  |  |
| 0x02000B3A | Green mushroom, domed | Mushroom maker | g |  |  |  |  |  |  |  |  |  |
| 0x02000C68 | Pale mushroom, tall | Mushroom maker | g |  |  |  |  |  |  |  |  |  |
| 0x02000C69 | Pale mushroom, flat | Mushroom maker | g |  |  |  |  |  |  |  |  |  |
| 0x02000C6B | Pale mushroom, bell | Mushroom maker | g |  |  |  |  |  |  |  |  |  |
| 0x02000C6A | Pale mushroom, domed | Mushroom maker | g |  |  |  |  |  |  |  |  |  |
| 0x020014A8 | Sea fern, blue | Coral maker | r | g |  |  | keep |  |  |  |  |  |
| 0x020014A5 | Sea fern, red | Coral maker | r | g |  |  | keep |  |  |  |  |  |
| 0x020014A7 | Sea fern, green | Coral maker | r | g |  |  | keep |  |  |  |  |  |
| 0x020014AF | Sea star, red | Star plant maker | r | g |  |  | keep |  |  |  |  |  |
| 0x020014B0 | Sea star, green | Star plant maker | r | g |  |  | keep |  |  |  |  |  |
| 0x020014B2 | Anemone, green | Anemone maker | r | g |  |  | keep | s | r | g |  |  |
| 0x020014B4 | Anemone, blue | Anemone maker | r | g |  |  | keep | s | r | g |  |  |
| 0x02000247 | Cactus | cactus.py | g |  |  |  |  |  |  |  |  |  |
| 0x0200032C | Cactus, large | cactus.py | g |  |  |  |  |  |  |  |  |  |
| 0x0200032B | Cactus, round | cactus.py | g |  |  |  |  |  |  |  |  |  |

### The developer's notes (verbatim, short ids are the last four hex digits of 0x0200....)

Round 1:
- 322 Leafy oak: "These look like they are meant to be an Apple/Fruit Tree - rework with that in mind"
- 4BE Two-lobed ash: "Use the EoR as the baseline (all eras), and we need to give this an entirely different kind leaf"
- 4C7 Burnt tree: "Needs to be black and more branchy-twiggy, make it look EoR for all packs"
- 71F Leaning dead pine: "Entirely wrong color and is supposed to be a leaned over tree with moss on branches"
- 7BC Gnarled stump: "Wrong kind of plant - this is spuposed to be an almost alien-looking vine thing"
- 7D4 Great parasol tree: "Different kind of tree with broad leaves"
- 847 Large dead tree: "Entirely wrong color tree and needs moss on its branches"
- A37 Drooping flower, orange, B2D Drooping flower, magenta, B2E Drooping flower, purple, B2F Drooping flower, red: "Needs the weird alien-looking stamen to be represented more accurately - otherwise good"
- A59 Tiny shrub: "Wrong kind of plant - rework"
- AB6 Black claw: "Entirely wrong color"
- BAC Dead bush: "Needs to be more-brancy, twiggy"
- E71 Jungle plant, E72 Jungle plant, wide: "Needs fewer, larger leaves"
- 12FF Two-lobed ash, yellow: "Entirely new kind of leaf"
- 14A5 Sea fern, red, 14A7 Sea fern, green, 14A8 Sea fern, blue, 14AF Sea star, red, 14B0 Sea star, green: "Return to the original"
- 14B2 Anemone, green, 14B4 Anemone, blue: "Return to the original - but use the texture of the Pack version on the bulb body"

Round 2:
- 4B1 Palm: "Look at the trunk pattern - the former looks more like a pruned palm tree, we want that"
- A37 Drooping flower, orange, B2D Drooping flower, magenta, B2E Drooping flower, purple, B2F Drooping flower, red: "The original model may be a better bet - let's just rig it to blow in the wind"
- 12FB Spruce, snowy: "Needs a snowy base of trunk"

Round 3:
- 2F2 Round shrub: "Sparser leaves needed"
- 2F4 Wide shrub, 2F5 Round shrub, ash: "Too dark of leaves"
- 2F6 Spreading bush: "Probably a little sparser needed"
- 3EA Parasol tree, larger, 7D9 Bent parasol tree: "Flatter leaves, whiter trunk/stock"
- 7BC Gnarled stump: "I think this one should just stay with the EoR version, let's not do a custom tree"
- 12FC Crowned tree: "Good color, height needs adjustment, leaves should be drooping downward"

Keep picks (from tree-keep-picks.md; the 26 back and 39 keep are in the Pick column):
- 256, 258 pines: "Go back, but update leaf color to new"; 257: "Go back, but update leaf color - fix trunk transition"; 2D3: "Go back, but update leaf color"
- 322 Leafy oak: "Keep now, but make the leaves less dense, closer to how it was before"
- 3A2 Small pine, snowy: "Keep new but we need the leaves to have way more snow on them"
- AB6 Black claw: "Keep now, but we need to fix the trunk transition in the middle"
- 129A, 129B redwoods: "Keep now - but don't make the needles/leaves quite so dark"
- 14B2, 14B4 anemones: "Keep now, but we need the depth/relief map of the old one applied"
- 1C39 Spruce pair: "Keep now, but don't make the leaves quite so dark, bring the crown line up a bit."
- General: "be careful not to mess up trunk collision, be careful on trunk transitions"

Round 5 (chat, no saved verdicts): roots "starting too high and have the wrong shape", "certain tree types should never have these - like palm trees", then "I want to get rid of all root stuff" and "I want 0.4.45, but regenerated not to have giant bulbous trunks ... just without the trunk fitting logic". The client now collides with the drawn trunk instead (Pyreal feat/drawn-tree-collision).

Round 6:
- 240 Oak sapling, 246 Small oak, 251 Giant elm, 2D7 Elm, 2DC Elm, slender, 7D4 Great parasol tree: "Bring back the 0.4.4 version"
- 256 Middle pine, 257 Young pine, 258 Large pine, 2D3 Tall spruce, 2D8 Fir, teal, 2D9 Tall spruce, autumn, 2DA Giant spruce, autumn, 2DB Tall fir, teal, 322 Leafy oak, 3A3 Middle pine, snowy, 3A4 Large pine, snowy, 3A7 Tall spruce, snowy, 12FB Spruce, snowy: "Scale down to match original tree trunk diameter"
- 2F3 Column shrub, 1C36 Shrub, End of Retail: "Use the 0.4.4 version"
- 2F5 Round shrub, ash: "Lighten the leaves a bit"
- 3ED Banyan, low: "Scale down to match the height of the original tree. Fix the horizontal lines in the trunk root bends"
- 3EE Banyan, tall: "Scale down slightly to match the height of the original tree."
- 3EF Banyan: "Scale down slightly to match the height of the original tree. Fix the horizontal lines in the bends of the banyan tree trunk bends"
- 4B1 Palm: "Don't like the cross-hatched texture on the trunk, I want a texture much more similar to the retail"
- 71F Leaning dead pine, 847 Large dead tree: "Use the Retail model for this one, but use our updated bark textures and moss/leaf textures"
- 14B2 Anemone, green, 14B4 Anemone, blue: "Tone down the relief intensity on the bulb part by another 50%"
- 1C31 Shrub, dark: "Scale down to match the size of retail"

Round 7:
- 256, 257, 258, 2D3, 2D8, 2D9, 2DA, 2DB: "Match retail height"
- 3A3, 3A4, 3A7, 12FB: "Go back to 0.4.4 model and snowy leaves/needles, match retail height"
- 3EF Banyan: "Scale up to match retail height"

Banyan trunks (relayed in chat, 2026-11-23, not verbatim): jagged lines still showed in the offshoot trunks; slim the inner trunk so the offshoot trunks are close to its size. The developer picked 55% from three mockups, then asked for the stems to shrink too, so the whole trunk is about the size of retail's, and, after the retail overlay, to move it where retail's trunk stands.

Rounds 9 and 10 (via the screenshot session): "Keep the yellow twin as it is, but have 0x020004BE rolled back to 0.4.4. Also have 0x020002D9 rolled back to basically how it was in 0.4.4"; "The autumn trees in the cragstone shot, I think I also want those rolled back to the leaf colors they were in 0.4.4" (0x0200062B).

### State at 0.5

- On 0.4.4 models (grown by a copy of the 0.4.4 generator; gen_pack.mjs's KEPT list keeps them out of a full regrow, only `--only` grows them): 240, 246, 251, 2D7, 2DC, 2F3, 7D4, 1C36 (round 6); 3A3, 3A4, 3A7, 12FB with 0.4.4's snowy needles (round 7); 4BE one trunk with a full green crown and 2D9 with orange-brown needles (round 9). 62B has 0.4.4's orange leaves on today's shape (round 10).
- Every other tree is its 0.4.45 design with the developer's notes, grown as its generator grows it with no fitting to retail's collision; foot blended into the trunk (FLARE 0.3); conifers scaled to retail height from mesh measures; banyans scaled to retail height; 71F and 847 lean east on root plates as retail's do.
- Back on retail's own models (pack model removed): drooping flowers A37, B2D, B2E, B2F (sway entries, below); sea ferns and stars 14A5, 14A7, 14A8, 14AF, 14B0; gnarled stump 7BC (round 3: "stay with the EoR version"). Anemones 14B2, 14B4 are on retail's model with anemone.py pictures (0x05002C17, 0x05002C12) and half-depth bulb relief, halved again in round 6.
- The 0.5 manifest has 149 models: 93 `draws_on any` (the 90 plants, plus 0x0100069A, 0x02000285, 0x02000354: the hay pile and two ember beds), 13 older-era plants, 43 boulders.
- Removed tools: roots.py, blend_foot.py, fitFoot, fit_trunks.py `--to-head`, the redwood TREERING outlines. taper_trunks.py stayed out of the 26 regrown picks.

### Needle colour round (2026-11-21)

- Why: at a distance the 0.5 conifers read as solid near-black cones. Their needles were the yellow-green
  `Conifer_Needles.png` times a purple-leaning tint (`toned`), about 2% albedo, which no picture colour could
  bring to retail's hue (the picture has almost no blue).
- What: 256, 257, 258, 2D3, 2D8, 2DA, 2DB, 129A, 129B, 12FE and 1C39 draw their needles from
  `Conifer_Needles_Grey.png` (`grey_needles.py`: the picture's brightness, alpha kept, mean 0.1513 linear).
  Their tint (`crown` in gen_pack.mjs) is end of retail's crown colour, measured linear over its needles'
  area, over that mean, times `NEEDLE_GAIN` 2: at gain 1 Pyreal's lighting still drew them near-black
  beside retail.
- Left alone: 2D9 (0.4.4's autumn needles, round 9), the snowy 3A2, 3A3, 3A4, 3A7 and 12FB (0.4.4 needles,
  round 7), the older-era 3A1 and F06, and the sprig A59.
- Close up the needles read a little lighter and greener than retail's, and the teal firs bluer; the gain
  is the one knob.
- ee-pack draws each card from the level it takes over from (cards' make 2), as Pyreal's art-pack does
  since Pyreal 479b8aa5; the two packers write the same bytes, in layout 2, the only one ee-pack writes now.

### Kept deliberately

- Burnt tree 0x020004C7 at Yaraq is black on purpose: round 1 note "Needs to be black and more branchy-twiggy, make it look EoR for all packs", passed in round 2; confirmed again after the screenshot recapture. 0.4.0 drew it pale grey.
- Taller than retail was accepted in round 1 ("I don't need this changed"), later narrowed by the round 6 and 7 size notes for conifers, banyans, 322 and 1C31.
- Trees that lost wind (the 12 back on retail models and dead bush BAC) stay still, the developer's call. puffTree, wingTree and hayPile still use vertex colours the client doesn't draw; the developer passed them as they look.
- Spruce group 1C39, 1C31, 1C36 and 240 have no collision in retail; left without one.
- Small oak 246 and fruit tree 322 kept stout collision-fitted trunks at one point ("Keep collision fit"); superseded when all fitting was dropped.

### Older-era plant models (era-props review, drawn only on 1999 and 2005 records, `draws_on = "matching"`)

| Model | What | Commits | Checks |
|---|---|---|---|
| 0x02000253, 0x01000B74, 0x02000254, 0x01000B78, 0x020007A2, 0x020007A3, 0x020007A4 | fern, ferns, lilies, flower spikes EoR drew as other plants | bcbc66fd | round 1 "use our plant workflow"; built results looked right |
| 0x020002F1, 0x02000BAD, 0x02000BAE | young tree and red-brown twins as shrubs | 13fc194b, 1553379c, 018f49fe | round 2 sparser, lower; round 3 darker |
| 0x02000325 | giant tree as an elm | 13fc194b, 1553379c, 018f49fe | round 3 darker green like 2005's |
| 0x020003A1 | tall pine, EZ-Tree, dark teal | ce2b8338, 1553379c | needles near the ground |
| 0x02000F06 | fir, EZ-Tree | 1553379c, 018f49fe | needles dark green from a fifth of the way up |

The third check's fixes (018f49fe) were not shown again. Round 2 of era-props also passed a crystal 0x020003B6 as a plain keep and 0x020003B8 (lifestone book) as keep.

### Sway

`[[sway]]` for 0x02000A37, 0x02000B2F, 0x02000B2D, 0x02000B2E, wind 1 (51d3065d, Pyreal feat/retail-sway). Trees barely moved in game since Pyreal 49801dd8; Pyreal feat/tree-swing restores the swing.

#### Round 14 (12-01)
Fixed:
- Ring of picks 0x010007A3: 0x05000B2E (steel where the picture is grey)
- Snowman 0x020006FD: 0x05002B72
- Untranslated book 0x02001429: 0x05002BD0
- Pair of shoes 0x02000289: 0x05000134 (satin gloss, as round 13's boots)
- Keg with a tap 0x0200188D: 0x050029EC 0x050029ED 0x050029EE 0x05002AE2 0x05002AE3 (the grey hoop steel)
- Red pennant with a gold cup 0x0200186F: 0x05002E78 0x05002E79 (cloth)
- Stabilizing Machine 0x0200004D: 0x050012EB 0x05002A00, and the 2005 picture 0x0500040C
- Spiked hide platform 0x02001076: 0x05002873 (stitched hide on the surface recipe in place of rock), and the 2005 picture 0x05001C99
Sent back:
- Flat stone slab 0x010043DE: 0x05002EE7. Note: "Too much relief, weirdly textured"
- Kept: Tree stump with roots 0x02000852: 0x05002843; Wooden steps 0x02000278: 0x050028F0; Snow-capped rock table 0x02000841: 0x0500192C 0x05001950; Wooden beam with iron caps 0x010040C5: 0x05000D2A; Three hanging paintings 0x02001284 0x02001286 0x02001285: 0x050026D5 0x050026D4 0x050026DD; Two tied sacks 0x02000F81 0x02000F83: 0x0500216B 0x05002169; Winged totem post 0x02000A45: 0x0500282F; Pagoda tower 0x02001B75: 0x0500329A.
- Left out: plants (a cluster of pines 0x02001C3A, a giant mushroom 0x020006C7, an ivy mound 0x01004DA5), a Wheel of Fortune 0x02000C43 that draws nothing, and a tunic on a peg 0x02000E6D whose pictures 0x05002082 0x05002083 are armor.py's.

#### Round 14 Rework (12-01)
Fixed:
- Flat stone slab 0x010043DE: 0x05002EE7 (fine dressed stone on the surface recipe, held very shallow in place of the deep lumps relief.py chose)

### Aerfalle Keep props, drawn everywhere (2026-12-14)

The first props of Aerfalle Keep (landblock 0x01F5) the developer picked from a sheet of every unmodelled prop there,
drawn everywhere as `[[model]]` entries by `aged_furniture.py`. The Town Network and the Facility Hub keep their own
stand-ins, which win in their landblocks. Every picture is painted from code in the game's colours for that piece,
measured once from the game's own pictures (each channel's 2-98% texels, or a board's middle and ends) and kept in the
generator. Wood is aged as the game paints it: each board laid with one picture along its whole length, darker
towards its ends and edges, with its grain; the first round's grime clouds read as "dirty and splattered" and went.
Triangle limits are the developer's: five times retail's unless named. Review pages "Prop Review, Aerfalle Keep 1"
and its Rework.

| Prop | Verdict | Made by | Triangles (retail, limit) | Commit |
|---|---|---|---|---|
| Wooden bookcase 0x02000183 (61 in the keep, 5,137 in the game) | redo ("dirty and splattered", "gradiate the ends of the boards towards darker wood", under 600), then fixed: the Town Network's bookcase closed at the back, its books lighter (flat spines, pages alone at the ends, no cover a taller neighbour hides), the frame in the game's bookcase colours | `aged_furniture.py`, `bookcase.py` (light form) | 548 (12, 600) | cab684ea |
| Bookcase, five more looks (`[[variant.look]]` of 0x02000183) | asked for ("5 more variations... a random one on each instance"), fixed: each its own shelving (runs, gaps, a leaning book, at most one flat stack a shelf) and its own mix of three book atlases (the first, faded cloth and vellum, dark leather with bright gilt); a static takes a look by where it stands | `aged_furniture.py` | 586, 518, 538, 578, 554 (12, 600) | cab684ea |
| Wall torch 0x020001E5, 0x020001EA (39 in the keep, 34,556 in the game) | redo (under 300), then fixed: the Facility Hub's torch built lighter (fewer points in its back plate, a plain brace, four prongs), its pictures matched to the game's torch | `aged_furniture.py` | 255 (10, 300) | cab684ea |
| Wall torch, its other setups 0x020001E8, 0x020001EB, 0x0200026D, 0x0200026E, 0x02000E16, 0x0200111F and gfx 0x01000938 (12,830 in the game) | fixed 2026-12-21 from a report in dungeon 0x019E ("Why do the two torches in this scene have different models"): all eight setups draw graphics object 0x01000938 and differ only in their light's reach, but only two had the remodel; the rest now draw it too. A rebuild on retail's steel wedge and tapering torch was shown and turned down ("Use option A") | `aged_furniture.py` | 255 (10, 300) | c5da5f9f |
| Cask 0x020000A5 (17 in the keep, 10,758 in the game) | fixed, then cut to 205 triangles and rolled back on the developer's word ("closer to how it was, around 400"): the Town Network's cask, its staves and hoops in the game's cask colours, matte | `aged_furniture.py` | 346 (44, 400) | cab684ea |
| Crate 0x0200011E and gfx 0x010006B7 (6 in the keep, 2,038 in the game) | redo (new pictures, not the game's; "dirty rather than aged", the frame "too light/new"), then fixed: a frame standing 28 mm proud round each face, upright boards sunk between, a corner iron a single face each with its rivets painted | `aged_furniture.py` | 162 (12, 300 a crate) | cab684ea |
| Stacked crates 0x02000267/0x01000A4A, 0x02000266/0x01000A49, 0x01004904 (16 in the keep, 4,286 in the game) | as the crate, each crate of the stack its own, a lid on the top one | `aged_furniture.py` | 298, 434, 706 (12, 12, 44) | cab684ea |
| Bed 0x0200016D and gfx 0x010007A7 (18 in the keep, 1,953 in the game) | redo (mattress "not as dirty", skin "not as shredded", under 500), then fixed: posts with pointed caps, rails, panelled head and foot boards in the crate's wood; the mattress topped with a pelt painted as the sleeping mat's (`shapes.mjs` `BED_PELT`: the skin's edge a third as shredded, half as dirty) and the bedroll for a pillow | `aged_furniture.py`, `shapes.mjs` | 444, 256 past 10 m (32, 500) | cab684ea |
| Red crystals 0x020017AF and 0x02001780 (5 in the keep; their picture 0x050018B1 is also the red pennants', so a model of their own) | fixed (the developer chose "Own crystal model"): six-sided columns at retail's measured feet, tops and widths, with low pointed tips, drawn with the crystals' own surfaces 0x08001454/0x08001456 made clear (0.4, refraction 1.6, sparkle) | `aged_furniture.py` | 18 and 72 (16 and 52, limits 80 and 260) | abd1880c |
| Vat 0x0200016C (1 in the keep) | fixed in "Prop Review, Aerfalle Keep 4" ("the barrel's techniques at about its count, filled with water that keeps the updated water"): twelve oak staves as the cask's, three iron hoops standing proud, a thick rim, the water face drawn with the game's water surface 0x08000262 so Pyreal's water still draws it | `aged_furniture.py` | 300 (60, about the cask's 346) | 870630df |
| Candle holders: tall iron 0x020005D8, 0x020016B3, 0x02001AAE (gfx 0x01001774); iron 0x020005D9, 0x0200190D, 0x02001AAF (gfx 0x01001775); candles 0x02000DB4-0x02000DBA (gfx 0x01002B7D), 0x02000107, 0x02001951 (gfx 0x0100068F); Bronze Candlestick 0x02000106 (gfx 0x0100068E); brass three-candle holder 0x02000105, 0x02000B8D (gfx 0x0100068A); wall candle 0x02000BE9 | fixed in "Prop Review, Aerfalle Keep 5" after round 4's "no drips", wood holder faults, bronze and tripod worse: every holder back on the game's design and size; iron straps, post and six-sided pan; the Bronze Candlestick as the game's square hourglass all in dark wood; brass plate, stem, bar and three cups; each candle with modelled drips from an uneven melted crown | `candles.py` | candles about 100; iron 296 (51), Bronze Candlestick 200 (40), wall 190 (46), loose candles 120 (20), brass holder 378 (44) | 17d6e95e |
| Lectern 0x020002FD and gfx 0x01000D33 | fixed in "Prop Review, Aerfalle Keep 5" after round 4's "wrong hue, match the footprint": the game's bevelled plinth, post and sloping desk at retail's outline, framed sunk panels of three boards, the wood the lectern's own warm orange brown | `aged_furniture.py` | 116 (28, limit 250) | 17d6e95e |
| Stone fire bowl 0x02000287, 0x02000104, 0x02000286, 0x020005B5, 0x020005B6, 0x02000625-0x0200062A, 0x02001944, 0x02001A7E and gfx 0x01000687 | fixed in "Prop Review, Aerfalle Keep 6" after round 4's "stone wrong, coals like mosaic tile" and round 5's "double the facets, chamfer the legs, up to 500": granular stone in the game's six stone colours, a twelve-sided bowl on the game's six corners, legs chamfered 4 cm, a heap of glowing coals | `braziers.py` | 492 (89, limit 500) | 2aaa5174 |
| Triple brazier 0x02000355-0x02000358 and gfx 0x01000E5A | fixed in "Prop Review, Aerfalle Keep 6" after round 4's "coals bad, hang it by a chain card" and round 5's "coals should glow and light" and "a much thicker chain": banded iron baskets in matte forged iron, coals glowing in their gaps and edges, a stout chain card (links 25 cm, 14 cm wide) to the ceiling; the game's lamp replaced by three ember lights over the coals (`[[variant.light]]`, one `[[light]]` for older readers), each at the pack's 100,000-lumen most, about a fifth of the game's lamp | `braziers.py` | 568 (66, limit 600) | 2aaa5174 |
| Black stone gateway 0x02000BD8 | fixed in "Prop Review, Aerfalle Keep 6" after round 4's "wrong shape, texture and material only" and round 5's "chamfer the top block a little": the game's corners in the basalt spires' pictures, every long edge chamfered 2.5 cm, the lintel's ends 3 cm | `gateway.py` | 140 (36, limit 180) | 2aaa5174 |
| Wall brazier 0x02000346, 0x0200034B, 0x0200034C and gfx 0x01000E5E | fixed in "Prop Review, Aerfalle Keep 7" after round 4's "glitches, coals garbage", round 5's "coals should glow and light" and round 6's "twice the facets, a half bowl": a banded iron half bowl of eight facets, its back flat to the wall, at the game's size; the glowing coal heap; the game's lamp replaced by four orange (1,800 K) ember lights across the coals (`[[variant.light]]`, one `[[light]]` for older readers) | `braziers.py` | 234 (16, limit 250) | 530b6d15 |
| Giant stone head 0x020003B1 and gfx 0x0100286E | fixed in "Prop Review, Aerfalle Keep 8": round 5's own repaints were abandoned ("the faces are all terrible"); the developer's Gemini texture set ("Generated with Gemini", `generators/giant_head/gemini.webp`) laid onto the head's picture layout in the game's colours; retail's mesh with every point kept (the outline and collision unchanged), the face refined where Gemini's height map most differs, new points moved up to 20 cm, cracks left to the normal map; the ear and strip keep the head's own surfaces. The developer set its limit at 1,250 | `giant_head.py` | 1,199 (164, limit 1,250) | 0460f42d |
| Stone plinth 0x02000275 (9 in the keep; its gfx 0x01000C19 is shared with other setups, so the setup alone is keyed) | fixed in "Aerfalle Stone Furniture Review, Round 1": retail's stepped foot, fluted shaft and capital, the foot's top edge and the capital's overhang chamfered 2 cm, the shaft's corners cut, every corner a few millimetres unevenly worn, in pictures generated with Gemini from the game's (`generators/aerfalle_furniture/`) in the game's colours; round 2 passed it in the second Gemini pictures, made from the game's at their own size | `aerfalle_furniture.py` | 114 (44, 220) | f48a35e6, 4782f6d6 |
| Stone arch bracket gfx 0x01000DEC (460 placed alone) and its one-part setup 0x020006F6 (8 in the keep) | fixed in "Aerfalle Stone Furniture Review, Round 1": the underside curved smoothly through retail's points, both faces' edges chamfered, still meeting the wall and ceiling as retail does, in the Gemini fluted stone; round 2 passed it in the second pictures | `aerfalle_furniture.py` | 80 (16, 80) | f48a35e6, 4782f6d6 |
| Stone settee 0x02000122 and its gfx 0x010006C5 where placed alone | fixed in "Aerfalle Stone Furniture Review, Round 3": retail's seat, two cushions, three back panels, pedestals and scrolled arms, every edge chamfered 4 cm (the cushion fronts and back ridge 6 cm) and shaded round, every corner a few millimetres unevenly worn, in the second Gemini pictures; the arms laid with their own even picture places, as retail's stretch the stone up to 25 times | `aerfalle_furniture.py` | 288 (62, 310) | e19d6f73 |
| Stone throne 0x02000187 and its gfx 0x010007B4 where placed alone | fixed in "Aerfalle Stone Furniture Review, Round 2": retail's seat, scrolled arms and three back courses, every edge chamfered 4 cm (the cushion front 6 cm) and shaded round, the back's thin top edge 2 cm, every corner a few millimetres unevenly worn, in the second Gemini pictures | `aerfalle_furniture.py` | 306 (62, 310) | 4782f6d6 |
| Painted altar 0x02000969 | fixed in "Aerfalle Stone Furniture Review, Round 2": retail's base, stem and top slab, chamfered and worn; the frieze, sunbursts and frame tile kept, carved into the stone in Gemini pictures made from the game's at their own size (round 1's, made from 4x copies, had turned the art to raised squares) | `aerfalle_furniture.py` | 114 (30, 150) | 4782f6d6 |
| Plain altar 0x02000274 | fixed in "Aerfalle Stone Furniture Review, Round 2": the painted altar's shape in the second Gemini plain stone | `aerfalle_furniture.py` | 114 (30, 150) | 4782f6d6 |
| Stone torch sconce 0x020005C3, 0x020005C0; 6 m stone pillar gfx 0x01000DED; font 0x02000116; fountain 0x0200027F | fixed in "Prop Review, Aerfalle Keep stone" (round aerstone1) after code-painted stone failed ("failing to texture well at all"): the developer's Gemini sheets ("Generated with Gemini", `generators/aerfalle_stone/`: worked stone block, carved roots, carved face) laid on retail's meshes and picture places, each face its own flat normal; the water keeps the game's surface 0x080001A1 so Pyreal draws it as water and the fountain's jets stay the game's. The standing stones (0x0200071E, 0x02000374, 0x02000375: "show me this texture, I think it needs rework") went to another thread | `aerfalle_stone.py` | 10, 24, 38, 68 (retail's own) | 9a1a285a |
| Small dolmen 0x02000418 | redo in round aerstone1 ("too pitted, tone down the relief map"); round aerstone2's softened sheet was set aside for the developer's new Gemini rock sheet (`generators/aerfalle_stone/rock.jpg`), used as given, fixed in round aerstone3 | `aerfalle_stone.py` | 48 (retail's own) | 1aa4b5c0 |
| Tattered banner 0x02000186 and gfx 0x0100061D | fixed in "Prop Review, Aerfalle Keep Gemini": the developer's Gemini banner ("Generated with Gemini", `generators/aerfalle_gemini/banner.jpeg`) on the game's card, the hide, rod and horns cut out, both sides, in the game's colours | `aerfalle_gemini.py` | 2 (2) | 475bd65e |
| Hanging chain gfx 0x01000E0E | fixed in "Prop Review, Aerfalle Keep Gemini": the developer's Gemini links (`generators/aerfalle_gemini/chain.jpeg`) on two crossed cut-out cards at the game's size, four links down it. Swinging like the cobwebs needs Pyreal | `aerfalle_gemini.py` | 4 (2) | 475bd65e |
| Mossy sandstone spire 0x02000397 and gfx 0x01000F3C | passed in "Prop Review, Aerfalle Keep Spire Hood 2" after Gemini pictures ("hood messed up"), a carved head ("terrible ... glitched"), Ethangar's Robe's hood ("isn't working") and a first point-sculpted hood ("clipping lines"): the game's pictures throughout; the pillar the game's shape cut once finer, edges worn, foot and the shelf under the head held; the hood sculpted from the game's key points (peak, hem and corner slices, brim) as body slices and a crown cap, one closed shell 3 cm thick toward its middle line, its hem under the shelf; the game's own face kept inside it, as the developer chose after seeing it with the new hood. The developer set its limit at 920 ("about 500 for the head ... we don't have that many of these") | `sandstone_spire.py` | 892 (147, limit 920) | 89d17d79 |
| Wooden bench 0x02000120 and gfx 0x010006BE | fixed in "Prop Review, Aerfalle Keep Wood" ("use our same wood generation ... not much more complicated"): the game's two trestles, chamfered, and its seat bevelled below, in the lectern's wood (the game draws them with the lectern's pictures) | `aged_furniture.py` | 52 (32, limit 160) | d94570f0 |
| Stool 0x02000185 and gfx 0x010007B3 | fixed in "Prop Review, Aerfalle Keep Wood": four splayed chamfered legs under a top of three boards | `aged_furniture.py` | 84 (52, limit 260) | d94570f0 |
| Desk 0x02000272 and gfx 0x01000C13 | fixed in "Prop Review, Aerfalle Keep Wood": four chamfered legs, board panels 2 cm thick at its ends and back, a top of three boards | `aged_furniture.py` | 120 (58, limit 290) | d94570f0 |
| Round table 0x020002FC and gfx 0x01000176 | fixed in "Prop Review, Aerfalle Keep Round Table" after the wood round's "Increase closer to the polygon limit to make the top a bit rounder": the game's tapering post, chamfered, under a 28-sided top of three boards as wide as the game's octagon across its corners, one board laid round its rim | `aged_furniture.py` | 180 (38, limit 190) | 7e00887a |
| Plank table 0x0200011F, chair 0x02000121 and long table 0x020002FB | fixed in "Prop Review, Aerfalle Keep Wood": never remodelled in the keep before (their models were the Facility Hub's and the Town Network's [[variant.local]] alone); tables as the others, the chair with its back legs rising as leaning stiles, a seat and back of the crate's boards and iron corner plates. Keyed by setup alone, so the Hub and Town Network keep theirs | `aged_furniture.py` | 84, 144, 84 (52 each, limit 260) | d94570f0 |
| Rope-hung platform 0x02000222 | fixed in "Prop Review, Aerfalle Keep Wood" ("the same techniques we did for other rope bridges, but the aged wood"): three boards across for each of the game's ten planks, where it walks, its gaps kept; two stringers along the sag; wedge end posts iron-banded; eight-sided middle posts under iron caps; round three-strand ropes (shapes.mjs's Gen_Rope twist, painted here) where the game's rope cards hang; wood in 0x05002620's colour | `aged_furniture.py` | 1,592 (332, limit 1,660) | d94570f0 |
| Paper lantern 0x020001BD (1 in the keep), 0x0200010C, 0x020001BA-0x020001BF, 0x02000283, 0x02000284, the Aluvian Lamp 0x02001005 and gfx 0x01000621 (about 5,470 in the game) | fixed in "Prop Review, Aerfalle Keep Lantern" round 2 after round 1's metal top, bottom and frame went back ("all elements of the lamp, outside of the glass itself, ... somewhat shiny/reflective metal (but relatively brushed / diffuse)"): the game's six-sided body, wider roof and folded strap; everything but the paper fully metal and brushed (copper roof in five spun bands darkening to its rim, copper strap, bronze posts, rails and plinth), lighter than the game's pictures so they keep its hues in a dim room; the paper painted as lit from behind and glowing, matched to the game's paper; the game's lamp kept | `lantern.py` | 150 (30, limit 150) | 5fb954b6 |
| Lady of Aerlinthe's Ornate Chest 0x02000F7A (weenie 28047, 1 in the keep) | fixed in "Prop Review, Lady of Aerlinthe's Ornate Chest" ("Redo this chest entirely"; then the developer's Gemini texture set, "all of the turquoise sections a gemstone material, the rest metal"): a new body and lid in the game's outline as a `[[variant.skin]]` on the game's two parts, so the lid still opens; panels set back 8 mm between chamfered corner posts, a rim and a base band; the game's five-sided lid with end straps and lips; the lock plate 8 mm proud with four modelled sapphires. Gemini's four sheets ("Generated with Gemini", `generators/ornate_chest/`) laid over whole faces inside and out as the game's are, stretched onto the modelled posts, rim, band and frame; iron matched to the game's by brightness in its tint, turquoise by colour; turquoise polished stone (no metal), the rest metal. Pyreal's clear, refraction and sparkle need a whole material bound to a retail surface, so the turquoise has none. On 2026-12-17 its side emblem was made to glow softly (see Legendary Chest below) | `ornate_chest.py` | 234 (60, limit 300) | 328b7565 |
| Skeleton remains 0x020003CC, 0x020003CD and skull 0x02000305 (their pictures 0x05002B9C; 0x05000E2B, 0x05000E2D, 0x05000E31, 0x05000E32) | abandoned in "Prop Review, Aerfalle Keep bones": round 1's models cut from an open CT scan (NIH 3D 3DPX-016838) were "completely mangled" at the raised limits of 2,900 and 900; round 2's Gemini colour, height and normal maps on retail's meshes were "worse than retail". On the developer's word every skeleton change came out, relief maps included: the five pictures' materials (relief.py's for the remains, armor.py's for the skull, and relief.py's 2005 jaw) are gone, their armor.tsv rows removed, and tables/recipes.tsv lists them as none, so they draw as retail does. To be approached again another time | none | retail 288 and 60 | 23e2bd85 |
| Wooden bridge 0x02000225 (Aerfalle Keep's server object over the lava hall; 92 places in the game's dungeons) | fixed in "Prop Review, Aerfalle Keep Bridges 2" after round 1 ("use similar generators to the other bridge models"): built as the rope bridge is, from its board picture, rope and timbers; three boards across for each of the game's planks, each bundle shod in riveted iron at both ends as the game's planks are (the band colours of 0x05002620, new picture `shoe`); two stringers; six-sided posts on the deck, halved at its ends with their backs closed, iron-banded at the foot; straight rope rails at the game's two heights in iron sleeves. Every bridge post's top coated in tar after a metal cap was turned down ("simply-colored", then "I don't like the metal cap at all ... black somewhat-reflective ... tar-coating", then "a little too glossy"): flat, near black, a soft sheen, 3 mm thick and 3 cm down the sides | `aged_furniture.py` | 1,256 (256, limit 1,280) | e56f730e |
| Rope-hung platform 0x02000222, again | fixed in "Prop Review, Aerfalle Keep Bridges 2" to match the other two bridges ("give metal caps to all to be consistent", then tar): every post's top tarred, the middle posts back to the game's 0.7 m, their iron (foot bands) in the wooden bridge's grey-green; its straight under rope two points, not five | `aged_furniture.py` | 1,588 (332, limit 1,660) | e56f730e |
| Rope and wooden bridge 0x02000224 (96 places; 0x02000FEE is the same and placed nowhere) | fixed in "Prop Review, Aerfalle Keep Bridges 2": built from the two bridges' own halves as the game joins them, the rope bridge's west half, its eight-sided middle posts and the wooden bridge's east half, its rails starting at the rope bridge's post | `aged_furniture.py` | 1,408 (294, limit 1,470) | e56f730e |

Triangles in view at Aerfalle Keep: the library 828 in retail, 15,398 with the looks; the store room 8,878, 11,418; the
barracks 608, 2,256. The doors are their own branches (door-dungeon, door-prison).

### Aerfalle Keep props, the rest (2026-12-15)

Six more of the keep's props, built anew on branch aer-misc by `aerfalle_misc.py` and judged on the review page "Prop
Review, Aerfalle Keep misc 1" (retail, pack main and the fix, in the studio and in their rooms). Each keeps retail's
outline, footprint and hue within five times retail's triangles; every picture is painted from code in the game's
colours, and the two crystals are drawn with their own retail surfaces. Pack models are visual only: retail's
collision stays.

| Prop | Verdict | Made by | Triangles (retail, limit) | Commit |
|---|---|---|---|---|
| Books and scrolls: rolled scrolls 0x02000158, open book 0x02000154, open scroll 0x0200018A (the library, cell 0x01F5016E; the book in 718 places, the open scroll in 292) | fixed: parchment painted anew with brown handwriting and a red wax seal, the rolls as wide as retail's with the writing round them, spiral ends and turned dark wood knobs; the book's pages curving from the gutter, the leaves' edges shown, a dark blue leather cover | `aerfalle_misc.py` | 316 (74, 370); 106 (24, 120); 364 (74, 370) | f1d9762f |
| Iron fire pot 0x02000624 (548 places) | fixed: retail's six-sided hourglass with its corners rounded, dark green-grey hammered iron with three rivets a side, a heap of glowing coals under the game's flame | `aerfalle_misc.py` | 228 (46, 230) | f1d9762f |
| Crystal shard gfx 0x01000D86 (63 places) | fixed: retail's double point cut to eight sides, drawn with its own surface 0x080004D1 made clear as the red crystals are (0.4, refraction 1.6, sparkle) | `aerfalle_misc.py` | 32 (8, 40) | f1d9762f |
| Nexus-keyed mana shard 0x020018C9 (one, cell 0x01F5015D) | fixed: retail's six-sided crystal broken at a swelling middle with clustered points, its own surface 0x08000B2E solid and polished (gloss 0.9), since its mana field washed a clear one pale; three beaten-gold straps. The Mana Stone items (0x020004B9, the same part) were left out | `aerfalle_misc.py` | 240 (54, 270) | f1d9762f |
| Wall lever 0x020004B5: plate 0x010012C5, arm 0x010012C6 (306 places) | fixed: each part its own `[[model]]` keyed by its gfxobj, so the arm still swings on retail's pivot in animation 0x030006DB; the plate and a darker boss in dressed stone, an iron pin, an oak handle in an iron socket and cap | `aerfalle_misc.py` | 38 (10, 50); 154 (32, 160) | f1d9762f |
| Grub carcass 0x020004D4 (one, cell 0x01F50190) | keep ("Leave it as it was"): retail's model stays; the remodel was taken out of the generator | | | |

### Looked at and left alone, or never reviewed

- Round 1 "Also in the pack" extras, offered and left empty: 43 boulders.py rock models, the six ground cover kinds, the hay pile and two ember beds. Boulder ids (43): 0x0100063D 0x01000A7B-0A7D 0x01000AB8 0x01000E0D 0x01001080 0x01001085 0x01001621 0x01001CCB 0x010036AD-36AE 0x01003A6B-3A6D 0x01004628 0x020003CB 0x020003E0 0x020003E2-03E3 0x020005C9-05D0 0x0200068C 0x020006C8 0x020006CC 0x020006CF 0x0200087C 0x020014A1-14A3 0x020014B5 0x020015D8-15D9 0x02001A22 0x02001A44-1A45 0x02001A9A
- Cacti 0x02000247, 0x0200032C, 0x0200032B (cactus.py): passed in round 1, never changed after.
- King's Crown water lily 0x020003D2 and round 4 prop plants (0x02000254, 0x010032CD, 0x020010CA, 0x0200009E, 0x01000DF0, 0x020004B0, 0x02001135, 0x020003F9) were sent "to the plants review" by the prop review and made anew on 2026-12-30 ("Remaining plants" above).
- End of Retail plants left on retail's models on purpose: the pool with a little tree 0x02000227 and 0x01000A22 (its water is a material), and the drooping flowers, sea ferns, sea stars, anemones and gnarled stump (the developer's earlier decision). 2005's rock with ferns 0x02001065 is another, blue-grey rock and keeps retail's.
- Jungle tree atlas 0x05002601 and fern 0x050025F5: cut-out maps only (ground round 25, good).

### Branches (all inside archive/combined-before-squash-2026-11-21, content in 0.5)

era-props 018f49fe (older plants), era-props-trees e318f41e (rounds 1-4 and trunk fits), era-props-trees-sway 51d3065d, tree-picks c98a22b3 (picks, rounds 5-8), tree-rollback-044 15ec42da (round 9), tree-birch-044 703efe54 (round 10), trunk-taper d849fff5 (also in archive/pack-history-2026-11-21). Worktrees: dereth-enhanced-environment-wt/trees-review, tree-picks, era-props, flower-sway.

## 2. Armour and clothing

Scope: End of Retail pictures worn by characters, made by armor.py from `tables/armor.tsv` (one row per picture,
its suit, its parts). Every row in that table has been reviewed or is in the open round below. Review page
"Armour Review"; renders and lists in review notes armor-relief/
(textures.tsv for rounds 1-2, remaining.txt, clothing1-5/).

### Rounds

| Round (page round) | Date | Pictures | Cards | Verdict | Pack commit |
|---|---|---|---|---|---|
| Armour 1 (1): studded, chain, leather, plate | 11-19 made, 11-20 reviewed | 55 | 28 | 28 good, 0 bad | 5ef7f578 |
| Armour 2 (2): 20 sets, first pass | 11-20 | 216 | 140 | 140 good, 0 bad | 420a824a; rounds 1+2 squashed as 6b7ec972 |
| Armour 3 (3): last 18 sets with helms | 11-20 | 188 (185 + runic helms 0x050020D6-20D8) | 169 incl. 43 helm cards | 169 good | 3c6ea807 + 4d26ddbc, squashed 1cf20584 |
| Armour 4 (4): single pieces | 11-20 | 200 (111 items: 31 one-off helms, 80 coats, breastplates, leggings, gauntlets, boots, sleeves) | 216 | all good (the developer in chat, no page submit) | 22236daf |
| Clothing 1 (5): shirts and pants | 11-20 | 102 (51 bases) | 130 | all good (chat) | 522fdcc1 |
| Clothing 2 (6): robes, gowns, dresses | 11-20 | 260 (45 bases) | 214 | all good (chat) | e42df693 |
| Clothing 3 (7): masks, creature heads | 11-20 | 122 (64 bases) | 251 | all good except White Rabbit Mask 0x05002C26 ("too crinkled") | 2c9c8454 |
| Clothing 4 (8): hats, crowns, hoods | 11-20 | 57, plus the rabbit reworked as `hair` | 135 | hats all good; rabbit rework not marked | 16850eb9 |
| Clothing 5 (9): cloaks, slippers, apron, gloves, armbands, buckler cover | 11-20 | 33 (23 pieces) | 96 incl. rabbit | no verdict found in notes or transcripts | a6448419 |
| 0.5 | 11-21 | | | squashed into 1e0b6b0f | fbaee071 |

Before these rounds: Ethangar's Robe silk sheen was removed (silk.py and materials 0x0500E300-E308 gone, b0519de3, v0.3); its deep-cowl hood (the developer picked option 3, 2026-11-19) is a dat overlay, not the pack.

### Ids by round and suit

Suit names are `tables/armor.tsv`'s second column.

#### Armour round 1 (55)
- studded (13): 0x05000262 0x05000266 0x050002B5 0x050002DA 0x050002E2 0x050002E4-02E5 0x050002E7-02E8 0x050003D1 0x05000EC4 0x05000EC7 0x0500203E
- chain (12): 0x050000AA 0x050002B6 0x050002BB 0x050002C1 0x050002C8-02C9 0x050002CC 0x050002D1 0x050003CC 0x05000EC2-0EC3 0x0500203F
- leather (19): 0x050003CB 0x050003CE 0x0500222A-223A
- plate (11): 0x05000264-0265 0x050002B8 0x050002C6 0x050002CD 0x050002CF-02D0 0x050002D9 0x050002DF-02E0 0x0500203D
#### Armour round 2 (216)
- covenant (17): 0x050016D7 0x05001F9A-1FA9
- yoroi (10): 0x0500009C 0x050002BA 0x05000A8F-0A90 0x05000E65-0E6A
- scale (15): 0x05000263 0x05000267 0x050002B7 0x050002D2-02D5 0x050002D7-02D8 0x050002E1 0x050003CD 0x050003D0 0x05000EC6 0x05002040 0x0500315A
- helms (10): 0x0500019A 0x050003C8-03C9 0x05000EC8-0EC9 0x05001A45 0x05001A49 0x05001A4D 0x05001A91 0x05001A95
- diforsa (1): 0x05002AC4
- haebrean (10): 0x05002F28-2F30 0x05002F70
- alduressa (1): 0x05002AC3
- chiran (17): 0x05000CC0 0x05002396-23A5
- knorr (10): 0x05002F8C-2F95
- nariyid (11): 0x050023B4-23BE
- lorica (14): 0x050023A6-23B3
- koujia (8): 0x050001BA-01BD 0x050001C1-01C2 0x050001C7-01C8
- celdon (8): 0x0500009B 0x0500009D-009E 0x050000A7 0x0500018B 0x05000195 0x0500019B 0x0500019E
- amuli (7): 0x05001892-1898
- olthoi (37): 0x05002182 0x05002195-21A4 0x05002DD0 0x05002DD3 0x05002E18-2E29
- academy (6): 0x05001AF9-1AFE
- shadow (9): 0x0500301E-3026
- armoredillo (7): 0x050020EE 0x05002208-220A 0x0500220C-220E
- gromnie (15): 0x050002C7 0x05000EF8 0x050024B2 0x050024B4-24B6 0x050024B8-24BE 0x050024C0-24C1
- feet (3): 0x05002227-2229
#### Armour round 3 (188)
- olthoi-plain (19): 0x05001A44 0x05001A46-1A48 0x05001C46 0x0500217D-217E 0x05002181 0x05002185 0x0500218A-218B 0x05002DCE-2DCF 0x05002DD1-2DD2 0x05002DD5-2DD8
- o-yoroi (16): 0x050032A8-32AA 0x050032AD 0x050032B3-32B4 0x050032B8-32BD 0x050032C0-32C2 0x050032EB
- celestial-hand (15): 0x05002DE1 0x05002E3D-2E3F 0x05002E41-2E45 0x05002E47-2E4C
- eldrytch-web (15): 0x05002DE2 0x05002E58-2E65
- perfect-light (13): 0x05002DB8-2DBC 0x05002DD9-2DDB 0x05002DE4-2DE8
- noble (11): 0x0500257F-2589
- radiant-blood (13): 0x05002CBB 0x05002DE3 0x05002E4D-2E57
- fine-olthoi (9): 0x0500217C 0x0500217F-2180 0x05002183-2184 0x05002186-2189
- auroric-exarch (14): 0x050020CD-20DA
- leikotha (8): 0x05002B3B 0x05002B3D 0x05002B40 0x05002B42 0x05002B44-2B45 0x05002B47 0x05002B49
- ancient-armored (9): 0x05002388 0x0500242C 0x050024DB-24DD 0x050025A9-25AC
- gelidite (9): 0x05002B28 0x05002B3E-2B3F 0x05002B41 0x05002B43 0x05002B46 0x05002B48 0x05002B4A-2B4B
- prismatic-shadow (9): 0x050032FC-3304
- ancient-relic (7): 0x05002CA3 0x05002CA7-2CA9 0x05002CAC-2CAE
- exarch-plate (7): 0x05001B35-1B3B
- prismatic-celdon (7): 0x05002C4A-2C50
- thaumaturgic-plate (7): 0x05001B2E-1B34
#### Armour round 4, single pieces (200)
- sleeves-gloves (4): 0x050002C4 0x05001C09-1C0A 0x05002AD8
- jerkins (1): 0x050002CA
- leggings (15): 0x05000EFA 0x05002119-211A 0x0500211D 0x05002219-221B 0x05002220 0x050022AF-22B0 0x05002A8B-2A8E 0x05002ADA
- boots (17): 0x0500181E 0x05001979-197B 0x05001BCB-1BCC 0x050021D0-21D2 0x050022AA 0x05002A93-2A94 0x05002B29-2B2A 0x05002B4D 0x05002C3D-2C3E
- furs (9): 0x05001876 0x0500221C-221F 0x050022AB-22AE
- trench-coat (8): 0x05001878 0x0500187A-187B 0x0500187F-1880 0x0500188C 0x0500188F-1890
- helms-single (49): 0x05001A41-1A42 0x05001A4B-1A4C 0x05001A63 0x05001A93 0x05001B0D-1B13 0x05001BD0 0x05001BD3 0x05001BDB 0x05001C4C-1C4D 0x05001E8B-1E8D 0x05002202-2207 0x050022E6-22E7 0x05002309-230A 0x05002418-241B 0x05002ADB 0x05002B3C 0x05002B4C 0x05002BAC 0x05002BDE 0x05002C04 0x05002C8B 0x05002D13-2D16 0x05002D8E-2D90
- snake-skin (6): 0x05001BCD-1BCF 0x05001BD1-1BD2 0x05001BD4
- renegade (9): 0x05001C0C-1C0D 0x05001C0F-1C11 0x05001C1F 0x050023DF-23E1
- gauntlets (8): 0x05002041 0x05002143 0x05002AD3-2AD4 0x05002B53 0x05002C33 0x05002C6B 0x050032E1
- olthoi-fighter (1): 0x05002130
- hides (6): 0x050022B9-22BE
- ornate-tumerok (2): 0x05002413-2414
- ancient-armored (1): 0x0500242D
- wings (3): 0x050024B3 0x050024B7 0x050024BF
- gromnie-amuli (7): 0x050024C2-24C8
- girths (2): 0x050025AF-25B0
- tenassa (1): 0x05002AC5
- invader-lord-helms (8): 0x05002AE7-2AEE
- breastplates (7): 0x05002AF0 0x05002C23-2C25 0x05002CCE-2CD0
- coats (5): 0x05002B4E-2B52
- squalid (7): 0x05002BAD-2BB3
- prismatic-amuli (7): 0x05002C43-2C49
- relic-alduressa (1): 0x05002CA2
- ancient-relic (4): 0x05002CA4-2CA6 0x05002CAB
- noble-relic (12): 0x05002CAF-2CBA
#### Clothing round 1, shirts and pants (102)
- aerlinthe-shirts (5): 0x05001968-196C
- plain-shirts-pants (11): 0x050000A1 0x0500025D-025F 0x050002BD-02BE 0x050003CF 0x05000BB0 0x05000CBE 0x05000CEA 0x0500140D
- aphus (6): 0x050024A4-24A9
- battle-sparring (11): 0x050022EE-22F8
- tunics (4): 0x05002AAD-2AB0
- hide-shirts (9): 0x05002415-2417 0x05002BFC-2C01
- dapper-suit (7): 0x05002249-224F
- guardian-uniform (7): 0x05001E4C-1E52
- jaleh-chain (3): 0x05002118 0x0500211B-211C
- loincloth (1): 0x0500243C
- olthoi-fighter (3): 0x05002127-2128 0x0500212F
- poets-shirts (4): 0x05002A8F-2A92
- shou-jen (17): 0x05002CD1 0x05002CD4-2CD9 0x050032D3 0x050032D6-32DE
- shreth-hide (2): 0x05001AFF-1B00
- silken-wrap (8): 0x0500249B-249E 0x050024A0-24A3
- tusker-island (4): 0x05002082-2085
#### Clothing round 2, robes, gowns, dresses (260)
- aerfalle-pallium (3): 0x05001879 0x0500187C-187D
- ancient-armored-vestment (4): 0x0500233A-233D
- society-robes (30): 0x0500258A-2596 0x05002598-25A8
- asherons-raiment (8): 0x05002153-215A
- siraluun-dress (7): 0x05001A10 0x05001DE8-1DE9 0x05001DEB-1DEC 0x05001DF2-1DF3
- plain-robes (7): 0x0500187E 0x05001881-1885 0x05002ABF
- celestial-hand-robe (12): 0x050030BC-30BD 0x050030BF-30C8
- dho-robe (7): 0x0500310C-310D 0x05003110-3114
- doppelganger-robe (9): 0x050025E6-25EE
- eldrytch-web-robe (6): 0x050030C9-30CE
- elemental-master-robe (10): 0x05001FC0-1FC9
- elena-gown (6): 0x05002AB5-2AB6 0x05002AB8 0x05002ABA-2ABC
- empyrean-robe (3): 0x05002D3C-2D3E
- perfect-light-robe (16): 0x0500304C-305B
- envoys-robe (10): 0x050022FF-2308
- gelidite-robe (9): 0x050022DD-22E5
- reedshark-robe (10): 0x0500220F-2218
- kireth-gown (8): 0x05001A08-1A0F
- kiyafa-robe (11): 0x05001A11-1A18 0x05001A1B-1A1C 0x05001A20
- sasalia-dress (7): 0x05001A19-1A1A 0x05001A1D-1A1F 0x05001A21-1A22
- utter-darkness-robe (16): 0x05003280-328F
- luminous-robe (7): 0x05002BA4-2BAA
- martines-robe (8): 0x05001FF0-1FF7
- plaguefang-robe (8): 0x050022B1-22B8
- radiant-blood-robe (10): 0x050030CF-30D8
- realaidain-raiment (8): 0x050023BF-23C6
- shadows-garb (2): 0x05001A64 0x05001A66
- sleek-dress (9): 0x05002240-2248
- tessera-gown (6): 0x05002AB2-2AB4 0x05002AB7 0x05002AB9 0x05002ABE
- toga (3): 0x05002AC0-2AC2
#### Clothing round 3, masks (122)
- cloth-masks (24): 0x05001886 0x050019E8 0x050019EA-19EB 0x050019EE-19EF 0x05001AEF 0x05001DAB 0x05001E13 0x0500223C 0x0500264C 0x05002B73 0x05002C54-2C55 0x05002CDA 0x05002D11-2D12 0x05002DB3-2DB7 0x05002FAC 0x050032DF
- bone-masks (18): 0x05000E2B 0x05000E2D 0x05000E31-0E32 0x05001A3C 0x05001E14 0x05001E22 0x05001F66 0x0500202B 0x050021E5 0x050021E8 0x05002318 0x05002CE1-2CE2 0x05002F8A 0x05003306 0x0500330B 0x0500330D
- metal-masks (10): 0x05001AED-1AEE 0x05002136 0x050021DB 0x050021E6-21E7 0x05002D10 0x05002DFD 0x05002E03 0x05002E0A
- fur-masks (16): 0x050019C9-19CA 0x050019D0 0x05001A68 0x05001AE8 0x05001AEC 0x05001F61 0x050023CF 0x050023D3 0x0500257D 0x05002AC6 0x05002C26 0x05002DA6-2DA9
- hide-masks (54): 0x0500001B 0x0500001D 0x05000058 0x0500005B 0x05000C01 0x05000C04 0x05000C07 0x05001405 0x05001408 0x0500140B-140C 0x05001873 0x050018EF 0x050018F1-18F2 0x0500195B-195D 0x050019F4-19F5 0x050019F7 0x05001A33 0x05001A36 0x05001A67 0x05001AA7 0x05001AAB 0x05001AEB 0x05001DCD 0x05001E06 0x05001F5D 0x05002032 0x05002039 0x05002073 0x05002135 0x050021C8-21C9 0x05002312-2313 0x05002315 0x05002420 0x05002422-2423 0x050025AD 0x050025B6 0x05002C28 0x05002C96 0x05002CE3 0x05002DAA 0x05003305 0x05003307 0x0500330A 0x0500330C 0x0500330E 0x05003312
#### Clothing round 4, hats (58)
- fur-masks (1): 0x05002C26
- cloth-hats (25): 0x050002C3 0x050002E9 0x05001C35-1C36 0x05001C38-1C39 0x05001E3F 0x050020A0-20A1 0x05002148-2149 0x0500223D-223F 0x050022D6-22DA 0x05002AB1 0x05002EF0-2EF2 0x0500314E 0x05003152
- leather-hats (4): 0x05002146 0x050025BD-25BF
- fur-hats (7): 0x05001A65 0x05001C37 0x05002144-2145 0x050021FF-2201
- crowns (21): 0x05000E17 0x05000ECA 0x05001E18 0x05001E3E 0x05002027-2028 0x05002147 0x0500214A 0x050022F9-22FA 0x0500233E-233F 0x05002448-2449 0x05002B94 0x05002C18-2C19 0x05002C1B-2C1C 0x05002D0E 0x05003153
#### Clothing round 5, the rest (33)
- cloaks (15): 0x05002DF9 0x05003120-312B 0x0500312D 0x0500315F
- slippers (6): 0x05001E5C-1E5E 0x05002CDC-2CDE
- leftovers (12): 0x05000F59-0F5C 0x05001DF1 0x05001E0A 0x0500249F 0x05003094 0x050032BE-32BF 0x050032E0 0x050032E2

### Looked at and left alone

- Faces and open-helm face pictures (over 60% skin entries) are face-detail's area, not armor.py: head pictures 0x0500024C, 0x050002F5, 0x0500025C, 0x05000098-009A; O-Yoroi and open-helm faces 0x05003101-3104, 0x0500315B, 0x05003164-3165; O-Yoroi, Eldrytch Web, Radiant Blood and Noble Relic helm faces; Lyceum Hood face 0x050030EF; Elysa's face 0x0500103F.
- 0x050025BC (Viamontian Lord's Helm, the spiked plate stand) is arms.py's; armor.py skips any picture another tool covers.
- Maps-only cards (not worn on the review figure): buckler cover (shield slot 21), Rynthid Ravager 0x05003306 (Lugian and Tumerok bodies), Silken Wrap band (Lugian only), 0x0500249F, 0x050032BF, 0x050032E2.
- Not done at all: 1999 and 2005 armour and clothing (End of Retail only), shields beyond the buckler cover, creatures.
- Golems (golems.py, 0x050018B7-18D1, 0x0500190C, 0x05001310, 0x05002C05-2C06) and cobwebs were made in 0.1 and never put through a review round.

### Branches

- fix/armor-relief a6448419: all rounds; in archive/combined-before-squash-2026-11-21. Worktree dereth-enhanced-environment-wt/armor.
- armor-relief-presquash 420a824a: unsquashed rounds 1-2 (5ef7f578, 420a824a) on an older room-relief base. Its armor.py and armor.tsv are identical to 6b7ec972 and none of its material differences are armour ids. Nothing to recover.
- armor-r3-presquash 4d26ddbc: unsquashed round 3 (3c6ea807, 4d26ddbc). Tree identical to 1cf20584. Nothing to recover.

## 3. Props and items

### Before the prop texture review

| Asset | Work | Date, commit | Verdict |
|---|---|---|---|
| Iron doors 0x020005DA (also 0x020005F1, 0x0200024F) at 0x7F03: 0x05001777, 0x05002635, 0x05000EE2 iron; 0x05002620, 0x05002638, 0x05000D25 banded wood | iron.py metal and metal maps, roughness 0.3 then 0.4 | 11-17, 3d26751f, 9cad3f77; v0.3 | softer sheen shipped |
| Training Academy books: 0x05000B15 bookcase front, 0x05000AD1 open page, 0x05000DFB page edges | books and pages recipes | 11-17, 5b75e0d0; v0.3 | The developer chose medium depth and satin gloss. Left alone then: covers 0x05000ACE, spine 0x05000ACD, painting 0x05002685 (0x05000ACE later changed in prop round 4) |
| Arms at 0x7F03: 0x050025BC, 0x050002A2, 0x05000C53, 0x05000C54, 0x05000C55, 0x05000FDD, 0x0500029E, 0x05001D9C, 0x05001D9D, 0x05001E0E (models 0x010002EB, 0x01000305, 0x02000ADD, 0x02001255) | arms.py metal | 11-17, 5979d0d7; v0.3 | shipped. Follow-up candidates never done: 0x05000A8A, 0x05000E18, 0x05000C56 |
| Iron chest 0x05000A6E lock plate, 0x05000A6F sides, 0x05000A70 lid (setups 0x0200007C, 0x02000A23, 0x02001250), every era | iron.py plates (1c542739), then chest.py paints new pictures at 4x texels (ba8c3feb) | 11-20 | era-props round 2 asked for it ("materials task"); new pictures merged |
| Stone head 0x020003B1 and boulder 0x020003B2: 0x05002755-2759, 0x05001E76; 2005 0x05001E79, 0x05001E7B, 0x05001E7C, 0x05001E7D | carved recipe at 512 | 11-20, 1c542739 | era-props round 2: "don't re-tint" (they never were) |
| Bael'Zharon statues: solid surfaces 0x080006F7 and 2005 0x08000203 (setups 0x02000359, 0x020007C3, 0x02000A53, 0x02000A54) | solids.py `[[solid]]` chiselled stone | 11-20, e93132f2 | The developer: "Chiselled stone, make all versions use the EoR version" |
| Torch pillars 0x0200039C, 0x0200039D | `[[light]]` in front of the flame | 11-20, 1553379c, 1ac414de | era-props round 2 redo, then fixed |
| Golems, obsidian ground, mud, silk cobwebs, stones, cut-out foliage, quantised models | first generators | 11-14, efdcb967, 90b6ffc3 (0.1, 0.2) | no review round |
| Crystal creatures: the shards' picture 0x05000E18 in their template palettes 0x04000BEE, 0x04000BF0-0BF7, 0x04000FDC-0FDE, 0x0400151D-1521 (setups 0x02000700-0713, 0x020008F9-08FC, 0x02001AC7: Crystal Shard Sentinel, Crystal of the Dark Isle, Fire, Acid, Fenmalain, Rynthid Crystal, Crystal Moiety and the rest), and the cistern pillars' 0x05001F99 (0x020010A2), each with its 2005 picture | crystals.py clear 0.65, refraction 1.75; the black shards (0x04000BF7, 0x04001521) clear 0.25; pillars clear 0.65, refraction 2.0. relief.py's 0x05000E18 material names the picture's own palette 0x04000BEF, so the world's crystal clusters keep it; the blue shards (template 2, the same palette) name it in `laid_palettes`, drawn clear by a Pyreal that tells a look's palette from a picture's own (review/crystal-creatures) and retail by an older one. Bloodstones 0x05002FAD left alone: clear lost their red glow. Crystal Lord, Sovereign and Minion already draw the gem golems' 0x050018C9/0x0500190C | 11-23, 75f6ec2d, 7dfef30e (crystal-creatures) | not yet shown to the developer |

### Prop texture review (most placed End of Retail props first)

Survey and pages: `pyreal/notes/review/prop-textures/` (props.tsv 3,666 placed props, pictures.tsv 2,193 pictures,
page/r1-r4.json, round4*.json). One review page per round. Fault found: every height map spanned its full range
whatever the prop's size; fixes keep relief to millimetres (`mm=`) and raise iron on wood (`:iron=`).

| Round | Date | Cards | Verdict | Commit |
|---|---|---|---|---|
| 1 | 11-21 | 9 | all 9 fix approved | ade4a258 |
| 2 | 11-21 | 9 | fix 2, keep 7 | 8b9c7c2f |
| 3 | 11-21 | 10 | fix 6, keep 4 | 21ab639e |
| 4 | 11-21 | 50 | fix 28, keep 21, rework 1 (stone bench, done) | 86ea9006 |
| 0.5 | 11-21 | | squashed into 547c3224 | fbaee071 |
| 5 | 11-22 | 50 | fix 20, keep 24, rework 6 (all six fixed in reworks 1 and 2) | ea0d87cf, 1e0628a5, e35d8e1a |
| 6 | 11-22 | 59 | fix 17, keep 31, rework 11 (10 fixed in the rework: glass, glaze, canvas, water, crystal, iron; Thorsten Cragstone's Armor was already metal) | a9d71af0, 8b1b0bc2 |
| 7 | 11-22 | 35, then 10 rechecked | 35 fix (crystals, gems, pottery, bottles); recheck fix 6, keep 4 | b9b7984b, 27668703 |
| 8 | 11-22 | 4 crystal, 16 metal, 9 chests | crystals polished, Life Stones clear 0.55; metal fix 16; chests fix 8, rework 1 (done) | 6d80881a, de78a609, 1ee4ee03, 1e261583, 38edef2d, 458b4926 |
| 9 | 11-22 | 51 | fix 21, keep 28, rework 2 (both fixed) | ccc414ac, bbd1e705, 862bed2f, c2f8acdb |
| 10 | 11-24 | 6 clear maps, then 2 | clear maps fix 5, rework 1 (the champagne, painted anew as Dom Pyrignon and passed) | 167ec97c, 5e9b7b82, 36a272bb, cb0d2cab |
| after 10 | 11-24 | | the crystal picture 0x05000E18 clear; both hay piles straw heaps, the large one at retail's height | 1fc96a2a, fe4d22ed, d56c42df |
| 0.5.4 | 11-24 | | rounds 5-10 and the work after them released | ef5acc26 |
| 11 | 11-25 | 28 (props.tsv ranks 627-824), then 7 | fix 14, keep 8, rework 6 (all six fixed in the rework, and the dark statues made metal) | fff7dfaf, f7ec5465 |
| obelisk | 11-25 | 2 options | option A fixed with the clear lowered and the bend raised; option B not taken | 42cec6fd |
| 12 | 11-25 | 28 (props.tsv ranks 828-943) | fix 14, keep 12, rework 2 (both fixed: the lava floor, and the cabinet shaped by hand) | 25607fa3 |
| bookshelves | 11-25 | 4 | all four fixed on the third page | 4d8b8c00 |
| forges | 11-29 | 5, then 5 | round 1: fix 2, rework 3; round 2: all five fixed | b0bdfe66, 50dd07f6 |
| 13 | 11-26 | 31 (props.tsv ranks 945-1084), then 2 | fix 15, keep 12, rework 4 (the shard made reflective ice; the obelisks and the pizza fixed in the rework; the mannequin's tunic left as it is) | 7b583af6, bbfa15bf |
| 14 | 12-01 | 17 (props.tsv ranks 1085-1177), then 1 | fix 8, keep 8, rework 1 (the flat stone slab fixed in the rework) | b9148fec, 94dea700 |

Round 1, all fixed:
- Wall torch 0x020001E5, 0x020001EB, 0x0200026D: 0x050010C4 plate, 0x05002A9F handle
- Dungeon chair 0x02000121 and crates 0x02000267, 0x02000266, 0x0200011E, 0x0200016D: 0x05000C92 back and crate side, 0x05000E13 seat
- Cask 0x020000A5: 0x05000A91
- Standing torch 0x020005D9, 0x020005D8: 0x05000AF7 head, 0x0500141A stand
- Hanging chain 0x01000E0E: 0x05001417
- Bench 0x02000120: 0x05000E13
- House door 0x020019FF: 0x05002F96
- Numbered dungeon signs 0x010028F9, 0x010028F7, 0x010028F6 and series: 0x05001EC7-1ECF
- 2005 pictures that borrow these recipes (0x05000408, 0x05000A91, 0x050010C4, 0x0500141A) were not remade.

Round 2:
- Fixed: lantern 0x020001BD and 11 more (0x05000B2B, 0x05000B2C, 0x05000B2D drawn flat); barred dungeon door 0x02000281 and 0x01000A29 (0x05002677 wood mm=3). 2005 0x05000B2B, 0x05000DB9 remade.
- Kept: dungeon post 0x010000DE (0x05002620); dungeon door 0x0200024F (0x05000D25, 0x05002620); stone marker 0x0200104E (0x05002350, 0x05002356, 0x0500235E); plank platform 0x01000E2A (0x0500267C); stone spire 0x02000248 (0x050027A3); timber archway 0x020001E7 (0x05002638, 0x05002620); wooden stairs 0x02000A4A (0x05000E5C, 0x05001029, 0x0500267C).

Round 3:
- Fixed: defense battery and traps 0x020000EB (0x0500027A mm=3, 0x0500040A flat); orange mushroom 0x02000175 and 9 more (0x05000AF2 mm=4, 0x05000AF6 flat); iron chandelier 0x02000081 (chain 0x05000B18 iron mm=3); blue mushroom 0x02001138, 0x0200113E and 6 more (0x050024CA mm=3); log pile 0x0200010A (0x05002B91 rock mm=6); stone font 0x02000242 (0x05000D31 mm=4). 2005 0x05000B18 and 0x05000D31 remade (2005 chain not metal).
- Kept: rock columns 0x02000D68, 0x02000D67 (0x0500123D); rail fence 0x020003B5 (0x0500268B); wooden spire 0x01001126 (0x050026CC, also 25,000 floor uses); slime corner 0x0200028D (0x05000EEA).
- Left: the chandelier ring is the iron chest's 0x05000A70 (chest thread).

Round 4 rule: relief deeper than about a tenth of a picture's size keeps its recipe at mm = 1.5 + a tenth of its smaller side in cm (2 to 12); 16 texels or smaller is drawn flat (0x050017B0 lost its material). 41 new rows, 7 hand rows gained mm, 17 2005 borrowers remade.

Round 4 fix cards (model: pictures changed):
- Bed 0x0200016D/0x02000270: 0x05000BE4
- Carved pillar, red chevrons 0x02001055: 0x05002360 0x05002363 0x05002364 0x05002365
- Earth mound 0x02000586/0x02000584/0x02000AB4: 0x05000EE9
- Low table with a rug top 0x02000368/0x02000369: 0x050010EA
- Stone stand 0x020005B6/0x02000626/0x0200034C +2: 0x05000DAF
- Street lamp 0x0200071A: 0x05000B43 0x05000BA7
- Carved stone tablet 0x0200111D: 0x050010F8
- Stone altar block 0x02001051: 0x05002354 0x05002355
- Stone bench 0x02000971/0x0200093B: 0x050019F9 0x050019FA  (rework: 0x050019F8 top mm=1)
- Floor mat with writing 0x01000A6A: 0x05000DEE
- Stone column with a stair 0x010000EE: 0x0500271B
- Forked staff 0x020009A3: 0x0500179F 0x050017B0 0x050017BA
- Tall torch 0x02000AB9: 0x05002641
- Egg 0x02000AE1: 0x0500167F 0x05001680
- Hooded statue, green 0x020011AA: 0x050024FC 0x050024FF 0x05002501
- Hooded figure on a rock 0x0200039C: 0x0500120F
- Open book (Rheaga's Journal) 0x02000154: 0x05000ACE
- Floating shards 0x0200105A: 0x0500234F 0x05002351 0x05002352 0x05002366
- Woven basket 0x0200035B: 0x05000ACC
- Mushroom cluster 0x02001139: 0x050024CC
- Button 0x0200011A: 0x05000B09
- Lantern staff 0x02000451: 0x05001377
- Gilded altar box 0x0200096A: 0x05001A3D
- Riveted stone stool 0x02000624: 0x05002683
- Fountain 0x0200027B: 0x05000E1C
- Kelderam's Tomb 0x020009AC: 0x050010F7
- Hammer 0x010007A8: 0x05000B0B 0x05000C54
- Bookcase 0x02001205: 0x050026E2
- Legendary Armor Chest 0x02000F34: 0x05001C08 0x05002114 0x05002115 0x05002116 0x05002117

Round 4 keep cards (model: pictures, unchanged):
- Clay jug 0x0200035E/0x0200036E: 0x05000A8C; Rock corner 0x02000AB3: 0x05001D70; Small stone piece 0x02000294: 0x05000E98; Dark arch door 0x020005F2: 0x05002628 0x050027EF; Carved wooden pillar 0x02000D73/0x020003C7/0x02000D72 +1: 0x05002696; Hanging hide 0x02000186: 0x05000B58; Rug 0x01000170: 0x0500268C; Mossy stone block 0x020011F8: 0x05002703 0x05002706; Stone stairs 0x010000D1: 0x05002682; Stone couch 0x02000122/0x02000187/0x020006F7: 0x05000E1F; Earth ramp 0x0200068B/0x020006C9: 0x0500122C; Dark crystal spike 0x02000F36: 0x05001C8E 0x05001C92; Dark rock corner 0x02000205: 0x050026AE; Black stone urn 0x02000452: 0x0500279E; Vase 0x02000293: 0x05000E95; Red timber frame 0x02000CA3: 0x050027ED; Painted screen 0x01000A69: 0x05002690 0x05002691; Wooden gable 0x010000D6: 0x050026B0; Sack 0x02000606: 0x050017A9; Dark spike 0x01002A03: 0x050018A1; Sliding door 0x02000310: 0x05002A87


### Prop texture rounds 5-12 (2026-11-22 to 2026-11-25)

Pages: "Prop Texture Review, Round 5" to "Prop Texture Review, Dom Pyrignon" (claude.ai artifacts); card data in
`pyreal/notes/review/prop-textures/page/r5.json` to `r10c.json`. From round 7 every card also says what the prop is
made of, and the fix gives it that material (glaze, glass, crystal, metal, canvas, water), not only relief. Dates are
the dates the verdicts were sent. Models and pictures as in round 4: model, then its pictures.

Outcomes worked out in conversation rather than on a card:
- Round 5: the Life Stone 0x020002EE was left unchanged at first ("Don't change the Lifestone at all"); round 8 later
  made its crystal clear.
- Round 8: both Life Stone cards came back marked fix; the developer chose clear. Glacier ice (de78a609) was "too
  overdone", so the crystals 0x05002B92 and 0x05001773 became clear 0.55, refraction 1.55 (1ee4ee03). The blue
  crystal of the Obsidian Plain and the Crystal Shards were polished (6d80881a).
- Round 8: Jaleh's Finery Chest 0x02000F30 (and the Armor and Magic Chests) lost its relief and keeps only its steel
  and gold (458b4926).
- Round 9: the dark stone column 0x0200085E takes the relief of its coloured twin 0x0500275F (862bed2f), and its
  middle bands 0x0500275C, 0x0500275E the same stone relief (c2f8acdb).
- Round 10: the wine bottle report (cork drawn as glass) led to clear maps: a clear material's map marks what is
  clear (red) and what of the rest is metal (green), with Pyreal reading it (feat/clear-map, Pyreal main). The
  champagne 0x020012B6 was first traced, then, as End of Retail holds its pictures in 32 dark colours and the 2005
  painting may not be copied, painted anew by champagne.py as "Dom Pyrignon, Vintage P.Y. 10" (Pinyon Script, SIL Open
  Font License). One material matches both eras' pictures, so the 2005 world draws it too.
- After round 10: the shared crystal picture 0x05000E18 (palette 0x04000BEF) is clear 0.55, refraction 1.55 in every
  world, so the 1999 and 2005 Life Stone match End of Retail's; the world crystal clusters share it and turned clear
  too. Both hay piles are shapes.mjs `haystack` heaps (0x0100069A small, 0x0200040F large at retail's 2.5 m, since
  the game still walks on retail's mound).

#### Round 5 (11-22)
Fixed:
- Octagonal grate 0x0200046A: 0x05000EE2 0x05000EE3 0x0500121B 0x05001777 0x05002635 0x0500265F
- Pale egg 0x01003450: 0x050024CF 0x050027DB
- Wooden cart and wall hanging 0x01000E5F: 0x050010C3 0x050010C5 0x050010C6 0x050010C7 0x050010C8 0x0500263D 0x0500268E 0x0500268F 0x0500272A
- Weapon rack 0x02001287: 0x050026D0 0x050026D1. Note: "Do we have proper materials for this?"
- Number sign 0x010028F4: 0x05001ED0
- Crystal lamp post 0x02000719: 0x05000CCA 0x05001401 0x05001891
- Wooden post 0x0200020E: 0x050026C3 0x0500289F
- Painted pot 0x02000948: 0x050019FC 0x050019FD
- Lever 0x0200031F: 0x05000C52
- Corpse 0x0200037B: 0x05000BFE 0x05000BFF 0x05000C00 0x05000C01 0x05000C02 0x05000C03 0x05000C04 0x05000C05 0x05000C06 0x05000C07 0x05000C08 0x05000C09 0x05000C0A
- Thorn staff 0x02001136: 0x05002400
- Antique Platter 0x020001F2: 0x050002AB
- Bronze Candlestick 0x02000106: 0x050003D2
- Wall shelf 0x01000ACC: 0x05002850 0x05002851
- Urn with scattered tools 0x02001050: 0x05000E27 0x05000E28 0x05000E2C 0x05000E35 0x05002359 0x0500235C
- Broken wheels 0x02000BBD: 0x050018BD 0x050018BE 0x050018C1 0x050018C2 0x050018C3 0x050018C4
- Carrot 0x020006FC: 0x05000ADD 0x05001871
- Roast bird 0x02000177: 0x05000AE3
- Candelabra 0x02000105: 0x05000293
- Rolled scroll 0x02000182: 0x05000E20
Sent back:
- Mossy carved block 0x020011FB: 0x050027CD 0x050027CE. Note: "Something very wrong with relief map on this wall texture"
- Dark floor mat 0x01004298: 0x05002EAB. Note: "If this is a floor mat and not a dungeon tile, the relief is too high"
- Emblem rug 0x01000EBB: 0x050010EE. Note: "The depth mapping should almost be inverse, the patterns on the pillow would be raised from the surrounding area, not lowered"
- Life Stone 0x020002EE: 0x05002B93. Note: "Don't change the Lifestone at all."
- Well 0x02000180: 0x05000BCE. Note: "Brick could use some extra relief maybe?"
- Lifestones sign 0x0200062E: 0x050017FA 0x050017FB 0x05001804. Note: "Text on parchment should be raised above surface. Parchment should be raised above brick/stone behind it. Brick/stone can have some moderate texture, and border of brick should be even lower."
- Kept: Dark sloped awning 0x010009D3: 0x05002929 0x0500292A; Dark rock lump 0x010009C7: 0x05002661; Jewelled rock 0x02000AC9: 0x05001D83; Purple swirled rock 0x02000F42: 0x05001DFD; Guardian door 0x02001056: 0x05002707; Red jewelled rock 0x02000AC7: 0x05001D85; Red crystal obelisk 0x02000BBF: 0x05001E5F 0x05001E62 0x05001E63; Blue crystal 0x020007E1: 0x05002721; Flat mushroom 0x02000AC1: 0x05001D89 0x05001D8A; Dark folded panel 0x0200067F: 0x050026AD; Wooden stairs 0x020003C4: 0x05002695; Campfire 0x020005AE: 0x0500260C; Pale rock slab 0x020004BF: 0x05000FF3; Dark framed painting 0x0200018F: 0x05002684; Mossy column 0x01004191: 0x05002E13; Carved chair 0x02001267: 0x05002801; Brick arch post 0x02000384: 0x0500281D 0x0500281E 0x0500281F 0x05002820; Green spotted crystal 0x020017E8: 0x05002DF6; Pale chair 0x01003585: 0x05002519; Bed 0x0200097F: 0x05001A69; Court painting 0x02000190: 0x0500267E; Grey framed painting 0x0200018E: 0x05002679; Brick stair block 0x01000A2F: 0x05002678 0x050026F1 0x0500280A; Dark horn 0x01004D3A: 0x05003310.

#### Round 5 Rework (11-22)
Fixed:
- Dark floor mat 0x01004298: 0x05002EAB
- Emblem rug 0x01000EBB: 0x050010EE
- Life Stone 0x020002EE: 0x05002B93
- Lifestones sign 0x0200062E: 0x050017FB 0x050017FA 0x05001804
- Weapon rack 0x02001287: 0x050026D1 0x050026D0
Sent back:
- Mossy carved block 0x020011FB: 0x050027CD 0x050027CE. Note: "There's still a very strange distortion coming from somewhere in the center - right under the top border"
- Well 0x02000180: 0x05000BCE. Note: "This brick texture isn't rectangular bricks, it is stone we need to trace around - we have other ways of dealing with more natural stone shapes"

#### Round 5 Rework 2 (11-22)
Fixed:
- Mossy carved block 0x020011FB: 0x050027CD 0x050027CE
- Well 0x02000180: 0x05000BCE

#### Round 6 (11-22)
Fixed:
- Beer Keg 0x02000975: 0x050002A2 0x05000B31 0x05000C53 0x05000C55
- Log 0x02000277: 0x05000E12
- Striped hide 0x020006D2: 0x05000127 0x050002C4
- Framed map 0x01002510: 0x05001D2B 0x05001D2C 0x050023DB 0x050026BF
- Dark arch 0x0200004F: 0x05000378 0x05002789
- Painted tapestry 0x02000961: 0x05001A02 0x05001A03 0x05001A04 0x05001A05 0x05001A07
- Gargoyle statue 0x0200042B: 0x0500120C
- Noble Swordstaff Chest 0x02001149: 0x050024D0 0x050024D1 0x050024D2 0x050024D3
- Dark jug 0x020000EA: 0x05000BE6
- Painted urn 0x02000EE7: 0x05000E9A
- Large book 0x01004959: 0x0500215C 0x0500318D
- Large Golden Coin 0x02000172: 0x05000AF9
- Anvil 0x020011BF: 0x05002516 0x05002517 0x0500270D
- Town name signs 0x01002944: 0x05001EBC 0x05001EBD 0x05001EBE 0x05001EBF 0x05001EC0 0x05001EC1 0x05001EC2 0x05001EC4 0x05001EC5 0x05001EC6
- Hanging lantern 0x0200032E: 0x05001422
- Renegade Chest 0x020010A4: 0x050019D2 0x050019D4 0x050019D5 0x050019D6 0x050019D7
- Number card 9 0x010028F4: 0x05001ED0
Sent back:
- Pool with a little tree 0x02000227: 0x050001EE 0x05000280 0x05000ADF 0x05000AE0 0x05000AE1 0x05000AE2 0x05000AE7 0x05000AE8 0x05000AF3 0x05000AF4 0x05000B19 0x05000B30 0x05000FA3 0x050017B2 0x050017B3. Note: "Make the water in this reflective water"
- Green bottle 0x02001288: 0x050026DA 0x050026DB 0x050026DC. Note: "Make this a translucent glass material"
- Leather satchel 0x02000150: 0x05000281 0x05000282 0x05000283. Note: "Make this a fabric/canvas material"
- Cooking pot 0x02000604: 0x050017B5. Note: "Make this a shiny ceramic material"
- Thorsten Cragstone's Armor 0x02000ADD: 0x05001D9C 0x05001D9D 0x05001E0E. Note: "Ensure this is metal material if it isn't already"
- Patterned jug 0x0200100A: 0x05000E97. Note: "Make this a shiny ceramic material"
- Green jar 0x02000602: 0x050017A1. Note: "Make this a shiny ceramic material with wood/metal top"
- Blue jar 0x020000A6: 0x05000FA0. Note: "Make this a shiny ceramic material with wood top"
- Iron-framed double door 0x020010A8: 0x05001FEB. Note: "Make sure this is getting appropriate metal and wood materials in right places"
- White crystals 0x01001BC9: 0x05001912 0x05001913 0x05001914. Note: "Give these a crystal material"
- Mossy brick pillar 0x02000415: 0x05002693 0x050027A4. Note: "These grout lines are inverse and sticking out above the bricks"
- Kept: Wall lever 0x02000261: 0x05000A6B 0x05000B08 0x05000B33; Dark wedge 0x02000206: 0x05002663; Long table 0x0200094D: 0x05001A00; Low bookshelf 0x02000BAF: 0x05000B15; Blue pool floor panel 0x02000DBD: 0x05002017; Low wooden crate 0x01000E70: 0x0500295C; Stone pyramid 0x02000989: 0x050026AA; Purple glow floor panel 0x02000DC3: 0x05002014; Green glow floor panel 0x02000DC1: 0x05002016; Clay oven 0x0200033C: 0x05002793; Red banner 0x02001259: 0x050026CE; Stone stair 0x02000621: 0x050026CA; Stone counter 0x01003605: 0x050028DF 0x0500291F; Scholar painting 0x02000191: 0x05002685; Wooden raft 0x02000222: 0x050017F0; Stone column 0x01004192: 0x05002E11 0x05002E14; Stone face 0x01003480: 0x05002361; Spotted shell 0x010033D5: 0x0500196D; Orange glow floor panel 0x02000DBF: 0x05002015; Octagonal floor platform 0x01003F71: 0x050018A0 0x050027AA 0x0500291E; Locked Door 0x0200167D: 0x05001ACA 0x05002A9E; Urn with scattered tools 0x020011C0: 0x050027FA; Tree stump 0x02000E7D: 0x0500209A 0x0500209B; Number card 0 0x010028F6: 0x05001EC7; Number card 2 0x010028F7: 0x05001EC9; Number card 3 0x010028F0: 0x05001ECA; Number card 4 0x010028F2: 0x05001ECB; Number card 5 0x010028F5: 0x05001ECC; Number card 6 0x010028F1: 0x05001ECD; Number card 7 0x010028F8: 0x05001ECE; Number card 8 0x010028F3: 0x05001ECF.

#### Round 6 Rework (11-22)
Fixed:
- Pool with a little tree 0x02000227: 0x05000FA3
- Green bottle 0x02001288: 0x050026DB
- Leather satchel 0x02000150: 0x05000281 0x05000282 0x05000283
- Cooking pot 0x02000604: 0x0500179F 0x050017B5
- Patterned jug 0x0200100A: 0x05000E97
- Green jar 0x02000602: 0x050017A0 0x050017A1
- Blue jar 0x020000A6: 0x05000FA0
- Iron-framed double door 0x020010A8: 0x050021FB 0x05002018 0x05001FEB
- White crystals 0x01001BC9: 0x05001912 0x05001913 0x05001914
- Mossy brick pillar 0x02000415: 0x05002693

#### Round 7 (11-22)
Fixed:
- Beer stein 0x02000976
- Blue decanter 0x020000A9
- Glazed pot 0x02000A0F
- Ale bottle 0x02001257
- Crucible 0x020005FE
- Dye vial 0x0200090F
- Angree's Angry Ale 0x02001256
- Tusker Spit Ale 0x02001258
- Bottle of Crystal Champagne 0x020012B6
- Stolen Ewer 0x02000173
- Urn 0x02000293
- Vase 0x02000294
- Potion flask 0x020000AB
- Oil vial 0x020005FD
- Chalice 0x020000E5
- Pearl 0x02000EF3
- Strange Crystal 0x02001A86
- Hardened Shard 0x02000EB9
- Aquamarine Prisms 0x0200111C
- Amethyst Cradle 0x0200111A
- Jade Dais 0x02001119
- Adjanite Gem 0x02001118
- Attunement Crystal 0x02000FA7
- Scored Shard 0x02000EB6
- Brilliant Shard 0x02000EB7
- Solid Shard 0x02000EBC
- Plated Shard 0x02000EBB
- Seared Shard 0x02000EB8
- Chilled Shard 0x02000EB2
- Charged Shard 0x02000EBA
- Crystals of Grace 0x02000DD3
- Eye of the Depths 0x02001116
- Beholding Adjanite Gem 0x0200111B
- Decorated Adjanite Gem 0x02001117
- Entrancing Adjanite Gem 0x02001113

#### Round 7, Signed Off Before (11-22)
Fixed:
- Clay jug 0x0200035E
- Painted urn 0x02000EE7
- Painted pot 0x02000948
- Urn with scattered tools 0x02001050
- Urn with scattered tools (second) 0x020011C0
- Crystal lamp post 0x02000719
- Kept: Red crystal obelisk 0x02000BBF; Green spotted crystal 0x020017E8; Jewelled rock 0x02000AC9; Red jewelled rock 0x02000AC7.

#### Round 8 (11-22)
Fixed:
- Blue crystal, polished: 0x05000E18
- Life Stones, polished: 0x05002B92 0x05001773 0x050020B0
- Life Stones, clear: 0x05002B92 0x05001773 0x050020B0
Unmarked:
- Blue crystal, clear: 0x05000E18

#### Round 8 Metal Recheck (11-22)
Fixed:
- Street lamp 0x0200071A
- Riveted stool 0x02000624
- Legendary Armor Chest 0x02000F34
- Octagonal grate 0x0200046A
- Crystal lamp post 0x02000719
- Lever 0x0200031F
- Wall lever 0x02000261
- Bronze Candlestick 0x02000106
- Candelabra 0x02000105
- Beer Keg 0x02000975
- Noble Swordstaff Chest 0x02001149
- Antique Platter 0x020001F2
- Gilded altar box 0x0200096A
- Anvil 0x020011BF
- Large Golden Coin 0x02000172
- Renegade Chest 0x020010A4

#### Round 8 Chests and Keys (11-22)
Fixed:
- Forbidden Chest 0x0200109D
- Lunnum's Chest 0x02001268
- Lock Box 0x02000A7F
- Trunk of Bones 0x02000F03
- Puzzle Box 0x02000F33
- Vault Door 0x020011C5
- Treasure chest keys 0x02000160
- Shadow Chest and Vault keys 0x02000907
Sent back:
- Jaleh's Finery Chest (and the Armor and Magic Chests) 0x02000F30. Note: "Depth mapping is off - we should dump depth mapping and go more with just materials"

#### Round 9 (11-22)
Fixed:
- Bronze Lamp, and the Shrine of the Blood Pearl 0x0200010B: 0x05000278 0x05000285 0x05000E17 0x05000E5A 0x05000ECA 0x050010EB 0x05001A99 0x05001E38 0x050021D7 0x050021D8 0x050021D9 0x050021DA 0x05002357 0x05002358 0x050027D5
- Purple book 0x02000EF0: 0x05001AE0 0x05001AE1 0x05001AE2
- Fur bundle 0x02000E5D: 0x05000AE4
- Dark bottle 0x02000B1F: 0x05001C0B
- Lever 0x02001207: 0x05002503
- Gold horn 0x0200127E: 0x05002A12
- Small wooden stick 0x0200017B: 0x05000B41
- Rabbit Hutch 0x0200040F: 0x05001305
- Green jar 0x020005FC: 0x050017BD
- Blue book 0x02000EEF: 0x05000ACD 0x05000DFB
- Stone stand with a book 0x020011C2: 0x0500201C 0x05002514 0x05002515 0x0500276A 0x050027D7
- Treasure pile 0x02000EC4: 0x050003CA 0x050020B1
- Hooked pole 0x02000A41: 0x05002830
- Charred Falatacot Journal 0x0200105C: 0x050021D3 0x050021D4 0x050021D5
- Pale gem block 0x01000D86: 0x05000FA9
- Stone throne 0x02000931: 0x050019D3
- Woven column 0x020000E4: 0x05000AFA
- Plain gravestone 0x020016AE: 0x05002D43
- Creature remains 0x0200105E: 0x05001E06 0x05001E07 0x05001E08 0x05001E09
- Cut of meat 0x020000F7: 0x05000AF0 0x05000AF1
- Name banners 0x01002B49: 0x05001F37 0x05001F3B 0x05001F3C 0x05001F3D 0x05001F3E 0x05001F45 0x05001F48 0x05001FCC 0x05001FCD 0x05001FCE 0x05001FCF 0x05001FD2 0x0500204A 0x0500204B 0x0500204D 0x0500204E 0x05002050 0x05002053 0x05002054
Sent back:
- Dark stone column 0x0200085E: 0x0500275D 0x0500275F. Note: "Brick texture / relief map doesn't match the actual grout lines at all"
- Small dark piece 0x02000D3A: 0x05001F34. Note: "These look like just gray squares?"
- Kept: Heater shield on a wall 0x010002DB: 0x05000FDD; White crystal rock 0x02000CDA: 0x05001F4F; Dark stone door 0x0200098C: 0x05002733; Ursuin Rug 0x02000A94: 0x05001DFE; Dark floor runner 0x0100473A: 0x0500306B; Landscape banner 0x010036B0: 0x050026E3; Mountain banner 0x01000E76: 0x050026E4; Black stone block 0x02001A61: 0x0500303A; Black Spear Ice Totem 0x020015E5: 0x05002CBE; Brick pillar 0x02000AB0: 0x050027D6; Shard of the Eastern Pedestal 0x02001024: 0x05002819; Burun Mud-packed Chest 0x020010D7: 0x0500278D 0x050027E0; Black obelisk 0x020014FB: 0x05002C2B; Dark slab 0x02001AC8: 0x050030F2; Stone pillar 0x01003628: 0x050028E2 0x050028E9 0x05002912; Carved gravestone 0x020016B4: 0x05002D08; Spiked rail 0x020010A7: 0x0500272B; Dark floor plate 0x01003E68: 0x05002CC6 0x05002CCB; Black pyramid 0x020008E2: 0x05002764; Dark pyramid 0x020008DE: 0x0500269F; Pile of Rocks 0x02000FA2: 0x050027D2; Brick wall pieces 0x010041FD: 0x05002E12 0x05002E38; Wooden plank 0x01000BC9: 0x05002899; Wooden rack 0x02000919: 0x05002814 0x05002815; Arwic road sign 0x02000610: 0x050010EF; Brick wall panel 0x01003449: 0x05002708; Candle ring 0x020019E3: 0x05002F82; Jewelled rock cluster 0x02000AC8: 0x05001D84.

#### Round 9 Rework (11-22)
Fixed:
- Spiral 0x02000D3A: 0x05001F34
Sent back:
- Dark stone column 0x0200085E: 0x0500275D. Note: "We already have this texture relief mapped - but when it is in color - follow that"

#### Clear Maps (11-24)
Fixed:
- Wine bottle 0x02001288: 0x050026DB
- Bottle A (decanter) 0x020000A9: 0x05000A99
- Flask 0x020000AB: 0x05000A95
- Vial 0x020005FD: 0x05000F83
- Crystal lamp post 0x02000719: 0x05001401
Sent back:
- Champagne bottle 0x020012B6: 0x050025C3 0x050025C4. Note: "The label is semi fancy -  we need to do a better job tracing it"

#### Clear Maps Rework (not submitted)
Unmarked:
- Champagne bottle 0x020012B6: 0x050025C3 0x050025C4

#### Dom Pyrignon (11-24)
Fixed:
- Champagne in End of Retail 0x020012B6: 0x050025C3 0x050025C4
- Kept: Champagne in the 2005 world 0x020012B6-2005: 0x050025C3 0x050025C4.

#### Round 11 (11-25)
Fixed:
- Name banners, the rest 0x01002B44: 0x05001FCA 0x0500204F 0x05001F44 0x05001F38 0x05002051 0x05001FD1 0x05001F4A 0x05001F3F 0x05001FD3 0x05001F41 0x05001F43 0x05001F3A 0x05001FD4 0x05001F40 0x05001F39 0x05001F4B 0x0500204C 0x05001F46 0x05001F4C 0x05001F49 0x05001FD5
- Bunch of bananas 0x02000E5A: 0x05002068
- Black cage 0x020018F2: 0x05002EB7 0x05002EB8
- Green stone shrine 0x020014C3: 0x0500235D 0x0500250B 0x0500250D 0x0500250E 0x0500250F 0x05002511 0x05002513 0x0500250A
- Attunement Device Spring 0x02000D3D: 0x05001F35
- Purple swirl 0x0100043C: 0x05000376
- Lever 0x02001166: 0x0500242F 0x050024E6
- Steel star 0x02000140: 0x050002AC
- Green carved panel 0x02001201: 0x05002537 0x05002538 0x05002539
- Log ram on wheels 0x020010A6: 0x050027E2 0x050027E4
- Feast table 0x02001666: 0x05000DB7 0x050017AE 0x05001F5A 0x050025C5 0x05002BE0 0x05002BE1
- Snow drift with a hole 0x0200129C: 0x05002806 0x05002807
- Hidden Sho Festival Light 0x02000705: 0x050017AE
- Bloodied book on a stand 0x02000FAB: 0x050021D6
Sent back:
- Wine rack with a map 0x0200126A: 0x0500291A. Note: "Relief map is distorting this object."
- Cove Apple Wine bottle 0x0200016F: 0x05000A9A 0x05000A9B. Note: "Let's actually recreate this texture entirely. Make it a glass bottle with apple-cider color and a silver foil top."
- Black studded door 0x02001A97: 0x05002EB7 0x0500306C. Note: "Metal dots/studs should actually be raised above background metal"
- Ice wall 0x01004603: 0x05002FE1. Note: "Make this reflective solid ice material"
- Archery target 0x02000F31: 0x0500210F. Note: "Target colors are painted on top of wood texture, those, give it one consistent wood texture throughout"
- Framed painting 0x02000A22: 0x05001C31. Note: "Cracked stone painting - cracks should have relief map"
- Kept: Broken Menhirn Stone 0x02000C58: 0x050019A9; Portcullis 0x01002D1C: 0x050027F4; Stone bench 0x02001963: 0x05002EDE; Hide canopy 0x02000ABA: 0x05001D7A; Tied sack 0x02000F80: 0x0500216C; Stone arch 0x02000418: 0x05000E80; Snow heap 0x0200176D: 0x0500192D; Dark carved statues 0x0200126E: 0x05002700 (note: "Ensure metallic material").

#### Round 11 Rework (11-25)
Fixed:
- Cove Apple Wine bottle 0x0200016F: 0x05000A9A 0x05000A9B (painted anew by cider.py: apple-cider glass, a silver foil cap)
- Wine rack with a map 0x0200126A: 0x0500291A
- Black studded door 0x02001A97: 0x0500306C (studs proud, the door steel)
- Ice wall 0x01004603: 0x05002FE1 (polished, roughness 0.03; glacier ice was too blue)
- Archery target 0x02000F31: 0x0500210F (relief.py `painted`: the wood runs on under the paint)
- Framed painting 0x02000A22: 0x05001C31 (relief.py `:cracks`: level face, cracks sunk)
- Dark carved statues 0x0200126E: 0x05002700 (steel)

#### Red Crystal Obelisk (11-25)
Fixed:
- Red crystal obelisk 0x02000BBF: 0x05001E63 (its core seen through the shell's windows: the retail flames as clear crystal, clear 0.35, refraction 1.9, from a report at Darktide 0xA9AC; the developer asked for it less clear and more refractive than the Life Stone's 0.55 and 1.55)
Sent back:
- The same core painted anew as an ember crystal (a second option, not taken).

#### Round 12 (11-25)
Fixed:
- Attunement Device Gear 0x02000D3B: 0x05001F36
- Kitchen table 0x02001001: 0x050017A8
- Pile of armour 0x02001311: 0x0500284F. Note: "Ensure metal material"
- Green slime pool 0x02000DA9: 0x050029F8. Note: "Looks good, but also make sure any ground tiles of same texture match. Ensure slime-like gloss material"
- Green stone statue 0x02000D54: 0x05001F75 0x05002A69 0x05002A6B 0x05002A6C 0x05002A6D 0x05002A6E
- Stone double door 0x02001541: 0x05002AAB. Note: "Ensure metal material"
- Red bull banner 0x02001519: 0x050022D3 0x050022D4 0x05002C37 0x05002C38
- Bow 0x01003465: 0x05001F8C 0x050024D5
- Crossbow 0x01003468: 0x05001F8C 0x0500200B 0x050024D5 0x050024DA
- Ruschk Totem 0x020012A1: 0x050026EE. Note: "Ensure ice material"
- Golden drake 0x020011D0: 0x05001955 0x05001956 0x05001957 0x05001958 0x05001959 0x0500195A 0x0500195E
- Lamp post with a blue lantern 0x02000707: 0x05000E99
Sent back:
- Lava floor 0x02000E68: 0x05001824. Note: "We need to make sure this works and glows looks like the landscape lava ground tile"
- Painted cabinet 0x02000EFE: 0x050020E5 0x050020E6. Note: "Apply heavy relief map to items on shelf to give them some depth."
- Kept: Arched root 0x01004DA9: 0x05003318; Stone block with a green slab 0x020010A5: 0x050026E6; Snowy rock slab 0x01003909: 0x0500293D; Gnome statue 0x02000A98: 0x0500284D; Grey-blue floor patch 0x02000BF4: 0x05000ABF; Black sack 0x02000F7E: 0x0500216E; Red sack 0x02000F82: 0x0500216A; Low stone wall 0x010000D5: 0x05002794; Stone well 0x010041F7: 0x0500294F; Bone fan 0x0200159E: 0x05002173 0x05002175; Dark octagonal platform 0x020018C5: 0x05002EB0; Broken Fishing Pole 0x01002DE6: 0x050017F8 0x050018DF; Dark red pyramid 0x020005A8: 0x05001210; Bone polearm 0x0200107B: 0x050029FD.
- Notes applied: the armour pile wholly steel; the slime glaze=0.05 (its picture is on four slime pieces and no floor). The totem was already ice-polished (glaze 0.05) and the door's iron doors already iron.py metal.
- Left out: the Wheel of Fortune 0x02000C3F (draws nothing) and a snowy fir 0x02000BC9 (plants).

#### Round 12 Rework (11-25)
Fixed:
- Lava floor 0x02000E68: 0x05001824 (grit=lava: the clay grit made Pyreal draw it as stone, so its molten cracks did not glow; grit.py gained a lava tile)
- Painted cabinet 0x02000EFE: 0x050020E5 0x050020E6 (shaped by hand by shelves.py after three tries: light-shaped shelves were "entirely wrong"; the second missed the border behind the chest and the leaning book; the third the middle shelf's leaning books and squat candle)

#### Bookshelves (11-25)
Fixed:
- Wooden bookcase 0x02000183 (and 0x02000C56): 0x05000B15
- Stone-framed bookshelf 0x0200096C: 0x05001A3E (no material before)
- Stone bookcase 0x02001205: 0x05001A3E
- Low bookshelf 0x02000BAF: 0x05000B15
- The two pictures paint the same books, so shelves.py shapes them from one hand-placed list: about 60 uprights, three leaning, two large tomes lying on the top shelf and three books lying across the rows. The wooden frame has its grain, twelve domed bolts and iron corner plates. A search of every shelf-shaped model (375 pictures) found no other bookshelf picture. Three pages: the first had the lying books wrong and no frame relief; the second took the tomes for three books.

#### Red Crystal Obelisk Turn (11-25)
- Red crystal obelisk 0x02000BBF: 0x05001E63 takes round=45 (relief.py leans its normal 45 degrees at each side of the picture). The developer saw what the clear core shows jump each quarter turn as the obelisk spins: each flat face of the four-sided core bent the world behind it by one fixed amount. Its four identical faces are retail's.

#### Red Crystal Obelisk Points (11-25)
- Red crystal obelisk 0x02000BBF: its two points 0x05001E5F and 0x05001E62 drawn flat, as retail draws them (the End of Retail materials and 0x05001E62's 2005 one dropped). Its default animation 0x030008E7 turns it 88.5 degrees in 59 steps of 1.5 and loops, relying on four faces that look alike; on its points every other face shows the picture mirrored, and their relief lit each mirrored face from the other side, so the obelisk jumped at every loop. The developer saw the jump in a test build after the round=45 change.

#### Treasure Pile (11-27)
- The "Treasure of ..." pile some creatures leave instead of a corpse (wisps, elementals, rifts, ghosts, Bak'tshay and others; setup 0x02000EC4, also the "Treasure" housing item and Doriathazaar's Horde) remade from shapes.mjs's `hoard` maker in three looks: a coin heap with a silver crown, sceptre and cut stones (`[[model]]`, the one Dereth draws), coins run out of a tipped gold goblet with coin stacks and rings, and an iron-bound casket tipped over and spilling coins with a string of pearls (both `[[variant.look]]`). Each object is drawn as one of the looks by its server id. All three keep retail's footprint and its 0.54 m top (setup scale) and the setup's sparkle; every picture (coins, coin bed, stones, oak boards) is painted in code. The developer saw the three as options and asked for all three, picked at random, then for other takes such as bags and dropped packs: three more looks followed, two leather purses (one fallen open, one tied), a burlap sack slumped open with its rope beside it, and a rucksack dropped on its back with its flap open and a bedroll at its foot, each spilling coins into a lower heap. Six looks in all, the last five `[[variant.look]]`. The developer then asked for them about twice as large for creature drops: each look names `least_scale = 0.8`, so a pile the server sets at 0.4 is drawn at 0.8 and the housing item and the Horde keep their size.

#### Holiday Items (11-28)
- The holiday decorations remade from `holiday.mjs` (through gen_pack.mjs), every picture painted in code, each keeping retail's size, place and collision. The developer saw a cosy storybook look and a crisp, festive one side by side in a decorated villa (0xF754) and chose crisp and festive:
  - Little Pine Tree 0x0200176A: a needle-sprig fir of retail's 1.79 m with glass balls in red, gold, silver and green spread evenly (a golden-angle spiral over its outside, no two alike side by side), a gold tinsel garland of fine strands, a gold star, a satin blue skirt and glowing bulbs in red, green, blue, gold and magenta on retail's 22 light points, so its twinkles stay. A `[[light]]` of 3600 K, 120 lm, reach 4 m for readers before Pyreal 0.4.1, and five coloured `[[variant.light]]` lamps of 30 lm among its bulbs in its place.
  - Pile of Presents 0x02001769: retail's 24 boxes where they stand, its five papers drawn anew as sharp glossy stripes, each box with satin ribbons in retail's colour for that paper and a bow.
  - Big Wreath 0x02000BCA and the Holiday Hearth's wreath part 0x01003F5A: round fir wreaths with red flowers where retail's pink blossoms were (the developer: "red flowers instead of pink, a properly rendered round wreath"), red and gold glass balls and a gold bow.
  - Holiday Lights 0x02000E8D: a faceted mirror-blue glass ball with a gold cap, retail's sparkles kept; a `[[light]]` of 5000 K, 28 lm in place of retail's. Holiday Lights (Strand) 0x0200165F: its five balls, a wire swag and twelve bulbs where retail's light cards hang; 3800 K, 60 lm.
  - Small and Large Pine Tree 0x02000BC9, 0x02000BD1 and the snowless 0x02000C65, 0x02000C67 (house items, and Frost Haven's, Glenden Wood's and the trees north of Holtburg): plain snowy firs in place of retail's crossed cards. The developer: never decorated, not even in the holiday season. Then, at the Woodsman's stall by Holtburg, for the forest's own trees: each is the pack's small forest pine, the snowy 0x020003A2 or the green 0x02000257, copied at retail's 2.4 m across and 2.8 or 4.32 m tall (gen_pack.mjs `RESIZED`). The developer: the stall's pines shouldn't have snow. The snowy two are drawn as the green pine wherever the land under them is neither snow nor ice (`[[variant.bare]]`, Pyreal 0.4.1), so the stall's and Glenden Wood's are green and Frost Haven's keep their snow.
  - The giant holiday tree: from the day after Thanksgiving (the fourth Thursday of November) to December 30 by the computer's own clock, the one snowy spruce 0x020012FB that scenery grows at 0x72D2 (76.32, 188.14), by the Giant Snowman, is drawn as the pack's own EZ-Tree spruce dressed: glass balls spread evenly over its crown (a golden-angle spiral, each on the outermost needles where it falls), coloured glowing bulbs between them, a tinsel garland and a gold star, with eight coloured lamps of its own just inside its crown. A `[[variant.dated]]` entry, which Dereth and Pyreal 0.4.0 don't read; they draw the spruce all year. The developer asked for its ornaments to reach down the whole tree, then for the forest's own spruce in place of a new fir, even ornaments with none overlapping, tinsel that doesn't read as tubing, and coloured lights that light in their colours, then for its crown to come down: its lowest 6 m of branches and needles are copied down its trunk to 2.5 m in three widened, turned steps (gen_pack.mjs `lowerCrown`), and the ornaments, bulbs, tinsel and lamps follow it down. Then, for "a big empty spot and some asymmetry in lighting": `fillCrown` fills any eighth of the way round a 3 m band holding under 45% of the band's mean of needles with the band's fullest eighth, turned to it, and the lamps stand in four rings of four, a quarter turn apart, each ring red, green, blue and gold a step further round (16 lamps, 90 to 210 lm). Then, for light reaching the top, the tip and a darker band a quarter of the way down: bulbs up to the star, baubles and tinsel to 94% of its height, rings at 26 and 29 m and a yellow lamp in the star, which now glows yellow itself (25 lamps). Then, for brightness still uneven at night: Pyreal lights every outdoor pack lamp alike whatever its lumens, so the 210 to 15 lm taper did nothing, and the top rings stood less than a metre inside the thin tip (burning it cream-white) while the low ones stood 3 m in, 14 m apart round the crown (dark needles between). The lamps now stand in rings every 4 m to 20 m, about 5 m apart round each ring and 3 m inside the crown's outside, then three at 23 m, three at 26.5 m and one in the trunk at 29.5 m, reaching 8 m (36 lamps with the star), chosen against a model of the lamps' light over the measured crown and close and far renders.
- Survey of the rest (worth doing next): Holiday Garland 0x02001C2E, Holiday Stocking 0x02001C2A, Mistletoe 0x02001C2D, Present and Frozen Present 0x0200165B and 0x02001658, Pitiful Pine Tree 0x02001765. Left out: Holiday Pole 0x02000E77, Festival Lights 0x020014C7 (a jack-o'-lantern), the Holiday Feast 0x02001666 (its props already have materials), snowmen, snowglobes, Snow Drift and gingerbread.

#### Crafting Forges (11-29)
- The five crafting forges remade by `forges.py` as dwarven forges, each a `[[model]]` keeping retail's outline, size and collision, with every picture painted in code (granite blocks, fired brick, grey-green stone brick with white grout, oak boards, hammered iron, bronze, glowing coals, a green brew and two bronze plaques):
  - Lockpick Forge 0x02001248: a brick bench on a granite plinth with a hammered iron worktop, a bronze keyhole plaque on its front, and a granite back wall whose round port has a riveted iron ring.
  - Fletching Forge 0x02001249: the same bench with an oak worktop, a body of grey-green stone brick in white grout, a bronze arrow plaque on its back wall and a firebox mouth of coals.
  - Salvaging Forge 0x0200124A: an eight-sided brick hearth with a firebox, an iron crucible with a bronze belly band and lip heaped with glowing embers, and three riveted iron struts.
  - Cooking Forge 0x0200124B: the hearth with a brick beehive oven, an iron collar and granite chimney, and an arched granite doorway with an iron door bound in bronze.
  - Alchemy Forge 0x0200124C: the Salvaging Forge's hearth and crucible in grey-green stone brick, holding a glowing green brew.
- Why: the developer saw the Lockpick and Salvaging Forges at Holtburg "all weird and pitted". Their stone pictures 0x05002931, 0x0500293F, 0x05002A29 and 0x050027FB are building-wall pictures whose deep rock relief suits a wall, and a material can't split them from the walls, so the developer chose new models and asked for all five, "re-imagined a bit... think Dwarven forge".
- Round 1 sent back the Fletching Forge (an oak worktop and greenish brick with white grout, as retail's), the Salvaging Forge (a glowing ember top to the crucible) and the Alchemy Forge (greenish brick, a crucible that glows green). Before round 2 the developer asked for a triangle pass: rivets became six-triangle cones and fewer, round parts 12 sides, hidden faces dropped, from 650 to 1,030 triangles each down to 250 to 545.
- In game (11-29) the developer found all five "a little too new": `forges.py` now weathers its pictures with a seed of their own, so the painted pictures underneath are unchanged: grime in the joints and along block edges, broad soot and water stains, chipped arrises showing paler stone, a little sun fade on the brick and greyer oak, and tarnish in the low places of the iron, bronze and plaques. The coals and the brew are as they were. The Salvaging, Cooking and Alchemy Forges stood backwards in game because their motion table 0x090000CB turns their part half round; Pyreal's model now follows the part.

#### Round 13 (11-26)
Fixed:
- Spear 0x01003474: 0x0500217B
- Pair of black boots 0x02000288: 0x05000C96
- Bamboo signpost 0x02000612: 0x05002A73 0x05002A74 0x05002A75
- Pink jar with a lid 0x02000641: 0x050017B6
- Candle stand 0x02000706: 0x050012F6 0x050012F8
- Clay pot of fruit and water 0x02000ADE: 0x05002833
- Dark mossy block 0x02000DE5: 0x0500293A
- Pair of pillows 0x02000DE9: 0x050027F3
- Veined egg 0x02000F43: 0x05001DFC
- Unusable Scroll 0x02001074: 0x05001E10
- Tree tapestry 0x020011FD: 0x05002536
- Green stone shrine 0x020014C4: 0x05002508
- Empyrean Notebook 0x02001517: 0x0500215B 0x0500215D
- Small Skeletal Falatacot Reliquary 0x0200169B: 0x05002D3F
- Steel bar door 0x02001940: 0x05002ECA
Sent back:
- Tall pale crystal shard 0x01004CFF: 0x05002FE2. Note: "These shouldn't be clear, but should be the reflective ice material (same as ground/walls)"
- Three obelisks on a dais 0x02000B61: 0x05001D76 0x05002787 0x050028A0 0x050028A1. Note: "Not sure the material is correct - these should have a stone texture I think"
- Pizza 0x0200060B: 0x050017B4. Note: "This is pizza. Make the pepporoni slices slightly higher than the rest"
- Mannequin in a tunic 0x02001AAA: 0x05003068 0x050030B7 0x050030BA 0x050030BB. Note: "The texture of the clothing on the mannequin is bad - should be a textile"
- Kept: Grey log post 0x0100432F: 0x05002ECB; Twisted wooden spire 0x010046ED: 0x05003046; Brick ramp 0x01004742: 0x050030A2; Curved bark strip 0x0200047A: 0x050027BE; Western Vault door 0x020011C5: 0x05001A9A; Framed portrait 0x0200127A: 0x050026D7; Gauntlet Vault door 0x020016A2: 0x05002D41; Carved stone slab 0x020016BA: 0x05002D46; Mossy block ruin 0x020016BC: 0x05002D47 0x05002D48; Tree stump table 0x020017A3: 0x05000DA9; Fortress wall tower 0x02001B76: 0x05002ED5 0x05003298 0x0500329B; Red stone basin 0x02001B7E: 0x050032A3 0x050032A4.
- The shard went into 0.5.6 as reflective ice (glaze 0.06, which mirrors the sky as the ice ground does; an exact match needs Pyreal's terrain sheen).

#### Round 13 Rework (11-30)
Fixed:
- Three obelisks on a dais 0x02000B61: 0x05001D76 0x05002787 0x050028A0 0x050028A1, and the 2005 pictures 0x05001D75 0x05001D77 0x05001E21 (carved stone with matte grain and design bands in place of the polish)
- Pizza 0x0200060B: 0x050017B4 (nine pepperoni slices placed by hand with relief.py's `slice=x:y:r`, standing about 2 mm above the cheese; the 2005 cheese pizza keeps its own row in recipes-2005.tsv)
Left as it is:
- Mannequin in a tunic 0x02001AAA: its tunic picture 0x05003068 is also the sandstone on dungeon 5756's walls (0x010047C7, 0x010047C8) and an enclosure (0x02001AB0, 0x02001AB1), so a woven material would turn those to cloth. A mannequin model was offered and the developer chose to leave it.

#### Wooden Double Door (12-11)
- The double door 0x02000C9D (3,024 End of Retail placements, the Facility Hub's among them), its leaf picture 0x05002AA8 given relief, roughness and a metal map by `door.py` at four times retail's texels, in millimetres at the leaf's 1.67 by 2.97 m: the painted bevel all round and the crease inside it, fine grain down the leaf, the two scrolled hinges as 4 mm forged plates with their scrolls raised, and the ring pull as a bar bent round an oval. Metal only where the picture's iron is cold against the wood's red (a tenth of the picture), brightened twice there alone. Its edge picture 0x05001ED2 has relief.py's wood.
- Why: the developer undid the hub's remodelled door (a traced-iron model, 32,896 triangles) for retail's shape and relief maps, and asked for metal on the metal parts and wood on the wooden part. relief.py's mixed wood-and-iron recipe and arms.py's steel mask were tried first and looked barely different from retail: "we can do way better on both the relief and material mapping". The door.py maps passed (studio renders retail, base pack and door.py side by side, light raking across).
- Open-licensed replacement doors were surveyed (Poly Haven's Large Castle Door, CC0; about twenty CC-BY doors on Sketchfab); most are arched where retail's leaf is a flat-topped slab. The developer kept retail's door.

#### Orbs (12-11)
- The caster orbs drawn rounder by `orbs.py`, at most 400 triangles each (the developer's limit): retail's own mesh read from the player's files, every triangle cut alike and the points of its ball laid on a true sphere with normals out from its middle; panels through an orb's middle and parts off its ball keep their shape. Each triangle keeps its texture coordinates and its retail surface, by index since 2026-12-24 (glTF `extras.retail_surface`; see "Surfaces in the older worlds").
- Round 1 passed: the plain Orb 0x0100066E (Orb, the crystal and recall orbs, Quiddity Orb; 18 polygons to 384 triangles), the Mukkir orbs 0x01003CF1 (380), Elysa's Wondrous Orbs 0x010031B8 and 0x010031B9 (282 each), the Asteliary orbs 0x010027A0 (256), the Winter Orb and Orb of Eternal Frost 0x01003D5F (256) and the Pursuit Orb 0x01003D8C (384).
- Round 1 redo: the seven element orbs 0x0100355A-60 ("Fix swirls": Pyreal drew a remade model's both-sided glass one-sided, so the shell hid the swirl; fixed in Pyreal review/orb-surfaces) and the Orb of Black Fire 0x01002D8F ("an upper dome, a slightly wider center disc, and then a lower oblong/egg-shaped dome": now a smooth lathe through its rings). Round 2 passed all eight: the element orbs at 272 triangles each (their swirl panels kept flat inside) and the Orb of Black Fire at 360.
- Left as retail draws them: the Blue Orb, Drudge Scrying Orb and Banished Orb (already 88 to 112 triangles), the Assault, Hieromancer's, Splendor and Ironsea orbs (more setting than ball) and the Rift Orb (a carved face).
- Most orbs take their colour from the item's palette (ClothingBase), which Pyreal does not yet lay on a pack model drawn for a server object's part: these need that Pyreal change before they go in a build.

#### Oolutanga walkway joints (12-12)
- The remade rope walkway pieces 0x02000E58 (12 m) and 0x02000E5B (2 m) at F682 left a slit across the deck at every join: the deck logs stop about 0.23 m short of a long piece's end, and retail leaves about 0.26 m either side of the short piece (Pyreal's bridge-gaps survey). The developer asked for each join to be a deliberate feature, not stretched logs.
- The pieces meet end to end, turned, so `logBridge` `joins` builds half of each joint up to the seam and the next piece's half meets it: a dark header timber across the deck's end (top 15 mm proud of the walk), a dark sleeper across under the seam that the join posts stand on, rope bound twice round the header at each lashing, and each join post banded at two heights with a tie across to the next piece's post. The short piece gets join posts of its own, and its joints reach 0.13 m past its ends over retail's gaps. Passed by the developer in renders at F682 (12-12).

#### Casino Wheel of Fortune (12-12)
- The developer asked for the casino symbol, the Wheel of Fortune 0x02000A31 (weenies 10706, 23929 and the Wheel of Knowledge 34282; casinos at A9B2, 7E64, DB54, 7308), in its rough shape but far more elaborate and lit like a modern casino, noticeable at night.
- `casino_wheel.py` writes a `[[variant.skin]]` on retail's three parts (dais, gem, star; the star turns with retail's motion table 0x090000B6) and four coloured `[[variant.light]]`s. Small crystals blink in chasing groups by glTF `extras.blink`, which Pyreal review/blink-lights adds; an older Pyreal draws them lit steadily. Blink periods divide the shader clock's ten-minute wrap.
- The first look (gold, lacquer, bulbs and neon) was reworked to the developer's note: everything of stone and crystal, loosely a roulette wheel. The dais is a stone crescent moon, the star's points glowing ruby and emerald, the gem a sapphire picker pointing up at them, and the lights glowing crystals. The stone and gems are drawn with the wheel's own retail surfaces by part and slot.
- Second note: no wheel in the star's middle (its points meet there as retail's do), the stand back to retail's horned form rather than a crescent, and no crystals along the star's arms (only at the tips).
- Third note: the star's points cut as retail's are (one solid, an eight-pointed outline with valleys between the tips rising to a single peak in each face, so each arm is a diamond with its ridge from the peak to its tip), and its lowest point square over the sapphire: retail's setup rests the star turned 1.8 degrees, so the star is turned back by as much.
- Fourth note: the tip crystals shine a steady bright warm white, larger (0.18 m on the star, 0.14 m on the horns). Passed by the developer in renders (12-12).
- Triangle pass (the developer asked for about 1,000): the crystal rods four-sided instead of six and the stand's rods bent half as often, 1280 to 952 triangles with no change seen at noon or night.

#### Casino chest metals (12-17)
- The developer asked for each casino chest on setup 0x02000A23 to be told apart by its metal, with no new model. Retail draws all five alike; their loot tiers (wiki) are 6 for the Golden Chests (pickable, lock 5,000) and the Grand Casino Chest (key only), and 7 for the Exquisite Casino Chest.
- `casino_chest.py` writes one body per metal (METALS) as `[[variant.skin]]` rows with `weenies`, which Pyreal draws for those weenies alone: Monty's 9460 in Holtburg's Aluvian green and Gan-Zo's 9462 in Shoushi's Sho blue (signs.py TINTS), Arshid's 9461 in a Yaraq orange (the Gharu'ndim letters' gold was too near the Exquisite's), the Grand Casino Chest 38942 in bronze gold, and the Exquisite Casino Chest and any other weenie in bright yellow gold. All stay polished mirrors sharing one mesh. Passed by the developer in studio renders (12-17).

#### Hay heaps (12-12)
- The small haystack 0x0100069A and the large hay pile 0x0200040F glowed at night (a report at landblock 0x2B11): both their materials had a glTF `emissiveFactor` of 0.65, which Pyreal draws as a luminous surface, while retail's hay surface 0x0800012A has no luminosity. The glow hid a second fault: the heap's mound was wound inward, so the two-sided material was lit from behind and drew nearly black.
- `shapes.mjs` haystack now winds the mound outward, gives off no light, and tints the heap golden (linear 0.74, 0.67, 0.36) so it reads like retail's straw at noon.
- The straws sticking out are cards, not modelled: crossed cards of a few straws fanning from a shared foot (`Gen_StrawCard.png`, cut out), and flat cards for loose straw on the floor, each at its own height 2 mm apart. The old modelled-straw picture `Gen_Strand.png` is gone. Not yet shown to the developer in game.

#### Tower Guardian chest jewel (12-14)
- From a report of the Tower Guardian (wcid 35273, setup 0x020016D7) at the Tower of Asheron (0xD599003F): its chest drew differently from the rest of its crystal body. Clothing 0x1000049A lays the gem golems' crystal 0x0500190C (golem-gem, clear) on every part but the chest's front, which takes 0x05002141, the same crystal with a jewel painted in. That picture had no material, so the torso's front drew as an opaque slab.
- The same clothing dresses the Diamond Guardians, Arikas, Guardian and Guardian Golem, Portal Servitor, House and Collector Golems, the Node Golems, Balior, the Pack Tower Guardian and the tower's vendors (setups 0x02000F5F, 0x020016D7, 0x020016DA). The 2005 files hold the same picture.
- `golems.py` gives 0x05002141 the body's clear crystal with the jewel carved out by a clear map: the orb a domed gem (half clear, half glinting, a dome in the normal map) and its setting solid metal, drawn as shapes where the picture paints them (a rim, a crescent each side, a tip above and below). A first carve, taken from where the jewel is painted darker than the crystal, came out "an amorphous blob" and was redone as shapes. Passed by the developer in renders at the report spot and in the studio.

#### Basalt spires (12-14)
- A report in Aerfalle Keep (cell 0x01F501E6, the spires on the ledge in 0x01F50244) showed the black stone spires open at their bases from below. Retail places setups 0x020003BF, 0x020003C0 and 0x020003C1 9.5 cm over their floors (here at 6.095 on a 6.0 floor, the same rise in many dungeons), and they overhang the ledge's lip, so a camera below looks under them. Retail's tall spire 0x01000FD5 also has its bottom faces wound upward, so it was open from below in retail too.
- `basalt_spires.py` remakes the three as `[[model]]`s keyed by setup, from the key points it reads in the player's files: each hexagonal column's outline (0.6 by 0.5 m), place, height and the cluster's lean (4, 7 and 9 columns). Each column is a stack of drums with cross-joints, shifted and turned a little, with chipped edges, spalled joints and a broken top whose highest point is retail's height. Bases are closed 10 cm below retail's, with the undersides dark (0.4) as retail's are.
- The pictures are painted in code: rough, crumbly basalt with chisel bands, cracks, gas holes and dark mottling, at 65% of the brightness of retail's picture average (#1f2122), which is how dark retail's spires draw. The raised stone has a soft sheen (roughness about 0.35, tops 0.3); cracks and pits stay matte.
- Reworked to the developer's notes: more damage than clean prisms, rougher and darker than the first chalky stone, then more reflective. Passed by the developer in renders (12-14). 1368, 1656 and 4272 triangles (retail 64, 100 and 124).

### Town Network props (landblock 0x0007 alone, 2026-12-04)

Remade for the Town Network only, as `[[variant.local]]` entries (blocks = ["0x0007"]); the same props elsewhere are
drawn as before. Review page "Town Network Props". Pyreal reads the table from branch review/tn-local-models; the signs, being
server objects, need review/tn-signs too. The signs were judged in chat from mock-ups and engine-view sheets.

| Prop | Verdict | Made by | Triangles (retail) | Commit |
|---|---|---|---|---|
| Wooden bookcase 0x02000183 (32 in the library rooms) | fixed: open shelves through to the other side, solid books placed as the picture paints them | `bookcase.py` | 1,404 (12) | e0bda8a6, 21055fe8, f49fb063 (flicker) |
| Clipped topiary 0x02001967 (16 round the hub's fountain) | redo ("a bit more uniform coating of leaves"), then fixed: leaves laid evenly over a shaded heart | `shapes.mjs` `topiary`, `gen_pack.mjs` | 3,412 near, 724 far (118) | 52b51271 |
| Name signs 0x02001979-0x020019A2, 0x020019E5-0x020019F0 and 0x020019F2 (53 server objects over the hub's and halls' arches; 0x020019F1 is a painting) | redo of the mock (Pinyon Script "a little less scripty", then "tarnished silver" with silver letters), Cinzel chosen over EB Garamond, then all 53 fixed ("I like them all"): moulded frame, bead, bosses, raised bold letters, 6 cm off the wall to clear the arches | `signs.py` | 55,427 for all 53 after the trim, 109,407 before (retail 23 each) | a62697fc, 189b05a1 |
| Name signs, wing colours (2026-12-07) | redo ("only the text color", "much more obvious", "Blue and Green need to be brighter"), then fixed: letters green for the Aluvian wing, yellow-gold for Gharu'ndim, blue for Sho, silver for the Annex, on a paler silver of their own; the hub's four signs carry the world map's town glyphs (house, dome, pagoda, settlement) | `signs.py` | 55,611 for all 53 | 6576172e |
| Fountain 0x02000AA3 (the hub's one) | fixed, after a code-built rebuild was dropped: AlejandroCossi's "Outdoor two-tier stone fountain" (CC BY 4.0, made with Rodin Gen-1) at retail's size and stone tone, still aqua water in all three basins, a stream from each of the 20 notches and the cup's 2 spouts (review page "Town Network Fountain Y") | `fountain_y.py`, `fountain_y_decimate.py` | 14,062 (239) | 65554f9b |
| Long plank table 0x020002FB (1 in the storeroom) | fixed (round 1), then redo ("make the legs match the original mesh, but keep the table skirt", then "darken the wood a tad and make it look a bit more worn"), then fixed: retail's legs, the skirt under the top, worn darker oak (review pages "Town Network Furniture" rounds 1-4) | `tn_furniture.py` | 108 (26) | 9945a9ac, 89f94afd |
| Ring bar 0x020019A3 (4, one in each tavern) | fixed (round 1), then from the developer's reports a flicker at its foot and "modeled incorrectly": its front wall had faced inward in every version and the inside was open; redo ("clearly broken", "consider the entire wood piece to be one solid mesh", rail "floating where it stops", "darken... more glossy", weathering tried and undone, "add back the nice paneling", rail brackets "missing at the open C end"), then fixed: one closed solid lofted from retail's C outline, raised panels, a gilt rope frieze, dark polished mahogany of its own, its foot 7 cm under the floor, a brass rail bracketed at both ends ; then from a report of mugs sunk into the counter (retail places them so, and they stay): the counter given retail's two levels ("a lower-shelf and an upper shelf"), an upper counter at 1.27 over a lower front ledge at 1.22, the ledge's underside sloping back into the front wall | `tn_furniture.py` | 1,888 (270) | 9945a9ac, 9e327b37, 6d48977a |
| Plank ramp 0x010000D6 (1, down into the cellar pit 0x00070103) | fixed as a staircase: 31 treads and risers between wooden strings, turned balusters, a moulded handrail and newels; the timber frame under it first drawn was redone as a red brick base ("make it a brick base"); the ramp's slope still carries the player; later from a report the 12 cm gap at its head closed with a landing board, its feet sunk under the floor | `tn_furniture.py` | 4,440 (3) | 9945a9ac, 2ce8df9d |
| Carved square table 0x01003694 (26 in 17 rooms) | redo ("darker to match the original tone", then "messed up modeling... make the legs basically match the original mesh"), then fixed: retail's end boards and splayed legs, a carved top with a gilt rope band, darker red wood | `tn_furniture.py` | 444 (85) | 84dc71b4 |
| Low carved table 0x0200129D (6 in 0x00070100) | redo (darker wood, then "the little hook design on the legs... match the original mesh"), then fixed: retail's trestles with their hooked wings, a thick top with a gilt frieze | `tn_furniture.py` | 428 (152) | 84dc71b4 |
| Carved chair 0x02001267 (29 in 17 rooms) | redo ("seat and back are meant to be rounded", then "get the triangle count down"), then fixed: round rolled seat, oval back with a gilt rope rim and bosses, turned legs with gilt feet | `tn_furniture.py` | 620 (116) | 84dc71b4 |
| Tap kegs 0x01003D56, 0x010036C1, 0x010036C0, 0x010036C2 (16 on the bars) | kept the game's own pictures and labels on a rounder keg, drawn through glTF extras.retail_surface (Pyreal review/tn-furniture c48f171b8); tap redone ("wider... like brass", "chromier", "polished brass"), then fixed: chrome spigot and spout, polished brass paddle handle | `tn_furniture.py` | 648 (140) | 89f94afd |
| Casks 0x020000A5, 0x020000A4 (12 in the storeroom) | Poly Haven's barrel tried and dropped (10,820 triangles, its hoops break when cut down); the game's picture on a new body; then redo ("retexturing", "no more than 400", "one rivet per stave", "rethink the band... match the original", "proper material so it reflects", "more worn"), then fixed: a stave a face, worn oak, iron straps with a bevelled bright lip and a rivet a stave, metal throughout | `tn_furniture.py` | 380 (20) | d584a657 |
| Garbage barrel 0x020000A4 (server objects wcid 34726, and 4 in the storeroom) | from a report ("used to have an open top"), fixed: the cask open, its staves' tops and inner faces and a floor inside; the casks' undersides no longer drawn | `tn_furniture.py` | 370 (19); the closed cask 346 | 2ce8df9d |
| Pewter tankards 0x020000E8, 0x020000E9 and pitcher 0x020000EA (everywhere, as [[model]]) | asked for from a report; fixed (E8 first time; E9 and the pitcher after "get the polygon count down", "see the handle"): turned pewter tankards with strap handles, a bellied pewter pitcher on a dark wooden foot band; in the setups' own frames, so they stand where retail's did | `tn_furniture.py` | 220, 128, 206 (12, 12, 20) | 2ce8df9d, 735a85f9 |

### Legendary Chest (2026-12-17)

The Legendary Chest (setup 0x02000F34, loot tier 8) keeps the game's model. Its four pictures (0x05002114 lock,
0x05002115 lid, 0x05002116 front, 0x05002117 side) are retail's Ornate Chest pictures in green, so on the developer's
word they take the Lady of Aerlinthe's Ornate Chest's Gemini sheets ("Generated with Gemini",
`generators/ornate_chest/`) re-tinted from turquoise to the Legendary's green. `legendary_chest.py` lays each as a
`[[material]]` with colours matched to the game's, iron by brightness in its tint and the jade by colour, the dark iron
and the lid's blue steel kept iron. The small emblem on each side glows softly through a glow map (`glow = 0.4`), and
the Ornate Chest's emblem through an emissive picture. Both glows need Pyreal review/material-glow-map 6a3a8f2b5.
Judged in the studio against retail and pack main, and passed by the developer.

In the first test build (Pyreal dc91df58) neither emblem showed in the Lady of Aerlinthe's room. Pyreal dropped a glow
map on a picture that also has a metal map, as the Legendary's side has; Pyreal review/legendary-glow be0629576 lays the
two as one picture. The Ornate's emblem glowed but faintly at 0.4, so the developer raised it to 0.7 from renders at the
report spot.

| Prop | Verdict | Made by | Commit |
|---|---|---|---|
| Legendary Chest 0x02000F34 (pictures 0x05002114-0x05002117) | fixed: the Ornate Chest's Gemini pictures in green, the side emblem glowing | `legendary_chest.py` | c4d13eb0, f194526a |
| Lady of Aerlinthe's Ornate Chest 0x02000F7A | fixed: the side emblem glowing through the model's emissive picture, at 0.7 | `ornate_chest.py` | 921a7495, ornate-glow |

### Treehouse and Oolutanga walkways (2026-12-10)

Remade from a report at 0x2B11 looking north, judged in chat from engine-view sheets (retail beside the branch, in the
studio and at 2B12 and Oolutanga's Refuge, F681/F682). Pack models are visual only: the logs' tops sit at retail's
walking surfaces.

| Prop | Verdict | Made by | Triangles (retail) | Commit |
|---|---|---|---|---|
| Treehouse platform 0x01002C94 (a building shell: 2B12, F682 twice, F681) | redo ("rounder... loggier", wood "too uniform", logs and lashings "in the wrong direction", "a lashing down the center", ties round the edge ring, a simplification pass), then fixed: a round deck of logs north to south in three shades, five rope lashings, a curved rim log bound in 16 places, a collar log round the trunk hole, joists and four braces | `shapes.mjs` `logDeck` | 7,900 near, 890 far (240) | 78ce2df2, e9ea668f (rope) |
| Rope walkways 0x02000E58 (10) and 0x02000E5B (1), Oolutanga only | fixed ("matching wood planks", then "make the rope way nicer"): logs laid across on two stringers, lashed, log posts and sagging rope rails where retail's are; every rope here a painted three-strand twist (Gen_Rope) | `shapes.mjs` `logBridge` | 3,204 near, 516 far (310); 516, 108 (52) | e9ea668f |
| Treehouse tree 0x02000F8E (2B12 only), 2026-12-11 | redo ("blend into its branches a bit better"), then fixed: grown from measurements only, the trunk's width every 1.5 m (wide at the foot, narrowest at 14.75 m, wider again at 25 m) and each limb's path, forks and thickness; five crown limbs rise out of the trunk's top from 23 m; leaves where retail's clumps are | `shapes.mjs` `fittedTree` | 1,414 bark near, 388 far (173 bark) | 58c6d3e7 |

The treehouse tree holds no retail points: a smoothed copy of retail's trunk was turned down because it can't ship in
the pack, so only the trunk's widths and the limbs' paths were measured.

### Prison door (Aerfalle Keep survey, 2026-12-14)

Remade from the Aerfalle Keep props survey, judged on the review page "Prison Door Review" (retail beside the fix in the
studio and at the cells along 0x01F50140). The leaf is a `[[model]]` keyed by its part gfxobj, so it swings on retail's
hinge with no Pyreal change; the game still collides with retail's leaf. The frame 0x0100097D stays retail's here.

| Prop | Verdict | Made by | Triangles (retail) | Commit |
|---|---|---|---|---|
| Barred prison door leaf 0x01000C2F (drawn twice by 0x02000281, 24 in Aerfalle Keep, about 3,600 in all) | redo (a keyhole on one side, "darker, dirtier", the 5x triangle cap, "tarnished deep/dark (near black) bronze", "darker and more reflective", "the entire gate ... is bronze", the lock "more of an old steel"), then fixed: two stiles, rails and six bars all in glossy tarnished bronze, the bars and bands grimed, hinge bands, plates, ring pull and rivets painted with relief, the lock plate, box and keyhole in old pitted steel | `door_prison.py` | 134 (27); the door 292 with retail's frame (78) | ed9c0c0e |

### Black Marrow Reliquary (2026-12-17)

The Black Marrow Reliquary (setup 0x020012E4, weenies 30792-30797, 31417, 31660 and 32026-32028) and the Ancient
Reliquaries that share its model (33818, 87568, 87601) keep the game's model and pictures. The developer had Gemini
work their pictures from the game's own, and asked for only the height and normal panels ("Generated with Gemini",
`generators/black_marrow/`: height beside normal, the colour panels left out), and for the black panels as shiny
obsidian. `black_marrow.py` lays them over the player's own pictures. Judged in the studio and in 0x00320141, closed
and open, against retail and pack main, with the walls and the Noble chests that share the pictures, and passed by
the developer everywhere.

| Picture | Verdict | Made by | Commit |
|---|---|---|---|
| Brick 0x05002790 (the front and top, and 678 dungeon walls) | fixed: the player's picture kept, Gemini's relief at relief.py's full depth, tiled | `black_marrow.py` | e2285e7d |
| Lock plate 0x050024D2 (the reliquary, and 109 dungeon statics such as the Noble chests 0x02001149) | fixed: the player's picture kept, Gemini's relief 5 mm deep, a metal; out of `arms.py` | `black_marrow.py` | e2285e7d |
| Smoky panel 0x050025DD (the sides, back and the door's inside; drawn nowhere else placed) | fixed: painted anew as polished black obsidian with grey smoke veils, at the player's picture's brightness | `black_marrow.py` | e2285e7d |
| Skull niche 0x05002619 (inside, seen when open) | left to `skeleton_vault.py`'s painting, chosen by the developer over the player's picture with Gemini's relief | `skeleton_vault.py` | 92a2c842 |

- relief.py's rows for the brick and the lock plate are gone from `tables/recipes.tsv`.

### Wooden doors (2026-12-14 to 2026-12-16)

Remade part by part on branch door-dungeon, judged on the "Wooden Doors Review" page over nine rounds (retail beside
the pack and the new model, in the studio, at Aerfalle Keep's barracks and at a Holtburg house). Pack models are visual
only: every leaf keeps retail's motion table and collision.

| Model | Verdict | Made by | Triangles near (retail) | Commit |
|---|---|---|---|---|
| Dungeon door 0x0200024F, leaf 0x0100097C twice | fixed in round 9 | `wooden_doors.py` | 3,096 door, leaf 1,484 (16) | a4499c60 |
| Its frame 0x0100097D, shared with the prison door 0x02000281 | fixed in round 9 | `wooden_doors.py` | 128 (24) | a4499c60 |
| Aluvian house door 0x020019FF, leaf 0x010044B5, knocker 0x010044B6 on each face | fixed in round 9 | `wooden_doors.py` | 1,460 door (188) | a4499c60 |
| Aluvian house doors 0x0200027C and 0x02000311, leaf 0x01000A46 | fixed in round 9 | `wooden_doors.py` | 1,460 (8) | a4499c60 |
| Arwic gate 0x02000422, leaf 0x01001192 twice | fixed in round 9 | `wooden_doors.py` | 2,928 gate, leaf 1,464 (22) | a4499c60 |
| Every wood picture in the pack: the doors and their beam, Aerfalle's tables, bench, desk, crates, lectern and bridge, the Town Network and Facility Hub furniture, the forges' oak, the poster frames, the bookcase, the lever and rod, the candle holder | fixed in round 10 | `forges.py` (WOOD_LINES, knotted) with each wood generator | unchanged | b79587fe |

How the rounds went:
- Round 1 was redone with new wood, knockers and hinges. Colours are matched to the game's own pictures, and the wood darkens towards board ends instead of carrying splattered grime.
- Round 2 asked for more weathering and for the frame's timber beam back across the top.
- Round 3 brought in every similar wooden door, matching wood, colour, hinges and knockers but keeping each door's retail size and shape.
- Rounds 4 to 6 studied retail's hinge filigree: a rounded point, a domed ball and the raised work in retail's pictures, in grey steel.
- Round 7 replaced the hinge with the developer's generated hinge picture (`generators/wooden_doors/hinge.webp`), cut out round its outline and darkened to the knocker's iron.
- Round 8 gave the hinges and knockers a semi-glossy finish: metal 0.45, roughness 0.4, the hinge smooth on its highlights and matte in its hollows. Lower metal washed the barracks hinge out next to its wall lamp.
- Round 9 modelled the iron within the developer's 750 triangles for each face's iron: the disc and bar on raised plates, a domed boss, a rounded rod through three collars, a half-barrel knuckle, and a round knocker (domed back plate and boss, a 12 by 5 ring). All five cards were marked fix.
- Round 10 (12-16) weathered the doors' wood more like retail's, with the pack's wood weathering: board edges and tones, weathering.py's water marks and aged_furniture.py's dirt at a fifth of the first try, and the wood shaded round the hinges and knocker. The boards' picture is now laid straight down from each leaf's highest point (the curved tops had slid it 4 cm and 22 cm), each door is matched to its own retail picture's tone (0x05000D25, or 0x05002F96 for the big house door), every wood picture keeps 60% of its lines' darkness (the developer chose 60 from 50-80), and wood laid once over a piece has one or two knots. All six cards were marked fix.

The horns and fleur-de-lis stay on the cut-out card: following their curls with walls would take several times the
budget. The door limits are now 750 for each face's iron plus 200 for the boards and frame (3,200 for the double doors,
1,700 for the single leaves).

### Skeleton Vault (2026-12-17)

The Skeletal Falatacot Reliquary (setup 0x0200169A, weenies 73261-73266, six in dungeon 0x00CE) and the Small
Skeletal Falatacot Reliquary (0x0200169B, weenie 35047, in dungeons 0x0062 and 0x006C) keep the game's models. The
developer had Gemini paint four of their five pictures from the game's own ("Generated with Gemini",
`generators/skeleton_vault/`: colour, height and normal panels in the game picture's layout). `skeleton_vault.py`
lays each as a `[[material]]` with its own base colour, colours matched to the game's, and cuts the skull pile and
the brick to tile. Judged in the studio and in 0x00CE0123 against retail and pack main, and passed by the developer
with the runes glowing (Pyreal review/material-glow-map 6f92fda2b).

| Picture | Verdict | Made by | Commit |
|---|---|---|---|
| Skull pile 0x05002D3F (both reliquaries only) | fixed: relief 6 cm deep, bone smoother than its gaps | `skeleton_vault.py` | 326defdd |
| Rune panel 0x05002355 (the large reliquary, and the lid of about 950 dungeon coffins 0x02001051) | fixed: carved 2.5 cm, its red runes glowing through `glow_map` (Pyreal draws it once review/material-glow-map is merged; Dereth ignores the key) | `skeleton_vault.py` | 326defdd |
| Mossy brick 0x05002706 (the large reliquary's sides, and about 1,010,000 m2 of dungeon ceilings and 3,600 m2 of walls) | fixed: relief 3 cm deep; the developer accepted it everywhere after seeing a dungeon ceiling | `skeleton_vault.py` | 326defdd |
| Skull niche 0x05002619 (the large reliquary's top, and about 21,000 m2 of dungeon walls) | fixed: relief 12 cm deep, tiled across only; accepted everywhere after seeing the niche walls in 0x00EF011D | `skeleton_vault.py` | 326defdd |

- The small reliquary's poles (wood 0x05001953) keep relief.py's material: no Gemini sheet came for them.
- relief.py's rows for the four pictures are gone from `tables/recipes.tsv`. The 2005 pictures that took two of them (0x05002355, and 0x05000BBA for the niche) keep them in `tables/recipes-2005.tsv`; their 2005 blocks are unchanged.

### Gear lever (Aerfalle Keep survey, 2026-12-15)

Remade on branch gear-lever, judged on the review page "Gear Lever Review, Round 1" (retail beside the pack and the new
model, at rest, through a pull and at Aerfalle Keep's two levers, cells 0x01F501C9 and 0x01F50281). Each part is a
`[[model]]` keyed by its gfxobj, so retail's motion table 0x0900006E still moves it: Twitch1 swings the arm about 65
degrees forward and back and turns the wheel half round. Pack models are visual only; the game collides with retail's.

| Prop | Verdict | Made by | Triangles (retail) | Commit |
|---|---|---|---|---|
| Gear lever 0x02000261 ("Lever", 310 placed in 144 landblocks): housing 0x010006B4, arm 0x010007B2, wheel 0x010006B5 | fixed in round 1 after the developer asked mid-round for a modelled wheel that spins and matches retail's simple star in bronze: a rolled black iron frame with eight rivets round a rusted iron panel; an oak axle with steel end bands and retail's widening oak grip with a steel ferrule; the wheel retail's star as rounded polished bronze rods (four straight spokes, four with cross bars) meeting in a domed hub | `gear_lever.py` | housing 34 (10), arm 122 (26), wheel 140 (2, the developer's limit 300); 296 in all (38) | 856bd141 |

### Virindi chests (2026-12-17)

Setup 0x02000A09, its one surface 0x08000DD6 with picture 0x05001BDA. Each chest dresses it in clothing 0x100002B5
over palette base 0x040009B2, and its palette template lays one whole palette: 2 0x040010C3 (indigo), 8 0x04001344
(green), 10 0x0400138C (blue), 13 0x040010C4 (purple), 14 0x040010C5 (red). The developer asked for glowing crystal
on retail's model and picture instead of new pictures. Judged in the studio in every template and in dungeon 0x018A
(the Singularity Trove, Directive's Cache and Master's Holding), against four strengths.

| Prop | Verdict | Made by | Commit |
|---|---|---|---|
| The Singularity Trove (9288, template 13), Martinate Singularity Trove (14871, 8), Directive's Cache (9286, 2), Master's Holding (9287, 14), Hea Raiders' Cache (10934, 14), Habitat Cache (10935, 13), Singularity Chest (20907, 10), Asylum Chest (22906, 14), Sanatorium Chest (22907, 8), Rynthid Cache (72032, 14), Galvanic Chests (72736, 72737, 2) | fixed: a `[[variant.material]]` naming the five palettes as laid, keeping the retail picture with no relief, clear 0.55, refraction 1.75, gloss 0.85, glow 1.0 (the first of four strengths shown) | `virindi_chests.py` | a8d18254 |

- relief.py's material for 0x05001BDA now names the picture's own palette 0x040009B2, so the 12 dungeon statics of this model and the Strange Devices (36776-36779, no palette laid) keep their relief.
- The glow is the surface's own emissive: it lights the chest, not the room round it.

### Colosseum and Gauntlet Vaults (2026-12-17)

The Colosseum Vault (weenie 34608, loot tier 7) and the Gauntlet Vault (52794, tier 8) share setup 0x020016A2 with the
Sealed Vaults, the Forge Vault and the Sealed Treasury Vault. The model and retail's pictures stay: the developer asked
for retail's colours with new relief. Each picture takes the height and normal of a Gemini sheet (colour, height,
normal; the colour panel unused), laid by `walls.py`, which tiles them and makes roughness and occlusion from the
height. Judged in studio renders and at 0x00AF0110 and 0x596B0108, retail beside pack main and the fix.

| Picture | What it is | Also drawn on | Verdict | Commit |
|---|---|---|---|---|
| 0x05002D41 | gem lid, inside the front by the foot | this model only | fixed | 3d0fd4d0 |
| 0x0500138C | carved glyph panel, a new material | about 2,000 dungeon statics | fixed | 3d0fd4d0 |
| 0x05002753 | triangle stone with the knot medallion; replaces the Holtburg walls' Gemini sheet | about 4,600 walls, buildings and statics | fixed after two reworks: the knot's strands all at one height, sunk below the ring | 3d0fd4d0 |
| 0x05002857 | triangle stone | buildings and interiors | fixed | 3d0fd4d0 |

Their rows left `tables/recipes.tsv`. The two vaults still look alike: telling them apart by weenie
(`[[variant.skin]]` with `weenies`) was offered and not asked for.

### The vaults built anew (2026-12-29)

The vault's square glyph plate covered the middle of three knot medallions, and all three draw one picture that some 4,600
walls and statics share, so the developer asked for a texture of its own over the whole model. Setup 0x020016A2 is now a
body of its own for weenies 34608, 35405, 35467, 37588, 41958 and 52794, and a `[[variant.local]]` for the six placed in
dungeon 0x5862, painted from code and noise with no picture of the game's. Judged in the studio and in dungeon 0x01F5,
retail beside the pack and the new vault, and on a clip walked past the open door; not yet seen in the running game.

| Prop | Verdict | Made by | Triangles (retail, limit) | Commit |
|---|---|---|---|---|
| Colosseum, Gauntlet, Sealed, Forge and Sealed Treasury Vaults 0x020016A2 | passed after five rounds: the plate's signs in the original's shapes, cracks kept apart from the signs, deeper grout in a dirty white, more weathering, and the painted passage behind the door made a hall with real parallax | `colosseum_vault.py` | 448 (90, 450) | 78a8dd75 |

- The hall is a pane with glTF `extras.vista`, drawn by Pyreal since its "Added rooms seen through a pane to art packs";
  an older Pyreal draws the material's own picture, a flat view of the same hall. The packer packs its pictures since
  3a647caa: an older one leaves them out, and the vault then stays the game's.
- A server's vault dressed in other pictures (DreamWeave's Skeleton Vault, weenie 1008900) is not named, so it keeps its
  own look, and the materials of 0x05002753 and the vault's other pictures stay for everything else that draws them.

### Henge stones (2026-12-18)

The standing stones of the stone rings (Holtburg's at 0xA9B30007), setups 0x02000374 and 0x02000375, one gfxobj
each, both drawing picture 0x05000E21 (64x64) stretched over the whole face. Made anew by `henge_stones.py` as
`[[model]]`s keyed by setup: retail's eight corners kept (footprint, taper, sloping top and height; the game collides
with retail's), every edge rounded (upright edges 7 cm, top edges about a fifth of the top's width, uneven from corner
to corner, top corners rounded as a ball's), the sides carried 15 cm below the ground. New weathered sandstone painted
from noise at its true size (1.6 m a repeat on the sides, 0.8 m on the top) in retail's brown: colour, normal,
roughness, occlusion and height. Judged in the studio and at the report spot, retail beside pack main and the new stones.

| Prop | Placed | Verdict | Triangles (retail) | Commit |
|---|---|---|---|---|
| Tall stone 0x02000374, 1.70 x 1.10 m, top 3.34-3.69 m | 467 (209 outdoors, 198 in dungeons, 60 indoors) | fixed after one rework: the first model's upright edges were sharp and its top's rounding mitred, so the developer asked for every edge rounded; the 46-triangle version was picked over a 114-triangle smooth one | 46 (10) | 5530097b |
| Short stone 0x02000375, 1.39 x 0.85 m, top 2.26-2.86 m | 346 (147 outdoors, 181 in dungeons, 18 indoors) | fixed, as the tall stone | 46 (12) | 5530097b |

- relief.py's material for 0x05000E21 stays: the picture is drawn on about 27,000 placed statics, most of them in dungeons.
### Destroyed portal platform (2026-12-18)

The platform under Holtburg's "Destroyed Portal to Redspire" (weenie 11960) is the dat static 0x02000B61 (16 placed):
a twelve-sided disc 6 m across and three obelisks. The developer had Gemini repaint its four pictures from the game's
("Generated with Gemini", `generators/portal_platform/`: colour, height and normal panels). `portal_platform.py`
lays them on retail's meshes as `[[model]]`s keyed by setup, with no new triangles. Colours are matched to the
game's percentiles, and the obelisks to its brightness down their length, with a wash of its colour over the top.
Normals come from the height panels. Judged in the studio and at the report spot in 0xA9B4000E, retail beside pack
main and the fix.

| Model | Verdict | Made by | Triangles | Commit |
|---|---|---|---|---|
| Destroyed portal platform 0x02000B61 (disc 0x050028A1; green 0x05001D76, red 0x050028A0 and blue 0x05002787 obelisks) and the bare disc 0x020014F3, 0x02001650 | fixed after three color rounds ("color correct", "a little darker black and whiter-white", then "way less white to give it the weathered look"), then "tone down the gloss level on the base": the disc black with a worn grey carving at roughness 0.62, the obelisks at 0.42. The sigil is shrunk onto the disc's top face, and the side walls draw plain stone at their own angle, where retail stretches the sigil's edge down them | `portal_platform.py` | 128, 92, 92 (retail's own) | 130c0433 |

| Tall obelisks 0x02000ABC (blue), 0x02000ABD (green), 0x02000ABE (red), one of each outdoors, and the thin dungeon obelisks 0x02000BE0 (blue), 0x02000BE1 (green), four of each in dungeons 0x010B and 0x0144 | fixed ("do the obelisks"): the portal's obelisk pictures on retail's meshes; the tall obelisks' pot keeps the game's surface 0x08000764 | `portal_platform.py` | 158 each, 14 each (retail's own) | a0ac6790 |

### Town Network portal platform (2026-12-18)

The platform under every "Portal to Town Network" (weenie 43065 in Holtburg, and the same platform in about 52 towns)
is the dat static 0x020019E3 (52 outdoors, 3 in dungeons, End of Retail only): a twelve-sided disc 6 m across and 0.3 m
high and three obelisks, all drawing one picture, 0x05002F82. The developer asked for it "more ornate", clean and white
with the destroyed portals' patterns as etching, and "much less cracked/worn", then had Gemini carve them anew in
marble ("Generated with Gemini", `generators/town_portal_platform/`: colour, height and normal panels for the sigil, the
leaf band, the palmettes and the runes). `town_portal_platform.py` remodels it as a `[[model]]` keyed by setup: the
game's footprint and its top at 0.30 m, stepped as a plinth with the palmettes, a tread, and a riser with the leaf band
under a chamfered top carved with the sigil. The obelisks keep the game's outline in its blue-white hue, each with one
band alone at the middle of its shaft, and the game's light band set 1.2 cm in as a cut gem that glows (glTF emissive,
0.7). Judged in the studio and at the report spot in 0xA9B40003, retail beside pack main and the fix.

| Model | Verdict | Made by | Triangles | Commit |
|---|---|---|---|---|
| Town Network portal platform 0x020019E3 (picture 0x05002F82) | fixed after one note: the bands first stood where each sheet drew them, then "consistent places - center probably looks nicest" | `town_portal_platform.py` | 300 (82) | 16745b41 |

- relief.py's material for 0x05002F82 stays: the model replaces every place the picture is drawn.

### Iron candlesticks' iron (2026-12-21)

From a report in the dungeon 0x019E (cell 0x019E0102) the developer found the iron candlesticks "splotchy". They are
candles.py's models of 0x020005D8 and 0x020005D9 (and their twins 0x020016B3, 0x02001AAE, 0x01001774, 0x0200190D,
0x02001AAF, 0x01001775), drawing candles.py's own painted iron, which the wall candle 0x02000BE9 shares. Its soft clouds
and pits were stretched onto the game's whole spread for 0x0500141A, and that spread is a highlight painted into the
picture's middle, so the clouds came out as pale grey blotches. `forged` in candles.py now paints the iron even in the
game's hue. Judged in the studio and at the report spot, retail beside pack main and the fix.

| Model | Verdict | Made by | Triangles | Commit |
|---|---|---|---|---|
| Iron candlesticks 0x020005D8, 0x020005D9 and the wall candle 0x02000BE9 (iron picture `candles/iron`) | fixed after one note, "a bit of fine-grained pitting" and "somewhat of a metallic sheen": pits a texel or two across on about 9% of the iron, dull, dark and slightly sunk; metal 0.8, roughness 0.3, and the picture at 1.9 times the game's middle brightness so the metal shows a sheen | `candles.py` | unchanged | d40eace7, eda706ae |

### Drudge Hideout (landblock 0x019E, 2026-12-21)

Every prop in the hideout that the pack had not reworked: 164 dat statics in 24 kinds and 45 server objects in 17 kinds
surveyed, eight props put to the developer on a scope page ("Prop Review, Drudge Hideout"), then built in passes on the
pack branch drudge-hideout. Judged in the studio and in the hideout's rooms, retail beside pack main and the fix.
Pictures painted from code in the game's colours (each channel's 2, 10, 50, 90 and 98% texels, kept in MATCH).

| Prop | Verdict | Made by | Triangles (retail, limit) | Commit |
|---|---|---|---|---|
| Cooking gear 0x02000345 (237 places) | fixed in "Prop Review, Drudge Hideout 3" after "remodel this one entirely ... gruel ... bubbling" and "a bundle of rope wrapped around the handle of the pot - it looks detached": three round poles lashed where they cross at the game's apex, tall iron shoes, a three-strand rope down to a bundle of it wound round the bail's top, a flared riveted iron pot with a rolled rim and two grooves, the gruel simmering by glTF extras.brew (swirl 0.15, boil 0.45) | `drudge_hideout.py` | 288 (59, 295) | 54bf4e4f |
| Stone fire bowl 0x02000285 | fixed in "Prop Review, Drudge Hideout 3": drawn as braziers.py's fire bowl (the same graphics object 0x01000687 as 0x02000287), its gen_pack.mjs ember bed and Gen_Ember.png gone; needs Pyreal without `lays_over` (review/pack-replaces-pits) | `braziers.py` | 492 (89, 500) | 2e772427 |
| Fire pit 0x02000354 (under every cooking tripod) | fixed in "Prop Review, Drudge Hideout 4" after "You added effect on TOP of existing model. Let's remodel this instead ... natural stone firepit with our new coals inside" and "The coals seem to be floating in the pit": ten rounded, flat-topped stones on the game's footprint in the fire bowls' granular stone (0x05000E21's colours), the glowing coals heaped inside with their edge under the stones, the game's lamp replaced by an ember light (`[[light]]`, flicker embers, 1500 K, 8 m); gen_pack.mjs's 2,132-triangle ember bed gone; needs Pyreal without `lays_over` (review/pack-replaces-pits) | `drudge_hideout.py` | 210 (46, 230) | 1381195d |
| Cooking pot of 0x02000345, again | fixed in "Prop Review, Drudge Hideout 5" after "The soup texture is clipping through the pot" and "make the pot look a bit more worn and scorched on the bottom": the yellow streak was the pot picture's single brass rivet stretched over two panels (a green gruel left it in place), so the rivet is gone; the gruel lowered 4 cm under the rim with its swell under it, the rim turned in and down inside past the gruel; soot from the bottom to halfway up in a ragged edge, a faint heat tint over it, scratches, the rim worn bright and the iron duller | `drudge_hideout.py` | 288 (59, 295) | 05ebac8f |
| Seed bag 0x02000181 (server objects) | fixed in "Prop Review, Drudge Hideout 5" after "remodel and redraw the sack from scratch": a round, lumpy sack on the game's pear outline, tied at the neck at the game's height, a ragged tuft turned in over the gathered cloth, smooth-shaded; the developer's Gemini sheet ("Generated with Gemini", `generators/drudge_hideout/sack.jpg`, cut to 512x1024) laid front to back as the game lays its picture, its colour at the game's mean and its height for the bumps | `drudge_hideout.py` | 200 (40, 200) | 09165efa |
| Closed book 0x02000153 | fixed in "Prop Review, Drudge Hideout 5" after "Send me the texture, I will have gemini upgrade it": two cloth boards standing 4 mm past the leaves, the page block with its fore-edge sunk 3 mm, a rounded spine; the developer's Gemini cover and spine (`book_cover.jpg` 512, `book_spine.jpg` 512x128), the brass corners and gold leaf metal, the cloth and leather at the game's mean colours; the page edges painted from code | `drudge_hideout.py` | 46 (12, 60) | 05ebac8f |

- The four iron-banded timbers (post 0x010000DE, corner brace 0x02000382, crossed braces 0x02000201, timber archway
  0x020001E7) were built anew in pass 1 and taken out again: "I merely wanted the material definitions to be
  corrected", and then "They're fine, skip". Their pictures 0x05002620 and 0x05002638 keep iron.py's metal maps (the
  bands metal) and relief.py's fibre grit (the rest wood).
- Skeleton remains 0x020003CD left as retail: "we've tried to redo those in the past, but they need extra special care".
- The cobweb cards 0x0100093B are Pyreal's Silk Cobwebs; 0x020005B2 is one 5 cm triangle.
- Retail gives the cooking gear only a 0.1 m sphere at its foot and the fire pit and fire bowl no collision; the
  pack models keep that.
- The developer's second sack sheet (plain folded burlap) is not used.
- Seen in passing: the pack's open book 0x02000154 shows blank pages where retail's pages carry writing (cell 0x019E0100).

### Westwatch mossy logs (2026-12-21)

The two fallen mossy logs on Lotila Island by Westwatch (landblock 0x23DA, End of Retail only) are bare gfxobj statics,
three of each: 0x010036D8 (133 triangles, 14.3 m, grey craggy bark under heavy moss, picture 0x050028E0) and
0x010036D9 (92 triangles, 15.1 m, brown furrowed bark with moss streaks, picture 0x050028E1). Each picture wraps once
round its log. A remodel (round rings fitted to retail's outline, painted bark and a moss overlay layer) was tried and
stopped by the developer. The models and retail's pictures stay: the developer had Gemini draw a height and normal for
each picture from the picture itself (`generators/walls/`, height left, normal right), laid by `walls.py` at four times
the picture's size (1024x2048). Gemini's height matches its picture 0.97 and 0.96 with no offset. Judged in the studio
and at both report spots (0x23DA0039 and 0x23DA000E), retail beside pack main and the fix.

| Picture | What it is | Also drawn on | Verdict | Commit |
|---|---|---|---|---|
| 0x050028E0 | grey mossy log 0x010036D8 | this log only | fixed | adf8f1ef |
| 0x050028E1 | brown mossy log 0x010036D9 | this log only | fixed | adf8f1ef |

### Rolling Ball of Death (2026-12-21)

The giant ball of the creature spell Rolling Death (spells 2791-2794; setups 0x02000DDC acid, 0x02000DDD flame,
0x02000DDE frost, 0x02000DDF lightning, rolled in Gaerlan's Citadel, the Proving Grounds, Oswald's Dirk Quest and by the
Harbinger), coloured by its element's palette (ClothingBase 0x100003F4: palette sets 0x0F0002F4-F7). Judged in the studio,
retail beside pack main and the fix, by day and by night with the ball's own light.

| Prop | Verdict | Made by | Triangles (retail, limit) | Commit |
|---|---|---|---|---|
| The ball 0x01002BA2 (also 0x02001689-8B and the Ball of Fire 0x020017E0) | passed ("Looks good"): drawn round as orbs.py rounds an orb, bound to its two retail surfaces by index so every element's palette still tints it, in every era | `balls.py` | 320 (80, 400) | 6123136a |
| Its magma picture 0x05002021 (End of Retail and 2005) | passed ("Looks good"): the game's picture kept under a height and normal generated with Gemini from it (`generators/magma/gemini.jpg`), made to tile, roughness and occlusion following the height, and a glow map of its vein network (glow 1) so the veins glow in each palette's colour. The retail lights are kept | `magma.py` | | 6123136a |

- The picture is shared, so the Elementals (0x02001549-4C: Child of Fire, Frost, Acid and Lightning, the Proctors and
  Elemental Protectors), the Guardian of the Monolith, Ashbane, the Salvaging Forge and Smelting Vat and a Wood Stove wear
  the same material; the developer chose the shared glow map over a ball-only one, which would need a Pyreal change.

### Garbage Barrel everywhere (2026-12-21)

The open Garbage Barrel (setup 0x020000A4, wcid 34726) had a pack model only as the Town Network's `[[variant.local]]`
(landblock 0x0007), so it drew as retail's open barrel elsewhere: Aerfalle Keep (from a report at 0x01F50224),
Cragstone, Hebian-To, Zaikhal, dungeons 0x00AF and 0x2B11, and the dat statics of 0x020000A4. It now has a `[[model]]`
in the aged-furniture style beside the aged cask 0x020000A5. The Town Network's variant stays. Judged in the studio
and at the report spot, retail beside pack main and the fix.

| Prop | Verdict | Made by | Triangles (retail, limit) | Commit |
|---|---|---|---|---|
| Garbage barrel 0x020000A4 | passed: the aged cask open, as the Town Network's garbage barrel is, its staves' tops and inner faces and a floor inside | `aged_furniture.py` | 370 (40 two-sided, 400) | e9a54f79 |

### Tuskers (2026-12-23)

The developer asked for the armoured tusker's plate to be metal ("Can we make the armor shiny/metalic?"), then made a height and normal
in Gemini for every tusker picture. Not judged in game yet.

- All 53 pictures the tuskers draw (tuskers.py, `generators/tuskers/`, 41 sheets): the tusker's 0x05001A24-1A3C, 0x0500208B, 0x0500208C;
  the Tusker King's 0x0500208D-2096 and 0x050019D7 (his hammer's stone, also the Renegade Chest's); the snow tuskers' 0x05002FEB-2FED;
  and the 12 smaller copies 0x05001BA8-1BBE, which take the larger pictures' sheets.
- Maps are four times the picture, 512 at most (the snow tuskers' 1024). 25 of the pictures had no material; the others had relief.py's or
  armor.py's, which these replace (0x05001A33, 0x05001A36 and 0x05001A3C are also worn as masks). The 2005 pictures keep theirs.
- Metal: 26 pictures. The palette's entries 384-639 are steel and 640-895 leather; the king's steel is told by its grey, and his green helm is metal.
- The first sheets for the thumb claw 0x05001A30 and the plate boss 0x05001A37 did not follow their pictures; the developer made both again.
- 0x05001BBC is a fur drawing of its own, under the sheet of 0x05001A38.

### Monster materials, round 1 (2026-12-24)

The developer asked for material mapping "across the board" on the monsters: metal armour and weapons metal, clubs wood. Page "Monster Materials
Review", 14 cards, each retail | the pack at 0.6.5 | the new material. All 14 passed ("I approve all of Round 1").

- 124 pictures (monsters.py, `tables/monsters.tsv`, which says what each part of a picture is made of): drudges 0x050018E4-18EE, 0x050018F0,
  0x050018F3-18F6; banderlings 0x0500202D-2031, 0x05002033-2038, 0x0500203A-203B; Lugians 0x05001BDC-1BE2, 0x05001BE4-1BFA, 0x05001C28-1C2A;
  Tumeroks 0x05001307, 0x05002BC3-2BCA; skeletons 0x05002B9C-2BA3; liches 0x05000BFE-0C00, 0x05000C02-0C03, 0x05000C05-0C06, 0x05000C08-0C0A;
  Revenants 0x05002258-2268; Monougas 0x05000F4D-0F51, 0x05000F53-0F54, 0x0500143A-143D; Mosswarts 0x05001E07-1E09, 0x05001E0F-1E12.
- The client's own picture stays in the creature's palette; relief is the picture's own shading. 66 have metal. 45 replace relief.py's.
- Corrected on 2026-12-26, when the developer asked to check the Skeletons' helmets: the horns and spikes of 0x05002B9E, 0x05002BA0, 0x05002BA2 and
  0x05002BA3 were taken as cloth and are horn now, with a leather band at their foot. 0x05002BA1's are steel. The metal is as it was. Passed ("It passes").
- The skeletons' 0x05002B9C passed with a material here, after every skeleton change was taken out in "Prop Review, Aerfalle Keep bones": retail's
  mesh and picture, mild relief only. The bones and remains that draw it take it too. tables/recipes.tsv still lists it as none for relief.py.
- The lich, Mosswart, Tumerok, Lugian and drudge pictures are also on corpses, remains and statues, which change with them.
- 0x05001307 had only a 2005 material, in the main table; it is a `[[variant.material]]` now, beside End of Retail's.
- Taken as leather: the drudges' bracers 0x050018E6 and 0x050018F4. The lich's speckled skirt and chest are mail.
- Left to their own tools: the undead and Tumerok pieces armor.py covers. The 2005 and 1999 pictures keep what they had. Weapons are not in this round.

### Monster materials, round 2 (2026-12-24)

The weapons and shields monsters hold. Same page, 11 cards. All 11 passed ("This batch passes").

- Blades, heads, guards and grips (arms.py, relief unchanged): steel 0x0500029D, 0x05000276, 0x05000278, 0x05000285, 0x05000C56, 0x05000C89,
  0x05000CCC; gold 0x0500029A, 0x05000275; gilt over leather 0x0500029B, 0x05000291, 0x05000294; metal bands on wood 0x05000C58. 0x05000C54 is gilt again,
  which a later relief run had taken away. relief.py run on any of these drops the metal, so run arms.py after it.
- Shields and whole-weapon sheets (monsters.py): 0x05000FD4-0FD6, 0x05000FD8-0FD9, 0x05000FDC, 0x050022CA; 0x0500270C, 0x0500275A, 0x05002959,
  0x05002E94, 0x05002AF2, 0x050026D3, 0x05002EBC, 0x05002D7B, 0x05002345-2348, 0x050021DA, 0x0500217A, 0x05002531-2533, 0x050020DF, 0x0500209A.
- Players' weapons draw the same pictures, and so do the Hammer 0x010007A8 and the Shrine of the Blood Pearl 0x0200104F, passed on their own card.
- The Guruk stone axe's blade is the steel axe heads' picture 0x05000285, so it is steel too. Shown and passed.
- Not in this round: the skull on the Mhoire shield 0x05002DFA, the Sickle's red blade, and the Olthoi, T'thuun, shadow, ice and crystal weapons.

### Monster materials, round 3 (2026-12-24)

Virindi, Gear Knights, Burun and Aun Tumeroks. Same page, 11 cards. All 11 passed ("Round 3 passes").

- 71 pictures (monsters.py): Virindi robes 0x05000086, 0x05000F6D-0F72, 0x05002B9B, masks 0x05000F69, 0x05000F6B-0F6C, 0x05001B3F-1B40, 0x05002282;
  Consul and Paradox 0x05002134, 0x05002137-213A; Shadow-touched 0x05002DA2-2DA5; Gear Knights 0x05002EB3-2EB5, 0x05002EBA-2EBB, 0x05002ED0-2ED1,
  0x05002ED3, 0x05002F81, tabard 0x0500312C; Burun 0x0500230B-230D, 0x0500230F-2311, 0x05002314, 0x05002316-2317, 0x05002319-231B, 0x0500241C,
  0x0500241F, 0x05002421, 0x05002424-242A; Bosh Bosh 0x050024DE-24E5; Aun Tumeroks 0x05001D25-1D2A, 0x05001E0B-1E0C.
- The Virindi's sickles (0x01002236) draw round 2's 0x05000C56 and 0x0500029B, shown and passed on their own card, mid-attack.
- Passed as they are beside the new parts: the Consul's metal hood 0x05002136 and mask 0x05002135, the Burun heads and the Lothus mask 0x05002F8A, all armor.py's.
- The Aun Tumeroks' tattoos are painted, so the skin under them is shaped as the skin around them.
- No material: the Rynthid's red blades 0x05003308-3309, which the game draws as pure light.
- The robes and masks are also on the Statue of a Virindi and on dungeon statics, and 0x05002EB3 on Gear Knights standing in dungeons.

### Monster materials, round 4 (2026-12-24)

Thirty monsters: the Olthoi, the animals, more of the undead, Mites, Marguls, Sclavus, Dolls and Gurogs. Same page, 30 cards. All 30 passed ("Round 4 passes").

- 205 pictures (monsters.py): Olthoi Hive Piercer 0x0500218F-2190, 0x050021A8-21AD; Eviscerator 0x05001C44-1C45, 0x05001C47-1C48; Hive Warrior
  0x050021ED-21F2; Grubs 0x05002120-2123; Altered Olthoi 0x05001DF7-1DFB; Grievver 0x050019AB-19AE; Reedshark 0x05000069-006B, 0x0500006D-0074; Shreth
  0x050016EF, 0x050016F1-16F2, 0x050016F4; Phyntos Wasps 0x05002467-2469; Armoredillo 0x05000015-0018, 0x05000095-0097; Gromnie 0x05002B65-2B6C;
  Mu-miyah 0x05001308-130A; Ursuin 0x050019C7-19C8, 0x050019CB-19CC, 0x050019CE-19CF, 0x050019D1; Rats 0x05000062-0068, 0x05001972-1973; Eaters
  0x0500257C, 0x0500261F; Niffis 0x050019BF-19C3; Shallows Shark 0x05002C02; Zefirs 0x05000030-0032, 0x05000035-0036; Remoran 0x05002C03; Carenzi and
  Ravagers 0x05001D15-1D16, 0x05002283-2284; Chickens 0x05000E56-0E57, 0x05000E59, 0x05002193-2194; Mites 0x050023C7-23CE, 0x050023D0-23D2,
  0x050023D4-23D5; Doomed Spirits 0x0500245A-245D, 0x0500245F, 0x05002462-2463, 0x05002465-2466; Falatacot undead 0x050021BD-21C7, 0x050021CA-21CB;
  Tormented undead 0x0500244E-2459; Marguls 0x05002285-2295; Scarecrows and the Harvest Reaper 0x050019F1, 0x05001A6F-1A76, 0x05002DB1; Sclavus
  soldiers 0x05001403, 0x05002DFC, 0x05002DFE-2E01, 0x05002E09, 0x05002E0B-2E10; Dolls 0x05001C5D-1C5E, 0x0500227C-2281; Gurogs and Sodden Cadavers
  0x05002C20, 0x05002FA9-2FAB.
- Two new kinds in monsters.py, straw and feather. The Olthoi's black shell is duller than other shell, which turned grey in the sun.
- Passed as cards ask: the Falatacot's bands on the arms and waist are metal, the Shreth's spines are wood.
- Left out by the developer: the Shadows, which wear the players' bare skin (0x05000099-009A, 0x0500025C, 0x050003D3-03DE), so a material would change every player.
- Kept as they were: armor.py's Eviscerator head 0x05001C46 and the Sclavus helms 0x05002DFD and 0x05002E0A.
- The Niffis shell 0x050019C1 is also on about 2,100 shells outdoors, and many of these pictures are on player masks and dungeon statics.

### Monster materials, round 5 (2026-12-24)

Thirty more: the A'nekshay and A'nekshen, the Harbingers, named villains, Asheron, tentacles, the last Olthoi, coral and crystal golems and more clothes. Same page, 30 cards. All 30 passed ("Round 5 passes").

- 238 pictures (monsters.py): A'nekshay 0x05003096, 0x0500309C-309F, 0x050030A1, 0x050030A9-30AA, 0x050030AC-30B3; A'nekshen 0x0500331F-3325,
  0x05003327, 0x05003329-332F, 0x05003333-3334; Corrupted A'nekshen 0x0500334B, 0x0500334D-3353; Corrupted Maiden 0x05002CE4-2CEC; Spirit robes
  0x0500312E-3137; Harbinger 0x05001FDB-1FDF, 0x05001FE1-1FE8; Dark Harbinger 0x05002D97-2D9F; Elemental tentacles, pools and shadow portals
  0x0500200D-2013, 0x050021F3-21F6, 0x050025DE-25E3; Fiun 0x050025B1-25B2; Merwart 0x05000054-0055, 0x05000057; Moar 0x05002C0F; Bragara
  0x05002D7D-2D82; Olthoi Queen 0x05001D4B; Olthoi Egg (also on 1,640 dungeon eggs) 0x05001DC2; Phyntos Hive (also on some trees and buildings)
  0x05001C42-1C43, 0x05002496-2497; Iorik 0x0500216F; T'thuun 0x05002DF8; Nuvillus 0x0500226A-2271, 0x05002273-227B, 0x050022FB-22FC; Hard-Headed
  Skeleton's bone 0x05002BAB; Aerfalle 0x05002489-2495; Bael'Zharon 0x05001AB1, 0x05001AB3, 0x05001AB6, 0x05001AB8, 0x05001ABB, 0x05001ABD,
  0x05001ABF-1AC5; Aerbax 0x05002DAE; Coral and crystal golems 0x0500196E, 0x050022FD-22FE, 0x05002BB6-2BB7; Lugian Prisoner 0x050025D1-25DC; Jester
  0x05002DE9-2DEC; Asheron 0x05002D4C-2D5E; Grael 0x05002C91, 0x05002C93, 0x05002C95; Dark garb 0x05002D60-2D73; Gatekeeper 0x050025CE-25D0; Boots,
  sandals and shoes 0x05002CD2-2CD3, 0x050032D4-32D5, 0x050032E3-32E4.
- One new kind in monsters.py, leaf. The Hard-Headed Skeleton's bone passed by name.
- Drawn as pure light, so without a material: Spectral warriors, the A'nekshay and A'nekshen runes, the Void and Rynthid glows. Left out because player
  characters wear them: the Mhoire undead skin and the Clay Olthoi.

### Monster materials, round 6 (2026-12-24)

Thirty more: statues, idols and holiday monsters, Martine, Gaerlan and Borelean, and most weapons and shields that monsters still held without a material. Same page, 30 cards. All 30 passed ("All approved").

- 135 pictures (monsters.py): Auroch 0x0500024D, 0x05000252, 0x05000254; Black Ferah 0x050016FD, 0x0500182E-1830, 0x05001832; Loz 0x050016FE-1701,
  0x05001706-170B, 0x0500174D-174E, 0x05001752, 0x05001844-1845; Judge of the Appeasement and bronze statues 0x05000CBF, 0x05001F33, 0x05002362;
  Mosswart Enchantment Idol 0x050024AB-24AE; Crude Statue 0x050025C6-25CC; Ruschk Totem 0x05002B56-2B57; Moarself and Santa Sclavus 0x05002D2E,
  0x05003155; Martine 0x05001F5C, 0x05001F5E-1F60, 0x05001F62-1F65, 0x05001FF8; Gaerlan 0x05001AF0, 0x05001F7C, 0x05001FB8, 0x05001FD7-1FDA; Jaleh
  al-Thani 0x050020FD-210A; Tressar and the Mhoire undead 0x050030A7-30A8; Count Dardante and Ka'hiri 0x05002CCD, 0x05002D42; Pancake Golem, oven and
  Thunder Poult 0x05000D32, 0x05002D75, 0x05003316; Borelean Strathelar 0x05002B15, 0x05002C1A, 0x05002EF8; Muck Ball 0x0500136B; Tumerok banner
  spears 0x05001C51, 0x05001DDC, 0x05001DDE, 0x05001DE0, 0x05002868-2869; Hea weapons 0x05001CF1; Aun weapons 0x05001DBF-1DC0, 0x05001DCB-1DCC;
  Serpent's Fang 0x05001E19-1E1B; Overlord's Sword and Fetid Dirk 0x050020AB-20AD; Crystal on weapons 0x05001EA7, 0x050020BA, 0x050020C5, 0x05002389,
  0x0500252A, 0x0500252C-252E, 0x05002530; Ice Shard 0x05002611; Shadow Blade and Shield of Isin Dule 0x05002C87, 0x05002C8C; Blade of the Realm and
  batons 0x05002BE9, 0x05002BF5; T'thuun weapons 0x05002E73-2E75; Lugian and samurai weapons 0x05002B02, 0x05002BD6-2BD7, 0x05002BF6, 0x05002BF9;
  Other monsters' weapons 0x05000B2F, 0x05002BF3, 0x05002BF8, 0x05002D7A, 0x05002DAD, 0x05002DF5; Crystal shields 0x05002D5F, 0x05002D77, 0x05002EBD,
  0x05002EF9, 0x05002F9E; Deru and A'nekshen weapons 0x05002B37, 0x050032EC, 0x05003347.
- The Judge's stone face is also on 2,285 dungeon markers and altars, and the Ice Shard's ice on 1,891 ice shapes outdoors and 30 buildings.
- The Royal Guard shield is hard paint: as bare metal it took blue patches from the sky. The T'thuun Claw has no relief, which smeared its stretched blade tips.
- Left out: K'nath 0x050018B1, 0x05000AEF, 0x0500303E and Gumdrops 0x05003156-3159, which the pack's own models draw; the Statue of Judgment's stone
  0x05001E62, kept flat with the red crystal obelisk; the Nanjou-tachi's blade edge 0x050032ED, drawn as pure light; and the Tumerok and Lugian
  townspeople's skin, which player characters wear.

### Monster materials, round 7 (2026-12-24)

Townspeople and other human characters: the hats, robes and armor they wear, and the weapons and shields they hold. Same page, 30 cards. All 30 passed ("Round 7 passes").

- 62 pictures (monsters.py): Kasa 0x0500188D-188E; Towel 0x05001C4E-1C4F; Thorsten Cragstone 0x05002DBD-2DBE; Siabot the Deranged 0x05002E17; Olthoi Fighter
  clothes 0x05002126, 0x05002129-212B, 0x0500212D-212E; Eye Patch and K'nath Head 0x050021FC, 0x050021FE; Circle of Raven Might 0x05002BF1; Mitts of the Hunter
  0x05002BF2; Cloaked Covenant Breastplate 0x05002EFA; Suikan Over-robe 0x0500310B, 0x0500310E-310F, 0x05003115-3117; Reinforced Jika-Tabi 0x050032D2; Geraine and
  Elysa Strathelar 0x05002F83, 0x050010DE; Silifi of Crimson Stars 0x0500192B; Composite Crossbow with Handle 0x05001954; Mace of the Fallen 0x05001B27, 0x050022E8;
  Shauraloi and Raudaloi 0x05001FFA, 0x05001FFE, 0x05002000; Spear of the Given Heart 0x05001FFC; Hammer of Discipline 0x050020C3; Crescent Moons 0x050020E0-20E1;
  Weeping weapons 0x050020F6, 0x050021F7; Greater Olthoi Shield 0x05002221-2223; Half Moon Spear 0x050025BA; Insensate Axe 0x050025C1-25C2; Eldrytch Web Blade
  0x05002BEA; Shields of Yanshi, Sanamar and Silyun 0x05002C2C-2C2D, 0x05002C52-2C53; Red Rune Silveran Spear 0x05002C86; society shields 0x05002E66-2E68;
  Piercing Wand of T'thuun 0x05002E6F; Sword of the Unknown Warrior 0x05002E7E; Royal Bouquet 0x05002EEB, 0x05002EFB; Prismatic Diamond Shield 0x05003151;
  wand and Shendolain Crystal Bow crystals 0x05000E0F, 0x050010D7.
- The two crystals are also on 565 other things, mostly in dungeons.
- Yanshi's rim is hard paint and the Half Moon Spear's head is not metal: as metal they took blue and grey from the sky.
- Left out: the townspeople's faces and hair, which players choose from at character creation, and the flat 0x050001B7 the Shadows share.

### Monster materials, round 8 (2026-12-24)

The 2005 versions of the creatures' bodies and armor. Same page, 30 cards. All 30 passed ("Round 8 passes").

- 191 pictures of the 2005 files (monsters.py --into 2005, tables/monsters-2005.tsv): Drudges 0x050018E4, 0x050018E6-18E9, 0x050018EB, 0x050018ED,
  0x050018EF-18F1, 0x050018F3-18F6; Banderlings 0x0500202D-2031, 0x05002034-2038, 0x05002065; Mosswarts 0x05001E07-1E09, 0x05001E0F-1E10, 0x05001E12; Tumeroks
  0x0500000D, 0x0500000F-0010, 0x05000012-0014; Monougas 0x05000F4D-0F4E, 0x05000F50-0F54, 0x0500143A-143D; Reedsharks 0x05000069-006B, 0x0500006D-0072,
  0x05000074; Ursuins 0x050019C7, 0x050019C9, 0x050019CB-19CC, 0x050019CF-19D1; Gromnies 0x0500003F-0044, 0x0500040E-040F, 0x05000458; Armoredillos
  0x05000015-0016, 0x05000018, 0x05000095-0097; Rats 0x05000066; Shreths 0x050016F1; Chickens 0x05000E56-0E57, 0x05000E59, 0x05002193; Carenzis 0x05001D16,
  0x05002284; Lugians 0x05000E21, 0x05001BEF, 0x05001BF1-1BF5, 0x05001BF8, 0x05001C29-1C2A; Virindi 0x05000086, 0x05000F69, 0x05000F6B-0F6E, 0x05000F70,
  0x05000F72, 0x05001B3F-1B40, 0x05002134, 0x05002137-213A; Skeletons in armor 0x0500226A, 0x0500226D-226E, 0x05002271, 0x05002273, 0x05002278,
  0x0500227A-227B; Liches and Gelidites 0x05000BFF, 0x05000C08, 0x050022DD-22E0, 0x050022E2-22E5; Revenants 0x05002258, 0x0500225E, 0x05002260, 0x05002267;
  Falatacot spirits 0x050021BE-21C0, 0x050021C4-21C9; Phantoms 0x0500245A-245C, 0x0500245F-2461, 0x05002463-2464, 0x05002466; Tuskers 0x05001A24-1A25,
  0x05001A2A-1A2C, 0x05001A2E-1A2F, 0x05001A33, 0x05001A38, 0x05001A3B; Siraluuns 0x05001CDC-1CDD, 0x05001CE4-1CE6; Sclavuses 0x05001404, 0x05001406,
  0x0500140B-140C; Young Olthoi 0x05001680; Hollow Minions 0x050019E5, 0x050019ED-19EE; The Harbinger 0x05001FDF, 0x05001FE1, 0x05001FE3, 0x05001FE5-1FE8,
  0x050021F5; Dolls and scarecrows 0x050019F1, 0x05002281; Bael'Zharon 0x05001AB6, 0x05001ABB, 0x05001AC1-1AC3.
- 48 End of Retail pictures (tables/monsters.tsv), 43 that 2005 draws too and End of Retail's own five beside 2005's: Banderlings 0x0500202C; Tumeroks 0x0500000C, 0x0500000E,
  0x05000011, 0x05000136; Skeletons in armor 0x05002269, 0x05002272; Mattekars 0x050013F6-13F9, 0x050013FB-13FC, 0x050029FA; Sclavuses 0x05001404, 0x05001406,
  0x05001409; Olthoi 0x05001C8E-1C92, 0x05001D23, 0x05001D48-1D4A, 0x05001D4C-1D4E; Young Olthoi 0x0500005C-0060, 0x05000155, 0x0500167E-1680; Hollow Minions
  0x050019E2-19E7, 0x050019E9, 0x050019EC-19ED; Dolls and scarecrows 0x05001BD7.
- 2005's Mattekars (0x02000486) are drawn from End of Retail's files, so End of Retail's pictures have the materials (tables/drawn-as-eor.tsv).
- Left out: 97 pictures close enough to End of Retail's to take its materials already, the golems (golems.py, relief.py), and the skin and faces player
  characters wear.
- Judged in the studio from the 2005 files. Not tried in the running game.

### Monster materials, round 9 (2026-12-24)

The 2005 files' named people, and the armor and clothes 2005's characters wear, players included. Same page, 30 cards with the scarecrows' heads. Passed ("Looks good").

- 191 pictures of the 2005 files (armor.py --into 2005 from tables/armor-2005.tsv, and monsters.py --into 2005): Gaerlan 0x05001AF2, 0x05001FB8; Slithis
  0x05001A8B-1A90, 0x0500216F; Iorik 0x05002173; Asheron 0x05001AEC; Hevk Loz 0x050016FE-16FF, 0x05001706-1708, 0x0500170A-170B, 0x0500174D, 0x05001844-1845;
  Black Ferah 0x0500182E-1830; Hats and masks 0x050002C3, 0x0500188D, 0x05001E18, 0x050020A1, 0x05002149, 0x050021FC, 0x0500223C; Towel and slippers
  0x05001C4E-1C4F, 0x05001E5E; Martine 0x05001F5F, 0x05001F62, 0x05001F65, 0x05001FF8; Jaleh al-Thani 0x050020FD, 0x05002102-2104, 0x05002108-210A; Olthoi
  Fighter 0x05002126-212B, 0x0500212D-2130; Bronze statues 0x05000CBF; Celdon 0x0500009D, 0x050000A7, 0x0500019B; Koujia 0x050001BB, 0x050001C1-01C2,
  0x050001C7; Yoroi 0x05000E69; Amuli 0x05001892-1894, 0x05001897; Canescent Mattekar Robe 0x05001E4C, 0x05001E4F; Covenant 0x05001FA0, 0x05001FA2-1FA5,
  0x05001FA8; Scale mail 0x05000263, 0x05000267, 0x050002D2, 0x050002D7, 0x050002E1, 0x050003D0, 0x05002040; Antius' Celdon 0x05002195-2198, 0x0500219A-219E,
  0x050021A0, 0x050021A2-21A4; Kireth Gown 0x05001A08-1A0C, 0x05001A0F-1A10; Lorica 0x050023A6, 0x050023A8-23AA, 0x050023AF-23B3; Nariyid 0x050023B5-23B6,
  0x050023B8, 0x050023BB; Auroric Exarch 0x050020CE, 0x050020D0-20D1, 0x050020D3-20DA; Shirts, trousers and aprons 0x050000A1, 0x0500025D-025F,
  0x050002BD-02BE, 0x050003CF, 0x05000CEA, 0x05000F5A, 0x05000F5C, 0x0500140D, 0x0500187A-187B, 0x05001880, 0x0500188F; Chain mail 0x050000AA, 0x050002B6,
  0x050002C1, 0x050002C8, 0x050002D1, 0x050003CC, 0x05000EC3, 0x0500203F; Studded leather 0x05000262, 0x05000266, 0x050002B5, 0x050002DA, 0x050002E2,
  0x050002E4, 0x050003D1, 0x05000EF8, 0x0500181E, 0x0500203E; Plate mail 0x05000264-0265, 0x050002B8, 0x050002CD, 0x0500203D, 0x05002041; Robes
  0x05001882-1883, 0x05001FC0-1FC1, 0x05001FC3-1FC6, 0x05001FC8; Olthoi and other helms 0x05001A47, 0x05001A4D, 0x05001B11; Jumpsuit 0x05001E4D-1E4E,
  0x05001E51-1E52; Raiments 0x05002153-2155, 0x05002157-215A, 0x050023C2, 0x050023C6.
- 23 End of Retail pictures that 2005 draws too (tables/monsters.tsv): Gaerlan 0x05001AE3-1AE7, 0x05001AE9-1AEA, 0x05001AF1-1AF2; Slithis 0x05001A8A-1A90;
  Iorik 0x05002170-2175; Yalaini 0x05000127.
- Plate mail's chest pictures 0x05000264-0265 and 0x050002B8 are also worn by leather coats, shirts and breastplates in both eras, so those shine like steel.
  Shown on the page, no note on it.
- The bronze statues wear ordinary armor tinted green, so only the armor's metal shines. Shown on the page, no note on it.
- The Auroric shoulder spikes 0x050020D9 have no relief: it slid their straps off the stretched picture.
- Judged in the studio from the 2005 files. Not tried in the running game.

### Monster materials, round 10 (2026-12-24)

The 2005 Mattekars, and the weapons and shields 2005 creatures hold. Same page, 30 cards. Passed ("Round 10 approved").

- 44 pictures of the 2005 files (tables/monsters-2005.tsv): Aun weapons 0x05001BFC, 0x05001DB4-1DB5, 0x05001DB8-1DBD; Common weapons 0x05000275, 0x05000290,
  0x05000294, 0x0500029A, 0x050002A7, 0x05000A74, 0x05000A8A, 0x05000B30, 0x05000C51, 0x05000C58, 0x05000C89, 0x05000E10; Renegade bows 0x05001A7E-1A7F;
  Covenant Shield 0x05001F90; Olthoi axes 0x05001C08; Burun weapons 0x05001951, 0x05001D72, 0x05001E0D, 0x050021CE; Elari bow 0x05001DD3-1DD4; Kite Shield
  0x05000FD4; Tower Shield 0x05000FD5; Weeping weapons 0x050020F5-20F6, 0x050021F7, 0x050021F9; Fetid Dirk 0x050020AD; Iasparailaun 0x05001FD7, 0x05001FDA;
  Mattekars 0x050013F8-13F9, 0x050013FB-13FC.
- 51 End of Retail pictures that 2005 draws too (tables/monsters.tsv): Buadren 0x05001DE4; Aun weapons 0x05001DA4-1DA6, 0x05001DAC-1DB3, 0x05001DB6-1DB7,
  0x05001DBE, 0x05001DC3; Common weapons 0x05001953; Tumerok spears 0x05001C50, 0x05001C52, 0x05001DD5-1DDA, 0x05001DDD, 0x05001DDF, 0x05001DE1-1DE2; Pickaxe
  0x05000DB5; Skull Wand 0x05001B9C, 0x05001E25-1E28, 0x05001E2D; Mug 0x05000D8D; Oswald's Dirk 0x0500211E-211F; Weeping weapons 0x050021F8; Fishing Pole
  0x050017F8, 0x050018DF; Burun weapons 0x05000E93, 0x05001F8B; Elari bow 0x050018AD, 0x05001DCE; Superior Shield 0x05002178-2179; Quadruple-bladed Axe
  0x0500215E-2160.
- 2005's Mattekars (0x02000486) are drawn from their own files since Pyreal's faa4e0998, so tables/drawn-as-eor.tsv leaves out none of their pictures now.
- Not on a card: the Mug's 0x05000D8D (the pack draws its own mug model) and the Coconut's 0x05000B30 (the 2005 files draw the pack's orb model white there).
- Judged in the studio from the 2005 files. Not tried in the running game.

### Monster materials, round 11 (2026-12-25)

The End of Retail creatures and held weapons that still had relief alone. Same page, 37 cards. Passed ("Round 11 passes").

- 108 pictures (tables/monsters.tsv): Banderlings 0x05002065; Drudge Balloon 0x05002394, 0x050025C0; Straw creatures 0x05000EE8, 0x050029FF; Jester
  0x05002DEF-2DF0; Magma Golem 0x050018B4-18B6; Mukkir 0x05002C1F; Sleech 0x05002C10; Sclavus soldiers 0x05002E02, 0x05002E04-2E08; Siraluun 0x05001CDC-1CDD,
  0x05001CE4-1CE6; Skeletal Swashbuckler 0x05000B3C; Thrungus 0x0500257E; Undead Ruschk 0x05002768; Common weapons 0x05000290, 0x05000A74, 0x05000A8A,
  0x05000B30, 0x05000E10; Burun weapons 0x05001951, 0x05001E0D, 0x050021CE; Elari bow 0x05001DD3-1DD4; Weeping weapons 0x050020F5, 0x050021F9; Covenant Shield
  0x05001F90; Aun weapons 0x05001DB4-1DB5, 0x05001DB8-1DBD; T'thuun weapons 0x05002E6B, 0x05002E6D-2E6E, 0x05002E70, 0x05002E72; Ensorcelled weapons
  0x05002340-2344, 0x05002349-234D, 0x0500238A-238F, 0x05002AA6; Sword of Frozen Fury 0x050020DB-20DC; Lightning Mazule 0x0500295A; Dericost Blade 0x05002BF7;
  Gear Knight weapons 0x05002EBF, 0x05002F99, 0x05002F9B-2F9C; Magari Yari 0x0500275B; Noble weapons 0x050020C8, 0x050024D6, 0x050024D8-24D9; Elemental staves
  0x05001F8F; Kul'dir 0x05002AD5; Niffis Shell 0x05000FD7, 0x05003150; Royal Bouquet 0x05002EDF, 0x05002EE1; Celestial Hand Blade 0x05002D2D; Mana Phials
  0x05000F7F; Raven Hand weapons 0x050026D2, 0x05002BF0; Strathelar shields 0x05002C31-2C32; Assassin's Edge 0x05002B54; Half Moon Spear 0x050002A4; Walking
  Cane 0x0500218E; Black Spear 0x05002C7D; Ice weapons 0x050026EF, 0x05002AF3-2AF4; House Mhoire Shield 0x05002DFA; The Boar of Cinghalle 0x05002CF5-2CF8; Beret
  0x05002A89-2A8A.
- 0x050002A4, 18B4-18B6, 1F8F, 20DC and 218E have the same parts for the 2005 files (tables/monsters-2005.tsv).
- 0x05000EE8 is the straw creatures' straw and also the hay on about 5,000 objects.
- Judged in the studio. The 2005 Elemental staves and Walking Cane were not rendered. Not tried in the running game.

### Monster materials, round 12 (2026-12-25)

The statues and creature-like objects no earlier review had judged, the last group of the survey. Same page, 37 cards. Passed ("Round 12 passes").

- 84 pictures (tables/monsters.tsv): Viridian statues 0x050024FB, 0x050024FE, 0x05002502; Dark Monolith 0x050023D9-23DA; Bones of the effigies and urns
  0x05000E29-0E2A, 0x05000E2F-0E30, 0x05000E33-0E34, 0x05000E37, 0x05002411; Idols 0x05001AA6, 0x05001AA8-1AAA, 0x05001AAD; Arena statues 0x05002686; Judgment
  Statue 0x05001829; Pedestals 0x05001800, 0x0500182B; Busts 0x0500251A, 0x0500251C-251D; Bronze Banderling 0x05000019-001A, 0x0500001C, 0x0500001E; Totems
  0x05002C22; Puzzle Box 0x05002110-2113; Pancake Golem 0x05002D74; Candy Stick 0x05001E64-1E65; Exploration Marker 0x05001B3D-1B3E; Enchanted Mnemosyne
  0x05001BD8; Verdigris 0x05001F55; Menhir 0x05001231; Blue Coral Reef 0x05002BEB; Aetherium core 0x05002EBE; Aetherium deposit 0x05001E39, 0x05001E3B-1E3C;
  Surveying Device 0x050027F5; Nightmare Gate 0x050019AA; Ornate Pillar 0x05001FD6; Bells 0x05001DA7, 0x05001DA9-1DAA; Bier 0x05000E19; Book stands 0x05001418;
  Book of Eibhil 0x05002BD0; Kegs 0x050029EC, 0x050029EE, 0x05002AE2-2AE3; Society banners 0x05002DDC-2DDE; Gravestone 0x05002D45; Presents 0x05002086; Holiday
  Presents 0x0500020C, 0x05001B2C, 0x05002088; Keh Fire 0x05002B8D; Desert flowers 0x05003048; Bucket and Bookshelf 0x050026DF; Hatches 0x05001426,
  0x05001E6F-1E70; Locks 0x0500329F; Cluttered Table 0x05001E41, 0x0500214B; Target 0x050026CD; Loom and Spinning Wheel 0x05001F54, 0x05001F56-1F59; Doors
  0x05002640.
- 17 of them have the same parts for the 2005 files (tables/monsters-2005.tsv): 0x05000E30, 0x05000E33, 0x05001231, 0x05001426, 0x05001829, 0x05001AA9,
  0x05001B3D-1B3E, 0x05001BD8, 0x05001E3C, 0x05001E41, 0x05001E65, 0x05001F55, 0x05001F57, 0x05002112-2113, 0x0500214B.
- The skeleton bones (0x05000E29-0E2A, 0E2F-0E30, 0E33-0E34, 0E37, 2411) passed with the round, after the card named that skeleton remains had once been kept
  as retail. The 2005 Skeletons draw 0x05000E30 and 0x05000E33. The remains' other pictures stay as they were.
- 0x050026DF, the stone of the bucket, is on about 840 placed objects and is milder on all of them.
- Not on a card, as no render showed them: 0x05000E19, 0x05002B8D and 0x0500020C.
- Judged in the studio. Eight objects were rendered from the 2005 files, not every one of the 2005 pictures. Not tried in the running game.

### Snowmen (2026-12-24)

The developer asked to rework the snowmen's model, then chose no new pictures ("lets just make sure we capture materials
appropriately, and increase the poly count"). Every model draws the game's own surfaces, named by their place in the part's list,
so 2005's pictures and dyed masks keep working. Judged in the studio, retail beside pack main and the fix. Not tried in the running game.

| Prop | Verdict | Made by | Triangles (retail, limit) | Commit |
|---|---|---|---|---|
| The snowmen's 18 parts (0x010019D7-19DD, 0x0100282C, 0x0100286A, 0x01001A53, 0x01002D08, 0x01003D1D-3D20, 0x01003D5B, 0x01003D5E, 0x010040C6): the ordinary, scowling, two-headed, three-eyed, blind, noseless, headless, chef, fez and Abominable snowmen and the masks | passed ("They pass") | `snowmen.py` | 1,045 for the ordinary snowman (218, 1,090) | 00481960 |
| The snowmen landblocks place, drawn whole (`[[variant.local]]`): 0x020006FD at 0x80E1, 0xC720 and 0xCA30, 0x020006FE at 0x87E0, 0x02000E8E at 0x5768, 0x02000BC5 at 0x5768 and 0x586F, 0x02000BC7 at 0x5768, the melted 0x02000FF7 at 0x5861 and 0x9F29 | passed with them | `snowmen.py` | at most 1,045 (1,090) | 00481960 |

- Materials, all relief.py now: snow 0x05001876 was armor.py's fur and is packed snow; brim and coal 0x05002B73 was a woven mask cloth and
  is felt; carrot 0x05001873 was leather and is smooth; the Abominable's branch 0x05002C2F had none. Hat and pipe 0x05002B72 is felt,
  which replaces the relief passed in prop round 14. The hood that shares the snow picture (clothing 0x1000067D) looks the same.
- Each flat arm is 34 triangles (retail 2), held to the whole snowman's limit.
- Left the game's: the nine placed 0x020006FD in 0x5768, since a whole model there would also replace the eight Snowman Sentries and
  stop their motions (Pyreal would have to draw part models on placed objects), and 2005's top hat, which has another shape.
- Not snowmen, left out: the snowglobe 0x02000E75, the snowballs 0x020006FF and 0x02000701, the Snow Drift 0x0200176D and the painting 0x020019D5.

### Rock golems (2026-12-24)

One of five simple monsters the developer picked to remodel. Broken, weathered boulders in the game's outline, drawn with the game's own
surfaces. Judged in the studio, retail beside the rework: Granite, Iron, Platinum and Coral, whole and close, walking and dead. Not tried in
the running game.

| Prop | Verdict | Made by | Triangles (retail, limit) | Commit |
|---|---|---|---|---|
| The rock golems' ten parts (0x01001ADB, 1ADE, 1AE1, 1AE5, 1AE8, 1AEF, 1AF2, 1AF5, 1AF7, 1AFB), in setups 0x020007CA, 0x02001AA6 (Burning Sands) and 0x020016CA (Syrup Elemental) | passed ("They pass") | `rock_golems.py` | 2,750 for a golem (555, 2,775) | 0c4b307f |
| The magma golems' ten parts (0x01001AB7, 1ABA, 1ABD, 1AC1, 1AC4, 1ACB, 1ACE, 1AD1, 1AD3, 1AD7), in setup 0x020007CB (Magma, Fire, Repair, Smithing) | passed ("Both pass") | `rock_golems.py`, the same ten shapes | 2,750 for a golem (555, 2,775) | bfc3b913 |

- No material changed. The flat faces catch the metal golems' shine (golems.py) in larger patches, and the mud golems read as chipped wet clay.
- The pictures lie as the game lays them, from the front, but turned onto the sides, tops and undersides, where the game's smear.
- The 2005 shapes are the same and take these. The 1999 golem is one model of its own and is not touched.
- The magma golems' pictures (0x050018B4, 18B5, 18B6) take the lava grit tile, by which Pyreal makes their cracks glow, as it does on the game's own
  parts. 2005's pictures under those ids are not molten and keep the clay tile (tables/recipes-2005.tsv).
- Pyreal draws the Syrup Elemental as a body of syrup and hides its boulders, so these shapes show on it only with that off, or in another client.
- Not done: the Wood, Ice, Obsidian and Diamond golems, whose parts are mostly hollowed and unwrapped, so need shapes and picture layouts of
  their own.

### Penguins (2026-12-24)

The parts were rebuilt from code and draw the game's own pictures, so the palettes and the Uber Penguin's armored picture keep working.
Judged in the studio, retail beside the fix. Not tried in the running game.

| Prop | Verdict | Made by | Triangles (retail, limit) | Commit |
|---|---|---|---|---|
| The penguins' seven parts (0x010035EF, 0x010035F0-35F3, 0x01003602, 0x01003603): every penguin creature, setup 0x02001252 | passed ("They pass") | `penguins.py` | 956 (192, 960) | 732afbfa |
| Mr. P. Holiday Pack Doll 0x0200165C: its own head 0x01003F57 | passed with them | `penguins.py` | 1,148 for the doll (244, 1,220) | 732afbfa |
| Penguin Mask 0x020014D7 (0x01003D2C) and Uber Penguin Mask 0x020014D8 (0x01003D2D) | passed with them | `penguins.py` | 120 each (26, 130) | 732afbfa |
| Wing 0x02001261 (0x0100368A) and beak 0x0200127C (0x010036AA) | passed with them | `penguins.py` | 68 (16, 80) and 40 (8, 40) | 732afbfa |

- No material changed: 0x0500257D and 0x05002AC6 keep armor.py's.
- Left the game's: the egg 0x02001265, already round and shared with the nest 0x0200129C, and the flat framed paintings 0x020019BD and 0x02001B0D.
- Pack Pumpkin P. 0x0200162E wears these body parts; its head 0x01003F2A belongs to the pumpkins.
- 2005 and 1999 have no penguins.

### Tentacles, tendrils and eye stalks (2026-12-24)

Rebuilt round, part by part, so the game's motions still bend them, with a dome round each pivot. Every model draws the game's own
surfaces, so the kinds' palettes and picture swaps keep working; no new pictures or materials. Judged in the studio, retail beside
the fix, whole, close and bent in an attack. Not tried in the running game.

| Prop | Verdict | Made by | Triangles (retail, limit) | Commit |
|---|---|---|---|---|
| The Slithis kind's 7 parts (0x010015A3-15A9, setup 0x020004D6): Slithis, Slithayr, Sulthis and Sishalti, the Irkith and Ithik Stalks, the Acidic, Electric, Fiery and Icy Tentacles, the Pumpkin Vine and the Living Tome's arms | passed ("They pass") | `tentacles.py` | 2,056 (412, 2,060) | 483f045c |
| T'thuun's 7 parts (0x01004244-424A, setups 0x02001855 and 0x02001856), the painted amber eyes standing out | passed with them | `tentacles.py` | 2,024 (412, 2,060) | 483f045c |
| The Iorik's 7 parts of bone (0x01002F0A-2F10, setup 0x02000F89), also the loose bones 0x02001621-1623 and the Bone Door 0x02000FDB; 0x02001621 whole where landblocks place it | passed with them | `tentacles.py` | 1,780 (370, 1,850) | 483f045c |
| The Sath'tik's 7 parts (0x01003183-3189, setup 0x02001059), also the Acidic Tendril and the Odd Looking Vine; the still ones 0x02001061, and 0x02001059 at 0x016A, 0x01F2 and 0x02D9, drawn whole | passed with them | `tentacles.py` | 1,780 (370, 1,850) | 483f045c |

- No eye stalk has an eyeball in the game: they are the tentacles' parts drawn larger, so none was added.
- Left the game's: the three placed 0x02001059 in 0x444F, where a whole model would also replace the Odd Looking Vine and stop its
  motions, the placed Living Tomes 0x02000FAB, and 1999's tentacle, which has another shape.

### Olthoi grubs, larvae and eggs (2026-12-24)

Rebuilt from code as one `[[model]]` per part, drawing the game's own surfaces, so every color keeps its palette and no picture is new.
Judged in the studio on one board, retail beside the rework, whole, close, walking, attacking and dying, with the unmerged
monster-materials branch's materials. Not tried in the running game.

| Prop | Verdict | Made by | Triangles (retail, limit) | Commit |
|---|---|---|---|---|
| Plated grub, 6 parts (0x01002E53-2E58): 0x02000F3D (Olthoi Grub, Larvae, Soldier, Noble, Nymph, Eviscerator), the Paradox-touched 0x020016FB, and the Grub Bite 0x02000F3C, which is its tail | passed ("They pass") | `olthoi_grubs.py` | 918 (185, 925) | 981ab8b5, e14472cf |
| Older grub, 8 parts (0x01001575, 1577, 1579, 157B, 157D, 157F, 1581, 1583): 0x020004D4 and the Phyntos Larva 0x02001941 | passed with it | `olthoi_grubs.py` | 1,104 (232, 1,160) | 981ab8b5 |
| Olthoi Egg 0x0100263F: 0x02000AE1 and the Paradox-touched 0x02001706, also keyed by setup for the eggs landblocks place | passed with it | `olthoi_grubs.py` | 760 (157, 785) | 981ab8b5 |

- Shell plates have thick edges and flesh swells into each joint; at the widest bends the plates part as far as retail's.
- After the verdict, e14472cf rounded the flat top of the tail tip and drew in flesh that showed through the last plate; checked in the studio, sent to the developer.
- 2005 has all three shapes and takes the models; 1999 has the older grub alone, which takes them too.
- Not these parts, left out: the legged nymphs 0x02000AAB, 0x02000AAD, 0x020016FA, 0x020016FC, 0x020016FD, 0x02001707, the Burun Egg 0x02001145 and the Glowing Pustule 0x02000F43.

### Pumpkins (2026-12-24)

The developer asked for the Pumpkin Lord, the Pumpkin Kin "and Pumpkin models in general". Judged in the studio, retail beside the fix,
over three rounds. Not tried in the running game.

| Prop | Verdict | Made by | Triangles (retail, limit) | Commit |
|---|---|---|---|---|
| Pumpkin Lord and King 0x020014C9: parts 0x01003D32-3D3A, 0x01003D4B, 0x01003D4C, the head's face cut through | round 1 "The bump map is a bit too intense, the orange a bit light, and the sheen a bit lacking"; round 2 "still too splotchy", then "generate a better texture more accurate to real pumpkins"; round 3 "Approved" | `pumpkins.py` | 3,691 (802, 4,010) | 99bcf7f8 |
| The shared pumpkin 0x01001E41, 0x010027B6, 0x01002E86, 0x01003D29, 0x01003D1C, 0x01003D21: Pumpkin Kin 0x020014E0, Majestic 0x020014E1, Great, Golden, Gigantic, Mangled and Backpack 0x02000949, Pumpkin Head 0x02000B71, Flaming Pumpkinhead 0x0200097A, the jack o' lanterns, the pumpkin the Harvest Reaper holds | approved with it | `pumpkins.py` | 329 (66, 330) | 99bcf7f8 |
| The scarecrows' head 0x01001E1E, the shared pumpkin moved to their neck, in both eras | "Scarecrows need to use the new pumpkin models", then "Looks good" | `pumpkins.py` | 329 (66, 330) | a91ac835 |
| Pack Pumpkin P.'s head 0x01003F2A (0x0200162E), Pumpkin Shield 0x01004087 (0x0200174B), marshmallow 0x01003D52 | approved with it (the board showed only the shield) | `pumpkins.py` | 343 (72, 360), 531 (281, 1,405), 82 (20, 100) | 99bcf7f8 |
| The pumpkins landblocks place, drawn whole (`[[variant.local]]`): 0x02000949 at 0x2B11 and 0xB381, 0x0200094C at 0x5651, 0x6143, 0xA1A4 and 0xB687, 0x0200097A at 0x6143 and 0xB687, 0x02000F60 at 0x6345 and 0x88BF, 0x020014C7 at 0x005B, 0x020014CB at 0x00AF | approved with it; only 0x88BF was seen in place | `pumpkins.py` | 329 (66, 330) | 99bcf7f8 |

- Pictures painted from code in the game's layout: rind 0x050019F4, faces 0x050019F5, 0x050019FE, 0x050019FF and 0x05002D09-2D0C, stem
  0x050019F7. The first two and the stem were armor.py's leather (clothing round 3's hide masks); the other six had no material.
- The shared pumpkin's faces stay painted, since clothing tables swap the picture on one model. Only the Lord's and the shield's are cut.
- After the approval the dimples under the Lord's off-center stems were closed; the sky showed through one in his attack.
- A jack o' lantern with another face dropped in one of the blocks above would be drawn with the model placed there.
- The scarecrows lay one of four palettes (orange, golden, red, buff) over the pumpkin's pictures, and Pyreal draws a dyed picture from the
  game's files, so their heads keep the game's colors on the new model.
- 2005 has the shared pumpkin and wears the same model and rind; 1999 has no pumpkins.
- Not pumpkins, left out: Pumpkin Follower 0x02000889 (a corpse), the cookie cutter 0x020014E3, the gingerbread 0x020014E4 (it wears the
  new pictures), and the food models 0x02000600, 0x0200060A and 0x020000EC. The Pumpkin Vine 0x020004D6 goes with the tentacles.

### Skeletons (2026-12-25)

The End of Retail Skeleton's bones from danielmclogan's "Skeleton animated" (CC BY 4.0), chosen by the developer from open-licensed
models after three earlier attempts had failed (sculpted from code, cut down from a CT scan, and painted maps on the game's mesh).
Cut into the game's 17 parts and laid joint to joint on its bones, so every motion still moves them. They wear a bone picture
generated with Gemini in the game's layout. Judged in the studio, retail beside the new. Not tried in the running game.

| Model | Verdict | Made by | Triangles (retail, limit) | Commit |
|---|---|---|---|---|
| The Skeleton's 17 parts (0x01003B40, 3B43, 3B46-3B4A, 3B4D, 3B50, 3B56, 3B58, 3B5A, 3B5D, 3B60, 3B63-3B65): setup 0x02000059 and about 25 armored setups that share them | redo (the lower teeth, first modeled: "just adjust the texture"; "something very off about the spine"), then "This looks decent" and "Use 4,118" | `skeletons.py` | 4,161 near, 2,917 past 20 m (426, over the 2,130 limit by the developer's choice) | 428b76c3 |
| The Skeleton's skull 0x01003B65 alone, the other 16 parts the game's again, in the second Gemini bone picture (0x05002B9C and its tinted copies) | "They all pass" | `skeletons.py` | 1,206 near, 746 past 12 m (426, limit 2,130) | cb4547d3 |
| The loose skulls, in every world | "They all pass" | `skeletons.py` | 300, 180 past 7 m, 90 past 18 m (60, limit 300) | 25798602 |

- The source has no teeth. The game's painted face, lower teeth and vertebrae are laid on the skull, jaw and spine.
- The neck's spikes are shortened and its curve straightened. The spine is cut at the joint the chest turns on, or a gap opens when it leans.
- Sixty walking Skeletons at 2560x1440 took about 0.3 ms more of the graphics card and 0.3 ms more of the processor a frame than the game's.
- The size picked had 4,118; the neck was then kept whole, which adds 43. Passed over: 7,390, 5,432, 2,891 and 2,079 near. At 2,891 the ribs turn to spikes up close, at 2,079 the arms break.
- Armor pieces, and the skull inside the full helmet, stay the game's.
- The bone picture 0x05002B9C, first the game's own with `monsters.py`'s relief: Gemini's color, height and normal beside it at full
  and softer relief, "Soften the relief" (0.55). "We are missing the back jaw from being textured": the hinges now lie on the most
  cracked of the plain bone.
- Each palette the Skeletons' clothing lays (0x04001DEB to 0x04001DEE and 0x04001DF6) has a tinted copy, in what it makes of bone from
  black to white. 0x04001DEF is bone's own colors. A Pyreal without `painted_for_palettes` draws the game's dyed picture under
  Gemini's relief there.
- The game's own parts on armored Skeletons share the picture, so they wear it too.
- Later the same day the developer turned the new bones down but for the skull: "strictly new textures for the skeletons", then
  "reconstruct the skull entirely from the open source library, but keep the rest of the skeleton model as-is". The other 16
  parts and the bone piles 0x020003CC and 0x020003CD are the game's again, in the new picture.
- The skull 0x01003B65 is fitted to the game's ("it looks a little enlarged"): crown and chin at its heights, as wide to 2 mm; then
  "about 10% bigger", from its middle.
  The source's neck gives way to a plain one, four flat sides with the vertebrae cut out, down to the game's chest. 870
  triangles near ("down by about 300-400 more"; 1,410 with the source's neck), 410 past 12 m (90). A whole Skeleton is 1,206
  near (426, limit 2,130). At 720 the brow creases.
- The loose skulls (0x02000305, 0x0200035D, 0x02000E18, 0x02001743, 0x01000ABA without its jaw, 0x01000AC0, 0x01000AC2) are the
  same skull without its neck, in every world: 300 triangles to 7 m, 180 to 18 m, 90 past it (60, limit 300). They wear the
  model's own painting toned to the game's bone, with teeth painted on, as the model has none. Skulls that glow (0x02000B76, 0x020009BC) and 0x01000AC1 stay the game's.
- Gemini's first color followed the game's picture down to its cracks, so for a while the player's own picture was drawn under its
  relief ("the game's own color"). The developer then had a second sheet made, "regenerated in the same form", and it is the one
  used. Scored whole, any correct painting in this layout looks alike: the bones' outline alone matches 0.87. The plain bone of
  the arms and legs, where anatomy settles nothing, still had the game's cracks (0.80 in fine marks, unrelated bone 0.00 to 0.09),
  so `skeletons.py` paints that square itself (0.03; "Repaint that square"), and `bones.jpeg` is kept with it blanked.
- "Redo the forehead to be less cracked too": `skeletons.py` fills the sheet's cracks there from the bone round them, in color, height and
  normal, and about half as much round the sides and back.
- The tinted copies are back with Gemini's color, and need Pyreal's `painted_for_palettes`.
- 2005 and 1999 have an older skeleton of other parts and keep it.

### Surfaces in the older worlds (2026-12-24)

2005 and 1999 number their surfaces differently from End of Retail, so a model that names one by id (glTF
`extras.retail_surface_id`) draws white or in another object's picture there. A model drawn in the older worlds names
its object's surfaces by index (`extras.retail_surface`), which keep their order in every era. Found as white Orbs,
Pyreal Nuggets, Wax and Coconuts in 2005; "Fix and check". No shape or picture changed. Passed by the developer in
studio renders of both worlds (12-25).

| Models | Wrong before | Made by |
|---|---|---|
| The caster orbs, all fifteen now by index | the twelve 2005 has; the plain Orb 0x0100066E in 1999 too | `orbs.py` |
| Sandstone spire 0x02000397, 0x01000F3C | white in 2005 and 1999 | `sandstone_spire.py` |
| Aerfalle's fountains 0x02000116, 0x0200027F (the water) and shard 0x01000D86 | 2005 and 1999 | `aerfalle_stone.py`, `aerfalle_misc.py` |
| Vat 0x0200016C (the water) | 2005 and 1999 | `aged_furniture.py` |
| Giant head 0x020003B1, 0x0100286E (the ear and the strip) | 2005 and 1999 | `giant_head.py` |
| Portal platform obelisks 0x02000ABC-ABE (the pot) | 2005 | `portal_platform.py` |

- Checked in the studio, retail, before and after, in 2005 and 1999; four End of Retail renders match the old ones. Not tried
  in the running game.
- Left by id: the Facility Hub's cells, the red crystals 0x020017AF and 0x02001780 and Aerfalle's 0x020018C9, which only End of
  Retail has, and the casino chests' diamond, another object's surface, which looks the same in 2005.
- In 1999 the giant head's ear takes that era's brown sandstone beside the later face the pack draws there.

### Trunk of Bones (2026-12-25)

Built anew in the game's outline from work already in the pack, as the developer asked ("make it leverage that work"): the iron
chest's pictures (`chest.py`), the Skeletons' bones (`skeletons.py`) and the treasure pile's stones, crown and scepter
(`shapes.mjs`). Judged in the studio from every side and at its outdoor place in F222, retail beside the new.

| Model | Verdict | Made by | Triangles (retail, limit) | Commit |
|---|---|---|---|---|
| Trunk of Bones 0x02000F03, two placed near MacNiall's Freehold | "It passes" | `trunk_of_bones.py` | 2,619 near, 895 past 16 m (383, over the 1,915 limit by the developer's choice) | trunk-of-bones |

- From the front it is a skeleton sinking in the gold: a skull, two bent arms and a leg bone. The dark spiked things are crowns with four points.
- The peaks, shoulders and feet of the heaps, the lid's lean and each piece's place are the game's, measured.
- The coins are one picture with its own relief, so few loose coins are modeled. A first, warmer gold read orange outdoors.
- After it passed, its bones changed from Gemini's bone picture, too close to the game's to keep, to the model's own painting, as the
  loose skulls' (`skeletons.py`). That look passed too ("They all pass").
- A third, farther shape was dropped: cut that far, the skull came apart.
- 2005 has the same trunk and wears the new one. 1999 has none.

### Exploration Markers (2026-12-26)

Asked: "Let's rework the exploration markers - keep their theme, but let's make them more ornate and magical looking - emiting light".
Rebuilt in the game's outline and size: a five-sided stand of mortared stone, sandstone, iron and green copper with glowing runes and
gems, a dragon dish, the globe of Auberean in two gold rings, and a circle of floating runes. Judged in the studio and at Holtburg and
Eastham by day and night, retail beside the new.

| Model | Verdict | Made by | Triangles (retail, limit) | Commit |
|---|---|---|---|---|
| Exploration Marker 0x0200187F, weenies 39748 to 39847, End of Retail only | "Wow, nicely done", and "Looks right" on its waking | `exploration_marker.py` | 692 near, 256 past 25 m (142, limit 710) | 800a2b85 |

- The globe's land and sea follow the game's globe, measured as outlines ("Make sure the land/sea mapping on the globe match"): 95% of
  the front half and 97% of the back agree, away from the poles and the seam. The globe stands upright, only its rings lean.
- The two moons are the game's own particles, their pictures 0x05001A6D and 0x05001A6C painted from the pack's Alb'arel and Rez'arel.
  The sky's moons are drawn by their `[[moon]]` balls and did not change.
- The developer asked for a dull state and a glowing one: a marker rests until the character finds it, then the globe floats up, the
  lights come on and it starts moving. At rest the globe sits in the dish with the rings flat round its foot; it wakes over 3 seconds.
  Passed from a preview clip that did not show the light on the ground.
- The motion is the glTF animations `dull`, `waking` and `glowing` in the nearest level, for Pyreal's branch review/marker-wakes to play
  with the dimmed paint and the light. A Pyreal without that draws the marker always glowing and still, with no light on the ground.

### Frozen Gearknight's ice (2026-12-27)

The Frozen Gearknight of the Frozen Cave (weenie 87261, setup 0x02001960, drawn at 1.8), after the developer's "that looks SO BAD". Branch
frozen-gear-knight, judged on renders in the cave (retail beside the pack and the fix). Passed: "Take the clear ice".

- Its ice is a part of its own, 0x01001B26, with no picture: the solid surfaces 0x08001582 (75% see-through) and 0x08001583 (25%), both 0xFF3366E5,
  which the pack had never covered. Both are now clear ice (clear 0.95, refraction 1.31) in a paler blue, a `[[solid]]` entry by `solids.py`. No
  other gfxobj, setup or clothing table in End of Retail names either surface.
- The inner shards no longer show through the outer ice. The knight's own metal 0x05002ED3 (shared with Ordas Myr) is unchanged.
- Offered and not taken: a new ice model with cracks, frost and bubbles.

### Wooden dungeon stairs (2026-12-29)

Asked for by the developer ("I want to upgrade stairs using similar wood and texture techniques we've done before") from a
report at 0x01F5022C. The flight is a placed graphics object with no setup, 0x010000D1, standing over a room's ramp: 1,233
in 141 landblocks at end of retail, 492 in 50 in 2005 and 412 in 39 in 1999, one shape in all three, so one `[[model]]`
draws them all. The ramp is the room's own and still carries the player. Prop round 2 had listed it as stone stairs, and
its picture 0x05002682 keeps its material. The painted wood is brighter and warmer than the 2005 and 1999 picture's
(0x05000D19). Judged in renders at the report spot and in dungeon 0x01E9, retail beside the pack and the new stairs, and
looked at in the 2005 and 1999 files; not yet seen in the running game.

| Prop | Verdict | Made by | Triangles (retail, limit) | Commit |
|---|---|---|---|---|
| Wooden dungeon stairs 0x010000D1 | passed first time: timber treads with rounded, worn noses over set-back risers, riveted iron ends, retail's tread heights; the noses reach 3 to 4 cm forward, and the gaps at the flight's foot and head are closed | `wooden_stairs.py` | 240 (48, 240) | 382baf89 |

Other wooden stairs seen and not made yet: the spiral round a stone pillar 0x010000EE (902 uses), the stone-sided stairs
with a turn 0x02000621 and 0x02000622 (177), and the broad stone-sided stairs 0x02000623 (63).

### Police Box (2026-12-29)

The early game's rare wandering police box, setup 0x020009ED, found only in the February 2005 files. The developer chose
thedocinabox's TARDIS on Sketchfab (CC BY 4.0, credited in the README) and asked for lighter weathering, richer blue
paint, bright lit windows and a gleaming blue lamp, from two reference photos. It has no fingerprint, so it also draws in
end of retail's and 1999's worlds, where Pyreal's branch review/police-box brings it five times a day. Passed on videos
from the engine viewer; not yet seen in the running game.

| Prop | Verdict | Made by | Triangles (retail, limit) | Commit |
|---|---|---|---|---|
| Police Box 0x020009ED | passed after the windows and the lamp were made brighter: blue painted wood with light wear, near-white lit windows, a cyan lamp that lights the ground | `police_box.py` | 562 (132, 660) | e87502eb |

### Wells (2026-12-30)

Asked for by the developer ("let's rework the wells per our upgrade rules") from a report at Zaikhal, 0x8090000B. Both
wells were made as one family: the open one, 0x02000118, and the roofed one, 0x02000180. The outline is round on purpose
("I was hoping for ours to end up more rounded"), where the game's has six sides; the height, the hue and the rim players
stand on are the game's. The developer allowed 500 triangles for the open well and 750 for the roofed one. One pair of
models draws in end of retail, 2005 and 1999. Prop rounds had marked the roofed well's stone picture 0x05000BCE for its
relief; that picture is shared and keeps its material.

The water took the most rounds. Pyreal's own still water mirrored the grass outside, as if it grew through the well. A
black base ("descends into the depths") started too high and then looked "artificial and fake", so the shaft's stones now
run lit into the water, whose opaque mirror hides what is below. It shows what really stands round it, about as strongly
as the first version did ("I like the old, more mirror-like reflectivity better, I just didn't want them reflecting
grass"). Judged in renders at the report spot, at four more placed wells, in two dungeons, at night, and in the 2005 and
1999 files; not yet seen in the running game.

| Prop | Verdict | Made by | Triangles (retail, limit) | Commit |
|---|---|---|---|---|
| Open well 0x02000118 | passed at the sixth version: round curb of coursed field stone, eight worn capstones, mirroring water | `wells.py` | 490 (44, 500) | e600925f |
| Roofed well 0x02000180 | passed with it: the same curb, two oak posts in iron shoes, braces, three broad boards a side | `wells.py` | 716 (98, 750) | e600925f |

Known: in dungeon 0x5361 a thin bright line can show at the water's far edge, and the reflected rim is faintly speckled
close up; both look like Pyreal's lamp shadows and mirror rather than the model. The Pool of Blood / Well of Tears,
0x020010E2, is a pool and was left alone.

### Looked at and left alone

- Props with no depth-mapped picture: 895 of the 3,666 placed props (2,771 have one). Only depth-mapped props were put on cards. 516 of the 2,193 prop pictures have no height map.
- Left out of the prop survey on purpose: plants, armour and clothing, buildings, walls and floors (room review), the Bael'Zharon statue, the iron chest, the stone head and boulder (own threads). Pictures shared with walls or floors were left to the room review; large pictures that already read as grain were kept.
- Round 2: King's Crown water lily 0x020003D2 (plant). Ferns, flying birds and scenery rocks above round 1 stay with their own threads.
- Round 4: 0x02000C39 draws nothing visible; eight plants left out (listed under trees).
- Next in line: round 15 starts after rank 1177 in props.tsv.
- The scan of every picture for colours End of Retail cut (2026-11-24) found 17 candidates; only the champagne was changed.
- 2005 pictures that borrow round 1's recipes keep their old materials; iron.py has no era support, so 2005's iron is not metal.

### What Pyreal draws with End of Retail's art (tables/drawn-as-eor.tsv)

Pyreal swaps these into 1999 and 2005 worlds, so the pack leaves the older materials out (3f2dfce1, 0a53e8ee, c1045fb5):
- 174 room pictures (later_rooms.rs PAIRS), 41 of them tinted; 127 older materials left out (125 of 2005, 2 of 1999).
- 76 prop models (later_models.rs MODELS), chosen one by one in the era-props review rounds 1-3 (13, then 16, then 18 families marked "EoR"): 0x01000007 0x01000075 0x0100007B 0x010002CE 0x01000345 0x0100058F 0x010005F5 0x01000677 0x01000692 0x01000695 0x010006E0 0x01000A2F 0x01000ADA 0x01000BB2 0x01001B29-1B2B 0x01001BB2 0x01002D1C 0x01002EF1-2EF2 0x01002EF6 0x010031AF 0x010034FA 0x02000040-0041 0x0200007C 0x020000F2 0x02000109-010A 0x02000144 0x02000165 0x02000180 0x020001B4 0x02000200-0201 0x02000222 0x02000224 0x02000276 0x020002FA 0x02000359 0x0200035F 0x0200039C-039D 0x020003B1-03B2 0x020003CC-03CD 0x020003D3 0x020003DE 0x02000469 0x02000486 0x020004DD 0x02000608 0x020006C1 0x020006FD-06FE 0x020007C3 0x020007E4 0x0200086E 0x0200091B 0x020009B4-09B5 0x02000A02 0x02000A23 0x02000A53-0A54 0x02000BA5 0x02000EE8 0x02000F9F-0FA0 0x02000FF7 0x0200105B 0x02001065 0x02001149 0x02001250
- Left out for models: 2005 0x05000E11 (worn only by 0x020002FA and 0x01000ADA) and 2005 0x050013F8, 0x050013F9, 0x050013FB, 0x050013FC (0x02000486).
- Also gone in 0a53e8ee: 293 relief.py materials that added no relief (220 EoR, 73 of 2005).

### Branches (all in archive/combined-before-squash-2026-11-21, content in 0.5)

prop-textures 86ea9006 (rounds 1-4, drawn-as-eor), prop-textures-5 d61b37a1 (rounds 5-6), prop-textures-7 458b4926 (rounds 7-8), prop-textures-9 c2f8acdb (round 9), prop-textures-10 cb0d2cab (round 10), crystal-clear ca109a27, haystack fe4d22ed, haystack-height d56c42df (these seven under refs/archive/branches, content in 0.5.4), fix/prop-relief 1c542739 (chest plates, head, boulder), fix/chest-retexture ba8c3feb (chest.py), feat/statue-stone e93132f2. 292e88f2 and its revert dfd70bc3 net to nothing. Worktrees: dereth-enhanced-environment-wt/prop-textures, prop-relief, chest-retexture, statue-stone.

Older branches, all in archive/pack-history-2026-11-18 and shipped in v0.3 (01eca88f), not unmerged work: feat/iron-door-sheen 9cad3f77, feat/book-relief 5b75e0d0, feat/arms-sheen 5979d0d7, fix/robe-no-sheen b0519de3.

## 4. Room and ground textures

Scope: relief.py materials for walls, floors, ceilings, roofs and ground, from `tables/recipes.tsv` (1,115 rows,
every End of Retail picture relief.py works on), `tables/recipes-2005.tsv` (15 rows, 2005 pictures with their own
layout) and, until 0.5, `tables/eras.tsv`. A row there is not a review: most rows are automatic. The reviewed set is below.
Review page "Relief Review";
survey in `pyreal/notes/review/relief-survey*` and review notes room-relief/ (textures.tsv, pictures.tsv, uses.tsv).

### Before the review rounds

| Work | Ids | Date, commit |
|---|---|---|
| Built surfaces as stone, every world picture given relief, older eras' own pictures (eras.tsv), ground.py Launch grounds | all relief.py materials | 11-14, efdcb967, 89eeba1e (0.1, 0.2) |
| End of Retail's own 20 ground pictures (19 grounds and road 0x05001458) given relief | ground-relief d5538422, now an unreferenced commit | 11-14, in v0.2 |
| Older eras lay End of Retail's ground: Launch grounds, ground.py and 2005 ground relief removed | | 11-14, 130e9441 (v0.3) |
| Flagstone floors in a plain grid (`grid`) | 0x05002630, 0x050026F7, 0x05002727, 0x05002799, 0x050028DC, 0x050028DF, 0x050028E8, 0x05002961, 0x05002A0C, 0x05002EA8, 0x050010F8 (the rows 4a398cef added) | 11-17, 4a398cef (fix/flagstone-grid, in v0.3) |
| Dungeon 0x0200 walls, floor, ceiling | 0x0500274E-2752; 2005 0x05001D2D-1D31 at 0x02000108 | 11-19, 8df74c94 |
| check_relief.py and refit.py pass | 31 EoR and 23 2005 maps changed; 2005 0x05001D2E, 0x05001D30, 0x05001D31 keep their own | 11-19, 9d3fe0d2 |
| Thatch, turf, painted sign | 0x050011EC, 0x05001205, 0x05002A7D (2005 0x0500213E) flat; 2005 0x050019DB keeps its own | 11-19, 026323c2 |

### Room relief rounds 1-24 (2026-11-19), biggest drawn area first

All 348 materials in the review set ended marked good: 296 End of Retail (182 dungeon, 99 outdoors, 15 room)
covering 98.8% of End of Retail's drawn relief area, and 52 2005 stand-ins that borrow a changed recipe.
Squashed as fc2e3227 (pushed as origin/fix/room-relief), history in archive/room-relief-history and archive/main-before-room-squash.

The 348, by where they are drawn most:
- eor outdoors (99): 0x05000DA7 0x05000DF5-0DF6 0x05001203 0x0500127E 0x0500145D 0x0500180A 0x050018A0 0x050018A5 0x050018AF 0x050018DB 0x050018DD 0x050018DF-18E0 0x05001C4A-1C4B 0x05001D89-1D8A 0x050025F2-25F3 0x050025F6-2600 0x05002602-2604 0x05002607-260D 0x0500260F-2611 0x05002614 0x05002688 0x05002695 0x050026FD 0x0500283C 0x05002872 0x05002886 0x050028AC 0x050028C0 0x050028D3 0x050028DE 0x050028EA 0x05002919 0x0500291F 0x05002929 0x05002936 0x05002953 0x05002979 0x0500297B-297C 0x0500297E 0x05002990 0x0500299E 0x050029A9 0x050029BE 0x05002A16 0x05002A3A 0x05002A6F 0x05002A7D 0x05002B7E 0x05002B80 0x05002B82-2B84 0x05002B86 0x05002B88-2B8C 0x05002B8E-2B90 0x05002C11 0x05002C14-2C16 0x05002EC2 0x05002ED5-2ED6 0x05003046 0x05003298 0x05003310 0x05003343 0x05003346
- eor dungeon (182): 0x05000E13 0x05000E21 0x05002615-2616 0x05002618 0x0500261B 0x05002621-262D 0x05002630 0x05002633-2634 0x05002639-263C 0x0500263F 0x05002642-2643 0x05002646-264A 0x0500264D-264F 0x05002653 0x05002656-2657 0x0500265B-265C 0x05002660-2663 0x05002666-2667 0x0500266A-266B 0x05002670-2673 0x05002675-2676 0x05002687 0x05002692-2694 0x05002696 0x05002699-269B 0x0500269D-26A4 0x050026A6-26AB 0x050026B1-26B2 0x050026C0 0x050026C7-26CA 0x050026E8-26EA 0x050026ED 0x050026F3-26F4 0x050026F7-26F9 0x050026FC 0x050026FF 0x05002703-270A 0x0500270E-2710 0x05002712-2713 0x05002715 0x0500271D-271F 0x05002724 0x05002726-2728 0x05002735-273C 0x0500273F 0x0500274B-274C 0x0500274E-2752 0x05002766-2767 0x05002769 0x05002770-2771 0x05002775-2776 0x0500277A 0x0500277D 0x05002781 0x05002783-2786 0x0500278A-278E 0x05002792 0x05002797 0x0500279C-279D 0x0500279F 0x050027A3 0x050027A9-27AA 0x050027BF 0x050027CB-27CF 0x050027D4 0x050027DD 0x050027DF 0x050027EC 0x050027F0 0x05002B5E 0x05002C54 0x05002CC7 0x05002CC9 0x05002CCB 0x05002E11 0x05002E38 0x0500303A 0x05003060 0x050030B7 0x050032A0
- eor room (15): 0x05000E5C 0x05001029 0x050011EC 0x05001205 0x0500189F 0x05001CB4 0x05002678 0x050026CC 0x050026F1-26F2 0x05002841 0x0500287C-287D 0x050028DD 0x0500297A
- 2005  (52): 0x050000C7 0x050001DB 0x05000ABF 0x05000BB7 0x05000BCD 0x05000D10 0x05000D34 0x05000D55-0D56 0x05000D5A 0x05000D5E 0x05000D7A 0x05000FAB 0x05000FAF 0x05000FBB 0x05000FF5 0x05001020 0x050010F9 0x0500121A 0x050012AC 0x050012D9 0x05001369 0x05001376 0x05001395 0x050013A0 0x050013F5 0x0500175D 0x05001776 0x05001779 0x05001A5F 0x05001C67-1C69 0x05001C71-1C72 0x05001C74 0x05001C76 0x05001C8C 0x05001C96 0x05001D2D 0x05001D2F 0x05001D53 0x05001F6D 0x0500213E 0x05002150 0x05002329-232A 0x0500232F 0x05002332 0x05002335 0x050023F9 0x05002541

Rounds that changed maps, from the developer's notes ("pre" = fixed before they saw it, from notes on similar pieces). Rounds
not listed (4, 5, 8, 10, 12, 16, 19, 24) were all good with no change. Saved verdicts with notes exist for rounds 16-23.
- R1: 10 EoR and 7 2005 recipes refitted (e1a692cd); recipes-2005.tsv started.
- R2: 0x050026F4, 0x05002785, 0x050028EA ledges; 0x0500264D; 0x050011EC one cloth; 2005 0x05000D7A, 0x05001C96.
- R3: 2005 0x05001C96 one textile.
- R6 pre: 0x05002695, 0x05002705, 0x05002618; 2005 0x05002332. R6: 0x0500287D, 0x050026FF, 0x05002706, 0x050026C8, 0x050026CA, 0x05001CB4, 0x05002678, 0x0500260C, 0x0500278B (half depth), 0x05003046; 2005 0x05001C72, 0x050013A3 (keeps its own masonry).
- R7: 0x050026C8 middle courses.
- R9 pre: 0x05002707, 0x05002703, 0x05002709, 0x05002693, 0x05002726; 2005 0x050010F9, 0x05002335. R9: 0x050027CB, 0x050027CC, 0x050026C7, 0x050026A9, 0x050026A8 (half depth), 0x050026F3, 0x05002656, 0x05002872, 0x05002766, 0x0500266B; 2005 0x05001C57 keeps its own wood.
- R11 pre: 0x050027CE, 0x05002708, 0x0500297B, 0x05002692, 0x05002622, 0x05002724, 0x05002696, 0x05002623, 0x050027D4, 0x0500260F; 2005 0x05001369, 0x05001C67, 0x05002329. R11: 0x05002692 (moss flat), 0x0500297C, 0x050026F2, 0x0500265B, 0x05002A6F, 0x0500271F, 0x0500278C, 0x050027DF; 2005 0x05001C71.
- R13 pre: 0x0500266A, 0x05002775, 0x05002776, 0x05002704, 0x050026C9, 0x05002624. R13: 0x05003298, 0x05002776, 0x05002694, 0x050029A9, 0x0500262C, 0x05002784, 0x05002786, 0x05002727, 0x050026B1, 0x050018A0, 0x05002783, 0x050027CF, 0x0500278D, 0x0500278E, 0x050026C0, 0x050026ED, 0x05002672, 0x0500264E; nine 2005 stand-ins.
- R14: 0x05003298, 0x050026B1, 0x050027CF; 2005 0x05001395, 0x05000D34, 0x05000FBB. R15: 0x050026B1 brick by brick; 2005 0x05001395.
- R17 pre: 0x05002667, 0x05002767, 0x05002653, 0x05002639, 0x0500270A, 0x05002710, 0x0500291F; 2005 0x0500175D. R17 (29 good, 12 notes): 0x050026A6, 0x0500297A, 0x05002675, 0x0500262D, 0x050027AA, 0x0500277A, 0x05002769, 0x0500261B, 0x050027BF, 0x05002630, 0x05002E38, 0x05002E11, 0x0500273C; 2005 0x05001C68, 0x0500121A.
- R18 (13 good, 1 note): 0x0500261B three steps.
- R20 pre: 0x050026FD, 0x050027F0, 0x050027CD, 0x050029BE, 0x0500263C, 0x050026B2, 0x05003060, 0x05002660, 0x05002728, 0x05002841, 0x050027A9; 2005 0x05000D5A, 0x050012D9, 0x05001376, 0x05001776, 0x0500232A, 0x0500232F. R20 (33 good, 13 notes): 0x050026FD, 0x050028DE, 0x05002676, 0x05002615, 0x050026F1, 0x0500297E, 0x05002797, 0x0500189F, 0x050018A5, 0x0500277D, 0x05002666; 2005 0x050012D9 (like 0x050027A9), 0x05001776, 0x05000BB7, 0x05000BCD, 0x05001C8C.
- R21 (12 good, 3 notes), R22 (1 good, 2 notes), R23 (2 notes): 0x05002666 grout; 0x050026F1 and 2005 0x05000BCD beam and brick band, now shaped like each other.

### Relief re-run (2026-11-20, f5ecccf8)

Every relief.py material nobody had reviewed was made again: 303 maps changed (247 EoR, 55 2005, 1 1999), 184 gained
a height. Nothing was marked reviewed. Reviewed materials were kept exactly; 18 whose new map rated worse kept their old.

### Ground rounds (2026-11-20)

- R25 (reworked in d9939878): 12 cards. Needs work: road 0x05001458 ("extra jagginess"), grasses 0x05001459, 0x05002F6F, 0x05001457, 0x05001C3A, 0x05001C3B ("heavy", "random noise"), semi-barren rock 0x0500145A ("smoother", grass where mossy), packed dirt and forest floor 0x05001465, 0x05001466 ("too intense"). Good: 0x0500145B, jungle tree 0x05002601 and fern 0x050025F5 cut-out maps.
- R26: the nine reworked, all good. Squashed in 3784f487 and v0.4.0 (1c972a27).
- Ice 0x05001468 and 0x05001900 kept flat on purpose (ground-relief notes).
- Road 0x05001458 (2026-12-15): relief.py's height and normal put their troughs across the stones rather than in the grout (the grout is a cool blue-grey seam, the stones' grain as dark as it). The developer chose a height and normal generated with Gemini from the road's picture (`generators/road/gemini.jpg`), which match the picture's stones (0.76 against 0.50); `road.py` evens their edges so they tile and gives the stone roughness 0.88 and the grout 0.96. The client still draws the road's own picture. Compared in Holtburg at relief 3 before merging. A first Gemini set for all 30 grounds was set aside: its roughness was the picture's brightness (sun glints) and the grounds looked little better.
- Holtburg's outside walls (2026-12-15): the developer had Gemini draw a height and normal for each of the 41 pictures on Holtburg's building shells (nine natural stone, then the other 32), from the pictures themselves. Each lines up with its picture (Gemini's own copy of it matched 0.91-1.00); only the height and normal panels are kept, in `generators/walls/`. `walls.py` evens their edges so they tile, turns a normal channel that leans against its height (the thatch 0x05002894), and gives the stone roughness 0.86 and the joints 0.96. Five pictures relief.py drew flat get a material of their own (0x0500287E, 0x05001211, 0x05002753, 0x0500298F, 0x05002688; walls/new.tsv). Seven are also drawn on props or statics (0x05002696, 0x05002688, 0x05002753, 0x0500285F, 0x05002896, 0x050026CC, 0x05002678), which change with them. Compared in 15 Holtburg views at relief 3 and passed by the developer.

### Dungeon rounds (2026-11-20)

- R27 (reworked in 35c2b94a): 40 cards. Good: 0x0500262E 0x0500263D 0x05002665 0x050026F5 0x05002729 0x05002730 0x05002732 0x0500273E 0x05002742-2743 0x05002749 0x0500274D 0x05002791 0x050027C1 0x050027D9 0x05002CC6 0x05002CC8 0x05002E12 0x0500305E. Needs work (21): 0x05002652 0x05002654-2655 0x0500266D 0x0500266F 0x050026B9 0x050026E7 0x050026F0 0x05002748 0x05002779 0x0500277C 0x05002798-279B 0x050027A7 0x050027B6-27B7 0x050027DA 0x050027DE 0x050027F7; the 5 2005 pictures that borrow their recipes followed.
- R28 (three reworked in 8fc664e0): the 21 reworked plus 2005 borrowers, all good except 0x0500277C, 0x0500279B and 2005 0x05000FAE. 2005 good: 0x05000CD6 0x05000D18 0x05001993 0x05001A62.
- R29: 0x0500277C 0x0500279B and 2005 0x05000FAE, all good.
- R30 (40 pieces, in 3784f487 and v0.4.0, no verdict found): 0x05002617 0x0500261A 0x0500264B 0x05002674 0x05002697 0x050026AC 0x050026D8-26D9 0x050026EB 0x050026F6 0x050026FE 0x05002711 0x05002714 0x05002725 0x0500272E-272F 0x05002734 0x05002741 0x05002744 0x05002746-2747 0x0500276A 0x0500276E 0x0500277E-2780 0x05002796 0x050027AC 0x050027AE 0x050027B0 0x050027C5 0x050027D3 0x050027F9 0x0500280D 0x0500281A 0x05002825 0x05002E36-2E37 0x0500305F 0x05003061. Six were fixed before review from notes on similar pieces (00df0844): 0x05002E37, 0x05002E36, 0x050026F6, 0x050027F9 (made like 0x050027F7), 0x05002711, 0x05002725; 2005 0x050010F5. Also before review (5daf4c6a): 0x0500305E (R27, good), 0x05002729 (R27, good). Verdicts sent 11-22: see the next section.

### Wall, floor and ceiling rounds 30-61 (2026-11-22 to 2026-12-01)

From round 33 the rounds cover dungeon cells, building interiors and building shells, biggest drawn area first, and
only pictures drawn on no prop: a picture also drawn on a prop is decided with that prop (section 3). From round 38
each new picture is first matched against every passed one, and a close match takes the passed recipe before review.
"Cards at" is the commit the round's cards were made from. Rounds 30-37 are in main as 838e3c80 (0.5.3), rounds 38-46
as 31edb14b (0.5.4), rounds 46-49 on fix/relief-47 (in pack main 8261c2b3), rounds 50-55 on fix/relief-50; the round commits are under `refs/archive/branches/` (fix-relief-rerun, fix/relief-38,
fix/relief-43, fix/relief-46). Dates are the dates the verdicts were sent; the developer's notes are verbatim.

- R30 (11-22, cards at 00df0844): 41 cards (40 EoR, 1 2005), new dungeon pieces. 21 good, 20 bad, reworked in c1a3a8fd.
  - Fixed before review: 0x05002725, 0x05002E37, 0x05002E36, 0x050026F6, 0x050027F9 (like 0x050027F7), 0x05002711.
  - Bad: 0x0500276A "This is small mosaic tile with moss or something growing on top"; 0x05003061 "This could use some mild texture that matches the highlights. Very mild though, it is almost textile"; 0x050027B0 "Too deep and heavy, this is soft/rounded brick"; 0x050026FE "Texture on bottom is too heavy and pitted. It should be smoother rock"; 0x05002617 "This is a 3 level step down texture - we've had them in the past"; 2005 0x050010F5 "Make it match 0x05002725"; 0x050026EB "Give this a mild texture, we've done a similar image in the past"; 0x050026D9 "This is weirdly inverted on the brick part. Grout lines are showing higher than bricks."; 0x050026D8 "Grout lines showing higher than brick - this is 2 tiles on top, 3 tiles on bottom stone bricks"; 0x05002796 "Not matching stone brick layout at all"; 0x05002825 "Too intense/heavy of a relieft"; 0x05002741 "Too heavy of a relief"; 0x0500277E "Bottom section - plaster/stone - is too intense of a relief"; 0x0500277F "This doesn't match the stone pattern at all. This is tiles with cracks"; 0x0500305F "Match 0x05003061"; 0x050027C5 "This is a frame around a deeper center section with stone in it."; 0x05002697 "This is a brick wall with a design element in the middle, but the green is moss covering it - moss should be on top."; 0x05002780 "Rework, this is a wood/plaster top (wood frame over plaster wall), and a brick pattern on the lower half"; 0x050027AC "This is a 3 tier step down brick. Top row is two bricks. Second row is an alternating triangle brick pattern. Third row is also alternating triangle bricks, but much larger triangles."; 0x050027D3 "Brick with inner relief in the middle. Borders top and bottom. Should have some relief".
- R31 (11-22, cards at c1a3a8fd): 21 cards (19 EoR, 2 2005), round 30's bad ones reworked. 19 good, 2 bad, reworked in bef79f95.
  - Bad: 0x050026FE "Stone area still way too pitted, it should be soft waves on this particular stone. Also, bolts on top should be elevated above other parts of top border"; 0x050026D9 "Top bar needs work, maybe just make it elevated above everything else".
- R32 (11-22, cards at bef79f95): 0x050026FE and 0x050026D9, both good.
- R33 (11-22, cards at 9abefb81): 40 cards (40 EoR: 18 dungeon, 9 interior, 13 building shell), new pictures. 24 good, 16 bad, reworked in 27517edf (with 7 2005 borrowers; four copy a passed near-identical picture).
  - Fixed before review: 0x050026FA (traced as rock), 0x050027F8 (like 0x050027F7).
  - Bad: 0x050029BF "This is like shale tile on top and a cement-like border with extra design elements on the bottom"; 0x05002F9D "This is stone with two riveted rails"; 0x0500299F "This is like stacked stone in a shale-like pattern, not straight lines"; 0x050029D5 "Bamboo with grass - we've already done a tile nearly identical to this one"; 0x05001209 "We've already done a tile nearly identical to this one"; 0x05002922 "The grout lines on this are actually grass sticking out from stone, so it should actually be higher than the stone"; 0x05002925 "This is like a cross weaved wicker pattern"; 0x0500285C "We've already done a nearly-identical item, find that"; 0x050026FB "Way too pitted, this should be rolling stone - look for the heaviest cracks"; 0x050027B4 "Too intense of a relief"; 0x05002A70 "Way too pitted. This is moss on top of a realtively smooth stone with a few cracks"; 0x05002777 "Invented extra grout lines, this is a set of 8 bricks in various orientations, some have cracks"; 0x050027D1 "This is nearly-identical to others we have done - too intense of a relief, look for others"; 0x05002A63 "Simple checkerboard pattern, relief too intense, doesn't match near-perfect squares"; 0x05002874 "Top wood is an upside down bracket shape on top."; 0x05000D9B "This is a bamboo frame around a paper door/window".
- R34 (11-22, cards at 27517edf): 23 cards (16 EoR, 7 2005), round 33's bad ones reworked. 21 good, 2 bad, reworked in 914a662d.
  - Bad: 0x05002874 and 2005 0x05001005 (its 2005 picture) "Still missing the top border - its a wood upside-down-wide-U shape."
- R35 (11-22, cards at 914a662d): the bracket wall 0x05002874 and 2005 0x05001005, both bad: "I'm going to give you a hint as to where the wood is". The developer sent two drawings of the wood (a thin upside-down U); reworked in d08af785 (the field below one flat height, the tile strip raised a little with relief.py `:tiles=K`).
- R36 (11-22, cards at d08af785): both bad, "Almost, bottom bricks are 3 uniform bricks"; reworked in 205fe379.
- R37 (11-22, cards at 205fe379): both good.
- R38 (11-22, cards at dc976ac4): the reverse lookup. Every remaining wall, floor and ceiling was matched against the 417 passed, and 31 near-identical ones took a passed recipe (30 EoR shown, with 8 2005 pictures that follow them; 2005's passed 0x05002541 kept as it was). 31 good, 7 bad, reworked in 1a828010.
  - Copied: 0x05002773 (like 0x05002B5E), 0x05002848 (like 0x050027A7), 0x05002C30 (like 0x0500263B), 0x05002A43 (like 0x0500285C), 0x05002A0C (like 0x05002799), 0x05002A21 (like 0x05002841), 0x05002930, 0x050027C7 (like 0x050027C5), 0x050027B2, 0x0500283E (like 0x0500273E), 0x05002961 (like 0x05002799), 0x05002720 (like 0x05002CC9), 0x05002A0A (like 0x050027DD), 0x05002A51 (like 0x05002693), 0x050028F5 (like 0x0500297A), 0x05002E92 (like 0x05002722), 0x05002669 (like 0x050027DD), 0x05002859 (like 0x05002693), 0x0500120D (like 0x05001209), 0x05000C3A (like 0x0500265B), 0x05002782 (like 0x05002618), 0x050027B5 (like 0x05002639), 0x05002897 (like 0x0500289A), 0x0500290E (like 0x0500277E), 0x050027B9 (like 0x05002791), 0x0500297F (like 0x0500297A), 0x050028C2 (like 0x050028C0), 0x0500283F, 0x05002A1E (like 0x05002A63), 0x050028E8.
  - Bad: 0x05002A43, 0x05002A51 and their 2005 pictures 0x0500193D, 0x05001943 "I'm confused - the picture is black and white?" (they are grey in retail's files; shown again unchanged with a card saying so); 0x05002897 and 2005 0x05001CF9 "Frame doesn't match actual wood region"; 0x050027B9 "Too rectangular, doesn't match rounded stone bricks".
- R39 (11-22, cards at 1a828010): 7 cards (4 EoR, 3 2005), all good.
- R40 (11-22, cards at 117453f6): 40 cards (40 EoR), new pictures. 34 good, 6 bad, reworked in 1723c5f3 (with 2005 0x05001BD6).
  - Fixed before review: 0x05002A2B and 0x05002723 (slab lines sunk as cracks), 0x050026B6 (traced as rock), 0x0500276D (like 0x0500276A).
  - Bad: 0x05002A60 "Too pitted / intense relief"; 0x050026B4 "Doesn't match grout lines"; 0x050027E5 "Grout lines don't match actual stone"; 0x05002932 "Way too intense of a relief"; 0x050029D4 "Doesn't match the half bamboo poles"; 0x05002A31 "Way too intense of a relief".
- R41 (11-22, cards at 1723c5f3): 7 cards (6 EoR, 1 2005), all good.
- R42 (11-24, cards at 2fd90b33): 40 cards (40 EoR), new pictures. 18 good, 22 bad, reworked in f8cd42e2 (with five 2005 borrowers).
  - Fixed before review: 0x05002813 (like 0x05002619).
  - Bad: 0x050029D7 "Doesn't match the bamboo borders/frame"; 0x05002962 "Doesn't match the stone interrior at all"; 0x050026C5 "Doesn't match the rounded brick shape well at all - some bricks are cracked"; 0x050018A3 "Doesn't match the brick / grout line (which is moss filled)"; 0x050027A5 "Too intense of relief - doesn't match bricks"; 0x050027A6 "Grout lines a bit too thick"; 0x05002716 "Top/bottom border should be higher"; 0x05001F6A "Relief map too intense"; 0x050027C9 "Tile in center doesn't match stone shape"; 0x05002877 "Relief map a little too intense"; 0x050026B7 "Needs remapping - the bricks are pretty uniform in the center, bottom tile doesn't match, and top wood with metal should be mapped better."; 0x050028C4 "Wood logs with sign hanging over it."; 0x05002A30 "Relief map way too intense. This one should be mild."; 0x05002965 "Stones are irregularly angled, needs entire remapping"; 0x050028F6 "Weird relief in the middle for no reason"; 0x0500265E "Wooden frame borders a deeper center region."; 0x05002847 "Tile lines don't map"; 0x050027AF "Bottom border doesn't make sense"; 0x05002790 "Needs to trace bricks better, they have odd shapes here"; 0x05002828 "relief too intsnse"; 0x05002658 "Bottom bricks don't match, the brick columns are offset"; 0x05002923 "This is grass that is growing ABOVE the tile line".
- R43 (11-24, cards at f8cd42e2): 27 cards (22 EoR, 5 2005), round 42's bad ones reworked. 22 good, 5 bad, reworked in 0ce2ab75.
  - Bad: 0x050027A5 "The grout lines don't line up with the bricks at all"; 0x05002716 "There is a detailed brick pattern in the center that needs to be mapped"; 2005 0x05001004 "Probably needs to match 0x05002877" (now `like=0x05002877`); 0x050026B7 "Beam on top should be above bricks below"; 0x05002658 "There is a raised beam on top that should be higher than everything below.".
- R44 (11-24, cards at 0ce2ab75): 5 cards (4 EoR, 1 2005). 3 good, 2 bad, reworked in 4e68c247 (each top beam the highest part, its brackets in it).
  - Bad: 0x050026B7 "Isn't the beam across the top still lower? It looks like it is darker on the height map"; 0x05002658 "OK, the top row is a beamp across the top. We should have minor relief in it for the metal brackets on the sides - but it should all sit taller than the stuff below it. Also, bottom bricks are not tiled correctly - trace the natural stones.".
- R45 (11-24, cards at 4e68c247): 0x050026B7 and 0x05002658, both good.
- R46 (11-25, cards at 5236ad89): 40 cards (40 EoR), new pictures. check_relief had rated 0x050027BC, 0x05002829, 0x050028C5, 0x050028ED, 0x0500296D and 0x05002981 poorly; they were shown as they were. 19 good, 21 bad, reworked in 6f7c14ba.
  - Fixed before review: 0x0500295D (like 0x0500295F).
  - Bad: 0x050028ED "Bottom needs to have more of the pattern detail"; 0x050027BC "This is a natural stone wall with a bottom baseboard style set of tiles"; 0x050028DB "Relief too intense"; 0x050026B8 "This has two steps of wooden beams at the top on top of a plaster wall cracked at the top. Stone tile baseboard at the bottom"; 0x05002865 "This look to be a single concrete border at the top that sits above the lower rows"; 0x050028F4 "Wood frames on top of plaster wall"; 0x05002970 "Should be roof tile shaped"; 0x05002EA9 "Grout lines do not match brick pattern"; 0x05002EAA "Grout lines do not match brick pattern"; 0x05002949 "Detailed natural stone texture with cloth overlays and detailed borders"; 0x050028EE "Frame relief doesn't match actual frame"; 0x0500295D "Wood border on top of plaster wall with natural stone tiles below"; 0x050027B8 "This added an extra relief line in the top wooden beam part."; 0x05002B99 "Board lines too thick. Drew relief depth through metal side hinges"; 0x05002812 "Looks like this applied wood texture to brick"; 0x0500295E "Doesn't follow natural stone lines"; 0x050028C9 "This is drawings on a stone wall with moss. Moss should be raised, but black/stone drawings should match wall level"; 0x0500296A "Wooden frame relief doesn't match frame size"; 0x05002829 "Wooden frames/beams with hay hanging below on top of stone."; 0x050018A2 "This is moss sticking out from stone brick. Moss should come higher than stone"; 0x050028C5 "This is wood with a metal border on bottom.".
- R47 (11-25, cards at 6f7c14ba): 27 cards (21 EoR, 6 2005), round 46's bad ones reworked. 24 good, 3 bad, reworked in c4d578dc. Brick walls 0x05002EA9 and 0x05002EAA laid one brick at a time (`ashlar:block` rects at the measured joints); top beams highest with all below set back; frames fitted to the picture's wood; relief.py gained `:red=K` (a red-brown metal band proud, for 0x050028C5) and `:green=K` (moss greener than red proud, so yellow ochre is not taken for moss, for 0x050028C9). The 2005 borrowers 0x05000FED, 0x05001020, 0x05001DE7 and 0x05001C5B follow their recipes; 0x05000C4C takes `like=0x050028F4` (its yellow plaster read as wood) and 0x05000BFA has its own row (boards below the frame where End of Retail has stones).
  - Bad: 0x05002EA9 "The edge bricks (horizontally) don't seem to get relief appropriately"; 0x05002EAA "The edge bricks (horizontally) don't seem to get relief appropriately. Top brick pattern not represented correctly."; 0x05002829 "Hay relief pattern should follow the strands of the hay". The edge bricks had lost every joint (their halves were `:open`); relief.py gained `:seam`, which drops only the crease along the picture's own edge.
- R48 (11-25, cards at c4d578dc): the three reworked. 0x05002EAA's ten upright top bricks laid one by one; 0x05002829's hay shaped from its strands (`design:d=2.5`). 2 good, 1 bad, reworked in c83b9439.
  - Bad: 0x05002829 "Still some vertical line/jump happening about 2/3rds the way down" (where the hay part met the stone part; now one `design` part from the beam down).
- R49 (11-25, cards at c83b9439): 0x05002829 alone, good.

- R50 (11-25, cards at d05b0109): 40 cards (40 EoR), new pictures. 19 good, 21 bad, reworked in a0e4d1ba.
  - Fixed before review: 0x05002941 (like 0x050028DB), 0x05002A0D (like 0x050027C9). Shown as glossy ice with no relief (from the ice gloss): 0x0500280E, 0x0500280C, 0x0500280F, 0x05002473, 0x05002476, 0x05002477, 0x05002810, 0x05002478, all good.
  - Bad: 0x05002A2A "Relief is too intense/heavy"; 0x05002A17 "Relief not following natural stone shape"; 0x05002A32 "Relief is too intense/heavy"; 0x05002960 "This is a plaster wall with a wooden frame"; 0x05002A33 "Relief is too intense/heavy"; 0x05001E74 "This is a tile wall - ignore shadow/dark area for relief as that is like smoke on the wall - we should map to grout lines"; 0x05002A0D "Relief does not map to top beam and lower studded metal panels."; 0x050028CD "This relief map has some weird harsh line divisions"; 0x05002A4A "Relief is too intense/heavy"; 0x0500294A "Plaster wall has detailed design borders that should be mapped better"; 0x05002943 "Outer pillars should be higher than center region"; 0x05002631 "Inconsistent relief mapping on vertical tiles (which are rounded like roof tiles)"; 0x0500290D "Center beam should be higher than other areas"; 0x05002991 "Relief is too intense/heavy. Doesn't map to image well"; 0x050028DC "Relief is too intense/heavy"; 0x05002E3C "Relief is too intense/heavy and pitted"; 0x05002968 "Doesn't map to wood frame over plaster wall"; 0x050027BB "Doesn't map to border tiles"; 0x05002A5D "Don't relief center areas, just make entire thing one consistent textile texture"; 0x050028DA "Doesn't map to beam in center and right side"; 0x05002976 "Doesn't map to wood frame and stone and brick tiles".
- R51 (11-25, cards at a0e4d1ba): 29 cards (21 EoR, 8 2005), the last round's bad ones reworked. 26 good, 3 bad, reworked in 74283922.
  - Bad: 0x05002A0D and 2005 0x05000E86 "The bottom two thirds, the very far left and right, are the brick texture, not part of the frame"; 0x05002943 "There is texture and relief on those side columns, and they flute out on the top".
- R52 (11-25, cards at 74283922): the three reworked: brick at 0x05002A0D's outer edges behind narrower metal posts; 0x05002943's gold columns carved (`design:d=6`) with flared capitals. 2 good, 1 bad, reworked in 139f78ef.
  - Bad: 0x05002943 "Still not mapping well to the gold columns on the sides".
- R53 (11-25, cards at 139f78ef): 0x05002943 alone: the columns' carving deepened and their flared bases added. Bad, reworked in e66ef1d4: "Look at the darkest/black edges near the column relief - those don't belong there" (the shadow painted beside each column read as a groove; that strip is now level, a small step below the column, all parts `:open`).
- R54 (11-25, cards at e66ef1d4): 0x05002943 alone. Bad, remade in 03bba45e: "You're getting worse. Start over, pay actual attention to what is going on here. Stop trying to throw random algorithms at this". Remade from what the wall shows: flat `cloth` (the scale pattern is printed, the shadow beside the columns painted), the carved rail `design:shade` proud of it, the gold columns `design:shade` highest.
- R55 (11-25, cards at 03bba45e): 0x05002943 alone, good.
- R56 (11-30, cards at 47264308): 40 cards (40 EoR), new pictures. 19 good, 20 bad, reworked in 84c36a11.
  - Fixed before review: 0x0500294C (like 0x05002949), 0x05002A4C (like 0x05002924).
  - Bad: 0x05002947 "This is just a standard flat wood surface - ignore the colors, give it a light wood grain texture. It's like a cutting board with the illusion piece configuration"; 0x0500296E "Needs to follow brick path better"; 0x05002A2C "Too intense of a relief map"; 0x05002A22 "Not mapping to the plaster with the wooden frame on top"; 0x05002860 "Relief too heavy"; 0x05002898 "Wood planks with frame top and bottom"; 0x0500290A "Way too heavy a relief and pitting."; 0x050029F7 "Too heavy a relief"; 0x05001F6E "Way too heavy a relief"; 0x05001F70 "Way too heavy a relief and pitting"; 0x050028B2 "Black region on top should actually be sticking out/up"; 0x050029BC "Wooden logs with bottom and top logs over the center regions"; 0x0500296F "Too heavy a relief"; 0x05002A4C "Center wooden indent with outer frame higher"; 0x050028CC "Doesn't match at all, way too heavy pitting"; 0x05002914 "Too heavy of scratching / lighten"; 0x050028AB "Too heavy of a relief"; 0x05002A3B "Wooden frame with upper/outer frame on left/right"; 0x05002969 "Frame does not match actual frame in photo"; 0x050028A5 "Too heavy of a relief".
  - Not marked: 0x05002772, shown again in round 57.
  - The reworks: flat wood with a light grain (`cloth`) for the parquet, framed panels with their frames highest and
    the X-braces raised by `design:flip` over the plaster, poles one rect each, milder rock and plaster (`cracks`, `smooth`,
    `d=`), and the new `blue=K` turn raising black growth over brick. 2005's 0x05000DBA, 0x050010D0 and 0x050017C1 got rows
    of their own in `recipes-2005.tsv`; seven more 2005 pictures follow their End of Retail rows. Round 57 shows them.
- R57 (11-30, cards at 84c36a11): 31 cards (21 EoR, 10 2005), the last round's bad ones reworked. 29 good, 2 bad, reworked in 06906779.
  - Bad: 0x050028AB "Relief still too heavy"; 2005 0x05001CFA "Still too heavy a relief".
  - 0x050028AB came back twice, so it was started over: a smooth sandy wall whose mottle and flecks are paint, now `plaster`
    (`rock:cracks` had sunk every fleck). Round 58 shows it with its 2005 picture.
- R58 (12-01, cards at 06906779): 2 cards (1 EoR, 1 2005), 0x050028AB and its 2005 picture 0x05001CFA as plaster. 2 good, 0 bad.
- R59 (12-01, cards at 835f4c6c): 47 cards (40 EoR, 7 2005), new pictures. 35 good, 12 bad, reworked in 99b747f6 and 573b7952.
  - Fixed before review (835f4c6c): 0x05002A14, 0x05002A7C, 0x05002904 (like 0x050026FA), 0x05002917, 0x0500290B, 0x050028E7, 0x05001A9E (like 0x050027D3), 0x05002A64, 0x05002A37, 0x0500281B, 0x05001208 (like 0x05002693), 0x050028CA, 0x05002903, 0x05002A5F, 0x050028A7, 0x050028BD, 0x05002916 (like 0x05002914), 0x05002842, 0x05001D00, 0x05002972, 0x050027EA, 0x050027E9, with seven 2005 borrowers.
  - Bad: 0x05002EB9 "Relief doesn't match bricks - we had another very similar texture before"; 0x05002A37 "Too much pitting / relief"; 0x05001208 "Harsh relief line in the middle - this should be moss growing on top of brick pattern"; 0x05002A18 "Relief lines don't match natural stone outlines"; 0x050028BC "This has a large crack/hole in center - relief lines should match bricks better"; 0x05002951 "Relief lines don't match brick pattern at all."; 0x05002972 "Wooden frame and relief don't match"; 0x05002918 "Relief a little too harsh/deep"; 0x05002A34 "Too much relief"; 0x05002808 "This should be moss over stone - the top relief doesn't match at all"; 2005 0x05001016 "Relief doesn't match framing at all"; 0x050029D9 "Relief doesn't match brick" (marked just after the submit).
  - The reworks: 0x05002EB9 laid out brick by brick like its twin 0x05002EAA at half the course height; 0x05002A37 as plaster; 0x05001208 one shape with the mortar sunk and the grass raised (`rock:flip:ivy`); 0x05002A18, 0x050028BC and 0x05002951's stones traced as `rock`; 0x05002972 and its 2005 picture shaped from their own light and dark (`design:flip`), which follows the diagonal braces; 0x05002918 at half depth; 0x05002A34 like the passed 0x05002932; 0x05002808 as `masonry:ivy`; 0x050029D9's block courses one block per stone with its middle traced. Round 60 shows them.
- R60 (12-01, cards at 573b7952): 16 cards (11 EoR, 5 2005), the last round's bad ones reworked. 13 good, 3 bad, reworked in 9b8b240a.
  - Bad: 0x05002972 "Wood sections/frames should be above the plaster"; 0x050029D9 "Need to match the natural curves of stone about 2/3rds down"; 2005 0x05001016 "Wood sections/frames should be above the plaster - Match 0x05002972".
  - The reworks: a new `dark=K` turn raises what is darker than a part's middle (the timber frame and its diagonal braces) K proud of the pale plaster, with the straight frame as `:open` rects so they leave no crease; 0x050029D9's curved stone course two thirds down is traced with the stones above it. Round 61 shows them.
- R61 (12-01, cards at 9b8b240a): 3 cards (2 EoR, 1 2005), the last round's bad ones reworked. 3 good, 0 bad.

Outside the rounds: the large square dungeon floor paver 0x05002629 (cell 0x019E010A) passed review traced as rock
but looked too heavy in play, so it became a flat paver with a fine grain and narrow joints (11-22, f6b0baa6, in 0.5.3).

### Sand (2026-11-20, d297e694)

End of Retail's yellow sand 0x0500145D takes the new sand recipe (was auto plaster), grey sand 0x0500145F remade.
Rendered at the developer's view at Morntide 0x7E62 and the Yaraq desert; merged into pack 0.4.4 (141f440b). 2005's 0x0500145D (128 px) not redone.

### Ice gloss (2026-11-25, fb3931c3)

The ice pictures with no material were drawn matte (ground ice as snow). Ground ice 0x05001468 and 0x05001900, the ice cave's
0x05002473, 0x05002476, 0x05002477, 0x05002478, 0x0500247B and the ice dungeon's 0x0500280C, 0x0500280E, 0x0500280F,
0x05002810 take roughness 0.3 with no relief (`glaze=0.3`, the ground still flat as passed); the 2005 and 1999 ground copies
changed only their roughness. Pyreal's own ice surface kind and reflections are on its branch review/ice-sheen. Shown to the
developer as renders, not yet as a review round.

### Town Network (landblock 0x0007), rounds 1-3 (2026-12-04)

The Town Network's own walls, floors and ceilings, painted anew by `generators/townnet.py` and vaulted by
`generators/vault.py` on branch town-network. Its seven pictures (0x05002EA7, EA8, EA9, EAA, EAB, EAC, EB9) are drawn
only there, in 0x7E04 and in a few rooms of 0x5768, and are not in the 2005 or 1999 files. Every brick, flag and slate
is laid where the player's picture lays it. The flat ceiling 0x05002EAC is hidden in 126 cells and drawn as shallow
vaults of dark glazed tile (`[[variant.cell]]`, which needs Pyreal's remade cells); the retail ceiling still stops
the player.

- R1 (cards at 8a2e56be): six pictures, the vault tile and nine places. Good: 0x05002EA8, 0x05002EA9, the vault
  tile, eight places. Bad: 0x05002EA7, 0x05002EAA, 0x05002EB9 "The bottom brick row is getting too many grout lines";
  0x05002EAB "These are relatively uniform square slate tiles, and each tile should be at varied heights"; the
  fountain view "Make the starting room more of a dome - about 2m tall. Same hit box constraints though." Earlier
  notes before the cards: walls with "actual brick depth" as "actual weathered red bricks"; the vaults "only about a
  meter tall" and in "a dark tile". The bottom course had merged with the soldier course across the picture's edge;
  the edge is now a bed joint.
- R2 (cards at c1d3e4c9): the three walls, the inset slates, the hub's 2 m dome and four places. All good but
  0x05002EAB: "These tiles are irregularly slanted, so we should make each tile sorta randomly gradiated in one
  direction or another".
- R3 (cards at 75fb3cf1): 0x05002EAB with each slate sloping its own way, and two places. All good.

### Town Network hub planter, rounds 1-2 (2026-12-04)

The hub's octagonal dais (0x020018C5 in cell 0x00070144) made a planter on branch town-network-planter by
`generators/planter.py`: a soil ring under its sixteen topiaries and a shallow bed of low flowering plants in drifts of
four colours, one model laid over the dais (`[[variant.cell]]` with `hide = []`, which needs Pyreal's
review/tn-planter). The dais model and its slate top are unchanged, since both are shared with other dungeons.

- R1 (cards at 36f90941): five places, two close-ups and the plants' and soil's paint. All good but the east corner
  close-up: "Extend the dirt a bit more toward the edge so the trees are sitting in dirt. Let's also rework the bricks
  here to match the reworked bricks we have in the rest of the area."
- R2 (cards at 31dafa8b): soil to the dais's edge with a bare collar round each trunk (acd9b966), the dais's coping
  0x05002EB0 painted by townnet.py (fbd6727f; drawn only on this dais, placed 24 times), clumps cut to two leaning
  cards and one lying (2,744 triangles, from 3,648). All good.

### Town Network doorway arches, rounds A1-A2 (2026-12-04)

All 68 doorways of 0x0007 (each a square cut 3.33 m wide and 3 m tall) arched in brick by `generators/arches.py`
on branch town-network-arches, drawn through vault.py into the cells' `[[variant.cell]]` models: a segmental arch
(rise 0.6 m) of two rings of brick on edge on quoined jambs, 5 cm proud with rounded arrises, its underside running
38 cm into the passage. 62 open from a hall onto a passage; the three 0.5 m thick doorways of the lower floor get an
arch through the wall in place of their flat head 0x05002796 (drawn nowhere else in the Town Network). Collision is
retail's. The surround is one picture painted anew brick by brick, shared and mirrored on alternate doorways.

- A1 (cards at 44d6e28d): the surround picture and ten places. Good: the picture, both hall views, both faces of a
  thick doorway, the hub, the fountain, a side hall. Bad: the views from inside a passage (looking out, looking up,
  the corridor), "The roof arch should be brought in to align with the brick arch". Each arched passage's vault now
  takes the arch's curve, 5 cm above its underside.
- A2 (cards on the vault rework): the three passage views. All good.
- Triangles, vaults and arches together: 6,454 for the vaults alone, 13,194 in A1 (arches 11,948 before their
  minification pass, 6,740 after), 12,966 after A2.

### Town Network lighting (landblock 0x0007), 2026-12-04

Branch town-network-light. A room light (`[[variant.ambience]]` "The Town Network", by hand: ambient 0.38, between
0.65, core 2.5 m, flicker 2.5, sway 3 cm, the island's values) and 64 brass chandeliers, one at each bare ceiling lamp
under a vault (setups 0x02000361, 0x02000362, 0x02000365), drawn in the vaults' cell models by `generators/vault.py`
with `generators/chandelier.py` from Poly Haven's Chandelier_02 (CC0), thinned from 21,514 to 3,522 triangles.
The developer's notes while it was made: a chandelier "anywhere we already have a lighting source" shining on the
ceiling, "part of the base asset pack"; "don't need to hang so low", then "now too high", then "about half way".

- Light round 1 (cards at df41ef9c): ten places, three strengths of room light and the glare on the glazed tile. All
  good. All three strengths were marked good, so the proposed one (the island's values) stays. The glaze stays as
  it passed in round 1.
- Flicker (the developer: the candles and chandeliers should flicker, "pretty mild"; then "flicker but not sway",
  "0.5 a flame's"): rooms flicker 1.0 (was 2.5), sway 1 cm (was 3), lamps 0.5, the new `rooms.lamps` share from
  Pyreal branch review/room-lamp-flicker. The bare lamps never sway. Clips of now, 0.35 and 0.2 on the review page
  (round flicker1); the developer chose the value in chat.

### Town Network grand chandelier (landblock 0x0007), 2026-12-07

Branch tn-grand-chandelier. A grand gilt and dark iron chandelier from the hub dome's crown (8 m) over the fountain,
drawn in the dome cell 0x000701A7's model by `generators/vault.py` with the new `generators/grand_chandelier.py`, in
place of the Chandelier_02 that hung at the hub's centre lamp (0x02000365 in 0x00070144, which still lights it and
flickers). Made from code after the spirit of a Moscow metro hall chandelier the developer showed: rose with acanthus
leaves and beads, five chains (a painted cut-out picture on crossed strips), a 4.2 m ring of 15 candles, an upper tier
of 10, an open cage round the lamp so its light reaches the dome, a lower tier of 5 and a finial at about 3.9 m.
Worn gilt, rusty iron and chain pictures painted by the generator. The developer's notes while it was made: an
"even grander chandelier" with "multiple chains" and "15-ish candles along the ring"; "the plate at the top looks a
bit drab"; "make the chandeliers all look a bit more weathered" (the 63 Chandelier_02 brass pictures now tarnished
and grimed, glass kept clean); the candle cups "can't be seen well from the bottom", "the chain more of a texture",
"reduce ornament complexity".

- Round gc2 (page "Town Network Grand Chandelier", db review/gc2): the hub at the developer's camera, closer, eye
  level from the north corridor, under the dome, a weathered hall chandelier, and the triangle pass. All good.
- Triangles 36,058 (mockup) to 11,908: chains 6,960 to 20, candles 6,480 to 1,050, the rose's ornament 6,072 to 928,
  the rest 16,546 to 9,910. No coplanar faces in 01a7. vault.py's install now keeps other generators' cells (it
  dropped the planter's).


### Facility Hub entrance room and halls (landblock 0x8A02), 2026-12-10 to 2026-12-11

Branch facility-hub. The developer turned the first approach (repainting the hub's walls, `generators/facility.py`,
set aside and left out) into a remodel of the entrance room's models, then the two halls.

- Entrance room 0x8A020212, round e1 (page "Facility Hub Entrance"): the Town Network's casks (0x020000A5, now
  `blocks = ["0x0007", "0x8A02"]`); the corner torch 0x020001E5, table 0x0200011F and chair 0x02000121 built anew by
  `hub_furniture.py`; the door leaf 0x01002936 as retail's box with its painted iron raised in relief traced from
  0x05002AA8 (since undone, below); ivy and cave moss hanging from the walls (`hub_ivy.py`); the room lit by its own lamps
  (`[[variant.ambience]]` "The Facility Hub"). Passed on the developer's word in chat ("All look good").
- Halls, rounds h1-h2 (page "Facility Hub Halls", db review/h1, review/h2): round 1's resin, bone ribs and moss were
  turned down. Round 2: the west hall, its stairs and the west portal room drawn with the Olthoi hive's own surfaces
  0x080003F9 (walls, 4.6 m a repeat) and 0x080003FA (floors) from dungeon 0x0282's room 0x0282021A, chosen by the
  developer, with nothing modelled on top; the east side moss in patches and ivy, philodendron, creepers, vines,
  lianas and roots in clumps, leaves in eight tones. Growth by metres walked from each hall's start (70% at a hall's
  end, 88% at its stairs' foot, full at its room's far side); the rooms' upper halves and the halls' ceilings over
  them grow as the rooms, eased in over the hall's first 8 m. 16 spots, all good ("All look good").
- Triangles: west 252,225 over 47 cells, east 938,215 over 47 cells, the entrance's ivy 159,928; 1,329,254 vertices
  in all. Needs Pyreal's `extras.retail_surface_id` and Body/Drawn block change (review/facility-hub).
- 2026-12-11, branch hub-weld: as first merged (e0a936ec) every triangle had its own three corners, 7.1 million
  vertices, more than the 5.2 million Pyreal's whole vertex pool holds, so in the hub people's armour and some rooms
  were not drawn. The corners are now shared, stems and lianas take every other point with fewer sides, the surfaces
  keep 8% of their grid (was 15%) and the jungle leaves' outlines 16 points (was 20). Spots w0-er2 and the entrance
  rendered alike before and after; the hub uses 37% of the pool in game with the Steward whole.
- 2026-12-11, branch hub-overlay: the developer asked for the growth as layers over the stone rather than modelled
  ("not hundreds of thousands" of triangles). `hub_overlay.py` lays a close layer (moss east, the hive's surface
  west) and an outer one (ivy strands east, the hive's swellings west) over each polygon, whole metres where they
  cover or not and their share per corner where a front crosses; lianas hang as crossed cards. 94 cells, about 25,000
  triangles. Needs Pyreal's overlay materials (review/hub-overlay). Rounds r1-r3 rendered; waiting on the
  developer's look in game. The entrance room's ivy and hanging moss went the same way (`hub_ivy.py`, drawn into
  hub_posters.py's room model, kept clear of the frames): 248,504 triangles to 4,052 with the posters and papers.
- Later the same day, on the developer's word: the west portal level is floored wholly in the hive from the foot of
  the hall's stairs; its floor is now the Olthoi rooms' own (0x080003F9, picture 0x05002737, 4.6 m a repeat, as
  in room 0x0282021A), not 0x080003FA, their walls' picture. Both halls gained facing pairs of retail's wall torch
  0x020001E5, now one on each stretch of solid wall on alternate walls (staggered, 8 in all), as `[[variant.cell]]` `statics` (needs Pyreal's room
  statics). The entrance tables' papers are single sheets 2 mm or more apart, as stacked sheets flickered.
  The west side has a little of the Olthoi rooms' own air, as room 0x0282021A holds it: on the portal level a
  purple (0x02000819) or green (0x02000810) light in every other cell and the green mist (0x02000693) in every
  third, and the mist alone down the west hall's far half (8 lights, 9 mists).
- Fewer triangles, from the Props session's polygon check: the wall torch 0x020001E5 from 2,032 triangles
  (6,096 vertices) to 966 (1,318), with a far level of 457 past 9 m (collars, prongs, beads and turned parts with
  fewer points and sides; corners shared). Close up in the studio it looks as before.
- Lianas and standing plants as crossed cut-out cards, on the developer's word: lianas from where walls meet the
  ceiling (whole wall spans, a triangle's corner included) and all over the portal level's roofs, 0.5 to 0.8 m
  wide and up to 4.5 m long there; clumps of broad-leaved plants (`jungle_plants`, four in a picture) along the
  walls' feet; both start where the jungle is a fifth grown. About 470 lianas and 130 plants, 1,200 cards.
- The door's remodel undone, on the developer's word ("bring it back down to nothing more than the old shape and
  relief maps"): no stand-in for its leaf 0x01002936 any more, nor its code in `hub_furniture.py`. The door
  0x02000C9D draws retail's mesh with the base pack's relief, as before 0a6df224.
- Then, on the developer's word, the hive walls and ceilings took the Olthoi rooms' own surfaces too: walls
  0x080003FA (picture 0x05002738, 2.93 m a repeat) in both layers, ceilings 0x080003FC (0x0500273A, 5.0 m).
  Their 0x080003FB (0x05002739) is a strip for a wall's foot, hive fading to grey stone; tiled up a wall it
  banded, so it is left out.
- Open: the hive's edge shows the 3 cm grid up close (a soft fade would need a shader change); the north part of
  the portal level (0x8A020106-0110, 0114-0117) is reached by other stairs and is unchanged.
- Entrance room posters and papers, rounds p1-p2 (page "Facility Hub Posters", branch hub-posters, 2026-12-11):
  `hub_posters.py` draws three wartime recruitment posters into the room's one cell model with `hub_ivy.py`'s ivy
  (WE WANT YOU / TO JOIN THE WARDENS, PROVE YOU'RE READY / TALK TO A STEWARD, THE OLTHOI ARE LISTENING), each in
  a modelled mitred wooden frame hung on a wire from a nail, and clipboards, forms, notes and leaflet stacks on the
  two tables (the table model 0x0200011F unchanged). Lettering in a block alphabet drawn in `poster_ink.py`. Round
  p1 had printed silhouettes; for p2 the developer supplied generated pictures of the hub's Warden, Steward and an
  Olthoi (`generators/hub_posters/*.webp`, CC0, the developer's own) and asked for them as they are, not dot-printed,
  for wooden frames, and for PRUNE FOR VICTORY to be dropped. Passed on the developer's word in chat. Later the
  developer dropped the second WE WANT YOU by the door for THE OLTHOI ARE LISTENING, over the west barrel there. 248,504
  triangles with the ivy.

#### Overlay triangles and the entrance doorway (12-12)
- A stray moss triangle over the entrance door frame (preview.7, DLSS on NVIDIA): Pyreal main d7284a076 tells the overlay shade kinds apart mid-gap, and the pack no longer feeds it bare triangles. `hub_overlay.py` and `hub_ivy.py` kept both triangles of a square or quad when any point had share, so the other half was often bare at all three corners: 1,633 such triangles in 91 of the 95 hub overlay files in 0.5.10. Each triangle is now kept only if one of its own corners has share; none are left (24,670 overlay triangles, from 26,017).
- `hub_ivy.py`'s half-metre grid straddled the doorway (cleared at |x| < 1.9, grid at 1.5 and 2.0), so moss ran across the door frame into the opening, 2 cm off the wall. Grid lines now run on the doorway's edges and the torch corners' (|x| 1.9 and 3.75, 2.7 m up), with each edge itself bare. The halls render the same with Pyreal's fix; with an engine that interpolates overlays a hair low, pack main's stray triangles in the doorway and the east hall are gone. Not yet shown to the developer.

### Facility Hub level plates (landblock 0x8A02), 2026-12-11

Branch hub-plates, round p1 (page "Facility Hub Level Plates", db review/p1), `generators/hub_plates.py`. Retail's
green numbers are pairs of digit tiles (0x010028F9 1, F7 2, F0 3, F2 4; F5 5, F6 0) shared between rooms, so each
number is one plate in its room's model (`[[variant.cell]]` 0x8A0201DA, 01FD, 01AD, 018B, `hide = []`) and the six
tiles draw a speck hidden behind it in 0x8A02 alone (`[[variant.local]]`). The plates follow the Town Network signs:
a moulded frame, corner bosses and raised Cinzel numbers, 0.44 by 0.32 m on the wall where each pair stood, in
bronze (10, 15), silver (20, 25), gold (30, 35) and platinum (40, 45, on a dark blue field). Lowered metalness
(frame 0.6, field 0.3, raised work 0.7) lets each metal's colour carry in the hub's lamplight. 12 spots, passed on the
developer's word in chat ("These look good"). The round also showed an iron "Levels 15 to 40" plate over each lower
hall's mouth in the junction 0x8A02015E; the developer had them taken out ("we don't need those"). Triangles: 4,069
over the four rooms.

- After round 61 (12-01), 667 End of Retail pictures are walls, floors and ceilings drawn on no prop: 529 passed
  (98.6% of their drawn area), 26 automatic relief.py materials (0.01%) and 112 with no material (1.4%). The order:
  the automatic ones by area, then the ones with no material. 95 more are also drawn on a prop and go with their prop.
- 2005's own 0x0500145D sand (128 px) was never redone (see Sand).
- Every other relief.py material (3,468 in the 0.5 manifest, minus the reviewed set above) is automatic and unreviewed, including what the re-run remade.
- 2005 and 1999 pictures except the stand-ins named above; the 0.5 squash dropped tables/eras.tsv rows for pictures Pyreal swaps (drawn-as-eor).

### Violet rock void (2026-12-17 to 2026-12-18)

DreamWeave's Skeleton Vault (weenie 1008900, setup 0x020016A2) wears the violet dungeon rock through its object
description, which led here. On the developer's word the rock lost its relief and became a deep drifting void, named for
the Temple of Stirring Shadows (0x0045): the picture seen in layers below the surface, a near layer a foot down and two
far layers at no distance, each drifting its own way. `void_floor.py` writes the four blocks (`keep_retail_picture`
with `void_depth`, `void_drift`, `void_tile` and, on the walls, `void_rect` for the rock part alone). Pyreal draws them
once review/deep-void is merged; Dereth ignores the keys. Judged in game at the developer's report spots in 0x0045
(0x00450111, 0x00450101, 0x0045010F) against retail, and passed by the developer.

| Picture | Verdict | Made by | Commit |
|---|---|---|---|
| Violet rock floor 0x05002712 (about 200,000 m2: Stirring Shadows, the Black Spear temples, the Mausoleums and more) | void, 3 m a repeat | `void_floor.py` | 8de3cef9 |
| Violet rock ceiling 0x05002713 (about 174,000 m2) | void, 3 m a repeat | `void_floor.py` | 8de3cef9 |
| Violet rock wall 0x05002715 (trim at the foot) | void over the rock, trim kept on the surface, 2 m a repeat | `void_floor.py` | 8de3cef9 |
| Violet rock wall 0x05002717 (trim at the top) | void over the rock, trim kept on the surface, 2 m a repeat | `void_floor.py` | 8de3cef9 |

- relief.py's rows for the four pictures are `flat none` in `tables/recipes.tsv`, and their relief maps are gone.
- The vault's other pictures (the glyph tablet 0x0500138C and the gem lid 0x05002D41, both shared with other objects) were left as they are.

### Branches

All under `refs/archive/branches/` now; no relief branch or worktree is left.
- fix/room-relief fc2e3227 (also origin/fix/room-relief): rounds 1-24, in main.
- fix/relief-rerun 1c972a27 (= v0.4.0): re-run, ground, dungeon rounds 27-30; history in archive/relief-rerun-history 00df0844.
- fix-relief-rerun 205fe379: rounds 30-37 and the bracket, in 0.5.3 (838e3c80); fix-relief-next 838e3c80 is that release.
- fix/relief-38 2fd90b33 (rounds 38-42), fix/relief-43 4739cb1b (rounds 43-45, round 46's prep), fix/relief-46 0016adf2
  (the paver and crystal merges): in 0.5.4 (31edb14b).
- sand-waves d297e694: in archive/pack-history-2026-11-21 and main.
- fix/flagstone-grid 4a398cef: in archive/pack-history-2026-11-18, shipped in v0.3.

## 5. Every branch and tag, and where its work is

| Ref | Tip | Held | Where the content is now |
|---|---|---|---|
| main, combined | fbaee071 | 0.5 release: four squash commits a95f7082, 1e0b6b0f, 547c3224, fbaee071 | main |
| archive/combined-before-squash-2026-11-21 | b8d0607c | everything that went into 0.5, unsquashed (68 commits) | 0.5 |
| archive/pack-history-2026-11-21 | 141f440b | old main, 0.4.4: v0.4.0 plus sand-waves and trunk-taper | 0.5 |
| archive/pack-history-2026-11-18 | d8784515 | pre-squash 0.3: flagstone grid, books, iron doors, arms, robe sheen, eor-ground | v0.3.0 01eca88f |
| archive/main-before-room-squash | efe73ae0 | room relief rounds 1-11 | fc2e3227 |
| archive/room-relief-history | 47778c6b | room relief rounds 1-23, 26 commits | fc2e3227 |
| archive/relief-rerun-history | 00df0844 | re-run, ground, dungeon rounds 27-30 | 3784f487, v0.4.0 |
| v0.1.0, v0.1.1, v0.2.0, v0.3.0, v0.4.0 | 275d4c4d, 3c94fb6b, 89eeba1e, 01eca88f, 1c972a27 | releases | |
| origin/main (as last fetched) | 1c972a27 | 0.4.0 | |
| origin/fix/room-relief, fix/room-relief | fc2e3227 | room rounds 1-24 | main |
| fix/relief-rerun | 1c972a27 | as v0.4.0 | main |
| archive/branches/fix-relief-rerun | 205fe379 | relief rounds 30-37, the bracket | 0.5.3 (838e3c80) |
| archive/branches/fix/relief-38 | 2fd90b33 | relief rounds 38-42 | 0.5.4 (31edb14b) |
| archive/branches/fix/relief-43 | 4739cb1b | relief rounds 43-45, round 46's prep | 0.5.4 (31edb14b) |
| archive/branches/fix/relief-46 | 0016adf2 | paver 0x05002629, crystal and giant tree merges | 0.5.3 and 0.5.4 |
| fix/armor-relief | a6448419 | armour 3-4, clothing 1-5 | 0.5 |
| armor-relief-presquash | 420a824a | armour 1-2 unsquashed | same armour files as 6b7ec972 |
| armor-r3-presquash | 4d26ddbc | armour 3 unsquashed | same tree as 1cf20584 |
| era-props | 018f49fe | older-era plant models | 0.5 |
| era-props-trees | e318f41e | tree rounds 1-4, trunk fits | 0.5 (fits later dropped) |
| era-props-trees-sway | 51d3065d | four `[[sway]]` entries | 0.5 |
| tree-picks | c98a22b3 | keep picks, rounds 5-8 | 0.5 |
| tree-rollback-044 | 15ec42da | round 9 | 0.5 |
| tree-birch-044 | 703efe54 | round 10 | 0.5 |
| trunk-taper | d849fff5 | taper_trunks.py for 4BE, 12FF | 0.4.4, 0.5 |
| sand-waves | d297e694 | sand recipe | 0.4.4, 0.5 |
| prop-textures | 86ea9006 | prop rounds 1-4, drawn-as-eor | 0.5 |
| fix/prop-relief | 1c542739 | chest plates, stone head, boulder | 0.5 |
| fix/chest-retexture | ba8c3feb | chest.py | 0.5 |
| feat/statue-stone | e93132f2 | solids.py statue | 0.5 |
| feat/iron-door-sheen | 9cad3f77 | iron doors, softer | v0.3 |
| feat/book-relief | 5b75e0d0 | Academy books | v0.3 |
| feat/arms-sheen | 5979d0d7 | arms.py | v0.3 |
| fix/flagstone-grid | 4a398cef | flagstone grid | v0.3 |
| fix/robe-no-sheen | b0519de3 | Ethangar's Robe silk removed | v0.3 |
| (no ref) d5538422 | | ground-relief, 2026-11-14: EoR's own 20 ground pictures | v0.2 content; commit is unreferenced and can be garbage-collected |

None of the local branches holds work missing from 0.5 or an earlier release. The branches named as never
merged (feat/arms-sheen, feat/book-relief, feat/iron-door-sheen, fix/flagstone-grid, fix/robe-no-sheen,
armor-r3-presquash, armor-relief-presquash) were squashed into a release, so `git branch --merged` doesn't list them.

## 6. Where the full history lives

- Every pre-0.5 commit, with messages naming each id, round and note, is kept in the local repo under hidden refs
  `refs/archive/*` (`git log refs/archive/tags/pack-history-2026-11-21`; `git for-each-ref refs/archive` lists them).
  Each old branch's tip is `refs/archive/branches/<name>`.
- `tables/armor.tsv`, `tables/recipes.tsv`, `tables/recipes-2005.tsv`, `tables/drawn-as-eor.tsv`,
  `tables/retail-trunks.txt`, `pack/manifest.toml` and `pack/trees/` in this repo.
- The review pages, saved verdicts and surveys are kept with Pyreal's review notes.
