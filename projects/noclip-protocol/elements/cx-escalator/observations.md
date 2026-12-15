# cx-escalator observations (stage 1)

Element: a commercial escalator unit of a 1980s-90s office/mall building (Level 0 typology).
Game frame: 1 stud = 0.225 m; unit 48 x 7 studs, rise 20 studs, 30 degrees (catalog `l0_escalator_truss_a`).
Tags: **seen** (opened the image and saw it), **read** (stated in a text source, id given), **inferred**.
Reference images are in `work/refs/` (git-ignored, analysis only). Opened at full size: ref_01 to ref_10 and the two
clip contact sheets; ref_11 not opened. The clip `clip_brushes` is mostly AI-generated footage: used for the idea only.

## Step (tread + riser + demarcation)

| Observation | Tag | Source |
|---|---|---|
| Tread is a flat aluminium/steel plate with many thin continuous ribs (cleats) running in the travel direction; grooves between them, rib tops rounded/chamfered | seen | ref_01, ref_03, ref_06, ref_07, ref_10, clip_grooves, clip_brushes |
| Cleat about 3 mm thick on about 9 mm pitch; cleat ends reach about 6 mm past the grooves; riser has same-pitch cleats meshed by the next step; step pitch about 400 mm; width 600 to 1000 mm | read | patent_us4483432 |
| Rib count across a 1 m step is therefore about 110 | inferred | 1000 / 9 |
| Yellow demarcation on three sides of the tread: the front (nose) edge and both side edges; the rear edge is not painted | read, seen | kone_overview ("yellow painting at three sides on aluminum step"); ref_01, ref_06, ref_07, clip_brushes frame 3 |
| Yellow is painted on the rib tops (the ribs keep their shape), band about as wide as 3 to 4 ribs at the sides, one finger wide at the front | seen | ref_06, ref_07 |
| Yellow only: orange/amber in ref_03 is the same yellow in warm light | seen | ref_03 |
| Riser is a vertical plate with vertical fins (cleats) on its front face, same pitch as the tread ribs, so tread ribs slide into riser grooves of the next step | seen (animation), read | clip_grooves, patent_us4483432 |
| Steps at the landings are flat; at least 2 horizontal steps (3 above 0.5 m/s or rises over 6 m) | read | kone_planning |
| Step sides: thin side plates (cheeks) of the die-cast frame, painted/anodised; underneath, a web frame with rollers on a chain (hidden in service) | seen | ref_10 (rollers), clip_grooves |
| Tread colour: raw silver aluminium (era), black anodised in modern units | seen | ref_05, ref_06 (silver), ref_01 and ref_10 (black) |
| Wear: yellow worn through to bare metal on rib tops and at nose, dust in grooves | seen | clip_brushes frame 3 (AI, treat as plausible only) |

## Comb plate and floor plate

| Observation | Tag | Source |
|---|---|---|
| Comb plate sits between floor plate and steps; teeth are pointed (sawtooth) and slide into the step grooves; tooth tips are below the rib tops | seen, read | clip_grooves, dir_ca_3089 |
| Comb carrier is a yellow powder-coated aluminium strip with countersunk screws, in lateral and central segments with seams | seen, read | clip_grooves frame 1-2, ref_05, ref_06, kone_overview |
| Carrier surface is flush with the floor plate and ramps down slightly to the teeth | inferred | clip_grooves |
| Floor plate (landing plate): flush with the finished floor; older units have a cast aluminium waffle grid of small crossed ribs (about 10 mm squares); newer units a raised pill/stud pattern or fine longitudinal ribs; the plate is a rectangular panel with edge strips | seen | ref_05 (grid, "Otis" cast wordmark, drop it), ref_06 (pills), ref_03 (fine ribs) |
| Extruded aluminium edge strips with 3 grooves run along both sides of the floor plate, between plate and floor | seen | ref_05 |
| Countersunk screws at the plate corners | seen | ref_05 |
| Floor plate is lifted to reach the pit: seam all round of about 1 to 2 mm | inferred | ref_05 |

## Skirt, brush, deck, balustrade

| Observation | Tag | Source |
|---|---|---|
| Skirt panel: satin stainless or painted sheet right beside the steps, vertical, gap to step 4 mm or less each side (limit from EN 115-1, recalled, text not opened) | seen, assumed | ref_06, ref_07, ref_09 |
| Black bristle brush strip on the skirt, bristles pointing down/in over the step edge, held in an aluminium channel | seen, read | ref_02, clip_brushes frame 1 and 5; kone_overview (skirt brush) |
| Inner deck: inclined satin steel strip from the skirt top up and outward to the glass; outer deck flat; both end in the newel | seen | ref_03, ref_06, ref_07 |
| Glass: 10 mm toughened clear panels, butt-jointed with a small gap, no mullions; stainless clamp profile / handrail guide on top | read, seen | kone_planning, ref_01, ref_04 |
| Glass edge reads green in section; panels end with a rounded corner near the newel | seen | ref_01, ref_07 |
| Standard balustrade height 900 mm (to handrail top from step nose / floor), options 1000/1100 | read | kone_planning |
| The game envelope puts the handrail centre only 0.74 m above the nose line: a conflict, see spec | inferred | EscalatorPath.luau HANDRAIL_RISE 3.275 studs |
| Outer cladding: satin steel panels with visible vertical joints | seen | ref_09, ref_06 |
| Truss under the cladding: galvanised steel triangulated frame, not visible except at the open pit | seen | ref_01, ref_10 |

## Handrail and newel

| Observation | Tag | Source |
|---|---|---|
| Handrail: black rubber C-section, outer face rounded, inner side a slot with two lips that run on a stainless guide profile; slight satin to semi-gloss; seam/joint line (splice) visible as a faint transverse line | seen | ref_04, ref_07, ref_03 |
| Handrail loops round the newel in a half-round bullnose of radius about half the unit's end height and then dives into an inlet slot at the base of the newel housing | seen | ref_03, ref_06, ref_08 |
| Inlet has a black rubber/plastic guard ("finger guard") around the slot | seen | ref_03, ref_08 |
| Newel housing: black painted or ABS moulding with rounded vertical edges, low (about hip height), sitting on the floor plate level | seen | ref_03, ref_08 |
| Stop button and key switch sit on the newel top (red/green coloured). Not modelled: red is forbidden by the owner's rule | seen, decided | ref_11 |
| Transition radius at each end: 1.5 m recommended for speeds above 0.5 m/s | read | kone_planning |
| Rise 20 studs = 4.5 m at 30 degrees; maximum rise for 1000 mm step at 30 degrees is 6 m (Schindler 9300 Advanced) | read | schindler_9300 |

## Gaps (one question per row)

- G1 Exact EN 115-1 demarcation width (30 mm recalled) and comb tooth geometry: the standard is paywalled, not opened.
- G2 No photograph of a 1980s unit's step close-up; era look comes from ref_05 only (1960s cast plate, aluminium treads).
- G3 Exact handrail C-profile dimensions (width and lips): only the game envelope 0.1125 x 0.079 m is known.
- G4 Truss cladding panel module: assumed 1.2 m from ref_09 proportions.
- G5 Whether the lower comb has yellow teeth or only a yellow carrier: ref_06 shows a yellow carrier with plain teeth.
