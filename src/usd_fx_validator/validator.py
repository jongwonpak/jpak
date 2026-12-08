"""Validation engine: run a set of rules against a USD stage."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Sequence, Union

from pxr import Usd

from .rules import ERROR, WARNING, Rule, RuleResult


@dataclass
class ValidationReport:
    """Aggregated results of running every rule on a stage."""

    results: List[RuleResult] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        """True when no *error*-severity check failed (warnings don't fail)."""
        return not any(
            r.severity == ERROR and not r.passed for r in self.results
        )

    @property
    def failures(self) -> List[RuleResult]:
        return [r for r in self.results if not r.passed]

    @property
    def errors(self) -> List[RuleResult]:
        return [r for r in self.failures if r.severity == ERROR]

    @property
    def warnings(self) -> List[RuleResult]:
        return [r for r in self.failures if r.severity == WARNING]

    def summary(self) -> str:
        total = len(self.results)
        failed = len(self.failures)
        text = f"{total - failed}/{total} checks passed"
        if self.warnings:
            text += f" ({len(self.warnings)} warning{'s' if len(self.warnings) > 1 else ''})"
        return text


class Validator:
    """Runs rules against USD stages from a path or an in-memory stage."""

    def __init__(self, rules: Sequence[Rule]):
        self.rules = list(rules)

    def validate(self, stage_or_path: Union[Usd.Stage, str]) -> ValidationReport:
        if isinstance(stage_or_path, str):
            try:
                stage = Usd.Stage.Open(stage_or_path)
            except Exception as e:
                raise ValueError(
                    f"could not open USD stage: {stage_or_path} ({e})"
                ) from e
            if not stage:
                raise ValueError(f"could not open USD stage: {stage_or_path}")
        else:
            stage = stage_or_path

        report = ValidationReport()
        for rule in self.rules:
            report.results.extend(rule.run(stage))
        return report
