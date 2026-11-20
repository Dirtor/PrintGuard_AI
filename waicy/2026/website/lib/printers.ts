export interface PrinterDef {
  id: string
  brand: string
  model: string
  glbPath: string
  /** World-space offset of drawer face center relative to printer origin */
  drawerOffset: [number, number, number]
}

export const PRINTERS: PrinterDef[] = [
  {
    id: 'bambu-a1',
    brand: 'Bambu Lab',
    model: 'A1',
    glbPath: '/models/printers/bambu-a1.glb',
    drawerOffset: [0.55, 0.35, 0.35],
  },
  {
    id: 'prusa-mk4',
    brand: 'Prusa',
    model: 'MK4',
    glbPath: '/models/printers/prusa-mk4.glb',
    drawerOffset: [0.5, 0.3, 0.4],
  },
  {
    id: 'creality-k1',
    brand: 'Creality',
    model: 'K1',
    glbPath: '/models/printers/creality-k1.glb',
    drawerOffset: [0.52, 0.38, 0.32],
  },
  {
    id: 'generic-fdm',
    brand: 'Generic',
    model: 'Desktop FDM',
    glbPath: '/models/printers/generic-fdm.glb',
    drawerOffset: [0.48, 0.32, 0.38],
  },
]

const STORAGE_KEY = 'printguard.selectedPrinterId'

export function getPrinterById(id: string | null | undefined): PrinterDef | null {
  if (!id) return null
  return PRINTERS.find((p) => p.id === id) ?? null
}

export function loadStoredPrinterId(): string | null {
  if (typeof window === 'undefined') return null
  try {
    return localStorage.getItem(STORAGE_KEY)
  } catch {
    return null
  }
}

export function storePrinterId(id: string): void {
  if (typeof window === 'undefined') return
  try {
    localStorage.setItem(STORAGE_KEY, id)
  } catch {
    /* ignore */
  }
}

export function printerLabel(printer: PrinterDef): string {
  return `${printer.brand} ${printer.model}`
}
