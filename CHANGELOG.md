# Changelog

## Unreleased

- `space` round 4: crisp scuff clusters (5-30 mm streaks, tapered, no rectangular alpha edge) at corners, jambs, column arrises
  and newel sides; comb lanes 1.0 m wide; wavy tide line; wear tints from the graded carpet; finish `grade` and `specular`;
  treads take one finish over the whole cleat profile, 40 mm yellow demarcation on every tread; `glass_edge` 12 mm edge face on
  guards and on the free boundary of imported glass sheets.
- `compare`: with `--repeats N` the gate tolerance is `max(configured 0.10, 2 x measured combined noise)`, stated in the output
  and in `gate.toleranceNote`.

- `space` round 3: `space.wear` (decals with a named cause: comb lanes, soil blotches, damp, scuffs, guard-base grit; hue guard);
  clad truss under every model escalator; thin-glass finish; ceiling edge trim skipped where a void removes the ceiling.
- `compare`: a previous round made with a different advisory set is recomputed with the current set (warning, both numbers kept);
  `--repeats N` estimates metric noise from jittered crops and warns when the gate tolerance is under twice the noise.

- `space` round 2: cleated escalator steps (`connectors._steps`, also over an imported truss that has none); auto-guard on every
  free floor-cut edge (`plan.cut_edge_config`, validate error when off); `close` shot kind and `plan.model_seams` for seam
  crops; `render-index.json` carries `focusDistanceM` and `metresPerPixelAtFocus` per shot.
- `compare`: `--cand-index render-index.json [--shot ID]` takes the candidate's metres per pixel from the render index;
  `--advisory METRIC` tags a metric advisory (shown, left out of the combined distance and the gate).

- `space` (new): whole architectural spaces. `rk space describe | validate | shots | build | render`. `realism_kit/space/`:
  `plan` (JSON plan, validation incl. the owner's escalator group rules: different ranges, same-direction units differ at
  both ends, outer rails at least 2.8 m apart, no span cap; stair forms straight / spiral / helical), `build` (slabs with soffit
  and fascia, wells with glass / solid / railing parapets, walls with openings and skirting, columns, suspended ceilings with
  troffer cut-outs and recessed fixtures), `connectors` (parametric escalator and stairs, FBX models), `finishes` (maps /
  registry / plain / glass / emissive, macro overlay from world position), `shots` (level cameras with lens shift), `lighting`
  (troffer array, lens radiance P / pi A, grey-card exposure, `lighting.json`). Tests: `tests/test_space.py`.
  To build: a connector FBX stretch (repeat the incline middle of an imported unit), curved newels, comb teeth, truss internals.
- `compare` (new): `rk compare` measures a candidate crop against reference crops at matched metres per pixel and
  exposure (numpy only, no models): Lab mean and spread, radial power-spectrum slope and band energy, LBP and
  gradient-orientation histograms, autocorrelation repetition, edge-sharpness percentiles, flatness after 4x / 8x
  downsample. JSON (`compare.schema.json`, `rk validate --schema compare`) plus a text summary; `--previous` reports
  per-metric movement and a gate (combined distance fell, no metric rose beyond 0.10). Learned metrics (DINO, CLIP,
  LPIPS, DISTS) are a slot that reports "not available" until a model is approved. Prompts: new `04a-source.md`
  (sourced base, procedural variation), `07-critique.md` (metrics gate before the critic), `11-engine-check.md`
  (in-engine look-target bay, 1024 px cap, owner's blind A/B).
- Tests: 119 (was 107).

- `printed` (new): tileable wallpaper (`pattern` chevron | dots; roll seam on the tile edge with gap, lift, shadow and
  paste band; per-roll tone and drop match; ink misregistration and density noise; emboss and paper grain) and
  `ceiling_tile` (fissured mineral-fibre tile with half a T-bar on each edge, contact shadow, measured fissure
  coverage, pinholes, optional louvred vent) generated directly as maps, then coloured from a palette.
  `rk printed build|colorize|tile|preview|describe`; `printed_preview` renders the wall at 1 and 3 m and the ceiling
  30 and 45 degrees up with the light power calibrated to a stated grey.
- `rk check maps --seam-axes y`: gate only the top/bottom wrap and report the left/right wrap as a warning, for a
  surface with a DESIGNED seam on the tile edge (a wallpaper roll edge).
- Tests: 107 (was 99).

- `macro` (new): tileable large-scale overlay maps. `rk macro build|preview|describe`; layers blotch
  (multi-octave, 2-sigma amplitude), crush (anisotropic two-tone pile-lay patches) and seams (off by
  default); outputs a mean-0.5 grey multiplier, an RGBA decal form for Roblox `Texture` with hue-keeping
  lightening and seeded alpha dither, per-layer greys and a manifest with statistics, wrap-seam ratio and
  usage. `macro.preview` renders the tile with and without the overlay at eye height.
- Tests: 99 (was 93).

## 0.3.0

- `microsurface` (new): a modelled, tileable micro-geometry patch baked to maps, with COLOUR as a separate
  fast step. `microsurface.build(recipe, out, res, samples)` generates a W x W metre patch (loop pile:
  wavy jittered rows of loops with random height, lean, bow, rotation and overlap; 2 to 3 twisted plies
  swept to tubes; fibre fuzz; a backing plane; border loops copied across the edge so it tiles) and renders it
  top-down (orthographic Cycles, emission passes) to `height` (16 bit), `normal` (tangent, OpenGL),
  `ao`, `cavity`, `rough`, `metal`, `mask` (ply random / crest / per-loop random) and `lum`
  (luminance-only albedo), plus `manifest.json` (recipe, resolved spec values, seed, texel size, kit commit,
  map hashes). `microsurface.colorize(dir, palette)` writes `<stem>_color.png` from the mask, AO and lum maps
  in seconds with numpy only and never touches a structure map. Recipe numbers may be `{"$spec": pointer}`
  into an element spec. New kinds register in `microsurface.KINDS` (only `loop_pile` ships).
- `rk microsurface build|colorize|preview|describe`.
- `pngio` (new): deterministic, dependency-free 8/16-bit PNG reader/writer for map data.
- `sample.preview()` and `rk sample --preview` / `rk views --target material --preview [--maps DIR]`: the
  material preview set added next to the flat/corner sample: a flat swatch and a sphere under a raking key
  with soft fill, and a large floor tiled 1:1 seen from game eye height (project key `eyeHeightUnits`,
  default 5.5 units) looking at the floor 1, 3 and 10 m ahead. Rig values are documented in `sample.py`
  and written to `preview.json`.
- Tests: 90 (was 80).

## 0.2.1

- Per-level unit scale. `realism.project.json` `metresPerUnit` stays the project default; the optional
  `levels` overrides it per level, as a map `{"<id>": {"metresPerUnit": n | reference}}` or a pattern
  reference `{"file": ".../{level}/level.json", "key": "...", "fallback": "default"}`. A level with no
  entry, or a missing level file or key, uses the default; a bad value is an error.
- `units.load_project(level=)`, `units.m(x, level=)`, `to_metres`, `metres_per_unit(level=)`,
  `set_level`, `hint_level`; environment `REALISM_LEVEL`; CLI `--level <id>` on sample, bake, views, check.
- `spec.schema.json`: optional `level`, used when no `--level` is given.

## 0.2.0 (unreleased)

Gate tools of the stage files, all with `--help`, all printing a `RESULT` line and exiting non-zero on failure.

- `rk validate FILE [--schema NAME]`: pure-Python JSON Schema 2020-12 subset (no Blender, no vendored
  code); schema inferred from the file name; negative tests on every schema.
- `rk check <mesh|maps|lights|images|provenance|roundtrip|literals|schemas|all> --dir DIR`: writes
  `checks.json` (schema `realism_kit/checks.schema.json`; manual rows kept). Provenance also fails any
  copy of a reference-only input anywhere in the kit tree, ignored or not.
- `rk compile-recipe DIR`: validates a recipe, verifies a known builder's parameter ranges, or scaffolds
  `projects/<name>/materials/<builder>.py` (registered; layer node code still written by the agent).
  `materials.register` / `load_project_builders` add project builders to `builders` / `describe` / `build`.
- `rk views --dir DIR --target object|material`: eight standard views (or the element sample) and
  `work/renders/index.json` with a settings hash.
- `sample`: the corner sample's wall is a neutral grey neighbour (or `--wall BUILDER`), never the sampled
  material; the camera aims at the floor-wall junction (`junction_uv` in the manifest).
- `photometry`: the lumens to Blender watts convention (683 lm/W, uncalibrated).
- To build: none of the stage-file checks; `sheen` in `spec.schema.json` is outside the kit-tools paths.

## 0.1.1 (unreleased)

- `units`: `metresPerUnit` may be a reference `{"file", "key"}` (path relative to the project file,
  dotted keys) to a number in another JSON file; validated with clear errors. Plain numbers work
  as before.

## 0.1.0 (unreleased)

First version, extracted from a game project's Blender code and generalised.

- `units`: one unit scale from `realism.project.json`; `m()` / `to_metres()`; validation.
- `geometry`: bmesh helpers, `Parts` builder, world-scaled UVs (from `kit.py` and `props.py`).
- `materials`: registry (`build`, `describe`, `builders`) with 9 surface and 11 object builders;
  tile sizes in metres; parameter schemas with defaults and ranges (from `matlib.py`, `propmats.py`).
- `bake`: material and object bakes, optional AO and emission, configurable naming (from
  `bake.py`, `prop_bake.py`).
- `render`: Cycles setup, cameras, lights from a colour temperature, haze, exposure; `looks/` holds
  the optional `found_footage` grade.
- `sample` (new): element sample with manifest.
- `measure` (new): size in metres and units, compared with a real-world size.
- `export`: FBX export with scale from units; `engines/roblox.json` profile as data.
- `contract`: RESULT line, write guards for MCP sessions.
- `bin/rk`: `sample`, `bake`, `describe`, `test`.
