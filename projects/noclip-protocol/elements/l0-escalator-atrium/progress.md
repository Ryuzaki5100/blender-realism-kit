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
