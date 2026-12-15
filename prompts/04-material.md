# 04 Material (recipe first, then compile)

**Purpose.** Make the surface look like the real product at three distances. Write a readable
recipe layer by layer, critique it, then compile it to a registered builder of the kit. Edit the
recipe, never the node graph by hand.

Inspiration: "process trace before code" from MaterialApprentice (no licence seen; ideas only):
direct graph generation failed far more often than trace-then-compile, and execution-filtering
candidates is cheap. BlenderAlchemy (unlicensed): one-difference-at-a-time tuning. VLMaterial:
simple parameter-exposed node builders are more reusable (its dataset is non-commercial; not used).
Infinigen (BSD-3): parameter ranges and a wear wrapper; keep its notice if any builder is ported.

## Inputs
`spec.json`, `observations.md`, `realism_kit.materials` registry (`rk describe`), reference images.

## Prompt A: write the recipe (builder)

```
Write {dir}/recipe.md for "{element}". Start with front matter that validates against
schemas/recipe.schema.json. Then one section per layer, in this order:
 1 base albedo   2 macro variation   3 micro detail   4 roughness break-up
 5 normal / bump   6 wear masks
Each section: node types (by type, not by name), parameters with a min, default and max, the
spec value it honours (a JSON pointer such as /albedo or /roughness), and why it exists in one
sentence (what real thing it models). Wear layers state their cause and where they appear.
Scale: say the period of each pattern in metres and the distance at which it should be visible
(3 / 10 / 30 units at the project scale). Reuse an existing builder as the base when
`rk describe` shows one that fits (name it in front matter as "base").
No value may contradict spec.json. Do not write bpy yet.
{do_not}
```

## Prompt B: critique the recipe (a different agent, recipe + spec, no renders)

```
Review recipe.md against spec.json. For each layer: does it model a real mechanism? is the scale
right (a pile loop is millimetres, not centimetres)? is anything uniform that should vary? does a
parameter range include values that break the spec? Is a layer missing (junction wear, edge wear,
seams)? Output a numbered list, each with the layer and one proposed change. Do not write code.
```

The builder applies at most 3 items, once, then compiles.

## Prompt C: compile (builder)

```
Compile recipe.md to a builder. If front matter names a base builder, add the new layers as
parameters or a variant; otherwise write materials/{builder}.py with the registry entry
(name, kind, params with min/default/max, palette, wear, tile size in metres). Follow the existing
builders' structure. Seed all variation; the same params give the same maps. Nodes by type.
Every parameter listed in the recipe is exposed and documented in describe().
Generate up to {k} candidate parameter sets, build each, keep the first that compiles and renders.
```

## Prompt D: tune one thing at a time (builder, after a review)

```
Look at the sample renders and the target reference side by side. 1) The single most visible
difference. 2) The two recipe parameters most likely responsible. 3) Change only those, within
their ranges, and log "param: old -> new, review item id" in progress.md. Rerun the sample.
```

## Outputs
`recipe.md`, registry entry in the kit or the project's adapter, `{work}/renders/sample/` (the manifest is copied to `{dir}/sample-manifest.json`; PNGs and
PNGs from `rk sample`), `checks.json` rows.

## Gate

Machine:
- `rk compile-recipe {dir}`: the recipe validates, every `honours` pointer resolves in `spec.json`, and every
  recipe parameter exists in `materials.describe(builder)` with the same range. For a new builder it writes
  `projects/<name>/materials/<builder>.py` (registered, layer functions to fill in; layers the `base` builder
  already covers are marked); run it again after writing the nodes to re-verify.
- `materials.build(builder, ...)` succeeds; the Cycles sample renders: `rk sample {builder}
  --param ... --out {work}/renders/sample` (manifest lists kit version and commit).
- `rk check maps --dir {dir} --maps-dir {work}/bake` (bake first: `rk bake`): mean linear albedo inside the
  spec range, roughness and metalness inside theirs, no value outside physical bounds, seam test for
  tiling surfaces.
- Tile test for tiling surfaces: the offset seam test of `rk check maps` (ratio at most 2.0);
  `bake.seam_error` below {seam_max}; `bake.tile_preview` written.
- Scale: texel density and pattern period at 3 / 10 / 30 units computed from the spec module size
  and recorded.

Vision (builder, quick; the independent critic is stage 7):
- The three-distance sample reads as the named product at each distance; no visible repeat in the
  flat sample; the corner sample shows the junction.

## On failure
Compile fails: fix the recipe or the builder, not by deleting a layer. A param needs a value outside
the recipe range: widen the range in the recipe with a reason, then recompile. Three rounds, then
stop.


## Rule: photo ratios are not albedo
Ratios measured on a photo (carpet over wall, ceiling over wall, hue, display value) already contain the photo's
light and exposure. Never fold them into albedo: that counts the light twice (a 6 percent floor gives no bounce, the
ceiling above it goes black). Set plausible albedos from the spec ranges (floor and ceiling luminance 0.08 to 0.85), build
the lighting, then match the ratios by lighting and exposure (a recorded exposure bias), trimming albedo only inside the
spec range. `rk space validate` warns about a floor or ceiling albedo outside 0.08-0.85.
