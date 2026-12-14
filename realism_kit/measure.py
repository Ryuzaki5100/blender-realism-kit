"""measure: size of objects in metres and in units, compared against a declared real-world size.

    from realism_kit import measure
    result = measure.compare(objs, expected_m=(0.9, 0.45, 2.0), tolerance=0.05)
    print(measure.format_report(result))

Axes are Blender's: X, Y, Z (Z up). ``match="sorted"`` compares the sorted dimensions instead, for
objects whose orientation does not matter.
"""

import bpy

from . import geometry, units


def bbox(objs):
    """Bounding box of the mesh objects: min / max / size, each in units and in metres."""
    bpy.context.view_layer.update()
    lo, hi = geometry.bounds(objs)
    size = hi - lo
    return {
        "min_units": [round(c, 5) for c in lo],
        "max_units": [round(c, 5) for c in hi],
        "size_units": [round(c, 5) for c in size],
        "min_m": [round(units.to_metres(c), 5) for c in lo],
        "max_m": [round(units.to_metres(c), 5) for c in hi],
        "size_m": [round(units.to_metres(c), 5) for c in size],
        "metresPerUnit": units.metres_per_unit(),
    }


def _expected(expected_m):
    """Three values (None = unchecked) from a sequence or an {x, y, z} dict."""
    if isinstance(expected_m, dict):
        unknown = set(expected_m) - {"x", "y", "z"}
        if unknown:
            raise ValueError("expected_m keys must be x, y, z; got %s" % sorted(unknown))
        return [expected_m.get(k) for k in "xyz"]
    vals = list(expected_m)
    if len(vals) != 3:
        raise ValueError("expected_m needs 3 values (x, y, z), got %r" % (expected_m,))
    return vals


def compare(objs, expected_m, tolerance=0.05, tolerance_m=None, match="axes"):
    """Compare the size of ``objs`` with ``expected_m`` (x, y, z metres; None skips an axis).

    A dimension passes when it is within ``tolerance`` (relative, default 5 percent) of the expected
    value, or within ``tolerance_m`` metres when that is given. Returns a dict with ``ok``, ``axes``
    (per axis: actual / expected / delta in metres, delta percent, ok), ``bbox`` and the settings."""
    box = bbox(objs)
    actual = list(box["size_m"])
    expected = _expected(expected_m)
    if match == "sorted":
        actual = sorted(actual, reverse=True)
        pairs = sorted((e for e in expected if e is not None), reverse=True)
        it = iter(pairs)
        expected = [next(it) if e is not None else None for e in expected]
        labels = ["largest", "middle", "smallest"]
    elif match == "axes":
        labels = ["x", "y", "z"]
    else:
        raise ValueError("match must be 'axes' or 'sorted', got %r" % (match,))
    axes = []
    for label, got, want in zip(labels, actual, expected):
        if want is None:
            continue
        delta = got - want
        limit = tolerance_m if tolerance_m is not None else abs(want) * tolerance
        axes.append(
            {
                "axis": label,
                "actual_m": round(got, 5),
                "expected_m": want,
                "delta_m": round(delta, 5),
                "delta_pct": round(100.0 * delta / want, 2) if want else None,
                "ok": abs(delta) <= limit,
            }
        )
    return {
        "ok": all(a["ok"] for a in axes) and bool(axes),
        "axes": axes,
        "match": match,
        "tolerance": tolerance if tolerance_m is None else None,
        "tolerance_m": tolerance_m,
        "bbox": box,
    }


def format_report(result):
    """A short human-readable report of a :func:`compare` result."""
    lines = ["size check: %s" % ("PASS" if result["ok"] else "FAIL")]
    for a in result["axes"]:
        lines.append(
            "  %-8s %.4f m (expected %.4f, %+.4f m, %s%%) %s"
            % (
                a["axis"],
                a["actual_m"],
                a["expected_m"],
                a["delta_m"],
                a["delta_pct"],
                "ok" if a["ok"] else "OUT OF TOLERANCE",
            )
        )
    box = result["bbox"]
    lines.append(
        "  bbox %s units = %s m (1 unit = %s m)"
        % (box["size_units"], box["size_m"], box["metresPerUnit"])
    )
    return "\n".join(lines)
