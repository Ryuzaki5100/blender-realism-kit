# Workflow: one element, end to end

The kit makes one **element** at a time (a carpet, a ceiling tile, a door, a fixture, a junction).
The loop below is the same for all of them. The prompts for each stage are in `../prompts/`; the
state files are described by `../schemas/`; the agent skill that drives it is
`~/dotfiles/skills/blender-realism/`.

## The loop

```
 1 study refs -> 2 spec + hidden rubric -> 3 geometry -> 4 material (recipe -> builder)
      |                                                          |
      |            5 lighting -> 6 render set                    v
      |                              |                      (machine checks first)
      |                              v
      |          7 blind critic (A, B, pairwise, rubric) <- builder never scores itself
      |                              |  numbered fix list, at most 3 changes
      |                              v
      |          8 fix (edit, do not regenerate) -> verifier marks each item
      |                              |  repeat 7-8, at most 3 rounds
      |                              v
      |          9 bake -> 10 export -> 11 engine check (Round C, owner's yes for uploads)
      v
  every number traces to spec.json; every third-party file to provenance.json
```

Gate at each stage: machine checks first (a kit function or CLI; `../prompts/00-conventions.md` lists
the gate table), then vision checks. State lives in files under
`~/blender-realism-kit/projects/<project-name>/elements/<element-id>/` (committed; bulky intermediates in its git-ignored `work/`); git is the checkpoint log. Builder, critic and verifier are
separate agents with separate context.

## Who does what

| Agent | Stages | Sees | Never |
|---|---|---|---|
| Orchestrator (the session) | plans, spawns, enforces gates, talks to the owner | everything | writes the art code or scores renders |
| Builder | 1-6, applies fixes in 8, 9-11 | spec, scripts, recipe, checks | scores its own renders |
| Critic | 7 (and Round C of 11) | images and the stated intent; spec only in Round B | sees scripts or the recipe |
| Verifier | 8 | one before/after image pair per fix item | sees the critic's reasoning |

Use the cheapest model that can do the job for scouting and mechanical edits, a strong model for the
builder and the critic. The critic must not be the same conversation as the builder.

## Worked walk-through: a commercial loop-pile carpet

Project: `realism.project.json` with `metresPerUnit` 0.225 (a game stud). Element `carpet_tile`,
state in `projects/<project-name>/elements/carpet_tile/` (`{dir}`; intermediates in `{dir}/work/`). Example files for every JSON are in `../schemas/examples/`.

| Stage | Who | Files created or changed | What happens |
|---|---|---|---|
| 1 | builder | `work/refs/ref_01..` (not committed), `provenance.json`, `observations.md` | Collect 5 to 8 photographs of real loop-pile commercial carpet (whole room, close-up of loops, a seam or threshold, a worn path, a leak stain) from CC0 or attributed sources, one row each. Observations say loops are individually visible at 0.7 m, rows run in one direction, wear follows the walking line. Gaps: pile height, gauge. |
| 2 | builder, then challenger, then rubric author | `spec.json`, `rubric.hidden.json` | Pile height 4.4-4.7 mm and gauge 1/10 in come from carpet specifications (`summary`), lamp 4100 K / 2850 lm from the datasheet, albedo and roughness `assumed` until measured. A challenger agent flags unsourced fields. A separate agent writes 12 binary checks ("loops visible at 0.7 m"), kept away from the builder. |
| 3 | builder | `build_carpet_tile.py`, geometry quick looks | A 3.66 m wide roll as a thin slab (thickness from spec), a threshold bar where it meets a second floor, a skirting strip at the wall. `measure.compare` agrees with the spec; `geometry.tri_budget` passes. |
| 4 | builder, recipe critic | `recipe.md` (front matter = `recipe.schema`), builder entry (here the kit's `carpet_loop` is the base) | Layers: base colour, dye mottle, pile loops, fibre matt roughness, wear (traffic band, leak stain). A different agent critiques the recipe once; the builder compiles; `rk sample carpet` renders the three-distance sample. |
| 5 | builder | `lighting.json` | Troffer lamps at 4100 K, 2850 lm each, positions from the grid pitch; exposure set once. |
| 6 | builder | `work/renders/*.png`, `render-index.json`, `sample-manifest.json` | Flat sample at 6.75, 2.25, 0.675 m; corner sample; eight views of the threshold detail. |
| 7 | critic (fresh) | `review-1.json` | Round A (blind): "level-loop nylon carpet, olive-beige, tile or broadloom, about 5 mm pile". Round B scores seven axes with evidence: wear has no cause (0), loops too regular (1). Hidden rubric: 9 of 12 pass. Items R1-01..R1-02. |
| 8 | builder, then verifier | `progress.md`, edited recipe, `work/renders/r1-*.png`, `verify-1.json`, `approved/` when a review passes | Builder changes the leak stain and traffic band parameters (two of three allowed changes). Verifier marks R1-01 applied, R1-02 not applied. Round 2 redoes R1-02 only. |
| 9 | builder | `work/bake/...` then shipped to the project's `paths.textures`; `bake.json` (hashes), 2x2 preview | 1024 px tile, seam error under the threshold, roughness inside the spec range, OpenGL normals. |
| 10 | builder | FBX to the project's `paths.exports`; `export.json` (hash) | Threshold and skirting meshes exported with the engine profile scale; round trip equals spec. The tiling carpet is not a mesh. |
| 11 | builder, critic | `work/engine/*.png`, `engine.json`, `review-3.json` (Round C) | With the owner's yes, bind a `MaterialVariant` for the carpet, `SurfaceAppearance` for the threshold; capture the same shots; Round C rescoring; lessons line written back. |

Each passing gate is a commit. A review that fails three rounds stops the loop and goes to the owner.

## Adapting the kit to a project

A project adapter is small and lives in the project repository, not here.

1. **`realism.project.json`** at the project root: `name`, `metresPerUnit`, `unitName`, `engine`,
   `paths` (see `../examples/realism.project.json`). This is the only place the unit is defined.
2. **An engine profile**: JSON next to `realism_kit/export/engines/roblox.json` (or a path passed as
   `engine=`). Fields: FBX axes and scale, pivot, texture naming, normal convention, bake size,
   maximum texture size and triangle limit, the maps the engine reads. Mark each value `verified`,
   `stated` or `unverified` under `provenance`; confirm unverified ones in the engine at stage 11 and
   write them back. Add a prose "engine profile" block for stage 11 (see `../prompts/11-engine-check.md`
   for Roblox).
3. **A thin script layer** that maps the project's own names (material ids, asset ids, texture
   naming) onto `materials.build`, `bake.bake(... naming=...)` and the export.
4. **Project axes and do-nots**: copy `../prompts/do-not.md` entries that are project-specific into
   the project's own file and pass both as `{do_not}`; add extra critique axes (for example an
   "intent" quality table) to the project's critic prompt.
5. **State folder**: `projects/<name>/` in this kit repository, where `<name>` equals the `name` in the
   project's `realism.project.json` (see `../projects/README.md`). Specs, recipes, scripts, reviews,
   provenance, manifests and small approved renders are committed; shipping maps and FBX go to the
   project's own `paths.textures` / `paths.exports`, with their hashes recorded here.

## Adding a material builder (so it is reusable)

1. Write the recipe first (stage 4): layers, node types, parameter ranges, what real mechanism each
   layer models.
2. Add the builder to `realism_kit/materials/` following `surface.py` (tileable, UV-driven,
   1 UV unit = `tile_size_m`) or `prop.py` (object space). Register it in `_schemas.py` with: `doc`,
   `params` (type, default, min, max, doc), `palette` (sRGB hex), `tile_m` for surfaces. Variation is
   seeded. Look nodes up by type. Surface builders must tile exactly (periodic noise).
3. Add an alias in `materials/__init__.py` if the short name is unambiguous.
4. Add the builder to `tests/test_materials.py` (builds, describes, compiles in Cycles, and for
   surfaces a seam error below the threshold). The test count never goes down.
5. Run `bin/rk describe <name>`, `bin/rk sample <name>` and read the images, then `bin/rk test`.
6. Run stage 7 on its sample with a critic and keep the accepted parameter set as a documented
   preset in the builder's doc string.
7. Note it in `CHANGELOG.md` and bump `__version__` (0.x may change the API).

## Adding an element type

An element type (a ceiling tile, a door, a light fixture) is mostly data:

1. A **spec template**: copy a filled `spec.json` as `schemas/examples/<type>.spec.json` and note
   which fields are required for this type (a fixture needs `light`; a surface needs a module pitch).
2. A **recipe or build script pattern**: for a surface, a recipe to a builder; for a prop, a script
   using `geometry.Parts` and the object builders, with junction parts listed.
3. **Rubric seeds**: the binary checks that apply to the type, for stage 2.
4. **Do-not entries** the type taught (append to `prompts/do-not.md` with the review id).
5. **A worked example** in the project that first used it, linked from this file.

Nothing in the core changes: the loop, prompts and schemas are the same for every element.

## Checks

Since 0.2.0 the gates run as `rk validate`, `rk check mesh|maps|lights|images|provenance|roundtrip|literals|schemas|all`, `rk compile-recipe` and `rk views` (each has `--help`). Known limits: the normal-convention check needs a height map, and colour vs non-colour maps are judged by content. See the gate table in `../prompts/00-conventions.md`.
