import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

MODEL_PATH = PROJECT_ROOT / "data" / "processed" / "baseline_xgboost.joblib"
PROCESSED_DATASET_PATH = PROJECT_ROOT / "data" / "processed" / "3d_printer_dataset.csv"
RAW_DATASET_PATH = PROJECT_ROOT / "data" / "raw" / "manufacturing.csv"
LEGACY_RAW_DATASET_PATH = PROJECT_ROOT / "data" / "raw" / "data.csv"
STORAGE_ROOT = PROJECT_ROOT / "storage"
