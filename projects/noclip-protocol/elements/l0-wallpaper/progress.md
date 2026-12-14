# l0-wallpaper progress

- 2026-12-14 stage 0: research addendum `research/blender/wallpaper-aged.md` section 7 (key photo measured; pattern structure corrected: chain stripes + half-dropped double chevrons). Lore: `60-lore/levels/level-0.md` revision 51 (Wikidot), Walls.
- 2026-12-14 stage 2: `spec.json` (assumed values marked), `provenance.json`; schemas and provenance checks pass.
- 2026-12-14 stage 4: new kit module `realism_kit/printed.py`, `rk printed build|colorize|tile|preview`. Pre-critic self-check (not a scored round): first eye render read too faint, so chevron stroke 5->6 mm, dash 4x7 -> 5.5x9 mm, ink darker, opacity .9, normal gain 2->1.5 (stucco look), dot half diagonal 2.8->3.5 mm, darker dot colour; lights moved from 2 close troffers (blown hotspots) to 4 at 1.4 m.
- Maps (work/bake, git-ignored): chevron-1024 (0.53 m, 1,932 px/m), chevron-2048 (1.06 m, 2 rolls, same density), dots-1024, dots-2048. Mean linear (0.620,0.560,0.396), Y 0.561 (spec band 0.45-0.60); roughness mean 0.703; normal mean z 0.988.
- Checks: `rk check maps --seam-axes y` 1024 and 2048, both patterns: 20 pass, 0 fail, 4 warn (engine ceiling unconfirmed + three left/right-wrap warnings: the roll seam is drawn ON the tile edge on purpose; per-variant files `checks-maps-*.json`). Tests 107 pass.
- Previews `work/previews/v3/`: `*_wall_1_0m.png`, `*_wall_3_0m.png` (Standard, calibrated 6500 K troffer rig, eye height 1.2375 m), `chevron_2x2.png`, `dots_2x2.png`, `preview-wall.json`.

## Roblox
MaterialVariant, Pattern Regular, part Color white. StudsPerTile at 0.225 m/stud (level-0 has no override, default scale): 1 roll 0.53 m = **2.3556**; 2 rolls 1.06 m = **4.7111**. OpenGL normal, separate roughness, metalness map all zero (`_metal`).

## Honest look
Reads as aged cream striped wallpaper with grey-green arrowheads at 1 m; seams show as faint vertical lines every 0.53 m; emboss is a fine stipple. Weaknesses: far cleaner and more regular than the photo (no print variation beyond 7 percent density, no stains); the chain stripe lacks the photo's white fillets and dark ladder detail; ink hue is slightly blue-green against the olive photo (the photo is lit yellow-green; our preview is cool white); at 3 m the chevrons read as a regular grid; 1-roll tile repeats every 0.53 m horizontally and vertically (2-roll helps horizontally only). The dot variant at 1 m is a sparse lattice, correct in kind, not yet checked for scale against the photo beyond the assumed plate size.

## Engine layers still needed (cannot live in a repeating tile)
Wall-base grime strip (0-0.3 m) and floor-to-ceiling yellowing gradient (Texture/overlay), tide marks and stains with rims, scuffs at 0.6-1.0 m, ceiling-line shadow, per-panel part Color jitter 2-5 percent, damask third pattern, chair rail and outlet (separate elements).

## Upload (NOT done; owner approval needed)
4 maps per variant to upload: color, normal, rough, metal for chevron-1024 (or -2048) and dots-1024 (or -2048). Nothing uploaded.

## Critic: PENDING
`critic-prompt.md` is written; the orchestrator runs the blind critic (the hidden rubric was not opened or written by the builder). Rounds used: 0 of 3.

## Round 2 (review-1: 5/10 fail), 2026-12-14
1) chevron: 3 nested lines, vertical repeat 132.5 -> 66 mm, grey-white at +12 percent value; 2) chain band: beaded band, bead every 22 mm (10 x 20 mm), grey-white on a slightly darker band; 3) seam contrast -70 percent (gap .8->.24, shadow, dirt, pale edge), dots 9 mm and darker, ageing tied to cause inside the tile only: print fade 25 percent by the age field (UV) and paste-yellowed seam band. NOT baked (position dependent, engine layers): floor-height scuff band, top-of-wall yellowing. Previews `work/previews/v4/`.
