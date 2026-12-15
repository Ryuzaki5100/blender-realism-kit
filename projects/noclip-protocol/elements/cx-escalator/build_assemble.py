"""Pointer: the cx-escalator geometry lives in the game repo (it must read the game's level config).

Game worktree: assets/blender/connectors/cx-escalator/ (cx_common, part_*.py, assemble.py, render_set.py).
Run:  blender -b -P <game>/assets/blender/connectors/cx-escalator/assemble.py -- --level level-0 --out unit.blend
Every number comes from this directory's spec.json (override with CX_SPEC).
"""
