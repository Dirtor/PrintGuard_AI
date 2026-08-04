import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import Home from './page'

describe('preflight inputs', () => {
  it('explains required STL settings', async () => {
    const user = userEvent.setup()
    render(<Home />)

    await user.upload(
      screen.getByLabelText('Select a File'),
      new File(['solid'], 'part.stl', { type: 'model/stl' }),
    )

    expect(screen.getByText(/STL does not contain slicer or printer settings/i)).toBeInTheDocument()
    expect(screen.queryByRole('checkbox', { name: /Use settings embedded in G-code/i })).not.toBeInTheDocument()
  })

  it('uses embedded G-code settings by default and offers explicit full overrides', async () => {
    const user = userEvent.setup()
    render(<Home />)

    await user.upload(
      screen.getByLabelText('Select a File'),
      new File(['G1 X1'], 'part.gcode', { type: 'text/plain' }),
    )

    const embeddedToggle = screen.getByRole('checkbox', { name: /Use settings embedded in G-code/i })
    expect(embeddedToggle).toBeChecked()
    expect(screen.getByText(/missing values may use generic research defaults/i)).toBeInTheDocument()
    expect(screen.queryByLabelText('Layer Height (mm)')).not.toBeInTheDocument()

    await user.click(embeddedToggle)

    expect(screen.getByText(/all displayed fields will override/i)).toBeInTheDocument()
    expect(screen.getByLabelText('Layer Height (mm)')).toBeRequired()
  })

  it('does not enable PETG and shows the research-estimate disclaimer', () => {
    render(<Home />)

    const petgOption = screen.getByRole('option', { name: /PETG.*not yet validated/i })
    expect(petgOption).toBeDisabled()
    expect(
      screen.getByText(/current score is a research estimate, not a calibrated probability of real print failure/i),
    ).toBeInTheDocument()
  })
})
