# Materials and PBR in Roblox (late 2026)

For: yellow wallpaper, damp office carpet, drop-ceiling tiles, troffer lenses, baseboards. Research
date 2026-12-14. Texture limits changed in 2026 (texture streaming, 4K); older forum answers saying
"Roblox caps at 1024" are out of date.

## 1. Which container to use

| Container | Use it for | Key facts |
|---|---|---|
| **MaterialVariant** (in MaterialService) | Tiling surfaces on parts and terrain: wallpaper, carpet, ceiling tile | Reusable, tileable; has `StudsPerTile` and `Pattern`; only it carries physical properties; can override a base material place-wide; parts store the variant **name**, so swapping a same-named variant restyles the place ([Materials guide](https://create.roblox.com/docs/parts/materials)) |
| **SurfaceAppearance** (under a MeshPart) | Unique UV-mapped meshes: troffer, baseboard, outlet, door, props, wall panels with baked grime | Color/Normal/Roughness/Metalness + emissive mask; `Color` tint multiplies the ColorMap at no cost; properties mostly **not changeable at runtime** (pre-processing) ([SurfaceAppearance guide](https://create.roblox.com/docs/art/modeling/surface-appearance)) |
| **Texture** / **Decal** | Overlays on part faces: macro dirt, water stains, a seam strip | Texture tiles (StudsPerTileU/V, OffsetStudsU/V); Decal stretches once. Colour only, no PBR maps, no emissive. Do not batch well: each adds draw calls ([Improve performance](https://create.roblox.com/docs/performance-optimization/improve); [emissive post](https://devforum.roblox.com/t/emissive-masks-are-now-live-for-published-experiences/4357705)) |

Base material shaders differ from MaterialVariant shaders: you cannot make a variant that looks
exactly like a built-in material (Materials guide).

## 2. Texture size: what the engine really uses

- **4K (4096²) renders** for MeshPart, SurfaceAppearance, Texture, Decal and **MaterialVariant**
  since 2026-01-30 (published experiences). Uploads up to 8K are stored and transcoded to 4K.
  [4k Texture Rendering](https://devforum.roblox.com/t/4k-texture-rendering/4316229).
- It rides on **Texture Streaming** (announced 2025-12-12, on by default, no setting): the engine
  loads mips per object from importance (distance, screen footprint) and the device memory
  budget, trims mips above "ideal" on unimportant objects first. 4K is **disabled on Android
  devices under 3.5 GB**. [Introducing Texture Streaming](https://devforum.roblox.com/t/introducing-texture-streaming/4144855).
- Built-in base materials stream but did not have 4K yet as of that post.
- Texture memory is by pixel count, not file size: 1024² = 4x the memory of 512². Images are
  transcoded to a fixed format, so a smaller PNG saves nothing in VRAM ([Improve performance](https://create.roblox.com/docs/performance-optimization/improve)).
- Official sizing hint: 256² for 5x5-stud objects, 512² for 10x10, 1024² for 20x20
  ([Texture specifications](https://create.roblox.com/docs/art/modeling/texture-specifications)).
  That is ~51 px/stud. For a first-person carpet seen at 1-3 m, aim higher on the floor.
- Streaming works best with **near-uniform texel density** across a mesh; atlases stream at the
  mip any one texture in them needs, so unique, unbatched textures stream better.
- Practical choice: tiling MaterialVariants at 2048² (4K only for the hero floor if a device
  test shows a gain); props 1024²; small props 512².

## 3. Map conventions

- Normal maps: **OpenGL, tangent space** only (Y+ / green up). Flat = RGB 127,127,255. Byte 0 and
  255 map to -1 and +1.016. Blender bakes OpenGL by default; Substance/Unreal assets are DirectX:
  **invert green**. (SurfaceAppearance guide; [MaterialVariant ref](https://create.roblox.com/docs/reference/engine/classes/MaterialVariant)).
- Roughness and metalness: separate single-channel greyscale images (8-bit). **No channel
  packing** (no ORM): each map is its own asset ([Texture specifications](https://create.roblox.com/docs/art/modeling/texture-specifications)).
  Metalness workflow only; metalness is 0 for everything in Level 0 except fixture frames/vents.
- Roughness black = smooth. Fresnel can give unexpected sheen at grazing angles; the docs suggest
  adding ~0.1 roughness to compensate. Carpet roughness 0.85-1.0, wallpaper 0.6-0.8, ceiling
  tile 0.9+, wet patch 0.3-0.5.
- ColorMap: no baked lighting (it looks wrong under PBR lighting) **except** contact AO, which
  Roblox's Realistic style barely provides. Bake a mild AO into ColorMap of meshes (baseboard
  shadows, tile grid crevices).
- MaterialVariant ColorMap alpha is ignored by default (`AlphaMode` Opaque). `AlphaMode`
  (Overlay / TintMask / Transparency) came to MaterialVariant as a Studio beta on 2026-02-18
  ([announcement](https://devforum.roblox.com/t/studio-beta-introducing-alpha-mode-to-materialvariant/4406303)); only Opaque is free, Transparency needs care.
- Emissive masks (2026-02-12): `EmissiveMaskContent` (red channel used), `EmissiveStrength`,
  `EmissiveTint`, scriptable at runtime, on SurfaceAppearance, MaterialVariant, TerrainDetail.
  Not on Decals. Glow comes from ColorMap colour: a black ColorMap stays black.

## 4. Colour tint behaviour

- SurfaceAppearance: result = texel x `SurfaceAppearance.Color`. Near-white greyscale maps tint
  best. Free in performance; reuse one map with tints to save memory.
- MaterialVariant on a part: the part Color multiplies the ColorMap (community-documented; a
  non-white texture can only get darker). **Keep part Color white (255,255,255)** for variants
  authored with their real colour, or author a near-white map and tint by part colour for cheap
  variation ([coloring variants thread](https://devforum.roblox.com/t/coloring-material-variants/2711738)).
- Variation without new textures: tint individual wall panels 2-5% apart in value and hue. This
  is one of the cheapest anti-repetition tools available.

## 5. StudsPerTile and Pattern

- `StudsPerTile`: larger = bigger texture on the surface. Set it from the real-world size the
  texture covers: a 2048² carpet scan of 1.0 m at 0.225 m/stud = 4.44 studs per tile.
- `MaterialPattern.Regular`: "ordered pattern, usually man-made, like brick or wood planks" (plain
  tiling). `Organic`: "less repetition, like stone or dirt": the engine breaks up the tiling
  ([enum ref](https://create.roblox.com/docs/reference/engine/enums/MaterialPattern)).
  Use **Organic for carpet and stained plaster**, **Regular for the chevron/striped wallpaper and
  ceiling tile grids** (Organic will scramble a repeating print).
- TerrainDetail lets terrain faces (top/side/bottom) have their own maps, StudsPerTile and Pattern.

## 6. Breaking visible repetition

Ordered by cost:
1. Organic pattern on non-printed surfaces.
2. Per-panel part Color jitter (2-5%).
3. Larger tile with variation baked in: one 4 m carpet tile beats a 1 m tile repeated 16x.
4. Macro overlays: a few large `Texture` instances (dirt gradients, water stains, sun-fade at
   1/10 the frequency) with high StudsPerTile, low opacity, different offset per chunk.
   Watch draw calls: overlays don't batch.
5. Unique-UV wall meshes (SurfaceAppearance) with baked grime at the bottom 30 cm, around outlets
   and below the ceiling line; reuse the mesh, vary by rotation and mirror.
6. Hero decals (damp stain, scuff path along a corridor) placed sparsely by the generator.
7. Geometry breaks: baseboards, outlets, column wraps, vents, the occasional lifted carpet seam.

The generator should seed variation by position so chunks are deterministic.

## 7. Distance and blur

- Mips are chosen per object by streaming; distant surfaces use smaller mips, which is correct.
  Under memory pressure, unimportant objects drop below ideal. Some players report textures stuck
  blurry for a session, and Studio sometimes loads low mips (~1 in 3 playtests reported)
  ([mobile report](https://devforum.roblox.com/t/surface-appearance-loads-inconsistently-on-mobile-and-often-displays-at-very-low-quality-even-if-the-phone-allows-it/4530853), [Studio report](https://devforum.roblox.com/t/the-quality-displayed-for-materials-in-studio-has-a-chance-to-be-extremely-low-and-blurry/4343685)).
  Before judging a material, wait for streaming and re-check.
- Very fine high-frequency detail (carpet loops) shimmers or greys out at distance. Put the
  carpet's character at two scales: loop detail in the normal map, and mid-scale value variation
  (wear paths, damp blotches) in the ColorMap that survives low mips.
- Post-process blur, DepthOfField and heavy camcorder filters erase exactly this mid-scale detail
  (see post-and-atmosphere.md).

## 8. Common mistakes

1. Uploading DirectX normal maps (bumps look inverted under the troffers).
2. Packing roughness/metal/AO into one RGB image.
3. Part Color left at default grey on a MaterialVariant: the whole level goes dull and dark.
4. Organic pattern on wallpaper with a printed motif.
5. ColorMap with baked directional light and shadows.
6. Hundreds of small Decals for variation (draw calls).
7. Re-uploading the same image as different assets (loads into memory multiple times).
8. Judging texture sharpness in Studio before streaming catches up.

## 9. Critic checklist

- [ ] Tiling surfaces use MaterialVariant; unique meshes use SurfaceAppearance.
- [ ] Normal maps OpenGL (bumps catch light from above under a troffer).
- [ ] StudsPerTile derived from real-world texture size and the stud key; carpet loops ~1 cm.
- [ ] Part Color white (or intentional jitter) on variant surfaces.
- [ ] No obvious tile grid visible at 10-20 m down a corridor.
- [ ] Carpet reads as carpet at 1 m (normal detail) and at 15 m (value variation).
- [ ] Roughness: carpet near 1, wet areas visibly lower; no plastic sheen on fabric.
- [ ] Texture memory in Developer Console reasonable on a low device; no 4K on small props.
- [ ] Overlay/decal count per chunk counted.

## 10. Builder prompt

> Author wallpaper, carpet and ceiling as MaterialVariants (2048², OpenGL normals, separate
> roughness, metalness 0), StudsPerTile from the real size of the scan using the project's stud
> key. Pattern Organic for carpet, Regular for wallpaper and ceiling grid. Keep part Color white,
> then jitter 2-5% per wall panel by seeded position. Fixtures, baseboards and outlets are
> MeshParts with SurfaceAppearance at 512-1024², with mild contact AO baked into the ColorMap.
> Add a few large low-opacity Texture overlays per chunk for stains and wear, not many small
> decals. Check the result in first person at 1 m and 15 m after textures stream in.
