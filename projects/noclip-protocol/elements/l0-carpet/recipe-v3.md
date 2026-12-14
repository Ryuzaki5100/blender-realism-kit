# recipe-v3: modelled loop patch, driven by the research playbook (stage 0 gate)

Attempt 3. Stage 0 done: `research/blender/carpet-loop-pile.md` (CP) and `research/blender/realism-principles.md`
(RP), both committed (cff078f), cited below. The method is `realism_kit.microsurface` as in `recipe-v2.md`;
numbers live in `recipe-v3.json` (spec pointers) and `palette-yellow-v3.json` (same colours as
`palette-yellow.json`). Spec edits cite the playbook, so every number traces to a source.

Commands:

```sh
bin/rk microsurface build $E/recipe-v3.json --out $E/work/bake/v5/1024 --res 1024 --stem l0_carpet
bin/rk microsurface colorize $E/work/bake/v5/1024 --palette $E/palette-yellow-v3.json
bin/rk check maps --dir $E --maps-dir $E/work/bake/v5/1024 --stem l0_carpet --height .../l0_carpet_height.png
bin/rk views --dir $E --target material --maps .../v5/1024 --preview --subdir v5 --standard --key-power-w 125 --sheen 0.5
```

## Steps and the playbook finding each uses

| Step | Value (spec pointer) | Playbook finding |
|---|---|---|
| Coverage | crown footprint 0.9-1.05 x stitch pitch (`/appearance/loopLengthFactor`); 150 stitches per 0.325 m row, pitch 2.167 mm (playbook range 130-150; footprint tuned to 1.1-1.25 and yarn 2.4-2.6 mm after a test patch measured 26 percent backing at the nominal 0.9-1.05 / 2.3 mm; now 12 percent) | CP section 2 "Consequence": crowns cover 75-90 percent, aspect 1.1-1.5, backing only as isolated dots; section 6: v3 rope and v4 lanes were both coverage errors; section 4 Lattice: 130-150 stitches |
| Pile and yarn | pile 3.8-5.1 mm (`/dimensions/pileHeight`, changed from 2.1-2.8), yarn envelope 2.0-2.6 mm (tuned 2.4-2.6) | CP section 2 table (C1, C2, C3), section 4 Loop crown. Contradiction with the earlier spec (Employ Loop 2.1 mm) is stated in the spec note: squat loops cannot read as pills |
| Smooth row wander | amplitude 0.2 pitch, 14-35 whole cycles per patch (wavelength 4-10 stitches), per-loop jitter 0.06, along-row 0.15, random row phase | CP section 4 Lattice, section 6 ("high-frequency per-loop jitter is noise, not wavy rows") |
| Round pill | apex exponent kept from v4 (0.7-0.85), yaw 6 degrees, lean 0.12 of height, height jitter 6.5 percent | CP section 4 Loop crown |
| Weak twist | 3 plies, 110 turns/m, ply separation 0.5 | CP section 4: twist is texture, ridges at most 0.3 of crown height, else chevrons at 8 px per row |
| Fibre heather | 3.5 hairs per loop (0.5-1.5 mm) each with its own colour number; colour step: score = 0.1 ply + 0.9 isotropic noise (cell 0.5 mm), colour B at the mix by rank (0.25-0.4, mid 0.325) | CP section 2 "Colour structure" and section 4 Colour: fibre heather is isotropic salt-and-pepper, ply heather at most weight 0.1 |
| Roughness and sheen | legs 0.85, crests 0.62 (`/appearance/roughnessLegs`, `roughnessCrest`), spec roughness range 0.55-0.9; sheen 0.5 in previews (spec 0.3-0.8) | CP section 4 Shading, RP section 5 |
| Crest lift, cavity | crest lift 0.15; backing linear 0.04 (palette); cavity area measured on the lum map | CP section 4 Colour |
| Meso tone | REMOVED from the tile: any variation inside a 0.325 m tile repeats every 0.325 m; moved to the engine macro maps | CP section 5.1, RP section 4 layer 3 (placed in a non-tiling layer) |
| Texel rule | see below | RP section 6 |
| Previews | Standard (calibrated) for colour, AgX for one look render; the view transform is recorded per shot in `index.json` | RP section 7 |

## Texel rule and the 1024 patch (RP section 6)

Patch W = 128 x 2.54 mm = 0.32512 m; 1024 px; texel 0.3175 mm; 3150 px/m. Repeating features: row pitch
8.0 px, stitch pitch 6.8 px, yarn crown about 7.2 px: all at least 6 px. Ply (about 0.9 mm) is 2.8 px, below 6: it
is not a repeating shape feature here but a low-amplitude texture (separation 0.5), averaged by mips. Fibre
speckle (cell 0.5 mm, 1.6 px) is stochastic and averages. At 2048 px every repeating feature is at least 14 px.
Density 3150 px/m is above the playbook's 2048 px/m inspection tier.

## Macro layers (not in the tile; engine side, per plan)

CP section 5 and the spec wear list: seams every 3.66 m, traffic lanes, 0.5-3 m blotches, stains and damp
decals. Listed with the needed maps in `progress.md`.
