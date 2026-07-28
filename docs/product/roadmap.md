# Development Roadmap

## Phase 1: File-Based Prediction Foundation

Goal: make the project runnable as a basic upload and prediction platform.

Deliverables:

- Repository structure
- FastAPI backend skeleton
- PostgreSQL schema
- Local file storage
- Job creation API
- STL upload API
- Manual slicer/material parameter input
- Dashboard shell

Acceptance:

- A user can create a print job and upload an STL file.
- The job appears in the dashboard.
- Uploaded file metadata is stored in the database.
- The job can capture material and slicer parameters needed for risk prediction.

## Phase 2: Feature Extraction

Goal: turn uploaded print artifacts into structured ML features.

Deliverables:

- STL geometry analyzer
- Manual slicer/material parameter capture
- Optional G-code upload
- G-code feature extractor
- Feature result API
- Feature display in dashboard

Acceptance:

- A job can produce geometry features.
- A job can produce G-code features when G-code is uploaded.
- Extracted features are saved and visible from the API.

## Phase 3: Baseline Risk Prediction

Goal: produce explainable failure-risk predictions.

Deliverables:

- Rule-based baseline predictor
- Prediction API
- Risk score dashboard
- Reason and recommendation generator
- Model version tracking

Acceptance:

- The system returns success probability.
- The system returns first layer, layer shift, and support collapse risks.
- Each high risk includes at least one human-readable reason and one recommendation.

## Phase 4: Dataset and Labeling

Goal: make the research and training loop reproducible.

Deliverables:

- Label submission API
- Labeling UI
- Dataset export script
- XGBoost/LightGBM training script once enough labels exist
- Training/evaluation split script
- Metrics report for accuracy, precision, recall, F1, and ROC-AUC

Acceptance:

- Finished prints can be labeled as success or failure.
- Labeled data can be exported for model training.
- A baseline evaluation report can be generated.
- Trained models can be versioned separately from rule-based predictions.

## Phase 5: Optional Webcam Risk Update

Goal: update the existing file-based risk score during printing.

Deliverables:

- Webcam frame upload endpoint
- Frame metadata table
- Basic OpenCV/CNN vision analyzer
- Real-time or sampled risk update
- Monitoring panel in dashboard

Acceptance:

- Webcam frames are stored and attached to print jobs.
- A frame-level risk score is generated.
- The dashboard shows updated monitoring risk separately from the original file-based prediction.

## Phase 6: Final Integration and Presentation

Goal: prepare a complete research/demo package.

Deliverables:

- Polished dashboard
- Architecture documentation
- API documentation
- Dataset methodology
- Model evaluation report
- Demo script
- Final presentation assets

Acceptance:

- The full flow can be demonstrated from upload to prediction to explanation.
- The system clearly communicates file-based printability risk prediction rather than guaranteed final print success.
- Webcam monitoring is presented as future or optional risk updating, not the core MVP.
