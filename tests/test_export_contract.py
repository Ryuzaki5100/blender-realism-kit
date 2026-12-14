import os

import bpy
from helpers import check, close, project, tmpdir

from realism_kit import contract, export, geometry, looks, units


def _import_size(path):
    geometry.new_scene()
    bpy.ops.import_scene.fbx(filepath=path)
    obj = next(o for o in bpy.data.objects if o.type == "MESH")
    return sorted(obj.dimensions, reverse=True)


def test_fbx_scale_from_units():
    out = tmpdir()
    for mpu in (0.225, 0.305):
        project(mpu)
        geometry.new_scene()
        box = geometry.add_box("b", (units.m(2.0), units.m(1.0), units.m(0.5)), ["m"])
        path = export.export_fbx(os.path.join(out, "m_%s.fbx" % mpu), [box])  # metres mode
        dims = _import_size(path)
        close(dims[0], 2.0, 1e-3, "metres-mode FBX should be 2.0 m long at %s" % mpu)
        close(dims[2], 0.5, 1e-3)
    project(0.225)
    geometry.new_scene()
    box = geometry.add_box("b", (units.m(2.0), units.m(1.0), units.m(0.5)), ["m"])
    path = export.export_fbx(os.path.join(out, "rbx.fbx"), [box], engine="roblox")
    dims = _import_size(path)
    # fixed 0.01: one project unit is one FBX centimetre number (imported as 0.01 m)
    close(dims[0], 2.0 / 0.225 * 0.01, 1e-4)


def test_engine_profiles():
    project()
    check("roblox" in export.engines())
    prof = export.load_engine("roblox")
    check(prof["fbx"]["scale"]["globalScale"] == 0.01 and prof["fbx"]["axisUp"] == "Y")
    check(prof["textures"]["naming"]["suffixes"]["rough"] == "rough")
    check("unverified" in prof["provenance"]["textures.maxTextureSize"])
    try:
        export.load_engine("nope")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown engine should raise")
    close(export.global_scale(None), units.metres_per_unit())


def test_result_contract():
    line = contract.format_result("abc", {"ok": True, "n": 3})
    check(line.startswith("RESULT abc {"))
    check(contract.parse(line) == ("abc", {"ok": True, "n": 3}))
    check(contract.parse("not a result") is None)
    check(contract.find_results("noise\n" + line + "\nmore") == [("abc", {"ok": True, "n": 3})])
    check(contract.in_background() and contract.allow_writes() and contract.guard("x"))
    check(contract.script_args(["blender", "--", "a", "b"]) == ["a", "b"])
    got = contract.run("t", lambda: {"v": 1}, exit_on_error=False)
    check(got == {"v": 1, "ok": True})
    bad = contract.run("t", lambda: 1 / 0, exit_on_error=False)
    check(bad["ok"] is False and "ZeroDivisionError" in bad["error"])


def test_gui_session_skips_writes():
    """Under MCP (not background) writes are skipped, not attempted."""
    real = bpy.app.background
    try:
        contract.in_background = lambda: False  # emulate a GUI session for the guard
        check(contract.guard("export_fbx", quiet=True) is False)
        check(export.export_fbx("/nonexistent/never.fbx", []) is None)
        try:
            contract.require_background("bake")
        except RuntimeError:
            pass
        else:
            raise AssertionError("require_background should raise in a GUI session")
    finally:
        contract.in_background = lambda: bool(real)


def test_looks():
    project()
    geometry.new_scene()
    check(looks.names() == ["found_footage", "neutral"])
    looks.apply("neutral")
    looks.apply("found_footage")
    check(any(g.name.startswith("FoundFootage") for g in bpy.data.node_groups))
