# Dereth Enhanced Environment Assets

This repository holds the assets, tools and releases of the Enhanced Environment art pack for
[Pyreal](https://github.com/jacobjohnston/pyreal). The pack adds new models, ground, materials,
moons and waterfalls. Pyreal draws them in place of the game's own, and carries the pack built in.

Releases are made for Pyreal alone. The sources and tools here are open for any other client to use.

![Holtburg with the Enhanced Environment pack: EZ-Tree pines and spruces, ground cover and relief ground](docs/screenshot.webp)

## What is in the pack

`pack/manifest.toml` lists every asset, what it replaces and who made it.

| Assets | Scripts | Folder |
|---|---|---|
| Shaped models: plants, mushrooms, palms, dead trees, embers, hay and the Town Network's clipped topiaries (there alone, `[[variant.local]]`) | `shapes.mjs`, `gen_pack.mjs`, `reshape.mjs`, `fit_trunks.py`, `foliage.py` | `pack/trees/` |
| Trees and bushes | `gen_pack.mjs`, `fit_trunks.py`, `taper_trunks.py`, `foliage.py`, `grey_needles.py` (the conifers' needle picture), then `scale_models.py` once on the trees it lists, then `slim_trees.py`, which draws the grown trees with fewer triangles, then `thin_trees.py`, which takes about a third of every tree's triangles from what shows least and mends the branch ends, then `twins.py`, which draws End of Retail's setups that build a pack tree or plant again under another id as that model, then `shadow_trees.py`, which bakes each tall tree a light solid shape for the sun's shadows alone (a level with `shadows_only = true` before its last) | `pack/trees/` |
| Boulders and rocks | `boulders.py` | `pack/trees/` |
| The holiday decorations: the Little Pine Tree, the Pile of Presents, the wreaths, the Holiday Lights and their strand, and the giant tree that stands in for one spruce from the day after Thanksgiving to December 30 (`[[variant.dated]]`) | `holiday.mjs`, through `gen_pack.mjs` | `pack/trees/` |
| The house and town pines (the Woodsman's stall by Holtburg): the pack's own small forest pine, snowy or green, copied at retail's size, the snowy ones green away from the snow (`[[variant.bare]]`) | `gen_pack.mjs` (`RESIZED`) | `pack/trees/` |
| Cactuses | `cactus.py` | `pack/trees/` |
| The sea anemones' pictures, drawn on the game's own anemones | `anemone.py`, after `gen_pack.mjs` | `pack/materials/` |
| Ground cover | `gen_pack.mjs`, then `clump_cover.py`, then `foliage.py` | `pack/trees/` |
| Relief materials for walls, floors, roofs, rock, carved stone, wood and books | `relief.py`, `masonry.py`, `recipes.py`, `split.py`, `fallback.py` | `pack/materials/` |
| Rock materials | `rockgen.py` | `pack/materials/` |
| Ice | `ice.py` | `pack/materials/` |
| The crystal creatures as clear crystal in their own colours: the shards and the cistern pillars | `crystals.py`, after `relief.py` | `pack/materials/` |
| The Virindi chests (the Singularity Trove, Directive's Cache, Master's Holding and the rest) as clear crystal that glows in each chest's own colour, without relief; the dungeon statics of the same model keep their relief | `virindi_chests.py`, after `relief.py` | `pack/materials/` |
| Iron that shines: the doors' iron leaves and frames, and the iron bands and hinges on wood, each with a metal map where wood and iron share a picture | `iron.py`, with `relief.py` | `pack/materials/` |
| The Bottle of Crystal Champagne painted anew in place of End of Retail's dark pictures: green glass, silver foil, a black collar with a gold seal, and a gold oval frame round a plaque lettered "Dom Pyrignon, Vintage P.Y. 10", with relief and a clear map (the foil, seal and frame metal) from the same shapes | `champagne.py`, after `relief.py` | `pack/materials/` |
| The Cove Apple Wine bottle painted anew in place of End of Retail's dark brown pictures: apple-cider glass with soft highlights and a crinkled silver foil over the neck, with relief and a clear map (the foil metal) from the same shapes | `cider.py`, after `relief.py` | `pack/materials/` |
| The painted cabinet's front and side and the game's two bookshelf pictures (the wooden bookcase and the stone-framed bookshelf, which paint the same books) shaped by hand over the player's own pictures: shelves set back behind the frame, every book rounded and placed where the picture paints it, standing, leaning or lying, and the wooden frame's grain, bolts and iron corner plates | `shelves.py`, after `relief.py` | `pack/materials/` |
| The Town Network's fountain there alone (`[[variant.local]]`): AlejandroCossi's "Outdoor two-tier stone fountain" (credited below) at retail's size and stone tone, its bowls hollowed to hold aqua still water, and a spout at each of its notches pouring into the basin below | `fountain_y.py` | `pack/fountain/` |
| The Town Network's wooden bookcases built anew there alone (`[[variant.local]]`): retail's outer box kept, three shelves open through to the other side, every book a solid book with a rounded spine, covers and pages, standing, leaning or lying where the game's picture paints one, in leather, gilt, stained wood and iron painted from code | `bookcase.py` | `pack/bookcase/` |
| The Town Network's grand chandelier hung from the hub's dome over the fountain, drawn in the dome's own model (`[[variant.cell]]`): a gilt ceiling rose of acanthus leaves and beads, five iron chains to a great dark iron ring of fifteen candles with gilt edges, drops and scrolls, an upper tier of ten candles, an open gilt cage round the hub's lamp, a lower tier of five candles and a finial, in worn gilding and rusty iron painted from code | `grand_chandelier.py`, through `vault.py` | `pack/cells/0007/` |
| The Facility Hub's entrance room there alone (`[[variant.local]]`, `[[variant.cell]]`): the Town Network's casks; the table, chairs and corner torches built anew in oak and hammered iron; ivy and cave moss hanging from the walls, laid over the plaster as layers clear of the posters | `hub_furniture.py`, `hub_ivy.py`, `tn_furniture.py` (the casks) | `pack/hub_furniture/`, `pack/cells/8A02/` |
| The Facility Hub's two halls turning toward where they lead, on down their stairs and into the portal rooms below, laid over the stone as thin layers with their own depth (`[[variant.cell]]`, glTF `extras.coverage` and `extras.height`): west, the Olthoi rooms' own walls, floors and ceilings from the player's files (`extras.retail_surface_id`) in two layers; east, moss close over the stone, ivy hanging in strands, and lianas and broad-leaved plants as cut-out cards, lianas hanging all over the portal room's roof; each place grown by how far it is to walk from the hall's start; the west portal level floored wholly in the Olthoi rooms' own floor; retail's wall torch down both halls, staggered, and a little of the Olthoi rooms' own purple and green light and mist on the west side (`statics`) | `hub_overlay.py`, with `hub_halls.py`'s growth, from a dump of the block's polygons | `pack/cells/8A02/` |
| The Facility Hub's level plates there alone (`[[variant.cell]]`, `[[variant.local]]`): each number one plate in the Town Network signs' style, its metal rising with the levels from bronze through silver and gold to platinum, where retail's two digit tiles stood; retail's tiles hidden behind them in the hub | `hub_plates.py`, from the same dump | `pack/cells/8A02/` |
| The iron chest painted anew in each era: its sides, lid and lock plate at four times retail's texels, laid out as retail's so its picture coordinates fit, with bands, rivets, hinge scrolls, lid rings and rust, and relief in millimetres from the same shapes | `chest.py` | `pack/materials/` |
| The five crafting forges (Lockpick, Fletching, Salvaging, Cooking and Alchemy) built anew as dwarven forges in retail's outline and size: granite blocks, fired brick, hammered iron and bronze, grey-green stone brick, oak, glowing coals, a green brew, an oven door and two bronze plaques, their shapes from measurements and their pictures from code | `forges.py` | `pack/forges/` |
| The Trunk of Bones built anew in retail's outline and size: a black iron trunk with its lid off, a skeleton sinking in its gold with its hands out, and a heap of coins either side with crowns, scepters and cut stones. The iron is the iron chest's painted pictures, the bones are the Skeletons', and the coins and the crowns are painted in code with their own relief | `trunk_of_bones.py`, with `skeletons.py`'s bones and `chest.py`'s pictures | `pack/trunk_of_bones/` |
| The Police Box, the 2005 files' own rare visitor, in the game's outline and size: thedocinabox's "TARDIS" (credited below) laid again in 562 triangles from its own measurements, its panels in the normal picture, repainted deep blue with light wear, its windows lit white and its lamp gleaming blue, each lighting what stands near | `police_box.py` | `pack/police_box/` |
| The Exploration Markers built anew in retail's outline and size: the globe of Auberean over a five-sided stand of stone, iron and green copper, with glowing runes and gems, a dragon dish, two gold rings and a circle of floating runes. Their moons are painted from the pack's own Alb'arel and Rez'arel, and the shapes come from measurements and the pictures from code | `exploration_marker.py`, after `moons.py` | `pack/exploration_marker/` |
| The black stone spires (in Aerfalle Keep and other dungeons, and the Graveyard) built anew as clusters of basalt columns in retail's outline, column heights, lean and colour: each column a stack of drums split by cross-joints, shifted and turned a little, with chipped edges, spalled joints and a broken top, its base closed and set below the floor retail left it over. A rough, crumbly face with a soft sheen on its raised stone, chisel bands, cracks, gas holes and dark mottling painted from code, as dark as retail draws them | `basalt_spires.py` | `pack/spires/` |
| The cave reed clump painted anew in every era: dry reed blades in olive, ochre and rust at four times retail's texels, drawn from curves with smooth edges, its cut-away ground in its blades' colours so no dark rim shows | `reeds.py` | `pack/materials/` |
| The wooden double door's leaf with relief, roughness and a metal map at four times retail's texels: its bevelled edge, grain, two scrolled iron hinges and a ring pull, metal only on the iron, over the player's own picture | `door.py`, after `relief.py` | `pack/materials/` |
| The caster orbs drawn round: each orb's own mesh from the player's files cut finer, the points of its ball laid on a true sphere (or, for an orb turned on its axis, a smooth lathe through its rings), within 400 triangles, keeping its pictures, texture mapping and retail surfaces | `orbs.py` | `pack/orbs/` |
| The Rolling Ball of Death (Rolling Death's four elements, the Ball of Fire) drawn round: its own sphere from the player's files cut finer, its points laid on a true sphere, 320 triangles, keeping its picture, texture mapping and retail surfaces, so each element's palette still tints it | `balls.py` | `pack/balls/` |
| Arms and armour that shine: blades, mace heads, gilt guards, grips, the heater shield and the Training Academy's two suits of plate, each with a metal map where steel or gold share a picture with leather | `arms.py`, with `relief.py` | `pack/materials/` |
| Armour and clothing worn by players, part by part from each picture's palette: quilted and plain leather, studs, buckles, chain, scale and plate, with a metal map for the metal parts. The 2005 files' own suits have their own maps (`tables/armor-2005.tsv`). Each picture's maps are kept at half size where its relief holds no finer detail | `armor.py`, then `halve.py` | `pack/materials/` |
| The K'naths as cut gems: a faceted crystal slab of the retail slab's size for each K'nath, drawn with the K'nath's own colour or picture as clear, sparkling gem, the dark ones smoky, the glowing light some K'naths and the K'nath Mother carry inside shining through (see Bodies drawn with the retail surface) | `knath_crystals.py` | `pack/knath/` |
| The casinos' Wheel of Fortune (and the Wheel of Knowledge) as a lit sign of stone and crystal in retail's outline, loosely a roulette wheel, on retail's three parts so the star still turns: a stone stand in retail's horned form holding the sapphire picker, the star's eight points glowing ruby and emerald meeting in the middle, glowing crystal rods along the stand's bowl and each point, crystals flashing on the tips, small crystals along the bowl's rim blinking by turns, and coloured lights round it | `casino_wheel.py` | `pack/casino/` |
| Gelatin and the Gumdrops as soft jelly: Gelatin a rounded jelly mould of the K'nath slab's size, drawn for its weenie alone, and the Gumdrops sugar-coated gumdrops of the retail gumdrop's size, both in the creature's own colour, wobbling as they move; L'il Pat of Butter a soft, satin pat of butter in butter's own yellow, wobbling the same way; and the Gummy Ursuin its own parts made of red gummy gel | `jellies.py` | `pack/jelly/` |
| The casino's golden chests (Monty's, Arshid's and Gan-Zo's Golden Chests and the Grand and Exquisite Casino Chests) built anew in polished gold at the retail chest's size: a moulded plinth on bun feet, fluted corner columns, chased scrollwork plaques with ruby and emerald bosses, ring handles, a domed lid with studded ribs, a crest, beads, a sapphire on its hasp and a diamond on its front drawn as the diamond golems' gem, red velvet inside, and a sun lock plate from the developer's generated sun picture. The lid is its own part, so the chest still opens (see Bodies drawn with the retail surface) | `casino_chest.py` | `pack/chest/` |
| The game's wooden doors built anew in retail's outline and size, each leaf still swinging on retail's hinge: the dungeon double door and its stone arch frame (which the prison door shares), the Aluvian house doors and the Arwic gate, in weathered painted oak in each door's own retail tone, shaded round its iron, with a kick band, a ring knocker with a round domed back plate, and a strap hinge cut from the developer's generated hinge picture, its disc and bar raised on plates with a domed boss, a rounded rod through three collars and a half-barrel knuckle | `wooden_doors.py` | `pack/doors/` |
| The Colosseum, Gauntlet, Sealed, Forge and Sealed Treasury Vaults built anew in retail's outline: weathered triangle-cut stone with sunken dirty white grout, its courses running on round every corner, a knot medallion above and below a framed glyph plate and one on each side and the back, all painted from code in the game's colors, with a door that still opens. Behind the door Pyreal draws a hall with pillars, an altar and a red crystal standing six metres deep (glTF `extras.vista`), and a client that knows none draws a flat picture of it | `colosseum_vault.py` | `pack/colosseum_vault/` |
| The game's wooden dungeon stairs built anew at retail's tread heights: thick timber treads with rounded, worn noses over set-back risers, their ends shod in riveted iron plates, the wood and iron painted from code in the game's colours | `wooden_stairs.py` | `pack/wooden_stairs/` |
| The game's two wells built anew as one family, the open one and the roofed one: a round curb of rough field stone laid in courses, where the game's has six sides, under eight worn capstones, with still water that mirrors the sky, the roof and the shaft's stones; the roofed one has two oak posts in iron shoes, braces, and a roof of three broad boards a side, all painted from code in the game's colours | `wells.py` | `pack/wells/` |
| Stone for surfaces with no picture: the Bael'Zharon statues' dark red, chiselled, laid along the world's axes over the surface's own colour; and the clear ice round the Frozen Gearknight | `solids.py` | `pack/materials/solid/` |
| Fine-detail grit tiles | `grit.py` | `pack/grit/` |
| Obsidian ground | `obsidian.py` | `pack/ground/` |
| Moons | `moons.py` | `pack/sky/` |
| Waterfalls modelled ahead of time: where the water of each fall goes, worked out on the land in the player's own copy of the game | The client's `engine-view --bake-falls` | `pack/falls/` |
| Lights | By hand | `pack/manifest.toml` |
| Ambiences: the Graveyard's purple-black sky and purple candles round its gravestones, in place of the original's spinning domes, and the Town Network's and the Facility Hub's rooms lit by their own lamps (see Ambiences) | By hand | `pack/manifest.toml` |
| Aerfalle Keep's furniture built anew in retail's outline: bookcases, crates, the bed, red crystals, the vat in staved oak with the game's water, the lectern, the bench, stool, desk, tables and chair, and the rope bridge, wooden bridge and the bridge of one of each, with round three-strand ropes and tarred posts | `aged_furniture.py` | `pack/aged/` |
| The game's candles and candle holders built anew on their own designs, each candle with modelled wax drips | `candles.py` | `pack/candles/` |
| The stone fire bowl and the iron braziers built anew in retail's outline, their coals glowing, the braziers lit by ember lights over their coals in place of the game's lamps, the triple brazier hung by its chain | `braziers.py` | `pack/braziers/` |
| Aerfalle Keep's black stone gateway in the basalt spires' stone, on retail's corners with chamfered edges | `gateway.py` | `pack/gateway/` |
| Aerfalle Keep's books and scrolls, iron fire pot, crystal shard, mana shard in gold straps, and wall lever (part by part, so its arm still swings) built anew in retail's outline, with parchment, handwriting and every other picture painted from code | `aerfalle_misc.py` | `pack/aerfalle_misc/` |
| End of Retail's road: the client still draws the road's own picture, under a height and normal generated with Gemini from it (`generators/road/gemini.jpg`), made to tile | `road.py` | `pack/materials/eor/` |
| The magma picture worn by the Rolling Ball of Death, the Elementals and the Guardian of the Monolith: the client still draws the game's picture in each element's palette, under a height and normal generated with Gemini from it (`generators/magma/gemini.jpg`), made to tile, and its veins glow in that palette's colour | `magma.py` | `pack/materials/` |
| Holtburg's outside walls (stone, brick, timber frames, planks, thatch and carving, 41 pictures): the client still draws each wall's own picture, under a height and normal generated with Gemini from it (`generators/walls/`, the height and normal only), made to tile | `walls.py` | `pack/materials/` |
| The tuskers, the Tusker King and the snow tuskers (53 pictures): the client still draws each picture in the creature's palette, under a height and normal generated with Gemini from it (`generators/tuskers/`), with a metal map for the steel plates, studs and rings and a roughness for each kind of part, told by the picture's palette | `tuskers.py` | `pack/materials/` |
| What the other monsters and their shields and painted weapons are made of, part by part (`tables/monsters.tsv`): steel plate, mail, gilt, leather, cloth, fur, horn, bone and hide, each with its own roughness and the relief of the picture's own shading, and a metal map where a picture has metal; the client still draws each picture in the creature's palette | `monsters.py` | `pack/materials/` |
| The models with no far picture, one by one (`tables/near-only.tsv`): flowers, ferns, brush, small stones and cloth, which Pyreal draws near the player alone | `near_only.py`, after the generators that write models | `far` in `pack/manifest.toml` |
| The walls whose outside corners Pyreal's Natural Edges rounds, picture by picture (`tables/rounded-walls.tsv`): stone, brick, rock and plaster, without the timber, roofs, windows and cloth | `rounded_walls.py`, after the generators that write materials | `rounds` in `pack/manifest.toml` |
| The snowmen built rounder, part by part, so their motions still move them: snow balls, coal eyes and buttons, carrots, pipes, hats and stick arms, for the creatures, the village people, the house items, the masks and the melted snowman. The client draws the game's own pictures on them | `snowmen.py` | `pack/snowmen/` |
| The rock golems' ten shapes built anew as broken boulders, with flat fracture faces, ledges and chipped edges, in the outline and places of the game's, so their motions still move them: the granite, iron, gold, platinum, pyreal, copper, mud, sandstone, limestone and coral golems, the Burning Sands golems, and the Magma, Fire, Repair and Smithing golems, whose own ten parts take the same shapes. The client draws the game's own pictures on them, and the magma pictures' cracks glow | `rock_golems.py` | `pack/rock_golems/` |
| The penguins built rounder, part by part, so their motions still move them: every penguin creature and pet, the holiday pack doll, the two masks, and the beak and wing. The client draws the game's own pictures on them, in every color | `penguins.py` | `pack/penguins/` |
| The Skeletons' skulls made anew a little larger than the game's, near and far shapes, from danielmclogan's model (see Credits), on plain, colored and armored Skeletons whose other bones are the game's. All their bones wear a bone picture generated with Gemini (`generators/skeletons/bones.jpeg`) in the game's layout, its plain bone painted by the script, with a tinted copy for each color of Skeleton. The loose skulls of every world are the same skull in the model's own painting (`generators/skeletons/painting.jpeg`), toned, with teeth painted on | `skeletons.py` | `pack/skeletons/`, `pack/materials/0x05002B9C_*` |
| The tentacles, tendrils and eye stalks built round, part by part, so their motions still bend them: the Slithis kind and the elemental tentacles, the Pumpkin Vine, T'thuun's with their amber eyes standing out, the Iorik's of bone (and the loose bones and the Bone Door's), and the Sath'tik's knotted vines. The client draws the game's own pictures on them | `tentacles.py` | `pack/tentacles/` |
| The Olthoi grubs, larvae and eggs built rounder, part by part, so their motions still move them: overlapping shell plates over soft flesh, the older grub in soft rolls, and the egg with a curled grub inside. The client draws the game's own pictures on them | `olthoi_grubs.py` | `pack/olthoi_grubs/` |
| The pumpkins built full and ribbed, with grooves, dimples and curling stems: the Pumpkin Lord and King part by part, so their motions still move them, the Pumpkin Kin, the scarecrows' heads, the jack o' lanterns, the Majestic Pumpkin, the pack doll's head, the Pumpkin Shield and the marshmallow. Their rind, woody stem and nine carved faces are painted from code, the faces at outlines traced from the game's (`tables/pumpkin_faces.json`) | `pumpkins.py` | `pack/pumpkins/`, `pack/materials/` |
| Aerfalle Keep's giant stone head on retail's mesh, its face modelled finer from a height map, wearing pictures generated with Gemini (`generators/giant_head/gemini.webp`) in the game's colours | `giant_head.py` | `pack/giant_head/` |
| Aerfalle Keep's stone furniture built anew in retail's outline with chamfered, worn edges: the settee, the plinth, the arch bracket, the throne and both altars, in pictures generated with Gemini from the game's (`generators/aerfalle_furniture/`) in the game's colours | `aerfalle_furniture.py` | `pack/aerfalle_furniture/` |
| Aerfalle Keep's torch sconce, 6 m stone pillar, small dolmen, font and fountain on retail's meshes, wearing stone pictures generated with Gemini (`generators/aerfalle_stone/`), the water drawn as the game's water | `aerfalle_stone.py` | `pack/aerfalle_stone/` |
| The destroyed portals' platform (the carved disc and its green, red and blue obelisks), the bare disc and the tall and dungeon obelisks on retail's meshes, wearing glossy stone pictures generated with Gemini (`generators/portal_platform/`) in the game's colours | `portal_platform.py` | `pack/portal_platform/` |
| Aerfalle Keep's tattered banner and hanging chain, wearing pictures generated with Gemini (`generators/aerfalle_gemini/*.jpeg`) in the game's colours | `aerfalle_gemini.py` | `pack/aerfalle_gemini/` |
| Aerfalle Keep's mossy sandstone spire on retail's shape, its edges worn, and the hood on its head sculpted from retail's key points as one closed shell of stone 3 cm thick | `sandstone_spire.py` | `pack/sandstone_spire/` |
| The Lady of Aerlinthe's Ornate Chest built anew in retail's outline: iron panels set in between corner posts, a rim and a base band, a five-sided lid with straps and lips, and four sapphires on the lock plate, wearing pictures generated with Gemini (`generators/ornate_chest/`) in the game's colours, the turquoise as polished stone and the rest as metal. The lid is its own part, so the chest still opens | `ornate_chest.py` | `pack/ornate_chest/` |

Every model then goes through `quantise.py`, last of all, after the scripts above. It stores
positions, normals, picture coordinates, colours and indices as smaller integers, and moves no
point more than a millimetre. A second run changes nothing. The tree, plant and rock scripts read
and write the models as floats, so run `quantise.py pack` again after any of them. The scripts that
write a model whole (`forges.py`, `signs.py`, `tn_furniture.py`, `vault.py`, `planter.py`,
`fountain_y.py`, `hub_overlay.py` and those that write through them) quantise it as they write it.
`build.py` refuses a model whose normals are still floats, except a body with a skeleton (the
jellies and the K'nath crystals), which `quantise.py` leaves as it is.

The same scripts pass each model through `lean_pictures.py` as they write it, so its pictures take
less room on the graphics card. A metal-rough picture that is one value everywhere becomes the
material's metal and roughness factors. An occlusion picture that is white everywhere and a normal
picture that is flat everywhere are left out. An occlusion picture beside a metal-rough picture of
its size goes into that picture's unused red, and both name it. A picture over 1024 texels a side is
shrunk to 1024 on its longer side, except the giant head's (`giant_head/`); `gen_pack.mjs` shrinks the
pictures it copies the same way. `lean_pictures.py pack` does the same over the whole pack, and a
second run changes nothing.

Each model and material names the fingerprint of the original record it was made from, so a client
drawing an older era's files draws it only where that era's record is the same. Run
`pyreal-art fingerprint pack --dat-dir <your end-of-retail files>` after any of the scripts above.
It writes the fingerprint of each entry that has none, read from your own files. A fingerprint is
a fact about the original, as an id or a size is: a short hash of a picture's light and dark, or of
a model's part sizes. The plants (`gen_pack.mjs`) say `draws_on = "any"`, so every era draws them.
The few made for 1999 and 2005 plants and trees that end of retail drew another way under the same ids
say `draws_on = "matching"`, and their fingerprints come from the 2005 files, so end of retail keeps
its own.

### Variants

The Dereth client reads each id once in `[[model]]` and `[[material]]` and ignores fingerprints, so
those tables hold one entry for each id, the first listed. For a material that is end of retail's.
For the six trees end of retail builds another way under the same ids, it is the 1999 and 2005 tree,
which Pyreal also draws where an era's files hold no record of the id. Every other entry for the same
id, another era's tree or picture or a golem's or crystal's picture in another palette, goes under
`[variant]`, as `[[variant.model]]` with its `[[variant.model.lod]]` tables, or `[[variant.material]]`.
The entries there are written exactly as in the main tables. Dereth doesn't read `[variant]`. Pyreal
reads the variants after the main tables, as if they were listed after them, so it draws the same
entry for each record in every era, and an id's entries share the card (the far picture) of the last.

`generators/variants.py` keeps the manifest that way. The Python generators read the manifest
through its `flat()` and write it through its `settle()`, which moves each repeat under `[variant]`,
`gen_pack.mjs` writes an id's later rows there itself, and
`python3 generators/variants.py pack/manifest.toml` settles the manifest after any other edit.
`build.py` refuses a manifest that lists an id twice in `[[model]]` or `[[material]]`, which
Dereth would refuse whole.

### Looks

An object may have several looks. A `[[variant.look]]`, with its `[[variant.look.lod]]` tables and
written as a `[[model]]` is, is another look for the objects an entry of its id and fingerprint
draws. Pyreal draws each object as one of the looks, the same one every time: a server's object by
its id, a static by where it stands. Dereth, and Pyreal before 0.4.1, read no looks and draw the
entry. `variants.py` keeps every look under `[variant]`.

The treasure pile some creatures leave instead of a corpse (0x02000EC4) has six looks: a crown
hoard, coins run out of a tipped goblet, a casket tipped onto its front, two leather purses, a
burlap sack and a dropped rucksack.

A `[[model]]` or look may name `least_scale`, the least scale a server's object is drawn at in it.
The treasure pile's looks name 0.8: the server sets a creature's pile at 0.4, so Pyreal draws it at
twice that, while the "Treasure" housing item (1.0) and Doriathazaar's Horde (1.2) keep their size.
Dereth and older Pyreal draw it at the server's scale.

The materials for the 1999 and 2005 files are in `materials/1999/` and `materials/2005/`. They are
made from those files' own pictures where no material made from end of retail's pictures matches
them. `tables/eras.tsv` lists those pictures. `tables/drawn-as-eor.tsv` lists the rooms' pictures
and the props Pyreal draws with end of retail's own art beside an older world, and the older
materials the pack leaves out for them; Pyreal checks it against its own lists when it packs this
pack, and `build.py` refuses a material it leaves out. A picture with no relief has no material
either: the client draws it as retail does. To make them again:

```bash
pyreal-art pictures <a list of the era's pictures in tables/eras.tsv> --dat-dir <that era's files> --out <folder>
python3 generators/relief.py <folder> pack --survey <pictures.tsv> --into 2005
```

`--into` names the era, and the run replaces that era's materials alone. Each material names its
picture's fingerprint, which `pyreal-art pictures` writes beside the pictures.

End of retail's own ground is made the same way, in `materials/eor/`: the survey sees only what
models draw, so the terrain pictures no surveyed material covers are listed in `tables/eras.tsv`
as era `eor`, marked `ground:<recipe>`. Their maps are 512 texels, with a fine grain from the
ground recipes (grass, soil, sand, snow, stony) laid over each picture's own forms. Make them with
`--into eor` from end of retail's files, with no `--survey`. The 1999 and 2005 worlds lay end of
retail's ground pictures, toned toward 1999 by the client's Ground Coloring, so they take these
too and have no ground of their own.

A change to relief is checked against the maps it replaces before it is kept:

```bash
python3 generators/check_relief.py <the player's pictures> <old pack folder> <new pack folder> [--sub 2005/]
```

It says, for each picture, whether the new height is no worse than the old: its joints and cracks
lie on the picture's own lines as well as before, it dips no more where the picture is plain, and
it is flat only where the old height was clearly broken. `generators/refit.py` refits the rock and
masonry rectangles of hand recipes whose maps blotch smooth stone and plaster.

The waterfall models are made by Pyreal's `engine-view --bake-falls <file>`, run at each place on
End of Retail's files.

Every script is in `generators/`. Each one describes its own use at the top of the file.

### Dated stand-ins

A `[[variant.dated]]`, with its `[[variant.dated.lod]]` tables and written as a `[[model]]` is,
stands in for the one object of its id placed in landblock `block` within `within` metres (2 unless
named) of `at` (block metres east and north), on the days from `from` to `until` by the computer's
own clock. A day is `"MM-DD"`, or a month's nth weekday and days after it: `"11-thu-4+1"` is the
day after the fourth Thursday of November, the day after Thanksgiving. Its own
`[[variant.dated.light]]` tables, written as `[[light]]` is without `object`, light that object
alone. Pyreal 0.4.1 reads them; Dereth, and Pyreal before it, draw the object as usual all year.

An object has one `[[light]]` in each place. Several lights for one object, each written as
`[[light]]` is, go under `[variant]` as `[[variant.light]]`; a light may name its own `colour`
(linear red, green and blue) beside its `kelvin`. Pyreal 0.4.1 draws an object's several lights in
place of its one, in their colours; readers before it draw the `[[light]]` alone, by its kelvin. A
model's material may glow with glTF's `emissiveFactor`, which readers before 0.4.1 leave dark: the
Little Pine Tree's and the giant tree's bulbs glow in five colours and light round them in theirs.

From the day after Thanksgiving to December 30, the great snowy spruce by the Giant Snowman
(0x020012FB at 0x72D2) is drawn dressed for the holiday, the pack's own spruce with balls, bulbs
and tinsel beside it in the same files, its crown carried down its trunk and filled where it grew
thin, with thirty-five coloured lamps of its own spread evenly over its crown and a yellow one in its star.

### Bare-land looks

A `[[variant.bare]]`, with its `[[variant.bare.lod]]` tables and written as a `[[model]]` is, is drawn
in place of its id's entry for a static or scenery object standing on land that is neither snow nor
ice. Pyreal 0.4.1 reads it; Dereth, and Pyreal before it, draw the entry everywhere. The Small and
Large Pine Trees keep their snow at Frost Haven and are drawn green at the Woodsman's stall by
Holtburg and in Glenden Wood.

### Local stand-ins

A `[[variant.local]]`, with its `[[variant.local.lod]]` tables and written as a `[[model]]` is, is
drawn in place of its id's entry, or the game's own object, for a static (a dungeon room's, a
landblock's or its scenery) or a server's object placed in one of its `blocks` (`["0x0007"]`);
everywhere else the object is drawn as it would be. It needs no other entry of its id. Pyreal reads it from 0.5; Dereth,
and Pyreal before it, draw the object as usual everywhere. The Town Network's remade furniture is
written this way, so the same bookcase elsewhere keeps its own look, and so are its name signs.

### Local materials

A `[[variant.local_material]]`, written as a `[[material]]` is, is drawn on its pictures in the rooms
(dungeon and building cells) of its `blocks` (`["0x8A02"]`); everywhere else, and on objects, the
pictures are drawn as they would be. It may share a picture with a `[[material]]`, but not with
another local material for one of its landblocks, and names no palettes. Pyreal reads it from 0.5;
Dereth, and Pyreal before it, draw the pictures as usual everywhere. The Facility Hub's walls and
floors are written this way, so the same pictures keep their look in other dungeons.

### Bodies drawn with the retail surface

A `[[variant.skin]]` is a body drawn in place of a setup's parts whose glTF materials name the setup's own
surface (`extras.retail_surface`, `extras.retail_part`) and say what it is made of (`clear`, `refraction`,
`gloss`, `glow`, `solid`, and `sparkle` for a cut gem's flashing facets), so the body keeps each creature's
colour or picture. Any pack model's material may instead name one of the game's surfaces by its id
(`extras.retail_surface_id`, `"0x08..."`), drawn with the pack's material for its picture; the Facility Hub's halls
draw the Olthoi hive's walls this way. A body's materials may instead carry pictures of their own, as the casino's golden chests do. Pyreal reads it from 0.5. A row may name the weenies it is drawn for alone (`weenies`) and make the body soft (`jiggle`:
`stiffness`, `damping`, `lean`, `twist`); a material may coat it in sugar (`sugar`). Dereth and Pyreal before 0.4.1 don't read `[[variant.skin]]` and draw the setup's own parts.
`generators/variants.py` keeps it under `[variant]`, and `quantise.py` leaves a body with a skeleton as it is.

A `[[variant.matter]]` keeps a creature's own parts and animation and draws its surfaces made of something else,
in the same words (`clear`, `refraction`, `gloss`, `glow`, `sparkle`, `sugar`), and a `colour` (`"#RRGGBB"`)
it is drawn in instead of its pictures, for a setup and, where it names
them, some weenies alone (`weenies`). The creature's own translucency is what the matter stands for, so it is
drawn whole. Dereth and Pyreal before 0.4.1 don't read `[[variant.matter]]` and draw the creature as it is;
`generators/variants.py` keeps it under `[variant]`.

### Ambiences

A stretch of land with a look of its own is an ambience: a `[[variant.ambience]]` naming its
landblocks (`blocks`) and, optionally, setups (`around`) it holds within `reach` metres of wherever
those landblocks place them, or of the one polygon through the outermost of them (`outline`, the
longest side it keeps, metres); it fades in over the `edge` metres past that. It names the original
emitters it stands in for (`replaces`), and any of its sky (`zenith`, `horizon`, `swirl`), `clouds`
(`cover`, `colour`), `fog` (`colour`, `reach`), `light` (`dim`, `colour`), ground `mist` (`density`,
`height`, `colour`), `grade` (`saturation`, `colour`, `stops`), and the `glow` its lamps, candles
and their flames take (`colour`, `strength`). Colours are `"#RRGGBB"`, and mid grey keeps the
brightness of what it tints. The Graveyard's fills the outline round its gravestones and the Blight
Rat pit's stones and crystals, and 30 metres past it, in place of the turning domes the original
draws there, and burns its candles purple. The Town Network's lights its rooms by their own lamps
(`rooms`: their flat light, the share kept between the lamps, how far a lamp lights at its whole,
how far its flames flicker and sway, and how much its steady lamps flicker; Pyreal before that
key keeps them steady). Dereth and Pyreal before 0.4.1 don't read
`[[variant.ambience]]` and draw the land as the region does. `generators/variants.py` keeps it under
`[variant]`.

## Copyright

The repository holds no picture, model or sound of the original game. Each asset is made by a
script in `generators/`, made by the client's `engine-view`, made by hand, or made with the openly
licensed work in Credits. Some
assets use facts about the original game. These facts are object ids, sizes, collision positions,
overall shapes and colours. The relief materials are worked out from the player's own copy of each
original picture. The client draws them over that picture. They are of no use without the player's
own copy of the game. The waterfall models are worked out from the land in the player's own copy.
They say where each fall's water goes, and the client draws them only on that land.

`build.py` enforces these rules. It refuses the pack when an entry names no author, tool or
license. It refuses a license outside CC0-1.0 and MIT, a tool missing from `generators/`, and the
original game as an author. A waterfall model's tool is the client's `engine-view --bake-falls`.
It also refuses any file in `pack/` that no entry names.

## Building

```bash
python3 build.py                     # checks the pack, then writes dist/enhanced-environment.dat
python3 build.py --check             # says whether dist/enhanced-environment.dat is what pack/ packs into
python3 build.py --provenance-only   # runs the checks alone
```

Packing needs Python 3 and a Rust toolchain. `build.py` builds `ee-pack`, the packer in `packer/`,
with `cargo build --release --locked`, then packs with it. `packer/rust-toolchain.toml` names the
Rust version, and `packer/Cargo.lock` the version of every crate. The packer is Pyreal's own
packing code, copied into this repository: it reads the pack as the client reads it, and writes
the same file Pyreal's `pyreal-art pack --layout 2` writes, byte for byte. It needs nothing else of
Pyreal.

Each record is stored compressed with zstd where that is shorter, and the pictures' blocks are chosen
to compress well. The same `pack/` always packs into the same bytes. `--check` therefore shows that
a release matches this repository exactly. Packing reads none of the player's game files.

The generators need Node 20 or newer, Python 3 with numpy and scipy, and ImageMagick (`magick`).
Some generators read the player's own pictures or meshes of the original game, as `dereth-art`
writes them.

## Layout

| Path | What |
|---|---|
| `pack/manifest.toml` | The metadata definition. It says what each asset replaces, lists its levels of detail and credits it. It uses format 1, which the client's `core/assets/src/art_pack.rs` describes, with era variants under `[variant]` (see Variants). |
| `pack/trees/` | The models (glTF 2.0) and their pictures. |
| `pack/ground/` | The ground pictures. |
| `pack/materials/` | The material pictures. |
| `pack/sky/` | The moon pictures. |
| `pack/falls/` | The waterfall models. |
| `pack/grit/` | The shared fine-detail tiles. |
| `generators/` | The scripts that make the assets. |
| `tables/` | The measurements and recipes the generators read. |
| `licenses/` | The licenses of the outside work used here. |
| `docs/` | The README's screenshot. |
| `build.py` | The pack's checks and build. |
| `packer/` | The packer, `ee-pack`, which `build.py` builds and runs. |
| `release.py`, `VERSION` | The release's version and changelog. |
| `.github/workflows/` | The release on every push to `main`, and the pull request check. |

PNG, `.bin` and `.dat` files go through Git LFS (`.gitattributes`).

## Credits

This pack uses openly licensed work. EZ-Tree's MIT license and the Open Font License of Pinyon
Script and Cinzel ask that their notices travel with their work. Those notices are in
`licenses/EZ-Tree-MIT.txt`, `licenses/PinyonScript-OFL.txt` and `licenses/Cinzel-OFL.txt`. The CC BY 4.0
works ask for the credit given in their rows. The CC0 works ask for no credit. This section credits each work.

| Work | By | License | Used for |
|---|---|---|---|
| [ambientCG](https://ambientcg.com) bark | The ambientCG authors and contributors | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | The bark of the trees and some shaped trees |
| [EZ-Tree](https://github.com/dgreenheck/ez-tree) | Daniel Greenheck | [MIT](https://github.com/dgreenheck/ez-tree/blob/main/LICENSE) | Growing the trees, and its leaf and needle pictures |
| [Chandelier_02](https://polyhaven.com/a/Chandelier_02) | [Poly Haven](https://polyhaven.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | The Town Network's chandeliers (`generators/chandelier.py`), its pictures weathered in `pack/cells/0007/brass_*.png` |
| [Cinzel](https://github.com/NDISCOVER/Cinzel) | The Cinzel Project Authors | [SIL Open Font License 1.1](https://openfontlicense.org) | The raised letters of the Town Network's signs and the Facility Hub's level plates (`generators/signs.py`, `generators/hub_plates.py`, `generators/fonts/`) |
| [Outdoor two-tier stone fountain](https://sketchfab.com/3d-models/outdoor-two-tier-stone-fountain-ef997f4900bf40c2a81445fd18056f8d) | [AlejandroCossi](https://sketchfab.com/AlejandroCossi), made with Rodin Gen-1 | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) | The Town Network's fountain (`pack/fountain/`), changed: rescaled and darkened, its bowls hollowed, water and spouts added. This work is based on "Outdoor two-tier stone fountain" (https://sketchfab.com/3d-models/outdoor-two-tier-stone-fountain-ef997f4900bf40c2a81445fd18056f8d) by AlejandroCossi (https://sketchfab.com/AlejandroCossi) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/) |
| [Pinyon Script](https://github.com/SorkinType/Pinyon) | The Pinyon Project Authors | [SIL Open Font License 1.1](https://openfontlicense.org) | The lettering on the champagne's label (`generators/fonts/`) |
| [Skeleton animated](https://sketchfab.com/3d-models/skeleton-animated-9210377c7a514cf6b48a31b9d3991ff3) | [danielmclogan](https://sketchfab.com/danielmclogan) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) | The Skeletons' skull and jaw and the loose skulls (`pack/skeletons/`) and the Trunk of Bones' bones (`pack/trunk_of_bones/`), changed: cut from the model, fitted to the game's skull and bones and simplified. The Skeletons' are drawn with another bone picture, the others with the model's painting, toned, with teeth painted on. This work is based on "Skeleton animated" (https://sketchfab.com/3d-models/skeleton-animated-9210377c7a514cf6b48a31b9d3991ff3) by danielmclogan (https://sketchfab.com/danielmclogan) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/) |
| [TARDIS](https://sketchfab.com/3d-models/tardis-cd194a82d4ce4e1188caa2b6d01d4c18) | [thedocinabox](https://sketchfab.com/thedocinabox) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) | The Police Box (`pack/police_box/`), changed: laid again in fewer triangles, fitted to the game's size, repainted and lit. This work is based on "TARDIS" (https://sketchfab.com/3d-models/tardis-cd194a82d4ce4e1188caa2b6d01d4c18) by thedocinabox (https://sketchfab.com/thedocinabox) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/) |
| [Stylized Nature MegaKit](https://quaternius.com) | [Quaternius](https://quaternius.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | The ground cover, and the leaves of some shaped plants |

The bark reached this pack through EZ-Tree. EZ-Tree bundles ambientCG's bark textures and credits
each one in its
[texture attribution](https://github.com/dgreenheck/ez-tree/blob/main/src/app/public/textures/LICENSE.md).

## Releases

GitHub builds and releases the pack on every push to `main` that changes it
(`.github/workflows/release.yml`). The workflow packs `pack/` and checks the result with
`build.py --check`. It publishes a release when the pack differs from the last release's file.
Each release carries `enhanced-environment.dat`, its `.sha256` and `CHANGELOG.md`. Releases up to
0.6.3 hold each record uncompressed, as the Dereth client reads them.

The version is the one written in `VERSION` (major.minor.patch), and `python3 release.py version`
prints it. Raise it by hand in the commit that should become a release. A push whose version is
already released publishes nothing, so a change to the pack without a new version waits for the
next one.

`release.py notes` writes each release's notes. They list the entries added, changed and removed
since the last release, the commits since then, and the `.dat` file's size and SHA-256.
`CHANGELOG.md` holds every release's notes, newest first.

Every pull request runs `build.py --provenance-only` (`.github/workflows/check.yml`). That check
needs none of the LFS files.

Pyreal carries the pack built in. `PYREAL_ART_PACK` names another `.dat` to draw over it for one run.

## License

This repository is dedicated to the public domain under [CC0 1.0](LICENSE). Anyone may use it for
any purpose, with or without credit. The packer in `packer/` is copied from Pyreal and is MIT, as
Pyreal is (`packer/LICENSE`). The outside work above keeps its own license. ambientCG's and
Quaternius's work is CC0. AlejandroCossi's fountain, danielmclogan's skeleton and thedocinabox's TARDIS are CC BY 4.0, credited in their rows above. EZ-Tree's
work is MIT (`licenses/EZ-Tree-MIT.txt`). Pinyon Script and Cinzel are under the SIL Open Font License
(`licenses/PinyonScript-OFL.txt`, `licenses/Cinzel-OFL.txt`).
