"""space.finishes: plan finishes -> Blender materials, with world-scaled tiles and macro variation.

A finish is a dict in ``plan["finishes"]``:

    {"kind": "maps", "dir": "path/to/map/folder", "tileM": 1.06, "macro": {...}}
        a baked map folder (colour, rough, normal; see ``microsurface.material_from_maps``)
    {"kind": "registry", "builder": "concrete", "params": {}, "palette": ["#..", "#.."], "tileM": 2.0}
        a procedural builder of ``realism_kit.materials``
    {"kind": "plain", "albedo": "#c8c4b8" | [r, g, b], "roughness": 0.5, "metallic": 0.0, "tileM": 1.0}
    {"kind": "glass", "tint": [r, g, b], "roughness": 0.02, "ior": 1.5, "dirt": 0.35, "thin": false}
        thin: true builds a sheet of glass as Fresnel(IOR) mixing a clear transparent shader with a glossy
        one: no refraction, so a thin or doubled-faced mesh (an imported balustrade) stays clear
    {"kind": "emissive", "kelvin": 4000, "strength": 2.0}   (strength: Blender emission value)

Every kind accepts ``macro`` so a big surface does not show its tile:

    {"dir": "map folder of rk macro build", "stem": ..., "sizeM": 14.64, "strength": 1.0}
        multiplies the base colour by ``2 * overlay`` (overlay mean 0.5) projected from world
        position (box mapping) at ``sizeM`` metres per tile;
    {"noise": {"scaleM": 3.0, "amount": 0.10, "detailM": 0.4}}
        procedural tonal blotch from world position, no map needed.

Every kind also accepts ``"normalStrength": 2.0`` (the Normal Map node strength of a maps finish), ``"contrast": {"k": 1.6, "pivot": [r, g, b]}`` (raises a printed pattern's contrast about
its mean, before macro and grade), ``"specular": 0..1`` (Principled specular level; dead matt pile is about 0.1, the
Blender default 0.5), and ``"grade": [r, g, b]``, a per-channel linear gain on the base colour (after the
macro), used to move a surface to a hue measured on references; the gains are recorded in the spec.

Paths in ``dir`` are relative to the plan file. UVs are made by the builder from world position
(``tile_size_units`` custom property), so one tile is ``tileM`` metres wherever it lands.
"""

import os

import bpy

from .. import geometry, materials, microsurface, render, units


def _principled(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def _socket(node, *names):
    for n in names:
        if n in node.inputs:
            return node.inputs[n]
    raise KeyError(names)


def _world_position(nt):
    node = nt.nodes.new("ShaderNodeNewGeometry")
    return node.outputs["Position"]


def add_macro(mat, macro, base_dir="."):
    """Multiply Base Color by a world-space macro field (map or procedural noise)."""
    nt = mat.node_tree
    bsdf = _principled(mat)
    link = bsdf.inputs["Base Color"].links[0] if bsdf.inputs["Base Color"].links else None
    base_sock = link.from_socket if link else None
    base_val = tuple(bsdf.inputs["Base Color"].default_value)
    if link:
        nt.links.remove(link)
    pos = _world_position(nt)
    if "dir" in macro:
        d = macro["dir"] if os.path.isabs(macro["dir"]) else os.path.join(base_dir, macro["dir"])
        man = microsurface.load_manifest(d)
        stem = macro.get("stem") or man.get("stem")
        path = os.path.join(d, "%s_overlay.png" % stem)
        img = bpy.data.images.load(path, check_existing=False)
        img.colorspace_settings.name = "Non-Color"
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.projection = "BOX"
        tex.projection_blend = 0.15
        tex.interpolation = "Cubic"
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.0 / units.m(macro["sizeM"]),) * 3
        mp.inputs["Location"].default_value = tuple(macro.get("offsetM", (0.0, 0.0, 0.0)))
        nt.links.new(pos, mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        scale = nt.nodes.new("ShaderNodeMath")
        scale.operation = "MULTIPLY"
        scale.inputs[1].default_value = 2.0
        nt.links.new(tex.outputs["Color"], scale.inputs[0])
        # strength blends the multiplier toward 1
        mixs = nt.nodes.new("ShaderNodeMath")
        mixs.operation = "MULTIPLY_ADD"
        mixs.inputs[1].default_value = float(macro.get("strength", 1.0))
        mixs.inputs[2].default_value = 1.0 - float(macro.get("strength", 1.0))
        nt.links.new(scale.outputs["Value"], mixs.inputs[0])
        field = mixs.outputs["Value"]
        mat["macro"] = os.path.basename(path)
    else:
        n = macro["noise"]
        big = nt.nodes.new("ShaderNodeTexNoise")
        big.inputs["Scale"].default_value = 1.0 / units.m(n.get("scaleM", 3.0))
        big.inputs["Detail"].default_value = 4.0
        big.inputs["Roughness"].default_value = 0.6
        nt.links.new(pos, big.inputs["Vector"])
        small = nt.nodes.new("ShaderNodeTexNoise")
        small.inputs["Scale"].default_value = 1.0 / units.m(n.get("detailM", 0.4))
        small.inputs["Detail"].default_value = 3.0
        nt.links.new(pos, small.inputs["Vector"])
        a = nt.nodes.new("ShaderNodeMath")
        a.operation = "ADD"
        nt.links.new(big.outputs["Fac"], a.inputs[0])
        nt.links.new(small.outputs["Fac"], a.inputs[1])
        # (big + small) / 2 in 0..1 around 0.5 -> 1 + amount * 2 * (x - 0.5)
        c = nt.nodes.new("ShaderNodeMath")
        c.operation = "MULTIPLY_ADD"
        c.inputs[1].default_value = float(n.get("amount", 0.1))
        c.inputs[2].default_value = 1.0 - float(n.get("amount", 0.1))
        nt.links.new(a.outputs["Value"], c.inputs[0])
        field = c.outputs["Value"]
        mat["macro"] = "noise"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    if base_sock is not None:
        nt.links.new(base_sock, mix.inputs[6])
    else:
        mix.inputs[6].default_value = base_val
    fcol = nt.nodes.new("ShaderNodeCombineColor")
    for ch in ("Red", "Green", "Blue"):
        nt.links.new(field, fcol.inputs[ch])
    nt.links.new(fcol.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    return mat


def _plain(name, f):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    b = _principled(mat)
    b.inputs["Base Color"].default_value = (*geometry.parse_color(f.get("albedo", [0.5, 0.5, 0.5])), 1.0)
    b.inputs["Roughness"].default_value = float(f.get("roughness", 0.6))
    b.inputs["Metallic"].default_value = float(f.get("metallic", 0.0))
    if f.get("rough_noise"):  # roughness varies in blotches so a surface is not one sheen
        nt = mat.node_tree
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 1.0 / units.m(f.get("rough_noise_scaleM", 0.8))
        nz.inputs["Detail"].default_value = 6.0
        nt.links.new(_world_position(nt), nz.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        amount = float(f["rough_noise"])
        mr.inputs["To Min"].default_value = max(0.02, f.get("roughness", 0.6) - amount)
        mr.inputs["To Max"].default_value = min(1.0, f.get("roughness", 0.6) + amount)
        nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    return mat


def _glass(name, f):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    if f.get("thin"):
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        fr = nt.nodes.new("ShaderNodeFresnel")
        fr.inputs["IOR"].default_value = float(f.get("ior", 1.52))
        clear = nt.nodes.new("ShaderNodeBsdfTransparent")
        clear.inputs["Color"].default_value = (*f.get("tint", [0.86, 0.95, 0.92]), 1.0)
        gl = nt.nodes.new("ShaderNodeBsdfGlossy")
        gl.inputs["Roughness"].default_value = float(f.get("roughness", 0.03))
        gl.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(fr.outputs["Fac"], mx.inputs["Fac"])
        nt.links.new(clear.outputs["BSDF"], mx.inputs[1])
        nt.links.new(gl.outputs["BSDF"], mx.inputs[2])
        nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
        return mat
    b = _principled(mat)
    tint = f.get("tint", [0.86, 0.95, 0.92])
    b.inputs["Base Color"].default_value = (*tint, 1.0)
    _socket(b, "Transmission Weight", "Transmission").default_value = 1.0
    b.inputs["Roughness"].default_value = float(f.get("roughness", 0.02))
    b.inputs["IOR"].default_value = float(f.get("ior", 1.5))
    dirt = float(f.get("dirt", 0.0))
    if dirt > 0:  # finger smears and dust: roughness lifted in blotches and streaks, never clear-black
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 1.0 / units.m(0.45)
        nz.inputs["Detail"].default_value = 8.0
        nz.inputs["Distortion"].default_value = 0.4
        nt.links.new(_world_position(nt), nz.inputs["Vector"])
        mp = nt.nodes.new("ShaderNodeMapRange")
        mp.inputs["From Min"].default_value = 0.42
        mp.inputs["From Max"].default_value = 0.68
        mp.inputs["To Min"].default_value = float(f.get("roughness", 0.02))
        mp.inputs["To Max"].default_value = float(f.get("roughness", 0.02)) + 0.35 * dirt
        nt.links.new(nz.outputs["Fac"], mp.inputs["Value"])
        nt.links.new(mp.outputs["Result"], b.inputs["Roughness"])
    return mat


def _emissive(name, f):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*render.kelvin_to_rgb(f.get("kelvin", 4000)), 1.0)
    em.inputs["Strength"].default_value = float(f.get("strength", 1.0))
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def add_grade(mat, gain):
    """Multiply Base Color by a per-channel linear gain (a measured grade toward a reference hue)."""
    nt = mat.node_tree
    bsdf = _principled(mat)
    link = bsdf.inputs["Base Color"].links[0] if bsdf.inputs["Base Color"].links else None
    base_sock = link.from_socket if link else None
    base_val = tuple(bsdf.inputs["Base Color"].default_value)
    if link:
        nt.links.remove(link)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    if base_sock is not None:
        nt.links.new(base_sock, mix.inputs[6])
    else:
        mix.inputs[6].default_value = base_val
    mix.inputs[7].default_value = (float(gain[0]), float(gain[1]), float(gain[2]), 1.0)
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    mat["grade"] = [float(g) for g in gain]
    return mat


def add_contrast(mat, k, pivot):
    """Base Color = pivot + k * (base - pivot) per channel (k > 1 raises the print contrast about its mean)."""
    nt = mat.node_tree
    bsdf = _principled(mat)
    link = bsdf.inputs["Base Color"].links[0] if bsdf.inputs["Base Color"].links else None
    base_sock = link.from_socket if link else None
    base_val = tuple(bsdf.inputs["Base Color"].default_value)
    if link:
        nt.links.remove(link)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.clamp_factor = False
    mix.inputs[0].default_value = float(k)
    mix.inputs[6].default_value = (float(pivot[0]), float(pivot[1]), float(pivot[2]), 1.0)
    if base_sock is not None:
        nt.links.new(base_sock, mix.inputs[7])
    else:
        mix.inputs[7].default_value = base_val
    clampn = nt.nodes.new("ShaderNodeMix")  # clamp at 0 so a strong print never goes negative
    clampn.data_type = "RGBA"
    clampn.blend_type = "LIGHTEN"
    clampn.inputs[0].default_value = 1.0
    nt.links.new(mix.outputs[2], clampn.inputs[6])
    clampn.inputs[7].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(clampn.outputs[2], bsdf.inputs["Base Color"])
    mat["contrast"] = float(k)
    return mat


def make(fid, f, base_dir="."):
    """Material for finish ``fid`` (a dict of one of the kinds above). Carries ``tile_size_units``."""
    kind = f["kind"]
    tile = float(f.get("tileM", 1.0))
    if kind == "maps":
        d = f["dir"] if os.path.isabs(f["dir"]) else os.path.join(base_dir, f["dir"])
        mat = microsurface.material_from_maps(d, name=fid, tile_size_m=f.get("tileM"), stem=f.get("stem"),
                                              sheen=f.get("sheen", 0.0))
        tile = mat["tile_size_m"]
    elif kind == "registry":
        mat = materials.build(f["builder"], fid, f.get("params"), palette=f.get("palette"), wear=f.get("wear"),
                              tile_size_m=tile)
    elif kind == "plain":
        mat = _plain(fid, f)
    elif kind == "glass":
        mat = _glass(fid, f)
    elif kind == "emissive":
        mat = _emissive(fid, f)
    else:
        raise ValueError("finish %s: unknown kind %r" % (fid, kind))
    mat["tile_size_m"] = tile
    mat["tile_size_units"] = units.m(tile)
    mat["finish_id"] = fid
    mat["finish_kind"] = kind
    if f.get("contrast"):
        add_contrast(mat, f["contrast"]["k"], f["contrast"]["pivot"])
    if f.get("macro"):
        add_macro(mat, f["macro"], base_dir)
    if f.get("grade"):
        add_grade(mat, f["grade"])
    if "normalStrength" in f:
        for n in mat.node_tree.nodes:
            if n.type == "NORMAL_MAP":
                n.inputs["Strength"].default_value = float(f["normalStrength"])
        mat["normalStrength"] = float(f["normalStrength"])
    if "specular" in f:
        _principled(mat).inputs["Specular IOR Level"].default_value = float(f["specular"])
        mat["specular"] = float(f["specular"])
    return mat
