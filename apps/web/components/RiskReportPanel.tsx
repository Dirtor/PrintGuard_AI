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
  report,
  legacyReasons,
}: {
  loading: boolean
  report: MechanicalReport | null
  /** Shown when predict response lacks `mechanical` */
  legacyReasons?: string[]
}) {
  const [open, setOpen] = useState(false)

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
        <div className="h-8 w-24 bg-blue-100 rounded-full" />
        <div className="h-2 bg-gray-100 rounded-full" />
        <div className="h-20 bg-gray-100 rounded-xl" />
        <div className="h-10 bg-gray-100 rounded-xl" />
      </div>
    )
  }

  if (!report) {
    if (legacyReasons && legacyReasons.length > 0) {
      return (
        <ul className="space-y-2 text-sm text-gray-700 list-disc pl-5">
          {legacyReasons.map((reason) => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
      )
    }

    return (
      <div className="text-center py-12 text-gray-500">
        <p className="text-lg font-medium">No reports yet</p>
        <p className="text-sm mt-1 text-gray-400">
          Submit a print job to generate a risk analysis report
        </p>
      </div>
    )
  }

  const { summary, details } = report
  const confidencePct = Math.round(summary.confidence * 100)

  return (
    <div className="space-y-6">
      <div>
        <span
          className={`inline-flex px-3 py-1 rounded-full text-sm font-semibold ${RISK_BADGE[summary.risk_level]}`}
        >
          {summary.risk_level.toUpperCase()}
        </span>
        <div className="mt-4">
          <div className="flex justify-between text-sm text-gray-600 mb-1">
            <span>Confidence</span>
            <span>{confidencePct}%</span>
          </div>
          <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
            <div
              className={`h-full transition-all ${CONFIDENCE_BAR[summary.risk_level]}`}
              style={{ width: `${confidencePct}%` }}
            />
          </div>
        </div>
        <ul className="mt-4 space-y-2 text-sm text-gray-700 list-disc pl-5">
          {(summary.risk_points.length
            ? summary.risk_points
            : ['No major mechanical risk flags']
          ).map((p) => (
            <li key={p}>{p}</li>
          ))}
        </ul>
        <p className="mt-3 text-xs text-gray-400">Models auto-selected by material</p>
      </div>

      <div className="border-t-2 border-gray-200 pt-4">
        <button
          type="button"
          className="w-full flex justify-between items-center text-left font-semibold text-gray-900 hover:text-blue-600 transition"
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
            {details.map((d) => (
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
    </div>
  )
}
