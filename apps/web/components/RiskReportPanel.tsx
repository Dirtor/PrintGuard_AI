'use client'

import { useEffect, useState } from 'react'

export type MechanicalDetail = {
  metric: string
  label: string
  value: number | null
  unit: string
  model: string
  r2: number | null
  status: 'ok' | 'unavailable'
}

export type MechanicalReport = {
  material: string
  summary: {
    confidence: number
    risk_level: 'low' | 'medium' | 'high'
    risk_points: string[]
  }
  details: MechanicalDetail[]
}

export type PrintabilityItem = {
  code: string
  label: string
}

export type PrintabilityReport = {
  verdict: 'print_directly' | 'modify_then_print' | 'not_recommended'
  verdict_label: string
  success: {
    likelihood: 'high' | 'medium' | 'low'
    likelihood_label: string
    estimate_low: number
    estimate_high: number
    confidence: 'high' | 'medium' | 'low'
    confidence_label: string
  }
  failure_reasons: PrintabilityItem[]
  actions: PrintabilityItem[]
}

const VERDICT_STYLE: Record<PrintabilityReport['verdict'], string> = {
  print_directly: 'border-green-200 bg-green-50 text-green-900',
  modify_then_print: 'border-amber-200 bg-amber-50 text-amber-950',
  not_recommended: 'border-red-200 bg-red-50 text-red-900',
}

const RISK_BADGE: Record<MechanicalReport['summary']['risk_level'], string> = {
  low: 'bg-green-100 text-green-800',
  medium: 'bg-amber-100 text-amber-800',
  high: 'bg-red-100 text-red-800',
}

const CONFIDENCE_BAR: Record<MechanicalReport['summary']['risk_level'], string> = {
  low: 'bg-green-500',
  medium: 'bg-amber-500',
  high: 'bg-red-500',
}

export function RiskReportPanel({
  loading,
  printability,
  report,
  failureTypes,
  failureCategories,
  failureReasons,
  legacyReasons,
}: {
  loading: boolean
  printability?: PrintabilityReport | null
  report: MechanicalReport | null
  failureTypes?: string[]
  failureCategories?: string[]
  failureReasons?: string[]
  /** Shown when predict response lacks `mechanical` */
  legacyReasons?: string[]
}) {
  const [open, setOpen] = useState(false)
  const [processOpen, setProcessOpen] = useState(false)

  useEffect(() => {
    const saved = sessionStorage.getItem('pg-detail-open')
    if (saved === '1') setOpen(true)
  }, [])

  useEffect(() => {
    sessionStorage.setItem('pg-detail-open', open ? '1' : '0')
  }, [open])

  if (loading) {
    return (
      <div className="space-y-4 animate-pulse">
        <div className="h-16 bg-gray-100 rounded-xl" />
        <div className="h-24 bg-gray-100 rounded-xl" />
        <div className="h-20 bg-gray-100 rounded-xl" />
        <div className="h-20 bg-gray-100 rounded-xl" />
      </div>
    )
  }

  const types = failureTypes ?? []
  const categories = failureCategories ?? []
  const reasons = failureReasons ?? legacyReasons ?? []
  const hasProcessSection = types.length > 0 || categories.length > 0 || reasons.length > 0
  const hasPrintability = Boolean(printability)

  if (!printability && !report && !hasProcessSection) {
    return (
      <div className="text-center py-12 text-gray-500">
        <p className="text-lg font-medium">No reports yet</p>
        <p className="text-sm mt-1 text-gray-400">
          Submit a print job to generate a risk analysis report
        </p>
      </div>
    )
  }

  if (!printability && !report && legacyReasons && legacyReasons.length > 0 && types.length === 0) {
    return (
      <ul className="space-y-2 text-sm text-gray-700 list-disc pl-5">
        {legacyReasons.map((reason) => (
          <li key={reason}>{reason}</li>
        ))}
      </ul>
    )
  }

  return (
    <div className="space-y-6">
      {printability && (
        <div className="space-y-5">
          <section className="space-y-2">
            <h3 className="text-sm font-semibold uppercase tracking-wide text-gray-500">
              能不能打印？
            </h3>
            <p
              className={`rounded-xl border-2 px-4 py-3 text-lg font-semibold ${VERDICT_STYLE[printability.verdict]}`}
            >
              {printability.verdict_label}
            </p>
          </section>

          <section className="space-y-2">
            <h3 className="text-sm font-semibold uppercase tracking-wide text-gray-500">
              成功可能性如何？
            </h3>
            <div className="rounded-xl border border-gray-200 bg-gray-50 px-4 py-3 space-y-1">
              <p className="text-base font-semibold text-gray-900">
                {printability.success.likelihood_label}
              </p>
              <p className="text-sm text-gray-700">
                研究估计区间：{printability.success.estimate_low}%–
                {printability.success.estimate_high}%
              </p>
              <p className="text-sm text-gray-700">
                置信度：{printability.success.confidence_label}
              </p>
            </div>
          </section>

          <section className="space-y-2">
            <h3 className="text-sm font-semibold uppercase tracking-wide text-gray-500">
              为什么可能失败？
            </h3>
            {printability.failure_reasons.length > 0 ? (
              <ul className="space-y-2">
                {printability.failure_reasons.map((item) => (
                  <li
                    key={item.code}
                    className="rounded-lg border border-red-100 bg-red-50 px-3 py-2 text-sm text-red-900"
                  >
                    {item.label}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-sm text-gray-600">
                当前配置未发现明显几何或机型风险
              </p>
            )}
          </section>

          <section className="space-y-2">
            <h3 className="text-sm font-semibold uppercase tracking-wide text-gray-500">
              应该怎么处理？
            </h3>
            {printability.actions.length > 0 ? (
              <ul className="space-y-2">
                {printability.actions.map((item) => (
                  <li
                    key={item.code}
                    className="rounded-lg border border-blue-100 bg-blue-50 px-3 py-2 text-sm text-blue-950"
                  >
                    {item.label}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-sm text-gray-600">
                按当前设置打印即可，建议仍观察首层
              </p>
            )}
          </section>
        </div>
      )}

      {report && (
        <section className="space-y-4 border-t-2 border-gray-200 pt-4">
          <h3 className="text-sm font-semibold uppercase tracking-wide text-gray-500">
            Mechanical estimate
          </h3>

          <div>
            <span
              className={`inline-flex px-3 py-1 rounded-full text-sm font-semibold ${RISK_BADGE[report.summary.risk_level]}`}
            >
              {report.summary.risk_level.toUpperCase()}
            </span>
            <div className="mt-4">
              <div className="flex justify-between text-sm text-gray-600 mb-1">
                <span>Model confidence</span>
                <span>{Math.round(report.summary.confidence * 100)}%</span>
              </div>
              <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                <div
                  className={`h-full transition-all ${CONFIDENCE_BAR[report.summary.risk_level]}`}
                  style={{ width: `${Math.round(report.summary.confidence * 100)}%` }}
                />
              </div>
            </div>
            <ul className="mt-4 space-y-2 text-sm text-gray-700 list-disc pl-5">
              {(report.summary.risk_points.length
                ? report.summary.risk_points
                : ['No major mechanical risk flags']
              ).map((p) => (
                <li key={p}>{p}</li>
              ))}
            </ul>
            <p className="mt-3 text-xs text-gray-400">Models auto-selected by material</p>
          </div>

          <div className="border-t border-gray-100 pt-4">
            <button
              type="button"
              className="w-full min-h-11 flex justify-between items-center text-left font-semibold text-gray-900 hover:text-blue-600 transition cursor-pointer"
              onClick={() => setOpen((v) => !v)}
              aria-expanded={open}
            >
              <span>Detailed mechanical report</span>
              <span aria-hidden className="text-blue-600 text-lg leading-none">
                {open ? '−' : '+'}
              </span>
            </button>
            {open && (
              <div className="mt-4 space-y-3">
                {report.details.map((d) => (
                  <div
                    key={d.metric}
                    className="flex justify-between gap-4 text-sm border-b border-gray-100 pb-2"
                  >
                    <div>
                      <div className="font-medium text-gray-900">{d.label}</div>
                      <div className="text-xs text-gray-500">
                        {d.model}
                        {d.r2 != null ? ` · R² ${d.r2.toFixed(3)}` : ''}
                      </div>
                    </div>
                    <div className="text-right font-semibold text-gray-900">
                      {d.status === 'ok' && d.value != null ? `${d.value} ${d.unit}` : 'N/A'}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </section>
      )}

      {hasProcessSection && hasPrintability && (
        <section className="border-t border-gray-200 pt-4">
          <button
            type="button"
            className="w-full min-h-11 flex justify-between items-center text-left font-semibold text-gray-900 hover:text-blue-600 transition cursor-pointer"
            onClick={() => setProcessOpen((v) => !v)}
            aria-expanded={processOpen}
          >
            <span>Process failure details</span>
            <span aria-hidden className="text-blue-600 text-lg leading-none">
              {processOpen ? '−' : '+'}
            </span>
          </button>
          {processOpen && (
            <div className="mt-4 space-y-3">
              {categories.length > 0 && (
                <div className="flex flex-wrap gap-2">
                  {categories.map((cat) => (
                    <span
                      key={cat}
                      className="inline-flex rounded-full border border-amber-200 bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-900"
                    >
                      {cat}
                    </span>
                  ))}
                </div>
              )}
              {types.length > 0 ? (
                <ul className="space-y-2">
                  {types.map((type) => (
                    <li
                      key={type}
                      className="rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-sm text-gray-800"
                    >
                      {type}
                    </li>
                  ))}
                </ul>
              ) : null}
              {reasons.length > 0 && (
                <ul className="space-y-1.5 text-sm text-gray-700 list-disc pl-5">
                  {reasons.map((reason) => (
                    <li key={reason}>{reason}</li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </section>
      )}

      {hasProcessSection && !hasPrintability && (
        <section className="space-y-3">
          <h3 className="text-sm font-semibold uppercase tracking-wide text-gray-500">
            Print failure risk
          </h3>
          {categories.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {categories.map((cat) => (
                <span
                  key={cat}
                  className="inline-flex rounded-full border border-amber-200 bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-900"
                >
                  {cat}
                </span>
              ))}
            </div>
          )}
          {types.length > 0 ? (
            <ul className="space-y-2">
              {types.map((type) => (
                <li
                  key={type}
                  className="rounded-lg border border-red-100 bg-red-50 px-3 py-2 text-sm font-medium text-red-900"
                >
                  {type}
                </li>
              ))}
            </ul>
          ) : (
            <p className="rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-sm text-gray-600">
              No print-failure types flagged
            </p>
          )}
          {reasons.length > 0 && (
            <div>
              <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-gray-500">
                Why
              </p>
              <ul className="space-y-1.5 text-sm text-gray-700 list-disc pl-5">
                {reasons.map((reason) => (
                  <li key={reason}>{reason}</li>
                ))}
              </ul>
            </div>
          )}
        </section>
      )}
    </div>
  )
}
