"""space.lighting: interior lighting for big voids, and exposure from a grey card.

``rig(scene, lighting)`` turns the build's troffers into real light:

* one rectangular **area light** per troffer, at the lens, aimed down, colour from its kelvin, power
  from its lumens by the kit's convention (``photometry``: watts = lumens / 683, applied as
  radiometric watts; see ``docs`` of that module) with a ``spread`` narrower than Lambert, so the
  pool under each fixture falls off and the ground between fixtures stays darker;
* the lens mesh is visible to the camera only (it shows the glow, it does not light twice); its
  emission is the area light's radiance ``P / (pi * A)``, so it reads as bright as the light it is;
* optional uplight spill: a small share of the output thrown at the ceiling, as real troffers do;
* a dark world (a windowless interior has no sky) with an optional faint haze;
* no fill light.

``expose(scene, ...)`` sets the scene's exposure ONCE from an 18 percent grey card (the same card a
photographer meters): the card is lit by the rig where the viewer stands, a low-resolution probe
render reads its linear value, and the view-transform exposure puts that at ``target`` (0.18 by
default, so mid-grey stays mid-grey: under-exposure is what turns warm light mustard).

``lighting.json`` (``record``) stores the sources, the conversion formula and the exposure so the
next agent does not redo it.
"""

import json
import math
import os

import bpy
import numpy as np
from mathutils import Vector

from .. import photometry, render, units

DEFAULT = {
    "spreadDeg": 150.0,
    "uplightShare": 0.06,
    "haze": {"densityPerM": 0.0, "color": [0.9, 0.88, 0.8]},
    "world": {"color": [0.0, 0.0, 0.0], "strength": 0.0},
    "card": {"albedo": 0.18, "size": 0.4},
}


def lens_radiance(lumens, size_m):
    """Emission strength matching an area light of ``lumens`` over a lens ``size_m`` (w, h) metres:
    ``P / (pi * A)`` with P in kit watts."""
    area = size_m[0] * size_m[1]
    return photometry.lumens_to_watts(lumens) / (math.pi * area)


def rig(sc, lighting=None):
    """Add lights for ``sc.troffers`` (and plan fixtures). Returns {"lights": [...], "count": n}."""
    cfg = json.loads(json.dumps(DEFAULT))
    for k, v in (lighting or {}).items():
        cfg[k] = {**cfg[k], **v} if isinstance(cfg.get(k), dict) and isinstance(v, dict) else v
    lights = []
    lens_mats = {}
    for i, tr in enumerate(sc.troffers):
        if tr.get("dead"):
            continue  # a dead fixture is dark, not dimmer
        w_kit = photometry.lumens_to_watts(tr["lumens"])
        loc = Vector((units.m(tr["x"]), units.m(tr["y"]), units.m(tr["z"] + 0.004)))
        tgt = loc - Vector((0, 0, 1))
        obj = render.add_area_light("troffer_%03d" % i, loc, tgt, w_kit * (1.0 - cfg["uplightShare"]), tr["size"][0],
                                    tr["kelvin"], size_y_m=tr["size"][1])
        obj.data.spread = math.radians(tr.get("spreadDeg", cfg["spreadDeg"]))
        lights.append(obj)
        if cfg["uplightShare"] > 0:
            up = render.add_area_light("troffer_up_%03d" % i, loc + Vector((0, 0, units.m(0.03))), loc + Vector((0, 0, 1)),
                                       w_kit * cfg["uplightShare"], tr["size"][0], tr["kelvin"], size_y_m=tr["size"][1])
            up.data.spread = math.radians(180.0)
            lights.append(up)
    # lenses: camera-visible emitters only
    for name, obj in sc.objects.items():
        if not name.startswith("troffers_"):
            continue
        for slot in obj.material_slots:
            mat = slot.material
            if mat is not None and mat.get("finish_kind") == "emissive" and mat.name.split(".")[0] != "lens_off":
                mat = slot.material = mat.copy()  # one lens material per room: its own lumens
                trs = [t for t in sc.troffers if "troffers_" + t["room"] == name and not t.get("dead")]
                if trs:
                    t0 = trs[0]
                    em = next(n for n in mat.node_tree.nodes if n.type == "EMISSION")
                    em.inputs["Strength"].default_value = lens_radiance(t0["lumens"], t0["size"])
                    em.inputs["Color"].default_value = (*render.kelvin_to_rgb(t0["kelvin"]), 1.0)
        obj.visible_diffuse = False
        obj.visible_glossy = False
        obj.visible_transmission = False
        obj.visible_volume_scatter = False
        obj.visible_shadow = False
    # world and haze
    render.set_world_colour(cfg["world"]["color"], cfg["world"]["strength"])
    if cfg["haze"]["densityPerM"] > 0:
        render.add_haze(cfg["haze"]["densityPerM"], tuple(cfg["haze"]["color"]))
    sc.info["lighting"] = cfg
    return {"lights": lights, "count": len(lights)}


def add_card(position_m, facing_m, size_m=0.4, albedo=0.18, name="grey_card"):
    """A matte neutral card at ``position_m`` whose normal points toward ``facing_m`` (metres)."""
    import bmesh

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (albedo, albedo, albedo, 1.0)
    b.inputs["Roughness"].default_value = 1.0
    for key in ("Specular IOR Level", "Specular"):
        if key in b.inputs:
            b.inputs[key].default_value = 0.0
            break
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    h = units.m(size_m) / 2
    vs = [bm.verts.new(p) for p in ((-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0))]
    bm.faces.new(vs)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector([units.m(v) for v in position_m])
    d = Vector([units.m(f) for f in facing_m]) - obj.location
    obj.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return obj


def _probe(camera, card, tmp, res=(256, 160), samples=48):
    scene = bpy.context.scene
    saved = (scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples, scene.render.film_transparent,
             scene.render.filepath, scene.camera, scene.view_settings.view_transform, scene.view_settings.exposure,
             scene.render.image_settings.color_mode, scene.cycles.use_denoising)
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.camera = camera
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.0
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = tmp
    others = [o for o in bpy.data.objects if o.type == "MESH" and o is not card]
    for o in others:
        o.is_holdout = True
    arr = render._render_array(tmp)
    for o in others:
        o.is_holdout = False
    (scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples, scene.render.film_transparent,
     scene.render.filepath, scene.camera, scene.view_settings.view_transform, scene.view_settings.exposure,
     scene.render.image_settings.color_mode, scene.cycles.use_denoising) = saved
    mask = arr[..., 3] > 0.9
    if not mask.any():
        return None
    rgb = arr[..., :3][mask]
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return float((0.2126 * lin[:, 0] + 0.7152 * lin[:, 1] + 0.0722 * lin[:, 2]).mean())


def expose(sc, card_at_m, tmp_path, azimuth_deg=0.0, tilt_deg=45.0, distance_m=1.5, target=0.18, albedo=0.18):
    """Set ``scene.view_settings.exposure`` once so a grey card (``albedo`` 0.18) reads ``target``
    (linear). The card stands at ``card_at_m`` (metres) tilted ``tilt_deg`` up from vertical toward
    ``azimuth_deg``; a throw-away probe camera ``distance_m`` away looks straight at it. Returns
    {"ev", "cardLinearAtEv0", "target", ...}."""
    az, tl = math.radians(azimuth_deg), math.radians(tilt_deg)
    n = Vector((math.cos(az) * math.cos(tl), math.sin(az) * math.cos(tl), math.sin(tl)))
    pos = Vector(card_at_m)
    card = add_card(card_at_m, tuple(pos + n), albedo=albedo)
    cam_m = pos + n * distance_m
    cam = render.add_camera("probe_cam", Vector([units.m(v) for v in cam_m]), Vector([units.m(v) for v in pos]), 40.0)
    bpy.context.view_layer.update()
    val = _probe(cam, card, tmp_path)
    bpy.data.objects.remove(card)
    bpy.data.objects.remove(cam)
    if val is None or val <= 1e-6:
        raise RuntimeError("grey card not visible or black from the probe camera")
    ev = math.log2(target / val)
    bpy.context.scene.view_settings.exposure = ev
    return {"ev": round(ev, 3), "cardLinearAtEv0": round(val, 6), "target": target, "cardAtM": list(card_at_m),
            "azimuthDeg": azimuth_deg, "tiltDeg": tilt_deg}


def record(path, sc, exposure, extra=None):
    """Write ``lighting.json``: sources, formulas, exposure."""
    groups = {}
    for t in sc.troffers:
        k = (t["room"], t["kelvin"], t["lumens"], tuple(round(v, 4) for v in t["size"]))
        groups.setdefault(k, 0)
        groups[k] += 1
    doc = {
        "schemaVersion": 1,
        "sources": [{"room": k[0], "kelvin": k[1], "lumens": k[2], "lensSizeM": list(k[3]), "count": n,
                     "state": "on", "areaLightWatts": round(photometry.lumens_to_watts(k[2]), 4),
                     "lensRadiance": round(lens_radiance(k[2], k[3]), 4)} for k, n in sorted(groups.items())],
        "conversion": {"formula": "watts = lumens / %s (realism_kit.photometry), area light of the lens size, aimed down, spread %s deg" % (photometry.LUMENS_PER_WATT, sc.info.get("lighting", {}).get("spreadDeg")),
                       "lensEmission": "strength = watts / (pi * lens area m2); lens visible to camera only",
                       "uplightShare": sc.info.get("lighting", {}).get("uplightShare"),
                       "unitScale": "light power divided by metresPerUnit squared (render.add_area_light)"},
        "world": sc.info.get("lighting", {}).get("world"), "haze": sc.info.get("lighting", {}).get("haze"),
        "exposure": exposure, "fill": "none",
    }
    if extra:
        doc.update(extra)
    with open(path, "w") as fh:
        json.dump(doc, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return doc
