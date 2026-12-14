"""views: the standard review renders of an element, written to ``{dir}/work/renders/`` with an index.

    rk views --dir <element dir> --target object   [--count 8] [--blend FILE | build_<element>.py]
    rk views --dir <element dir> --target material [--builder NAME] [--param k=v ...] [--wall NAME]

Object target: the object (from ``build_<element>.py`` or ``--blend``) on the neutral mid-grey ground
of the element sample, under the same neutral studio rig (6500 K key, flat fill, AgX), eight views in
this order (``--count N`` renders the first N):

    front, back, left, right     level with the object, 10 degrees above the horizon
    top                          89 degrees up, image top toward the back
    three_quarter_low            35 degrees to the right of the front, 12 degrees up
    three_quarter_high           35 degrees to the left of the front, 40 degrees up
    close_up                     0.5 m from the junction where the front face meets the ground
                                 (override with ``closeup_at_m``)

"Front" is the side the object faces: Blender ``+Y`` by default, the kit's authoring convention
(``axes.front`` of the Roblox profile); pass ``front="-Y"`` etc. for another. Left and right are the
object's own left and right, seen from outside. The camera is backed off until the whole bounding box
is inside the frame (the close-up is the exception); the rig (light distance and power) is scaled
with the object so a table and a mug are lit alike.

Material target: the existing element sample (:mod:`realism_kit.sample`): the flat square and the
floor-wall corner (neutral grey neighbour wall unless ``wall`` is given) at three distances.

``index.json`` (``{dir}/work/renders/index.json``, the file ``rk check images`` reads) lists every shot:
``id``, ``kind`` ("render"), ``view``, ``file`` (relative to the index), camera position and target in
metres, FOV, distance, seed. ``settingsHash`` is the SHA-256 of everything that determines the picture
(render settings, light rig, FOV, the views and the subject), so equal hashes mean "same settings".
The index keeps the shots of the other target when one is re-rendered.
"""

import hashlib
import json
import math
import os
import re

import bpy
from mathutils import Vector

from . import contract, geometry, kit_info, render, sample, units

VIEW_NAMES = ("front", "back", "left", "right", "top", "three_quarter_low", "three_quarter_high", "close_up")
# name -> (azimuth in degrees counter-clockwise from the front, seen from above; elevation in degrees)
VIEW_ANGLES = {
    "front": (0.0, 10.0),
    "back": (180.0, 10.0),
    "left": (90.0, 10.0),
    "right": (-90.0, 10.0),
    "top": (0.0, 89.0),
    "three_quarter_low": (-35.0, 12.0),
    "three_quarter_high": (35.0, 40.0),
    "close_up": (0.0, 25.0),
}
FRONTS = {"+Y": (0.0, 1.0), "-Y": (0.0, -1.0), "+X": (1.0, 0.0), "-X": (-1.0, 0.0)}
CLOSEUP_M = 0.5
FIT_MARGIN = 1.12  # initial back-off over the bounding sphere
RIG_REFERENCE_M = 1.35  # the element sample's half size: the rig is 1:1 for a 1.35 m radius


def front_from_profile(profile):
    """``"+Y"`` etc. from an engine profile's ``axes.front`` text (``... faces Blender +Y ...``), else +Y."""
    text = ((profile or {}).get("axes") or {}).get("front", "")
    m = re.search(r"Blender\s*([+-][XY])", text)
    return m.group(1) if m else "+Y"


def settings_hash(payload):
    """SHA-256 hex of ``payload`` as canonical JSON."""
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def _rotate(vec2, degrees):
    a = math.radians(degrees)
    x, y = vec2
    return (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a))


def _corners(lo, hi):
    return [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]


def _frame(scene, cam, points):
    """(min uv, max uv, in front of the camera) of ``points`` as seen by ``cam``."""
    from bpy_extras.object_utils import world_to_camera_view

    bpy.context.view_layer.update()
    uvs = [world_to_camera_view(scene, cam, p) for p in points]
    return (
        (min(u.x for u in uvs), min(u.y for u in uvs)),
        (max(u.x for u in uvs), max(u.y for u in uvs)),
        all(u.z > 0 for u in uvs),
    )


def _add_rig(aim, direction, k, kelvin, power_w, size_m, name="views_key"):
    """The studio key for one view: the sample's offsets (left, toward the camera, up), scaled by ``k``,
    power scaled by ``k**2`` so the picture keeps its exposure at any object size."""
    left_m, toward_m, up_m = sample.KEY_OFFSET_M
    d = Vector(direction)
    left = Vector((d.y, -d.x, 0.0))
    pos = aim + d * units.m(toward_m * k) + left * units.m(left_m * k) + Vector((0.0, 0.0, units.m(up_m * k)))
    return render.add_area_light(name, pos, aim, power_w * k * k, size_m * k, kelvin)


def render_object_views(
    objs,
    out_dir,
    count=8,
    front="+Y",
    fov_deg=40.0,
    closeup_m=CLOSEUP_M,
    closeup_at_m=None,
    resolution=(512, 512),
    samples=64,
    denoise=True,
    device="cpu",
    seed=0,
    kelvin=sample.KEY_KELVIN,
    key_power_w=sample.KEY_POWER_W,
    key_size_m=sample.KEY_SIZE_M,
):
    """Render ``count`` (1..8) standard views of the mesh objects ``objs`` into ``out_dir``; returns
    ``(shots, settings)`` where ``shots`` are the index rows. The current scene must hold the objects;
    a ground, lights and cameras are added to it. Headless only."""
    contract.require_background("views.render_object_views")
    if not 1 <= count <= len(VIEW_NAMES):
        raise ValueError("count must be 1..%d, got %r" % (len(VIEW_NAMES), count))
    if front not in FRONTS:
        raise ValueError("front must be one of %s, got %r" % (", ".join(FRONTS), front))
    meshes = [o for o in objs if o.type == "MESH"]
    if not meshes:
        raise ValueError("views: no mesh objects")
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    lo, hi = geometry.bounds(meshes)
    centre = (lo + hi) / 2
    radius = (hi - lo).length / 2
    k = max(0.3, min(20.0, units.to_metres(radius) / RIG_REFERENCE_M))
    h = radius * 6
    sample._quad(
        "views_ground",
        [(centre.x - h, centre.y - h, lo.z), (centre.x + h, centre.y - h, lo.z),
         (centre.x + h, centre.y + h, lo.z), (centre.x - h, centre.y + h, lo.z)],
        sample._ground_material(),
    )
    render.set_world_colour(sample.FILL_COLOUR, sample.FILL_STRENGTH)
    settings = render.setup_cycles(samples=samples, resolution=resolution, denoise=denoise, device=device, seed=seed)
    settings = dict(settings, fov_deg=fov_deg)
    front_vec = FRONTS[front]
    corners = _corners(lo, hi)
    shots = []
    names = VIEW_NAMES[:count]
    for n, view in enumerate(names, start=1):
        az, el = VIEW_ANGLES[view]
        dx, dy = _rotate(front_vec, az)
        horiz = Vector((dx, dy, 0.0))
        elr = math.radians(el)
        if view == "close_up":
            if closeup_at_m is not None:
                aim = Vector(units.m(c) for c in closeup_at_m)
            else:  # middle of the line where the front face meets the ground
                ext = (hi - lo)
                aim = Vector((centre.x + front_vec[0] * ext.x / 2, centre.y + front_vec[1] * ext.y / 2, lo.z))
            dist = units.m(closeup_m)
        else:
            aim = centre
            dist = radius / math.sin(math.radians(fov_deg / 2)) * FIT_MARGIN
        direction = horiz * math.cos(elr) + Vector((0.0, 0.0, math.sin(elr)))
        for attempt in range(16):
            pos = aim + direction * dist
            cam = render.add_camera("cam_%s" % view, pos, aim, fov_deg)
            lo_uv, hi_uv, ahead = _frame(scene, cam, corners)
            fits = ahead and min(lo_uv) >= 0.0 and max(hi_uv) <= 1.0
            if view == "close_up" or fits:
                break
            bpy.data.objects.remove(cam)
            dist *= 1.12
        for old in [o for o in bpy.data.objects if o.name.startswith("views_key")]:
            bpy.data.objects.remove(old)
        _add_rig(aim, horiz, k, kelvin, key_power_w, key_size_m)
        sid = "S%02d_%s" % (n, view)
        fname = "%s.png" % sid
        render.render_still(cam, os.path.join(out_dir, fname))
        shots.append(
            {
                "id": sid,
                "kind": "render",
                "view": view,
                "file": fname,
                "camera_position_m": [round(units.to_metres(c), 4) for c in pos],
                "target_m": [round(units.to_metres(c), 4) for c in aim],
                "distance_m": round(units.to_metres(dist), 4),
                "fov_deg": fov_deg,
                "azimuth_deg": az,
                "elevation_deg": el,
                "bbox_frame_uv": [[round(v, 4) for v in lo_uv], [round(v, 4) for v in hi_uv]],
                "seed": seed,
            }
        )
    rig = {"kelvin": kelvin, "power_w": key_power_w, "size_m": key_size_m, "scale": round(k, 4),
           "offsets_m": list(sample.KEY_OFFSET_M), "fill": [list(sample.FILL_COLOUR), sample.FILL_STRENGTH]}
    subject = {
        "objects": sorted(o.name for o in meshes),
        "bounds_m": [[round(units.to_metres(c), 4) for c in lo], [round(units.to_metres(c), 4) for c in hi]],
        "tris": geometry.tri_count(meshes),
    }
    settings["rig"] = rig
    settings["subject"] = subject
    settings["front"] = front
    settings["views"] = list(names)
    return shots, settings


def write_index(work_renders, element, target, shots, settings, subject_note=None):
    """Write ``{work}/renders/index.json``, keeping the shots of the other target; returns the document."""
    path = os.path.join(work_renders, "index.json")
    kept = []
    if os.path.isfile(path):
        try:
            with open(path) as fh:
                kept = [s for s in json.load(fh).get("shots", []) if s.get("target") != target]
        except (json.JSONDecodeError, OSError):
            kept = []
    info = kit_info()
    shash = settings_hash({"kit": info["version"], "settings": settings})
    for s in shots:
        s["target"] = target
        s["settingsHash"] = shash
    doc = {
        "schemaVersion": 1,
        "element": element,
        "kit": {"version": info["version"], "commit": info["commit"]},
        "target": target,
        "settingsHash": shash,
        "settings": settings,
        "shots": kept + shots,
    }
    if subject_note:
        doc["subject"] = subject_note
    os.makedirs(work_renders, exist_ok=True)
    with open(path, "w") as fh:
        json.dump(doc, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return doc
