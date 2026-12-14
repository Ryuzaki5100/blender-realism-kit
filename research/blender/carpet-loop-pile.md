# Commercial level-loop / Berber carpet: making it read real in Blender and baking it

Researched 2026-12-14 for the L0 carpet (`projects/noclip-protocol/elements/l0-carpet/`), reusable for any
loop-pile floor. Tags: **[SRC]** read at source this session; **[SUM]** search-result summary, not read
in full; **[DER]** derived here from sourced numbers (arithmetic shown); **[MEM]** practitioner knowledge,
not verified this session, treat as an assumption with a reason.

## 1. Sources

| # | Source | Author / date | What it gives | Licence |
|---|---|---|---|---|
| C1 | Interface "Spandrel" 139340AK00 product page, https://interface.com/US/en-US/products/9722C | Interface, read 2026-12-14 [SRC] | Gauge 1/10 in (39.4 ends/10 cm), 8 stitches/in (31.49/10 cm), pile 0.2 in (5.1 mm), tufted weight 28 oz/yd² (949 g/m²), density 7,099 oz/yd³, solution-dyed nylon, 25 cm x 1 m tile | Product data, facts only |
| C2 | Milliken level-loop broadloom spec, https://dp-assets-new.s3.amazonaws.com/assets/81262243/SpecBLFormworkFormwork.pdf | Milliken [SUM] | 1/10 gauge, 11.0 stitches/in, 0.15 in finished pile | Facts only |
| C3 | Yale design standard 09 68 00 Carpet, https://facilities.yale.edu/sites/default/files/files/Design%20Standards/Updated%20Design%20Standards/09%20Finishes/09%2006%2080%20Carpet.pdf | Yale Facilities [SUM] | Gauges 1/8, 1/10, 1/12, 1/13, 5/64 (ASTM D5793); max average pile 0.187 in; min density 6,000 oz/yd³ | Facts only |
| C4 | Colorado School of Mines 09680 Carpet Requirements, https://www.mines.edu/design-and-construction/wp-content/uploads/sites/257/2019/03/09680-Carpet-Requirements.pdf | 2019 [SUM] | Level loop: min 8.0 stitches/in, min pile thickness 0.07 in | Facts only |
| C5 | Blender Artists, "I need ideas on realistic carpet material [Solved]", https://blenderartists.org/t/i-need-ideas-on-realistic-carpet-material-solved/1569837 | SterlingRoth, jakemoyo, 2025-01-09 [SRC] | Sliced (stacked alpha-cut layers) carpet shader, file `carpet slices.blend` posted CC0; instanced-fibre cost estimate (about 10,000 fibres and 50,000 polys per ft², >10 M polys per medium room); "breaks down if you get too close" | CC0 (the .blend) |
| C6 | Patents on heather/tweed carpet yarn: US4870813A ply-twist heat-set carpet yarn https://patents.google.com/patent/US4870813 ; US4222223 heather yarn from bulked continuous filament https://patents.justia.com/patent/4222223 | [SUM] | Heather/tweed comes from plies of different colour twisted together (or differentially dyed plies), or from differently dyeable filaments blended inside one BCF yarn | Public patents |
| C7 | Wikipedia "Heather (fabric)" / marl yarn, https://en.wikipedia.org/wiki/Heather_(fabric) | [SUM] | Marl = two colours plied; melange = fibres dyed before spinning (fibre-level mix) | CC BY-SA text |
| C8 | Architextures "Level Loop Pile, Cubic", https://architextures.org/textures/1935 | [SRC] | Describes level loop as short, tight, uniform, Berber-like; troughs form horizontal and vertical banding | Image licence not stated: reference only, do not download |
| C9 | Backer et al., "Mechanics of Looped-Pile Carpets I: Deformation", Textile Research Journal, 1969 (abstract via https://data.zhenzhi.com/details/1/1002766895) | [SUM] | Idealised loop geometry (legs plus arched crown), deformation under load | Paper, cite only |
| C10 | Blender 5.3 manual, Principled BSDF, https://docs.blender.org/manual/en/latest/render/shader_nodes/shader/principled.html | [SRC] | Sheen = "very small fibers on the surface ... soft velvet like reflection near edges"; Weight, Roughness, Tint | CC BY-SA docs |
| C11 | ambientCG API, `Carpet001`–`Carpet016`, `CarpetSubstance001`, https://ambientcg.com/api/v2/full_json?q=Carpet | [SRC] | CC0 scanned/procedural carpets; Carpet015 is 40 x 40 cm, Carpet016 170 x 170 cm | CC0 (see https://docs.ambientcg.com/license/) |
| C12 | Unreal forum and vendor notes on carpet tiling breakup (EXTILE; ArtStation "carpet mashup" by Dave Rig, grunge in the normal channel) https://forums.unrealengine.com/t/extile-non-repetitive-tiling-material/138579 , https://daverig.artstation.com/blog/Vz4b/carpet-mashup | [SUM] | Low-frequency colour and roughness variation, grunge in normal, noise-driven layer blends to kill repetition | Techniques only |
| C13 | 80.lv "Nostalgia" Substance carpet (base from Tile Random, low height, small beads for carpet feel), https://80.lv/articles/create-animated-procedural-cityscape-like-material-in-substance-3d-designer-marmoset-toolbag/ | [SUM] | A Substance artist kept carpet height very low and added bead-like dots so it read as carpet at distance | Technique only |

No public Substance Designer graph for loop pile was found; the transferable lesson from SD carpet work (C12,
C13) is the layer order, below.

## 2. What the real thing is (numbers)

**Construction.** Tufted level loop: yarn is needled through a primary backing; each needle (a row,
"end") lays a continuous yarn that forms one loop per stitch along the machine direction. Rows are
straight in principle; the loops in a row are separated only by the pinch where the yarn dives into the
backing. Level loop means all loops are one nominal height. Berber in trade use means a level (or
multi-level) loop in a chunky, often flecked/heathered yarn.

| Quantity | Value | Source |
|---|---|---|
| Row pitch (gauge) | 1/10 in = **2.54 mm** typical; range 1/8 in (3.18 mm) to 5/64 in (1.98 mm) | C1, C3 |
| Stitch pitch along the row | 8–11 per inch = **3.18–2.31 mm** | C1, C2, C4 |
| Pile height | 0.15–0.20 in = **3.8–5.1 mm** (max 4.75 mm in a strict spec) | C1, C2, C3 |
| Tufts per m² | 394 rows/m x 315 stitches/m = **~124,000** | [DER] from C1 |
| Yarn per m² | ~124,000 x ~13 mm (2 legs x 5.1 + crown ~2.5 mm) = **~1,600 m** | [DER] |
| Yarn linear density | 949 g / 1,600 m = **~0.59 g/m (~5,300 denier)**, i.e. a 2-ply of ~2,600 den | [DER] |
| Yarn solid cross-section | 0.59 g/m / 1.14 g/cm³ (nylon) = 0.52 mm² → solid Ø 0.81 mm | [DER] |
| Yarn envelope (bulked BCF, fibre packing 0.3–0.4) | area 1.3–1.7 mm² → **Ø 1.3–1.5 mm round, spreading to ~2–2.5 mm wide at a flattened crown** | [DER]; packing [MEM] |
| Fibre volume fraction of the pile layer | 949 g / 1.14 = 832 cm³ in 5,100 cm³ of pile volume per m² = **~16 %** | [DER] |
| Ply twist | ~3.5–6 turns/in = **140–240 turns/m** (heat-set) | [MEM], see C6 for the heat-set ply-twist construction |

**Consequence for the look [DER].** Seen from above, each loop crown is about one stitch long (2.3–3.2 mm)
and about one flattened yarn wide (2–2.5 mm) in a 2.54 mm x ~2.8 mm cell. Crowns therefore cover roughly
**75–90 %** of the plan area: neighbours along the row touch end to end, neighbours across rows nearly
touch. The backing shows only as **isolated dark dots and short slits**, never as continuous lanes, except
where the carpet is bent over a nosing ("grinning"). Loop aspect in plan is **~1.1–1.5 : 1**, not 2 : 1.
This is exactly the v4 failure (loopLengthFactor 0.6–0.8 left lanes of backing) and the v3 failure
(loops ~2x longer than wide read as rope).

**Colour structure.** Two different heathers exist (C6, C7):
- *Ply heather / marl / tweed*: plies of different colour twisted. Colour B appears once per half-turn of
  twist → at 140–240 turns/m, every **2–3.5 mm** along the yarn, i.e. ~once per loop crown. Reads as a
  regular dot per loop, slightly diagonal (twist angle). This is what we had in v3 ("ply-length dashes").
- *Fibre heather / melange / multi-colour BCF*: different-coloured filaments blended inside each ply. Reads
  as **fine isotropic salt-and-pepper at fibre scale** (sub-millimetre). This matches REF_sphere's speckle.
  It cannot be reproduced by colouring ply segments; it needs per-fibre (hair/fuzz) colour or a
  sub-loop-scale noise in the crown colour.

**Macro (room-scale) variation that real offices show [MEM, observed in reference photos]:**
1. Broadloom comes in **12 ft (3.66 m)** widths; seams every 3.66 m with slight tone change when pile
   lay differs ("side match"). Carpet tiles are 50 cm or 24 in square (or C1's 25 cm x 1 m planks),
   often quarter-turned, giving a faint checkerboard of tone.
2. **Traffic lanes**: flattened, darker and slightly glossier paths (door to door, along corridors).
3. **Shading / pooling**: large soft patches where pile lay changes the reflected light.
4. **Stains and damp**: darker, more saturated blotches with soft edges; damp carpet is darker (water fills
   the inter-fibre gaps, lowering scattering) and slightly glossier.
5. Dye-lot **streaks** along the machine direction (a known tufting defect, "banding").

## 3. Techniques, compared

| Technique | Use | Notes |
|---|---|---|
| **A. Modelled loop patch, baked** (our method; also the SD "Tile Random + shapes" family) | The game map | Build crowns as swept tubes on wavy paths, bake height/normal/AO/cavity/masks orthographically. Correct for a game: one tileable patch, all detail in maps. |
| B. Hair/curves fuzz on top of A | Close renders and the fuzz layer in the bake | Blender hair curves (Add > Curve > Empty Hair, geometry-nodes hair node groups) give stray fibres and fibre-level colour. Keep hairs short (0.5–1.5 mm) and few (2–5 per loop) or the bake goes furry. |
| C. Sliced/shell shader (C5) | Blender-only hero close-ups | 8–16 stacked alpha-cut layers from a height map; cheap fur look, breaks up close, slow when the floor fills the frame. Not exportable to a game except as shell rendering, which Roblox does not offer. |
| D. Instanced fibres | Never for a floor | C5: >10 M polys for a medium room. |
| E. Scan (ambientCG Carpet0xx, CC0) | Reference and calibration | Measure loop size, cavity fraction and tone spread from a CC0 scan at known size (Carpet015 = 0.40 m). Do not ship a scan if the brief asks for our own build; never use non-CC0 scans (see licences). |

## 4. Concrete recipe for the loop patch (A + B)

Units in metres. Values marked → are recommended changes against v4 (`review-4.json`).

**Lattice**
- Row pitch 0.00254; stitch pitch 0.0025–0.0028 (9–10 spi). Prefer the denser end → stitches 120 → **130–150**
  per 0.325 m patch.
- Row wander: **low-frequency** lateral offset of the row centreline, amplitude 0.15–0.25 of the row pitch,
  wavelength 4–10 stitches (a smooth noise along the row, not per-loop jitter). Per-loop lateral jitter
  ≤ 0.08 of pitch on top. High-frequency jitter alone makes noise, not wavy rows.
- Along-row jitter 0.1–0.2 of a stitch; never let crowns overlap by more than ~15 % or leave gaps > 0.3 mm.
- Phase: start each row at a random stitch offset (breaks the column grid).

**Loop crown**
- Yarn envelope Ø **0.0020–0.0026** flattened to an ellipse ~1.3 : 1 (wide : tall) at the crown.
- Crown length (along the row) **0.9–1.05 x stitch pitch** → crowns touch end to end. Rounded apex
  (superellipse exponent ~2–2.5 for the arch).
- Loop height 0.0038–0.0051 with per-loop variation ±5–8 % (level loop is not perfectly level; more than
  ±10 % reads as multi-level).
- Per-loop yaw 0–10° (random), lean 0–8°.
- Plies: 2 (or 3) plies twisted at 140–240 turns/m, ply separation small (nested); twist must be a
  *texture* inside the crown (normal-map detail), not a silhouette ridge. At 8 px per row (1024 px patch)
  a ply is ~3 px: twist ridges should be at ≤ 0.3 of crown height in the height map or they alias into
  chevrons.

**Fuzz/fibre layer (B)**
- 2–5 hairs per loop, length 0.5–1.5 mm, diameter ~20–40 µm (render with a minimum pixel width), random
  direction biased upward. Their colour carries the fibre heather: P(colour B) = heather mix.
- In the bake they contribute to colour and slightly to height (≤ 10 % of crown height).

**Colour (albedo, linear)**
- Keep the owner-approved palette (spec `/albedo`). Fibre heather: mix 0.25–0.40, chosen per hair and per
  sub-loop noise cell of ~0.3–0.6 mm, **isotropic**. Ply heather (per ply segment) at most 0.1 weight on top.
- Crest lift: crowns +10–20 % luminance vs legs; cavity (backing visible) linear 0.02–0.06. The cavity
  should cover ≤ 10–15 % of the map area (measure it on the mask).

**Shading**
- Base roughness 0.75–0.9 on legs, **0.55–0.7 on crests** (nylon has a fibre lustre; crowns catch light).
- Sheen (Principled, C10): weight 0.3–0.8, roughness 0.3–0.5, tint = yarn colour lightened. Sheen is what
  makes the floor glow at grazing angles from the troffers; without it the far floor looks like felt or paint.
- No metallic. Specular IOR level default (0.5).

**Bake**
- 1024 px per 0.325 m = 3,150 px/m (8 px per row) is the minimum to keep loops. 2048 gives twist.
- Bake height (16 bit), normal (OpenGL; convert for the engine), AO with a short distance (≤ 3 mm),
  cavity, roughness, masks (crown, ply-random, loop-random).
- **Pre-filter for the engine**: the 1024 map will be minified in game; average a 4x4 block test (or
  check mip 2) and confirm the result is a believable carpet tone with mottle, not a flat colour.

## 5. Keeping the far read (the dissolves-to-flat problem, R3-04/R4-04)

The micro map can never carry room-scale variation: its mip chain averages to one colour by ~3 m. Real
carpet at 3–10 m reads because of the macro cues in §2. Do this in layers:
1. **Meso tone in the tile itself**: a band-limited noise with features 3–8 cm, ±4–6 % luminance, ±2 %
   hue, applied to the loop-random mask so it follows loops, not pixels. Survives to mip 3–4.
2. **Detail-independent macro layer** (engine side or a second texture): 0.5–3 m blotches, ±5–10 %
   luminance, plus traffic lanes (darker by 10–20 %, roughness −0.1) and seams every 3.66 m.
3. **Roughness/sheen variation** at the same macro scale: flattened pile is glossier.
4. **Damp/stain decals**: soft-edged, darker by 15–35 %, more saturated; a tide-line ring (see
   wallpaper-aged.md §2) only where water dried.
5. In Roblox: MaterialVariant `StudsPerTile` sets scale; the Organic pattern option and different
   MaterialVariants or decals on separate parts are the levers for breakup [MEM, verify in Studio].

## 6. Common mistakes (seen in our rounds and in the sources)

- Loops longer than wide (rope, braid) or ply twist as a silhouette (chevrons) — v3.
- Loops shorter than the stitch, leaving backing lanes — v4.
- High-frequency per-loop jitter used as "wavy rows"; real wander is low frequency.
- Perfectly regular row pitch at 2–3 px per row → moire in renders.
- Heather by ply segment when the reference is fibre heather (directional dashes vs fine dots).
- Matt roughness 0.9 everywhere and no sheen → felt/paint look; no crest highlights.
- Judging colour under AgX with a dim key: use a calibrated Standard or Khronos PBR Neutral preview to
  check albedo (see realism-principles.md §5).
- Expecting the tile to carry the room-scale look.
- Hairs too long/dense → plush/shag instead of Berber.

## 7. Critic checklist

1. Plan view at 0.2 m: crowns are round-ended pills, aspect ≤ 1.5 : 1, neighbours touch; backing only as
   isolated dots/slits; measured cavity area ≤ 15 %.
2. Rows wander smoothly over 4–10 loops; no straight dark lane longer than ~3 loops.
3. No braid/knit chevrons at 0.2 m; twist visible only as faint texture.
4. Heather matches the reference type: fine isotropic speckle (fibre heather) or one dot per loop (ply
   heather); no directional dashes unless the reference has them.
5. Crests carry soft highlights; grazing view shows sheen.
6. Row pitch 2.3–3.2 mm and pile 3.8–5.1 mm within 10 % (measure against a known object in frame).
7. At 3 m and 10 m: tonal mottle and at least one macro cue (lane, seam, blotch, stain); not a flat plane.
8. No visible tile repeat in a 3x3 tiling at 1 m and 3 m.
9. Mean albedo inside the spec range; lit preview under a calibrated view reproduces the map colour.

## 8. Builder prompt

> Build the loop patch as a tileable 0.325 m square of tufted level loop: row pitch 2.54 mm, stitch pitch
> 2.2–2.5 mm (130–150 stitches), pile 3.8–5.1 mm. Each loop crown is a flattened yarn tube Ø 2.0–2.6 mm,
> crown length 0.9–1.05 of the stitch pitch with a round apex, so crowns touch end to end and nearly touch
> across rows; backing may show only as isolated dots covering ≤ 15 % of the area. Rows wander with a smooth
> low-frequency offset (0.15–0.25 of the pitch over 4–10 loops), each row starts at a random phase, per-loop
> yaw ≤ 10°, height ±5–8 %. Ply twist is surface texture only (≤ 0.3 of crown height in height). Put the
> heather on 2–5 short hairs per loop and a sub-millimetre isotropic noise in crown colour, at the spec's mix.
> Shade with roughness 0.55–0.7 on crests and 0.75–0.9 elsewhere plus sheen 0.3–0.8. Bake at 1024 and 2048,
> check cavity fraction and mip-2 tone, then add the meso layer (3–8 cm, ±5 % luminance). Leave room-scale
> lanes, seams (3.66 m) and stains to the macro layer. Cite every number to the spec or this file.
