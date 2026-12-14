import json
import os

from helpers import check, close, project, tmpdir

from realism_kit import geometry, units


def test_roundtrip():
    project(0.225)
    close(units.m(2.7), 12.0)
    close(units.to_metres(units.m(1.234)), 1.234)
    project(0.305)
    close(units.m(0.305), 1.0)
    check(units.unit_name() == "stud")


def test_rescale_changes_bounds_proportionally():
    sizes = {}
    for mpu in (0.225, 0.305):
        project(mpu)
        geometry.new_scene()
        box = geometry.add_box("b", (units.m(2.7), units.m(2.7), units.m(0.9)), ["m"])
        lo, hi = geometry.bounds([box])
        sizes[mpu] = (hi - lo)[:]
        # the physical size never changes
        close(units.to_metres(sizes[mpu][0]), 2.7, 1e-5)
        close(units.to_metres(sizes[mpu][2]), 0.9, 1e-5)
    ratio = sizes[0.225][0] / sizes[0.305][0]
    close(ratio, 0.305 / 0.225, 1e-5, "bounds in units should scale with 1 / metresPerUnit")
    check(sizes[0.225][0] > sizes[0.305][0])


def test_validation_errors():
    good = {"name": "p", "metresPerUnit": 0.225, "unitName": "u", "engine": "e", "paths": {}}
    units.validate(good)
    for bad, text in (
        ({k: v for k, v in good.items() if k != "engine"}, "engine"),
        (dict(good, metresPerUnit=0), "positive"),
        (dict(good, metresPerUnit=-1), "positive"),
        (dict(good, metresPerUnit="0.2"), "positive"),
        (dict(good, name=""), "name"),
        (dict(good, paths=[]), "paths"),
    ):
        try:
            units.validate(bad)
        except units.ProjectError as exc:
            check(text in str(exc), "message %r should mention %r" % (str(exc), text))
        else:
            raise AssertionError("validate accepted %r" % (bad,))


def test_discovery_walks_up_and_env_wins():
    root = tmpdir()
    nested = os.path.join(root, "a", "b")
    os.makedirs(nested)
    data = {"name": "found", "metresPerUnit": 0.5, "unitName": "u", "engine": "e", "paths": {"x": "y"}}
    with open(os.path.join(root, units.PROJECT_FILENAME), "w") as fh:
        json.dump(data, fh)
    env = os.environ.pop(units.ENV_VAR, None)
    cwd = os.getcwd()
    try:
        os.chdir(nested)
        units.reset()
        check(units.load_project()["name"] == "found")
        close(units.m(1.0), 2.0)
        check(os.path.realpath(units.project_path("x")) == os.path.realpath(os.path.join(root, "y")))
        # env var wins over the walk-up
        other = os.path.join(root, "other.json")
        with open(other, "w") as fh:
            json.dump(dict(data, name="env-project"), fh)
        os.environ[units.ENV_VAR] = other
        units.reset()
        check(units.load_project()["name"] == "env-project")
        os.environ.pop(units.ENV_VAR)
        # no file anywhere: a clear error
        empty = tmpdir()
        os.chdir(empty)
        units.reset()
        try:
            units.load_project()
        except units.ProjectError as exc:
            check("realism.project.json" in str(exc))
        else:
            raise AssertionError("expected ProjectError without a project file")
    finally:
        os.chdir(cwd)
        if env is not None:
            os.environ[units.ENV_VAR] = env
        units.reset()


def _ref_project(root, ref, mpu_file=None):
    """Write a project file whose metresPerUnit is a reference; returns its path."""
    path = os.path.join(root, units.PROJECT_FILENAME)
    data = {"name": "ref", "metresPerUnit": ref, "unitName": "stud", "engine": "e", "paths": {}}
    with open(path, "w") as fh:
        json.dump(data, fh)
    return path


def test_reference_resolves_and_follows_the_referenced_value():
    root = tmpdir()
    os.makedirs(os.path.join(root, "config"))
    scale = os.path.join(root, "config", "scale.json")
    with open(scale, "w") as fh:
        json.dump({"metresPerStud": 0.225, "nested": {"v": 0.5}}, fh)
    proj_file = _ref_project(root, {"file": "config/scale.json", "key": "metresPerStud"})
    try:
        proj = units.load_project(proj_file, reload=True)
        close(proj["metresPerUnit"], 0.225)
        close(units.m(2.7), 12.0)
        # change the one value: m() follows after a reload
        with open(scale, "w") as fh:
            json.dump({"metresPerStud": 0.3, "nested": {"v": 0.5}}, fh)
        units.load_project(proj_file, reload=True)
        close(units.m(2.7), 9.0)
        # dotted key
        _ref_project(root, {"file": "config/scale.json", "key": "nested.v"})
        units.load_project(proj_file, reload=True)
        close(units.m(1.0), 2.0)
    finally:
        units.reset()


def test_bad_reference_errors():
    root = tmpdir()
    with open(os.path.join(root, "s.json"), "w") as fh:
        json.dump({"zero": 0, "text": "x", "ok": 0.2}, fh)
    for ref, text in (
        ({"file": "missing.json", "key": "ok"}, "does not exist"),
        ({"file": "s.json", "key": "nope"}, "not found"),
        ({"file": "s.json", "key": "ok.deeper"}, "not found"),
        ({"file": "s.json", "key": "zero"}, "positive"),
        ({"file": "s.json", "key": "text"}, "positive"),
        ({"file": "s.json"}, "key"),
    ):
        proj_file = _ref_project(root, ref)
        try:
            units.load_project(proj_file, reload=True)
        except units.ProjectError as exc:
            check(text in str(exc), "message %r should mention %r" % (str(exc), text))
        else:
            raise AssertionError("accepted bad reference %r" % (ref,))
        finally:
            units.reset()


def _level_project(root, levels, default=0.225):
    data = {"name": "p", "metresPerUnit": default, "unitName": "stud", "engine": "e", "paths": {}}
    if levels is not None:
        data["levels"] = levels
    path = os.path.join(root, units.PROJECT_FILENAME)
    with open(path, "w") as fh:
        json.dump(data, fh)
    return path


def _clean_env():
    units.reset()
    return os.environ.pop(units.LEVEL_ENV_VAR, None)


def test_level_default_without_override():
    old = _clean_env()
    try:
        root = tmpdir()
        pf = _level_project(root, None)
        units.load_project(pf, reload=True)
        close(units.metres_per_unit(), 0.225)
        close(units.m(2.7, level="level-9"), 12.0)  # no levels block: default
        pf = _level_project(root, {"level-1": {"metresPerUnit": 0.3}})
        units.load_project(pf, reload=True)
        close(units.m(2.7, level="level-0"), 12.0)  # level without an entry: default
    finally:
        units.reset()
        if old is not None:
            os.environ[units.LEVEL_ENV_VAR] = old


def test_level_override_by_map():
    old = _clean_env()
    try:
        root = tmpdir()
        pf = _level_project(root, {"level-1": {"metresPerUnit": 0.3}})
        units.load_project(pf, reload=True)
        close(units.m(2.7, level="level-1"), 9.0)
        close(units.m(2.7), 12.0)  # an explicit level does not stick
        units.set_level("level-1")
        close(units.m(2.7), 9.0)
        close(units.load_project()["metresPerUnitDefault"], 0.225)
        units.set_level(None)
        os.environ[units.LEVEL_ENV_VAR] = "level-1"
        close(units.m(2.7), 9.0)
        del os.environ[units.LEVEL_ENV_VAR]
        units.hint_level("level-1")  # spec.level fallback
        close(units.m(2.7), 9.0)
        os.environ[units.LEVEL_ENV_VAR] = "level-0"  # env beats the hint
        close(units.m(2.7), 12.0)
    finally:
        units.reset()
        os.environ.pop(units.LEVEL_ENV_VAR, None)
        if old is not None:
            os.environ[units.LEVEL_ENV_VAR] = old


def test_level_override_by_pattern_reference():
    old = _clean_env()
    try:
        root = tmpdir()
        for lvl, body in (
            ("level-0", {"id": "level-0"}),  # no scale key: default
            ("level-1", {"id": "level-1", "scale": {"metresPerStud": 0.3}}),
        ):
            os.makedirs(os.path.join(root, "config", "levels", lvl))
            with open(os.path.join(root, "config", "levels", lvl, "level.json"), "w") as fh:
                json.dump(body, fh)
        pf = _level_project(
            root,
            {"file": "config/levels/{level}/level.json", "key": "scale.metresPerStud", "fallback": "default"},
        )
        units.load_project(pf, reload=True)
        close(units.m(2.7, level="level-1"), 9.0)
        close(units.m(2.7, level="level-0"), 12.0)
        close(units.m(2.7, level="level-404"), 12.0)  # missing level file: default
        os.environ[units.LEVEL_ENV_VAR] = "level-1"
        close(units.m(2.7), 9.0)
    finally:
        units.reset()
        os.environ.pop(units.LEVEL_ENV_VAR, None)
        if old is not None:
            os.environ[units.LEVEL_ENV_VAR] = old


def test_level_bad_values_error():
    old = _clean_env()
    try:
        root = tmpdir()
        os.makedirs(os.path.join(root, "c", "level-1"))
        with open(os.path.join(root, "c", "level-1", "level.json"), "w") as fh:
            json.dump({"scale": {"metresPerStud": -1}}, fh)
        cases = (
            ({"level-1": {"metresPerUnit": 0}}, "level-1", "positive"),
            ({"level-1": {"metresPerUnit": "0.3"}}, "level-1", "positive"),
            ({"level-1": {}}, "level-1", "metresPerUnit"),
            ({"file": "c/{level}/level.json", "key": "scale.metresPerStud"}, "level-1", "positive"),
            ({"file": "c/{level}/level.json", "key": "scale.metresPerStud", "fallback": "x"}, "level-1", "fallback"),
            ({"file": "c/level.json", "key": "k"}, "level-1", "{level}"),
            ({"level-1": {"metresPerUnit": 0.3}}, "../etc", "plain id"),
        )
        for levels, lvl, text in cases:
            pf = _level_project(root, levels)
            units.reset()
            try:
                units.load_project(pf, reload=True, level=lvl)
            except units.ProjectError as exc:
                check(text in str(exc), "message %r should mention %r" % (str(exc), text))
            else:
                raise AssertionError("accepted levels %r" % (levels,))
    finally:
        units.reset()
        if old is not None:
            os.environ[units.LEVEL_ENV_VAR] = old
