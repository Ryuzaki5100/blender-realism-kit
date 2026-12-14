# 03 Procedural build (geometry)

**Purpose.** A script that makes the element's geometry at its real size, with real thicknesses,
bevels and junction parts. The script is the asset.

Inspiration: LL3M's rule to edit existing code rather than rewrite, and its docs retrieval before
coding; MeshCoder's point that a small high-level modelling API (sweep, array, bevel) is easier for
a model than raw mesh code (kit: `geometry.Parts`); the Blender Lab QA checklist (manifold,
normals, scale, materials, paths). All ideas only.

## Inputs
`spec.json`, `observations.md`, the kit API (`realism_kit.geometry`, `units`), the Blender API docs.

## Prompt A: write the script (builder)

```
Read {dir}/spec.json. Write or extend {dir}/build_{element}.py using realism_kit
(geometry.Parts, add_box, bevel, edge_wear_attribute, ground; units.m for every length).
Every length is read from spec.json (a dict loaded at the top of the script); no literals.
Model: the real thickness of every layer, bevels on every exposed edge (radius from spec), the
junction parts the spec lists (trim, skirting, grid, threshold), seams, and fixings that show at
3 m. Silhouette first, then secondary forms, then tertiary detail. Detail that changes the
silhouette or catches a highlight is geometry; anything finer is a map (stage 4).
Before using an operator or API call you have not used this session, search the Blender API docs
and read the entry. Look up shader nodes by type, never by name. Read enum identifiers, do not
hard-code them. Colours go on node inputs. The script ends with
contract.emit("build_{element}", {{"objects": [...], "report": geometry.report(objs)}}).
If an error appears, read the traceback and fix the cause. Never delete the failing line.
{do_not}
```

## Prompt B: edit after a failed check (builder)

```
Check "{check_id}" failed: {check_output}. Quote the lines of build_{element}.py responsible, say
which spec field they should honour, change only those lines, and rerun. Do not restructure.
```

## Outputs
`build_{element}.py`, `{work}/renders/geometry-*.png` (flat-shaded quick looks), `checks.json` rows.

## Gate

Machine (run headless; `rk` wraps Blender):
- Bounding box vs spec: `measure.compare(objs, expected_m_from_spec, tolerance=0.02)`.
- `geometry.tri_budget(objs, spec.budget.maxTris)`; `geometry.ngon_count` is 0 for subdivided parts.
- `rk check mesh --dir {dir}` (runs `build_{element}.py`, or `--blend FILE`): size against the spec
  dimensions that name an axis, manifold where it must be (`--allow-open OBJ`), normals outward, scale
  applied, no floating parts (contact test), unique names, triangle limits; writes `checks.json`.
- Every junction named in the spec exists as an object or is declared "baked, under 0.1 unit".
- The script has no numeric literal for a length (`rk check literals --dir {dir}`; a deliberate
  exception carries a `# rk: literal-ok <why>` comment).

Vision:
- Flat-shaded renders from front, side, top and a 3/4 view, plus a 0.5 m close-up of an edge: reads
  as the named product, edges are not razor sharp, nothing floats, nothing is coplanar by mistake.
  Reviewed by the builder here; the independent critic comes at stage 7.

## On failure
Dimension wrong: edit the length source, not a scale factor. Mesh check fails: fix the operation
that created it. Three rounds, then stop and ask whether the spec is wrong.
