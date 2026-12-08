"""Built-in validation rules for FX USD stages.

Each rule is a small factory returning a :class:`Rule`. A rule's ``check``
takes a USD stage and returns a list of :class:`RuleResult` — one per
prim examined (or a single result for stage-level rules).

Rules have a ``severity``: ``"error"`` (fails validation) or ``"warning"``
(reported but does not fail). Set it in YAML::

    - type: no_dangling_references
      severity: warning

Custom rules follow the same shape::

    def my_rule(stage: Usd.Stage) -> list[RuleResult]:
        ...

    Rule(name="my-rule", check=my_rule, description="...", severity="error")
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Dict, List, Sequence

from pxr import Ar, Sdf, Usd

ERROR = "error"
WARNING = "warning"


@dataclass
class RuleResult:
    """Outcome of a single rule applied to a single prim (or the stage)."""

    rule: str
    passed: bool
    message: str
    prim_path: str = ""
    severity: str = ERROR


@dataclass
class Rule:
    """A named check that can be run against a USD stage."""

    name: str
    check: Callable[[Usd.Stage], List[RuleResult]]
    description: str = ""
    severity: str = ERROR

    def __post_init__(self):
        if self.severity not in (ERROR, WARNING):
            raise ValueError(f"severity must be 'error' or 'warning', got {self.severity!r}")

    def run(self, stage: Usd.Stage) -> List[RuleResult]:
        results = self.check(stage)
        for r in results:
            r.severity = self.severity
        return results


def _iter_prims(stage: Usd.Stage):
    """All concrete prims on the stage, excluding the pseudo-root."""
    for prim in stage.Traverse():
        if prim.GetPath() == Sdf.Path.absoluteRootPath:
            continue
        yield prim


def required_prims(paths: Sequence[str]) -> Rule:
    """Stage must contain every prim path in ``paths``.

    Catches the classic publish failure: the cache layer exists but the
    expected ``/fx/cache`` scope was never authored.
    """

    def check(stage: Usd.Stage) -> List[RuleResult]:
        results = []
        for path in paths:
            prim = stage.GetPrimAtPath(path)
            ok = bool(prim and prim.IsValid())
            results.append(
                RuleResult(
                    rule="required_prims",
                    passed=ok,
                    message=f"required prim '{path}' "
                    + ("present" if ok else "MISSING"),
                    prim_path=path,
                )
            )
        return results

    return Rule(
        name="required_prims",
        check=check,
        description=f"Requires prims: {', '.join(paths)}",
    )


def naming_convention(pattern: str, prim_types: Sequence[str] | None = None) -> Rule:
    """Every prim name (optionally filtered by type) must match ``pattern``.

    Example pattern for snake_case names: ``r"^[a-z][a-z0-9_]*$"``.
    """

    rx = re.compile(pattern)

    def check(stage: Usd.Stage) -> List[RuleResult]:
        results = []
        for prim in _iter_prims(stage):
            if prim_types and prim.GetTypeName() not in prim_types:
                continue
            name = prim.GetName()
            ok = bool(rx.match(name))
            results.append(
                RuleResult(
                    rule="naming_convention",
                    passed=ok,
                    message=f"prim name '{name}' "
                    + ("ok" if ok else f"does not match '{pattern}'"),
                    prim_path=str(prim.GetPath()),
                )
            )
        return results

    scope = f" (types: {', '.join(prim_types)})" if prim_types else ""
    return Rule(
        name="naming_convention",
        check=check,
        description=f"Names must match '{pattern}'{scope}",
    )


def required_metadata(keys: Sequence[str], prim_path: str = "/") -> Rule:
    """Custom data on ``prim_path`` must contain every key in ``keys``.

    This is the rule born from a real production incident: an FX cache
    published without its ``version`` metadata, and downstream publishing
    failed looking for a version directory that was never recorded.
    """

    def check(stage: Usd.Stage) -> List[RuleResult]:
        prim = stage.GetPrimAtPath(prim_path)
        if not prim or not prim.IsValid():
            return [
                RuleResult(
                    rule="required_metadata",
                    passed=False,
                    message=f"prim '{prim_path}' MISSING, cannot check metadata",
                    prim_path=prim_path,
                )
            ]
        custom = dict(prim.GetCustomData() or {})
        return [
            RuleResult(
                rule="required_metadata",
                passed=key in custom,
                message=f"metadata key '{key}' "
                + ("present" if key in custom else "MISSING")
                + f" on '{prim_path}'",
                prim_path=prim_path,
            )
            for key in keys
        ]

    return Rule(
        name="required_metadata",
        check=check,
        description=f"Requires metadata {list(keys)} on '{prim_path}'",
    )


def prim_kind(kinds: Dict[str, str]) -> Rule:
    """Listed prims must carry the expected USD kind.

    Example: ``{"/fx": "group"}`` — the FX root must be authored as a
    model kind so downstream tooling can treat it as one.
    """

    def check(stage: Usd.Stage) -> List[RuleResult]:
        results = []
        for path, expected in kinds.items():
            prim = stage.GetPrimAtPath(path)
            if not prim or not prim.IsValid():
                results.append(
                    RuleResult(
                        rule="prim_kind",
                        passed=False,
                        message=f"prim '{path}' MISSING, cannot check kind",
                        prim_path=path,
                    )
                )
                continue
            actual = Usd.ModelAPI(prim).GetKind()
            ok = actual == expected
            results.append(
                RuleResult(
                    rule="prim_kind",
                    passed=ok,
                    message=f"kind of '{path}' is '{actual}'"
                    + (" (ok)" if ok else f", expected '{expected}'"),
                    prim_path=path,
                )
            )
        return results

    return Rule(
        name="prim_kind",
        check=check,
        description=f"Requires kinds: {kinds}",
    )


def default_prim_set() -> Rule:
    """The stage must declare a default prim.

    Without it, tools opening the layer don't know where the "main"
    content lives — a common source of "empty stage" confusion.
    """

    def check(stage: Usd.Stage) -> List[RuleResult]:
        prim = stage.GetDefaultPrim()
        ok = bool(prim and prim.IsValid())
        return [
            RuleResult(
                rule="default_prim_set",
                passed=ok,
                message="defaultPrim is " + (f"'{prim.GetPath()}'" if ok else "NOT SET"),
            )
        ]

    return Rule(
        name="default_prim_set",
        check=check,
        description="Stage must declare a defaultPrim",
    )


def no_dangling_references() -> Rule:
    """Every reference and payload must resolve to an existing layer.

    A reference to a layer that was moved, renamed, or never published
    silently produces an empty prim — this rule surfaces it at
    publish time instead of in lighting.
    """

    resolver = Ar.GetResolver()

    def _targets(prim, field):
        list_op = prim.GetMetadata(field)
        if not list_op:
            return []
        items = []
        for attr in (
            "prependedItems",
            "appendedItems",
            "addedItems",
            "explicitItems",
            "orderedItems",
        ):
            items.extend(getattr(list_op, attr, []))
        # Skip internal references (empty asset path).
        return [r for r in items if getattr(r, "assetPath", "")]

    def check(stage: Usd.Stage) -> List[RuleResult]:
        results = []
        for prim in _iter_prims(stage):
            for field in ("references", "payload"):
                for ref in _targets(prim, field):
                    resolved = resolver.Resolve(ref.assetPath)
                    ok = bool(resolved)
                    results.append(
                        RuleResult(
                            rule="no_dangling_references",
                            passed=ok,
                            message=f"{field} '{ref.assetPath}' "
                            + ("resolves" if ok else "DANGLING — layer not found"),
                            prim_path=str(prim.GetPath()),
                        )
                    )
        return results

    return Rule(
        name="no_dangling_references",
        check=check,
        description="All references/payloads must resolve",
    )
