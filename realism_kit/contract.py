"""contract: the ``RESULT <id> {json}`` line contract, for scripts that run in two places.

A kit script ends by printing one line::

    RESULT <id> {"ok": true, ...}

so a caller (an agent reading stdout, a test harness, a pipeline) can find the outcome without
parsing Blender's chatter. The same script runs

* headless (``blender -b --python script.py``): files may be written, errors give a non-zero exit;
* under an MCP bridge into a live GUI Blender: it must not write files, export or save (those
  calls misbehave there and may re-point the user's open file). ``bpy.app.background`` is the test.

Use :func:`allow_writes` / :func:`guard` before any file write, :func:`run` to wrap a script's main
function, and :func:`emit` for the line.
"""

import json
import sys
import traceback

PREFIX = "RESULT"


def in_background():
    """True when Blender runs headless (``-b``)."""
    try:
        import bpy
    except ImportError:  # plain Python (pure-Python tests)
        return True
    return bool(bpy.app.background)


def allow_writes():
    """Files may be written only headless."""
    return in_background()


def guard(action, quiet=False):
    """True when ``action`` (a short name, e.g. "export_fbx") may write files. In a GUI/MCP
    session it prints a one-line notice and returns False; the caller then skips the write."""
    if allow_writes():
        return True
    if not quiet:
        print("realism_kit: %s skipped (GUI/MCP session); run it headless" % action)
    return False


def require_background(action):
    """Raise when called in a GUI/MCP session (for operations that cannot be skipped)."""
    if not allow_writes():
        raise RuntimeError("%s writes files: run headless (blender -b)" % action)


def format_result(result_id, payload):
    return "%s %s %s" % (PREFIX, result_id, json.dumps(payload, sort_keys=True, default=str))


def emit(result_id, payload):
    """Print one RESULT line (flushed) and return the payload."""
    print(format_result(result_id, payload), flush=True)
    return payload


def parse(line):
    """``(id, payload)`` from a RESULT line, or None when the line is not one."""
    line = line.strip()
    if not line.startswith(PREFIX + " "):
        return None
    parts = line.split(" ", 2)
    if len(parts) < 3:
        return None
    try:
        return parts[1], json.loads(parts[2])
    except json.JSONDecodeError:
        return None


def find_results(text):
    """Every parsed RESULT line in ``text`` as a list of ``(id, payload)``."""
    out = []
    for line in text.splitlines():
        got = parse(line)
        if got:
            out.append(got)
    return out


def script_args(argv=None):
    """Arguments after ``--`` on the Blender command line (``blender ... -- a b``)."""
    argv = sys.argv if argv is None else argv
    return list(argv[argv.index("--") + 1 :]) if "--" in argv else []


def run(result_id, fn, *args, exit_on_error=True, **kwargs):
    """Call ``fn`` and emit its dict result as ``RESULT <id>``. An exception emits
    ``{"ok": false, "error": ...}`` and, when headless and ``exit_on_error``, exits 1 so the caller's
    shell sees the failure. Returns the payload."""
    try:
        payload = fn(*args, **kwargs)
        if not isinstance(payload, dict):
            payload = {"value": payload}
        payload.setdefault("ok", True)
        return emit(result_id, payload)
    except Exception as exc:  # noqa: BLE001 - reported, then re-signalled through the exit code
        traceback.print_exc()
        payload = {"ok": False, "error": "%s: %s" % (type(exc).__name__, exc)}
        emit(result_id, payload)
        if exit_on_error and in_background():
            sys.exit(1)
        return payload
