'use client'
import { LanguageSwitcher, useLanguage } from '@/lib/i18n'

import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { DEFAULT_PRINT_PARAMS, EMPTY_FEEDBACK, type PrintParams, type ReportFeedback, type RiskReport } from '@/lib/print-params'
import { getPrinterById, loadStoredPrinterId, printerLabel, storePrinterId, type PrinterDef } from '@/lib/printers'
import { canAcceptFile, isDrawerLocked, predictionOutcome, type StagePhase } from '@/lib/stage-types'
import { ParamsDrawer } from '@/components/stage/ParamsDrawer'
import { PrinterPicker } from '@/components/stage/PrinterPicker'
import { ReportOverlay } from '@/components/stage/ReportOverlay'
import { AnimationStage } from '@/components/stage/AnimationStage'
import { StageChrome } from '@/components/stage/StageChrome'

import { API_BASE_URL } from '@/lib/apiBase'
import { AuthPanel, authHeaders, clearStoredAuth, loadStoredAuth } from '@/components/AuthPanel'
const MIN_PRINT_MS = 5500
interface UploadedModel { filename: string; savedPath: string }

export default function Home() {
  const { t } = useLanguage()
  const [printerCatalog, setPrinterCatalog] = useState<Array<{ id: string; model?: string; display_name: string; build_volume_x?: number; build_volume_y?: number; build_volume_z?: number; supported_materials?: string[]; enclosure?: boolean }>>([])
  const [token, setToken] = useState<string | null>(null)
  const [username, setUsername] = useState<string | null>(null)
  const [authOpen, setAuthOpen] = useState(false)
  const authDialog = useRef<HTMLDialogElement>(null)
  const pendingFile = useRef<File | null>(null)
  const [phase, setPhase] = useState<StagePhase>('ready')
  const [reportOpen, setReportOpen] = useState(false)
  const runningRef = useRef(false)
  const requestRef = useRef<AbortController | null>(null)
  const [uploaded, setUploaded] = useState<UploadedModel | null>(null)
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [pickerOpen, setPickerOpen] = useState(false)
  const [printerId, setPrinterId] = useState<string | null>('bambu-a1')
  const [printParams, setPrintParams] = useState<PrintParams>(DEFAULT_PRINT_PARAMS)
  const [reports, setReports] = useState<RiskReport[]>([])
  const [activeReportId, setActiveReportId] = useState<string | null>(null)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    const auth = loadStoredAuth(); setToken(auth.token); setUsername(auth.username)
    const stored = loadStoredPrinterId()
    if (stored && getPrinterById(stored)) setPrinterId(stored)
    return () => { requestRef.current?.abort() }
  }, [])

  useEffect(() => {
    if (authOpen) authDialog.current?.showModal()
    else authDialog.current?.close()
  }, [authOpen])

  useEffect(() => {
    if (!token) return
    const controller = new AbortController()
    fetch(`${API_BASE_URL}/printers/`, { headers: authHeaders(token), signal: controller.signal })
      .then(res => res.ok ? res.json() : [])
      .then(data => { if (Array.isArray(data)) setPrinterCatalog(data) })
      .catch(() => {})
    return () => controller.abort()
  }, [token])

  const printer = useMemo(() => getPrinterById(printerId), [printerId])
  const activeReport = reports.find(r => r.id === activeReportId) ?? reports[0] ?? null
  const displayPhase: StagePhase = pickerOpen ? 'selectPrinterUI' : drawerOpen ? 'drawerOpen' : phase
  const drawerAllowed = !isDrawerLocked(phase)
  const openDrawer = useCallback(() => {
    if (!isDrawerLocked(phase)) setDrawerOpen(true)
  }, [phase])
  const selectPrinter = useCallback((next: PrinterDef) => {
    setPrinterId(next.id)
    storePrinterId(next.id)
  }, [])
  const updateReportFeedback = useCallback((id: string, patch: Partial<ReportFeedback>) => {
    setReports(prev => prev.map(r => r.id === id ? { ...r, feedback: { ...EMPTY_FEEDBACK, ...r.feedback, ...patch } } : r))
  }, [])

  const onFileChosen = useCallback(async (file: File | null) => {
    if (!file || runningRef.current || !canAcceptFile(phase, true)) return
    if (!/\.(stl|gcode|gco|nc)$/i.test(file.name)) { setErrorMessage(t("请选择 STL 或 G-code 文件")); return }
    if (!token) { pendingFile.current = file; setAuthOpen(true); return }
    runningRef.current = true
    const previousPhase = phase
    setErrorMessage(null); setPickerOpen(false); setDrawerOpen(false); setReportOpen(false)
    setPhase('uploading')
    const controller = new AbortController(); requestRef.current = controller
    try {
      const body = new FormData(); body.append('file', file)
      const response = await fetch(`${API_BASE_URL}/upload/`, { method: 'POST', body, headers: authHeaders(token), signal: controller.signal })
      const data = await response.json().catch(() => ({}))
      if (response.status === 401) { clearStoredAuth(); setToken(null); pendingFile.current = file; setAuthOpen(true) }
      if (!response.ok) throw new Error(data.detail || t("上传失败，请重试"))
      if (typeof data.saved_path !== 'string' || !data.saved_path) throw new Error(t("上传未返回文件地址，请重试"))
      setUploaded({ filename: data.filename || file.name, savedPath: data.saved_path })
      setPhase('ingesting')
    } catch (error) {
      if (controller.signal.aborted) return
      setErrorMessage(error instanceof Error ? error.message : t("上传失败，请重试"))
      setPhase(previousPhase)
    } finally { runningRef.current = false }
  }, [phase, token, t])

  useEffect(() => {
    if (token && pendingFile.current && !runningRef.current) {
      const file = pendingFile.current; pendingFile.current = null; void onFileChosen(file)
    }
  }, [token, onFileChosen])

  const runPrediction = useCallback(async () => {
    if (runningRef.current || phase !== 'uploaded' || !uploaded || !printer) return
    runningRef.current = true
    setErrorMessage(null); setPickerOpen(false); setDrawerOpen(false); setReportOpen(false); setPhase('printing')
    const controller = new AbortController(); requestRef.current = controller
    const started = Date.now()
    try {
      const profile = printerCatalog.find(item => item.model?.toLowerCase() === printer.model.toLowerCase())
      const response = await fetch(`${API_BASE_URL}/predict/`, {
        method: 'POST', headers: { 'Content-Type': 'application/json', ...authHeaders(token) }, signal: controller.signal,
        body: JSON.stringify({ file_path: uploaded.savedPath, file_name: uploaded.filename, print_params: printParams, printer_context: profile ? { ...profile, printer_id: profile.id } : undefined }),
      })
      const prediction = await response.json().catch(() => ({}))
      if (response.status === 401) { clearStoredAuth(); setToken(null); setAuthOpen(true) }
      if (!response.ok) throw new Error(prediction.detail || t("预测失败，请重试"))
      const outcome = predictionOutcome(prediction.risk_score)
      await new Promise(r => setTimeout(r, Math.max(0, MIN_PRINT_MS - (Date.now() - started))))
      if (controller.signal.aborted) return
      const report: RiskReport = {
        id: `RPT-${Date.now()}`, jobId: prediction.job_id, filename: uploaded.filename,
        riskScore: prediction.risk_score, status: prediction.status, mechanical: prediction.mechanical ?? null, printability: prediction.printability ?? null,
        failureTypes: prediction.failure_types || [], failureCategories: prediction.failure_categories || [],
        failureAnalysis: prediction.failure_analysis || [], failureReasons: prediction.failure_reasons || [],
        recommendations: prediction.recommendations || [], printParams: { ...printParams },
        timestamp: new Date().toLocaleString(), feedback: { ...EMPTY_FEEDBACK },
      }
      setReports(prev => [report, ...prev]); setActiveReportId(report.id); setPhase(outcome)
    } catch (error) {
      if (controller.signal.aborted) return
      setErrorMessage(error instanceof Error ? error.message : t("预测失败，请重试"))
      setPhase('uploaded')
    } finally { runningRef.current = false }
  }, [phase, uploaded, printer, printParams, token, printerCatalog, t])

  const handlePrinterClick = useCallback(() => {
    if (phase === 'uploaded') setPickerOpen(true)
    else if (phase === 'ready') fileInputRef.current?.click()
  }, [phase])

  return (
    <main className="pg-page relative min-h-[100svh] overflow-hidden text-[#344751]"
      onDragOver={e => e.preventDefault()}
      onDrop={e => { e.preventDefault(); void onFileChosen(e.dataTransfer.files?.[0] ?? null) }}>
      <div className="pg-toolbar absolute inset-x-4 top-3 z-30 flex flex-wrap items-center justify-between gap-2">
      <LanguageSwitcher />
      <button type="button" disabled={isDrawerLocked(phase)} onClick={() => setAuthOpen(true)} className="order-2 sm:order-3 min-h-[44px] rounded-xl border border-[#8aa8b5] bg-white/60 px-4 text-sm disabled:opacity-40">{username || t("登录 / 注册")}</button>
      </div>
      <dialog ref={authDialog} className="pg-printer-dialog" aria-label={t("登录或注册")} onCancel={() => { setAuthOpen(false); pendingFile.current = null }} >
        <div className="flex justify-end px-4 pt-2"><button type="button" aria-label={t("关闭登录窗口")} className="min-h-[44px] min-w-[44px]" onClick={() => { setAuthOpen(false); pendingFile.current = null }}>✕</button></div>
        <AuthPanel token={token} username={username} onAuth={(nextToken, name) => { setToken(nextToken); setUsername(name); setAuthOpen(false); setErrorMessage(null) }} onLogout={() => { clearStoredAuth(); setToken(null); setUsername(null); setAuthOpen(false); pendingFile.current = null }} />
      </dialog>
      <div className="pg-stage-region">
        <AnimationStage phase={phase}
          onPrinterClick={handlePrinterClick}
          onIngested={() => setPhase('uploaded')}
          onOutcomeFinished={() => setPhase('clearing')}
          onSceneCleared={() => setPhase('paperFalling')}
          onPaperLanded={() => setPhase('paperReady')}
          onReportClick={() => setReportOpen(true)} />
      </div>
      <StageChrome phase={displayPhase} hasPrinter={!!printer}
        printerLabel={printer ? printerLabel(printer) : undefined} filename={uploaded?.filename}
        errorMessage={errorMessage} canOpenDrawer={drawerAllowed && !drawerOpen}
        canUpload={canAcceptFile(phase, true)} onOpenDrawer={openDrawer}
        onPickFile={() => fileInputRef.current?.click()} fileInputRef={fileInputRef}
        onFileChange={file => { void onFileChosen(file) }} />
      <PrinterPicker open={pickerOpen} currentId={printerId} onSelect={selectPrinter}
        onClose={() => setPickerOpen(false)} canStart={phase === 'uploaded' && !!uploaded && !!printer}
        onStart={() => { void runPrediction() }} onSettings={() => { setPickerOpen(false); openDrawer() }} />
      <ParamsDrawer open={drawerOpen} printParams={printParams} onChange={setPrintParams}
        onClose={() => { setDrawerOpen(false); if (phase === 'uploaded') setPickerOpen(true) }} />
      <ReportOverlay open={reportOpen && !drawerOpen} report={activeReport}
        onClose={() => setReportOpen(false)} onFeedback={updateReportFeedback} />
    </main>
  )
}
