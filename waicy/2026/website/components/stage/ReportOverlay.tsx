'use client'
import { LanguageSwitcher, useLanguage } from '@/lib/i18n'

import { RiskReportPanel } from '@/components/RiskReportPanel'

import {
  ACTUAL_FAILURE_OPTIONS,
  type ReportFeedback,
  type RiskReport,
} from '@/lib/print-params'

type Props = {
  open: boolean
  report: RiskReport | null
  onClose: () => void
  onFeedback: (reportId: string, patch: Partial<ReportFeedback>) => void
}

export function ReportOverlay({ open, report, onClose, onFeedback }: Props) {
  const { t } = useLanguage()
  if (!open || !report) return null

  return (
    <div className="absolute inset-0 z-50 flex items-center justify-center p-4 pointer-events-none">
      <button
        type="button"
        aria-label={t("关闭报告")}
        className="absolute inset-0 bg-[#3d4a56]/25 backdrop-blur-[1px] pointer-events-auto cursor-pointer"
        onClick={onClose}
      />
      <article
        role="dialog"
        aria-label={t("风险分析报告")}
        className="relative z-10 pointer-events-auto w-full max-w-2xl max-h-[82vh] overflow-y-auto rounded-2xl border border-[#b8c6d0] bg-[rgba(245,248,250,0.97)] shadow-2xl p-6 animate-stage-rise"
      >
        <div className="flex flex-wrap items-start justify-between gap-3 mb-4">
          <div>
            <p className="text-xs uppercase tracking-[0.18em] text-[#7a9ab0]">{t("Analysis Report")}</p>
            <h2 className="font-display text-2xl text-[#3d4a56] mt-1">{report.filename}</h2>
            <p className="text-xs text-[#7a8b9a] mt-1">{report.timestamp}</p>
          </div>
          <div className="flex items-center gap-2">
          <LanguageSwitcher />
          <button
            type="button"
            aria-label={t('关闭报告')}
            onClick={onClose}
            className="min-h-[44px] min-w-[44px] rounded-lg hover:bg-[#e8eef2] text-[#5c7a8c] cursor-pointer"
          >
            ✕
          </button>
          </div>
        </div>

        <div className="mb-5">
          <div className="flex items-end justify-between">
            <p className="font-medium text-[#3d4a56]">{t("预测成功率")}</p>
            <span
              className={`font-display text-4xl ${
                report.riskScore <= 50
                  ? 'text-[#8a9a8a]'
                  : report.riskScore < 70
                    ? 'text-[#a89070]'
                    : 'text-[#b08989]'
              }`}
            >
              {100 - report.riskScore}%
            </span>
          </div>
          <div className="mt-2 h-2 rounded-full bg-[#d4dde6] overflow-hidden">
            <div
              className="h-full rounded-full bg-[#7a9ab0]"
              style={{ width: `${100 - report.riskScore}%` }}
            />
          </div>
          <p className="mt-2 text-sm font-medium text-[#5c7a8c]">{t(report.status)}</p>
        </div>

        {report.printParams && (
          <div className="mb-5 p-3 rounded-xl bg-[#e8eef2] text-sm text-[#3d4a56] grid grid-cols-2 gap-1">
            <span>{t("Material:")}{' '}{String(report.printParams.material).toUpperCase()}</span>
            <span>{t("Layer:")}{' '}{report.printParams.layer_height} mm</span>
            <span>{t("Speed:")}{' '}{report.printParams.print_speed} mm/s</span>
            <span>{t("Infill:")}{' '}{report.printParams.infill_density}%</span>
          </div>
        )}

        {report.failureCategories?.length > 0 && (
          <div className="mb-4">
            <p className="font-medium text-[#3d4a56] mb-2">{t("Risk Categories")}</p>
            <div className="flex flex-wrap gap-2">
              {report.failureCategories.map((category) => (
                <span
                  key={t(category)}
                  className="px-3 py-1 rounded-full bg-[#d4dde6] text-[#5c7a8c] text-sm"
                >
                  {t(category)}
                </span>
              ))}
            </div>
          </div>
        )}

        <div className="mb-5 space-y-3">
          <p className="font-medium text-[#3d4a56]">{t("Failure Mode Analysis")}</p>
          {(report.failureAnalysis?.length > 0
            ? report.failureAnalysis
            : report.failureTypes.map((type) => ({
                type,
                category: '',
                likelihood: 0,
                reason: '',
                recommendation: '',
              }))
          ).map((item, idx) => (
            <div key={idx} className="p-3 rounded-xl border border-[#e0c8c8] bg-[#f7f0f0]">
              <div className="flex justify-between gap-2">
                <span className="font-medium text-[#3d4a56]">{t(item.type)}</span>
                {item.likelihood ? (
                  <span className="text-xs text-[#b08989]">{item.likelihood}%</span>
                ) : null}
              </div>
              {item.reason ? <p className="text-sm text-[#7a8b9a] mt-1">{t(item.reason)}</p> : null}
              {item.recommendation ? (
                <p className="text-sm text-[#5c7a8c] mt-1">{t(item.recommendation)}</p>
              ) : null}
            </div>
          ))}
        </div>

        {(report.mechanical || report.printability) && (
          <div className="my-5"><RiskReportPanel loading={false} report={report.mechanical ?? null} printability={report.printability} failureTypes={report.failureTypes} failureCategories={report.failureCategories} failureReasons={report.failureReasons} /></div>
        )}
        {report.recommendations?.length > 0 && (
          <div className="mb-6 space-y-2">
            <p className="font-medium text-[#3d4a56]">{t("Recommendations")}</p>
            {report.recommendations.map((rec, idx) => (
              <div key={idx} className="flex gap-3 text-sm text-[#3d4a56]">
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[#7a9ab0] text-white text-xs">
                  {idx + 1}
                </span>
                <p className="pt-0.5">{t(rec)}</p>
              </div>
            ))}
          </div>
        )}

        <div className="pt-4 border-t border-[#d4dde6] space-y-3">
          <p className="font-medium text-[#3d4a56]">{t("本次预测是否准确")}</p>
          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              aria-pressed={report.feedback?.accuracy === 'accurate'}
              onClick={() =>
                onFeedback(report.id, { accuracy: 'accurate', actualCauses: [], submitted: true })
              }
              className={`min-h-[44px] min-w-[96px] px-5 rounded-lg font-medium cursor-pointer ${
                report.feedback?.accuracy === 'accurate'
                  ? 'bg-[#5c7a8c] text-white'
                  : 'bg-[#d4dde6] text-[#3d4a56]'
              }`}
            >{t("准确")}{' '}</button>
            <button
              type="button"
              aria-pressed={report.feedback?.accuracy === 'inaccurate'}
              onClick={() => onFeedback(report.id, { accuracy: 'inaccurate', submitted: false })}
              className={`min-h-[44px] min-w-[96px] px-5 rounded-lg font-medium cursor-pointer ${
                report.feedback?.accuracy === 'inaccurate'
                  ? 'bg-[#b08989] text-white'
                  : 'bg-[#f0e4e4] text-[#3d4a56]'
              }`}
            >{t("不准确")}{' '}</button>
          </div>

          {report.feedback?.accuracy === 'accurate' && report.feedback?.submitted && (
            <p className="text-sm text-[#5c7a8c]" role="status">{t("已记录：本次预测准确，感谢反馈。")}{' '}</p>
          )}

          {report.feedback?.accuracy === 'inaccurate' && (
            <div className="space-y-3">
              <p className="text-sm text-[#7a8b9a]">{t("实际上的打印失败原因（可多选）")}</p>
              <div className="flex flex-wrap gap-2">
                {ACTUAL_FAILURE_OPTIONS.map((option) => {
                  const selected = report.feedback?.actualCauses?.includes(option.id)
                  return (
                    <button
                      key={option.id}
                      type="button"
                      aria-pressed={!!selected}
                      onClick={() => {
                        const current = report.feedback?.actualCauses || []
                        const next = selected
                          ? current.filter((id) => id !== option.id)
                          : [...current, option.id]
                        onFeedback(report.id, { actualCauses: next, submitted: false })
                      }}
                      className={`min-h-[44px] px-3 rounded-full text-sm cursor-pointer ${
                        selected ? 'bg-[#b08989] text-white' : 'bg-[#e8eef2] text-[#3d4a56]'
                      }`}
                    >
                      {t(option.label)}
                    </button>
                  )
                })}
              </div>
              <button
                type="button"
                disabled={!report.feedback?.actualCauses?.length}
                onClick={() => onFeedback(report.id, { submitted: true })}
                className="min-h-[44px] px-6 rounded-lg bg-[#3d4a56] text-white font-medium disabled:opacity-40 cursor-pointer"
              >{t("提交")}{' '}</button>
            </div>
          )}
        </div>
      </article>
    </div>
  )
}
