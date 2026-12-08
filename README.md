# usd-fx-validator

[![CI](https://github.com/jongwonpak/jpak/actions/workflows/ci.yml/badge.svg)](https://github.com/jongwonpak/jpak/actions)
[![Python](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Validate published FX USD layers against studio conventions — before
downstream publishing finds the problem at 2 AM.

## Why

On a production, an FX cache published without its `version` metadata, and
the downstream publish step failed looking for a version directory that was
never recorded. That failure was avoidable: the layer could have been
validated against the studio's conventions at publish time. This tool does
that — required prims, naming conventions, metadata presence, kinds,
default prim, and reference integrity, checked in one command.

## Quickstart

```bash
pip install git+https://github.com/jongwonpak/jpak.git
usd-fx-validate fx_cache.usda --conventions conventions.yaml
```

Example `conventions.yaml`:

```yaml
rules:
  - type: required_prims
    paths: ["/fx", "/fx/cache"]
  - type: naming_convention
    pattern: "^[a-z][a-z0-9_]*$"
  - type: required_metadata
    prim: "/fx"
    keys: ["version", "department"]
  - type: prim_kind
    kinds: {"/fx": "group"}
  - type: default_prim_set
  - type: no_dangling_references
    severity: warning
```

Example output:

```
[PASS] required_prims [/fx]: required prim '/fx' present
[PASS] required_prims [/fx/cache]: required prim '/fx/cache' present
[FAIL] naming_convention [/fx/cache/BadName]: prim name 'BadName' does not match '^[a-z][a-z0-9_]*$'
[PASS] required_metadata [/fx]: metadata key 'version' present on '/fx'
[WARN] no_dangling_references [/fx/cache/BadName]: reference './definitely_missing_layer.usd' DANGLING — layer not found
--- 4/6 checks passed (1 warning) ---
```

Exit code is `0` when everything passes, `1` on any **error** — warnings are
reported but don't fail, so the tool drops straight into a publish hook or
CI step. `--format json` gives machine-readable output.

Try it on the bundled examples:

```bash
usd-fx-validate examples/fx_cache_good.usda --conventions examples/sample_conventions.yaml
usd-fx-validate examples/fx_cache_bad.usda --conventions examples/sample_conventions.yaml
```

## Rules

| Rule | What it checks | Severity |
|------|----------------|----------|
| `required_prims` | Expected prim paths exist (e.g. `/fx/cache`) | error |
| `naming_convention` | Prim names match a regex (e.g. snake_case) | error |
| `required_metadata` | Custom data keys present (e.g. `version`) | error |
| `prim_kind` | Prims carry the expected USD kind | error |
| `default_prim_set` | Stage declares a `defaultPrim` | error |
| `no_dangling_references` | References/payloads resolve to real layers | warning |

Any rule accepts `severity: error` or `severity: warning` in the YAML.
Full reference: [docs/rules.md](docs/rules.md). Custom rules are plain
functions — see the docs for a 20-line example.

## Development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

CI runs the suite on Python 3.10–3.12 (`.github/workflows/ci.yml`).

## Project layout

```
src/usd_fx_validator/
  rules.py        # built-in rules + the Rule extension point
  validator.py    # runs rules against a stage, builds the report
  report.py       # text / JSON report formatters
  conventions.py  # YAML conventions file -> list of Rules
  cli.py          # usd-fx-validate entry point
tests/            # pytest suite, in-memory USD stages (no fixtures on disk)
docs/rules.md     # rule reference + custom rule guide
examples/         # sample conventions.yaml + good/bad .usda layers
.github/          # CI workflow
```

## License

MIT
