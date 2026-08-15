# Continued ad-hoc test (2026-08-11)

**Inputs used this round**
- `Downloads/Test+Printe+/` → 8 calibration STLs (bridge/overhang/wall/…)
- `Desktop/WAICY/ice cube.stl`
- Official dogbone (control)
- `Downloads/caxton_dataset_*.csv` (sample 5k rows into repo; full ~1.27M / ~0.99M rows)

**Not found:** Mendeley PETG factorial `zvt28hz3kf` xlsx/csv — if you downloaded it, tell me the path.

## Results

### Geometry smoke (PLA default params)
| STL | triangles | likeness | confidence | tensile |
|-----|-----------|----------|------------|---------|
| official dogbone | 124 | **high** | 0.500 | 32.242 |
| ice_cube | 37600 | low | 0.325 | 32.242 |
| Bridge/Overhang/Wall/Hole/… | 9k–15k | low | 0.325 | 32.242 |
| **Tollerance test.stl** | 14188 | **medium** | 0.425 | 32.242 |

All tensile values identical → mechanical still ignores mesh.

### CAXTON full CSV
- Schema: `flow_rate`, `feed_rate`, `z_offset`, temps, image stats — **no STL, no tensile GT**
- Naive map of mid-row → tensile 32.884 is **not a valid eval** (feed_rate is % offset, not mm/s)

## Problems to report

| ID | Severity | Issue |
|----|----------|-------|
| **P_mech_ignores_geometry** | High | Confirmed again on 10 STLs |
| **P_caxton_schema_mismatch** | High | CAXTON cannot score PrintGuard mechanical head |
| **P_tolerance_likeness_medium** | Medium | Calibration “Tollerance test” scored `medium` (long-ish extents trip the dogbone heuristic) — false-ish specimen signal |
| **P_petg_mendeley_missing** | Medium | Expected PETG factorial file not located on disk |
| **P_caxton_size** | Low | Full CSVs live in `~/Downloads` (~270MB); only 5k-row sample copied into repo |

Raw: `results/continued_battery.json`
