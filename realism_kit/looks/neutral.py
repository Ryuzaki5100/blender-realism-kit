"""The neutral look: no exposure offset and no Blender "look" preset."""

from . import register


def neutral(scene, exposure=0.0):
    scene.view_settings.exposure = float(exposure)
    try:
        scene.view_settings.look = "None"
    except TypeError:
        pass


register("neutral", neutral)
