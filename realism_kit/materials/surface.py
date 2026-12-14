"""Surface material builders: tileable, UV-periodic procedural PBR materials.

1 UV unit == 1 tile == ``tile_size_m`` metres. Every pattern is driven by the UV map and is PERIODIC
at integer UV boundaries, so a baked tile repeats without a seam. Techniques used (and nothing
else):

* noise / voronoi: the UV is mapped onto a torus embedded in 4D, p = (Ru cos 2pi u, Ru sin 2pi u,
  Rv cos 2pi v, Rv sin 2pi v) with R = cells / 2pi, and the 4D noise or 4D voronoi node reads that
  point. The embedding is closed in u and in v, so the result is exactly periodic whatever the
  octave count. Different Ru / Rv give stretched (anisotropic) noise.
* stripes, chevron, dots, tile grid, grout: fract(u*n), fract(v*n), pingpong(v*m) with INTEGER n
  and m, which are periodic in the unit square.
* wear layers use the same two constructions (grime is a band around integer V).

The shader graphs are plain Principled BSDF graphs (look nodes up by ``.type``, never by name).

Authoring scale. The pattern constants below were tuned at 0.225 m per unit (``AUTHORED_UNIT_M``).
They are expressed through ``spt`` (tile size in authored units = tile_size_m / 0.225), so a tile of
the same physical size looks the same whatever the project's ``metresPerUnit``; bump heights are
converted from authored units to metres and then to the project's units at build time.

Each builder returns ``dict(color, rough, metal, height, bump, extra)``: sockets or floats;
``bump`` = Bump node Distance in authored units; ``extra`` = {Principled input name: value}.
"""

from ._graph import Graph
from .. import geometry as _geometry

AUTHORED_UNIT_M = 0.225


def _hex(pal, i, default):
    return _geometry.parse_color(pal[i] if len(pal) > i else default)


def _plastic_lift(hex_colour):
    """Lift a dark single-colour plastic hex: value x1.7, saturation x1.15, hue 7 degrees toward
    red. Under 4100 K light plus yellow bounce a dark maroon (#5A1F2A) renders brown-orange and
    about a third of the wall's luminance; the lift keeps it maroon."""
    import colorsys

    h = hex_colour.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    hh, ss, vv = colorsys.rgb_to_hsv(r, g, b)
    hh = (hh - 7.0 / 360.0) % 1.0
    r, g, b = colorsys.hsv_to_rgb(hh, min(1.0, ss * 1.15), min(1.0, vv * 1.7))
    return "#%02X%02X%02X" % (round(r * 255), round(g * 255), round(b * 255))



def _int(params, key, default, lo=1, hi=2048):
    return max(lo, min(hi, int(round(float(params.get(key, default))))))


# ---- builders ---------------------------------------------------------------------------------
# Each returns dict(color, rough, metal, height, bump, extra): sockets or floats; bump = Distance
# in authored units; extra = {Principled input name: value}.
def _wallpaper(g, u, v, p, pal, spt):
    base, pat = _hex(pal, 0, "#E4D79B"), _hex(pal, 1, "#CDB972")
    n = _int(p, "repeat", 4, 1, 64)
    contrast = float(p.get("contrast", 0.7))
    motif = p.get("motif", "stripes")

    def stripes(coord):
        s = g.math("FRACT", coord)
        d = g.math("ABSOLUTE", g.math("SUBTRACT", s, 0.5))
        wide = g.rng(d, 0.17, 0.12)
        edge = g.math("MINIMUM", s, g.math("SUBTRACT", 1.0, s))
        thin = g.math("MULTIPLY", g.rng(edge, 0.022, 0.012), 0.55)
        return g.math("MAXIMUM", wide, thin)

    if motif == "chevron":
        # vertical columns (n per UV unit) of stacked chevrons: inside each column a ribbon
        # zig-zags left/right (triangle wave of v with an INTEGER number of rows), drawn as a
        # nested pair of lines plus a faint centre fill; thin pale dividers separate columns.
        rows = _int(p, "rows", 6, 1, 32)
        cu = g.math("FRACT", g.math("MULTIPLY", u, n))
        tri = g.math("PINGPONG", g.math("MULTIPLY", v, rows), 0.5)  # 0..0.5, period 1/rows
        zig = g.math("MULTIPLY", g.math("SUBTRACT", tri, 0.25), 0.55)
        off = g.math("ABSOLUTE", g.math("SUBTRACT", g.math("SUBTRACT", cu, 0.5), zig))
        line1 = g.rng(g.math("ABSOLUTE", g.math("SUBTRACT", off, 0.12)), 0.07, 0.035)
        line2 = g.rng(g.math("ABSOLUTE", g.math("SUBTRACT", off, 0.26)), 0.06, 0.03)
        fill = g.math("MULTIPLY", g.rng(off, 0.14, 0.06), 0.45)
        edge = g.math("MINIMUM", cu, g.math("SUBTRACT", 1.0, cu))
        div = g.math("MULTIPLY", g.rng(edge, 0.03, 0.01), 0.6)
        mask = g.math("MAXIMUM", g.math("MAXIMUM", line1, line2), g.math("MAXIMUM", fill, div))
    elif motif == "damask_dots":
        du = g.math("SUBTRACT", g.math("FRACT", g.math("MULTIPLY", u, n)), 0.5)
        dv = g.math("SUBTRACT", g.math("FRACT", g.math("MULTIPLY", v, n)), 0.5)
        u2 = g.math("SUBTRACT", g.math("FRACT", g.math("ADD", g.math("MULTIPLY", u, n), 0.5)), 0.5)
        v2 = g.math("SUBTRACT", g.math("FRACT", g.math("ADD", g.math("MULTIPLY", v, n), 0.5)), 0.5)
        d1 = g.math("SQRT", g.math("ADD", g.math("POWER", du, 2.0), g.math("POWER", dv, 2.0)))
        d2 = g.math("SQRT", g.math("ADD", g.math("POWER", u2, 2.0), g.math("POWER", v2, 2.0)))
        # small dots on a diamond (offset) lattice, ~0.09 of the cell radius
        mask = g.rng(g.math("MINIMUM", d1, d2), 0.12, 0.07)
    else:
        mask = stripes(g.math("MULTIPLY", u, n))

    color = g.mixc(g.math("MULTIPLY", mask, contrast), base, pat)
    mott = g.noise(u, v, 6, seed=2, detail=3.0)
    color = g.tint(color, g.math("MULTIPLY", g.rng(mott, 0.35, 0.65), float(p.get("mottle", 0.5))), (0.9,) * 3)
    fibre = g.noise(u, v, 300, seed=3, detail=1.0)
    fine = g.noise(u, v, 48, seed=4, detail=2.0)
    f = float(p.get("fibre", 1.0))
    height = g.math("ADD", g.math("MULTIPLY", fibre, 0.55 * f), g.math("MULTIPLY", fine, 0.25 * f))
    height = g.math("ADD", height, g.math("MULTIPLY", mask, 0.12))
    rough = g.mixf(g.rng(mott, 0.3, 0.7), 0.82, 0.93)
    return dict(color=color, rough=rough, metal=0.0, height=height, bump=0.012,
                extra={"Specular IOR Level": 0.25})


def _carpet(g, u, v, p, pal, spt):
    base, pat = _hex(pal, 0, "#A39A74"), _hex(pal, 1, "#85795A")
    loops = _int(p, "loops", max(32, min(128, round(spt * 10))), 16, 256)
    dist, cell = g.voronoi(u, v, loops, seed=1)
    loop = g.rng(dist, 0.85, 0.05)
    fibre = g.noise(u, v, loops * 4, seed=5, detail=0.0)
    mott = g.noise(u, v, 5, seed=6, detail=3.0)
    color = g.mixc(g.math("MULTIPLY", g.rng(mott, 0.3, 0.7), float(p.get("mottle", 0.5))), base, pat)
    sk = float(p.get("speckle", 1.0))  # colour-map loop shading / per-loop variation (high frequency)
    color = g.tint(color, g.math("MULTIPLY", g.math("SUBTRACT", 1.0, loop), 0.12 * sk), (0.7,) * 3)
    color = g.tint(color, g.math("MULTIPLY", cell, 0.05 * sk), (0.85,) * 3)
    pile = float(p.get("pile", 1.0))
    height = g.math("ADD", g.math("MULTIPLY", loop, 0.75 * pile), g.math("MULTIPLY", fibre, 0.1 * pile))
    return dict(color=color, rough=0.93, metal=0.0, height=height, bump=0.012,
                extra={"Sheen Weight": 0.35, "Sheen Roughness": 0.6, "Specular IOR Level": 0.1})


def _ceiling(g, u, v, p, pal, spt):
    base, pat = _hex(pal, 0, "#E2DFCF"), _hex(pal, 1, "#B0AC96")
    t = _int(p, "tiles", 1, 1, 16)
    gw = float(p.get("groove", 0.025))
    fis = float(p.get("fissures", 1.0))
    edge = g.tile_edge(u, v, t)
    groove = g.rng(edge, gw, 0.0)
    # fissures: thin dark worms along the iso-line noise == 0.5 (ridged noise)
    worm = g.noise(u, v, 11 * t, seed=7, detail=3.0)
    ridge = g.rng(g.math("ABSOLUTE", g.math("SUBTRACT", worm, 0.5)), 0.0, 0.012)
    worm_m = g.math("SUBTRACT", 1.0, ridge)
    # pinholes: sparse voronoi cells with a small dark hole at the centre
    dist, cell = g.voronoi(u, v, 36 * t, seed=8)
    holes = g.math("MULTIPLY", g.rng(dist, 0.2, 0.11), g.math("GREATER_THAN", cell, 0.55))
    speck = g.noise(u, v, 160, seed=9, detail=1.0)
    color = g.mixc(g.math("MULTIPLY", worm_m, 0.4 * fis), base, pat)
    color = g.tint(color, g.math("MULTIPLY", holes, 0.8 * fis), (0.55,) * 3)
    color = g.tint(color, g.math("MULTIPLY", groove, 0.7), (0.55,) * 3)
    color = g.tint(color, g.math("MULTIPLY", g.rng(speck, 0.4, 0.8), 0.5), (0.9,) * 3)
    height = g.math("SUBTRACT", g.math("MULTIPLY", speck, 0.15), g.math("MULTIPLY", groove, 1.0))
    height = g.math("SUBTRACT", height, g.math("MULTIPLY", holes, 0.9 * fis))
    height = g.math("SUBTRACT", height, g.math("MULTIPLY", worm_m, 0.25 * fis))
    return dict(color=color, rough=0.92, metal=0.0, height=height, bump=0.05,
                extra={"Specular IOR Level": 0.15})


def _drywall(g, u, v, p, pal, spt):
    if float(p.get("coat", 0)) > 0 and len(pal) == 1:
        pal = [_plastic_lift(pal[0])]  # single-colour moulded plastic: survives warm light + bounce
    base = _hex(pal, 0, "#D8D2C0")
    pat = _hex(pal, 1, "#C4BCA6") if len(pal) > 1 else tuple(c * 0.8 for c in base)
    mott = g.noise(u, v, 4, seed=10, detail=3.0)
    peel = g.noise(u, v, 90, seed=11, detail=2.0)
    big = g.noise(u, v, 24, seed=12, detail=2.0)
    color = g.mixc(g.math("MULTIPLY", g.rng(mott, 0.35, 0.65), 0.6), base, pat)
    s = float(p.get("peel", 1.0))
    height = g.math("ADD", g.math("MULTIPLY", peel, 0.6 * s), g.math("MULTIPLY", big, 0.3 * s))
    gloss = float(p.get("gloss", 0.45))
    rough = g.mixf(g.rng(big, 0.35, 0.65), gloss - 0.05, gloss + 0.1)
    extra = {"Specular IOR Level": 0.5 if float(p.get("coat", 0)) > 0 else 0.4}
    if float(p.get("coat", 0)) > 0:  # moulded plastic: soft broad clearcoat highlight
        extra["Coat Weight"] = float(p["coat"])
        extra["Coat Roughness"] = 0.35
    return dict(color=color, rough=rough, metal=0.0, height=height, bump=0.012, extra=extra)


def _concrete(g, u, v, p, pal, spt):
    base, pat = _hex(pal, 0, "#8E8C86"), _hex(pal, 1, "#686660")
    k = float(p.get("mottle", 1.0))
    large = g.noise(u, v, 5, seed=13, detail=4.0)
    mid = g.noise(u, v, 26, seed=14, detail=3.0)
    fine = g.noise(u, v, 130, seed=15, detail=2.0)
    dist, cell = g.voronoi(u, v, 48, seed=16)
    pores = g.math("MULTIPLY", g.rng(dist, 0.16, 0.06), g.math("GREATER_THAN", cell, 0.6))
    pk = float(p.get("pores", 1.0))
    color = g.mixc(g.math("MULTIPLY", g.rng(large, 0.3, 0.7), 0.7 * k), base, pat)
    color = g.tint(color, g.math("MULTIPLY", g.rng(mid, 0.35, 0.65), 0.35 * k), (0.8,) * 3)
    color = g.tint(color, g.math("MULTIPLY", pores, 0.7 * pk), (0.5,) * 3)
    height = g.math("ADD", g.math("MULTIPLY", mid, 0.5), g.math("MULTIPLY", fine, 0.4))
    height = g.math("SUBTRACT", height, g.math("MULTIPLY", pores, 0.8 * pk))
    rough = g.mixf(g.rng(mid, 0.3, 0.7), float(p.get("roughness", 0.85)) - 0.08,
                   float(p.get("roughness", 0.85)) + 0.1)
    return dict(color=color, rough=rough, metal=0.0, height=height, bump=0.03,
                extra={"Specular IOR Level": 0.3})


def _ceramic(g, u, v, p, pal, spt):
    base, grout_c = _hex(pal, 0, "#E8E6DF"), _hex(pal, 1, "#8A877D")
    t = _int(p, "tiles", 4, 1, 32)
    gw = float(p.get("grout", 0.03))
    edge = g.tile_edge(u, v, t)
    grout = g.rng(edge, gw, gw * 0.5)
    ia = g.math("FLOOR", g.math("MULTIPLY", u, t))
    ib = g.math("FLOOR", g.math("MULTIPLY", v, t))
    h = g.math("FRACT", g.math("MULTIPLY", g.math("SINE", g.math("ADD", g.math("MULTIPLY", ia, 12.9898),
               g.math("MULTIPLY", ib, 78.233))), 43758.5453))
    color = g.tint(base, g.math("MULTIPLY", h, 0.12), (0.8,) * 3)
    wave = g.noise(u, v, 3, seed=17, detail=1.0)
    color = g.tint(color, g.math("MULTIPLY", g.rng(wave, 0.35, 0.65), 0.1), (0.85,) * 3)
    grain = g.noise(u, v, 140, seed=18, detail=1.0)
    color = g.mixc(grout, color, grout_c)
    height = g.math("ADD", g.math("MULTIPLY", wave, 0.15), g.math("MULTIPLY", grain, 0.06))
    height = g.math("SUBTRACT", height, g.math("MULTIPLY", grout, 0.9))
    rough = g.mixf(grout, g.math("ADD", float(p.get("gloss", 0.12)), g.math("MULTIPLY", grain, 0.06)), 0.85)
    return dict(color=color, rough=rough, metal=0.0, height=height, bump=0.04,
                extra={"Specular IOR Level": 0.7})


def _metal(g, u, v, p, pal, spt):
    base = _hex(pal, 0, "#B9BBBD")
    k = float(p.get("streak", 1.0))
    fv = max(64, min(600, int(spt * 60)))
    s1 = g.noise(u, v, 2, fv, seed=19, detail=2.0)
    s2 = g.noise(u, v, 3, fv * 2, seed=20, detail=1.0)
    s3 = g.noise(u, v, 6, 20, seed=21, detail=2.0)
    r0 = float(p.get("roughness", 0.32))
    rough = g.math("ADD", r0, g.math("MULTIPLY", g.math("SUBTRACT", s1, 0.5), 0.55 * k))
    rough = g.math("ADD", rough, g.math("MULTIPLY", g.math("SUBTRACT", s2, 0.5), 0.2 * k))
    color = g.tint(base, g.math("MULTIPLY", g.rng(s3, 0.3, 0.7), 0.25), (0.8,) * 3)
    color = g.tint(color, g.math("MULTIPLY", g.rng(s1, 0.4, 0.6), 0.1 * k), (0.9,) * 3)
    height = g.math("ADD", g.math("MULTIPLY", s2, 0.6 * k), g.math("MULTIPLY", s1, 0.3 * k))
    return dict(color=color, rough=rough, metal=1.0, height=height, bump=0.004, extra={})


def _wet_concrete(g, u, v, p, pal, spt):
    """Damp concrete: the concrete graph plus tile-scale damp micro-variation (darker, lower
    roughness patches). The puddles themselves are NOT baked: stage.py applies a world-space
    puddle mask (params `puddles`, `puddleScale`) so they never repeat."""
    r = _concrete(g, u, v, p, pal, spt)
    damp = g.noise(u, v, 7, seed=41, detail=3.0)
    fine = g.noise(u, v, 60, seed=42, detail=2.0)
    wet = g.rng(damp, 0.4, 0.62)
    color = g.tint(r["color"], g.math("MULTIPLY", wet, 0.35), (0.62,) * 3)
    color = g.tint(color, g.math("MULTIPLY", g.rng(fine, 0.4, 0.7), 0.1), (0.85,) * 3)
    rough = g.mixf(wet, r["rough"], g.math("MULTIPLY", g.math("ADD", g.math("MULTIPLY", fine, 0.2), 0.3), 1.0))
    r.update(color=color, rough=rough)
    r["extra"] = {"Specular IOR Level": 0.5}
    return r


def _wood_planks(g, u, v, p, pal, spt):
    base, pat = _hex(pal, 0, "#B98F55"), _hex(pal, 1, "#8E6A3A")
    n = _int(p, "planks", 4, 1, 32)
    k = float(p.get("grain", 1.0))
    ia = g.math("FLOOR", g.math("MULTIPLY", v, n))
    lv = g.math("FRACT", g.math("MULTIPLY", v, n))
    h = g.math("FRACT", g.math("MULTIPLY", g.math("SINE", g.math("MULTIPLY", g.math("ADD", ia, 1.0), 12.9898)), 43758.5453))
    h2 = g.math("FRACT", g.math("MULTIPLY", g.math("SINE", g.math("MULTIPLY", g.math("ADD", ia, 1.0), 78.233)), 12345.6789))
    # grain runs along U: long in u, fine across v (anisotropic torus noise)
    gr1 = g.noise(u, v, 2, n * 10, seed=51, detail=2.0)
    gr2 = g.noise(u, v, 3, n * 28, seed=52, detail=1.0)
    gr = g.math("ADD", g.math("MULTIPLY", gr1, 0.7), g.math("MULTIPLY", gr2, 0.3))
    color = g.mixc(g.math("MULTIPLY", g.rng(gr, 0.35, 0.65), 0.75 * min(1.0, k)), base, pat)
    color = g.tint(color, g.math("MULTIPLY", h, 0.18), (0.78,) * 3)  # board-to-board tone
    # seams between boards (along U) and one staggered butt joint per board per tile
    edge = g.math("MINIMUM", lv, g.math("SUBTRACT", 1.0, lv))
    seam = g.rng(edge, 0.035, 0.012)
    ju = g.math("ABSOLUTE", g.math("SUBTRACT", g.math("FRACT", g.math("SUBTRACT", u, h2)), 0.5))
    joint = g.math("MULTIPLY", g.rng(g.math("SUBTRACT", 0.5, ju), 0.008, 0.002), 0.9)
    seam = g.math("MAXIMUM", seam, joint)
    # sparse knots: a few voronoi cells carry a dark ring with a darker core
    dist, cell = g.voronoi(u, v, 6, seed=53)
    knot = g.math("MULTIPLY", g.rng(dist, 0.2, 0.06), g.math("GREATER_THAN", cell, 0.9))
    ring = g.math("MULTIPLY", g.rng(dist, 0.34, 0.15), g.math("GREATER_THAN", cell, 0.9))
    color = g.tint(color, g.math("MULTIPLY", ring, 0.35), (0.7, 0.62, 0.5))
    color = g.tint(color, g.math("MULTIPLY", knot, 0.8), (0.4, 0.3, 0.2))
    color = g.tint(color, g.math("MULTIPLY", seam, 0.85), (0.3, 0.24, 0.16))
    rough = g.math("ADD", 0.62, g.math("MULTIPLY", g.math("SUBTRACT", g.noise(u, v, 3, n * 5, seed=54), 0.5), 0.25 * k))
    height = g.math("ADD", g.math("MULTIPLY", gr2, 0.35 * k), g.math("MULTIPLY", gr1, 0.2 * k))
    height = g.math("SUBTRACT", height, g.math("MULTIPLY", seam, 0.9))
    return dict(color=color, rough=rough, metal=0.0, height=height, bump=0.02,
                extra={"Specular IOR Level": 0.35})


_BUILDERS = {
    "wallpaper_pattern": _wallpaper,
    "carpet_loop": _carpet,
    "ceiling_tile": _ceiling,
    "drywall_paint": _drywall,
    "concrete": _concrete,
    "ceramic_tile": _ceramic,
    "metal_brushed": _metal,
    "wet_concrete": _wet_concrete,
    "wood_planks": _wood_planks,
}



# ---- wear -------------------------------------------------------------------------------------
def _apply_wear(g, u, v, color, wear):
    stain = max(0.0, min(1.0, float(wear.get("stain", 0.0))))
    grime = max(0.0, min(1.0, float(wear.get("grime", 0.0))))
    yel = max(0.0, min(1.0, float(wear.get("yellowing", 0.0))))
    if stain > 0:
        n = g.noise(u, v, 3, seed=31, detail=4.0, rough=0.55)
        thr = 0.60 - 0.1 * stain
        core = g.rng(n, thr, thr + 0.07)
        inner = g.rng(n, thr + 0.02, thr + 0.09)
        rim = g.math("MULTIPLY", g.rng(n, thr - 0.025, thr + 0.005), g.math("SUBTRACT", 1.0, inner))
        sk = min(1.0, stain * 1.4)
        color = g.tint(color, g.math("MULTIPLY", core, 0.8 * sk), (0.62, 0.48, 0.28))
        color = g.tint(color, g.math("MULTIPLY", rim, 0.85 * sk), (0.45, 0.34, 0.2))
    if grime > 0:
        if wear.get("grime_world"):
            d = g.math("MAXIMUM", v, 0.0)
        else:
            fv = g.math("FRACT", v)
            d = g.math("MINIMUM", fv, g.math("SUBTRACT", 1.0, fv))
        drip = g.noise(u, v, 26, 3, seed=32, detail=2.0)
        patch = g.noise(u, v, 9, seed=33, detail=3.0)
        d = g.math("ADD", d, g.math("MULTIPLY", g.math("SUBTRACT", drip, 0.5), 0.55))
        d = g.math("ADD", d, g.math("MULTIPLY", g.math("SUBTRACT", patch, 0.5), 0.3))
        band = g.rng(d, 0.3, 0.0)
        color = g.tint(color, g.math("MULTIPLY", band, 0.85 * grime), (0.32, 0.29, 0.25))
    if yel > 0:
        ny = g.noise(u, v, 4, seed=34, detail=2.0)
        f = g.math("MULTIPLY", g.mixf(g.rng(ny, 0.3, 0.7), 0.55, 1.0), yel)
        color = g.tint(color, g.math("MULTIPLY", f, 0.9), (0.94, 0.97, 0.74))
    return color




# ---- build ------------------------------------------------------------------------------------
def build_surface(builder, name, params, palette, wear, tile_size_m):
    """Build a tileable procedural PBR material (see the module docstring).

    ``params`` / ``palette`` / ``wear`` are validated by :func:`realism_kit.materials.build`.
    The material gets the custom properties ``tile_size_m``, ``tile_size_units`` (the bake plane
    and world-UV size), ``builder`` and ``params`` (JSON).
    """
    import json

    import bpy

    from .. import units

    fn = _BUILDERS[builder]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    g = Graph(nt)
    tc = g.new("ShaderNodeTexCoord")
    sep = g.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs[0])
    u, v = sep.outputs["X"], sep.outputs["Y"]

    spt = round(float(tile_size_m) / AUTHORED_UNIT_M, 9)  # tile size in authored units
    r = fn(g, u, v, params, palette, spt)
    color = _apply_wear(g, u, v, r["color"], wear)

    bsdf = g.new("ShaderNodeBsdfPrincipled")
    out = g.new("ShaderNodeOutputMaterial")
    g.put(bsdf.inputs["Base Color"], color)
    g.put(bsdf.inputs["Roughness"], r["rough"])
    g.put(bsdf.inputs["Metallic"], r["metal"])
    for key, val in r["extra"].items():
        bsdf.inputs[key].default_value = val
    bump = g.new("ShaderNodeBump")
    g.put(bump.inputs["Height"], r["height"])
    bump.inputs["Distance"].default_value = units.m(r["bump"] * AUTHORED_UNIT_M)
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    mat["tile_size_m"] = float(tile_size_m)
    mat["tile_size_units"] = units.m(float(tile_size_m))
    mat["builder"] = builder
    mat["params"] = json.dumps(params, sort_keys=True)
    return mat
