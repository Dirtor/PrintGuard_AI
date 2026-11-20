# Printer GLB assets

These files are loaded by the stage at `/models/printers/{id}.glb`.

## Included models (shipped)

| File | Looks like | Source |
|------|------------|--------|
| `bambu-a1.glb` | Bambu Lab A1 (open bed, teal accents) | Original stylized mesh (PrintGuard) |
| `prusa-mk4.glb` | Prusa MK4S gantry (+ orange accent) | [PrusaSlicer](https://github.com/prusa3d/PrusaSlicer) `printer_gantries/prusa3d_mk4s_gantry.stl` (converted to GLB) |
| `creality-k1.glb` | Creality K1 (enclosed chassis) | Original stylized mesh (PrintGuard) |
| `generic-fdm.glb` | Generic Morandi FDM | Original stylized mesh (PrintGuard) |

**Why stylized?** Official Bambu / Prusa / Creality full-machine CAD is not freely redistributable as GLB. Sketchfab’s free Ender-3-style models require a logged-in download. The shipped GLBs are original low-poly stand-ins sized for the web stage (height ≈ 1 world unit).

Regenerate:

```bash
cd apps/web && node scripts/generate-printer-glbs.mjs
```

## Replacing with your own STP → GLB

1. Convert STP in Blender / FreeCAD → export `.glb`
2. Origin at bed center, **+Y up**, height ≈ **1.0**
3. Overwrite the matching filename above (or add an entry in `lib/printers.ts`)

Optional empties: `Drawer`, `Nozzle`, `Eject`.
