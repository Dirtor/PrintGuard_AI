# Product Unification Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make remote `main`, the useful progress-branch features, and production run one truthful, reproducible Web preflight product.

**Architecture:** Keep the canonical application under `printguard-ai/`. Port the mechanical router as an experimental side report, preserve the existing file-risk pipeline as the overall score, expose parameter provenance, and generate model artifacts during deployment. Production publishes its Git commit for exact verification.

**Tech Stack:** Next.js 14, React, TypeScript, FastAPI, Pydantic 1.x, scikit-learn, pytest, Docker Compose, GitHub Actions.

---

### Task 1: Port progress data and mechanical router without flattening the repository

**Files:**
- Create: `printguard-ai/services/api/ml/constants.py`
- Create: `printguard-ai/services/api/ml/router.py`
- Create: `printguard-ai/services/api/ml/summary.py`
- Create: `printguard-ai/scripts/build_mechanical_dataset.py`
- Create: `printguard-ai/scripts/train_mechanical_models.py`
- Create: `printguard-ai/data/datasets/mechanical_properties.csv`
- Create: `printguard-ai/data/datasets/SOURCES.md`
- Create: `printguard-ai/data/raw/external/s41598_2024_79213_appendix_b.csv`
- Test: `printguard-ai/tests/api/test_model_router.py`
- Test: `printguard-ai/tests/api/test_routing_table.py`

- [ ] **Step 1: Write routing and summary tests in canonical paths**

```python
def test_non_positive_r2_is_insufficient_evidence():
    summary = build_summary("pla", details, meta)
    assert summary["evidence_quality"] == "insufficient"
    assert summary["confidence"] == 0.0
```

- [ ] **Step 2: Run tests and verify import/behavior failures**

Run: `cd printguard-ai && .venv/bin/pytest -q tests/api/test_model_router.py tests/api/test_routing_table.py`  
Expected: FAIL because the canonical mechanical modules do not exist.

- [ ] **Step 3: Port the progress modules and data under `printguard-ai/`**

Retain material/metric routing and Random Forest fallback. Do not copy the
progress branch's root flattening or deletions.

- [ ] **Step 4: Implement evidence-quality summary behavior**

```python
positive = [max(0.0, float(item["r2"])) for item in available if item.get("r2") is not None]
confidence = sum(positive) / len(positive) if positive else 0.0
evidence_quality = "insufficient" if confidence == 0 else "limited"
```

- [ ] **Step 5: Run tests and commit**

Run: `cd printguard-ai && .venv/bin/pytest -q tests/api/test_model_router.py tests/api/test_routing_table.py`  
Expected: PASS.  
Commit: `feat(ml): port experimental mechanical router`

### Task 2: Keep experimental mechanics separate from overall file risk

**Files:**
- Modify: `printguard-ai/services/api/app/services/prediction_service.py`
- Modify: `printguard-ai/services/api/app/api/routes_predict.py`
- Modify: `printguard-ai/services/api/app/schemas/predict.py`
- Modify: `printguard-ai/services/api/app/schemas/print_params.py`
- Test: `printguard-ai/tests/api/test_predict_endpoint.py`

- [ ] **Step 1: Write a failing merge-contract test**

```python
def test_mechanical_report_does_not_replace_file_risk():
    output = attach_mechanical(base_result, print_params, router=fake_router)
    assert output["risk_score"] == base_result["risk_score"]
    assert output["status"] == base_result["status"]
    assert output["mechanical"]["experimental"] is True
```

- [ ] **Step 2: Verify the test fails against progress behavior**

Run: `cd printguard-ai && .venv/bin/pytest -q tests/api/test_predict_endpoint.py`  
Expected: FAIL because progress behavior overwrites risk with 25/55/85.

- [ ] **Step 3: Implement an optional experimental report**

The response keeps baseline `risk_score`, `status`, failure reasons, and
recommendations. Mechanical output is attached under `mechanical` with
`experimental: true`; missing model artifacts do not fail the core prediction.

- [ ] **Step 4: Run the focused and full Python tests**

Run: `cd printguard-ai && .venv/bin/pytest -q tests/api/test_predict_endpoint.py services/ml/inference/test_failure_inference.py`  
Expected: PASS.

- [ ] **Step 5: Commit**

Commit: `fix(api): keep experimental mechanics separate from risk`

### Task 3: Add automatic G-code parameter provenance

**Files:**
- Modify: `printguard-ai/services/api/app/schemas/predict.py`
- Modify: `printguard-ai/services/api/app/api/routes_predict.py`
- Modify: `printguard-ai/services/worker/tasks/run_prediction.py`
- Modify: `printguard-ai/services/ml/features/slicer_params.py`
- Test: `printguard-ai/tests/api/test_parameter_sources.py`

- [ ] **Step 1: Write failing STL and G-code source tests**

```python
def test_stl_requires_print_params(stl_path):
    with pytest.raises(ValueError, match="STL prediction requires"):
        run_prediction(str(stl_path), print_params=None)

def test_gcode_uses_embedded_parameters_without_manual_form(gcode_path):
    result = run_prediction(str(gcode_path), print_params=None)
    assert result["parameter_source"] == "gcode+defaults"
    assert result["features"]["nozzle_temperature"] == 210
```

- [ ] **Step 2: Run tests and verify the G-code case fails**

Run: `cd printguard-ai && .venv/bin/pytest -q tests/api/test_parameter_sources.py`  
Expected: FAIL because `print_params` is currently mandatory.

- [ ] **Step 3: Make request parameters optional for G-code only**

Return `parameter_source` as `user`, `gcode+defaults`, or
`gcode+user_overrides`. Preserve STL validation.

- [ ] **Step 4: Run focused and batch tests**

Run: `cd printguard-ai && .venv/bin/pytest -q tests/api/test_parameter_sources.py && .venv/bin/python scripts/batch_predict_test.py --mode manifest`  
Expected: PASS and five manifest scenarios complete.

- [ ] **Step 5: Commit**

Commit: `feat(api): report and reuse parameter sources`

### Task 4: Make the Web report truthful and support PETG/G-code auto mode

**Files:**
- Create: `printguard-ai/apps/web/components/RiskReportPanel.tsx`
- Create: `printguard-ai/apps/web/components/RiskReportPanel.test.tsx`
- Modify: `printguard-ai/apps/web/app/page.tsx`
- Modify: `printguard-ai/apps/web/package.json`

- [ ] **Step 1: Add component tests for experimental evidence and input mode**

The tests assert that non-positive model evidence renders “Insufficient
validation evidence”, mechanical details render “Experimental”, STL requests
keep parameters required, and G-code defaults to embedded settings.

- [ ] **Step 2: Run tests and verify failure before implementation**

Run: `cd printguard-ai/apps/web && npm test -- --run`  
Expected: FAIL because the component and test runner are not present.

- [ ] **Step 3: Port/refine the report component and page**

Keep the overall file-risk report primary. Put mechanics behind a collapsed
experimental section. Add visible copy explaining that current risk is a
research estimate, not a calibrated failure probability.

- [ ] **Step 4: Run tests and production build**

Run: `cd printguard-ai/apps/web && npm test -- --run && npm run build`  
Expected: PASS; Next.js build exits 0.

- [ ] **Step 5: Commit**

Commit: `feat(web): clarify preflight inputs and evidence`

### Task 5: Close public enumeration and expose deployed version

**Files:**
- Modify: `printguard-ai/services/api/app/core/config.py`
- Modify: `printguard-ai/services/api/app/api/routes_jobs.py`
- Modify: `printguard-ai/services/api/app/main.py`
- Test: `printguard-ai/tests/api/test_public_api.py`

- [ ] **Step 1: Write failing security and version tests**

```python
def test_job_listing_disabled_by_default(client):
    assert client.get("/jobs/").status_code == 404

def test_health_exposes_commit(client, monkeypatch):
    monkeypatch.setenv("APP_COMMIT_SHA", "abc123")
    assert client.get("/").json()["commit"] == "abc123"
```

- [ ] **Step 2: Verify tests fail**

Run: `cd printguard-ai && .venv/bin/pytest -q tests/api/test_public_api.py`  
Expected: FAIL because listing is public and health omits the commit.

- [ ] **Step 3: Add `EXPOSE_JOB_LISTING` and `APP_COMMIT_SHA` settings**

Default job listing to false. Keep an explicit development override.

- [ ] **Step 4: Run tests and commit**

Run: `cd printguard-ai && .venv/bin/pytest -q tests/api/test_public_api.py`  
Expected: PASS.  
Commit: `fix(api): hide job listing and expose version`

### Task 6: Make clean deployment reproducible

**Files:**
- Modify: `.github/workflows/deploy.yml`
- Modify: `printguard-ai/deploy/Dockerfile.api`
- Modify: `printguard-ai/docker-compose.prod.yml`
- Modify: `printguard-ai/deploy/deploy.sh`
- Modify: `printguard-ai/README.md`
- Modify: `docs/product/roadmap.md`
- Test: `printguard-ai/tests/deploy/test_deploy_contract.py`

- [ ] **Step 1: Write a failing deployment-contract test**

Assert that CI trains the mechanical artifacts, the API image copies them,
compose does not mask `/app/storage/models`, `APP_COMMIT_SHA` reaches the API,
and the deploy script prunes safe unused images before loading new ones.

- [ ] **Step 2: Run the contract test and verify failure**

Run: `cd printguard-ai && .venv/bin/pytest -q tests/deploy/test_deploy_contract.py`  
Expected: FAIL on all missing deployment guarantees.

- [ ] **Step 3: Update CI, Docker, Compose, and docs**

CI builds the dataset and models before Docker build. Runtime mounts only
mutable storage subdirectories. The roadmap records Web preflight, slicer
integration, and real-time guard phases plus the current geometry gaps.

- [ ] **Step 4: Run full verification**

Run:

```bash
cd printguard-ai
.venv/bin/pytest -q
.venv/bin/python scripts/batch_predict_test.py --mode manifest
.venv/bin/python -m compileall -q services packages scripts
cd apps/web
npm test -- --run
npm run build
```

Expected: all tests pass, five manifest cases pass, compile exits 0, and Web
build exits 0.

- [ ] **Step 5: Commit**

Commit: `chore(deploy): make unified release reproducible`

### Task 7: Publish, merge, deploy, and verify exact equality

**Files:**
- No product files expected beyond fixes discovered by verification.

- [ ] **Step 1: Inspect scope**

Run: `git status -sb && git diff --check && git diff origin/main...HEAD --stat`  
Expected: only the planned unification changes.

- [ ] **Step 2: Push and open a draft PR**

Run: `git push -u origin codex/unify-product-main` and create a draft PR to
`main` with test/build evidence.

- [ ] **Step 3: Review PR checks, mark ready, and merge**

Do not merge until required checks pass. Use squash merge with wrapped commit
body lines to satisfy commitlint.

- [ ] **Step 4: Monitor deployment**

Wait for the production workflow. If server storage blocks image loading,
reclaim unused container images and temporary transfer data without deleting
uploads, then rerun the workflow.

- [ ] **Step 5: Verify live equality and behavior**

Compare the live health `commit` to `origin/main`; verify `/`, `/docs`, public
job listing behavior, one read-only OpenAPI contract, and the Web copy. Do not
create a user prediction during verification without separate authorization.

