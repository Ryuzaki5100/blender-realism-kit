"""units: the single unit-scale value of a project.

A project file ``realism.project.json`` declares how many metres one modelling unit is::

    {
      "name": "my-game",
      "metresPerUnit": 0.225,
      "unitName": "unit",
      "engine": "generic",
      "paths": {"textures": "build/textures", "exports": "build/exports"}
    }

``metresPerUnit`` may instead be a reference to a value kept elsewhere (so the game's own config
stays the only copy)::

    "metresPerUnit": {"file": "config/scale.json", "key": "metresPerStud"}

``file`` is relative to the project file; ``key`` may be dotted (``"scale.metresPerStud"``). The
value is read each time the project is loaded (:func:`reload`/:func:`reset` pick up an edit).

Levels (optional). One project can hold several levels whose architecture should feel larger or
smaller against the player. ``metresPerUnit`` stays the project default; ``levels`` overrides it per
level, either as an explicit map or as a pattern reference into the game's own level configs::

    "levels": {"level-1": {"metresPerUnit": 0.3}}
    "levels": {"file": "config/levels/{level}/level.json", "key": "scale.metresPerStud",
               "fallback": "default"}

A level with no entry, a missing level file or a missing key falls back to the project default
(``fallback`` may only be ``"default"``); a value that is present but not a positive number is an
error. The level is chosen by ``units.load_project(level=...)`` / ``units.m(x, level=...)``, else
``units.set_level()``, else the environment variable ``REALISM_LEVEL`` (``rk --level <id>`` sets
it), else ``units.hint_level()`` (the element spec's ``level``), else none (the default).

The file is found, in order, by the environment variable ``REALISM_PROJECT`` (a file path), or by
walking up from the current working directory. Everything built through the kit converts through
:func:`m` and :func:`to_metres`; changing ``metresPerUnit`` in this one file rescales it all.

Blender itself is left at its default unit scale (1 Blender unit = 1 project unit); only the kit's
own helpers interpret a unit as ``metresPerUnit`` metres.
"""

import json
import os

PROJECT_FILENAME = "realism.project.json"
ENV_VAR = "REALISM_PROJECT"
LEVEL_ENV_VAR = "REALISM_LEVEL"
REQUIRED_KEYS = ("name", "metresPerUnit", "unitName", "engine", "paths")


class ProjectError(ValueError):
    """The project file is missing or invalid; the message says what to fix."""


_project = None
_level = None  # explicit, set_level()
_hint = None  # fallback, hint_level()


def find_project_file(start=None):
    """Path of the project file: ``$REALISM_PROJECT``, else the nearest one at or above ``start``
    (default: the current working directory). None when there is none."""
    env = os.environ.get(ENV_VAR)
    if env:
        if not os.path.isfile(env):
            raise ProjectError("%s=%r is not a file" % (ENV_VAR, env))
        return os.path.abspath(env)
    here = os.path.abspath(start or os.getcwd())
    while True:
        cand = os.path.join(here, PROJECT_FILENAME)
        if os.path.isfile(cand):
            return cand
        parent = os.path.dirname(here)
        if parent == here:
            return None
        here = parent


def resolve_reference(ref, base_dir, source="<dict>", missing=None, positive=True):
    """Value of a ``{"file": ..., "key": ...}`` reference (file relative to ``base_dir``). With
    ``missing`` given (a sentinel), a missing file or key returns it instead of raising."""
    if (
        not isinstance(ref, dict)
        or not isinstance(ref.get("file"), str)
        or not ref.get("file")
        or not isinstance(ref.get("key"), str)
        or not ref.get("key")
    ):
        raise ProjectError(
            '%s: metresPerUnit must be a positive number or {"file": "<path>", "key": "<key>"}, '
            "got %r" % (source, ref)
        )
    path = os.path.normpath(os.path.join(base_dir, ref["file"]))
    if not os.path.isfile(path):
        if missing is not None:
            return missing
        raise ProjectError(
            "%s: metresPerUnit references %s, which does not exist" % (source, path)
        )
    try:
        with open(path) as fh:
            node = json.load(fh)
    except json.JSONDecodeError as exc:
        raise ProjectError("%s: referenced file %s is not valid JSON (%s)" % (source, path, exc)) from exc
    for part in ref["key"].split("."):
        if not isinstance(node, dict) or part not in node:
            if missing is not None:
                return missing
            raise ProjectError(
                "%s: key %r not found in %s (missing %r)" % (source, ref["key"], path, part)
            )
        node = node[part]
    if positive and (isinstance(node, bool) or not isinstance(node, (int, float)) or not node > 0):
        raise ProjectError(
            "%s: %s key %r must be a positive number (metres per unit), got %r"
            % (source, path, ref["key"], node)
        )
    return float(node)


_NO_VALUE = object()


def _check_scale(value, source, where):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not value > 0:
        raise ProjectError(
            "%s: %s must be a positive number (metres per unit), got %r" % (source, where, value)
        )
    return float(value)


def _check_level_id(level, source):
    if (
        not isinstance(level, str)
        or not level
        or level in (".", "..")
        or any(c in level for c in "/\\\0")
    ):
        raise ProjectError("%s: level must be a plain id such as 'level-0', got %r" % (source, level))


def resolve_level(levels, level, default, base_dir, source="<dict>"):
    """Metres per unit for ``level`` from a project's ``levels`` block; ``default`` when ``level``
    is None, ``levels`` is absent, the level has no entry, or a referenced file or key is missing."""
    if level is None or levels is None:
        return default
    _check_level_id(level, source)
    if not isinstance(levels, dict):
        raise ProjectError("%s: levels must be an object, got %r" % (source, levels))
    if "file" in levels:  # pattern reference
        fallback = levels.get("fallback", "default")
        if fallback != "default":
            raise ProjectError('%s: levels.fallback must be "default", got %r' % (source, fallback))
        pattern = levels["file"]
        if not isinstance(pattern, str) or "{level}" not in pattern:
            raise ProjectError('%s: levels.file must be a path containing "{level}", got %r' % (source, pattern))
        ref = {"file": pattern.replace("{level}", level), "key": levels.get("key")}
        value = resolve_reference(ref, base_dir, source, missing=_NO_VALUE, positive=False)
        if value is _NO_VALUE:
            return default
        return _check_scale(value, source, "levels key %r for level %r" % (ref["key"], level))
    entry = levels.get(level)
    if entry is None:
        return default
    if not isinstance(entry, dict) or "metresPerUnit" not in entry:
        raise ProjectError("%s: levels[%r] must be {\"metresPerUnit\": ...}, got %r" % (source, level, entry))
    value = entry["metresPerUnit"]
    if isinstance(value, dict):
        return resolve_reference(value, base_dir, source)
    return _check_scale(value, source, "levels[%r].metresPerUnit" % level)


def effective_level(level=None):
    """The level in force: ``level``, else set_level(), else $REALISM_LEVEL, else the hint."""
    return level or _level or os.environ.get(LEVEL_ENV_VAR) or _hint or None


def validate(data, source="<dict>", base_dir=None, level=None):
    """Check a project dict; returns it (a copy) or raises :class:`ProjectError`. A
    ``metresPerUnit`` reference is resolved against ``base_dir`` (default: the working directory)."""
    if not isinstance(data, dict):
        raise ProjectError("%s: the project file must contain a JSON object" % source)
    missing = [k for k in REQUIRED_KEYS if k not in data]
    if missing:
        raise ProjectError(
            "%s: missing required key(s) %s (required: %s)"
            % (source, ", ".join(missing), ", ".join(REQUIRED_KEYS))
        )
    scale = data["metresPerUnit"]
    out = dict(data)
    base = base_dir or os.getcwd()
    if isinstance(scale, dict):
        out["metresPerUnitRef"] = dict(scale)
        scale = resolve_reference(scale, base, source)
    if isinstance(scale, bool) or not isinstance(scale, (int, float)) or not scale > 0:
        raise ProjectError(
            "%s: metresPerUnit must be a positive number (metres per modelling unit), got %r"
            % (source, scale)
        )
    for key in ("name", "unitName", "engine"):
        if not isinstance(data[key], str) or not data[key]:
            raise ProjectError("%s: %s must be a non-empty string, got %r" % (source, key, data[key]))
    if not isinstance(data["paths"], dict):
        raise ProjectError("%s: paths must be an object, got %r" % (source, data["paths"]))
    out["metresPerUnit"] = float(scale)
    out["metresPerUnitDefault"] = float(scale)
    lvl = effective_level(level)
    out["level"] = lvl
    out["metresPerUnit"] = resolve_level(data.get("levels"), lvl, float(scale), base, source)
    return out


def load_project(path=None, reload=False, level=None):
    """Load, validate and cache the project. ``path`` overrides discovery. ``level`` selects a
    per-level scale (see the module docstring); absent, the project default applies. The returned
    dict also carries ``_file`` (the file it came from), ``_root`` (its directory), ``level`` (the
    level in force) and ``metresPerUnitDefault``."""
    global _project
    if _project is not None and path is None and not reload:
        want = effective_level(level)
        if _project.get("level") == want:
            return _project
        # same project, another level: re-resolve the scale only
        data = _project["_raw"]
        proj = validate(data, _project["_file"] or "<dict>", _project["_root"], want)
        proj["_file"], proj["_root"], proj["_raw"] = _project["_file"], _project["_root"], data
        _project = proj
        return proj
    file = path or find_project_file()
    if file is None:
        raise ProjectError(
            "no %s found from %r upwards; create one (see examples/%s) or set %s"
            % (PROJECT_FILENAME, os.getcwd(), PROJECT_FILENAME, ENV_VAR)
        )
    try:
        with open(file) as fh:
            data = json.load(fh)
    except json.JSONDecodeError as exc:
        raise ProjectError("%s: not valid JSON (%s)" % (file, exc)) from exc
    proj = validate(data, file, os.path.dirname(os.path.abspath(file)), level)
    proj["_file"] = os.path.abspath(file)
    proj["_root"] = os.path.dirname(proj["_file"])
    proj["_raw"] = data
    _project = proj
    return proj


def use_project(data):
    """Install a project from a dict (no file), e.g. for tests or tools. Returns it."""
    global _project
    proj = validate(data)
    proj["_file"] = None
    proj["_root"] = os.getcwd()
    proj["_raw"] = data
    _project = proj
    return proj


def reset():
    """Forget the cached project and the chosen level (the next call reloads from disk)."""
    global _project, _level, _hint
    _project = None
    _level = None
    _hint = None


def set_level(level):
    """Choose the level whose scale applies from now on (None: back to env / hint / default)."""
    global _level
    _level = level


def hint_level(level):
    """Fallback level (an element spec's ``level``); loses to set_level() and $REALISM_LEVEL."""
    global _hint
    _hint = level


def metres_per_unit(level=None):
    """Metres per unit for ``level`` (default: the level in force, else the project default)."""
    return load_project(level=level)["metresPerUnit"]


def unit_name():
    return load_project()["unitName"]


def m(metres, level=None):
    """Metres -> modelling units. ``m(2.7)`` is 12.0 units at 0.225 m per unit."""
    return metres / metres_per_unit(level)


def to_metres(units, level=None):
    """Modelling units -> metres (inverse of :func:`m`)."""
    return units * metres_per_unit(level)


def vec_m(values):
    """Tuple of metres -> tuple of units."""
    return tuple(m(v) for v in values)


def vec_to_metres(values):
    """Tuple of units -> tuple of metres."""
    return tuple(to_metres(v) for v in values)


def project_path(key, *parts):
    """Absolute path for ``paths[key]`` (relative to the project file's directory), joined with
    ``parts``. Raises :class:`ProjectError` when the key is not declared."""
    proj = load_project()
    if key not in proj["paths"]:
        raise ProjectError("project %r declares no paths.%s" % (proj["name"], key))
    return os.path.normpath(os.path.join(proj["_root"], proj["paths"][key], *parts))
