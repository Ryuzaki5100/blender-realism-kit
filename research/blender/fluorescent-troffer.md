# Fluorescent troffers (2x4 / 2x2): prismatic K12 lens, parabolic louvres, emission, colour, flicker

Researched 2026-12-14. Tags: [SRC] read at source, [SUM] search summary, [DER] derived, [MEM] to verify.

## 1. Sources

| # | Source | Date | What it gives | Licence |
|---|---|---|---|---|
| F1 | Plaskolite KSH-12 acrylic lighting panels, https://plaskolite.com/catalog/ksh-12-acrylic-lighting-panels/ ; Source Atlantic K12 listing https://sourceatlantic.ca/Product/10487-STA | [SUM] | **K12 = recessed (female) conical prisms, 3/16 in (4.76 mm) square base, rows at 45° to the panel edges**; K19 = raised (male) cones parallel to the edges | Facts only |
| F2 | Guillevin / Dixon K12 listings (0.100, 0.110, 0.125 in thick, 24 x 48 in clear acrylic) | [SUM] | Lens thickness 2.5–3.2 mm | Facts only |
| F3 | Lithonia 2GT8 general T8 troffer (discontinued), https://acuitybrands.com/products/detail/47221/lithonia-lighting/gt8/general-t8-troffer ; spec/photometry via USESI and Elliott sheets | [SUM] | A12 = #12 pattern acrylic diffuser in a flush white steel door frame; 2x4 depth ~3-3/16 to 3.5 in; **2,800 lm per 32 W T8, luminaire efficiency 76 %** | Facts only |
| F4 | Day-Brite LP3 / Metalux 2EP3GAX parabolic spec sheets, e.g. https://www.cooperlighting.com/api/assets/v1/file/CLS/content/e5966e5c19d443d697aead410085f8cf/metalux-parabolic-ep3gax2048-20x48-3lampt8-18cell-specsheet | [SUM] | 18-cell 2x4, **3 in deep** cells, semi-specular (low-iridescence) anodised aluminium; LP3 18-cell shielding 19° lengthwise, 36° crosswise; efficiency ~72 % | Facts only |
| F5 | PhysicallyBased light sources (CC0), https://api.physicallybased.info/v2/lightsources , "Standard Illuminant" FL series | [SRC API] | Linear sRGB colours: **FL2 cool white 4,223 K (1.0, 0.703, 0.421)**; FL3.2 standard halophosphate 3,965 K (1.0, 0.636, 0.382); FL4 warm white 2,938 K (1.0, 0.461, 0.148); FL11 TL84 triband 4,000 K (1.0, 0.654, 0.377); FL12 3,000 K (1.0, 0.477, 0.153). "Fluorescent Tube Light": 500–5,000 lm (typ. 3,000), tube Ø 1.5 cm x 60 cm source size | CC0 data |
| F6 | lamptech.co.uk, "Fluorescent lamp phosphors" and "Lamp life", https://www.lamptech.co.uk/Documents/FL%20Phosphors.htm , https://www.lamptech.co.uk/Documents/FL%20Life.htm | [SUM] | Mercury visible lines 405, 436, **546 (green)**, 577 nm; halophosphate cool white has weak red (CRI ~60s); mercury consumed by the glass over life; lumen depreciation | Facts only |
| F7 | US DOE / PNNL flicker work, https://www.energy.gov/eere/ssl/articles/flicker-review-temporal-light-modulation-stimulus-responses-and-measures | [SUM] | Magnetic ballasts modulate light at **2x mains (120 Hz US, 100 Hz EU)**; T12 magnetic: percent flicker ~28 %, flicker index ~0.07 | Public |
| F8 | Blender 5.3 manual, Principled BSDF emission ("Strength 1.0 ... the exact same color as the Emission Color, i.e. shadeless") | [SRC] | Emission strength semantics | CC BY-SA docs |

## 2. What the real thing is

**Fixture (2x4 lensed, 1990s)**: lay-in 23¾ x 47¾ in (0.603 x 1.213 m), housing depth 3.2–3.5 in (81–89 mm)
(F3); white painted steel door frame ~20–25 mm wide holding a flat lens 2.5–3.2 mm thick (F2); 2–4 T8 or
T12 lamps (Ø 25.4 / 38 mm, 1.2 m long) about 50–60 mm above the lens, white reflector housing. 2x2: 0.603 m
square, often U-bent lamps.

**K12 lens geometry (F1)**: female cones, 4.76 mm square base, pattern rotated 45°. Cone apex half-angle
≈ 45° (cone depth ≈ half the base, ~2.4 mm) [MEM]. Seen up close it is a fine diamond lattice of
sparkles; at 2 m it reads as a frosted plane with **bright soft bands over each lamp**. The prisms are on
the inside (top) face in most fixtures; the outside face is smooth and glossy (it reflects the room).

**Parabolic louvre (F4)**: 18 cells (3 x 6) in a 2x4, cell ~200 x 200 mm, 76 mm deep, semi-specular
aluminium with parabolic cross-section. From normal viewing angles (> ~35° from vertical) the cells look
dark: the lamps are hidden; looking up you see bright lamp images in the blades.

**Light output (F3)**: 2,800 lm per lamp x 2–3 lamps x 0.76 = **4,260–6,380 lm** out of the fixture.

**Lens luminance [DER]**: L = Φ / (π A) for a near-Lambertian diffuser; A = 0.57 x 1.18 m = 0.67 m² →
**~2,000 cd/m² (2-lamp) to ~3,000 cd/m² (3-lamp)**, peaking ~1.5–2x over the lamps. An office wall at
~250 lx with albedo 0.5 is ~40 cd/m² → the lens is **~50–75x (5.6–6.2 stops) brighter than the walls**.
In Blender with emission strength S in W/m² and 683 lm/W [MEM: Blender's radiometric-to-photometric
convention], S ≈ π L / 683 ≈ **9–14 W/m²** for 2,000–3,000 cd/m². Calibrate exposure so the wall lands at
its albedo and the lens then clips (that clipping, plus bloom, is what a real camera shows).

**Colour**:
- 1990s US offices: **cool white halophosphate T12/T8, ~4,100–4,200 K**, CRI ~62: use FL2 (1.0, 0.703,
  0.421) linear or FL3.2. Warm white 3,000 K (FL4/FL12) exists but was less common in offices [MEM].
- Old tubes: lumen loss and phosphor ageing; the **green 546 nm mercury line** stays while the phosphor
  output drops, so old cool-white tubes read slightly greenish (F6 lines; the ageing direction is an
  inference, not measured). Encode as a +3–8 % green shift (Duv positive), and mix tubes: in a real office,
  neighbouring tubes differ in tint (replaced at different times) — that variation reads more real than
  one uniform colour.
- Lens: acrylic stays clear; cheaper polystyrene lenses yellow with UV [MEM] → a yellow-tinted lens
  multiplies the emission by ~(1.0, 0.95, 0.75).

**Flicker (F7)**: 100/120 Hz modulation is invisible directly (only stroboscopic). Visible flicker is a
*failure*: a dying lamp or starter cycling gives irregular blinks at 0.5–3 Hz, a lamp that glows only at
the ends (orange cathode glow), swirling/spiralling light in the tube, or a 1–3 s restrike delay. End
blackening: dark grey bands 2–5 cm at the tube ends [MEM]. Model flicker as an irregular on/off pattern,
not a sine.

## 3. Techniques (Blender → game)

**Geometry for the game**: housing box recessed into the ceiling grid (only the door frame and lens
visible from below), frame 20–25 mm with a 1–2 mm bevel, lens plane recessed 3–6 mm behind the frame face.
Parabolic version: model the 18 cells (thin blades), it is cheap and reads strongly.

**Lens material**: in Blender (close look renders) model K12 as a normal/height map of 4.76 mm cones at 45°
on a glass-like lens (IOR 1.49, PhysicallyBased "Plastic (Acrylic)", roughness 0.02–0.1) over emissive
lamp cylinders and a white reflector; let Cycles produce the bright bands. For the game, **bake that
result to an emissive texture**: lens luminance map (bands over lamps, darker edges, end shadows near the
lamp holders, dust specks, insect silhouettes in a corner for aged fixtures) at ~1,700 px/m (2048 over
1.2 m → ~8 px per cone). Emission colour = lamp colour x lens tint. Separate a non-emissive layer for the
frame and the lens's glossy outer reflection.

**Lighting**: each fixture also needs a real light (area light 0.57 x 1.18 m or a SurfaceLight in Roblox)
pointing down with the fixture's lumens; the emissive texture alone does not light the room.

**Read-real cues**: (1) non-uniform lens (bands, falloff toward the frame); (2) ceiling around the fixture
is *darker* than the walls below (troffers throw light down; the ceiling is lit only by bounce); (3) tint
differences between fixtures; (4) one dead or flickering fixture in a run; (5) the lens frame is a flat,
slightly off-white, a different white from the tiles and the grid.

## 4. Common mistakes

- Uniform flat emissive rectangle (reads as a screen).
- Lens luminance too low (looks like a white panel) or emission used as the only light source.
- Pure white or blue-white colour; real 1990s cool white is warm-ish (FL2: blue at 0.42 of red, linear).
- Sine-wave flicker; visible 2 Hz smooth pulsing is not what fluorescents do.
- Ceiling as bright as the walls near the fixtures.
- K12 cone pattern axis-aligned (it is at 45°) or too big (it is 4.76 mm).

## 5. Critic checklist

1. Fixture 0.603 x 1.213 m (or 0.603 square) fits the grid modules; frame 20–25 mm; lens recessed.
2. Lens shows lamp bands and edge falloff; K12 diamond lattice at 45° visible up close only.
3. Lens 5–6 stops over the walls (clips with bloom); ceiling near the fixture darker than walls.
4. Colour near FL2/FL3.2 (≈4,100 K) with fixture-to-fixture tint variation; old tubes slightly green.
5. Flicker, if any, irregular and on a failing fixture only; dead tube with dark ends where used.
6. Real light sources match the fixture lumens (4,000–6,500 lm per 2x4).

## 6. Builder prompt

> Build a recessed 2x4 lensed troffer: 0.603 x 1.213 m door frame 20–25 mm wide, white painted steel (rough
> 0.35–0.5), K12 acrylic lens 3 mm thick recessed 3–6 mm, female 4.76 mm cones at 45°. In Cycles, put 2–3
> emissive T8 tubes (Ø 25 mm, 1.2 m) 55 mm above the lens over a white reflector, lamp colour FL2 linear
> (1.0, 0.703, 0.421), per-fixture tint ±3 % with a slight green bias for old tubes; render the lens from
> below and bake its luminance to an emissive map at 2048 px (bands over lamps, edge falloff, dust, optional
> insects). Target lens luminance 2,000–3,000 cd/m² (Blender emission ~9–14 W/m²) and add a matching area
> light of 4,000–6,500 lm. For the parabolic variant: 18 cells, 76 mm deep, semi-specular aluminium. Flicker
> only as an irregular failure pattern. Cite numbers to this file.
