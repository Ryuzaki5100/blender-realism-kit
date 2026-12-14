"""Object-space ("prop") material builders: procedural Cycles materials for one-off objects.

Every material is a Principled BSDF driven by Object-space coordinates, so patterns keep their
physical scale on any UV atlas, and carries the same four ingredients: a base pattern (weave,
grain, fibre, grain + scuffs, veins, brushing), ambient occlusion darkening creases, edge wear from
a Bevel node (lighter, rougher edges) and a Bump node. They are meant to be baked to one atlas with
:func:`realism_kit.bake.bake_object`. They are NOT UV-periodic (use the surface builders for
tiling materials).

Authoring scale. The pattern constants were tuned at 0.225 m per unit (``AUTHORED_UNIT_M``). The
graph reads Object coordinates multiplied by ``metresPerUnit / 0.225`` and converts every distance
(AO distance, bevel radius, bump distance) back, so an object of a given physical size looks the
same under any project scale.

Leaf materials read the per-vertex vector attribute ``geometry.AUX_ATTRIBUTE`` = (across -1..1,
along 0..1, tone) written by ``Parts.solid`` / ``Parts.loft``.
"""

import bpy

from .. import geometry, units

AUTHORED_UNIT_M = 0.225

OP = {"+": "ADD", "-": "SUBTRACT", "*": "MULTIPLY", "/": "DIVIDE", "min": "MINIMUM", "max": "MAXIMUM"}


class _G:
    """Tiny node-graph helper: n() makes a node and wires/sets its inputs by name."""

    def __init__(self, mat):
        mat.use_nodes = True
        self.opts = {}
        self.k = units.metres_per_unit() / AUTHORED_UNIT_M  # authored units per project unit
        self._obj = None
        self.nt = mat.node_tree
        for n in list(self.nt.nodes):
            self.nt.nodes.remove(n)
        self.out = self.nt.nodes.new("ShaderNodeOutputMaterial")
        self.bsdf = self.nt.nodes.new("ShaderNodeBsdfPrincipled")
        self.nt.links.new(self.bsdf.outputs["BSDF"], self.out.inputs["Surface"])

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        elif isinstance(v, (tuple, list)):
            if sock.type == "RGBA" and len(v) == 3:
                v = (*v, 1.0)
            sock.default_value = v
        else:
            sock.default_value = v

    def n(self, kind, inputs=None, **attrs):
        node = self.nt.nodes.new(kind)
        for k, v in attrs.items():
            setattr(node, k, v)
        for k, v in (inputs or {}).items():
            self.put(node.inputs[k], v)
        return node

    def d(self, authored):
        """A distance in authored units, as project units."""
        return authored / self.k

    def obj(self):
        """Object-space coordinates in authored units (project units x metresPerUnit / 0.225)."""
        if self._obj is None:
            tc = self.n("ShaderNodeTexCoord")
            self._obj = self.n(
                "ShaderNodeMapping", {"Vector": tc.outputs["Object"], "Scale": (self.k,) * 3}
            ).outputs["Vector"]
        return self._obj

    def vec(self, scale=1.0):
        """Object-space coordinates (authored units) times `scale` (a number or an (x, y, z))."""
        s = scale if isinstance(scale, (tuple, list)) else (scale, scale, scale)
        return self.n("ShaderNodeMapping", {"Vector": self.obj(), "Scale": tuple(s)}).outputs["Vector"]

    def noise(self, vec, scale, detail=3.0, rough=0.55, dist=0.0):
        return self.n(
            "ShaderNodeTexNoise",
            {"Vector": vec, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": dist},
            noise_dimensions="3D",
        ).outputs["Fac"]

    def rng(self, v, a, b, c=0.0, d=1.0):
        """Map v from [a, b] to [c, d], clamped."""
        return self.n(
            "ShaderNodeMapRange",
            {"Value": v, "From Min": a, "From Max": b, "To Min": c, "To Max": d},
            clamp=True,
        ).outputs["Result"]

    def m(self, op, a, b=0.0):
        node = self.n("ShaderNodeMath", operation=OP.get(op, op))
        self.put(node.inputs[0], a)
        self.put(node.inputs[1], b)
        return node.outputs["Value"]

    def mixc(self, fac, a, b, blend="MIX"):
        node = self.n("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        self.put(node.inputs[0], fac)
        self.put(node.inputs[6], a)
        self.put(node.inputs[7], b)
        return node.outputs[2]

    def mixf(self, fac, a, b):
        node = self.n("ShaderNodeMix", data_type="FLOAT")
        self.put(node.inputs[0], fac)
        self.put(node.inputs[2], a)
        self.put(node.inputs[3], b)
        return node.outputs[0]

    def tint(self, color, k):
        """Colour times a scalar (a number or a socket)."""
        return self.mixc(1.0, color, self.n("ShaderNodeCombineColor", {"Red": k, "Green": k, "Blue": k}).outputs[0], "MULTIPLY")

    def wear(self, ao_dist=0.5, edge_radius=0.02):
        """(ao, edge): ao 1 = open surface, <1 in creases; edge 0..1 on bevelled/convex edges."""
        ao = self.n("ShaderNodeAmbientOcclusion", {"Distance": self.d(ao_dist)}, samples=8).outputs["AO"]
        bev = self.n("ShaderNodeBevel", {"Radius": self.d(edge_radius)}, samples=8).outputs["Normal"]
        tn = self.n("ShaderNodeNewGeometry").outputs["True Normal"]
        dot = self.n("ShaderNodeVectorMath", {0: bev, 1: tn}, operation="DOT_PRODUCT").outputs["Value"]
        return ao, self.rng(dot, 0.992, 0.86, 0.0, 1.0)

    def dust(self, color, rough, amount):
        """Fine grey-beige dust settling on up-facing surfaces (object-space normal Z)."""
        nz = self.n("ShaderNodeSeparateXYZ", {"Vector": self.n("ShaderNodeTexCoord").outputs["Normal"]}).outputs["Z"]
        up = self.rng(nz, 0.25, 0.95)
        grain = self.rng(self.noise(self.vec(37.0), 1.0, 3.0), 0.3, 0.78, 0.45, 1.0)
        amt = self.m("*", self.m("*", up, grain), amount)
        return self.mixc(amt, color, (0.5, 0.46, 0.38)), self.mixf(amt, rough, 0.93)

    def finish(self, color, rough, metal=0.0, height=None, strength=0.3, dist=0.02, **extra):
        b = self.bsdf
        if self.opts.get("rough_scale"):  # glossier or duller finish than the builder's default
            rough = self.m("*", rough, self.opts["rough_scale"])
        if self.opts.get("dust"):
            color, rough = self.dust(color, rough, self.opts["dust"])
        self.put(b.inputs["Base Color"], color)
        self.put(b.inputs["Roughness"], rough)
        self.put(b.inputs["Metallic"], metal)
        for k, v in extra.items():
            self.put(b.inputs[k.replace("_", " ")], v)
        if height is not None:
            bump = self.n("ShaderNodeBump", {"Height": height, "Strength": strength, "Distance": self.d(dist)})
            self.nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])



# ---------------------------------------------------------------- builders: (g, base, grain, scuff_z)


def _plastic(g, c, grain, scuff_z, rough=0.42, scuff=0.3, bloom=False):
    ao, edge = g.wear()
    v = g.vec(1.0)
    grn = g.noise(g.vec(95.0), 95.0 / 95.0, 2.0, 0.5)  # fine moulded grain
    macro = g.noise(v, 2.2, 3.0)
    streak = g.noise(g.vec((7.0, 1.2, 9.0)), 1.0, 4.0, 0.6)  # stretched scuff marks
    scuff = g.opts.get("scuff", scuff)
    scuffs = g.m("*", g.rng(streak, 0.6, 0.76), scuff)
    zc = g.n("ShaderNodeSeparateXYZ", {"Vector": g.obj()}).outputs["Z"]
    if scuff_z > 0:  # scuffs gather low on the body (bumps from carts and feet)
        scuffs = g.m("*", scuffs, g.rng(zc, scuff_z, scuff_z * 0.15, 0.2, 1.4))
    col = g.tint(c, g.m("+", 0.9, g.m("*", grn, 0.2)))
    col = g.tint(col, g.m("+", 0.95, g.m("*", macro, 0.08)))
    if bloom:  # chalky mineral bloom near the rim (terracotta look)
        salt = g.m("*", g.rng(g.noise(g.vec(26.0), 1.0, 4.0), 0.55, 0.75), g.rng(zc, 1.5, 2.1, 0.15, 1.0))
        col = g.mixc(g.m("*", salt, 0.45), col, (0.78, 0.6, 0.5))
    lighter = (min(c[0] * 1.9 + 0.05, 1.0), min(c[1] * 1.9 + 0.05, 1.0), min(c[2] * 1.9 + 0.05, 1.0), 1.0)
    col = g.mixc(scuffs, col, lighter)
    col = g.mixc(g.m("*", edge, 0.5), col, lighter)
    dirt = g.m("*", g.m("-", 1.0, ao), g.rng(g.noise(g.vec(5.0), 1.0, 3.0), 0.3, 0.8, 0.5, 1.0))
    col = g.tint(col, g.m("-", 1.0, g.m("*", dirt, 0.6)))
    inner = g.opts.get("inner_dark", 0.0) if hasattr(g, "opts") else 0.0
    if inner:  # open container: the inside (normal pointing at the axis) is darker and duller
        oc = g.n("ShaderNodeTexCoord").outputs
        nx = g.n("ShaderNodeSeparateXYZ", {"Vector": oc["Normal"]})
        px = g.n("ShaderNodeSeparateXYZ", {"Vector": g.obj()})
        radial = g.m("+", g.m("*", nx.outputs["X"], px.outputs["X"]), g.m("*", nx.outputs["Y"], px.outputs["Y"]))
        inside = g.rng(radial, -0.05, -0.4)
        col = g.tint(col, g.m("-", 1.0, g.m("*", inside, inner)))
        rough = g.m("+", rough, g.m("*", inside, 0.2))
    rg = g.m("+", rough, g.m("+", g.m("*", scuffs, 0.35), g.m("*", edge, 0.12)))
    g.finish(col, rg, 0.0, g.m("+", g.m("*", grn, 0.04), g.m("*", scuffs, -0.05)), 0.5, 0.012)


def _terracotta(g, c, grain, scuff_z):
    _plastic(g, c, grain, scuff_z, rough=0.5, scuff=0.35, bloom=True)


def _glass(g, c, grain, scuff_z):
    ao, edge = g.wear(0.4)
    smudge = g.rng(g.noise(g.vec(2.6), 1.0, 6.0, 0.6, 1.4), 0.55, 0.85, 0.0, 0.6)
    dust = g.m("*", g.m("-", 1.0, ao), g.rng(g.noise(g.vec(9.0), 1.0, 3.0), 0.35, 0.8))
    film = g.m("+", g.m("*", smudge, 0.5), g.m("*", dust, 0.7))
    col = g.mixc(g.m("min", film, 1.0), c, (0.09, 0.09, 0.085))
    rg = g.m("+", 0.06, g.m("*", film, 0.38))
    g.finish(col, rg, 0.0, g.m("*", smudge, 0.01), 0.15, 0.004, Specular_IOR_Level=0.9)


def _fabric(g, c, grain, scuff_z):
    ao, edge = g.wear(0.45)
    wx = g.n("ShaderNodeTexWave", {"Vector": g.vec(1.0), "Scale": 30.0, "Distortion": 0.6, "Detail": 1.0},
             wave_type="BANDS", bands_direction="X", wave_profile="TRI").outputs["Fac"]
    wy = g.n("ShaderNodeTexWave", {"Vector": g.vec(1.0), "Scale": 30.0, "Distortion": 0.6, "Detail": 1.0},
             wave_type="BANDS", bands_direction="Y", wave_profile="TRI").outputs["Fac"]
    wz = g.n("ShaderNodeTexWave", {"Vector": g.vec(1.0), "Scale": 30.0, "Distortion": 0.6, "Detail": 1.0},
             wave_type="BANDS", bands_direction="Z", wave_profile="TRI").outputs["Fac"]
    weave = g.m("/", g.m("+", g.m("+", wx, wy), wz), 3.0)
    if "weave_amp" in g.opts:  # calmer weave on large smooth panels (a lamp shade)
        weave = g.mixf(g.opts["weave_amp"], 0.45, weave)
    fuzz = g.noise(g.vec(160.0), 1.0, 2.0, 0.6)
    macro = g.noise(g.vec(2.4), 1.0, 4.0, 0.55, 0.3)
    col = g.tint(c, g.m("+", 0.74, g.m("*", weave, 0.4)))
    col = g.tint(col, g.m("+", 0.88, g.m("*", macro, 0.28)))
    col = g.mixc(g.m("*", g.rng(fuzz, 0.62, 0.8), 0.25), col, (0.35, 0.38, 0.36))  # pilled fibres
    col = g.mixc(g.m("*", edge, 0.35), col, g.mixc(0.5, c, (0.45, 0.48, 0.46)))  # worn rubbed edges
    col = g.tint(col, g.rng(ao, 0.2, 1.0, 0.45, 1.0))
    stain = g.opts.get("stains", 0.0)
    if stain:  # tide-marked brown-yellow blotches with darker rims (damp, then dried)
        blot = g.noise(g.vec((1.3, 1.1, 1.3)), 1.0, 3.0, 0.5, 0.6)
        core = g.rng(blot, 0.52, 0.6)
        ring = g.m("*", g.rng(blot, 0.5, 0.56), g.m("-", 1.0, g.rng(blot, 0.56, 0.62)))
        col = g.mixc(g.m("*", core, stain), col, (0.42, 0.31, 0.15))
        col = g.mixc(g.m("*", ring, stain), col, (0.26, 0.19, 0.1))
        spots = g.rng(g.noise(g.vec(9.0), 1.0, 2.0, 0.6), 0.64, 0.7)
        col = g.mixc(g.m("*", spots, 0.6), col, (0.2, 0.15, 0.1))  # small stains and dirt
    fade = g.opts.get("fade", 0.0)
    if fade:  # sun and age: yellowed, uneven
        yel = g.m("*", g.rng(g.noise(g.vec(1.5), 1.0, 3.0), 0.35, 0.7, 0.4, 1.0), fade)
        col = g.mixc(yel, col, (0.5, 0.36, 0.1))
    height, bump_dist = g.m("+", weave, g.m("*", fuzz, 0.3)), 0.012
    quilt = g.opts.get("quilt", 0.0)
    if quilt:  # diamond quilting: stitched seams on a 45 degree lattice, puffed between them
        seams = []
        for sc in ((0.7, 0.7, 0.7), (0.7, -0.7, 0.7)):
            w = g.n("ShaderNodeTexWave", {"Vector": g.vec(sc), "Scale": 1.0, "Distortion": 0.4, "Detail": 0.0},
                    wave_type="BANDS", bands_direction="DIAGONAL", wave_profile="TRI").outputs["Fac"]
            seams.append(g.rng(w, 0.1, 0.0))
        line = g.m("max", seams[0], seams[1])
        col = g.tint(col, g.m("-", 1.0, g.m("*", line, 0.2 * quilt)))
        height = g.m("+", g.m("*", height, 0.15), g.m("*", line, -quilt))
        bump_dist = 0.05
    g.finish(col, g.m("+", 0.86, g.m("*", fuzz, 0.1)), 0.0, height, 0.7, bump_dist, Sheen_Weight=0.3)


def _soil(g, c, grain, scuff_z):
    vor = g.n("ShaderNodeTexVoronoi", {"Vector": g.vec(1.0), "Scale": 46.0, "Randomness": 1.0},
              voronoi_dimensions="3D").outputs["Distance"]
    macro = g.noise(g.vec(5.0), 1.0, 4.0)
    col = g.tint(c, g.m("+", 0.45, g.m("+", g.m("*", vor, 1.1), g.m("*", macro, 0.6))))
    g.finish(col, 0.95, 0.0, g.m("+", vor, g.m("*", macro, 0.3)), 0.9, 0.03)


def _leaf(g, c, grain, scuff_z):
    at = g.n("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="leafuv").outputs["Vector"]
    xyz = g.n("ShaderNodeSeparateXYZ", {"Vector": at})
    u, v, tone = xyz.outputs["X"], xyz.outputs["Y"], xyz.outputs["Z"]
    au = g.m("ABSOLUTE", u)
    mid = g.m("-", 1.0, g.rng(au, 0.02, 0.09))  # midrib
    side = g.n("ShaderNodeMath", {0: g.m("-", g.m("*", v, 12.0), g.m("*", au, 3.2)), 1: 0}, operation="SINE")
    sv = g.m("*", g.rng(g.m("ABSOLUTE", side.outputs[0]), 0.9, 1.0), g.rng(au, 0.95, 0.1, 1.0, 0.2))
    vein = g.m("max", mid, g.m("*", sv, 0.7))
    ao, edge = g.wear(0.3)
    tipbrown = g.rng(v, 0.88, 1.0)
    col = g.tint(c, g.m("+", 0.7, g.m("*", tone, 0.55)))
    col = g.mixc(g.m("*", vein, 0.7), col, _lift(g, c))
    col = g.mixc(g.m("*", tipbrown, 0.5), col, (0.3, 0.22, 0.08))
    col = g.mixc(g.m("*", edge, 0.3), col, (0.45, 0.5, 0.25))
    col = g.tint(col, g.rng(ao, 0.2, 1.0, 0.55, 1.0))
    dust = g.rng(g.noise(g.vec(8.0), 1.0, 3.0), 0.4, 0.8)
    g.finish(col, g.m("+", 0.5, g.m("*", dust, 0.25)), 0.0, g.m("-", 0.0, g.m("*", vein, 0.8)), 0.5, 0.01)


def _lift(g, c):
    return (min(c[0] * 1.5 + 0.03, 1.0), min(c[1] * 1.45 + 0.05, 1.0), min(c[2] * 1.3, 1.0), 1.0)


def _cardboard(g, c, grain, scuff_z):
    ao, edge = g.wear(0.4, 0.03)
    fibre = g.noise(g.vec((70.0, 5.0, 70.0)), 1.0, 5.0, 0.65)
    macro = g.noise(g.vec(1.7), 1.0, 4.0)
    flute = g.n("ShaderNodeTexWave", {"Vector": g.vec(1.0), "Scale": 44.0, "Distortion": 0.3},
                wave_type="BANDS", bands_direction="X", wave_profile="TRI").outputs["Fac"]
    fl = g.m("*", edge, g.m("+", 0.35, g.m("*", flute, 0.65)))  # corrugation shows on edges
    col = g.tint(c, g.m("+", 0.8, g.m("+", g.m("*", fibre, 0.3), g.m("*", macro, 0.25))))
    col = g.tint(col, g.m("-", 1.0, g.m("*", fl, 0.32)))
    z = g.n("ShaderNodeSeparateXYZ", {"Vector": g.obj()}).outputs["Z"]
    col = g.tint(col, g.rng(z, 0.0, 0.8, 0.72, 1.0))  # dusty floor line
    col = g.tint(col, g.rng(ao, 0.15, 1.0, 0.5, 1.0))
    g.finish(col, g.m("+", 0.82, g.m("*", fibre, 0.12)), 0.0, g.m("+", g.m("*", fibre, 0.6), g.m("*", fl, -0.8)), 0.8, 0.02)


def _tape(g, c, grain, scuff_z):
    ao, edge = g.wear(0.25, 0.02)
    wrinkle = g.noise(g.vec((20.0, 6.0, 20.0)), 1.0, 3.0, 0.5, 1.2)
    col = g.tint(c, g.m("+", 0.88, g.m("*", wrinkle, 0.25)))
    col = g.mixc(g.m("*", edge, 0.5), col, (0.62, 0.55, 0.4))
    col = g.tint(col, g.rng(ao, 0.2, 1.0, 0.6, 1.0))
    g.finish(col, g.m("+", 0.2, g.m("*", wrinkle, 0.18)), 0.0, wrinkle, 0.5, 0.012, Specular_IOR_Level=0.7)


def _paint(g, c, grain, scuff_z):
    ao, edge = g.wear(0.45)
    peel = g.noise(g.vec(150.0), 1.0, 3.0)
    macro = g.noise(g.vec(1.8), 1.0, 4.0)
    z = g.n("ShaderNodeSeparateXYZ", {"Vector": g.obj()}).outputs["Z"]
    col = g.tint(c, g.m("+", 0.88, g.m("+", g.m("*", macro, 0.16), g.m("*", peel, 0.06))))
    rings = g.opts.get("rings", 0.0)
    if rings:  # tea and coffee cup rings, and a rubbed-dull patchwork of scuffs on a table top
        vor = g.n("ShaderNodeTexVoronoi", {"Vector": g.vec(1.0), "Scale": 1.0, "Randomness": 1.0},
                  voronoi_dimensions="3D").outputs["Distance"]
        pick = g.rng(g.noise(g.vec(1.9), 1.0, 2.0), 0.47, 0.52)
        band = g.rng(g.m("ABSOLUTE", g.m("-", vor, 0.17)), 0.045, 0.0)
        fill = g.m("*", g.rng(vor, 0.17, 0.0), 0.25)
        col = g.mixc(g.m("*", g.m("*", g.m("+", band, fill), pick), 0.8 * rings), col, (0.36, 0.22, 0.08))
        rub = g.m("*", g.rng(g.noise(g.vec((18.0, 2.5, 1.6)), 1.0, 3.0, 0.6), 0.6, 0.75), 0.5 * rings)
        col = g.mixc(rub, col, (0.62, 0.55, 0.42))
    low = g.rng(z, 0.0, 1.4, 0.7, 1.0) if scuff_z > 0 else 1.0  # door frame: dirt near the floor
    col = g.tint(col, low)
    chip = g.m("*", g.rng(edge, 0.55, 0.9), g.rng(g.noise(g.vec(30.0), 1.0, 4.0), 0.45, 0.62))
    chip = g.m("*", chip, g.opts.get("chip", 1.0))  # `chip` < 1: less wear (thin raised glyphs)
    col = g.mixc(chip, col, (0.24, 0.2, 0.15))  # chipped to the substrate on edges
    col = g.tint(col, g.rng(ao, 0.15, 1.0, 0.55, 1.0))
    g.finish(col, g.m("+", 0.48, g.m("+", g.m("*", chip, 0.3), g.m("*", peel, 0.08))), 0.0, g.m("+", peel, g.m("*", chip, -1.2)), 0.3, 0.01)


def _wood(g, c, grain, scuff_z):
    ao, edge = g.wear(0.45)
    stretch = (1.0, 1.0, 0.1) if grain == "Z" else (0.1, 1.0, 1.0)
    direction = "X" if grain == "Z" else "Y"
    ring = g.n("ShaderNodeTexWave", {"Vector": g.vec(stretch), "Scale": 7.0, "Distortion": 5.5, "Detail": 2.0, "Detail Scale": 3.0},
               wave_type="BANDS", bands_direction=direction, wave_profile="SAW").outputs["Fac"]
    pores = g.noise(g.vec((260.0, 60.0, 8.0) if grain == "Z" else (8.0, 60.0, 260.0)), 1.0, 2.0, 0.7)
    macro = g.noise(g.vec(1.6), 1.0, 3.0)
    col = g.mixc(ring, (c[0] * 1.12, c[1] * 1.1, c[2] * 1.05), (c[0] * 0.55, c[1] * 0.5, c[2] * 0.42))
    col = g.tint(col, g.m("+", 0.88, g.m("*", g.m("+", g.m("*", pores, 0.5), g.m("*", macro, 0.4)), 0.3)))
    scuff = 0.0
    if scuff_z > 0:  # kick zone: dull rubbed streaks low on the leaf
        z = g.n("ShaderNodeSeparateXYZ", {"Vector": g.obj()}).outputs["Z"]
        zone = g.rng(z, scuff_z, scuff_z * 0.25)
        marks = g.rng(g.noise(g.vec((2.5, 2.5, 14.0)), 1.0, 4.0, 0.6), 0.45, 0.65)
        scuff = g.m("*", zone, g.m("*", marks, 0.6))
        col = g.mixc(scuff, col, (0.33, 0.29, 0.24))
    sc = g.opts.get("scratch", 0.0)
    if sc:  # worn varnish: pale hairline scratches in all directions and dull rubbed patches
        nz = g.n("ShaderNodeSeparateXYZ", {"Vector": g.n("ShaderNodeTexCoord").outputs["Normal"]}).outputs["Z"]
        up = g.rng(nz, 0.3, 0.9, 0.35, 1.0)
        lines = g.m("max", g.rng(g.noise(g.vec((46.0, 3.0, 2.0)), 1.0, 2.0, 0.7), 0.64, 0.72),
                    g.rng(g.noise(g.vec((2.5, 38.0, 3.0)), 1.0, 2.0, 0.7), 0.64, 0.72))
        patch = g.rng(g.noise(g.vec(1.4), 1.0, 3.0, 0.6), 0.5, 0.62)
        scuff = g.m("max", scuff, g.m("*", g.m("*", g.m("max", g.m("*", lines, 0.7), g.m("*", patch, 0.1)), up), sc))
        col = g.mixc(g.m("*", scuff, 0.4), col, (c[0] * 1.3 + 0.04, c[1] * 1.25 + 0.03, c[2] * 1.1 + 0.02))
    col = g.mixc(g.m("*", edge, 0.5), col, (c[0] * 1.2, c[1] * 1.15, c[2] * 1.05))
    col = g.tint(col, g.rng(ao, 0.15, 1.0, 0.5, 1.0))
    g.finish(col, g.m("+", g.m("+", 0.5, g.m("*", pores, 0.12)), g.m("*", scuff, 0.35)), 0.0,
             g.m("+", g.m("*", ring, 0.03), g.m("*", pores, 0.02)), 0.4, 0.015)


def _metal(g, c, grain, scuff_z):
    ao, edge = g.wear(0.4, 0.03)
    brush = g.noise(g.vec((220.0, 6.0, 6.0) if grain == "X" else (6.0, 6.0, 220.0)), 1.0, 5.0, 0.7)
    macro = g.noise(g.vec(3.0), 1.0, 3.0)
    col = g.tint(c, g.m("+", 0.82, g.m("+", g.m("*", brush, 0.3), g.m("*", macro, 0.12))))
    dull = g.opts.get("dull", 0.0)
    if dull:  # oxidised, chalky patches and dark grime in the open
        ox = g.m("*", g.rng(g.noise(g.vec(2.2), 1.0, 4.0, 0.6), 0.42, 0.7), dull)
        col = g.mixc(ox, col, (0.46, 0.46, 0.44))
    scr = g.opts.get("scratches", 0.0)
    scratch = g.m("*", g.rng(g.noise(g.vec((30.0, 3.0, 1.5) if grain == "X" else (3.0, 1.5, 30.0)), 1.0, 2.0, 0.7), 0.6, 0.75), scr)
    col = g.mixc(g.m("*", scratch, 0.6), col, (0.92, 0.92, 0.9))
    col = g.mixc(g.m("*", edge, 0.5), col, (0.9, 0.9, 0.88))
    col = g.tint(col, g.rng(ao, 0.1, 1.0, 0.35, 1.0))
    rough = g.m("+", 0.3, g.m("+", g.m("*", brush, 0.18), g.m("*", g.m("-", 1.0, ao), 0.3)))
    metal = 1.0
    spots = g.opts.get("paint_spots")
    if spots:  # splashes of dried paint: random Voronoi cells, ragged edges, matte non-metal
        vor = g.n("ShaderNodeTexVoronoi", {"Vector": g.vec(1.0), "Scale": 4.5, "Randomness": 1.0},
                  voronoi_dimensions="3D").outputs["Distance"]
        pick = g.rng(g.noise(g.vec(2.7), 1.0, 2.0), 0.44, 0.5)
        ragged = g.noise(g.vec(40.0), 1.0, 3.0)
        blob = g.m("*", g.rng(g.m("+", vor, g.m("*", ragged, 0.1)), 0.3, 0.17), pick)
        col = g.mixc(blob, col, spots)
        rough = g.mixf(blob, rough, 0.62)
        metal = g.mixf(blob, 1.0, 0.0)
    g.finish(col, rough, metal, brush, 0.25, 0.005)



BUILD = {
    "plastic": _plastic,
    "terracotta": _terracotta,
    "glass": _glass,
    "fabric": _fabric,
    "soil": _soil,
    "leaf": _leaf,
    "cardboard": _cardboard,
    "tape": _tape,
    "paint": _paint,
    "wood": _wood,
    "metal": _metal,
}


def build_prop(builder, name, params, palette):
    """Build an object-space material. ``builder`` is ``prop_<kind>``; ``palette[0]`` the base colour
    (hex or linear triple); ``params`` the options (see ``describe``)."""
    import json

    from . import _schemas

    kind = builder[len("prop_") :]
    mat = bpy.data.materials.new(name)
    g = _G(mat)
    opts = dict(params)
    grain = opts.pop("grain", "X")
    scuff_z = opts.pop("scuff_height_m", 0.0) / AUTHORED_UNIT_M  # authored units
    if "paint_spots" in opts and opts["paint_spots"] is not None:
        opts["paint_spots"] = (*geometry.parse_color(opts["paint_spots"]), 1.0)
    g.opts = opts
    base = palette[0] if palette else _schemas.OBJECT[builder]["palette"][0]
    c = (*geometry.parse_color(base), 1.0)
    BUILD[kind](g, c, grain, scuff_z)
    mat["builder"] = builder
    mat["params"] = json.dumps(dict(params), sort_keys=True, default=str)
    return mat
