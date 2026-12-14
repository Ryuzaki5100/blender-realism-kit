"""checks: the machine gates of the stage files, as code. This module is pure Python (no bpy).

    rk check <mesh|maps|lights|images|provenance|roundtrip|literals|schemas|all> --dir <element dir>

The checks that read pixels or meshes live in :mod:`realism_kit.checks_scene` (they need Blender);
the ones here (provenance, literals, schemas, the spec readers, the ``checks.json`` writer) run in
plain Python.

Result model. A check returns a :class:`Check`: a name, a list of items (one measured fact each:
``pass`` / ``fail`` / ``warn`` / ``skip`` with the measured value and the limit it was held to) and
an overall status: ``fail`` if any item fails, else ``warn`` if any warns, else ``skip`` when every
item was skipped (or there are none), else ``pass``. ``warn`` is for facts that cannot be confirmed
(for example an engine limit that is still ``null``); it does not fail the gate. ``checks.json`` in
the element directory keeps one row per check, replacing that check's row on every run and leaving
the others (manual rows included) alone.

Where numbers come from. Sizes, albedo, roughness, lights and budgets are read from ``spec.json``
of the element directory (``schemas/spec.schema.json``); engine facts from the engine profile
(``realism_kit/export/engines/<engine>.json``); nothing is typed into a check except the tolerances
below, each of which is a parameter with a stated default.
"""

# ruff: noqa: E501
import ast
import io
import json
import os
import re
import subprocess
import tokenize

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PASS, FAIL, WARN, SKIP = "pass", "fail", "warn", "skip"
CHECKS = ("schemas", "mesh", "maps", "lights", "images", "provenance", "roundtrip", "literals")

# Tolerances (parameters of the checks, defaults here so the stage files can name them).
DIM_TOLERANCE = 0.02  # relative; stage 3 asks for 2 percent
SEAM_RATIO_MAX = 2.0  # wrap seam over typical neighbour difference; kit bakes measure 0.4-1.8
SEAM_ABS_OK = 0.004  # a seam this small (mean abs diff, 0..1) passes whatever the ratio
LIGHT_KELVIN_TOL = 0.01  # relative
LIGHT_LUMENS_TOL = 0.05  # relative
LIGHT_RGB_TOL = 0.02  # per channel, linear
MAX_IMAGE_EDGE = 2576
MIN_IMAGE_WIDTH = 200
APPROVED_MAX_EDGE = 1024


class Check:
    """One check's items and overall status."""

    def __init__(self, name, command=None):
        self.name = name
        self.command = command
        self.items = []

    def add(self, name, status, message="", value=None, limit=None):
        item = {"name": name, "status": status}
        if message:
            item["message"] = message
        if value is not None:
            item["value"] = value
        if limit is not None:
            item["limit"] = limit
        self.items.append(item)
        return status == PASS

    @property
    def status(self):
        states = [i["status"] for i in self.items]
        if FAIL in states:
            return FAIL
        if WARN in states:
            return WARN
        if not states or all(s == SKIP for s in states):
            return SKIP
        return PASS

    @property
    def ok(self):
        return self.status != FAIL

    def summary(self):
        n = {s: sum(1 for i in self.items if i["status"] == s) for s in (PASS, FAIL, WARN, SKIP)}
        return "%d pass, %d fail, %d warn, %d skip" % (n[PASS], n[FAIL], n[WARN], n[SKIP])

    def to_dict(self):
        out = {"check": self.name, "status": self.status, "method": "rk", "summary": self.summary()}
        if self.command:
            out["command"] = self.command
        out["items"] = self.items
        return out


def skipped(name, why):
    """A check that had nothing to look at."""
    c = Check(name)
    c.add("inputs", SKIP, why)
    return c


# ---- element directory ----------------------------------------------------------------------------
def load_json(path):
    with open(path) as fh:
        return json.load(fh)


class Element:
    """The element directory ``{dir}`` and its conventional files."""

    def __init__(self, directory):
        self.dir = os.path.abspath(directory)
        if not os.path.isdir(self.dir):
            raise ValueError("element directory %s does not exist" % self.dir)
        self.work = os.path.join(self.dir, "work")
        self.spec_path = os.path.join(self.dir, "spec.json")
        self._spec = None

    @property
    def spec(self):
        """spec.json as a dict, or None when the file is absent."""
        if self._spec is None and os.path.isfile(self.spec_path):
            self._spec = load_json(self.spec_path)
        return self._spec

    @property
    def id(self):
        spec = self.spec
        return (spec or {}).get("element") or os.path.basename(self.dir)

    def path(self, *parts):
        return os.path.join(self.dir, *parts)

    def build_scripts(self):
        return sorted(
            os.path.join(self.dir, f)
            for f in os.listdir(self.dir)
            if re.match(r"build_.*\.py$", f)
        )


# ---- spec readers -------------------------------------------------------------------------------
def spec_number_range(sourced):
    """``(lo, hi)`` from a spec ``sourced`` object whose value is a number or ``[lo, hi]``; None
    when the value is null or has another shape."""
    if not isinstance(sourced, dict):
        return None
    v = sourced.get("value")
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v), float(v)
    if isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v):
        return float(min(v)), float(max(v))
    return None


def spec_albedo_range(spec):
    """``(lo_rgb, hi_rgb)`` linear from ``spec.albedo`` ([r,g,b] or [[r,g,b],[r,g,b]]); None if null."""
    v = ((spec or {}).get("albedo") or {}).get("value")
    if not isinstance(v, list):
        return None
    if len(v) == 3 and all(isinstance(x, (int, float)) for x in v):
        return tuple(float(x) for x in v), tuple(float(x) for x in v)
    if len(v) == 2 and all(isinstance(r, list) and len(r) == 3 for r in v):
        lo = tuple(min(float(a), float(b)) for a, b in zip(*v))
        hi = tuple(max(float(a), float(b)) for a, b in zip(*v))
        return lo, hi
    return None


# Which spec dimension is which bounding-box axis (Blender axes, Z up). A name that is not listed
# is not compared with the mesh (it may be a pile height or a gauge); pass --expect to override.
DIM_AXES = {
    "x": ("width", "tileEdge", "edge", "diameter"),
    "y": ("depth", "tileEdge", "edge", "diameter"),
    "z": ("height", "overallHeight"),
    "smallest": ("thickness",),
    "largest": ("length",),
}


def dimension_expectations(spec, overrides=None):
    """``({axis: (lo, hi, spec key)}, [unmatched dimension keys])`` for the mesh size check.
    ``axis`` is x, y, z, smallest or largest. ``overrides``: ``{"x": (lo, hi) | number}``."""
    expect = {}
    dims = (spec or {}).get("dimensions") or {}
    matched = set()
    for axis, names in DIM_AXES.items():
        for name in names:
            rng = spec_number_range(dims.get(name))
            if rng and axis not in expect:
                expect[axis] = (rng[0], rng[1], name)
                matched.add(name)
    for axis, val in (overrides or {}).items():
        lo, hi = (val, val) if isinstance(val, (int, float)) else val
        expect[axis] = (float(lo), float(hi), "--expect")
    unmatched = sorted(k for k in dims if k not in matched)
    return expect, unmatched


def parse_expect(items):
    """``["x=0.5", "z=1.8,2.0"]`` -> ``{"x": 0.5, "z": (1.8, 2.0)}``."""
    out = {}
    for item in items or []:
        axis, _, val = item.partition("=")
        if axis not in DIM_AXES or not val:
            raise ValueError("--expect wants axis=metres (axis one of %s), got %r" % ("/".join(DIM_AXES), item))
        nums = [float(x) for x in val.split(",")]
        out[axis] = nums[0] if len(nums) == 1 else (min(nums), max(nums))
    return out


def within(value, lo, hi, tol):
    """``lo*(1-tol) <= value <= hi*(1+tol)`` (relative tolerance; both ends positive)."""
    return lo * (1.0 - tol) - 1e-9 <= value <= hi * (1.0 + tol) + 1e-9


def engine_profile(name=None):
    """Engine profile dict for ``name`` (bundled name or path), else the project's engine, else None."""
    from . import export, units

    if name is None:
        try:
            name = units.load_project()["engine"]
        except Exception:  # noqa: BLE001 - no project file: checks run without a profile
            return None
    try:
        return export.load_engine(name)
    except ValueError:
        return None


# ---- provenance --------------------------------------------------------------------------------
# From docs/licences.md. What each licence class may be used for. Anything not in a class's `uses`
# is refused by the check; `commit` says whether a copy may be in version control.
LICENCE_CLASSES = {
    "cc0": {"uses": {"reference", "measured_values", "texture_source", "ship_in_game", "commit_to_repo", "image_to_3d_input"}, "commit": True},
    "open_attribution": {"uses": {"reference", "measured_values", "texture_source", "ship_in_game", "commit_to_repo", "image_to_3d_input"}, "commit": True},
    "permissive": {"uses": {"reference", "measured_values", "texture_source", "ship_in_game", "commit_to_repo", "image_to_3d_input"}, "commit": True},
    "own_work": {"uses": {"reference", "measured_values", "texture_source", "ship_in_game", "commit_to_repo", "image_to_3d_input"}, "commit": True},
    "manufacturer_datasheet": {"uses": {"reference", "measured_values"}, "commit": False},
    "commercial_game_media": {"uses": {"reference"}, "commit": False},
    "proprietary_other": {"uses": {"reference", "measured_values"}, "commit": False},
    "unknown": {"uses": {"reference", "measured_values"}, "commit": False},
}
SHIPPING_USES = {"ship_in_game", "texture_source", "commit_to_repo", "image_to_3d_input"}


def _git_files(directory):
    """Tracked files under ``directory`` (relative paths), or None when it is not in a git repo."""
    try:
        res = subprocess.run(
            ["git", "-C", directory, "ls-files", "--", "."], capture_output=True, text=True, timeout=20
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if res.returncode != 0:
        return None
    return [line for line in res.stdout.splitlines() if line]


def _norm(p):
    return os.path.normpath(p).lstrip("./")


def check_provenance(element, kit_root=None):
    """Every third-party input is listed with an allowed licence; nothing from ``refs/`` is committed.

    * ``provenance.json`` exists and validates against the schema;
    * every id in ``spec.references`` and in ``bake.json`` / ``export.json`` (``provenance`` or
      ``provenanceIds`` list) has an entry;
    * every entry's licence class is known; its ``allowedUses`` stay inside what the class permits
      (``LICENCE_CLASSES``, from docs/licences.md); a class that may not be committed has
      ``committed: false``; open attribution carries a credit line;
    * every file in ``{work}/refs/`` is some entry's ``localPath``; an entry with a ``sha256`` and a
      file on disk matches it;
    * ``git ls-files`` of the element directory lists nothing under ``refs/`` or ``work/``;
    * a reference-only row (class ``commercial_game_media``, or ``allowedUses`` inside
      ``["reference"]``) has no copy anywhere in the kit tree (``kit_root``, default this checkout),
      git-ignored or not: no file at its ``localPath`` (relative to the element or ``work/``) and no
      file with its ``sha256``. docs/licences.md: such media is never copied into a repository.
    """
    from . import validate

    el = element if isinstance(element, Element) else Element(element)
    c = Check("provenance", "rk check provenance --dir %s" % el.dir)
    path = el.path("provenance.json")
    if not os.path.isfile(path):
        c.add("provenance.json", FAIL, "missing: every element needs its provenance ledger")
        return c
    res = validate.validate_file(path, "provenance")
    c.add(
        "schema",
        PASS if res["ok"] else FAIL,
        "" if res["ok"] else "; ".join("%s %s" % (e["path"], e["message"]) for e in res["errors"][:5]),
    )
    if not res["ok"]:
        return c
    entries = load_json(path)["entries"]
    by_id = {e["id"]: e for e in entries}
    if len(by_id) != len(entries):
        c.add("unique ids", FAIL, "an id is used twice")

    for e in entries:
        label = "entry %s" % e["id"]
        cls = e["licence"]["class"]
        rules = LICENCE_CLASSES.get(cls)
        if rules is None:
            c.add(label, FAIL, "licence class %r is not in the allowed table" % cls)
            continue
        extra = sorted(set(e["allowedUses"]) - rules["uses"])
        problems = []
        if extra:
            problems.append("class %s may not be used for %s" % (cls, ", ".join(extra)))
        if e["committed"] and not rules["commit"]:
            problems.append("class %s may not be committed" % cls)
        if e["committed"] and "commit_to_repo" not in e["allowedUses"]:
            problems.append("committed but allowedUses lacks commit_to_repo")
        if cls == "open_attribution" and not e["licence"].get("attribution"):
            problems.append("open attribution without a credit line")
        local = e.get("localPath")
        if local:
            on_disk = os.path.join(el.dir, local) if not os.path.isabs(local) else local
            if not os.path.isfile(on_disk):
                on_disk = os.path.join(el.work, local)
            if e.get("sha256") and os.path.isfile(on_disk):
                import hashlib

                with open(on_disk, "rb") as fh:
                    digest = hashlib.sha256(fh.read()).hexdigest()
                if digest != e["sha256"]:
                    problems.append("sha256 does not match the file")
            if e["committed"] and re.search(r"(^|/)(refs|work)/", _norm(local)):
                problems.append("committed entry points into refs/ or work/")
        if problems:
            c.add(label, FAIL, "; ".join(problems))
        elif cls in ("unknown", "proprietary_other"):
            c.add(label, WARN, "licence %s: reference and measured values only" % cls)
        else:
            c.add(label, PASS, "%s, uses %s" % (cls, ",".join(e["allowedUses"])))

    wanted = {}
    spec = el.spec or {}
    for ref in spec.get("references", []) or []:
        wanted.setdefault(ref, "spec.references")
    for rec in ("bake.json", "export.json"):
        if os.path.isfile(el.path(rec)):
            data = load_json(el.path(rec))
            for key in ("provenance", "provenanceIds"):
                for ref in data.get(key, []) or []:
                    wanted.setdefault(ref, rec)
                    ent = by_id.get(ref)
                    if ent and not (SHIPPING_USES & set(ent["allowedUses"])):
                        c.add("shipping use of %s" % ref, FAIL, "%s uses it but allowedUses covers no shipping use" % rec)
    for ref, where in sorted(wanted.items()):
        c.add("listed %s" % ref, PASS if ref in by_id else FAIL, "" if ref in by_id else "%s names it, provenance.json does not" % where)

    _check_reference_only_copies(c, el, entries, kit_root or ROOT)
    refs_dir = os.path.join(el.work, "refs")
    if os.path.isdir(refs_dir):
        listed = {_norm(e["localPath"]) for e in entries if e.get("localPath")}
        listed |= {os.path.basename(p) for p in listed}
        for dirpath, _, files in os.walk(refs_dir):
            for f in sorted(files):
                if f.startswith("."):
                    continue
                rel = os.path.relpath(os.path.join(dirpath, f), el.work)
                ok = _norm(rel) in listed or f in listed
                c.add("ref file %s" % rel, PASS if ok else FAIL, "" if ok else "no provenance entry has this localPath")
    tracked = _git_files(el.dir)
    if tracked is None:
        c.add("no refs/ committed", WARN, "not inside a git repository; could not list tracked files")
    else:
        bad = [t for t in tracked if re.search(r"(^|/)(refs|work)/", t)]
        c.add("no refs/ committed", FAIL if bad else PASS, ("tracked: " + ", ".join(bad[:5])) if bad else "")
    return c


def _is_reference_only(e):
    return e["licence"]["class"] == "commercial_game_media" or set(e["allowedUses"]) <= {"reference"}


def _check_reference_only_copies(c, el, entries, kit_root):
    import hashlib

    rows = [e for e in entries if _is_reference_only(e)]
    if not rows:
        return
    found = {e["id"]: [] for e in rows}
    for e in rows:
        local = e.get("localPath")
        if local and not os.path.isabs(local):
            for base in (el.dir, el.work):
                if os.path.isfile(os.path.join(base, local)):
                    found[e["id"]].append(os.path.join(base, local))
    by_sha = {e["sha256"]: e["id"] for e in rows if e.get("sha256")}
    if by_sha:
        for dirpath, dirs, files in os.walk(kit_root):
            dirs[:] = [d for d in dirs if d != ".git"]
            for f in files:
                path = os.path.join(dirpath, f)
                try:
                    if os.path.islink(path) or os.path.getsize(path) > 200_000_000:
                        continue
                    with open(path, "rb") as fh:
                        digest = hashlib.sha256(fh.read()).hexdigest()
                except OSError:
                    continue
                if digest in by_sha:
                    found[by_sha[digest]].append(path)
    for e in rows:
        hits = sorted(set(found[e["id"]]))
        label = "reference-only %s has no copy in the kit" % e["id"]
        if hits:
            c.add(label, FAIL, "copy inside the kit tree: %s" % ", ".join(os.path.relpath(h, kit_root) for h in hits[:4]))
        else:
            c.add(label, PASS)


# ---- literals ----------------------------------------------------------------------------------
SMALL_INT_MAX = 10
INT_WHITELIST = {90, 180, 270, 360, 255}  # angles in degrees, 8-bit colour channel scale
FLOAT_WHITELIST = {0.0, 1.0, 0.5, 2.0}
IGNORED_KEYWORDS = {"seed", "samples", "segments", "resolution", "size_px", "iterations", "count"}
HEX_COLOUR = re.compile(r"^#?[0-9A-Fa-f]{6}$")
MARKER = "rk: literal-ok"


def scan_literals(source, filename="<string>"):
    """Numeric literals in ``source`` that could be a dimension, albedo or light value: a list of
    ``{"file", "line", "col", "token", "kind", "text"}``.

    Allowed without comment: integers 0..10, the angles 90/180/270/360, 255, the floats 0.0, 1.0,
    0.5 and 2.0, negative-exponent floats (tolerances like 1e-6), anything passed as a keyword
    called seed/samples/segments/resolution/count, and any line carrying the comment
    ``# rk: literal-ok <why>``. Hex colour strings (``"#A39A74"``) are flagged as albedo literals.
    Docstrings and comments are never scanned."""
    lines = source.splitlines()
    found = []
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError) as exc:
        return [{"file": filename, "line": 0, "col": 0, "token": "", "kind": "unparsable", "text": str(exc)}]
    # docstring positions: expression statements that are only a string
    doc_lines = set()
    try:
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Expr) and isinstance(getattr(node, "value", None), ast.Constant) and isinstance(node.value.value, str):
                doc_lines.update(range(node.lineno, node.end_lineno + 1))
    except SyntaxError:
        pass
    keyword_for = {}  # (line, col) of a number token -> keyword name it is passed as
    prev = []
    for tok in tokens:
        if tok.type in (tokenize.NL, tokenize.NEWLINE, tokenize.COMMENT):
            continue
        if tok.type == tokenize.NUMBER and len(prev) >= 2 and prev[-1].string == "=" and prev[-2].type == tokenize.NAME:
            keyword_for[tok.start] = prev[-2].string
        prev.append(tok)
        prev = prev[-3:]
    for tok in tokens:
        line_no, col = tok.start
        text = lines[line_no - 1] if line_no - 1 < len(lines) else ""
        if MARKER in text or line_no in doc_lines:
            continue
        if tok.type == tokenize.STRING:
            body = tok.string.strip("'\"")
            if HEX_COLOUR.match(body) and body.startswith("#"):
                found.append(_lit(filename, tok, "hex colour", text))
            continue
        if tok.type != tokenize.NUMBER:
            continue
        if keyword_for.get(tok.start) in IGNORED_KEYWORDS:
            continue
        s = tok.string.replace("_", "")
        try:
            if re.match(r"^0[xXbBoO]", s):
                val, kind = int(s, 0), "int"
            elif re.match(r"^[0-9]+$", s):
                val, kind = int(s), "int"
            else:
                val, kind = float(s.rstrip("jJ")), "float"
        except ValueError:
            continue
        if kind == "int":
            if val <= SMALL_INT_MAX or val in INT_WHITELIST:
                continue
        else:
            if val in FLOAT_WHITELIST or re.search(r"[eE]-", s):
                continue
        found.append(_lit(filename, tok, kind, text))
    return found


def _lit(filename, tok, kind, text):
    return {
        "file": filename,
        "line": tok.start[0],
        "col": tok.start[1] + 1,
        "token": tok.string,
        "kind": kind,
        "text": text.strip()[:100],
    }


def check_literals(element, files=None):
    """No dimension, albedo or light literal in the element's build scripts (``build_*.py``, or
    ``files``): every such value is read from spec.json (rule 1 of the conventions)."""
    el = element if isinstance(element, Element) else Element(element)
    c = Check("literals", "rk check literals --dir %s" % el.dir)
    files = list(files) if files else el.build_scripts()
    if not files:
        c.add("build scripts", SKIP, "no build_*.py in %s" % el.dir)
        return c
    for path in files:
        with open(path) as fh:
            src = fh.read()
        rel = os.path.relpath(path, el.dir) if path.startswith(el.dir) else path
        hits = scan_literals(src, rel)
        reads_spec = bool(re.search(r"spec\.json|json\.load", src))
        if not hits:
            c.add(rel, PASS, "no numeric literal that looks like a dimension, albedo or light value")
        else:
            for h in hits[:40]:
                c.add(
                    "%s:%d" % (h["file"], h["line"]),
                    FAIL,
                    "literal %s (%s) at column %d: %s" % (h["token"], h["kind"], h["col"], h["text"]),
                    value=h["token"],
                )
            if len(hits) > 40:
                c.add(rel, FAIL, "%d more literals not listed" % (len(hits) - 40))
            if not reads_spec:
                c.add(rel + " reads spec", FAIL, "the script never loads spec.json; every number must come from it")
    return c


# ---- schemas -----------------------------------------------------------------------------------
STATE_FILES = ("spec.json", "provenance.json", "recipe.md", "recipe.json", "checks.json")


def check_schemas(element):
    """Every state file present in the element directory validates against its schema."""
    from . import validate

    el = element if isinstance(element, Element) else Element(element)
    c = Check("schemas", "rk check schemas --dir %s" % el.dir)
    names = [f for f in STATE_FILES if os.path.isfile(el.path(f))]
    names += sorted(f for f in os.listdir(el.dir) if re.match(r"(review|verify)-\d+\.json$", f))
    if not names:
        c.add("state files", SKIP, "no spec.json, provenance.json, recipe, review or verify files in %s" % el.dir)
    for f in names:
        if f == "recipe.json" and os.path.isfile(el.path("recipe.md")):
            continue
        try:
            res = validate.validate_file(el.path(f))
        except (ValueError, OSError) as exc:
            c.add(f, FAIL, str(exc))
            continue
        msg = "; ".join("%s %s" % (e["path"], e["message"]) for e in res["errors"][:4])
        c.add(f, PASS if res["ok"] else FAIL, msg, value=res["schema"])
    return c


# ---- checks.json ---------------------------------------------------------------------------------
def write_checks(element, checks):
    """Merge ``checks`` (list of :class:`Check`) into ``{dir}/checks.json`` and return the document.
    A check replaces the previous row of the same name; other rows (manual ones too) are kept."""
    from . import kit_info

    el = element if isinstance(element, Element) else Element(element)
    path = el.path("checks.json")
    results = []
    if os.path.isfile(path):
        try:
            results = list(load_json(path).get("results", []))
        except (json.JSONDecodeError, AttributeError):
            results = []
    for chk in checks:
        row = chk.to_dict()
        results = [r for r in results if r.get("check") != row["check"]]
        results.append(row)
    results.sort(key=lambda r: CHECKS.index(r["check"]) if r.get("check") in CHECKS else 99)
    info = kit_info()
    doc = {
        "schemaVersion": 1,
        "element": el.id,
        "kit": {"version": info["version"], "commit": info["commit"]},
        "ok": all(r.get("status") != FAIL for r in results),
        "results": results,
    }
    with open(path, "w") as fh:
        json.dump(doc, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return doc
