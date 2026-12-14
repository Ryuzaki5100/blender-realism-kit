# schemas/

JSON Schemas (draft 2020-12) for the state files in `projects/<project-name>/elements/<element-id>/`.

| Schema | File it describes | Stage |
|---|---|---|
| `spec.schema.json` | `spec.json` | 2 |
| `recipe.schema.json` | the front matter of `recipe.md` (JSON or YAML between `---` fences) | 4 |
| `review.schema.json` | `review-N.json` | 7, 11 |
| `verify.schema.json` | `verify-N.json` | 8 |
| `provenance.schema.json` | `provenance.json` | 1 onward |

Rules enforced beyond shape: a spec value is null only with a reason; `measured` and `datasheet`
values need an http(s) source; `assumed` values need a note; a `commercial_game_media` provenance
entry can only be `reference` and never committed; a review fix hint is not code.

Validate with any JSON Schema 2020-12 validator, for example `python3 -m jsonschema` or Ajv 2020.
`rk validate <file> [--schema NAME]` checks a file (built in 0.2.0). `examples/` has a carpet example of each.
