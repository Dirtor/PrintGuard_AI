from pathlib import Path


APP_ROOT = Path(__file__).resolve().parents[2]
REPOSITORY_ROOT = APP_ROOT.parent


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_ci_builds_mechanical_models_before_api_image():
    workflow = read(REPOSITORY_ROOT / ".github/workflows/deploy.yml")

    dataset = workflow.index("python scripts/build_mechanical_dataset.py")
    models = workflow.index("python scripts/train_mechanical_models.py")
    api_image = workflow.index("docker build -f deploy/Dockerfile.api")

    assert dataset < models < api_image


def test_production_deploy_is_main_only_and_uses_locked_python():
    workflow = read(REPOSITORY_ROOT / ".github/workflows/deploy.yml")

    assert "if: github.ref == 'refs/heads/main'" in workflow
    assert "actions/setup-python@v5" in workflow
    assert 'python-version: "3.11.5"' in workflow
    assert "pip install -r requirements.lock.txt" in workflow


def test_api_and_worker_images_install_locked_dependencies():
    api = read(APP_ROOT / "deploy/Dockerfile.api")
    worker = read(APP_ROOT / "deploy/Dockerfile.worker")
    lock = read(APP_ROOT / "requirements.lock.txt")

    for dockerfile in (api, worker):
        assert "COPY requirements.lock.txt ." in dockerfile
        assert "pip install --no-cache-dir -r requirements.lock.txt" in dockerfile
    assert "xgboost==3.2.0" in lock
    assert not any(
        marker in line
        for line in lock.splitlines()
        if line and not line.startswith("#")
        for marker in (">=", "~=", "<")
    )


def test_api_image_contains_generated_mechanical_models():
    dockerfile = read(APP_ROOT / "deploy/Dockerfile.api")

    assert "COPY storage/models/ ./storage/models/" in dockerfile


def test_compose_preserves_baked_models_and_passes_commit():
    compose = read(APP_ROOT / "docker-compose.prod.yml")

    assert "./storage:/app/storage" not in compose
    assert "./storage/models:/app/storage/models" not in compose
    assert "APP_COMMIT_SHA=${APP_COMMIT_SHA:-unknown}" in compose


def test_deployment_preserves_runtime_storage_and_prunes_only_unused_images():
    script = read(APP_ROOT / "deploy/deploy.sh")
    workflow = read(REPOSITORY_ROOT / ".github/workflows/deploy.yml")

    assert "--exclude 'storage/'" in script
    assert "docker image prune -af" in workflow
    assert workflow.index("docker image prune -af") < workflow.index("docker load")


def test_workflow_publishes_and_verifies_exact_commit():
    workflow = read(REPOSITORY_ROOT / ".github/workflows/deploy.yml")

    assert "APP_COMMIT_SHA: ${{ github.sha }}" in workflow
    assert "APP_COMMIT_SHA=${APP_COMMIT_SHA}" in workflow
    assert "APP_COMMIT_SHA" in workflow[workflow.index("- name: Verify deployment") :]
    assert "grep -Fq" in workflow[workflow.index("- name: Verify deployment") :]
    assert "http://127.0.0.1/health" in workflow
