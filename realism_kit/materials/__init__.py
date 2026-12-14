"""materials: a registry of procedural PBR material builders.

    from realism_kit import materials
    mat = materials.build("carpet_loop", "carpet", {"pile": 1.2}, palette=["#A39A74", "#85795A"],
                          wear={"stain": 0.2}, tile_size_m=1.35)
    materials.builders()               # every name
    materials.describe("carpet_loop")  # params with defaults and ranges, palette, wear, tile size

Two families:

* surface builders (``wallpaper_pattern``, ``carpet_loop``, ``ceiling_tile``, ``drywall_paint``,
  ``concrete``, ``ceramic_tile``, ``metal_brushed``, ``wet_concrete``, ``wood_planks``): tileable,
  UV-driven, 1 UV unit = ``tile_size_m`` metres. Palette: sRGB hex strings, [0] base, [1] pattern.
* object builders (``prop_plastic``, ``prop_wood``, ``prop_metal``, ...): Object-space, for baking
  onto one atlas. ``palette[0]`` is the base colour; ``tile_size_m`` is ignored.

Short aliases: ``wallpaper``, ``carpet``, ``ceiling``, ``drywall``, ``ceramic``, ``metal``,
``wood``.
"""

import copy

from . import _schemas

ALIASES = {
    "wallpaper": "wallpaper_pattern",
    "carpet": "carpet_loop",
    "ceiling": "ceiling_tile",
    "drywall": "drywall_paint",
    "ceramic": "ceramic_tile",
    "metal": "metal_brushed",
    "wood": "wood_planks",
}


def resolve(builder):
    """Canonical builder name for a name or alias; ValueError listing the known names otherwise."""
    name = ALIASES.get(builder, builder)
    if name not in _schemas.SURFACE and name not in _schemas.OBJECT:
        raise ValueError("unknown builder %r; known: %s" % (builder, ", ".join(builders())))
    return name


def builders(kind=None):
    """Builder names: ``kind`` = "surface", "object" or None (all)."""
    if kind == "surface":
        return list(_schemas.SURFACE)
    if kind == "object":
        return list(_schemas.OBJECT)
    return list(_schemas.SURFACE) + list(_schemas.OBJECT)


def describe(builder):
    """What a builder takes: a dict with ``name``, ``kind``, ``doc``, ``params`` (name -> spec with
    type, default, min/max or choices, doc), ``palette`` (default colours), ``wear`` (surface only)
    and ``default_tile_size_m`` (surface only)."""
    name = resolve(builder)
    surface = name in _schemas.SURFACE
    entry = _schemas.SURFACE[name] if surface else _schemas.OBJECT[name]
    out = {
        "name": name,
        "kind": "surface" if surface else "object",
        "doc": entry["doc"],
        "params": copy.deepcopy(entry["params"]),
        "palette": list(entry["palette"]),
    }
    if surface:
        out["wear"] = copy.deepcopy(_schemas.WEAR)
        out["default_tile_size_m"] = entry["tile_m"]
    return out


def _check(spec_map, given, what, builder):
    """Reject unknown keys and out-of-range values; returns a plain dict copy."""
    given = dict(given or {})
    for key, val in given.items():
        if key not in spec_map:
            raise ValueError(
                "%s: unknown %s %r; known: %s" % (builder, what, key, ", ".join(sorted(spec_map)))
            )
        spec = spec_map[key]
        kind = spec["type"]
        if kind in ("float", "int"):
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                raise ValueError("%s: %s %r must be a number, got %r" % (builder, what, key, val))
            if not spec["min"] <= val <= spec["max"]:
                raise ValueError(
                    "%s: %s %r = %r outside [%s, %s]"
                    % (builder, what, key, val, spec["min"], spec["max"])
                )
        elif kind == "enum" and val not in spec["choices"]:
            raise ValueError(
                "%s: %s %r = %r not one of %s" % (builder, what, key, val, spec["choices"])
            )
        elif kind == "bool" and not isinstance(val, bool):
            raise ValueError("%s: %s %r must be true/false, got %r" % (builder, what, key, val))
    return given


def build(builder, name, params=None, palette=None, wear=None, tile_size_m=None):
    """Build a material (see the module docstring). ``tile_size_m`` defaults to the builder's
    ``default_tile_size_m``. Returns the bpy Material; surface materials carry the custom
    properties ``tile_size_m``, ``tile_size_units``, ``builder`` and ``params``."""
    canonical = resolve(builder)
    palette = list(palette or [])
    if not 0 <= len(palette) <= 5:
        raise ValueError("palette takes 1-5 colours")
    if canonical in _schemas.OBJECT:
        if wear:
            raise ValueError("%s: object builders take no wear (use params)" % canonical)
        from . import prop

        checked = _check(_schemas.OBJECT[canonical]["params"], params, "param", canonical)
        return prop.build_prop(canonical, name, checked, palette)
    from . import surface

    entry = _schemas.SURFACE[canonical]
    checked = _check(entry["params"], params, "param", canonical)
    wear_checked = _check(_schemas.WEAR, wear, "wear", canonical)
    tile = entry["tile_m"] if tile_size_m is None else float(tile_size_m)
    if not tile > 0:
        raise ValueError("tile_size_m must be positive, got %r" % (tile_size_m,))
    return surface.build_surface(canonical, name, checked, palette, wear_checked, tile)
