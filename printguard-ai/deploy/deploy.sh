#!/usr/bin/env bash
set -euo pipefail

SERVER_IP="${SERVER_IP:-47.84.225.91}"
SSH_USER="${SSH_USER:-root}"
SSH_TARGET="${SSH_USER}@${SERVER_IP}"
REMOTE_DIR="${REMOTE_DIR:-/opt/printguard-ai}"
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "==> Deploying PrintGuard AI to ${SSH_TARGET}:${REMOTE_DIR}"

echo "==> Checking SSH connection..."
ssh -o BatchMode=yes -o ConnectTimeout=10 "${SSH_TARGET}" "echo SSH OK"

echo "==> Ensuring server prerequisites..."
ssh "${SSH_TARGET}" bash -s <<'REMOTE_BOOTSTRAP'
set -euo pipefail
if ! command -v rsync >/dev/null 2>&1; then
  echo "Installing rsync..."
  if command -v dnf >/dev/null 2>&1; then
    dnf install -y rsync
  elif command -v yum >/dev/null 2>&1; then
    yum install -y rsync
  elif command -v apt-get >/dev/null 2>&1; then
    apt-get update && apt-get install -y rsync
  else
    echo "Cannot install rsync: no supported package manager found."
    exit 1
  fi
fi
if ! command -v docker >/dev/null 2>&1; then
  echo "Installing Docker..."
  curl -fsSL https://get.docker.com | sh
  systemctl enable docker
  systemctl start docker
fi
if ! docker compose version >/dev/null 2>&1; then
  echo "Docker Compose plugin not found. Install Docker CE with compose plugin."
  exit 1
fi
REMOTE_BOOTSTRAP

echo "==> Syncing project files..."
ssh "${SSH_TARGET}" "mkdir -p ${REMOTE_DIR}"
rsync -avz --delete \
  --exclude '.venv' \
  --exclude '.node' \
  --exclude 'node_modules' \
  --exclude 'apps/web/.next' \
  --exclude 'apps/web/node_modules' \
  --exclude '.git' \
  --exclude 'storage/' \
  --exclude '*.log' \
  --exclude '__pycache__' \
  "${ROOT_DIR}/" "${SSH_TARGET}:${REMOTE_DIR}/"

COMPOSE_UP_FLAGS="-d"
if [[ "${BUILD_ON_SERVER:-1}" == "1" ]]; then
  COMPOSE_UP_FLAGS="--build -d"
else
  COMPOSE_UP_FLAGS="--no-build -d"
fi

echo "==> Starting services (BUILD_ON_SERVER=${BUILD_ON_SERVER:-1})..."
ssh "${SSH_TARGET}" bash -s <<REMOTE_DEPLOY
set -euo pipefail
cd "${REMOTE_DIR}"
mkdir -p storage/uploads storage/frames storage/gcode storage/reports
docker compose -f docker-compose.prod.yml --env-file deploy/.env.production up ${COMPOSE_UP_FLAGS}
docker compose -f docker-compose.prod.yml ps
REMOTE_DEPLOY

echo ""
echo "Deployment complete!"
echo "  Frontend: http://${SERVER_IP}/"
echo "  API docs: http://${SERVER_IP}/docs"
echo ""
echo "Waiting for services to become ready..."
for attempt in $(seq 1 30); do
  if ssh "${SSH_TARGET}" \
    'curl -sf http://127.0.0.1/ >/dev/null && curl -sf http://127.0.0.1/docs >/dev/null'; then
    echo "  Health check: OK (attempt ${attempt})"
    exit 0
  fi
  echo "  Health check: waiting (${attempt}/30)..."
  sleep 5
done
echo "  Health check: services did not respond within 150s"
exit 1
