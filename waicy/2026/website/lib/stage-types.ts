export type StagePhase =
  | 'needPrinter' | 'ready' | 'uploading' | 'uploaded' | 'selectPrinterUI' | 'drawerOpen'
  | 'ingesting' | 'printing' | 'failYarn' | 'successParrot' | 'clearing'
  | 'paperFalling' | 'paperReady' | 'reportOut'
export type CameraMode = 'idle' | 'drawer'
export function canOpenDrawer(phase: StagePhase, hasPrinter: boolean): boolean {
  return hasPrinter && !isDrawerLocked(phase)
}
export function isDrawerLocked(phase: StagePhase): boolean {
  return ['uploading', 'ingesting', 'printing', 'failYarn', 'successParrot', 'clearing', 'paperFalling'].includes(phase)
}
export function canAcceptFile(phase: StagePhase, hasPrinter: boolean): boolean {
  return hasPrinter && ['ready', 'uploaded', 'paperReady', 'reportOut'].includes(phase)
}
export function isLowRisk(status: string): boolean { return status === 'Low Risk' }
export function phaseHint(phase: StagePhase, hasPrinter: boolean, printerLabel?: string): string {
  if (phase === 'uploading') return '正在上传模型，上传完成后文件盒会进入场景'
  if (phase === 'ingesting') return '上传成功 · 文件盒正在将模型送入打印机'
  if (phase === 'uploaded') return '点击中间的打印机，选择机型并开始预测'
  if (phase === 'selectPrinterUI') return '确认打印机机型，然后点击开始预测'
  if (phase === 'drawerOpen') return '调整这次打印的参数'
  if (phase === 'printing') return '正在分析打印风险，请稍候'
  if (phase === 'successParrot') return '预测完成 · 打印成功率达到 50%'
  if (phase === 'failYarn') return '预测完成 · 打印成功率低于 50%'
  if (phase === 'clearing') return '正在整理这次分析报告'
  if (phase === 'paperFalling') return '你的分析报告正在送达'
  if (phase === 'paperReady' || phase === 'reportOut') return '点击报纸查看分析报告，或上传新模型'
  return '上传一个模型，提前了解打印风险'
}
/** The API returns risk, not success probability. */
export function successRateFromRisk(riskScore: number): number {
  if (typeof riskScore !== 'number' || !Number.isFinite(riskScore) || riskScore < 0 || riskScore > 100) {
    throw new Error('预测接口返回了无效的风险分数')
  }
  return 100 - riskScore
}
export function predictionOutcome(riskScore: number): 'successParrot' | 'failYarn' {
  return successRateFromRisk(riskScore) >= 50 ? 'successParrot' : 'failYarn'
}
