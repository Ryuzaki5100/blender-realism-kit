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
