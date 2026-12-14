# Aged wallpaper (vinyl or paper, stripe or pattern): yellowed, damp, seamed

Researched 2026-12-14. Tags as in `carpet-loop-pile.md`: [SRC] read at source, [SUM] search summary,
[DER] derived here, [MEM] practitioner knowledge to verify.

## 1. Sources

| # | Source | Date | What it gives | Licence |
|---|---|---|---|---|
| W1 | Wallcoverings Association WA-101 (2025), https://cdn.ymaws.com/www.wallcoverings.org/resource/resmgr/WA_W-101_2025_Final_.pdf | 2025 [SUM] | Type I light duty ≥ 7.0 oz/yd², Type II medium duty ≥ 13.0 oz/yd² (PVC-coated); refers to ASTM F793 | Standard, cite only |
| W2 | DreamScape 20 oz Type II spec, https://cdn.shopify.com/s/files/1/0119/7794/9280/files/DreamScape_Specification-20_oz_Type_II_040419.pdf ; Momentum spec sheets | [SUM] | Commercial Type II: 54 in wide, 20 oz per linear yard = 13.3 oz/yd²; "52/54 in" widths | Facts only |
| W3 | "How wide is a roll of wallpaper?", https://engineerfix.com/how-wide-is-a-roll-of-wallpaper/ + retail listings (Norwall, Brewster, 20.5 in x 33 ft) | [SUM] | Residential: 20.5–21 in (0.52–0.53 m, metric/European), 27 in (0.686 m, older US); commercial 48/54 in (1.22/1.37 m) | Facts only |
| W4 | Resene wallpaper problem solver, "curling edges", https://www.resene.co.nz/homeown/problem-solver/wallpaper/curling-edges.htm ; "paste on seams" | [SUM] | Edge lift from humidity cycling, too little paste at edges, edges drying faster, paste squeezed out at seams | Facts only |
| W5 | Deegan et al., "Capillary flow as the cause of ring stains from dried liquid drops", Nature 389, 827 (1997), https://doi.org/10.1038/39827 | [MEM] (well-known paper, not re-read) | Coffee-ring effect: solutes carried to the drying edge → dark sharp outer ring, lighter interior | Paper, cite only |
| W6 | ambientCG `Wallpaper001A/B/C`, `Wallpaper002A/B/C`, `WallpaperSubstance001` (2022-12-18), https://ambientcg.com/api/v2/full_json?q=Wallpaper | [SRC API] | CC0 wallpaper materials for calibration | CC0 |
| W7 | Polycount thread "peeling wallpaper" in SD, https://polycount.com/discussion/comment/2799574/ ; ArtStation "Victorian Wall Materials" with Wallpaper Damage Level | [SUM] | Peel = height mask cut + underlayer reveal + edge curl; damage driven by one parameter | Techniques only |
| W8 | 80.lv, Lee Borrer "Old house material" (SD decay layering), https://80.lv/articles/learn-how-to-create-old-house-material-in-substance-3d-designer | [SUM] | Decay layered as masks over a clean base | Technique only |
| W9 | PhysicallyBased "Office Paper" linear (0.794, 0.834, 0.884), rough 0.8; "Toilet Paper" (0.83, 0.835, 0.784), rough 1.0; API https://api.physicallybased.info/v2/materials (CC0, updated 2026-11-03) | [SRC API] | Bounds for clean paper albedo | CC0 data |

## 2. What the real thing is

**Roll widths.** 0.52–0.53 m (20.5–21 in) residential/European; 0.686 m (27 in) older US; commercial
Type II vinyl 1.37 m (54 in), double-cut seams (W1–W3). A 1990s US office was most often **54 in Type II
vinyl**; the Backrooms L0 photo reads more like residential 0.53 m rolls with a vertical stripe. Pick one,
cite it, and keep the seam pitch exact: seams are the strongest scale cue on a wall.

**Structure (vinyl, Type II)** [MEM]: PVC layer on fabric (osnaburg/scrim) backing, embossed (linen,
suede, stipple, "silk" stria). Emboss relief ~0.05–0.3 mm; reads only in grazing light and in
roughness. Paper wallpaper: no fabric, softer emboss, more wrinkling and tearing at damage.

**Ageing mechanisms and how each looks**
| Mechanism | Look | Scale |
|---|---|---|
| Yellowing (UV, nicotine, plasticiser and paste ageing; lignin in paper) [MEM] | Overall warm shift, stronger near ceiling (smoke/heat rise) and away from where furniture shaded it; blue channel drops most | whole wall, gradient over 1–2 m |
| Water tide marks (W5) | Soft-filled interior, **sharp darker brown outer rim 2–8 mm wide**, nested rings from repeated wetting; drips run down from leaks above, rising-damp band from the floor | 0.1–1.5 m stains; rising damp to 0.3–1.0 m height |
| Seam opening/lifting (W4) | Thin dark gap 0.3–1 mm, lifted edge 1–5 mm with a shadow, edge paler (paper fibres exposed) or darker (dirt) | every roll width, full height; worst at top/bottom and near damp |
| Seam dirt and paste stain | Slightly glossier or darker 5–15 mm band either side of a seam | every seam |
| Bubbles/blisters | 1–5 cm soft bumps, highlight on top | sparse |
| Mould | Grey-black speckle clusters, low on wall and corners, near damp | cm clusters |
| Scuffs | Grey horizontal marks at chair/trolley height 0.6–1.0 m, slightly glossy | local |
| Fading of the print | Pattern contrast drops 20–50 % in the most exposed areas | gradient |

**Albedo (linear) targets** [DER from W9 and Level 0 palette work]:
- Clean off-white paper/vinyl: Y 0.70–0.82 (W9 paper is ~0.83).
- Yellowed Level 0 wallpaper ground: Y **0.45–0.60**, with R:G:B roughly 1.00 : 0.90–0.95 : 0.55–0.70
  (blue suppressed). Stripe/pattern ink: ΔY 5–15 % from the ground; low contrast is the key to the look.
- Tide-mark rim: Y 0.6–0.8 of the surrounding ground, hue toward brown (more red than green, low blue).
- Roughness: vinyl 0.45–0.65 (satin), paper 0.75–0.9; seams and scuffs ±0.1; damp areas −0.1 to −0.2.
Never let a stain go below ~0.15 Y or the ground above 0.85.

## 3. Techniques

**Procedural (Blender nodes)**, recommended order (the SD layer order of W7/W8 transfers directly):
1. *Pattern*: object or UV coordinates in metres. Stripe = `fract(x / stripePitch)` thresholded and blurred
   (a soft 0.2–0.5 mm edge; printed ink edges are never pixel-sharp). Add print misregistration: shift the
   ink layer 0.1–0.3 mm and vary its density with a fine noise (5–10 % ±).
2. *Rolls*: `rollIndex = floor(x / rollWidth)`; per-roll random value drives a tiny tone offset (±1–2 %),
   a pattern vertical offset (drop match error 0–3 mm), and a slightly different yellowing level.
3. *Seams*: distance to the nearest roll edge → gap mask (0.3–1 mm, dark), lift mask (random 0–1 per seam
   segment of 0.2–1 m length, height up to 1–3 mm, shadow on one side), dirt band (5–15 mm).
4. *Emboss*: a fine noise or stria in height only (0.05–0.2 mm), roughness follows it.
5. *Ageing*: vertical gradient (more yellow high up), large soft noise (0.5–2 m) for uneven yellowing.
6. *Water*: shape = noise-distorted blob; rim = `smoothstep` band at the blob edge, darker and browner;
   nested rings by repeating the threshold at 2–3 levels; drip trails = stretched noise downward from the
   source. Damp area: roughness down, slight darkening.
7. *Peel* (sparingly): lifted flap geometry or a height step with the substrate (plaster/drywall) revealed.

**Photo-sourced**: use a CC0 wallpaper scan (W6) only for calibration or as the print layer; capture under
flat, cross-polarised light if shooting our own (removes specular, gives true albedo); delight, then
re-tile with the seam at the tile edge so the roll width is exact. Do not use Textures.com or Fab
"NoAI" items in an agent pipeline (see realism-principles.md §8).

**Bake / game**: the wall material is a **tile one roll wide (0.53 m or 1.37 m) by 1–2.5 m tall**, seams
inside the tile at the edges, plus separate decal-like layers (stains, tide marks, scuffs) so they do not
repeat with the tile. Texel density ≥ 1024 px/m (realism-principles.md §6).

## 4. Common mistakes

- Seam pitch wrong or missing → wall loses scale; seams too dark/wide (a grout line).
- High-contrast pattern; real aged L0 paper is low-contrast monochrome yellow.
- Uniform yellow; real yellowing is uneven, stronger high up and in exposed areas.
- Stains as dark blobs without a rim; real water stains are paler inside with a sharp rim.
- Stains repeating with the tile.
- No roughness variation (seams, scuffs, damp all change gloss).
- Albedo too saturated or too dark (yellow walls in L0 photos look saturated because of the light, not the
  albedo).

## 5. Critic checklist

1. Seams at exactly the chosen roll width; visible but subtle (< 1 mm gap, slight lift in places).
2. Pattern contrast ΔY ≤ 15 %; soft ink edges; per-roll tiny tone differences.
3. Ground albedo Y 0.45–0.60 linear, blue suppressed; no pixel above 0.85 or below 0.15.
4. Yellowing uneven over metres, stronger high up.
5. At least one tide-mark stain with a sharp darker rim and a paler interior; not tiled.
6. Roughness varies with emboss, seams, damp, scuffs.
7. Grazing light shows emboss and lifted edges with their shadows.

## 6. Builder prompt

> Make the wallpaper as a roll-width tile (0.53 m wide unless the spec says 1.37 m) with the seam at the tile
> edge: vertical stripe pattern from metre-space UVs, ink contrast ΔY 5–15 %, soft 0.2–0.5 mm ink edges, slight
> misregistration. Ground albedo linear Y 0.45–0.60 with blue suppressed; per-roll tone ±1–2 %. Seams: 0.3–1 mm
> dark gap, a dirt/paste band 5–15 mm, random lifted segments up to 2 mm high with a shadow. Emboss 0.05–0.2 mm
> in height and roughness (vinyl 0.45–0.65). Put yellowing gradients, tide-mark stains (pale interior, sharp
> darker brown rim 2–8 mm, nested rings) and scuffs in separate non-tiling layers. Check at 0.5 m grazing and
> at 3 m frontal; cite every number to the spec or this file.
