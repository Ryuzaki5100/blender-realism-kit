# Carpeted interior stairs in an office building (flight, landing, core)

Researched 2026-12-15 for `projects/noclip-protocol/elements/cx-stair/`, reusable for any carpeted stair.
Tags: **[SRC]** read at source; **[SUM]** search summary; **[DER]** derived from sourced numbers; **[MEM]** to verify.
No source for this topic has a free licence except the UK Approved Document (OGL); the others are facts-only.

## 1. Sources

| # | Source | What it gives | Tag |
|---|---|---|---|
| S1 | Approved Document K 2013, https://assets.publishing.service.gov.uk/media/60d5bdcde90e07716f516cfd/Approved_Document_K.pdf (OGL v3) | Table 1.1: general access stair rise 150-170 mm, going 250-400 mm; utility 150-190 / 250-400; 2R+G 550-700 mm. 1.5 uniform rise and going in a flight. 1.6 non-dwelling: risers not open. 1.7 nosings contrast visually, at least 55 mm wide on tread AND riser; avoid protruding nosings, at most 25 mm. 1.34 handrail top 900-1000 mm from pitch line; both sides if 1000 mm or wider. Flights between landings: general access 12 risers max, utility 16 (designingbuildings.co.uk summary). | SRC |
| S2 | Gradus ADM3 Square nosing (listing), https://safetyflooring.uk.com/gradus_stair_nosing_adm3_square~dsf~1548407436.htm | Aluminium channel, 55 mm tread x 55 mm riser, 5 mm gauge, coloured insert, for carpet in heavy-use areas; fixed with adhesive or screws with insert pips. | SRC |
| S3 | Tredsafe AA124, https://tredsafe.com/product/aa124/ | Anodised satin aluminium carpet nosing, 10 mm drop, 53 mm insert, 0.548 kg/m (2700 kg/m3 gives about 203 mm2 section, about 3 mm wall over a 65 mm developed width [DER]). | SRC |
| S4 | Bremworth fact sheet, https://cdn.shopify.com/s/files/1/0665/9421/0082/files/Loop_Pile_Carpet_on_Stairs.pdf | Loop pile wrapped on stairs needs a nosing radius 18-25 mm; chunky loops "grin" (backing shows) over tight curves; nosing trim removes it. | SRC |
| S5 | Bob Vila, https://www.bobvila.com/articles/how-to-install-carpet-on-stairs/ | Waterfall (drop from tread edge, not fixed to the riser) vs Hollywood (wrapped over the nosing, stapled under); tack strip 1/4 in from tread back and riser bottom. Residential method. | SRC |
| S6 | Retail/manufacturer photos (see provenance.json ids snuk_*, tredsafe_aa124_img, saddleback_shaw, carpetnow_stairs) | Appearance of real office stairs. | SRC, images |
| S7 | IBC summaries (humboldtcountynv.gov commercial stair handout; lapeyrestair.com): US riser max 7 in (178 mm), tread min 11 in (279 mm), nosing 3/4-1 1/4 in where tread under 11 in, handrail 34-38 in (864-965 mm), graspable 1 1/4-2 in (32-51 mm), wall clearance 1 1/2 in. | SUM |
| S8 | Roppe / vinyl wall base data already in `drywall-skirting-junctions.md` D1: 101.6 mm high, 3.2 mm, no-toe with carpet. | SRC (prior) |

## 2. How stairs in this kind of building are really carpeted

1. **Structure**: a concrete (or steel-pan, concrete-filled) stair; solid risers; a sloping soffit "waist"; side strings that are
   closed (a wall or a stringer plate), painted or carpeted. Open risers are not allowed in non-dwellings (S1 1.6).
2. **Floor covering, commercial method** (S6 photos): carpet tile or roll cut into **separate tread and riser pieces**, glued down
   (no tack strip, no pad). The **tread piece stops at the nosing trim**; the **riser piece** runs from under the nosing lip down to the
   next tread, butt-joined to the tread piece at the back of the tread. Joints are square cut edges, visible as a hairline.
3. **Nosing trim** (S2, S3, S6): an aluminium channel, anodised or mill finish, **55-65 mm on the tread** and **33-65 mm down the
   riser** (55 + 55 meets S1 1.7), square or slightly radiused nose, a **coloured, ribbed anti-slip insert** (PVC or rubber, 30-53 mm
   wide) that contrasts with the carpet. Carpet tucks into the channel; no wrap.
4. **Wrapped alternative** (S5, saddleback photo): carpet goes over the edge in one piece (Hollywood) or drops (waterfall); the edge is a
   rounded roll (radius 18-25 mm for loop pile, S4). Cheaper, wears and shines at the edge; some offices add a tape strip.
   The owner's catalog already says "aluminium nosings", so the aluminium channel is the primary build; the wrap is recorded as the
   alternative.
5. **Walls and strings**: wall base (no-toe vinyl, 101.6 x 3.2 mm, S8) raked along the pitch line; closed strings are painted
   plaster/steel; carpet sometimes lines the string (carpetnow photo). Handrails: wall-mounted round or flat steel on brackets, or
   a balustrade (glass on steel posts) on an open side.
6. **Landing**: the same carpet (a different laying direction is normal), wall base all round, a nosing at the top step.

## 3. Wear (cause, effect, place)

- Foot traffic climbs along the middle and near the handrail: **pile flattens and reflects differently (lighter, glossier)** in the
  front 60-100 mm of each tread behind the nosing, widest in the centre and beside the handrail (S6 saddleback: shiny worn edges).
- Heel scuffs at the riser base: slight darkening of the riser piece's lower 50 mm. (assumed)
- Grease/dirt line along the wall base (filtration soiling) is already a carpet-element layer.
- **No stains**, no red, nothing that reads as a smear (owner rule 2026-12-15).

## 4. Numbers this build uses (all traced in spec.json)

Rise 160.7 mm and going 257 mm for the 28-riser flight (inside S1); the 14-riser core flights have 160.7 / 225 mm (going 25 mm short
of S1); the 6-riser local flight has 150 / 600 mm (going far over S1: a shallow stepped ramp). 2R+G: 578 / 546 / 900 mm.

## 5. Common mistakes (critic checklist)

- Carpet as one flat slab on a staircase block; no separate riser piece, no hairline joint at the tread back.
- Nosing missing, or a plain metal bar with no insert, or an insert the same colour as the carpet in the Blender render.
- Carpet as thick as a mattress: it is 5 mm, not 25 mm. The nosing stands 1-3 mm proud of the carpet, no more.
- Perfectly sharp tread edges, no nose radius; sharp stringer corners; no wall base.
- Uniform wear on every tread, or wear as stains. Wear is a lighter, flattened band behind the nosing, differing per tread.
- Handrail 60 mm thick or at 600 mm: round steel 42 mm at 900-1000 mm. (The game envelope keeps 3.0 studs above the pitch line, the
  height of an avatar's hand; spec records the real value.)
- Treads that differ in height or depth (S1 1.5), open risers, nosing that overhangs more than 25 mm.

## 6. Builder prompt paragraph

> A carpeted office stair: solid concrete steps, carpet (the level's own, 5 mm backed) in separate tread and riser pieces with a
> square butt joint at the back of each tread; a satin aluminium nosing 55 mm on the tread and 55 mm down the riser, 3 mm wall, 12 mm
> nose radius, with a 40 mm ribbed dark PVC insert, proud of the carpet by about 1-2 mm; a painted closed stringer or wall with a
> 101.6 x 3.2 mm no-toe base raked along the pitch line; optional round steel rail 42 mm. Wear: a lighter, flattened pile band in the
> first 80 mm behind each nosing, strongest in the middle and near the rail, different per tread. No stains.
