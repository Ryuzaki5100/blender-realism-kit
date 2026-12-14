# 10 Export

**Purpose.** Write the engine file for the object at the right scale, with its map set listed, and
prove by re-import that the size is still the spec's.

Inspiration: Infinigen's export notes (apply modifiers, mind units); the game project's measured
fact that an FBX read as centimetres arrives 100 times too large.

## Inputs
Final object(s), `bake.json`, engine profile, `spec.json`, `provenance.json`.

## Prompt (builder)

```
Export "{element}" with export.export_fbx(path, objs, engine="{engine}"): scale comes from the
project unit and the engine profile, not from a hand-typed factor. Apply transforms and modifiers,
triangulate if the profile says so, pivot as the profile says (floor centre by default), name
objects and files by the project convention. One mesh per module. Write {dir}/export.json:
files with hashes, per mesh the triangle count and the map set, scale mode, profile version,
kit version and commit, and every provenance id used by a texture or mesh.
```

## Outputs
Working files in `{work}/export/`; the FBX that ships goes to the project's `paths.exports`, its hash into `{dir}/export.json`.

## Gate

Machine:
- Re-import round trip (`rk check roundtrip <fbx> spec.json`, to build): dimensions in metres equal
  the spec within the tolerance; pivot and axes match the profile.
- Triangle count at most the profile's limit (`geometry.tri_budget`; if the limit is null, record
  "unconfirmed" and carry it to stage 11).
- Every mesh has its map set; every third-party input used appears in `provenance.json` with an
  allowed use that covers shipping.
- No file outside `paths.exports`.

Vision: the re-imported mesh beside the Blender original, same camera: same silhouette, same facing.

## On failure
Off by 100x or 0.01x: check the profile's scale mode against the importer's unit assumption. Mirrored
or rotated: check axes in the profile and fix the profile, not the mesh.
