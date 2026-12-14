"""Parameter schemas of every builder (pure Python: no bpy import, so tools can list them).

A param spec is a dict: ``type`` ("float" | "int" | "enum" | "bool" | "color"), ``default``
(None = computed automatically, see ``doc``), ``min`` / ``max`` (numeric), ``choices`` (enum),
``doc`` (one line). ``describe(builder)`` returns these plus palette, wear and tile defaults.
"""


def _f(default, lo, hi, doc):
    return {"type": "float", "default": default, "min": lo, "max": hi, "doc": doc}


def _i(default, lo, hi, doc):
    return {"type": "int", "default": default, "min": lo, "max": hi, "doc": doc}


WEAR = {
    "stain": _f(0.0, 0.0, 1.0, "large soft-edged brown/dark water blotches with a darker rim"),
    "grime": _f(
        0.0, 0.0, 1.0, "darkening toward V=0 with vertical drip streaks (a band at both ends of a tile)"
    ),
    "yellowing": _f(0.0, 0.0, 1.0, "hue shift toward aged yellow, modulated by low-frequency noise"),
    "grime_world": {
        "type": "bool",
        "default": False,
        "doc": "grime from the true unwrapped V (bottom only; NOT tileable, for unbaked stage use)",
    },
}

_CONCRETE = {
    "roughness": _f(0.85, 0.1, 1.0, "mean roughness"),
    "pores": _f(1.0, 0.0, 4.0, "pore density and strength"),
    "mottle": _f(1.0, 0.0, 4.0, "large-scale colour mottling strength"),
}

# name -> dict(kind, doc, params, palette (default hex per slot), tile_m (default tile size, metres))
SURFACE = {
    "wallpaper_pattern": {
        "doc": "Printed wallpaper: stripes, chevron or damask dots over fibre bump and mottling.",
        "palette": ["#E4D79B", "#CDB972"],
        "tile_m": 2.25,
        "params": {
            "motif": {
                "type": "enum",
                "default": "stripes",
                "choices": ["stripes", "chevron", "damask_dots"],
                "doc": "pattern",
            },
            "repeat": _i(4, 1, 64, "columns / cells per tile (integer so the tile repeats)"),
            "rows": _i(6, 1, 32, "chevron zig-zags per tile"),
            "contrast": _f(0.7, 0.0, 1.5, "pattern colour strength"),
            "fibre": _f(1.0, 0.0, 4.0, "fibre bump strength"),
            "mottle": _f(0.5, 0.0, 2.0, "colour mottling strength"),
        },
    },
    "carpet_loop": {
        "doc": "Loop-pile carpet: voronoi loops, mottling, sheen.",
        "palette": ["#A39A74", "#85795A"],
        "tile_m": 1.35,
        "params": {
            "loops": _i(None, 16, 256, "loop cells per tile; auto = clamp(round(tile_size_m * 44.4), 32, 128)"),
            "mottle": _f(0.5, 0.0, 2.0, "colour mottling"),
            "pile": _f(1.0, 0.0, 4.0, "loop bump strength"),
            "speckle": _f(1.0, 0.0, 4.0, "high-frequency loop shading in the colour map"),
        },
    },
    "ceiling_tile": {
        "doc": "Suspended acoustic ceiling tile: grooves, fissures, pinholes.",
        "palette": ["#E2DFCF", "#B0AC96"],
        "tile_m": 1.926,
        "params": {
            "tiles": _i(1, 1, 16, "tiles per tile (integer)"),
            "groove": _f(0.025, 0.0, 0.2, "groove width (fraction of a tile)"),
            "fissures": _f(1.0, 0.0, 4.0, "fissure and pinhole strength"),
        },
    },
    "drywall_paint": {
        "doc": "Painted drywall: orange peel, soft mottling; coat > 0 reads as moulded plastic.",
        "palette": ["#D8D2C0", "#C4BCA6"],
        "tile_m": 1.8,
        "params": {
            "peel": _f(1.0, 0.0, 4.0, "orange-peel bump strength"),
            "gloss": _f(0.45, 0.05, 1.0, "roughness"),
            "coat": _f(0.0, 0.0, 1.0, "clearcoat weight (> 0: plastic; one-colour palettes are lifted)"),
        },
    },
    "concrete": {
        "doc": "Poured concrete: mottling, pores, fine grain.",
        "palette": ["#8E8C86", "#686660"],
        "tile_m": 1.8,
        "params": dict(_CONCRETE),
    },
    "ceramic_tile": {
        "doc": "Glazed ceramic tile grid with grout and per-tile tone variation.",
        "palette": ["#E8E6DF", "#8A877D"],
        "tile_m": 1.8,
        "params": {
            "tiles": _i(4, 1, 32, "tiles per tile (integer)"),
            "grout": _f(0.03, 0.0, 0.2, "grout width (fraction of a tile)"),
            "gloss": _f(0.12, 0.0, 1.0, "tile roughness"),
        },
    },
    "metal_brushed": {
        "doc": "Brushed metal: anisotropic streaks in roughness and colour.",
        "palette": ["#B9BBBD"],
        "tile_m": 0.9,
        "params": {
            "roughness": _f(0.32, 0.02, 1.0, "mean roughness"),
            "streak": _f(1.0, 0.0, 4.0, "streak strength"),
        },
    },
    "wet_concrete": {
        "doc": "Damp concrete: the concrete graph plus damp micro-variation. Puddles are NOT baked.",
        "palette": ["#8E8C86", "#686660"],
        "tile_m": 1.8,
        "params": dict(
            _CONCRETE,
            puddles=_f(0.35, 0.0, 1.0, "world-space puddle coverage (read by the caller, not the shader)"),
            puddle_scale_m=_f(3.15, 0.1, 50.0, "metres per puddle blob (read by the caller)"),
        ),
    },
    "wood_planks": {
        "doc": "Wood plank floor: boards along U with seams, staggered butt joints, sparse knots.",
        "palette": ["#B98F55", "#8E6A3A"],
        "tile_m": 0.9,
        "params": {
            "planks": _i(4, 1, 32, "boards per tile (integer)"),
            "grain": _f(1.0, 0.0, 4.0, "grain strength"),
        },
    },
}

_GENERIC_PROP = {
    "grain": {"type": "enum", "default": "X", "choices": ["X", "Z"], "doc": "wood/brush direction"},
    "scuff_height_m": _f(0.0, 0.0, 10.0, "height up to which a kick/scuff zone shows (metres; 0 = off)"),
    "dust": _f(0.0, 0.0, 1.0, "grey-beige dust on up-facing surfaces"),
    "rough_scale": _f(1.0, 0.1, 3.0, "multiplier on the builder's roughness (0 / 1 = unchanged)"),
}


def _prop(doc, color, **extra):
    return {
        "doc": doc,
        "palette": [color],
        "tile_m": None,
        "params": dict(_GENERIC_PROP, **extra),
    }


OBJECT = {
    "prop_plastic": _prop(
        "Moulded plastic with scuffs, edge wear and dirt in creases.",
        "#2A2B2C",
        scuff=_f(0.3, 0.0, 2.0, "scuff strength"),
        inner_dark=_f(0.0, 0.0, 1.0, "darken and dull the inside of an open container"),
    ),
    "prop_terracotta": _prop(
        "Fired clay with chalky mineral bloom near the rim.",
        "#B4573A",
        scuff=_f(0.35, 0.0, 2.0, "scuff strength"),
        inner_dark=_f(0.0, 0.0, 1.0, "darken the inside of an open container"),
    ),
    "prop_glass": _prop("Dark glass with smudge film and dust.", "#0A0C0C"),
    "prop_fabric": _prop(
        "Woven fabric with pilling, worn edges, optional stains, fading and quilting.",
        "#3A4640",
        weave_amp=_f(1.0, 0.0, 1.0, "weave strength (lower = calmer panels)"),
        stains=_f(0.0, 0.0, 1.0, "tide-marked blotches"),
        fade=_f(0.0, 0.0, 1.0, "sun/age yellowing"),
        quilt=_f(0.0, 0.0, 2.0, "diamond quilting"),
    ),
    "prop_soil": _prop("Soil: voronoi clods with macro variation.", "#2B2118"),
    "prop_leaf": _prop("Leaf with midrib, veins, brown tips (needs the aux attribute).", "#3E6B34"),
    "prop_cardboard": _prop("Corrugated cardboard: fibre, flute shows on edges, dusty floor line.", "#A47B4F"),
    "prop_tape": _prop("Adhesive tape: glossy, wrinkled, worn edges.", "#C9A877"),
    "prop_paint": _prop(
        "Painted surface with peel and chipped edges; optional cup rings.",
        "#E3DABA",
        rings=_f(0.0, 0.0, 1.0, "cup rings and rubbed patches on a table top"),
        chip=_f(1.0, 0.0, 2.0, "edge chipping (< 1: less wear)"),
    ),
    "prop_wood": _prop(
        "Wood with ring grain, pores, kick-zone scuffs and optional scratches.",
        [0.62, 0.47, 0.31],
        scratch=_f(0.0, 0.0, 1.0, "worn varnish scratches"),
    ),
    "prop_metal": _prop(
        "Brushed metal with scratches, optional oxidation and paint splashes.",
        [0.62, 0.61, 0.58],
        dull=_f(0.0, 0.0, 1.0, "oxidised chalky patches"),
        scratches=_f(0.0, 0.0, 1.0, "scratch strength"),
        paint_spots={"type": "color", "default": None, "doc": "colour of dried paint splashes (off by default)"},
    ),
}
