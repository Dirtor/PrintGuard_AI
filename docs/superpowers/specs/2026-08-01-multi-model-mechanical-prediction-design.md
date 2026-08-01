# Multi-Model Mechanical Property Prediction Design

**Date:** 2026-08-01  
**Project:** PrintGuard AI  
**Status:** Draft for user review

## Goal

Integrate five sklearn regressors—**KNN**, **Extra Trees**, **Gradient Boosting**, **Random Forest**, and **Decision Tree**—with **paper-driven automatic routing** by material and metric. The homepage risk report stays simple; mechanical metrics live in a collapsed detailed section.

## Decisions (approved)

| Topic | Choice |
|-------|--------|
| Model selection UX | Auto-route by material + metric (no manual model picker) |
| Training data | Train from paper datasets; supplement from related open FDM ML datasets when needed |
| Report UX | Simple summary by default; expandable detailed mechanical report |
| Risk summary | No separate risk model; confidence + main risk-point copy derived from predicted metrics vs material reference ranges |
| Architecture | Material × metric model matrix (Approach 1) |

## Scope

### In scope

- Materials: PLA, ABS, PETG
- Metrics: Load at Peak, Tensile Strength, Reduction Area, Elongation, Hardness, Impact
- Models: KNN, Extra Trees, Gradient Boosting, Random Forest, Decision Tree
- Training pipeline + joblib artifacts + routing table
- Predict API response shape for summary + details
- Frontend: PETG option; summary card; collapsible detailed report

### Out of scope (this phase)

- Manual model selection / side-by-side model comparison UI
- Separate trained risk classifier
- Heavy charts in the detailed report
- Geometry-from-STL features for mechanical regression (file upload remains; features for v1 are print settings)

## Section 1 — Routing and data

### Target metrics (detailed report)

- `load_at_peak`
- `tensile_strength`
- `reduction_area`
- `elongation`
- `hardness`
- `impact`

### Auto-routing table (2026 Scientific Reports results)

| Material | Load at Peak / Tensile Strength | Reduction Area / Elongation / Impact | Hardness |
|----------|----------------------------------|--------------------------------------|----------|
| PLA | KNN | Gradient Boosting | Extra Trees |
| ABS | Extra Trees | Gradient Boosting | Extra Trees |
| PETG | Gradient Boosting | Gradient Boosting | KNN |

- **Random Forest** and **Decision Tree**: trained as baselines; not used for default inference.
- **Fallback**: if the preferred model artifact is missing, use Random Forest for that metric; if all models missing, return HTTP 503 with a clear error.

### Data strategy

1. Primary alignment: [Multi-target ML for FDM polymers (Scientific Reports, 2026)](https://www.nature.com/articles/s41598-026-49134-6) feature/target definitions.
2. If authors’ raw tables are not redistributable, assemble equivalent training CSVs from related open Taguchi/L27-style FDM mechanical datasets covering PLA/ABS/PETG, documenting sources in `data/datasets/SOURCES.md`.
3. Canonical CSV schema (illustrative columns):

```text
material, layer_height, wall_thickness, infill_density, infill_pattern,
print_speed, nozzle_temperature, bed_temperature, fan_speed,
load_at_peak, tensile_strength, reduction_area, elongation, hardness, impact
```

4. Training outputs:

```text
storage/models/{material}/{metric}/{algo}.joblib
storage/models/routing.json
storage/models/metrics_meta.json   # per-model validation R², units, reference ranges
```

### Simple summary (no dedicated risk model)

- **confidence**: weighted blend of available metric models’ validation R² (and optional prediction uncertainty later).
- **risk_points**: up to 3 short strings when predicted values fall below material-specific reference bands (e.g. “Tensile strength below typical PLA range”).
- **risk_level**: `low` / `medium` / `high` derived from count/severity of risk_points (rule-based).

## Section 2 — API / inference pipeline

### Inputs

Existing print job form fields, extended with PETG:

- File: STL / G-code (optional for mechanical path in v1)
- `material`: `pla` | `abs` | `petg`
- `layer_height`, `wall_thickness`, `infill_density`, `infill_pattern`
- `print_speed`, `nozzle_temperature`, `bed_temperature`, `fan_speed`

### Flow

1. Client submits job / calls `POST /predict/` (keep compatibility with current upload → predict flow).
2. Server loads `routing.json` for the material.
3. For each metric, load the routed `.joblib` (or RF fallback) and predict.
4. Build `summary` and `details`.
5. Return JSON; frontend renders summary always and details behind a disclosure.

### Response shape

```json
{
  "material": "pla",
  "summary": {
    "confidence": 0.91,
    "risk_level": "medium",
    "risk_points": ["Tensile strength below typical PLA range"]
  },
  "details": [
    {
      "metric": "tensile_strength",
      "label": "Tensile Strength",
      "value": 42.3,
      "unit": "MPa",
      "model": "knn",
      "r2": 0.871,
      "status": "ok"
    }
  ]
}
```

Unavailable metrics use `"status": "unavailable"` and omit or null `value`.

### Code / layout touchpoints

Relative to the deployed tree (`/opt/printguard-ai` / local repo mirror):

| Area | Responsibility |
|------|----------------|
| `scripts/train_models.py` | Train KNN/ET/GDB/RF/DT per material×metric; write joblib + routing/meta |
| `data/datasets/` | Clean CSVs + `SOURCES.md` |
| `storage/models/` | Artifacts consumed at runtime |
| `services/api` | Routing, inference orchestration, response schema |
| `services/worker` | Optional async later; **v1 sync in API** is acceptable |
| `apps/web` (Next.js) | Form + report UI |

### Failure behavior

- Missing preferred model → RF fallback for that metric.
- No models at all → `503` with message to run training / deploy artifacts.
- Partial data → summary from available metrics; unavailable rows in details.

## Section 3 — Frontend report UI

### Form

- Material select: PLA / ABS / **PETG**
- Keep existing numeric/select print settings
- Submit generates / refreshes the report panel

### Report panel (Risk Report)

**Always visible — simple summary**

- Risk level badge (Low / Medium / High)
- Confidence as percent or bar
- Up to 3 risk-point bullets
- Footnote: “Models auto-selected by material”

**Collapsed by default — detailed mechanical report**

- Disclosure: “Detailed mechanical report”
- Expanded rows/cards: metric label, value + unit, model name, optional R²
- `N/A` for unavailable metrics without breaking the panel

**States**

- Empty: “No reports yet”
- Loading: summary skeleton
- Expanded state may persist in `sessionStorage`; default after full refresh remains collapsed

### Explicit non-goals (UI)

- No user-facing model picker
- No dumping all mechanical numbers on the summary surface
- No complex charts in this phase

## Implementation phases (high level)

1. **Data + training**: assemble CSVs, train five algorithms, export routing/meta.
2. **API**: wire predict path to router + artifacts; stabilize response schema.
3. **Web**: PETG + summary/details disclosure UI.
4. **Verify**: unit tests for routing; smoke predict for PLA/ABS/PETG; deploy compose restart.

## Open items (non-blocking)

- Exact feature column mapping once dataset tables are locked.
- Numeric reference ranges per material for risk_points copy (can start from literature typical ranges and refine).
- Whether G-code/STL geometric features are added in a later phase.

## Spec self-review

- [x] No placeholder “TBD” left for core routing/API/UI behavior
- [x] Consistent with approved Approach 1 and choices A / B / summary-C
- [x] RF/DT role clarified (baseline + fallback, not default route)
- [x] Scope excludes manual model selection and dedicated risk model
- [x] User review of this file before implementation planning
