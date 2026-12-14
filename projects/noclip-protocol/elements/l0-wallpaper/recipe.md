---
{
  "schemaVersion": 1,
  "element": "l0_wallpaper",
  "builder": "printed.wallpaper",
  "base": null,
  "specRef": "spec.json",
  "tileSizeM": 0.53,
  "layers": [
    {
      "id": "printed_pattern",
      "stage": "base_albedo",
      "why": "Printed ink on a cream ground: chain stripe with half-dropped double chevrons, or a quincunx dot lattice, low contrast.",
      "nodes": [
        "numpy signed-distance coverage"
      ],
      "honours": [
        "/dimensions/chevronStripePitch",
        "/dimensions/chevronRepeat",
        "/appearance/colourGround"
      ],
      "params": [
        {
          "name": "chevronStroke",
          "min": 0.004,
          "default": 0.006,
          "max": 0.008
        }
      ],
      "periodM": 0.53
    },
    {
      "id": "roll_seams",
      "stage": "normal_bump",
      "why": "Roll edges every roll width: dark gap under 1 mm, lifted shadowed edge, paste band.",
      "nodes": [
        "numpy"
      ],
      "honours": [
        "/dimensions/rollWidth",
        "/dimensions/seamGapWidth"
      ],
      "params": [
        {
          "name": "seamGapWidth",
          "min": 0.0003,
          "default": 0.0005,
          "max": 0.001
        }
      ],
      "periodM": 0.53
    },
    {
      "id": "emboss_grain",
      "stage": "micro_detail",
      "why": "Paper/vinyl stipple and fibre grain, in height and roughness.",
      "nodes": [
        "numpy gaussian noise"
      ],
      "honours": [
        "/dimensions/embossAmplitude"
      ],
      "params": [
        {
          "name": "embossAmplitude",
          "min": 5e-05,
          "default": 0.0001,
          "max": 0.0002
        }
      ]
    },
    {
      "id": "roughness_breakup",
      "stage": "roughness_breakup",
      "why": "Ink, seams, shadow and paste change gloss; uniform roughness is a CG tell.",
      "nodes": [
        "numpy"
      ],
      "honours": [
        "/roughness"
      ],
      "params": [
        {
          "name": "roughnessBase",
          "min": 0.55,
          "default": 0.7,
          "max": 0.85
        }
      ]
    },
    {
      "id": "age_tone",
      "stage": "wear",
      "why": "Subtle uneven yellowing and per-roll tone; gradients and stains are engine layers.",
      "nodes": [
        "numpy"
      ],
      "honours": [
        "/appearance/yellowAmp"
      ],
      "params": [
        {
          "name": "yellowAmp",
          "min": 0.0,
          "default": 0.02,
          "max": 0.04
        }
      ],
      "cause": "Age: UV, smoke and paste ageing of paper"
    }
  ]
}
---

# l0-wallpaper recipe

Research cited: `research/blender/wallpaper-aged.md` sections 2-4 and the 2026-12-14 addendum (section 7: the key
photo measured; the chevron pattern is vertical chain stripes plus half-dropped double chevrons, NOT nested
chevron lines); `realism-principles.md` sections 4-6 (layer order, roughness, texel density);
`research/roblox/materials-pbr.md` sections 2, 3, 5 (OpenGL normal, separate maps, Regular pattern for printed walls).
Lore: `60-lore/levels/level-0.md` revision 51 (Wikidot), Field description Walls.

Tool: `bin/rk printed build recipe-<pattern>.json --out work/bake/<id> --res N [--set rolls=2]`, then
`bin/rk printed colorize <dir> --palette palette-<pattern>.json`. Every number is a `$spec` pointer into `spec.json`.

| Step | What | Source |
|---|---|---|
| 1 pattern | chevron: 6 chain stripes per roll (88.3 mm), chevron repeat 132.5 mm half-dropped; dots: 8 per row x 16 rows per roll, quincunx | spec chevronStripePitch / chevronRepeat / dot* (measured on oglevel0.jpg, assumed plate size) |
| 2 print | ink 0.2 mm misregistration, +-7 percent density noise, soft edges by coverage | wallpaper-aged s3 |
| 3 rolls | seam on the tile edge on a chain-stripe edge; 2-roll tile: per-roll tone and drop-match error | wallpaper-aged s3 (rolls) |
| 4 seams | gap 0.5 mm, lift up to 0.8 mm on 40 percent of the length, shadow 4 mm, paste band 8 mm, pale core | wallpaper-aged s2-3 |
| 5 emboss | 0.1 mm stipple in height, roughness follows; normal gain 1.5 (documented exaggeration) | wallpaper-aged s2 |
| 6 colour | cream ground linear (0.62,0.55,0.38) Y 0.55; ink about 14 percent darker; palette separate from structure | wallpaper-aged s2 (Y 0.45-0.60, blue suppressed) |

Texel rule (RP s6): 1024 px per 0.53 m = 1,932 px/m (0.518 mm/px); 2048 px per 1.06 m is the same. Chevron stroke 6 mm =
11.6 px, chain diamond 5.5 x 9 mm = 10.6 x 17 px, dot 7 mm = 13.5 px: all above 6 px. Seam gap 0.5 mm is about 1 px (a
line, by coverage). Emboss (1.5 mm = 2.9 px) and grain (below 1 px) are stochastic and average in mips.

Contradiction with the playbook: it suggests yellowing gradients in the tile; a repeating tile cannot hold a gradient, so
only +-2 percent unevenness is baked and the rest is an engine layer (progress.md).
