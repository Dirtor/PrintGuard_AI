# PrintGuard AI Product Roadmap

## Product direction

PrintGuard AI should become a three-stage safety layer for desktop FDM printing:

1. **Web preflight** — evaluate a file before slicing or printing, show which settings were read or supplied, explain risks, and make uncertainty visible.
2. **Slicer assistant** — run the same checks inside the slicer, where mesh geometry, orientation, supports, and the complete profile are available without duplicate entry.
3. **Real-time guard** — combine the preflight baseline with printer telemetry and camera observations, then warn, recommend, or pause only at explicitly approved intervention levels.

The product is not yet a reliable “print will fail” oracle. Today it is a research preflight that ranks parameter-related risk and provides checks to perform before printing.

## What is working now

### Web preflight

- STL and G-code upload with an end-to-end API and Web report.
- STL requires a complete slicer/profile input because an STL contains geometry but no printer or slicer settings.
- G-code reads supported embedded metadata and extrusion-move speed. Missing values are reported and filled with generic research defaults; users can deliberately override the complete settings form.
- PLA and ABS core risk scoring, ranked failure-mode guidance, parameter provenance, effective settings, and human-readable recommendations.
- Experimental mechanical-property estimates are kept separate from the overall file-risk score and are hidden when model artifacts are unavailable.
- PETG can be parsed by the experimental research pipeline, but core PETG risk submission remains disabled until validated.

### Current evidence

The bundled baseline was trained on 69 public manufacturing rows. Its current fixed 80/20 split contains 55 training rows and 14 test rows and reports:

- MAE: 6.44 risk-score points
- R²: 0.780

These numbers measure regression against a **constructed research score** derived from roughness, tensile strength, and elongation. They do not measure real print-failure classification, failure-mode precision/recall, or calibrated probability. The UI must therefore call the output a research estimate, not a probability of failure.

The experimental mechanical dataset contains 199 rows, including 120 synthetic range-sampled rows. Only PLA tensile strength, ABS tensile strength, and ABS elongation currently pass the real-row promotion rule. Every other material/metric route remains experimental or unavailable.

## Geometry and process coverage

| Requested check | Current implementation | Product status |
| --- | --- | --- |
| Overhang | Parameter and triangle-count heuristic only; no face-angle or overhang-area calculation | Not implemented as geometry detection |
| Thin walls | No local thickness or nozzle-width analysis | Not implemented |
| Build orientation | No stability, contact-area, anisotropy, or alternative-orientation search | Not implemented |
| Supports | Parameter/complexity heuristic only; no support-region or support-volume analysis | Not implemented as geometry detection |
| First layer | Bed/nozzle/speed/material rules; no first-layer path or camera verification | Partially implemented as a settings heuristic |
| Motion risk | Print-speed rules and G-code extrusion-move speed parsing | Partially implemented; no acceleration, jerk, resonance, or printer limits |
| Live print state | Frame upload skeleton only | Not implemented as real-time guarding |

Triangle count is model complexity metadata, not evidence that a part has a specific overhang, thin wall, or support requirement. Product copy and API explanations must preserve this distinction.

## Phase 1 — Make Web preflight trustworthy

Goal: turn the current demo into a measurable preflight product before adding more surfaces.

Next deliverables:

- Real mesh analysis for overhang angle/area, minimum wall thickness, bed-contact area, bounding box, center-of-mass stability, and unsupported islands.
- G-code analysis for first-layer paths, support paths, travel/retraction behavior, acceleration/jerk when present, and printer-profile limit comparison.
- Saved printer, material, nozzle, and slicer profiles so STL users select a profile instead of retyping routine settings.
- A labeled print-outcome loop containing part, printer, filament, slicer profile, observed failure mode, and final outcome.
- Versioned evaluation reports split by part, printer, material, and data source, with classification precision/recall and probability-calibration metrics.

Exit gate:

- A held-out real-print evaluation exists and does not mix near-duplicate parts or prints across train and test.
- Per-failure precision/recall and calibration are visible in the product and release notes.
- Probability language is enabled only after calibration; until then, output remains a relative research risk score.

## Phase 2 — Put the assistant inside the slicer

Goal: eliminate duplicate input and evaluate the actual scene the user will print.

Deliverables:

- A versioned slicer adapter contract for mesh, transforms, plate layout, printer profile, filament profile, supports, and generated toolpaths.
- An initial slicer integration that runs preflight automatically after orientation/profile changes and again after slicing.
- Risk markers attached to geometry or toolpath regions, not only a global score.
- Suggested changes with a before/after comparison; the user explicitly approves any profile or support modification.
- Local-first analysis with a clear consent boundary for uploaded files and telemetry.

Exit gate:

- The same job produces reproducible results in Web and slicer modes.
- No routine slicer parameter needs manual re-entry.
- Geometry findings link to the exact affected region and can be independently checked.

## Phase 3 — Add a supervised real-time guard

Goal: update risk using what the printer is actually doing without unsafe autonomous intervention.

Deliverables:

- Printer adapters for job state, temperatures, fan, motion limits, progress, and pause/resume controls.
- Camera observations for first-layer adhesion, spaghetti, warping/lift, layer shift, and extrusion interruption.
- A time-aligned event stream that keeps preflight risk, telemetry anomalies, and visual evidence separate.
- Intervention levels: observe, notify, recommend pause, and user-authorized automatic pause.
- Replayable incidents and post-print labeling to improve future evaluation.

Exit gate:

- Detection latency, false alarms, missed failures, and pause outcomes are measured on real prints.
- Automatic intervention is opt-in, reversible where possible, and limited to failure modes with demonstrated evidence.

## Near-term order

1. Ship and collect evidence with the truthful Web preflight.
2. Implement real geometry analysis and saved profiles.
3. Integrate the proven checks into a slicer.
4. Add telemetry/camera monitoring as a separate real-time layer.
5. Enable intervention only after real-world validation.
