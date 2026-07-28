# Repository Structure Cleanup Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remove tracked local output and exposed credentials, organize project documentation, and create clear project and developer entry points without changing application behavior.

**Architecture:** Keep `printguard-ai/` as the stable application root because Docker, deployment, and Python paths already depend on it. Treat root `docs/` as the canonical documentation tree, archive stale scaffold notes, and retain current ML datasets and model artifacts as reproducible project inputs.

**Tech Stack:** Git, Markdown, npm/Next.js, Python/FastAPI, GitHub Actions commitlint

---

### Task 1: Remove tracked local output and exposed source

**Files:**
- Modify: `.gitignore`
- Delete: `printguard-ai/.venv/`
- Delete: `printguard-ai/apps/web/.next/`
- Delete: `PrintGuard AI`

- [ ] **Step 1: Record the tracked generated-file baseline**

Run:

```bash
git ls-files | awk '
  /(^|\/)\.venv\// { venv++ }
  /(^|\/)\.next\// { next_count++ }
  END { printf "venv=%d next=%d\n", venv, next_count }
'
```

Expected:

```text
venv=1618 next=72
```

- [ ] **Step 2: Replace narrow ignore entries with repository-wide rules**

Set `.gitignore` to:

```gitignore
# Dependencies and generated environments
**/node_modules/
**/.venv/
**/__pycache__/
*.py[cod]

# Framework and build output
**/.next/
**/build/
**/dist/
*.log

# Local secrets
.env
.env.*
!.env.example

# Project runtime state
printguard-ai/deploy/.env.production
printguard-ai/deploy/_remote_deploy.py
printguard-ai/storage/
printguard-ai/data/test/reports/

# Local SDKs and toolchains
.node/
oracleJdk-26.jdk/
```

- [ ] **Step 3: Remove reproducible output and the credential-bearing Java snippet**

Run:

```bash
git rm -r printguard-ai/.venv
git rm -r printguard-ai/apps/web/.next
git rm "PrintGuard AI"
```

Expected: Git stages 1,691 generated paths and the obsolete Java snippet for deletion.

- [ ] **Step 4: Verify the tracked tree is clean of generated directories**

Run:

```bash
git ls-files | rg '(^|/)(\.venv|node_modules|\.next|__pycache__)(/|$)'
```

Expected: no output and exit status 1.

Run:

```bash
test ! -e "PrintGuard AI"
git diff --check
```

Expected: both commands exit successfully with no output.

- [ ] **Step 5: Commit the hygiene cleanup**

Run:

```bash
git add .gitignore
git commit -m "chore: remove tracked development artifacts"
```

Expected: one commit that removes local output and the obsolete credential-bearing file.

### Task 2: Organize canonical, research, and archived documentation

**Files:**
- Create: `docs/README.md`
- Move: `docs/architecture.md` -> `docs/architecture/system.md`
- Move: `docs/api-design.md` -> `docs/product/api-design.md`
- Move: `docs/data-model.md` -> `docs/product/data-model.md`
- Move: `docs/roadmap.md` -> `docs/product/roadmap.md`
- Move: `docs/coding-guidelines.md` -> `docs/development/coding-guidelines.md`
- Move: `docs/commit-guidelines.md` -> `docs/development/commit-guidelines.md`
- Move: `docs/security.md` -> `docs/development/security.md`
- Move: `docs/literature-review.md` -> `docs/research/literature-review.md`
- Move: root PDF files -> `docs/research/papers/`
- Move: root literature notes -> `docs/research/notes/`
- Move: `printguard-ai/docs/*.md` -> `docs/archive/implementation-notes/`

- [ ] **Step 1: Create the target documentation directories**

Run:

```bash
mkdir -p \
  docs/architecture \
  docs/development \
  docs/product \
  docs/research/notes \
  docs/research/papers \
  docs/archive/implementation-notes
```

Expected: all directories exist.

- [ ] **Step 2: Move canonical documentation**

Run:

```bash
git mv docs/architecture.md docs/architecture/system.md
git mv docs/api-design.md docs/product/api-design.md
git mv docs/data-model.md docs/product/data-model.md
git mv docs/roadmap.md docs/product/roadmap.md
git mv docs/coding-guidelines.md docs/development/coding-guidelines.md
git mv docs/commit-guidelines.md docs/development/commit-guidelines.md
git mv docs/security.md docs/development/security.md
git mv docs/literature-review.md docs/research/literature-review.md
```

Expected: Git records eight document moves.

- [ ] **Step 3: Move research source material**

Run:

```bash
git mv 1-s2.0-S2214860420311210-main.pdf docs/research/papers/
git mv Attension.pdf docs/research/papers/
git mv open3D.pdf docs/research/papers/
git mv s40964-021-00192-4.pdf docs/research/papers/
git mv Open3D-文献阅读总结.md docs/research/notes/
git mv 文献总结.md docs/research/notes/
```

Expected: the repository root contains no PDF or literature-note files.

- [ ] **Step 4: Archive scaffold-era implementation notes**

Run:

```bash
git mv printguard-ai/docs/api.md docs/archive/implementation-notes/api.md
git mv printguard-ai/docs/architecture.md docs/archive/implementation-notes/architecture.md
git mv printguard-ai/docs/dataset-plan.md docs/archive/implementation-notes/dataset-plan.md
git mv printguard-ai/docs/development-plan.md docs/archive/implementation-notes/development-plan.md
rmdir printguard-ai/docs
```

Expected: `printguard-ai/docs/` no longer exists.

- [ ] **Step 5: Add the canonical documentation index**

Create `docs/README.md` with:

```markdown
# PrintGuard AI Documentation

This directory is the canonical documentation entry point for PrintGuard AI.
Documents under `archive/` are retained for history and are not current
implementation guidance.

## Architecture

- [System architecture](architecture/system.md)

## Product

- [API design](product/api-design.md)
- [Data model](product/data-model.md)
- [Roadmap](product/roadmap.md)

## Development

- [Coding guidelines](development/coding-guidelines.md)
- [Commit guidelines](development/commit-guidelines.md)
- [Security notes](development/security.md)

## Research

- [Literature review](research/literature-review.md)
- [Research notes](research/notes/)
- [Source papers](research/papers/)

## Design Records

- [Approved design specifications](superpowers/specs/)
- [Implementation plans](superpowers/plans/)

## Archive

- [Scaffold-era implementation notes](archive/implementation-notes/)
```

- [ ] **Step 6: Repair links affected by the moves**

Update links in `README.md`, moved Markdown files, and design records where an
active link points to an old location. Historical prose that merely names a
past path may remain unchanged when it is not a clickable link.

Run:

```bash
rg -n '\]\((docs/)?(architecture|api-design|data-model|roadmap|coding-guidelines|commit-guidelines|security|literature-review)\.md\)' --glob '*.md'
```

Expected: no output.

- [ ] **Step 7: Verify and commit the documentation structure**

Run:

```bash
find docs -maxdepth 3 -type f -print | sort
git diff --check
```

Expected: active documents appear under their category, research files appear
under `docs/research/`, archived notes appear under
`docs/archive/implementation-notes/`, and the whitespace check passes.

Run:

```bash
git add docs README.md
git commit -m "docs: organize project documentation"
```

Expected: one documentation-only commit.

### Task 3: Clarify project entry points and security status

**Files:**
- Modify: `README.md`
- Modify: `printguard-ai/README.md`
- Modify: `docs/development/security.md`

- [ ] **Step 1: Rewrite the root project README**

Replace `README.md` with:

```markdown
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
```

- [ ] **Step 2: Rewrite the application developer README**

Replace `printguard-ai/README.md` with:

````markdown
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

The launcher starts the FastAPI service on port 8000 and the Next.js frontend on
port 3000:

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
````

- [ ] **Step 3: Update the security document**

Replace the `## 2. Existing Credential Risk` section in
`docs/development/security.md` with:

```markdown
## 2. Exposed Credential Follow-Up

The obsolete Java snippet containing a hardcoded Google OAuth bearer token has
been removed from the current tree. The token must still be considered exposed
because earlier Git commits retain the file.

Required follow-up:

1. The token owner must revoke or rotate the exposed token in Google.
2. New credentials must come from environment variables, application default
   credentials, or a managed secret store.
3. History rewriting, if required, must be handled as a separate coordinated
   operation because every collaborator would need to rebase or clone again.
4. Secret scanning should remain enabled for future pushes.
```

Do not include any credential value.

- [ ] **Step 4: Verify README claims and links**

Run:

```bash
rg -n 'scaffold|actual implementation|printguard-ai/docs/' README.md printguard-ai/README.md
```

Expected: no output.

Run:

```bash
git diff --check
```

Expected: no output.

- [ ] **Step 5: Commit the entry-point documentation**

Run:

```bash
git add README.md printguard-ai/README.md docs/development/security.md
git commit -m "docs: clarify setup and credential handling"
```

Expected: one documentation-only commit.

### Task 4: Run structural and application verification

**Files:**
- Verify only; no planned source changes

- [ ] **Step 1: Verify repository hygiene**

Run:

```bash
git ls-files | rg '(^|/)(\.venv|node_modules|\.next|__pycache__)(/|$)'
test ! -e "PrintGuard AI"
find . -maxdepth 1 -type f \( -name '*.pdf' -o -name '*文献*.md' \) -print
```

Expected: all three checks produce no output.

- [ ] **Step 2: Verify Markdown links**

Run:

```bash
ruby -e '
missing = []
`git ls-files -z "*.md"`.split("\0").each do |file|
  body = File.read(file).gsub(/```.*?```/m, "")
  body.scan(/\[[^\]]*\]\(([^)]+)\)/).flatten.each do |raw|
    target = raw.split(/\s+/, 2).first.to_s.delete_prefix("<").delete_suffix(">")
    next if target.empty? || target.start_with?("#", "http:", "https:", "mailto:")
    path = target.split("#", 2).first
    resolved = File.expand_path(path, File.dirname(file))
    missing << "#{file} -> #{target}" unless File.exist?(resolved)
  end
end
abort missing.join("\n") unless missing.empty?
puts "All local Markdown links resolve."
'
```

Expected:

```text
All local Markdown links resolve.
```

- [ ] **Step 3: Install and build the web application**

Run:

```bash
cd printguard-ai/apps/web
npm ci --fetch-timeout=30000
npm run build
```

Expected: dependency installation and the Next.js production build exit
successfully. If package-registry access times out, record it as an environment
failure and still run the structural checks.

- [ ] **Step 4: Run Python smoke checks**

Run:

```bash
cd printguard-ai
python3 -m compileall -q services packages scripts
python3 scripts/batch_predict_test.py --help
```

Expected: Python compilation succeeds and the benchmark script prints its usage
without an import or syntax error.

- [ ] **Step 5: Verify commit history and working tree**

Run:

```bash
git diff origin/main --check
git status --short --branch
git log --oneline origin/main..HEAD
```

Expected: no whitespace errors, no unstaged changes, and the branch contains the
design, plan, hygiene, documentation-structure, and README commits.

- [ ] **Step 6: Push the branch**

Run:

```bash
git push -u origin codex/repo-structure-cleanup
```

Expected: GitHub accepts the branch and starts its configured checks.
