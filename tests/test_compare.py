"""compare: matching, each metric moves the right way on synthetic images, the gate, the schema (numpy only)."""

import json
import os

import numpy as np
from helpers import check, tmpdir

from realism_kit import compare, pngio, validate

S = 128


def _rng(seed=1):
    return np.random.default_rng(seed)


def _grey(a):
    return np.repeat(np.clip(a, 0, 1)[..., None], 3, axis=2)


def _blur(a, n):
    return compare.resample(compare.resample(a, 1.0 / n), float(n))[: a.shape[0], : a.shape[1]]


def noise(seed=1, sigma=0.15, mean=0.5):
    return _grey(mean + sigma * _rng(seed).standard_normal((S, S)))


def checker(period=8, lo=0.25, hi=0.75):
    y, x = np.mgrid[0:S, 0:S]
    return _grey(np.where(((y // period) + (x // period)) % 2, hi, lo))


def _raw(cand, ref):
    c, r, _ = compare.match_pair(cand, ref)
    d, _ = compare.distances(compare.features(c), compare.features(r))
    return d


def test_resample_area_average():
    a = np.zeros((8, 8, 1))
    a[::2] = 1.0
    check(abs(compare.resample(a, 0.5).mean() - 0.5) < 1e-9, "mean not kept")
    check(np.allclose(compare.resample(a, 0.25), 0.5), "box average of alternating rows")
    check(compare.resample(a, 2.0).shape == (16, 16, 1))


def test_match_reports_scale_and_exposure():
    cand = noise(1, mean=0.2)
    ref = noise(2, mean=0.5)
    c, r, info = compare.match_pair(cand, ref, cand_mpp=0.001, ref_mpp=0.002)
    check(info["scaleMatched"] and info["targetMpp"] == 0.002, info)
    check(info["size"] == 64, info)  # candidate halved to the coarser density
    check(info["exposureNormalised"] and info["exposureGain"] > 1.5, info)
    ly = lambda im: float(np.median(compare.luminance_Y(compare.srgb_to_linear(im))))  # noqa: E731
    check(abs(ly(c) - ly(r)) < 0.01, (ly(c), ly(r)))
    _, _, info2 = compare.match_pair(cand, ref)
    check(not info2["scaleMatched"], "no mpp must be reported as unmatched")


def test_identical_images_have_zero_distance():
    d = _raw(noise(3), noise(3))
    for k in ("lab_mean", "spec_slope", "band_energy", "lbp", "orientation", "repetition", "edges", "flatness"):
        check(d[k] is not None and d[k] < 1e-6, (k, d[k]))


def test_exposure_does_not_move_distance_much():
    ref = noise(4, mean=0.5)
    d = _raw(noise(4, mean=0.5) * 0.4, ref)  # same pattern, darker
    check(d["lab_mean"] < 3.0 and d["band_energy"] < 0.4, d)


def test_colour_metrics():
    ref = noise(5)
    tint = ref * np.array([1.0, 0.8, 0.5])
    d_same, d_tint = _raw(ref.copy(), ref), _raw(tint, ref)
    check(d_tint["lab_mean"] > 8 and d_tint["lab_mean"] > d_same["lab_mean"] + 8, (d_same["lab_mean"], d_tint["lab_mean"]))
    flat = _grey(np.full((S, S), 0.5))
    check(_raw(flat, ref)["lab_spread"] > 1.0, "flat tone vs mottled must show in lab_spread")
    check(_raw(noise(6, sigma=0.05), ref)["lab_spread"] > _raw(noise(6, sigma=0.14), ref)["lab_spread"], "std ratio")


def test_spectrum_blur_and_flatness():
    ref = noise(7)
    soft = _grey(_blur(ref[..., 0], 4))
    d = _raw(soft, ref)
    d0 = _raw(noise(8), ref)
    check(d["band_energy"] > d0["band_energy"] + 0.5, (d["band_energy"], d0["band_energy"]))
    check(d["spec_slope"] > d0["spec_slope"] + 0.5, (d["spec_slope"], d0["spec_slope"]))
    check(d["edges"] > d0["edges"] + 0.5, "blur removes gradient energy")
    # tonal drift only at coarse scale survives 8x downsampling: flat-at-distance
    y, x = np.mgrid[0:S, 0:S]
    drift = _grey(0.5 + 0.12 * np.sin(x / S * 2 * np.pi) * np.sin(y / S * 2 * np.pi))
    fl = _raw(noise(9, sigma=0.12), drift)
    check(fl["flatness"] is not None and fl["flatness"] < 6, fl)
    f_flat = compare.features(noise(9, sigma=0.12))["flatness"]["x8"]
    f_drift = compare.features(drift)["flatness"]["x8"]
    check(f_drift > 3 * f_flat, "coarse drift keeps energy at 8x, white noise loses it: %s %s" % (f_drift, f_flat))


def test_texture_and_orientation():
    ref = noise(10)
    rows = _grey(0.5 + 0.2 * np.sin(np.arange(S)[:, None] * 2 * np.pi / 6) * np.ones((1, S)))
    d_rows, d_noise = _raw(rows, ref), _raw(noise(11), ref)
    check(d_rows["lbp"] > d_noise["lbp"] + 0.1, (d_rows["lbp"], d_noise["lbp"]))
    check(d_rows["orientation"] > d_noise["orientation"] + 0.2, (d_rows["orientation"], d_noise["orientation"]))


def test_repetition_catches_lattice():
    fn = compare.features
    chk = fn(checker(8))["repetition"]
    nz = fn(noise(12))["repetition"]
    check(chk["peak"] > 0.8 and nz["peak"] < 0.2, (chk, nz))
    check(chk["lagPx"] is not None and chk["lagPx"] >= 8, chk)
    # an imperfect lattice (jittered tile) sits between
    tile = _rng(13).random((16, 16))
    rep = np.tile(tile, (S // 16, S // 16))
    check(fn(_grey(rep))["repetition"]["peak"] > 0.8, "repeated random tile")
    d = _raw(checker(8), noise(14))
    check(d["repetition"] > 0.6, d["repetition"])


def test_edges_catch_razor_edges():
    ref = _grey(_blur(noise(15)[..., 0], 2))
    razor = _grey((ref[..., 0] > 0.5).astype(float) * 0.5 + 0.25)
    d_razor, d_ok = _raw(razor, ref), _raw(_grey(_blur(noise(16)[..., 0], 2)), ref)
    check(d_razor["edges"] > d_ok["edges"] + 0.5, (d_razor["edges"], d_ok["edges"]))


def _round(cand, ref, previous=None, **kw):
    refs = [{"img": ref, "name": "ref"}]
    return compare.compare(cand, refs, previous=previous, **kw)


def test_gate_pass_fail_and_baseline():
    ref = noise(20)
    far = _round(_grey(_blur(noise(21)[..., 0], 4)), ref)
    near = _round(noise(22), ref, previous=far)
    check(far["gate"]["status"] == "baseline" and far["previous"] is None)
    check(near["combined"] < far["combined"], (near["combined"], far["combined"]))
    check(near["gate"]["status"] == "pass", near["gate"])
    moved = {k: v["moved"] for k, v in near["previous"]["metrics"].items()}
    check(moved["band_energy"] == "closer", moved)
    back = _round(_grey(_blur(noise(21)[..., 0], 4)), ref, previous=near)
    check(back["gate"]["status"] == "fail" and "combined" in back["gate"]["reason"], back["gate"])
    # combined falls but one metric regresses beyond tolerance: still fails
    prev = json.loads(json.dumps(near))
    cur = json.loads(json.dumps(near))
    cur["combined"] = prev["combined"] - 0.2
    cur["metrics"]["lab_mean"]["norm"] = (prev["metrics"]["lab_mean"]["norm"] or 0) + compare.GATE_TOLERANCE + 0.05
    _, gate = compare.compare_rounds(prev, cur)
    check(gate["status"] == "fail" and gate["regressed"] == ["lab_mean"], gate)
    cur["metrics"]["lab_mean"]["norm"] = (prev["metrics"]["lab_mean"]["norm"] or 0) + compare.GATE_TOLERANCE - 0.05
    check(compare.compare_rounds(prev, cur)[1]["status"] == "pass", "within tolerance passes")


def test_learned_slot_and_summary():
    doc = _round(noise(30), noise(31))
    for name in compare.LEARNED:
        check(not doc["learned"][name]["available"] and "owner approval" in doc["learned"][name]["reason"], doc["learned"][name])
    compare.register_learned("lpips", lambda c, r: 0.5)
    try:
        doc2 = _round(noise(30), noise(31))
        check(doc2["learned"]["lpips"]["available"] and doc2["learned"]["lpips"]["distance"] == 0.5)
    finally:
        compare._learned_plugins.clear()
    text = compare.summary(doc)
    check("NOT matched" in text and "gate: BASELINE" in text and "not available" in text, text)


def test_output_validates_against_schema_and_cli_roundtrip():
    d = tmpdir()
    ca, ra = os.path.join(d, "c.png"), os.path.join(d, "r.png")
    pngio.write_png(ca, noise(40)[::-1], bits=8)
    pngio.write_png(ra, noise(41)[::-1], bits=8)
    out = os.path.join(d, "round.json")
    doc = compare.run(ca, [ra], cand_crop="10,10,100,100", cand_mpp=0.002, ref_crops=["0,0,128,128"], ref_mpps=["0.002"], out=out)
    res = validate.validate_file(out, "compare")
    check(res["ok"], res["errors"])
    check(doc["matching"]["scaleMatched"] and doc["perReference"][0]["matching"]["size"] == 100, doc["matching"])
    prev = os.path.join(d, "round2.json")
    doc2 = compare.run(ca, [ra], cand_crop="10,10,100,100", cand_mpp=0.002, ref_crops=["0,0,128,128"], ref_mpps=["0.002"], previous=out, out=prev)
    check(doc2["gate"]["status"] == "fail", "no improvement must not pass")
    check(validate.validate_file(prev, "compare")["ok"])
    try:
        compare.run(ca, [ra], cand_crop="0,0,500,500")
    except ValueError as exc:
        check("outside" in str(exc), exc)
    else:
        raise AssertionError("an out-of-image crop must raise")


def test_previous_round_is_recomputed_with_the_current_advisory_set():
    rs = _rng(3)
    cand = _grey(rs.random((S, S)) * 0.5 + 0.25)
    ref = _grey(_blur(rs.random((S, S)), 2))
    refs = [{"img": ref, "box": None, "mpp": None, "name": "r"}]
    prev = compare.compare(cand, refs, advisory=())
    cur = compare.compare(cand, refs, previous=prev, advisory=("lab_mean",))
    gate = cur["gate"]
    check(any("recomputed" in w for w in gate["warnings"]), gate["warnings"])
    expect = compare.combine({k: m["norm"] for k, m in prev["metrics"].items()}, ["lab_mean"])
    check(abs(gate["combinedBefore"] - round(expect, 4)) < 1e-9, (gate["combinedBefore"], expect))
    same = compare.compare(cand, refs, previous=cur, advisory=("lab_mean",))
    check(not any("recomputed" in w for w in same["gate"].get("warnings", [])))


def test_repeats_estimate_noise():
    rs = _rng(5)
    cand = _grey(rs.random((S, S)))
    ref = _grey(_blur(rs.random((S, S)), 2))
    refs = [{"img": ref, "box": None, "mpp": None, "name": "r"}]
    n = compare.noise_estimate(cand, refs, None, None, 64, (), 4)
    check(n["repeats"] == 4 and n["combinedStd"] >= 0.0 and set(n["metricStd"]) == set(compare.METRICS), n)
    check(n == compare.noise_estimate(cand, refs, None, None, 64, (), 4), "noise estimate is deterministic")


def test_gate_tolerance_follows_noise():
    check(compare.effective_tolerance(0.01) == compare.GATE_TOLERANCE, "quiet noise keeps the configured tolerance")
    check(abs(compare.effective_tolerance(0.2) - 0.4) < 1e-12, "noisy: twice the noise")
    rs = _rng(9)
    cand = _grey(rs.random((S, S)))
    ref = _grey(_blur(rs.random((S, S)), 2))
    refs = [{"img": ref, "box": None, "mpp": None, "name": "r"}]
    prev = compare.compare(cand, refs)
    cur = compare.compare(_grey(rs.random((S, S))), refs, previous=prev)
    _rows, g0 = compare.compare_rounds(prev, cur)
    _rows, g1 = compare.compare_rounds(prev, cur, 5.0, "test note")
    check(g0["tolerance"] == compare.GATE_TOLERANCE and g1["tolerance"] == 5.0 and g1["regressed"] == [], (g0, g1))
    check(g1["toleranceNote"] == "test note" and g1["toleranceConfigured"] == compare.GATE_TOLERANCE, g1)
