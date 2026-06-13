'use client'

import { Upload, AlertCircle, CheckCircle2, Clock } from 'lucide-react'
import { useState } from 'react'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000'

export default function Home() {
  const [jobs, setJobs] = useState<any[]>([])
  const [reports, setReports] = useState<any[]>([])
  const [fileName, setFileName] = useState('')
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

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
      const displayName = fileName.trim() ? fileName.trim() : uploadedFilename
      const savedPath = data.saved_path

      const predictResponse = await fetch(`${API_BASE_URL}/predict/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          file_path: savedPath,
          file_name: displayName,
        }),
      })

      if (!predictResponse.ok) {
        const predictError = await predictResponse.json()
        throw new Error(predictError.detail || 'Prediction failed')
      }

      const prediction = await predictResponse.json()
      const newJob = {
        id: prediction.job_id,
        filename: displayName,
        status: 'completed',
        uploadedAt: new Date().toLocaleString(),
        progress: 100,
      }

      setJobs([newJob, ...jobs])
      setSelectedFile(null)
      setFileName('')

      const report = {
        id: `RPT-${Date.now()}`,
        jobId: prediction.job_id,
        filename: uploadedFilename,
        riskScore: prediction.risk_score,
        status: prediction.status,
        failureTypes: prediction.failure_types,
        failureReasons: prediction.failure_reasons,
        recommendations: prediction.recommendations,
        timestamp: new Date().toLocaleString(),
      }
      setReports((prev) => [report, ...prev])
    } catch (error: any) {
      setErrorMessage(error.message || 'Upload failed')
    } finally {
      setUploading(false)
    }
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-cyan-50 py-12 px-4 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="max-w-7xl mx-auto mb-12">
        <div className="text-center">
          <h1 className="text-5xl sm:text-6xl font-bold text-gray-900 mb-2">
            PrintGuard <span className="text-blue-600">AI</span>
          </h1>
          <p className="text-xl sm:text-2xl text-gray-600 mb-4">
            File-first 3D Printing Risk Prediction
          </p>
          <p className="text-lg text-gray-500 max-w-2xl mx-auto">
            Advanced machine learning platform for predicting print failures before they happen.
            Upload your STL files or G-code to get intelligent risk analysis and optimization recommendations.
          </p>
        </div>
      </div>

      <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* New Print Job Section */}
        <div className="bg-white rounded-2xl shadow-lg p-8 border-2 border-blue-100">
          <div className="flex items-center gap-3 mb-6">
            <div className="p-3 bg-blue-100 rounded-lg">
              <Upload className="w-6 h-6 text-blue-600" />
            </div>
            <h2 className="text-2xl font-bold text-gray-900">New Print Job</h2>
          </div>

          <form onSubmit={handleNewJob} className="space-y-4">
            <div>
              <label htmlFor="filename" className="block text-sm font-medium text-gray-700 mb-2">
                File Name or Description
              </label>
              <input
                id="filename"
                type="text"
                value={fileName}
                onChange={(e) => setFileName(e.target.value)}
                placeholder="e.g., benchy-model-v2, phone-case.stl"
                className="w-full px-4 py-3 border-2 border-gray-300 rounded-lg focus:outline-none focus:border-blue-500 transition"
              />
            </div>

            <div>
              <label htmlFor="file-upload" className="block text-sm font-medium text-gray-700 mb-2">
                Select a File
              </label>
              <input
                id="file-upload"
                type="file"
                accept=".stl,.gcode,.png,.jpg,.jpeg"
                onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
                className="w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-100 file:text-blue-700 hover:file:bg-blue-200"
              />
              {selectedFile && (
                <p className="mt-2 text-sm text-gray-600">Selected file: {selectedFile.name}</p>
              )}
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
              {uploading ? 'Uploading...' : 'Submit Print Job'}
            </button>
          </form>

          {/* Job History */}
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

        {/* Risk Report Section */}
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
                  {/* File Info */}
                  <div className="p-4 bg-gray-50 rounded-lg">
                    <p className="text-sm text-gray-600">File</p>
                    <p className="font-semibold text-gray-900">{report.filename}</p>
                    <p className="text-xs text-gray-500 mt-1">{report.timestamp}</p>
                  </div>

                  {/* Risk Score */}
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

                  {/* Risk Status */}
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

                  {/* Failure Types */}
                  <div>
                    <p className="font-semibold text-gray-900 mb-3">Potential Failure Types</p>
                    <div className="space-y-2">
                      {report.failureTypes.map((failureType, idx) => (
                        <div key={idx} className="flex items-center gap-2 p-2 bg-red-50 rounded">
                          <div className="w-2 h-2 rounded-full bg-red-500" />
                          <span className="text-gray-700">{failureType}</span>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Recommendations */}
                  <div>
                    <p className="font-semibold text-gray-900 mb-3">Optimization Recommendations</p>
                    <div className="space-y-2">
                      {report.recommendations.map((rec, idx) => (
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

              {/* History */}
              {reports.length > 1 && (
                <div className="pt-6 border-t-2 border-gray-200">
                  <p className="text-sm font-semibold text-gray-600 mb-3">Report History</p>
                  <div className="space-y-2">
                    {reports.slice(1, 3).map((report, idx) => (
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

      {/* Footer */}
      <footer className="max-w-7xl mx-auto mt-16 pt-8 border-t border-gray-200">
        <p className="text-center text-gray-500 text-sm">
          PrintGuard AI - Intelligent 3D Printing Risk Prediction • v0.1.0
        </p>
      </footer>
    </main>
  )
}
