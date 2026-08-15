'use client'

import { Upload, AlertCircle, CheckCircle2, Clock } from 'lucide-react'
import { useEffect, useState } from 'react'
import {
  AuthPanel,
  authHeaders,
  clearStoredAuth,
  loadStoredAuth,
} from '../components/AuthPanel'
import {
  RiskReportPanel,
  type MechanicalReport,
} from '../components/RiskReportPanel'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000'

type Material = 'pla' | 'abs' | 'petg'
type InfillPattern = 'grid' | 'honeycomb'

interface PrintParams {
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

const MATERIAL_PRESETS: Record<Material, Pick<PrintParams, 'nozzle_temperature' | 'bed_temperature' | 'fan_speed'>> = {
  pla: { nozzle_temperature: 210, bed_temperature: 60, fan_speed: 100 },
  abs: { nozzle_temperature: 240, bed_temperature: 90, fan_speed: 0 },
  petg: { nozzle_temperature: 235, bed_temperature: 80, fan_speed: 50 },
}

const DEFAULT_PRINT_PARAMS: PrintParams = {
  layer_height: 0.2,
  wall_thickness: 2,
  infill_density: 20,
  infill_pattern: 'grid',
  print_speed: 50,
  material: 'pla',
  ...MATERIAL_PRESETS.pla,
}

function detailMessage(detail: unknown, fallback: string): string {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map((item) => item?.msg || JSON.stringify(item)).join('; ')
  }
  return fallback
}

export default function Home() {
  const [token, setToken] = useState<string | null>(null)
  const [username, setUsername] = useState<string | null>(null)
  const [jobs, setJobs] = useState<any[]>([])
  const [reports, setReports] = useState<any[]>([])
  const [mechanical, setMechanical] = useState<MechanicalReport | null>(null)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [printParams, setPrintParams] = useState<PrintParams>(DEFAULT_PRINT_PARAMS)
  const [uploading, setUploading] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  useEffect(() => {
    const stored = loadStoredAuth()
    setToken(stored.token)
    setUsername(stored.username)
  }, [])

  const updatePrintParam = <K extends keyof PrintParams>(key: K, value: PrintParams[K]) => {
    setPrintParams((prev) => {
      const next = { ...prev, [key]: value }
      if (key === 'material') {
        Object.assign(next, MATERIAL_PRESETS[value as Material])
      }
      return next
    })
  }

  const handleLogout = () => {
    clearStoredAuth()
    setToken(null)
    setUsername(null)
  }

  const handleNewJob = async (e: React.FormEvent) => {
    e.preventDefault()
    setErrorMessage(null)

    if (!token) {
      setErrorMessage('Please log in before uploading.')
      return
    }

    if (!selectedFile) {
      setErrorMessage('Please select a file to upload.')
      return
    }

    setUploading(true)

    try {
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

      const report = {
        id: `RPT-${Date.now()}`,
        jobId: prediction.job_id,
        filename: uploadedFilename,
        riskScore: prediction.risk_score,
        status: prediction.status,
        failureTypes: prediction.failure_types,
        failureCategories: prediction.failure_categories || [],
        failureReasons: prediction.failure_reasons,
        recommendations: prediction.recommendations,
        mechanical: prediction.mechanical ?? null,
        printParams: { ...printParams },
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
  const showLegacyFallback =
    Boolean(latestReport) && !panelReport && !uploading

  const inputClass =
    'w-full px-3 py-2 border-2 border-gray-300 rounded-lg focus:outline-none focus:border-blue-500 transition text-sm'

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-cyan-50 py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-7xl mx-auto mb-12">
        <div className="text-center">
          <h1 className="text-5xl sm:text-6xl font-bold text-gray-900 mb-2">
            PrintGuard <span className="text-blue-600">AI</span>
          </h1>
          <p className="text-xl sm:text-2xl text-gray-600 mb-4">
            File-first 3D Printing Risk Prediction
          </p>
          <p className="text-lg text-gray-500 max-w-2xl mx-auto">
            Upload your STL or G-code file and configure print settings to get a personalized risk analysis.
          </p>
        </div>
        <div className="mx-auto mt-8 max-w-md">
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

      <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-2 gap-8">
        <div className="bg-white rounded-2xl shadow-lg p-8 border-2 border-blue-100">
          <div className="flex items-center gap-3 mb-6">
            <div className="p-3 bg-blue-100 rounded-lg">
              <Upload className="w-6 h-6 text-blue-600" />
            </div>
            <h2 className="text-2xl font-bold text-gray-900">New Print Job</h2>
          </div>

          {!token && (
            <div className="mb-6 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
              Log in or register above to upload files and run analysis.
            </div>
          )}

          <form onSubmit={handleNewJob} className="space-y-6">
            <div>
              <label htmlFor="file-upload" className="block text-sm font-medium text-gray-700 mb-2">
                Select a File
              </label>
              <input
                id="file-upload"
                type="file"
                accept=".stl,.gcode,.gco,.nc"
                onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
                className="w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-100 file:text-blue-700 hover:file:bg-blue-200"
                disabled={!token}
              />
              {selectedFile && (
                <p className="mt-2 text-sm text-gray-600">Selected file: {selectedFile.name}</p>
              )}
            </div>

            <div className="rounded-xl border-2 border-gray-200 p-5 space-y-4">
              <div>
                <h3 className="text-lg font-semibold text-gray-900">Print Settings</h3>
                <p className="text-sm text-gray-500 mt-1">
                  Configure the slicer parameters used for this prediction.
                </p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label htmlFor="material" className="block text-sm font-medium text-gray-700 mb-1">
                    Material
                  </label>
                  <select
                    id="material"
                    value={printParams.material}
                    onChange={(e) => updatePrintParam('material', e.target.value as Material)}
                    className={inputClass}
                    disabled={!token}
                  >
                    <option value="pla">PLA</option>
                    <option value="abs">ABS</option>
                    <option value="petg">PETG</option>
                  </select>
                </div>

                <div>
                  <label htmlFor="layer_height" className="block text-sm font-medium text-gray-700 mb-1">
                    Layer Height (mm)
                  </label>
                  <input
                    id="layer_height"
                    type="number"
                    step="0.05"
                    min="0.05"
                    max="1"
                    value={printParams.layer_height}
                    onChange={(e) => updatePrintParam('layer_height', parseFloat(e.target.value))}
                    className={inputClass}
                    disabled={!token}
                  />
                </div>

                <div>
                  <label htmlFor="wall_thickness" className="block text-sm font-medium text-gray-700 mb-1">
                    Wall Thickness (mm)
                  </label>
                  <input
                    id="wall_thickness"
                    type="number"
                    min="1"
                    max="12"
                    value={printParams.wall_thickness}
                    onChange={(e) => updatePrintParam('wall_thickness', parseInt(e.target.value, 10))}
                    className={inputClass}
                    disabled={!token}
                  />
                </div>

                <div>
                  <label htmlFor="infill_density" className="block text-sm font-medium text-gray-700 mb-1">
                    Infill Density (%)
                  </label>
                  <input
                    id="infill_density"
                    type="number"
                    min="0"
                    max="100"
                    value={printParams.infill_density}
                    onChange={(e) => updatePrintParam('infill_density', parseInt(e.target.value, 10))}
                    className={inputClass}
                    disabled={!token}
                  />
                </div>

                <div>
                  <label htmlFor="infill_pattern" className="block text-sm font-medium text-gray-700 mb-1">
                    Infill Pattern
                  </label>
                  <select
                    id="infill_pattern"
                    value={printParams.infill_pattern}
                    onChange={(e) => updatePrintParam('infill_pattern', e.target.value as InfillPattern)}
                    className={inputClass}
                    disabled={!token}
                  >
                    <option value="grid">Grid</option>
                    <option value="honeycomb">Honeycomb</option>
                  </select>
                </div>

                <div>
                  <label htmlFor="print_speed" className="block text-sm font-medium text-gray-700 mb-1">
                    Print Speed (mm/s)
                  </label>
                  <input
                    id="print_speed"
                    type="number"
                    min="1"
                    max="200"
                    value={printParams.print_speed}
                    onChange={(e) => updatePrintParam('print_speed', parseInt(e.target.value, 10))}
                    className={inputClass}
                    disabled={!token}
                  />
                </div>

                <div>
                  <label htmlFor="nozzle_temperature" className="block text-sm font-medium text-gray-700 mb-1">
                    Nozzle Temperature (°C)
                  </label>
                  <input
                    id="nozzle_temperature"
                    type="number"
                    min="150"
                    max="300"
                    value={printParams.nozzle_temperature}
                    onChange={(e) => updatePrintParam('nozzle_temperature', parseInt(e.target.value, 10))}
                    className={inputClass}
                    disabled={!token}
                  />
                </div>

                <div>
                  <label htmlFor="bed_temperature" className="block text-sm font-medium text-gray-700 mb-1">
                    Bed Temperature (°C)
                  </label>
                  <input
                    id="bed_temperature"
                    type="number"
                    min="0"
                    max="150"
                    value={printParams.bed_temperature}
                    onChange={(e) => updatePrintParam('bed_temperature', parseInt(e.target.value, 10))}
                    className={inputClass}
                    disabled={!token}
                  />
                </div>

                <div>
                  <label htmlFor="fan_speed" className="block text-sm font-medium text-gray-700 mb-1">
                    Fan Speed (%)
                  </label>
                  <input
                    id="fan_speed"
                    type="number"
                    min="0"
                    max="100"
                    value={printParams.fan_speed}
                    onChange={(e) => updatePrintParam('fan_speed', parseInt(e.target.value, 10))}
                    className={inputClass}
                    disabled={!token}
                  />
                </div>
              </div>
            </div>

            {errorMessage && (
              <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
                {errorMessage}
              </div>
            )}

            <button
              type="submit"
              disabled={!token || !selectedFile || uploading}
              className="w-full bg-gradient-to-r from-blue-600 to-cyan-600 text-white py-3 px-6 rounded-lg font-semibold hover:from-blue-700 hover:to-cyan-700 transition disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {uploading ? 'Analyzing...' : 'Submit Print Job'}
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
                    <p className="text-xs text-gray-500 mt-1">{latestReport.timestamp}</p>
                  </div>

                  {latestReport.printParams && (
                    <div className="p-4 bg-blue-50 rounded-lg">
                      <p className="font-semibold text-gray-900 mb-2">Print Settings Used</p>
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
                </>
              )}
            </div>
          )}

          <RiskReportPanel
            loading={uploading}
            report={panelReport}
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
