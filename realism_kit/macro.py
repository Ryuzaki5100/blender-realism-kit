"""macro: tileable LARGE-SCALE overlay maps (blotches, pile-crush patches, broadloom seams).

A micro tile (a 0.325 m loop patch) is sharp but repeats every 0.325 m and averages to one flat colour
by about 3 m. This module bakes the missing room-scale tone as a separate, much larger, seamless map
that an engine lays over the tile at an unrelated period. Numpy only (no Blender) for ``build``; the
preview half needs Blender and is imported lazily.

    rk macro build recipe.json --out DIR [--res 1024] [--seed N] [--set a.b=V] [--tile TILE_DIR]
    rk macro preview DIR --tile TILE_DIR --out OUT [--transparency 0.0]
    rk macro describe

The overlay is a **multiplier field** ``m = 1 + dev`` around 1.0 (luminance only, mean 1.0):

* ``<stem>_overlay.png``       16-bit grey, ``g = 0.5 * m`` (neutral grey 0.5; mean 0.5). For an engine
  that can multiply: ``result = base * 2 * g``.
* ``<stem>_overlay_rgba.png``  8-bit RGBA for an alpha-blended decal (Roblox ``Texture``). Pixels that
  darken are black with ``alpha = 1 - m`` (exactly ``base * m`` when the blend is linear); pixels that
  lighten are the tile's own hue lifted to its brightest channel = 1 (``K = c / max(c)``) with
  ``alpha = (m - 1) / (1/max(c) - 1)``, so lightening keeps hue instead of washing toward white. Alpha is
  dithered (seeded) before the 8-bit rounding so smooth gradients do not band.
* ``<stem>_layer_<name>.png``  each enabled layer alone (16-bit grey, same convention).
* ``manifest.json``            recipe, seed, size, texel, per-layer statistics, seam test, hashes.

All sizes are metres (one unit system; stud conversion happens only in the usage note). Layers:

* ``blotch``  soft tonal mottle: Gaussian-correlated tileable noise summed over octaves (cells in m).
  ``amplitude`` is the ~95 percent range: 2 sigma of the luminance deviation (peaks reach ~1.25x).
* ``crush``   pile-lay patches: anisotropic (long x wide) noise pushed through ``tanh`` into two-tone
  patches with soft edges; ``amplitude`` is the peak deviation.
* ``seams``   broadloom seams every ``widthM`` metres: per-strip tone step plus a faint dip at the seam.
  Disabled (amplitude 0) unless the recipe says so: the Level 0 lore carpet is one continuous piece.

Everything is periodic by construction (FFT filtering on the torus), so the map tiles exactly; the size
``W`` is ``widths`` x ``broadloomWidthM`` so seams also land on the wrap.
"""

import json
import math
import os

import numpy as np

from . import kit_info, pngio
from .microsurface import _merge, gaussian_blur_periodic, resolve_refs

DEFAULT_RECIPE = {
    "kind": "carpet_macro",
    "seed": 1214,
    "res": 1024,
    "broadloomWidthM": 3.66,
    "widths": 4,
    "layers": {
        "blotch": {
            "amplitude": 0.08,
            "cellsM": [3.0, 1.5, 0.8, 0.5],
            "weights": [1.0, 0.7, 0.5, 0.35],
            "softClip": 2.5,
        },
        "crush": {
            "amplitude": 0.04,
            "lengthM": 1.4,
            "widthM": 0.4,
            "angleDeg": 0.0,
            "sharpness": 1.8,
        },
        "seams": {"amplitude": 0.0, "stepAmplitude": 0.03, "dipM": 0.02, "dipDepth": 0.5, "axis": "u", "edgeM": 0.02},
    },
    "overlay": {
        "tileMeanLinear": [0.36, 0.311, 0.135],
        "blend": "linear",
        "dither": True,
    },
}

SIGMA_PER_CELL = 1.0 / 2.5  # Gaussian sigma = cell / 2.5: a "cell" is roughly the full width of a blotch


def describe():
    """Recipe documentation as data (``rk macro describe``)."""
    return {
        "recipe": DEFAULT_RECIPE,
        "notes": {
            "broadloomWidthM, widths": "W = widths x broadloomWidthM (default 4 x 3.66 = 14.64 m): the map tiles, and so do the seams",
            "res": "pixels per side (1024 default: 14.3 mm per px, 70 px/m; a 0.5 m blotch is 35 px; use 2048 for cells below 0.3 m)",
            "layers.blotch": "cellsM / weights: octaves (m); amplitude = 2 sigma of the luminance deviation (fraction)",
            "layers.crush": "lengthM x widthM anisotropic patches at angleDeg, tanh sharpness; amplitude = peak deviation",
            "layers.seams": "amplitude 0 = off; otherwise a strip tone step (stepAmplitude) and a dip at each seam; axis u|v",
            "overlay.tileMeanLinear": "mean linear colour of the tile under it (sets the hue of the lightening pixels)",
            "overlay.blend": "linear (default) or srgb: the space the engine blends in; srgb pre-compensates the alpha",
            "$spec": 'any number may be {"$spec": "/json/pointer", "pick": "value|mid|lo|hi"} into recipe.specFile',
        },
    }


# ---- tileable fields --------------------------------------------------------------------------------
def _unit(a):
    a = a - a.mean()
    return a / max(a.std(), 1e-12)


def _gauss_noise(n, sigma_px, rng):
    return _unit(gaussian_blur_periodic(rng.standard_normal((n, n)), max(sigma_px, 0.5)))


def _aniso_noise(n, sigma_long_px, sigma_short_px, angle_deg, rng):
    """Tileable noise stretched ``sigma_long`` along ``angle`` (0 = +x) and ``sigma_short`` across."""
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.fftfreq(n)[None, :]
    t = math.radians(angle_deg)
    u = fx * math.cos(t) + fy * math.sin(t)
    v = -fx * math.sin(t) + fy * math.cos(t)
    k = np.exp(-2.0 * math.pi**2 * ((sigma_long_px * u) ** 2 + (sigma_short_px * v) ** 2))
    return _unit(np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * k)))


def layer_blotch(n, texel_m, p, rng):
    """Deviation field (fraction of luminance) of the soft blotches."""
    cells, weights = p["cellsM"], p["weights"]
    if len(cells) != len(weights):
        raise ValueError("blotch cellsM and weights must have the same length")
    z = sum(float(w) * _gauss_noise(n, c * SIGMA_PER_CELL / texel_m, rng) for c, w in zip(cells, weights))
    z = _unit(z)
    clip = float(p["softClip"])
    z = clip * np.tanh(z / clip)
    z = _unit(z)  # the soft clip lowered sigma: restore it so amplitude is exactly 2 sigma
    return (float(p["amplitude"]) / 2.0) * z


def layer_crush(n, texel_m, p, rng):
    """Deviation field of the pile-lay patches (two-tone, soft edges, peak = amplitude)."""
    z = _aniso_noise(n, p["lengthM"] * SIGMA_PER_CELL / texel_m, p["widthM"] * SIGMA_PER_CELL / texel_m, p["angleDeg"], rng)
    s = np.tanh(float(p["sharpness"]) * z)
    s -= s.mean()
    s /= max(float(np.percentile(np.abs(s), 99.5)), 1e-9)
    return float(p["amplitude"]) * np.clip(s, -1.0, 1.0)


def layer_seams(n, texel_m, p, rng, width_m, widths):
    """Broadloom seams every ``width_m`` metres; ``axis`` u = the strips run along v (seams are lines of constant x)."""
    amp = float(p["amplitude"])
    if amp <= 0.0:
        return np.zeros((n, n))
    coord = (np.arange(n) + 0.5) * texel_m
    strip = np.floor(coord / width_m).astype(int) % widths
    tones = rng.uniform(-1.0, 1.0, widths)
    tones -= tones.mean()
    tones /= max(np.abs(tones).max(), 1e-9)
    line = float(p["stepAmplitude"]) * tones[strip]
    d = np.abs(((coord + width_m / 2) % width_m) - width_m / 2)  # distance to the nearest seam
    dip = -float(p["dipDepth"]) * float(p["stepAmplitude"]) * np.exp(-0.5 * (d / max(float(p["dipM"]), texel_m)) ** 2)
    profile = line + dip
    sigma = float(p["edgeM"]) / texel_m
    if sigma > 0.3:
        profile = np.real(np.fft.ifft(np.fft.fft(profile) * np.exp(-2.0 * (np.pi * sigma) ** 2 * np.fft.fftfreq(n) ** 2)))
    profile = amp / max(float(p["stepAmplitude"]), 1e-9) * profile
    profile -= profile.mean()
    field = np.tile(profile[:, None], (1, n)) if p.get("axis", "u") == "v" else np.tile(profile[None, :], (n, 1))
    return field


# ---- conversion to maps ------------------------------------------------------------------------------
def srgb_encode(lin):
    lin = np.clip(lin, 0.0, 1.0)
    return np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * np.power(lin, 1 / 2.4) - 0.055)


def overlay_rgba(dev, tile_mean_linear, blend="linear", dither=True, seed=0):
    """RGBA (floats 0..1) for an alpha-blended decal that applies the multiplier ``1 + dev``.

    Darkening: black, ``alpha = 1 - m``. Lightening: ``K = c / max(c)`` (the tile's hue at full
    brightness), ``alpha = (m - 1) / (1 / max(c) - 1)``: ``base + alpha * (K - base)`` equals ``base * m``
    exactly when ``base`` has the hue ``c``. ``blend="srgb"`` pre-compensates for an engine that
    blends the encoded values (alpha from ``m ** (1 / 2.2)``)."""
    c = np.asarray(tile_mean_linear, dtype=np.float64)
    m = 1.0 + dev
    if blend == "srgb":
        mm = np.power(np.clip(m, 1e-6, None), 1.0 / 2.2)
        cs = srgb_encode(c)
        k_lin_scale = 1.0 / max(float(cs.max()), 1e-9)
        a_dark = 1.0 - mm
        a_light = (mm - 1.0) / max(k_lin_scale - 1.0, 1e-9)
        k_srgb = cs / max(float(cs.max()), 1e-9)
    elif blend == "linear":
        scale = 1.0 / max(float(c.max()), 1e-9)
        a_dark = 1.0 - m
        a_light = (m - 1.0) / max(scale - 1.0, 1e-9)
        k_srgb = srgb_encode(c / max(float(c.max()), 1e-9))
    else:
        raise ValueError("blend must be 'linear' or 'srgb', got %r" % (blend,))
    alpha = np.where(dev < 0, a_dark, a_light)
    if dither:  # triangular dither, +-1 LSB, seeded: removes banding of the shallow alpha ramps
        r = np.random.default_rng(int(seed) + 977)
        alpha = alpha + (r.random(alpha.shape) - r.random(alpha.shape)) / 255.0
    alpha = np.clip(alpha, 0.0, 1.0)
    rgb = np.where((dev > 0)[..., None], k_srgb[None, None, :], 0.0)
    return np.concatenate([rgb, alpha[..., None]], axis=-1)


def wrap_seam_ratio(a):
    """Wrap-around step vs interior step of a 2D field: ~1.0 for a field that tiles, much larger for a
    cropped one. Worst of the two axes."""
    a = np.asarray(a, dtype=np.float64)
    out = []
    for ax in (0, 1):
        d = np.abs(np.diff(a, axis=ax)).mean()
        wrap = np.abs(np.take(a, 0, axis=ax) - np.take(a, -1, axis=ax)).mean()
        out.append(wrap / max(d, 1e-12))
    return float(max(out))


def stats(dev):
    return {
        "mean": float(dev.mean()),
        "std": float(dev.std()),
        "p2_5": float(np.percentile(dev, 2.5)),
        "p97_5": float(np.percentile(dev, 97.5)),
        "min": float(dev.min()),
        "max": float(dev.max()),
        "maxAbs": float(np.abs(dev).max()),
    }


# ---- build ---------------------------------------------------------------------------------------------
def resolve(recipe, base_dir=".", spec=None):
    walked, used = resolve_refs(recipe, base_dir, spec)
    out = _merge(DEFAULT_RECIPE, walked)
    out["resolved"] = used
    return out


def compute(recipe):
    """The deviation fields without writing files: ``(dev_total, {name: dev}, geometry dict)``."""
    n = int(recipe["res"])
    width_m = float(recipe["broadloomWidthM"])
    widths = int(recipe["widths"])
    size_m = width_m * widths
    texel = size_m / n
    layers = {}
    seed = int(recipe["seed"])
    lp = recipe["layers"]
    if float(lp["blotch"]["amplitude"]) > 0:
        layers["blotch"] = layer_blotch(n, texel, lp["blotch"], np.random.default_rng([seed, 1]))
    if float(lp["crush"]["amplitude"]) > 0:
        layers["crush"] = layer_crush(n, texel, lp["crush"], np.random.default_rng([seed, 2]))
    if float(lp["seams"]["amplitude"]) > 0:
        layers["seams"] = layer_seams(n, texel, lp["seams"], np.random.default_rng([seed, 3]), width_m, widths)
    dev = sum(layers.values()) if layers else np.zeros((n, n))
    return dev, layers, {"res": n, "sizeM": size_m, "texelM": texel}


def _tile_mean_linear(tile_dir, stem=None):
    from .microsurface import load_manifest, srgb_to_linear

    man = load_manifest(tile_dir)
    arr, _ = pngio.read_png(os.path.join(tile_dir, "%s_color.png" % (stem or man["stem"])))
    return [float(v) for v in srgb_to_linear(arr[..., :3]).mean(axis=(0, 1))]


def build(recipe, out_dir, res=None, seed=None, stem=None, overrides=None, tile_dir=None, base_dir=".", spec=None):
    """Bake the overlay set into ``out_dir``; returns the manifest dict (also written as manifest.json)."""
    if isinstance(recipe, str):
        base_dir = os.path.dirname(os.path.abspath(recipe))
        with open(recipe) as fh:
            recipe = json.load(fh)
    r = resolve(recipe, base_dir, spec)
    if overrides:
        r = _merge(r, overrides)
    if res:
        r["res"] = int(res)
    if seed is not None:
        r["seed"] = int(seed)
    if tile_dir:
        r["overlay"]["tileMeanLinear"] = _tile_mean_linear(tile_dir)
    stem = stem or r.get("stem") or "macro"
    os.makedirs(out_dir, exist_ok=True)
    dev, layers, geo = compute(r)
    m = 1.0 + dev
    files, hashes = {}, {}

    def put(name, arr, bits):
        path = os.path.join(out_dir, "%s_%s.png" % (stem, name))
        hashes[name] = pngio.write_png(path, arr, bits)
        files[name] = os.path.basename(path)

    put("overlay", 0.5 * m, 16)
    rgba = overlay_rgba(dev, r["overlay"]["tileMeanLinear"], r["overlay"]["blend"], r["overlay"]["dither"], r["seed"])
    put("overlay_rgba", rgba, 8)
    for name, d in layers.items():
        put("layer_" + name, 0.5 * (1.0 + d), 16)

    gray, _ = pngio.read_png(os.path.join(out_dir, files["overlay"]))
    gm = 2.0 * gray[..., 0]
    man = {
        "kind": r["kind"],
        "stem": stem,
        "seed": r["seed"],
        "recipe": {k: v for k, v in r.items() if k != "resolved"},
        "resolved": r["resolved"],
        "sizeM": geo["sizeM"],
        "res": geo["res"],
        "texelM": geo["texelM"],
        "pixelsPerMetre": geo["res"] / geo["sizeM"],
        "stats": {"total": stats(dev), **{k: stats(v) for k, v in layers.items()}},
        "multiplier": {"mean": float(gm.mean()), "greyMean": float(gray.mean())},
        "seamRatio": {"overlay": wrap_seam_ratio(gm), **{k: wrap_seam_ratio(v) for k, v in layers.items()}},
        "files": files,
        "sha256": hashes,
        "usage": usage(geo["sizeM"], r),
        "kit": kit_info(),
    }
    with open(os.path.join(out_dir, "manifest.json"), "w") as fh:
        json.dump(man, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return man


def usage(size_m, recipe, metres_per_stud=0.225):
    """Recommended Roblox use, as data. ``metres_per_stud`` is the project key (0.225 in Noclip Protocol)."""
    studs = size_m / metres_per_stud
    return {
        "container": "Texture on the floor part, Face Top, Color3 white (the black/hue pixels carry the tone)",
        "image": "<stem>_overlay_rgba.png (straight alpha). The grey <stem>_overlay.png is the multiply form (base * 2 * g) for engines that can multiply",
        "StudsPerTileU": round(studs, 4),
        "StudsPerTileV": round(studs, 4),
        "metresPerStud": metres_per_stud,
        "Transparency": "0.0 gives the baked amplitude (the spec value); raise toward 0.5 to weaken, never use it to strengthen",
        "OffsetStuds": "seeded per chunk from the chunk's world origin modulo StudsPerTile so the overlay is world-anchored and continuous across parts (assumed convention: verify in Studio)",
        "blend": recipe["overlay"]["blend"],
        "blendNote": "baked for a linear-light blend; if Roblox blends encoded values the effect is about 2.2 x too strong: rebuild with overlay.blend=srgb or set Transparency about 0.55 (not verified)",
        "mip": "features are >= 0.5 m (35 px at 1024), they survive every mip a floor at 10 m uses",
    }


# ---- Blender half (lazy) ---------------------------------------------------------------------------------
def apply_overlay(mat, rgba_path, size_m, tile_m, transparency=0.0):
    """Insert the alpha-blended RGBA overlay between the colour map and Base Color of ``mat``. The
    overlay's UV scale is ``tile_m / size_m`` so one overlay tile covers ``size_m`` metres of a floor
    whose UV is metres / tile_m. Linear-light blend (same as the baked default)."""
    import bpy

    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    link = bsdf.inputs["Base Color"].links[0]
    base = link.from_socket
    nt.links.remove(link)
    uv = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (tile_m / size_m, tile_m / size_m, 1.0)
    nt.links.new(uv.outputs["UV"], mp.inputs["Vector"])
    img = bpy.data.images.load(rgba_path, check_existing=False)
    img.colorspace_settings.name = "sRGB"
    img.alpha_mode = "STRAIGHT"
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Linear"
    tex.extension = "REPEAT"
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    fac = nt.nodes.new("ShaderNodeMath")
    fac.operation = "MULTIPLY"
    fac.inputs[1].default_value = 1.0 - float(transparency)
    nt.links.new(tex.outputs["Alpha"], fac.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MIX"
    nt.links.new(fac.outputs["Value"], mix.inputs[0])
    nt.links.new(base, mix.inputs[6])
    nt.links.new(tex.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    mat["macro_overlay"] = os.path.basename(rgba_path)
    return mat


def preview(tile_dir, macro_dir, out_dir, transparency=0.0, sheen=0.5, distances_m=(1.0, 3.0, 10.0), resolution=(1024, 683), samples=64, view_transform=None):
    """Eye-height renders of the tile alone and of the tile with the overlay (same rig, Standard view,
    the calibrated key of ``sample.preview``). Files ``plain_eye_<d>m.png`` and ``overlay_eye_<d>m.png``,
    plus ``overlay_2x2.png`` (the overlay tiled 2 x 2, contrast x4, to see the wrap) and ``preview.json``."""
    import bpy  # noqa: F401
    from mathutils import Vector

    from . import contract, geometry, render, sample, units
    from . import microsurface as ms

    contract.require_background("macro.preview")
    with open(os.path.join(macro_dir, "manifest.json")) as fh:
        man = json.load(fh)
    if man["recipe"]["overlay"]["blend"] != "linear":
        raise ValueError("preview blends in linear light: build the overlay with overlay.blend=linear")
    os.makedirs(out_dir, exist_ok=True)
    out_dir = os.path.abspath(out_dir)
    rgba = os.path.abspath(os.path.join(macro_dir, man["files"]["overlay_rgba"]))
    geometry.new_scene()
    plain = ms.material_from_maps(os.path.abspath(tile_dir), name="tile", sheen=sheen)
    over = ms.material_from_maps(os.path.abspath(tile_dir), name="tile_overlay", sheen=sheen)
    tile = float(plain["tile_size_m"])
    apply_overlay(over, rgba, man["sizeM"], tile, transparency)
    vt = view_transform or sample.PREVIEW_VIEW_TRANSFORM
    settings = render.setup_cycles(samples=samples, resolution=resolution, denoise=True, device="cpu", seed=0, view_transform=vt)
    eye_u = sample.eye_height_units()
    out = {"kit": kit_info(), "render": settings, "transparency": transparency, "sheen": sheen, "tile_m": tile, "macro": man["files"], "files": []}
    for label, mat in (("plain", plain), ("overlay", over)):
        sample._clear_scene_objects()
        for light in list(bpy.data.lights):
            bpy.data.lights.remove(light)
        sample._uv_plane("floor", (0.0, 0.0, 0.0), units.m(400.0), tile, mat)
        sample._sun("sun", sample.PREVIEW_SUN_ELEVATION_DEG, 90.0 + sample.PREVIEW_SUN_AZIMUTH_DEG, sample.PREVIEW_SUN_STRENGTH, sample.KEY_KELVIN)
        render.set_world_colour(sample.FILL_COLOUR, sample.PREVIEW_FILL_WORLD)
        for dist in distances_m:
            cam = render.add_camera("eye_%s_%s" % (label, sample._slug(dist)), Vector((0.0, 0.0, eye_u)), Vector((0.0, units.m(dist), 0.0)), sample.EYE_FOV_DEG, far_m=2000.0)
            fname = "%s_eye_%sm.png" % (label, sample._slug(dist))
            render.render_still(cam, os.path.join(out_dir, fname))
            out["files"].append({"variant": label, "distance_m": dist, "path": fname})
    gray, _ = pngio.read_png(os.path.join(macro_dir, man["files"]["overlay"]))
    g = np.clip(0.5 + 4.0 * (gray[..., 0] - 0.5), 0, 1)
    pngio.write_png(os.path.join(out_dir, "overlay_2x2.png"), np.tile(g, (2, 2)), 8)
    out["files"].append({"variant": "map", "path": "overlay_2x2.png", "note": "overlay tiled 2 x 2, contrast x4"})
    with open(os.path.join(out_dir, "preview.json"), "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return out
