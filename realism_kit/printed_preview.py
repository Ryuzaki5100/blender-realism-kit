"""printed_preview: eye-height renders of a wall or ceiling material from a map folder (Blender, headless).

    from realism_kit import printed_preview
    printed_preview.preview_wall(map_dir, out_dir)          # wall at 1 m and 3 m
    printed_preview.preview_ceiling(map_dir, out_dir)       # ceiling seen 30 and 45 degrees up

The calibrated rig, all in metres (converted through the project unit scale) and written to
``preview.json``:

* camera at the game eye height (``eyeHeightUnits`` of the project file, default 5.5 units), horizontal
  FOV 70 degrees (the same as :mod:`sample`'s floor preview), Cycles, fixed seed, **Standard** view
  transform by default (calibrated colour: a lit map shows its own colour; use ``--agx`` for a look
  render and record which in the manifest);
* **wall**: a 8 m x 3.2 m wall at 1 m and 3 m (frontal, level), four 0.6 x 1.2 m troffer-sized area lights
  at 6500 K (cool white) at 2.65 m, 1.4 m off the wall, 2.4 m apart (the light grazes the wall a little, so
  seams and emboss show), a neutral floor (albedo 0.25) and ceiling (0.7), a faint white world fill;
* **ceiling**: the ceiling plane at 2.7 m (project level-0 range 2.6-2.8 m), the texture tiled 1:1 so one
  texture tile is one 2 x 2 ft module, camera looking up 30 and 45 degrees, two emissive 2 x 4 ft troffer
  panels in the grid, light from a large 6500 K area light on the floor facing up (bounce) plus the fill,
  optionally one vent tile laid in the grid;
* power is **calibrated** per scene: a neutral grey (0.5 linear) test surface is rendered at low
  resolution and the light power scaled until it reads ``TARGET`` linear (wall 0.40, ceiling 0.30), so a
  map's brightness in the render is its albedo times a known illumination, not a guess.
"""

import json
import math
import os

import bpy
import numpy as np
from mathutils import Vector

from . import contract, geometry, kit_info, microsurface, render, units
from .sample import EYE_FOV_DEG, FILL_COLOUR, KEY_KELVIN, _uv_mesh, eye_height_units

WALL_W_M, WALL_H_M = 8.0, 3.2
CEILING_H_M = 2.7
TROFFER_M = (0.6096, 1.2192)  # 2 x 4 ft
TARGET = {"wall": 0.40, "ceiling": 0.30}
FILL = 0.10
SPILL_FACTOR = 0.03  # uplight spill of each fixture as a fraction of the floor-bounce power (the 12 m bounce light carries far more watts)


def _material_grey(albedo, name="grey", rough=0.9):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (albedo, albedo, albedo, 1.0)
    b.inputs["Roughness"].default_value = rough
    return mat


def _emission(name, strength, kelvin=KEY_KELVIN):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*render.kelvin_to_rgb(kelvin), 1.0)
    em.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _rect(name, corners_m, uv_tile_m, material, uv_axes):
    """Quad from four corners (metres), UV = (a, b) metres / tile where (a, b) = the corner coordinates
    picked by ``uv_axes`` (e.g. (0, 2) = x and z for a wall, (0, 1) = x and y for a ceiling)."""
    verts = [tuple(units.m(c) for c in p) for p in corners_m]
    uvs = [(p[uv_axes[0]] / uv_tile_m, p[uv_axes[1]] / uv_tile_m) for p in corners_m] if uv_tile_m else [(0, 0), (1, 0), (1, 1), (0, 1)]
    return _uv_mesh(name, verts, [(0, 1, 2, 3)], uvs, material)


def _luma_of_render(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    a = a.reshape(h, w, 4)[..., :3]
    return a


def _srgb_to_lin(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def _mean_lin(path, box=(0.3, 0.7, 0.3, 0.7)):
    a = _srgb_to_lin(_luma_of_render(path))
    h, w, _ = a.shape
    sub = a[int(box[0] * h) : int(box[1] * h), int(box[2] * w) : int(box[3] * w)]
    return float((0.2126 * sub[..., 0] + 0.7152 * sub[..., 1] + 0.0722 * sub[..., 2]).mean())


def _lights_wall(wall_y_m, power_w):
    out = []
    for i, dx in enumerate((-3.6, -1.2, 1.2, 3.6)):
        loc = Vector((units.m(dx), units.m(wall_y_m - 1.4), units.m(2.65)))
        out.append(render.add_area_light("troffer_key_%d" % i, loc, Vector((units.m(dx), units.m(wall_y_m), units.m(1.2))), power_w, TROFFER_M[0], KEY_KELVIN, size_y_m=TROFFER_M[1]))
    return out


def _set_power(lights, power_w):
    for li in lights:
        li.data.energy = float(power_w) / units.metres_per_unit() ** 2


def _wall_scene(material, tile_m, wall_y_m, grey=None):
    mat = grey or material
    w2 = WALL_W_M / 2.0
    _rect("wall", [(-w2, wall_y_m, 0), (w2, wall_y_m, 0), (w2, wall_y_m, WALL_H_M), (-w2, wall_y_m, WALL_H_M)], tile_m, mat, (0, 2))
    f = _material_grey(0.25, "floor")
    _rect("floor", [(-w2, -3, 0), (w2, -3, 0), (w2, wall_y_m, 0), (-w2, wall_y_m, 0)], 0, f, (0, 1))
    c = _material_grey(0.7, "ceiling")
    _rect("ceiling", [(-w2, wall_y_m, CEILING_H_M), (w2, wall_y_m, CEILING_H_M), (w2, -3, CEILING_H_M), (-w2, -3, CEILING_H_M)], 0, c, (0, 1))
    render.set_world_colour(FILL_COLOUR, FILL)


def preview_wall(out_dir_maps, out_dir, name=None, tile_size_m=None, distances_m=(1.0, 3.0), resolution=(1024, 683), samples=64, view_transform=("Standard",), power_w=None, seed=0):
    """Render the wall preview of the map folder ``out_dir_maps`` at each distance. Returns the manifest."""
    contract.require_background("printed_preview.preview_wall")
    out_dir = os.path.abspath(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    man = microsurface.load_manifest(out_dir_maps)
    name = name or man["stem"]
    tile = float(tile_size_m or man["patchSizeM"])
    eye = eye_height_units()
    rec = {"kit": kit_info(), "name": name, "tile_size_m": tile, "kind": "wall", "files": [], "rig": {}}
    wall_y = 3.5  # room for the 3 m camera and the lights
    # calibration on a grey wall
    geometry.new_scene()
    grey = _material_grey(0.5, "calib")
    _wall_scene(None, tile, wall_y, grey=grey)
    lights = _lights_wall(wall_y, 1000.0)
    settings = render.setup_cycles(samples=24, resolution=(256, 171), denoise=True, device="cpu", seed=seed, view_transform=("Standard",))
    cam = render.add_camera("calib_cam", Vector((0, units.m(wall_y - 1.0), units.m(units.to_metres(eye)))), Vector((0, units.m(wall_y), units.m(units.to_metres(eye)))), EYE_FOV_DEG)
    p = 1000.0 if power_w is None else power_w
    if power_w is None:
        for _ in range(3):
            _set_power(lights, p)
            tmp = os.path.join(out_dir, "_calib.png")
            render.render_still(cam, tmp)
            m = _mean_lin(tmp)
            p *= TARGET["wall"] / max(m, 1e-6)
        os.remove(tmp)
    rec["rig"] = {"power_w_each": round(p, 1), "calibrated_to_linear_grey05": TARGET["wall"], "lights": "4 x 0.6096 x 1.2192 m area, 6500 K, 2.65 m high, 1.4 m off the wall, x = -3.6 / -1.2 / 1.2 / 3.6 m",
                  "fill_world": FILL, "floor_albedo": 0.25, "ceiling_albedo": 0.7, "wall_size_m": [WALL_W_M, WALL_H_M]}
    # the real renders
    geometry.new_scene()
    mat = microsurface.material_from_maps(os.path.abspath(out_dir_maps), name=name, tile_size_m=tile)
    _wall_scene(mat, tile, wall_y)
    lights = _lights_wall(wall_y, p)
    settings = render.setup_cycles(samples=samples, resolution=resolution, denoise=True, device="cpu", seed=seed, view_transform=view_transform)
    rec["render"] = settings
    eye_m = units.to_metres(eye)
    for d in distances_m:
        cam = render.add_camera("wall_%s" % str(d).replace(".", "_"), Vector((0, units.m(wall_y - d), units.m(eye_m))), Vector((0, units.m(wall_y), units.m(eye_m))), EYE_FOV_DEG)
        fn = "%s_wall_%sm.png" % (name, str(d).replace(".", "_"))
        render.render_still(cam, os.path.join(out_dir, fn))
        rec["files"].append({"view": "wall", "distance_m": d, "path": fn, "camera_height_m": round(eye_m, 4), "fov_deg": EYE_FOV_DEG})
    rec["out_dir"] = out_dir
    with open(os.path.join(out_dir, "preview-wall.json"), "w") as fh:
        json.dump(rec, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return rec


def _ceiling_scene(material, vent_material, module_m, tile_m, grey=None):
    mat = grey or material
    L = 14.0
    _rect("ceiling", [(-L, -L, CEILING_H_M), (L, -L, CEILING_H_M), (L, L, CEILING_H_M), (-L, L, CEILING_H_M)], tile_m, mat, (0, 1))
    # the ceiling normal must face down: reverse winding
    ceil = bpy.data.objects["ceiling"]
    import bmesh

    bm = bmesh.new()
    bm.from_mesh(ceil.data)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(ceil.data)
    bm.free()
    f = _material_grey(0.25, "floor")
    _rect("floor", [(-L, -L, 0), (L, -L, 0), (L, L, 0), (-L, L, 0)], 0, f, (0, 1))
    wall = _material_grey(0.55, "walls")
    for i, (a, b) in enumerate((((-L, L, 0), (L, L, 0)), ((L, -L, 0), (-L, -L, 0)), ((-L, -L, 0), (-L, L, 0)), ((L, L, 0), (L, -L, 0)))):
        _rect("wall%d" % i, [a, b, (b[0], b[1], CEILING_H_M), (a[0], a[1], CEILING_H_M)], 0, wall, (0, 1))
    render.set_world_colour(FILL_COLOUR, FILL * 0.5)


def preview_ceiling(out_dir_maps, out_dir, name=None, vent_maps=None, tile_size_m=None, angles_deg=(30.0, 45.0), resolution=(1024, 683), samples=64, view_transform=("Standard",), power_w=None, seed=0):
    """Render the ceiling preview: looking up ``angles_deg`` from eye height. ``vent_maps``: optional map
    folder of a vent tile laid in the grid. Returns the manifest."""
    contract.require_background("printed_preview.preview_ceiling")
    out_dir = os.path.abspath(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    man = microsurface.load_manifest(out_dir_maps)
    name = name or man["stem"]
    tile = float(tile_size_m or man["patchSizeM"])
    eye = eye_height_units()
    eye_m = units.to_metres(eye)
    cam_xy = (tile / 2.0, tile / 2.0)  # the middle of a tile column, so a tee is not directly overhead
    rec = {"kit": kit_info(), "name": name, "tile_size_m": tile, "kind": "ceiling", "files": [], "rig": {}}

    def floor_light(power):
        loc = Vector((units.m(cam_xy[0]), units.m(cam_xy[1] + 4.0), units.m(0.4)))
        return render.add_area_light("bounce_floor", loc, Vector((units.m(cam_xy[0]), units.m(cam_xy[1] + 4.0), units.m(CEILING_H_M))), power, 12.0, KEY_KELVIN, size_y_m=12.0)

    # calibration on a grey ceiling at 45 degrees
    geometry.new_scene()
    grey = _material_grey(0.5, "calib")
    _ceiling_scene(None, None, tile, tile, grey=grey)
    li = floor_light(1000.0)
    render.setup_cycles(samples=24, resolution=(256, 171), denoise=True, device="cpu", seed=seed, view_transform=("Standard",))
    el = math.radians(45.0)
    tgt = Vector((units.m(cam_xy[0]), units.m(cam_xy[1] + 1.0), units.m(eye_m + 1.0 * math.tan(el))))
    cam = render.add_camera("calib_cam", Vector((units.m(cam_xy[0]), units.m(cam_xy[1]), units.m(eye_m))), tgt, EYE_FOV_DEG)
    p = 1000.0 if power_w is None else power_w
    if power_w is None:
        for _ in range(3):
            li.data.energy = float(p) / units.metres_per_unit() ** 2
            tmp = os.path.join(out_dir, "_calib.png")
            render.render_still(cam, tmp)
            m = _mean_lin(tmp)
            p *= TARGET["ceiling"] / max(m, 1e-6)
        os.remove(tmp)
    rec["rig"] = {"floor_bounce_power_w": round(p, 1), "calibrated_to_linear_grey05": TARGET["ceiling"], "ceiling_height_m": CEILING_H_M,
                  "lights": "12 x 12 m area light on the floor facing up (bounce), 6500 K; four 2 x 4 ft troffers with a white frame, an emissive lens (0.9) and an uplight spill (3 percent of the bounce power, 0.6 m below the ceiling)", "fill_world": FILL * 0.5,
                  "camera": {"height_m": round(eye_m, 4), "fov_deg": EYE_FOV_DEG}}
    geometry.new_scene()
    mat = microsurface.material_from_maps(os.path.abspath(out_dir_maps), name=name, tile_size_m=tile)
    vmat = microsurface.material_from_maps(os.path.abspath(vent_maps), name=name + "_vent", tile_size_m=tile) if vent_maps else None
    _ceiling_scene(mat, vmat, tile, tile)
    li = floor_light(p)
    z = CEILING_H_M - 0.004
    frame_mat = _material_grey(0.8, "troffer_frame", rough=0.4)
    lens_mat = _emission("troffer_lens", 0.9)  # lens radiance below clipping before the view transform
    for (x0, y0) in ((0.0, 2.0 * tile), (0.0, 6.0 * tile), (-3.0 * tile, 4.0 * tile), (3.0 * tile, 4.0 * tile)):
        x1, y1 = x0 + TROFFER_M[0], y0 + TROFFER_M[1]
        tag = "%d_%d" % (round(x0 / tile), round(y0 / tile))
        _rect("troffer_frame_" + tag, [(x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z)], 0, frame_mat, (0, 1))
        m = 0.035  # frame width
        _rect("troffer_lens_" + tag, [(x0 + m, y1 - m, z - 0.001), (x1 - m, y1 - m, z - 0.001), (x1 - m, y0 + m, z - 0.001), (x0 + m, y0 + m, z - 0.001)], 0, lens_mat, (0, 1))
        # fixture spill: an upward area light just under the ceiling makes the light pool on the tiles round it
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        render.add_area_light("spill_" + tag, Vector((units.m(cx), units.m(cy), units.m(CEILING_H_M - 0.6))), Vector((units.m(cx), units.m(cy), units.m(CEILING_H_M))), p * SPILL_FACTOR, TROFFER_M[0] * 2.0, KEY_KELVIN, size_y_m=TROFFER_M[1] * 2.0)
    if vmat:
        x0, y0 = 1.0 * tile, 3.0 * tile
        _rect("vent_tile", [(x0, y0, CEILING_H_M - 0.002), (x0 + tile, y0, CEILING_H_M - 0.002), (x0 + tile, y0 + tile, CEILING_H_M - 0.002), (x0, y0 + tile, CEILING_H_M - 0.002)], 0, vmat, (0, 1))
        vo = bpy.data.objects["vent_tile"]
        import bmesh

        bm = bmesh.new()
        bm.from_mesh(vo.data)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(vo.data)
        bm.free()
    rec["render"] = render.setup_cycles(samples=samples, resolution=resolution, denoise=True, device="cpu", seed=seed, view_transform=view_transform)
    for ang in angles_deg:
        el = math.radians(ang)
        tgt = Vector((units.m(cam_xy[0]), units.m(cam_xy[1] + 1.0), units.m(eye_m + 1.0 * math.tan(el))))
        cam = render.add_camera("ceil_%d" % int(ang), Vector((units.m(cam_xy[0]), units.m(cam_xy[1]), units.m(eye_m))), tgt, EYE_FOV_DEG)
        fn = "%s_ceiling_%ddeg.png" % (name, int(ang))
        render.render_still(cam, os.path.join(out_dir, fn))
        rec["files"].append({"view": "ceiling", "pitch_deg": ang, "path": fn, "camera_height_m": round(eye_m, 4), "fov_deg": EYE_FOV_DEG})
    rec["out_dir"] = out_dir
    with open(os.path.join(out_dir, "preview-ceiling.json"), "w") as fh:
        json.dump(rec, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return rec
