# Mineral-fibre acoustic ceiling tiles in a 15/16" T-bar grid

Researched 2026-12-14. Tags: [SRC] read at source, [SUM] search summary, [DER] derived, [MEM] to verify.

## 1. Sources

| # | Source | Date | What it gives | Licence |
|---|---|---|---|---|
| T1 | Armstrong **Cortega** data sheet BPCS-3017-925, https://www.armstrongceilings.com/content/dam/armstrongceilings/commercial/north-america/data-sheets/data-sheet-cortega.pdf (redirects to armstrong.com) | 2025 [SRC, text extracted] | Items 770 (24x24x5/8" 15/16" square lay-in), 769 (24x48x5/8"), 704 (24x24 angled tegular), 2195 (9/16" beveled tegular); **light reflectance 0.80**; wet-formed mineral fibre; factory-applied latex paint; "medium texture", non-directional; NRC 0.55; ASTM E1264 Type A, Form A1.2, **Pattern E**; weight 0.61–0.69 lb/ft²; standard (not humidity-resistant) sag performance | Data sheet, facts only |
| T2 | Armstrong Fine Fissured square lay-in data sheet, https://direct-www.armstrongceilings.com/content/dam/armstrongceilings/commercial/north-america/data-sheets/data-sheet-fine-fissured-square-lay-in.pdf | [SUM] | Fine Fissured 15/16" 2x2: LR 0.82 (white) | Facts only |
| T3 | Armstrong Prelude XL 15/16" exposed tee, https://www.armstrongceilings.com/content/dam/armstrongceilings/commercial/north-america/data-sheets/prelude-xl-data-sheet.pdf ; county bid sheet https://greggcounty.texas.gov/assets/main/purchasing-listing-attachments/exhibit-b-grid.pdf | [SUM] | Main beam 144 x 15/16 x 1-11/16"; 2' cross tee XL8320 24 x 15/16 x 1-11/16" | Facts only |
| T4 | Armstrong humidity-resistant ceilings, https://armstrongceilings.com/commercial/en/performance/durable-ceilings/humidity-resistant-ceilings.html ; patent EP2858963 | [SUM] | Mineral fibre is hydrophilic; sags when it absorbs moisture; > 3/4 in sag reported for standard panels | Facts only |
| T5 | ambientCG `OfficeCeiling001`–`006` (2021-03-07), 385–1300 cm, https://ambientcg.com/api/v2/full_json?q=Ceiling | [SRC API] | CC0 office ceiling materials incl. grid, for calibration | CC0 |

## 2. What the real thing is

| Quantity | Value | Source |
|---|---|---|
| Module | 24 x 24 in (0.6096 m) or 24 x 48 in; metric 600 x 600 mm (Europe) | T1 |
| Panel actual size | ~23¾ in (0.603 m) to sit inside a 15/16" grid with clearance | [MEM] |
| Thickness | 5/8 in = **15.9 mm** | T1 |
| Grid face width | 15/16 in = **23.8 mm** (narrow 9/16" = 14.3 mm for "Suprafine") | T1, T3 |
| Tee height | 1-11/16 in = 43 mm (main and 2' cross tees) | T3 |
| Layout | main beams 4 ft (1.22 m) apart, 4 ft cross tees, 2 ft cross tees for a 2x2 | [MEM] |
| Tile reflectance | LR **0.80–0.82** (white, new) | T1, T2 |
| Grid finish | white baked enamel, satin; reflectance ~0.8–0.85 [MEM]; roughness 0.3–0.45 | [MEM] |
| Wall edge | wall angle (L-moulding) ~7/8 x 7/8 in (22 mm) on the perimeter | [MEM] |

**Edges.** *Square lay-in*: the tile rests on top of the grid flange, so seen from below the grid face sits
proud of the tile face by only the flange thickness (~0.5–1 mm): a flat plane of tiles crossed by white 24 mm
bands with a hairline shadow at each tile edge. *Tegular* (angled/beveled): a rebated edge drops the tile face ~6–8 mm **below** the grid face so the
grid looks recessed and each tile has a shadowed reveal [MEM]. 1990s budget offices: mostly square lay-in.

**Surface textures** (ASTM E1264 "pattern" letters; Cortega = Pattern E):
- *Fissured* (Cortega, "Fine Fissured"): irregular worm-like fissures 2–15 mm long, 0.5–2 mm wide, 0.5–2 mm
  deep, random orientation, ~10–25 % of area; plus pinholes [MEM].
- *Pinhole/perforated*: round holes ~1–1.5 mm Ø, 0.5–1 holes per cm², sometimes on a grid with random
  omissions [MEM].
- *Painted* latex face (T1) fills micro-pores: base roughness 0.85–0.95, no sheen.

**Ageing.** Yellowing to Y ~0.55–0.70 linear (from 0.80); water stains with rings (coffee-ring effect, see
wallpaper-aged.md); tiles sag in the middle when damp (T4; up to ~19 mm reported, typical visible sag
3–10 mm); edges chipped and dirty from handling (darker grey fingerprints at the edges, where tiles were
lifted); missing or displaced tiles exposing the dark plenum; some tiles replaced with a newer, whiter
batch (dye lot / age mismatch). Grid: slight waviness, rust spots near leaks, dust on the top of flanges.

## 3. Techniques

**Geometry.** Model the grid as real tees (a 23.8 mm flat face, 43 mm web, bulb on top) only where the
camera can see above it; in a game the visible part is the 23.8 mm face plus 1–3 mm of edge. Tiles as
separate thin boxes (15.9 mm) with a 0.5–1 mm edge bevel; tegular rebate modelled. Sag: a per-tile
displacement (paraboloid) of 0–10 mm on a random subset (5–15 %) and gap shadows at the edges.

**Material (tile).** Height from fissures: a Voronoi-cell-edge or "worm" noise thresholded into elongated
blobs (distort with a second noise; stretch randomly), depth 0.5–1.5 mm; pinholes as a scattered dot mask.
Albedo: base Y 0.78 (new) or 0.6–0.7 (aged), fissure bottoms 0.4–0.6 x base (AO does most of it); faint
large-scale mottle ±3 %. Roughness 0.85–0.95. Bake one 0.61 m tile at 1024–2048 px (1,680–3,360 px/m) with
the edge bevel and the grid face in the tile (half a tee on each side) so a whole ceiling is one tiled
texture, or keep grid separate if the engine draws it as geometry.

**Variation without repeat.** Make 4–8 tile variants (different fissure seeds, rotation by 90° — fissured
is non-directional per T1 — stains, yellowing), assign randomly per tile. One identical tile everywhere is
the fastest giveaway of a CG ceiling.

## 4. Common mistakes

- Grid too thin or too dark; it is 24 mm wide and white, slightly different white from the tiles.
- Pure white tiles (albedo 1.0) under emissive troffers → clipped ceiling; use ≤ 0.82.
- Fissures as a regular noise; real fissures are elongated, sparse, with pinholes between.
- One tile texture repeated; no sag, no stain, no replaced tile.
- Tile face flush with the grid face (square lay-in sits on top of the flange; tegular drops below).
- Missing wall angle at the perimeter; tiles cut at the wall with a visible cut edge (lighter, rougher).

## 5. Critic checklist

1. Module 0.61 m (or 0.60 m) and a 24 mm white grid face; tile thickness reads in edge views.
2. Edge profile matches the spec (square or tegular) and has a small bevel/shadow line.
3. Tile LR ≤ 0.82 (new) or 0.55–0.70 (aged); grid a slightly different white and glossier.
4. Fissures elongated and irregular, with pinholes; non-directional; no visible repeat over 3x3 tiles.
5. 4+ tile variants; a few sagging, stained, or newer-white tiles; perimeter wall angle present.
6. Troffers sit in the grid at 2x4 or 2x2 modules (fluorescent-troffer.md).

## 6. Builder prompt

> Build a 15/16" exposed-tee grid ceiling: 0.6096 m modules, white grid face 23.8 mm with a 1 mm edge round,
> tiles 0.603 m square and 15.9 mm thick with a 0.5–1 mm bevel, square lay-in (grid face 0.5–1 mm below the
> tile face) unless the spec says tegular. Tile material: painted mineral fibre, albedo Y 0.78 new / 0.60–0.70 aged,
> roughness 0.85–0.95, height from elongated irregular fissures (2–15 mm long, 0.5–2 mm wide, 0.5–1.5 mm deep,
> 10–25 % of area) plus scattered 1–1.5 mm pinholes. Bake one tile at 2048 px with half a tee per side. Make 4–8
> variants (seed, 90° rotation, stains with rings, yellowing) and 5–15 % sag 3–10 mm. Perimeter wall angle 22 mm.
> Cite Cortega/Prelude numbers from this file.

## 7. Addendum 2026-12-14: Level 0 ceiling, one texture tile = one grid module (stage 0 for `l0-ceiling-tile`)

Lore note `60-lore/levels/level-0.md` revision 51 (Wikidot), Field description "Ceiling": suspended drop ceiling
of off-white acoustic tiles (about 0.6 x 0.6 m grid) at about 2.6-2.8 m; recessed 0.6 x 1.2 m troffers; **square
air-return vents in some tiles** (`3.jpg`, `5.jpg`). Looked at `oglevel0.jpg`, `3.jpg`, `4.webp`, `5.jpg` (reference only).
What they show: a very finely textured, nearly uniform off-white (yellowed by the light) surface; the grid is only
a faint, low-contrast set of lines (a thin shadow line either side of a same-colour white bar), so the grid must
be present but subtle; a vent reads as a small dark louvered slot or rectangle in `3.jpg`.

**Numbers for the baked tile (module 0.6096 m = 24 in, T1/T3; Cortega is Pattern E, medium texture, LR 0.80, T1):**
- Visible tile face = module minus one tee face: 609.6 - 23.8 = 585.8 mm. The tile texture is centred on the
  module, so each edge carries half a tee (11.9 mm) and the texture is wrapped by the tee joint lines.
- Square lay-in: the tee face sits 0.5-1 mm proud of the tile face (section 2); a contact shadow of about 3 mm on the
  tile beside the tee; tee corner rounded (face edge radius about 1 mm, [MEM]). Tegular and Suprafine (14.3 mm)
  are alternatives, not baked.
- Fissure statistics to hit (section 2, [MEM]): elongated, 2-15 mm long, 0.5-2 mm wide, 0.5-2 mm deep, 10-25 percent
  of the area, plus pinholes 1-1.5 mm at 0.5-1 per cm2. Check: the baked coverage is MEASURED and written to
  the manifest; do not claim it.
- Texel density: 1024 px per 0.6096 m = 1,680 px/m (0.595 mm per px); 2048 px = 3,360 px/m. Tee face 23.8 mm =
  40 px at 1024. Fissure widths 0.5-2 mm are 0.8-3.4 px at 1024: **below the 6 px rule**, so they are stochastic
  texture (averaged by mips), not repeating shapes; the pinholes are 1.7-2.5 px (same rule). The tee edge
  rounding (1 mm) is 1.7 px and is carried by the normal map only.
- Return vent variant (assumed, not in a datasheet): square grille 0.4064 m (16 in) across with a 15 mm frame, parallel
  louvres at 14 mm pitch (6 mm slots, 8 mm slats), slots dark (plenum shadow), slat Y about 0.55, frame like the tee
  white. Painted steel/aluminium; metalness stays 0 in the map as painted.
- One tile = one module, so every tile of a ceiling is identical; **per-tile variation (sag, stain, tone,
  replaced white tile, missing tile) is an engine layer**: part Color jitter 2-5 percent and 90-degree rotation
  (fissured is non-directional, T1), per research/roblox/materials-pbr.md section 6.
