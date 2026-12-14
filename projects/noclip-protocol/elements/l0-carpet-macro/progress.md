# l0-carpet-macro progress

## 2026-12-14, first build (`rk macro`, kit unreleased after 0.3.0)

Built `work/macro/1024` (manifest copy: `macro-manifest.json`): W 14.63 m, 1024 px, texel 14.3 mm, seed 1214.
Deviation statistics: blotch std 0.0375 (2 sigma = 0.075 as specified), crush peak 0.04, total std 0.049,
p2.5 / p97.5 -0.097 / +0.089, max |dev| 0.126. Mean multiplier 1.0000, grey mean 0.5000; wrap-step ratio
1.0-1.2 (tiles). Tests: `tests/test_macro.py` 6, suite 99 passed, 0 failed.

Previews `work/previews/v1/{plain,overlay}_eye_{1,3,10,25}m.png` (Standard view, calibrated rig, tile v6/1024
with sheen 0.5, floor 400 m, eye height 1.2375 m; `overlay_2x2.png` is the map tiled 2 x 2 at contrast x4).
Manifest: `preview-manifest.json`.

What I see, honestly. At 3, 10 and 25 m the plain floor is a flat tone; with the overlay it breaks into soft
low-contrast cloudy patches, and it reads less clean without looking dirty: the patches are wide and
gentle, no stains, no repetition visible in the renders (the x4-contrast 2 x 2 map shows the 14.6 m repeat,
the real contrast does not). At 1 m the overlay is almost invisible: its features are 0.5 m and larger, so
at 1 m it is a slow gradient; the 1 m read stays the tile's job. Weak points: the patches are tonal only, and
darkening black on a yellow carpet shifts the dark areas slightly green-grey (a property of the multiply, a
hue-keeping darken would use the tile hue and could be added); the first crush shape (1.4 x 0.4 m) looked
like water ripples and was reduced to 0.9 x 0.5 m; the look is still mottle, not the owner's
"old carpet" blotches, so the amplitude (spec 0.05-0.10) is the first knob: try 0.10 in game. Also
unchecked in the engine: blend space and Texture origin (see recipe.md).
