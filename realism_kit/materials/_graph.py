"""Node-graph helper shared by the periodic (UV-driven) surface builders."""

import math

import bpy

TAU = 2.0 * math.pi


class Graph:
    def __init__(self, nt):
        self.nt = nt
        self._tcache = {}

    def new(self, idname, **props):
        node = self.nt.nodes.new(idname)
        for key, val in props.items():
            setattr(node, key, val)
        return node

    def put(self, sock, val):
        if isinstance(val, bpy.types.NodeSocket):
            self.nt.links.new(val, sock)
        elif isinstance(val, (tuple, list)):
            sock.default_value = tuple(val) + (1.0,) * (len(sock.default_value) - len(val))
        else:
            sock.default_value = val

    def math(self, op, a, b=None, c=None, clamp=False):
        node = self.new("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.put(node.inputs[i], v)
        return node.outputs[0]

    def rng(self, val, fmin, fmax, tmin=0.0, tmax=1.0, smooth=True):
        """Map range with clamping; smoothstep by default. fmin > fmax inverts."""
        node = self.new(
            "ShaderNodeMapRange",
            data_type="FLOAT",
            interpolation_type="SMOOTHSTEP" if smooth else "LINEAR",
            clamp=True,
        )
        for i, v in enumerate((val, fmin, fmax, tmin, tmax)):
            self.put(node.inputs[i], v)
        return node.outputs[0]

    def mixf(self, fac, a, b):
        node = self.new("ShaderNodeMix", data_type="FLOAT")
        self.put(node.inputs[0], fac)
        self.put(node.inputs[2], a)
        self.put(node.inputs[3], b)
        return node.outputs[0]

    def mixc(self, fac, a, b, blend="MIX"):
        node = self.new("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        self.put(node.inputs[0], fac)
        cols = [s for s in node.inputs if s.type == "RGBA"]
        self.put(cols[0], a)
        self.put(cols[1], b)
        return [s for s in node.outputs if s.type == "RGBA"][0]

    def tint(self, color, fac, rgb):
        """Multiply `color` by the constant `rgb` with strength `fac` (0..1, socket or float)."""
        return self.mixc(fac, color, rgb, "MULTIPLY")

    def combine(self, x, y, z):
        node = self.new("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)):
            self.put(node.inputs[i], v)
        return node.outputs[0]

    def torus(self, u, v, fu, fv, seed):
        """4D torus embedding of the UV: (vector3, w). Closed in u and in v => periodic."""
        key = (fu, fv, seed)
        if key in self._tcache:
            return self._tcache[key]
        ru, rv = fu / TAU, fv / TAU
        au = self.math("MULTIPLY", u, TAU)
        av = self.math("MULTIPLY", v, TAU)
        x = self.math("MULTIPLY", self.math("COSINE", au), ru)
        y = self.math("MULTIPLY", self.math("SINE", au), ru)
        z = self.math("ADD", self.math("MULTIPLY", self.math("COSINE", av), rv), seed * 7.31)
        w = self.math("ADD", self.math("MULTIPLY", self.math("SINE", av), rv), seed * 13.17)
        vec = self.combine(x, y, z)
        self._tcache[key] = (vec, w)
        return vec, w

    def noise(self, u, v, fu, fv=None, seed=0, detail=2.0, rough=0.5):
        """Periodic fractal noise (about 0.5 +- 0.15). fu/fv = cells per UV unit."""
        vec, w = self.torus(u, v, fu, fu if fv is None else fv, seed)
        node = self.new("ShaderNodeTexNoise", noise_dimensions="4D", normalize=True)
        self.put(node.inputs["Vector"], vec)
        self.put(node.inputs["W"], w)
        node.inputs["Scale"].default_value = 1.0
        node.inputs["Detail"].default_value = detail
        node.inputs["Roughness"].default_value = rough
        return node.outputs["Fac"]

    def voronoi(self, u, v, f, seed=0):
        """Periodic 4D voronoi F1: (distance, per-cell random 0..1)."""
        vec, w = self.torus(u, v, f, f, seed)
        node = self.new("ShaderNodeTexVoronoi", voronoi_dimensions="4D", feature="F1")
        self.put(node.inputs["Vector"], vec)
        self.put(node.inputs["W"], w)
        node.inputs["Scale"].default_value = 1.0
        sep = self.new("ShaderNodeSeparateColor")
        self.nt.links.new(node.outputs["Color"], sep.inputs[0])
        return node.outputs["Distance"], sep.outputs[0]

    def tile_edge(self, u, v, n):
        """Distance (0..0.5, in tile fractions) to the nearest edge of an n x n tile grid."""
        gu = self.math("FRACT", self.math("MULTIPLY", u, n))
        gv = self.math("FRACT", self.math("MULTIPLY", v, n))
        eu = self.math("MINIMUM", gu, self.math("SUBTRACT", 1.0, gu))
        ev = self.math("MINIMUM", gv, self.math("SUBTRACT", 1.0, gv))
        return self.math("MINIMUM", eu, ev)

