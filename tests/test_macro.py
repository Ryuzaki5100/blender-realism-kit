"""macro: tileable large-scale overlay maps (numpy only)."""

import os

import numpy as np
from helpers import check, tmpdir

from realism_kit import macro, pngio

RES = 256
SEAM_ON = {"layers": {"seams": {"amplitude": 0.02}}}


def _build(out=None, seed=None, over=None, res=RES):
    out = out or tmpdir()
    man = macro.build({"kind": "carpet_macro", "seed": 7}, out, res=res, seed=seed, overrides=over)
    return out, man


def _read(out, man, key):
    arr, _ = pngio.read_png(os.path.join(out, man["files"][key]))
    return arr


def test_macro_tileable_no_seam():
    out, man = _build()  # no seam layer: a seam IS a step, and one lands on the wrap by design
    check(man["sizeM"] == 4 * 3.66, man["sizeM"])
    for name, ratio in man["seamRatio"].items():
        check(ratio < 1.5, "%s wrap step %.2f x interior step" % (name, ratio))
    # a cropped (non periodic) field is clearly worse: the metric can fail
    d, _, _ = macro.compute({**macro.DEFAULT_RECIPE, "res": RES})
    cropped = d[: RES // 2 + 17, : RES // 2 + 17]
    check(macro.wrap_seam_ratio(cropped) > 3.0, macro.wrap_seam_ratio(cropped))
    # the written grey map wraps too (one-pixel roll keeps the statistic)
    g = _read(out, man, "overlay")[..., 0]
    check(macro.wrap_seam_ratio(g) < 1.5, macro.wrap_seam_ratio(g))


def test_macro_deterministic_and_seeded():
    a, ma = _build(seed=3)
    b, mb = _build(seed=3)
    check(ma["sha256"] == mb["sha256"], "same seed, same bytes")
    c, mc = _build(seed=4)
    check(ma["sha256"]["overlay"] != mc["sha256"]["overlay"], "different seed, different map")


def test_macro_mean_is_neutral_grey():
    out, man = _build()
    g = _read(out, man, "overlay")[..., 0]
    check(abs(g.mean() - 0.5) < 0.005, g.mean())
    check(abs(man["multiplier"]["mean"] - 1.0) < 0.01, man["multiplier"])
    for name in ("layer_blotch", "layer_crush"):
        lg = _read(out, man, name)[..., 0]
        check(abs(lg.mean() - 0.5) < 0.005, (name, lg.mean()))
    rgba = _read(out, man, "overlay_rgba")
    check(rgba.shape[-1] == 4, rgba.shape)


def test_macro_contrast_within_spec():
    amp_b, amp_c = 0.075, 0.04
    over = {"layers": {"blotch": {"amplitude": amp_b}, "crush": {"amplitude": amp_c}}}
    _, man = _build(over=over, res=512)
    b, c, t = man["stats"]["blotch"], man["stats"]["crush"], man["stats"]["total"]
    check(abs(b["std"] - amp_b / 2) < 0.1 * amp_b / 2, "blotch std = amplitude/2 (2 sigma): %.4f" % b["std"])
    check(b["maxAbs"] <= 1.6 * amp_b, b["maxAbs"])
    check(c["maxAbs"] <= amp_c * 1.001 and c["max"] > 0.9 * amp_c, c)
    check(abs(t["mean"]) < 1e-3 and t["maxAbs"] < amp_b * 1.6 + amp_c, t)


def test_macro_rgba_applies_the_multiplier():
    # alpha-blend the baked RGBA over a base of the tile hue and recover 1 + dev
    out, man = _build()
    rgba = _read(out, man, "overlay_rgba")
    dev, _, _ = macro.compute(macro.resolve({"kind": "carpet_macro", "seed": 7, "res": RES}))
    c = np.array(man["recipe"]["overlay"]["tileMeanLinear"])
    k = np.where((dev > 0)[..., None], np.power((rgba[..., :3] + 0.055) / 1.055, 2.4), 0.0)  # linear K
    a = rgba[..., 3:4]
    got = (c[None, None] * (1 - a) + k * a) / c[None, None]
    check(abs(got[..., 1].mean() - 1.0) < 0.01, got[..., 1].mean())
    check(np.abs(got[..., 1] - (1 + dev)).mean() < 0.006, np.abs(got[..., 1] - (1 + dev)).mean())


def test_macro_seams_off_by_default_and_on_every_width():
    _, off = _build()
    check("seams" not in off["stats"], "lore: no seam unless asked")
    out, on = _build(over=SEAM_ON)
    check("seams" in on["stats"] and on["stats"]["seams"]["std"] > 0, on["stats"].get("seams"))
    g = _read(out, on, "layer_seams")[..., 0]
    row = g[0]
    jumps = np.where(np.abs(np.diff(row)) > 0.0015)[0]
    check(len(jumps) >= 4, "tone steps at the strip edges: %d" % len(jumps))
