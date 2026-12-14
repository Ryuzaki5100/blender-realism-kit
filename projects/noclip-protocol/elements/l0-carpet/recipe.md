---
{
  "schemaVersion": 1,
  "element": "l0_carpet",
  "builder": "l0_carpet",
  "base": null,
  "specRef": "spec.json",
  "tileSizeM": 0.65024,
  "layers": [
    {
      "id": "base_fibre_colour",
      "stage": "base_albedo",
      "why": "Solution-dyed synthetic fibre has one dye colour; the brownish-beige dry albedo of the spec, no photo cast, no yellow (the yellow comes from the light).",
      "nodes": [
        "ShaderNodeMix",
        "ShaderNodeBsdfPrincipled"
      ],
      "honours": [
        "/albedo"
      ],
      "visibleAtM": [
        0.675,
        2.25,
        6.75
      ],
      "params": [
        {
          "name": "albedoMix",
          "min": 0,
          "default": 0.5,
          "max": 1,
          "doc": "0 = dark end, 1 = light end of the spec dry albedo range (linear RGB)"
        }
      ]
    },
    {
      "id": "yarn_flecks",
      "stage": "micro_detail",
      "why": "Berber yarn is flecked: each loop takes a slightly different light or dark tone from the twisted multi-colour yarn. Yarn also runs in streaks along a row, several loops long, with enough contrast to survive mip averaging (review-1 R1-01).",
      "nodes": [
        "ShaderNodeTexWhiteNoise",
        "ShaderNodeMath",
        "ShaderNodeMix"
      ],
      "periodM": 0.006,
      "visibleAtM": [
        0.675,
        2.25
      ],
      "honours": [
        "/dimensions/fleckSize",
        "/appearance/fleckContrast",
        "/dimensions/stitchPitch",
        "/dimensions/rowPitch",
        "/dimensions/fleckClusterLength",
        "/appearance/fleckClusterContrast"
      ],
      "params": [
        {
          "name": "fleck",
          "min": 0,
          "default": 1.0,
          "max": 2,
          "doc": "multiplier on the spec fleck contrast (relative luminance amplitude)"
        },
        {
          "name": "cavity",
          "min": 0,
          "default": 0.3,
          "max": 0.6,
          "doc": "fraction of luminance lost in the gaps between loops (cavity occlusion in the colour map; the normal map cannot hold it at mip level)"
        },
        {
          "name": "fleckCluster",
          "min": 0,
          "default": 1.0,
          "max": 2,
          "doc": "multiplier on the yarn-run (cluster) contrast along a row"
        }
      ]
    },
    {
      "id": "pile_loops",
      "stage": "micro_detail",
      "why": "Level-loop pile is straight rows of small rounded loops; the loop crests and the gaps between them carry the construction at 0.7 m.",
      "nodes": [
        "ShaderNodeMath",
        "ShaderNodeMapRange",
        "ShaderNodeTexWhiteNoise"
      ],
      "periodM": 0.00254,
      "visibleAtM": [
        0.675
      ],
      "honours": [
        "/dimensions/rowPitch",
        "/dimensions/stitchPitch",
        "/dimensions/loopWidth",
        "/dimensions/pileHeight",
        "/appearance/rowDirectionDeg",
        "/appearance/stitchDipFraction",
        "/appearance/loopPositionJitter"
      ],
      "params": [
        {
          "name": "loopJitter",
          "min": 0,
          "default": 0.6,
          "max": 1,
          "doc": "per-loop height variation (fraction of the loop height)"
        },
        {
          "name": "seed",
          "min": 0,
          "default": 1,
          "max": 1000,
          "doc": "integer seed of all hashed variation"
        },
        {
          "name": "columnDip",
          "min": 0,
          "default": 0.5,
          "max": 1,
          "doc": "0 = lower, 1 = upper end of the spec dip between stitches (rows dominate, columns stay faint)"
        },
        {
          "name": "rowStagger",
          "min": 0,
          "default": 0.5,
          "max": 1,
          "doc": "scale of the spec random start offset of each row"
        }
      ]
    },
    {
      "id": "cornrow_lean",
      "stage": "micro_detail",
      "why": "Neighbouring rows lean together into faint parallel lines (corn-rowing), visible only at close range in raking light.",
      "nodes": [
        "ShaderNodeMath"
      ],
      "periodM": 0.05,
      "visibleAtM": [
        0.675
      ],
      "honours": [
        "/dimensions/cornrowGroupSpacing",
        "/appearance/cornrowAmplitude"
      ],
      "params": [
        {
          "name": "cornrow",
          "min": 0,
          "default": 0.5,
          "max": 1,
          "doc": "0 = spec amplitude minimum, 1 = maximum"
        }
      ]
    },
    {
      "id": "tonal_mottle",
      "stage": "macro_variation",
      "why": "Pile lean and dye uptake vary softly across the field. Small and low-amplitude so the tile never shows a landmark when repeated; large-scale variation is an engine layer, not this.",
      "nodes": [
        "ShaderNodeTexNoise",
        "ShaderNodeMix"
      ],
      "periodM": 0.325,
      "visibleAtM": [
        2.25,
        6.75
      ],
      "honours": [
        "/dimensions/mottleScale",
        "/appearance/fleckContrast"
      ],
      "params": [
        {
          "name": "mottle",
          "min": 0,
          "default": 1.0,
          "max": 1,
          "doc": "mottle amplitude, fraction of the spec fleck contrast maximum"
        }
      ]
    },
    {
      "id": "fibre_roughness",
      "stage": "roughness_breakup",
      "why": "Fibre scatters light in every direction: roughness stays in the spec range, a little lower on loop crests than in the gaps.",
      "nodes": [
        "ShaderNodeMapRange"
      ],
      "visibleAtM": [
        0.675,
        2.25
      ],
      "honours": [
        "/roughness",
        "/metalness"
      ],
      "params": [
        {
          "name": "roughMix",
          "min": 0,
          "default": 1.0,
          "max": 1,
          "doc": "how much loop crest height lowers roughness inside the spec range"
        }
      ]
    },
    {
      "id": "relief_normal",
      "stage": "normal_bump",
      "why": "Loop relief for the normal map: bump distance is a fraction of the level-loop pile height; it fades by mip level, which is correct (no loops are seen beyond about 1 m).",
      "nodes": [
        "ShaderNodeBump"
      ],
      "visibleAtM": [
        0.675
      ],
      "honours": [
        "/dimensions/pileHeight"
      ],
      "params": [
        {
          "name": "loopBump",
          "min": 0,
          "default": 0.4,
          "max": 0.6,
          "doc": "visible loop relief as a fraction of the lower pile height bound (/dimensions/pileHeight)"
        }
      ]
    },
    {
      "id": "sheen_lobe",
      "stage": "roughness_breakup",
      "why": "Nylon loops give a soft grazing sheen (the far floor brightens toward the lights, mz157) without any specular highlight.",
      "nodes": [
        "ShaderNodeBsdfPrincipled"
      ],
      "visibleAtM": [
        6.75
      ],
      "honours": [
        "/sheen",
        "/ior"
      ],
      "params": [
        {
          "name": "sheen",
          "min": 0,
          "default": 0.5,
          "max": 1,
          "doc": "0 = lower, 1 = upper end of the spec sheen weight interval"
        },
        {
          "name": "sheenRoughness",
          "min": 0.2,
          "default": 0.5,
          "max": 1.0,
          "doc": "Principled sheen roughness (assumed; settle by looking at a grazing render)"
        }
      ]
    },
    {
      "id": "damp_variant",
      "stage": "wear",
      "cause": "Persistent dampness of the whole carpet (lore): a uniform wetter variant for arch rooms. Individual blotches are NOT baked, they are engine layers.",
      "why": "Wet fibre is darker and stays matt: the luminance factor of the spec, roughness unchanged.",
      "nodes": [
        "ShaderNodeMix"
      ],
      "visibleAtM": [
        2.25,
        6.75
      ],
      "honours": [
        "/appearance/dampDarkeningFactor"
      ],
      "params": [
        {
          "name": "damp",
          "min": 0,
          "default": 0,
          "max": 1,
          "doc": "0 = dry, 1 = the darker end of the spec damp luminance factor"
        }
      ]
    }
  ]
}
---

# l0_carpet recipe (stage 4)

Element: the Level 0 carpet, tufted level-loop Berber-style broadloom, damp (spec.json, references.md).
Builder: `l0_carpet` (`projects/noclip-protocol/materials/l0_carpet.py`), written from this recipe.
Every number the builder uses is read from `spec.json` (pointers below). The recipe parameters are
dimensionless strengths or seeds, they do not carry dimensions.

## Plan for the engine (read this first)

The hard part is not Blender, it is Roblox: a MaterialVariant is a TILING set of maps (colour, normal,
roughness) at a fixed texture size, and the lore floor is one seamless carpet with no repeat.
So the carpet is split in two.

**(a) The tiling base fibre** (this recipe, the MaterialVariant) carries only what is statistically the
same everywhere: loops, yarn flecks, corn-row lines, a small low-amplitude mottle, roughness, sheen.
Nothing in it reads as a landmark when repeated.

**(b) Everything that must not repeat is an engine layer** (list at the end): large shading patches,
damp blotches, tide marks, traffic lanes, the wall-base line, spots, regional drift. They are NOT baked
into the tile. Each has the asset it needs, for a later generator task.

### Tile size from texel density (the maths)

Texture size 1024 px per tile (assumed engine value; spec `budget.textureSize` is still null).
Row pitch p = 2.54 mm (`/dimensions/rowPitch`). A row needs at least 2 px to exist and 4 px to read as a
rounded loop, so the tile edge must satisfy edge <= 1024 x p / 4.

| Tile edge | mm per texel | px per row pitch (2.54 mm) | px per stitch pitch (3.43 mm) | verdict |
|---|---|---|---|---|
| 1.35 m (the game's studsPerTile 6) | 1.318 | 1.93 | 2.60 | below Nyquist: loops alias, no structure |
| 0.65024 m = 256 rows x p (chosen) | 0.635 | 4.00 | 5.40 | loops read; flecks 1-3 mm = 1.6-4.7 px |
| 0.325 m | 0.317 | 8.0 | 10.8 | loops sharp, but the repeat is every 1.4 studs: too regular |

Chosen: **tile = 256 rows x 2.54 mm = 0.65024 m = 2.8899 studs** (0.65024 / 0.225), 190 stitches of
3.42 mm per row, so both counts are integers and the tile is exactly periodic. Texel density:
1024 / 2.8899 = **354 px per stud**.

On-screen at the sample distances (vertical FOV 70 degrees, 1080 lines: footprint of a pixel = 2 d tan 35 / 1080
= 1.297 mm x d): 3 studs = 0.675 m gives 0.875 mm/px, so a row is 2.9 screen px (loops visible);
10 studs = 2.25 m gives 2.92 mm/px (a row is 0.87 px: mips average the loops away, only the mean tone
and the flecks remain); 30 studs = 6.75 m gives 8.8 mm/px (mottle and sheen only). Loops therefore
read out to about 1 m (row = 2 screen px at d = 0.98 m), which is what real photographs show (spec: no loops
resolved at 640 px). The loop structure lives in the normal map and the cavity shading of the colour map; the
normal map is allowed to average to flat at distance (bake the roughness with slope-variance
compensation so the averaged normals do not make the carpet look glossy: stage 9).

The repeat at 2.89 studs is hidden three ways: (1) all content is stationary (per-loop hashes, flecks, 2
mottle cycles at under 5 percent luminance), no landmark; (2) Roblox `MaterialVariant.MaterialPattern`
= Organic, which breaks up regular tiling: **to verify in Studio** (enum name and whether it applies to a
custom variant are unconfirmed); (3) the non-tiling engine layers below add the large scale variation.
If Studio shows a visible repeat with Organic, fall back to two variants of the same fibre with different
seeds on alternate chunks.

## Layers of the tiling base

### 1 Base albedo: `base_fibre_colour`
ShaderNodeMix between the two linear RGB ends of `/albedo` (dry range, hue a* 3 b* 15 from the lore),
param `albedoMix`. Models one dye lot of brownish-beige fibre. Period: whole field. Reads at 0.675, 2.25, 6.75 m.

### 2 Macro variation: `tonal_mottle`
Periodic 4D noise, 2 cycles per tile (period 0.325 m, inside `/dimensions/mottleScale` 0.2-0.5 m),
amplitude at most the spec fleck contrast maximum (0.15 relative luminance) times `mottle`, default 0.5 => about 0.075.
Models pile lean and dye uptake. Reads at 2.25 and 6.75 m. The 1-3 m shading patches of the spec
(`shadingPatchScale`) are NOT here: they are engine layer E1.

### 3 Micro detail: `pile_loops`, `yarn_flecks`, `cornrow_lean`

Round 1 changes (review-1): loops are rounded domes across the row with only a faint dip between stitches along it (`columnDip`), rows start at random offsets (`rowStagger`), more height jitter; yarn tone also runs in streaks `/dimensions/fleckClusterLength` long along a row (`fleckCluster`), and the cavity darkening follows the across-row profile and is re-centred so it does not lower the mean luminance.
- Rows: 256 per tile along V (rowDirection 0 deg = along U), stitches: 190 per row. Each loop is a dome
  across the row and along it, width 0.8 x row pitch (`/dimensions/loopWidth` 2.03 mm), so there is a
  gap of 0.2 x row pitch between rows. Per-loop height jitter `loopJitter`. Models a tufted level loop.
  Period 2.54 mm across, 3.42 mm along. Reads at 0.675 m only.
- Flecks: each loop gets a hashed luminance factor within +-`/appearance/fleckContrast` x `fleck`, and
  cavity shading `cavity` darkens the gaps. Models flecked multi-colour yarn (mz164). Reads at 0.675 and 2.25 m.
- Corn-rowing: row pairs lean together every `/dimensions/cornrowGroupSpacing` (0.02-0.08 m; the builder picks an
  integer number of rows) with amplitude between the spec limits (`cornrow`). Faint parallel lines, 0.675 m, raking light.

### 4 Roughness break-up: `fibre_roughness`, `sheen_lobe`
Roughness = spec range [0.85, 1.0]: highest in the gaps, lowered by up to the full range on loop crests
(`roughMix`). Metalness `/metalness` = 0. Sheen weight inside `/sheen` by `sheen` (default
mid = 0.15; a grazing render settles it), IOR from `/ior`. Models fibre scatter and grazing nylon sheen with
no highlight. Reads at 6.75 m (grazing) and 0.675 m.

### 5 Normal / bump: `relief_normal`
Bump node on the loop height; distance = `loopBump` x the lower pile height bound (`/dimensions/pileHeight`,
default 0.25 x 2.1 mm = 0.53 mm; the fraction is assumed: how much of the pile is visible relief between crest and gap). Models loop relief. 0.675 m.

### 6 Wear masks: `damp_variant`
Only the uniform wetness variant is in the tile: `damp` multiplies luminance by the spec factor
(`/appearance/dampDarkeningFactor` 0.5-0.7), roughness unchanged (no wet gloss, seen in mz157/159/164).
Used for the arch rooms' deeper-wet variant. Wear marks with a place (stains, lane, line) are engine layers.

## Engine layers (not in the tile; each needs an asset from a later generator task)

| Id | What | Spec values | Delivered as | Asset needed |
|---|---|---|---|---|
| E1 | Large soft shading patches | `shadingPatchScale` 1-3 m, amplitude about 10 percent luminance, no hard edge | Non-tiling world-anchored low-frequency tint texture over the floor (the game already stacks such Textures on `l0.carpet`, studsU 239; keep that mechanism) | Seamless-by-region greyscale tint, 0.05 m per px at 54 m, several variants |
| E2 | Damp blotches | `stainDiameter` 0.2-1 m, edge softness 0.05-0.2 m, luminance x0.5-0.7, no gloss | Decal / overlay part, multiply tint with soft alpha, scattered by the generator with a per-region density | 6-8 blotch alpha cards, 512 px each (about 2 mm/px for a 1 m blotch) |
| E3 | Tide-mark rim | rim 0.01-0.04 m, browner (`wear[3]`) | Part of the E2 card: a thin brownish ring in the alpha edge | Rim channel inside the E2 cards; needs about 4 mm/px |
| E4 | Traffic lanes | `trafficLaneWidth` 0.61 m, greyer and slightly darker, crush not soil | Decal strips along the routes through the wide gaps and corridor centrelines | 2-3 strip tiles, 0.61 m wide, seamlessly repeating along the length |
| E5 | Wall-base filtration line | width 0.02-0.06 m, dark grey, sharp straight edge | Thin decal along partition feet where there is no base | One 0.05 m wide line tile, repeating along its length, 2 mm/px |
| E6 | Spots and rings | 0.2-0.4 m, dark | Small decals, scattered | 4-6 spot cards, 256 px |
| E7 | Regional drift of shade and texture | lore: shifts slowly over the level | Part `Color` tint per region slab (multiplies the colour map) plus a choice between fibre variants (dry, damp) | None (a colour per region); optional second fibre seed |
| E8 | Deeper-wet / sticky variants (arches, red rooms) | lore | Separate MaterialVariants of this recipe: `damp` = 1; red-room tint and coarser loops are a later variant, not this one | Extra variant bakes |

Engine layers E1 to E6 never enter the tile bake, so the stain texture cannot repeat at 2.89 studs.
The game's existing `l0.carpet_stained` / `l0.carpet_deep_wet` variants and stacked Textures are the interim
implementation of E1/E2 and should be replaced by generator output.
