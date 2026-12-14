"""Headless test runner: ``bin/rk test`` (or ``blender -b --factory-startup --python tests/run.py``).

Runs every ``test_*`` function of ``tests/test_*.py`` in file order, prints one line per test and a
``RESULT rk_test {...}`` summary, and exits 1 when anything failed.
"""

import glob
import importlib
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import helpers  # noqa: E402

from realism_kit import contract, units  # noqa: E402


def main():
    only = contract.script_args()
    results = []
    t0 = time.time()
    for path in sorted(glob.glob(os.path.join(HERE, "test_*.py"))):
        mod_name = os.path.basename(path)[:-3]
        mod = importlib.import_module(mod_name)
        for name in sorted(n for n in dir(mod) if n.startswith("test_")):
            full = "%s.%s" % (mod_name, name)
            if only and not any(o in full for o in only):
                continue
            t = time.time()
            units.reset()
            try:
                getattr(mod, name)()
                status, err = "PASS", None
            except Exception:  # noqa: BLE001 - reported below
                status, err = "FAIL", traceback.format_exc()
            finally:
                helpers.cleanup()
            results.append({"test": full, "status": status, "seconds": round(time.time() - t, 2)})
            print("%s  %-60s %5.1fs" % (status, full, time.time() - t), flush=True)
            if err:
                print(err, flush=True)
    passed = sum(r["status"] == "PASS" for r in results)
    failed = len(results) - passed
    print("\n%d passed, %d failed, %.1fs total" % (passed, failed, time.time() - t0))
    contract.emit(
        "rk_test",
        {"ok": failed == 0, "passed": passed, "failed": failed, "seconds": round(time.time() - t0, 1)},
    )
    sys.exit(0 if failed == 0 else 1)


main()
