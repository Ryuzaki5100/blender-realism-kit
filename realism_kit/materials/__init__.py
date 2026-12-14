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

Project builders. A project may add builders without touching the core: every ``*.py`` file in
``projects/<project name>/materials/`` (the project is the ``name`` of ``realism.project.json``) is
imported the first time the registry is asked for a name it does not know, and registers itself with
:func:`register`. ``rk compile-recipe`` writes such a file from a recipe. Project builders appear in
``builders()`` / ``describe()`` / ``build()`` next to the built-in ones; a file that fails to import is
reported by :func:`load_errors` and does not break the registry.
"""

import copy
import importlib.util
import os
import sys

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


_PROJECTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "projects")
_EXTRA = {}  # name -> {"kind", "entry", "build", "source"}
_LOADED = set()
_ERRORS = {}


def register(name, entry, build_fn, kind="surface", source=None, replace=False):
    """Register a project builder. ``entry`` has the shape of the built-in ones (``doc``, ``params``
    with type / default / min / max / doc, ``palette``, and ``tile_m`` for surfaces); ``build_fn(name,
    params, palette, wear, tile_size_m)`` returns the bpy Material (object builders get ``wear`` and
    ``tile_size_m`` as None). The name must not collide with a built-in builder or an alias."""
    if kind not in ("surface", "object"):
        raise ValueError("kind must be 'surface' or 'object', got %r" % (kind,))
    if name in _schemas.SURFACE or name in _schemas.OBJECT or name in ALIASES:
        raise ValueError("%r is a built-in builder name" % name)
    if name in _EXTRA and not replace and _EXTRA[name]["source"] != source:
        raise ValueError("%r is already registered by %s" % (name, _EXTRA[name]["source"]))
    for key in ("doc", "params", "palette"):
        if key not in entry:
            raise ValueError("builder %r: entry lacks %r" % (name, key))
    if kind == "surface" and "tile_m" not in entry:
        raise ValueError("surface builder %r: entry lacks 'tile_m'" % name)
    _EXTRA[name] = {"kind": kind, "entry": entry, "build": build_fn, "source": source}


def unregister(name):
    _EXTRA.pop(name, None)


def reset_project_builders():
    """Forget every project builder and what was loaded (tests, or after editing a project file)."""
    _EXTRA.clear()
    _LOADED.clear()
    _ERRORS.clear()


def load_errors():
    """``{file: message}`` of project builder files that failed to import."""
    return dict(_ERRORS)


def load_project_builders(project=None, projects_dir=None, force=False):
    """Import ``<projects_dir>/<project>/materials/*.py`` (default: the kit's ``projects`` folder and
    the current project's name). Returns the names registered. Safe to call repeatedly."""
    base = projects_dir or _PROJECTS_DIR
    if project is None:
        try:
            from .. import units

            project = units.load_project()["name"]
        except Exception:  # noqa: BLE001 - no project file: nothing to load
            return []
    folder = os.path.join(base, project, "materials")
    key = os.path.abspath(folder)
    if key in _LOADED and not force:
        return []
    _LOADED.add(key)
    before = set(_EXTRA)
    if os.path.isdir(folder):
        for fname in sorted(os.listdir(folder)):
            if not fname.endswith(".py") or fname.startswith("_"):
                continue
            path = os.path.join(folder, fname)
            mod_name = "rk_project_%s_%s" % (project.replace("-", "_"), fname[:-3])
            try:
                spec = importlib.util.spec_from_file_location(mod_name, path)
                mod = importlib.util.module_from_spec(spec)
                sys.modules[mod_name] = mod
                spec.loader.exec_module(mod)
            except Exception as exc:  # noqa: BLE001 - one bad file must not break the registry
                _ERRORS[path] = "%s: %s" % (type(exc).__name__, exc)
                print("realism_kit.materials: could not load %s: %s" % (path, _ERRORS[path]), file=sys.stderr)
    return sorted(set(_EXTRA) - before)


def _known(name):
    return name in _schemas.SURFACE or name in _schemas.OBJECT or name in _EXTRA


def resolve(builder):
    """Canonical builder name for a name or alias; ValueError listing the known names otherwise."""
    name = ALIASES.get(builder, builder)
    if not _known(name):
        load_project_builders()
    if not _known(name):
        raise ValueError("unknown builder %r; known: %s" % (builder, ", ".join(builders())))
    return name


def builders(kind=None):
    """Builder names: ``kind`` = "surface", "object" or None (all), project builders last."""
    load_project_builders()
    extra = [n for n, e in _EXTRA.items() if kind in (None, e["kind"])]
    if kind == "surface":
        return list(_schemas.SURFACE) + extra
    if kind == "object":
        return list(_schemas.OBJECT) + extra
    return list(_schemas.SURFACE) + list(_schemas.OBJECT) + extra


def describe(builder):
    """What a builder takes: a dict with ``name``, ``kind``, ``doc``, ``params`` (name -> spec with
    type, default, min/max or choices, doc), ``palette`` (default colours), ``wear`` (surface only)
    and ``default_tile_size_m`` (surface only)."""
    name = resolve(builder)
    if name in _EXTRA:
        reg = _EXTRA[name]
        surface = reg["kind"] == "surface"
        entry = reg["entry"]
    else:
        reg = None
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
    if reg is not None:
        out["project_builder"] = reg["source"]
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
    if canonical in _EXTRA:
        reg = _EXTRA[canonical]
        checked = _check(reg["entry"]["params"], params, "param", canonical)
        if reg["kind"] == "object":
            if wear:
                raise ValueError("%s: object builders take no wear (use params)" % canonical)
            return reg["build"](name, checked, palette, None, None)
        wear_checked = _check(_schemas.WEAR, wear, "wear", canonical)
        tile = reg["entry"]["tile_m"] if tile_size_m is None else float(tile_size_m)
        if not tile > 0:
            raise ValueError("tile_size_m must be positive, got %r" % (tile_size_m,))
        mat = reg["build"](name, checked, palette, wear_checked, tile)
        _stamp(mat, canonical, checked, tile)
        return mat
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


def _stamp(mat, builder, params, tile_m):
    """Custom properties every surface material carries (``bake`` and ``sample`` read them)."""
    import json

    from .. import units

    if "tile_size_m" not in mat:
        mat["tile_size_m"] = float(tile_m)
        mat["tile_size_units"] = units.m(float(tile_m))
    mat["builder"] = builder
    mat["params"] = json.dumps(params, sort_keys=True)
