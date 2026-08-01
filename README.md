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

## Production deploy notes

Mechanical prediction (`ModelRouter`) requires trained joblib artifacts under `storage/models/` (PLA/ABS/PETG × metrics × algorithms). Before building the API image or syncing to the host:

1. Ensure artifacts exist locally: `find storage/models -name '*.joblib' | wc -l` (expect ~90).
2. If missing, train: `PYTHONPATH=. python3 scripts/train_mechanical_models.py` (needs `scikit-learn` from `requirements.txt`).
3. Rsync the repo to the prod host **including** `storage/models/*.joblib`; exclude `node_modules` and `storage/uploads`.
4. On the host (`/opt/printguard-ai`), rebuild with `docker compose --env-file deploy/.env.production -f docker-compose.prod.yml build api web` then `up -d`. Recreate nginx if upstream resolution needs refresh; keep the existing `deploy/nginx.conf` (Docker DNS `resolver`).

`deploy/Dockerfile.api` copies `storage/models/` into the image; compose also bind-mounts `./storage`, so host-synced models are what the live container sees.

**Host notes (Aliyun 896Mi):** prune unused container images before rebuilds if disk is near full (`podman image prune -af`). Next.js `npm run build` needs ~2G swap on this host. Keep `deploy/nginx.conf` with Docker DNS `resolver` — do not replace with static upstreams.
