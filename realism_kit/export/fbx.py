"""FBX export. Headless only (a GUI/MCP session skips it: see ``realism_kit.contract``).

Scale. Blender writes one Blender unit as 100 cm into an FBX. What the engine does with that depends
on the engine, so the global scale comes from one of two modes:

* ``metres`` (default, also when no engine is given): the FBX describes real sizes. The scale is
  ``metresPerUnit``, so a 12-unit object in a 0.225 m-per-unit project is written as 270 cm.
* ``fixed``: the engine profile's literal ``globalScale`` (an engine that reads FBX centimetres as
  its own units, like Roblox, wants 0.01 so one project unit stays one engine unit).
"""

import os

from .. import contract, units


def global_scale(engine=None, scale=None):
    """FBX ``global_scale`` for the project and an engine profile (dict). ``scale`` overrides with a
    dict like the profile's ``fbx.scale`` block, or a bare number."""
    if isinstance(scale, (int, float)):
        return float(scale)
    block = scale or ((engine or {}).get("fbx", {}).get("scale")) or {"mode": "metres"}
    mode = block.get("mode", "metres")
    if mode == "metres":
        return units.metres_per_unit()
    if mode == "fixed":
        return float(block["globalScale"])
    raise ValueError("unknown fbx scale mode %r (metres | fixed)" % (mode,))


def export_fbx(path, objs, engine=None, scale=None):
    """Export ``objs`` to ``path``. ``engine``: a profile dict or a bundled name ("roblox").
    Returns the path, or None when skipped (GUI/MCP session)."""
    import bpy

    from . import load_engine

    if isinstance(engine, str):
        engine = load_engine(engine)
    if not contract.guard("export_fbx"):
        return None
    fbx = (engine or {}).get("fbx", {})
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objs:
        obj.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=path,
        use_selection=True,
        object_types=set(fbx.get("objectTypes", ["MESH", "EMPTY"])),
        apply_scale_options=fbx.get("applyScaleOptions", "FBX_SCALE_NONE"),
        global_scale=global_scale(engine, scale),
        apply_unit_scale=fbx.get("applyUnitScale", True),
        bake_space_transform=fbx.get("bakeSpaceTransform", True),
        axis_forward=fbx.get("axisForward", "-Z"),
        axis_up=fbx.get("axisUp", "Y"),
        use_mesh_modifiers=fbx.get("useMeshModifiers", True),
        add_leaf_bones=fbx.get("addLeafBones", False),
    )
    return path
