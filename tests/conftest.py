"""In-memory USD stage builders for tests — no fixture files needed."""

import pytest
from pxr import Usd


def _base_stage():
    stage = Usd.Stage.CreateInMemory()
    fx = stage.DefinePrim("/fx", "Xform")
    fx.SetCustomData({"version": "v011", "department": "fx"})
    stage.DefinePrim("/fx/cache", "Scope")
    stage.DefinePrim("/fx/cache/foliage_droplets", "Scope")
    return stage


@pytest.fixture
def good_stage():
    return _base_stage()


@pytest.fixture
def missing_prim_stage():
    stage = _base_stage()
    stage.RemovePrim("/fx/cache")
    return stage


@pytest.fixture
def bad_name_stage():
    stage = _base_stage()
    stage.DefinePrim("/fx/cache/BadName", "Scope")
    return stage


@pytest.fixture
def missing_metadata_stage():
    stage = _base_stage()
    stage.GetPrimAtPath("/fx").SetCustomData({})
    return stage


@pytest.fixture
def kind_stage():
    from pxr import Usd

    stage = _base_stage()
    Usd.ModelAPI(stage.GetPrimAtPath("/fx")).SetKind("group")
    return stage


@pytest.fixture
def dangling_ref_stage():
    stage = _base_stage()
    stage.DefinePrim(
        "/fx/cache/broken_ref", "Scope"
    ).GetReferences().AddReference("./definitely_missing_layer_12345.usd")
    return stage
