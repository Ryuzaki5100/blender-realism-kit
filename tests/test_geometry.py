import math

from helpers import check, close, project
from mathutils import Matrix

from realism_kit import geometry, measure, units


def _prop():
    p = geometry.Parts(["a", "b"])
    p.box((2, 2, 3), (0, 0, 1.5), bevel=0.1, bevel_segments=2)
    p.lathe([(0, 0), (1, 0), (1, 2), (0, 2)], center=(4, 0, 0), sides=12, mat=1)
    p.tube([(0, 0, 0), (1, 0, 0), (1, 1, 0)], 0.1, mat=1)
    p.text("AB", 2, 1, Matrix.Translation((0, 5, 0)))
    obj = p.finish("prop", fan=True)
    return obj


def test_parts_helpers_and_pivot():
    project()
    geometry.new_scene()
    obj = _prop()
    geometry.edge_wear_attribute(obj)
    check("edge_wear" in obj.data.attributes)
    geometry.ground(obj)
    lo, hi = geometry.bounds([obj])
    close(lo.z, 0.0, 1e-5)
    close((lo.x + hi.x) / 2, 0.0, 1e-4)
    check(geometry.ngon_count(obj) == 0)
    n = geometry.tri_budget([obj], 100000)
    check(n == geometry.tri_count([obj]) and n > 0)
    try:
        geometry.tri_budget([obj], 10)
    except ValueError:
        pass
    else:
        raise AssertionError("tri_budget should raise")


def test_markers_and_report():
    project(0.225)
    geometry.new_scene()
    box = geometry.add_box("b", (units.m(0.9), units.m(0.45), units.m(2.0)), ["m"])
    mk = geometry.add_marker("mount", (0, 0, units.m(2.0)), "+z")
    check(mk.name == "SOCKET_mount" and mk["facing"] == "+z")
    rep = geometry.report([box])
    close(rep["size_m"][0], 0.9, 1e-4)
    close(rep["size_units"][2], 2.0 / 0.225, 1e-3)


def test_measure_compare_reports():
    project(0.225)
    geometry.new_scene()
    box = geometry.add_box("b", (units.m(0.9), units.m(0.45), units.m(2.0)), ["m"])
    ok = measure.compare([box], (0.9, 0.45, 2.0))
    check(ok["ok"] and len(ok["axes"]) == 3, ok)
    bad = measure.compare([box], (0.9, 0.45, 1.5), tolerance=0.05)
    check(not bad["ok"] and not bad["axes"][2]["ok"] and bad["axes"][0]["ok"], bad)
    check("FAIL" in measure.format_report(bad))
    loose = measure.compare([box], {"z": 2.1}, tolerance_m=0.2)
    check(loose["ok"] and len(loose["axes"]) == 1)
    rotated = measure.compare([box], (2.0, 0.9, 0.45), match="sorted")
    check(rotated["ok"], rotated)
    box_units = measure.bbox([box])
    close(box_units["size_units"][0], 4.0, 1e-4)
    close(math.fsum(box_units["size_m"]), 0.9 + 0.45 + 2.0, 1e-3)
