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
REQUIRED_KEYS = ("name", "metresPerUnit", "unitName", "engine", "paths")


class ProjectError(ValueError):
    """The project file is missing or invalid; the message says what to fix."""


_project = None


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


def resolve_reference(ref, base_dir, source="<dict>"):
    """Value of a ``{"file": ..., "key": ...}`` reference (file relative to ``base_dir``)."""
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
            raise ProjectError(
                "%s: key %r not found in %s (missing %r)" % (source, ref["key"], path, part)
            )
        node = node[part]
    if isinstance(node, bool) or not isinstance(node, (int, float)) or not node > 0:
        raise ProjectError(
            "%s: %s key %r must be a positive number (metres per unit), got %r"
            % (source, path, ref["key"], node)
        )
    return float(node)


def validate(data, source="<dict>", base_dir=None):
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
    if isinstance(scale, dict):
        out["metresPerUnitRef"] = dict(scale)
        scale = resolve_reference(scale, base_dir or os.getcwd(), source)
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
    return out


def load_project(path=None, reload=False):
    """Load, validate and cache the project. ``path`` overrides discovery. The returned dict also
    carries ``_file`` (the file it came from) and ``_root`` (its directory)."""
    global _project
    if _project is not None and path is None and not reload:
        return _project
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
    proj = validate(data, file, os.path.dirname(os.path.abspath(file)))
    proj["_file"] = os.path.abspath(file)
    proj["_root"] = os.path.dirname(proj["_file"])
    _project = proj
    return proj


def use_project(data):
    """Install a project from a dict (no file), e.g. for tests or tools. Returns it."""
    global _project
    proj = validate(data)
    proj["_file"] = None
    proj["_root"] = os.getcwd()
    _project = proj
    return proj


def reset():
    """Forget the cached project (the next call reloads from disk)."""
    global _project
    _project = None


def metres_per_unit():
    return load_project()["metresPerUnit"]


def unit_name():
    return load_project()["unitName"]


def m(metres):
    """Metres -> modelling units. ``m(2.7)`` is 12.0 units at 0.225 m per unit."""
    return metres / metres_per_unit()


def to_metres(units):
    """Modelling units -> metres (inverse of :func:`m`)."""
    return units * metres_per_unit()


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
