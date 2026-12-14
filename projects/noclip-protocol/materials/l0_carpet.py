"""Builder 'l0_carpet', scaffolded by `rk compile-recipe` from recipe.md (element l0_carpet).

Write the node code of every layer function below (shader nodes by type, never by name; periodic
noise so the maps tile; seed all variation). Then run `rk compile-recipe <element dir>` again:
it verifies that the registered parameters still equal the recipe's. Change ENTRY only by
editing the recipe and regenerating with --force (which discards the layer code written here).
"""

import json
import math
import os

from realism_kit import materials

BUILDER = 'l0_carpet'
BASE = None
ENTRY = {'doc': 'Compiled from the recipe of l0_carpet; layers: base_fibre_colour, yarn_flecks, '
        'pile_loops, cornrow_lean, tonal_mottle, fibre_roughness, relief_normal, sheen_lobe, '
        'damp_variant.',
 'palette': ['#808080', '#606060'],
 'tile_m': 0.65024,
 'params': {'albedoMix': {'type': 'float',
                          'default': 0.5,
                          'min': 0,
                          'max': 1,
                          'doc': '0 = dark end, 1 = light end of the spec dry albedo range (linear '
                                 'RGB)'},
            'fleck': {'type': 'float',
                      'default': 1.0,
                      'min': 0,
                      'max': 2,
                      'doc': 'multiplier on the spec fleck contrast (relative luminance '
                             'amplitude)'},
            'cavity': {'type': 'float',
                       'default': 0.3,
                       'min': 0,
                       'max': 0.6,
                       'doc': 'fraction of luminance lost in the gaps between loops (cavity '
                              'occlusion in the colour map; the normal map cannot hold it at mip '
                              'level)'},
            'loopJitter': {'type': 'float',
                           'default': 0.35,
                           'min': 0,
                           'max': 1,
                           'doc': 'per-loop height variation (fraction of the loop height)'},
            'seed': {'type': 'int',
                     'default': 1,
                     'min': 0,
                     'max': 1000,
                     'doc': 'integer seed of all hashed variation'},
            'cornrow': {'type': 'float',
                        'default': 0.5,
                        'min': 0,
                        'max': 1,
                        'doc': '0 = spec amplitude minimum, 1 = maximum'},
            'mottle': {'type': 'float',
                       'default': 0.5,
                       'min': 0,
                       'max': 1,
                       'doc': 'mottle amplitude, fraction of the spec fleck contrast maximum'},
            'roughMix': {'type': 'float',
                         'default': 1.0,
                         'min': 0,
                         'max': 1,
                         'doc': 'how much loop crest height lowers roughness inside the spec '
                                'range'},
            'loopBump': {'type': 'float',
                         'default': 0.25,
                         'min': 0,
                         'max': 0.6,
                         'doc': 'visible loop relief as a fraction of the lower pile height bound '
                                '(/dimensions/pileHeight)'},
            'sheen': {'type': 'float',
                      'default': 0.5,
                      'min': 0,
                      'max': 1,
                      'doc': '0 = lower, 1 = upper end of the spec sheen weight interval'},
            'sheenRoughness': {'type': 'float',
                               'default': 0.5,
                               'min': 0.2,
                               'max': 1.0,
                               'doc': 'Principled sheen roughness (assumed; settle by looking at a '
                                      'grazing render)'},
            'damp': {'type': 'int',
                     'default': 0,
                     'min': 0,
                     'max': 1,
                     'doc': '0 = dry, 1 = the darker end of the spec damp luminance factor'}}}
BASE_PARAMS = []



# ---- spec access: every number below comes from spec.json (no physical literal in this file) ----


def _spec():
    path = os.environ.get("L0_CARPET_SPEC") or os.path.normpath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "elements", "l0-carpet", "spec.json")
    )
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _dim(spec, key):
    return spec["dimensions"][key]["value"]


def _lerp(lo_hi, t):
    return lo_hi[0] + (lo_hi[1] - lo_hi[0]) * t


def _mid(lo_hi):
    return 0.5 * (lo_hi[0] + lo_hi[1])


class _Ctx:
    """State shared by the layer functions during one build (nodes are made by type)."""


def _begin(mat, params, tile_size_m):
    import bpy  # noqa: F401

    from realism_kit.materials._graph import Graph

    spec = _spec()
    c = _Ctx()
    c.spec, c.p, c.mat = spec, params, mat
    nt = mat.node_tree
    nt.nodes.clear()
    c.g = Graph(nt)
    g = c.g
    tc = g.new("ShaderNodeTexCoord")
    sep = g.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs[0])
    u, v = sep.outputs["X"], sep.outputs["Y"]
    if _dim(spec, "ext_rowDirectionDeg") % 180 != 0:  # rows along V instead of U
        u, v = v, u
    c.u, c.v = u, v
    c.row_pitch = _dim(spec, "rowPitch")
    c.rows = max(1, round(tile_size_m / c.row_pitch))
    c.stitches = max(1, round(tile_size_m / max(_dim(spec, "stitchPitch"))))
    c.tile = tile_size_m
    c.seed = int(params["seed"])
    c.lum = 1.0  # scalar luminance factor socket or float, multiplied by every layer
    return c


def _hash(c, ox, oy):
    """Per-loop random 0..1 from the integer cell coordinates (periodic by construction)."""
    g = c.g
    iu = g.math("FLOOR", g.math("MULTIPLY", c.u, c.stitches))
    iv = g.math("FLOOR", g.math("MULTIPLY", c.v, c.rows))
    node = g.new("ShaderNodeTexWhiteNoise", noise_dimensions="3D")
    g.put(
        node.inputs["Vector"],
        g.combine(g.math("ADD", iu, ox + c.seed * 1.731), g.math("ADD", iv, oy + c.seed * 3.113), c.seed * 0.517 + ox),
    )
    return node.outputs["Value"]


def layer_base_fibre_colour(c):
    """base_albedo: dry fibre colour between the two linear RGB ends of /albedo."""
    lo, hi = c.spec["albedo"]["value"]
    c.base = c.g.mixc(c.p["albedoMix"], tuple(lo), tuple(hi))


def layer_pile_loops(c):
    """micro_detail: rows x stitches grid of rounded loops (height 0..1), width 0.8 of the row pitch."""
    g, spec = c.g, c.spec
    cu = g.math("MULTIPLY", c.u, c.stitches)
    cv = g.math("MULTIPLY", c.v, c.rows)
    fu = g.math("FRACT", cu)
    fv = g.math("FRACT", cv)
    width_frac = _dim(spec, "loopWidth") / c.row_pitch
    t = g.math("DIVIDE", g.math("SUBTRACT", fv, (1.0 - width_frac) / 2.0), width_frac, clamp=True)
    across = g.math("SINE", g.math("MULTIPLY", t, math.pi))
    along = g.math("SINE", g.math("MULTIPLY", fu, math.pi))
    shape = g.math("MULTIPLY", g.math("POWER", across, 0.7), g.math("POWER", along, 0.7))
    h2 = _hash(c, 11.0, 29.0)
    jitter = g.math("MULTIPLY", g.math("SUBTRACT", h2, 0.5), 2.0 * c.p["loopJitter"])
    c.loop = g.math("MULTIPLY", shape, g.math("ADD", 1.0, jitter), clamp=True)


def layer_cornrow_lean(c):
    """micro_detail: groups of rows lean together; the group length is the divisor of the row count
    nearest the spec spacing so the pattern is periodic."""
    g, spec = c.g, c.spec
    target = max(2, round(_mid(_dim(spec, "ext_cornrowGroupSpacing")) / c.row_pitch))
    divisors = [d for d in range(2, c.rows + 1) if c.rows % d == 0]
    k = min(divisors, key=lambda d: abs(d - target)) if divisors else 1
    amp = _lerp(_dim(spec, "ext_cornrowAmplitude"), c.p["cornrow"])
    tri = g.math("PINGPONG", g.math("MULTIPLY", c.v, c.rows / k), 0.5)  # 0..0.5, period k rows
    lean = g.math("MULTIPLY", g.math("SUBTRACT", tri, 0.25), 4.0 * amp)  # +-amp
    c.loop = g.math("MULTIPLY", c.loop, g.math("ADD", 1.0, lean), clamp=True)
    c.cornrow_k = k


def layer_yarn_flecks(c):
    """micro_detail: per-loop luminance from the hashed yarn tone, plus cavity darkening in the gaps."""
    g, spec = c.g, c.spec
    contrast = _mid(_dim(spec, "ext_fleckContrast")) * c.p["fleck"]
    h1 = _hash(c, 3.0, 5.0)
    fleck = g.math("ADD", 1.0, g.math("MULTIPLY", g.math("SUBTRACT", h1, 0.5), 2.0 * contrast))
    cavity = g.math("SUBTRACT", 1.0, g.math("MULTIPLY", g.math("SUBTRACT", 1.0, c.loop), c.p["cavity"]))
    c.lum = g.math("MULTIPLY", c.lum, g.math("MULTIPLY", fleck, cavity))


def layer_tonal_mottle(c):
    """macro_variation: low-amplitude periodic noise at the spec mottle scale (whole cycles per tile)."""
    g, spec = c.g, c.spec
    cycles = max(1, round(c.tile / _mid(_dim(spec, "ext_mottleScale"))))
    n = g.noise(c.u, c.v, cycles, seed=c.seed + 2, detail=2.0)
    amp = _dim(spec, "ext_fleckContrast")[1] * c.p["mottle"]
    c.lum = g.math("MULTIPLY", c.lum, g.math("ADD", 1.0, g.math("MULTIPLY", g.math("SUBTRACT", n, 0.5), 4.0 * amp)))


def layer_damp_variant(c):
    """wear (uniform wetness only): luminance factor from the spec, no gloss."""
    lo = _dim(c.spec, "ext_dampDarkeningFactor")[0]
    c.lum = c.g.math("MULTIPLY", c.lum, 1.0 - c.p["damp"] * (1.0 - lo))


def layer_fibre_roughness(c):
    """roughness_breakup: roughness inside the spec range, lower on loop crests."""
    g, spec = c.g, c.spec
    lo, hi = spec["roughness"]["value"]
    c.rough = g.math("SUBTRACT", hi, g.math("MULTIPLY", c.loop, (hi - lo) * c.p["roughMix"]))
    c.metal = spec["metalness"]["value"]


def layer_sheen_lobe(c):
    """roughness_breakup: grazing fibre sheen inside the spec interval; IOR from the spec."""
    spec = c.spec
    c.sheen = _lerp(_dim(spec, "ext_sheenWeight"), c.p["sheen"])
    c.sheen_rough = c.p["sheenRoughness"]
    c.ior = _mid(spec["ior"]["value"])


def layer_relief_normal(c):
    """normal_bump: Bump node on the loop height; distance = loopBump x lower pile height bound."""
    from realism_kit import units

    g = c.g
    bump = g.new("ShaderNodeBump")
    g.put(bump.inputs["Height"], c.loop)
    bump.inputs["Distance"].default_value = units.m(_dim(c.spec, "pileHeight")[0] * c.p["loopBump"])
    c.bump = bump


LAYERS = [
    layer_base_fibre_colour,
    layer_pile_loops,
    layer_cornrow_lean,
    layer_yarn_flecks,
    layer_tonal_mottle,
    layer_damp_variant,
    layer_fibre_roughness,
    layer_sheen_lobe,
    layer_relief_normal,
]


def build(name, params, palette, wear, tile_size_m):
    """Build the tiling base fibre. ``palette`` is ignored (the albedo is spec.json's). ``wear`` must
    be empty: stains, lanes and lines are engine layers, never baked into the tile."""
    import bpy

    from realism_kit import units

    if any(float(v) != 0.0 for v in (wear or {}).values()):
        raise ValueError("l0_carpet: wear is not baked into the tiling base (engine layers); use param damp")
    full = {k: spec_["default"] for k, spec_ in ENTRY["params"].items()}
    full.update(params)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat["tile_size_m"] = float(tile_size_m)
    mat["tile_size_units"] = units.m(float(tile_size_m))
    c = _begin(mat, full, tile_size_m)
    for layer in LAYERS:
        layer(c)
    g, nt = c.g, mat.node_tree
    lum3 = g.combine(c.lum, c.lum, c.lum)
    color = g.mixc(1.0, c.base, lum3, "MULTIPLY")
    bsdf = g.new("ShaderNodeBsdfPrincipled")
    out = g.new("ShaderNodeOutputMaterial")
    g.put(bsdf.inputs["Base Color"], color)
    g.put(bsdf.inputs["Roughness"], c.rough)
    g.put(bsdf.inputs["Metallic"], c.metal)
    g.put(bsdf.inputs["Sheen Weight"], c.sheen)
    g.put(bsdf.inputs["Sheen Roughness"], c.sheen_rough)
    g.put(bsdf.inputs["IOR"], c.ior)
    nt.links.new(c.bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat["rows"], mat["stitches"], mat["cornrow_rows"] = c.rows, c.stitches, c.cornrow_k
    return mat


materials.register(BUILDER, ENTRY, build, kind="surface", source=__file__)
