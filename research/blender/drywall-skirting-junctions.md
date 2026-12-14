# Painted drywall, cove base / skirting, corner beads, and wall-floor / wall-ceiling junctions

Researched 2026-12-14. Tags: [SRC] read at source, [SUM] search summary, [DER] derived, [MEM] to verify.

## 1. Sources

| # | Source | Date | What it gives | Licence |
|---|---|---|---|---|
| D1 | Roppe vinyl wall base, https://roppe.com/vinyl-wall-base/ ; Roppe vinyl base datasheet (via Centura) https://www.centura.ca/sites/default/files/images/old/carpet/product/tech-doc/vinylbase_datasheet.pdf | [SUM] | Heights 2½, **4**, 6 in; thickness **1/8 in (3.2 mm)** or 0.080 in (2.0 mm); 4 ft lengths or 120 ft coils; **cove (toe) or no-toe** (straight, for carpet); preformed outside/inside corners | Facts only |
| D2 | Paint LRV explainers (Sherwin-Williams "Worthy of reflection", https://www.sherwin-williams.com/architects-specifiers-designers/education/project-profiles/sw-article-pro-worthyofreflect ; others) | [SUM] | LRV 0–100 = luminous reflectance; whites ~82–94; off-whites/light greys 60–90; sheen does not change LRV of the film | Facts only |
| D3 | Gypsum Association GA-214, Recommended Levels of Gypsum Board Finish, https://gypsum.org/ (publication GA-214) | [MEM] | Levels 0–5; Level 4 = typical for flat paint and light textures; Level 5 = skim coat for gloss/critical light; joint/fastener "photographing" under raking light | Standard, cite only |
| D4 | PhysicallyBased (CC0) — "Whiteboard" (0.869, 0.867, 0.771), "Office Paper", "Plastic (PVC)" IOR 1.542 | [SRC API] | Calibration points for off-white surfaces and vinyl IOR | CC0 |
| D5 | ambientCG `PaintedPlaster001`–`018`, `Plaster001`–`007` | [SRC API] | CC0 references for painted wall micro-texture | CC0 |
| D6 | Infinigen edge-wear module (already in prompt-sources.md §2.1) | [PRIOR] | Procedural edge wear masks | BSD-3 |

## 2. What the real things are

**Drywall**: 4 x 8 ft sheets (1.22 x 2.44 m), 1/2 in (12.7 mm) thick; taped joints every 1.22 m
(vertical) and at 2.44 m; screws every ~300 mm. With flat paint at Level 4 the joints and screw spots
**photograph** (show as faint gloss/texture differences) under raking light from troffers or windows (D3).
Surface: light orange-peel from the roller (stipple 0.5–2 mm, height 0.05–0.2 mm).

**Paint albedo (D2, D4)** [DER]: LRV/100 ≈ linear luminance Y. Office white/off-white: **Y 0.65–0.85**;
"builder beige" 0.55–0.70; dirty/aged walls 0.45–0.65. Roughness by sheen [MEM]: flat 0.85–0.95,
eggshell 0.55–0.7, satin 0.4–0.55, semi-gloss 0.25–0.4. Specular F0 ~0.04 (dielectric, default).

**Wall base (D1)**: vinyl/rubber cove base **101.6 mm high, 3.2 mm thick**, toe ~10–13 mm projection with
a ~6 mm radius cove [MEM]; *no-toe* (straight) base is used **with carpet**, cove/toe base with hard floors.
Top edge has a small radius (~1 mm) and often a slight gap or caulk line to the wall; ends butt-joined
every 1.22 m (4 ft lengths) with visible hairline joints, or continuous (coil). Colours: black, dark grey,
brown, almond. Albedo 0.03–0.15 (dark) or 0.4–0.6 (almond); roughness 0.35–0.6 (satin, scuffs glossier).
Wood skirting (homes, older offices): 70–150 mm high, 12–20 mm thick, profiled top, painted gloss.

**Corner beads** [MEM]: metal or vinyl bead on outside corners, 90° with a nose radius of ~0.8–3 mm
(square bead) or 19 mm (bullnose); covered by compound, so the corner is a crisp but **not sharp** edge,
with chipped/dented spots and grey scuffs 0.3–1.2 m high. Inside corners: taped, slightly rounded (1–3 mm)
compound fillet, often with a fine crack line.

**Wall-ceiling (drop ceiling)**: white wall angle (L-moulding, ~22 x 22 mm) screwed along the wall at
ceiling height; tiles rest on it; a dark shadow line between wall paint and moulding where the wall is
not flat. The moulding is a different white (baked enamel, glossier).

## 3. What makes junctions read real

1. **Contact shadow / AO**: any concave junction darkens over a short distance: wall-floor 2–8 cm, base toe
   to floor 0.5–2 cm, ceiling corner 5–15 cm (soft, from bounce). In Cycles it comes for free; in a game
   it must be **baked into the textures** (AO strip in the base, gradient in a wall-bottom decal) or come
   from engine AO. Roblox has no general SSAO in all modes [MEM, verify per lighting technology], so bake.
2. **Small bevels and radii**: nothing in a building has a 0 mm edge. Base top 1 mm, bead nose 1–3 mm,
   tile and frame edges 0.5–1 mm. Bevels catch a highlight line that defines the form at distance.
3. **Thickness**: base proud of the wall by 3.2 mm (and its toe), wall angle 22 mm, carpet 4–6 mm pile
   meeting the base (the pile tucks under/against the base, not a hard line).
4. **Different materials, different roughness**: matt wall, satin base, glossier enamel trim; the gloss
   change alone reads the junction from 5 m.
5. **Dirt accumulates in corners**: grey/brown gradient 0–5 cm above the base, vacuum scuffs on the base,
   cobwebs/dust in ceiling corners; grime is darker and slightly lower albedo, not black.
6. **Imperfect straightness**: base wavers ±1–2 mm, small gaps at butt joints, caulk lines.

## 4. Common mistakes

- 90° knife edges everywhere; no base, or base as a flat painted stripe.
- AO missing in the game build (looks floaty) or overdone (black outlines 10+ cm wide).
- Wall albedo 1.0 or pure grey; real office whites are 0.65–0.85 and slightly warm or cool.
- Uniform roughness for wall, base and trim.
- Toe base used with carpet (wrong; carpet takes no-toe base).

## 5. Critic checklist

1. Wall albedo Y 0.65–0.85 (clean) or 0.45–0.65 (aged); matt with faint orange-peel, joints faintly visible
   under grazing light.
2. Base 101.6 mm, 3.2 mm proud, top radius visible as a highlight line; joints every 1.22 m if sectional.
3. Base type matches the floor (no-toe with carpet).
4. Contact darkening at wall-floor (2–8 cm) and ceiling corners, soft, never a black line.
5. Outside corners have a 1–3 mm nose and some scuffs/dents; inside corners a small fillet.
6. Wall angle at the drop ceiling, different white, glossier.

## 6. Builder prompt

> Build the wall-floor junction as real geometry: painted drywall (albedo Y 0.65–0.85 clean or the spec value,
> roughness 0.85–0.95 flat, orange-peel 0.05–0.2 mm, faint taped joints every 1.22 m), a vinyl wall base 101.6
> mm high and 3.2 mm thick, no-toe against carpet, 1 mm top radius, roughness 0.4–0.6, butt joints every 1.22 m.
> Outside corners 1–3 mm nose, inside corners 1–3 mm fillet. Bake AO and a 2–8 cm grime gradient above the base
> into the wall-bottom texture; add a 22 mm white enamel wall angle at the ceiling with its own 5–15 cm soft
> corner darkening. Check at 0.5 m and 3 m with a raking light. Cite numbers to this file.
