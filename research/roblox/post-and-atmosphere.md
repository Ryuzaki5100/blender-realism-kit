# Post-processing and atmosphere for a realistic interior (Roblox, late 2026)

Research date 2026-12-14. Roblox has no custom screen shaders. The built-in set is: Atmosphere,
ColorCorrectionEffect, BloomEffect, BlurEffect, DepthOfFieldEffect, SunRaysEffect and
ColorGradingEffect (tonemapper preset). Anything else (VHS, chromatic aberration, lens
distortion) is faked with UI overlays, ViewportFrames, geometry around the camera or
EditableImage, all with real costs.
Official overview: [Post-processing effects](https://create.roblox.com/docs/environment/post-processing-effects),
[Atmosphere](https://create.roblox.com/docs/environment/atmosphere).

## 1. Effect reference (official facts)

| Effect | Properties that matter | Facts |
|---|---|---|
| Atmosphere | Density, Offset, Color, Decay, Glare, Haze, **StartDistance** | Density = particles in air, obscures distant objects; StartDistance (studs, default 0) is where fog begins; Glare needs Haze > 0; Decay needs Haze and Glare > 0. Hides legacy Fog properties when present. [ref](https://create.roblox.com/docs/reference/engine/classes/Atmosphere) |
| ColorCorrectionEffect | Brightness (-1 black..1 white), Contrast (0 = none), Saturation (-1 grey..), TintColor (multiplicative per channel) | [ref](https://create.roblox.com/docs/reference/engine/classes/ColorCorrectionEffect) |
| BloomEffect | Intensity, Size (pixels; 0 = no bleed), Threshold (1 = only pure white blooms; 0 = everything) | Neon and emissive glow depend on it. [ref](https://create.roblox.com/docs/reference/engine/classes/BloomEffect) |
| BlurEffect | Size (pixels) | Gaussian blur of the whole 3D view; only the largest Size among active blurs applies. [ref](https://create.roblox.com/docs/reference/engine/classes/BlurEffect) |
| DepthOfFieldEffect | FocusDistance, InFocusRadius (studs), NearIntensity, FarIntensity | Renders differently on low-end / low quality. Parent to Lighting or CurrentCamera. [ref](https://create.roblox.com/docs/reference/engine/classes/DepthOfFieldEffect) |
| SunRaysEffect | Intensity, Spread | Needs a visible sun. Useless in a sealed level. |
| ColorGradingEffect | TonemapperPreset Default / Retro | Retro = pre-2019 flatter look. Keep Default for realism. |

Some effects only show at the highest Studio editor quality level (docs note): judge looks at
max quality and at low quality.

## 2. Atmosphere indoors

Atmosphere was designed for skies, but its distance fog is the main tool for long sightlines in a
sealed level:

- Without it, a 100+ stud corridor ends in a crisp, CG-looking vanishing point. With a little
  density, far troffers soften and the space reads as larger and hazier (dust, humidity).
- Use **StartDistance** (newer property) to keep the first 20-40 studs completely clear, so the
  carpet and wallpaper near the player keep their detail. Density low (0.2-0.35), Offset 0, Haze
  0 (no horizon in a room), Glare 0.
- Atmosphere Color = a desaturated warm beige close to the average wall colour, so the far end
  fades into "more yellow room", not into grey or blue sky.
- Use a dark or neutral Sky. If `EnvironmentDiffuseScale` > 0, the sky colours the interior.
- Community recipe for realistic interiors: black skybox, tweak Atmosphere "until the corners get
  a slight fade" ([RKGAM3ZS, 2026-04-29](https://www.youtube.com/watch?v=kSa8nuRQicE)).
- The official indoor tutorial uses Density 0.5, but it has a window and daylight; a sealed
  Level 0 wants less.

## 3. Recipes seen in realistic builds

Official indoor tutorial (2026-12-11): ColorCorrection Contrast 0.05, Saturation 0.1;
ExposureCompensation 0.5; Atmosphere Density 0.5
([Enhance indoor environments](https://create.roblox.com/docs/tutorials/use-case-tutorials/lighting/enhance-indoor-environments)).

Community realistic-lighting video (2026-04-29): ColorCorrection warm tint, slight desaturation;
Bloom Threshold ~0.6, Size ~1.3+; custom DepthOfField with FocusDistance 0 and a soft far blur;
camera FOV 50-60; dust particles; black bars UI
([video](https://www.youtube.com/watch?v=kSa8nuRQicE)).

The Complex-style thread (2025-12): high contrast, low saturation, a yellow ColorCorrection tint,
DepthOfField, camera shake, lens flares
([thread](https://devforum.roblox.com/t/is-it-possible-to-make-realistic-lighting-and-looks-like-in-the-complex-expedition/4109200)).

Backrooms generator (2025-10 to 2026-01): darker biomes by ColorCorrection Brightness/Contrast
about -0.05 and dimmer PointLights rather than deleting lights; VHS + camera effects
([thread](https://devforum.roblox.com/t/procedural-generation-per-pre-made-chunks-of-the-backrooms-level-0/4036079)).

Starting stack for Level 0 (tune against the reference photo):

| Effect | Start |
|---|---|
| ColorCorrection | Brightness 0, Contrast 0.05-0.12, Saturation -0.05 to 0.05, TintColor RGB(255, 250, 232) (barely warm) |
| Bloom | Intensity 0.3-0.6, Size 18-28, Threshold 0.9-1.2 (only lenses bloom; > 1 keeps walls from glowing) |
| DepthOfField | Off for gameplay; or FarIntensity <= 0.1, FocusDistance 30-50, InFocusRadius 40+ |
| Blur | Off. Only for menus or a short "dizzy" pulse (Size 2-6) |
| Atmosphere | Density 0.2-0.35, Offset 0, Haze 0, Glare 0, StartDistance 30, Color ~ wall average desaturated |
| ColorGrading | Default tonemapper |

## 4. What hides texture detail (our playtest: camcorder filter + blur erased the carpet)

Mechanisms that erase mid-scale and fine detail:
- **BlurEffect**: any Size > ~2 px removes carpet loops and wallpaper print at all distances.
  It is a full-screen blur, there is no "slight" version that keeps material detail.
- **DepthOfField near/far intensity** set high, or focus at 0 with small InFocusRadius: the
  floor 2 m in front of the camera is already out of focus.
- **Low contrast + desaturation + strong tint**: the carpet's value variation (its main read at
  distance) collapses into one flat colour.
- **Bloom with low Threshold**: walls and carpet glow, veiling glare flattens everything.
- **Full-screen overlays** (noise, scanlines, vignette PNGs) with too little transparency lower
  contrast across the whole frame.
- **Heavy Atmosphere** without StartDistance.
- Low graphics quality (fewer mips, no shadows): test it, don't design for it.

Rule: the camcorder look must be **additive at the edges and over time** (grain, a vignette,
occasional tracking glitches), never a constant blur over the centre of the frame.

## 5. Camcorder / VHS done tastefully

- There is no shader route. Options and their costs:
  - ColorCorrection + Bloom + a static/noise overlay (ImageLabel sprite sheet, cycle frames) is
    the standard base ([VHS thread](https://devforum.roblox.com/t/help-how-do-i-make-vhs-effect/1984471)).
  - Chromatic aberration: 3 offset tinted ViewportFrames: expensive (renders the scene into
    viewports), skip for gameplay.
  - Lens distortion: a glass sphere around the camera (transparency 0.5) or FOV tricks: cheap
    but degrades clarity.
  - EditableImage VHS: real signal processing, ~15 ms per frame for 333x480 on one thread, cannot
    be applied to the live screen ([2026-04 thread](https://devforum.roblox.com/t/real-time-vhs-post-processing-effect-any-thoughts/4562749)). Not usable for gameplay.
- Tasteful recipe:
  - Noise overlay at 90-95% transparency, animated, fine grain (not big blotches).
  - Vignette PNG darkening only the outer 15-20% of the frame.
  - Optional timestamp/REC UI in a corner, small.
  - Slight saturation drop and a lift of the blacks (ColorCorrection Brightness +0.02,
    Contrast -0.05) to mimic video, **not** blur.
  - Rare glitch events (a 100-300 ms tracking band, a frame of colour shift) tied to gameplay
    (entity nearby, noclip), not constant.
  - A settings toggle to turn the camcorder overlay off. Many players and the realism critic
    need the clean image.
- Kane Pixels' Backrooms look (the reference for "found footage") comes mostly from camera
  motion, exposure behaviour, sound and lens, not blur. Mimic handheld sway and exposure
  breathing (tween ExposureCompensation slowly by ±0.2 when moving between bright and dim zones).

## 6. Performance

- Post effects cost GPU per pixel; Blur and DepthOfField are the expensive ones. Profile with
  MicroProfiler `Perform/Scene/RenderView` (rendering + post)
  ([Improve performance](https://create.roblox.com/docs/performance-optimization/improve)).
- Overlapping transparent UI and parts cause overdraw.
- ViewportFrame tricks re-render geometry: avoid at runtime.

## 7. Common mistakes

1. Blur or DoF always on "for cinematic feel": kills material detail (our playtest).
2. Bloom Threshold below ~0.8: walls glow.
3. Grading the yellow in with TintColor on top of yellow lights and yellow materials.
4. Atmosphere Haze/Glare indoors (they are sky features).
5. Leaving a bright default sky that leaks through EnvironmentDiffuse or reflections.
6. Judging effects only at max Studio quality.

## 8. Critic checklist

- [ ] With all post effects disabled, the scene already reads as Level 0. Post only polishes.
- [ ] No BlurEffect active in normal play.
- [ ] Carpet loops visible at 1 m, carpet value variation visible at 15 m, with the full stack on.
- [ ] Only troffer lenses bloom.
- [ ] Atmosphere starts beyond ~30 studs; far end of a long corridor softens, near detail does not.
- [ ] Camcorder overlay can be toggled; with it on, centre of frame keeps its contrast.
- [ ] A/B screenshots (stack on/off) attached to the review.

## 9. Builder prompt

> Make the scene read correctly with no post effects first. Then add, in Lighting: Atmosphere
> (Density ~0.25, Offset 0, Haze 0, Glare 0, StartDistance ~30, Color = desaturated wall beige),
> ColorCorrection (Contrast ~0.08, Saturation ~0, TintColor barely warm), Bloom (Intensity ~0.4,
> Size ~24, Threshold ~1.0 so only lenses glow), default tonemapper. No BlurEffect and no
> DepthOfField in gameplay. A camcorder mode is a toggleable UI layer: fine animated grain at
> ~93% transparency, an edge vignette, rare glitch events, and slow exposure breathing. Verify
> with A/B screenshots that the carpet and wallpaper detail survive.
