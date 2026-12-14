# 02 Real-world spec and hidden rubric

**Purpose.** Turn observations into measured numbers, once, with sources. Every later stage reads
`spec.json`; none invents a number. Also write the hidden rubric: binary checks the critic will
score later, made before the build so the builder cannot tune to them.

Inspiration: BlenderWorld's hidden binary rubric and its finding that self-checks measure the wrong
target (so checks compare with a spec, never with a builder-derived value); a CC0 physical-values
database (physicallybased.info); manufacturer datasheets. The game project's element spec fields
(real product, dimensions, sheen range, ageing as cause-effect-place, common mistakes).

## Inputs
`observations.md`, `provenance.json`, `schemas/spec.schema.json`, the project file (unit).

## Prompt A: fill the spec (builder)

```
Fill {dir}/spec.json for "{element}" following schemas/spec.schema.json.
Fields: dimensions (every size that shows, in metres), albedo (linear RGB), roughness range, IOR,
metalness, light (colour temperature K, lumens) if the element emits light, module pitch and seam
spacing, thickness and bevel radii, wear as cause -> effect -> locations.
For each value give: value, unit, source (URL, or a citation if you have no URL), readLevel:
  measured   you or a published measurement read it directly
  datasheet  a manufacturer or standards document states it
  summary    a secondary summary or search snippet states it (not opened)
  assumed    your best estimate; say why in the note
Where you do not know, set value to null and write nullReason. A null with a reason is better than
a guess. Prefer these sources in order: manufacturer datasheet, standard, CC0 database
({values_db}), measurement from a ruler in a reference (cite the image id), assumption.
Convert units once, here. Do not exceed physical bounds (non-metal albedo 0.03-0.9 linear; a
measured reflectance is a ceiling). Open each source; do not cite a page you have not read.
{do_not}
```

## Prompt B: challenge the spec (a different agent, spec and observations only)

```
You did not write this spec. For each field, check: is the unit right, is the value plausible for
the product named, does the source support the value, is the read level honest? List every field
that is unsourced, over-claimed (datasheet claimed, summary read), out of bounds or inconsistent
with another field (pitch vs width, thickness vs bevel). Output a numbered list; change nothing.
```

The builder applies the list, then re-runs the gate.

## Prompt C: hidden rubric (critic-side agent, spec and brief only)

```
From the spec for "{element}" write {n} binary checks a viewer could answer from images alone,
with no code: e.g. "loops of the pile are individually visible at the 0.7 m distance",
"no repeat of a stain within one frame". Cover: construction and joints, scale cues, material
finish, wear with a cause, light colour, the common mistakes in the spec. Each check: id, question,
axis, passIf, failIf, shots it applies to. Write {dir}/rubric.hidden.json. Do not share it with the
builder.
```

## Outputs
`spec.json`, `rubric.hidden.json` (keep out of the builder's context; the orchestrator holds it).

## Gate

Machine:
- `rk validate spec {dir}/spec.json` (to build; until then `schemas/` + any JSON Schema 2020-12
  validator).
- Zero values with a null `source` unless `readLevel` is `assumed` or the value is null with a
  `nullReason`; `measured` and `datasheet` rows have an http(s) URL.
- Physical bounds: albedo channels in [0.03, 0.9] for non-metals; roughness in [0, 1]; IOR in
  [1, 3]; units are SI.
- Share of `assumed` values is reported in `checks.json`; above 40 percent, flag it to the owner.

Vision: none (this stage is paper). The challenger of Prompt B reports no open item.

## On failure
Challenger items open after three rounds: keep the field null with a reason, and list it as a
question for the owner. Never fill a gap by guessing silently.
