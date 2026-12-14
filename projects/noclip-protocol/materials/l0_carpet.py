"""Builder 'l0_carpet' (project noclip-protocol): the TILING base fibre of the Level 0 carpet.

Compiled from elements/l0-carpet/recipe.md. ENTRY (parameters, ranges, tile size) is read from the
recipe front matter at import time, every physical number from elements/l0-carpet/spec.json at build
time, so this file holds no dimension, albedo or light literal. The only numbers here are structural
(hash offsets, loop-shape exponent) and carry a `rk: literal-ok` marker.

Not in the tile (engine layers, see the recipe): stains, lanes, wall-base line, large shading patches.
Nodes are created by type, noise is periodic, every variation is seeded (the same params give the same maps).
"""

import json
import math
import os

from realism_kit import materials

BUILDER = "l0_carpet"
BASE = None
BASE_PARAMS = []
_HERE = os.path.dirname(os.path.abspath(__file__))
_EL = os.path.normpath(os.path.join(_HERE, "..", "elements", "l0-carpet"))

SHAPE_EXP = 0.7  # rk: literal-ok loop dome profile sin^p across the row (shape, not a dimension)
WIDE_HASH = (1.731, 3.113, 0.517)  # rk: literal-ok hash decorrelation constants
LOOP_SALT, TONE_SALT, STREAK_SALT, ROW_SALT = (11.0, 29.0), (3.0, 5.0), (7.0, 13.0), (41.0, 53.0)  # rk: literal-ok hash offsets
FULL = 2.0  # rk: literal-ok converts a 0..1 random into +-amplitude
NOISE_SPAN = 4.0  # rk: literal-ok noise about 0.5 +-0.25 -> +-amplitude
LEAN_CENTRE = 0.25  # rk: literal-ok centre of a triangle wave in 0..0.5
SAMPLES_N = 2000  # rk: literal-ok numeric integration steps


def _json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _recipe():
    text = open(os.path.join(_EL, "recipe.md"), encoding="utf-8").read()
    a = text.index("---\n") + 4
    return json.loads(text[a : text.index("\n---\n", a)])


def _spec():
    return _json(os.environ.get("L0_CARPET_SPEC") or os.path.join(_EL, "spec.json"))


def _hex(lin):
    def enc(x):
        x = max(0.0, min(1.0, x))
        return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055  # rk: literal-ok sRGB transfer function constants

    return "#%02X%02X%02X" % tuple(round(enc(x) * 255) for x in lin)


def _entry():
    rec, spec = _recipe(), _spec()
    params = {}
    for layer in rec["layers"]:
        for p in layer["params"]:
            params[p["name"]] = {
                "type": "int" if p["name"] == "seed" else "float",
                "default": p["default"],
                "min": p["min"],
                "max": p["max"],
                "doc": p.get("doc", ""),
            }
    return {
        "doc": "Tiling base fibre of the Level 0 carpet; layers: " + ", ".join(l["id"] for l in rec["layers"]) + ".",
        "palette": [_hex(c) for c in spec["albedo"]["value"]],
        "tile_m": rec["tileSizeM"],
        "params": params,
    }


ENTRY = _entry()


def _dim(spec, key):
    return spec["dimensions"][key]["value"]


def _app(spec, key):
    return spec["appearance"][key]["value"]


def _lerp(lo_hi, t):
    return lo_hi[0] + (lo_hi[1] - lo_hi[0]) * t


def _mid(lo_hi):
    return 0.5 * (lo_hi[0] + lo_hi[1])


class _Ctx:
    """State shared by the layer functions during one build."""


def _begin(mat, params, tile_size_m):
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
    if _app(spec, "rowDirectionDeg") % 180 != 0:  # rows along V instead of U
        u, v = v, u
    c.u, c.v = u, v
    c.row_pitch = _dim(spec, "rowPitch")
    c.rows = max(1, round(tile_size_m / c.row_pitch))
    c.stitches = max(1, round(tile_size_m / max(_dim(spec, "stitchPitch"))))
    c.tile = tile_size_m
    c.seed = int(params["seed"])
    c.lum = 1.0
    c.row_id = g.math("FLOOR", g.math("MULTIPLY", v, c.rows))
    return c


def _white(c, x, y, ox_oy):
    """Random 0..1 from two (integer-valued) coordinate sockets; periodic because callers wrap them."""
    g = c.g
    ox, oy = ox_oy
    node = g.new("ShaderNodeTexWhiteNoise", noise_dimensions="3D")
    g.put(
        node.inputs["Vector"],
        g.combine(
            g.math("ADD", x, ox + c.seed * WIDE_HASH[0]),
            g.math("ADD", y, oy + c.seed * WIDE_HASH[1]),
            c.seed * WIDE_HASH[2] + ox,
        ),
    )
    return node.outputs["Value"]


def _row_random(c, salt):
    return _white(c, c.row_id, c.row_id, salt)


def _wrapped_cell(c, coord, n):
    """Integer cell index of ``coord`` wrapped into 0..n-1 so the tile is exactly periodic."""
    return c.g.math("FLOORED_MODULO", c.g.math("FLOOR", coord), n)


def layer_base_fibre_colour(c):
    """base_albedo: dry fibre colour between the two linear RGB ends of /albedo."""
    lo, hi = c.spec["albedo"]["value"]
    c.base = c.g.mixc(c.p["albedoMix"], tuple(lo), tuple(hi))


def layer_pile_loops(c):
    """micro_detail: rounded loops in rows; a faint dip between stitches, a full gap between rows;
    each row starts at a random offset; per-loop height jitter."""
    g, spec = c.g, c.spec
    cu = g.math("ADD", g.math("MULTIPLY", c.u, c.stitches), g.math(
        "MULTIPLY", _row_random(c, ROW_SALT), _lerp(_app(spec, "loopPositionJitter"), c.p["rowStagger"])))
    c.cu = cu
    cv = g.math("MULTIPLY", c.v, c.rows)
    fu = g.math("FRACT", cu)
    fv = g.math("FRACT", cv)
    width_frac = _dim(spec, "loopWidth") / c.row_pitch
    t = g.math("DIVIDE", g.math("SUBTRACT", fv, (1.0 - width_frac) / FULL), width_frac, clamp=True)
    across = g.math("POWER", g.math("SINE", g.math("MULTIPLY", t, math.pi)), SHAPE_EXP)
    dip = _lerp(_app(spec, "stitchDipFraction"), c.p["columnDip"])
    along = g.math("SUBTRACT", 1.0, g.math("MULTIPLY", g.math("SUBTRACT", 1.0, g.math("SINE", g.math("MULTIPLY", fu, math.pi))), dip))
    iu = _wrapped_cell(c, cu, c.stitches)
    h2 = _white(c, iu, c.row_id, LOOP_SALT)
    jitter = g.math("MULTIPLY", g.math("SUBTRACT", h2, 0.5), FULL * c.p["loopJitter"])
    c.across = across
    c.loop = g.math("MULTIPLY", g.math("MULTIPLY", across, along), g.math("ADD", 1.0, jitter), clamp=True)
    c.iu = iu
    # mean of the across-row profile over one row pitch (for the mean-preserving cavity)
    total = sum(math.sin(math.pi * (i + 0.5) / SAMPLES_N) ** SHAPE_EXP for i in range(SAMPLES_N)) / SAMPLES_N
    c.mean_across = width_frac * total


def layer_cornrow_lean(c):
    """micro_detail: groups of rows lean together (group length = divisor of the row count nearest the spec spacing)."""
    g, spec = c.g, c.spec
    target = max(2, round(_mid(_dim(spec, "cornrowGroupSpacing")) / c.row_pitch))
    divisors = [d for d in range(2, c.rows + 1) if c.rows % d == 0]
    k = min(divisors, key=lambda d: abs(d - target)) if divisors else 1
    amp = _lerp(_app(spec, "cornrowAmplitude"), c.p["cornrow"])
    tri = g.math("PINGPONG", g.math("MULTIPLY", c.v, c.rows / k), 0.5)
    lean = g.math("MULTIPLY", g.math("SUBTRACT", tri, LEAN_CENTRE), NOISE_SPAN * amp)
    c.loop = g.math("MULTIPLY", c.loop, g.math("ADD", 1.0, lean), clamp=True)
    c.cornrow_k = k


def layer_yarn_flecks(c):
    """micro_detail: per-loop tone, yarn runs (streaks) along a row, and mean-preserving cavity shading."""
    g, spec = c.g, c.spec
    contrast = _mid(_app(spec, "fleckContrast")) * c.p["fleck"]
    h1 = _white(c, c.iu, c.row_id, TONE_SALT)
    loop_tone = g.math("ADD", 1.0, g.math("MULTIPLY", g.math("SUBTRACT", h1, 0.5), FULL * contrast))
    runs = max(1, round(c.tile / _mid(_dim(spec, "fleckClusterLength"))))
    shift = g.math("MULTIPLY", _row_random(c, STREAK_SALT), runs)
    cc = g.math("ADD", g.math("MULTIPLY", c.u, runs), shift)
    h3 = _white(c, _wrapped_cell(c, cc, runs), c.row_id, STREAK_SALT)
    cl = _mid(_app(spec, "fleckClusterContrast")) * c.p["fleckCluster"]
    run_tone = g.math("ADD", 1.0, g.math("MULTIPLY", g.math("SUBTRACT", h3, 0.5), FULL * cl))
    cavity = g.math("ADD", 1.0, g.math("MULTIPLY", g.math("SUBTRACT", c.across, c.mean_across), c.p["cavity"]))
    c.lum = g.math("MULTIPLY", c.lum, g.math("MULTIPLY", g.math("MULTIPLY", loop_tone, run_tone), cavity))


def layer_tonal_mottle(c):
    """macro_variation: low-amplitude periodic noise at the spec mottle scale (whole cycles per tile)."""
    g, spec = c.g, c.spec
    cycles = max(1, round(c.tile / _mid(_dim(spec, "mottleScale"))))
    n = g.noise(c.u, c.v, cycles, seed=c.seed + 2, detail=2.0)
    amp = _app(spec, "fleckContrast")[1] * c.p["mottle"]
    c.lum = g.math("MULTIPLY", c.lum, g.math("ADD", 1.0, g.math("MULTIPLY", g.math("SUBTRACT", n, 0.5), NOISE_SPAN * amp)))


def layer_damp_variant(c):
    """wear (uniform wetness only): luminance factor from the spec, no gloss."""
    lo = _app(c.spec, "dampDarkeningFactor")[0]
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
    c.sheen = _lerp(spec["sheen"]["value"], c.p["sheen"])
    c.sheen_rough = c.p["sheenRoughness"]
    c.ior = _mid(spec["ior"]["value"])


def layer_relief_normal(c):
    """normal_bump: Bump node on the loop height; distance = loopBump x lower pile height bound."""
    from realism_kit import units

    bump = c.g.new("ShaderNodeBump")
    c.g.put(bump.inputs["Height"], c.loop)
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
    full = {k: p["default"] for k, p in ENTRY["params"].items()}
    full.update(params)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat["tile_size_m"] = float(tile_size_m)
    mat["tile_size_units"] = units.m(float(tile_size_m))
    c = _begin(mat, full, tile_size_m)
    for layer in LAYERS:
        layer(c)
    g, nt = c.g, mat.node_tree
    color = g.mixc(1.0, c.base, g.combine(c.lum, c.lum, c.lum), "MULTIPLY")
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
