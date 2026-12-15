# 04a Source (sourced base, procedural variation)

**Purpose.** Start the material from something real, not from maths. Procedural code written by an
agent cannot invent real loop twist, print registration or fissure statistics; the carpet,
wallpaper and ceiling-tile rounds plateaued at 5-6 out of 10 for that reason. This stage picks a
**sourced base**, makes it tileable, derives the PBR maps and calibrates them to the spec. Stage 04
then adds only what a scan cannot carry.

Runs between 03 (geometry) and 04 (material). Plan and evidence: the game project's
`docs/art/liminal-generation-plan.md`, section "Render and design quality".

## The rule

- **Detail comes from a source.** The base is one of, in order of preference:
  1. a CC0 scan or photo of the real product class: ambientCG, Poly Haven (official API only,
     never scraping), see `docs/licences.md`;
  2. the owner's own photograph, shot flat and evenly lit with a size reference in frame;
  3. an **owner-approved generated texture** (Roblox `generate_material` / `generate_texture`, the
     Blender image generator), made from the kit's own reference crops and the spec, never from
     another commercial game's frames (`docs/licences.md`, "The rule for other commercial games").
- **Procedural code is for variation only:** wear masks (cause and place from the spec), tonal
  drift at room scale (`realism_kit.macro`), per-tile variation, ageing, and junction or edge
  wear. If a procedural layer is doing the job of the base (loops, print, fissures), stop and find a
  better source instead of tuning it.
- **Every download and every credit spend needs the owner's yes.** State what, how many files, the
  total size, the licence and the credit cost when asking. Record the yes in `progress.md` with its
  date before fetching. A generator run is a spend even when it is "free" credit.
- No model weights, no bulk scan packs, no scraping. One named asset per yes.

## Inputs
`spec.json`, `observations.md` (stage 1), `docs/licences.md`, the target module size and texel
density from the spec, `rk compare` references (reference crops with their metres per pixel).

## Prompt A: choose the base (builder)

```
For "{element}" find the best sourced base. Read spec.json (product, module size, finish) and the
reference crops. List up to three candidates from ambientCG / Poly Haven (asset id, licence, native
resolution, physical size if stated, a one-line reason it is the right product class). Fetch nothing.
Say which one you would use and what you would still have to make (tiling, missing maps, colour).
Then ask the owner for a yes with: asset ids, file count, total size, licence.
```

Compare candidates by a quick `rk compare` of a crop of each preview against the reference crops,
at the same metres per pixel; the closest statistics win, not the prettiest thumbnail.

## Prompt B: make it a base (builder, after the owner's yes)

```
With the yes recorded ({yes_line}), put the source in {work}/source/ (not committed unless the licence
allows; provenance.json entry with class, licence, url, sha256, allowedUses). Then, in this order:
 1 Tileable: remove the lighting gradient, find or make a seamless crop (offset test, `rk check maps`
   seam ratio at most 2.0). Prefer a native tileable scan; otherwise crop and blend, never stretch.
 2 Scale: set the texture's metres per pixel from the spec module size (or the scan's stated size).
 3 PBR maps: albedo (de-lit), normal (OpenGL, from height or the scan's own), roughness, AO, and
   height if the engine uses it. Say which maps came from the source and which were derived.
 4 Calibrate: mean linear albedo and roughness inside the spec ranges; hue from the spec, not from
   the source's lighting. Record every change as "param: old -> new, reason".
 5 Gate it with `rk compare` against the reference crops: this is the baseline round for stage 04/07.
Do not add procedural detail to the base here.
```

## Outputs
`{work}/source/` (the source and a note of what was changed), calibrated base maps, a
`provenance.json` entry per source, `compare-0.json` (the baseline `rk compare` round), the owner's
yes line in `progress.md`.

## Gate

Machine:
- `rk check provenance`: licence class allows the use; sha256 recorded; attribution kept if CC-BY.
- Seam ratio at most 2.0 for tiling surfaces; texel density equals the spec module size.
- Mean albedo, roughness and metalness inside the spec ranges (`rk check maps`).
- `rk compare` baseline written and valid (`rk validate compare-0.json --schema compare`).

Vision: none yet; the critic only sees rounds that passed the compare gate (stage 07).

## On failure
No candidate with a usable licence and the right product class: say so; the next options are the
owner's own photograph or an owner-approved generated texture. Do not fall back to a procedural base
without telling the owner, because that is exactly the failure this stage exists to avoid.
