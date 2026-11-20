'use client'
import { useLanguage } from '@/lib/i18n'
import type { RefObject } from 'react'
import { phaseHint, type StagePhase } from '@/lib/stage-types'
type Props = {
  phase: StagePhase; hasPrinter: boolean; printerLabel?: string; filename?: string
  errorMessage?: string | null; canOpenDrawer: boolean; canUpload: boolean
  onOpenDrawer: () => void; onPickFile: () => void
  fileInputRef: RefObject<HTMLInputElement>; onFileChange: (file: File | null) => void
}
export function StageChrome(props: Props) {
  const { t } = useLanguage()
  const { phase } = props
  return <>
    <header className="pg-title-region pointer-events-none">
      <p className="mb-2 text-[10px] font-semibold tracking-[.25em] text-[#355e55] sm:text-xs">{t("BEFORE YOU PRESS PRINT")}</p>
      <h1 className="font-display text-4xl tracking-tight sm:text-6xl">PrintGuard <span className="text-[#255849]">AI</span></h1>
      <p className="mx-auto mt-3 max-w-lg px-4 text-sm text-[#435e6c] sm:text-base" role="status" aria-live="polite">{t(phaseHint(phase, props.hasPrinter, props.printerLabel))}</p>
    </header>
    {props.errorMessage && <div className="absolute inset-x-0 top-[25svh] z-30 flex justify-center px-4"><p role="alert" className="rounded-xl bg-[#873d3d] px-4 py-3 text-sm text-white shadow">{t(props.errorMessage)}</p></div>}
    <div className="pg-stage-controls">
      {props.filename && !['paperReady', 'reportOut'].includes(phase) && <p className="max-w-[80vw] truncate text-xs text-[#435e6c]">{props.filename}</p>}
      <div className="flex flex-wrap justify-center gap-3">
        <button type="button" disabled={!props.canUpload} onClick={props.onPickFile} className="min-h-[46px] rounded-xl bg-[#255849] px-6 text-sm font-medium text-white shadow-sm transition hover:bg-[#183e33] disabled:opacity-40">{phase === 'uploading' ? t("上传中…") : props.filename ? t("重新上传模型") : t("上传模型文件")}</button>
        <button type="button" disabled={!props.canOpenDrawer} onClick={props.onOpenDrawer} className="min-h-[46px] rounded-xl border border-[#8aa8b5] bg-white/70 px-5 text-sm text-[#344751] transition hover:bg-white disabled:opacity-40">{t("打印参数")}</button>
      </div>
      <input ref={props.fileInputRef} type="file" accept=".stl,.gcode,.gco,.nc" className="hidden" onChange={e => { props.onFileChange(e.target.files?.[0] ?? null); e.target.value = '' }} />
    </div>
  </>
}
