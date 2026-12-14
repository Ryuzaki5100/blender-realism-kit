"""looks: optional, named render looks (grades and treatments) kept out of the core.

    from realism_kit import looks
    looks.names()                       # ["found_footage", "neutral"]
    looks.apply("found_footage", scene, grain=0.05)

A look changes how a render is graded, never what is modelled. Projects may register their own with
:func:`register`. The core (``sample``, ``render``) applies no look unless one is named.
"""

_LOOKS = {}


def register(name, fn):
    """Register ``fn(scene, **kwargs)`` as the look ``name``."""
    _LOOKS[name] = fn
    return fn


def names():
    return sorted(_LOOKS)


def apply(name, scene=None, **kwargs):
    """Apply look ``name`` to ``scene`` (default: the current scene); returns the look's result."""
    import bpy

    if name not in _LOOKS:
        raise ValueError("unknown look %r; known: %s" % (name, ", ".join(names())))
    return _LOOKS[name](scene or bpy.context.scene, **kwargs)


from . import found_footage, neutral  # noqa: E402,F401  (registers the built-in looks)
