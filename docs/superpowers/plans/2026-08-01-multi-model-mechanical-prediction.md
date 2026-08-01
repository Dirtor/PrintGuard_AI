# Multi-Model Mechanical Prediction Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Auto-route KNN / Extra Trees / Gradient Boosting (with RF/DT baselines) by material×metric, return a simple risk summary plus expandable mechanical details from `POST /predict/`.

**Architecture:** Train per-material, per-metric sklearn regressors offline into `storage/models/`. At request time, `ModelRouter` loads `routing.json`, predicts six mechanical metrics from `PrintParams`, builds rule-based `summary` (confidence + risk_points), and extends `PredictResponse` for the Next.js report panel.

**Tech Stack:** FastAPI, scikit-learn, joblib, pandas, Next.js 14 (apps/web), pytest, Docker Compose (prod at `/opt/printguard-ai`).

## Global Constraints

- Auto-routing only — no user model picker.
- Materials: `pla`, `abs`, `petg`.
- Metrics: `load_at_peak`, `tensile_strength`, `reduction_area`, `elongation`, `hardness`, `impact`.
- Default algorithms follow the approved routing table; RF/DT are baseline + fallback only.
- No separate risk classifier; summary is rule-based from predicted metrics vs reference ranges.
- Keep existing upload → predict flow; extend schemas rather than inventing a parallel endpoint.
- Spec: `docs/superpowers/specs/2026-08-01-multi-model-mechanical-prediction-design.md`.
- Local workspace currently has docs only — **must sync application code from production** before Tasks 2+.
- Paper PDFs on the Mac Desktop (usable as data sources): `~/Desktop/s41598-026-49134-6.pdf`, `~/Desktop/s00170-025-16359-0.pdf`, `~/Desktop/s00170-026-17838-8.pdf`.

---

## File structure (target)

| Path | Responsibility |
|------|----------------|
| `data/datasets/SOURCES.md` | Dataset provenance |
| `data/datasets/mechanical_properties.csv` | Canonical training table |
| `scripts/train_mechanical_models.py` | Train 5 algos × materials × metrics; write artifacts |
| `storage/models/routing.json` | Preferred algo per material×metric |
| `storage/models/metrics_meta.json` | Units, R², reference ranges |
| `storage/models/{material}/{metric}/{algo}.joblib` | Fitted pipelines |
| `services/api/ml/constants.py` | Materials, metrics, algo names, routing defaults |
| `services/api/ml/router.py` | Load artifacts, predict, build summary/details |
| `services/api/ml/summary.py` | confidence / risk_level / risk_points rules |
| `services/api/schemas.py` (or existing schemas module) | Extend `PrintParams`, `PredictResponse` |
| `services/api` predict handler | Call `ModelRouter` and merge into response |
| `apps/web` form + report components | PETG + summary + collapsible details |
| `tests/api/test_model_router.py` | Routing, fallback, summary rules |
| `requirements.txt` | Ensure `scikit-learn`, `joblib`, `pandas` |

---

### Task 0: Sync production source into local workspace

**Files:**
- Create/populate: full tree under `/Users/minnie/Desktop/WAICY/printguard-ai/` (currently docs-only)
- Preserve: `docs/superpowers/**`

**Interfaces:**
- Consumes: SSH access to `root@47.84.225.91:/opt/printguard-ai`
- Produces: Local editable copy matching prod layout (`apps/`, `services/`, `deploy/`, `scripts/`, …)

- [ ] **Step 1: Inventory remote tree (no password in git/docs)**

```bash
ssh root@47.84.225.91 'find /opt/printguard-ai -maxdepth 3 -type f | head -80'
ssh root@47.84.225.91 'rg -n "PredictRequest|def predict|PrintParams|material" /opt/printguard-ai/services /opt/printguard-ai/apps --glob "!**/node_modules/**" | head -60'
```

- [ ] **Step 2: Rsync code locally (exclude bulky runtime data if needed)**

```bash
rsync -avz --exclude '.git' --exclude 'storage/uploads' --exclude '**/node_modules' \
  --exclude 'storage/models/*.joblib' \
  root@47.84.225.91:/opt/printguard-ai/ \
  /Users/minnie/Desktop/WAICY/printguard-ai/
```

Note: Keep existing local `docs/superpowers/` (rsync may overwrite — if conflict, re-copy the two design/plan files from backup or this conversation).

- [ ] **Step 3: Record exact paths for later tasks**

Write into the plan notes or a short `docs/superpowers/plans/PATHS.md`:

```text
predict_handler: <path>
schemas: <path>
web_page: <path>
requirements: <path>
```

- [ ] **Step 4: Commit sync baseline (if git init needed)**

```bash
cd /Users/minnie/Desktop/WAICY/printguard-ai
git status
# if no git yet: git init && git add -A && git commit -m "chore: sync printguard-ai from production host"
```

---

### Task 1: Constants + routing table module

**Files:**
- Create: `services/api/ml/__init__.py`
- Create: `services/api/ml/constants.py`
- Test: `tests/api/test_routing_table.py`

**Interfaces:**
- Consumes: none
- Produces:
  - `MATERIALS = ("pla", "abs", "petg")`
  - `METRICS = ("load_at_peak", "tensile_strength", "reduction_area", "elongation", "hardness", "impact")`
  - `ALGOS = ("knn", "extra_trees", "gradient_boosting", "random_forest", "decision_tree")`
  - `DEFAULT_ROUTING: dict[str, dict[str, str]]` — material → metric → algo
  - `FEATURE_COLUMNS: list[str]`
  - `get_preferred_algo(material: str, metric: str) -> str`

- [ ] **Step 1: Write failing test**

```python
# tests/api/test_routing_table.py
from services.api.ml.constants import get_preferred_algo

def test_pla_tensile_uses_knn():
    assert get_preferred_algo("pla", "tensile_strength") == "knn"

def test_abs_hardness_uses_extra_trees():
    assert get_preferred_algo("abs", "hardness") == "extra_trees"

def test_petg_impact_uses_gradient_boosting():
    assert get_preferred_algo("petg", "impact") == "gradient_boosting"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/api/test_routing_table.py -v`  
Expected: FAIL (module not found)

- [ ] **Step 3: Implement constants**

```python
# services/api/ml/constants.py
from __future__ import annotations

MATERIALS = ("pla", "abs", "petg")
METRICS = (
    "load_at_peak",
    "tensile_strength",
    "reduction_area",
    "elongation",
    "hardness",
    "impact",
)
ALGOS = (
    "knn",
    "extra_trees",
    "gradient_boosting",
    "random_forest",
    "decision_tree",
)

FEATURE_COLUMNS = [
    "layer_height",
    "wall_thickness",
    "infill_density",
    "infill_pattern_grid",
    "infill_pattern_honeycomb",
    "print_speed",
    "nozzle_temperature",
    "bed_temperature",
    "fan_speed",
]

# Approved paper routing (RF/DT not preferred)
DEFAULT_ROUTING: dict[str, dict[str, str]] = {
    "pla": {
        "load_at_peak": "knn",
        "tensile_strength": "knn",
        "reduction_area": "gradient_boosting",
        "elongation": "gradient_boosting",
        "hardness": "extra_trees",
        "impact": "gradient_boosting",
    },
    "abs": {
        "load_at_peak": "extra_trees",
        "tensile_strength": "extra_trees",
        "reduction_area": "gradient_boosting",
        "elongation": "gradient_boosting",
        "hardness": "extra_trees",
        "impact": "gradient_boosting",
    },
    "petg": {
        "load_at_peak": "gradient_boosting",
        "tensile_strength": "gradient_boosting",
        "reduction_area": "gradient_boosting",
        "elongation": "gradient_boosting",
        "hardness": "knn",
        "impact": "gradient_boosting",
    },
}

METRIC_UNITS = {
    "load_at_peak": "N",
    "tensile_strength": "MPa",
    "reduction_area": "%",
    "elongation": "%",
    "hardness": "Shore D",
    "impact": "kJ/m^2",
}

METRIC_LABELS = {
    "load_at_peak": "Load at Peak",
    "tensile_strength": "Tensile Strength",
    "reduction_area": "Reduction Area",
    "elongation": "Elongation",
    "hardness": "Hardness",
    "impact": "Impact",
}


def get_preferred_algo(material: str, metric: str) -> str:
    material = material.lower()
    if material not in DEFAULT_ROUTING:
        raise KeyError(f"Unknown material: {material}")
    if metric not in DEFAULT_ROUTING[material]:
        raise KeyError(f"Unknown metric: {metric}")
    return DEFAULT_ROUTING[material][metric]
```

- [ ] **Step 4: Run tests**

Run: `pytest tests/api/test_routing_table.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add services/api/ml/constants.py services/api/ml/__init__.py tests/api/test_routing_table.py
git commit -m "feat(ml): add material-metric routing constants"
```

---

### Task 2: Assemble training dataset CSV

**Files:**
- Create: `data/datasets/SOURCES.md`
- Create: `data/datasets/mechanical_properties.csv`
- Create: `scripts/build_mechanical_dataset.py` (optional helper to merge tables)

**Interfaces:**
- Consumes: Desktop PDFs / extracted tables; approved CSV schema from spec
- Produces: CSV with columns  
  `material,layer_height,wall_thickness,infill_density,infill_pattern,print_speed,nozzle_temperature,bed_temperature,fan_speed,load_at_peak,tensile_strength,reduction_area,elongation,hardness,impact`

- [ ] **Step 1: Document sources**

Create `data/datasets/SOURCES.md` listing:

1. Scientific Reports 2026 MTML (`s41598-026-49134-6.pdf` on Desktop)
2. Any supplemental tables from `s00170-025-16359-0.pdf` / `s00170-026-17838-8.pdf`
3. Notes on units and which rows are synthetic placeholders (if any)

- [ ] **Step 2: Extract or encode tabular rows**

Prefer real rows from the papers. Minimum viable: ≥20 rows per material with all six targets populated (use paper tables; if a target is missing for a row, leave blank and exclude that row for that target during training).

Example header for `mechanical_properties.csv`:

```csv
material,layer_height,wall_thickness,infill_density,infill_pattern,print_speed,nozzle_temperature,bed_temperature,fan_speed,load_at_peak,tensile_strength,reduction_area,elongation,hardness,impact
pla,0.2,2,20,grid,50,210,60,100,1200,45.2,12.1,4.5,78,18.2
```

- [ ] **Step 3: Sanity-check with pandas**

```bash
python - <<'PY'
import pandas as pd
df = pd.read_csv("data/datasets/mechanical_properties.csv")
assert set(df["material"].str.lower().unique()) <= {"pla","abs","petg"}
print(df.groupby(df.material.str.lower()).size())
print(df.isna().mean().round(3))
PY
```

Expected: each material has rows; NaN rate understood.

- [ ] **Step 4: Commit**

```bash
git add data/datasets/SOURCES.md data/datasets/mechanical_properties.csv
git commit -m "data: add mechanical property training CSV and sources"
```

---

### Task 3: Training script → joblib + routing/meta

**Files:**
- Create: `scripts/train_mechanical_models.py`
- Create: `storage/models/.gitkeep`
- Output: `storage/models/**` (commit small JSON; large joblib may be gitignored and produced in CI/deploy)

**Interfaces:**
- Consumes: `data/datasets/mechanical_properties.csv`, `DEFAULT_ROUTING`
- Produces:
  - `storage/models/{material}/{metric}/{algo}.joblib` — sklearn `Pipeline`
  - `storage/models/routing.json` — copy of preferred routes
  - `storage/models/metrics_meta.json` — `{material: {metric: {unit, label, r2: {algo: float}, reference: {low, high}}}}`

- [ ] **Step 1: Implement trainer**

```python
# scripts/train_mechanical_models.py (core logic)
from pathlib import Path
import json
import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    ExtraTreesRegressor,
    GradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.model_selection import cross_val_score
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeRegressor

from services.api.ml.constants import (
    ALGOS,
    DEFAULT_ROUTING,
    FEATURE_COLUMNS,
    METRIC_LABELS,
    METRIC_UNITS,
    METRICS,
    MATERIALS,
)

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data/datasets/mechanical_properties.csv"
OUT = ROOT / "storage/models"

ALGO_CTORS = {
    "knn": lambda: KNeighborsRegressor(n_neighbors=5),
    "extra_trees": lambda: ExtraTreesRegressor(n_estimators=200, random_state=42),
    "gradient_boosting": lambda: GradientBoostingRegressor(random_state=42),
    "random_forest": lambda: RandomForestRegressor(n_estimators=200, random_state=42),
    "decision_tree": lambda: DecisionTreeRegressor(random_state=42),
}

# Reference ranges for summary rules (literature-typical starting points; refine from dataset percentiles)
DEFAULT_REFERENCE = {
    "pla": {
        "tensile_strength": {"low": 40.0, "high": 70.0},
        "elongation": {"low": 2.0, "high": 10.0},
        "hardness": {"low": 70.0, "high": 90.0},
        "impact": {"low": 10.0, "high": 30.0},
        "load_at_peak": {"low": 800.0, "high": 2000.0},
        "reduction_area": {"low": 5.0, "high": 25.0},
    },
    "abs": {
        "tensile_strength": {"low": 30.0, "high": 55.0},
        "elongation": {"low": 3.0, "high": 20.0},
        "hardness": {"low": 65.0, "high": 85.0},
        "impact": {"low": 15.0, "high": 40.0},
        "load_at_peak": {"low": 700.0, "high": 1800.0},
        "reduction_area": {"low": 5.0, "high": 30.0},
    },
    "petg": {
        "tensile_strength": {"low": 35.0, "high": 60.0},
        "elongation": {"low": 5.0, "high": 25.0},
        "hardness": {"low": 60.0, "high": 80.0},
        "impact": {"low": 15.0, "high": 45.0},
        "load_at_peak": {"low": 750.0, "high": 1900.0},
        "reduction_area": {"low": 5.0, "high": 30.0},
    },
}


def build_xy(df: pd.DataFrame, metric: str):
    d = df.dropna(subset=[metric]).copy()
    d["infill_pattern"] = d["infill_pattern"].str.lower()
    X = pd.DataFrame({
        "layer_height": d["layer_height"],
        "wall_thickness": d["wall_thickness"],
        "infill_density": d["infill_density"],
        "infill_pattern_grid": (d["infill_pattern"] == "grid").astype(float),
        "infill_pattern_honeycomb": (d["infill_pattern"] == "honeycomb").astype(float),
        "print_speed": d["print_speed"],
        "nozzle_temperature": d["nozzle_temperature"],
        "bed_temperature": d["bed_temperature"],
        "fan_speed": d["fan_speed"],
    })
    y = d[metric].astype(float)
    return X[FEATURE_COLUMNS], y


def make_pipeline(algo: str) -> Pipeline:
    num = [c for c in FEATURE_COLUMNS if not c.startswith("infill_pattern_")]
    pre = ColumnTransformer(
        [("num", StandardScaler(), num)],
        remainder="passthrough",
    )
    return Pipeline([("pre", pre), ("model", ALGO_CTORS[algo]())])


def main() -> None:
    df = pd.read_csv(CSV)
    df["material"] = df["material"].str.lower()
    meta: dict = {}
    OUT.mkdir(parents=True, exist_ok=True)
    for material in MATERIALS:
        mdf = df[df["material"] == material]
        meta[material] = {}
        for metric in METRICS:
            X, y = build_xy(mdf, metric)
            if len(y) < 5:
                continue
            meta[material][metric] = {
                "unit": METRIC_UNITS[metric],
                "label": METRIC_LABELS[metric],
                "r2": {},
                "reference": DEFAULT_REFERENCE[material][metric],
            }
            for algo in ALGOS:
                pipe = make_pipeline(algo)
                scores = cross_val_score(pipe, X, y, cv=min(5, len(y)), scoring="r2")
                pipe.fit(X, y)
                dest = OUT / material / metric
                dest.mkdir(parents=True, exist_ok=True)
                joblib.dump(pipe, dest / f"{algo}.joblib")
                meta[material][metric]["r2"][algo] = float(scores.mean())
    (OUT / "routing.json").write_text(json.dumps(DEFAULT_ROUTING, indent=2))
    (OUT / "metrics_meta.json").write_text(json.dumps(meta, indent=2))
    print("Wrote models to", OUT)


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Ensure dependencies**

Add to `requirements.txt` if missing:

```text
scikit-learn>=1.3
joblib>=1.3
pandas>=2.0
```

- [ ] **Step 3: Run training**

```bash
cd /Users/minnie/Desktop/WAICY/printguard-ai
PYTHONPATH=. python scripts/train_mechanical_models.py
ls storage/models/pla/tensile_strength/
cat storage/models/routing.json | head
```

Expected: joblib files + JSON present.

- [ ] **Step 4: Commit script + JSON meta (gitignore bulky joblib if desired)**

```bash
echo 'storage/models/**/*.joblib' >> .gitignore   # optional
git add scripts/train_mechanical_models.py storage/models/routing.json storage/models/metrics_meta.json requirements.txt
git commit -m "feat(ml): add mechanical model training script and routing artifacts"
```

---

### Task 4: Summary builder + ModelRouter

**Files:**
- Create: `services/api/ml/summary.py`
- Create: `services/api/ml/router.py`
- Test: `tests/api/test_model_router.py`

**Interfaces:**
- Consumes: `storage/models/*`, `get_preferred_algo`, print params dict
- Produces:
  - `build_summary(material, details, meta) -> dict` with `confidence`, `risk_level`, `risk_points`
  - `ModelRouter.predict(material: str, print_params: dict) -> dict` matching spec response (`summary` + `details`)

- [ ] **Step 1: Write failing tests**

```python
# tests/api/test_model_router.py
from services.api.ml.summary import build_summary

def test_risk_level_high_when_many_points():
    details = [
        {"metric": "tensile_strength", "value": 10.0, "status": "ok", "r2": 0.9, "model": "knn"},
        {"metric": "hardness", "value": 10.0, "status": "ok", "r2": 0.9, "model": "extra_trees"},
        {"metric": "impact", "value": 1.0, "status": "ok", "r2": 0.9, "model": "gradient_boosting"},
    ]
    meta = {
        "tensile_strength": {"reference": {"low": 40, "high": 70}, "r2": {"knn": 0.9}},
        "hardness": {"reference": {"low": 70, "high": 90}, "r2": {"extra_trees": 0.9}},
        "impact": {"reference": {"low": 10, "high": 30}, "r2": {"gradient_boosting": 0.9}},
    }
    s = build_summary("pla", details, meta)
    assert s["risk_level"] == "high"
    assert 1 <= len(s["risk_points"]) <= 3
    assert 0.0 <= s["confidence"] <= 1.0
```

- [ ] **Step 2: Run test (expect fail)**

Run: `pytest tests/api/test_model_router.py::test_risk_level_high_when_many_points -v`

- [ ] **Step 3: Implement summary.py**

```python
# services/api/ml/summary.py
from __future__ import annotations

from services.api.ml.constants import METRIC_LABELS


def build_summary(material: str, details: list[dict], meta: dict) -> dict:
    points: list[str] = []
    r2s: list[float] = []
    for row in details:
        if row.get("status") != "ok":
            continue
        metric = row["metric"]
        r2s.append(float(row.get("r2") or 0.0))
        ref = (meta.get(metric) or {}).get("reference") or {}
        low = ref.get("low")
        if low is not None and row["value"] is not None and float(row["value"]) < float(low):
            label = METRIC_LABELS.get(metric, metric)
            points.append(f"{label} below typical {material.upper()} range")
    points = points[:3]
    if len(points) >= 3:
        level = "high"
    elif len(points) == 2:
        level = "medium"
    elif len(points) == 1:
        level = "medium"
    else:
        level = "low"
    confidence = sum(r2s) / len(r2s) if r2s else 0.0
    confidence = max(0.0, min(1.0, confidence))
    return {
        "confidence": round(confidence, 3),
        "risk_level": level,
        "risk_points": points,
    }
```

- [ ] **Step 4: Implement router.py**

```python
# services/api/ml/router.py
from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd

from services.api.ml.constants import (
    FEATURE_COLUMNS,
    METRIC_LABELS,
    METRIC_UNITS,
    METRICS,
    get_preferred_algo,
)
from services.api.ml.summary import build_summary

DEFAULT_MODELS_ROOT = Path(__file__).resolve().parents[3] / "storage" / "models"


class ModelRouter:
    def __init__(self, models_root: Path | None = None) -> None:
        self.root = Path(models_root or DEFAULT_MODELS_ROOT)
        self.routing = json.loads((self.root / "routing.json").read_text())
        self.meta = json.loads((self.root / "metrics_meta.json").read_text())

    def _feature_frame(self, print_params: dict) -> pd.DataFrame:
        pattern = str(print_params["infill_pattern"]).lower()
        row = {
            "layer_height": float(print_params["layer_height"]),
            "wall_thickness": float(print_params["wall_thickness"]),
            "infill_density": float(print_params["infill_density"]),
            "infill_pattern_grid": 1.0 if pattern == "grid" else 0.0,
            "infill_pattern_honeycomb": 1.0 if pattern == "honeycomb" else 0.0,
            "print_speed": float(print_params["print_speed"]),
            "nozzle_temperature": float(print_params["nozzle_temperature"]),
            "bed_temperature": float(print_params["bed_temperature"]),
            "fan_speed": float(print_params["fan_speed"]),
        }
        return pd.DataFrame([row])[FEATURE_COLUMNS]

    def _load(self, material: str, metric: str, algo: str):
        path = self.root / material / metric / f"{algo}.joblib"
        if not path.exists():
            return None
        return joblib.load(path)

    def predict(self, material: str, print_params: dict) -> dict:
        material = material.lower()
        X = self._feature_frame(print_params)
        details = []
        loaded_any = False
        for metric in METRICS:
            preferred = self.routing.get(material, {}).get(metric) or get_preferred_algo(material, metric)
            model = self._load(material, metric, preferred)
            used = preferred
            if model is None:
                model = self._load(material, metric, "random_forest")
                used = "random_forest"
            mmeta = (self.meta.get(material) or {}).get(metric) or {}
            if model is None:
                details.append({
                    "metric": metric,
                    "label": METRIC_LABELS[metric],
                    "value": None,
                    "unit": METRIC_UNITS[metric],
                    "model": preferred,
                    "r2": None,
                    "status": "unavailable",
                })
                continue
            loaded_any = True
            value = float(model.predict(X)[0])
            r2 = (mmeta.get("r2") or {}).get(used)
            details.append({
                "metric": metric,
                "label": mmeta.get("label") or METRIC_LABELS[metric],
                "value": round(value, 3),
                "unit": mmeta.get("unit") or METRIC_UNITS[metric],
                "model": used,
                "r2": r2,
                "status": "ok",
            })
        if not loaded_any:
            raise FileNotFoundError("No mechanical models available; run scripts/train_mechanical_models.py")
        summary = build_summary(material, details, self.meta.get(material) or {})
        return {"material": material, "summary": summary, "details": details}
```

- [ ] **Step 5: Integration smoke test with trained artifacts**

```python
def test_router_predicts_pla(tmp_path=None):
    from services.api.ml.router import ModelRouter
    r = ModelRouter()  # uses storage/models
    out = r.predict("pla", {
        "layer_height": 0.2,
        "wall_thickness": 2,
        "infill_density": 20,
        "infill_pattern": "grid",
        "print_speed": 50,
        "nozzle_temperature": 210,
        "bed_temperature": 60,
        "fan_speed": 100,
    })
    assert out["summary"]["risk_level"] in {"low", "medium", "high"}
    assert len(out["details"]) == 6
```

Run: `pytest tests/api/test_model_router.py -v`  
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add services/api/ml/summary.py services/api/ml/router.py tests/api/test_model_router.py
git commit -m "feat(ml): add ModelRouter and summary builder"
```

---

### Task 5: Extend API schemas + `/predict/` handler

**Files:**
- Modify: existing schemas module (locate in Task 0; typically under `services/api/`)
- Modify: predict route handler
- Test: `tests/api/test_predict_endpoint.py` (or extend existing)

**Interfaces:**
- Consumes: `ModelRouter.predict`
- Produces: Extended OpenAPI:
  - `PrintParams.material` enum includes `petg`
  - `PredictResponse` keeps existing fields for compatibility and adds:
    - `mechanical: { material, summary, details }`  
    OR flatten `summary`/`details` at top level per spec — **prefer nested `mechanical` to avoid breaking current clients**, and map:
    - `risk_score` ← derive 0–100 from summary (`low=25, medium=55, high=85`)
    - `failure_reasons` / `recommendations` ← include `risk_points` text for backward UI

Current live schema (from prod OpenAPI):

```text
PredictRequest: file_path, file_name?, print_params
PrintParams.material: pla|abs   → add petg
PredictResponse: job_id, status, risk_score, failure_types, failure_categories?,
                 failure_reasons, recommendations, features, model
```

- [ ] **Step 1: Extend PrintParams**

```python
material: Literal["pla", "abs", "petg"]
```

- [ ] **Step 2: Add response models**

```python
class MechanicalDetail(BaseModel):
    metric: str
    label: str
    value: float | None = None
    unit: str
    model: str
    r2: float | None = None
    status: Literal["ok", "unavailable"]

class MechanicalSummary(BaseModel):
    confidence: float
    risk_level: Literal["low", "medium", "high"]
    risk_points: list[str]

class MechanicalReport(BaseModel):
    material: str
    summary: MechanicalSummary
    details: list[MechanicalDetail]

# On PredictResponse:
mechanical: MechanicalReport | None = None
```

- [ ] **Step 3: Wire predict handler**

Inside existing `predict` endpoint, after any current feature extraction:

```python
from fastapi import HTTPException
from services.api.ml.router import ModelRouter

LEVEL_SCORE = {"low": 25, "medium": 55, "high": 85}

try:
    report = ModelRouter().predict(params.material, params.model_dump())
except FileNotFoundError as e:
    raise HTTPException(status_code=503, detail=str(e))

summary = report["summary"]
# merge into PredictResponse fields
risk_score = LEVEL_SCORE[summary["risk_level"]]
failure_reasons = list(summary["risk_points"]) or ["No major mechanical risk flags"]
recommendations = [
    "Review detailed mechanical report for metric-level predictions",
    "Models auto-selected by material",
]
model = "mechanical-router-v1"
mechanical = report
```

Keep generating `job_id` / `features` as today.

- [ ] **Step 4: Manual smoke against API**

```bash
# with uvicorn running locally or against docker
curl -s http://127.0.0.1:8000/openapi.json | python -c "import sys,json; s=json.load(sys.stdin); print(s['components']['schemas']['PrintParams']['properties']['material'])"
```

Expected: enum includes `petg`.

- [ ] **Step 5: Commit**

```bash
git add services/api tests/api/test_predict_endpoint.py
git commit -m "feat(api): route predict through mechanical ModelRouter and add petg"
```

---

### Task 6: Frontend — PETG + summary + collapsible details

**Files:**
- Modify: main page / form component under `apps/web` (locate exact file in Task 0; currently Next.js `app/page` style)
- Create (if helpful): `apps/web/components/RiskReportPanel.tsx`

**Interfaces:**
- Consumes: `PredictResponse.mechanical` (+ legacy `risk_score` / `failure_reasons`)
- Produces: UI states empty / loading / summary / expanded details

- [ ] **Step 1: Add PETG to material `<select>`**

```tsx
<option value="pla">PLA</option>
<option value="abs">ABS</option>
<option value="petg">PETG</option>
```

- [ ] **Step 2: Implement RiskReportPanel**

```tsx
// apps/web/components/RiskReportPanel.tsx
"use client";

import { useEffect, useState } from "react";

type MechanicalDetail = {
  metric: string;
  label: string;
  value: number | null;
  unit: string;
  model: string;
  r2: number | null;
  status: "ok" | "unavailable";
};

type MechanicalReport = {
  material: string;
  summary: {
    confidence: number;
    risk_level: "low" | "medium" | "high";
    risk_points: string[];
  };
  details: MechanicalDetail[];
};

export function RiskReportPanel({
  loading,
  report,
}: {
  loading: boolean;
  report: MechanicalReport | null;
}) {
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const saved = sessionStorage.getItem("pg-detail-open");
    if (saved === "1") setOpen(true);
  }, []);

  useEffect(() => {
    sessionStorage.setItem("pg-detail-open", open ? "1" : "0");
  }, [open]);

  if (loading) {
    return <div className="animate-pulse h-40 bg-gray-100 rounded-xl" />;
  }
  if (!report) {
    return (
      <div className="text-center py-12 text-gray-500">
        <p className="text-lg font-medium">No reports yet</p>
        <p className="text-sm mt-1">Submit a print job to generate a risk analysis report</p>
      </div>
    );
  }

  const { summary, details } = report;
  return (
    <div className="space-y-6">
      <div>
        <span className="inline-flex px-3 py-1 rounded-full text-sm font-semibold bg-amber-100 text-amber-800">
          {summary.risk_level.toUpperCase()}
        </span>
        <div className="mt-4">
          <div className="flex justify-between text-sm text-gray-600 mb-1">
            <span>Confidence</span>
            <span>{Math.round(summary.confidence * 100)}%</span>
          </div>
          <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-blue-600"
              style={{ width: `${Math.round(summary.confidence * 100)}%` }}
            />
          </div>
        </div>
        <ul className="mt-4 space-y-2 text-sm text-gray-700 list-disc pl-5">
          {(summary.risk_points.length
            ? summary.risk_points
            : ["No major mechanical risk flags"]
          ).map((p) => (
            <li key={p}>{p}</li>
          ))}
        </ul>
        <p className="mt-3 text-xs text-gray-400">Models auto-selected by material</p>
      </div>

      <div className="border-t pt-4">
        <button
          type="button"
          className="w-full flex justify-between items-center text-left font-semibold text-gray-900"
          onClick={() => setOpen((v) => !v)}
        >
          <span>Detailed mechanical report</span>
          <span aria-hidden>{open ? "−" : "+"}</span>
        </button>
        {open && (
          <div className="mt-4 space-y-3">
            {details.map((d) => (
              <div key={d.metric} className="flex justify-between gap-4 text-sm border-b pb-2">
                <div>
                  <div className="font-medium text-gray-900">{d.label}</div>
                  <div className="text-xs text-gray-500">
                    {d.model}
                    {d.r2 != null ? ` · R² ${d.r2.toFixed(3)}` : ""}
                  </div>
                </div>
                <div className="text-right font-semibold text-gray-900">
                  {d.status === "ok" && d.value != null ? `${d.value} ${d.unit}` : "N/A"}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
```

- [ ] **Step 3: Hook into submit handler**

After `POST /predict/`, read `response.mechanical` and pass to `RiskReportPanel`. If older response without `mechanical`, fall back to legacy `failure_reasons` list only.

- [ ] **Step 4: Manual UI check**

```bash
cd apps/web && npm run build
```

Expected: build succeeds. In browser: select PETG, submit, see summary; expand details.

- [ ] **Step 5: Commit**

```bash
git add apps/web
git commit -m "feat(web): PETG option and collapsible mechanical risk report"
```

---

### Task 7: Deploy artifacts to production host

**Files:**
- Deploy: rsync code + `storage/models` to `47.84.225.91:/opt/printguard-ai`
- Modify if needed: `deploy/Dockerfile.api` to COPY models / install sklearn

**Interfaces:**
- Consumes: trained joblib + updated API/web images
- Produces: live `http://3dprintguard.site` serving new predict payload

- [ ] **Step 1: Ensure API image has sklearn**

Confirm `deploy/Dockerfile.api` installs from `requirements.txt` including scikit-learn.

- [ ] **Step 2: Sync and rebuild**

```bash
rsync -avz --exclude node_modules \
  /Users/minnie/Desktop/WAICY/printguard-ai/ \
  root@47.84.225.91:/opt/printguard-ai/

ssh root@47.84.225.91 'cd /opt/printguard-ai && \
  docker compose --env-file deploy/.env.production -f docker-compose.prod.yml build api web && \
  docker compose --env-file deploy/.env.production -f docker-compose.prod.yml up -d && \
  docker compose --env-file deploy/.env.production -f docker-compose.prod.yml restart nginx'
```

- [ ] **Step 3: Smoke prod**

```bash
curl -s http://3dprintguard.site/openapi.json | python -c "import sys,json; print(json.load(sys.stdin)['components']['schemas']['PrintParams']['properties']['material']['enum'])"
# expect: pla, abs, petg
```

Also submit one job from the UI for PLA and PETG.

- [ ] **Step 4: Commit any deploy doc tweaks**

```bash
git add deploy README.md
git commit -m "chore(deploy): document mechanical model artifacts for prod"
```

---

## Spec coverage checklist

| Spec requirement | Task |
|------------------|------|
| Routing table PLA/ABS/PETG × metrics | Task 1 |
| Train KNN/ET/GDB/RF/DT from paper datasets | Tasks 2–3 |
| joblib + routing.json + metrics_meta.json | Task 3 |
| Auto ModelRouter + RF fallback + 503 | Task 4 |
| summary confidence / risk_points / risk_level | Task 4 |
| Extend `/predict/` + petg in PrintParams | Task 5 |
| Simple summary + collapsible details UI | Task 6 |
| Deploy to Aliyun host | Task 7 |

## Placeholder / consistency self-review

- No TBD steps; OpenAPI field names taken from live prod schema.
- Nested `mechanical` preserves existing `PredictResponse` while matching the approved summary/details shape.
- Algo string names consistent: `knn`, `extra_trees`, `gradient_boosting`, `random_forest`, `decision_tree`.
- Task 0 is mandatory because the local tree is docs-only today.
