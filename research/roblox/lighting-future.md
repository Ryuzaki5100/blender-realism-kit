# Lighting for a photoreal indoor level (Roblox, late 2026)

Target: Backrooms Level 0 style interior. Empty office, drop ceiling, fluorescent troffers on a
regular grid, no sky, even but slightly sick light, about 300-500 lux at 4000 K.

Research date: 2026-12-14. Roblox lighting APIs changed twice in 2025, so check dates before you
trust a forum post (anything before July 2025 talks about `Technology`, which is now deprecated).

## 1. What the engine has now (official)

| Fact | Source, date |
|---|---|
| `Lighting.Technology` is **deprecated**. It is replaced by `LightingStyle` (Realistic / Soft) plus `PrioritizeLightingQuality` (bool). | [Lighting reference](https://create.roblox.com/docs/reference/engine/classes/Lighting); [Unified Lighting announcement](https://devforum.roblox.com/t/let-there-be-unified-light-unified-lighting-is-fully-live/3401512) (Studio beta 2025-01-21, fully live 2025-07-23) |
| Old to new mapping: Future = Realistic + Prioritize on; ShadowMap = Soft + Prioritize on; Voxel = Soft + Prioritize off. | same announcement |
| Realistic + Prioritize **off** still uses the Future renderer, but with a shorter shading distance: lower-detail lighting starts closer to the player. | same announcement |
| `LightingStyle` and `PrioritizeLightingQuality` are **not scriptable**. Set them in Studio (or in the place file). | same announcement; [devforum report](https://devforum.roblox.com/t/prioritizelightingquality-not-accessible-in-scripts/3826475) |
| Local light `Range` is capped at **120 studs** (was 60 until Sep 2025). Script values above 120 clamp to 120. | [Extended Light Ranges](https://devforum.roblox.com/t/extended-light-ranges-doubling-the-limit-to-120/3954367) (week of 2025-09-22); Lighting ref (`ExtendLightRangeTo120` now unused) |
| `Light.Brightness`: default 1, no documented maximum. Brightness does not extend reach; Range does. | [Light sources guide](https://create.roblox.com/docs/effects/light-sources), [PointLight ref](https://create.roblox.com/docs/reference/engine/classes/PointLight) |
| SurfaceLight emits from a whole face and scales with the part. Angle 0 = straight out, 180 = spread along the surface. Docs list "fluorescent panels" as its use case. | Light sources guide |
| `Ambient` default [0,0,0]: light hue for areas blocked from the sky (indoors). `OutdoorAmbient` default [127,127,127]; it is clamped to be >= Ambient per channel. | Lighting reference (.md) |
| `EnvironmentDiffuseScale` / `EnvironmentSpecularScale`: default 0, range 0-1. Diffuse adds sky-derived ambient; Specular adds reflected environment on smooth surfaces. If you raise Diffuse, lower Ambient to compensate. | Lighting reference |
| `ExposureCompensation`: default 0, range -5..5, stops (1 doubles, -1 halves), applied before tonemapping. | Lighting reference |
| `ShadowSoftness`: default 0.2, 0 hard to 1 soft. Only in shadow-map-capable styles. | Lighting reference |
| Indoor detection: the Realistic style decides "indoors" from enclosing geometry. Wrap rooms in parts **at least 1 stud thick** (the official sample uses 2.5). | [Enhance indoor environments](https://create.roblox.com/docs/tutorials/use-case-tutorials/lighting/enhance-indoor-environments) (updated 2026-12-11) |
| The official indoor tutorial prefers `ExposureCompensation` (0.5) over raising `Brightness`, because Brightness also lifts shadows and goes murky. | same tutorial |
| Shadows are disabled entirely **below graphics quality level 4**; shadow quality drops with quality level automatically. | [Improve performance](https://create.roblox.com/docs/performance-optimization/improve) |
| Known weakness: ambient occlusion in Realistic is minimal and not adjustable (community, unanswered by staff). Bake contact darkening into textures. | Unified Lighting thread replies |

## 2. Troffers: Neon vs SurfaceLight vs emissive mask

- **Neon (and emissive masks) do not light anything.** Neon glows through Bloom only; a dark part
  colour will not glow at all. Emissive masks (live 2026-02-12 on SurfaceAppearance,
  MaterialVariant and TerrainDetail) "behave like Neon": glow, no light cast.
  [Emissive masks announcement](https://devforum.roblox.com/t/emissive-masks-are-now-live-for-published-experiences/4357705),
  [Neon not glowing](https://devforum.roblox.com/t/neon-parts-dont-glow-is-not-the-rendering/3276740).
- So a troffer is **two things**: a visible emitter (the diffuser) and a separate light.
  - Visible diffuser: a SurfaceAppearance/MaterialVariant with a prismatic-lens ColorMap and an
    emissive mask (EmissiveStrength is script-changeable at runtime, so flicker can drive it), or
    a Neon part slightly inset behind a translucent lens mesh. Prefer the emissive mask: Neon
    flattens to a white slab and reads as "Roblox".
  - The light: one **SurfaceLight** on the bottom face of the diffuser (Face = Bottom), Angle
    around 100-140 so it spills sideways onto the upper wall like a real wide-distribution lens.
- Community reports SurfaceLight shadows being buggy and use SpotLight (Face Bottom, Angle ~150)
  instead when shadows matter ([Level 0 thread](https://devforum.roblox.com/t/need-help-in-lighting-for-my-game/2068902)). Test both; pick per look.
- Fake bounce: a weak shadowless PointLight a little below the panel (community setup: invisible
  sphere ~1 stud below the panel, PointLight Range 35; SurfaceLight Angle 180 Range 24)
  [The Complex thread, 2025-12-01](https://devforum.roblox.com/t/is-it-possible-to-make-realistic-lighting-and-looks-like-in-the-complex-expedition/4109200).
  Put lights on **Attachments**, not invisible parts (fewer parts; builder advice
  [2026-07-26](https://devforum.roblox.com/t/feedback-on-backrooms-build/4758691)).
- The ceiling itself must be lit, or the room reads as a black lid with white rectangles. Real
  troffers barely light the ceiling, but real rooms get bounce off carpet and walls. Options:
  low-brightness upward SpotLight under a fixture, or raise `Ambient` slightly warm.

## 3. Numbers that read as office fluorescents

Roblox light Brightness has no physical unit; there is no lux. Treat these as **starting points
to tune by eye against the Level 0 photo**, not conversions.

Real target (for the critic, not the engine): general office lighting is designed around 300-500
lx on the work plane (EN 12464-1 uses 500 lx for writing/typing), lamps 3500-4100 K, troffers on
a ~2.4 m (8 ft) or 1.2 m grid. Convert metres to studs with the project's stud key (this project
pins 0.225 m/stud; Roblox's avatar convention is ~0.28 m/stud).

| Property | Start value | Why |
|---|---|---|
| LightingStyle | Realistic | per-pixel lights, shadows, PBR specular |
| PrioritizeLightingQuality | true | keep shadows/shaders close as quality drops |
| Lighting.Brightness | 0-1 (sun does not reach indoors anyway) | no sky |
| ClockTime | 0 (night) or GlobalShadows on with a closed ceiling | prevents sky leaks through seams |
| Ambient | warm dim, e.g. RGB 40-60, 36-52, 20-30 | AO is weak, a small warm floor keeps corners from pure black; Level 0 is "bright as hell", not a horror cave |
| OutdoorAmbient | equal to Ambient | no "outdoors" in Level 0; avoids seams where indoor detection fails |
| EnvironmentDiffuseScale | 0-0.2 | sky-derived ambient is wrong colour for a sealed room; use a black/neutral Sky if > 0 |
| EnvironmentSpecularScale | 0.3-0.6 | some sheen on wallpaper/vinyl; 1 makes damp carpet look plastic |
| ExposureCompensation | +0.3 to +0.8 | brighten the whole frame without lifting shadows |
| ShadowSoftness | 0.3-0.5 | diffusers are big area sources: soft shadows |
| Troffer SurfaceLight | Brightness 1-2, Range 16-24 studs, Angle 110-140, Color 4000 K ≈ RGB(255, 209, 163) | overlapping pools at 2-3 panel spacing |
| Troffer Shadows | on for 1 in 3-4 fixtures near the player, off elsewhere | shadow budget (see §4) |
| Fill PointLight (optional) | Brightness 0.2-0.5, Range 20-35, Shadows off | fake bounce |

Colour note: in Level 0 the lights are close to white; the yellow comes from walls and carpet
bouncing ([Level 0 thread](https://devforum.roblox.com/t/need-help-in-lighting-for-my-game/2068902)).
Keep the lamp colour neutral-cool (4000 K) and let materials and a mild ColorCorrection tint carry
the yellow. A yellow lamp plus yellow walls plus yellow grade turns into mustard.

## 4. Budgets and performance

- No official light count cap. Shadow-casting lights are the cost. Community rules of thumb:
  5-8 shadowed lights for broad device support, ~16 on screen as an upper bound
  ([performance thread](https://devforum.roblox.com/t/very-poor-performance-with-future-lighting-technology/1439704)). Staff: Future/Realistic "remains an expensive technology".
- Official mitigations ([Improve performance](https://create.roblox.com/docs/performance-optimization/improve)):
  `Light.Shadows = false` where not needed; `CastShadow = false` on small parts; limit Range and
  Angle; fewer lights; disable lights outside a radius or room by room. Profile with
  MicroProfiler scopes `computeLightingPerform`, `LightGridCPU`, `ShadowMapSystem`.
- Overlapping shadow-casting lights cause flashing/stacked shadows: lower ranges so pools barely
  overlap, or turn shadows off on alternates ([BONES, Unified Lighting explained](https://www.youtube.com/watch?v=6zSe8cuBB_I), comments).
- A real report: turning off shadows on unneeded lights and deleting ~1,700 sub-1-stud parts cut
  render time from 40% to 8% ([2026-07 backrooms build](https://devforum.roblox.com/t/feedback-on-backrooms-build/4758691)).
- For an endless generated level: one light pool per troffer, enable lights only within ~80-120
  studs of the camera, shadows only within ~40-60 studs. Do the culling in one client script.

## 5. Flicker done well

- Official pattern: a `NumberSequence` attribute `BrightnessCurve` + `LoopDuration`, evaluated on
  `Heartbeat`, multiplying the light Brightness **and** the emitter's visible brightness (bulb
  colour / emissive strength / beam) together
  ([Create flickering lights](https://create.roblox.com/docs/tutorials/use-case-tutorials/lighting/create-flickering-lights)).
- Make it fluorescent, not candle: real failing tubes **stutter on/off in bursts** (several fast
  20-80 ms drops, a pause of seconds, sometimes a slow re-strike with the ends glowing first),
  not a smooth sine. Drive the troffer's emissive and its light from the same value, and dip the
  hum audio too.
- Randomise per fixture (seeded by grid position so it is deterministic) and never in lockstep;
  run all flicker from **one** client script, not one script per light
  ([flicker thread](https://devforum.roblox.com/t/looking-for-help-on-this-flickering-light-beginner-project/4013458)).
- Few fixtures flicker. One per region reads as a signal; many reads as a disco.
- Toggling `Shadows` or `Enabled` every frame is costly; animate Brightness instead.

## 6. Common mistakes

1. Setting `Technology` from old tutorials (deprecated; set LightingStyle instead).
2. Relying on Neon/emissive to light the room (they light nothing).
3. Pure black Ambient indoors with weak AO: everything outside a pool becomes void.
4. Raising `Lighting.Brightness` to brighten an interior (lifts shadows, murky) instead of
   ExposureCompensation.
5. Every troffer casting shadows (cost, stacked flickering shadows).
6. Thin (<1 stud) or gapped walls/ceilings: indoor detection fails, sky light and specular leak.
7. Yellow light + yellow walls + yellow grade.
8. Range set above 120 expecting more reach.
9. Expecting players on low quality to see shadows (off below level 4): the level must still
   read without them.

## 7. Critic checklist

- [ ] LightingStyle = Realistic, PrioritizeLightingQuality = true (Studio-set, not scripted).
- [ ] No light Range > 120; troffer pools overlap slightly, no dark band between fixtures at eye height.
- [ ] Every visible diffuser has a matching light, and every light comes from a visible fixture.
- [ ] Ceiling tiles between troffers are lit (not black).
- [ ] Shadowed lights on screen <= 8 on default settings; count measured, not guessed.
- [ ] Walls/ceilings >= 1 stud thick, no seams; no sky visible or reflected.
- [ ] Lamp colour near 4000 K; yellow comes from surfaces.
- [ ] Image at graphics quality 1, 4 and 10 compared: level still reads at 1.
- [ ] Flicker: deterministic, rare, bursty, drives emitter + light + hum together.
- [ ] MicroProfiler `ShadowMapSystem` checked in a dense spot.

## 8. Builder prompt

> Set Lighting.LightingStyle = Realistic and PrioritizeLightingQuality = true in Studio. Make the
> level a sealed box: walls and ceiling at least 1 stud thick, ClockTime 0, Ambient = OutdoorAmbient
> = a dim warm grey, EnvironmentDiffuseScale <= 0.2, EnvironmentSpecularScale ~0.4,
> ExposureCompensation ~0.5, ShadowSoftness ~0.4. Build each troffer as a lens mesh with an
> emissive-mask SurfaceAppearance plus one SurfaceLight (Face Bottom, Angle ~120, Range 16-24,
> Brightness 1-2, Color 255,209,163). Shadows on only for about one fixture in four, and only near
> the player; a client script enables lights within ~100 studs and shadows within ~50. Tune by
> comparing a screenshot to the Level 0 reference, not by numbers alone. Flicker is rare, bursty,
> seeded by grid position and drives light, emissive and hum together from one script.
