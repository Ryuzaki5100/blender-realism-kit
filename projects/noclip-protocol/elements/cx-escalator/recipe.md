---
{
  "schemaVersion": 1,
  "element": "cx_escalator",
  "builder": "cx_escalator",
  "base": null,
  "specRef": "spec.json",
  "tileSizeM": null,
  "layers": [
    {
      "id": "alu_tread_base",
      "stage": "base_albedo",
      "why": "Die-cast aluminium tread: bright metal F0 from the spec albedo, tone varies a few percent between pours.",
      "nodes": [
        "ShaderNodeBsdfPrincipled",
        "ShaderNodeMix"
      ],
      "params": [
        {
          "name": "toneVariation",
          "min": 0.0,
          "default": 0.1,
          "max": 0.3
        }
      ],
      "honours": [
        "/albedo"
      ]
    },
    {
      "id": "alu_tread_streaks",
      "stage": "roughness_breakup",
      "why": "Machining and brushing leave fine streaks along the travel direction; roughness follows the spec range.",
      "nodes": [
        "ShaderNodeTexNoise",
        "ShaderNodeMapRange"
      ],
      "params": [
        {
          "name": "streakScale",
          "min": 100,
          "default": 700,
          "max": 1500
        }
      ],
      "honours": [
        "/appearance/aluminiumTreadRoughness"
      ]
    },
    {
      "id": "groove_dust",
      "stage": "wear",
      "why": "Dust and rubber collect in the grooves, so ambient occlusion darkens the base of every rib.",
      "nodes": [
        "ShaderNodeAmbientOcclusion",
        "ShaderNodeMapRange"
      ],
      "params": [
        {
          "name": "dirtAmount",
          "min": 0.0,
          "default": 0.6,
          "max": 0.9
        }
      ],
      "cause": "Dust, lint and rubber from shoes pack into the grooves between the ribs."
    },
    {
      "id": "yellow_paint",
      "stage": "base_albedo",
      "why": "Yellow safety paint, albedo from the spec; clear coat adds the slight sheen of a painted metal.",
      "nodes": [
        "ShaderNodeBsdfPrincipled"
      ],
      "params": [
        {
          "name": "coatWeight",
          "min": 0.0,
          "default": 0.25,
          "max": 0.5
        }
      ],
      "honours": [
        "/appearance/yellowPaintAlbedo"
      ]
    },
    {
      "id": "yellow_edge_wear",
      "stage": "wear",
      "why": "Foot traffic and cleaning wear yellow paint to bare aluminium on convex edges and in patches.",
      "nodes": [
        "ShaderNodeNewGeometry",
        "ShaderNodeTexNoise",
        "ShaderNodeMapRange",
        "ShaderNodeMixShader"
      ],
      "params": [
        {
          "name": "wearThreshold",
          "min": 1.0,
          "default": 1.3,
          "max": 1.6
        }
      ],
      "cause": "Shoes and cleaning scuff the paint off convex edges first."
    },
    {
      "id": "stainless_satin",
      "stage": "micro_detail",
      "why": "Satin stainless (skirt, deck, cladding, guide): metal F0, directional grain from the finishing belt.",
      "nodes": [
        "ShaderNodeBsdfPrincipled",
        "ShaderNodeTexNoise",
        "ShaderNodeBump"
      ],
      "params": [
        {
          "name": "grainBump",
          "min": 0.0,
          "default": 0.15,
          "max": 0.4
        }
      ],
      "honours": [
        "/appearance/stainlessSatinRoughness"
      ]
    },
    {
      "id": "glass_tint",
      "stage": "base_albedo",
      "why": "Tempered glass is clear with a green iron tint that shows in the thickness and edge only.",
      "nodes": [
        "ShaderNodeBsdfPrincipled",
        "ShaderNodeVolumeAbsorption"
      ],
      "params": [
        {
          "name": "absorptionDensity",
          "min": 5.0,
          "default": 18.0,
          "max": 40.0
        }
      ],
      "honours": [
        "/appearance/glassTintGreenAbsorption",
        "/ior"
      ]
    },
    {
      "id": "rubber_handrail",
      "stage": "roughness_breakup",
      "why": "Black handrail polymer: the back is smooth from the rollers, the flanks are matte and finely textured.",
      "nodes": [
        "ShaderNodeBsdfPrincipled",
        "ShaderNodeTexCoord",
        "ShaderNodeMapRange"
      ],
      "params": [
        {
          "name": "flankRoughness",
          "min": 0.5,
          "default": 0.7,
          "max": 0.9
        }
      ],
      "honours": [
        "/appearance/rubberRoughness"
      ]
    },
    {
      "id": "black_abs_newel",
      "stage": "base_albedo",
      "why": "Newel housing in black moulded ABS, semi-gloss, near-black albedo.",
      "nodes": [
        "ShaderNodeBsdfPrincipled"
      ],
      "params": [
        {
          "name": "roughness",
          "min": 0.15,
          "default": 0.3,
          "max": 0.5
        }
      ],
      "honours": [
        "/appearance/newelBlackAlbedo"
      ]
    },
    {
      "id": "bristle_brush",
      "stage": "micro_detail",
      "why": "Skirt brush bristles: black nylon, very fine streaks along the bristle direction, sheen on the tips.",
      "nodes": [
        "ShaderNodeBsdfPrincipled",
        "ShaderNodeTexNoise",
        "ShaderNodeBump"
      ],
      "params": [
        {
          "name": "sheen",
          "min": 0.0,
          "default": 0.4,
          "max": 0.8
        }
      ],
      "honours": [
        "/appearance/brushBristleAlbedo"
      ]
    },
    {
      "id": "galvanised_spangle",
      "stage": "macro_variation",
      "why": "Hot-dip galvanised steel under the truss shows crystalline spangle as tone patches.",
      "nodes": [
        "ShaderNodeTexVoronoi",
        "ShaderNodeMapRange"
      ],
      "params": [
        {
          "name": "spangleScale",
          "min": 4.0,
          "default": 12.0,
          "max": 30.0
        }
      ]
    }
  ]
}
---
# cx-escalator material recipes (procedural Cycles, nodes by type, colours on node inputs)
All in assets/blender/connectors/cx-escalator/cx_common.py (make_materials). Values from spec.json appearance.
- cx.alu_tread: Principled metal, albedo spec albedo[1], roughness spec aluminiumTreadRoughness (noise-driven), streaks along X, AO-driven dust in the grooves.
- cx.yellow_paint / cx.comb_yellow: yellow albedo spec yellowPaintAlbedo (never red), light clearcoat, worn to bare aluminium at convex edges (Pointiness + noise > 1.3), dark dust in crevices.
- cx.stainless_satin / cx.stainless_guide: metal F0 0.6, roughness spec stainlessSatinRoughness, directional streaks, bump.
- cx.alu_cast / cx.floor_plate / cx.alu_extrusion: duller cast and extruded aluminium, heavier dust.
- cx.glass: transmission 1, IOR spec ior, roughness spec glassRoughness, green iron absorption (volume).
- cx.rubber_handrail: black, roughness spec rubberRoughness, back polished (UV V), flanks rougher.
- cx.black_abs: newel albedo spec newelBlackAlbedo, semi-gloss. cx.rubber_guard: matte black. cx.bristle: albedo spec brushBristleAlbedo, sheen, streaked bump.
- cx.galvanised: metal with Voronoi spangle. Floor: kit builder l0_carpet (level config).
