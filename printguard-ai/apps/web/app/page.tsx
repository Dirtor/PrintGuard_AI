'use client'

import { Upload, AlertCircle, CheckCircle2, Clock } from 'lucide-react'
import { useState } from 'react'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000'

type Material = 'pla' | 'abs'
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

export default function Home() {
  const [jobs, setJobs] = useState<any[]>([])
  const [reports, setReports] = useState<any[]>([])
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [printParams, setPrintParams] = useState<PrintParams>(DEFAULT_PRINT_PARAMS)
  const [uploading, setUploading] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  const updatePrintParam = <K extends keyof PrintParams>(key: K, value: PrintParams[K]) => {
    setPrintParams((prev) => {
      const next = { ...prev, [key]: value }
      if (key === 'material') {
        Object.assign(next, MATERIAL_PRESETS[value as Material])
      }
      return next
    })
  }

  const handleNewJob = async (e: React.FormEvent) => {
    e.preventDefault()
    setErrorMessage(null)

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
        body: formData,
      })

      if (!response.ok) {
        const error = await response.json()
        throw new Error(error.detail || 'Upload failed')
      }

      const data = await response.json()
      const uploadedFilename = data.filename || selectedFile.name
      const savedPath = data.saved_path

      const predictResponse = await fetch(`${API_BASE_URL}/predict/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          file_path: savedPath,
          file_name: uploadedFilename,
          print_params: printParams,
        }),
      })

      if (!predictResponse.ok) {
        const predictError = await predictResponse.json()
        throw new Error(predictError.detail || 'Prediction failed')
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

      const report = {
        id: `RPT-${Date.now()}`,
        jobId: prediction.job_id,
        filename: uploadedFilename,
        riskScore: prediction.risk_score,
        status: prediction.status,
        failureTypes: prediction.failure_types,
        failureCategories: prediction.failure_categories || [],
        failureAnalysis: prediction.failure_analysis || [],
        failureReasons: prediction.failure_reasons,
        recommendations: prediction.recommendations,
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
              <label htmlFor="file-upload" className="block text-sm font-medium text-gray-700 mb-2">
                Select a File
              </label>
              <input
                id="file-upload"
                type="file"
                accept=".stl,.gcode,.gco,.nc"
                onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
                className="w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-100 file:text-blue-700 hover:file:bg-blue-200"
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
                  >
                    <option value="pla">PLA</option>
                    <option value="abs">ABS</option>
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
                    max="10"
                    value={printParams.wall_thickness}
                    onChange={(e) => updatePrintParam('wall_thickness', parseInt(e.target.value, 10))}
                    className={inputClass}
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
              disabled={!selectedFile || uploading}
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

          {reports.length > 0 ? (
            <div className="space-y-6">
              {reports.slice(0, 1).map((report) => (
                <div key={report.id} className="space-y-6">
                  <div className="p-4 bg-gray-50 rounded-lg">
                    <p className="text-sm text-gray-600">File</p>
                    <p className="font-semibold text-gray-900">{report.filename}</p>
                    <p className="text-xs text-gray-500 mt-1">{report.timestamp}</p>
                  </div>

                  {report.printParams && (
                    <div className="p-4 bg-blue-50 rounded-lg">
                      <p className="font-semibold text-gray-900 mb-2">Print Settings Used</p>
                      <div className="grid grid-cols-2 gap-x-4 gap-y-1 text-sm text-gray-700">
                        <span>Material: {String(report.printParams.material).toUpperCase()}</span>
                        <span>Layer: {report.printParams.layer_height} mm</span>
                        <span>Speed: {report.printParams.print_speed} mm/s</span>
                        <span>Infill: {report.printParams.infill_density}%</span>
                        <span>Nozzle: {report.printParams.nozzle_temperature}°C</span>
                        <span>Bed: {report.printParams.bed_temperature}°C</span>
                      </div>
                    </div>
                  )}

                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <p className="font-semibold text-gray-900">Overall Risk Score</p>
                      <span
                        className={`text-3xl font-bold ${
                          report.riskScore < 40
                            ? 'text-green-600'
                            : report.riskScore < 70
                              ? 'text-amber-600'
                              : 'text-red-600'
                        }`}
                      >
                        {report.riskScore}%
                      </span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-3 overflow-hidden">
                      <div
                        className={`h-full transition-all ${
                          report.riskScore < 40
                            ? 'bg-green-500'
                            : report.riskScore < 70
                              ? 'bg-amber-500'
                              : 'bg-red-500'
                        }`}
                        style={{ width: `${report.riskScore}%` }}
                      />
                    </div>
                    <div className="flex justify-between text-xs text-gray-500 mt-2">
                      <span>Low</span>
                      <span>Medium</span>
                      <span>High</span>
                    </div>
                  </div>

                  <div
                    className={`p-4 rounded-lg ${
                      report.riskScore < 40
                        ? 'bg-green-50 border-l-4 border-green-500'
                        : report.riskScore < 70
                          ? 'bg-amber-50 border-l-4 border-amber-500'
                          : 'bg-red-50 border-l-4 border-red-500'
                    }`}
                  >
                    <p className="font-semibold text-gray-900">{report.status}</p>
                  </div>

                  {report.failureCategories?.length > 0 && (
                    <div>
                      <p className="font-semibold text-gray-900 mb-3">Risk Categories</p>
                      <div className="flex flex-wrap gap-2">
                        {report.failureCategories.map((category: string, idx: number) => (
                          <span
                            key={idx}
                            className="px-3 py-1 rounded-full bg-amber-100 text-amber-800 text-sm font-medium"
                          >
                            {category}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  <div>
                    <p className="font-semibold text-gray-900 mb-3">Failure Mode Analysis</p>
                    <div className="space-y-3">
                      {(report.failureAnalysis?.length > 0
                        ? report.failureAnalysis
                        : report.failureTypes.map((type: string) => ({ type, category: '', likelihood: 0, reason: '', recommendation: '' }))
                      ).map((item: { type: string; category?: string; likelihood?: number; reason?: string; recommendation?: string }, idx: number) => (
                        <div key={idx} className="p-4 bg-red-50 rounded-lg border border-red-100">
                          <div className="flex items-start justify-between gap-3 mb-2">
                            <div className="flex items-center gap-2">
                              <div className="w-2 h-2 rounded-full bg-red-500 flex-shrink-0" />
                              <span className="font-medium text-gray-900">{item.type}</span>
                            </div>
                            {item.likelihood ? (
                              <span className="text-xs font-semibold text-red-700 bg-red-100 px-2 py-0.5 rounded-full flex-shrink-0">
                                {item.likelihood}% likely
                              </span>
                            ) : null}
                          </div>
                          {item.category ? (
                            <p className="text-xs text-amber-700 mb-2 ml-4">{item.category}</p>
                          ) : null}
                          {item.likelihood ? (
                            <div className="ml-4 mb-2 h-1.5 bg-red-100 rounded-full overflow-hidden">
                              <div
                                className="h-full bg-red-500 rounded-full"
                                style={{ width: `${item.likelihood}%` }}
                              />
                            </div>
                          ) : null}
                          {item.reason ? (
                            <p className="text-sm text-gray-600 ml-4 mb-1">{item.reason}</p>
                          ) : null}
                          {item.recommendation ? (
                            <p className="text-sm text-blue-700 ml-4">{item.recommendation}</p>
                          ) : null}
                        </div>
                      ))}
                    </div>
                  </div>

                  {report.failureReasons?.length > 0 && (
                    <div>
                      <p className="font-semibold text-gray-900 mb-3">Why This Risk Exists</p>
                      <div className="space-y-2">
                        {report.failureReasons.map((reason: string, idx: number) => (
                          <div key={idx} className="flex items-start gap-2 p-2 bg-amber-50 rounded">
                            <AlertCircle className="w-4 h-4 text-amber-600 flex-shrink-0 mt-0.5" />
                            <span className="text-sm text-gray-700">{reason}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  <div>
                    <p className="font-semibold text-gray-900 mb-3">Optimization Recommendations</p>
                    <div className="space-y-2">
                      {report.recommendations.map((rec: string, idx: number) => (
                        <div key={idx} className="flex items-start gap-3 p-3 bg-blue-50 rounded">
                          <div className="w-6 h-6 rounded-full bg-blue-500 text-white flex items-center justify-center text-sm font-bold flex-shrink-0">
                            {idx + 1}
                          </div>
                          <p className="text-gray-700 pt-0.5">{rec}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ))}

              {reports.length > 1 && (
                <div className="pt-6 border-t-2 border-gray-200">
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
          ) : (
            <div className="flex flex-col items-center justify-center py-12 text-center">
              <AlertCircle className="w-16 h-16 text-gray-300 mb-4" />
              <p className="text-lg text-gray-500 font-medium">No reports yet</p>
              <p className="text-gray-400 text-sm mt-1">
                Submit a print job to generate a risk analysis report
              </p>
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
