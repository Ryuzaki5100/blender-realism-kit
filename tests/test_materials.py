import os

import bpy
from helpers import check, project, tmpdir

from realism_kit import bake, geometry, materials

SURFACE = [
    "wallpaper_pattern", "carpet_loop", "ceiling_tile", "drywall_paint", "concrete",
    "ceramic_tile", "metal_brushed", "wet_concrete", "wood_planks",
]  # fmt: skip


def test_registry_lists_every_builder():
    names = materials.builders()
    for n in SURFACE:
        check(n in names, n)
    check(len(materials.builders("object")) == 11, materials.builders("object"))
    check(materials.resolve("carpet") == "carpet_loop")


def test_every_builder_builds_and_describes():
    project()
    geometry.new_scene()
    for name in materials.builders():
        spec = materials.describe(name)
        check(spec["params"] is not None and spec["doc"], name)
        for key, p in spec["params"].items():
            check("type" in p and "default" in p and "doc" in p, "%s.%s" % (name, key))
            if p["type"] in ("int", "float"):
                check(p["min"] <= (p["default"] if p["default"] is not None else p["min"]) <= p["max"], key)
        mat = materials.build(name, "t_" + name)
        check(isinstance(mat, bpy.types.Material), name)
        check(mat["builder"] == name)


def test_worn_variants_and_motifs():
    project()
    geometry.new_scene()
    for motif in ("stripes", "chevron", "damask_dots"):
        materials.build(
            "wallpaper", "w_" + motif, {"motif": motif}, wear={"stain": 0.6, "grime": 0.4, "yellowing": 0.5}
        )
    materials.build("drywall", "plastic", {"coat": 0.5}, palette=["#5A1F2A"])


def test_rejects_bad_input():
    project()
    for args, text in (
        (("carpet", "x", {"pile": 99}), "outside"),
        (("carpet", "x", {"nope": 1}), "unknown param"),
        (("wallpaper", "x", {"motif": "zigzag"}), "not one of"),
        (("carpet", "x", None, None, {"dirt": 1}), "unknown wear"),
        (("no_such", "x"), "unknown builder"),
    ):
        try:
            materials.build(*args)
        except ValueError as exc:
            check(text in str(exc), "%r should mention %r" % (str(exc), text))
        else:
            raise AssertionError("accepted %r" % (args,))


def test_tile_size_is_metres_not_units():
    sizes = {}
    for mpu in (0.225, 0.305):
        project(mpu)
        geometry.new_scene()
        mat = materials.build("carpet", "c", tile_size_m=1.35)
        sizes[mpu] = mat["tile_size_units"]
        check(abs(mat["tile_size_m"] - 1.35) < 1e-9)
    check(abs(sizes[0.225] - 6.0) < 1e-6, sizes)
    check(abs(sizes[0.305] - 1.35 / 0.305) < 1e-6, sizes)


def test_every_builder_compiles_in_cycles():
    """One tiny colour bake per builder proves the node graph is valid for Cycles."""
    project()
    geometry.new_scene()
    out = tmpdir()
    for name in materials.builders():
        mat = materials.build(name, "bk_" + name)
        paths = bake.bake(mat, out, name, size=16, maps=("color",), samples=1)
        check(os.path.getsize(paths["color"]) > 0, name)
