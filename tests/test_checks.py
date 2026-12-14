"""rk check: provenance, literals, schemas and the checks.json writer (pure Python parts)."""

import copy
import json
import os
import subprocess

from helpers import ROOT, check, element, tmpdir

from realism_kit import checks, validate

EX = os.path.join(ROOT, "schemas", "examples")


def _ex(name):
    with open(os.path.join(EX, name)) as fh:
        return json.load(fh)


def _item(chk, fragment):
    for i in chk.items:
        if fragment in i["name"]:
            return i
    raise AssertionError("no item %r in %s" % (fragment, [i["name"] for i in chk.items]))


def _git(directory):
    subprocess.run(["git", "init", "-q", directory], check=True)
    subprocess.run(["git", "-C", directory, "config", "user.email", "t@example.invalid"], check=True)
    subprocess.run(["git", "-C", directory, "config", "user.name", "t"], check=True)


def test_provenance_passes_on_the_example():
    d = element(_ex("carpet_tile.spec.json"), _ex("carpet_tile.provenance.json"))
    res = checks.check_provenance(d)
    check(res.status in (checks.PASS, checks.WARN), (res.status, res.items))
    check(not [i for i in res.items if i["status"] == checks.FAIL])
    check(_item(res, "listed ref_01")["status"] == checks.PASS)


def test_provenance_missing_file_and_bad_schema():
    d = element(_ex("carpet_tile.spec.json"))
    check(checks.check_provenance(d).status == checks.FAIL)
    bad = _ex("carpet_tile.provenance.json")
    del bad["entries"][0]["licence"]
    res = checks.check_provenance(element(_ex("carpet_tile.spec.json"), bad))
    check(res.status == checks.FAIL and _item(res, "schema")["status"] == checks.FAIL)


def test_provenance_rejects_unlisted_refs_and_overreaching_uses():
    spec, prov = _ex("carpet_tile.spec.json"), _ex("carpet_tile.provenance.json")
    d = element(spec, prov, {"work/refs/stray.jpg": "x", "work/refs/ref_02.jpg": "x"})
    res = checks.check_provenance(d)
    check(_item(res, "stray.jpg")["status"] == checks.FAIL)
    check(_item(res, "ref_02.jpg")["status"] == checks.PASS)
    # a datasheet may not be shipped
    p2 = copy.deepcopy(prov)
    sheet = next(e for e in p2["entries"] if e["licence"]["class"] == "manufacturer_datasheet")
    sheet["allowedUses"] = ["reference", "ship_in_game"]
    res = checks.check_provenance(element(spec, p2))
    check(_item(res, "entry %s" % sheet["id"])["status"] == checks.FAIL)
    # a spec reference with no entry
    s2 = copy.deepcopy(spec)
    s2["references"].append("ref_99")
    res = checks.check_provenance(element(s2, prov))
    check(_item(res, "listed ref_99")["status"] == checks.FAIL)
    # export.json naming an id whose uses cover no shipping use
    res = checks.check_provenance(element(spec, prov, {"export.json": json.dumps({"provenance": ["ref_03"]})}))
    check(any(i["status"] == checks.FAIL and "shipping use" in i["name"] for i in res.items), res.items)


def test_provenance_fails_when_refs_are_committed():
    spec, prov = _ex("carpet_tile.spec.json"), _ex("carpet_tile.provenance.json")
    d = element(spec, prov, {"work/refs/ref_02.jpg": "x"})
    _git(d)
    subprocess.run(["git", "-C", d, "add", "-f", "work/refs/ref_02.jpg"], check=True)
    res = checks.check_provenance(d)
    check(_item(res, "no refs/")["status"] == checks.FAIL, res.items)
    d2 = element(spec, prov)
    _git(d2)
    subprocess.run(["git", "-C", d2, "add", "-A"], check=True)
    check(_item(checks.check_provenance(d2), "no refs/")["status"] == checks.PASS)


def test_provenance_sha256_mismatch():
    spec, prov = _ex("carpet_tile.spec.json"), _ex("carpet_tile.provenance.json")
    ent = next(e for e in prov["entries"] if e["id"] == "ref_02")
    ent["sha256"] = "0" * 64
    d = element(spec, prov, {"work/refs/ref_02.jpg": "pixels"})
    check(_item(checks.check_provenance(d), "entry ref_02")["status"] == checks.FAIL)


def test_literals_flags_dimensions_and_allows_small_numbers():
    src = '''
"""Docstring with 12.5 in it is ignored."""
import json
spec = json.load(open("spec.json"))
width = spec["dimensions"]["width"]["value"]   # fine
legs = 4
half = width * 0.5
angle = 90
eps = 1e-6
bad_len = units.m(0.45)
bad_lumens = 2850
colour = "#A39A74"
ok_marked = 0.225  # rk: literal-ok engine constant from the profile
render(samples=128, seed=17)
'''
    hits = checks.scan_literals(src, "build_x.py")
    toks = sorted(h["token"] for h in hits)
    check(toks == ['"#A39A74"', "0.45", "2850"], toks)
    check(all(h["line"] > 0 and h["file"] == "build_x.py" for h in hits))
    check(checks.scan_literals("x = (1, 2, 3, 0.0, 1.0)\n") == [])


def test_check_literals_reports_file_line_and_missing_spec_read():
    d = element({"element": "e"}, None, {"build_e.py": "x = 0.31\n", "build_good.py": "import json\nspec = json.load(open('spec.json'))\nw = spec['a']\n"})
    res = checks.check_literals(d)
    fails = [i for i in res.items if i["status"] == checks.FAIL]
    check(any(i["name"] == "build_e.py:1" for i in fails), res.items)
    check(any("never loads spec.json" in i["message"] for i in fails))
    check(any(i["status"] == checks.PASS and "build_good" in i["name"] for i in res.items))
    res = checks.check_literals(element({"element": "e"}))
    check(res.status == checks.SKIP)


def test_checks_json_merge_keeps_manual_rows_and_validates():
    d = element(_ex("carpet_tile.spec.json"), _ex("carpet_tile.provenance.json"))
    with open(os.path.join(d, "checks.json"), "w") as fh:
        json.dump(
            {"schemaVersion": 1, "element": "carpet_tile", "ok": True,
             "results": [{"check": "mesh", "status": "pass", "method": "manual", "summary": "by hand"}]}, fh)
    doc = checks.write_checks(d, [checks.check_provenance(d), checks.check_schemas(d)])
    names = [r["check"] for r in doc["results"]]
    check(names == ["schemas", "mesh", "provenance"] or set(names) == {"mesh", "provenance", "schemas"}, names)
    check(next(r for r in doc["results"] if r["check"] == "mesh")["method"] == "manual")
    check(doc["ok"] is True)
    res = validate.validate_file(os.path.join(d, "checks.json"))
    check(res["ok"], res["errors"])
    # a failing check flips ok and replaces only its own row
    bad = checks.Check("provenance")
    bad.add("x", checks.FAIL, "no")
    doc = checks.write_checks(d, [bad])
    check(doc["ok"] is False and len(doc["results"]) == 3)


def test_check_schemas_flags_an_invalid_state_file():
    spec = _ex("carpet_tile.spec.json")
    del spec["albedo"]
    res = checks.check_schemas(element(spec))
    check(res.status == checks.FAIL and _item(res, "spec.json")["status"] == checks.FAIL)
    check(checks.check_schemas(element(_ex("carpet_tile.spec.json"))).status == checks.PASS)


def test_cli_exit_codes_for_pure_checks():
    spec, prov = _ex("carpet_tile.spec.json"), _ex("carpet_tile.provenance.json")
    rk = os.path.join(ROOT, "bin", "rk")
    good = element(spec, prov)
    out = subprocess.run(["bash", rk, "check", "provenance", "--dir", good, "--no-write"], capture_output=True, text=True)
    check(out.returncode == 0 and "RESULT rk_check" in out.stdout, (out.returncode, out.stdout, out.stderr))
    bad = element(spec, None)
    out = subprocess.run(["bash", rk, "check", "provenance", "--dir", bad, "--no-write"], capture_output=True, text=True)
    check(out.returncode == 1, (out.returncode, out.stdout))


def test_provenance_reference_only_copy_anywhere_in_the_kit_fails():
    import hashlib

    spec, prov = _ex("carpet_tile.spec.json"), _ex("carpet_tile.provenance.json")
    game = next(e for e in prov["entries"] if e["licence"]["class"] == "commercial_game_media")
    # by path: a copy in the git-ignored work/refs/ still fails
    game["localPath"] = "refs/frame.png"
    d = element(spec, prov, {"work/refs/frame.png": "pixels"})
    res = checks.check_provenance(d, kit_root=tmpdir())
    check(_item(res, "reference-only %s" % game["id"])["status"] == checks.FAIL, res.items)
    # by hash: the same bytes elsewhere in the kit tree
    game["localPath"] = None
    game["sha256"] = hashlib.sha256(b"secret frame").hexdigest()
    root = element(None, None, {"somewhere/deep/copy.bin": "secret frame"})
    res = checks.check_provenance(element(spec, prov), kit_root=root)
    check(_item(res, "reference-only %s" % game["id"])["status"] == checks.FAIL, res.items)
    res = checks.check_provenance(element(spec, prov), kit_root=tmpdir())
    check(_item(res, "reference-only %s" % game["id"])["status"] == checks.PASS)
