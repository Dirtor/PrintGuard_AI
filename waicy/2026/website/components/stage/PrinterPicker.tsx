'use client'
import { useLanguage } from '@/lib/i18n'

import { useEffect, useRef } from 'react'
import { PRINTERS, printerLabel, type PrinterDef } from '@/lib/printers'

type Props = {
  open: boolean
  currentId: string | null
  onSelect: (printer: PrinterDef) => void
  onClose: () => void
  canStart?: boolean
  onStart?: () => void
  onSettings?: () => void
}

export function PrinterPicker({ open, currentId, onSelect, onClose, canStart, onStart, onSettings }: Props) {
  const { t } = useLanguage()
  const dialog = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const element = dialog.current
    if (open) element?.showModal()
    else element?.close()
  }, [open])
  return (
    <dialog ref={dialog} onCancel={onClose} onClick={event => { if (event.target === dialog.current) onClose() }}
      className="pg-printer-dialog" aria-labelledby="printer-picker-title">
      <div className="p-6 sm:p-8">
        <div className="mb-6 flex items-start justify-between gap-3">
          <div>
            <p className="mb-2 text-xs tracking-[.16em] text-[#486b63]">{t("PRINT SETTINGS")}</p>
            <h2 id="printer-picker-title" className="font-display text-2xl">{t("选择打印机机型")}</h2>
            <p className="mt-2 text-sm text-[#52646e]">{t("确认机型与参数后，开始分析这次打印。")}</p>
          </div>
          <button type="button" onClick={onClose} aria-label={t("关闭机型选择")} className="min-h-[44px] min-w-[44px] rounded-lg hover:bg-[#e8eef2]">✕</button>
        </div>
        <fieldset>
          <legend className="sr-only">{t("打印机品牌和型号")}</legend>
          <div className="grid gap-2">
            {PRINTERS.map(printer => (
              <label key={printer.id} className={`flex min-h-[56px] cursor-pointer items-center gap-3 rounded-xl border px-4 py-3 ${printer.id === currentId ? 'border-[#255849] bg-[#e8f0ec]' : 'border-[#c5d0d8] bg-white'}`}>
                <input type="radio" name="printer-model" value={printer.id} checked={printer.id === currentId}
                  onChange={() => onSelect(printer)} className="h-4 w-4 accent-[#255849]" />
                <span>{printerLabel(printer)}</span>
              </label>
            ))}
          </div>
        </fieldset>
        <div className="mt-6 flex gap-3">
          <button type="button" onClick={onSettings} className="min-h-[46px] rounded-xl border border-[#b8c6d0] px-4 text-sm">{t("打印参数")}</button>
          <button type="button" disabled={!canStart} onClick={onStart} className="min-h-[46px] flex-1 rounded-xl bg-[#255849] px-5 font-medium text-white disabled:opacity-40">{t("开始预测")}</button>
        </div>
      </div>
    </dialog>
  )
}
