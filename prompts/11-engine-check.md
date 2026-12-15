# 11 Engine check

**Purpose.** The engine capture, not the Cycles render, decides. Bind the maps, look at the asset
in the engine at the same shots, and score the engine image against the Cycles look target.

Inspiration: the game project's "Round C" (a capture in the engine scored on the same axes, with a
line per shot on what the engine lost). This file is engine-agnostic; engine facts live in an
engine profile. One profile is given below.

## Inputs
`{work}/export/`, `{work}/bake/`, `{work}/renders/` (the look target), the engine profile, an engine bridge or manual
capture, `review-*.json`.

## Engine profile (section a project fills)

A profile is JSON in `realism_kit/export/engines/<engine>.json` plus this prose block. Fields:
binding method per asset kind, normal convention, map set and names, size ceiling (confirmed or
not), triangle limit (confirmed or not), lighting modes to test, capture method, what needs the
owner's yes.

### Profile: Roblox (as read 2026-12-14; verify before relying)
- Tiling surfaces: `MaterialVariant` (colour, normal, roughness, metalness) with the tile size set
  to the spec module size in studs (`StudsPerTile`).
- Meshes: `SurfaceAppearance` on a `MeshPart`.
- Normal maps: OpenGL tangent space (+Y up).
- Maps: colour, normal, roughness, metalness, emissive mask.
- Texture size ceiling: the docs give two figures; **to be confirmed in-engine** (upload a test
  image and read the served size) and written back to the profile.
- Triangle limit per mesh and memory cost: from the docs; confirm and write to the profile.
- Lighting: test both `Realistic` and `Soft` styles; Realistic may fall back to Soft on weak clients.
- Uploads, publishing and any call that spends Robux or touches the cloud place need the **owner's
  explicit yes for this batch**, with the file count and total size stated when asking.
- Capture: Studio in Edit mode, camera at the shot position, `screen_capture`.

## The in-engine look-target bay

A swatch in Blender at 0.2 m is not what a player sees. Judge the look in the engine, in a **bay**
built for it, and treat Blender as the bake station, not the judge.

- **Bay.** One corridor bay in Studio at player height (eye height from the project file): carpet,
  wall, the wall-floor junction, ceiling, one lit troffer (fluorescent falloff and pooling) and a
  dark run (a stretch where the light is out). It uses the real materials and the real kit parts,
  not stand-ins.
- **Settings as the game.** Future lighting, the project's exposure and colour grade, and the camcorder
  effect (post-process) **on**. Capture from a fixed camera at the shots the references cover.
- **Beside the reference frame.** Each capture is paired with the reference frame it targets
  (same framing as far as the real photo allows), in one picture, so the compare is made on what the
  player gets. `rk compare` can run on matched crops of the capture and the reference
  (metres per pixel from the camera), as the machine check of this stage.
- **Texture limit.** Roblox caps textures at **1024 px** (verify and write back to the profile). Bake
  and judge at 1024: a 2048 bake or a detail that needs more is invisible in the game. Tile size is
  set from the spec module size, so decide texel density before the bake.
- **Blender is the bake station.** Maps leave Blender; the engine capture decides whether they
  work. A fault seen only in Blender is not a fault; a fault seen in the bay is, whatever Blender
  shows. Effects the engine cannot do are written as "lost, accepted".
- **Final gate: the owner's blind pairwise A/B.** The owner is shown the bay capture and the reference
  (or two candidate captures) with positions shuffled and no labels, and picks the closer. Machine
  metrics and the critic's Round C narrow the candidates; the owner's blind choice is the last word.
  Record the choices (and the shuffle) in `progress.md`.

## Prompt A: bind and capture (builder)

```
With the owner's yes recorded in progress.md ({yes_line}), bind the maps for "{element}" using the
profile's method. Put the camera at each shot in render-index.json (same position, lens and
distance) and capture. Run the engine probe: for each binding, read back the property values
(texture ids, tile size, normal map set, studs per tile) and compare with export.json and spec.json.
Save captures as {work}/engine/{shot}.png (long edge at most 2576 px) and engine.json (probe
values, lighting mode, engine version, capture camera data).
```

## Prompt B: Round C (critic, the same critic as stage 7 if still available, else a fresh one)

```
Earlier you scored renders of this element (the look target). These are captures from the engine
at the same camera positions.
{labelled_pairs}      # "Image 1: S02 look target ... Image 2: S02 engine capture"
Rescore each axis with the same table. For each pair, one line: what the engine version lost.
Name the single most visible fault per axis below 2.
```

## Outputs
`{work}/engine/*.png`, `engine.json`, `review-{n}.json` with `round: "C"`, the lessons line
appended to the project's lessons file ("what the engine lost against Cycles").

## Gate

Machine:
- Probe values equal `export.json` / `spec.json` (texture binding present, tile size = module size,
  normal map in the profile's convention, mesh within the confirmed limits).
- Served texture size and triangle limit recorded and written back to the profile if they were
  unconfirmed.
- Captures exist for every shot, labelled, within the size limit, taken in the bay (Future lighting,
  camcorder effect on) with the reference frame beside each one.
- Textures served at or below the 1024 px cap; the `rk compare` of capture against reference crops
  written (`compare-engine-{n}.json`).

Vision (Round C): no zero; at least 10 of 14; no axis more than one point below its Round B score.

Owner: the blind pairwise A/B in the bay is the final gate; Round C and the machine metrics do not
replace it.

## On failure
Fix in this order: binding and tiling, light colour and range, exposure and fog, then the maps.
Do not chase effects the engine cannot do (soft global illumination, caustics, true subsurface):
write them in the lessons file as "lost, accepted". Three rounds, then show the owner.
