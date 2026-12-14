"""bake: bake materials and objects to PBR PNG maps with Cycles (headless only).

    paths = bake.bake(mat, out_dir, "carpet", size=1024)               # a tileable material
    paths = bake.bake_object(obj, out_dir, "crate", size=1024)         # an object, one UV atlas
    err = bake.seam_error(paths["color"])                              # tileability check

Maps (``maps=``): ``color`` (sRGB), ``normal``, ``rough``, ``metal`` (non-colour) plus the optional
``ao`` (Cycles AO bake) and ``emission`` (the Principled Emission Color input). Normal maps are
tangent space, OpenGL (+X right, +Y up, normal_g = POS_Y); Blender's Normal Map node reads the
same convention. A game engine that wants DirectX normals needs a green-channel flip downstream.

Colour, roughness, metallic and emission use the emission-swap technique: the Principled input (or
its default value) is routed through an Emission shader into the output and the EMIT pass is baked,
so no lighting is involved. The normal map is the NORMAL pass of the full material (bump included).

Output naming is configurable: ``naming={"template": "{stem}_{suffix}.png", "suffixes": {...}}``
(both optional; the default is ``<stem>_color.png``, ``_normal``, ``_rough``, ``_metal``, ``_ao``,
``_emissive``). An engine profile (``export.load_engine``) carries a ``textures.naming`` block of
the same shape.

Material bake plane: ``material["tile_size_units"]`` square with 0..1 UVs (set by
``materials.build``; 1 unit when absent), so the bump Distance gives the physical slope for one tile.
"""

import math
import os

import bmesh
import bpy
import numpy as np

from . import contract, units

MAPS = ("color", "normal", "rough", "metal", "ao", "emission")
DEFAULT_MAPS = ("color", "normal", "rough", "metal")
_PRINCIPLED_INPUT = {
    "color": "Base Color",
    "rough": "Roughness",
    "metal": "Metallic",
    "emission": "Emission Color",
}
DEFAULT_NAMING = {
    "template": "{stem}_{suffix}.png",
    "suffixes": {
        "color": "color",
        "normal": "normal",
        "rough": "rough",
        "metal": "metal",
        "ao": "ao",
        "emission": "emissive",
    },
}


def map_filename(stem, name, naming=None):
    """File name of map ``name`` for ``stem`` under a naming dict (see the module docstring)."""
    naming = naming or {}
    template = naming.get("template", DEFAULT_NAMING["template"])
    suffixes = dict(DEFAULT_NAMING["suffixes"], **naming.get("suffixes", {}))
    return template.format(stem=stem, suffix=suffixes[name], map=name)


def map_paths(out_dir, stem, maps=DEFAULT_MAPS, naming=None):
    return {n: os.path.join(out_dir, map_filename(stem, n, naming)) for n in maps}


def _check_maps(maps):
    for name in maps:
        if name not in MAPS:
            raise ValueError("unknown map %r; known: %s" % (name, ", ".join(MAPS)))


def _enum_assign(obj, prop, candidates):
    """Assign the first candidate the property accepts (members are read from the error text)."""
    for cand in candidates:
        try:
            setattr(obj, prop, cand)
            return cand
        except TypeError:
            continue
    raise RuntimeError("none of %r accepted by %s" % (candidates, prop))


def _plane(size):
    mesh = bpy.data.meshes.new("bake_plane")
    bm = bmesh.new()
    h = size / 2.0
    verts = [bm.verts.new(c) for c in ((-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0))]
    face = bm.faces.new(verts)
    layer = bm.loops.layers.uv.new("UVMap")
    for loop, uv in zip(face.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[layer].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("bake_plane", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _find(nt, node_type):
    return next(n for n in nt.nodes if n.type == node_type)


def _setup_cycles(samples, margin):
    scene = bpy.context.scene
    scene.render.engine = _enum_assign(scene.render, "engine", ["CYCLES"])
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.render.bake.margin = margin
    return scene


def _emit_swap(nt, input_name):
    """Route Principled input ``input_name`` through an Emission shader to the output.
    Returns an undo callable."""
    bsdf, out = _find(nt, "BSDF_PRINCIPLED"), _find(nt, "OUTPUT_MATERIAL")
    emit = nt.nodes.new("ShaderNodeEmission")
    sock = bsdf.inputs[input_name]
    if sock.is_linked:
        nt.links.new(sock.links[0].from_socket, emit.inputs["Color"])
    else:
        val = sock.default_value
        val = tuple(val)[:3] if hasattr(val, "__len__") else (val, val, val)
        emit.inputs["Color"].default_value = (*val, 1.0)
    old = out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].is_linked else None
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])

    def undo():
        if old is not None:
            nt.links.new(old, out.inputs["Surface"])
        nt.nodes.remove(emit)

    return undo


def _set_bake_type(scene, name):
    if name == "normal":
        scene.cycles.bake_type = _enum_assign(scene.cycles, "bake_type", ["NORMAL"])
        scene.render.bake.normal_space = _enum_assign(scene.render.bake, "normal_space", ["TANGENT"])
        scene.render.bake.normal_r = "POS_X"
        scene.render.bake.normal_g = "POS_Y"  # OpenGL
        scene.render.bake.normal_b = "POS_Z"
    elif name == "ao":
        scene.cycles.bake_type = _enum_assign(scene.cycles, "bake_type", ["AO"])
    else:
        scene.cycles.bake_type = _enum_assign(scene.cycles, "bake_type", ["EMIT"])
    return scene.cycles.bake_type


def _new_image(stem, name, size):
    img = bpy.data.images.new("%s_%s" % (stem, name), size, size, alpha=False)
    srgb = name in ("color", "emission")
    _enum_assign(img.colorspace_settings, "name", ["sRGB"] if srgb else ["Non-Color", "Raw"])
    return img


def _save(img, path):
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def _select(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def bake(material, out_dir, stem, size=1024, maps=DEFAULT_MAPS, samples=32, naming=None):
    """Bake ``material`` to PNGs on a tile-sized plane; returns ``{map name: path}``.
    Headless only (raises otherwise)."""
    contract.require_background("bake.bake")
    _check_maps(maps)
    os.makedirs(out_dir, exist_ok=True)
    scene = _setup_cycles(samples, margin=0)
    nt = material.node_tree
    tile = float(material.get("tile_size_units", units.m(1.0)))
    plane = _plane(tile)
    plane.data.materials.append(material)
    _select(plane)

    img_node = nt.nodes.new("ShaderNodeTexImage")
    paths = {}
    try:
        for name in maps:
            img = _new_image(stem, name, size)
            img_node.image = img
            undo = None
            btype = _set_bake_type(scene, name)
            if name in _PRINCIPLED_INPUT:
                undo = _emit_swap(nt, _PRINCIPLED_INPUT[name])
            nt.nodes.active = img_node  # the emission node just added must not steal "active"
            for n in nt.nodes:
                n.select = n == img_node
            try:
                bpy.ops.object.bake(type=btype)
            finally:
                if undo:
                    undo()
            path = os.path.join(out_dir, map_filename(stem, name, naming))
            _save(img, path)
            paths[name] = path
    finally:
        nt.nodes.remove(img_node)
        bpy.data.objects.remove(plane)
    return paths


# ---- objects ----------------------------------------------------------------------------------
def unwrap(obj, margin=0.004):
    """One unique non-overlapping atlas in UV layer "UVMap": smart project, equalise island scale,
    pack. Deterministic for a given mesh within a run (not between runs: see save_uv)."""
    _select(obj)
    me = obj.data
    if "UVMap" not in me.uv_layers:
        me.uv_layers.new(name="UVMap")
    me.uv_layers.active = me.uv_layers["UVMap"]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=margin, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=margin, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    return obj


def bake_object(
    obj,
    out_dir,
    stem,
    size=1024,
    maps=DEFAULT_MAPS,
    samples=24,
    naming=None,
    do_unwrap=True,
    margin=10,
):
    """Bake every material slot of ``obj`` onto one atlas; returns ``{map name: path}``.

    ``do_unwrap`` first runs :func:`unwrap` (set False when the object already has a packed
    "UVMap"). Headless only. Use :func:`apply_maps` to leave the object with one slot that reads
    the files."""
    contract.require_background("bake.bake_object")
    _check_maps(maps)
    os.makedirs(out_dir, exist_ok=True)
    if do_unwrap:
        unwrap(obj)
    scene = _setup_cycles(samples, margin=margin)
    scene.render.bake.use_clear = True
    mats = [s.material for s in obj.material_slots if s.material is not None]
    if not mats:
        raise ValueError("object %r has no materials to bake" % obj.name)
    _select(obj)
    paths = {}
    for name in maps:
        img = _new_image(stem, name, size)
        nodes = []
        for m in mats:
            node = m.node_tree.nodes.new("ShaderNodeTexImage")
            node.image = img
            nodes.append(node)
        btype = _set_bake_type(scene, name)
        undo = []
        if name in _PRINCIPLED_INPUT:
            undo = [_emit_swap(m.node_tree, _PRINCIPLED_INPUT[name]) for m in mats]
        for m, node in zip(mats, nodes):
            m.node_tree.nodes.active = node
            for n in m.node_tree.nodes:
                n.select = n == node
        try:
            bpy.ops.object.bake(type=btype)
        finally:
            for u in undo:
                u()
            for m, node in zip(mats, nodes):
                m.node_tree.nodes.remove(node)
        path = os.path.join(out_dir, map_filename(stem, name, naming))
        _save(img, path)
        paths[name] = path
    return paths


def apply_maps(obj, material_name, paths):
    """Collapse ``obj`` to one slot named ``material_name`` that reads the PNGs in ``paths``
    (``color`` required; ``rough``, ``normal``, ``metal``, ``ao`` (multiplied into colour),
    ``emission`` optional)."""
    old = [s.material for s in obj.material_slots]
    obj.data.materials.clear()
    for m in old:
        if m is not None and m.users == 0:
            bpy.data.materials.remove(m)
    stale = bpy.data.materials.get(material_name)
    if stale is not None:
        bpy.data.materials.remove(stale)
    mat = bpy.data.materials.new(material_name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    def image(kind, srgb):
        img = bpy.data.images.load(paths[kind], check_existing=False)
        img.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = img
        node.interpolation = "Linear"
        return node

    color = image("color", True).outputs["Color"]
    if "ao" in paths:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        cols = [s for s in mix.inputs if s.type == "RGBA"]
        nt.links.new(color, cols[0])
        nt.links.new(image("ao", False).outputs["Color"], cols[1])
        color = [s for s in mix.outputs if s.type == "RGBA"][0]
    nt.links.new(color, bsdf.inputs["Base Color"])
    if "rough" in paths:
        nt.links.new(image("rough", False).outputs["Color"], bsdf.inputs["Roughness"])
    if "normal" in paths:
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(image("normal", False).outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    if "metal" in paths:
        nt.links.new(image("metal", False).outputs["Color"], bsdf.inputs["Metallic"])
    if "emission" in paths:
        nt.links.new(image("emission", True).outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.0
    obj.data.materials.append(mat)
    obj.data.polygons.foreach_set("material_index", [0] * len(obj.data.polygons))
    obj.data.update()
    return mat


def _loop_keys(me):
    """One geometric key per face corner: (vertex position, face centre), rounded. Loop order is
    not repeatable between runs (bmesh ops), geometry is, so an atlas is matched by position."""
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    keys = []
    for poly in me.polygons:
        c = np.round(np.array(poly.center), 3)
        for li in poly.loop_indices:
            v = np.round(co[me.loops[li].vertex_index], 3)
            keys.append((*v, *c))
    return np.array(keys, dtype=np.float32)


def save_uv(obj, path):
    """Store the atlas next to the maps (smart project is not repeatable run to run)."""
    me = obj.data
    uv = me.uv_layers["UVMap"].data
    arr = np.empty(len(uv) * 2, dtype=np.float32)
    uv.foreach_get("uv", arr)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    np.savez(path, keys=_loop_keys(me), uv=arr.reshape(-1, 2))


def load_uv(obj, path):
    """Restore an atlas stored by :func:`save_uv` onto the same geometry (matched by position)."""
    me = obj.data
    data = np.load(path)
    table = {tuple(k): u for k, u in zip(map(tuple, data["keys"].tolist()), data["uv"])}
    keys = _loop_keys(me)
    uv = me.uv_layers["UVMap"].data
    out = np.empty((len(keys), 2), dtype=np.float32)
    stored = data["keys"]
    for i, k in enumerate(map(tuple, keys.tolist())):
        if k in table:
            out[i] = table[k]
            continue
        # a coordinate on a rounding tie can land either side between two runs: take the nearest
        # stored corner when it is within a hair
        d = np.abs(stored - keys[i]).max(axis=1)
        j = int(d.argmin())
        if d[j] > 0.0015:
            raise ValueError("stored atlas does not match the mesh: bake again")
        out[i] = data["uv"][j]
    uv.foreach_set("uv", out.ravel())
    me.update()


# ---- checks -----------------------------------------------------------------------------------
def _load(path):
    img = bpy.data.images.load(path, check_existing=False)
    try:
        img.colorspace_settings.name = "Non-Color"
    except TypeError:
        pass
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    return arr.reshape(h, w, 4)[:, :, :3]


def seam_error(path):
    """Mean absolute difference (0..1) between the first and last pixel rows and columns.
    A tileable texture's wrap-around neighbours should differ no more than any two neighbours."""
    a = _load(path)
    rows = np.abs(a[0] - a[-1]).mean()
    cols = np.abs(a[:, 0] - a[:, -1]).mean()
    return float((rows + cols) / 2.0)


def tile_preview(path, out_path, n=2):
    """Write an n x n tiled copy of a PNG (to eyeball seams). Headless only."""
    contract.require_background("bake.tile_preview")
    a = np.tile(_load(path), (n, n, 1))
    h, w, _ = a.shape
    img = bpy.data.images.new("tile_preview", w, h, alpha=False)
    img.colorspace_settings.name = "Non-Color"  # raw copy: _load read raw bytes
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = a
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = out_path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return out_path
