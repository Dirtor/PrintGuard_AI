# PrintGuard AI — Key File Paths

Synced from `root@47.84.225.91:/opt/printguard-ai` on 2026-08-01.

## Core paths (for multi-model mechanical prediction work)

```text
predict_handler: services/api/app/api/routes_predict.py
prediction_service: services/api/app/services/prediction_service.py
schemas: services/api/app/schemas/predict.py
print_params_schema: services/api/app/schemas/print_params.py
web_page: apps/web/app/page.tsx
requirements: requirements.txt
```

## Related ML / worker paths

```text
ml_predictor: services/ml/inference/predictor.py
failure_inference: services/ml/inference/failure_inference.py
run_prediction_task: services/worker/tasks/run_prediction.py
feature_encoding: services/ml/features/common.py
model_paths_config: services/ml/paths.py
```

## Repo layout (top level)

```text
apps/web/          Next.js frontend
services/api/      FastAPI backend
services/ml/       ML features, inference, training
services/worker/   Celery worker tasks
packages/shared/   Shared Python types
deploy/            Dockerfiles, nginx, deploy scripts
scripts/           Dev/test utilities
data/              Datasets and trained model artifacts
storage/           Runtime uploads, gcode, reports (uploads excluded from sync)
```
