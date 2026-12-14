# Licences: what may enter the kit's inputs and outputs

Compiled 2026-12-14 from the kit research (read at source unless stated). Terms change: re-check a
licence before relying on a row, and write the check into `provenance.json`. This is a working
summary, not legal advice.

## The rule for other commercial games

Frames, captures, models, textures and audio from other commercial games (including other
Backrooms games) are **reference only**: look at them if you must, but they are never committed,
never copied into `refs/` in a repository, never used as a bake source, and **never fed to
image-to-3D, text-to-3D or texture generators**. A generator's terms usually make the uploader
warrant rights to its inputs. A game frame is not evidence of a real product either: study the real
object (a photograph, a datasheet) instead. A provenance entry of class `commercial_game_media`
may only allow `reference` and must have `committed: false` (the schema enforces this).

## Allowed (commercial use, with the stated care)

| Source or kind | Terms (as read) | Care |
|---|---|---|
| Physically Based database and API (physicallybased.info) | CC0 1.0 stated in the API headers | Data only; keep the reference URLs the entries carry |
| ambientCG | CC0 1.0 for files and previews | Cleanest texture source; record the asset id |
| Poly Haven assets | CC0 | Use the official API (the Blender MCP import uses it); never scrape; the site's example renders and text are not CC0 |
| Infinigen procedural materials | BSD-3-Clause | Keep the copyright notice in any ported builder file |
| MaterialX | Apache-2.0 | Standard and examples; low direct value |
| Material Maker (the tool) | MIT unless stated | Outputs you make are yours; community-library materials are unlicensed until each says otherwise |
| Manufacturer data sheets and standards | Facts and numbers are quotable with a citation | Do not copy the sheet into the repo; copy the number and the URL |
| Your own photographs, renders and scripts | Yours | Record them as `own_work` |
| Blender and its Python API | GPL; scripts you write are yours | Fine to use; only redistributing GPL add-on code matters |
| Blender MCP servers (community and Lab) | GPL-3.0-or-later | Fine to use. Set `DISABLE_TELEMETRY=true` for the community server; both run unsandboxed code |

## Allowed with attribution or a paid plan

| Source | Terms | Care |
|---|---|---|
| Poly Pizza models (via the Blender MCP) | Often CC-BY | Track the credit line in `provenance.json` (`attribution`) |
| Meshy, Tripo, Hyper3D Rodin | Commercial rights depend on the plan; free tiers carry credit or retained rights | Paid plan or nothing; inputs must be owned; never a game frame |

## Avoid

| Source | Why |
|---|---|
| Hunyuan3D 2.1 (Tencent Community Licence) | Not valid in the EU, UK and South Korea; outputs may not be used or displayed outside the territory; a worldwide game breaks it. Includes the Hunyuan backend of any MCP |
| FLUX.1 [dev] | Non-commercial model; clauses on its outputs conflict; avoid for shipped textures |
| ShareTextures | "Custom CC0": no automated download, no embedding in tools, redistribution needs permission. A human may download one file; an agent may not |
| VLMaterial dataset | CC BY-NC 4.0: do not ship or mine it |
| CHORD (research-only), MoGe, UniDepth, Depth Anything V2 (B/L/G sizes) | Non-commercial |
| TRELLIS.2 | Code is MIT but its rendering dependencies carry NVIDIA licences, historically non-commercial; check before any commercial use |
| Community SKILL.md and prompt packages | Supply-chain risk (prompt injection found in a large share of tested skills) and often unlicensed. Write our own; never install from a directory |
| Scraping any site | Terms forbid it for several sources above |

## Ideas only (read, do not copy code or text)

| Work | Licence | What we took |
|---|---|---|
| BlenderAlchemy | None stated (all rights reserved by default) | One difference at a time; pairwise left/right judge; breadth then depth |
| BlenderGym | None stated | Spend critique budget on a separate verifier |
| LL3M | Academic and evaluation licence, non-commercial | Roles (planner, coder, critic, verifier); docs retrieval; verifier checks each fix; edit not regenerate |
| VLMaterial code | MIT code, NC dataset, LLaMA-based weights | Materials as small parameter-exposed programs |
| MaterialApprentice | None seen | Recipe before code; execution filter; edit in recipe space |
| BlenderWorld | None confirmed | Hidden binary rubric; programmatic plus VLM judging; eight views; check against the spec |
| MeshCoder | Not verified | A small high-level modelling API is easier for a model than raw mesh code |

Our templates paraphrase the ideas in our own words. When adding a template, do not paste another
project's prompt text.

## What the project must record

For every third-party input: `provenance.json` row with URL, licence class and name, how it was
obtained (manual download, official API, MCP tool, own capture, read without copying), the date,
allowed uses, and whether the file is in version control. A bake or export lists the provenance ids
it used (`bake.json`, `export.json`). If an input's licence is unknown, its only allowed uses are
`reference` and `measured_values`, and it is not committed.

## Owner decisions this file does not make

The kit repository has no licence file yet; the owner decides it. Shipping any asset to an engine
(including uploads) needs the owner's explicit yes per batch, and that yes is a separate matter from
the licences above.
