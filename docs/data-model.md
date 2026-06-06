# Data Model

## 1. Storage Strategy

Use PostgreSQL for structured metadata and local/MinIO object storage for large files.

Do not store STL files, G-code files, future webcam frames, or model artifacts directly in PostgreSQL. Store file paths, checksums, and metadata in PostgreSQL.

## 2. Tables

### print_jobs

```sql
CREATE TABLE print_jobs (
    id UUID PRIMARY KEY,
    name TEXT NOT NULL,
    status TEXT NOT NULL,
    printer_profile_id TEXT,
    material TEXT,
    nozzle_temp INTEGER,
    bed_temp INTEGER,
    print_speed FLOAT,
    layer_height FLOAT,
    support_density FLOAT,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
```

### uploaded_files

```sql
CREATE TABLE uploaded_files (
    id UUID PRIMARY KEY,
    job_id UUID NOT NULL REFERENCES print_jobs(id),
    file_type TEXT NOT NULL,
    storage_path TEXT NOT NULL,
    checksum TEXT,
    size_bytes BIGINT,
    created_at TIMESTAMP NOT NULL
);
```

Allowed file types:

- `stl`
- `gcode`
- `report`
- `webcam_frame` for the future monitoring module

### geometry_features

```sql
CREATE TABLE geometry_features (
    job_id UUID PRIMARY KEY REFERENCES print_jobs(id),
    model_height FLOAT,
    bbox_x FLOAT,
    bbox_y FLOAT,
    bbox_z FLOAT,
    overhang_ratio FLOAT,
    thin_wall_count INTEGER,
    surface_complexity FLOAT,
    support_area_estimate FLOAT,
    created_at TIMESTAMP NOT NULL
);
```

### gcode_features

```sql
CREATE TABLE gcode_features (
    job_id UUID PRIMARY KEY REFERENCES print_jobs(id),
    layer_count INTEGER,
    travel_distance FLOAT,
    retraction_count INTEGER,
    speed_change_count INTEGER,
    acceleration_change_count INTEGER,
    avg_feedrate FLOAT,
    max_feedrate FLOAT,
    extrusion_distance FLOAT,
    created_at TIMESTAMP NOT NULL
);
```

### predictions

```sql
CREATE TABLE predictions (
    id UUID PRIMARY KEY,
    job_id UUID NOT NULL REFERENCES print_jobs(id),
    success_probability FLOAT NOT NULL,
    first_layer_risk FLOAT NOT NULL,
    layer_shift_risk FLOAT NOT NULL,
    support_collapse_risk FLOAT NOT NULL,
    model_version TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL
);
```

### prediction_reasons

```sql
CREATE TABLE prediction_reasons (
    id UUID PRIMARY KEY,
    prediction_id UUID NOT NULL REFERENCES predictions(id),
    reason_code TEXT NOT NULL,
    message TEXT NOT NULL,
    related_feature TEXT,
    weight FLOAT
);
```

### recommendations

```sql
CREATE TABLE recommendations (
    id UUID PRIMARY KEY,
    prediction_id UUID NOT NULL REFERENCES predictions(id),
    action TEXT NOT NULL,
    reason TEXT NOT NULL
);
```

### future_webcam_frames

This table is intentionally deferred until the file-based prediction MVP is working.

```sql
CREATE TABLE webcam_frames (
    id UUID PRIMARY KEY,
    job_id UUID NOT NULL REFERENCES print_jobs(id),
    frame_path TEXT NOT NULL,
    timestamp_ms BIGINT,
    vision_risk_score FLOAT,
    detected_state TEXT,
    created_at TIMESTAMP NOT NULL
);
```

### labels

```sql
CREATE TABLE labels (
    id UUID PRIMARY KEY,
    job_id UUID NOT NULL REFERENCES print_jobs(id),
    success BOOLEAN NOT NULL,
    failure_type TEXT,
    failure_time_ms BIGINT,
    notes TEXT,
    created_at TIMESTAMP NOT NULL
);
```

## 3. Failure Type Enum

Use these initial failure labels:

```text
first_layer_failure
layer_shift
support_collapse
warping
spaghetti
under_extrusion
unknown
```

The MVP model should focus on:

- `first_layer_failure`
- `layer_shift`
- `support_collapse`

## 4. Feature Versioning

Feature extraction logic should be versioned. Add a `feature_version` column later if feature definitions change during research.

This matters because old labels and features must remain reproducible when training new models.

The first schema should prioritize uploaded files, extracted file features, predictions, reasons, recommendations, and labels. Webcam frame storage can be added later without changing the core prediction tables.
