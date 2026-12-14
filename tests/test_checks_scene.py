"""rk check mesh / maps / lights / images / roundtrip: the gates that need Blender."""

import json
import os

import bmesh
import bpy
import numpy as np
from helpers import check, project, tmpdir, write_png

from realism_kit import bake, checks, checks_scene as cs, export, geometry, materials, render, units

SPEC = {
    "element": "crate",
    "kind": "prop",
    "dimensions": {
        "width": {"value": 0.4, "readLevel": "assumed"},
        "depth": {"value": 0.3, "readLevel": "assumed"},
        "height": {"value": 0.8, "readLevel": "assumed"},
        "gauge": {"value": 0.0025, "readLevel": "assumed"},
    },
}


def _box(name="crate", size_m=(0.4, 0.3, 0.8), at_m=(0, 0, 0.4)):
    return geometry.add_box(name, tuple(units.m(v) for v in size_m), ["m"], center=tuple(units.m(v) for v in at_m))


def _status(chk, fragment):
    for i in chk.items:
        if fragment in i["name"]:
            return i["status"]
    raise AssertionError("no item %r in %s" % (fragment, [i["name"] for i in chk.items]))


def _scene():
    project()
    geometry.new_scene()


# ---- mesh ----------------------------------------------------------------------------------------
def test_mesh_good_box_passes_every_item():
    _scene()
    res = cs.check_mesh([_box()], SPEC, export.load_engine("roblox"))
    bad = [i for i in res.items if i["status"] == checks.FAIL]
    check(not bad, bad)
    for key in ("size x", "size y", "size z", "scale applied", "manifold", "normals", "floating", "names"):
        check(_status(res, key) == checks.PASS, (key, res.items))
    check(_status(res, "triangles per mesh") == checks.WARN)  # roblox limit is unconfirmed (null)
    check("gauge" not in " ".join(i["name"] for i in res.items))  # not an axis dimension


def test_mesh_size_outside_tolerance_fails_and_override_works():
    _scene()
    box = _box(size_m=(0.4, 0.3, 0.84))  # 5 percent tall
    res = cs.check_mesh([box], SPEC)
    check(_status(res, "size z") == checks.FAIL and _status(res, "size x") == checks.PASS)
    res = cs.check_mesh([box], SPEC, tolerance=0.06)
    check(_status(res, "size z") == checks.PASS)
    res = cs.check_mesh([box], SPEC, expect={"z": 0.84})
    check(_status(res, "size z") == checks.PASS)
    res = cs.check_mesh([box], {"dimensions": {"gauge": {"value": 0.0025}}})
    check(_status(res, "size") == checks.SKIP)


def test_mesh_unapplied_scale_and_bad_names_fail():
    _scene()
    box = _box("Cube.001", size_m=(0.2, 0.3, 0.8), at_m=(0, 0, 0.4))
    box.scale = (2.0, 1.0, 1.0)
    res = cs.check_mesh([box], SPEC)
    check(_status(res, "scale applied") == checks.FAIL)
    check(_status(res, "names") == checks.FAIL)
    check(_status(res, "size x") == checks.PASS)  # world bounding box still 0.4 m


def test_mesh_open_and_inward_faces_fail():
    _scene()
    box = _box("open_box")
    bm = bmesh.new()
    bm.from_mesh(box.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[0]], context="FACES_ONLY")
    bm.to_mesh(box.data)
    bm.free()
    res = cs.check_mesh([box], SPEC)
    check(_status(res, "manifold") == checks.FAIL, res.items)
    check(_status(cs.check_mesh([box], SPEC, allow_open=["open_box"]), "manifold") == checks.PASS)
    check(_status(cs.check_mesh([box], dict(SPEC, kind="surface")), "manifold") == checks.PASS)
    # flipped normals
    _scene()
    flip = _box("flipped")
    bm = bmesh.new()
    bm.from_mesh(flip.data)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(flip.data)
    bm.free()
    check(_status(cs.check_mesh([flip], SPEC), "normals") == checks.FAIL)


def test_mesh_loose_geometry_and_floating_parts():
    _scene()
    box = _box("body")
    bm = bmesh.new()
    bm.from_mesh(box.data)
    bm.verts.new((units.m(5), 0, 0))
    bm.to_mesh(box.data)
    bm.free()
    check(_status(cs.check_mesh([box], SPEC), "loose") == checks.FAIL)
    _scene()
    a = _box("body")
    b = _box("lid", size_m=(0.4, 0.3, 0.05), at_m=(0, 0, 0.825))  # touches the top face
    check(_status(cs.check_mesh([a, b], SPEC, expect={"z": 0.85}), "floating") == checks.PASS)
    c = _box("hover", size_m=(0.4, 0.3, 0.05), at_m=(0, 0, 1.0))  # 0.175 m above the body
    res = cs.check_mesh([a, c], SPEC, expect={"z": 1.025})
    check(_status(res, "floating") == checks.FAIL, res.items)
    check(_status(cs.check_mesh([a, c], SPEC, expect={"z": 1.025}, allow_floating=True), "floating") == checks.WARN)


def test_mesh_triangle_limits():
    _scene()
    box = _box()
    profile = {"textures": {"maxTrianglesPerMesh": 8}}
    res = cs.check_mesh([box], SPEC, profile)
    check(_status(res, "triangles per mesh") == checks.FAIL)
    res = cs.check_mesh([box], dict(SPEC, budget={"maxTris": {"value": 12}}), {"textures": {"maxTrianglesPerMesh": 100}})
    check(_status(res, "triangles per mesh") == checks.PASS and _status(res, "triangle budget") == checks.PASS)
    res = cs.check_mesh([box], dict(SPEC, budget={"maxTris": {"value": 10}}))
    check(_status(res, "triangle budget") == checks.FAIL)


# ---- maps ----------------------------------------------------------------------------------------
def _tex(n=64):
    y, x = np.mgrid[0:n, 0:n] / float(n)
    return x, y


def test_seam_stats_tell_periodic_from_ramp():
    x, y = _tex(128)
    periodic = np.stack([0.5 + 0.3 * np.sin(2 * np.pi * x) * np.cos(2 * np.pi * y)] * 3, axis=2)
    ramp = np.stack([x * 0.9] * 3, axis=2)
    check(cs.seam_stats(periodic)["ratio"] < 1.5, cs.seam_stats(periodic))
    check(cs.seam_stats(ramp)["ratio"] > 10, cs.seam_stats(ramp))


def test_normal_green_direction_against_a_height_map():
    x, y = _tex(128)
    height = 0.05 * np.sin(2 * np.pi * 4 * y) * np.cos(2 * np.pi * 3 * x)
    dy = np.gradient(height, axis=0) * 128  # per-unit slope, +Y = increasing row
    dx = np.gradient(height, axis=1) * 128
    n = np.stack([-dx, -dy, np.ones_like(height)], axis=2)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    opengl = n * 0.5 + 0.5
    directx = opengl.copy()
    directx[..., 1] = 1.0 - directx[..., 1]
    check(cs.normal_green_direction(opengl, height) == "opengl")
    check(cs.normal_green_direction(directx, height) == "directx")
    check(cs.normal_green_direction(np.full((128, 128, 3), (0.5, 0.5, 1.0)), height) is None)


def _spec_surface(**over):
    spec = {
        "element": "tile",
        "kind": "surface",
        "albedo": {"value": [[0.2, 0.15, 0.1], [0.4, 0.35, 0.2]]},
        "roughness": {"value": [0.85, 0.98]},
        "metalness": {"value": 0.0},
    }
    spec.update(over)
    return spec


def test_maps_of_a_real_bake_pass_and_wrong_spec_fails():
    project()
    geometry.new_scene()
    out = tmpdir()
    mat = materials.build("carpet", "carpet")
    bake.bake(mat, out, "tile", size=128, samples=4)
    profile = export.load_engine("roblox")
    res = cs.check_maps(out, _spec_surface(), profile)
    bad = [i for i in res.items if i["status"] == checks.FAIL]
    check(not bad, bad)
    for key in ("colour map", "albedo vs spec", "normal mean", "colour tiles", "normal tiles", "roughness vs spec"):
        check(_status(res, key.replace("colour map", "color map")) == checks.PASS, (key, res.items))
    check(_status(res, "normal convention") == checks.WARN)
    dark = _spec_surface(albedo={"value": [[0.02, 0.02, 0.02], [0.05, 0.05, 0.05]]}, roughness={"value": [0.1, 0.2]})
    res = cs.check_maps(out, dark, profile)
    check(_status(res, "albedo vs spec") == checks.FAIL and _status(res, "roughness vs spec") == checks.FAIL)
    res = cs.check_maps(out, _spec_surface(), profile, size=256)
    check(_status(res, "expected size") == checks.FAIL)
    res = cs.check_maps(out, _spec_surface(), profile, stem="nope", kinds=["color", "metal"])
    check(_status(res, "color map") == checks.PASS)  # single *_color.png in the folder is found
    res = cs.check_maps(tmpdir(), _spec_surface(), profile)
    check(res.status == checks.FAIL and _status(res, "color map") == checks.FAIL)


def test_maps_catch_bad_content():
    project()
    out = tmpdir()
    x, y = _tex(64)
    ramp = np.stack([x * 0.8, x * 0.8, x * 0.8], axis=2)  # does not tile
    grey = np.full((64, 64, 3), 0.9)
    colour_rough = np.stack([x * 0, x * 0 + 0.9, x * 0 + 0.2], axis=2)  # not single-valued
    tilted = np.full((64, 64, 3), (0.8, 0.5, 0.6))  # normal map leaning hard in X
    write_png(os.path.join(out, "tile_color.png"), np.where(ramp > 0, ramp, 0.3))
    write_png(os.path.join(out, "tile_rough.png"), colour_rough)
    write_png(os.path.join(out, "tile_metal.png"), grey)  # metal 0.9 vs spec 0
    write_png(os.path.join(out, "tile_normal.png"), tilted)
    res = cs.check_maps(out, _spec_surface(), export.load_engine("roblox"))
    check(_status(res, "colour tiles") == checks.FAIL, res.items)
    check(_status(res, "roughness is single") == checks.FAIL)
    check(_status(res, "metalness vs spec") == checks.FAIL)
    check(_status(res, "normal mean") == checks.FAIL)
    check(_status(res, "normal length") == checks.FAIL)
    res = cs.check_maps(out, _spec_surface(), export.load_engine("roblox"), tiling=False)
    check(_status(res, "tiles seamlessly") == checks.SKIP)


def test_seam_axes_y_gates_only_the_top_bottom_wrap_and_warns_on_the_designed_seam():
    project()
    out = tmpdir()
    n = 128
    y, x = np.mgrid[0:n, 0:n] / float(n)
    # periodic in y; a bright line only at the left edge: a designed roll seam at the tile edge
    col = 0.3 + 0.05 * np.sin(2 * np.pi * 4 * y) + 0.02 * np.sin(2 * np.pi * 3 * x)
    col = np.where(x < 0.02, col + 0.35, col)
    rgb = np.stack([col, col, col], axis=2)
    write_png(os.path.join(out, "t_color.png"), rgb)
    spec = _spec_surface(albedo={"value": [[0.0, 0.0, 0.0], [0.9, 0.9, 0.9]]})
    full = cs.check_maps(out, spec, None, stem="t", kinds=["color"])
    check(_status(full, "colour tiles") == checks.FAIL, full.items)
    part = cs.check_maps(out, spec, None, stem="t", kinds=["color"], seam_axes="y")
    check(_status(part, "colour tiles seamlessly (top/bottom wrap)") == checks.PASS, part.items)
    check(_status(part, "colour left/right wrap (designed seam)") == checks.WARN, part.items)


# ---- lights --------------------------------------------------------------------------------------
LIGHT_SPEC = {"light": {"kelvin": {"value": 4100}, "lumens": {"value": 2850}}}


def test_lights_declared_sources():
    good = [{"id": "troffer_1", "kelvin": 4100, "lumens": 2850}, {"id": "troffer_2", "kelvin": 4120, "lumens": 2900}]
    check(cs.check_lights(LIGHT_SPEC, good).status == checks.PASS)
    res = cs.check_lights(LIGHT_SPEC, [{"id": "a", "kelvin": 3000, "lumens": 2850}])
    check(_status(res, "a kelvin") == checks.FAIL and _status(res, "a lumens") == checks.PASS)
    res = cs.check_lights(LIGHT_SPEC, [{"id": "a", "kelvin": 4100, "lumens": 1000}])
    check(_status(res, "a lumens") == checks.FAIL)
    check(cs.check_lights({}, good).status == checks.FAIL)  # no spec row
    check(cs.check_lights(LIGHT_SPEC, []).status == checks.SKIP)
    res = cs.check_lights(LIGHT_SPEC, [{"id": "a", "kelvin": 4100, "lumens": 2850, "exposure": 1.0}])
    check(_status(res, "a exposure") == checks.FAIL)
    res = cs.check_lights({"light": {"kelvin": {"value": None}}}, [{"id": "a", "kelvin": 4100}])
    check(_status(res, "a kelvin") == checks.SKIP)


def test_lights_in_the_scene():
    project()
    geometry.new_scene()
    from realism_kit import photometry

    watts = photometry.lumens_to_watts(2850)
    ok = render.add_area_light("troffer", (0, 0, 5), (0, 0, 0), watts, 0.6, 4100)
    src = [s for s in cs.scene_light_sources()]
    check(len(src) == 1 and abs(src[0]["lumens_from_power"] - 2850) < 1, src)
    check(cs.check_lights(LIGHT_SPEC, src).status == checks.PASS, cs.check_lights(LIGHT_SPEC, src).items)
    ok.data.color = render.kelvin_to_rgb(2700)
    check(_status(cs.check_lights(LIGHT_SPEC, cs.scene_light_sources()), "colour") == checks.FAIL)
    ok.data.color = render.kelvin_to_rgb(4100)
    ok.data.energy *= 2
    check(_status(cs.check_lights(LIGHT_SPEC, cs.scene_light_sources()), "power") == checks.FAIL)
    # the sample key light is the neutral review light and is ignored
    render.add_area_light("sample_key", (0, 0, 5), (0, 0, 0), 30, 2.0, 6500)
    check(len(cs.scene_light_sources()) == 1)
    # the rule survives a different project scale: watts are stored divided by mpu squared
    project(0.305)
    geometry.new_scene()
    render.add_area_light("t", (0, 0, 5), (0, 0, 0), photometry.lumens_to_watts(2850), 0.6, 4100)
    check(abs(cs.scene_light_sources()[0]["lumens_from_power"] - 2850) < 1)


# ---- images --------------------------------------------------------------------------------------
def _img(path, arr):
    return write_png(path, np.clip(arr, 0, 1))


def test_images_good_and_bad_frames():
    d = tmpdir()
    x, y = _tex(256)
    good = np.stack([0.2 + 0.5 * x, 0.2 + 0.4 * y, 0.3 + 0.2 * x * y], axis=2)
    _img(os.path.join(d, "good.png"), good)
    _img(os.path.join(d, "black.png"), np.zeros((256, 256, 3)))
    _img(os.path.join(d, "white.png"), np.ones((256, 256, 3)))
    _img(os.path.join(d, "flat.png"), np.full((256, 256, 3), 0.4))
    _img(os.path.join(d, "small.png"), good[:100, :100])
    entries = [{"id": n, "kind": "render", "path": os.path.join(d, n + ".png")} for n in ("good", "black", "white", "flat", "small")]
    res = cs.check_images(entries)
    check(_status(res, "image good") == checks.PASS, res.items)
    for n in ("black", "white", "flat", "small"):
        check(_status(res, "image %s" % n) == checks.FAIL, (n, res.items))
    res = cs.check_images([{"id": "gone", "kind": "render", "path": os.path.join(d, "gone.png")}])
    check(_status(res, "image gone") == checks.FAIL)
    res = cs.check_images([{"id": "", "kind": "render", "path": os.path.join(d, "good.png")}])
    check(_status(res, "label") == checks.FAIL)
    res = cs.check_images([entries[0], dict(entries[0])])
    check(_status(res, "unique ids") == checks.FAIL)
    check(cs.check_images([entries[0]], min_width=300).status == checks.FAIL)
    check(cs.check_images([]).status == checks.SKIP)


def test_images_size_limits_and_approved_folder():
    d = tmpdir()
    x, y = _tex(64)
    ramp = np.stack([0.2 + 0.5 * x, 0.3 + 0.2 * y, 0.4 + 0.1 * x], axis=2)
    approved = os.path.join(d, "approved")
    os.makedirs(approved)
    _img(os.path.join(approved, "ok.png"), np.tile(ramp, (1, 1, 1)))
    res = cs.check_images([], approved_dir=approved)
    check(_status(res, "approved ok.png") == checks.PASS)
    big = np.tile(ramp, (1, 17, 1))  # 64 x 1088 px
    _img(os.path.join(approved, "big.png"), big)
    res = cs.check_images([], approved_dir=approved)
    check(_status(res, "approved big.png") == checks.FAIL)
    res = cs.check_images([{"id": "w", "kind": "render", "path": os.path.join(approved, "big.png")}], min_width=10, max_edge=1000)
    check(_status(res, "image w") == checks.FAIL)


def test_discover_images_from_index_and_manifest():
    d = tmpdir()
    el = checks.Element(d)
    renders = os.path.join(d, "work", "renders")
    os.makedirs(renders)
    x, y = _tex(32)
    _img(os.path.join(renders, "a.png"), np.stack([x, y, x * y], axis=2))
    with open(os.path.join(renders, "manifest.json"), "w") as fh:
        json.dump({"name": "m", "files": [{"view": "flat", "distance_m": 2.25, "path": "a.png"}]}, fh)
    entries, src = cs.discover_images(el)
    check(len(entries) == 1 and entries[0]["id"] == "m_flat_2.25m" and os.path.isfile(entries[0]["path"]), entries)
    with open(os.path.join(d, "render-index.json"), "w") as fh:
        json.dump({"shots": [{"id": "S01", "kind": "render", "file": "a.png"}]}, fh)
    entries, src = cs.discover_images(el)
    check(entries[0]["id"] == "S01" and os.path.isfile(entries[0]["path"]), (entries, src))


# ---- roundtrip -----------------------------------------------------------------------------------
def test_roundtrip_matches_spec_and_catches_a_wrong_scale():
    project(0.225)
    geometry.new_scene()
    profile = export.load_engine("roblox")
    box = _box()
    geometry.ground(box)
    out = tmpdir()
    path = export.export_fbx(os.path.join(out, "crate.fbx"), [box], engine=profile)
    res = cs.check_roundtrip(path, SPEC, profile)
    bad = [i for i in res.items if i["status"] == checks.FAIL]
    check(not bad, bad)
    check(_status(res, "pivot") == checks.PASS and _status(res, "size z") == checks.PASS)
    # exported in metres mode, read with the roblox profile: 0.225/0.01 = 22.5 times too large
    geometry.new_scene()
    box = _box()
    wrong = export.export_fbx(os.path.join(out, "wrong.fbx"), [box], engine=None)
    res = cs.check_roundtrip(wrong, SPEC, profile)
    check(_status(res, "size x") == checks.FAIL, res.items)
    check(cs.check_roundtrip(os.path.join(out, "nope.fbx"), SPEC, profile).status == checks.FAIL)
    # metres mode round trips with no profile
    res = cs.check_roundtrip(wrong, SPEC, None)
    check(_status(res, "size x") == checks.PASS and _status(res, "size z") == checks.PASS, res.items)


# ---- the whole command ---------------------------------------------------------------------------
def test_rk_check_all_writes_checks_json():
    import subprocess

    from helpers import ROOT, element

    project()
    spec = {
        "schemaVersion": 1, "element": "crate", "kind": "prop", "product": "A wooden crate",
        "dimensions": {"width": {"value": 0.4, "unit": "m", "source": None, "readLevel": "assumed", "note": "test"},
                       "depth": {"value": 0.3, "unit": "m", "source": None, "readLevel": "assumed", "note": "test"},
                       "height": {"value": 0.8, "unit": "m", "source": None, "readLevel": "assumed", "note": "test"}},
        "albedo": {"value": [0.3, 0.2, 0.1], "readLevel": "assumed", "note": "test"},
        "roughness": {"value": [0.5, 0.9], "readLevel": "assumed", "note": "test"},
    }
    script = (
        "import json, os\n"
        "from realism_kit import geometry, units\n"
        "spec = json.load(open(os.path.join(os.path.dirname(__file__), 'spec.json')))\n"
        "d = spec['dimensions']\n"
        "size = tuple(units.m(d[k]['value']) for k in ('width', 'depth', 'height'))\n"
        "geometry.add_box('crate', size, ['m'], center=(0, 0, size[2] / 2))\n"
    )
    prov = {"schemaVersion": 1, "element": "crate", "entries": []}
    d = element(spec, prov, {"build_crate.py": script})
    env = dict(os.environ, REALISM_PROJECT=os.path.join(ROOT, "examples", "realism.project.json"))
    out = subprocess.run(["bash", os.path.join(ROOT, "bin", "rk"), "check", "all", "--dir", d], capture_output=True, text=True, env=env)
    check("RESULT rk_check" in out.stdout, (out.stdout[-2000:], out.stderr[-1500:]))
    with open(os.path.join(d, "checks.json")) as fh:
        doc = json.load(fh)
    status = {r["check"]: r["status"] for r in doc["results"]}
    check(set(status) == set(checks.CHECKS), status)
    check(status["mesh"] in ("pass", "warn"), (status, out.stdout[-2500:]))
    check(status["provenance"] in ("pass", "warn") and status["literals"] == "pass", status)  # warn: tmp dir is not a git repo
    check(status["maps"] == "skip" and status["images"] == "skip" and status["lights"] == "skip", status)
    check(status["roundtrip"] in ("pass", "warn"), (status, out.stdout[-2500:]))
    check(doc["ok"] is True and out.returncode == 0, out.stdout[-1500:])
    # a build script that makes the wrong height turns the check red and the exit code non-zero
    with open(os.path.join(d, "build_crate.py"), "w") as fh:
        fh.write(script.replace("('width', 'depth', 'height')", "('width', 'depth', 'width')"))
    out = subprocess.run(["bash", os.path.join(ROOT, "bin", "rk"), "check", "mesh", "--dir", d], capture_output=True, text=True, env=env)
    check(out.returncode == 1 and "size z" in out.stdout, out.stdout[-800:])
