"""printed: tileable wallpaper and ceiling-tile maps (numpy only, small tiles)."""

import json
import os

import numpy as np
from helpers import check, tmpdir

from realism_kit import pngio, printed

RES = 256
WALL = {"kind": "wallpaper", "pattern": "chevron", "seed": 5}
CEIL = {"kind": "ceiling_tile", "seed": 5}


def _read(out, man, name):
    arr, _ = pngio.read_png(os.path.join(out, "%s_%s.png" % (man["stem"], name)))
    return arr


def test_wallpaper_builds_all_maps_and_is_deterministic():
    a, b = tmpdir(), tmpdir()
    ma = printed.build(WALL, a, res=RES, stem="w")
    mb = printed.build(WALL, b, res=RES, stem="w")
    check(ma["maps"] == mb["maps"], "same seed, same hashes")
    check(set(ma["maps"]) == {"height", "normal", "rough", "metal", "ink", "seam", "tone"}, sorted(ma["maps"]))
    check(abs(ma["patchSizeM"] - 0.53) < 1e-9 and ma["res"] == RES)
    n = _read(a, ma, "normal")
    check(n[..., 2].mean() > 0.85 and abs(n[..., 0].mean() - 0.5) < 0.04, n.mean(axis=(0, 1)))
    check(float(_read(a, ma, "metal").max()) == 0.0, "painted / printed: no metal")
    mc = printed.build(WALL, tmpdir(), res=RES, stem="w", seed=6)
    check(mc["maps"]["ink"] != ma["maps"]["ink"] or mc["maps"]["tone"] != ma["maps"]["tone"], "the seed changes the variation")


def test_wallpaper_stripe_pitch_matches_the_recipe():
    out = tmpdir()
    man = printed.build(WALL, out, res=512, stem="w")
    stripe = _read(out, man, "ink")[..., 1]  # pale chain stripe
    prof = stripe.mean(axis=0)
    f = np.abs(np.fft.rfft(prof - prof.mean()))
    peak = int(np.argmax(f[1:])) + 1  # cycles per tile
    check(peak == 6, "6 stripes per roll, got %d" % peak)
    pitch_m = man["patchSizeM"] / peak
    check(abs(pitch_m - 0.53 / 6) < 1e-6, pitch_m)


def test_wallpaper_roll_seam_sits_on_the_tile_edge_and_wraps():
    out = tmpdir()
    man = printed.build(WALL, out, res=RES, stem="w")
    seam = _read(out, man, "seam")
    gap = seam[..., 0].mean(axis=0)
    near = np.r_[gap[:3], gap[-3:]].mean()
    check(near > 5 * gap[RES // 4 : 3 * RES // 4].mean() + 1e-3, "the gap is at the wrap column")
    # the smooth fields are periodic both ways: the first and last row / column differ like neighbours
    tone = _read(out, man, "tone")[..., 1]
    check(np.abs(tone[:, 0] - tone[:, -1]).mean() < 3 * np.abs(np.diff(tone, axis=1)).mean() + 1e-3)
    check(np.abs(tone[0] - tone[-1]).mean() < 3 * np.abs(np.diff(tone, axis=0)).mean() + 1e-3)
    ink = _read(out, man, "ink")[..., 0]
    check(np.abs(ink[0] - ink[-1]).mean() < 3 * np.abs(np.diff(ink, axis=0)).mean() + 0.01, "the print wraps top to bottom")


def test_wallpaper_colorize_is_colour_only_and_in_range():
    out = tmpdir()
    man = printed.build(WALL, out, res=RES, stem="w")
    before = dict(man["maps"])
    rec = printed.colorize(out, {"ground": [0.62, 0.55, 0.38]})
    check(rec["structureHashesUntouched"] == before)
    check(0.45 <= rec["meanLuminance"] <= 0.62, rec["meanLuminance"])
    rec2 = printed.colorize(out, {"ground": [0.62, 0.55, 0.38], "targetY": 0.4})
    check(abs(rec2["meanLuminance"] - 0.4) < 1e-3, rec2["meanLuminance"])
    check(json.load(open(os.path.join(out, "manifest.json")))["maps"] == before, "colorize leaves the manifest alone")


def test_dots_pattern_has_the_lattice_pitch():
    out = tmpdir()
    man = printed.build(dict(WALL, pattern="dots"), out, res=512, stem="d")
    dots = _read(out, man, "ink")[..., 0]
    prof = dots.mean(axis=0)
    f = np.abs(np.fft.rfft(prof - prof.mean()))
    check(int(np.argmax(f[1:])) + 1 in (8, 16), "dots 8 per row per roll (or the half-offset harmonic)")
    check(0.001 < float((dots > 0.5).mean()) < 0.05, float((dots > 0.5).mean()))


def test_ceiling_tile_grid_face_width_and_fissure_coverage():
    out = tmpdir()
    man = printed.build(CEIL, out, res=512, stem="c")
    mask = _read(out, man, "mask")
    grid = mask[..., 1]
    face_px = float(grid[256, :].sum() * 0 + (grid[256, :] > 0.5).sum())  # across the middle row: two half tees
    # two half tees = one full tee face = 23.8 mm
    want = 0.0238 / man["texelM"]
    check(abs(face_px - want) <= 2, (face_px, want))
    cov = man["stats"]["fissureCoverage"]
    check(0.08 <= cov <= 0.30, cov)
    check(abs(man["patchSizeM"] - 0.6096) < 1e-9)
    h = _read(out, man, "height")[..., 0] * man["heightRangeM"] + man["heightMinM"]
    check(h[256, 2] > 0.0003 and h[256, 256] < 0.0003, "the tee is proud of the tile face")
    r = _read(out, man, "rough")[..., 0]
    check(r[grid > 0.99].mean() < r[grid < 0.01].mean() - 0.3, "grid is satin, tile is matt")


def test_ceiling_vent_variant_adds_slots_and_colorize_rules():
    out = tmpdir()
    man = printed.build(dict(CEIL, vent={"enabled": True}), out, res=256, stem="v")
    check(man["stats"]["vent"] is True)
    slots = _read(out, man, "mask")[..., 3]
    check(float((slots > 0.5).mean()) > 0.01, "louvre slots are present")
    rec = printed.colorize(out, {})
    plain = tmpdir()
    mp = printed.build(CEIL, plain, res=256, stem="v")
    rp = printed.colorize(plain, {})
    check(rec["meanLuminance"] < rp["meanLuminance"], "the vent tile is darker than the plain one")
    check(rp["structureHashesUntouched"] == mp["maps"])
