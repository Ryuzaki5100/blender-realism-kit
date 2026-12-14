# l0-carpet-macro recipe

Research cited: `research/blender/carpet-loop-pile.md` section 2 (macro variation: seams, lanes, shading
patches, stains) and section 5 items 1-4 (far read; macro layer 0.5-3 m blotches +-5-10 percent);
`research/roblox/materials-pbr.md` section 6 item 4 (macro overlays: a few large low-opacity `Texture`
instances, different offset per chunk), section 2 (texture size), section 3 (alpha is ignored on a
MaterialVariant colour map, so the overlay is a `Texture`, not a variant map).

Tool: `rk macro build recipe.json --out work/macro/1024 --tile <v6 maps>` (numpy, one second).

| Layer | What | Numbers | Source |
|---|---|---|---|
| blotch | 4 octaves of Gaussian-correlated tileable noise, soft-clipped, luminance only | cells 3.0 / 1.5 / 0.8 / 0.5 m, weights 1 / 0.7 / 0.5 / 0.35, amplitude 0.075 (2 sigma) | playbook s5.2 (cells, amplitude); weights assumed |
| crush | pile-lay patches, anisotropic noise through tanh, two-tone with soft edges | 0.9 x 0.5 m, peak 0.04 | assumed (playbook s2.3 gives no number) |
| seams | strip tone step + dip every 3.6576 m | amplitude 0 (off) | lore: one continuous carpet; step 0.03 assumed |

Size: W = 4 x 3.6576 = 14.63 m; 1024 px = 14.3 mm per px, a 0.5 m cell is 35 px. 2048 would only help a
cell under 0.3 m (meso tone, which belongs to the tile or a 2048 build).

Roblox use: `Texture` on the floor part, Face Top, Color3 white, Texture = `l0_carpet_macro_overlay_rgba.png`,
`StudsPerTileU = StudsPerTileV = 65.024` (14.6304 m / 0.225), `Transparency = 0` (baked amplitude; raise to
weaken), OffsetStudsU/V seeded per chunk from the chunk's world origin modulo 65.024. Darkening pixels are
black with alpha 1 - m (exact multiply for a linear blend); lightening pixels carry the tile hue at full
brightness so they do not wash toward white. Unverified in Studio: the blend space (if gamma, the effect
is about 2.2 x too strong: rebuild `overlay.blend=srgb` or Transparency about 0.55), the Texture origin
convention, and a 4K / alpha cost on low devices.

Not baked (needs room layout, generator work): traffic lanes (door to door, 0.61 m, darker 10-20 percent,
roughness -0.1), stains and damp decals (15-35 percent darker, soft edge, tide line), roughness/sheen
macro (flattened pile glossier), meso tone at 3-8 cm (+-5 percent; tile or a 2048 map), quarter-turned
tile checkerboard (not applicable to broadloom).
