# Ad-hoc external dataset battery

**Date:** 2026-08-08  
**Script:** `scripts/ad_hoc_dataset_battery.py`  
**Results:** `results/ad_hoc_battery.json`

## What I tried to fetch

| Source | Status |
|--------|--------|
| APMonitor `manufacturing.csv` | **OK** — `apmonitor.com/pds/uploads/Main/manufacturing.txt` |
| UAV PLA optimization (Saleem1975) | **OK** — via `cdn.jsdelivr.net` (raw.githubusercontent.com DNS → `0.0.0.0`) |
| Mendeley PETG factorial `zvt28hz3kf` | **Fail** — page HTML loads; file blobs not downloadable via curl |
| Zenodo PETG/PC-ABS laminates | **Fail** — `zenodo.org` DNS → `0.0.0.0` |
| 3DBenchy STL | **Fail** — jsDelivr 404 / Printables timeout |
| OpenML “3d printer” guess IDs | Wrong datasets (Weather, etc.) |

## Mechanical results (ModelRouter)

| Dataset | n | Tensile error | Notes |
|---------|---|---------------|-------|
| APMonitor fresh | 70 | MAE **2.24** | Same family as open FDM → optimistic |
| Open FDM holdout | 14 | MAE **1.61** | Fixed split |
| Ogunsanya Table2 excerpt | 10 | MAE **3.37** | Tiny; in training CSV |
| SciRep 2024 Appendix B | 180 | MAE **14.27** | Defaults labeled; best external stress test |
| UAV PLA validation prints | 5 | \|err\| vs mean GT **13.01** (pred 33.3 vs GT≈46.3) | Walls→wall_thickness mapping; real out-of-domain PLA |

## Geometry / confidence (same PLA params)

| STL | likeness | confidence | tensile |
|-----|----------|------------|---------|
| official dogbone | high | 0.500 | 32.242 |
| approx dogbone | high | 0.500 | 32.242 |
| joanna towers / cube / tower | low | 0.325 | 32.242 |

Tensile identical across all STLs (params-only) — expected.

## Problems found this round

1. **UAV PLA under-predicts ~13 MPa** at published optimum (~58% infill, LH 0.16, 4 walls) — domain gap vs training.
2. **SciRep still ~14 MAE** — unchanged without retrain.
3. **Network sinkholes** block Zenodo + GitHub raw; Mendeley factorial not curl-friendly.
4. No new large PETG table landed this session (Mendeley `zvt28hz3kf` still needs manual download if you want it).

## Artifacts

- `downloads/apmonitor_manufacturing.csv`
- `downloads/uav_*.csv`
- `results/ad_hoc_battery.json`
