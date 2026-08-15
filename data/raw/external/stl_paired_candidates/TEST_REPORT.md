# STL-paired / eval hardening — follow-up report

**Date:** 2026-08-08  
**Spec:** `docs/superpowers/specs/2026-08-08-stl-geometry-honesty-eval-hardening-design.md`  
**Results:** `results/eval_splits_results.json`

## Implemented

| Item | Status |
|------|--------|
| ASCII/binary STL triangle parse | Done — cube → 4 faces, dogbone approx → 928 |
| bbox / extents / aspect / volume | Done in `geometry.py` |
| Specimen likeness → confidence | Done — cube/joanna `low`; approx dogbone `high` |
| wall_thickness max 12 | API + UI |
| Infill pattern map + raw in eval | `infill_patterns.py` + eval script |
| `eval_splits.json` | 14 open-FDM holdout / 55 train indices |
| Joanna only in geometry_smoke | Yes |

## Eval numbers (honest splits)

| Set | n | Tensile MAE |
|-----|---|-------------|
| Open FDM **holdout** | 14 | **1.61** |
| SciRep 2024 (defaults labeled) | 180 | **14.27** |

SciRep still high — expected this pass (no retrain).

## Official dogbone

`samples/astm_d638_typeIV_official.stl` in place (124 triangles, extents **115×19×4 mm**, likeness **high**).  
Envelope constants unchanged (matches approx overall size). `eval_splits.json` → `mechanical_gt_stls_provisional: false`.

## How to re-run

```bash
PYTHONPATH=. /usr/bin/python3 -m pytest tests/api/test_geometry.py tests/api/test_specimen.py tests/api/test_infill_patterns.py tests/api/test_predict_endpoint.py -q
PYTHONPATH=. /usr/bin/python3 scripts/eval_mechanical_splits.py
```
