# PrintGuard AI

PrintGuard AI is a research-oriented FDM 3D printing risk assessment system.
It analyzes an uploaded STL together with print parameters, estimates likely
failure risks, explains the main reasons, and suggests practical changes before
printing.

## Current Workflow

```text
Upload STL and print parameters
        |
        v
Extract geometry and process features
        |
        v
Run rule-based and trained-model inference
        |
        v
Return risk levels, reasons, and recommendations
```

The current application includes a Next.js frontend, a FastAPI backend, shared
failure definitions, feature extraction, model training and inference code,
batch prediction fixtures, and Docker deployment files.

## Repository Map

```text
docs/                 Canonical architecture, product, development, and research docs
printguard-ai/
  apps/web/           Next.js frontend
  services/api/       FastAPI backend
  services/ml/        Feature extraction, training, and inference
  services/worker/    Background task definitions
  packages/shared/    Shared Python definitions
  data/               Research datasets, fixtures, and model artifacts
  deploy/             Docker and deployment configuration
  scripts/            Training and batch verification utilities
```

Application paths remain under `printguard-ai/` because local scripts, Docker
build contexts, and deployment automation depend on that boundary.

## Documentation

- [Documentation index](docs/README.md)
- [System architecture](docs/architecture/system.md)
- [API design](docs/product/api-design.md)
- [Data model](docs/product/data-model.md)
- [Development roadmap](docs/product/roadmap.md)
- [Literature review](docs/research/literature-review.md)
- [Security notes](docs/development/security.md)

For local setup, builds, and development commands, see the
[application developer guide](printguard-ai/README.md).

## Security

Do not commit tokens, deployment credentials, local environment files, uploaded
models, or runtime reports. An older credential-bearing source file has been
removed from the current tree, but its token must still be revoked or rotated
because Git history retains previous versions.
