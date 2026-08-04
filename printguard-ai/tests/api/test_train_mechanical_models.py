import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from scripts import train_mechanical_models as training


def test_synthetic_only_rows_do_not_meet_promotion_gate():
    rows = pd.DataFrame(
        {
            "tensile_strength": range(10),
            "source": ["synthetic_s41598_ranges"] * 10,
        }
    )

    counts = training.target_provenance_counts(rows, "tensile_strength")

    assert counts == {"real": 0, "synthetic": 10}
    assert not training.should_promote(counts["real"], real_validation_r2=0.9)


def test_unknown_source_is_rejected_instead_of_aliasing_as_real():
    rows = pd.DataFrame(
        {
            "tensile_strength": range(10),
            "source": ["renamed_generated_rows"] * 10,
        }
    )

    with pytest.raises(ValueError, match="Unknown mechanical data source"):
        training.target_provenance_counts(rows, "tensile_strength")


def test_negative_real_validation_r2_is_not_promoted():
    assert not training.should_promote(
        training.MIN_REAL_VALIDATION_ROWS,
        real_validation_r2=-0.01,
    )


def test_promotion_validates_combined_training_recipe_on_real_holdouts(tmp_path):
    dataset = tmp_path / "adversarial.csv"
    output = tmp_path / "models"
    rows = []

    def mechanical_row(infill_density, tensile_strength, source):
        return {
            "material": "pla",
            "layer_height": 0.2,
            "wall_thickness": 2.0,
            "infill_density": float(infill_density),
            "infill_pattern": "grid",
            "print_speed": 50.0,
            "nozzle_temperature": 210.0,
            "bed_temperature": 60.0,
            "fan_speed": 100.0,
            "load_at_peak": None,
            "tensile_strength": float(tensile_strength),
            "reduction_area": None,
            "elongation": None,
            "hardness": None,
            "impact": None,
            "source": source,
        }

    interleaved_real_order = [
        value for offset in range(5) for value in range(offset, 20, 5)
    ]
    rows.extend(
        mechanical_row(value, 10 + 2 * value, "open_fdm_3d_printer_dataset")
        for value in interleaved_real_order
    )
    for value in range(20):
        rows.extend(
            mechanical_row(value, 200 - 2 * value, "synthetic_s41598_ranges")
            for _ in range(8)
        )
    pd.DataFrame(rows).to_csv(dataset, index=False)

    metadata = training.train_models(dataset, output)
    tensile = metadata["pla"]["tensile_strength"]

    assert tensile["target_rows"] == {"real": 20, "synthetic": 160}
    assert tensile["real_validation_r2"]["knn"] < 0.0
    assert tensile["promoted"]["knn"] is False


def test_direct_cli_runs_with_sanitized_pythonpath(tmp_path):
    dataset = tmp_path / "mechanical.csv"
    output = tmp_path / "models"
    rows = []
    fixture_real_rows = 10
    for index in range(fixture_real_rows):
        rows.append(
            {
                "material": "pla",
                "layer_height": 0.1 + index * 0.01,
                "wall_thickness": 1.0 + index * 0.1,
                "infill_density": 10.0 + index * 8.0,
                "infill_pattern": "grid" if index % 2 == 0 else "honeycomb",
                "print_speed": 30.0 + index,
                "nozzle_temperature": 195.0 + index,
                "bed_temperature": 50.0 + index,
                "fan_speed": 100.0,
                "load_at_peak": None,
                "tensile_strength": 15.0 + index * 2.0,
                "reduction_area": None,
                "elongation": None,
                "hardness": None,
                "impact": None,
                "source": "open_fdm_3d_printer_dataset",
            }
        )
    pd.DataFrame(rows).to_csv(dataset, index=False)

    environment = os.environ.copy()
    environment["PYTHONPATH"] = ""
    environment["PYTHONNOUSERSITE"] = "1"
    completed = subprocess.run(
        [
            sys.executable,
            "scripts/train_mechanical_models.py",
            "--dataset",
            str(dataset),
            "--output",
            str(output),
        ],
        cwd=PROJECT_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert completed.returncode == 0, completed.stderr
    metadata = json.loads((output / "metrics_meta.json").read_text())
    tensile = metadata["pla"]["tensile_strength"]
    assert tensile["target_rows"] == {"real": fixture_real_rows, "synthetic": 0}
    assert set(tensile["promoted"]) == set(training.ALGOS)
