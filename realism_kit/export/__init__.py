"""export: engine profiles (data) and FBX export with the scale handled from the project's units.

    from realism_kit import export
    export.engines()                       # ["roblox"]
    profile = export.load_engine("roblox")
    export.export_fbx("out/crate.fbx", objs, engine="roblox")
"""

import json
import os

from .fbx import export_fbx, global_scale  # noqa: F401

ENGINE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "engines")


def engines():
    """Names of the bundled engine profiles."""
    return sorted(f[:-5] for f in os.listdir(ENGINE_DIR) if f.endswith(".json"))


def load_engine(name):
    """Engine profile dict: a bundled name, or a path to a JSON file."""
    path = name if os.path.isfile(str(name)) else os.path.join(ENGINE_DIR, "%s.json" % name)
    if not os.path.isfile(path):
        raise ValueError("unknown engine %r; bundled: %s" % (name, ", ".join(engines())))
    with open(path) as fh:
        return json.load(fh)
