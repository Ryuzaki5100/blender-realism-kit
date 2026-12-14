"""render: Cycles setup, cameras, lights, exposure, haze and still rendering (Blender 5.x).

    render.setup_cycles(samples=64, resolution=(1920, 1080))
    cam = render.add_camera("cam", location, look_at, fov_deg=50)
    render.add_area_light("key", location, target, power_w=800, size_m=2.0, kelvin=6500)
    render.render_still(cam, "out.png")

Lengths taking an ``_m`` suffix are metres (converted through :mod:`realism_kit.units`); other
lengths (camera and light positions) are in project units. Enum values (render engine, view
transform, compute device type) are never assumed: they are chosen by trying candidates, the
error message of bpy lists the valid members. Game-specific grading lives in ``realism_kit.looks``.
"""

import math
import os

import bpy
import numpy as np
from mathutils import Vector

from . import contract, units


def _pick(obj, prop, candidates):
    for cand in candidates:
        try:
            setattr(obj, prop, cand)
            return cand
        except TypeError:
            continue
    return None


def _blackbody(kelvin):
    t = max(1000.0, min(12000.0, float(kelvin))) / 100.0
    if t <= 66:
        r = 255.0
        g = 99.4708025861 * math.log(t) - 161.1195681661
    else:
        r = 329.698727446 * (t - 60) ** -0.1332047592
        g = 288.1221695283 * (t - 60) ** -0.0755148492
    if t >= 66:
        b = 255.0
    elif t <= 19:
        b = 0.0
    else:
        b = 138.5177312231 * math.log(t - 10) - 305.0447927307
    srgb = [max(0.0, min(255.0, c)) / 255.0 for c in (r, g, b)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]


def kelvin_to_rgb(kelvin):
    """Linear RGB light colour (max channel 1) for a colour temperature in kelvin (1000-12000),
    normalised so that 6500 K (daylight, D65) is exactly white (1, 1, 1): 3000 K is warm orange,
    9000 K blue-white. A Tanner Helland blackbody fit, good to a few percent."""
    ref = _blackbody(6500.0)
    lin = [c / r for c, r in zip(_blackbody(kelvin), ref)]
    top = max(lin)
    return tuple(c / top for c in lin)


def setup_cycles(
    samples=128,
    resolution=(1920, 1080),
    denoise=True,
    device="auto",
    view_transform=("AgX", "Filmic", "Standard"),
    seed=0,
):
    """Cycles with the first accepted view transform (AgX where available).

    ``device``: "cpu", or "auto"/"gpu" for Metal / OptiX / CUDA / HIP / oneAPI when the machine
    has one (else CPU). ``seed`` fixes the sampling pattern (renders repeat on one machine).
    Returns {"engine", "device", "view_transform", "samples", "resolution", "denoise", "seed"}."""
    scene = bpy.context.scene
    scene.render.engine = _pick(scene.render, "engine", ["CYCLES"])
    scene.cycles.samples = int(samples)
    scene.cycles.seed = int(seed)
    scene.cycles.use_animated_seed = False
    scene.cycles.use_denoising = bool(denoise)
    if denoise:  # accurate prefilter, albedo+normal guided
        _pick(scene.cycles, "denoising_prefilter", ["ACCURATE"])
        _pick(scene.cycles, "denoising_input_passes", ["RGB_ALBEDO_NORMAL"])
    scene.render.resolution_x, scene.render.resolution_y = (int(c) for c in resolution)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = (
        _pick(scene.view_settings, "view_transform", list(view_transform))
        or scene.view_settings.view_transform
    )
    _pick(scene.view_settings, "look", ["None"])
    used = "CPU"
    scene.cycles.device = "CPU"
    if str(device).lower() in ("auto", "gpu"):
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            kind = _pick(prefs, "compute_device_type", ["METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"])
            if kind:
                prefs.get_devices()
                gpus = [d for d in prefs.devices if d.type != "CPU"]
                for d in prefs.devices:
                    d.use = d.type != "CPU"
                if gpus:
                    scene.cycles.device = "GPU"
                    used = "GPU:" + kind
        except Exception:  # noqa: BLE001 - no usable GPU: stay on CPU
            scene.cycles.device = "CPU"
            used = "CPU"
    if used == "CPU":
        scene.cycles.device = "CPU"
    return {
        "engine": scene.render.engine,
        "device": used,
        "view_transform": scene.view_settings.view_transform,
        "samples": int(samples),
        "resolution": [int(c) for c in resolution],
        "denoise": bool(denoise),
        "seed": int(seed),
    }


def add_camera(name, location, look_at, fov_deg, near_m=0.02, far_m=900.0):
    """Camera at ``location`` (units) looking at ``look_at`` (units); horizontal FOV in degrees."""
    cam = bpy.data.cameras.new(name)
    cam.sensor_fit = "HORIZONTAL"
    cam.angle = math.radians(fov_deg)
    cam.clip_start, cam.clip_end = units.m(near_m), units.m(far_m)
    obj = bpy.data.objects.new(name, cam)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(location)
    direction = Vector(look_at) - Vector(location)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return obj


def add_area_light(name, location, target, power_w, size_m, kelvin=6500.0, size_y_m=None):
    """Rectangular area light at ``location`` aimed at ``target`` (both in units). ``power_w`` is
    Blender's area-light power in watts for a scene modelled in metres (1 unit = 1 m); it is
    multiplied by 1 / metresPerUnit squared so the lighting is the same at any project scale
    (irradiance falls with the square of the distance in Blender units). ``size_m`` is the edge
    in metres; colour from ``kelvin``."""
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE" if size_y_m else "SQUARE"
    data.energy = float(power_w) / units.metres_per_unit() ** 2
    data.size = units.m(size_m)
    if size_y_m:
        data.size_y = units.m(size_y_m)
    data.color = kelvin_to_rgb(kelvin)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(location)
    obj.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    return obj


def set_world_colour(color=(0.5, 0.5, 0.5), strength=0.3):
    """Flat world background (a uniform fill light)."""
    scene = bpy.context.scene
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (*color[:3], 1.0)
    bg.inputs["Strength"].default_value = float(strength)
    return world


def add_haze(density_per_m=0.01, color=(0.9, 0.88, 0.8), anisotropy=0.0, emission=0.0):
    """Volumetric haze on the world: Principled Volume, ``density_per_m`` per metre, scattering
    ``color`` (pass the average wall albedo so the far field takes its colour). For a fog
    start/end pair use :func:`haze_density_from_fog`."""
    world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Density"].default_value = float(density_per_m) * units.metres_per_unit()
    vol.inputs["Color"].default_value = (*color[:3], 1.0)
    vol.inputs["Anisotropy"].default_value = anisotropy
    if emission > 0:  # flat, shadowless lift: the medium glows in the scatter colour
        vol.inputs["Emission Strength"].default_value = float(emission)
        vol.inputs["Emission Color"].default_value = (*color[:3], 1.0)
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    bpy.context.scene.cycles.volume_bounces = 2
    return vol


def haze_density_from_fog(fog_start_m, fog_end_m, far_transmittance=0.25):
    """Uniform density (per metre) whose transmittance over (fog_end - fog_start) is
    ``far_transmittance``."""
    return -math.log(far_transmittance) / max(0.1, float(fog_end_m) - float(fog_start_m))


def set_exposure(ev):
    bpy.context.scene.view_settings.exposure = float(ev)


def _luma(arr):
    return 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]


def _render_array(path):
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path, check_existing=False)
    try:
        img.colorspace_settings.name = "Non-Color"
    except TypeError:
        pass
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    return arr.reshape(h, w, 4)


def auto_exposure(camera, masked_objects, tmp_path, target=(0.30, 0.45), clip_max=0.02,
                  probe_res=(320, 180), probe_samples=12, iters=5):
    """Pick scene.view_settings.exposure (EV) so the mean display luminance lands in `target`
    with < clip_max of the pixels outside `masked_objects` clipped. A low-res probe render is
    repeated and the EV adjusted; a holdout render of `masked_objects` (emitters, say) gives the
    mask. Returns a dict."""
    scene = bpy.context.scene
    saved = (scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples,
             scene.render.film_transparent, scene.render.filepath,
             scene.render.image_settings.color_mode, scene.camera)
    scene.render.resolution_x, scene.render.resolution_y = probe_res
    scene.cycles.samples = probe_samples
    scene.camera = camera
    scene.render.filepath = tmp_path
    scene.render.image_settings.color_mode = "RGBA"
    # everything but the masked objects is a holdout -> alpha 1 only on their pixels
    scene.render.film_transparent = True
    others = [o for o in bpy.data.objects if o.type == "MESH" and o not in masked_objects]
    for o in others:
        o.is_holdout = True
    mask = _render_array(tmp_path)[..., 3] > 0.5
    for o in others:
        o.is_holdout = False
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = "RGB"
    ev = scene.view_settings.exposure
    lum = clip = 0.0
    mid = 0.5 * (target[0] + target[1])
    for _ in range(iters):
        scene.view_settings.exposure = ev
        rgb = _render_array(tmp_path)
        luma = _luma(rgb[..., :3])
        keep = ~mask
        lum = float(luma.mean())
        clip = float((rgb[..., :3].max(axis=-1)[keep] >= 0.98).mean()) if keep.any() else 0.0
        if target[0] <= lum <= target[1] and clip < clip_max:
            break
        if clip >= clip_max:
            ev -= 0.35
        else:
            ev += math.log2(mid / max(lum, 1e-3)) * 0.8
        ev = max(-8.0, min(8.0, ev))
    (scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples,
     scene.render.film_transparent, scene.render.filepath,
     scene.render.image_settings.color_mode, scene.camera) = saved
    scene.view_settings.exposure = ev
    return {"ev": round(ev, 3), "probe_luminance": round(lum, 3), "probe_clip": round(clip, 4)}



def object_stats(camera, objects, image_path, mask_res=(960, 540)):
    """Where and how a prop renders: holdout-mask render at `mask_res` of `objects`, then the
    mean hue/saturation/luminance of those pixels in `image_path` (display values, resampled to
    mask_res by nearest neighbour), their bbox height as a fraction of the frame, and the mean
    luminance of the wall band just above the prop. Returns a dict."""
    import colorsys

    scene = bpy.context.scene
    saved = (scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples,
             scene.render.film_transparent, scene.render.filepath, scene.camera,
             scene.render.image_settings.color_mode, scene.cycles.use_denoising)
    scene.render.resolution_x, scene.render.resolution_y = mask_res
    scene.cycles.samples, scene.cycles.use_denoising = 2, False
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.camera = camera
    scene.render.filepath = image_path + ".mask.png"
    others = [o for o in bpy.data.objects if o.type == "MESH" and o not in objects]
    for o in others:
        o.is_holdout = True
    # the world haze volume would add alpha everywhere: unlink it for the mask render
    wnt = scene.world.node_tree if scene.world and scene.world.use_nodes else None
    vlinks = []
    if wnt is not None:
        wout = next(n for n in wnt.nodes if n.type == "OUTPUT_WORLD")
        vlinks = [(lk.from_socket, lk.to_socket) for lk in wout.inputs["Volume"].links]
        for lk in list(wout.inputs["Volume"].links):
            wnt.links.remove(lk)
    mask = _render_array(scene.render.filepath)[..., 3] > 0.5
    for a_sock, b_sock in vlinks:
        wnt.links.new(a_sock, b_sock)
    for o in others:
        o.is_holdout = False
    (scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples,
     scene.render.film_transparent, scene.render.filepath, scene.camera,
     scene.render.image_settings.color_mode, scene.cycles.use_denoising) = saved
    os.remove(image_path + ".mask.png")
    img = bpy.data.images.load(image_path, check_existing=False)
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    rgb = arr.reshape(h, w, 4)[::-1, :, :3]  # top row first
    mh, mw = mask.shape[:2]
    mk = mask[::-1]  # top row first
    ys, xs = np.nonzero(mk)
    if len(ys) == 0:
        return {"visible": False}
    sy, sx = h / mh, w / mw
    sel = rgb[(ys * sy).astype(int).clip(0, h - 1), (xs * sx).astype(int).clip(0, w - 1)]
    mean = sel.mean(axis=0)
    hh, ss, vv = colorsys.rgb_to_hsv(*[float(c) for c in mean])
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    top = max(0, int((y0 - 0.12 * mh) * sy))
    band = rgb[top:max(top + 1, int(y0 * sy) - 2), int(x0 * sx):int((x1 + 1) * sx)]
    wall_l = float(_luma(band).mean()) if band.size else float("nan")
    prop_l = float(_luma(sel).mean())
    return {"visible": True, "hue_deg": round(hh * 360, 1), "saturation": round(ss, 3),
            "luminance": round(prop_l, 3), "wall_luminance": round(wall_l, 3),
            "lum_ratio": round(prop_l / wall_l, 3) if wall_l else None,
            "frame_height_fraction": round(float((y1 - y0 + 1) / mh), 3),
            "centre_x": round(float((x0 + x1) / 2 / mw), 3)}




def render_still(camera, out_path):
    """Render through ``camera`` to a PNG. Headless only."""
    contract.require_background("render.render_still")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    scene = bpy.context.scene
    scene.camera = camera
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return out_path
