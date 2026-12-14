# Stage 0: research how the best make this thing

Run before reference study, for every new element type and every new look (a surface, a fixture, a
lighting setup, a post-process look). Skip only when `research/` already has a playbook for this
exact type that is under six months old; then read it and cite it.

Owner rule (2026-12-14): "scour the internet for how to make perfect x in roblox/blender, and then
use that info/prompts to start working on it", and document it so it is used again.

## Do

1. Name the element type plainly ("commercial level-loop carpet", "2x4 prismatic troffer").
2. Search widely, both sides of the pipeline:
   - **Blender / texture art:** artist breakdowns, Substance Designer and geometry-nodes graphs,
     scan-based workflows, papers, manufacturer datasheets for real sizes and finishes.
   - **The target engine** (Roblox by default): official docs first, then the developer forum and
     showcase breakdowns; note dates, because engine APIs change.
   - **Prompt libraries and agent workflows** for AI-driven asset creation not yet in
     `docs/prompt-sources` or `research/`.
   Prefer primary sources over SEO blogs. Record licences; never plan to download assets whose terms
   forbid automated or agent use (`docs/licences.md`).
3. Write or update `research/<side>/<topic>.md`:
   - sources (URL, author, date, licence);
   - the technique in plain words and why it works;
   - concrete numbers (metres, albedo and roughness ranges, node or property values);
   - common mistakes;
   - a critic checklist;
   - a short builder prompt paragraph.
   Add it to `research/<side>/README.md`.
4. In the element's `recipe.md`, cite which research file and which findings the recipe uses. A
   recipe step that contradicts a research finding says why.

## Gate

- The playbook exists, is cited, and has numbers, not only adjectives.
- At least one primary source per side (Blender and engine), or a note saying none was found.
- The critic checklist from the playbook is passed to the critic in stage 7 alongside the hidden
  rubric.
