# 01 Reference study

**Purpose.** Look hard at real references before anything is designed. Produce observations a
builder can act on, each marked seen or inferred, plus the list of things nobody could read.

Inspiration: studying real photos before modelling is the standard photorealism advice, and the
planner role in multi-agent Blender work (LL3M, non-commercial licence, ideas only). Our
`provenance.json` rule is our own.

## Inputs
- The brief: what the element is, where it will be seen, and the project's `realism.project.json`.
- `{work}/refs/*` with `provenance.json` rows (photos, manufacturer sheets, CC0 scans, own captures).

## Prompt A: gather (builder)

```
You are the builder for the element "{element}" ({kind}) of project {project}.
Collect references. Allowed sources: {allowed_sources}. For each file you keep, add a row to
{dir}/provenance.json (url, licence, how obtained, allowed uses). Do not keep frames from any
commercial game. Stop at {n_refs} references that together show: the whole element, a close
detail, an edge or junction, the element in use and aged, and a size ruler (a door, a hand, a
known product). Name every file {id}_{short-description}.{ext}.
```

## Prompt B: study (builder, one pass per reference batch)

```
Here are {n} labelled reference images.
{labelled_images}      # "Image 1: ref_03, photo, provenance ref_03" ...
For each part of the element ({parts}), write what you see as a builder would: material and
construction, finish and sheen, module or repeat size, how pieces join, how it ages, where light
falls. Tag every claim "seen" (plainly visible), "estimated" (counted or compared against a ruler;
say which ruler) or "inferred" (not visible; say why you believe it). List separately what you
cannot read. Do not design anything yet and do not propose numbers you cannot trace.
{do_not}
Write {dir}/observations.md: a table per part, then "Gaps" (one question per row).
```

## Outputs
`{work}/refs/`, `provenance.json`, `observations.md`.

## Gate

Machine (first):
- `rk check provenance --dir {dir}`: every file in `{work}/refs/` has a row; each row has url,
  licence and allowed uses; no row of class `commercial_game_media` has `committed: true`; nothing under `refs/` is tracked by git.
- `rk validate {dir}/provenance.json`.
- `rk check images --dir {dir} --images-dir {work}/refs`: every image is at least 200 px wide, none is over 2576 px
  long edge (shrink copies into `{work}/refs/view/`, keep the originals).
- Every part named in the brief has at least one observation.

Vision:
- The builder opens each reference at full size (not a contact sheet) and every observation cites an
  image id. Uncertain items are in Gaps, not stated as fact.

## On failure
Missing provenance: remove the file or fix the row. A part with no reference: search again, or
record it as a gap that stage 2 must fill with a datasheet or `assumed`. Three rounds, then stop.
