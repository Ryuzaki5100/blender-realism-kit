---
{
  "schemaVersion": 1,
  "element": "cx_elevator",
  "builder": "cx_elevator",
  "base": null,
  "specRef": "spec.json",
  "tileSizeM": null,
  "layers": [
    {
      "id": "stainless_base",
      "stage": "base_albedo",
      "why": "Austenitic stainless 304 has one bare-metal reflectance; base colour from the PhysicallyBased stainless record, metallic 1, no tint added for the room (the yellow comes from the light and the neighbours).",
      "nodes": ["ShaderNodeBsdfPrincipled"],
      "honours": ["/albedo", "/metalness"],
      "visibleAtM": [0.5, 2.0],
      "params": [{"name": "tintRgbMean", "min": 0.55, "default": 0.64, "max": 0.75}]
    },
    {
      "id": "grain_roughness",
      "stage": "roughness_breakup",
      "why": "A #4 satin finish is a belt-ground grain: scratches about 0.1 mm wide and several centimetres long all running one way. A noise stretched along the grain axis in Object space (about 1 mm across, 6 cm along) varies roughness between 0.30 and 0.46, plus a second finer grain; the anisotropy tangent follows the grain, so highlights stretch across it.",
      "nodes": ["ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeTangent"],
      "periodM": 0.06,
      "honours": ["/roughness"],
      "visibleAtM": [0.5, 1.0],
      "params": [{"name": "roughLow", "min": 0.2, "default": 0.30, "max": 0.4}, {"name": "roughHigh", "min": 0.4, "default": 0.46, "max": 0.6}, {"name": "anisotropy", "min": 0.0, "default": 0.35, "max": 0.7}]
    },
    {
      "id": "grain_bump",
      "stage": "normal_bump",
      "why": "The grain is also relief: a micro-scratch bump of 0.3 mm distance at low strength, so grazing light catches the lines.",
      "nodes": ["ShaderNodeBump", "ShaderNodeTexNoise"],
      "visibleAtM": [0.5],
      "params": [{"name": "bumpStrength", "min": 0.0, "default": 0.12, "max": 0.4}]
    },
    {
      "id": "touch_marks",
      "stage": "wear",
      "cause": "Hands and cleaning cloths: hands leave oily films on stainless at COP height and on the handrail; the film raises local roughness a few hundredths in patches 0.1 to 0.3 m across.",
      "why": "Low-frequency roughness patches (a noise at 0.22 m) add up to 0.07 roughness where fingers rest. Never a colour stain.",
      "nodes": ["ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMath"],
      "periodM": 0.22,
      "visibleAtM": [0.5, 1.0],
      "params": [{"name": "patchRoughAdd", "min": 0.0, "default": 0.07, "max": 0.15}]
    }
  ]
}
---

# cx-elevator recipe

Stage 4 for the metal that dominates the car (satin stainless #4). The other materials are flat or baked:
the car floor is the level's carpet (baked maps of the kit element l0-carpet), the landing wall is the level's
wallpaper (l0-wallpaper chevron-1024), the car and hall ceiling tiles are l0-ceiling-tile (tile-1024), and the rest
are small procedural materials in `assets/blender/connectors/cx-elevator/cxlib.py` (laminate, black enamel, rubber,
anodised aluminium, black glass, amber LED, ring plastic, cast iron, galvanised steel, block wall, concrete).
Research and every number's source: `~/blender-realism-kit/research/blender/elevator-car.md`, `spec.json`,
`provenance.json`, `observations.md`.

Not baked: this element is geometry first; no map set is exported or uploaded. Colour is never red, no stains,
no rust (owner rule: nothing may read as blood).
