# blender-realism-kit

A small, project-agnostic toolkit for building and judging realistic materials and props in Blender
(headless or under an MCP bridge). It was extracted from a game project's Blender code; the core
knows nothing about any game or engine. Everything is sized in **metres**; one project file says
how many metres a modelling unit is.

Version 0.3.0 (see `CHANGELOG.md`). No licence file yet: the owner decides.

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
| `realism_kit.microsurface`, `realism_kit.pngio` | Modelled micro-geometry patch (loop pile) baked to height / normal / AO / cavity / roughness / ID-mask / luminance maps, then coloured from a palette in seconds. See Micro-surface below. |
| `realism_kit.macro` | Large-scale, seamless overlay maps (soft blotches, pile-lay patches, optional broadloom seams) at a stated physical size, as a multiplier field (grey, mean 0.5) and an RGBA decal for Roblox `Texture`. See Macro overlay below. |
| `realism_kit.printed`, `realism_kit.printed_preview` | Printed and moulded tileable surfaces drawn in 2D (numpy, seconds): wallpaper rolls (chevron chain-stripe, dot lattice) and a 2 x 2 ft fissured ceiling tile with half a T-bar on every edge (and a louvred vent variant); colour is a separate palette step; eye-height wall and ceiling previews. See Printed surfaces below. |
| `realism_kit.compare` | `rk compare`: candidate crop vs reference crops at matched scale and exposure; colour, spectrum, texture, repetition, edge and flatness metrics, JSON + gate between rounds (numpy only; runs inside Blender because it reads JPEGs with it). Learned metrics are a slot, not installed. |
| `realism_kit.space` | Whole architectural spaces: a JSON plan (storeys, slabs with soffit and fascia, wells with glass / solid / railing parapets, walls with openings, columns, suspended ceilings with troffers, escalators, stairs, imported models) built in Blender, a level-camera shot planner, troffer-array lighting with grey-card exposure. `rk space ...`. See Space toolkit below. |
| `realism_kit.measure` | Bounding box in metres and units; compare with a declared real-world size. |
| `realism_kit.export` | FBX export with scale from units; engine profiles as JSON data (`export/engines/roblox.json`). |
| `realism_kit.validate`, `checks`, `checks_scene`, `recipe`, `views`, `photometry` | The gate tools behind `rk validate`, `rk check`, `rk compile-recipe`, `rk views`; see Command line. |
| `realism_kit.contract` | The `RESULT <id> {json}` line, write guards for MCP sessions, `run()` wrapper. |

## Micro-surface: model the structure once, tune the colour forever

A shader cannot make irregular loops, deep cavities or yarn detail. `microsurface` models a **tileable
W x W metre patch** of real geometry (loop pile: wavy jittered rows, per-loop height / lean / bow / rotation,
2 to 3 twisted plies, fibre fuzz), bakes it top-down to maps, and colours the maps in a separate step.

```sh
bin/rk microsurface describe                                   # recipe and palette keys, defaults
bin/rk microsurface build recipe.json --out DIR --res 1024     # minutes: geometry + 5 Cycles passes
bin/rk microsurface colorize DIR --palette palette.json        # seconds: numpy only, no re-render
bin/rk microsurface preview DIR --out OUT                      # swatch + sphere + eye-height tiled floor
```

Structure maps (`<stem>_height` 16 bit, `_normal` OpenGL, `_ao`, `_cavity`, `_rough`, `_metal`, `_mask`,
`_lum`) and `manifest.json` (recipe, seed, texel size, kit commit, map hashes) are written once by `build`.
`colorize` writes `_color.png` and `colour.json` only: height and normal stay byte-identical. `_mask` is
the ID map: R = a random number per ply (plies with R below the palette `mix` take colour B, the rest A:
a two-tone heather), G = crest (0 at the backing, 1 at the top of each loop), B = random per loop. Palette:
`a`, `b` (hex sRGB or linear triple), `mix`, `crestLift`, `cavityDarkening`, `loopTone`, `backing`,
`targetY`. Recipe numbers may be `{"$spec": "/dimensions/rowPitch/value"}` into the element spec, so every
number traces to it. Size and texel maths: W = rows x rowPitch; pixels per row pitch = res / rows. The
bake and colour halves work on any tileable `Geometry`; a new kind (woven cloth, fissured tile) is one
function registered in `microsurface.KINDS`.

The preview set (`sample.preview`) shows relief and distance, which the flat sample hides: a swatch and a
sphere under a raking 6500 K key (30 W area, 24 degrees up, from the left) plus soft fill, and a 400 m floor
tiled 1:1 seen from eye height (`eyeHeightUnits` in the project file, default 5.5 units) at 1, 3 and 10 m.

## Macro overlay: room-scale tone over a small tile

A micro tile repeats every 0.3 m and averages to one colour by about 3 m. `macro` bakes the missing
room-scale tone once, seamless, at a physical size W (default 4 x 3.66 m broadloom widths = 14.64 m, so
seams also wrap; 1024 px = 14.3 mm per px, plenty for features of 0.5 m and up).

```sh
bin/rk macro build recipe.json --out DIR [--res 1024] [--seed N] [--tile MICRO_DIR] [--set layers.blotch.amplitude=0.1]
bin/rk macro preview DIR --tile MICRO_DIR --out OUT [--transparency 0] [--distances-m 1,3,10]   # with / without, eye height
bin/rk macro describe
```

Outputs: `<stem>_overlay.png` (16-bit grey, `0.5 * m`, mean 0.5; multiply as `base * 2 * g`),
`<stem>_overlay_rgba.png` (alpha-blend form: black with alpha `1 - m` darkens exactly, hue-keeping light
pixels with alpha lighten), per-layer greys, `manifest.json` (stats, seam test, hashes, Roblox usage).
Roblox: a `Texture` with `StudsPerTileU/V = W / metresPerStud`, Transparency 0 (raise to weaken), Color3
white, per-chunk offsets. Blend space and Texture origin are unverified. Traffic lanes, stains and damp
depend on layout and are not baked. Element example: `projects/noclip-protocol/elements/l0-carpet-macro/`.

## Printed surfaces: wallpaper and ceiling tile

`printed` draws flat prints and shallow reliefs straight into maps (no 3D geometry, numpy only, about a second
per tile). Everything is in metres and periodic, so one texture tile is one roll width (wallpaper: the roll
seam sits ON the tile edge, a 2-roll tile adds per-roll tone and drop-match variation) or one grid module (ceiling:
tile plus half a tee on each edge). Edges are anti-aliased by signed-distance coverage.

```sh
bin/rk printed build recipe.json --out DIR [--res 1024] [--stem S] [--set rolls=2]     # structure maps
bin/rk printed colorize DIR --palette palette.json                                      # colour only, seconds
bin/rk printed tile DIR --out tiled.png --n 2                                           # 2 x 2 tile check
bin/rk printed preview DIR --kind wall|ceiling --out OUT [--vent-dir VENT_DIR] [--agx]  # calibrated eye-height renders
bin/rk check maps --dir E --maps-dir DIR --stem S --seam-axes y                         # y: gate only top/bottom wrap
```

`build` writes `<stem>_height` (16 bit), `_normal` (OpenGL), `_rough`, `_metal` (zero) and mask maps
(`_ink`/`_seam`/`_tone` for wallpaper, `_mask`/`_tone` for the ceiling) plus `manifest.json`; `colorize` writes
`_color.png` and `colour.json`. The wall preview (1 m and 3 m, four 2 x 4 ft cool-white troffer area lights) and the
ceiling preview (looking up 30 and 45 degrees from eye height, emissive troffers, floor bounce) calibrate the light
power so a neutral grey reads a stated linear value. Element examples: `projects/noclip-protocol/elements/l0-wallpaper/`,
`l0-ceiling-tile/`. A repeating tile cannot hold position-dependent grime, gradients or per-tile sag: those are
engine layers listed in each element's `progress.md`.

## Space toolkit: whole architectural spaces

`realism_kit.space` builds a multi-storey space from one JSON plan (metres, x east, y north, z up), plans named
architectural cameras, and lights it. It is project-agnostic; a game supplies finishes and numbers.

```sh
bin/rk space describe                         # roles, parapet / ceiling / stair types, the escalator rules
bin/rk space validate plan.json               # schema + semantics (no Blender); errors fail, warnings do not
bin/rk space shots plan.json shots.json       # camera numbers for every named shot (no Blender)
bin/rk space build plan.json --out scene.blend [--no-lights]
bin/rk space render plan.json shots.json --out DIR [--only a,b] [--samples 128] [--width 1600] [--ev 1.5] [--standard]
```

Modules: `space.plan` (schema, validation, derived geometry: pure Python), `space.finishes` (finish -> material),
`space.mesh` (oriented boxes, prisms with holes, cylinders, physical-scale UVs), `space.build`, `space.connectors`,
`space.shots`, `space.lighting`, `space.run`.

**Plan.** `storeys[]` (`elevation` = finished floor, `slabThickness`, `ceilingHeight`, `slab.polygon`, optional slab `edge` /
`edges`), `finishes{}` (kinds `maps` | `registry` | `plain` | `glass` | `emissive`, each with `tileM` and an optional `macro`),
`roles{}` (floor, wall, ceiling, soffit, fascia, column, skirting, parapet, handrail, glass, trim, connector -> finish id),
`rooms[]` (polygon + ceiling `grid` | `plain` | `none` with a troffer lattice), `walls[]` (segment, thickness, `spanStoreys` or
`height`, openings with sill / height, skirting), `wells[]` (slab openings through one or more storeys, with an `edge`
treatment: `fasciaDepth`, `fasciaThickness`, `parapet {type: none | solid | glass | railing, height}`, per-edge overrides by
index), `columns[]` (rect or round, from / to storey), `connectors[]`, `fixtures[]`.

**Floor cuts are guarded.** Every free edge of a connector's `autoCut` gets a 1.1 m glass guard, a 0.36 m fascia and a
soffit (`plan.cut_edge_config`, override with `cutEdge`); only the edge across the top landing, where passengers step off, is
open. `validate` errors when a plan switches the guard off or sets it lower than 1.1 m. Wells use their own `edge`.

**Wear with a cause.** A plan `wear` block (`{"seed": 11, "tints": {...}}`) lays alpha decals (`space.wear`). Floor: a traffic lane
as wide as the comb (1.0 m), 15 to 20 percent darker for 1.5 m off each comb then fading over 2 m (crushed pile: roughness 0.6),
grime on the comb plates, soil blotches along the walking lines between a storey's escalator exits, damp at wall and column
feet, kicked grit at glass guards. Walls: clusters of crisp rubber and trolley streaks (5 to 30 mm tall, 50 to 400 mm long,
0.05 to 0.35 m above the floor, edge ramp 3 mm, tapered ends, nothing at the texture border so no rectangle shows) at wall
corners, door jambs, column arrises and the newel sides beside the combs; a damp tide line (a wavy line 2 to 5 mm wide with a
darker blotchy band below it). Every mark records its cause in `scene.info["wear"]`. Stains are yellow-brown (hue 40 to 60)
or grey, never red-brown (`wear.tint_ok`, `wear.fix_hue`); `wear.tints` lets a plan set floor stains as darker copies of its
graded carpet. Textures are seeded numpy PNGs in `work/wear` (scuff 2048 x 384 for 1.6 x 0.3 m, tide 4096 x 512 for 4.0 x 0.5 m, about 1 mm
per pixel), so an engine can show them as Decals; the roughness changes (damp, lane) are Blender-only cues (a Roblox Decal
carries colour only). Not built yet: grime at handrail returns.

**Photo ratios are not albedo.** Measured photo ratios include the photo's light and exposure; set plausible albedos, then match ratios by lighting and exposure (`exposure.biasStops` in the plan, recorded in `lighting.json`). `space validate` warns when a floor or ceiling albedo is outside 0.15-0.85.

**Grade and specular.** Any finish takes `"grade": [r, g, b]` (a per-channel linear gain on the base colour, after the macro) and
`"contrast": {"k", "pivot"}` (print contrast about its mean), `"specular": 0..1` (Principled specular level; dead matt pile is about 0.1). Use them to move a surface to a hue measured on
references (`tools/look/measure.sh` ratios, hue/saturation of display values) and record the gains in the element spec.

**Connectors.** `escalator` (any span: rise / tan(incline) of run plus a landing at each end; `autoCut` opens the slabs it
crosses with head clearance), `stair` with `form` `straight` | `spiral` (round a newel post) | `helical` (round an open void),
`box`, and `model` / `model: {fbx, modelLengthM, materialMap, steps}` for an imported FBX (a one-storey truss stretched by
repeating a 12-step slice; `steps` (default on) replaces the model's smooth deck with the kit's cleated steps: 8 mm pitch, 6 mm
deep, cleated dark risers; `plan.model_seams` lists where slices join, and the `close` shot inspects them). Every model unit also gets a clad truss
(`escalator_truss`: side panels and a bottom soffit 1.0 m below the nose line, joints every 1.2 m). A glass finish with
`"thin": true` (Fresnel mix of clear and glossy, no refraction) keeps an imported balustrade clear; a plan finish `glass_edge` gives every free boundary of an imported glass sheet and every guard panel a 12 mm edge face (guard glass is 12 mm thick). Escalator group rules, enforced by `validate`
(owner, 2026-12-15, escalators only): parallel escalators serve different floor ranges; two running the same direction
differ at BOTH ends; their outer rails are at least 2.8 m (12.5 studs) apart, so nobody can hop across; there is no maximum
span. Stairs are not subject to this (they go both ways); they vary in form.

**Build.** Real slab thickness with soffit and fascia faces; fascia downstands and parapets on every slab and well edge; walls
cut around openings; skirting; columns; suspended ceiling planes with a hole per troffer and a recessed fixture (flange,
housing, lens); UVs from the face plane so a tile is `tileM` metres on every surface and coplanar pieces stay continuous;
macro variation per finish (`macro: {dir, stem, sizeM}` multiplies the colour by an `rk macro build` overlay projected from
world position, or `macro: {noise: {...}}`).

**Shots.** Every shot is a level camera (no pitch: vertical lines stay vertical) aimed by lens shift. Kinds: `eye`, `riding`
(on the steps of a connector), `look_up` (from behind the low landing up the run), `overlook`, `top_landing`. A test projects
every shot's aim point through a real Blender camera and checks it lands at the frame centre.

**Lighting.** One area light per troffer (kelvin, `lumens / 683` watts, `spread` narrower than Lambert, a small uplight
share), the lens mesh visible to the camera only with emission `P / (pi A)` (a test shows it equals the light), dead fixtures
dark, no fill, a black world. Exposure is set once from an 18 percent grey card (`lighting.expose`): a probe reads the card in
the Standard transform and the view exposure puts it at 0.18 linear, so under-exposure cannot turn warm light mustard.
`lighting.record` writes `lighting.json`.

Element example: `projects/noclip-protocol/elements/l0-escalator-atrium/`.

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
