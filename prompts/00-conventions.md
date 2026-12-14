# 00 Conventions (read before any stage)

The prompts in this folder drive one **element** (a material, a surface, a prop, a fixture, a
junction) from reference photos to a checked engine asset. Eleven stages, one file each. This page
is the contract all of them share. The templates are written in our own words. Where a published
method inspired a pattern, the stage file says so; none of their text or code is copied (several are
unlicensed or non-commercial, see `docs/licences.md`).

## Where state lives

All state is in files, never in a conversation, and it lives **in the kit repository** so a result
can be reproduced. Core code (`realism_kit/`) stays project-agnostic; everything specific to a game
sits under `projects/<project-name>/` (see `projects/README.md`). The kit finds the folder by the
`name` in the project's `realism.project.json`. Two placeholders are used in every prompt:

- `{dir}` = `~/blender-realism-kit/projects/<project-name>/elements/<element-id>/` (committed)
- `{work}` = `{dir}/work/` (git-ignored: intermediate renders, bakes, scratch, reference images)

```
{dir}/                      COMMITTED
  spec.json                 stage 2 (schemas/spec.schema.json)
  rubric.hidden.json        stage 2 (committed for reproducibility; never shown to the builder)
  provenance.json           every third-party input
  observations.md           stage 1
  build_{element}.py        stage 3 (the geometry script is the asset; .blend is output)
  recipe.md                 stage 4 (front matter = schemas/recipe.schema.json)
  lighting.json             stage 5
  render-index.json         stage 6
  sample-manifest.json      the `rk sample` manifest (kit version and commit inside)
  review-N.json             stage 7 (schemas/review.schema.json)
  verify-N.json             stage 8 (schemas/verify.schema.json)
  bake.json export.json engine.json     stages 9-11 records (hashes of what shipped)
  checks.json               every machine check, pass/fail, with the command that made it
  progress.md               one dated line per decision, round and gate
  approved/                 approved final renders, PNG, at most 1024 px on the long edge
{work}/                     GIT-IGNORED
  refs/ renders/ bake/ export/ engine/ scratch/
```

Shipping files do not stay in the kit: baked maps go to the game project's own `paths.textures`
and FBX to its `paths.exports`; the kit records their sha256 in `bake.json` / `export.json`.
Reference photos with unclear licences stay in `{work}/refs/` and are never committed
(`docs/licences.md`); only their `provenance.json` rows are.

Commit after every gate that passes. A change that exists only in an open Blender session does not
exist.

## Roles, with separate context

| Role | Does | Must not |
|---|---|---|
| **builder** | Runs stages 1-6, 8 (applies fixes), 9-11. Owns the scripts and recipe. | Score its own render. |
| **critic** | Stage 7. A fresh agent, never a fork: it did not build the thing and gets images and words only (no scripts, no recipe, no spec until Round B). | Measure from pixels, count tiles, suggest code. |
| **verifier** | Stage 8 check. A third fresh agent: compares before/after for each fix item. | See the critic's reasoning, only its numbered items. |

The orchestrator (the session you are in) spawns them and passes file paths, not summaries. A
critic that scores everything top marks has not looked: ask for the weakest image and why.

## Rules that hold in every stage

0. **Quality over quantity, always** (owner, 2026-12-14). Never trade realism for throughput: one
   element made incredibly realistic beats several made adequately. Give renders, bakes, geometry
   and critique rounds the time they need (enough samples to be noise-free at full shot resolution,
   enough segments that curves read smooth at 1 m). Draft renders frame shots only; they are never
   presented or critiqued as the result. When time and quality conflict, take the time and say so.

1. **Every number traces to `spec.json`.** If a value is not there, the builder asks stage 2 to add
   it (with a source or `assumed`); it does not invent one in a script. A dimension check compares
   against the spec value, never against a number the builder derived.
2. **One unit.** `realism.project.json` says metres per unit; code uses `units.m()`. Never type a
   conversion factor. Real sizes are always metres, taken from the level's typology or bible. The
   unit scale is the project default unless the level overrides it (`levels` in the project file,
   `--level <id>`, or `level` in `spec.json`); never hardcode a level's scale.
3. **Images** shown to any model are labelled `Image k: <shot id>, <render|reference|engine capture>,
   <provenance id>` and have a long edge of at most 2576 px (1568 on a standard-vision tier). No
   image below 200 px wide. Check with `rk check images --dir {dir}`.
4. **At most 3 changes per round, at most 3 rounds per stage.** After round 3 without a pass, stop,
   write `progress.md`, and hand the reviews to the owner.
5. **Edit, do not regenerate.** Modify the existing script or recipe. Never silence an error by
   deleting the failing line: read the traceback, search the Blender API docs, fix the cause.
6. **Machine checks first, vision second.** A stage cannot pass on a picture while a number fails.
7. **Look at your own output.** A `RESULT` line is not a look. Open the images.
8. **Provenance before use.** No third-party file enters `{work}/refs/` or a bake without a
   `provenance.json` row. Commercial games' media is reference only, never committed, never given
   to image-to-3D (`docs/licences.md`).
9. **No uploads, publishes or paid generation without the owner's explicit yes** for that batch.
10. **Writes go headless.** Under an MCP bridge into a live Blender, do bakes, renders, FBX and
    saves with `bin/rk` or `blender -b` (the kit refuses them in a GUI session).
11. **The do-not list** (`prompts/do-not.md`) is pasted into every builder and critic prompt as
    `{do_not}`. When a critic finds a new kind of fault, append it there in the same commit.

## Gate function table

Machine checks name a kit function or CLI. Status as of kit 0.2.0.

| Check | Runs with | Status |
|---|---|---|
| Schema validity | `rk validate <file> [--schema NAME]` (all state files: `rk check schemas --dir {dir}`) | exists |
| Size vs spec | `realism_kit.measure.compare(objs, expected_m)` | exists |
| Triangle / n-gon counts, bounds | `geometry.report`, `geometry.tri_budget`, `geometry.ngon_count` | exists |
| Size, manifold, normals outward, applied scale, floating parts, naming, triangle limits | `rk check mesh --dir {dir}` | exists |
| Material builds and compiles | `materials.build(...)`, `rk describe <builder>` | exists |
| Recipe compiles to a registered builder | `rk compile-recipe {dir}` (verifies a known builder; else scaffolds `projects/<name>/materials/<builder>.py`) | exists |
| Element sample (flat + corner, 3 distances, manifest) | `rk sample` / `sample.sample` | exists |
| Eight-view render set, index with settings hash | `rk views --dir {dir} --target object` (material: `--target material`) | exists |
| Albedo, roughness, normal, size, tiling vs spec and profile | `rk check maps --dir {dir}` | exists |
| Tile seam error | `bake.seam_error(path)`, `bake.tile_preview` | exists |
| Light colour / lumens vs spec | `rk check lights --dir {dir}` (`render.kelvin_to_rgb`, `photometry`) | exists |
| Bake | `rk bake`, `bake.bake`, `bake.bake_object` | exists |
| FBX export with unit scale | `export.export_fbx` | exists |
| Export round trip | `rk check roundtrip --dir {dir} [--fbx F]` | exists |
| Image size, labels, not black / blown | `rk check images --dir {dir}` | exists |
| Provenance complete, licences allowed, no refs/ committed | `rk check provenance --dir {dir}` | exists |
| No dimension / albedo / light literal in build scripts | `rk check literals --dir {dir}` | exists |
| Check runner writing `checks.json` | `rk check all --dir {dir}` | exists |

Until a check is built, the builder does it by hand in a throw-away script under
`{work}/scratch/`, records the result in `checks.json` with `"method": "manual"`, and files the
missing check in the kit's `CHANGELOG.md` "to build" list.

## Reading a stage file

Each file has: Purpose, Inputs, Prompt(s), Outputs, Gate (machine, then vision), On failure.
Placeholders in `{braces}` are filled by the orchestrator (`{{` and `}}` are literal braces). `{do_not}` is `prompts/do-not.md`.
