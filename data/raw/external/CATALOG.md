# Better FDM datasets surveyed (2026-08-01)

Ranked for PrintGuard mechanical prediction (need: PLA/ABS/PETG + process params + real mechanical labels).

## Recommended (use next)

| Rank | Dataset | n | Materials | Params→labels | Access | Notes |
|------|---------|---|-----------|---------------|--------|-------|
| 1 | **Sci Rep 2024 Solonin et al.** DOI [10.1038/s41598-024-79213-5](https://doi.org/10.1038/s41598-024-79213-5) | **~180** real specimens | PLA, ABS, **PETG** | infill % + pattern → tensile, modulus, yield, deformation | Supplement Appendix B extracted → `s41598_2024_79213_appendix_b.csv` | Best match. Fixed LH/speed/temps; varies fill. Tensile scale closer to open FDM (~10–45 MPa) than Sci Rep 2026 synthetic (~26–41). |
| 2 | **Selçuk / APMonitor / Kaggle** (already in repo) | ~70 | PLA, ABS | full slicer params → tensile, elongation, roughness | `data/processed/3d_printer_dataset.csv` | Keep for multi-param coverage; no PETG. |
| 3 | **Mendeley PETG factorial** DOI [10.17632/zvt28hz3kf](https://doi.org/10.17632/zvt28hz3kf) | 4×4×4×4 design | PETG | orientation, raster, infill, pattern → UTS, modulus, elongation | Mendeley login/download | Strong PETG-only process study; not yet downloaded here. |
| 4 | **MDPI Polymers 2022** DOI [10.3390/polym14122446](https://doi.org/10.3390/polym14122446) | 57+57 | PLA, PETG | temp, orientation, LH, infill → UTS / specific UTS | Tables in paper | Good PLA+PETG; need table extraction. |

## Weak / wrong task for us

| Dataset | Why skip / defer |
|---------|------------------|
| Sci Rep 2026 MTML (Naidu) — current synthetic source | Raw instances **not public** (author request); only summary stats → caused distribution shift. |
| IEEE DataPort FDM line/grid 250+ each | PLA dimensional deviation / time — **no tensile labels**. |
| SQ-3DP / environmental sensor Mendeley | Surface quality / sensors — not mechanical strength. |
| ORNL Peregrine / metal AM | Metal powder bed — wrong process. |
| Zenodo PC-ABS↔PETG laminates | Multi-material laminates, not neat PLA/ABS/PETG matrix. |
| Garcia-Granada “open material database” IOP 2023 | 25 materials × printers; tensile curves, but slicer-feature alignment unclear; download path not straightforward. |
| Kaggle `ziya07` FDM composite (50 rows) | Tiny; verify labels before use (likely weak duplicate of public tables). |

## Suggested training mix

1. Sci Rep 2024 Appendix B (180) — primary tensile/elongation for PLA/ABS/PETG  
2. Open FDM Selçuk (69) — multi-parameter tensile/elongation for PLA/ABS  
3. Drop or heavily down-weight `synthetic_s41598_ranges` for tensile/elongation  
4. Hardness / impact / load_at_peak: still scarce in open data; keep paper-range rows only for those metrics, or narrow product scope
