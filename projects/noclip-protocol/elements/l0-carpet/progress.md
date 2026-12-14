# l0-carpet progress

Element id in the spec: `l0_carpet` (schema pattern forbids a hyphen). Project: noclip-protocol
(`metresPerStud` 0.225). Stage now: **2 done, awaiting the spec challenger (Prompt B)**. Stages 3 and 4 not started.

## Log (one dated line per decision or gate)

- 2026-12-14 Lore pack built (`lore-pack.mjs level-0 --links --no-videos`): note `60-lore/levels/level-0.md` revision 51, Gaps none. Field description and Article "The Carpets" read, all six pack images opened.
- 2026-12-14 Real-photo finding: the note's `2.jpg` and `oglevel0.jpg` are byte-identical to CC0 photographs (Bob Mazza, archive.org `backrooms-photos`); `3/4/5.jpg` are Alfarex renders. The 110-image archive set was scanned; five photos kept (mz157, mz159, mz160, mz161, mz164). None resolves individual loops (640 px).
- 2026-12-14 Stage 1 gate: `rk validate provenance.json --schema provenance` ok; `rk check provenance`: 32 pass, 0 fail, 7 warn (six web pages classed `proprietary_other` and `lore6` licence unknown: reference/measured values only, not committed). `rk check images` skips (it finds no images under the element dir), so image size was checked by hand: smallest ref 500 px wide, largest 800 px. Every part (field, seams, wall edge, stains, wear) has at least one observation in `references.md`. Commit d9dd7dd.
- 2026-12-14 Decision: spec names the datasheet values for **modern** loop tiles (Interface Employ Loop, Tarkett Loop Stitch) as the nearest read product; the 1980s broadloom itself is unmeasured (gap G1).
- 2026-12-14 Decision: albedo luminance anchored to datasheet light reflectance (Y 0.126 to 0.287), chroma assumed brownish beige (a* 3, b* 15). Photos not used for chroma: same room is brown-pink (mz157) and tan-yellow (mz159).
- 2026-12-14 Decision: no seam, no tile, no texture repeat in the spec (`modulePitch` nulls with reasons): lore says seamless single piece. Broadloom roll widths 3.66 to 4.57 m recorded only as the interval of a hidden seam.
- 2026-12-14 Stage 2 gate: `rk validate spec.json --schema spec` ok, `rk check schemas` pass (3). Physical bounds: albedo channels 0.071 to 0.358, roughness 0.85 to 1.0, IOR 1.49 to 1.565, all in range. Share of `assumed` among non-null values: 4 of 12 (albedo, roughness, metalness, stainDiameter) = 33 percent, below the 40 percent flag; one of six wear rows is assumed.
- 2026-12-14 `rubric.hidden.json` written: 14 binary checks (RB-01 to RB-14). Builders of stages 3+ must not read it.

## Open (for the orchestrator or owner)

- Prompt B challenger not run: it needs a different agent. Run it on `spec.json` and `references.md` (not on this log).
- G1 loop diameter, face weight and pile height of the real 1980s broadloom: null or modern-tile range.
- G2 true fibre colour in neutral light: chroma is assumed.
- G4 no close-up photograph of the carpet exists in the 110-image set; a sub-metre photo would resolve loops.
- G5 how dark damp carpet gets (Nutmeg Y 0.126 stands in).
- `spec.schema.json` has no sheen field: sheen weight 0 to 0.1 is only in the roughness note.
- `rk check images` found no images under the element or `work/refs`: the check may need a different layout; reported to the kit worker, not fixed here.
- Contradictions with the game config are listed in the stage report (palette hue, `studsPerTile` 6, `transparency` 0.2 overlay).
