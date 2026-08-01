# Repository Structure Cleanup Design

## Goal

Make the repository easy to navigate without changing the running application's
module paths, deployment paths, or runtime behavior.

The cleanup must:

- remove generated development environments and build output from Git;
- remove the obsolete source file that contains an exposed credential;
- give research papers, notes, active documentation, and legacy documentation
  clear homes;
- make the root README the project entry point and `printguard-ai/README.md` the
  developer entry point;
- preserve datasets and trained model artifacts that are currently part of the
  reproducible ML workflow.

## Current State

The repository currently mixes four kinds of content at its root:

1. project governance and architecture documentation;
2. the runnable application under `printguard-ai/`;
3. research papers and literature notes;
4. generated local state.

The largest structural problems are measurable:

- `printguard-ai/.venv/` contains 1,618 tracked files and about 29 MB;
- `printguard-ai/apps/web/.next/` contains 72 tracked files and about 22 MB;
- four root-level PDF papers consume about 18 MB;
- `PrintGuard AI` is an obsolete Java snippet with a hardcoded Google OAuth
  bearer token;
- `printguard-ai/docs/` contains short scaffold-era placeholders that overlap
  with the fuller canonical documents under `docs/`;
- the root dependency manifest is only for commit tooling, while the web
  application has its own manifest deeper in the tree.

## Considered Approaches

### 1. Conservative hygiene cleanup

Keep `printguard-ai/` as the application root. Remove generated files, archive
research material and obsolete documents, update ignore rules, and clarify
documentation ownership.

This is the recommended approach because deployment scripts, Docker build
contexts, Python imports, and local development scripts already depend on this
boundary. It produces a large clarity improvement with a small behavioral risk.

### 2. Flatten the application into the repository root

Move `apps/`, `services/`, `packages/`, `data/`, and deployment files out of
`printguard-ai/`.

This creates a conventional monorepo root but requires coordinated changes to
Docker contexts, deployment scripts, Python import paths, CI workflows, and
developer commands. It is not justified as part of a hygiene cleanup.

### 3. Split research and application into separate repositories

Move papers, datasets, experiments, and literature notes into a research
repository while leaving the product code here.

This offers the strongest separation but introduces cross-repository versioning
and onboarding overhead. The project is not large enough to benefit from that
cost yet.

## Target Structure

```text
/
  .github/
  .husky/
  docs/
    README.md
    architecture/
    development/
    product/
    research/
      notes/
      papers/
    archive/
      implementation-notes/
    superpowers/
  printguard-ai/
    apps/
      web/
    services/
      api/
      ml/
      worker/
    packages/
      shared/
    data/
      raw/
      processed/
      test/
    deploy/
    scripts/
    README.md
  README.md
  package.json
  pyproject.toml
```

The application remains under `printguard-ai/`. The directory names inside it
remain unchanged.

## File Classification

### Remove from Git

- `printguard-ai/.venv/`
- `printguard-ai/apps/web/.next/`
- `PrintGuard AI`

The first two are reproducible local output. The third is obsolete source code
with an exposed credential and must not remain in the current tree. Removing it
from the current tree does not remove the secret from Git history; the token
owner must revoke or rotate it separately.

### Keep as reproducible project inputs

- `printguard-ai/data/raw/*.csv`
- `printguard-ai/data/processed/*.csv`
- `printguard-ai/data/processed/*.npz`
- `printguard-ai/data/processed/*.joblib`
- `printguard-ai/data/test/`

These files are small enough today and are referenced by the current ML
training, inference, and benchmark workflow. They stay tracked until the
project adopts an explicit artifact store or Git LFS policy.

### Move into active documentation

- `docs/architecture.md` -> `docs/architecture/system.md`
- `docs/api-design.md` -> `docs/product/api-design.md`
- `docs/data-model.md` -> `docs/product/data-model.md`
- `docs/roadmap.md` -> `docs/product/roadmap.md`
- `docs/coding-guidelines.md` -> `docs/development/coding-guidelines.md`
- `docs/commit-guidelines.md` -> `docs/development/commit-guidelines.md`
- `docs/security.md` -> `docs/development/security.md`
- `docs/literature-review.md` -> `docs/research/literature-review.md`

All links in the root README and moved documents must be updated in the same
change.

### Archive research source material

- root PDF files -> `docs/research/papers/`
- `Open3D-文献阅读总结.md` -> `docs/research/notes/`
- `文献总结.md` -> `docs/research/notes/`

The PDFs remain tracked in this cleanup to avoid silently deleting research
inputs. A later repository-size policy can decide whether to migrate them to
Git LFS or replace them with DOI links.

### Archive stale scaffold documentation

- `printguard-ai/docs/api.md`
- `printguard-ai/docs/architecture.md`
- `printguard-ai/docs/dataset-plan.md`
- `printguard-ai/docs/development-plan.md`

Move these files to `docs/archive/implementation-notes/`. They contain
historical scaffold assumptions and must not compete with the current
architecture, API design, roadmap, or implemented code as canonical guidance.

## README Responsibilities

The root `README.md` becomes a concise project entry point:

- what PrintGuard AI does;
- current architecture at a glance;
- repository map;
- links to canonical documents;
- a pointer to the application developer README.

`printguard-ai/README.md` becomes the developer entry point:

- prerequisites;
- frontend and backend setup;
- local development commands;
- build and verification commands;
- data and model artifact notes.

Neither README should describe the application as an empty scaffold.

## Ignore Policy

The root `.gitignore` will use repository-wide patterns for reproducible output:

```gitignore
**/.venv/
**/node_modules/
**/.next/
**/__pycache__/
*.py[cod]
*.log
.env
.env.*
!.env.example
```

Existing project-specific storage and deployment-secret exclusions remain.
Datasets and model artifacts are intentionally not covered by broad ignore
patterns.

## Security Handling

The cleanup removes the credential-bearing Java snippet from the current tree
and updates the security document to state:

- the credential has been exposed in Git history;
- deleting the file is not revocation;
- the token owner must revoke or rotate it in the relevant Google account;
- future credentials must be loaded from environment variables or a secret
  manager.

History rewriting is explicitly out of scope because it would require all
collaborators to rebase or clone again. It should only be done as a separately
coordinated security operation.

## Verification

The cleanup is accepted when:

1. no tracked path exists under `.venv/`, `.next/`, `node_modules/`, or
   `__pycache__/`;
2. the obsolete credential-bearing file is absent from the current tree;
3. all README and Markdown links resolve to existing repository files;
4. `git diff --check` reports no whitespace errors;
5. the web dependency install and production build complete successfully;
6. available Python smoke tests and the batch prediction benchmark complete, or
   any pre-existing environment failure is recorded precisely;
7. commit message lint accepts the cleanup commit.

## Non-Goals

- changing application behavior;
- flattening `printguard-ai/` into the repository root;
- changing API routes, ML features, or model formats;
- deleting datasets or trained model artifacts;
- rewriting Git history;
- introducing Git LFS or an external artifact store.
