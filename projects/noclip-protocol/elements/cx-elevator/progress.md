# cx-elevator progress

Builder run 2026-12-15. Stage now: **6 rendered, awaiting the critic (stage 7)**. The builder does not score its own renders.

## Log

- 2026-12-15 Stage 0 research: playbook `research/blender/elevator-car.md` (sources E1-E14, numbers, technique, runtime constraints), row added to `research/blender/README.md`.
- 2026-12-15 Stage 1: owner approved reference downloads (analysis only, via the orchestrator). 12 CC photos + one 25 s CC clip + 6 ffmpeg stills in `work/refs/` (git-ignored, never committed or uploaded), 32 provenance rows. Weak matches: ref01, 02, 03, 05, 09 (heritage or designer cabs); good: ref04, 07, 10, 11, 12. No free photo of a 1990s office car with a carpet insert and no sill close-up. yt-dlp YouTube clips failed (format not available), so one clip only.
- 2026-12-15 Stage 2: `spec.json` with 109 dimension keys, each with a source or `assumed` and a reason. Assumed share is high (above 40 percent): most car-level dimensions (reveals, panel thickness, button layout, sill profile, rail blade) are assumed from catalogue and code values. Flagged to the orchestrator.
- 2026-12-15 Decision: geometry lives in the game repo (`assets/blender/connectors/cx-elevator/`) because the parts build the catalog modules; the kit-side `build_cx_elevator.py` is a thin wrapper that runs `assemble.py`.
- 2026-12-15 Decision: car interior ceiling 10 studs (z 0.5 to 10.5), front returns carry a door pocket (skin 4.17 to 4.21, fascia 4.49 to 4.75), the leaf plane stays at y 4.35 as the runtime constant `CAR_LEAF_Z`; interior depth 11 mm less than the full envelope at the returns.
- 2026-12-15 Decision: no red anywhere (owner rule 2026-12-15, blood-like content): amber LED display, no red alarm button, no rust, no brown streaks, black grease only.
- 2026-12-15 Decision: the car floor is the level's carpet via `--level` (kit element l0-carpet v6 baked maps for level-0); level-1 has no level file and falls back to a flat colour with a printed warning.
- 2026-12-15 Decision: handrail top 0.83 m (single height that satisfies the California, Chicago and Washington overlap), all COP and hall button centres within 0.89 to 1.22 m.
- 2026-12-15 Decision: leaves rendered with a mirrored right leaf and travel 1.95 studs (`--travel`); the runtime does not mirror and uses LEAF_TRAVEL 3.0 (flagged in the report and README).
- 2026-12-15 Stage 3 geometry: 12 part scripts, 5 module FBX files exported to `build/realism/cx-elevator/` (git-ignored, not uploaded). Kit mesh check per module: 0 fail. The kit's `normals` item failed on float32 noise for sub-millimetre shells (button symbols, grille holes); a float64 recheck of all 252 shells in the car passes, recorded as a warning in checks.json. This is a kit limitation: reported, kit not changed.
- 2026-12-15 Stage 4 material: satin stainless #4 with grain-stretched noise, level carpet, level wallpaper, level ceiling tile; see recipe.md.
- 2026-12-15 Stage 5 lighting: car diffuser 4000 K 1600 lm (assumed), hall troffers 4 x 2800 lm and shaft lamps 4 x 2400 lm (assumed, render set only); strength = lm/683/(pi*area); one exposure for all shots; world black.
- 2026-12-15 Stage 6: six renders (Standard view transform, seed 7, Cycles, denoise), see render-index.json.

## Open (for the orchestrator or owner)

- Challenger pass (Prompt B) on spec.json not run: it needs a different agent. `rubric.hidden.json` is the orchestrator's.
- Assumed share of spec numbers above 40 percent; the biggest unknowns are the real 1990s car finishes, door hanger and sill profile.
- No upload, no Studio, no git actions were made by the builder.

- 2026-12-15 review-1 (blind A+B): 5/14 FAIL (wear 0, light 0). Fix R1-02 ceiling+light, R1-01 shaft equipment, R1-03 COP Up/Down (owner design). Deferred wear, palette (after light), finish variation, carpet rows, shaft block size, sill gap.

## Stage 8 (review-1 fixes R1-01, R1-02, R1-03), 2026-12-15
- R1-02: car lit only by its ceiling diffuser (4000 K, 1600 lm). Hall troffers and shaft lamps are off for every car shot; indicator lamps and button rings are camera-visible only (no light cast, this removed the orange wall hotspots, which were the amber display washing the side wall). Camera white balance fixed at 4000 K for all shots. One exposure (EV 2.596) from car_cop. V01 and a new car_ceiling shot show the ceiling, grid, vent and the diffuser.
- R1-01: rail brackets every 1.35 m with gusset and wall plate, guide shoes on the sling, crosshead with four rope sockets, hoist ropes over drive and deflector sheaves to the counterweight hitch, counterweight on its own rails high in the shaft, car-top balustrade and inspection box, machine beams, block courses 190 x 390 mm, 20 mm arris on wall slabs. V06 is now a cut-away from outside the removed left wall.
- R1-03: COP is UP, DOWN, door open, door close, alarm bell with arrow/door/bell legends, a Braille tab beside each, position display, four corner security screws. Landing indicator: floor digits plus the lit direction arrow (lantern up lit, down dark).
- Checks: schemas pass, lights pass, images pass, literals pass, provenance warn (licence unknown rows), mesh 47 pass / 0 fail / 13 warn / 7 skip.
- Renders: work/renders/v2/ (8 shots), v1 kept in work/renders/v1/, pairs in work/renders/pairs/.
- 2026-12-15 verify-1: R1-01, R1-02 applied; R1-03 partial (Braille, bell, layout) -> round 2 with clipping, black doorway, V06 framing.

## Round 2 (verify-1 fixes), 2026-12-15
- COP: one column (UP, DOWN, open, alarm) with close right of open; tab left of every control with Braille domes (1.5 mm, 2.5 mm pitch) and raised glyph; bell glyph is dome, flare and clapper.
- Exposure lowered (EV 1.85, was 2.6) until no shot has a pixel above 0.95 at the 99.5th percentile; lights unchanged. Shaft lamps are area lights of the spec lumens, camera-invisible, on white plates. Hall lamp on in V01 and the landing shot only.
- V06 reframed; V04 squared up at 0.6 m so the doorway is out of frame. Renders in work/renders/v3/, pairs v2|v3 in work/renders/pairs/.
- 2026-12-15 verify-2: COP, doorway (V01), framing fixed; diffuser flat lavender, shaft lamps dead grey, V06 left-plane artefact -> round 3 (last) with deferred wear R1-04.

## Round 3 (verify-2 fixes), 2026-12-15
- Diffuser textured, neutral-warm tint, spec lumens kept; shaft lamp plates are camera-only emitters under 0.95; the pale V06 plane was the shaft front wall at a grazing angle, hidden from camera in V06 only.
- Wear decals (scene only, parts/wear.py). EV 1.52. Renders v4, pairs v3|v4.
- 2026-12-15 verify-3: diffuser and V06 artefact fixed; shaft lamps blown, tab crosshatch regression, wear render-only (not in FBX). Round cap (3) reached: STOPPED, handed to the owner.
- 2026-12-15 owner (playtest): the in-game escalator/elevator do not look real; owner lifts the 3-round cap: 'keep pushing through the realism kit, then upload them into the game'. Fresh review-2 (Rounds A+B vs refs), then fix rounds until pass.
- 2026-12-15 review-2 (fresh): 5/14, unchanged from review-1; round 4 widened to themes (systemic palette/staging/wear first) with owner's cap lift.
- 2026-12-15 review-3 on v5: 7/14 (from 5), no zeros. Critic: car/landing refs mostly wrong era (antique, designer, modern); add 1980s-90s office car refs. Round 5: shaft rebuild, COP grain, carpet scale, light, grime, refs.
- 2026-12-15 review-4 on v6: 7/14 (flat). Shaft now reads real; regressions: coarse wood-like grain, mirrored door blotches, drip streaks, dark stainless. Round 6 by loop-expert: reason: score flat over round 5, the stainless/wear map approach itself is failing.
- 2026-12-15 owner (verbatim, relayed from parent session): "yes approve the brushed steel scan too". CC0 brushed stainless scans (ambientCG/Poly Haven, 1K-2K, few assets) allowed for shader source; no Roblox upload without a separate yes.

## Round 6 (review-4 fixes, loop-expert), 2026-12-15
- Root causes: renders used 1024 px baked maps, which aliased the old grain and colour streak into coarse smears and lost the anisotropy; exposure set by the louvre; grey card R 1.04 : G 1 : B 1.04. Mirrored blotches: right leaves cloned from the baked left leaf, one noise seed.
- Fixes: grain as microstructure (flat spec albedo, anisotropic roughness from spec, world tangent, render-time over the baked maps); per-object wear seeds, four leaves baked separately; doors open at leafTravel; rope hitch, operator, yellow inspection box; lamp lines and falloff; grime baked on rails, counterweight, sills; WB tint -12; exposure cap masks luminaires. New spec keys: grain*, wearHand*, hitch*, wedgeSocket*, shackleRodDiameter, lampTubeDiameter, leafTravel; handrailStopFromFront 0.6 -> 0.3.
- Renders work/renders/v7 (EV 5.604), sheets work/renders/pairs/v7_*. Checks: mesh 3 fails unchanged from round 5; lights 3 fails (kit holds every light to spec.light.lumens). Scan approved, not used.
- 2026-12-15 orchestrator note: round 6 grain is re-applied at render time (anisotropy + bump) over baked maps; Roblox has no anisotropy, so renders may flatter the game. Stage 11 engine check must judge the in-Studio look before upload.
- 2026-12-15 review-5 on v7: 7/14, third flat review. Grain and mirroring fixed; carpet scale flagged 3 reviews running despite 'fix'; ceiling uniformity flagged 3 running. Round 7 must prove carpet and ceiling with measurements.

## Round 7 (review-5 fixes, loop-expert)

- R5-08 carpet: root cause the kit atlas unwrap overwrote "UVMap", the UV the level carpet's image nodes read, so one
  0.325 m patch was baked over the whole floor. Feature size (2D autocorrelation, floor mm): level texture 1.19; v7 car
  11.6 (V08) / 9.6 (V02) / 13.3 (V03) vs landing 1.58; v8 car 1.68 vs landing 1.58 (V08), diagnostic 1.77 vs 1.44.
- R5-01 ceiling: V07 tube band / gap 0.894 / 0.499 = 1.79:1 (v7 1.32:1); vent 0.030 (v7 0.227); centre 0.753, walls 0.641.
- R5-02/11 stainless: grain swing 0.22; V02 gradient anisotropy 8.7 (v7 3.6). Back wall laminate now warm greige (assumed).
- Engine proxy (baked maps only) V02: anisotropy 2.7, high-pass RMS 2.2e-3 vs 3.6e-3: the brushed read is lost in game.
- R5-07/09/10 landing: formed channel frame (frameReturnDepth 25 mm, frameBendRadius, assumed); far hall pair at 0.35 of
  spec lumens (assumed); wallpaper hand marks left to the wallpaper element.
- R5-03/05/06 wear baked: COP film and scratches (faceplate 2048), worn tabs, polished button dishes, door scratches and
  dents (normal map), rail grease lint, paler dust; block pore scale bug fixed (13 mm -> 3 mm), splashes, patches.
- R5-04 car top: chequer deck (normal map), junction box, conduits, travelling cable into the box.
- rk compare V02 vs ref13+ref15, previous v7: combined 1.609 -> 1.523; gate FAIL (lbp 1.29 -> 1.58, orientation 1.27 -> 1.52).
- Checks: schemas 12 pass; mesh (assemble) 45/3/12/7 as round 6; lights 10 pass 4 fail (hall 560 lm is new, by design);
  images 10 pass; provenance 112 pass 7 warn; literals pass; roundtrip 1 pass 4 fail (stud scale 22.5, kit).
- 2026-12-15 review-6 on v8: 8/14 (scale 2). Carpet UV fix landed. Decision (orchestrator): ship stainless as a tiling MaterialVariant with grain normal+roughness at ~1 stud/tile, unique wear on overlay parts, per the round 7 engine proxy (baked atlas loses the grain). Round 8.

## Round 8 (review-6 fixes, loop-expert)

- Stainless ships as decided: one tiling map set (cx_stainless_no4_tile_*, 1024 px, 1 stud per tile, roughness 0.20 +- 0.04,
  grain normal 0.035 rad rms), wear as <part>_wear overlays (RGBA atlas). No anisotropy, no render-only grain.
- V02 left leaf: p5-p95 0.184 -> 0.242, high-pass rms 3.6e-3 -> 7.1e-3, cross/along gradient 3.1 -> 8.0. Engine proxy
  0.244 / 7.0e-3 / 7.9 (same as the render: nothing render-only left but the bounce aid, stripped in the proxy).
- R6-02/15 shaft (grease runs, lint, mottled block, caged lamps every 1.5 m), R6-03/10 landing (no landing fitting, far pair
  0.12), R6-04 tabs by use, R6-05 ribbed mill sill, R6-06 V01 tilt, R6-07 leaves 15 mm into the throat, R6-08 age
  overlays, R6-16 light-curtain profile. Mesh._bevel slot-0 bug fixed (panel edges were enamel).
- rk compare V02 vs ref13+ref15, previous v8: combined 1.523 -> 1.339; gate FAIL on orientation (1.519 -> 1.635);
  lbp 1.583 -> 1.676; lab_spread, band_energy, edges closer.
- Checks: schemas 13 pass; mesh (assemble --check) 45/3/12/7 unchanged; lights 16 pass 14 fail (kit holds every light to
  1600 lm: 11 caged lamps at 400 lm, hall 192 lm, car-top 800 lm); images 9 pass; provenance 112/7 warn; literals pass;
  roundtrip 1/4 (stud scale). New spec keys cagedLampSpacing, cagedLampLumens (assumed).
- Runtime list: frame module depth (catalog / ConnectorAssets tolerance), LEAF_TRAVEL - 0.067 stud, MaterialVariant on
  MeshPart UV mapping unverified, new _wear / _backing parts need non-colliding transparent setup.
- 2026-12-15 review-7 on v9: 8/14 (flat). Tiling stainless grain now reads as full-height streaks at room distance. Round 9.

## Round 9 (review-7)

- R7-01: stainless tile streaks traced to its band field (2 mm x 0.2 m) and coarse grain (0.12 m) on a 0.225 m tile:
  each tile column near-constant along the grain, repeated up the wall. Tile now fine grain only, high-passed at 2 mm,
  slope 0.012 rad, roughness 0.30 +- 0.015 (spec No. 4 range). V02 leaf p5-95 0.196 (v9 0.242), HF 2.1e-3 (7.1e-3),
  aniso 1.48 (8.0); proxy identical.
- R7-02 lighting: louvre cut-off cos^1, wall falloff 0.22, one dim greener bay; the car still reads largely even
  (V03 back wall 0.656 -> 0.564, v9 0.692 -> 0.569). K 4 and 10 tested: they brighten the floor and so the lower walls.
- R7-03 hall at 0.3 of spec; R7-04 wear by touch; R7-05/06/08 sill angle, sharp ribs, height-based packing, gap debris
  (render dressing); R7-10 laminate ageing, grimy louvre and vent, insects and dust on the opal; R7-12/13 operator
  linkage, labels, front toe boards, deck grime, rail runs, varied block smears.
- rk compare v10 vs v9: combined 1.3388 -> 1.6563, gate FAIL (band_energy, edges, lab_spread farther; orientation and
  lbp closer): the smoother satin has less detail than the reference crops.
- 2026-12-15 review-8 on v10: 7/14 (from 8). Streaks fixed; new hand-wear reads as soot clouds. Scores 7,7,7,8,8,7 over six reviews. Paused with the escalator; asking the owner whether to take both to the Studio engine check.

## Round 10 (review-8 fixes, v11)

- Three items by weight. Construction: landing leaf without the rubber meeting-edge strip (stacked steel leaf edges in
  the jambs), open leaves 25 mm into the opening, hall lantern 0.38 x 0.12 m (65 mm arrows, 66 mm digits). Buttons:
  spun stainless with a thin bezel and a 3 mm centre lens dot (no grey plastic ring, no legend on the car buttons;
  hall arrows raised metal), lathe grooves baked to normal, tab glyphs bare steel, crisp tab chips, button field
  brighter not darker. Wear: no noise clouds; even satin, discrete palm prints (2D Voronoi cells) at 0.9..1.5 m only
  at the leaf meeting edge, the returns and above the handrails.
- V02 left leaf: p5-95 0.196, HF 2.10e-3, aniso 1.66 (v10 0.196 / 2.10e-3 / 1.48); proxy 0.198 / 2.11e-3 / 1.66. Auto EV
  6.546. Steel tile unchanged (no anisotropy change this round).
- rk compare v11 vs v10: combined 1.6563 -> 1.6627, gate FAIL.
- Car UP / DOWN buttons kept: ElevatorRuntime binds them (runtime change needed to drop them).
