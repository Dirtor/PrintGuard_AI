# PrintGuard AI Architecture

## 1. Architecture Goal

PrintGuard AI is a research-oriented FDM printability and failure-risk prediction platform. The MVP should predict risk from uploaded print artifacts before printing starts by combining:

- STL geometry features
- G-code motion/toolpath features
- Slicer and material parameters

Webcam monitoring is a later risk-update module. It should not be required for the first working product.

The first version should stay practical for a small team: one web application, one backend API, one background worker, one ML package, and a database/object storage layer. The boundaries should still be clear enough to split into separate services later.

## 2. Recommended System Shape

Use a modular monolith for the MVP:

- Frontend: Next.js dashboard
- Backend API: FastAPI
- Background jobs: Celery or RQ with Redis
- ML pipeline: Python package inside the repository
- Metadata database: PostgreSQL
- File storage: local storage for development, MinIO or object storage later

This gives the project enough engineering structure without spending the first phase on microservice complexity.

## 3. High-Level Diagram

```mermaid
flowchart TD
  A["Frontend: Next.js Dashboard"] --> B["Backend API: FastAPI"]
  B --> C["Job Queue: Celery/RQ + Redis"]
  B --> D["PostgreSQL Metadata DB"]
  B --> E["Object Storage: Local/MinIO"]
  C --> F["STL Geometry Analyzer"]
  C --> G["Slicer Adapter"]
  C --> H["G-code Feature Extractor"]
  C --> I["ML Inference Engine"]
  F --> L["Feature Tables"]
  G --> L
  H --> L
  L --> I
  I --> M["Risk Score + Explanation + Suggestions"]
  M --> D
  B --> A
  N["Future Webcam Risk Update"] -.-> B
```

## 4. Repository Layout

```text
printguard-ai/
  apps/
    web/
      app/
      components/
      lib/
  services/
    api/
      app/
        main.py
        api/
        core/
        db/
        schemas/
        services/
    worker/
      worker.py
      tasks/
    ml/
      features/
      models/
      inference/
      training/
  packages/
    shared/
  data/
    raw/
    processed/
    labels/
  storage/
    uploads/
    gcode/
    frames/
    reports/
  docs/
    architecture.md
    api-design.md
    data-model.md
    roadmap.md
    security.md
  docker-compose.yml
  README.md
```

## 5. Component Responsibilities

### Frontend

The frontend is responsible for user interaction only:

- Upload STL and optional G-code files
- Capture or upload slicer/material parameters
- Preview the STL model with Three.js
- Display job status, extracted features, risk scores, explanations, and recommendations
- Collect final print labels after the user prints the part

The frontend should not run heavy geometry analysis or model inference.

### Backend API

The API owns request handling and system coordination:

- Create and update print jobs
- Store uploaded files
- Start background analysis jobs
- Expose feature, prediction, and label endpoints
- Validate inputs and normalize data
- Read/write metadata from PostgreSQL

The API should not run long CPU-heavy work inline.

### Worker

The worker runs long-running tasks:

- STL geometry feature extraction
- Optional slicer invocation
- G-code feature extraction
- Baseline ML inference
- Report generation

Workers should write outputs back to the database and object storage, then update job status.

### ML Package

The ML package should stay independent from web framework details:

- Feature extraction functions
- Baseline XGBoost/LightGBM models
- Model training scripts
- Inference wrappers
- Explanation and recommendation mapping

Its main contract is: standardized features in, standardized prediction result out.

### Database and Storage

PostgreSQL stores structured metadata:

- Print jobs
- Uploaded file records
- Extracted features
- Predictions
- Prediction reasons
- Human labels

Object storage stores large artifacts:

- STL files
- G-code files
- Generated reports
- Trained model artifacts when needed

## 6. End-to-End Data Flow

1. User creates a print job and uploads an STL file.
2. API saves metadata and stores the STL file.
3. API enqueues an analysis job.
4. Worker extracts geometry features from the STL.
5. Worker either parses uploaded G-code or calls a slicer adapter to generate G-code.
6. Worker extracts toolpath/motion features from G-code.
7. Worker combines geometry, slicer, material, and G-code features.
8. ML inference engine predicts success probability and failure-type risk.
9. Explanation module maps high-impact features to human-readable reasons.
10. Recommendation module generates optimization suggestions.
11. Frontend displays risk, reasons, and suggestions.
12. Human labels are saved after the print finishes to improve the dataset.

## 7. MVP Scope

The MVP should include:

- STL upload
- Manual slicer/material parameter input
- Optional G-code upload
- Geometry feature extraction
- G-code feature extraction
- Baseline risk prediction with rule-based or XGBoost model
- Explanation and recommendation output
- Dashboard for job status and risk results
- Label entry after print completion

The MVP should defer:

- Automatic printer control
- Multi-printer scheduling
- Full cloud deployment
- Webcam real-time monitoring
- Reinforcement learning
- Full multi-modal transformer model
- Industrial telemetry integrations

## 8. Model Strategy

### Phase 1: Baseline

Start with structured features and a simple model:

- Rule-based baseline for early development
- XGBoost or LightGBM once labeled data exists
- Separate risk outputs for first layer failure, layer shift, and support collapse

### Phase 2: Training Loop

Once labeled examples exist, upgrade from rules to supervised tabular models:

- XGBoost or LightGBM
- Feature importance and SHAP explanations
- Model version tracking
- Evaluation reports for accuracy, precision, recall, F1, and ROC-AUC

### Phase 3: Optional Webcam Risk Update

Add frame-level webcam analysis after the file-based prediction loop works:

- First layer quality signal
- Early spaghetti signal
- Support instability signal

The webcam model should update the existing risk score instead of replacing file-based pre-print prediction.

### Phase 4: Multi-Modal Research

Once enough data exists, experiment with:

- Late fusion of tabular and vision predictions
- Point cloud features from STL geometry
- Temporal vision models for print monitoring

## 9. Key Design Rules

- Keep heavy work out of HTTP request handlers.
- Keep ML code independent from API code.
- Store large files outside the database.
- Version every model used for prediction.
- Save enough features and labels to make experiments reproducible.
- Treat webcam analysis as a future risk-update module, not the MVP core.
- Keep MVP focused on the three primary failure types: first layer failure, layer shift, and support collapse.
