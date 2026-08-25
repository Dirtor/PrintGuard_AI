'use client'

import { Upload, AlertCircle, CheckCircle2, Clock } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import {
  AuthPanel,
  authHeaders,
  clearStoredAuth,
  loadStoredAuth,
} from '../components/AuthPanel'
import {
  RiskReportPanel,
  type MechanicalReport,
  type PrintabilityReport,
} from '../components/RiskReportPanel'
import { API_BASE_URL } from '../lib/apiBase'

type Material = 'pla' | 'abs' | 'petg'

interface PrinterSummary {
  id: string
  brand?: string | null
  manufacturer?: string | null
  model?: string | null
  series?: string | null
  display_name: string
  build_volume_x?: number | null
  build_volume_y?: number | null
  build_volume_z?: number | null
  supported_materials: string[]
  enclosure?: boolean | null
  recommended_print_speed?: number | null
  verified?: boolean
}

interface PrintParams {
  layer_height: number
  wall_thickness: number
  infill_density: number
  infill_pattern: string
  nozzle_temperature: number
  bed_temperature: number
  print_speed: number
  material: Material
  fan_speed: number
}

const ANALYSIS_MATERIALS: Material[] = ['pla', 'abs', 'petg']

function detailMessage(detail: unknown, fallback: string): string {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map((item) => item?.msg || JSON.stringify(item)).join('; ')
  }
  return fallback
}

function pickDefaultMaterial(printer: PrinterSummary | undefined): Material {
  const supported = (printer?.supported_materials || []).map((m) => m.toLowerCase())
  for (const m of ANALYSIS_MATERIALS) {
    if (supported.includes(m)) return m
  }
  return 'pla'
}

export default function Home() {
  const [token, setToken] = useState<string | null>(null)
  const [username, setUsername] = useState<string | null>(null)
  const [authReady, setAuthReady] = useState(false)
  const [printers, setPrinters] = useState<PrinterSummary[]>([])
  const [printersLoading, setPrintersLoading] = useState(false)
  const [printerId, setPrinterId] = useState('')
  const [material, setMaterial] = useState<Material>('pla')
  const [jobs, setJobs] = useState<any[]>([])
  const [reports, setReports] = useState<any[]>([])
  const [mechanical, setMechanical] = useState<MechanicalReport | null>(null)
  const [printability, setPrintability] = useState<PrintabilityReport | null>(null)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [resolveWarnings, setResolveWarnings] = useState<string[]>([])

  useEffect(() => {
    const stored = loadStoredAuth()
    setToken(stored.token)
    setUsername(stored.username)
    setAuthReady(true)
  }, [])

  useEffect(() => {
    if (!token) return
    let cancelled = false
    setPrintersLoading(true)
    fetch(`${API_BASE_URL}/printers/`)
      .then(async (res) => {
        if (!res.ok) throw new Error('Failed to load printer list')
        return res.json()
      })
      .then((data: PrinterSummary[]) => {
        if (cancelled) return
        setPrinters(data)
        const first = data[0]
        if (first) {
          setPrinterId(first.id)
          setMaterial(pickDefaultMaterial(first))
        }
      })
      .catch((err: Error) => {
        if (!cancelled) setErrorMessage(err.message || 'Failed to load printers')
      })
      .finally(() => {
        if (!cancelled) setPrintersLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [token])

  const selectedPrinter = useMemo(
    () => printers.find((p) => p.id === printerId),
    [printers, printerId]
  )

  const materialOptions = useMemo(() => {
    const recommended = new Set(
      (selectedPrinter?.supported_materials || []).map((m) => m.toLowerCase())
    )
    return ANALYSIS_MATERIALS.map((m) => ({
      value: m,
      recommended: recommended.has(m),
    }))
  }, [selectedPrinter])

  const handleLogout = () => {
    clearStoredAuth()
    setToken(null)
    setUsername(null)
    setJobs([])
    setReports([])
    setMechanical(null)
    setPrintability(null)
    setSelectedFile(null)
    setErrorMessage(null)
    setResolveWarnings([])
    setPrinterId('')
  }

  if (!authReady) {
    return (
      <main className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-cyan-50 flex items-center justify-center">
        <p className="text-sm text-gray-500">Loading…</p>
      </main>
    )
  }

  if (!token) {
    return (
      <main className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-cyan-50 py-12 px-4 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-md">
          <div className="mb-10 text-center">
            <h1 className="text-5xl sm:text-6xl font-bold text-gray-900 mb-2">
              PrintGuard <span className="text-blue-600">AI</span>
            </h1>
            <p className="text-xl text-gray-600 mb-3">
              File-first 3D Printing Risk Prediction
            </p>
            <p className="text-base text-gray-500">
              Sign in to upload files and run print risk analysis.
            </p>
          </div>
          <AuthPanel
            token={token}
            username={username}
            onAuth={(nextToken, nextUsername) => {
              setToken(nextToken)
              setUsername(nextUsername)
              setErrorMessage(null)
            }}
            onLogout={handleLogout}
          />
        </div>
      </main>
    )
  }

  const handleNewJob = async (e: React.FormEvent) => {
    e.preventDefault()
    setErrorMessage(null)
    setResolveWarnings([])

    if (!token) {
      setErrorMessage('Please log in before uploading.')
      return
    }
    if (!printerId) {
      setErrorMessage('Please select a printer model.')
      return
    }
    if (!selectedFile) {
      setErrorMessage('Please select a file to upload.')
      return
    }

    setUploading(true)

    try {
      const resolveResponse = await fetch(`${API_BASE_URL}/printers/resolve`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...authHeaders(token),
        },
        body: JSON.stringify({ printer_id: printerId, material }),
      })

      if (resolveResponse.status === 401) {
        handleLogout()
        throw new Error('Session expired. Please log in again.')
      }
      if (!resolveResponse.ok) {
        const error = await resolveResponse.json().catch(() => ({}))
        throw new Error(detailMessage(error.detail, 'Failed to resolve printer settings'))
      }

      const resolved = await resolveResponse.json()
      const printParams = resolved.print_params as PrintParams
      const warnings: string[] = resolved.warnings || []
      setResolveWarnings(warnings)

      const formData = new FormData()
      formData.append('file', selectedFile)

      const response = await fetch(`${API_BASE_URL}/upload/`, {
        method: 'POST',
        headers: authHeaders(token),
        body: formData,
      })

      if (response.status === 401) {
        handleLogout()
        throw new Error('Session expired. Please log in again.')
      }
      if (!response.ok) {
        const error = await response.json()
        throw new Error(detailMessage(error.detail, 'Upload failed'))
      }

      const data = await response.json()
      const uploadedFilename = data.filename || selectedFile.name
      const savedPath = data.saved_path

      const predictResponse = await fetch(`${API_BASE_URL}/predict/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...authHeaders(token),
        },
        body: JSON.stringify({
          file_path: savedPath,
          file_name: uploadedFilename,
          print_params: printParams,
          printer_context: selectedPrinter
            ? {
                printer_id: selectedPrinter.id,
                display_name: selectedPrinter.display_name,
                build_volume_x: selectedPrinter.build_volume_x,
                build_volume_y: selectedPrinter.build_volume_y,
                build_volume_z: selectedPrinter.build_volume_z,
                supported_materials: selectedPrinter.supported_materials,
                enclosure: selectedPrinter.enclosure ?? null,
              }
            : undefined,
        }),
      })

      if (predictResponse.status === 401) {
        handleLogout()
        throw new Error('Session expired. Please log in again.')
      }
      if (!predictResponse.ok) {
        const predictError = await predictResponse.json()
        throw new Error(detailMessage(predictError.detail, 'Prediction failed'))
      }

      const prediction = await predictResponse.json()
      const newJob = {
        id: prediction.job_id,
        filename: uploadedFilename,
        status: 'completed',
        uploadedAt: new Date().toLocaleString(),
        progress: 100,
      }

      setJobs([newJob, ...jobs])
      setSelectedFile(null)
      setMechanical(prediction.mechanical ?? null)
      setPrintability(prediction.printability ?? null)

      const report = {
        id: `RPT-${Date.now()}`,
        jobId: prediction.job_id,
        filename: uploadedFilename,
        printerName: selectedPrinter?.display_name || printerId,
        riskScore: prediction.risk_score,
        status: prediction.status,
        failureTypes: prediction.failure_types,
        failureCategories: prediction.failure_categories || [],
        failureReasons: prediction.failure_reasons,
        recommendations: prediction.recommendations,
        printability: prediction.printability ?? null,
        mechanical: prediction.mechanical ?? null,
        printParams: { ...printParams },
        warnings,
        timestamp: new Date().toLocaleString(),
      }
      setReports((prev) => [report, ...prev])
    } catch (error: any) {
      setErrorMessage(error.message || 'Upload failed')
    } finally {
      setUploading(false)
    }
  }

  const latestReport = reports[0] ?? null
  const panelReport: MechanicalReport | null =
    mechanical ?? latestReport?.mechanical ?? null
  const panelPrintability: PrintabilityReport | null =
    printability ?? latestReport?.printability ?? null
  const showLegacyFallback =
    Boolean(latestReport) && !panelReport && !panelPrintability && !uploading

  const inputClass =
    'w-full px-3 py-2 border-2 border-gray-300 rounded-lg focus:outline-none focus:border-blue-500 transition text-sm'

  const buildVolume =
    selectedPrinter?.build_volume_x &&
    selectedPrinter?.build_volume_y &&
    selectedPrinter?.build_volume_z
      ? `${selectedPrinter.build_volume_x} × ${selectedPrinter.build_volume_y} × ${selectedPrinter.build_volume_z} mm`
      : null

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-cyan-50 py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-7xl mx-auto mb-12">
        <div className="mb-6 flex justify-end">
          <div className="w-full max-w-md">
            <AuthPanel
              token={token}
              username={username}
              onAuth={(nextToken, nextUsername) => {
                setToken(nextToken)
                setUsername(nextUsername)
                setErrorMessage(null)
              }}
              onLogout={handleLogout}
            />
          </div>
        </div>
        <div className="text-center">
          <h1 className="text-5xl sm:text-6xl font-bold text-gray-900 mb-2">
            PrintGuard <span className="text-blue-600">AI</span>
          </h1>
          <p className="text-xl sm:text-2xl text-gray-600 mb-4">
            File-first 3D Printing Risk Prediction
          </p>
          <p className="text-lg text-gray-500 max-w-2xl mx-auto">
            Choose your printer, pick a material, upload an STL or G-code — we fill print settings from the machine archive.
          </p>
        </div>
      </div>

      <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-2 gap-8">
        <div className="bg-white rounded-2xl shadow-lg p-8 border-2 border-blue-100">
          <div className="flex items-center gap-3 mb-6">
            <div className="p-3 bg-blue-100 rounded-lg">
              <Upload className="w-6 h-6 text-blue-600" />
            </div>
            <h2 className="text-2xl font-bold text-gray-900">New Print Job</h2>
          </div>

          <form onSubmit={handleNewJob} className="space-y-6">
            <div>
              <label htmlFor="printer" className="block text-sm font-medium text-gray-700 mb-2">
                Printer model
              </label>
              <select
                id="printer"
                value={printerId}
                onChange={(e) => {
                  const nextId = e.target.value
                  setPrinterId(nextId)
                  const nextPrinter = printers.find((p) => p.id === nextId)
                  setMaterial(pickDefaultMaterial(nextPrinter))
                  setResolveWarnings([])
                }}
                className={inputClass}
                disabled={printersLoading || printers.length === 0}
                required
              >
                {printersLoading && <option value="">Loading printers…</option>}
                {!printersLoading && printers.length === 0 && (
                  <option value="">No printers available</option>
                )}
                {printers.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.display_name}
                    {p.verified ? ' ✓' : ''}
                  </option>
                ))}
              </select>
              {selectedPrinter && (
                <p className="mt-2 text-sm text-gray-500">
                  {buildVolume ? `Build volume ${buildVolume}` : null}
                  {buildVolume && selectedPrinter.enclosure != null ? ' · ' : null}
                  {selectedPrinter.enclosure != null
                    ? selectedPrinter.enclosure
                      ? 'Enclosed'
                      : 'Open frame'
                    : null}
                  {selectedPrinter.recommended_print_speed
                    ? ` · ~${selectedPrinter.recommended_print_speed} mm/s`
                    : null}
                </p>
              )}
            </div>

            <div>
              <label htmlFor="material" className="block text-sm font-medium text-gray-700 mb-2">
                Material
              </label>
              <select
                id="material"
                value={material}
                onChange={(e) => {
                  setMaterial(e.target.value as Material)
                  setResolveWarnings([])
                }}
                className={inputClass}
              >
                {materialOptions.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.value.toUpperCase()}
                    {opt.recommended ? '' : ' (not recommended for this printer)'}
                  </option>
                ))}
              </select>
              <p className="mt-2 text-sm text-gray-500">
                Temperatures, speed, and fan are auto-filled from the printer profile.
              </p>
            </div>

            <div>
              <label htmlFor="file-upload" className="block text-sm font-medium text-gray-700 mb-2">
                Upload file
              </label>
              <input
                id="file-upload"
                type="file"
                accept=".stl,.gcode,.gco,.nc"
                onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
                className="w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-100 file:text-blue-700 hover:file:bg-blue-200"
              />
              {selectedFile && (
                <p className="mt-2 text-sm text-gray-600">Selected: {selectedFile.name}</p>
              )}
            </div>

            {resolveWarnings.length > 0 && (
              <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900 space-y-1">
                {resolveWarnings.map((w) => (
                  <p key={w}>{w}</p>
                ))}
              </div>
            )}

            {errorMessage && (
              <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
                {errorMessage}
              </div>
            )}

            <button
              type="submit"
              disabled={!printerId || !selectedFile || uploading || printersLoading}
              className="w-full bg-gradient-to-r from-blue-600 to-cyan-600 text-white py-3 px-6 rounded-lg font-semibold hover:from-blue-700 hover:to-cyan-700 transition disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {uploading ? 'Analyzing...' : 'Analyze print'}
            </button>
          </form>

          {jobs.length > 0 && (
            <div className="mt-8 pt-8 border-t-2 border-gray-200">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Recent Jobs</h3>
              <div className="space-y-3">
                {jobs.slice(0, 3).map((job) => (
                  <div
                    key={job.id}
                    className="flex items-center justify-between p-4 bg-gray-50 rounded-lg"
                  >
                    <div className="flex-1">
                      <p className="font-medium text-gray-900">{job.filename}</p>
                      <p className="text-sm text-gray-500">{job.uploadedAt}</p>
                    </div>
                    {job.status === 'processing' ? (
                      <div className="flex items-center gap-2">
                        <Clock className="w-5 h-5 text-blue-500 animate-spin" />
                        <span className="text-sm font-medium text-blue-600">{job.progress}%</span>
                      </div>
                    ) : (
                      <CheckCircle2 className="w-6 h-6 text-green-500" />
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="bg-white rounded-2xl shadow-lg p-8 border-2 border-amber-100">
          <div className="flex items-center gap-3 mb-6">
            <div className="p-3 bg-amber-100 rounded-lg">
              <AlertCircle className="w-6 h-6 text-amber-600" />
            </div>
            <h2 className="text-2xl font-bold text-gray-900">Risk Report</h2>
          </div>

          {(latestReport || uploading) && (
            <div className="space-y-4 mb-6">
              {latestReport && (
                <>
                  <div className="p-4 bg-gray-50 rounded-lg">
                    <p className="text-sm text-gray-600">File</p>
                    <p className="font-semibold text-gray-900">{latestReport.filename}</p>
                    {latestReport.printerName && (
                      <p className="text-sm text-gray-600 mt-1">
                        Printer: {latestReport.printerName}
                      </p>
                    )}
                    <p className="text-xs text-gray-500 mt-1">{latestReport.timestamp}</p>
                  </div>

                  {latestReport.printParams && (
                    <div className="p-4 bg-blue-50 rounded-lg">
                      <p className="font-semibold text-gray-900 mb-2">Auto-filled settings</p>
                      <div className="grid grid-cols-2 gap-x-4 gap-y-1 text-sm text-gray-700">
                        <span>Material: {String(latestReport.printParams.material).toUpperCase()}</span>
                        <span>Layer: {latestReport.printParams.layer_height} mm</span>
                        <span>Speed: {latestReport.printParams.print_speed} mm/s</span>
                        <span>Infill: {latestReport.printParams.infill_density}%</span>
                        <span>Nozzle: {latestReport.printParams.nozzle_temperature}°C</span>
                        <span>Bed: {latestReport.printParams.bed_temperature}°C</span>
                      </div>
                    </div>
                  )}

                  {latestReport.warnings?.length > 0 && (
                    <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900 space-y-1">
                      {latestReport.warnings.map((w: string) => (
                        <p key={w}>{w}</p>
                      ))}
                    </div>
                  )}
                </>
              )}
            </div>
          )}

          <RiskReportPanel
            loading={uploading}
            printability={panelPrintability}
            report={panelReport}
            failureTypes={latestReport?.failureTypes || []}
            failureCategories={latestReport?.failureCategories || []}
            failureReasons={latestReport?.failureReasons || []}
            legacyReasons={
              showLegacyFallback ? latestReport?.failureReasons : undefined
            }
          />

          {reports.length > 1 && (
            <div className="pt-6 mt-6 border-t-2 border-gray-200">
              <p className="text-sm font-semibold text-gray-600 mb-3">Report History</p>
              <div className="space-y-2">
                {reports.slice(1, 3).map((report) => (
                  <div
                    key={report.id}
                    className="flex items-center justify-between p-3 bg-gray-50 rounded text-sm"
                  >
                    <span className="text-gray-700">{report.filename}</span>
                    <span className="text-gray-500">{report.timestamp}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      <footer className="max-w-7xl mx-auto mt-16 pt-8 border-t border-gray-200">
        <p className="text-center text-gray-500 text-sm">
          PrintGuard AI - Intelligent 3D Printing Risk Prediction • v0.1.0
        </p>
      </footer>
    </main>
  )
}
