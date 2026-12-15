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


def box_stats(path, box):
    """Median display luminance and clipped share (any channel >= 0.99) of a box of fractions (x0, y0, x1, y1)."""
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    a = a.reshape(h, w, 4)[::-1, :, :3]  # top row first
    x0, y0, x1, y1 = box
    c = a[int(y0 * h) : max(int(y1 * h), int(y0 * h) + 1), int(x0 * w) : max(int(x1 * w), int(x0 * w) + 1)].reshape(-1, 3)
    lum = 0.2126 * c[:, 0] + 0.7152 * c[:, 1] + 0.0722 * c[:, 2]
    return {"median": round(float(np.median(lum)), 4), "clipped": round(float((c.max(axis=1) >= 0.99).mean()), 4),
            "medianRGB": [round(float(v), 4) for v in np.median(c, axis=0)]}


def _meter(scene, cam, box, target, ev0, out_dir, iters=4):
    """Set the exposure so the median display luminance of ``box`` (a frontal lit wall) is ``target``."""
    pct, spp = scene.render.resolution_percentage, scene.cycles.samples
    scene.render.resolution_percentage = 25
    scene.cycles.samples = 24
    ev, tmp, m = ev0, os.path.join(out_dir, "_meter.png"), None
    for _ in range(iters):
        scene.view_settings.exposure = ev
        render.render_still(cam, tmp)
        m = box_stats(tmp, box)["median"]
        if abs(m - target) < 0.004:
            break
        lin = lambda v: ((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92  # noqa: E731
        ev += math.log2(lin(target) / max(lin(m), 1e-5))
    scene.render.resolution_percentage, scene.cycles.samples = pct, spp
    if os.path.exists(tmp):
        os.remove(tmp)
    return round(ev, 3), m


def check_exposure(index_path, shots_path, max_clip=0.02):
    """Frontal-wall median and clipped share per shot from a render index; fails when a shot clips more than
    ``max_clip`` of its wall box or a box with a ``range`` has its median outside it. Boxes are in the shots file
    (``wallBox`` fractions, optional ``wallRange``)."""
    base = os.path.dirname(os.path.abspath(index_path))
    idx = json.load(open(index_path))
    boxes = {s["id"]: s for s in json.load(open(shots_path))["shots"]}
    rows, failed, skipped = [], [], []
    for im in idx["images"]:
        sh = boxes.get(im["id"], {})
        if "wallBox" not in sh:
            skipped.append(im["id"])
            continue
        st = box_stats(os.path.join(base, im["file"].split("/")[-1]), sh["wallBox"])
        row = {"id": im["id"], **st}
        bad = []
        if st["clipped"] > max_clip:
            bad.append("clipped %.1f%% > %.0f%%" % (100 * st["clipped"], 100 * max_clip))
        if "wallRange" in sh and not (sh["wallRange"][0] <= st["median"] <= sh["wallRange"][1]):
            bad.append("median %.3f outside %s" % (st["median"], sh["wallRange"]))
        row["fail"] = bad
        if bad:
            failed.append(im["id"])
        rows.append(row)
    return {"ok": not failed, "maxClip": max_clip, "rows": rows, "failed": failed, "unmetered": skipped}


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
    meter = expo.get("meter")
    if meter and exposure_ev is None:  # one exposure for every shot, metered on a frontal lit wall
        ev_m, got = _meter(scene, cams[meter["shot"]], meter["box"], meter["target"], ev_rec["ev"], out_dir)
        ev_rec.update({"probedEv": ev_rec.get("probedEv", ev_rec["ev"]), "ev": ev_m, "meter": meter, "meterMedian": got})
        ev_rec["method"] += " + metered on a frontal wall (shot %s) to median %.2f" % (meter["shot"], meter["target"])
        scene.view_settings.exposure = ev_m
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
