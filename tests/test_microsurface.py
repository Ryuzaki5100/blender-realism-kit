"""microsurface: a tileable modelled patch baked to maps, colour as a separate step."""

import json
import os

import numpy as np
from helpers import check, project, tmpdir

from realism_kit import checks_scene as cs
from realism_kit import microsurface as ms
from realism_kit import pngio, units

TINY = {"rows": 6, "stitches": 6, "seed": 5}  # 6 x 6 loops, a 15 mm patch
RES = 96


def _build(out=None, seed=None, **over):
    out = out or tmpdir()
    rec = dict(TINY, **over)
    ms.build(rec, out, res=RES, samples=6, stem="t", seed=seed)
    return out


def _hashes(out):
    return {n: pngio.sha256_file(os.path.join(out, "t_%s.png" % n)) for n in ("height", "normal", "ao", "cavity", "rough", "metal", "mask", "lum")}


def _read(out, name):
    return pngio.read_png(os.path.join(out, "t_%s.png" % name))


def test_png_roundtrip_is_exact_and_deterministic():
    d = tmpdir()
    a = np.linspace(0, 1, 12 * 8 * 3).reshape(8, 12, 3)
    h1 = pngio.write_png(os.path.join(d, "a.png"), a, 16)
    h2 = pngio.write_png(os.path.join(d, "b.png"), a, 16)
    check(h1 == h2, "same array, same bytes")
    back, info = pngio.read_png(os.path.join(d, "a.png"))
    check(info["bits"] == 16 and info["size"] == (12, 8) and info["channels"] == 3, info)
    check(np.abs(back - a).max() < 1 / 65535 + 1e-9, "16 bit round trip")
    g = np.linspace(0, 1, 40).reshape(5, 8)
    pngio.write_png(os.path.join(d, "g.png"), g, 8)
    back, info = pngio.read_png(os.path.join(d, "g.png"))
    check(info["channels"] == 1 and np.abs(back[..., 0] - g).max() < 1 / 255 / 2 + 1e-9)


def test_spec_pointer_resolution():
    spec = {"d": {"rowPitch": {"value": 0.0025}, "pile": {"value": [0.002, 0.003]}}}
    r = ms.resolve({"rowPitchM": {"$spec": "/d/rowPitch"}, "pileHeightM": {"$spec": "/d/pile/value"}, "heightJitter": {"$spec": "/d/pile", "pick": "mid"}}, spec=spec)
    check(r["rowPitchM"] == 0.0025 and r["pileHeightM"] == [0.002, 0.003] and abs(r["heightJitter"] - 0.0025) < 1e-12, r)
    check(len(r["resolved"]) == 3 and r["yarn"]["plies"] == 3, "defaults fill the gaps")


def test_geometry_is_deterministic_and_tiles_in_numpy():
    g1, _ = ms.make_geometry(TINY)
    g2, _ = ms.make_geometry(TINY)
    check(np.array_equal(g1.verts, g2.verts) and np.array_equal(g1.quads, g2.quads), "same seed, same geometry")
    g3, _ = ms.make_geometry(dict(TINY, seed=6))
    check(g3.verts.shape != g1.verts.shape or not np.array_equal(g3.verts, g1.verts), "other seed, other geometry")
    size = g1.size_m
    check(abs(size - 6 * 0.00254) < 1e-12, size)
    # copies of border loops exist outside the window on all four sides
    x, y = g1.verts[:, 0], g1.verts[:, 1]
    check((x < 0).any() and (x > size).any() and (y < 0).any() and (y > size).any(), "torus border copies")
    check(g1.info["loopCopiesInWindow"] > g1.info["loops"], "some loops are copied across the border")


def test_maps_exist_with_sizes_and_bit_depths():
    project()
    out = _build()
    man = ms.load_manifest(out)
    check(man["resolution"] == RES and abs(man["texelM"] - man["patchSizeM"] / RES) < 1e-12)
    want_bits = {"height": 16, "normal": 8, "ao": 8, "cavity": 8, "rough": 8, "metal": 8, "mask": 8, "lum": 8}
    chans = {"normal": 3, "mask": 3}
    for name, bits in want_bits.items():
        arr, info = _read(out, name)
        check(info["size"] == (RES, RES) and info["bits"] == bits, (name, info))
        check(info["channels"] == chans.get(name, 1), (name, info))
        check(man["maps"][name] == pngio.sha256_file(os.path.join(out, "t_%s.png" % name)), "manifest hash of %s" % name)
    for key in ("seed", "kit", "texelM", "recipe", "geometry"):
        check(key in man, key)
    check(man["kit"]["version"], "kit version recorded")
    h, _ = _read(out, "height")
    check(h.max() > 0.5 and h.min() >= 0.0 and h.std() > 0.05, "height has relief")
    check(not (os.path.exists(os.path.join(out, "t_color.png"))), "colour is a separate step")


def test_maps_tile_seamlessly():
    project()
    out = _build()
    for name in ("height", "normal", "ao", "mask", "lum", "cavity"):
        arr, _ = _read(out, name)
        s = cs.seam_stats(arr)
        check(s["ratio"] <= 2.0 or s["seam"] <= 0.004, "%s seam ratio %.2f" % (name, s["ratio"]))


def test_normal_is_opengl_against_the_height_map():
    project()
    out = _build()
    n, _ = _read(out, "normal")
    h, _ = _read(out, "height")
    check(cs.normal_green_direction(n, h) == "opengl", "green channel must be +Y up (OpenGL)")
    flipped = ms.flip_green(n)
    check(cs.normal_green_direction(flipped, h) == "directx", "flip_green gives DirectX")
    v = n * 2 - 1
    check(abs(np.linalg.norm(v, axis=2).mean() - 1.0) < 0.1, "unit normals")
    check(v[..., 2].mean() > 0.4, "mostly facing up")


def test_colorize_changes_colour_but_not_structure():
    project()
    out = _build()
    before = _hashes(out)
    pal_a = {"a": "#C8B030", "b": "#F0EAC0", "mix": 0.3}
    pal_b = {"a": "#305090", "b": "#90C0F0", "mix": 0.6, "crestLift": 0.0}
    ra = ms.colorize(out, pal_a)
    ca, _ = _read(out, "color")
    rb = ms.colorize(out, pal_b)
    cb, _ = _read(out, "color")
    check(ra["sha256"] != rb["sha256"], "colour file changed")
    check(abs(ca - cb).mean() > 0.05, "pictures differ")
    check(ra["meanLinear"][0] > ra["meanLinear"][2] and rb["meanLinear"][2] > rb["meanLinear"][0], "yellow then blue")
    check(_hashes(out) == before, "height, normal and every structure map are byte-identical after colorize")
    rt = ms.colorize(out, dict(pal_a, targetY=0.25))
    check(abs(rt["meanLuminance"] - 0.25) < 0.01, rt["meanLuminance"])
    json.load(open(os.path.join(out, "colour.json")))


def test_same_seed_same_hashes_other_seed_differs():
    project()
    a, b = _build(), _build()
    check(_hashes(a) == _hashes(b), "same seed, same map hashes")
    c = _build(seed=9)
    check(_hashes(c)["height"] != _hashes(a)["height"], "other seed differs")


def test_patch_is_in_metres_at_any_unit_scale():
    project(mpu=0.225)
    a = _build()
    units.reset()
    project(mpu=0.3)
    b = _build()
    check(_hashes(a)["height"] == _hashes(b)["height"] or abs(_read(a, "height")[0] - _read(b, "height")[0]).max() < 0.01, "same picture at another unit")
    check(ms.load_manifest(a)["patchSizeM"] == ms.load_manifest(b)["patchSizeM"])
    check(abs(ms.load_manifest(b)["patchSizeUnits"] - units.m(ms.load_manifest(b)["patchSizeM"])) < 1e-9)


def test_preview_set_renders_swatch_and_eye_height_views():
    from realism_kit import geometry, sample

    project()
    out = _build()
    ms.colorize(out, {})
    geometry.new_scene()
    mat = ms.material_from_maps(out, name="t")
    check(abs(mat["tile_size_m"] - ms.load_manifest(out)["patchSizeM"]) < 1e-12 and mat["tile_size_units"] > 0)
    pdir = tmpdir()
    man = sample.preview(mat, pdir, name="t", resolution=(96, 64), samples=2, denoise=False)
    names = [f["path"] for f in man["files"]]
    check(names == ["t_preview_swatch.png", "t_eye_1m.png", "t_eye_3m.png", "t_eye_10m.png"], names)
    for n in names:
        check(os.path.getsize(os.path.join(pdir, n)) > 100, n)
    eye = man["eye"]
    check(abs(eye["height_units"] - 5.5) < 1e-9 and abs(eye["height_m"] - 5.5 * 0.225) < 1e-3, eye)
    check(os.path.isfile(os.path.join(pdir, "preview.json")))


def test_fibre_heather_is_isotropic_and_exact_in_mix():
    rng = np.random.default_rng(3)
    n = 96
    mask = np.zeros((n, n, 3))
    mask[..., 0] = rng.random((n, n))
    ones = np.ones((n, n))
    pal = {"a": [0.0, 0.0, 0.0], "b": [1.0, 1.0, 1.0], "mix": 0.3, "plyWeight": 0.0, "fibreCellM": 0.0006, "crestLift": 0, "cavityDarkening": 0, "loopTone": 0}
    col = ms.colour_map(mask, ones, ones, pal, backing_tone=0.05, texel_m=0.0003)[..., 0]
    check(abs(col.mean() - 0.3) < 0.01, "exactly the mix of colour B by rank: %.3f" % col.mean())
    c = col - col.mean()
    ax = abs((c * np.roll(c, 2, axis=1)).mean())
    ay = abs((c * np.roll(c, 2, axis=0)).mean())
    check(abs(ax - ay) < 0.25 * max(ax, ay, 1e-6) + 0.01, "no preferred direction: %.4f vs %.4f" % (ax, ay))


def test_roughness_is_lower_on_crests_and_meso_tone_tiles():
    ao = np.ones((8, 8))
    p = {"base": 0.85, "crest": 0.6, "cavityGain": 0.0, "fuzzGain": 0.0}
    low = ms.roughness_map(ao, ao, p, crest=np.ones((8, 8)))
    high = ms.roughness_map(ao, ao, p, crest=np.zeros((8, 8)))
    check(abs(low.mean() - 0.6) < 1e-9 and abs(high.mean() - 0.85) < 1e-9, (low.mean(), high.mean()))
    noise = ms.periodic_noise((64, 64), 4.0, 1)
    check(abs(noise.mean() - 0.5) < 0.01, "uniform")
    check(ms.__dict__["DEFAULT_PALETTE"]["mesoAmplitude"] == 0.0, "colour step defaults keep old behaviour")
    s = cs.seam_stats(noise[:, :, None])
    check(s["ratio"] <= 2.0, "periodic noise tiles: %.2f" % s["ratio"])


def test_crown_footprint_semantics_and_smooth_wander():
    g, r = ms.make_geometry(dict(TINY, rows=8, stitches=14, yarn={"diameterM": 0.0023}, loop={"lengthFactor": [0.95, 0.95]}))
    check(g.info["triangles"] > 0 and r["loop"]["wanderCycles"] == [14, 35])
    # footprint: with yarn as wide as the pitch the centre line falls back to minCentreM, never negative
    check(r["loop"]["minCentreM"] > 0)
