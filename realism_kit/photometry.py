"""photometry: the one place the kit converts between lumens and Blender watts. Pure Python.

Blender's light "watts" are not electrical watts and not exactly radiometric either. The kit uses
one documented convention so a spec value (lumens) and a scene value (watts) can be compared by a
check, and so the conversion is written down once (stage 5 asks for the formula in
``lighting.json``):

    watts = lumens / LUMENS_PER_WATT        LUMENS_PER_WATT = 683.0

683 lm/W is the luminous efficacy of 555 nm light, the usual rule of thumb for Blender point and
area lights. It has NOT been calibrated against a measured render; treat it as a convention that
makes numbers comparable, not as ground truth. Area-light watts in a scene whose unit is not one
metre are scaled by 1 / metresPerUnit squared by ``render.add_area_light``; use ``scene_watts_to_lumens``
with the project's ``metres_per_unit`` to undo that.
"""

LUMENS_PER_WATT = 683.0


def lumens_to_watts(lumens):
    """Blender watts (scene in metres) for a luminous flux in lumens."""
    return float(lumens) / LUMENS_PER_WATT


def watts_to_lumens(watts):
    return float(watts) * LUMENS_PER_WATT


def scene_watts_to_lumens(light_energy, metres_per_unit):
    """Lumens a scene light stands for, given its ``energy`` in a scene built through the kit
    (``render.add_area_light`` stored ``energy = watts / metresPerUnit**2``)."""
    return watts_to_lumens(float(light_energy) * float(metres_per_unit) ** 2)
