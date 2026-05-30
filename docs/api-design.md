# API Design

## 1. API Principles

The API should expose print job lifecycle operations, file uploads, analysis triggers, file-based prediction results, and labeling. Heavy analysis should run asynchronously in the worker.

All endpoints should return stable job IDs and machine-readable status values so the frontend can poll or subscribe to updates.

## 2. Core Status Values

```text
created
uploaded
queued
analyzing_geometry
analyzing_gcode
predicting
monitoring
completed
failed
```

`monitoring` is reserved for the future webcam risk-update module. It is not required for the MVP.

## 3. Endpoints

### Create Job

```http
POST /api/jobs
```

Request:

```json
{
  "name": "benchy-test",
  "printer_profile_id": "ender3-v2",
  "material": "PLA",
  "nozzle_temp": 205,
  "bed_temp": 60,
  "print_speed": 80,
  "layer_height": 0.2,
  "support_density": 15
}
```

Response:

```json
{
  "job_id": "job_123",
  "status": "created"
}
```

### Upload STL

```http
POST /api/jobs/{job_id}/files/stl
```

Purpose:

- Store the uploaded STL
- Create an uploaded file record
- Mark the job as ready for analysis

### Upload G-code

```http
POST /api/jobs/{job_id}/files/gcode
```

Purpose:

- Store user-provided G-code
- Skip slicer generation when uploaded G-code is available

### Start Analysis

```http
POST /api/jobs/{job_id}/analyze
```

Response:

```json
{
  "job_id": "job_123",
  "status": "queued",
  "task_id": "task_456"
}
```

### Get Job

```http
GET /api/jobs/{job_id}
```

Response:

```json
{
  "job_id": "job_123",
  "name": "benchy-test",
  "status": "completed",
  "created_at": "2026-05-30T12:00:00Z",
  "updated_at": "2026-05-30T12:04:00Z"
}
```

### Get Extracted Features

```http
GET /api/jobs/{job_id}/features
```

Response:

```json
{
  "geometry": {
    "model_height": 48.2,
    "bbox_x": 60.1,
    "bbox_y": 31.0,
    "bbox_z": 48.2,
    "overhang_ratio": 0.26,
    "thin_wall_count": 4,
    "surface_complexity": 0.71
  },
  "gcode": {
    "layer_count": 241,
    "travel_distance": 12843.5,
    "retraction_count": 632,
    "speed_change_count": 88,
    "avg_feedrate": 62.3,
    "max_feedrate": 120.0
  }
}
```

### Get Prediction

```http
GET /api/jobs/{job_id}/prediction
```

Response:

```json
{
  "job_id": "job_123",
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
  "model_version": "baseline-xgb-v1"
}
```

### Future: Upload Webcam Frame

```http
POST /api/jobs/{job_id}/webcam/frame
```

Purpose:

- Store one frame or sampled image
- Run frame-level analysis
- Update the monitoring risk score after a file-based prediction already exists

Response:

```json
{
  "job_id": "job_123",
  "frame_id": "frame_789",
  "vision_risk_score": 0.37,
  "detected_state": "first_layer_uncertain"
}
```

### Submit Label

```http
POST /api/jobs/{job_id}/label
```

Request:

```json
{
  "success": false,
  "failure_type": "support_collapse",
  "failure_time_ms": 1840000,
  "notes": "Support detached after the middle section."
}
```

Purpose:

- Convert real print outcomes into training data
- Improve future model quality

## 4. Error Response

Use a consistent error shape:

```json
{
  "error": {
    "code": "stl_file_missing",
    "message": "Upload an STL file before starting analysis."
  }
}
```

## 5. API Boundary

The API should not expose model internals. It should expose stable feature and prediction results while allowing the ML implementation to change behind the scenes.

For the MVP, `/prediction` is the primary product endpoint. Webcam endpoints should remain optional and can be implemented after the upload -> feature extraction -> prediction -> label loop is working.
