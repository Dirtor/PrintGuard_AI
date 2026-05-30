# File-First Prediction Direction

## Decision

PrintGuard AI should focus the MVP on file-based printability and failure-risk prediction:

```text
STL / G-code / slicer parameters
-> feature extraction
-> risk prediction
-> reasons and recommendations
```

Webcam monitoring remains future work. It should update a prediction during printing, not define the first product loop.

## Rationale

The file-first path is easier to demonstrate and aligns better with the repository's current state. It needs upload handling, feature extraction, a baseline model, and explainable output. Webcam monitoring requires camera setup, frame ingestion, lighting and angle robustness, real-time inference, and printer integration. Mature tools already exist in that space, so competing there first would weaken the project positioning.

The important accuracy caveat is that STL and G-code cannot observe every real-world failure cause. Bed leveling, nozzle health, filament moisture, printer calibration, and ambient conditions remain outside the file data. The product should therefore say "printability risk prediction" or "failure-risk assessment", not guaranteed final print success.

## MVP Scope

The MVP includes:

- Print job creation
- STL upload
- Optional G-code upload
- Manual slicer/material parameter input
- Geometry feature extraction
- G-code feature extraction
- Rule-based baseline prediction
- Prediction API
- Risk dashboard
- Reasons and recommendations
- Label submission for later training

The MVP excludes:

- Webcam live monitoring
- Automatic printer pause/control
- Multi-printer scheduling
- Industrial telemetry
- Full multi-modal transformer models

## Architecture

The architecture remains a modular monolith:

- Frontend: upload, parameter input, STL preview, feature display, risk report, label entry
- API: job lifecycle, file records, analysis trigger, prediction and label endpoints
- Worker: STL analysis, G-code analysis, baseline inference, report generation
- ML package: feature extraction, rules, XGBoost/LightGBM training later, explanations
- Storage: PostgreSQL for metadata, local/MinIO object storage for files and reports

## Data Flow

1. User creates a print job.
2. User uploads an STL file and optionally a G-code file.
3. User enters material and slicer settings.
4. Worker extracts geometry, toolpath, and process features.
5. Prediction engine returns success probability and risks for first-layer failure, layer shift, and support collapse.
6. Explanation module returns top reasons and recommendations.
7. User labels the final print outcome after printing.
8. Labels and extracted features support future XGBoost/LightGBM training.

## Testing and Acceptance

Documentation is aligned when:

- README describes file-first prediction as the core MVP.
- Architecture, API, data model, roadmap, and literature review all place webcam monitoring after the prediction loop.
- Prediction outputs are framed as risk assessment.
- The first implementation path is upload -> feature extraction -> prediction -> explanation -> label.

Future implementation should be tested with fixture STL/G-code files, deterministic feature extraction tests, baseline prediction tests, API response contract tests, and dataset export checks.
