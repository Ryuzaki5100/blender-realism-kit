# Do-not list

Concrete patterns to avoid, pasted into every builder and critic prompt as `{do_not}`. Naming the
specific failure works better than "avoid the AI look", which only swaps one default for another.
Grow it from observed faults: append a line, with the date and the review id that found it.

Seeded 2026-12-14 from the kit research (`prompt-sources.md`) and the game project's lessons.

## Surfaces and materials
- Uniform roughness (everything 0.5). Carpet is ~0.95, painted steel ~0.35, old vinyl ~0.5 with
  scuffs ~0.8. Take the range from `spec.json`.
- Pure white or pure black albedo. Non-metal albedo stays roughly within 0.03-0.9 linear; a lay-in
  ceiling tile does not exceed its measured reflectance (about 0.8).
- Flat colour or plain noise standing in for a material. Name the material and its construction.
- The same stain, scratch or pattern repeating at a visible period. Large marks are world-space,
  small marks are random per tile.
- Dirt as an even overlay. Wear has a cause and a place (leak, walking line, heat, hands).
- Detail that reads at 10 m and dissolves at 1 m, or the reverse. Judge at three distances.
- A material that tiles visibly at its module size (offset test before baking).

## Geometry and junctions
- Perfectly sharp edges. Bevel every exposed edge to a real radius from the spec.
- Zero thickness: a tile coplanar with its grid, a door with no frame depth, a panel with no edge.
- Bare lines where two materials meet. Real joints have skirting, cove, sealant, trim, a shadow gap
  or a threshold bar. Write the junction as an element, even if the answer is "nothing".
- Floating objects with no ground contact; cards or flat photos standing in for 3D forms.
- Grey boxes. Silhouette first, then secondary forms, then detail.
- Modelling from memory of another game's version of the object.

## Light
- Evenly lit ceilings and flat ambient fill. Light comes from the fixtures in the spec, at their
  lumens and colour temperature, with falloff.
- Fill lights that do not exist in the room.
- Re-exposing per shot. Set exposure once per scene.
- Judging colour under a look (`found_footage`, grain, vignette). Judge neutral first.

## Numbers and units
- A dimension typed into a script. It comes from `spec.json`.
- A size check that measures the wrong target (a child object, a hidden helper) or compares with a
  number the builder derived. Compare with the spec value.
- Three different unit conversions in three files. One project constant.
- Counting tiles or measuring from pixels in a critique. Measure in Blender.

## Process
- Regenerating a whole script or recipe to fix one thing. Edit it.
- "Fixing" an error by deleting or commenting out the line that raised it.
- Fixing only some items of a review and calling the round done. The verifier checks each one.
- A critic that saw the builder's scripts, recipe or reasoning. It sees images and the stated intent.
- Praise-only reviews. Every axis below the top score names one fault, in a picture sense.
- Treating a `RESULT` line, a render that finished, or a script that ran as a visual check.
- Hand-built Blender work that no script captures; a `.blend` as the source of truth.
- Hard-coded enum identifiers, shader nodes looked up by name (names are localised), colours set on
  `material.diffuse_color` instead of node inputs, imported models trusted at their arrival scale.
- Mixing a keyed look and a neutral look in one comparison.
- A third-party file with no provenance row; another commercial game's frames used as a reference
  for an asset, committed, or sent to image-to-3D.
- Uploading or publishing without the owner's yes for this batch.

## Engine
- Normal maps in DirectX convention for an OpenGL engine (check the profile).
- Assuming a texture size ceiling. Confirm it in the engine and write it to the profile.
- Judging only the Cycles look. The engine capture decides.
