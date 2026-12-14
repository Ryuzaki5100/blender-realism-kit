# Roblox realism research (index)

Reusable, cited playbooks for building photoreal, immersive interiors in Roblox, written for a
Backrooms Level 0 look (empty office, yellow wallpaper, damp carpet, drop ceiling, fluorescent
troffers, hum) but applicable to any realistic interior. Research date: 2026-12-14. Roblox APIs
change often: each file dates its sources. Re-check anything older than ~6 months before relying
on it.

Each file has: official facts with sources, starting values, common mistakes, performance costs,
a critic checklist and a builder prompt paragraph.

| File | Covers |
|---|---|
| [lighting-future.md](lighting-future.md) | LightingStyle / PrioritizeLightingQuality (Technology is deprecated), troffers (Neon vs SurfaceLight vs emissive mask), starting values, shadow budgets, flicker |
| [materials-pbr.md](materials-pbr.md) | MaterialVariant vs SurfaceAppearance vs Texture/Decal, 4K + texture streaming, OpenGL normals, no channel packing, tint behaviour, StudsPerTile, Organic vs Regular, breaking repetition, distance blur |
| [post-and-atmosphere.md](post-and-atmosphere.md) | Atmosphere indoors (StartDistance), ColorCorrection, Bloom, DoF, Blur, tonemapper, what hides texture detail, tasteful camcorder/VHS |
| [showcase-breakdowns.md](showcase-breakdowns.md) | What published realistic interiors and backrooms builds did, with links and dates; recurring patterns |
| [audio-immersion.md](audio-immersion.md) | Audio API recipe: hum, room tone, carpet footsteps, Acoustic Simulation and AudioReverb |

## Changes since most tutorials were written

- 2025-07-23: Unified Lighting. `Technology` replaced by `LightingStyle` + `PrioritizeLightingQuality` (not scriptable).
- 2025-09: local light Range cap 60 -> 120 studs.
- 2025-12-12: Texture Streaming (automatic mip streaming by importance and memory).
- 2026-01-30: 4K textures render (MeshPart, SurfaceAppearance, Texture, Decal, MaterialVariant).
- 2026-02-12: Emissive masks (SurfaceAppearance, MaterialVariant, TerrainDetail); glow only, no light cast.
- 2026-02-18: AlphaMode for MaterialVariant (Studio beta).
- 2026-09-22: Acoustic Simulation out of beta (occlusion, diffraction, geometry reverb).

## Top rules

1. Every light has a visible fixture; emissive and Neon cast no light, so pair them with a light.
2. LightingStyle Realistic, PrioritizeLightingQuality on, shadows on a few lights only.
3. Lamps near-white 4000 K; the yellow comes from surfaces. Don't stack yellow light, yellow
   materials and yellow grade.
4. Exposure and a warm-grey ambient, not raw Brightness. Roblox AO is weak: bake contact darkening.
5. OpenGL normals, separate roughness/metal maps, part Color white under MaterialVariants.
6. No Blur or strong DoF in gameplay; camcorder effects at the frame edges and over time only.
7. The scene must read correctly with all post effects off and at low graphics quality.
