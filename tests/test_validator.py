import json

from usd_fx_validator import Validator, naming_convention, required_metadata, required_prims
from usd_fx_validator.report import format_json, format_text


def _rules():
    return [
        required_prims(["/fx", "/fx/cache"]),
        naming_convention(r"^[a-z][a-z0-9_]*$"),
        required_metadata(["version"], "/fx"),
    ]


def test_report_passes_on_good_stage(good_stage):
    report = Validator(_rules()).validate(good_stage)
    assert report.passed
    assert not report.failures


def test_report_collects_all_failures(missing_prim_stage):
    report = Validator(_rules()).validate(missing_prim_stage)
    assert not report.passed
    assert any("MISSING" in r.message for r in report.failures)


def test_text_report_format(good_stage):
    report = Validator(_rules()).validate(good_stage)
    text = format_text(report)
    assert "PASS" in text
    assert "checks passed" in text


def test_json_report_format(good_stage):
    report = Validator(_rules()).validate(good_stage)
    payload = json.loads(format_json(report))
    assert payload["passed"] is True
    assert payload["results"]


def test_validate_rejects_bad_path(tmp_path):
    import pytest

    with pytest.raises(ValueError):
        Validator(_rules()).validate(str(tmp_path / "nope.usd"))


def test_warnings_do_not_fail_validation(dangling_ref_stage):
    from usd_fx_validator.rules import no_dangling_references

    rule = no_dangling_references()
    rule.severity = "warning"
    report = Validator([rule]).validate(dangling_ref_stage)
    assert report.passed  # warnings are reported, not failures
    assert len(report.warnings) == 1
    assert "warning" in report.summary()


def test_errors_fail_validation(dangling_ref_stage):
    from usd_fx_validator.rules import no_dangling_references

    report = Validator([no_dangling_references()]).validate(dangling_ref_stage)
    assert not report.passed
    assert len(report.errors) == 1
