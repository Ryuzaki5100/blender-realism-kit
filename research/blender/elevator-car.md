# Passenger elevator car, landing entrance and shaft (office, 1980s to 1990s)

Researched 2026-12-15 for the Noclip Protocol connectors (element `cx-elevator`). Evidence tags as in
`README.md`: [SRC] read at the source, [SUM] summary or search snippet only, [DER] derived, [MEM] memory.
Honest note: no single tutorial covers an elevator interior in Blender. Searches (Skillshare "The Oldest View",
CGTrader models, 80.lv subway corridor) returned lessons and paid models, no written node setup. The method
below is built from the real-product numbers plus general Blender practice.

## Sources
| # | URL | What | Tag |
|---|---|---|---|
| E1 | https://www.access-board.gov/ada/guides/chapter-4-elevators-and-platform-lifts/ | ADA ch. 4: car 80 x 51 in min (centre door 42 in), button 3/4 in min, top button 48 in, emergency group 35 in, indicator characters 1/2 in, hall lantern 72 in, sill gap 1-1/4 in, 5 fc | [SRC] |
| E2 | https://digital.brochure.tkelevator.com/brochure/eox1b/shaft-dimensions-1000-kg-at-1-0-m-s/ | TK 1150 kg: cabin 1200 x 2100, door 1000 (C2) or 1100 (L2) x 2000, cabin height 2200, pit 1000 | [SRC] |
| E3 | https://digital.brochure.tkelevator.com/brochure/eox1b/shaft-dimensions-1600-kg-at-1-0-1-75-m-s/ | 1600 kg: cabin 1600 x 2100, door C2 1100 | [SUM] |
| E4 | EN 81-20:2020 Table 6 via a lift-library paper | max car area 2.40 m2 (1000 kg), 3.56 m2 (1600 kg) | [SUM] |
| E5 | https://www.yuanqielevator.com/elevator-special-guide-rail-t75-t78-t82-t89-t114-t127-main-rail-auxiliary-rail-solid-guide-rail-hollow-guide-rail-product/ | rail table: T89/B 89 x 62, blade 16, 12.3 kg/m, 5 m lengths | [SRC] |
| E6 | https://cfm.va.gov/cfm/til/sDetail/Div14ConveyEquip/SD142100-04.pdf | VA entrance detail, centre opening: 12 GA frame, 14 GA fascia, sight guard, sound deadening, rubber bumpers, door 7 ft x 4 ft opening | [SRC] drawing text |
| E7 | https://corada.com/documents/2019CBCPG/11b-407-4-10-support-rail ; WAC 296-96-02530 ; Chicago code | handrail 31-33 in (CA), 32-38 in (WA), 32-36 in (Chicago); clearance 1-1/2 in; round 1 to 2 in | [SUM] |
| E8 | https://ufgscriteriadocreport.tpub.com/14240/142400026.htm | top button centre 1200 mm, bottom 900 mm, 3 mm plate | [SUM] |
| E9 | https://elevatorworld.com/?p=14827 | sill: extruded, few inches wide, about 1 in thick, grooves for door shoes | [SUM] |
| E10 | https://digital.brochure.tkelevator.com/brochure/eox1b/series-50-landing-fixtures/ ; KONE KSS 570/140 | landing panel 91 x 171 x 19 mm; flush COP 229/305/381 mm wide; hall stations 64-102 mm | [SUM] |
| E11 | https://api.physicallybased.info/v2/materials | stainless (0.669 0.639 0.598), aluminium (0.916 0.923 0.924), concrete 0.51, cast iron 0.027 | [SRC] CC0 |
| E12 | blendernation.com anisotropic (2025-10), blenderartists "procedural brushed metal", keyshot brushed metals | anisotropy only in Cycles; highlight runs across the brush; mix isotropic; stretched noise for streaks | [SUM] |
| E13 | TK cab finishes guide, Delta and Vantage cab specs, Elevator World "Europe and elevator car interiors" | #4 satin stainless, laminate panels, black enamel reveals, stainless base, drop ceiling, 1990s vertical wall light (Otis 2000) | [SUM] |
| E14 | https://commons.wikimedia.org (CC) photos, see provenance.json | construction details in 12 downloaded refs | [SRC] |

## What a car is made of (numbers)
- **Car**: platform pan (about 0.1 m), wall panels 10 mm on a backing, 12 mm dark reveals between panels, 1.5 mm
  formed sheet edges, stainless base 100 to 150 mm. Clear height about 2.2 m (E2). Wall build-up 0.1 m. [DER]
- **Floor**: finished flooring sits in the pan; with a carpet insert an aluminium angle frames it, lip about 2 mm
  proud, meeting the car sill. [MEM] confirmed visually in refs 02 (mat in frame) and 04 (edge).
- **Sill**: extruded aluminium (or stainless), about 25 mm thick, 100 to 140 mm deep, 1 groove per door track,
  non-slip ribs on the top face. Gap car sill to landing sill 1-1/4 in max (E1).
- **Doors**: centre-opening leaves 1.0 to 1.2 m opening (two leaves), 2.0 m high; panel 32 to 51 mm thick (E6),
  stainless face sheet 1.2 to 2 mm, rubber meeting-edge seal, shoe in the sill groove, hangers on top.
- **Handrail**: 1-1/2 in (38 mm) round stainless tube, top 32 to 33 in above the floor, 38 mm from the wall, on
  stand-off brackets, ends returned to the wall, interrupted at the COP (EN 81-70). (E7)
- **COP**: flush stainless faceplate 3 mm, 229 to 381 mm wide; round buttons 19 mm min (ADA), 25 to 30 mm usual;
  top button centre 1.2 m, emergency group bottom 0.89 m; floor display; intercom grille; lit ring or lit button.
  Symbols are tactile (raised). Alarm bell button is yellow or stainless, door open/close arrows. (E1, E8, E10)
- **Ceiling**: lay-in luminous panels (opal acrylic over fluorescent tubes) in a T-bar grid with perimeter angle;
  ventilation slots (EN 81-20 needs permanent vents); luminous ceiling plus downlights is the 1990s alternative.
- **Landing**: formed stainless frame (12 GA) with a 50 mm face, throat return, sound deadening, in a wall; hall
  call plate 91 x 171 mm flush; position indicator and lantern (arrow lamps) above the door at 1.8 m+. (E1, E6, E10)
- **Shaft**: T89 rails (89 x 62, 16 blade) on bracket clips every 2 to 2.5 m; counterweight steel frame (two
  stiles, crossheads) with stacked cast filler blocks, rope hitch on top; block or concrete shaft walls, dust,
  black grease on the rail blades. (E5, ref 12, ref 11)

## Blender technique
1. **Build from sections**: every part is closed solids from rounded boxes (bmesh bevel, 2 segments) and swept
   tubes; no boolean cuts. A real edge radius, not a cosmetic one: 1 to 1.5 mm on sheet edges, 3 mm on rail fillets.
2. **Brushed stainless #4** (E12): Principled metallic 1, base colour from E11 darkened a little, roughness 0.3 to 0.5
   from a noise stretched 1:40 along the grain (vertical on walls), a faint Bump from the same noise, anisotropic
   0.4 with the tangent along the grain (Cycles only), plus a 15 % isotropic mix. Grain direction is a design
   decision per part (vertical on walls and doors, along the tube on the handrail).
3. **Reveals and panels**: panels stand 10 mm proud of a black backing, so the reveal is real depth, not a texture.
4. **Emissive ceiling**: the diffuser is an emission mesh; strength = lumens / 683 / (pi * area) so it matches the
   lighting.json lumens; the grid, tees and vents are geometry. The look is judged without grain or a tint.
5. **Carpet**: the floor material is the level's carpet element (baked maps v6), 1:1 texel density from the
   kit manifest, not a flat colour. The edge frame is separate aluminium geometry.
6. **No blood-like reds**: no red LEDs, no red alarm button, no rust or brown streaks. Displays are amber, lamps
   are white or amber; grease is black.

## Roblox constraints (from the game side)
- The runtimes look parts up by name (`base`, `floor`, `button_up`, `call_down`, `*_lens`, ...). Substrings
  `base`, `floor`, `wall`, `front`, `header`, `ceiling`, `jamb` mark a part as a collider (convex hull), so
  detail parts must not use those words unless they may block.
- 20,000 triangles per MeshPart; collision hull per part; part count budget for the car about 60.

## Critic checklist
- Do the walls read as panels with a dark gap and a formed edge, not a flat sheet?
- Is the brushed grain visible at 0.7 m and a smooth satin at 2.5 m, with the grain direction right?
- Handrail: tube, bracketed, 38 mm off the wall, ends returned; stops short of the COP?
- Does the floor carpet end in an aluminium edge and meet a grooved sill?
- Sill groove, ribs, door shoe and seal visible; the door gap constant?
- COP: buttons stand proud, a lit ring, plausible heights, no text, nothing red.
- Ceiling: tee grid, tiles, vent slots, luminous panels with falloff, not an even glow.
- Landing: frame face and throat, call plate flush, lantern above the door.
- Shaft: T rails with bracket clips, counterweight with filler blocks, dust and black grease only.

## Builder prompt paragraph
Model every visible part as separate closed solids with real edge radii from the spec; panels are boards standing proud of a dark backing; metals are brushed #4 with the grain along the long dimension; the floor is the level's carpet in an aluminium edge; light comes from an emissive diffuser matched to the spec lumens at 4000 K; use no red.
