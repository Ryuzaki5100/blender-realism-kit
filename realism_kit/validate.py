"""validate: JSON Schema (draft 2020-12, the subset the kit's schemas use) in pure Python.

    python3 -P -m realism_kit.validate <file.json> [--schema spec|recipe|review|verify|provenance|checks|PATH]

No third-party module is needed and nothing is vendored: this is a small validator written for the
kit. It runs without Blender (``bin/rk validate`` uses plain Python when it is 3.11 or newer).

Supported keywords: ``type``, ``enum``, ``const``, ``properties``, ``patternProperties``,
``additionalProperties``, ``required``, ``propertyNames``, ``minProperties``, ``maxProperties``,
``dependentRequired``, ``dependentSchemas``, ``items``, ``prefixItems``, ``contains`` (with
``minContains`` / ``maxContains``), ``minItems``, ``maxItems``, ``uniqueItems``, ``minLength``,
``maxLength``, ``pattern``, ``minimum``, ``maximum``, ``exclusiveMinimum``, ``exclusiveMaximum``,
``multipleOf``, ``allOf``, ``anyOf``, ``oneOf``, ``not``, ``if`` / ``then`` / ``else``, ``$ref`` to
``#`` or ``#/json/pointer`` inside the same file (so ``$defs`` work). ``format`` and the annotation
keywords (``title``, ``description``, ``$comment``, ``examples``, ``default``, ``$schema``, ``$id``)
are ignored. Keywords the validator does not implement and that would change the result
(``unevaluatedProperties``, ``unevaluatedItems``, ``$dynamicRef``, remote ``$ref``) raise
:class:`SchemaError` instead of being skipped silently.

A recipe's front matter (``recipe.md``, JSON between ``---`` fences) is read for ``--schema recipe``.
"""

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEMA_DIRS = (os.path.join(ROOT, "schemas"), os.path.join(ROOT, "realism_kit"))
NAMES = ("spec", "recipe", "review", "verify", "provenance", "checks", "compare", "space-plan")

_UNSUPPORTED = ("unevaluatedProperties", "unevaluatedItems", "$dynamicRef", "$recursiveRef")


class SchemaError(ValueError):
    """The schema uses something this validator does not implement, or is malformed."""


def _is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _is_integer(v):
    return isinstance(v, int) and not isinstance(v, bool) or (isinstance(v, float) and v.is_integer())


_TYPES = {
    "null": lambda v: v is None,
    "boolean": lambda v: isinstance(v, bool),
    "integer": _is_integer,
    "number": _is_number,
    "string": lambda v: isinstance(v, str),
    "array": lambda v: isinstance(v, list),
    "object": lambda v: isinstance(v, dict),
}


def _equal(a, b):
    """JSON equality: 1 != true, 1 == 1.0, deep for lists and objects."""
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if _is_number(a) and _is_number(b):
        return a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_equal(a[k], b[k]) for k in a)
    return type(a) is type(b) and a == b


def _pointer(root, ref):
    if ref == "#":
        return root
    if not ref.startswith("#/"):
        raise SchemaError("only same-file $ref ('#' or '#/...') is supported, got %r" % ref)
    node = root
    for part in ref[2:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        if isinstance(node, list):
            node = node[int(part)]
        elif isinstance(node, dict) and part in node:
            node = node[part]
        else:
            raise SchemaError("$ref %r does not resolve (missing %r)" % (ref, part))
    return node


def _join(path, key):
    return "%s/%s" % (path, str(key).replace("~", "~0").replace("/", "~1"))


class _Validator:
    def __init__(self, root):
        self.root = root

    def errors(self, inst, schema, path=""):
        """List of ``{"path", "message"}`` for ``inst`` against ``schema``."""
        if schema is True or schema == {}:
            return []
        if schema is False:
            return [{"path": path or "/", "message": "no value is allowed here"}]
        if not isinstance(schema, dict):
            raise SchemaError("a schema must be an object or a boolean, got %r" % (schema,))
        for key in _UNSUPPORTED:
            if key in schema:
                raise SchemaError("keyword %r is not supported by the kit validator" % key)
        out = []

        def add(message, at=path):
            out.append({"path": at or "/", "message": message})

        if "$ref" in schema:
            out += self.errors(inst, _pointer(self.root, schema["$ref"]), path)

        if "type" in schema:
            types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
            for t in types:
                if t not in _TYPES:
                    raise SchemaError("unknown type %r" % t)
            if not any(_TYPES[t](inst) for t in types):
                add("expected %s, got %s" % (" or ".join(types), _name(inst)))
                return out  # the keywords below assume the type
        if "enum" in schema and not any(_equal(inst, v) for v in schema["enum"]):
            add("%s is not one of %s" % (_show(inst), json.dumps(schema["enum"])))
        if "const" in schema and not _equal(inst, schema["const"]):
            add("expected the constant %s, got %s" % (_show(schema["const"]), _show(inst)))

        if _is_number(inst):
            for kw, bad, text in (
                ("minimum", lambda v, b: v < b, "less than the minimum"),
                ("maximum", lambda v, b: v > b, "greater than the maximum"),
                ("exclusiveMinimum", lambda v, b: v <= b, "not greater than"),
                ("exclusiveMaximum", lambda v, b: v >= b, "not less than"),
            ):
                if kw in schema and bad(inst, schema[kw]):
                    add("%s is %s %s" % (_show(inst), text, _show(schema[kw])))
            if "multipleOf" in schema:
                q = inst / schema["multipleOf"]
                if abs(q - round(q)) > 1e-9:
                    add("%s is not a multiple of %s" % (_show(inst), schema["multipleOf"]))

        if isinstance(inst, str):
            if "minLength" in schema and len(inst) < schema["minLength"]:
                add("string is shorter than %d characters" % schema["minLength"])
            if "maxLength" in schema and len(inst) > schema["maxLength"]:
                add("string is longer than %d characters" % schema["maxLength"])
            if "pattern" in schema and not re.search(schema["pattern"], inst):
                add("%s does not match the pattern %s" % (_show(inst), schema["pattern"]))

        if isinstance(inst, list):
            self._array(inst, schema, path, out)
        if isinstance(inst, dict):
            self._object(inst, schema, path, out)

        for sub in schema.get("allOf", []):
            out += self.errors(inst, sub, path)
        if "anyOf" in schema:
            tries = [self.errors(inst, sub, path) for sub in schema["anyOf"]]
            if not any(not t for t in tries):
                add("matches none of the anyOf alternatives; closest: " + _closest(tries))
        if "oneOf" in schema:
            tries = [self.errors(inst, sub, path) for sub in schema["oneOf"]]
            ok = sum(1 for t in tries if not t)
            if ok == 0:
                add("matches none of the oneOf alternatives; closest: " + _closest(tries))
            elif ok > 1:
                add("matches %d of the oneOf alternatives, expected exactly one" % ok)
        if "not" in schema and not self.errors(inst, schema["not"], path):
            add("must not match the 'not' schema")
        if "if" in schema:
            if not self.errors(inst, schema["if"], path):
                if "then" in schema:
                    out += self.errors(inst, schema["then"], path)
            elif "else" in schema:
                out += self.errors(inst, schema["else"], path)
        return out

    def _array(self, inst, schema, path, out):
        def add(m, at=path):
            out.append({"path": at or "/", "message": m})

        if "minItems" in schema and len(inst) < schema["minItems"]:
            add("array has %d items, at least %d needed" % (len(inst), schema["minItems"]))
        if "maxItems" in schema and len(inst) > schema["maxItems"]:
            add("array has %d items, at most %d allowed" % (len(inst), schema["maxItems"]))
        if schema.get("uniqueItems"):
            for i, a in enumerate(inst):
                if any(_equal(a, b) for b in inst[:i]):
                    add("items are not unique (item %d repeats an earlier one)" % i)
                    break
        prefix = schema.get("prefixItems", [])
        for i, sub in enumerate(prefix[: len(inst)]):
            out += self.errors(inst[i], sub, _join(path, i))
        if "items" in schema:
            for i in range(len(prefix), len(inst)):
                out += self.errors(inst[i], schema["items"], _join(path, i))
        if "contains" in schema:
            hits = sum(1 for v in inst if not self.errors(v, schema["contains"], path))
            need = schema.get("minContains", 1)
            if hits < need:
                add("only %d item(s) match 'contains', at least %d needed" % (hits, need))
            if "maxContains" in schema and hits > schema["maxContains"]:
                add("%d items match 'contains', at most %d allowed" % (hits, schema["maxContains"]))

    def _object(self, inst, schema, path, out):
        def add(m, at=path):
            out.append({"path": at or "/", "message": m})

        for key in schema.get("required", []):
            if key not in inst:
                add("missing required property %r" % key)
        if "minProperties" in schema and len(inst) < schema["minProperties"]:
            add("object has %d properties, at least %d needed" % (len(inst), schema["minProperties"]))
        if "maxProperties" in schema and len(inst) > schema["maxProperties"]:
            add("object has %d properties, at most %d allowed" % (len(inst), schema["maxProperties"]))
        props = schema.get("properties", {})
        patterns = schema.get("patternProperties", {})
        for key, val in inst.items():
            seen = False
            if key in props:
                seen = True
                out += self.errors(val, props[key], _join(path, key))
            for pat, sub in patterns.items():
                if re.search(pat, key):
                    seen = True
                    out += self.errors(val, sub, _join(path, key))
            if not seen and "additionalProperties" in schema:
                extra = schema["additionalProperties"]
                if extra is False:
                    add("unexpected property %r" % key, _join(path, key))
                else:
                    out += self.errors(val, extra, _join(path, key))
            if "propertyNames" in schema and self.errors(key, schema["propertyNames"], path):
                add("property name %r is not allowed" % key, _join(path, key))
        for key, needs in schema.get("dependentRequired", {}).items():
            if key in inst:
                for n in needs:
                    if n not in inst:
                        add("property %r requires %r" % (key, n))
        for key, sub in schema.get("dependentSchemas", {}).items():
            if key in inst:
                out += self.errors(inst, sub, path)


def _name(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "boolean"
    if isinstance(v, int):
        return "integer"
    if isinstance(v, float):
        return "number"
    return {str: "string", list: "array", dict: "object"}.get(type(v), type(v).__name__)


def _show(v):
    text = json.dumps(v, sort_keys=True)
    return text if len(text) <= 60 else text[:57] + "..."


def _closest(tries):
    best = min(tries, key=len)
    return "%s: %s" % (best[0]["path"], best[0]["message"]) if best else "none"


def errors(instance, schema):
    """All validation errors of ``instance`` against ``schema`` (empty list = valid). Each error
    is ``{"path": "/json/pointer", "message": text}``."""
    return _Validator(schema).errors(instance, schema)


def is_valid(instance, schema):
    return not errors(instance, schema)


# ---- files --------------------------------------------------------------------------------------
_NAME_RE = re.compile(r"(?:^|[._-])(%s)(?:[._-]\d+)?\.(?:json|md)$" % "|".join(NAMES))


def infer_schema_name(path):
    """Schema name from a file name: ``spec.json``, ``carpet_tile.spec.json``, ``review-2.json``,
    ``recipe.md`` ... None when the name says nothing."""
    m = _NAME_RE.search(os.path.basename(path))
    return m.group(1) if m else None


def schema_path(name):
    """Path of a schema by name (``spec`` ...) or the path itself when it is a file."""
    if os.path.isfile(name):
        return name
    if name not in NAMES:
        raise ValueError("unknown schema %r; use one of %s or a file path" % (name, ", ".join(NAMES)))
    for base in SCHEMA_DIRS:
        cand = os.path.join(base, "%s.schema.json" % name)
        if os.path.isfile(cand):
            return cand
    raise ValueError("schema file for %r not found under %s" % (name, ", ".join(SCHEMA_DIRS)))


def load_schema(name):
    with open(schema_path(name)) as fh:
        return json.load(fh)


def read_instance(path):
    """JSON of a file; for ``.md`` the JSON front matter between the first two ``---`` fences."""
    with open(path) as fh:
        text = fh.read()
    if path.endswith(".md"):
        m = re.match(r"\s*---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)", text, re.S)
        if not m:
            raise ValueError("%s has no front matter between '---' fences" % path)
        text = m.group(1)
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            try:
                import yaml  # optional; not required by the kit
            except ImportError:
                raise ValueError(
                    "%s: front matter is not JSON (%s) and no YAML module is installed; "
                    "write it as JSON" % (path, exc)
                ) from None
            return yaml.safe_load(text)
    return json.loads(text)


def validate_file(path, schema=None):
    """Validate a file; returns ``{"ok", "file", "schema", "errors"}``. Raises ValueError for a
    missing file, unreadable JSON, or when no schema can be inferred."""
    name = schema or infer_schema_name(path)
    if not name:
        raise ValueError(
            "cannot infer the schema from %r; pass --schema (%s)" % (os.path.basename(path), "|".join(NAMES))
        )
    try:
        inst = read_instance(path)
    except json.JSONDecodeError as exc:
        return {
            "ok": False,
            "file": path,
            "schema": name,
            "errors": [{"path": "/", "message": "not valid JSON: %s" % exc}],
        }
    errs = errors(inst, load_schema(name))
    return {"ok": not errs, "file": path, "schema": name, "errors": errs}


def build_parser():
    import argparse

    p = argparse.ArgumentParser(
        prog="rk validate",
        description="Validate a state file against a kit schema (JSON Schema 2020-12 subset, no "
        "Blender needed). Schema inferred from the file name when --schema is absent.",
    )
    p.add_argument("file", help="spec.json, recipe.md / recipe.json, review-N.json, verify-N.json, provenance.json, checks.json")
    p.add_argument("--schema", default=None, help="%s, or a path to a schema file" % "|".join(NAMES))
    return p


def main(argv=None):
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from realism_kit import contract

    if argv is None:
        argv = contract.script_args() if "--" in sys.argv else sys.argv[1:]
    args = build_parser().parse_args(argv)
    try:
        result = validate_file(args.file, args.schema)
    except (OSError, ValueError, SchemaError) as exc:
        result = {"ok": False, "file": args.file, "error": "%s: %s" % (type(exc).__name__, exc)}
    for e in result.get("errors", [])[:50]:
        print("%s: %s" % (e["path"], e["message"]), file=sys.stderr)
    contract.emit("rk_validate", result)
    sys.exit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main()
