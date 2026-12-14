# projects/

Everything specific to one game or product lives here, so the core package stays reusable and every
result is reproducible from this repository.

```
realism_kit/             project-agnostic code (units, geometry, materials, bake, render, export...)
prompts/ schemas/ docs/  project-agnostic method
projects/<name>/         one folder per project; <name> = "name" in the project's realism.project.json
  elements/<element-id>/ spec.json, recipe.md, provenance.json, review-N.json, verify-N.json,
                         build scripts, sample manifest, approved renders (PNG, <= 1024 px),
                         bake.json / export.json records, progress.md      -> committed
    work/                intermediate renders, bakes, references, scratch    -> git-ignored
  (project-only builders, engine profile overrides, do-not additions)
```

Rules:
- The game repository keeps its own `realism.project.json`; the kit finds the project's folder here
  by that `name`.
- Nothing under `realism_kit/` may mention a project. Project builders or adapters go under
  `projects/<name>/`; a builder that proves reusable is moved into `realism_kit/materials/`.
- Shipping files (baked maps, FBX) are written to the game project's `paths.textures` and
  `paths.exports`, not here. The kit records their sha256 in `bake.json` / `export.json`.
- Third-party reference images stay in `work/` and are never committed; their `provenance.json`
  rows are (`docs/licences.md`).
- State layout and placeholders `{dir}` / `{work}`: `prompts/00-conventions.md`.
