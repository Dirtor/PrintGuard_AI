import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

@pytest.mark.parametrize(
    ("material", "metric", "algorithm"),
    [
        ("pla", "tensile_strength", "knn"),
        ("abs", "hardness", "extra_trees"),
        ("petg", "impact", "gradient_boosting"),
    ],
)
def test_material_metric_routes_to_preferred_algorithm(material, metric, algorithm):
    from services.api.ml.constants import get_preferred_algo

    assert get_preferred_algo(material, metric) == algorithm
