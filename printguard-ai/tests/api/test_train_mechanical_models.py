import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd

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


def test_negative_real_validation_r2_is_not_promoted():
    assert not training.should_promote(
        training.MIN_REAL_VALIDATION_ROWS,
        real_validation_r2=-0.01,
    )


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
                "source": "cli_real_fixture",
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
