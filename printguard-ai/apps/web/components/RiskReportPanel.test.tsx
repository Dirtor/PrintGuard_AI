import { render, screen } from '@testing-library/react'

import { RiskReportPanel, type RiskReport } from './RiskReportPanel'

const report: RiskReport = {
  id: 'RPT-1',
  jobId: 'JOB-1',
  filename: 'part.gcode',
  timestamp: '2026-08-04 10:00',
  riskScore: 42,
  status: 'Medium Risk',
  failureTypes: ['Warping'],
  failureCategories: ['Adhesion'],
  failureAnalysis: [],
  failureReasons: ['Base-layer adhesion is uncertain.'],
  recommendations: ['Review the first layer.'],
  parameterSource: 'gcode+defaults',
  defaultedParameters: ['wall_thickness', 'bed_temperature'],
  effectivePrintParams: {
    material: 'pla',
    layer_height: 0.2,
    wall_thickness: 2,
    infill_density: 20,
    infill_pattern: 'grid',
    nozzle_temperature: 210,
    bed_temperature: 60,
    print_speed: 50,
    fan_speed: 100,
  },
  mechanical: {
    experimental: true,
    material: 'pla',
    summary: {
      confidence: 0.5,
      evidence_quality: 'insufficient',
      risk_level: 'high',
      risk_points: ['Experimental point'],
    },
    details: [
      {
        metric: 'tensile_strength',
        label: 'Tensile Strength',
        value: 36.5,
        unit: 'MPa',
        model: 'knn',
        r2: 0.12,
        status: 'experimental',
      },
    ],
  },
}

describe('RiskReportPanel', () => {
  it('renders provenance, defaulted values, and effective settings in engineering units', () => {
    render(<RiskReportPanel report={report} />)

    expect(screen.getByText('G-code metadata + defaults')).toBeInTheDocument()
    expect(screen.getByText(/Wall thickness/)).toBeInTheDocument()
    expect(screen.getByText(/Bed temperature/)).toBeInTheDocument()
    expect(screen.getByText('0.2 mm')).toBeInTheDocument()
    expect(screen.getByText('50 mm/s')).toBeInTheDocument()
    expect(screen.getByText('210 °C')).toBeInTheDocument()
  })

  it('keeps overall risk and failure reasons primary', () => {
    render(<RiskReportPanel report={report} />)

    expect(screen.getByRole('heading', { name: 'Overall Risk Score' })).toBeInTheDocument()
    expect(screen.getByText('42%')).toBeInTheDocument()
    expect(screen.getByText('Base-layer adhesion is uncertain.')).toBeInTheDocument()
    expect(screen.getByText('Overall Risk Score').compareDocumentPosition(screen.getByText('Mechanical Estimate')))
      .toBe(Node.DOCUMENT_POSITION_FOLLOWING)
  })

  it('labels mechanics experimental and does not turn insufficient evidence into 50% confidence', () => {
    render(<RiskReportPanel report={report} />)

    expect(screen.getByText('Experimental')).toBeInTheDocument()
    expect(screen.getByText('Insufficient validation evidence')).toBeInTheDocument()
    expect(screen.queryByText(/50% confidence/i)).not.toBeInTheDocument()
    expect(screen.getByText(/Status: experimental/i)).toBeInTheDocument()
    expect(screen.getByText(/R²: 0.12/)).toBeInTheDocument()

    const disclosure = screen.getByText('Mechanical Estimate').closest('details')
    expect(disclosure).not.toHaveAttribute('open')
  })

  it('omits the mechanical section when the API does not return one', () => {
    render(<RiskReportPanel report={{ ...report, mechanical: null }} />)

    expect(screen.queryByText('Mechanical Estimate')).not.toBeInTheDocument()
  })
})
