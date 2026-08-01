# PrintGuard AI

This repository contains a research-oriented predictive 3D printing platform.

## Structure

- `apps/web/` — frontend application built with Next.js, Tailwind CSS, and Three.js.
- `services/api/` — FastAPI backend for uploads, prediction, and webcam handling.
- `services/worker/` — background job processing for model analysis and prediction tasks.
- `services/ml/` — feature extraction, model training, and inference code.
- `packages/shared/` — shared types, constants, and enums.
- `data/` — raw and processed datasets.
- `storage/` — file storage for uploads, G-code, webcam frames, and reports.
- `docs/` — project documentation.

## Quick start

1. Install dependencies.
2. Start the backend API and worker.
3. Launch the frontend.

> This is a scaffolded directory structure. Fill in actual implementation details in each service module.
