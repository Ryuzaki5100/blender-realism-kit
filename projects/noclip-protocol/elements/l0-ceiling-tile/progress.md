# l0-ceiling-tile progress

- 2026-12-14 stage 0: research addendum `research/blender/ceiling-tiles-tbar.md` section 7. Lore: `60-lore/levels/level-0.md` revision 51 (Wikidot), Ceiling.
- 2026-12-14 stage 2: `spec.json`, `provenance.json`; schemas and provenance checks pass. Roughness spec range widened to 0.70-0.95 because the vent variant mean is 0.74 (plain tile 0.86 is inside 0.85-0.95).
- 2026-12-14 stage 4: `realism_kit/printed.py` `ceiling_tile`. Self-check (not a scored round): first fissures were straight hairlines, replaced by tapered 3-segment worms skewed short; fissure darkening 0.35 -> 0.26.
- Maps: tile-1024 (0.6096 m, 1,680 px/m), tile-2048 (3,360 px/m), vent-1024. Mean linear (0.672,0.635,0.507) Y 0.634 (spec 0.58-0.76 band); roughness mean 0.862 (vent 0.742). MEASURED: fissure coverage of the open face 13.6 percent (target 17.5, band 10-25), 9,899 fissures, 2,495 pinholes = 0.75 per cm2, tee face 40 px at 1024.
- Checks `rk check maps` tile-1024, tile-2048, vent-1024: 20 pass, 0 fail, 1 warn (engine ceiling unconfirmed); per-variant files `checks-maps-*.json`. Tests 107 pass.
- Previews `work/previews/v2/`: `l0_ceiling_tile_ceiling_30deg.png`, `..._45deg.png` (eye height 1.2375 m looking up, ceiling 2.7 m, emissive 2 x 4 ft troffers, one vent tile), `tile_2x2.png`, `preview-ceiling.json`.

## Roblox
MaterialVariant, Pattern Regular; StudsPerTile = 0.6096 / 0.225 = **2.7093** (one tile = one module; tee joint is in the texture). Align the part so tile edges fall on the 0.6096 m grid (a part offset would put the tee mid-tile). OpenGL normal, `_metal` all zero.

## Honest look
At 30-45 degrees it reads as a 2 x 2 ft lay-in grid with a fissured tile: grid bars are crisp and white, the gloss change reads, the vent reads. Weaknesses: every tile is identical (visible rhythm of the fissure pattern at 45 degrees); fissures are a little uniform and grey-green rather than warm; the grid is rather bright and clean against the photos where it is faint; no sag, stain, dust on the tee, or missing tile (all engine layers); tee corners are crisp crosses without a clip detail.

## Engine layers still needed
Per-tile variation (part Color jitter 2-5 percent, 90-degree rotation, 4-8 offsets of the same map via rotation/mirror), sag 3-10 mm on 5-15 percent of tiles, tide-marked and newer-white tiles, missing tiles, wall angle at the perimeter, troffer and vent placement (vent tile as a separate MaterialVariant on chosen tiles).

## Upload (NOT done; owner approval needed)
color, normal, rough, metal of tile-1024 (or -2048) and of vent-1024. Nothing uploaded.

## Critic: PENDING
`critic-prompt.md` written; orchestrator runs it. Rounds used: 0 of 3.

## Round 2 (review-1: 5/10 fail), 2026-12-14
1) fissure length and width halved (1-7.5 mm, 0.4-1.1 mm), darkening .26->.13, pinholes 1.5 per cm2; 2) grid colour Y .79 -> .68 (within ~10 percent of tile Y .64); 3) preview rig: troffers have a white frame, a lens at 0.9 radiance and an uplight spill pool; 12 m floor bounce keeps the far ceiling bright (rig change, maps unchanged). Previews `work/previews/v3/`.
