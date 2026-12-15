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
