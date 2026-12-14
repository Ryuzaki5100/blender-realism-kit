# Changelog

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
