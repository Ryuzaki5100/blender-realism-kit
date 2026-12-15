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
