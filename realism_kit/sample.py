"""sample: the "element sample", a neutral review scene a critic (human or vision model) can judge.

    from realism_kit import sample
    manifest = sample.sample("carpet_loop", "out/carpet", params={"pile": 1.2})

For a material (builder name, spec dict or bpy Material) it builds

* a flat square sample, ``size_m`` on a side (default 2.7 m), lying on the ground, and
* optionally a floor-wall corner sample: the sampled material on the floor meeting a **neighbour**
  surface on the wall. The wall is a neutral matte grey (``WALL_ALBEDO``, linear 0.5, roughness 0.9,
  the same grey as the object-sample ground) unless ``wall=`` names another builder, spec or
  material, so the junction shows how the sampled surface meets something else (never the sampled
  material on both sides). The camera aims at the floor-wall junction, so the junction is in shot at
  every distance; the manifest records where it falls in each frame (``junction_uv``).

lights them with one neutral studio key light plus a flat world fill, and renders each from three
camera distances (defaults 6.75 m, 2.25 m, 0.675 m: far, mid, near; at 0.225 m per unit that is 30,
10 and 3 units). For an object (or list of objects) it renders the object on a mid-grey ground from
the same distances. Every render is a PNG; ``manifest.json`` records what was rendered and how:
material and params, distances, light, render settings, file paths, kit version and kit git commit.

Studio light (the documented defaults, all in the manifest):

* key: a 2.0 m square area light, colour temperature 6500 K (D65: exactly white in the kit's
  :func:`render.kelvin_to_rgb`), 30 W (Blender area-light watts for a scene in metres, scaled by
  1 / metresPerUnit squared: 592 W at 0.225 m per unit), 2.6 m above the sample centre, 1.4 m toward
  the camera side and 1.0 m to the left, aimed at the sample centre;
* fill: a uniform world at (0.8, 0.8, 0.8) strength 0.25;
* view transform AgX (Filmic then Standard when AgX is missing), exposure 0, Cycles, fixed seed.

The lights are in metres and converted through the project's unit scale, so the same sample looks
the same at any ``metresPerUnit``.
"""

import json
import math
import os

import bpy
from mathutils import Vector

from . import contract, geometry, kit_info, materials, render, units

DEFAULT_DISTANCES_M = (6.75, 2.25, 0.675)
KEY_KELVIN = 6500.0
KEY_POWER_W = 30.0
KEY_SIZE_M = 2.0
KEY_OFFSET_M = (1.0, 1.4, 2.6)  # from the sample centre: left, toward the camera, up (metres)
FILL_COLOUR = (0.8, 0.8, 0.8)
FILL_STRENGTH = 0.25
GROUND_ALBEDO = (0.5, 0.5, 0.5)
WALL_ALBEDO = (0.5, 0.5, 0.5)  # neutral wall of the corner sample (linear RGB)
WALL_ROUGHNESS = 0.9


def _spec(subject):
    """Normalise a builder name or spec dict to a spec dict."""
    if isinstance(subject, str):
        return {"builder": subject}
    spec = dict(subject)
    if "builder" not in spec:
        raise ValueError("a material spec needs a 'builder' key")
    return spec


def _build_material(spec, name):
    mat = materials.build(
        spec["builder"],
        name,
        spec.get("params"),
        spec.get("palette"),
        spec.get("wear"),
        spec.get("tile_size_m"),
    )
    info = {
        "builder": materials.resolve(spec["builder"]),
        "params": dict(spec.get("params") or {}),
        "palette": list(spec.get("palette") or []),
        "wear": dict(spec.get("wear") or {}),
    }
    if "tile_size_m" in mat:
        info["tile_size_m"] = mat["tile_size_m"]
    return mat, info


def _quad(name, corners, material):
    """One-quad mesh object through the kit's world-UV path."""
    import bmesh

    bm = bmesh.new()
    verts = [bm.verts.new(c) for c in corners]
    bm.faces.new(verts)
    return geometry.finish_mesh(name, bm, [material])


def _ground_material():
    mat = bpy.data.materials.new("sample_ground")
    mat.use_nodes = True
    node = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    node.inputs["Base Color"].default_value = (*GROUND_ALBEDO, 1.0)
    node.inputs["Roughness"].default_value = 0.9
    return mat


def _wall_material(wall, name):
    """``(material, info)`` of the corner sample's wall: neutral grey for ``None``; else a builder
    name or spec dict (built like the floor), or a bpy Material."""
    if wall is None:
        mat = bpy.data.materials.new("sample_wall")
        mat.use_nodes = True
        node = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        node.inputs["Base Color"].default_value = (*WALL_ALBEDO, 1.0)
        node.inputs["Roughness"].default_value = WALL_ROUGHNESS
        return mat, {"neutral": True, "albedo": list(WALL_ALBEDO), "roughness": WALL_ROUGHNESS}
    if isinstance(wall, bpy.types.Material):
        return wall, {"material": wall.name}
    return _build_material(_spec(wall), name + "_wall")


def _slug(value):
    return ("%g" % value).replace(".", "p").replace("-", "m")


def _light_position(centre, camera_dir):
    """Key light position (units): ``KEY_OFFSET_M`` = (left, toward the camera, up) metres from
    ``centre``, where ``camera_dir`` is the unit XY vector from the centre toward the camera."""
    left_m, toward_m, up_m = KEY_OFFSET_M
    left = Vector((camera_dir.y, -camera_dir.x, 0.0))  # the camera looks along -camera_dir
    return Vector(centre) + camera_dir * units.m(toward_m) + left * units.m(left_m) + Vector(
        (0.0, 0.0, units.m(up_m))
    )


def _setup_lights(centre, camera_dir, kelvin, power_w, size_m):
    pos = _light_position(centre, camera_dir)
    render.add_area_light("sample_key", pos, centre, power_w, size_m, kelvin)
    render.set_world_colour(FILL_COLOUR, FILL_STRENGTH)
    return {
        "type": "area",
        "kelvin": kelvin,
        "rgb": [round(c, 4) for c in render.kelvin_to_rgb(kelvin)],
        "power_w": power_w,
        "size_m": size_m,
        "position_m": [round(units.to_metres(c), 4) for c in pos],
        "target_m": [round(units.to_metres(c), 4) for c in centre],
        "fill": {"world_colour": list(FILL_COLOUR), "world_strength": FILL_STRENGTH},
    }


def sample(
    subject,
    out_dir,
    params=None,
    palette=None,
    wear=None,
    tile_size_m=None,
    name=None,
    size_m=2.7,
    distances_m=DEFAULT_DISTANCES_M,
    corner=True,
    wall=None,
    resolution=(512, 512),
    samples=64,
    denoise=True,
    fov_deg=40.0,
    elevation_deg=40.0,
    kelvin=KEY_KELVIN,
    key_power_w=KEY_POWER_W,
    key_size_m=KEY_SIZE_M,
    look=None,
    device="cpu",
    seed=0,
    view_transform=None,
):
    """Render the element sample of ``subject`` into ``out_dir``; returns (and writes) the manifest.

    ``subject``: builder name or alias, spec dict (``builder``, ``params``, ``palette``, ``wear``,
    ``tile_size_m``), a bpy Material, a bpy Object or a list of Objects. ``params`` / ``palette`` /
    ``wear`` / ``tile_size_m`` are shortcuts for a builder name. ``wall``: the neighbour surface on the wall of
    the corner sample: a builder name, a spec dict or a bpy Material (default: a neutral matte grey,
    ``WALL_ALBEDO``; never the sampled material). ``look``: optional named look from
    ``realism_kit.looks``. Headless only. Replaces the current scene."""
    contract.require_background("sample.sample")
    os.makedirs(out_dir, exist_ok=True)
    out_dir = os.path.abspath(out_dir)
    is_objects = isinstance(subject, bpy.types.Object) or (
        isinstance(subject, (list, tuple)) and subject and isinstance(subject[0], bpy.types.Object)
    )
    held = None
    if is_objects:
        held = [subject] if isinstance(subject, bpy.types.Object) else list(subject)
    spec = None
    if isinstance(subject, str) or isinstance(subject, dict):
        spec = _spec(subject)
        for key, val in (
            ("params", params),
            ("palette", palette),
            ("wear", wear),
            ("tile_size_m", tile_size_m),
        ):
            if val is not None and key not in spec:
                spec[key] = val
        name = name or spec["builder"]
    elif isinstance(subject, bpy.types.Material):
        name = name or subject.name
    else:
        name = name or (held[0].name if held else "sample")

    if spec is not None:
        geometry.new_scene()  # a builder subject gets a clean scene; Material/Object subjects use
        # the current scene as it is, which should contain only the subject
    scene = bpy.context.scene

    size = units.m(size_m)
    manifest = {
        "kit": kit_info(),
        "kind": "objects" if is_objects else "material",
        "name": name,
        "project": {
            "name": units.load_project()["name"],
            "metresPerUnit": units.metres_per_unit(),
            "unitName": units.unit_name(),
        },
        "size_m": size_m,
        "files": [],
    }

    # ---- subject geometry -------------------------------------------------------------------
    views = []  # (view name, aim point in units, camera azimuth dir)
    if is_objects:
        bpy.context.view_layer.update()
        lo, hi = geometry.bounds(held)
        centre = (lo + hi) / 2
        floor_z = lo.z
        ground = _quad(
            "sample_ground",
            [(-2 * size, -2 * size, floor_z), (2 * size, -2 * size, floor_z),
             (2 * size, 2 * size, floor_z), (-2 * size, 2 * size, floor_z)],
            _ground_material(),
        )
        ground.name = "sample_ground"
        views.append(("object", centre, Vector((0.0, -1.0, 0.0)), elevation_deg))
        manifest["subject"] = {"objects": [o.name for o in held], "bounds_m": {
            "min": [round(units.to_metres(c), 4) for c in lo],
            "max": [round(units.to_metres(c), 4) for c in hi],
        }}
    else:
        if spec is not None:
            mat, info = _build_material(spec, name)
        else:
            mat, info = subject, {"material": subject.name}
        h = size / 2
        _quad("sample_flat", [(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)], mat)
        views.append(("flat", Vector((0.0, 0.0, 0.0)), Vector((0.0, -1.0, 0.0)), elevation_deg))
        manifest["subject"] = info
        if corner:
            wall_mat, winfo = _wall_material(wall, name)
            manifest["wall"] = winfo
            # a second floor + wall pair, shifted aside so the flat sample stays clean
            ox = size * 2.0
            _quad("corner_floor", [(ox - h, -h, 0), (ox + h, -h, 0), (ox + h, h, 0), (ox - h, h, 0)], mat)
            _quad("corner_wall", [(ox - h, h, 0), (ox + h, h, 0), (ox + h, h, size), (ox - h, h, size)], wall_mat)
            junction = Vector((ox, h, 0.0))  # middle of the floor-wall line
            views.append(("corner", junction, Vector((0.0, -1.0, 0.0)), 30.0))

    # ---- lights, render settings -------------------------------------------------------------
    first_centre = views[0][1]
    manifest["light"] = _setup_lights(first_centre, views[0][2], kelvin, key_power_w, key_size_m)
    vt = {"view_transform": tuple(view_transform)} if view_transform else {}
    settings = render.setup_cycles(
        samples=samples, resolution=resolution, denoise=denoise, device=device, seed=seed, **vt
    )
    if look:
        from . import looks

        looks.apply(look, scene)
        settings["look"] = look
    manifest["render"] = dict(settings, fov_deg=fov_deg)

    # ---- renders --------------------------------------------------------------------------------
    for view, aim, direction, elev in views:
        # one key light: it follows the view so every view has the same studio geometry
        key = bpy.data.objects["sample_key"]
        key.location = _light_position(aim, direction)
        key.rotation_euler = (aim - key.location).to_track_quat("-Z", "Y").to_euler()
        for dist_m in distances_m:
            d = units.m(dist_m)
            el = math.radians(elev)
            pos = aim + direction * (d * math.cos(el)) + Vector((0, 0, d * math.sin(el)))
            cam = render.add_camera("cam_%s_%s" % (view, _slug(dist_m)), pos, aim, fov_deg)
            fname = "%s_%s_%sm.png" % (name, view, _slug(dist_m))
            render.render_still(cam, os.path.join(out_dir, fname))
            row = {
                "view": view,
                "distance_m": dist_m,
                "distance_units": round(d, 4),
                "camera_position_m": [round(units.to_metres(c), 4) for c in pos],
                "path": fname,
            }
            if view == "corner":
                from bpy_extras.object_utils import world_to_camera_view

                bpy.context.view_layer.update()
                uv = world_to_camera_view(scene, cam, aim)
                row["junction_uv"] = [round(uv.x, 4), round(uv.y, 4)]  # 0..1 inside the frame
            manifest["files"].append(row)

    manifest["distances_m"] = list(distances_m)
    manifest["out_dir"] = out_dir
    with open(os.path.join(out_dir, "manifest.json"), "w") as fh:
        json.dump(manifest, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return manifest


# ---- preview set: relief and game-eye views ------------------------------------------------------------
# The flat sample is dim and straight-on, which hides relief. The preview set adds, for a surface
# material: a swatch + sphere under a RAKING key (so micro-relief shows) and a large tiled floor seen
# from GAME EYE HEIGHT, to judge tiling repetition and the read at distance.
#
# Documented rig (all recorded in the manifest):
#   swatch: key = 2.0 m square area light, 6500 K, 150 W (calibrated: the swatch renders as its own colour; the 30 W of the element sample is about 0.4 of that), 3.0 m from the swatch
#           centre, 24 degrees above the horizon, from the left (raking); soft fill = world (0.8, 0.8,
#           0.8) at strength 0.30 + a 3.0 m square area fill, 6500 K, 10 W, 3.5 m away on the camera
#           side, 40 degrees up. Flat swatch 0.7 m square (left) and a 0.36 m sphere (right) on the
#           neutral grey ground; camera 2.2 m back, 38 degrees up, 40 degrees horizontal FOV.
#   eye:    sun, 6500 K, strength 5.0 (recalibrated with yarn-tinted sheen 0.5, review-5 R5-03: a map of mean sRGB (156,143,64) renders as (157,146,83) on the floor) from the camera's left, 38 degrees up, 100 degrees
#           round from the view direction; world fill 0.8 grey at 0.30; a 400 m square floor tiled 1:1 at
#           ``tile_size_m``; camera at ``eye_height`` (project key ``eyeHeightUnits``, default 5.5
#           units, e.g. 1.24 m at 0.225 m per unit; a Roblox character's eye), horizontal FOV 70
#           degrees, 3:2 frame, looking at the floor point 1, 3 and 10 m ahead.
# Round-1 fix (review-3 R3-03): the first preview rig used AgX and a 3.0 sun, so a map of mean sRGB
# (136,129,74) rendered as (126,116,78) or darker. The preview now uses the Standard view transform and
# lights calibrated so an albedo renders as itself (see the numbers in preview.json).
EYE_HEIGHT_UNITS = 5.5
EYE_DISTANCES_M = (1.0, 3.0, 10.0)
PREVIEW_SWATCH_M = 0.7
PREVIEW_SPHERE_M = 0.36
PREVIEW_FILL_WORLD = 0.30
PREVIEW_SUN_STRENGTH = 5.0
PREVIEW_KEY_POWER_W = 150.0
PREVIEW_VIEW_TRANSFORM = ("Standard",)
PREVIEW_SUN_ELEVATION_DEG = 38.0
PREVIEW_SUN_AZIMUTH_DEG = 100.0
EYE_FOV_DEG = 70.0


def eye_height_units():
    """Camera eye height in project units: the project file's ``eyeHeightUnits`` else 5.5."""
    proj = units.load_project()
    return float((proj.get("_raw") or proj).get("eyeHeightUnits", EYE_HEIGHT_UNITS))


def _uv_mesh(name, verts, quads, uvs, material):
    import bmesh

    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    uv = bm.loops.layers.uv.new("UVMap")
    for q in quads:
        f = bm.faces.new([vs[i] for i in q])
        f.smooth = True
        for loop, i in zip(f.loops, q):
            loop[uv].uv = uvs[i]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    me.materials.append(material)
    return obj


def _uv_plane(name, centre, size, tile, material):
    """Square on the ground, UV = metres / tile (so one tile of the texture is ``tile`` metres)."""
    cx, cy, cz = centre
    h = size / 2
    verts = [(cx - h, cy - h, cz), (cx + h, cy - h, cz), (cx + h, cy + h, cz), (cx - h, cy + h, cz)]
    n = units.to_metres(size) / tile
    return _uv_mesh(name, verts, [(0, 1, 2, 3)], [(0, 0), (n, 0), (n, n), (0, n)], material)


def _uv_sphere(name, centre, radius, tile_m, material, seg=48, rings=24):
    import math as _m

    cx, cy, cz = centre
    nu = max(1, round(2 * _m.pi * units.to_metres(radius) / tile_m))  # integer repeats: the seam tiles
    nv = _m.pi * units.to_metres(radius) / tile_m
    verts, uvs = [], []
    for j in range(rings + 1):
        th = _m.pi * j / rings
        for i in range(seg + 1):
            ph = 2 * _m.pi * i / seg
            verts.append((cx + radius * _m.sin(th) * _m.cos(ph), cy + radius * _m.sin(th) * _m.sin(ph), cz + radius * _m.cos(th)))
            uvs.append((nu * i / seg, nv * (1 - j / rings)))
    quads = []
    for j in range(rings):
        for i in range(seg):
            a = j * (seg + 1) + i
            quads.append((a, a + 1, a + seg + 2, a + seg + 1))
    # one vertex per (ring, segment) with a duplicated seam column: UVs per vertex are consistent
    return _uv_mesh(name, verts, quads, uvs, material)


def _sun(name, elevation_deg, azimuth_deg, strength, kelvin):
    data = bpy.data.lights.new(name, "SUN")
    data.energy = strength
    data.color = render.kelvin_to_rgb(kelvin)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    el, az = math.radians(elevation_deg), math.radians(azimuth_deg)
    # the sun shines along -(direction toward the light); direction toward the light:
    toward = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    obj.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()
    return obj


def _clear_scene_objects():
    for o in list(bpy.context.scene.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def preview(
    subject,
    out_dir,
    name=None,
    tile_size_m=None,
    eye_distances_m=EYE_DISTANCES_M,
    resolution=(1024, 683),
    samples=64,
    denoise=True,
    device="cpu",
    seed=0,
    view_transform=PREVIEW_VIEW_TRANSFORM,
    key_power_w=None,
    sun_strength=None,
):
    """Render the preview set of a surface into ``out_dir`` and write ``preview.json``.

    ``subject``: a bpy Material (the current scene's other objects are removed) or a builder name /
    spec dict (built in a fresh scene). Files: ``<name>_preview_swatch.png`` and
    ``<name>_eye_<d>m.png`` for each eye distance. Returns the manifest. Headless only."""
    contract.require_background("sample.preview")
    os.makedirs(out_dir, exist_ok=True)
    out_dir = os.path.abspath(out_dir)
    if isinstance(subject, bpy.types.Material):
        mat, info = subject, {"material": subject.name}
        name = name or subject.name
        _clear_scene_objects()
    else:
        spec = _spec(subject)
        name = name or spec["builder"]
        geometry.new_scene()
        mat, info = _build_material(spec, name)
    tile = float(tile_size_m or mat.get("tile_size_m") or geometry.DEFAULT_TILE_M)
    scene = bpy.context.scene
    man = {
        "kit": kit_info(),
        "name": name,
        "subject": info,
        "tile_size_m": tile,
        "project": {"name": units.load_project()["name"], "metresPerUnit": units.metres_per_unit(), "unitName": units.unit_name()},
        "files": [],
    }
    settings = render.setup_cycles(samples=samples, resolution=resolution, denoise=denoise, device=device, seed=seed, view_transform=view_transform)
    man["render"] = settings
    key_power_w = PREVIEW_KEY_POWER_W if key_power_w is None else key_power_w
    sun_strength = PREVIEW_SUN_STRENGTH if sun_strength is None else sun_strength

    # ---- swatch + sphere under a raking key ---------------------------------------------------------
    g = units.m(3.0)
    _quad("preview_ground", [(-g, -g, -units.m(0.0005)), (g, -g, -units.m(0.0005)), (g, g, -units.m(0.0005)), (-g, g, -units.m(0.0005))], _ground_material())
    sw = units.m(PREVIEW_SWATCH_M)
    sp = units.m(PREVIEW_SPHERE_M) / 2
    x_sw, x_sp = -units.m(0.45), units.m(0.38)
    _uv_plane("preview_swatch", (x_sw, 0.0, 0.0), sw, tile, mat)
    _uv_sphere("preview_sphere", (x_sp, 0.0, sp), sp, tile, mat)
    aim = Vector(((x_sw + x_sp) / 2, 0.0, units.m(0.06)))
    d, el = units.m(3.0), math.radians(24.0)
    key_pos = aim + Vector((-d * math.cos(el), 0.0, d * math.sin(el)))  # from the left
    render.add_area_light("preview_key", key_pos, aim, key_power_w, KEY_SIZE_M, KEY_KELVIN)
    fd, fel = units.m(3.5), math.radians(40.0)
    fill_pos = aim + Vector((fd * math.cos(fel) * 0.5, -fd * math.cos(fel) * 0.87, fd * math.sin(fel)))
    render.add_area_light("preview_fill", fill_pos, aim, 10.0, 3.0, KEY_KELVIN)
    render.set_world_colour(FILL_COLOUR, PREVIEW_FILL_WORLD)
    cam_pos = aim + Vector((0.0, -units.m(2.2) * math.cos(math.radians(38)), units.m(2.2) * math.sin(math.radians(38))))
    cam = render.add_camera("preview_cam", cam_pos, aim, 40.0)
    fname = "%s_preview_swatch.png" % name
    render.render_still(cam, os.path.join(out_dir, fname))
    man["files"].append({"view": "swatch", "path": fname, "camera_position_m": [round(units.to_metres(c), 4) for c in cam_pos]})
    man["swatch_rig"] = {
        "key": {"kelvin": KEY_KELVIN, "power_w": key_power_w, "size_m": KEY_SIZE_M, "distance_m": 3.0, "elevation_deg": 24.0, "from": "left"},
        "fill_area": {"kelvin": KEY_KELVIN, "power_w": 10.0, "size_m": 3.0, "distance_m": 3.5, "elevation_deg": 40.0},
        "fill_world": {"colour": list(FILL_COLOUR), "strength": PREVIEW_FILL_WORLD},
        "swatch_m": PREVIEW_SWATCH_M,
        "sphere_diameter_m": PREVIEW_SPHERE_M,
        "fov_deg": 40.0,
    }

    # ---- game eye height over a large tiled floor -----------------------------------------------------
    _clear_scene_objects()
    for light in [li for li in bpy.data.lights]:
        bpy.data.lights.remove(light)
    eye_u = eye_height_units()
    _uv_plane("preview_floor", (0.0, 0.0, 0.0), units.m(400.0), tile, mat)
    _sun("preview_sun", PREVIEW_SUN_ELEVATION_DEG, 90.0 + PREVIEW_SUN_AZIMUTH_DEG, sun_strength, KEY_KELVIN)
    render.set_world_colour(FILL_COLOUR, PREVIEW_FILL_WORLD)
    man["eye"] = {
        "height_units": eye_u,
        "height_m": round(units.to_metres(eye_u), 4),
        "fov_deg": EYE_FOV_DEG,
        "sun": {"kelvin": KEY_KELVIN, "strength": sun_strength, "elevation_deg": PREVIEW_SUN_ELEVATION_DEG, "azimuth_from_view_deg": PREVIEW_SUN_AZIMUTH_DEG},
        "fill_world": {"colour": list(FILL_COLOUR), "strength": PREVIEW_FILL_WORLD},
        "floor_m": 400.0,
        "tiles_per_metre": 1.0 / tile,
    }
    for dist in eye_distances_m:
        cam_pos = Vector((0.0, 0.0, eye_u))
        target = Vector((0.0, units.m(dist), 0.0))
        cam = render.add_camera("eye_%s" % _slug(dist), cam_pos, target, EYE_FOV_DEG, far_m=2000.0)
        fname = "%s_eye_%sm.png" % (name, _slug(dist))
        render.render_still(cam, os.path.join(out_dir, fname))
        man["files"].append(
            {"view": "eye", "distance_m": dist, "path": fname, "camera_position_m": [0.0, 0.0, round(units.to_metres(eye_u), 4)],
             "pitch_deg": round(math.degrees(math.atan2(eye_u, units.m(dist))), 1)}
        )
    man["out_dir"] = out_dir
    with open(os.path.join(out_dir, "preview.json"), "w") as fh:
        json.dump(man, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return man
