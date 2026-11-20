import type { MechanicalReport, PrintabilityReport } from '@/components/RiskReportPanel'

export type Material = 'pla' | 'abs'
export type InfillPattern = 'grid' | 'honeycomb'

export interface PrintParams {
  layer_height: number
  wall_thickness: number
  infill_density: number
  infill_pattern: InfillPattern
  nozzle_temperature: number
  bed_temperature: number
  print_speed: number
  material: Material
  fan_speed: number
}

export const MATERIAL_PRESETS: Record<
  Material,
  Pick<PrintParams, 'nozzle_temperature' | 'bed_temperature' | 'fan_speed'>
> = {
  pla: { nozzle_temperature: 210, bed_temperature: 60, fan_speed: 100 },
  abs: { nozzle_temperature: 240, bed_temperature: 90, fan_speed: 0 },
}

export const DEFAULT_PRINT_PARAMS: PrintParams = {
  layer_height: 0.2,
  wall_thickness: 2,
  infill_density: 20,
  infill_pattern: 'grid',
  print_speed: 50,
  material: 'pla',
  ...MATERIAL_PRESETS.pla,
}

export const ACTUAL_FAILURE_OPTIONS = [
  { id: 'poor_first_layer_adhesion', label: '首层附着力差' },
  { id: 'elephants_foot', label: '大象脚' },
  { id: 'spaghetti_monster', label: '打印脱落 / 意大利面' },
  { id: 'warping', label: '翘曲' },
  { id: 'curling_corners', label: '边角卷曲' },
  { id: 'layer_separation', label: '层间分离' },
  { id: 'skipped_layers', label: '跳层' },
  { id: 'under_extrusion', label: '挤出不足' },
  { id: 'over_extrusion', label: '挤出过量' },
  { id: 'inconsistent_extrusion', label: '挤出不稳定' },
  { id: 'layer_shift', label: '层偏移' },
  { id: 'ringing_ghosting', label: '振纹 / 重影' },
  { id: 'dimensional_inaccuracy', label: '尺寸不准' },
  { id: 'stringing_oozing', label: '拉丝' },
  { id: 'blobs_zits', label: '表面疙瘩' },
  { id: 'pillowing', label: '枕头效应' },
  { id: 'poor_top_surface', label: '顶面质量差' },
  { id: 'poor_bridging', label: '桥接失败' },
  { id: 'support_failure', label: '支撑失败' },
  { id: 'overhang_sagging', label: '悬垂下垂' },
  { id: 'nozzle_clog', label: '喷嘴堵塞' },
  { id: 'filament_grinding', label: '耗材打滑' },
  { id: 'other', label: '其他' },
] as const

export type AccuracyVerdict = 'accurate' | 'inaccurate' | null

export interface ReportFeedback {
  accuracy: AccuracyVerdict
  actualCauses: string[]
  submitted: boolean
}

export const EMPTY_FEEDBACK: ReportFeedback = {
  accuracy: null,
  actualCauses: [],
  submitted: false,
}

export interface RiskReport {
  mechanical?: MechanicalReport | null
  printability?: PrintabilityReport | null
  id: string
  jobId: string
  filename: string
  riskScore: number
  status: string
  failureTypes: string[]
  failureCategories: string[]
  failureAnalysis: Array<{
    type: string
    category?: string
    likelihood?: number
    reason?: string
    recommendation?: string
  }>
  failureReasons: string[]
  recommendations: string[]
  printParams: PrintParams
  timestamp: string
  feedback: ReportFeedback
}
