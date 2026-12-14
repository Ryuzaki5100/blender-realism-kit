# General photoreal rules for interiors, game-target previews, and new agent/prompt sources

Researched 2026-12-14. Tags: [SRC] read at source, [SUM] search summary, [DER] derived, [MEM] to verify,
[PRIOR] already in `~/roblox/backrooms/.claude/worktrees/pipeline-import/docs/pipeline/docs/prompt-sources.md`
(read it first; this file does not repeat it).

## 1. Sources (new ones only)

| # | Source | Date | What it gives | Licence |
|---|---|---|---|---|
| R1 | Blender 5.3 manual, Displays and Views, https://docs.blender.org/manual/en/latest/render/color_management/displays_views.html | [SRC via curl] | Exact definitions of Standard, ACES 1.3/2.0, Khronos PBR Neutral, AgX, Filmic (deprecated) | CC BY-SA |
| R2 | PhysicallyBased API v2 materials + lightsources, header updated 2026-11-03, licence CC0 1.0 | [SRC API] | Measured albedo/roughness/IOR, FL-series illuminant colours | CC0 |
| R3 | Texel density guidance: Unreal forum "Texel density standards for AAA FPS", https://forums.unrealengine.com/t/texel-density-standards-for-aaa-first-person-shooter-games/1646118 ; 80.lv Victorian manor modular breakdown, https://80.lv/articles/building-a-victorian-manor-modular-elements-texel-density-lighting ; CGMA, https://cgmasteracademy.com/blog/heather-dove.html | [SUM] | First-person interiors 1024 px/m (10.24 px/cm) typical, 2048 px/m for close-up surfaces; consistency matters more than the number | Text, cite only |
| R4 | Blender Artists carpet thread (SterlingRoth "carpet slices.blend", CC0), https://blenderartists.org/t/i-need-ideas-on-realistic-carpet-material-solved/1569837 | 2025-01-09 [SRC] | Sliced-shell shader as a Blender-only close-up technique; cost of real fibres | CC0 file |
| R5 | Textures.com Terms, https://www.textures.com/about/terms-of-use ; Fab Terms of Service §3.3 and Fab licences doc https://dev.epicgames.com/documentation/en-us/fab/licenses-and-pricing-in-fab | [SUM] | Textures.com bars use of content to train/develop AI or ML; Fab "NoAI" content may not be used in datasets for, development of, **or as inputs to** generative AI programs | Terms |
| R6 | SceneCraft (Hu et al., ICML 2024), arXiv:2403.01248, https://arxiv.org/abs/2403.01248 | [SUM] | LLM agent writes Blender Python from a scene-graph blueprint; a multimodal model reviews renders and fixes unsatisfied constraints in a loop | Paper (CC BY 4.0 per arXiv HTML) |
| R7 | Holodeck (Yang et al., CVPR 2024), arXiv:2312.09067, https://arxiv.org/abs/2312.09067 | [SUM] | LLM proposes spatial-relation constraints, a solver optimises the layout; interior generation from text | Paper |
| R8 | MATch (Shi et al., SIGGRAPH Asia 2020), https://match.csail.mit.edu/ , DOI 10.1145/3414685.3417781 | [SUM] | Differentiable procedural material graphs fitted to a target photo | Paper |
| R9 | Node Graph Optimization Using Differentiable Proxies (Hu et al., SIGGRAPH 2022), arXiv:2207.07684, code https://github.com/yiwei-hu/DiffProxy | [SUM] | Fits non-differentiable node graphs (Substance-like) to a target via neural proxies | Paper; check repo licence before use |
| R10 | Blender Studio, "Procedural hair nodes", https://studio.blender.org/blog/procedural-hair-nodes ; Blender manual, geometry-nodes hair node groups, https://docs.blender.org/manual/en/dev/modeling/geometry_nodes/hair/generation/index.html | [SUM] | Built-in hair node groups usable for fibres, fuzz, dust, cobwebs | CC BY-SA docs |

## 2. Scale and units

- Work in metres, 1:1. Measure every element against a datasheet (carpet gauge, roll width, tile module,
  troffer size). Put **one object of known size** in every close review shot (shoe 0.28 m, coin 24 mm,
  socket plate 70 x 115 mm, door 0.91 x 2.13 m).
- Room heights for a drop-ceiling office: 2.44–2.74 m (8–9 ft) to the grid [MEM].
- Scale errors are the first thing a viewer reads; material quality cannot fix them.

## 3. Bevels and edges

Nothing manufactured has a 0 mm edge. Typical radii [MEM]: painted drywall corners 1–3 mm, trim and frames
0.5–2 mm, furniture 1–5 mm, tile edges 0.5–1 mm. Bevel in geometry (2–3 segments) or bake a bevel normal
(Cycles Bevel node, radius as above) into the game normal map. Bevels give the highlight line that defines
form at distance.

## 4. Imperfection layers (apply in this order, each its own mask)

1. **Base** material from measured values (R2, datasheets).
2. **Micro** (texture of the material: fibres, fissures, orange peel) — in the tile.
3. **Meso** (3–30 cm: mottle, tone drift, roller marks) — in the tile, low amplitude (±3–6 %).
4. **Macro** (0.5–5 m: yellowing gradients, traffic lanes, seams, sag) — separate layer, not tiled.
5. **Wear** (edges, high-contact zones 0.6–1.2 m high) — curvature/AO-driven masks (Infinigen edge-wear [PRIOR]).
6. **Dirt** (concave areas, near floor, tops of horizontal surfaces) — AO-driven, darker and lower in
   saturation, never black.
7. **Events** (stains, tide marks, damage) — placed by hand or by rules, unique, never on every tile.
Rule of thumb: each layer changes **albedo and roughness together**; most realism comes from roughness.

## 5. Albedo and roughness ranges

- Linear albedo for real non-metals: **~0.02–0.90** (charcoal ~0.04, fresh snow ~0.9); typical interior
  finishes 0.05–0.85. In sRGB 8-bit that is ~30–240 for most materials [MEM, common PBR guidance from
  Lagarde's DONTNOD charts and Unreal docs]. Measured CC0 points (R2): Office Paper (0.794, 0.834, 0.884),
  Whiteboard (0.869, 0.867, 0.771), Gray Card 0.18, Concrete 0.51, Polystyrene foam 0.84, Porcelain 0.745,
  Cardboard (0.351, 0.208, 0.11), Rust (0.181, 0.057, 0.017).
- Paint LRV/100 ≈ linear Y (see drywall-skirting-junctions.md).
- Roughness bands: gloss enamel 0.15–0.3, satin 0.35–0.55, eggshell 0.55–0.7, flat paint 0.85–0.95,
  mineral tile 0.85–0.95, carpet crests 0.55–0.7 + sheen, vinyl wallcovering 0.45–0.65.
- Within one surface, vary roughness ±0.05–0.15 at meso scale; uniform roughness is a CG tell.

## 6. Texel density (R3)

First-person interior: **1,024 px/m** baseline, **2,048 px/m** for surfaces the player inspects (floors,
eye-level walls). Fine structures need ≥ 6–8 px per repeating feature (carpet row, K12 cone) or they
alias into moire; if a feature cannot get 6 px, bake its average (tone + roughness + normal variance into
roughness) instead of its shape. Keep density consistent across neighbouring surfaces.

## 7. Colour management for game-target previews (R1)

Quoted definitions (Blender 5.3): *Standard* "does no extra conversion besides the conversion for the
display"; *Khronos PBR Neutral* is "designed specifically for PBR color accuracy, to get sRGB colors in the
output render that match as faithfully as possible the input sRGB base color in materials, under gray-scale
lighting"; *AgX* "improves on Filmic ... 16.5 stops ... desaturates highly exposed colors"; *Filmic* is
deprecated.

Use them for different jobs:
- **Albedo/colour check** (does the lit surface show the map colour?): Khronos PBR Neutral or Standard with
  a calibrated key light (our L0 carpet fix R3-03 was this: AgX + dim key made yellow read khaki).
- **Look/photoreal judgement** (would a camera see this?): AgX, with exposure set so mid-grey walls land
  mid-grey and troffers clip.
- **Game parity**: match the engine's tone mapper as closely as possible; record which view a render used in
  every review file. Never compare a Standard render with an AgX reference.

## 8. Licences for agent pipelines (R5 + [PRIOR])

| Source | Use by an agent? |
|---|---|
| ambientCG, Poly Haven, PhysicallyBased | Yes, CC0 (check ambientCG licence page [PRIOR]) |
| SterlingRoth carpet slices.blend | Yes, CC0 (R4) |
| Textures.com | **No** for any AI/ML development use; avoid in agent pipelines (R5) |
| Fab items tagged NoAI | **No** — "inputs to Generative AI Programs" is forbidden; other Fab Standard items: check per item |
| Architextures, manufacturer photos, owner reference images | Reference only (look, measure); do not download into the pipeline unless the terms are confirmed |

## 9. Agent workflow patterns worth adopting (new, beyond prompt-sources.md)

- **Scene graph first, code second** (R6 SceneCraft): write the element's constraint list (sizes, spacing,
  relations) before any bpy; the critic checks constraints, the builder fixes only failed ones. Our spec +
  rubric is this pattern.
- **Constraint solver for layout** (R7 Holodeck): the LLM proposes relations ("troffer centred in a 2x4
  module", "base flush to wall"), code solves positions. Do not let a model place coordinates freehand.
- **Fit procedural parameters to a photo** (R8, R9): when a reference photo of known scale exists, fit
  parameters (loop size, cavity fraction, tone spread) by measurement or optimisation rather than by
  repeated vision critique; a numeric loss converges in fewer rounds than prose feedback.
- **Measure, then look**: compute cavity fraction, mean albedo, mip-level tone and tile-repeat metrics
  before asking a vision critic (consistent with the kit's "machine checks before vision checks").

## 10. Critic checklist (any interior element)

1. Scale verified against a datasheet and a known object in frame.
2. All edges bevelled at plausible radii; highlight lines visible.
3. Albedo inside measured ranges; no 0 or 1 values; render view transform recorded.
4. Roughness varies by material and within surfaces.
5. Micro, meso and macro variation present; no visible tile repeat at 1, 3, 10 m.
6. Junctions have contact darkening and thickness.
7. Texel density ≥ 1,024 px/m, features ≥ 6 px or averaged.
8. Every asset source CC0 or own work; none from Textures.com or Fab NoAI.

## 11. Builder prompt

> Before building, list the element's real dimensions with sources, its albedo and roughness ranges (from
> PhysicallyBased or datasheets) and the texel density target. Model at 1:1 in metres with bevels of 0.5–3 mm.
> Build materials in layers: base, micro (in the tile), meso (±3–6 %), then macro, wear, dirt and events as
> separate non-tiling masks, each changing albedo and roughness together. Bake at ≥ 1,024 px/m (2,048 for
> floors and eye-level walls), keep repeating features ≥ 6 px. Preview colour with Khronos PBR Neutral or
> calibrated Standard, judge look with AgX, and record which. Run numeric checks (albedo mean, repeat,
> feature size) before any vision critique. Use only CC0 or own sources.
