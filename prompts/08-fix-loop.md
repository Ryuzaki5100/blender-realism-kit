# 08 Fix loop and verifier

**Purpose.** Turn a review into at most three changes, apply them as edits to the script or recipe,
and have a separate verifier mark each item applied, not applied or regressed.

Inspiration: BlenderAlchemy's single-difference tuning (ask for the most visible difference, the
parameters responsible, then change only those); LL3M's verification agent that re-renders and
checks each critique item was applied (non-commercial licence; method only); Anthropic's
draft -> review -> refine as separate calls.

## Inputs
`review-{n}.json`, `build_{element}.py`, `recipe.md`, `spec.json`, the renders before the change.

## Prompt A: plan the round (builder)

```
Read review-{n}.json. Pick at most 3 items, highest severity first, from different causes if you
can. For each: the item id; the one recipe parameter or script line that causes it (quote it);
the change, with old and new values inside the recipe range and consistent with spec.json; the
shots that will show it. Write the plan to progress.md before editing. If an item needs a value
that is not in the spec, add it to stage 2 first (with a source or "assumed").
{do_not}
```

## Prompt B: apply (builder)

```
Apply exactly the planned changes by editing the existing file. Do not regenerate it. Do not
change anything not in the plan. Rerun the affected renders under the same seed, camera and
exposure. Save them as {work}/renders/r{n}-{shot}.png next to the pre-change images. When a review passes, copy the approved shots, shrunk to at most
1024 px, to `{dir}/approved/` and commit them.
```

## Prompt C: verify (verifier, a fresh agent)

```
You did not make these changes. For each fix item below you get: the item (axis, evidence, what
the critic expected to see), a BEFORE image and an AFTER image of the same shot.
{items_with_labelled_image_pairs}
For each item answer: APPLIED (the fault is gone or clearly reduced), NOT_APPLIED (no visible
change), or REGRESSED (worse, or something else got worse). One sentence of visual evidence each.
Also list any new fault you see in AFTER that was not in BEFORE. Do not suggest fixes.
```
Write `{dir}/verify-{n}.json` (schemas/verify.schema.json).

## Gate

Machine:
- The diff of the round touches only the files and lines in the plan (`git diff --stat` matches
  `progress.md`).
- At most 3 changes this round and at most 3 rounds this stage (counted from `progress.md`).
- Every item in `verify-{n}.json` has a status, and every status other than APPLIED has a decision.
- Re-run the stage's machine checks; none that passed before now fails.

Vision: the verifier's answers.

## On failure
- NOT_APPLIED: the change was too small or in the wrong place; redo that item only.
- REGRESSED: revert that change (`git checkout` the file from before the round), log it in
  `progress.md`, and carry the item to the next round with a different parameter.
- After the third round without all items applied and no new blocker, stop and show the owner.
- Never close a review item because the verifier is unsure; unsure counts as NOT_APPLIED.
