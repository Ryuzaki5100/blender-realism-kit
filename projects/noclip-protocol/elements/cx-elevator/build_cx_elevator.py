"""build_cx_elevator: kit-side entry for the element cx-elevator (a thin wrapper).

The geometry, materials and assembly live in the game repo, next to the other Blender modules:
    <repo>/assets/blender/connectors/cx-elevator/   (cxlib.py, parts/*.py, assemble.py, render_set.py, README.md)
Why there: the parts must build into the game's catalog modules (l0_elevator_car_a, _door_a, _frame_a, and the new
_shaft_a) with the dimensions and part names the runtime expects, and the assembler resolves the level's carpet
from the game's config. Every dimension is read from this element's spec.json (cxlib.M), converted with
realism_kit.units, and every number there carries a source or `assumed` and a reason.

Run (headless):
    blender -b --factory-startup -P build_cx_elevator.py -- --level level-0 [--render] [--samples N]
REPO is taken from $CX_REPO or found from the REALISM_PROJECT path.
"""

import os
import runpy
import sys

repo = os.environ.get("CX_REPO")
if not repo:
    proj = os.environ.get("REALISM_PROJECT", "")
    repo = os.path.dirname(proj) if proj else os.getcwd()
script = os.path.join(repo, "assets", "blender", "connectors", "cx-elevator", "assemble.py")
if not os.path.exists(script):
    raise SystemExit("assemble.py not found under " + repo + "; set CX_REPO to the game repo")
sys.argv = [script] + sys.argv[sys.argv.index("--") :] if "--" in sys.argv else [script, "--"]
runpy.run_path(script, run_name="__main__")
