"""rk validate: the pure-Python JSON Schema subset, on its own keywords and on the kit's schemas."""

import copy
import json
import os
import subprocess

from helpers import ROOT, check, tmpdir

from realism_kit import validate

EX = os.path.join(ROOT, "schemas", "examples")


def _load(name):
    with open(os.path.join(EX, name)) as fh:
        return json.load(fh)


def _bad(inst, schema, fragment):
    errs = validate.errors(inst, schema)
    check(errs and any(fragment in e["message"] or fragment in e["path"] for e in errs), (fragment, errs))


def test_keywords_positive_and_negative():
    e = validate.errors
    check(not e(3, {"type": "integer"}) and not e(3.0, {"type": "integer"}))
    _bad(3.5, {"type": "integer"}, "expected integer")
    _bad(True, {"type": "number"}, "expected number")
    _bad(1, {"enum": [True, 2]}, "not one of")  # 1 is not true
    _bad("x", {"const": "y"}, "constant")
    _bad(0.5, {"minimum": 1}, "minimum")
    _bad(2, {"exclusiveMaximum": 2}, "not less than")
    _bad("ab", {"minLength": 3}, "shorter")
    _bad("abc", {"pattern": "^[0-9]+$"}, "pattern")
    _bad([1, 1], {"uniqueItems": True}, "unique")
    _bad([1], {"minItems": 2}, "at least")
    _bad([1, "a"], {"items": {"type": "integer"}}, "expected integer")
    _bad({"a": 1}, {"required": ["b"]}, "missing required")
    _bad({"a": 1, "z": 2}, {"properties": {"a": {}}, "additionalProperties": False}, "unexpected property")
    _bad({"a": "s"}, {"properties": {"a": {"type": "number"}}}, "expected number")
    _bad({"x1": "s"}, {"patternProperties": {"^x": {"type": "number"}}}, "expected number")
    check(not e({"a": 1}, {"properties": {"a": {}}, "additionalProperties": {"type": "number"}}))
    _bad([1, 2], {"contains": {"const": 3}}, "contains")
    _bad(5, {"oneOf": [{"type": "number"}, {"minimum": 0}]}, "2 of the oneOf" if False else "oneOf")
    _bad("s", {"anyOf": [{"type": "number"}, {"type": "null"}]}, "anyOf")
    _bad(5, {"not": {"type": "number"}}, "not")
    check(not e(None, {"type": ["string", "null"]}))
    check(not e("x", {"format": "uri", "title": "ignored", "description": "ignored"}))


def test_if_then_else_and_refs():
    schema = {
        "$defs": {"pos": {"type": "number", "exclusiveMinimum": 0}},
        "type": "object",
        "properties": {"v": {"$ref": "#/$defs/pos"}},
        "if": {"properties": {"kind": {"const": "a"}}, "required": ["kind"]},
        "then": {"required": ["v"]},
        "else": {"required": ["w"]},
    }
    check(not validate.errors({"kind": "a", "v": 2}, schema))
    _bad({"kind": "a"}, schema, "missing required property 'v'")
    _bad({"kind": "b"}, schema, "missing required property 'w'")
    _bad({"kind": "a", "v": -1}, schema, "not greater than")
    errs = validate.errors({"kind": "a", "v": "s"}, schema)
    check(errs[0]["path"] == "/v", errs)


def test_unsupported_keyword_is_loud():
    for bad in ({"unevaluatedProperties": False}, {"$ref": "https://example.invalid/x.json"}):
        try:
            validate.errors({}, bad)
        except validate.SchemaError:
            continue
        raise AssertionError("expected SchemaError for %r" % bad)


def test_kit_examples_validate_and_names_are_inferred():
    for name in sorted(os.listdir(EX)):
        if name.endswith(".json"):
            res = validate.validate_file(os.path.join(EX, name))
            check(res["ok"], (name, res["errors"]))
    check(validate.infer_schema_name("projects/p/elements/e/review-3.json") == "review")
    check(validate.infer_schema_name("recipe.md") == "recipe")
    check(validate.infer_schema_name("provenance.json") == "provenance")
    check(validate.infer_schema_name("notes.json") is None)


def test_spec_negative_cases():
    spec = validate.load_schema("spec")
    base = _load("carpet_tile.spec.json")
    s = copy.deepcopy(base)
    del s["albedo"]
    _bad(s, spec, "albedo")
    s = copy.deepcopy(base)
    s["dimensions"]["gauge"]["source"] = None  # summary level needs a citation
    _bad(s, spec, "source")
    s = copy.deepcopy(base)
    s["dimensions"]["pileHeight"]["readLevel"] = "measured"  # measured needs an http(s) source
    _bad(s, spec, "pattern")
    s = copy.deepcopy(base)
    del s["dimensions"]["jointWidth"]["nullReason"]
    _bad(s, spec, "nullReason")
    s = copy.deepcopy(base)
    del s["roughness"]["note"]  # assumed needs a note
    _bad(s, spec, "note")
    s = copy.deepcopy(base)
    s["kind"] = "gadget"
    _bad(s, spec, "not one of")
    s = copy.deepcopy(base)
    s["surprise"] = 1
    _bad(s, spec, "unexpected property")


def test_recipe_review_verify_provenance_negative_cases():
    rec = _load("carpet_tile.recipe.json")
    s = copy.deepcopy(rec)
    del s["layers"][4]["cause"]
    _bad(s, validate.load_schema("recipe"), "cause")
    s = copy.deepcopy(rec)
    s["layers"][1]["params"][0]["min"] = "low"
    _bad(s, validate.load_schema("recipe"), "expected number")
    s = copy.deepcopy(rec)
    s["layers"][0]["id"] = "Base Colour"
    _bad(s, validate.load_schema("recipe"), "pattern")

    rev = _load("carpet_tile.review.json")
    s = copy.deepcopy(rev)
    s["round"] = "B"
    s.pop("scores", None)
    _bad(s, validate.load_schema("review"), "scores")
    s = copy.deepcopy(rev)
    s["items"][0]["id"] = "item-1"
    _bad(s, validate.load_schema("review"), "pattern")

    ver = _load("carpet_tile.verify.json")
    s = copy.deepcopy(ver)
    s["items"][0]["status"] = "not_applied"
    s["items"][0].pop("decision", None)
    _bad(s, validate.load_schema("verify"), "decision")

    prov = _load("carpet_tile.provenance.json")
    s = copy.deepcopy(prov)
    game = next(e for e in s["entries"] if e["licence"]["class"] == "commercial_game_media")
    game["committed"] = True
    _bad(s, validate.load_schema("provenance"), "constant")
    s = copy.deepcopy(prov)
    game = next(e for e in s["entries"] if e["licence"]["class"] == "commercial_game_media")
    game["allowedUses"] = ["reference", "ship_in_game"]
    _bad(s, validate.load_schema("provenance"), "constant")
    s = copy.deepcopy(prov)
    attr = next(e for e in s["entries"] if e["licence"]["class"] == "open_attribution")
    del attr["licence"]["attribution"]
    _bad(s, validate.load_schema("provenance"), "attribution")


def test_recipe_md_front_matter_and_cli_exit_code():
    d = tmpdir()
    rec = _load("carpet_tile.recipe.json")
    path = os.path.join(d, "recipe.md")
    with open(path, "w") as fh:
        fh.write("---\n%s\n---\n\n# Layers\nprose\n" % json.dumps(rec, indent=1))
    check(validate.validate_file(path)["ok"])
    bad = os.path.join(d, "spec.json")
    with open(bad, "w") as fh:
        fh.write("{ not json")
    res = validate.validate_file(bad)
    check(not res["ok"] and "not valid JSON" in res["errors"][0]["message"])
    out = subprocess.run(
        ["bash", os.path.join(ROOT, "bin", "rk"), "validate", bad], capture_output=True, text=True
    )
    check(out.returncode == 1 and "RESULT rk_validate" in out.stdout, (out.returncode, out.stdout, out.stderr))
    good = os.path.join(EX, "carpet_tile.spec.json")
    out = subprocess.run(
        ["bash", os.path.join(ROOT, "bin", "rk"), "validate", good], capture_output=True, text=True
    )
    check(out.returncode == 0, (out.stdout, out.stderr))
