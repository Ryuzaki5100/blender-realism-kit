# 05 Lighting

**Purpose.** Light a neutral review scene, and the element's real setting, only with fixtures that
exist, at their real colour and output. Light is a spec value, not a taste.

Inspiration: a CC0 database of light sources (colour temperature and lumens for fluorescent and
LED fixtures), a lamp datasheet, the photorealism rule "light from the sources the room has", and
Roblox's indoor-lighting guidance for the engine side (stage 11).

## Inputs
`spec.json` (`light`), `realism.project.json`, `realism_kit.render` (`add_area_light`,
`kelvin_to_rgb`, `set_exposure`, `auto_exposure`, `add_haze`).

## Prompt (builder)

```
Write {dir}/lighting.json and the lighting section of the scene script. For each light source the
setting really has (fixtures in {setting}): its position from the spec's module pitch, its
emitting area, its colour temperature in K, its output in lumens, its state (on, dim, dead,
flickering) and why. Convert lumens to the renderer's power with the kit's rule, and record the
formula in lighting.json so the next agent does not redo it. No light that is not a physical
fixture. No fill light. Exposure is set once for the scene (auto_exposure on a mid-grey
reference) and stored; shots do not re-expose.
Neutral review lighting for the element sample is `sample.sample`'s key light; keep it neutral and
say so.
{do_not}
```

## Outputs
`lighting.json` (sources, K, lm, area, state, power conversion, exposure EV).

## Gate

Machine:
- Every source's Kelvin and lumens match `spec.json` within tolerance; colours come from
  `render.kelvin_to_rgb` (`rk check lights --dir {dir}`: reads `lighting.json` sources and any scene lights; lumens
  become watts by `photometry.LUMENS_PER_WATT`).
- Exposure value present once, not per shot; no source without a spec row.
- A test render has no clipped mean luma outside the target band (the same stats `render.object_stats`
  and `auto_exposure` use).

Vision:
- A grey card and a white tile in the frame read as grey and white; light falls off with distance;
  dead fixtures are dark, not just dimmer.

## On failure
Too dark or blown: change exposure, never source power. Colour cast: check the Kelvin value and the
view transform before touching albedo.
