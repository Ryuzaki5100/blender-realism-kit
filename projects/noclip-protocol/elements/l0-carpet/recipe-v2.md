---
{
  "schemaVersion": 1,
  "element": "l0_carpet",
  "builder": "microsurface",
  "base": null,
  "specRef": "spec.json",
  "tileSizeM": 0.32512,
  "layers": [
    {
      "id": "loop_pile_geometry",
      "stage": "micro_detail",
      "why": "Level-loop carpet is rows of yarn loops tufted through a backing: each loop is a twisted multi-ply yarn arch of its own height, length, lean and angle, overlapping its neighbours; a shader cannot make that, so it is modelled and baked.",
      "nodes": ["bpy mesh (numpy tubes)", "Cycles orthographic emission passes"],
      "periodM": 0.32512,
      "visibleAtM": [0.2, 0.675, 2.25],
      "honours": [
        "/dimensions/rowPitch",
        "/dimensions/stitchPitch",
        "/dimensions/pileHeight",
        "/dimensions/yarnDiameter",
        "/dimensions/legEmbedDepth",
        "/appearance/loopHeightJitter",
        "/appearance/loopLengthFactor",
        "/appearance/loopLean",
        "/appearance/loopBow",
        "/appearance/loopRotationDeg",
        "/appearance/loopApexShape",
        "/appearance/rowWander",
        "/appearance/rowJitter",
        "/appearance/loopPositionJitter",
        "/appearance/loopAlongRowJitter"
      ],
      "params": [
        {"name": "rows", "min": 16, "default": 128, "max": 256, "doc": "tuft rows in the patch; W = rows x rowPitch"},
        {"name": "stitches", "min": 16, "default": 120, "max": 256, "doc": "loops per row; stitch pitch = W / stitches, kept inside /dimensions/stitchPitch (1.96 to 3.43 mm)"},
        {"name": "seed", "min": 0, "default": 2026, "max": 100000, "doc": "same seed, same patch, same map hashes"}
      ]
    },
    {
      "id": "yarn_plies_and_fuzz",
      "stage": "micro_detail",
      "why": "Yarn is 2 to 3 plies twisted together, and loose fibre tips stand off the surface; both catch light at close range and give the carpet its fuzzy edge.",
      "nodes": ["bpy mesh (numpy tubes)"],
      "periodM": null,
      "visibleAtM": [0.2, 0.675],
      "honours": [
        "/appearance/yarnPlies",
        "/appearance/yarnTwistTurnsPerM",
        "/appearance/fuzzPerLoop",
        "/dimensions/fibreHairLength",
        "/dimensions/fibreHairRadius"
      ],
      "params": [
        {"name": "plies", "min": 2, "default": 3, "max": 3, "doc": "plies per yarn"},
        {"name": "twistTurnsPerM", "min": 0, "default": 220, "max": 400, "doc": "ply twist rate"},
        {"name": "fuzzPerLoop", "min": 0, "default": 0.8, "max": 3, "doc": "loose fibre tips per loop"}
      ]
    },
    {
      "id": "heather_colour",
      "stage": "base_albedo",
      "why": "Solution-dyed heathered yarn is two dye colours twisted together; the colour map is the ID mask (which ply) tinted by two palette colours, so colour is tuned in seconds without touching the structure.",
      "nodes": ["numpy image maths (microsurface.colorize)"],
      "periodM": 0.32512,
      "visibleAtM": [0.675, 2.25, 6.75],
      "honours": [
        "/albedo",
        "/appearance/heatherColourA",
        "/appearance/heatherColourB",
        "/appearance/heatherMix"
      ],
      "params": [
        {"name": "mix", "min": 0, "default": 0.35, "max": 1, "doc": "fraction of plies in colour B"},
        {"name": "crestLift", "min": 0, "default": 0.2, "max": 1, "doc": "brighten loop crests"},
        {"name": "cavityDarkening", "min": 0, "default": 0.2, "max": 1, "doc": "extra darkening in occluded pixels"},
        {"name": "loopTone", "min": 0, "default": 0.08, "max": 0.3, "doc": "per-loop luminance variation"}
      ]
    },
    {
      "id": "cavity_and_ao",
      "stage": "normal_bump",
      "why": "Dark cavities between loops and the lit crests are most of what the eye reads as carpet depth; they come from real occlusion in the model, baked as AO, a cavity map and the normal map.",
      "nodes": ["ShaderNodeAmbientOcclusion", "numpy curvature"],
      "periodM": 0.32512,
      "visibleAtM": [0.675, 2.25],
      "honours": ["/dimensions/pileHeight", "/appearance/backingTone"],
      "params": [
        {"name": "aoDistanceM", "min": 0.0005, "default": 0.0021, "max": 0.006, "doc": "AO ray length; the lower pile height"}
      ]
    },
    {
      "id": "roughness_from_fibre",
      "stage": "roughness_breakup",
      "why": "Matt fibre with no specular film; occluded fluffy pixels are slightly rougher than the crests.",
      "nodes": ["numpy image maths"],
      "periodM": 0.32512,
      "visibleAtM": [2.25],
      "honours": ["/roughness", "/appearance/roughnessCavityGain"],
      "params": [
        {"name": "roughnessCavityGain", "min": 0, "default": 0.12, "max": 0.15, "doc": "roughness added where AO is low; map mean must stay inside /roughness"}
      ]
    }
  ]
}
---

# recipe-v2: modelled loop patch (microsurface method)

`recipe.md` (shader-only method, three critic rounds, kept as history) could not make irregular loops,
deep cavities or yarn detail. v2 models a tileable patch of real loops, bakes it, and colours the maps
separately. Owner direction 2026-12-14: colour moves to saturated yellow / olive-yellow (spec `/albedo`,
`/appearance/heather*`); "we can always tune the colour of the carpet but not the texture", so structure is
baked once and colour is a parameter re-applied in seconds.

Method: `realism_kit.microsurface` (kit 0.3.0). Numbers: `recipe-v2.json` (every number is a `$spec`
pointer into `spec.json`, except the patch layout `rows` and `stitches` and the seed) and `palette-yellow.json`.

```sh
export REALISM_PROJECT=<game repo>/realism.project.json
E=projects/noclip-protocol/elements/l0-carpet
bin/rk microsurface build $E/recipe-v2.json --out $E/work/bake/v2/1024 --res 1024 --stem l0_carpet
bin/rk microsurface colorize $E/work/bake/v2/1024 --palette $E/palette-yellow.json
bin/rk check maps --dir $E --maps-dir $E/work/bake/v2/1024 --stem l0_carpet --height $E/work/bake/v2/1024/l0_carpet_height.png
bin/rk views --dir $E --target material --maps $E/work/bake/v2/1024 --preview --subdir v2
```

## Patch size and texel maths

Engine constraint (Roblox): material maps of 1024 x 1024 px are assumed to be the ceiling (engine profile
`bakeSize` 1024; `maxTextureSize` is `null`, unconfirmed); 4096 is unverified (to test in Studio, stage 11).
A loop must keep its shape, so at least 8 px per loop; repetition must stay acceptable.

| quantity | value |
|---|---|
| row pitch (spec, datasheet) | 2.54 mm |
| rows in the patch | 128 |
| patch W = 128 x 2.54 mm | 0.32512 m = 1.445 studs at 0.225 m per stud |
| stitches per row | 120, stitch pitch W / 120 = 2.709 mm (spec range 1.96 to 3.43 mm) |
| loops in the patch | 128 x 120 = 15,360 (14.5 M triangles with the border copies) |
| 1024 px bake | texel 0.3175 mm, **8.0 px per row pitch**, 8.5 px per stitch (one loop), yarn envelope 6.0 px, one ply 2.8 px, 3150 px per metre, 709 px per stud |
| 2048 px bake | texel 0.1588 mm, 16.0 px per row pitch, 17.1 px per stitch, yarn 12 px, one ply 5.5 px |
| 4096 px | would allow W = 1.30 m (512 rows) at the same 8 px per row; geometry 16 times larger (about 230 M triangles): not attempted, a chunked generator would be needed |

Why 128 rows: 8.0 px per row pitch at 1024 px is exactly the "at least 8 px per loop" target, so the 1024
map is the smallest patch that keeps loops legible; a larger patch at 1024 px would drop below 8 px per loop.
Repetition: 0.325 m is short for a floor, so the patch is the micro layer only; the macro layers E1 to E8 of
`recipe.md` (mottle, damp, stains, wall-base soiling) stay in the engine and break the repeat. The eye-height
preview (tiled 1:1, looking 1, 3 and 10 m ahead) is where repetition is judged.

## Layers

1. **loop_pile_geometry**: rows with two periodic wander sinusoids (integer cycles over W: tiles), per-row
   stagger, per-loop jitter; loop height from the spec pile range with extra jitter; loop length 0.85 to 1.2
   stitch pitches (overlap); lean, bow, plan rotation, apex exponent. A loop is a centre line `a = -L/2 cos(phi)`,
   `z = (H - r_yarn) sin(phi)^q`, sideways shift `(lean + bow) sin(phi)`; border loops are copied across the
   patch edge (a torus), so the render window is exactly periodic.
2. **yarn_plies_and_fuzz**: 3 plies (radius `r sin(pi/n) / (1 + sin(pi/n))`) on a helix of 220 turns per metre
   around the centre line, each swept to a 6-sided tube; Poisson fuzz hairs (0.3 to 0.9 mm) off the plies.
3. **heather_colour**: mask R is a random number per ply; plies below the palette `mix` take colour B. The
   palette is `palette-yellow.json`: A, B, mix from the spec ranges' middles; targetY scales the whole map
   to the spec albedo luminance middle (0.26).
4. **cavity_and_ao**: Cycles AO node (distance = lower pile height), height-derived cavity (periodic FFT blur).
5. **roughness_from_fibre**: base 0.85 (lower spec bound) + 0.12 x (1 - AO); mean lands at about 0.9.

## Maps (all 16/8 bit PNG, stem `l0_carpet`)

`height` 16 bit (z / 3.3 mm), `normal` tangent OpenGL, `ao`, `cavity`, `rough`, `metal` (0), `mask` (R ply
random, G crest, B per-loop random), `lum` (luminance-only albedo), `color` (from `colorize`).
`manifest.json` holds the recipe, the resolved spec values, seed, texel size, kit commit and every map hash.

## Not in this recipe

Damp patches, stains, wall-base soiling, large mottle (engine layers E1 to E8 of `recipe.md`); wear.
The Roblox side (MaterialVariant, `StudsPerTile` 1.445) is untested.
