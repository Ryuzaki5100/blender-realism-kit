# l0-carpet progress

Element id in the spec: `l0_carpet` (schema pattern forbids a hyphen). Project: noclip-protocol
(`metresPerStud` 0.225). Stage now: **4 rendered, awaiting the critic (stage 7)**. Stage 3 (geometry) not started: the element is a surface, so the sample plane stands in.

## Log (one dated line per decision or gate)

- 2026-12-14 Lore pack built (`lore-pack.mjs level-0 --links --no-videos`): note `60-lore/levels/level-0.md` revision 51, Gaps none. Field description and Article "The Carpets" read, all six pack images opened.
- 2026-12-14 Real-photo finding: the note's `2.jpg` and `oglevel0.jpg` are byte-identical to CC0 photographs (Bob Mazza, archive.org `backrooms-photos`); `3/4/5.jpg` are Alfarex renders. The 110-image archive set was scanned; five photos kept (mz157, mz159, mz160, mz161, mz164). None resolves individual loops (640 px).
- 2026-12-14 Stage 1 gate: `rk validate provenance.json --schema provenance` ok; `rk check provenance`: 32 pass, 0 fail, 7 warn (six web pages classed `proprietary_other` and `lore6` licence unknown: reference/measured values only, not committed). `rk check images` skips (it finds no images under the element dir), so image size was checked by hand: smallest ref 500 px wide, largest 800 px. Every part (field, seams, wall edge, stains, wear) has at least one observation in `references.md`. Commit d9dd7dd.
- 2026-12-14 Decision: spec names the datasheet values for **modern** loop tiles (Interface Employ Loop, Tarkett Loop Stitch) as the nearest read product; the 1980s broadloom itself is unmeasured (gap G1).
- 2026-12-14 Decision: albedo luminance anchored to datasheet light reflectance (Y 0.126 to 0.287), chroma assumed brownish beige (a* 3, b* 15). Photos not used for chroma: same room is brown-pink (mz157) and tan-yellow (mz159).
- 2026-12-14 Decision: no seam, no tile, no texture repeat in the spec (`modulePitch` nulls with reasons): lore says seamless single piece. Broadloom roll widths 3.66 to 4.57 m recorded only as the interval of a hidden seam.
- 2026-12-14 Stage 2 gate: `rk validate spec.json --schema spec` ok, `rk check schemas` pass (3). Physical bounds: albedo channels 0.071 to 0.358, roughness 0.85 to 1.0, IOR 1.49 to 1.565, all in range. Share of `assumed` among non-null values: 4 of 12 (albedo, roughness, metalness, stainDiameter) = 33 percent, below the 40 percent flag; one of six wear rows is assumed.
- 2026-12-14 `rubric.hidden.json` written: 14 binary checks (RB-01 to RB-14). Builders of stages 3+ must not read it.

## Open (for the orchestrator or owner)

- Prompt B challenger not run: it needs a different agent. Run it on `spec.json` and `references.md` (not on this log).
- G1 loop diameter, face weight and pile height of the real 1980s broadloom: null or modern-tile range.
- G2 true fibre colour in neutral light: chroma is assumed.
- G4 no close-up photograph of the carpet exists in the 110-image set; a sub-metre photo would resolve loops.
- G5 how dark damp carpet gets (Nutmeg Y 0.126 stands in).
- `spec.schema.json` has no sheen field: sheen weight 0 to 0.1 is only in the roughness note.
- `rk check images` found no images under the element or `work/refs`: the check may need a different layout; reported to the kit worker, not fixed here.
- Contradictions with the game config are listed in the stage report (palette hue, `studsPerTile` 6, `transparency` 0.2 overlay).

## Challenger fixes (2026-12-14, commit 51b767d)

- mz157 identity corrected (long room with sloped ceiling and skylights, not the arches room); file renamed `mz157_long_room_skylights_warm_light.jpg`; colour conclusion kept (different rooms and lights, no chroma from photos).
- Tarkett is a Tufted PATTERNED loop: pileHeight is now 2.1 to 2.8 mm (Interface level loop 2.1 mm; Tarkett pile thickness 2.8 mm as a labelled upper bound; its 4.4 mm average pile height is not used).
- Game frames gm01 and gm06 are no longer copied into `work/refs`; provenance `localPath` points to `~/roblox/reference-images-and-videos/frames/`; removed from `spec.references`.
- Sheen widened to 0 to 0.3 (assumed, `ext_sheenWeight`); stage 4 settles it by a grazing render.
- Nits applied: patches seen/cause inferred, Interface hue from names only, Ground Y hue unknown, "aged when new" contradiction removed, ruler post 0.15 to 0.2 m, stainDiameter source ids, ior read level summary.
- Albedo target now: bible luminance (Y 0.213 to 0.31) with lore hue (a* 3, b* 15): [[0.271, 0.204, 0.132], [0.386, 0.298, 0.204]] linear; damp factor 0.5 to 0.7 explicit.
- Stage 4 values added under `dimensions` as `ext_*` keys and `loopWidth` (the schema has no field for them).

**Schema needs fields (orchestrator to extend `spec.schema.json`):** `appearance` or `extensions` object for dimensionless and non-length values (`ext_fleckContrast`, `ext_dampDarkeningFactor`, `ext_sheenWeight`, `ext_cornrowAmplitude`, `ext_rowDirectionDeg`) and a `sheen` field; they sit in `dimensions` now only because that is the one open map. Also: a `mottleAmplitude` (the mottle amplitude reuses `ext_fleckContrast`), `reliefFraction` (`loopBump` default 0.25 is assumed) and `texelDensity`.

## Stage 4 (2026-12-14)

- `recipe.md` written first (tile maths, nine layers, eight engine layers E1 to E8). Tile = 256 rows x 2.54 mm = 0.65024 m = 2.8899 studs, 1024 px = 354 px/stud, 4.0 px per row pitch, 5.4 px per stitch. The game's 1.35 m tile gives 1.93 px per row (below Nyquist).
- Builder `projects/noclip-protocol/materials/l0_carpet.py` (registered; `rk describe l0_carpet` lists it with REALISM_PROJECT set). It reads `spec.json` at build time; the only numeric literals are structural (hash offsets, loop shape exponent 0.7, mix factors 2 and 4 that rescale a 0..1 noise to +-amplitude). `rk check literals` skipped (no build script layout), so this was checked by hand.
- Gate: `rk compile-recipe` verify: ok, every honours pointer resolves, every parameter range matches. `rk validate recipe.md --schema recipe`: ok. `rk check schemas`: 4 pass.
- Sample: `rk sample l0_carpet --out work/renders/sample --res 768 --samples 64` (45 s). Distances 6.75, 2.25, 0.675 m, flat and corner with a neutral grey wall. Manifest copied to `sample-manifest.json`.
- Not done: `rk check maps` / tile seam test (needs `rk bake`, stage 9); texel density and periods are computed in the recipe, not measured on a bake. The Roblox `MaterialPattern = Organic` claim is untested: to verify in Studio.

### What I see in the renders (builder look, no scoring)

- `flat_0p675m`: a very regular grid of small rounded dots in straight rows and columns, reading like woven mesh or perforated fabric more than loop pile. Tone is a dark grey-brown, low contrast between loops, nearly no per-loop fleck variation. Rows are straight, no corn-row lines visible. No highlights.
- `flat_2p25m`: smooth, no structure; the loop pattern has gone, only a faint soft shading from the key light. The material reads as a plain matt brown-grey sheet.
- `flat_6p75m`: the 2.7 m sample plane is a small trapezoid on grey; no mottle visible.
- `corner_*`: the carpet meets a neutral grey wall with a perfectly sharp line and no cove base or shadow gap (the junction element is not part of this recipe).
- Crop (3x) of the near flat: loops are rectangular blocks with a clear row and column grid, looking brick-like; loop height jitter is not visible; the grid regularity is the biggest weakness I can see.
- Colour under the neutral key light is a dull brown with no yellow, as intended. It looks darker than the references because the sample light is dim, not checked against exposure.

## Open after stage 4

- The loop grid is too regular and rectangular: candidates for the critic round are loop shape (more elongated oval along the row), larger per-loop jitter and a per-row stitch offset.
- Mottle and sheen cannot be judged from this small sample plane.
- Engine layers E1 to E8 need assets from a later generator task.

## Round 1 fix plan (2026-12-14, review-1: FAIL 8.4/14), at most 3 changes

Housekeeping (not a look change): spec `ext_sheenWeight` -> `sheen`; non-length `ext_*` -> `appearance` (fleckContrast, dampDarkeningFactor, rowDirectionDeg, cornrowAmplitude); length `ext_*` -> `dimensions` without prefix; builder reads the new keys; ENTRY of the builder is now read from the recipe front matter so the file holds no physical literal.

1. **R1-01 blocker (intent)**. Cause: `layer_yarn_flecks` gives one hashed tone per loop (about +-10 percent) which mips average away; `layer_tonal_mottle` runs at `mottle` 0.5. Stage 2 first: add `dimensions.fleckClusterLength` [0.006, 0.025] m and `appearance.fleckClusterContrast` [0.10, 0.25] (both assumed, from mz164 and mz159 as the critic's REF1/REF2). Change: yarn tone is a streak along a row (hash per cluster of `fleckClusterLength`, random start per row, periodic by modulo) added to the single-loop fleck; new param `fleckCluster` (0..2, default 1); `mottle` default 0.5 -> 1.0. Shots: flat and corner at 2.25 and 6.75 m.
2. **R1-02 major (material)**. Cause: `layer_pile_loops` uses sin^0.7 across x sin^0.7 along with the same strength both ways, aligned columns, `loopJitter` 0.35; cavity uses the full loop height. Change: along-row profile becomes a faint dip (`appearance.stitchDipFraction` [0.15, 0.35] assumed, param `columnDip`), per-row start offset (`appearance.loopPositionJitter` [0, 0.5] of a stitch, param `rowStagger`), `loopJitter` 0.35 -> 0.6, `loopBump` 0.25 -> 0.4, cavity driven by the across-row profile only. Shots: flat and corner 0.675 m.
3. **R1-03 minor (palette)**. Measure first: bake colour at 1024 px, `rk check maps` against /albedo. Change: cavity is re-centred so the mean luminance factor equals 1 (mean of the across-row profile computed in the builder). Shots: all; bake numbers recorded.

## Round 1 applied (2026-12-14): verify notes per item

Checks: `rk validate spec.json --schema spec` ok; `rk validate recipe.md --schema recipe` ok; `rk compile-recipe` verify ok (ENTRY now read from the recipe, so this check is no longer independent); `rk check schemas` pass; `rk check literals --dir` pass (the earlier 22 hits are gone: ENTRY comes from the recipe, structural constants carry `rk: literal-ok`). Bake 1024 px then `rk check maps --maps-dir work/bake --stem l0_carpet`: 17 pass, 0 fail, 2 warn (engine texture ceiling unconfirmed; normal convention cannot be read without a height map). Seam ratios: colour 1.03, normal 1.69, roughness 0.48 (limit 2.0). Renders in `work/renders/round2/` (same distances, resolution 768, 64 samples, same seed as the first sample in `work/renders/sample/`).

Housekeeping done as asked: `ext_sheenWeight` -> `/sheen`; non-length `ext_*` -> `/appearance/*`; length `ext_*` -> `/dimensions/*`; builder and recipe pointers updated.

- **R1-01 (blocker)**: added `dimensions.fleckClusterLength` [0.006, 0.025] m and `appearance.fleckClusterContrast` [0.10, 0.25] (assumed, from mz164 / mz159); yarn tone now runs as streaks along a row (random start per row, periodic by modulo), new param `fleckCluster` 1.0; `mottle` default 0.5 -> 1.0. Seen: at 2.25 m (`flat_2p25m`, `corner_2p25m`) a fine horizontal grain and slightly more soft mottle appear where there was a plain plane; at 6.75 m soft tonal patches show on the plane. The grain is directional (horizontal) and still subtle: I cannot tell whether it reads as carpet or as brushed fabric.
- **R1-02 (major)**: along-row profile is a faint dip (`columnDip`), rows start at random offsets (`rowStagger`), `loopJitter` 0.35 -> 0.6, `loopBump` 0.25 -> 0.4, cavity from the across-row profile. Seen at 0.675 m: the rectangular grid is gone; rows now dominate strongly (long horizontal streaks, like corduroy or brushed cloth) and individual rounded loops are not distinguishable. This may be over-corrected: columns are too faint.
- **R1-03 (minor)**: cavity re-centred so the mean luminance factor is 1 (mean of the across-row profile computed numerically). Measured on the bake: mean linear albedo (0.331, 0.253, 0.169), the spec range midpoint is (0.329, 0.251, 0.168), so the colour map is inside /albedo and equal to its middle. I did not bake the pre-fix builder, so the old mean is not measured (estimated about 0.8 of the midpoint luminance from the cavity at 0.3). The darker, greyer look in the renders is therefore mostly the sample's dim key light, not the albedo; the round-2 renders look slightly warmer.
- New faults I see: horizontal line pattern is very regular in pitch; wall junction still a bare line (junction element, review item R1-05, not in this round).

## Round 3 (last for stage 4): variants rendered, awaiting the pairwise judge (2026-12-14)

Review-2: FAIL 9.8/14; verifier: R1-01 applied but streaky, R1-02 regressed to corduroy, R1-03 applied. Variant sets in `work/renders/round3/variants/` (index: `round3-variants-index.json`): dipA/B/C (R2-01, flat 0.675 m plus 3x crop) and runA/B/C (R2-02, flat 2.25 m), same seed and setup. What I see: dipC breaks the rows into small blocks of uneven tone, still horizontally dominant; runC and runA both look non-directional at 2.25 m, runB (current) is smoother with a faint directional grain. No parameter change made yet.

**Plan for R2-03 (scanline moire), to apply after the winners are chosen:** the banding comes from a perfectly regular row pitch (256 rows of exactly 2.54 mm) beating with the pixel grid at 2 to 3 screen px per row; photographs of carpet never show it. Chosen fix: a small seeded random shift of each row's centre in `pile_loops` (a few percent of the row pitch, wandering slowly along the row) plus slightly varied row width, which breaks the beat without changing any spec value (rowPitch stays the mean). Needs a spec value `appearance/rowWander` (assumed, fraction of the row pitch) added first, then a param `rowWander`. Render filtering (more samples, filter width) is the second option, only if the moire persists in the engine-neutral bake; the engine mips already average rows beyond about 1 m, so the artefact is mainly a Cycles sampling one. This also helps R2-01 (rows that wander slightly).

## Stage 4, attempt 2 (modelled loop patch), round 1 (2026-12-14)

Owner direction 2026-12-14: (1) colour target to saturated yellow / olive-yellow ("go with yellow"); (2) restart the carpet with the modelled loop patch; (3) structure baked once, colour a parameter. The shader-only method (`recipe.md`, `materials/l0_carpet.py`) stays as history (3 critic rounds failed: grid, corduroy, blocks).

- Kit 0.3.0 `microsurface` built first (commit 68378ae): numpy-generated loop pile (wavy rows, per-loop height / lean / bow / rotation / overlap, 3 twisted plies swept to tubes, fuzz hairs, torus border copies), Cycles orthographic emission passes to height (16 bit), normal (OpenGL), AO, cavity, rough, metal, mask (ply random / crest / per-loop random), lum; `colorize` is numpy only (0.9 s incl. Blender start). Tests 90 pass, 0 fail.
- Spec: `/albedo` now [[0.232,0.217,0.109],[0.338,0.316,0.158]] linear (owner decision, assumed; Y 0.213-0.31 unchanged from the bible, chroma measured in place from the two owner refs); heather A, B, mix, yarn / loop / fuzz structure values added as assumed with reasons; owner refs in provenance as reference only (licence unknown, not committed, sha256 389f072d...e04e and 88daa012...9e5e). `rubric.hidden.json` not opened; its colour items may now be stale (orchestrator).
- Patch: 128 rows x 2.54 mm = 0.32512 m (1.445 studs), 120 stitches (2.709 mm); 1024 px = 8.0 px per row pitch (target), 2048 = 16. 15,360 loops, 14.5 M triangles. Build 1:42 at 1024, 4:46 at 2048. Details in `recipe-v2.md`.
- Palette `palette-yellow.json` (all from spec): A linear (0.32,0.275,0.03), B (0.56,0.52,0.38), mix 0.35, targetY 0.261; resulting mean linear (0.297,0.265,0.112) inside the spec range.
- Checks (`rk check maps`, 1024 and 2048): 19 pass, 0 fail, 1 warn (engine ceiling unconfirmed); seams pass on colour, normal, rough; normal convention read against the height map: OpenGL. Renders: `work/renders/v2/{sample,preview,close,maps}`.

### What I see (builder look, no scoring)

Against owner_loop_olive: the structure now reads as loop pile: wavy rows, irregular worm-like twisted loops of different length and angle, overlapping, near-black cavities, loose fibre tips. Differences: my loops are thinner and more rope-like; the reference loops are chunkier, rounder and packed tighter with smaller cavities and bright crest highlights (my matt roughness 0.9 gives almost none); the reference is one olive tone with subtle variation, mine is two-tone. Twist is visible only in the close render (0.2 m) and in the 2048 map; at 1024 a ply is 2.8 px.
Against owner_sphere_yellow: the heather idea matches (yellow plus cream strands, fuzz), but its speckle is finer and isotropic (cut pile); mine is directional (rows). Mid-distance flat renders (2.25 m, 0.675 m) read as fine granular carpet with a faint row direction, no grid and no corduroy.
Eye-height preview: 1 m reads granular, 3 m nearly uniform, 10 m a flat tone; no repetition visible in the 2x2 tile of the colour map or in the tiled floor. Colour: the colour map is a saturated olive-yellow, but lit renders (AgX, dim key) look duller and browner-khaki than the map; the key is probably the exposure, and `colorize` can push saturation in seconds. Weakest points: no crest highlights, rope-like thin loops, A/B contrast reads grey-white. Not done: engine test, wear and macro layers.

## Fix round 1 (2026-12-14, review-3: FAIL 8.4/14), three changes, one rebuild

1. **R3-01 structure.** Spec first (assumed, reasons in the notes): yarnDiameter 2.1-2.6 mm (was 1.6-2.2; owner_loop_olive loops are near-touching pills), loopLengthFactor 0.8-1.0, loopApexShape 0.5-0.7, loopRotationDeg 28, rowWander 0.18, fuzzPerLoop 2.5, backingTone 0.15, crestLift 0.35 and cavityDarkening 0.1 (new palette values from the spec).
2. **R3-02 heather.** mix 0.2-0.3 (mid 0.25), colour B warmer cream (0.62,0.54,0.32); kit change: `yarn.segmentsPerLoop` (spec `/appearance/yarnSegmentsPerLoop` = 5) gives each ply segment its own mask R, so colour B speckles along the plies instead of colouring whole plies.
3. **R3-03 yellow when lit.** heatherColourA toward lemon, mid (0.38,0.31,0.03); albedo range moved to [[0.29,0.25,0.075],[0.43,0.38,0.115]] (luminance mid 0.31; owner decision stands, bible luminance no longer the bound), targetY 0.309. Rig: the preview used AgX and a dim key, so lit renders were about 0.4 of the map's linear value. Preview and `rk views --standard --key-power-w` now use the Standard view transform; swatch key 125 W (was 30), eye sun 4.2 (was 3.0), calibrated so the albedo renders as itself.

Numbers. Map mean linear before (0.297,0.265,0.112), Y 0.261, sRGB mean about (136,129,74); after (0.375,0.312,0.080), Y 0.309, sRGB mean (156,143,64). Lit, before (critic): S_near (88,81,49), P1 (126,116,78); after: S_near (156,144,79), eye 1 m (157,145,82). The lit render now equals the map colour. `rk check maps` 1024: 20 pass, 0 fail, 1 warn (engine ceiling). Renders in `work/renders/v3/{sample,preview,close,maps}`.

What I see. Against owner_loop_olive: the render is clearly yellow when lit; loops are chunkier and more tightly packed, black gaps much smaller, fuzz and crest highlights visible at 0.2 m. Still different: loops read as short rope dashes in strongly horizontal rows (the reference rows are wavier and the loops rounder), twist ridges are fine, matt look. Against owner_sphere_yellow: heather is now fine speckle but sparser and cream-white rather than a 40 percent mix, and still row-directional, not isotropic. Far (3 and 10 m) it still dissolves to a flat tone (R3-04, engine layers, deferred). Possible next lever, not applied: rowWander and rotation higher still, yarn at 2.6 mm.

## Fix round 2 (2026-12-14, review-4: 7/10, pass 8), last round of attempt 2

Changes (spec first, assumed, citing review-4 and owner_loop_olive; palette colours unchanged, only `mix` follows the spec): R4-01 loopRotationDeg 10, loopApexShape 0.7-0.85, loopLengthFactor 0.6-0.8, yarnTwistTurnsPerM 110, new kit param `yarn.plySeparation` (spec yarnPlySeparation 0.5, nests the plies). R4-02 rowWander 0.4, rowJitter 0.15, loopAlongRowJitter 0.35. R4-03 yarnSegmentsPerLoop 10, heatherMix 0.3-0.4, new `fuzz.randomColour` (spec fuzzRandomColour 1: hairs take colour B at the mix).
Checks: `rk check maps` 1024 20 pass 0 fail 1 warn, 2048 19 pass 0 fail 1 warn. Map mean linear (0.370,0.311,0.101), Y 0.309. Renders: `work/renders/v4/{sample,preview,close,maps}`.

What I see. Better: loops are now round domed pills with no braid chevrons, fuzz and B-coloured tips give fine speckle, the colour stays yellow when lit. Worse: the shorter loops (0.6-0.8 of the stitch pitch, yarn envelope less than the pitch along the row) leave a LOT of backing showing; in the 0.2 m close render and the 2x2 map the dark gaps are large and still run as horizontal lanes, so rows still look ruled and the carpet reads sparser than owner_loop_olive (whose pills touch). The wander of 0.4 pitch is visible in the map but not enough to isolate the cavities. Against owner_sphere_yellow the speckle is finer than v3 and closer, but sparse. Likely next lever (not applied, round limit): loopLengthFactor back to about 0.9-1.0 with the round apex, yarnDiameter 2.6 mm, or stitches 150 (denser packing along the row, stitch pitch 2.17 mm, still in spec range).

## Stage 4, attempt 3 (research-driven), round 1 (2026-12-14)

Stage 0 done: playbook `research/blender/carpet-loop-pile.md` (CP) and `realism-principles.md` (RP), cited in `recipe-v3.md` per step. Spec edits first, each note says "ATTEMPT 3 (playbook ...)". Palette colours unchanged (`palette-yellow-v3.json` = same A, B, targetY, backing as `palette-yellow.json`; mix follows the spec, mid 0.325).

Changes: pile height 3.8-5.1 mm (CP C1-C3; the old 2.1-2.8 mm contradicted the playbook and is replaced, reason in the spec); 150 stitches (2.167 mm); crown footprint 1.1-1.25 x pitch and yarn 2.4-2.6 mm (tuned from the playbook's 0.9-1.05 / 2.0-2.6 after a quarter-size test patch left 26 percent backing; the playbook's 15 percent limit wins); kit change: lengthFactor is now the crown FOOTPRINT, and nested plies fill the same yarn envelope (the first v5 build had shrunk the yarn to 1.7 mm, giving bead-like dots). Smooth row wander (14-35 cycles per patch, 0.2 pitch), per-loop jitter 0.06 / 0.15, yaw 6 deg, 3.5 hairs per loop with own colour, fibre heather in the colour step (plyWeight 0.1, 0.5 mm cells, exact mix by rank), roughness legs 0.85 / crests 0.62, sheen 0.5, meso tone +-5 percent at 5 cm. Kit: `plyWeight`, `fibreCellM`, `mesoAmplitude` palette keys, `roughness.crest`, `wanderCycles`, per-shot `view_transform` in index.json, `--sheen`, `--agx`. Tests 93 (3 added), 0 fail.

Numbers. Cavity area (backing) measured on the 1024 bake: 16 percent by the lum map (below 1.6 x backing tone), 13 percent by height (below 8 percent of max); playbook limit 15: borderline, not clearly passed. Mip 2 (4x4 average) of the colour map: mean Y 0.309, coefficient of variation 0.35, so not a flat colour. Roughness map mean 0.74. Map mean linear (0.371,0.311,0.100). `rk check maps`: 1024 20 pass, 0 fail, 1 warn; 2048 19 pass, 0 fail, 1 warn. Texel rule: row 8.0 px, stitch 6.8 px, crown about 7.5 px (all at least 6); ply about 3 px is texture only (separation 0.5).

Renders `work/renders/v5/{sample,preview,close,maps,agx}`: sample and preview use Standard (calibrated key 125 W, sun 4.2) with sheen 0.5; `agx/` is the AgX look render (same lights, sheen 0.5). The view transform is recorded per shot in `v5/index.json`.

What I see. Against owner_loop_olive: closest so far. At 0.2 m the loops are packed round pills with small isolated dark slits and soft crest highlights, rows wander, no braid chevrons, no ruled lanes. Against owner_sphere_yellow: the speckle is now fine and isotropic, but the cream B reads sparse and low contrast next to the mustard A at a mix of 0.325. Problems: the lit colour with white sheen 0.5 is paler and greener than the map (lit means sRGB (165,157,118) / (161,152,110) against map (156,143,64): sheen tint should be yellowish, not white; not fixed); the 5 percent meso tone repeats visibly every 0.325 m in the 1 m eye render (a faint blotch grid), so it either needs a lower amplitude or a non-tiling macro layer; at 3 and 10 m it is a flat tone again (macro layers, engine side); cavity share is at the playbook limit.

Macro maps the engine side needs (not in the tile): (1) a tiling-free low-frequency tone map, 0.5-3 m blotches, +-5-10 percent luminance, in an unrelated period; (2) traffic-lane mask (door to door, 0.61 m wide): darker by 10-20 percent, roughness -0.1; (3) seam map every 3.66 m with a +-3 percent tone step; (4) damp / stain decals with soft edges, 15-35 percent darker; (5) a roughness/sheen macro map (flattened pile glossier). Roblox: MaterialVariant StudsPerTile 1.445 untested.

### Attempt 3, pre-critic self-check fixes (2026-12-14, not a scored round)

1. Sheen tint: `material_from_maps` now sets Sheen Tint to the colour map's mean linear colour. Lit (Standard, calibrated rig, sheen 0.5) before: sample (165,157,118), eye 1 m (161,152,110). After: sample (155,144,87), eye 1 m (155,144,88). Map: mean of the encoded pixels (156,143,64); sRGB of the mean linear colour (172,156,89), the fairer comparison: blue matches (87-88 vs 89), red and green are 8-10 percent darker (155,144 vs 172,156), so not within 5 percent per channel; the lit render is slightly dark, not pale. Not tuned further.
2. Meso tone removed from the tile (palette keys and spec entries mesoToneAmplitude / mesoToneCell deleted): any variation inside a 0.325 m tile repeats every 0.325 m. Added to the engine macro list: (6) meso tone drift, +-4-6 percent luminance at 3-8 cm cells, as a non-tiling layer (or a second texture at an unrelated period, e.g. 1.9 m), applied to albedo and roughness together. Colour-only change: structure maps are untouched (same hashes); colorize re-run on 1024 and 2048, `rk check maps` 19 pass, 0 fail, 1 warn each. Renders re-done in `work/renders/v5/`.

## Attempt 3, fix round 1 (2026-12-14, review-5: 6/10, checklist 4/9), v6

Spec first (notes say "FIX round 1 attempt 3 (review-5 ...)"). Coverage vs aspect conflict, measured on quarter-size test patches (8 px per row, cavity share by lum map / by height): yarn 2.2 mm, 124 stitches, footprint 1.0-1.05: 32 / 28 percent; 136 stitches: 29 / 25; footprint 1.15-1.25: 24 / 21; 152 stitches, yarn 2.3, footprint 1.25-1.35: 19.5 / 16; yarn 2.5, 1.2-1.3: 14 / 10.7 (aspect only 1.07); 160 stitches yarn 2.4, 1.25-1.35: 15.3 / 11.6; yarn 2.2, 1.4-1.5: 17.6 / 14.4; **yarn 2.4, 152 stitches, footprint 1.4-1.5: 13.5 / 10.6, aspect 1.25-1.33**. Chosen the last: meets both the 15 percent backing limit and the 1.2-1.4 aspect, but yarn is 2.4 mm (asked 2.0-2.2) and crowns overlap neighbours along the row by about 30 percent (playbook 15). Pitch 2.139 mm; across-row yarn 0.94 of the row pitch.

1. R5-01: stitches 152, yarn 2.2-2.6 (mid 2.4), footprint 1.4-1.5. 2. R5-02: twist 180 turns/m, plySeparation 0.7, 5 hairs per loop of 0.8-1.5 mm. 3. R5-03: mix 0.4, colour B (0.66,0.60,0.42) (owner-allowed colour tuning; palette-yellow-v3.json follows the spec; palette-yellow.json is untouched); preview key 150 W and sun 5.0 recalibrated.

Results (1024): backing 14 percent by lum map, 11.3 by height (full bake); mip 2 Y 0.309 cv 0.35; map mean linear (0.360,0.311,0.135), sRGB of that (162,151,103); lit Standard sample (163,153,104), eye 1 m (162,152,104): within 1-2 percent. Texel rule: row 8.0 px, stitch 6.4 px (2.139 mm at 0.3175 mm per px), yarn 7.6 px, all above 6 except the stitch at 6.4, which is above 6; ply is texture. `rk check maps` 1024: 20 pass, 0 fail, 1 warn. **2048: 18 pass, 1 FAIL**: normal mean (0.501,0.499,0.849) against blue at least 0.85, a marginal miss from the stronger relief (twist 180, separation 0.7); not worked around, the gate is kept.

What I see (renders `work/renders/v6/{sample,preview,close,maps,agx}`, Standard unless in agx/). Against owner_loop_olive: crowns are now lumpy, tighter, with visible crest highlights, a speckled twisted surface and short isolated slits; closer than v5, still more bead-like and more uniform than the reference's bigger fuzzy pills, and twist reads only as soft mottling at 1024 px. Against owner_sphere_yellow: cream is visible and in better contrast at mix 0.4; fine isotropic speckle; still not the reference's near-white density. Far (3, 10 m): flat tone, macro layers pending.

## Macro layer (pointer, 2026-12-14)

The tonal macro items (1) blotches, (3) seams (off by lore), (5, partial: pile lay) and the 14.63 m repeat answer are built as a reusable kit capability: see `projects/noclip-protocol/elements/l0-carpet-macro/` (`rk macro build|preview`, recipe.md, progress.md). Lanes, stains and damp, roughness macro and meso tone remain engine/generator work.
