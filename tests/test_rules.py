from usd_fx_validator.rules import (
    Rule,
    default_prim_set,
    naming_convention,
    no_dangling_references,
    prim_kind,
    required_metadata,
    required_prims,
)


def test_required_prims_pass(good_stage):
    results = required_prims(["/fx", "/fx/cache"]).run(good_stage)
    assert all(r.passed for r in results)


def test_required_prims_fail(missing_prim_stage):
    results = required_prims(["/fx", "/fx/cache"]).run(missing_prim_stage)
    by_path = {r.prim_path: r for r in results}
    assert by_path["/fx"].passed
    assert not by_path["/fx/cache"].passed


def test_naming_convention_pass(good_stage):
    results = naming_convention(r"^[a-z][a-z0-9_]*$").run(good_stage)
    assert all(r.passed for r in results), [r.message for r in results if not r.passed]


def test_naming_convention_fail(bad_name_stage):
    results = naming_convention(r"^[a-z][a-z0-9_]*$").run(bad_name_stage)
    failures = [r for r in results if not r.passed]
    assert len(failures) == 1
    assert failures[0].prim_path == "/fx/cache/BadName"


def test_required_metadata_pass(good_stage):
    results = required_metadata(["version", "department"], "/fx").run(good_stage)
    assert all(r.passed for r in results)


def test_required_metadata_fail(missing_metadata_stage):
    # The real incident: publish went out without version metadata,
    # downstream looked for a version directory that was never recorded.
    results = required_metadata(["version"], "/fx").run(missing_metadata_stage)
    assert len(results) == 1
    assert not results[0].passed
    assert "version" in results[0].message


def test_prim_kind_pass(kind_stage):
    results = prim_kind({"/fx": "group"}).run(kind_stage)
    assert all(r.passed for r in results)


def test_prim_kind_fail(good_stage):
    # _base_stage never authors a kind.
    results = prim_kind({"/fx": "group"}).run(good_stage)
    assert len(results) == 1
    assert not results[0].passed


def test_default_prim_set_fail(good_stage):
    results = default_prim_set().run(good_stage)
    assert not results[0].passed


def test_default_prim_set_pass(good_stage):
    good_stage.SetDefaultPrim(good_stage.GetPrimAtPath("/fx"))
    results = default_prim_set().run(good_stage)
    assert results[0].passed


def test_no_dangling_references_pass(good_stage):
    results = no_dangling_references().run(good_stage)
    assert results == []


def test_no_dangling_references_fail(dangling_ref_stage):
    results = no_dangling_references().run(dangling_ref_stage)
    assert len(results) == 1
    assert not results[0].passed
    assert "DANGLING" in results[0].message


def test_severity_warning_stamped_on_results(dangling_ref_stage):
    rule = no_dangling_references()
    rule.severity = "warning"
    results = rule.run(dangling_ref_stage)
    assert len(results) == 1
    assert not results[0].passed
    assert results[0].severity == "warning"


def test_invalid_severity_rejected():
    import pytest

    with pytest.raises(ValueError, match="severity"):
        Rule(name="x", check=lambda s: [], severity="bogus")
