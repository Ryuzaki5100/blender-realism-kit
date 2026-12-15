"""space.shots: an architectural camera planner. Shots are named JSON entries; each becomes a level
camera (no pitch, so verticals stay vertical: two-point perspective) with lens shift aiming it.

    {"schemaVersion": 1, "shots": [
      {"id": "eye_hall", "kind": "eye", "storey": "S0", "at": [-6, 0], "look": [10, 0, 1.8], "fovDeg": 62},
      {"id": "riding", "kind": "riding", "connector": "esc_long", "t": 0.35, "fovDeg": 70},
      {"id": "slot_up", "kind": "look_up", "connector": "esc_long", "back": 3.0, "targetT": 0.9, "fovDeg": 58},
      {"id": "overlook", "kind": "overlook", "storey": "S1", "at": [10, 14], "look": [10, 4, 0.5], "fovDeg": 74},
      {"id": "landing", "kind": "top_landing", "connector": "esc_long", "fovDeg": 72}]}

Kinds (all heights in metres; ``eyeHeightM`` default 1.6):
  eye          standing at ``at`` on ``storey``, aimed at ``look`` [x, y, z] (z absolute)
  riding       on the steps of ``connector`` at fraction ``t`` of the incline, facing along the
               travel axis (``reverse`` faces back), looking up the slope
  look_up      at the low landing, ``back`` m behind the origin, aimed at the incline at ``targetT``
  overlook     eye height on ``storey`` at ``at`` aimed at ``look``
  close        for inspection crops: stands ``distM`` to the side (``side`` +1/-1) of ``connector`` at
               ``sM`` metres along it (or ``seam`` k, the k-th join of a stretched model) and
               ``heightM`` above the steps, aimed at the step line
  top_landing  on the high landing of ``connector``, ``back`` m onto it, looking along the run
               (``reverse`` looks back down the slot) ; ``look`` overrides the aim point
Every shot gives ``location``, ``yawDeg`` (heading of the optical axis), ``shiftX``, ``shiftY`` (as a
fraction of the frame width), ``fovDeg``, and ``aim``. ``aspect`` is width / height (default 1.6).
"""

import math

from . import plan as P

EYE = 1.6


def _aim(loc, aim, fov_deg, yaw=None):
    """yaw so the optical axis points toward the aim's plan direction (or the given yaw), and the lens
    shift that puts the aim point at the frame centre."""
    dx, dy, dz = aim[0] - loc[0], aim[1] - loc[1], aim[2] - loc[2]
    if yaw is None:
        yaw = math.atan2(dy, dx)
    fwd = (math.cos(yaw), math.sin(yaw))
    right = (math.sin(yaw), -math.cos(yaw))
    depth = dx * fwd[0] + dy * fwd[1]
    if depth <= 1e-6:
        raise ValueError("aim point is behind the camera")
    k = 2.0 * math.tan(math.radians(fov_deg) / 2.0)
    return yaw, (dx * right[0] + dy * right[1]) / depth / k, dz / depth / k


def plan_shot(plan, shot, aspect=1.6):
    kind = shot["kind"]
    eye = shot.get("eyeHeightM", EYE)
    fov = shot.get("fovDeg", 62.0)
    yaw = None
    if kind in ("eye", "overlook"):
        z = P.storey(plan, shot["storey"])["elevation"] + eye
        loc = (shot["at"][0], shot["at"][1], z)
        aim = tuple(shot["look"])
    elif kind == "close":
        c = next(c for c in plan["connectors"] if c["id"] == shot["connector"])
        g = P.escalator_geometry(plan, c)
        seams = P.model_seams(plan, c)
        sm = shot["sM"] if "sM" in shot else seams[shot["seam"]]
        sm = sm + (shot.get("sShiftM", 0.0))
        side = shot.get("side", 1.0)
        dist = shot.get("distM", 2.2)
        x, y, z = P.connector_point(plan, c, sm)
        aim = (x, y, z + shot.get("aimHeightM", 0.3))
        loc = (x + g["n"][0] * side * dist, y + g["n"][1] * side * dist, z + shot.get("heightM", 1.4))
        yaw = math.atan2(aim[1] - loc[1], aim[0] - loc[0])
    elif kind in ("riding", "look_up", "top_landing"):
        c = next(c for c in plan["connectors"] if c["id"] == shot["connector"])
        g = P.escalator_geometry(plan, c)
        lo = P.storey(plan, c["from"])["elevation"]
        o = c["origin"]
        h = math.atan2(g["t"][1], g["t"][0])
        off = shot.get("lateralM", 0.0)

        def at(s, extra=0.0):
            x, y, z = P.connector_point(plan, c, s)
            return (x + g["n"][0] * off, y + g["n"][1] * off, z + extra)

        if kind == "riding":
            s = g["landing"] + shot.get("t", 0.4) * g["run"]
            loc = at(s, eye)
            ahead = min(g["length"], s + shot.get("lookAheadM", 8.0))
            if shot.get("reverse"):
                yaw = h + math.pi
                ahead = max(0.0, s - shot.get("lookAheadM", 8.0))
            aim = at(ahead, shot.get("aimHeightM", 2.2))
            yaw = yaw if yaw is not None else h
        elif kind == "look_up":
            s = -shot.get("back", 3.0)
            x = o[0] + g["t"][0] * s + g["n"][0] * off
            y = o[1] + g["t"][1] * s + g["n"][1] * off
            loc = (x, y, lo + eye)
            aim = at(g["landing"] + shot.get("targetT", 0.85) * g["run"], shot.get("aimHeightM", 1.0))
            yaw = h
        else:  # top_landing
            s = g["length"] - shot.get("back", 0.6)
            loc = at(s, eye) if False else (*at(s)[:2], P.storey(plan, c["to"])["elevation"] + eye)
            if shot.get("reverse"):
                yaw = h + math.pi
                aim = at(g["landing"] + 0.5 * g["run"], 0.0)
                aim = (aim[0], aim[1], P.storey(plan, c["to"])["elevation"] - 2.0)
            else:
                yaw = h
                aim = (loc[0] + g["t"][0] * 12, loc[1] + g["t"][1] * 12, loc[2])
            if "look" in shot:
                aim = tuple(shot["look"])
                yaw = None
    else:
        raise ValueError("unknown shot kind %r" % kind)
    if "look" in shot and kind in ("riding", "look_up"):
        aim = tuple(shot["look"])
        yaw = None
    y, sx, sy = _aim(loc, aim, fov, yaw)
    focus = math.dist(loc, aim)
    return {"id": shot["id"], "focusDistanceM": round(focus, 4), "kind": kind, "location": [round(v, 4) for v in loc], "yawDeg": round(math.degrees(y), 4),
            "shiftX": round(sx, 5), "shiftY": round(sy, 5), "fovDeg": fov, "aim": [round(v, 4) for v in aim],
            "eyeHeightM": eye, "aspect": shot.get("aspect", aspect)}


def plan_all(plan, shots_doc):
    return [plan_shot(plan, s) for s in shots_doc["shots"]]


def add_camera(info, resolution=None):
    """A Blender camera for a planned shot (units through the project scale): level, shifted."""
    import bpy
    from mathutils import Vector

    from .. import units

    cam = bpy.data.cameras.new(info["id"])
    cam.sensor_fit = "HORIZONTAL"
    cam.angle = math.radians(info["fovDeg"])
    cam.shift_x = info["shiftX"]
    cam.shift_y = info["shiftY"]
    cam.clip_start, cam.clip_end = units.m(0.05), units.m(400.0)
    obj = bpy.data.objects.new("cam_" + info["id"], cam)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector([units.m(v) for v in info["location"]])
    obj.rotation_euler = (math.pi / 2, 0.0, math.radians(info["yawDeg"]) - math.pi / 2)
    return obj
