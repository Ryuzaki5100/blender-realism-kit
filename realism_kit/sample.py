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
    settings = render.setup_cycles(
        samples=samples, resolution=resolution, denoise=denoise, device=device, seed=seed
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
