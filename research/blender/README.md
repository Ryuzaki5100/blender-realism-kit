# Blender realism research playbooks

Researched 2026-12-14 for the Backrooms Level 0 office (Noclip Protocol), written to be reused across
projects. Each file has: sources (URL, author/date, licence), what the real thing is (numbers), techniques,
common mistakes, a critic checklist and a builder prompt. Evidence tags: [SRC] read at source, [SUM] search
summary only, [DER] derived from sourced numbers, [MEM] practitioner knowledge to verify, [PRIOR] already in
`~/roblox/backrooms/.claude/worktrees/pipeline-import/docs/pipeline/docs/prompt-sources.md`.

| File | Topic | Key primary sources |
|---|---|---|
| [carpet-loop-pile.md](carpet-loop-pile.md) | Commercial level-loop / Berber carpet: loop geometry, heather, sheen, far read | Interface, Milliken, Yale/Mines specs; heather-yarn patents; Blender Artists carpet thread (CC0 blend) |
| [wallpaper-aged.md](wallpaper-aged.md) | Stripe/pattern vinyl or paper wallpaper, yellowed, damp, seamed | WA-101 (Type I/II), roll widths, Resene problem solver, coffee-ring paper |
| [ceiling-tiles-tbar.md](ceiling-tiles-tbar.md) | Mineral-fibre tiles in a 15/16" T-bar grid | Armstrong Cortega data sheet (text extracted), Prelude XL, humidity/sag |
| [fluorescent-troffer.md](fluorescent-troffer.md) | 2x4/2x2 troffer: K12 lens, parabolic louvre, emission, colour, flicker | Plaskolite K12, Lithonia 2GT8, Day-Brite/Metalux parabolic, PhysicallyBased FL illuminants, DOE flicker |
| [drywall-skirting-junctions.md](drywall-skirting-junctions.md) | Painted drywall, cove base, corner beads, junction realism | Roppe wall base, paint LRV, GA-214 |
| [carpeted-stairs.md](carpeted-stairs.md) | Carpet-clad office stairs: tread/riser pieces, aluminium nosing with insert, wrap alternative, wall base, rail, code numbers, wear | Approved Document K 2013 (OGL), Gradus ADM3, Tredsafe AA124, Bremworth loop-on-stairs fact sheet |
| [elevator-car.md](elevator-car.md) | Passenger elevator car, landing entrance, T-rail shaft (1980s-90s office): ADA/EN numbers, sills, handrail, COP, brushed #4 | ADA ch. 4, TK/VA entrance details, T89 rail table, PhysicallyBased |
| [realism-principles.md](realism-principles.md) | Scale, bevels, layers, albedo/roughness, texel density, view transforms, licences, new agent sources | Blender 5.3 manual, PhysicallyBased (CC0), SceneCraft, Holodeck, MATch, DiffProxy |

Licence rule for all playbooks: only CC0 or own-built assets enter the pipeline; Textures.com and Fab
"NoAI" content are excluded for agent use (realism-principles.md §8).
