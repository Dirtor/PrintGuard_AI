export interface EffectivePrintParams {
  material: string
  layer_height: number
  wall_thickness: number
  infill_density: number
  infill_pattern: string
  nozzle_temperature: number
  bed_temperature: number
  print_speed: number
  fan_speed: number
}

export interface FailureAnalysisItem {
  type: string
  type_id: string
  category: string
  likelihood: number
  reason: string
  recommendation: string
}

export interface MechanicalDetail {
  metric: string
  label: string
  value: number | null
  unit: string
  model: string
  r2: number | null
  status: 'ok' | 'experimental' | 'unavailable'
}

export interface MechanicalReport {
  experimental: true
  material: string
  summary: {
    confidence: number
    evidence_quality: string
    risk_level: 'low' | 'medium' | 'high'
    risk_points: string[]
  }
  details: MechanicalDetail[]
}

export interface RiskReport {
  id: string
  jobId: string
  filename: string
  timestamp: string
  riskScore: number
  status: string
  failureTypes: string[]
  failureCategories: string[]
  failureAnalysis: FailureAnalysisItem[]
  failureReasons: string[]
  recommendations: string[]
  parameterSource: 'gcode+defaults' | 'gcode+user_overrides' | 'user' | 'unknown'
  defaultedParameters: string[]
  effectivePrintParams: EffectivePrintParams
  mechanical: MechanicalReport | null
}

const PARAMETER_LABELS: Record<keyof EffectivePrintParams, string> = {
  material: 'Material',
  layer_height: 'Layer height',
  wall_thickness: 'Wall thickness',
  infill_density: 'Infill density',
  infill_pattern: 'Infill pattern',
  nozzle_temperature: 'Nozzle temperature',
  bed_temperature: 'Bed temperature',
  print_speed: 'Print speed',
  fan_speed: 'Fan speed',
}

const SOURCE_LABELS: Record<RiskReport['parameterSource'], string> = {
  'gcode+defaults': 'G-code metadata + defaults',
  'gcode+user_overrides': 'G-code metadata + user overrides',
  user: 'User-provided settings',
  unknown: 'Unknown source',
}

const EFFECTIVE_SETTINGS: Array<{
  key: keyof EffectivePrintParams
  format: (value: EffectivePrintParams[keyof EffectivePrintParams]) => string
}> = [
  { key: 'material', format: (value) => String(value).toUpperCase() },
  { key: 'layer_height', format: (value) => `${value} mm` },
  { key: 'wall_thickness', format: (value) => `${value} mm` },
  { key: 'infill_density', format: (value) => `${value}%` },
  { key: 'infill_pattern', format: (value) => String(value) },
  { key: 'nozzle_temperature', format: (value) => `${value} °C` },
  { key: 'bed_temperature', format: (value) => `${value} °C` },
  { key: 'print_speed', format: (value) => `${value} mm/s` },
  { key: 'fan_speed', format: (value) => `${value}%` },
]

function parameterLabel(parameter: string): string {
  if (parameter in PARAMETER_LABELS) {
    return PARAMETER_LABELS[parameter as keyof EffectivePrintParams]
  }
  return parameter.replaceAll('_', ' ')
}

function defaultedParameterLabel(parameter: string): string {
  const label = parameterLabel(parameter)
  return label.charAt(0).toLowerCase() + label.slice(1)
}

function evidenceLabel(evidenceQuality: string): string {
  if (evidenceQuality === 'insufficient') return 'Insufficient validation evidence'
  if (evidenceQuality === 'limited') return 'Limited validation evidence'
  return `${parameterLabel(evidenceQuality)} validation evidence`
}

export function RiskReportPanel({ report }: { report: RiskReport }) {
  const headingId = `risk-report-${report.id}`

  return (
    <article aria-labelledby={headingId} aria-live="polite" className="space-y-6 rounded-2xl border-2 border-blue-100 bg-white p-6 shadow-lg">
      <header className="border-b border-blue-100 pb-5">
        <p className="text-sm font-medium text-blue-700">{report.filename}</p>
        <h2 id={headingId} className="mt-1 text-2xl font-bold text-gray-900">
          Overall Risk Score
        </h2>
        <div className="mt-3 flex flex-wrap items-baseline gap-3">
          <p className="text-4xl font-bold text-blue-700">{report.riskScore}%</p>
          <p className="rounded-full bg-cyan-100 px-3 py-1 text-sm font-semibold text-cyan-900">{report.status}</p>
        </div>
      </header>

      <section aria-labelledby={`${headingId}-reasons`}>
        <h3 id={`${headingId}-reasons`} className="text-lg font-semibold text-gray-900">Why this risk was assigned</h3>
        {report.failureReasons.length > 0 ? (
          <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-gray-700">
            {report.failureReasons.map((reason) => <li key={reason}>{reason}</li>)}
          </ul>
        ) : (
          <p className="mt-2 text-sm text-gray-600">No specific failure reasons were returned.</p>
        )}
      </section>

      {(report.failureAnalysis.length > 0 || report.failureTypes.length > 0) && (
        <section aria-labelledby={`${headingId}-modes`}>
          <h3 id={`${headingId}-modes`} className="text-lg font-semibold text-gray-900">Failure modes considered</h3>
          <div className="mt-3 space-y-3">
            {(report.failureAnalysis.length > 0
              ? report.failureAnalysis
              : report.failureTypes.map((type) => ({
                  type,
                  type_id: type,
                  category: '',
                  likelihood: 0,
                  reason: '',
                  recommendation: '',
                }))).map((item) => (
              <div key={item.type_id} className="rounded-lg border border-amber-100 bg-amber-50 p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="font-medium text-gray-900">{item.type}</p>
                  {item.likelihood > 0 && <span className="text-xs font-semibold text-amber-800">Model score: {item.likelihood}%</span>}
                </div>
                {item.category && <p className="mt-1 text-xs font-medium text-amber-800">{item.category}</p>}
                {item.reason && <p className="mt-2 text-sm text-gray-700">{item.reason}</p>}
              </div>
            ))}
          </div>
        </section>
      )}

      {report.recommendations.length > 0 && (
        <section aria-labelledby={`${headingId}-recommendations`}>
          <h3 id={`${headingId}-recommendations`} className="text-lg font-semibold text-gray-900">Recommended checks</h3>
          <ol className="mt-3 list-decimal space-y-2 pl-5 text-sm text-gray-700">
            {report.recommendations.map((recommendation) => <li key={recommendation}>{recommendation}</li>)}
          </ol>
        </section>
      )}

      <section aria-labelledby={`${headingId}-settings`} className="rounded-xl bg-blue-50 p-4">
        <h3 id={`${headingId}-settings`} className="text-lg font-semibold text-gray-900">Effective print settings</h3>
        <p className="mt-1 text-sm text-blue-800">
          Source: <span>{SOURCE_LABELS[report.parameterSource]}</span>
        </p>
        {report.defaultedParameters.length > 0 && (
          <p className="mt-1 text-sm text-gray-600">
            Defaults used: {report.defaultedParameters.map(defaultedParameterLabel).join(', ')}
          </p>
        )}
        <dl className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {EFFECTIVE_SETTINGS.map(({ key, format }) => (
            <div key={key} className="rounded-lg border border-blue-100 bg-white px-3 py-2">
              <dt className="text-xs font-medium text-gray-500">{PARAMETER_LABELS[key]}</dt>
              <dd className="mt-1 text-sm font-semibold text-gray-900">{format(report.effectivePrintParams[key])}</dd>
            </div>
          ))}
        </dl>
      </section>

      {report.mechanical && (
        <details className="rounded-xl border border-cyan-200 bg-cyan-50/50">
          <summary className="cursor-pointer px-4 py-3 text-gray-900 focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-500">
            <span className="font-semibold">Mechanical Estimate</span>
            <span className="ml-2 rounded-full bg-blue-100 px-2 py-0.5 text-xs font-semibold text-blue-800">Experimental</span>
            <span className="mt-1 block text-xs font-normal text-gray-600">
              Research estimate only — not a certified material test or performance guarantee.
            </span>
          </summary>
          <div className="space-y-4 border-t border-cyan-200 px-4 py-4">
            <p className="text-sm font-semibold text-amber-800">{evidenceLabel(report.mechanical.summary.evidence_quality)}</p>
            {report.mechanical.summary.risk_points.length > 0 && (
              <ul className="list-disc space-y-1 pl-5 text-sm text-gray-700">
                {report.mechanical.summary.risk_points.map((point) => <li key={point}>{point}</li>)}
              </ul>
            )}
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <caption className="sr-only">Experimental mechanical model estimates</caption>
                <thead className="text-xs uppercase text-gray-500">
                  <tr>
                    <th scope="col" className="pb-2 pr-4">Metric</th>
                    <th scope="col" className="pb-2 pr-4">Estimate</th>
                    <th scope="col" className="pb-2">Validation</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-cyan-100">
                  {report.mechanical.details.map((detail) => (
                    <tr key={detail.metric}>
                      <th scope="row" className="py-3 pr-4 font-medium text-gray-900">{detail.label}</th>
                      <td className="py-3 pr-4 text-gray-700">
                        {detail.value === null ? 'Unavailable' : `${detail.value} ${detail.unit}`}
                      </td>
                      <td className="py-3 text-gray-600">
                        <span className="block">Status: {detail.status}</span>
                        <span className="block">R²: {detail.r2 === null ? 'unavailable' : detail.r2}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </details>
      )}
    </article>
  )
}
