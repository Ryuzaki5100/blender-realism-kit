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
    while _dirs:
        shutil.rmtree(_dirs.pop(), ignore_errors=True)


def check(cond, message="check failed"):
    if not cond:
        raise AssertionError(message)


def close(a, b, tol=1e-6, message=None):
    if abs(a - b) > tol:
        raise AssertionError(message or "%r != %r (tol %g)" % (a, b, tol))
