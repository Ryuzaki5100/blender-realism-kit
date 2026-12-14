import os

from helpers import check, project, tmpdir

from realism_kit import bake, geometry, materials


def test_bake_writes_four_maps_and_checks_seams():
    project()
    geometry.new_scene()
    out = tmpdir()
    mat = materials.build("carpet", "carpet")
    paths = bake.bake(mat, out, "carpet", size=64, samples=4)
    check(sorted(paths) == ["color", "metal", "normal", "rough"], paths)
    for kind, path in paths.items():
        check(os.path.basename(path) == "carpet_%s.png" % kind, path)
        check(os.path.getsize(path) > 0, path)
    err = bake.seam_error(paths["color"])
    check(0.0 <= err < 0.05, "seam error %r" % err)
    prev = bake.tile_preview(paths["color"], os.path.join(out, "tiles.png"))
    check(os.path.isfile(prev))


def test_bake_naming_and_optional_maps():
    project()
    geometry.new_scene()
    out = tmpdir()
    mat = materials.build("concrete", "c")
    naming = {"template": "T_{stem}_{suffix}.png", "suffixes": {"color": "BaseColor", "rough": "R"}}
    paths = bake.bake(mat, out, "wall", size=32, maps=("color", "rough", "ao", "emission"), samples=2, naming=naming)
    names = sorted(os.path.basename(p) for p in paths.values())
    check(names == ["T_wall_BaseColor.png", "T_wall_R.png", "T_wall_ao.png", "T_wall_emissive.png"], names)


def test_bake_object_and_apply_maps():
    project()
    geometry.new_scene()
    out = tmpdir()
    parts = geometry.Parts([materials.build("prop_wood", "wood")])
    parts.box((2, 2, 2), (0, 0, 1), bevel=0.1, bevel_segments=2)
    obj = parts.finish("crate", fan=True)
    paths = bake.bake_object(obj, out, "crate", size=32, maps=("color", "normal", "rough"), samples=2)
    check(len(paths) == 3 and all(os.path.getsize(p) > 0 for p in paths.values()))
    mat = bake.apply_maps(obj, "crate_final", paths)
    check(len(obj.material_slots) == 1 and obj.material_slots[0].material == mat)
    atlas = os.path.join(out, "crate_uv.npz")
    bake.save_uv(obj, atlas)
    bake.load_uv(obj, atlas)
