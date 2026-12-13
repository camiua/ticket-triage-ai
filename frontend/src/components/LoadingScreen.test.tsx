import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { LoadingScreen } from './LoadingScreen'

describe('LoadingScreen', () => {
  it('shows the brand and the preparing message', () => {
    render(<LoadingScreen exiting={false} />)

    expect(screen.getByRole('status')).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { name: 'TriageAI' }),
    ).toBeInTheDocument()
    expect(
      screen.getByText('Preparando tu espacio de trabajo...'),
    ).toBeInTheDocument()
  })

  it('marks the overlay as exiting when asked to fade out', () => {
    render(<LoadingScreen exiting />)

    expect(screen.getByRole('status')).toHaveClass('is-exiting')
  })
})
