from services.api.ml.constants import get_preferred_algo


def test_pla_tensile_uses_knn():
    assert get_preferred_algo("pla", "tensile_strength") == "knn"


def test_abs_hardness_uses_extra_trees():
    assert get_preferred_algo("abs", "hardness") == "extra_trees"


def test_petg_impact_uses_gradient_boosting():
    assert get_preferred_algo("petg", "impact") == "gradient_boosting"
