import unittest

from packages.shared.failure_types import FailureType
from services.ml.inference.failure_inference import analyze_failures


class AnalyzeFailuresTests(unittest.TestCase):
    def test_default_failures_preserve_failure_type_keys(self) -> None:
        features = {
            "material": "pla",
            "layer_height": 0.2,
            "bed_temperature": 60,
            "nozzle_temperature": 210,
            "print_speed": 40,
            "infill_density": 40,
            "fan_speed": 50,
            "complexity": "low",
            "triangle_count": 0,
        }

        try:
            analysis = analyze_failures(features, risk_score=50)
        except AttributeError as exc:
            self.fail(f"default failure mapping used a score as the failure type: {exc}")

        self.assertEqual(analysis[0]["type_id"], FailureType.POOR_FIRST_LAYER.value)


if __name__ == "__main__":
    unittest.main()
