# cx-stair progress
- Stages 0-6 done by the builder: research, references (7 downloaded stills, no clips), spec, geometry (flight, local, core), carpet material with wear, neutral lighting, render set v1 (flight 6, local 4, core 5).
- Checks: 52 pass, 2 fail (local flight going/2R+G, known envelope exception). See checks.json.
- Not done: stage 7 critic, hidden rubric, wrap (Hollywood) variant, clips.
- Renders: work/renders/v1 (git-ignored).

- 2026-12-15 review-1 (blind critic A+B): 5/12, FAIL (wear_cause 0). Fix R1-01 wear, R1-02 satin nosing, R1-03 riser loop scale; R1-04 palette deferred (shared l0-carpet, level look loop).

## Fix round 1 (review-1, stage 8)
Plan (3 items, edits only, spec values unchanged):
- R1-01 wear: stair_common.carpet_material, tread/riser mask block (`tread_mask = ...`). Added a world-space walking lane (gaussian across the stair, sigma 0.34-0.48 m, centre jitter +-0.15 m and strength 0.45-1.0 hashed per step, fading from nosing to tread back, noise-broken), toe scuffs on the lower 2-10 cm of risers along the lane, and used the top of the spec ranges wearLightening/wearNormalFlatten/wearRoughnessDrop for the worn parts. stair_common.insert_material: ribs lighter (grey, up to 2.6x of a 0.025 albedo) and smoother in the lane, per step (step = z // rise). assemble.Mats passes across axis, lane centres (flight 0; core -8, 8) and rise.
- R1-02 nosing: aluminium_material roughness 0.38-0.45 (inside spec 0.35-0.45), anisotropy 0, fine brushed bump along the nosing; metalness stays 1.
- R1-03 riser scale: measured UV density of tread and riser carpet in the built mesh: 0.692 UV per stud on both, identical (new check "carpet UV density tread = riser"). No scale change was needed or made; the difference in S04 comes from the camera (about 0.45 m from the riser, treads seen at grazing angle). See notes in the builder report.
Result: renders in work/renders/v2 (same cameras, seed, samples, per-module EV as v1), before/after pairs in work/renders/pairs/. Checks: see checks.json (58 pass, 2 known envelope failures).
Not changed: R1-04..R1-10 (deferred by the orchestrator).
- 2026-12-15 verify-1: R1-01 partly (lane not visible), R1-02 partly (top-edge stripe), R1-03 not fixed (riser loops coarser in S03 even though farther). Round 2 redo.

## Fix round 2 (verify-1: none passed), v3
Plan (3 items, edits in place):
- R1-03: diagnostic work/renders/diag/ (diag_carpet.py): same carpet, one tread and one riser piece, face-on, same distance and light, plus checker, rolled-camera and no-normal variants. FFT of the renders: ripple period 6.5 / 5.5 / 6.5 px on tread and riser (equal scale; the riser's fast axis only differs by the camera roll). The shader samples the "uv" layer for both. No mapping fault found; see the report for the cause of the S03 impression.
- R1-01: found the real defect: the wear UV layer was written in studs, the shader reads metres, so the lane was 0.09 m wide and the scuffs were 0.5-3.6 cm tall (stairs.Flight.carpet). Fixed to metres. Lane: wearLightening raised to [0.08, 0.17] (assumed, note in spec) so the centre reads 8-10+ percent; new spec key toeScuffLightening [0.10, 0.22]; scuffs wider and taller. Insert wear lighter grey, no gloss (roughness up, spec level 0.2).
- R1-02: new spec key nosingEdgeRadius 0.001 m (assumed) used as the bevel of the nosing; the insert now starts at the end of the nose arc (no flat metal sliver, no gap), which removes the dark seam and the hard white line from the sliver.
Result: renders in work/renders/v3, pairs v2|v3 in work/renders/pairs/. Checks 58 pass / 2 known envelope fails. Spec revalidated.
- 2026-12-15 verify-2: R1-03 fixed (diag), R1-02 accepted (crown highlight + cut edge are real), R1-01 still too subtle. Round 3 (last): wear strength.

## Fix round 3 (verify-2), v4
R1-01 only. Lane: per-step offset +-0.40 m (was 0.15), width 0.30-0.55 m, strength 0.45-1.0, mask x1.5 so the flattened/glossier cue (normal flatten, roughness drop, sheen +0.35 x mask) reaches the spec top; lightening stays at the spec top 0.17 (already inside the range; see report). Toe scuffs x3.4 and wider offsets, at toeScuffLightening top 0.22. Insert worn band: lighter (3.4x albedo, still grey), wider, per-step. Riser-foot darkening removed. Diagnostic dark band: the diagnostic's own light fall-off (diag_flatlight.png). Renders v4, pairs v3|v4 in work/renders/pairs/. Checks 58/2 known.
- 2026-12-15 review-2 (fresh blind critic on v4): 5/12 FAIL again (wear_cause 0). Stage 7-8 round cap reached (3 fix rounds): STOP, hand to owner.
  Orchestrator reading: the lane is measured at 4-9% lift but invisible to two critics; the shared l0-carpet reads as bright beads on near-black backing (R2-06) and flattens at distance (R2-07). Its high-frequency contrast likely masks the low-frequency lane and drives the riser-coarseness perception (R2-05). Next step is probably in the l0-carpet element (denser loops, less backing showing, macro variation), not in cx-stair.
