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
