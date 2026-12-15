"""space: whole architectural spaces (storeys, slabs, wells, walls, columns, ceilings, connectors).

Project-agnostic, metres. See ``README.md`` ("Space toolkit") and ``realism_kit/space/plan.py`` for the
plan schema. Modules::

    plan        JSON plan, validation, derived geometry (pure Python, no Blender)
    finishes    plan finishes -> materials (maps, registry, plain, glass, emissive) with macro variation
    mesh        bmesh accumulator: oriented boxes, prisms with holes, cylinders, world-scaled UVs
    build       assemble the plan in Blender
    connectors  escalators, stairs (straight / spiral / helical), boxes, imported FBX models
    shots       architectural camera planner (level cameras + lens shift)
    lighting    troffer arrays as area lights, grey-card exposure, lighting.json
    run         the pipeline behind ``rk space render``

Only ``plan`` and ``shots.plan_shot`` are importable without Blender.
"""
