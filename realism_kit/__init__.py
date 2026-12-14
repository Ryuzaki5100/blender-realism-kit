"""realism_kit: a project-agnostic Blender realism toolkit.

Add the repository root to ``sys.path`` inside Blender, then import the pieces you need::

    import sys
    sys.path.insert(0, "/path/to/blender-realism-kit")
    from realism_kit import units, geometry, materials, bake, sample

The core knows nothing about any game or engine. One project file, ``realism.project.json``,
declares the unit scale (see :mod:`realism_kit.units`).
"""

__version__ = "0.1.0"
