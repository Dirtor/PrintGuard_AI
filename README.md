# PrintGuard_AI
3D printing technology is widely used in education, prototyping, hobby manufacturing, and industrial production. However, one of the biggest challenges in FDM (Fused Deposition Modeling) printing is print failure.

## Architecture Documents

The project architecture has been expanded into separate design files:

* [System Architecture](docs/architecture.md)
* [API Design](docs/api-design.md)
* [Data Model](docs/data-model.md)
* [Development Roadmap](docs/roadmap.md)
* [Security Notes](docs/security.md)

Common failure types include:

* First layer failure
* Layer shift
* Support collapse
* Warping
* Spaghetti failure
* Under extrusion

These failures cause:

* Material waste
* Long print delays
* Hardware wear
* Increased production cost
* User frustration

Most current systems only detect failures after they happen. Existing tools such as Obico mainly focus on webcam-based failure detection.

This project proposes a predictive AI system capable of estimating failure risk before or during printing.

The system combines:

* STL geometry analysis
* G-code analysis
* Slicer parameter analysis
* Webcam monitoring

The goal is to build a multi-modal AI platform for:

* Failure prediction
* Failure classification
* Risk analysis
* Optimization recommendation

---

## 1.2 Project Goal

The main goal of PrintGuard AI is to predict the possibility of 3D printing failure before catastrophic failure occurs.

The system aims to:

1. Predict print success probability
2. Predict failure type risk
3. Analyze possible failure reasons
4. Recommend optimization strategies
5. Monitor print status using webcam AI
6. Build a research-oriented multi-modal AI pipeline

---

## 1.3 Target Users

### Primary Users

* Hobby makers
* Beginner 3D printing users
* Students
* School laboratories
* STEM education projects

### Secondary Users

* Advanced makers
* Small print farms
* AI/robotics researchers

---

## 1.4 Core Innovation

Unlike traditional failure detection systems that detect failures after they occur, PrintGuard AI focuses on predictive analysis.

Core innovation points:

| Innovation                 | Description                                                   |
| -------------------------- | ------------------------------------------------------------- |
| Predictive AI              | Predict failure before catastrophic failure occurs            |
| Multi-modal analysis       | Combines geometry, G-code, slicer settings, and webcam images |
| Risk scoring system        | Predicts separate risks for different failure types           |
| Explainable AI             | Provides failure reasons and optimization suggestions         |
| Research-oriented pipeline | Supports future AI model experiments                          |

---

# 2. Problem Definition

## 2.1 Existing Problems in 3D Printing

Current FDM printing systems have several major issues:

### 1. Lack of Predictive Analysis

Most systems only detect failures after the print has already failed.

Example:

* Spaghetti already formed
* Support already collapsed
* First layer already detached

This causes wasted time and materials.

---

### 2. High Complexity for Beginners

New users often do not understand:

* Temperature settings
* Support settings
* Speed settings
* Layer height configuration

This leads to frequent failed prints.

---

### 3. No Unified Failure Analysis Platform

Current tools are separated:

| Tool        | Purpose            |
| ----------- | ------------------ |
| Cura        | Slicing            |
| SuperSlicer | Advanced slicing   |
| Obico       | Webcam detection   |
| OctoPrint   | Printer management |

There is no integrated AI prediction platform.

---

## 2.2 Research Problem

This project attempts to answer:

“How can AI predict 3D printing failures using multi-modal data before catastrophic print failure occurs?”

---

# 3. System Scope

## 3.1 MVP Scope

The MVP focuses on:

### Included Features

* STL upload
* Geometry feature extraction
* Slicer parameter analysis
* G-code feature extraction
* Webcam monitoring
* Failure risk prediction
* Failure reason analysis
* Optimization suggestions

---

### Excluded Features

* Automatic printer control
* Large-scale print farm management
* Full reinforcement learning optimization
* Multi-printer scheduling
* Commercial cloud infrastructure

---

## 3.2 Primary Failure Types

The system focuses on three main failure types:

| Failure Type        | Reason for Selection                    |
| ------------------- | --------------------------------------- |
| First layer failure | Most common and visually detectable     |
| Layer shift         | Strong relation to motion/G-code        |
| Support collapse    | Strong relation to geometry and slicing |

---

# 4. System Architecture

## 4.1 High-Level Architecture

```text
User Upload STL
        │
        ▼
 Geometry Analyzer
        │
        ▼
 Slicer Engine
(Cura/SuperSlicer)
        │
        ▼
 G-code Feature Extractor
        │
        ▼
 AI Prediction Engine
        │
 ┌──────┼──────┐
 ▼      ▼      ▼
Risk  Failure  Quality
Score  Type    Score
        │
        ▼
 Webcam Monitoring
        │
        ▼
 Real-time Prediction Update
```

---

## 4.2 System Components

### Frontend

Responsibilities:

* STL upload
* Print analysis dashboard
* Risk visualization
* Webcam streaming
* Prediction display

Suggested stack:

* React
* Next.js
* TailwindCSS
* Three.js

---

### Backend

Responsibilities:

* API service
* AI inference pipeline
* Data processing
* Job scheduling

Suggested stack:

* Python
* FastAPI
* Celery
* Redis

---

### AI Service

Responsibilities:

* Feature extraction
* Model inference
* Failure classification
* Risk scoring

Suggested stack:

* PyTorch
* XGBoost
* LightGBM
* OpenCV

---

### Database

Responsibilities:

* Store print jobs
* Store prediction results
* Store labels
* Store webcam metadata

Suggested stack:

* PostgreSQL
* MinIO/Object Storage

---

# 5. Data Pipeline Design

## 5.1 Input Data Types

The system uses multiple data sources.

| Data Type          | Source                   |
| ------------------ | ------------------------ |
| STL model          | User upload              |
| G-code             | Cura/SuperSlicer         |
| Slicer parameters  | Cura/SuperSlicer profile |
| Webcam images      | Webcam stream            |
| Optional telemetry | Printer sensors          |

---

## 5.2 Geometry Feature Extraction

The STL analyzer extracts:

| Feature            | Purpose                        |
| ------------------ | ------------------------------ |
| Model height       | Stability analysis             |
| Bounding box       | Printer limit analysis         |
| Overhang ratio     | Support collapse prediction    |
| Surface complexity | Difficulty estimation          |
| Thin wall count    | Structural weakness            |
| Support area       | Support requirement estimation |

Suggested libraries:

* trimesh
* Open3D
* numpy-stl

---

## 5.3 G-code Feature Extraction

The G-code parser extracts:

| Feature              | Purpose                    |
| -------------------- | -------------------------- |
| Print speed changes  | Layer shift prediction     |
| Retraction frequency | Stringing analysis         |
| Travel distance      | Time estimation            |
| Layer transitions    | Motion complexity          |
| Acceleration changes | Mechanical stress analysis |

---

## 5.4 Webcam Pipeline

The webcam pipeline performs:

* Frame capture
* Frame preprocessing
* Failure prediction
* Risk score update

Target webcam tasks:

| Task                       | Method            |
| -------------------------- | ----------------- |
| First layer detection      | CNN               |
| Support instability        | Vision analysis   |
| Early spaghetti prediction | Temporal analysis |

---

# 6. AI Model Design

## 6.1 AI Architecture Strategy

The project uses a hybrid AI architecture.

### Phase 1

Traditional ML:

* XGBoost
* LightGBM

Inputs:

* Geometry features
* Slicer parameters
* G-code features

Outputs:

* Failure risk score
* Failure classification

---

### Phase 2

Deep learning expansion:

* CNN webcam analysis
* Point cloud learning
* Multi-modal fusion experiments

---

## 6.2 Risk Scoring System

The system predicts independent risks.

Example:

```json
{
  "first_layer_risk": 0.72,
  "support_collapse_risk": 0.43,
  "layer_shift_risk": 0.15
}
```

---

## 6.3 Explainable AI

The system also provides explanations.

Example:

```json
{
  "reason": [
    "large unsupported overhang",
    "bed temperature too low"
  ]
}
```

---

# 7. Dataset Plan

## 7.1 Dataset Strategy

The project uses a semi-self-built dataset.

Dataset sources:

| Source                | Description               |
| --------------------- | ------------------------- |
| Self-generated prints | Controlled experiments    |
| Public datasets       | Existing failure images   |
| Obico examples        | Webcam failure references |

---

## 7.2 Controlled Failure Generation

The team intentionally creates failures.

Example methods:

| Failure Type        | Experimental Method         |
| ------------------- | --------------------------- |
| First layer failure | Reduce bed temperature      |
| Layer shift         | Increase speed/acceleration |
| Support collapse    | Remove support density      |

---

## 7.3 Dataset Labels

Each print receives labels.

Example:

```json
{
  "success": false,
  "failure_type": "support_collapse",
  "temperature": 205,
  "speed": 120,
  "support_density": 5
}
```

---

# 8. Database Design

## 8.1 Print Job Table

Example schema:

```sql
CREATE TABLE print_jobs (
    id SERIAL PRIMARY KEY,
    model_name TEXT,
    printer_type TEXT,
    material_type TEXT,
    nozzle_temp INTEGER,
    bed_temp INTEGER,
    print_speed INTEGER,
    layer_height FLOAT,
    success BOOLEAN,
    failure_type TEXT,
    created_at TIMESTAMP
);
```

---

## 8.2 Webcam Metadata Table

```sql
CREATE TABLE webcam_frames (
    id SERIAL PRIMARY KEY,
    print_job_id INTEGER,
    frame_path TEXT,
    timestamp TIMESTAMP,
    risk_score FLOAT
);
```

---

# 9. API Design

## 9.1 Upload STL

Endpoint:

```http
POST /api/upload-stl
```

Purpose:

* Upload STL model
* Start slicing analysis

---

## 9.2 Predict Failure Risk

Endpoint:

```http
POST /api/predict
```

Response example:

```json
{
  "first_layer_risk": 0.72,
  "support_collapse_risk": 0.43,
  "layer_shift_risk": 0.15
}
```

---

## 9.3 Webcam Prediction Update

Endpoint:

```http
POST /api/webcam-frame
```

Purpose:

* Upload webcam frame
* Update real-time risk

---

# 10. Frontend Design

## 10.1 Main Dashboard

Main dashboard includes:

* STL preview
* Risk score display
* Failure explanation panel
* Webcam stream
* Optimization recommendations

---

## 10.2 UI Design Goals

The UI should:

* Be beginner friendly
* Provide visual explanations
* Display risk clearly
* Support real-time updates

---

# 11. Development Plan

## 11.1 Team Structure

Team size:

* 2 members
* 6 months

---

## 11.2 Development Phases

### Phase 1 (Month 1-2)

Core infrastructure:

* Backend setup
* STL parser
* G-code parser
* Database setup

---

### Phase 2 (Month 2-4)

AI baseline:

* Feature extraction
* XGBoost training
* Risk prediction

---

### Phase 3 (Month 4-5)

Webcam integration:

* Webcam stream
* Vision model
* Real-time prediction

---

### Phase 4 (Month 5-6)

Final integration:

* Frontend polish
* Evaluation
* Competition presentation
* Documentation

---

# 12. Evaluation Metrics

## 12.1 AI Metrics

| Metric    | Purpose                    |
| --------- | -------------------------- |
| Accuracy  | Classification performance |
| Precision | Failure detection quality  |
| Recall    | Failure capture ability    |
| F1-score  | Overall model balance      |
| ROC-AUC   | Risk prediction quality    |

---

## 12.2 System Metrics

| Metric             | Purpose               |
| ------------------ | --------------------- |
| Prediction latency | Real-time capability  |
| Webcam FPS         | Monitoring smoothness |
| Upload time        | User experience       |

---

# 13. Risks and Limitations

## Technical Risks

* Small dataset size
* Limited hardware availability
* Webcam lighting inconsistency
* Printer hardware variation

---

## Research Risks

* Generalization difficulty
* Failure label ambiguity
* Multi-modal synchronization complexity

---

# 14. Future Work

Possible future expansions:

* Full multi-modal transformer
* Reinforcement learning optimization
* Automatic slicing optimization
* Print farm management
* Industrial telemetry integration
* Point cloud neural networks

---

# 15. Conclusion

PrintGuard AI proposes a research-oriented multi-modal AI platform for predictive 3D printing failure analysis.

By combining:

* Geometry analysis
* G-code analysis
* Slicer parameters
* Webcam monitoring

The system attempts to move from reactive failure detection to proactive failure prediction.

The project demonstrates:

* Practical AI engineering
* Multi-modal data integration
* Explainable risk prediction
* Real-world industrial AI concepts

The final system aims to provide both educational value and research value for AI-assisted additive manufacturing.
