# Critic prompt (blind, prompts/07-critique.md) - PENDING, to be run by the orchestrator

Fresh agent, images and words only. Do not give it spec.json, recipe, scripts or this folder's other files.
Round A first (images only), Round B after it answers, then the hidden rubric as a separate call.
Image labels (Image k: <shot id>, <render|reference>, <provenance id>):
Image 1: S01 wall 1 m chevron, render
Image 2: S02 wall 3 m chevron, render
Image 3: S03 wall 1 m dots, render
Image 4: S04 wall 3 m dots, render
Image 5: S05 2x2 tiled colour map chevron, render
(files: work/previews/v4/)
Reference images (Round B only; reference-only, provenance ids in provenance.json): ogphoto (oglevel0.jpg), photo3, photo4, photo5 from 60-lore/_media/level-0/.

Round A: use the Round A prompt of prompts/07-critique.md verbatim with {labelled_images} and {do_not} = prompts/do-not.md.
Round B intent statement: "Aged wallpaper floor to ceiling in a 1990s office back room; two patterns; yellow comes from the light, not the paper; low contrast; slight seams every roll width." Lore: 60-lore/levels/level-0.md revision 51 (Wikidot).
Spec table for Round B: see spec.json fields product, dimensions (module, pitch), albedo, roughness. Add the checklist from the
research playbook (section 5/6 critic checklist of research/blender/wallpaper-aged.md).
Builder has NOT opened rubric.hidden.json (not written by the builder). Rounds used: 0 of 3; at most 3 changes per round.

Round 2 (2026-12-14): fixes from review-1 applied; images re-rendered in previews/v4. Use a fresh critic; rounds used: 1 of 3.
