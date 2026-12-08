"""Load studio conventions from a YAML file into a list of Rules.

Example ``conventions.yaml``::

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
        severity: warning   # reported, does not fail validation

Any rule accepts ``severity: error`` (default) or ``severity: warning``.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Union

import yaml

from .rules import (
    ERROR,
    WARNING,
    Rule,
    default_prim_set,
    naming_convention,
    no_dangling_references,
    prim_kind,
    required_metadata,
    required_prims,
)

_RULE_TYPES = {
    "required_prims": required_prims,
    "naming_convention": naming_convention,
    "required_metadata": required_metadata,
    "prim_kind": prim_kind,
    "default_prim_set": default_prim_set,
    "no_dangling_references": no_dangling_references,
}


def load_conventions(path: Union[str, Path]) -> List[Rule]:
    data = yaml.safe_load(Path(path).read_text())
    rules: List[Rule] = []
    for entry in data.get("rules", []):
        entry = dict(entry)
        rule_type = entry.pop("type")
        try:
            factory = _RULE_TYPES[rule_type]
        except KeyError:
            raise ValueError(f"unknown rule type: {rule_type!r}") from None
        severity = entry.pop("severity", ERROR)
        if severity not in (ERROR, WARNING):
            raise ValueError(f"severity must be 'error' or 'warning', got {severity!r}")
        # 'prim' in YAML maps to the 'prim_path' argument.
        if "prim" in entry:
            entry["prim_path"] = entry.pop("prim")
        rule = factory(**entry)
        rule.severity = severity
        rules.append(rule)
    if not rules:
        raise ValueError(f"no rules defined in {path}")
    return rules
