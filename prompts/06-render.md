# 06 Render

**Purpose.** A deterministic set of images the critic can judge: the element sample at three
distances plus the views that expose faults a few front shots hide.

Inspiration: BlenderWorld's use of eight auto-rendered views including side and top (to catch photo
cards and floating parts); Anthropic's vision guidance on image size and labelling; the Blender
manual's colour-management notes (AgX for the look, a neutral or standard view for material truth).

## Inputs
Geometry (stage 3), material (stage 4), lighting (stage 5), `realism.project.json`.

## Prompt (builder)

```
Render the review set for "{element}":
 - the element sample: flat square and floor-wall corner at the three distances
   (`rk sample` or sample.sample; neutral look) ;
 - eight views of the object or assembly: front, back, left, right, top, a low 3/4 and a high 3/4,
   and one 0.5 m close-up of the most visible junction (`rk views --dir {dir} --target object`, writes
   `{work}/renders/index.json`; copy or adapt it to `{dir}/render-index.json`);
 - the setting shots from the brief ({shots}).
Use the colour view transform {view_transform} for material judgement and AgX only for a separate
"look" set. Fixed seed, fixed exposure, long edge at most 2576 px. Write {dir}/render-index.json:
shot id, kind, camera, distance in metres, lens, seed, settings hash, file, kit version and commit.
Open every image yourself before handing over.
```

## Outputs
`{work}/renders/*.png`; committed: `{dir}/render-index.json` and the `sample` manifest copied to `{dir}/sample-manifest.json`.

## Gate

Machine:
- All shots in `index.json` exist as files; same seed and settings hash gives the same image hash
  on a re-render of one shot (determinism).
- No NaN, black or fully clipped frames (mean luma in a band; `render.auto_exposure` stats).
- Each image: at most 2576 px long edge, at least 200 px wide, labelled (`rk check images --dir {dir}`).
- Distances in the manifest equal the spec module-based distances.

Vision:
- The builder views each image: it shows what its id says, framing is level, the subject fills the
  frame at the stated distance.

## On failure
Black frame: check the world and light before touching materials. Non-deterministic: find the
unseeded node or sample setting. Three rounds, then stop.
