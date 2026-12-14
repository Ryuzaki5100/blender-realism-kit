"""recipe: ``rk compile-recipe``. Pure Python (no Blender needed).

A recipe (``recipe.md`` with JSON front matter, or ``recipe.json``; ``schemas/recipe.schema.json``)
lists the layers of a material and the parameters each exposes. Compiling it is deliberately
modest and honest: the tool does NOT write shader nodes. It

1. validates the recipe against the schema and checks that every ``honours`` pointer resolves in
   ``spec.json``;
2. if ``builder`` is already a registered builder (a built-in one, or one loaded from the project's
   ``materials/`` folder), only **verifies**: every recipe parameter exists in
   ``materials.describe(builder)`` with the same ``min`` / ``max`` (a different default is a
   warning, because a builder may compute its default);
3. otherwise **scaffolds** ``projects/<project>/materials/<builder>.py``: the ``ENTRY`` (parameters
   with their ranges, palette, tile size) taken from the recipe, one ``layer_<id>(mat, params)``
   function per layer with the recipe's ``why``, nodes, period, honoured spec values and parameters
   in its docstring, and a ``build`` function that calls the ``base`` builder (when the recipe
   names one) and then every layer. A layer whose parameters the base builder already has is marked
   "covered by the base builder"; every other layer raises ``NotImplementedError`` until the agent
   writes its nodes. The module registers itself, so ``rk describe <builder>`` lists it at once.

The agent still writes the node code. Re-running the command later re-verifies; an existing module
is never overwritten without ``--force``.
"""

import ast
import json
import os
import pprint

from . import materials, validate
from .materials import _schemas

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASS, WARN, FAIL = "pass", "warn", "fail"


def find_recipe(path):
    """Path of the recipe: ``path`` itself, or ``recipe.md`` / ``recipe.json`` inside a directory."""
    if os.path.isfile(path):
        return path
    for name in ("recipe.md", "recipe.json"):
        cand = os.path.join(path, name)
        if os.path.isfile(cand):
            return cand
    raise ValueError("no recipe.md or recipe.json in %s" % path)


def project_name_of(element_dir):
    """``<name>`` of ``.../projects/<name>/elements/<id>``; None for any other layout."""
    parts = os.path.abspath(element_dir).split(os.sep)
    for i in range(len(parts) - 2, 0, -1):
        if parts[i] == "elements" and i >= 1 and i + 1 < len(parts):
            return parts[i - 1]
    return None


def _pointer(doc, ptr):
    node = doc
    for part in ptr.lstrip("/").split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        if isinstance(node, list):
            node = node[int(part)]
        elif isinstance(node, dict) and part in node:
            node = node[part]
        else:
            raise KeyError(part)
    return node


def _merged_params(recipe, problems):
    """``{name: {min, default, max, doc}}`` over all layers; the same name must agree."""
    out = {}
    for layer in recipe["layers"]:
        for p in layer["params"]:
            prev = out.get(p["name"])
            cur = {k: p[k] for k in ("min", "default", "max")}
            if prev and any(prev[k] != cur[k] for k in cur):
                problems.append(("param %s" % p["name"], FAIL, "layers %s and %s disagree on its range" % (prev["layer"], layer["id"])))
            if not prev:
                out[p["name"]] = dict(cur, doc=p.get("doc", ""), layer=layer["id"])
    return out


def _entry_params(rng):
    whole = all(isinstance(rng[k], int) and not isinstance(rng[k], bool) for k in ("min", "default", "max"))
    return {
        "type": "int" if whole else "float",
        "default": rng["default"],
        "min": rng["min"],
        "max": rng["max"],
        "doc": rng["doc"] or "recipe layer %s" % rng["layer"],
    }


def verify_params(recipe, builder):
    """Compare the recipe's parameters with ``materials.describe(builder)``: a list of
    ``(name, status, message)``."""
    desc = materials.describe(builder)
    known = dict(desc["params"])
    known.update(desc.get("wear", {}))
    out, problems = [], []
    for name, rng in _merged_params(recipe, problems).items():
        have = known.get(name)
        if have is None:
            out.append((name, FAIL, "not a parameter of %s (has: %s)" % (desc["name"], ", ".join(sorted(known)))))
            continue
        if have.get("type") not in ("float", "int"):
            out.append((name, FAIL, "is a %s parameter in the builder, the recipe gives a numeric range" % have.get("type")))
        elif have["min"] != rng["min"] or have["max"] != rng["max"]:
            out.append((name, FAIL, "recipe range [%s, %s] differs from the builder's [%s, %s]" % (rng["min"], rng["max"], have["min"], have["max"])))
        elif have["default"] is not None and have["default"] != rng["default"]:
            out.append((name, WARN, "recipe default %s differs from the builder's %s" % (rng["default"], have["default"])))
        else:
            out.append((name, PASS, "range [%s, %s] matches" % (rng["min"], rng["max"])))
    return out + problems


def check_recipe(recipe, spec):
    """Spec-honouring and schema-level problems as ``(subject, status, message)`` rows."""
    rows = []
    if spec is None:
        rows.append(("spec.json", WARN, "absent: 'honours' pointers were not checked"))
        return rows
    if recipe.get("element") != spec.get("element"):
        rows.append(("element", FAIL, "recipe is for %r, spec.json for %r" % (recipe.get("element"), spec.get("element"))))
    for layer in recipe["layers"]:
        for ptr in layer.get("honours", []):
            try:
                _pointer(spec, ptr)
                rows.append(("%s honours %s" % (layer["id"], ptr), PASS, "resolves in spec.json"))
            except (KeyError, IndexError, ValueError):
                rows.append(("%s honours %s" % (layer["id"], ptr), FAIL, "does not resolve in spec.json"))
    return rows


def _py(value):
    return pprint.pformat(value, width=100, sort_dicts=False)


def _covered(layer, base_desc):
    """A layer is covered when a base builder exists and has every parameter the layer lists."""
    if base_desc is None:
        return False
    known = set(base_desc["params"]) | set(base_desc.get("wear", {}))
    return all(p["name"] in known for p in layer["params"])


def scaffold_source(recipe, spec=None, recipe_file="recipe.md"):
    """Python source of the builder module for ``recipe`` (see the module docstring)."""
    problems = []
    merged = _merged_params(recipe, problems)
    base = recipe.get("base")
    base_desc = materials.describe(base) if base else None
    wear_names = set(_schemas.WEAR)
    params = {}
    if base_desc:
        params.update(base_desc["params"])
    for name, rng in merged.items():
        if name not in wear_names:
            params[name] = _entry_params(rng)
    palette = list(base_desc["palette"]) if base_desc else ["#808080", "#606060"]
    tile = recipe.get("tileSizeM") or (base_desc or {}).get("default_tile_size_m") or 1.0
    layer_ids = [l["id"] for l in recipe["layers"]]
    entry = {
        "doc": "Compiled from the recipe of %s; layers: %s." % (recipe["element"], ", ".join(layer_ids)),
        "palette": palette,
        "tile_m": tile,
        "params": params,
    }
    lines = [
        '"""Builder %r, scaffolded by `rk compile-recipe` from %s (element %s).' % (recipe["builder"], recipe_file, recipe["element"]),
        "",
        "Write the node code of every layer function below (shader nodes by type, never by name; periodic",
        "noise so the maps tile; seed all variation). Then run `rk compile-recipe <element dir>` again:",
        "it verifies that the registered parameters still equal the recipe's. Change ENTRY only by",
        "editing the recipe and regenerating with --force (which discards the layer code written here).",
        '"""',
        "",
        "from realism_kit import materials",
        "",
        "BUILDER = %r" % recipe["builder"],
        "BASE = %r" % base,
        "ENTRY = " + _py(entry),
        "BASE_PARAMS = " + _py(sorted(base_desc["params"]) if base_desc else []),
        "",
    ]
    for layer in recipe["layers"]:
        covered = _covered(layer, base_desc)
        lines += ["", "", "def layer_%s(mat, params):" % layer["id"], '    """%s layer %r: %s' % (layer["stage"], layer["id"], layer["why"]), ""]
        lines.append("    nodes: %s" % ", ".join(layer["nodes"]))
        if layer.get("periodM") is not None:
            lines.append("    period: %g m" % layer["periodM"])
        if layer.get("visibleAtM"):
            lines.append("    must read at: %s m" % ", ".join("%g" % d for d in layer["visibleAtM"]))
        if layer.get("cause"):
            lines.append("    cause: %s" % layer["cause"])
        for ptr in layer.get("honours", []):
            shown = ""
            if spec is not None:
                try:
                    val = _pointer(spec, ptr)
                    shown = " = " + json.dumps(val.get("value") if isinstance(val, dict) else val)[:120]
                except (KeyError, IndexError, ValueError):
                    shown = " (does not resolve in spec.json)"
            lines.append("    honours spec %s%s" % (ptr, shown))
        for p in layer["params"]:
            lines.append("    param %s: min %s, default %s, max %s  %s" % (p["name"], p["min"], p["default"], p["max"], p.get("doc", "")))
        lines.append('    """')
        if covered:
            lines.append("    return None  # covered by the base builder %r (same parameters)" % base)
        else:
            lines.append("    raise NotImplementedError(%r)" % ("layer %r (%s): write its nodes, see the docstring" % (layer["id"], layer["stage"])))
    lines += [
        "",
        "",
        "LAYERS = [%s]" % ", ".join("layer_%s" % i for i in layer_ids),
        "",
        "",
        "def _blank(name, tile_size_m):",
        "    import bpy",
        "",
        "    from realism_kit import units",
        "",
        "    mat = bpy.data.materials.new(name)",
        "    mat.use_nodes = True",
        '    mat["tile_size_m"] = float(tile_size_m)',
        '    mat["tile_size_units"] = units.m(float(tile_size_m))',
        "    return mat",
        "",
        "",
        "def build(name, params, palette, wear, tile_size_m):",
        "    if BASE:",
        "        base_params = {k: v for k, v in params.items() if k in BASE_PARAMS}",
        "        mat = materials.build(BASE, name, base_params, palette, wear, tile_size_m)",
        "    else:",
        "        mat = _blank(name, tile_size_m)",
        "    for layer in LAYERS:",
        "        layer(mat, params)",
        "    return mat",
        "",
        "",
        'materials.register(BUILDER, ENTRY, build, kind="surface", source=__file__)',
        "",
    ]
    src = "\n".join(lines)
    ast.parse(src)  # a scaffold that does not parse is a bug here, not the agent's
    return src


def compile_recipe(path, project=None, projects_dir=None, force=False, spec_path=None):
    """Compile (verify or scaffold) the recipe of an element directory or a recipe file; returns a
    result dict with ``ok``, ``mode`` ("verify" | "scaffold"), ``module``, ``rows`` (subject, status,
    message), ``todo_layers`` and ``warnings``."""
    recipe_file = find_recipe(path)
    element_dir = os.path.dirname(os.path.abspath(recipe_file))
    res = validate.validate_file(recipe_file, "recipe")
    if not res["ok"]:
        return {
            "ok": False,
            "mode": None,
            "recipe": recipe_file,
            "rows": [("schema", FAIL, "%s %s" % (e["path"], e["message"])) for e in res["errors"][:10]],
        }
    recipe = validate.read_instance(recipe_file)
    spec_file = spec_path or os.path.join(element_dir, recipe.get("specRef") or "spec.json")
    spec = None
    if os.path.isfile(spec_file):
        with open(spec_file) as fh:
            spec = json.load(fh)
    rows = [("schema", PASS, "valid against recipe.schema.json")] + check_recipe(recipe, spec)
    builder = recipe["builder"]
    project = project or project_name_of(element_dir)
    projects_dir = projects_dir or os.path.join(ROOT, "projects")
    out = {"recipe": recipe_file, "builder": builder, "project": project, "module": None, "todo_layers": []}

    if project:
        materials.load_project_builders(project, projects_dir)
    known = True
    try:
        materials.resolve(builder)
    except ValueError:
        known = False
    module = os.path.join(projects_dir, project, "materials", "%s.py" % builder) if project else None

    if known:
        out["mode"] = "verify"
        rows += verify_params(recipe, builder)
        desc = materials.describe(builder)
        out["module"] = desc.get("project_builder")
    else:
        if not project:
            rows.append(("project", FAIL, "cannot tell the project from %s (expected projects/<name>/elements/<id>); pass --project-name" % element_dir))
        elif os.path.exists(module) and not force:
            rows.append(("module", FAIL, "%s exists but does not register %r; fix it or use --force" % (module, builder)))
        else:
            src = scaffold_source(recipe, spec, os.path.basename(recipe_file))
            os.makedirs(os.path.dirname(module), exist_ok=True)
            with open(module, "w") as fh:
                fh.write(src)
            out["mode"], out["module"] = "scaffold", module
            rows.append(("module", PASS, "wrote %s" % module))
            materials.unregister(builder)
            materials.load_project_builders(project, projects_dir, force=True)
            errs = materials.load_errors()
            if module in errs:
                rows.append(("import", FAIL, errs[module]))
            else:
                rows += verify_params(recipe, builder)
                base_desc = materials.describe(recipe["base"]) if recipe.get("base") else None
                out["todo_layers"] = [l["id"] for l in recipe["layers"] if not _covered(l, base_desc)]
                if out["todo_layers"]:
                    rows.append(("layers", WARN, "to write: %s" % ", ".join(out["todo_layers"])))
    if out.get("mode") == "verify" and out.get("module"):
        out["todo_layers"] = _todo_in_module(out["module"])
        if out["todo_layers"]:
            rows.append(("layers", WARN, "still to write in %s: %s" % (os.path.basename(out["module"]), ", ".join(out["todo_layers"]))))
    out["rows"] = rows
    out["ok"] = not any(r[1] == FAIL for r in rows)
    return out


def _todo_in_module(path):
    """Layer ids whose function in a scaffolded module still raises NotImplementedError."""
    try:
        with open(path) as fh:
            tree = ast.parse(fh.read())
    except (OSError, SyntaxError):
        return []
    todo = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("layer_"):
            body = [n for n in node.body if not (isinstance(n, ast.Expr) and isinstance(getattr(n, "value", None), ast.Constant))]
            if len(body) == 1 and isinstance(body[0], ast.Raise) and "NotImplementedError" in ast.dump(body[0]):
                todo.append(node.name[len("layer_"):])
    return todo

