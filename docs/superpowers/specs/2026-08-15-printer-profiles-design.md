# Design: Printer profile catalog (A+B fields)

**Date:** 2026-08-15  
**Status:** approved — implementing  

## Goal

User selects a **machine model** (+ material) and receives a complete `PrintParams` vector for analysis. No manual fill of layer height / speed / temps required.

## Scope (this pass)

- Read-only catalog JSON with A+B machine fields  
- Seed printers: Bambu P1S / A1 / A1 mini / X1 Carbon; Creality Ender-3 / V3 SE / V3 KE / K1C; Anycubic Kobra series mains; Elegoo Neptune series mains  
- Resolver: `(printer_id, material) → PrintParams`  
- API: list printers, get one, resolve params  
- Material remains user-chosen (`pla|abs|petg`), clamped to printer temp limits and `supported_materials`

## Out of scope

- Auth / “my printers” favorites  
- Frontend settings UI  
- Live scrape of manufacturer sites  

## Spec source note

Numeric specs are approximate public datasheet values; each profile has `spec_notes` / `verified: false` until manually audited.
