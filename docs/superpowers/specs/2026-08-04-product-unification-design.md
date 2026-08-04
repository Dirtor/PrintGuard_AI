# PrintGuard AI Product Unification Design

**Date:** 2026-08-04  
**Status:** Approved direction, implementation in progress

## Decision

`origin/main` is the only canonical source tree. The live server and
`chore/local-progress-2026-08-04` contain useful product work, but their tree
layout is not merged wholesale because it removes the canonical documentation,
CI workflows, repository protections, and the established `printguard-ai/`
application boundary.

The unified product sequence is:

1. Web preflight checker.
2. Slicer integration that imports the active profile and can apply changes.
3. Real-time camera and telemetry guard.

## Unification Rules

- Preserve the `printguard-ai/` application boundary and root `docs/` tree.
- Port PETG, the experimental mechanical router, source documentation, tests,
  and UI disclosure into their corresponding locations under `printguard-ai/`.
- Keep mechanical-property output separate from the file-risk score. It must
  not replace the overall risk score.
- Never present non-positive validation R2 as 50% confidence. Report evidence
  as insufficient when routed models do not beat a mean baseline.
- Build mechanical artifacts reproducibly during deployment rather than relying
  on untracked files copied manually from the production host.
- Disable public job enumeration by default. Individual job lookup remains a
  temporary opaque-ID API until accounts and authorization are designed.

## Parameter Sources

- STL contains geometry, not slicer settings. The Web preflight checker must
  require a printer/material profile or manual print parameters for STL.
- G-code commonly contains temperatures, layer height, speed, fan, and some
  infill settings. The API can use parsed values and defaults for missing
  fields; explicit user values are overrides.
- A slicer plugin should supply the complete active profile automatically. That
  is the target workflow and removes routine re-entry.
- Every prediction response identifies whether parameters came from the user,
  G-code, defaults, or a combination.

## Accuracy Contract

The current baseline predicts a derived research risk score from a small public
manufacturing dataset. Failure types are mostly rule-ranked. This is not a
calibrated probability of real print failure.

The mechanical models remain experimental because current routed validation is
mostly non-positive. Their results may be displayed for research inspection,
but they cannot drive the overall risk badge or be described as validated.

The Web UI must state these limits. A future accuracy claim requires a held-out
dataset of real prints with printer, material, profile, geometry/toolpath
features, outcome, and defect labels.

## Geometry Capability Boundary

Currently implemented:

- binary STL triangle count and file size;
- coarse complexity bucket;
- basic G-code header/command parsing for selected settings;
- parameter rules for first-layer, thermal, extrusion, and motion risks.

Not yet implemented:

- overhang-area or unsupported-angle analysis;
- thin-wall detection;
- orientation comparison;
- support contact/volume estimation;
- first-layer toolpath analysis;
- acceleration, jerk, travel, retraction, flow, and layer-time risk analysis.

These belong to the next Web preflight milestone and must be developed with
fixture meshes/G-code plus deterministic feature tests.

## Deployment and Source of Truth

The unified branch is merged into `main`, and production deploys only from that
commit. The deployment workflow trains required artifacts, builds images, loads
them on the server, starts the stack, and exposes a version endpoint containing
the deployed commit SHA. Completion requires the live version to equal
`origin/main` and health checks to pass.

## Acceptance

- Canonical docs, workflows, and `printguard-ai/` layout remain present.
- PETG and experimental mechanical details are available without changing the
  file-risk score.
- G-code can predict without manually re-entering every setting; STL still
  clearly requires a profile.
- Parameter source and accuracy limitations are visible in the API/UI.
- Public job listing is disabled in production by default.
- A clean clone can train, test, build, deploy, and report its commit SHA.

