# l0-escalator-atrium progress

| Stage | State |
|---|---|
| 1 observations | done (observations.md; 59 Commons photos, provenance.json) |
| 2 spec | done (spec.json validates; fascia depth, balustrade, slab from refs; paint albedos assumed) |
| 3 plan | done (plan.json via make_plan.py; `rk space validate`: ok) |
| 4 build | done (`rk space build`) |
| 5 lighting | round 1 (lighting.json; grey card EV 4.01 at Standard-probe, AgX view) |
| 6 renders | round 1 rendered, 7 shots, Cycles 160 spp, 1600x1000, denoised, seed 7 |
| 7+ critic, fixes | NOT DONE: a separate critic runs next; no self-score here |

## Round 1 scene
S0-S4 (4.5 m pitch). Three escalators, owner rules of 2026-12-15:
* `esc_long` S0 to S3 up (long, 3 storeys), `esc_mid` S1 to S2 up beside it, different range at BOTH ends,
  outer rail to outer rail 3.4 m (>= 2.8 m), wall/void between, no bridging floor.
* `esc_down` S0 to S2 down (opposite-direction unit).
* A 4.1 m tall slot with soffits at the crossed storeys, a glass-balustrade atrium well, a balcony overlooking
  `void3` on S3, 14 full-height columns, doors in the wall, troffers 0.6x1.2 m 6500 K (10 percent dead).
* Schema: no span cap; stairs straight / spiral (newel) / helical (open void) any span (tested; not in this scene).

## Real vs placeholder
* Escalator units: connectors session's `cx_escalator.fbx` (1 storey, 10.8 m) is used for all three units, with its
  middle stretched by repeating a 12-step slice (long: 4 repeats, down: 2, mid: none). Materials remapped to plan
  finishes by name. Handrail path, glass and comb strips come from that model, not from this kit. Stretch seams not inspected.
* Fascia depth 0.6 m, slab 0.45 m, soffit/paint albedos: assumed from refs (see spec.json readLevel).
* Wall, carpet and ceiling-tile maps are the existing l0 element bakes, copied read-only.
* Glass has no dirt (Roblox cannot show it).

## Known issues for the critic
* Level 0 colour is flat mustard; wall chevron shows but is low contrast.
* The overlook shot looks across the well but the escalator slot is outside the frame.
* Atrium well fascia and ceiling coffer read plainly; no signage or door furniture.

## Round 2 (after critique 1: 6/14 FAIL, wear_cause 0)
Three fixes only (rule 07), plus toolkit work. Wear and Level 0 yellow are queued for round 3 and NOT started.

1. Steps. Cause: the connectors session's FBX has no steps at all; its `deck_steel` mesh is the smooth ramp the critic saw.
   The kit now removes that deck and builds its own steps over the truss (`connectors._steps`): level treads with cleats
   (8 mm pitch, 6 mm deep, ridge 3 mm), cleated dark risers, one extruded profile per step. Finishes: `escalator_steps`
   albedo 0.40, roughness 0.35, metallic 1; `escalator_riser` albedo 0.065. Seam crops (2 m, 1000 px) in
   `work/renders/round2_seams/` (contact sheet `seams_contact.png`): every seam of esc_long (5) and esc_down seam 1 shows
   continuous steps, no gap, no doubled step. Defects seen: a small tone/shape jump in the handrail at the slice joins (model
   stretch); esc_down seams 0 and 2 are invalid crops (camera inside the ceiling build-up of S1/S2, ceiling tile filling the frame).
2. Floor cuts. Toolkit rule in `plan.cut_edge_config` and `build._slabs`: every free edge of a connector cut gets a 1.1 m glass
   guard, 0.36 m fascia and soffit; only the top-landing edge is open. `validate` errors when the guard is off or under 1.1 m.
   Tests: `test_every_free_cut_edge_is_guarded`, `test_cut_guard_is_built_and_steps_are_cleated`. In the plan the slot well also
   got glass guards on the x 14 to 23 edges, and the solid slot walls beyond x=14 were removed.
3. Top landing. `void3` now runs to x = comb + 0.3 m (comb 0.3 m from the slab edge), the guard breaks 3.1 m for the escalator
   exit; esc_long no longer has an S3 cut. Columns west of the edge run S0 to the S4 soffit (17.55 m) through the void. The
   duplicate slot_top ceiling is gone. `top_landing` is now an eye shot 3 m past the comb looking back at the guard and the well.

Toolkit: `render-index.json` carries `focusDistanceM` and `metresPerPixelAtFocus` per shot; `rk compare --cand-index render-index.json
[--shot id] --advisory lab_mean` reads it (verified on crossing vs ref_21, ref mpp estimated 0.004). lab_mean is advisory for this
element: the references are white malls and Level 0 stays yellow; do not tune toward white.

Renders (Cycles 160 spp, 1600x1000, AgX): `work/renders/round2/` eye_hall, slot_up, riding, crossing, overlook, top_landing,
balcony_back, plus new `pair` (S3 balcony looking down at esc_mid's top landing and the slot) and `column` (S2, full-height
columns passing S2 and S3). `pair` shows esc_long only partly: it is inside the slot between walls.

Known issues for critic 2: treads read near-black in the dark slot (metal albedo 0.4 reflects dark surroundings); handrail
join at slice seams; model newel glass reads as a mirrored blob (FBX); no wear (zero axis); colour still khaki.

## Round 3 (after critique 2: 6/14 FAIL, wear_cause 0; round 2 fixes landed)
Fixes, in the coordinator's order. Level 0 yellow is round 4 and not started.

1. Clad truss. `connectors._truss_clad`: for every model escalator (stretched or not) side panels and a bottom soffit run from
   the step nose line down 1.0 m (`ESCALATOR_DEFAULTS.truss` 0.95 to 1.0; the floor cuts use the same number), panel joints
   every 1.2 m along the slope (4 mm gaps), finish `escalator_truss` (painted, albedo 0.65, roughness 0.45). One underside view
   per unit: `under_long` (S0, slot), `under_mid` (S1), `under_down` (S0 hall). crossing now shows esc_down closed underneath.
2. Glass. The model's `cx.glass` maps to `escalator_glass`: a thin-sheet shader (Fresnel IOR 1.52 mixing clear and glossy 0.03; no
   refraction, no metal). The mirror blob came from the FBX's imported custom normals on the thin sheet, so glass meshes now
   get flat shading and the custom-normal attribute is dropped; stretched slices are welded and doubled faces deleted
   (`_drop_duplicate_faces`). `cx.stainless_guide` maps to a satin finish (roughness 0.6, metallic 0.6) instead of chrome.
   Deviation: the glass is a thin-sheet shader, not a 10-12 mm solid with transmission; the guard glass of the floors keeps
   the transmission material.
3. Wear with a cause (`space.wear`, plan block `wear: {seed: 11}`), 224 marks, every one carries its cause in `scene.info`:
   - shoe traffic off each comb plate wears and soils the pile: a lane 2.6 m long, 1.3 m wide, alpha 0.30 at the comb falling
     to 0 (about 8-12 percent darker inside 2 m); 6 lanes;
   - grit and rubber dragged off each comb collect on the plate: a dark band 0.4 m deep, 6 bands;
   - soil carried along the walking lines between a storey's escalator exits and the hall centre: 1 to 3 m blotches, 12;
   - capillary damp at the foot of perimeter walls (darker, roughness 0.8 in Blender) with the matching tide mark up the wallpaper:
     48 + 48; condensation running down 5 column shafts soaks the carpet at their bases;
   - trolley wheels and shoes scuff the wall above the skirting: 71;
   - feet kick grit against the glass shoe along every glass guard: 28.
   Stains: soil hue 40, damp 47, scuff 40 (low saturation), grime 42 degrees; `wear.tint_ok` refuses red-brown. All marks are
   alpha PNG decals (`work/wear/lane|blob|strip.png`, seeded); Roblox can show them as Decals. The damp roughness change is a
   Blender-only cue. Not built: grime at handrail returns.
Also (critic round 2 fix 2, cheap): the void's walls now run as one finish from the S2 floor to the S4 soffit (the S2 perimeter
walls in the void are tall, the per-storey S3 walls start at the balcony edge); the S3 slab now begins at the balcony edge instead
of leaving a 0.3 m ledge along the walls; ceiling edge trim is skipped where a void removed the ceiling; the S2 ceiling stops at the
balcony line.

Toolkit: `rk compare` recomputes a previous round's combined with the current advisory set (warning, both numbers in the gate) and
has `--repeats N` (crop-jitter noise estimate, warns when the gate tolerance is under twice the noise). Tests: 23 in test_space,
2 new in test_compare.

Renders: `work/renders/round3c/` (1600x1000, 160 spp, AgX), 12 shots: the 9 named + `under_long`, `under_mid`, `under_down`.
Earlier passes in `round3` / `round3b` are superseded.

Known issues for critic 3: wear is subtle (floors read nearly clean outside the comb lanes; strips look soft on walls); treads still
dark in the slot; handrail join at slice seams; esc_down seams 0 and 2 not re-shot; troffer lens; doors; fascia detail; Level 0 yellow.

## Round 4 (after critique 3: 7/14 FAIL, no zero; wear 1)
Fixes in the coordinator's order. Renders are under the Standard view transform (Roblox has no AgX).

1. Wear that reads as its causes (`space.wear`, rewritten textures and placement; 305 marks, each with a named cause in `scene.info`).
   - Wall scuffs: clusters of crisp streaks, 5-30 mm thick, 50-400 mm long, slightly tilted and curved, 0.05-0.35 m above the floor,
     edge ramp 3 mm (`SCUFF` limits in `wear.py`, tested), tapered ends and an empty 8 px border so no rectangle shows (texture
     2048 x 384 for 1.6 x 0.3 m, 0.78 mm per px). Placed where traffic turns: both ends of every wall (corners), both sides of
     every door, 90 percent of column arrises (one face each), the newel sides on the landing next to each comb, plus one
     cluster per 7 m along a run. Hue: neutral dark (0.05, 0.045, 0.035), low saturation.
   - Comb lanes: 1.0 m wide (the comb), alpha 0.40 for the first 1.5 m (about 22 percent darker than the carpet), fading to 0 at 3.5 m,
     elongated pile streaks along the lane, crushed-pile roughness 0.6 (Blender-only cue). BUG FIXED on the way: the lanes and
     the exit points were 1.5 m inside the unit (under the landing plate), which is why they never showed in round 3's frames;
     they now start where the plate ends and the carpet begins.
   - Damp: a wavy tide line 2-5 mm wide (4096 x 512 texture for 4.0 x 0.5 m, 1 mm per px) at 0.24, 0.33 or 0.42 m with a darker
     blotchy band below it and 0.3 m end ramps; wall-foot damp on the floor stays a soft strip.
   - Hue 40-60 degrees: `TINTS` hue-checked (`tint_ok` 39.99-60.01), `fix_hue` nudges anything under 40 up to 41. Floor stains are
     now darker copies (x0.45 soil and lane, x0.5 damp, x0.3 grime) of the GRADED carpet (`wear.tints`, from make_plan), so a stain can
     never lighten the pile; the tide mark has its own dark yellow tint (0.040, 0.036, 0.016, hue 48).
   - Own zoom crops at the critic's three spots (round4b renders): `under_down` left wall base shows the corner cluster as crisp
     dark streaks and a thin wavy tide line; `column` wall bases show small clusters and a faint tide line at 12 m; `top_landing`
     comb lane lies below the frame (the camera stands 3.6 m past the comb, the lane runs toward it): added `lane_exit` (S3, 7 m back along
     the lane) where the 1 m lane is plain to see. Also added `wall_corner` (S0, scuff clusters at a wall base) and `tread_close`.
2. Level 0 yellow, measured (look-loop logic, `measure.sh` ratios plus hue/saturation of display values; method in the spec).
   - References: the Wikidot Level 0 image `60-lore/_media/level-0/oglevel0.jpg` (note `60-lore/levels/level-0.md`, revision 51) and the
     l0-carpet reference `mz159_arches_room_fluorescent.jpg` (the logic sheets sheet_01/03 are fiction and were used for hue only: they
     are not boxed). Boxed medians, display values: wall hue 55-59 (mz159 52), sat 0.25-0.54, G/R 0.99, B/R 0.62-0.75; carpet hue 39-47,
     G/R 0.85-0.86, carpet/wall (0.76-0.95, 0.66-0.83, 0.41-0.72); ceiling/wall (0.69-0.71, 0.60-0.61, 0.37-0.46) (the look-loop
     note gives 0.80, 0.80, 0.75).
   - View transform: AgX desaturated the same scene (carpet sat 0.23, hue 45) against Standard (carpet sat 0.34 before any grade):
     Standard is the variant; Roblox's own tone mapping is not AgX.
   - Changes (finish `grade`, a per-channel linear gain, recorded in spec.json appearance `*Grade`): wallpaper x(1.00, 1.10, 0.86) (and the
     painted soffits, fascias and columns), carpet x(0.18, 0.14, 0.05) with specular 0.1 (dead pile; the specular was lifting the
     carpet toward white at the grazing angles), ceiling tile x(0.80, 0.95, 1.35). Tile maps and macro overlay are untouched.
   - Achieved (eye_hall, boxes in the spec): wall hue 58.3-53.3, sat 0.35-0.33, G/R 0.96-0.99, B/R 0.65-0.67; carpet hue 42.5, G/R 0.86,
     carpet/wall (0.93, 0.83, 0.73); ceiling hue 50.0, ceiling/wall (0.60, 0.57, 0.48).
     In range for wall hue, G/R, B/R, carpet hue and G/R; carpet/wall is at or just above the top of the photos' spread in R (0.93 vs
     0.95 top) and mid in G and B; the ceiling ratios sit with oglevel0 and mz159 (not the look-loop's 0.8), and it is MORE saturated than
     the wall (B/R 0.54 vs 0.67), as in both photos, against the critic's "slightly less saturated" (the critic's wish was not matched).
     Not done: the wallpaper chevron contrast (dL* 5-8 at 5 m) was not touched.
   - Deviation: the carpet now renders dark (display value 0.40, albedo about 0.07, 0.05, 0.007) because the photos' carpets read darker
     than their walls; the spec's albedo band (owner: yellow) is kept for the map, the grade is the difference.
3. Lighter treads and decking. Tread top profile (ridges, grooves and groove walls) is now one finish (before, the grooves took the dark
   riser finish, so 60 percent of the tread read black); treads are dielectric albedo (0.19, 0.19, 0.20), roughness 0.5 (the second of the
   critic's two options); 40 mm yellow demarcation (0.6, 0.5, 0.1) on both tread sides and the back edge of every tread
   (`connectors.DEMARC`, 3 faces per step, tested); deck and skirt satin: metallic 0.6, roughness 0.42/0.4, albedo 0.6. Glass re-judged
   (riding, slot_up, top_landing, lane_exit): with light treads the clear sheet reads clear, the smoked look was the black treads behind it;
   the glass finish is unchanged.
4. Glass edge. `glass_edge` finish (albedo 0.45, 0.55, 0.50, roughness 0.1): the floor guards' glass is now 12 mm thick with edge faces
   in that finish; the imported thin escalator sheet gets a 12 mm strip along its FREE boundary only (edges used by one face, matched by
   position so slice joins stay clear), `connectors._glass_edges`. The thin sheet itself is unchanged.
5. Toolkit: with `--repeats N` the compare gate tolerance is `max(configured 0.10, 2 x measured combined noise)`, printed as
   "gate tolerance: 0.xxx = max(...)" and stored in `gate.tolerance`, `gate.toleranceNote`, `noise.effectiveTolerance`. Finish `grade`
   and `specular`. Tests: 146 pass (144 before): one new in test_space (demarcation, glass edges, grade, specular), the wear test extended (scuff, lane, tide limits, hue fix), one new in test_compare (tolerance rule).

Renders: `work/renders/round4b/` (1600 x 1000, 160 spp, Standard), 15 shots: the 12 of round 3 plus `lane_exit`, `wall_corner`, `tread_close`.
(`round4/` is an earlier pass with a visible rectangular tide band, superseded.) `rk compare` vs the same references with
`--advisory lab_mean --repeats 6` and the round 3 documents as `--previous` (the views changed from AgX to Standard, so the
distances are not strictly comparable):
   eye_hall      0.712 (round 3 0.971)  gate FAIL  tolerance 0.100 (noise std 0.022)  [lbp]
   slot_up       0.673 (round 3 0.855)  gate PASS  tolerance 0.100 (noise std 0.016)
   riding        1.087 (round 3 1.252)  gate FAIL  tolerance 0.150 (noise std 0.075)  [repetition]
   crossing      0.579 (round 3 0.797)  gate PASS  tolerance 0.100 (noise std 0.018)
   overlook      1.148 (round 3 1.714)  gate FAIL  tolerance 0.100 (noise std 0.030)  [orientation]
   top_landing   0.797 (round 3 1.245)  gate PASS  tolerance 0.100 (noise std 0.048)
   balcony_back  1.093 (round 3 1.448)  gate PASS  tolerance 0.100 (noise std 0.043)
   pair          0.742 (round 3 1.209)  gate FAIL  tolerance 0.100 (noise std 0.048)  [orientation, repetition]
   column        0.942 (round 3 1.235)  gate FAIL  tolerance 0.180 (noise std 0.090)  [repetition]
   under_long    1.334 (round 3 1.439)  gate PASS  tolerance 0.176 (noise std 0.088)
   under_mid     1.250 (round 3 1.361)  gate FAIL  tolerance 0.100 (noise std 0.025)  [repetition]
   under_down    1.323 (round 3 1.534)  gate PASS  tolerance 0.279 (noise std 0.139)
Gate fails are single-metric regressions (lbp, repetition, orientation) beyond the tolerance, not a rise of the combined distance.

Known issues for critic 4: carpet and ceiling are dark and low-contrast (the ceiling more so than the photos' crop of a lit ceiling);
the slot ceiling reads grey-green; the wallpaper chevron is still invisible beyond about 3 m; doors are black holes; fascias are bare
boxes; hopper-shaped esc_down cut fascia; handrail join at slice seams; troffer lens flat; scuffs and the tide line are small at 10 m+
(they are the critic's real sizes, so far shots show them as a few pixels); the lane has a soft 6 cm edge; wear is a Blender decal
set, the lane and tide roughness changes are Blender-only (a Roblox Decal carries colour only); `top_landing` itself still does not
show the lane. Placeholders: the escalator geometry is the connectors session's FBX stretched, steps, truss and glass edges are the kit's.

## Round 5 (after critique 4: 7/14; walls match Level 0, carpet mud, ceiling blue-black)
Cause (critic): the round-4 photo ratios were folded into albedo, which counts the photo's light twice; a 5-7 percent floor gives no bounce
and the ceiling goes black. Fix: plausible albedos, light and exposure decide the ratios.
1. Albedos and exposure. Carpet grade x(0.55, 0.50, 0.62) on the map mean (0.36, 0.31, 0.135) = albedo (0.20, 0.155, 0.084), luminance 0.16 (the
   critic asked 0.25-0.30 then allowed a trim to 0.15-0.30: 0.16 because the floor already reads brighter than the wall, see below);
   ceiling grade x(1.04, 1.05, 1.10), the 1.35 blue gain is gone (albedo about 0.70, 0.66, 0.55); wall grade kept except G 1.10 to 1.15
   (wall G/R was 0.94). Exposure: plan `exposure.biasStops` 1.3 on top of the grey card (probed EV 4.19, used 5.49; recorded in
   render-index and lighting.json) puts the median lit wall at display 0.757 (target 0.75-0.80).
   Measured on eye_hall vs oglevel0.jpg (display values, same boxes as round 4): wall hue 54.0-61.0 (photo 55-59), sat 0.36-0.37 (0.38-0.54),
   G/R 0.96-1.01 (0.99), B/R 0.63-0.64 (0.62); carpet hue 41.4 (47), sat 0.32, G/R 0.90 (0.86), carpet/wall (1.19, 1.11, 1.27) (photo 0.76,
   0.66, 0.41); ceiling hue 42.6, ceiling/wall (0.88, 0.80, 0.81) (photo 0.69, 0.60, 0.37; look-loop note 0.8, 0.8, 0.75). The ceiling now
   lifts with the bounce and sits on the look-loop numbers. The carpet is NOT matched in lightness: with real albedo it is brighter than
   the wall (floor gets direct troffer light, 1.2x wall); the photo's carpet is darker. I stayed inside the 0.15-0.30 albedo band and
   report it instead of dropping below. Record: spec.json appearance yellowAchieved.*, exposureBiasStops.
2. Wallpaper chevron: finish `contrast` {k 1.6, pivot = map mean} (raises the print about its mean, before macro and grade), spec
   wallpaperContrast 1.6. The grey-green motif colour is unchanged (only its contrast); I did not measure dL* at 5 m.
3. Cleats along travel: treads now carry ridges and grooves running front to back (8 mm pitch, 6 mm deep, ridge top 3/8 of the pitch, about 120 per tread),
   riser ribs vertical, offset 6 mm so they interleave (`connectors._steps` rewritten; side caps and a plain back riser; test checks
   every tread top face runs along the travel). NOT done: the comb teeth lining up with the cleats (the comb plate is the FBX's; no kit comb yet).
4. Toolkit lesson: prompts/04-material.md rule "photo ratios are not albedo"; README paragraph; `plan.validate` warns when a floor or ceiling
   finish's luminance albedo (after grade; plain or maps with colour.json) is outside 0.15-0.85 (`plan.ALBEDO_WARN`, `finish_luminance`);
   `exposure.biasStops` in run.py. Tests 147 pass (146 before; one new for cleat direction and the albedo warning). The atrium plan validates
   with no warnings.
Renders: `work/renders/round5/` (1600x1000, 160 spp, Standard), the same 15 shots as round 4.
Known issues for critic 5: carpet lighter than wall and pale tan; doors black holes; bare fascias; hopper fascia of the esc_down cut; handrail
joins; flat troffer lens; comb teeth vs cleats; scuffs small at distance; wear roughness cues Blender-only.
