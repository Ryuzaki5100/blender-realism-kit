import json
import os

import bpy
from helpers import check, project, tmpdir

from realism_kit import __version__, bake, geometry, sample


def _quick(out, **kw):
    return sample.sample(
        "carpet_loop", out, resolution=(64, 64), samples=6, denoise=False, **kw
    )


def test_carpet_sample_three_pngs_and_manifest():
    project()
    out = tmpdir()
    man = _quick(out, corner=False, params={"pile": 1.2}, wear={"stain": 0.2})
    pngs = [f for f in os.listdir(out) if f.endswith(".png")]
    check(len(pngs) == 3, pngs)
    for f in man["files"]:
        check(os.path.getsize(os.path.join(out, f["path"])) > 0, f)
    check([f["distance_m"] for f in man["files"]] == [6.75, 2.25, 0.675])
    check([round(f["distance_units"], 4) for f in man["files"]] == [30.0, 10.0, 3.0], man["files"])
    with open(os.path.join(out, "manifest.json")) as fh:
        disk = json.load(fh)
    check(disk["kit"]["version"] == __version__)
    check(disk["subject"]["builder"] == "carpet_loop" and disk["subject"]["params"] == {"pile": 1.2})
    check(disk["subject"]["wear"] == {"stain": 0.2})
    check(disk["light"]["kelvin"] == 6500.0 and disk["light"]["power_w"] > 0)
    check(disk["render"]["view_transform"] in ("AgX", "Filmic", "Standard"))
    check(disk["render"]["resolution"] == [64, 64] and disk["project"]["metresPerUnit"] == 0.225)
    check("commit" in disk["kit"])


def test_corner_sample_adds_three_more_views():
    project()
    out = tmpdir()
    man = _quick(out, corner=True)
    views = [f["view"] for f in man["files"]]
    check(views == ["flat"] * 3 + ["corner"] * 3, views)
    check(len([f for f in os.listdir(out) if f.endswith(".png")]) == 6)


def test_sample_looks_the_same_at_any_unit_scale():
    means = []
    for mpu in (0.225, 0.305):
        project(mpu)
        out = tmpdir()
        man = _quick(out, corner=False, distances_m=(2.25,))
        means.append(bake._load(os.path.join(out, man["files"][0]["path"])))
    diff = abs(means[0] - means[1]).mean()
    check(diff < 0.01, "images differ by %.4f between 0.225 and 0.305 m per unit" % diff)


def _corner_materials():
    floor = bpy.data.objects["corner_floor"].data.materials[0]
    wall = bpy.data.objects["corner_wall"].data.materials[0]
    return floor, wall


def _base_colour(mat):
    node = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    return tuple(node.inputs["Base Color"].default_value)[:3]


def test_corner_wall_is_a_neutral_neighbour_by_default():
    project()
    out = tmpdir()
    man = _quick(out, corner=True)
    floor, wall = _corner_materials()
    check(floor != wall, "the sampled material must not be on both surfaces")
    check(wall.name == "sample_wall" and _base_colour(wall) == sample.WALL_ALBEDO, _base_colour(wall))
    check(floor.get("builder") == "carpet_loop")
    check(man["wall"] == {"neutral": True, "albedo": [0.5, 0.5, 0.5], "roughness": 0.9}, man["wall"])


def test_corner_wall_takes_a_builder_spec_or_material():
    project()
    out = tmpdir()
    man = _quick(out, corner=True, wall="concrete")
    floor, wall = _corner_materials()
    check(wall.get("builder") == "concrete" and floor.get("builder") == "carpet_loop")
    check(man["wall"]["builder"] == "concrete")
    man = _quick(out, corner=True, wall={"builder": "drywall", "params": {"coat": 0.5}})
    check(man["wall"]["builder"] == "drywall_paint" and man["wall"]["params"] == {"coat": 0.5}, man["wall"])
    from realism_kit import materials

    geometry.new_scene()
    mat = materials.build("wood", "neighbour")
    man = sample.sample(
        materials.build("carpet", "floor_mat"), out, resolution=(32, 32), samples=2, denoise=False,
        distances_m=(2.25,), wall=mat,
    )
    check(man["wall"] == {"material": "neighbour"}, man["wall"])
    check(_corner_materials()[1] == mat)


def test_corner_junction_is_in_shot_at_every_distance():
    project()
    out = tmpdir()
    man = _quick(out, corner=True)
    rows = [f for f in man["files"] if f["view"] == "corner"]
    check(len(rows) == 3)
    for f in rows:
        u, v = f["junction_uv"]
        check(0.25 <= u <= 0.75 and 0.25 <= v <= 0.75, "junction at %s in the %.3f m frame" % (f["junction_uv"], f["distance_m"]))
    # the two surfaces really are different in the near shot: wall above the junction, floor below
    near = next(f for f in rows if f["distance_m"] == 0.675)
    img = bake._load(os.path.join(out, near["path"]))
    h = img.shape[0]
    top, bottom = img[int(h * 0.75) :].mean(), img[: int(h * 0.25)].mean()
    check(abs(top - bottom) > 0.02, (top, bottom))
