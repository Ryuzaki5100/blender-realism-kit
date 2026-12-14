# 09 Bake

**Purpose.** Turn the procedural material or the finished object into the maps the engine reads,
deterministically, at a size chosen from texel density.

Inspiration: the Blender manual's baking chapter (colour from the Diffuse pass without lighting,
non-colour data for the other maps, margins); Infinigen's exporter notes on baking pitfalls
(BSD-3; notes only).

## Inputs
Material builder or object, `spec.json` (module size), the engine profile (`export/engines/*.json`:
naming, maps, normal convention, size), `realism.project.json`.

## Prompt (builder)

```
Bake "{element}". Tiling surface: bake.bake(material, out, stem, size, maps) on one tile.
Object: bake.bake_object(obj, out, stem, size, margin) after a unique, non-overlapping unwrap; then
bake.apply_maps. Maps: {maps}. Size: {size}, from texel density = size / module metres, which
must be at least {min_density} px per metre for close inspection and at most the engine ceiling.
Colour is sRGB, everything else Non-Color. Normal is tangent space in the engine profile's
convention. Each material has one active image node. No transparent materials unless the spec
says so. Names follow the profile. Write {dir}/bake.json: maps, size, margin, samples, seed,
texel density, kit version and commit, hashes of the files.
{do_not}
```

## Outputs
Working bakes in `{work}/bake/` (with `preview-tile-2x2.png` for tiling surfaces). Once the gate passes, copy the maps that ship
to the project's `paths.textures` (never into the kit) and record their sha256 in `{dir}/bake.json`.

## Gate

Machine:
- Files exist for every requested map, correct size, correct colour space.
- UVs present; no overlapping islands where the object is unique; island margins at least the bake
  margin.
- Normal convention equals the profile's; `rk check maps --dir {dir} --maps-dir {work}/bake [--height H.png]`: mean
  albedo and roughness range within spec, flat-normal mean near (0.5, 0.5, 1.0), same size for all maps.
- Tiling surfaces: `bake.seam_error(color) <= {seam_max}` and the same for normal and roughness; 2x2
  preview exists.
- Rebaking with the same seed gives the same hashes.

Vision:
- The 2x2 preview shows no seam and no visible repeat of a large feature; the maps look like the
  material (colour has no baked lighting, roughness is not flat).

## On failure
Seam: the pattern is not periodic; fix the recipe layer, not the texture. Lit colour map: bake the
Diffuse Color only. Black normal: the object has no UV or the image node is not active.
