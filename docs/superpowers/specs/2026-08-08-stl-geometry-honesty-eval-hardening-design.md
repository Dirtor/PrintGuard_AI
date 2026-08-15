# Design: STL geometry honesty + eval/schema hardening

**Date:** 2026-08-08  
**Status:** approved — implementing / implemented  
**Scope:** Fix known test-report problems with the option set already chosen. No full mechanical retrain in this pass.

## Decisions (locked)

| Problem | Choice | Decision |
|---------|--------|----------|
| `P_triangle_count_bug` | A | Detect ASCII vs binary STL; correct triangle counts without new deps |
| `P_mech_ignores_geometry` / shallow geom | C | Mechanical values stay params-only; ASTM-specimen heuristic adjusts **confidence** + risk copy |
| `P_scirep_mae_high` | B | Evaluate only after documenting/filling complete params; no SciRep ingest/retrain this pass |
| `P_open_fdm_insample` | B | Add fixed `eval_splits.json` |
| `P_schema_wall_thickness` | A | Raise API + UI wall_thickness max to **12** |
| `P_pattern_remap` | B | Keep model enum `grid\|honeycomb`; central map + preserve `infill_pattern_raw` in eval artifacts |
| `P_mendeley_dogbone` | A | User will manually download official STL into repo samples |
| `P_joanna` | A | Split tests into `geometry_smoke` vs `mechanical_gt` |

---

## 1. STL parse + light geometry features

**File:** `services/ml/features/geometry.py`

### Triangle count (A)

1. Read file bytes.
2. If text after stripping BOM starts with `solid` **and** contains `facet` (ASCII STL):  
   `triangle_count = text.count("facet")` (or count `endfacet` — pick one and unit-test).
3. Else treat as binary:
   - Require `len >= 84`
   - `n = unpack_le_u32(bytes[80:84])`
   - Accept only if `84 + 50 * n == file_size` (standard binary STL).  
   - If size check fails: return `triangle_count=0` and set `parse_warning="nonstandard_or_corrupt_stl"` (do not invent huge counts).

### Additional features (for specimen heuristic)

Compute with stdlib only (parse vertices while counting, or a second lightweight pass):

| Feature | Meaning |
|---------|---------|
| `bbox_mm` | `[xmin,ymin,zmin,xmax,ymax,zmax]` |
| `extents_mm` | sorted side lengths descending `[L, W, H]` |
| `aspect_ratio` | `L / max(W, H, eps)` |
| `volume_mm3` | signed tetrahedron sum if mesh looks closed enough; else `null` + `volume_reliable=false` |
| `triangle_count` | corrected |
| `complexity` | thresholds unchanged but based on corrected count |

ASCII cubes in `data/test/samples/stl/` must report small integer face counts (cube ≈ 12), not 10⁸.

---

## 2. Specimen heuristic → confidence (C + simple geometry)

**Intent:** Mechanical head remains `ModelRouter(print_params)` only. Geometry only answers: “Does this mesh look like a tensile coupon / compact part the training domain assumes?”

### Heuristic (`specimen_likeness`)

Compare mesh extents to an **ASTM D638 Type IV–ish envelope** (mm), tuned to official dogbone once user drops the file; until then seed from `astm_d638_typeIV_approx.stl` + literature Type IV overall ~115×19×thickness:

- Prefer **overall length** in roughly **90–130 mm**
- Prefer **max cross-section width** in roughly **10–25 mm**
- Prefer **thickness** in roughly **1–6 mm**
- Prefer `aspect_ratio` roughly **≥ 4** (long coupon)

Score:

- `in_envelope` if length/width/thickness all in band → likeness = `high`
- else if at least one long axis ≥ 60 mm and aspect ≥ 3 → `medium`
- else (cube, tower, plate, joanna towers, etc.) → `low`

Expose on predict payload under geometry or mechanical:

```json
"geometry_context": {
  "specimen_likeness": "high|medium|low",
  "extents_mm": [L, W, H],
  "aspect_ratio": 6.1
}
```

### Confidence adjustment

In `build_summary` (or `attach_mechanical` after summary):

1. Start with existing R²-based confidence (keep floor 0.5 when mean R² ≤ 0).
2. Multiply:
   - `high` → ×1.0
   - `medium` → ×0.85
   - `low` → ×0.65
3. Clamp to `[0.15, 1.0]`.
4. If likeness ≠ `high`, append risk point (English, consistent with existing copy):  
   `"Non-standard tensile specimen; mechanical values are parameter-only extrapolation"`

Mechanical **metric values do not change** when STL changes with fixed params (regression test must keep this).

Wire path: `run_prediction` already returns `extracted_features` → `attach_mechanical` reads them for likeness + confidence tweak.

---

## 3. Schema: wall_thickness ≤ 12 (A)

- `PrintParams.wall_thickness`: `le=12` (was 10)
- Frontend `page.tsx` input `max="12"`
- Align any OpenAPI / tests that assert 10
- Training cleaner already allows 1–12 — no CSV rebuild required this pass

---

## 4. Pattern remap with raw preserved (B)

**New shared helper** (e.g. `services/api/ml/infill_patterns.py` or under `services/ml/features/`):

```text
INFILL_PATTERN_MAP = {
  "grid": "grid",
  "honeycomb": "honeycomb",
  "combs": "honeycomb",
  "triangle": "honeycomb",
  "lateral": "grid",
}
```

- API request enum stays `grid|honeycomb` (UI unchanged).
- Eval / batch scripts that ingest SciRep:
  - keep `infill_pattern_raw`
  - set `infill_pattern = MAP.get(raw, "grid")`
  - write both into eval result rows
- Document unknown → `grid` + flag `pattern_unmapped: true` in eval JSON only

---

## 5. Eval splits + SciRep protocol (B + B)

### `data/datasets/eval_splits.json`

```json
{
  "version": 1,
  "open_fdm_holdout_indices": [ /* fixed ints into 3d_printer_dataset.csv, ~20% stratified by material */ ],
  "open_fdm_train_indices": [ /* complement; documentation only — training CSV already built */ ],
  "scirep_2024_external": {
    "csv": "data/raw/external/s41598_2024_79213_appendix_b.csv",
    "protocol": "complete_params_or_documented_defaults"
  },
  "geometry_smoke_stls": [
    "data/test/samples/stl/cube_20mm.stl",
    "data/test/samples/stl/thin_plate.stl",
    "data/test/samples/stl/tall_tower.stl",
    "data/raw/external/stl_paired_candidates/samples/towers_v01.stl",
    "data/raw/external/stl_paired_candidates/samples/towers_only_v01.stl"
  ],
  "mechanical_gt_stls": [
    "data/raw/external/stl_paired_candidates/samples/astm_d638_typeIV_official.stl"
  ]
}
```

Notes:

- Holdout indices are for **reporting** MAE honestly; this pass does **not** rebuild `mechanical_properties.csv` or retrain.
- Until official dogbone lands, `mechanical_gt_stls` may temporarily list `astm_d638_typeIV_approx.stl` with a `"provisional": true` flag; flip when user adds official file.

### SciRep eval protocol (no retrain)

Document in eval script / short markdown next to results:

Required from CSV: `material`, `infill_density`, `infill_pattern_raw`, `tensile_strength_mpa`.

Documented defaults (must appear in every result row):

| Field | Default |
|-------|---------|
| layer_height | 0.4 |
| wall_thickness | 1 |
| print_speed | 50 |
| nozzle/bed/fan | material presets (PLA 210/60/100, ABS 240/90/0, PETG 235/80/50) |

Optional later: drop rows if paper-specific params conflict; this pass uses **full 180 with defaults labeled**, not silent magic.

Primary score for SciRep remains tensile MAE, but report must show `defaults_applied: true`.

Open-FDM score for dashboards: **holdout indices only**.

---

## 6. Dogbone asset (user A)

User will download Mendeley Data DOI `10.17632/znmk58zpnw` STL and place at:

`data/raw/external/stl_paired_candidates/samples/astm_d638_typeIV_official.stl`

Optional: keep approx file for regression until official arrives. After drop-in, re-tune envelope constants from official bbox once.

---

## 7. Test suite split (Joanna A)

| Suite | Purpose | STLs / labels |
|-------|---------|---------------|
| `geometry_smoke` | parse, triangle_count sanity, extents present, specimen_likeness labels | repo cubes + joanna |
| `mechanical_gt` | ModelRouter vs GT using splits | open-FDM holdout + SciRep protocol; dogbone STL for likeness=high smoke |

Do not compute tensile MAE against Joanna.

---

## 8. Out of scope (this pass)

- Retraining mechanical models / dropping synthetic rows
- Expanding API infill enum beyond grid/honeycomb
- Feeding volume/bbox into ModelRouter feature matrix
- HTTPS / CORS / image-defect datasets

---

## 9. Acceptance checks

1. ASCII `cube_20mm.stl` → triangle_count in a small sane range (e.g. 12), complexity not forced high by garbage uint32.
2. Same `print_params`, different STLs → identical mechanical metric values.
3. Cube/tower → `specimen_likeness=low`, confidence lower than dogbone with same params, risk point present.
4. Dogbone (official or approx) → `high` or at least `medium`, no extrapolation risk point when `high`.
5. `wall_thickness=12` accepted by API validation.
6. Eval script prints open-FDM **holdout** MAE and SciRep MAE with defaults documented in JSON.
7. Joanna only referenced under `geometry_smoke` in splits/docs.

---

## 10. Implementation order (after approval)

1. Geometry parse + unit tests  
2. Specimen heuristic + confidence wiring  
3. wall_thickness 12 (API/UI/tests)  
4. Pattern map helper + eval script updates  
5. `eval_splits.json` + report regeneration  
6. Wait for official dogbone path; retune envelope if needed  
