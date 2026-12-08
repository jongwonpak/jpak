"""Render a ValidationReport as human-readable text or JSON."""

from __future__ import annotations

import json

from .rules import ERROR
from .validator import ValidationReport


def _mark(result) -> str:
    if result.passed:
        return "PASS"
    return "FAIL" if result.severity == ERROR else "WARN"


def format_text(report: ValidationReport) -> str:
    lines = []
    for r in report.results:
        where = f" [{r.prim_path}]" if r.prim_path else ""
        lines.append(f"[{_mark(r)}] {r.rule}{where}: {r.message}")
    lines.append(f"--- {report.summary()} ---")
    return "\n".join(lines)


def format_json(report: ValidationReport) -> str:
    payload = {
        "passed": report.passed,
        "summary": report.summary(),
        "results": [
            {
                "rule": r.rule,
                "passed": r.passed,
                "severity": r.severity,
                "message": r.message,
                "prim_path": r.prim_path,
            }
            for r in report.results
        ],
    }
    return json.dumps(payload, indent=2)
