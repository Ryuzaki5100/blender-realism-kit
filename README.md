# blender-realism-kit

A small, project-agnostic toolkit for building and judging realistic materials and props in Blender
(headless or under an MCP bridge). It was extracted from a game project's Blender code; the core
knows nothing about any game or engine. Everything is sized in **metres**; one project file says
how many metres a modelling unit is.

Version 0.2.0 (see `CHANGELOG.md`). No licence file yet: the owner decides.

## What is in it

| Module | What it does |
|---|---|
| `realism_kit.units` | The one unit scale: `m(metres) -> units`, `to_metres(units)`, project file loading and validation. |
| `realism_kit.geometry` | bmesh helpers: boxes, world-scaled UVs, `Parts` (boxes, lathes, lofts, tubes, slabs, text), bevels, edge-wear attribute, `ground`, `seat_on_back`, tri / n-gon counts, bounds. |
| `realism_kit.materials` | Registry of procedural PBR builders: 9 tileable surfaces (wallpaper, carpet, ceiling tile, drywall, concrete, ceramic, brushed metal, wet concrete, wood planks) and 11 object-space prop kinds. `build`, `describe`, `builders`. |
| `realism_kit.bake` | Bake a material or an object to colour / normal / roughness / metalness (+ AO, emission) PNGs; configurable naming; seam error; tile preview; atlas save/load. |
| `realism_kit.render` | Cycles setup (AgX where available), cameras, area lights from a colour temperature, haze, exposure, stills. |
| `realism_kit.looks` | Optional named looks, e.g. `found_footage`. Nothing in the core applies one. |
| `realism_kit.sample` | The **element sample**: a neutral review scene (flat square, floor-wall corner) rendered from three distances, plus a JSON manifest. This is what a critic judges. |
| `realism_kit.measure` | Bounding box in metres and units; compare with a declared real-world size. |
| `realism_kit.export` | FBX export with scale from units; engine profiles as JSON data (`export/engines/roblox.json`). |
| `realism_kit.validate`, `checks`, `checks_scene`, `recipe`, `views`, `photometry` | The gate tools behind `rk validate`, `rk check`, `rk compile-recipe`, `rk views`; see Command line. |
| `realism_kit.contract` | The `RESULT <id> {json}` line, write guards for MCP sessions, `run()` wrapper. |

## Install

There is nothing to install. The kit uses only `bpy`, `bmesh`, `mathutils` and numpy (all shipped
with Blender). Put the repository on `sys.path` from any Blender script:

```python
import sys
sys.path.insert(0, "/path/to/blender-realism-kit")
from realism_kit import units, geometry, materials, bake, sample
```

Run headless with `blender -b --factory-startup --python script.py -- args`. Under an MCP bridge into
a live Blender, run the same code through the bridge's `execute_blender_code`: writes (bakes,
renders, FBX, `.blend`) are skipped or refused there because they misbehave in a GUI session (see
`realism_kit.contract`); do them headless.

## The project file

Every project declares its unit scale once, in `realism.project.json` (see
`examples/realism.project.json`):

```json
{
  "name": "example-roblox-game",
  "metresPerUnit": 0.225,
  "unitName": "stud",
  "engine": "roblox",
  "paths": {"textures": "build/art/textures", "exports": "build/exports"}
}
```

All five keys are required; `metresPerUnit` must be a positive number, or a reference to a number
kept in another JSON file, so a game keeps its unit in its own config and nowhere else:

```json
"metresPerUnit": {"file": "config/scale.json", "key": "metresPerStud"}
```

`file` is relative to the project file, `key` may be dotted (`"scale.metresPerStud"`). A missing
file or key, or a value that is not a positive number, is an error naming the file and key. The
value is read when the project loads; call `units.reset()` to pick up an edit in a running process. The file is found from
`$REALISM_PROJECT` (a path), else by walking up from the current working directory. Errors name the
missing key. Tests and tools can also call `units.use_project({...})`.

### Per-level scale

`metresPerUnit` is the project default. Levels with a different architecture can override it with
the optional `levels` key, either an explicit map or a pattern reference into the game's level configs:

```json
"levels": {"level-1": {"metresPerUnit": 0.3}}
"levels": {"file": "config/levels/{level}/level.json", "key": "scale.metresPerStud", "fallback": "default"}
```

Select the level with `rk ... --level <id>`, `REALISM_LEVEL=<id>`, `units.load_project(level=...)`,
`units.m(x, level=...)`, or the element spec's optional `level`. A level with no entry, a missing level
file or a missing key uses the project default (`fallback` can only be `"default"`); a value that is
present but not a positive number is an error. Real sizes stay in metres; only the unit changes.

Changing `metresPerUnit` in that one file rescales everything built through the kit: geometry sized
with `units.m()`, material tile sizes, bump heights, light power, camera distances, FBX scale. A
sample rendered at 0.225 and at 0.305 m per unit is the same picture (the tests check this).

## Command line

`bin/rk` wraps headless Blender. It finds Blender through `$BLENDER` or the macOS default
(`/Applications/Blender.app/Contents/MacOS/Blender`).

```sh
bin/rk describe                       # every builder
bin/rk describe carpet                # params with defaults and ranges, palette, wear
bin/rk sample carpet --param pile=1.2 --wear stain=0.2 --out out/carpet
bin/rk bake carpet --size 1024 --out out/carpet
bin/rk test                           # the headless test suite
bin/rk validate spec.json             # JSON Schema check, no Blender (schema inferred; --schema NAME)
bin/rk check all --dir projects/<name>/elements/<id>   # machine gates, writes checks.json
bin/rk check mesh|maps|lights|images|provenance|roundtrip|literals|schemas --dir DIR
bin/rk compile-recipe projects/<name>/elements/<id>    # verify, or scaffold a registered builder
bin/rk views --dir DIR --target object [--count 8]     # 8 standard views + work/renders/index.json
bin/rk sample carpet --wall concrete --out out/s       # corner wall is a neighbour (default neutral grey)
```

Gate thresholds (all parameters; defaults in `realism_kit/checks.py` and `checks_scene.py`): size
tolerance 2 percent of the spec value; seam ratio at most 2.0 (offset test; real kit bakes measure
0.4 to 1.8) or seam at most 0.004; albedo mean inside the spec range +-0.03 (linear); roughness and
metalness mean +-0.05; flat normal mean within 0.04 of 0.5 and blue at least 0.85; light Kelvin 1
percent, lumens 5 percent, colour 0.02 per channel; images 200 to 2576 px, mean luma 0.03 to 0.92,
at most 25 percent clipped; approved renders at most 1024 px. `warn` (for example an engine limit that
is still null) does not fail a gate. Lumens become Blender watts at 683 lm/W (`realism_kit.photometry`,
a convention, not calibrated). The normal-map convention can only be read against a height map
(`--height`); without one it is a warning. A PNG does not record Blender's colour space, so colour
versus non-colour is judged by content.

Every command prints one `RESULT rk_<command> {json}` line and exits non-zero on failure.
`sample` writes `<name>_flat_<d>m.png` and `<name>_corner_<d>m.png` (distances 6.75, 2.25, 0.675 m,
i.e. 30 / 10 / 3 units at 0.225) and `manifest.json` (material, params, distances, light, render
settings, files, kit version, kit git commit).

## From a script

```python
from realism_kit import units, materials, bake, sample, measure, export

mat = materials.build("carpet_loop", "carpet", {"pile": 1.2}, palette=["#A39A74", "#85795A"],
                      wear={"stain": 0.2}, tile_size_m=1.35)     # tile size in METRES
paths = bake.bake(mat, "out", "carpet", size=1024)               # carpet_color.png, _normal, _rough, _metal
manifest = sample.sample("carpet_loop", "out/sample")            # what a critic judges
print(materials.describe("carpet_loop"))                         # params, defaults, ranges
```

Normal maps are tangent space, OpenGL (+Y). Surface builders tile exactly (periodic noise).

## Adding a project adapter

A project adapter is three small things, all data or a few lines:

1. A `realism.project.json` with the project's unit. Example, a Roblox game at 0.225 m per stud:
   `examples/realism.project.json` (`"metresPerUnit": 0.225`, `"unitName": "stud"`).
2. An engine profile, if the engine is not bundled: a JSON like `realism_kit/export/engines/roblox.json`
   (FBX axes and scale mode, texture naming, normal convention, limits; mark what you have not
   verified under `provenance`). Pass `engine="path/to/profile.json"`.
3. Thin project scripts that call the kit with the project's own names, e.g. mapping a game's
   material records to `materials.build(...)` calls and its asset ids to `bake` output names via
   `naming={"template": ..., "suffixes": {...}}`.

The adapter lives in the project, not in this repository.

## Versioning

`realism_kit/__init__.py` holds `__version__` (semantic versioning; 0.x may change the API).
`realism_kit.kit_info()` returns the version and the git commit of the kit checkout; samples record
both in their manifest so a render can be traced to the kit that made it. Changes go in
`CHANGELOG.md`.

## Tests

`bin/rk test` runs `tests/test_*.py` headless: units round-trip and rescale, every builder builds
and compiles in Cycles, a carpet sample renders PNGs and a manifest, a bake writes the maps, measure,
FBX scale round trip, the RESULT contract. It takes a few seconds.

## Layout

```
realism_kit/   the package (units, geometry, materials/, bake, render, looks/, sample, measure, export/, contract, cli)
bin/rk         CLI wrapper
tests/         headless tests (run.py is the runner)
examples/      realism.project.json
prompts/       prompt library (written later; placeholder)
skill/         agent skill (written later; placeholder)
```
