"""realism_kit: a project-agnostic Blender realism toolkit.

Add the repository root to ``sys.path`` inside Blender, then import the pieces you need::

    import sys
    sys.path.insert(0, "/path/to/blender-realism-kit")
    from realism_kit import units, geometry, materials, bake, sample

The core knows nothing about any game or engine. One project file, ``realism.project.json``,
declares the unit scale (see :mod:`realism_kit.units`).
"""

__version__ = "0.1.0"


def kit_info():
    """``{"version", "commit", "dirty"}`` of this copy of the kit. ``commit`` is the git HEAD of the
    kit's own repository (None when the kit is not a git checkout or git is missing)."""
    import os
    import subprocess

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    info = {"version": __version__, "commit": None, "dirty": None}
    try:
        head = subprocess.run(
            ["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10
        )
        if head.returncode == 0:
            info["commit"] = head.stdout.strip()
            status = subprocess.run(
                ["git", "-C", root, "status", "--porcelain"], capture_output=True, text=True, timeout=10
            )
            info["dirty"] = bool(status.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        pass
    return info
