"""rk compile-recipe and the project-builder registry."""

import copy
import json
import os
import subprocess

import bpy
from helpers import ROOT, check, project, tmpdir

from realism_kit import geometry, materials, recipe

EX = os.path.join(ROOT, "schemas", "examples")


def _ex(name):
    with open(os.path.join(EX, name)) as fh:
        return json.load(fh)


def _element(rec, spec=True, project_name="demo"):
    """projects/<name>/elements/<id> in a temp tree; returns (projects dir, element dir)."""
    base = tmpdir("rk_proj_")
    pdir = os.path.join(base, "projects")
    el = os.path.join(pdir, project_name, "elements", rec["element"])
    os.makedirs(el)
    with open(os.path.join(el, "recipe.json"), "w") as fh:
        json.dump(rec, fh)
    if spec:
        with open(os.path.join(el, "spec.json"), "w") as fh:
            json.dump(_ex("carpet_tile.spec.json"), fh)
    return pdir, el


def _rows(res, subject):
    """Rows whose subject is exactly ``subject`` or, for pointers, contains it after 'honours'."""
    return [r for r in res["rows"] if r[0] == subject or (subject.startswith("/") and r[0].endswith(subject))]


def test_verify_builtin_builder_matches_the_example_recipe():
    materials.reset_project_builders()
    pdir, el = _element(_ex("carpet_tile.recipe.json"))
    res = recipe.compile_recipe(el, projects_dir=pdir)
    check(res["ok"] and res["mode"] == "verify" and res["module"] is None, res)
    check(all(r[1] != "fail" for r in res["rows"]))
    check(_rows(res, "/wear/1")[0][1] == "pass")
    check(recipe.project_name_of(el) == "demo")


def test_verify_catches_range_name_pointer_and_schema_errors():
    materials.reset_project_builders()
    base = _ex("carpet_tile.recipe.json")
    r = copy.deepcopy(base)
    r["layers"][1]["params"][1]["max"] = 5  # pile 0..4 in the builder
    pdir, el = _element(r)
    res = recipe.compile_recipe(el, projects_dir=pdir)
    check(not res["ok"] and _rows(res, "pile")[0][1] == "fail", res["rows"])
    r = copy.deepcopy(base)
    r["layers"][1]["params"].append({"name": "invented", "min": 0, "default": 1, "max": 2})
    pdir, el = _element(r)
    res = recipe.compile_recipe(el, projects_dir=pdir)
    check(not res["ok"] and _rows(res, "invented")[0][1] == "fail")
    r = copy.deepcopy(base)
    r["layers"][0]["honours"] = ["/albedo", "/no/such/field"]
    pdir, el = _element(r)
    res = recipe.compile_recipe(el, projects_dir=pdir)
    check(not res["ok"] and _rows(res, "/no/such/field")[0][1] == "fail")
    r = copy.deepcopy(base)
    del r["layers"][4]["cause"]  # a wear layer needs a cause
    pdir, el = _element(r)
    res = recipe.compile_recipe(el, projects_dir=pdir)
    check(not res["ok"] and res["mode"] is None and res["rows"][0][0] == "schema")
    r = copy.deepcopy(base)
    r["layers"][2]["params"][0]["default"] = 0.9  # the builder's default is 0.5: a warning only
    pdir, el = _element(r)
    res = recipe.compile_recipe(el, projects_dir=pdir)
    check(res["ok"] and _rows(res, "mottle")[0][1] == "warn")


def test_scaffold_registers_a_builder_that_describe_lists():
    materials.reset_project_builders()
    project(name="demo")
    rec = _ex("carpet_tile.recipe.json")
    rec["builder"] = "carpet_worn"
    pdir, el = _element(rec)
    res = recipe.compile_recipe(el, projects_dir=pdir)
    module = os.path.join(pdir, "demo", "materials", "carpet_worn.py")
    check(res["ok"] and res["mode"] == "scaffold" and res["module"] == module and os.path.isfile(module), res)
    check("carpet_worn" in materials.builders("surface"))
    desc = materials.describe("carpet_worn")
    check(desc["kind"] == "surface" and desc["default_tile_size_m"] == 1.35 and desc["project_builder"] == module)
    check(desc["params"]["loops"]["min"] == 16 and desc["params"]["loops"]["default"] == 60)
    check("pile" in desc["params"] and "stain" in desc["wear"])
    # layers whose parameters the base builder has are covered: the builder builds as the base does
    geometry.new_scene()
    mat = materials.build("carpet_worn", "w", {"pile": 1.5}, wear={"stain": 0.3})
    check(isinstance(mat, bpy.types.Material) and mat["builder"] == "carpet_worn" and mat["tile_size_m"] == 1.35)
    try:
        materials.build("carpet_worn", "w", {"pile": 9})
    except ValueError as exc:
        check("outside" in str(exc))
    else:
        raise AssertionError("range check of project builder")
    # a second run verifies, never overwrites
    mtime = os.path.getmtime(module)
    again = recipe.compile_recipe(el, projects_dir=pdir)
    check(again["ok"] and again["mode"] == "verify" and os.path.getmtime(module) == mtime, again)
    materials.reset_project_builders()
    materials.load_project_builders("demo", pdir)
    check("carpet_worn" in materials.builders())


def test_scaffold_without_base_has_todo_layers_that_raise():
    materials.reset_project_builders()
    project(name="demo")
    rec = _ex("carpet_tile.recipe.json")
    rec["builder"] = "carpet_bare"
    rec["base"] = None
    pdir, el = _element(rec)
    res = recipe.compile_recipe(el, projects_dir=pdir)
    check(res["ok"] and res["mode"] == "scaffold", res)
    check(res["todo_layers"] == [l["id"] for l in rec["layers"]], res["todo_layers"])
    check(any(r[0] == "layers" and r[1] == "warn" for r in res["rows"]))
    geometry.new_scene()
    try:
        materials.build("carpet_bare", "b")
    except NotImplementedError as exc:
        check("write its nodes" in str(exc))
    else:
        raise AssertionError("an unwritten layer must not build silently")
    desc = materials.describe("carpet_bare")
    check(set(desc["params"]) == {"loops", "pile", "speckle", "mottle"}, desc["params"].keys())
    again = recipe.compile_recipe(el, projects_dir=pdir)
    check(again["mode"] == "verify" and len(again["todo_layers"]) == 5, again)


def test_scaffold_refuses_to_overwrite_and_force_rewrites():
    materials.reset_project_builders()
    rec = _ex("carpet_tile.recipe.json")
    rec["builder"] = "carpet_x"
    pdir, el = _element(rec)
    mdir = os.path.join(pdir, "demo", "materials")
    os.makedirs(mdir)
    stub = os.path.join(mdir, "carpet_x.py")
    with open(stub, "w") as fh:
        fh.write("# hand-written, registers nothing\n")
    res = recipe.compile_recipe(el, projects_dir=pdir)
    check(not res["ok"] and "exists" in _rows(res, "module")[0][2], res["rows"])
    res = recipe.compile_recipe(el, projects_dir=pdir, force=True)
    check(res["ok"] and "carpet_x" in materials.builders())
    # no project in the path and none given
    odd = tmpdir()
    with open(os.path.join(odd, "recipe.json"), "w") as fh:
        json.dump(rec, fh)
    materials.reset_project_builders()
    res = recipe.compile_recipe(odd, projects_dir=pdir)
    check(not res["ok"] and _rows(res, "project")[0][1] == "fail")


def test_registry_rules_and_broken_project_files():
    materials.reset_project_builders()
    entry = {"doc": "d", "palette": ["#fff"], "tile_m": 1.0, "params": {}}
    for name in ("carpet_loop", "carpet", "prop_wood"):
        try:
            materials.register(name, entry, lambda *a: None)
        except ValueError:
            continue
        raise AssertionError("%s must be refused" % name)
    try:
        materials.register("x", {"doc": "d"}, lambda *a: None)
    except ValueError:
        pass
    else:
        raise AssertionError("incomplete entry")
    pdir = tmpdir("rk_proj_")
    mdir = os.path.join(pdir, "demo", "materials")
    os.makedirs(mdir)
    with open(os.path.join(mdir, "broken.py"), "w") as fh:
        fh.write("raise RuntimeError('boom')\n")
    with open(os.path.join(mdir, "fine.py"), "w") as fh:
        fh.write(
            "from realism_kit import materials\n"
            "materials.register('fine_prop', {'doc': 'd', 'palette': ['#ffffff'], 'params': {}}, "
            "lambda n, p, pal, w, t: None, kind='object', source=__file__)\n"
        )
    got = materials.load_project_builders("demo", pdir)
    check(got == ["fine_prop"], got)
    check("RuntimeError: boom" in list(materials.load_errors().values())[0])
    check(materials.describe("fine_prop")["kind"] == "object" and "fine_prop" in materials.builders("object"))
    check(len(materials.builders("object")) == 12 and "wear" not in materials.describe("fine_prop"))
    materials.reset_project_builders()
    check(len(materials.builders("object")) == 11)
    try:
        materials.resolve("fine_prop")
    except ValueError:
        pass
    else:
        raise AssertionError("reset must forget project builders")


def test_cli_exit_codes_and_help():
    rec = _ex("carpet_tile.recipe.json")
    rec["builder"] = "carpet_cli"
    pdir, el = _element(rec)
    rk = os.path.join(ROOT, "bin", "rk")
    out = subprocess.run(["bash", rk, "compile-recipe", el, "--projects-dir", pdir], capture_output=True, text=True)
    check(out.returncode == 0 and "RESULT rk_compile_recipe" in out.stdout, (out.stdout[-600:], out.stderr[-600:]))
    check(os.path.isfile(os.path.join(pdir, "demo", "materials", "carpet_cli.py")))
    rec["layers"][0]["id"] = "Bad Id"
    with open(os.path.join(el, "recipe.json"), "w") as fh:
        json.dump(rec, fh)
    out = subprocess.run(["bash", rk, "compile-recipe", el, "--projects-dir", pdir], capture_output=True, text=True)
    check(out.returncode == 1, out.stdout[-400:])
    for cmd in ("compile-recipe", "validate", "check", "sample", "bake", "describe"):
        out = subprocess.run(["bash", rk, cmd, "--help"], capture_output=True, text=True)
        check(out.returncode == 0 and "usage" in out.stdout.lower(), (cmd, out.returncode, out.stdout[:200], out.stderr[:200]))
