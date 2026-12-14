# l0-carpet: reference study (stage 1)

Element: the carpeted floor of Level 0 ("Threshold"), Noclip Protocol. Prompt B output; the kit's
stage file calls this `observations.md`, the brief names it `references.md`. Date 2026-12-14.

Lore: `60-lore/levels/level-0.md` revision 51 (Wikidot, CC BY-SA 3.0), pack built with
`lore-pack.mjs level-0 --links --no-videos` (Gaps: none). All images in the pack were opened.

## What the references are (read this first)

| Id | What it really is | Weight |
|---|---|---|
| mz157, mz159, mz160, mz161, mz164 | Real photographs (Sony Cybershot, 2002, an empty store; CC0 on archive.org). mz159 and mz161 are the Level 0 note's `2.jpg` and `oglevel0.jpg` (byte-identical). | The only real-carpet evidence. 640x480, so individual loops are not resolvable. |
| lore3, lore4, lore5 | Alfarex 3D renders (CC BY-SA 4.0). | Typology and mood only; their carpet is a CG surface. |
| lore6 | Red Rooms image, motion-blurred, credit unknown. | Colour-shift mood only. |
| gm01, gm06 | Frames from another commercial game, viewed in place in `~/roblox/reference-images-and-videos/frames/`; no copy exists in the kit. Reference only, no value taken from them. | Mood only. |
| tarkett_ls | Datasheet for a Tufted PATTERNED (multi-level) loop, TDX nylon. Its 4.4 mm is an average pile height over several levels, and it states a pile thickness of 2.8 mm. | Row/stitch pitch; upper bound only for pile height. |
| interface_el | Datasheet for a Tufted LEVEL loop, solution-dyed nylon, pile height 2.1 mm. | Level-loop numbers (pitch, height, weight, reflectance). |
| physbased | CC0 materials database. No carpet, fabric, wool or nylon entry exists. | Bounds from analogues only. |

Colour warning, seen: the photos are of different rooms with different carpets and lights, so their
colours cannot be compared as one carpet. mz157 (a long room with sloped ceiling, skylights, green
round posts and a wooden half-wall; no arches) reads brown-pink under warm light; mz159 (the arches
room) and mz161 read tan-yellow under fluorescent light; mz160 reads mauve-brown; mz164 yellow-green.
Camera white balance and exposure are unknown, so no chroma is taken from the photos. Lore agrees
that the carpet "appears yellow in photographs, likely due to the harsh lighting; closer to a
brownish beige when viewed in isolation" (note rev 51, Article, "The Carpets"; Field description Floor).

## Carpet field (pile, colour, sheen)

| Claim | Tag | Evidence |
|---|---|---|
| Surface is a fine-grained, matt, low-contrast mottle with no visible individual loops at photo resolution and no distinct specular highlight | seen | mz159 (3x crop of the floor), mz161, mz164 |
| The far floor brightens toward the ceiling lights at grazing angles: a soft sheen lobe exists | seen | mz157 |
| Pile is short and tight: no tufts stand up, no shag, no cut-pile sheen; consistent with a tufted level-loop Berber | inferred (from absence of loop relief plus lore "tight-knit Berber-style") | mz159, mz161; lore note rev 51 Article "The Carpets" |
| Large soft light/dark patches in the open floor with no sharp edge, about 1-3 m across | seen (patches); inferred (cause: pile lying in different directions or slight crush) | mz159 crop, mz157 |
| Yarn is flecked, a base tone with lighter and darker specks | seen (one carpet only) | mz164 speckles; the other photos are too soft to tell |
| Fibre is "an unknown synthetic material", feels abrasive despite moisture | lore (canonical) | note rev 51 Article "The Carpets" |
| Real products: Interface Employ Loop is a tufted LEVEL loop, solution-dyed nylon, pile height 2.1 mm; Tarkett Loop Stitch is a tufted PATTERNED loop (upper bound only, pile thickness 2.8 mm, average pile height 4.4 mm). Both gauge 1/10 in, 2.9 to 5.1 stitches per cm along a row (Tarkett 7.4 per inch; Interface derived from 200,940 tufts/m2), rows 2.54 mm apart | datasheet, read | tarkett_ls, interface_el |
| Berber is by definition a loop pile; large-loop Berber is usually olefin (polypropylene) | summary, read | wiki_carpet |
| New beige-tan loop colourways reflect about 0.20 to 0.29 of light (CIE Y, BS 8493); a darker colourway (Nutmeg) 0.126. Interface gives luminance Y and L* only, no hue (hue is known from colourway names). Aged carpet is assumed no lighter than new | datasheet, read | interface_el light values: Raffia 20.4, Caramel 20.4, Cotton 20.4, Sands 22.0, Ground 28.7, Nutmeg 12.6 (percent) |
| Photographed floor colour (sRGB mean of a 200x100 patch): mz159 #8E7950, mz161 #76682E, mz157 #664C41, mz164 #63691B | measured on the photo, not albedo | ffmpeg area average; camera white balance and exposure unknown |

Cannot read: loop diameter, yarn denier, face weight of the photographed carpets, fibre type.

## Seams and modules

| Claim | Tag | Evidence |
|---|---|---|
| No seam, tile joint or pattern repeat is visible anywhere on the floor | seen | mz157, mz159, mz160, mz161, mz164 |
| Lore: "seamless ... a single continuous piece of carpet" | lore (canonical) | note rev 51 Article "The Carpets"; Field description Floor |
| Faint, long curved arcs cross the floor in the lower right | seen, cause unknown | mz159 (`2.jpg`) |
| Real broadloom comes in 12 ft (3.66 m), 13 ft 6 in or 15 ft rolls and has seams; tiles are 50 x 50 cm (Interface) or 24 x 24 in (Tarkett) | datasheet / summary | interface_el, tarkett_ls, src_roll |
| Another game's carpet shows faint straight seam lines | seen in a game frame, not used | gm06 (viewed in place) |

Decision input for stage 3: the lore says continuous, so the visible-seam module is null. The
real-world broadloom width is recorded in the spec only as the interval at which a hidden seam would exist.

## Edge at the wall

| Claim | Tag | Evidence |
|---|---|---|
| Carpet meets the partition directly or at a rubber or vinyl cove base about 0.1 m tall, grey in mz160, tan and narrow in mz161 | seen; height estimated against the wall socket plate (about 0.11 m, assumed standard) | mz160, mz161 |
| Many partitions have no base at all, wallpaper runs to the carpet | seen | mz161 (right partition), lore note "no skirting in most shots" |
| Dark line of soil along the wall base | not seen | none; a filtration-soiling line is described by src_filtration but not visible in 640 px photos |
| Baseboard heaters stand on the wall line in the large room | seen | mz164 |

## Stains, damp

| Claim | Tag | Evidence |
|---|---|---|
| Irregular darker blotches, 0.3 to 1 m across, soft edged, spread over the open floor | seen | mz159, lore note Field description ("blotchy darker patches across the whole floor") |
| One dark irregular stain about 0.5 to 1 m across near the bottom right of the frame | seen; size estimated against a round green post (about 0.15-0.2 m across, assumed) | mz157 |
| Small dark spots and rings (0.2 to 0.4 m) plus litter scattered across a large room | seen | mz164 |
| Stains darken the pile but add no wet gloss, no puddle, no specular film | seen | mz157, mz159, mz164 |
| The carpet is always damp; fluid types (salt, brackish, Almond Water, formalin ...) | lore (canonical) | note rev 51 Article "The Carpets" |
| Arch rooms: deeper, wetter carpet. Pillar rooms: shallower, drier. Blackout: recessed floors with ankle-deep fluid. Red Rooms: thick, sticky, coarse carpet, red shift | lore (canonical) | note rev 51 Article sections for each variation; lore5, lore6 |
| After a wet spell and slow drying a yellow-brown tide mark can wick up from the backing to the tuft tips | inferred (cause), summary read | src_browning; consistent with mz159 brown patches |
| Wet pile reads darker without gloss, unless fluid stands | inferred | no direct source read; marked assumed in the spec |

Cannot read: whether the blotches in mz159 are damp, soil or browning; their true colour.

## Wear paths

| Claim | Tag | Evidence |
|---|---|---|
| No walking lane, no door-to-door line, no crushed band is visible in an empty store | seen (absence) | mz157, mz159, mz161 |
| Lore: objects sparse, emptiness is the point; the space is a vacated refit floor | lore | bible `typology`, note rev 51 |
| Real offices: a lane roughly two feet wide forms on the shortest line between doors; crushed or abraded yarn scatters light and reads grey, soil in it cleans out | summary, read | src_traffic |
| Real carpets: filtration soiling is a dark line along wall bases, at vents and under doors, from airflow | summary, read | src_filtration |

Level 0 has no doors and no traffic of occupants, so lanes are inferred only where the player's
route concentrates (wide doorless gaps between partitions); this is a design decision, not a
reference fact.

## Gaps (one question per row)

| # | Question | Owner of the answer |
|---|---|---|
| G1 | Real loop diameter, yarn weight and face weight of a 1980s Berber broadloom (the datasheets are for modern tiles)? | stage 2: null or datasheet range |
| G2 | True fibre colour in neutral light (all photos carry a colour cast)? | owner or a calibrated reference; spec marks the chroma assumed |
| G3 | What are the faint curved arcs in mz159? | none; not used |
| G4 | Is there any close-up (under 1 m) photograph of the real carpet? None found in the 110-image set | owner |
| G5 | How dark does the carpet go when damp, in neutral light? | assumed in the spec |
| G6 | Do partitions carry a cove base in the game (mz160 yes, lore says mostly no)? | junction element, not this element |
