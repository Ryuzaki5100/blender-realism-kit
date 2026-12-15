# prompts/

The stage prompts for building and judging one realistic element with an agent. Start with
`00-conventions.md`; the growing list of faults to avoid is `do-not.md`.

| # | File | Gate in one line |
|---|---|---|
| 00 | `00-research.md` | Playbook in `research/` with sources, numbers, checklist; cited by the recipe |
| 01 | `01-reference-study.md` | Every reference has provenance; every part observed |
| 02 | `02-spec.md` | `spec.json` valid, sourced; hidden rubric written |
| 03 | `03-geometry.md` | Size, mesh and junction checks pass |
| 04a | `04a-source.md` | Sourced base (CC0 scan, photo or owner-approved generation), tileable, calibrated; owner's yes per download; baseline `rk compare` |
| 04 | `04-material.md` | Recipe compiles; maps within spec; tiles seamlessly |
| 05 | `05-lighting.md` | Sources match spec K and lumens |
| 06 | `06-render.md` | Complete, deterministic, labelled image set |
| 07 | `07-critique.md` | Blind read, scored axes, pairwise, hidden rubric |
| 08 | `08-fix-loop.md` | At most 3 changes; verifier marks each item |
| 09 | `09-bake.md` | Maps right size, convention, seamless |
| 10 | `10-export.md` | Round trip equals spec dimensions |
| 11 | `11-engine-check.md` | Engine capture passes Round C |

Schemas for the state files are in `../schemas/`. Licence rules in `../docs/licences.md`; the loop
in `../docs/workflow.md`. The agent skill that drives this is `~/dotfiles/skills/blender-realism/`.
