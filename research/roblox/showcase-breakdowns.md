# Showcase breakdowns: realistic Roblox interiors and backrooms builds

What creators actually did, as described in their own posts and videos. Descriptions only; no
assets are copied. Research date 2026-12-14. Most authors never publish exact values; where a
number appears it is quoted from the source. Note the date of each: anything before 2025-07
uses the deprecated `Technology` names (Future = Realistic + PrioritizeLightingQuality).

Honest gap: no strong technical breakdown exists for the two games most often called the most
realistic Roblox backrooms (The Complex / The Complex: Expedition, Backrooms [REDACTED]). Search
found only player discussion. Treat the patterns below as the evidence.

## 1. Official reference build

**Roblox Creator Hub, "Enhance indoor environments"** (updated 2026-12-11)
[link](https://create.roblox.com/docs/tutorials/use-case-tutorials/lighting/enhance-indoor-environments)
- LightingStyle Realistic; room wrapped in 2.5-stud parts so the engine detects indoors.
- EnvironmentDiffuseScale 1, EnvironmentSpecularScale 1 (room has a window and daylight).
- Ambient warmed to 83,70,57; ExposureCompensation 0.5 instead of more Brightness.
- ColorCorrection Contrast 0.05, Saturation 0.1; Atmosphere Density 0.5.
- Practical lights placed in visible sources: desk-lamp SpotLight (Face Bottom, Angle 140,
  Brightness 4, Range 12, shadows on) plus a weak tinted PointLight fill (Range 12); candles as
  PointLights Brightness 0.7 with shadows; a screen glow as SurfaceLight Brightness 2, Range 4.
- Lesson: every light has a visible source; a fill light fakes bounce; exposure, not brightness.

## 2. Backrooms and liminal builds

**"Feedback on Backrooms Build"**, hoven, 2026-07-26
[link](https://devforum.roblox.com/t/feedback-on-backrooms-build/4758691)
- 4K PBR textures and materials (enabled by 2026 4K rendering).
- Selective shadows: only lights and walls that need them. Limited light count.
- Subtle "atmospheric" fill lights on Attachments (shadows off), not invisible parts.
- Reply from another dev: disabling needless shadows and removing ~1,700 parts under 1x1x1
  dropped render time from 40% to 8%; "textures can often achieve effects better than lights".
- Critique received: some areas "a little empty" (but that is the liminal brief).

**"Procedural Generation per pre-made Chunks of the Backrooms level 0"**, 2025-10-31 to 2026-01
[link](https://devforum.roblox.com/t/procedural-generation-per-pre-made-chunks-of-the-backrooms-level-0/4036079)
- 100x100-stud chunks streamed by radius with an LRU cache; low and high graphics modes.
- Lighting/colour rework "for greater realism"; moved from built-in materials to textures for
  realism (small cost); fixed floor texture rotating with chunks.
- VHS and camera effects added; advice received: black frame edges for a handheld feel, rely on
  sound; darken biomes with ColorCorrection (~-0.05 brightness/contrast) and dimmer PointLights
  rather than removing lights.
- Lesson: floor texture orientation must be world-aligned across rotated chunks.

**"Poolrooms Build showcase"**, 2025-09-13
[link](https://devforum.roblox.com/t/poolrooms-build-showcase/3933191)
- Level 0 areas modelled on Kane Pixels' footage; in-game TV-noise screen effect; fog added to
  bright areas so they feel endless. The author **declined a blur** for "low quality" look.

**"Photorealistic backrooms (with poolrooms) game"** (Liminal: Exploration), 2023-05
[link](https://devforum.roblox.com/t/photorealistic-backrooms-with-poolrooms-game/2318438)
- Relied on global light with soft shadows; avoided point/surface fill lights because of their
  specular hot spots; ColorCorrection + Bloom; PBR textures.
- Critique: floor "solid and bland"; too much contrast and too yellow; add transparent dirt and
  grime overlays; add DoF; increase bloom on lights.
- Lesson: the floor is the first thing that betrays a build; yellow overload is a common miss.

**"Need help in lighting for my game"** (realistic Level 0), 2022
[link](https://devforum.roblox.com/t/need-help-in-lighting-for-my-game/2068902)
- A full-ceiling SurfaceLight part lit the ceiling; an upward SpotLight under a fixture lights
  the ceiling locally. Note: Level 0 lights are actually near-white; the yellow comes from
  walls and floor. SurfaceLight shadows reported buggy, SpotLights used instead.

**"Is it possible to make realistic lighting like The Complex: Expedition?"**, 2025-12-01
[link](https://devforum.roblox.com/t/is-it-possible-to-make-realistic-lighting-and-looks-like-in-the-complex-expedition/4109200)
- Fixture setup: invisible sphere ~1 stud under the light panel with PointLight Range 35, plus
  a SurfaceLight in the panel with Angle 180, Range 24.
- High contrast, low saturation, yellow ColorCorrection; DoF; PBR from CG Bookcase / Quixel
  scans; lens flare module; handheld camera shake. "VHS is the most difficult thing since Roblox
  doesn't give us any shader options."

## 3. General realistic interiors

**"Realistic basement interior"**, 2023-09
[link](https://devforum.roblox.com/t/realistic-basement-interior/2591123)
- All assets author-made; lighting and reflections **baked into the textures** ("static lighting
  already in the textures"). Praised as one of the best baked-lighting results on Roblox.
- Critique: roughness needs work; projecting photos is not enough.
- Lesson: baking works for static showcase rooms; for a generated level, bake only local
  contact AO and grime, not directional light.

**"Hyper Realistic Room Showcase"**, 2020-04
[link](https://devforum.roblox.com/t/hyper-realistic-room-showcase/521697)
- Early PBR beta build. Critique: light leaking from wall edges with no visible source looks
  fake; lower OutdoorAmbient.
- Lesson: unexplained light reads as CG.

## 4. Videos

- **RKGAM3ZS, "making game lighting look REALISTIC in roblox"**, 2026-04-29
  [link](https://www.youtube.com/watch?v=kSa8nuRQicE): Realistic + Prioritize on; PBR textures;
  in each lamp a SpotLight + PointLight with shadows, warm colour; hidden low-brightness (~0.4)
  PointLights at corners where light would bounce; ambient matched to room colour; black
  skybox; Atmosphere until corners fade; ColorCorrection warm, slight desaturation; Bloom
  Threshold ~0.6, Size ~1.3; DoF far blur; FOV 50-60; dust particles; letterbox bars.
- **BONES, "Unified lighting Explained"**, ~2025 [link](https://www.youtube.com/watch?v=6zSe8cuBB_I):
  quality settings; comments explain flashing shadows come from overlapping shadow-casting
  lights; fix by shorter ranges or disabling shadows on some lights.
- **DatBoiEle, "How to make a Realistic Backrooms Game"**, 2022-04-24
  [link](https://www.youtube.com/watch?v=WRL8uBsfhyk) (470k views; pre-Unified lighting, watch for
  approach rather than values).
- **"How I made a Found Footage Backrooms video in ROBLOX"** [link](https://www.youtube.com/watch?v=azZbQ7hBwi4)
  (found-footage camera work; not reviewed in detail).

## 5. Patterns that recur

1. **Visible source for every light**, plus a weak shadowless fill to fake bounce.
2. **Selective shadows**; light count kept low; lights on Attachments.
3. **Custom PBR (4K where it shows)** beats built-in materials; floors get criticised first.
4. **Bake contact darkening / grime** into textures; Roblox AO is weak.
5. **Exposure and ambient over raw brightness**; dark-but-not-black corners.
6. **Fog/atmosphere for endlessness** in long spaces.
7. **Grime overlays** (transparent dirt/stain PNGs) to break clean CG surfaces.
8. Restraint with post: builders decline blur; heavy VHS is the most common way realism dies.
9. Yellow overload is the most common Level 0 colour mistake.

## 6. Critic checklist (for comparing our build to these)

- [ ] Would a viewer find a visible source for every lit area?
- [ ] Floor has variation and wear, not one flat tile.
- [ ] Corners and junctions have contact darkening.
- [ ] Not more yellow than the Level 0 reference photo (compare side by side).
- [ ] Long corridors fade, near surfaces stay crisp.
- [ ] Shadowed light count and part count under 1 stud reviewed.

## 7. Builder prompt

> Follow the patterns that worked in published builds: every light has a visible fixture plus an
> optional weak, shadowless fill on an Attachment; shadows only where they read; custom PBR on the
> floor and walls with world-aligned tiling across chunks; grime and contact AO baked or overlaid;
> exposure and a warm-grey ambient instead of brightness; a soft fade on long sightlines. Do not
> add blur or a constant VHS filter. Compare each milestone screenshot side by side with the
> Level 0 reference for colour, contrast and floor detail.
