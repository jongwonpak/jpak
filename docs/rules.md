# Rule reference

Rules are declared in a YAML conventions file (see
`examples/sample_conventions.yaml`) and loaded with
`usd_fx_validator.conventions.load_conventions`.

Any rule accepts `severity: error` (default — fails validation) or
`severity: warning` (reported, does not fail):

```yaml
- type: no_dangling_references
  severity: warning
```

## `required_prims`

The stage must contain every listed prim path.

```yaml
- type: required_prims
  paths: ["/fx", "/fx/cache"]
```

Fails when a publish is missing an expected scope — e.g. the cache layer
exists but `/fx/cache` was never authored.

## `naming_convention`

Every prim name must match the regex. Optionally restricted to prim types.

```yaml
- type: naming_convention
  pattern: "^[a-z][a-z0-9_]*$"
  prim_types: ["Xform", "Scope"]   # optional
```

## `required_metadata`

Custom data on a prim must contain the listed keys.

```yaml
- type: required_metadata
  prim: "/fx"
  keys: ["version", "department"]
```

The motivating incident: an FX cache published without its `version`
metadata, so downstream publishing looked for a version directory that was
never recorded — and failed at 2 AM.

## `prim_kind`

Listed prims must carry the expected USD kind, so downstream tooling can
treat them as models.

```yaml
- type: prim_kind
  kinds: {"/fx": "group"}
```

## `default_prim_set`

The stage must declare a `defaultPrim`. Without it, tools opening the
layer don't know where the "main" content lives — a common source of
"empty stage" confusion.

```yaml
- type: default_prim_set
```

## `no_dangling_references`

Every reference and payload must resolve to an existing layer. A
reference to a moved, renamed, or never-published layer silently produces
an empty prim — this surfaces it at publish time instead of in lighting.

```yaml
- type: no_dangling_references
  severity: warning   # typical: report, don't block
```

## Writing a custom rule

A rule is a `Rule(name, check, description, severity)` where `check` takes
a `Usd.Stage` and returns a list of `RuleResult`:

```python
from pxr import Usd
from usd_fx_validator import Rule, RuleResult

def no_empty_scopes(stage: Usd.Stage):
    results = []
    for prim in stage.Traverse():
        if prim.GetTypeName() == "Scope" and not prim.GetChildren():
            results.append(RuleResult(
                rule="no_empty_scopes",
                passed=False,
                message="empty scope",
                prim_path=str(prim.GetPath()),
            ))
    return results

rule = Rule(
    name="no_empty_scopes",
    check=no_empty_scopes,
    description="Scopes must not be empty",
    severity="warning",
)
```
