# PrintGuard AI

PrintGuard AI is a research-oriented FDM 3D printing risk prediction system. The core workflow is:

```text
Upload STL / G-code / slicer parameters
        |
        v
Extract geometry, toolpath, and process features
        |
        v
Predict printability and failure risk
        |
        v
Return risk scores, reasons, and optimization suggestions
```

The project is intentionally focused on prediction from model and print files first. Webcam monitoring is treated as a later enhancement for updating risk during printing, not as the MVP's main feature.

## Architecture Documents

- [System Architecture](docs/architecture/system.md)
- [API Design](docs/product/api-design.md)
- [Data Model](docs/product/data-model.md)
- [Development Roadmap](docs/product/roadmap.md)
- [Literature Review](docs/research/literature-review.md)
- [Security Notes](docs/development/security.md)

## Project Goal

The main goal is to estimate printability and failure risk before a user starts, or early in the preparation of, an FDM print. The system should help users answer:

- Is this model likely to print successfully?
- Which failure types are most likely?
- Which geometry, G-code, or slicer settings are causing risk?
- What settings or design changes could reduce risk?

The project should not claim that STL/G-code alone can perfectly predict final print success. Real outcomes also depend on bed leveling, nozzle condition, filament moisture, printer calibration, ambient environment, and user setup. The MVP should therefore present predictions as risk assessment and decision support.

## Target Users

Primary users:

- Hobby makers
- Beginner 3D printing users
- Students
- School laboratories
- STEM education projects

Secondary users:

- Advanced makers
- Small print farms
- AI and additive manufacturing researchers

## Core Innovation

Most existing consumer-facing tools focus on detecting visible failures after a print has already started. PrintGuard AI focuses on pre-print and file-based risk prediction.

| Innovation | Description |
| --- | --- |
| File-first prediction | Predict printability risk from STL, G-code, and slicer/material parameters |
| Explainable risk scoring | Return risk scores with feature-level reasons |
| Practical recommendations | Suggest support, temperature, speed, orientation, or geometry changes |
| Research-ready dataset loop | Store features, labels, and model versions for reproducible experiments |
| Optional live update path | Add webcam monitoring later to adjust risk during printing |

## Problem Definition

Current FDM workflows split the user's work across many tools:

| Tool | Purpose |
| --- | --- |
| Cura / PrusaSlicer / SuperSlicer | Slice models and configure print settings |
| Mesh repair tools | Fix geometry issues |
| OctoPrint / Klipper dashboards | Manage print execution |
| Obico-style systems | Detect visible print failures from camera frames |

The missing product layer is a unified prediction tool that takes the print artifacts users already have and explains file-level risk before material and time are wasted.

Research question:

> How can AI estimate FDM printability and failure risk from STL geometry, G-code toolpaths, and slicer/material parameters before visible failure occurs?

## MVP Scope

Included in the MVP:

- STL upload
- Optional G-code upload
- Manual slicer/material parameter input
- Geometry feature extraction
- G-code feature extraction
- Rule-based baseline risk scoring
- XGBoost/LightGBM training path once labeled data exists
- Failure risk prediction for selected failure types
- Human-readable reasons and optimization suggestions
- Label entry after printing to improve the dataset

Deferred from the MVP:

- Webcam real-time monitoring
- Automatic printer control
- Multi-printer scheduling
- Industrial telemetry integrations
- Full multi-modal transformer models
- Reinforcement learning optimization

## Primary Failure Types

The first prediction model should focus on three failure categories:

| Failure Type | Main Input Signals |
| --- | --- |
| First layer failure | bed temperature, material, layer height, first-layer speed, model footprint |
| Layer shift | G-code motion complexity, feedrate changes, acceleration-related features |
| Support collapse | overhang ratio, support area estimate, support density, model height |

Other failures such as warping, spaghetti, and under-extrusion can be added after the baseline dataset and labeling loop are stable.

## System Architecture

```text
User Uploads Print Artifacts
  - STL
  - optional G-code
  - slicer/material parameters
        |
        v
Backend API creates a print job
        |
        v
Worker extracts features
  - geometry features
  - G-code/toolpath features
  - process parameter features
        |
        v
Prediction engine
  - rule baseline first
  - XGBoost/LightGBM after labels
        |
        v
Risk report
  - success probability
  - first layer risk
  - layer shift risk
  - support collapse risk
  - reasons
  - recommendations
```

Recommended stack:

- Frontend: Next.js, React, TailwindCSS, Three.js
- Backend API: FastAPI
- Worker: Celery or RQ with Redis
- ML package: Python, scikit-learn, XGBoost or LightGBM
- Geometry tools: trimesh first, Open3D later
- Storage: PostgreSQL plus local/MinIO object storage

## Feature Extraction

### Geometry Features

| Feature | Purpose |
| --- | --- |
| Model height | Stability and print duration proxy |
| Bounding box | Printer limit and footprint analysis |
| Footprint area | First-layer adhesion signal |
| Overhang ratio | Support and collapse risk |
| Support area estimate | Support requirement signal |
| Surface complexity | Difficulty estimate |
| Thin wall count | Structural weakness signal |

### G-code Features

| Feature | Purpose |
| --- | --- |
| Layer count | Print duration and complexity |
| Travel distance | Motion and time estimate |
| Retraction count | Stringing and motion complexity |
| Speed change count | Layer shift and mechanical stress signal |
| Average feedrate | Process aggressiveness |
| Maximum feedrate | Layer shift risk signal |
| Extrusion distance | Material and time estimate |

### Process Parameters

| Parameter | Purpose |
| --- | --- |
| Material | Temperature and adhesion assumptions |
| Nozzle temperature | Under/over extrusion risk |
| Bed temperature | First-layer and warping risk |
| Print speed | Quality and mechanical stress signal |
| Layer height | Adhesion, detail, and print time signal |
| Support density | Support-collapse risk signal |

## Prediction Output

Example response:

```json
{
  "success_probability": 0.78,
  "risks": {
    "first_layer_failure": 0.62,
    "layer_shift": 0.18,
    "support_collapse": 0.41
  },
  "top_reasons": [
    {
      "code": "high_overhang_ratio",
      "message": "Model has large unsupported overhang areas.",
      "related_feature": "overhang_ratio",
      "weight": 0.31
    }
  ],
  "recommendations": [
    {
      "action": "increase_support_density",
      "reason": "Support collapse risk is elevated."
    }
  ],
  "model_version": "baseline-rules-v1"
}
```

## Dataset Plan

The project should build a research loop around real print outcomes:

1. Upload STL/G-code/settings.
2. Extract and store features.
3. Generate a prediction.
4. Print the part.
5. Label the outcome as success or failure.
6. Export features and labels for model training.
7. Compare rule-based, XGBoost, and LightGBM baselines.

Initial labels:

```text
success
first_layer_failure
layer_shift
support_collapse
warping
spaghetti
under_extrusion
unknown
```

The first model should train only on labels that have enough examples. The UI should make it clear when a score is generated by rules rather than by a trained model.

## Development Phases

### Phase 1: File-Based Prediction Foundation

- Repository structure
- FastAPI backend skeleton
- Job creation API
- STL upload API
- Manual slicer/material parameter input
- Local object storage
- Dashboard shell

### Phase 2: Feature Extraction

- STL geometry analyzer
- Optional G-code upload
- G-code feature extractor
- Feature result API
- Feature display in dashboard

### Phase 3: Baseline Risk Prediction

- Rule-based baseline predictor
- Prediction API
- Risk score dashboard
- Reason and recommendation generator
- Model version tracking

### Phase 4: Dataset and Training Loop

- Label submission API
- Labeling UI
- Dataset export script
- XGBoost/LightGBM training script
- Evaluation report with accuracy, precision, recall, F1, and ROC-AUC

### Phase 5: Optional Webcam Risk Update

- Webcam frame upload endpoint
- Basic frame-level analyzer
- Risk update panel
- Late fusion experiment between file-based prediction and image-based monitoring

## Evaluation Metrics

Model metrics:

- Accuracy
- Precision
- Recall
- F1-score
- ROC-AUC
- Calibration error for risk scores

System metrics:

- Upload-to-prediction latency
- Feature extraction time
- Prediction API response time
- Dataset export reproducibility

## Risks and Limitations

- STL/G-code cannot observe printer condition, bed leveling, nozzle health, filament moisture, or environmental factors.
- Small datasets can make trained models overfit.
- Different slicers and printer profiles may produce incompatible G-code patterns.
- Failure labels can be ambiguous without clear labeling rules.
- The first version should be described as risk assessment, not guaranteed failure prediction.

## Future Work

- Webcam monitoring as print-time risk update
- Point cloud features from STL geometry
- Orientation and support optimization
- Slicer profile recommendation
- Multi-modal fusion of file features and webcam evidence
- Automatic printer pause/control after the monitoring path is reliable

## Conclusion

PrintGuard AI should start as a file-first printability and failure-risk prediction system. This direction is easier to demonstrate than real-time webcam detection, has a clearer product loop for beginner users, and avoids competing directly with mature camera-monitoring tools. Webcam analysis remains valuable later, but the core MVP is:

```text
Upload print files -> predict risk -> explain why -> recommend changes
```
