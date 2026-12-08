import pytest

from usd_fx_validator import Validator
from usd_fx_validator.conventions import load_conventions

YAML = """
rules:
  - type: required_prims
    paths: ["/fx", "/fx/cache"]
  - type: naming_convention
    pattern: "^[a-z][a-z0-9_]*$"
  - type: required_metadata
    prim: "/fx"
    keys: ["version"]
"""


def test_load_conventions(tmp_path):
    path = tmp_path / "conventions.yaml"
    path.write_text(YAML)
    rules = load_conventions(path)
    assert len(rules) == 3
    assert [r.name for r in rules] == [
        "required_prims",
        "naming_convention",
        "required_metadata",
    ]


def test_conventions_end_to_end(tmp_path, good_stage, bad_name_stage):
    path = tmp_path / "conventions.yaml"
    path.write_text(YAML)
    validator = Validator(load_conventions(path))
    assert validator.validate(good_stage).passed
    assert not validator.validate(bad_name_stage).passed


def test_unknown_rule_type_rejected(tmp_path):
    path = tmp_path / "conventions.yaml"
    path.write_text("rules:\n  - type: bogus_rule\n")
    with pytest.raises(ValueError, match="unknown rule type"):
        load_conventions(path)
