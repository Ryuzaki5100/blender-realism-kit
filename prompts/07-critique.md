# 07 Critique (blind, scored, pairwise)

**Purpose.** An independent agent that did not build the element says what it sees, scores it
against defined axes with evidence, and, for stubborn axes, picks between variants. Output is a
numbered fix list the builder can act on.

Inspiration: the game project's blind critic (Round A / Round B); BlenderAlchemy's pairwise
left-or-right judge (unlicensed; method only); LL3M's critic that emits a numbered fix list;
BlenderWorld's hidden binary rubric; Anthropic's advice to let the model crop and zoom and to name
concrete faults to avoid.

## Metrics first, critic second

The vision critic alone cannot drive a fix loop: scores sit at 6 or 7 for rounds on end and say little
about which way a change moved. So a round meets the machine gate **before** any critic sees it.

1. Render the round (stage 6) and crop the same region the references cover. Give each crop its
   metres per pixel (from the camera, or the texture's texel density) so the scale can be matched.
2. Run `rk compare --candidate {crop} --ref {ref} [--ref ...] --cand-mpp {m} --ref-mpp {m}
   --previous {dir}/compare-{n-1}.json --out {dir}/compare-{n}.json`. It crops, matches scale and
   exposure (and says so), then reports Lab colour, spectrum, texture, repetition, edge-sharpness and
   flatness-at-distance distances. Round 1 has no `--previous` and is the baseline.
3. **Gate.** The round passes only if the combined distance fell and no single metric rose by more
   than the tolerance (both numbers are printed and in the JSON). A failed round goes back to stage 8
   with the metrics that moved the wrong way; **the critic does not see it**.
4. Only a round that passed goes to the critic below. The critic's score is the **second** gate.
5. Learned metrics (DINO, CLIP, LPIPS, DISTS) are a slot, not available until the owner approves a model
   download. Until then the critic and the metrics are the only judges, and the owner's blind A/B
   (stage 11) is the last.

The metrics are blunt: they do not know what a carpet is. A round can pass the gate and still be
wrong, which is what the critic and the owner are for. Do not tune to the metric alone: if every
metric improves but the picture reads worse, say so in `progress.md` and trust the picture.
References must come from the real product at a similar scale; soft low-resolution photos reward
smoothness, so say in the round notes what the references can and cannot resolve.

## Rules
- A **fresh agent**, not a fork. It gets images and words, nothing about how they were made.
- Send Round A alone. Only after it answers, send Round B to the same agent.
- It may crop and zoom. It must not measure from pixels or count tiles; if a size matters it asks
  for a measurement and the builder reads it from Blender.
- Review rounds are numbered; output is `{dir}/review-{n}.json` (schemas/review.schema.json).
- The hidden rubric (`rubric.hidden.json`) is scored by a separate call after Round B, so the
  critic's free answers are not shaped by it.

## Round A: blind (images only)

```
You are reviewing renders of one object or surface. You have no other information; do not guess
the project. Look at each image at full size.
{labelled_images}      # "Image 1: S01 flat 6.75 m, render" ...
Answer from the images only, in this order, briefly:
 1. What is this, and what is it made of? Name each material as a builder or supplier would, with
    finish, approximate module size and how it was made.
 2. How big is it? Give your estimate in metres and the cue you used (a known object, a joint).
 3. What would you expect to see with it that is missing?
 4. What is wrong with it as a real thing: built or aged in a way the real product would not be?
    List each item and its image. Separate these from rendering faults (seams, floating parts,
    repeated stains, flat lighting, razor edges), which you also list.
 5. Three words for what it is like to be near it.
Say what makes it look like a 3D render, if it does. Do not praise or soften.
{do_not}
```

Compare with the spec: the named material and size should match. A wrong material in answer 1
outranks every Round B score.

## Round B: scored against the intent and references

```
Now you may know what was intended:
 {intent_statement}
The specification, as a short table: {spec_table}     # product, finish, module, sheen, wear causes
Real references (look at each at full size): {labelled_reference_images}
Score each axis 0, 1 or 2 with the table below. For every score give one sentence of evidence
that names the image (and the crop, if any). For each score below 2, name the single most
visible fault and what you would expect to see instead. Describe the picture; do not suggest code.
{axis_table}
Finish with: the weakest image, and the one change that would improve it most. Give each fault an
id (R{n}-01, ...) and a severity (blocker, major, minor).
```

Axis table (generalised from the game project; extend per project):

| Axis | 0 | 1 | 2 |
|---|---|---|---|
| construction | Surfaces meet with bare lines; nothing holds anything up | Main parts right; joints or fixings missing | Joints, trims, fixings and thicknesses read as built |
| scale | Visibly wrong against a known object | Right overall, one part off | Every cue agrees |
| material_truth | Flat colour or noise | Right material, wrong finish, pitch or sheen | The named product is recognisable close up |
| wear_cause | None, or uniform dirt | Present but not tied to a cause or place | Each mark has a source you can point to |
| light | Even ambient or wrong colour | Right fixture and colour, wrong falloff | Pools, falloff and dead fixtures match the spec |
| palette | Off in hue | Right hue, wrong value or saturation | Matches under the scene's light |
| intent | A required quality is absent | Present at the wrong strength | Reads at its stated level |

Pass: no zero and at least 11 of 14 (drop an axis that does not apply and scale the mark).

## Pairwise (stubborn axes)

Use when an axis fails twice. The builder renders three variants that differ only on the failing
property, in the same shot, and does not say which is current.

```
Image 1: reference {ref_id}. Image 2 (left) and Image 3 (right) are two renders of the same
element, side by side in one picture. Which of left or right is closer to the reference in
{axis_name}: {axis_question}? One short reason that points at a visible difference. Then answer
exactly: LEFT or RIGHT.
```

Run every pair of the three (A-B, A-C, B-C) with positions swapped on a second pass; keep the
variant that wins consistently, and discard the pair if the two passes disagree. A persona line
("an experienced materials artist with a keen eye") is optional and helps little; the shots matter.

## Hidden rubric pass

```
Image set: {labelled_images}. For each check in the list below answer PASS, FAIL or CANNOT SEE with
one phrase of evidence. Do not infer from other checks.
{rubric_checks_without_intent}
```
Store as `rubric_result` in `review-{n}.json`; fraction passed is reported, not a gate by itself.

## Outputs
`review-{n}.json` with `round`, `answers` (A), `scores` (B), `items[]` with id, axis, evidence,
severity and fix hint, `pairwise[]`, `rubric_result`.

## Gate

Machine:
- `rk compare` gate passed for this round (`compare-{n}.json` has `gate.status` `pass`, or `baseline`
  for the first round); a round that failed it is not sent to the critic.
- `rk validate {dir}/review-{n}.json`.
- Each item has an axis, an evidence string that names an image id, and a severity; at most 3 items
  are tagged `fix` for the next round, ranked by severity (the rest are `deferred`).
- Material named in Round A is compared with the spec's `product` field by the builder; the result
  is written to `checks.json`.
- Pass rule above computed from the scores, not by the critic.

Vision: this stage is the vision check.

## On failure
Scores flat at the maximum: ask for the weakest image and a fault anyway. Scores contradict their
evidence: rerun the round with a new agent. After 3 rounds without a pass, stop and show the owner
the reviews.
