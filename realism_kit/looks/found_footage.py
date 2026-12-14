"""found_footage: a degraded-camera look (barrel distortion, chromatic aberration, grain,
lowered saturation). Optional; extracted from a game project's render module."""

import bpy
import numpy as np

from . import register


def found_footage(scene, grain=0.05, saturation=0.8, distortion=0.04, dispersion=0.02):
    """Optional compositor grade: barrel distortion, chromatic aberration (the lens-distortion
    node's dispersion), film grain (a seeded noise image mixed in), lowered saturation.
    Off by default; call it before render_shot. Blender 5 compositor: node group + Group Output."""
    ng = bpy.data.node_groups.new("FoundFootage", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = ng
    nodes, links = ng.nodes, ng.links
    rl = nodes.new("CompositorNodeRLayers")
    lens = nodes.new("CompositorNodeLensdist")
    lens.inputs["Distortion"].default_value = distortion
    lens.inputs["Dispersion"].default_value = dispersion
    hs = nodes.new("CompositorNodeHueSat")
    hs.inputs["Saturation"].default_value = saturation
    w, h = scene.render.resolution_x, scene.render.resolution_y
    rng = np.random.RandomState(7)
    noise = np.ones((h, w, 4), dtype=np.float32)
    noise[:, :, :3] = rng.normal(0.5, 0.25, (h, w, 1)).clip(0, 1)
    img = bpy.data.images.new("grain", w, h)
    img.pixels.foreach_set(noise.ravel())
    imn = nodes.new("CompositorNodeImage")
    imn.image = img
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "LINEAR_LIGHT"
    mix.inputs[0].default_value = grain
    cols = [s for s in mix.inputs if s.type == "RGBA"]
    out = nodes.new("NodeGroupOutput")
    links.new(rl.outputs["Image"], lens.inputs["Image"])
    links.new(lens.outputs["Image"], hs.inputs["Image"])
    links.new(hs.outputs["Image"], cols[0])
    links.new(imn.outputs["Image"], cols[1])
    links.new([s for s in mix.outputs if s.type == "RGBA"][0], out.inputs[0])
    return ng

register("found_footage", found_footage)
