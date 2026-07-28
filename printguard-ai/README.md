# PrintGuard AI Developer Guide

The runnable application lives in this directory. Run application commands from
`printguard-ai/` unless a section says otherwise.

## Layout

```text
apps/web/             Next.js frontend
services/api/         FastAPI backend
services/ml/          Feature extraction, training, and inference
services/worker/      Background tasks
packages/shared/      Shared Python definitions
data/                 Research inputs, fixtures, and model artifacts
deploy/               Docker and deployment configuration
scripts/              Training and batch verification utilities
```

## Prerequisites

- Python 3.9 or newer
- Node.js 20 or newer
- npm

Docker and Docker Compose are optional for the containerized stack.

## Install

Create the Python environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Install frontend dependencies:

```bash
cd apps/web
npm ci
cd ../..
```

## Run Locally

The launcher starts the FastAPI service on port 8000. It also starts the Next.js
frontend on port 3000 when npm is available at `.node/bin/npm`:

```bash
./dev.sh
```

The backend health endpoint is `http://127.0.0.1:8000/`. Logs are written to
`backend.log` and `frontend.log`.

Services can also be run directly:

```bash
cd services/api
../../.venv/bin/uvicorn app.main:app --reload
```

```bash
cd apps/web
npm run dev
```

## Verify

Build the frontend:

```bash
cd apps/web
npm run build
```

Compile the Python source and inspect the batch benchmark options:

```bash
python3 -m compileall -q services packages scripts
python3 scripts/batch_predict_test.py --help
```

## Data and Models

`data/raw/`, `data/processed/`, and `data/test/` contain the current research
inputs, fixtures, and small trained artifacts used by the ML workflow. Keep
generated runtime reports under `data/test/reports/`; that directory is ignored.

## Local-Only Files

Do not commit `.venv/`, `node_modules/`, `.next/`, Python caches, logs, runtime
storage, generated reports, or secret environment files. The root `.gitignore`
covers these paths repository-wide.
