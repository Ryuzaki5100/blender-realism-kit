"""space.run: the end-to-end pipeline behind ``rk space build|render``: plan -> scene -> lights ->
exposure (once) -> named shots -> PNGs and an index."""

import hashlib
import json
import math
import os

import bpy
import numpy as np

from .. import contract, kit_info, render, units
from . import build as B, lighting as L, plan as P, shots as S


def load_plan(path):
    plan = P.load(path)
    return plan, os.path.dirname(os.path.abspath(path))


def build_scene(plan_path, lighting_path=None, with_lights=True):
    plan, base = load_plan(plan_path)
    sc = B.build(plan, base)
    lcfg = plan.get("lighting")
    if lighting_path:
        with open(lighting_path) as fh:
            lcfg = json.load(fh).get("config", lcfg)
    rig = L.rig(sc, lcfg) if with_lights else None
    return plan, sc, rig


def _stats(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    a = a.reshape(h, w, 4)[..., :3]
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    return {"meanLuma": round(float(lum.mean()), 4), "clipped": round(float((a.max(axis=-1) >= 0.99).mean()), 4),
            "dark": round(float((lum < 0.02).mean()), 4)}


def render_shots(plan_path, shots_path, out_dir, only=None, samples=128, width=1600, device="auto", seed=7,
                 view_transform=("AgX", "Standard"), lighting_path=None, exposure_ev=None, save_blend=None):
    contract.require_background("space.render_shots")
    out_dir = os.path.abspath(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    plan, sc, rig = build_scene(plan_path, lighting_path)
    with open(shots_path) as fh:
        shots_doc = json.load(fh)
    aspect = shots_doc.get("aspect", 1.6)
    height = int(round(width / aspect))
    settings = render.setup_cycles(samples=samples, resolution=(width, height), denoise=True, device=device, seed=seed,
                                   view_transform=view_transform)
    scene = bpy.context.scene
    scene.cycles.max_bounces = shots_doc.get("maxBounces", 10)
    scene.cycles.diffuse_bounces = shots_doc.get("diffuseBounces", 6)
    scene.cycles.transmission_bounces = 6
    scene.cycles.glossy_bounces = 4
    scene.cycles.sample_clamp_indirect = 10.0
    scene.cycles.sample_clamp_direct = 0.0
    infos = S.plan_all(plan, {"shots": [s for s in shots_doc["shots"]]})
    for s, i in zip(shots_doc["shots"], infos):
        i["aspect"] = aspect
    cams = {i["id"]: S.add_camera(i) for i in infos}
    expo = plan.get("exposure") or shots_doc.get("exposure") or {}
    if exposure_ev is not None:
        scene.view_settings.exposure = exposure_ev
        ev_rec = {"ev": exposure_ev, "method": "given"}
    else:
        ev_rec = L.expose(sc, expo["cardAt"], os.path.join(out_dir, "_probe.png"), azimuth_deg=expo.get("azimuthDeg", 0.0),
                          tilt_deg=expo.get("tiltDeg", 45.0), distance_m=expo.get("distanceM", 1.5), target=expo.get("target", 0.18))
        ev_rec["method"] = "grey card, 18 percent, probed in Standard"
        if expo.get("biasStops"):  # a stated, recorded offset (e.g. to put the median wall at a display value)
            ev_rec["probedEv"] = ev_rec["ev"]
            ev_rec["biasStops"] = expo["biasStops"]
            ev_rec["ev"] = round(ev_rec["ev"] + expo["biasStops"], 3)
            ev_rec["method"] += " + biasStops"
    scene.view_settings.exposure = ev_rec["ev"]
    index = {"element": plan["name"], "kit": kit_info(), "render": settings, "exposure": ev_rec, "images": []}
    for i in infos:
        if only and i["id"] not in only:
            continue
        fn = os.path.join(out_dir, i["id"] + ".png")
        render.render_still(cams[i["id"]], fn)
        st = _stats(fn)
        index["images"].append({"id": i["id"], "kind": i["kind"], "file": os.path.relpath(fn, out_dir), "camera": {k: i[k] for k in ("location", "yawDeg", "shiftX", "shiftY", "fovDeg", "aim")},
                                "focusDistanceM": i["focusDistanceM"],
                                "metresPerPixelAtFocus": round(2.0 * i["focusDistanceM"] * math.tan(math.radians(i["fovDeg"]) / 2.0) / width, 6),
                                "seed": seed, "resolution": [width, height], "samples": samples, "stats": st,
                                "sha256": hashlib.sha256(open(fn, "rb").read()).hexdigest()})
    probe_png = os.path.join(out_dir, "_probe.png")
    if os.path.exists(probe_png):
        os.remove(probe_png)
    L.record(os.path.join(out_dir, "lighting.json"), sc, ev_rec)
    idx_path = os.path.join(out_dir, "render-index.json")
    with open(idx_path, "w") as fh:
        json.dump(index, fh, indent=2)
        fh.write("\n")
    if save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save_blend))
    return index, sc, idx_path
