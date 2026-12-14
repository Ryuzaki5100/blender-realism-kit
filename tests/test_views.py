"""rk views: eight standard views of an object, the material sample, and the index."""

import json
import os
import subprocess

from helpers import ROOT, check, element, project, tmpdir

from realism_kit import checks, checks_scene as cs, geometry, units, views

BUILD = """\
import json, os
from realism_kit import geometry, units
spec = json.load(open(os.path.join(os.path.dirname(__file__), "spec.json")))
d = spec["dimensions"]
size = tuple(units.m(d[k]["value"]) for k in ("width", "depth", "height"))
geometry.add_box("crate", size, ["m"], center=(0, 0, size[2] / 2))
"""
SPEC = {"element": "crate", "dimensions": {k: {"value": v} for k, v in (("width", 0.4), ("depth", 0.3), ("height", 0.8))}}


def _crate():
    geometry.new_scene()
    s = [units.m(v) for v in (0.4, 0.3, 0.8)]
    return geometry.add_box("crate", tuple(s), ["m"], center=(0, 0, s[2] / 2))


def _render(out, **kw):
    kw.setdefault("resolution", (64, 64))
    kw.setdefault("samples", 4)
    kw.setdefault("denoise", False)
    return views.render_object_views([_crate()], out, **kw)


def test_eight_views_in_order_with_camera_sides():
    project()
    out = tmpdir()
    shots, settings = _render(out)
    check([s["view"] for s in shots] == list(views.VIEW_NAMES), [s["view"] for s in shots])
    check([s["id"] for s in shots][:2] == ["S01_front", "S02_back"])
    for s in shots:
        check(os.path.getsize(os.path.join(out, s["file"])) > 0, s["file"])
    pos = {s["view"]: s["camera_position_m"] for s in shots}
    # the box is centred on x = y = 0; front faces +Y, left is -X (the object's own left)
    check(pos["front"][1] > 0.5 and abs(pos["front"][0]) < 1e-3, pos["front"])
    check(pos["back"][1] < -0.5)
    check(pos["left"][0] < -0.5 and pos["right"][0] > 0.5)
    check(pos["top"][2] > pos["front"][2] * 2, "top camera is high")
    check(pos["three_quarter_low"][0] > 0 and pos["three_quarter_high"][0] < 0)
    close = next(s for s in shots if s["view"] == "close_up")
    check(abs(close["distance_m"] - 0.5) < 1e-3, close["distance_m"])
    check(close["target_m"] == [0.0, 0.15, 0.0], close["target_m"])  # middle of the front / ground line
    for s in shots:
        if s["view"] != "close_up":
            (u0, v0), (u1, v1) = s["bbox_frame_uv"]
            check(min(u0, v0) >= 0 and max(u1, v1) <= 1.0, "bounding box inside the frame in %s: %s" % (s["view"], s["bbox_frame_uv"]))
            check(max(u1 - u0, v1 - v0) > 0.3, "subject fills the frame in %s" % s["view"])


def test_count_front_axis_and_closeup_override():
    project()
    out = tmpdir()
    shots, settings = _render(out, count=3, front="-Y", closeup_at_m=(0.1, 0.0, 0.8))
    check([s["view"] for s in shots] == ["front", "back", "left"])
    check(shots[0]["camera_position_m"][1] < -0.5 and shots[2]["camera_position_m"][0] > 0.5)  # facing -Y: left is +X
    check(settings["front"] == "-Y" and settings["views"] == ["front", "back", "left"])
    shots, _ = _render(tmpdir(), count=8, closeup_at_m=(0.1, 0.0, 0.8))
    check(shots[-1]["target_m"] == [0.1, 0.0, 0.8])
    for bad in (0, 9):
        try:
            _render(tmpdir(), count=bad)
        except ValueError:
            continue
        raise AssertionError("count %d must be refused" % bad)
    try:
        _render(tmpdir(), front="up")
    except ValueError:
        pass
    else:
        raise AssertionError("front must be refused")
    check(views.front_from_profile({"axes": {"front": "authored front faces Blender +Y (Roblox -Z)"}}) == "+Y")
    check(views.front_from_profile({"axes": {"front": "faces Blender -X"}}) == "-X" and views.front_from_profile(None) == "+Y")


def test_rig_scales_with_the_object():
    project()
    geometry.new_scene()
    big = geometry.add_box("big", tuple(units.m(v) for v in (8.0, 6.0, 4.0)), ["m"], center=(0, 0, units.m(2.0)))
    out = tmpdir()
    shots, settings = views.render_object_views([big], out, count=1, resolution=(48, 48), samples=2, denoise=False)
    check(settings["rig"]["scale"] > 2.0, settings["rig"])
    (u0, v0), (u1, v1) = shots[0]["bbox_frame_uv"]
    check(min(u0, v0) >= 0 and max(u1, v1) <= 1.0)  # backed off far enough
    check(shots[0]["distance_m"] > 8.0)


def test_index_and_settings_hash():
    project()
    out = tmpdir()
    shots1, set1 = _render(out, count=2)
    renders = tmpdir()
    doc = views.write_index(renders, "crate", "object", [dict(s, file="views/" + s["file"]) for s in shots1], set1)
    check(doc["settingsHash"] and len(doc["settingsHash"]) == 64 and doc["shots"][0]["settingsHash"] == doc["settingsHash"])
    shots2, set2 = _render(tmpdir(), count=2)
    check(views.settings_hash({"kit": "x", "settings": set1}) == views.settings_hash({"kit": "x", "settings": set2}))
    shots3, set3 = _render(tmpdir(), count=2, resolution=(80, 80))
    check(views.settings_hash({"kit": "x", "settings": set1}) != views.settings_hash({"kit": "x", "settings": set3}))
    check(doc["kit"]["version"] and "commit" in doc["kit"] and doc["schemaVersion"] == 1)
    # re-writing the index for another target keeps the first target's shots; same target replaces
    doc2 = views.write_index(renders, "crate", "material", [{"id": "S01_flat", "kind": "render", "file": "sample/a.png"}], {"x": 1})
    check([s["target"] for s in doc2["shots"]] == ["object", "object", "material"])
    doc3 = views.write_index(renders, "crate", "object", [{"id": "only", "kind": "render", "file": "views/o.png"}], {"x": 2})
    check([s["id"] for s in doc3["shots"]] == ["S01_flat", "only"])


def test_cli_object_and_material_then_check_images():
    rk = os.path.join(ROOT, "bin", "rk")
    env = dict(os.environ, REALISM_PROJECT=os.path.join(ROOT, "examples", "realism.project.json"))
    d = element(SPEC, {"schemaVersion": 1, "element": "crate", "entries": []}, {"build_crate.py": BUILD})
    out = subprocess.run(
        ["bash", rk, "views", "--dir", d, "--target", "object", "--count", "3", "--res", "224", "--samples", "4"],
        capture_output=True, text=True, env=env)
    check(out.returncode == 0 and "RESULT rk_views" in out.stdout, (out.stdout[-800:], out.stderr[-800:]))
    index = os.path.join(d, "work", "renders", "index.json")
    with open(index) as fh:
        doc = json.load(fh)
    check([s["view"] for s in doc["shots"]] == ["front", "back", "left"] and doc["settings"]["source"] == "build_crate.py")
    check(all(os.path.isfile(os.path.join(os.path.dirname(index), s["file"])) for s in doc["shots"]))
    rec = {"schemaVersion": 1, "element": "crate", "builder": "carpet_loop", "layers": [{"id": "a", "stage": "base_albedo", "why": "x" * 12, "nodes": ["N"], "params": []}]}
    with open(os.path.join(d, "recipe.json"), "w") as fh:
        json.dump(rec, fh)
    out = subprocess.run(
        ["bash", rk, "views", "--dir", d, "--target", "material", "--res", "224", "--samples", "4", "--wall", "concrete"],
        capture_output=True, text=True, env=env)
    check(out.returncode == 0, (out.stdout[-800:], out.stderr[-800:]))
    with open(index) as fh:
        doc = json.load(fh)
    check(len(doc["shots"]) == 3 + 6 and {s["target"] for s in doc["shots"]} == {"object", "material"}, [s["id"] for s in doc["shots"]])
    check(doc["settings"]["wall"]["builder"] == "concrete")
    # what rk views writes is what rk check images reads
    project()
    entries, source = cs.discover_images(checks.Element(d))
    check(len(entries) == 9 and source.endswith("index.json"), (len(entries), source))
    res = cs.check_images(entries)
    check(res.status in (checks.PASS, checks.WARN) and not [i for i in res.items if i["status"] == checks.FAIL], res.items)
    out = subprocess.run(["bash", rk, "views", "--dir", tmpdir(), "--target", "object"], capture_output=True, text=True, env=env)
    check(out.returncode == 1, "no build script and no --blend is an error")
