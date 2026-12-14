"""Shared helpers for the headless tests."""

import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from realism_kit import units  # noqa: E402

_dirs = []


def project(mpu=0.225, name="test-project", engine="roblox"):
    """Install an in-memory project with the given scale."""
    return units.use_project(
        {
            "name": name,
            "metresPerUnit": mpu,
            "unitName": "stud",
            "engine": engine,
            "paths": {"textures": "tex"},
        }
    )


def tmpdir(prefix="rk_test_"):
    path = tempfile.mkdtemp(prefix=prefix)
    _dirs.append(path)
    return path


def cleanup():
    from realism_kit import materials

    materials.reset_project_builders()
    while _dirs:
        shutil.rmtree(_dirs.pop(), ignore_errors=True)


def check(cond, message="check failed"):
    if not cond:
        raise AssertionError(message)


def close(a, b, tol=1e-6, message=None):
    if abs(a - b) > tol:
        raise AssertionError(message or "%r != %r (tol %g)" % (a, b, tol))


def write_png(path, arr):
    """Write a float array (h, w, 3) of raw 0..1 values (rows bottom-up) as an 8-bit PNG without any
    colour transform, the way the kit's bakes store maps."""
    import bpy
    import numpy as np

    arr = np.asarray(arr, dtype=np.float32)
    h, w = arr.shape[:2]
    img = bpy.data.images.new("t_png", w, h, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = arr
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return path


def element(spec=None, provenance=None, files=None):
    """A temporary element directory with the given spec / provenance dicts and extra files
    (``{name: text}``). Returns its path."""
    import json

    d = tmpdir("rk_el_")
    if spec is not None:
        with open(os.path.join(d, "spec.json"), "w") as fh:
            json.dump(spec, fh)
    if provenance is not None:
        with open(os.path.join(d, "provenance.json"), "w") as fh:
            json.dump(provenance, fh)
    for name, text in (files or {}).items():
        path = os.path.join(d, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as fh:
            fh.write(text)
    return d
