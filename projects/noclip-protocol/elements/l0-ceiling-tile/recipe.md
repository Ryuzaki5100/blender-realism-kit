---
{
  "schemaVersion": 1,
  "element": "l0_ceiling_tile",
  "builder": "printed.ceiling_tile",
  "base": null,
  "specRef": "spec.json",
  "tileSizeM": 0.6096,
  "layers": [
    {
      "id": "tile_and_grid",
      "stage": "base_albedo",
      "why": "Painted mineral-fibre tile in a white T-bar: half a tee on each edge, tee proud 0.7 mm with rounded edge and contact shadow.",
      "nodes": [
        "numpy signed-distance coverage"
      ],
      "honours": [
        "/dimensions/moduleWidth",
        "/dimensions/gridFaceWidth",
        "/dimensions/gridProud"
      ],
      "params": [
        {
          "name": "gridProud",
          "min": 0.0005,
          "default": 0.0007,
          "max": 0.001
        }
      ],
      "periodM": 0.6096
    },
    {
      "id": "fissures",
      "stage": "normal_bump",
      "why": "Short irregular worm fissures (2-15 mm, 0.7-2.2 mm wide) and pinholes, non-directional.",
      "nodes": [
        "numpy capsule worms"
      ],
      "honours": [
        "/dimensions/fissureLength",
        "/appearance/fissureCoverage"
      ],
      "params": [
        {
          "name": "fissureCoverage",
          "min": 0.1,
          "default": 0.175,
          "max": 0.25
        }
      ]
    },
    {
      "id": "roughness_gloss",
      "stage": "roughness_breakup",
      "why": "Matt tile (0.9) against satin enamel tee (0.38): the gloss change reads the edge.",
      "nodes": [
        "numpy"
      ],
      "honours": [
        "/roughness"
      ],
      "params": [
        {
          "name": "roughnessGrid",
          "min": 0.3,
          "default": 0.38,
          "max": 0.45
        }
      ]
    },
    {
      "id": "vent_variant",
      "stage": "micro_detail",
      "why": "Square louvred return grille, dark slots, painted frame.",
      "nodes": [
        "numpy"
      ],
      "honours": [
        "/dimensions/ventSize"
      ],
      "params": [
        {
          "name": "ventSize",
          "min": 0.3,
          "default": 0.4064,
          "max": 0.5
        }
      ]
    },
    {
      "id": "age_tone",
      "stage": "wear",
      "why": "Yellowed off-white tile; sag, stains and replaced tiles are engine layers.",
      "nodes": [
        "numpy"
      ],
      "honours": [
        "/appearance/mottleAmp"
      ],
      "params": [
        {
          "name": "mottleAmp",
          "min": 0.0,
          "default": 0.02,
          "max": 0.04
        }
      ],
      "cause": "Age and humidity of mineral fibre"
    }
  ]
}
---

# l0-ceiling-tile recipe

Research cited: `research/blender/ceiling-tiles-tbar.md` sections 2-4 and the 2026-12-14 addendum (section 7);
`realism-principles.md` sections 3, 5, 6; `research/roblox/materials-pbr.md` sections 2, 5, 6 (Regular pattern for the
grid; variation by part Color and rotation). Lore: `60-lore/levels/level-0.md` revision 51 (Wikidot), Field description Ceiling.

Tool: `bin/rk printed build recipe.json --out work/bake/tile-1024 --res 1024`, `colorize ... --palette palette.json`;
vent variant: add `--stem l0_ceiling_tile_vent --set vent.enabled=true`.

| Step | What | Source |
|---|---|---|
| 1 module | 0.6096 m texture, tee face 23.8 mm centred on every edge (half per side), 40 px at 1024 | Armstrong Cortega / Prelude data sheets |
| 2 tee | proud 0.7 mm, 1 mm rounded edge, satin 0.38; 3 mm contact shadow and 1.5 mm reveal on the tile | ceiling-tiles-tbar s2-3 |
| 3 fissures | worm capsules (random walk, tapered) 2-15 mm skewed short, 0.7-2.2 mm wide, depth 0.5-2 mm; target 17.5 percent area; MEASURED coverage in the manifest | ceiling-tiles-tbar s2 ([MEM], assumed) |
| 4 pinholes | 0.75 per cm2, 1-1.5 mm | same |
| 5 colour | tile linear (0.68,0.64,0.50) Y 0.64 aged; grid (0.80,0.79,0.75) Y 0.79; fissure darkening 0.26 | ceiling-tiles-tbar s2 (LR 0.80 new, 0.55-0.70 aged) |
| 6 vent | 16 in louvred grille, 6 mm slots at 14 mm, 15 mm frame | assumed (lore: 'square air-return vents') |

Texel rule: 1024 px per 0.6096 m = 1,680 px/m (2048: 3,360). Tee face 40 px; fissure widths 1.2-3.7 px and pinholes about 2-2.5 px are
BELOW 6 px: stochastic texture, averaged by mips, not repeating shapes. Tee rounding (1 mm, 1.7 px) lives in the normal map.
