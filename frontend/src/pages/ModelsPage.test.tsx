import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import {
  clearMetricsCache,
  type ApproachResult,
  type Metrics,
} from '../api/metrics'
import { ModelsPage } from './ModelsPage'

const LEVELS = ['low', 'medium', 'high']
const PRODUCTS = ['Archive', 'Backup']

/** Un enfoque de ejemplo con matrices pequeñas; cada test cambia lo que necesita. */
function approach(changes: Partial<ApproachResult>): ApproachResult {
  const levels = {
    labels: LEVELS,
    matrix: [
      [3, 0, 0],
      [1, 2, 0],
      [0, 0, 4],
    ],
  }
  const metrics = { precision: 0.9, recall: 0.8, f1: 0.85, support: 5 }
  return {
    name: 'gpt-oss-20b (Groq)',
    kind: 'LLM en la nube',
    f1: { product: 0.88, severity: 0.59, urgency: 0.59, frustration: 0.39 },
    f1_mean: 0.61,
    seconds_per_ticket: 4.2,
    per_class: {
      product: { Archive: metrics, Backup: metrics },
      severity: { low: metrics, medium: metrics, high: metrics },
      urgency: {
        low: metrics,
        medium: { ...metrics, support: 0 },
        high: metrics,
      },
      frustration: { low: metrics, medium: metrics, high: metrics },
    },
    confusion: {
      product: {
        labels: PRODUCTS,
        matrix: [
          [9, 1],
          [4, 6],
        ],
      },
      severity: levels,
      urgency: levels,
      frustration: levels,
    },
    ...changes,
  }
}

const METRICS: Metrics = {
  validation: {
    dataset: 'validation',
    tickets: 90,
    results: [
      approach({}),
      approach({ name: 'qwen2.5:3b', kind: 'LLM local', f1_mean: 0.56 }),
      approach({
        name: 'Modelo de referencia',
        kind: 'Referencia',
        f1_mean: 0.24,
        seconds_per_ticket: 0,
      }),
    ],
  },
  manual_test: {
    dataset: 'test',
    tickets: 40,
    results: [
      approach({ f1_mean: 0.7471 }),
      approach({ name: 'qwen2.5:3b', kind: 'LLM local', f1_mean: 0.49 }),
    ],
  },
}

function mockMetrics(status = 200, body: unknown = METRICS) {
  return vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    new Response(JSON.stringify(body), {
      status,
      headers: { 'Content-Type': 'application/json' },
    }),
  )
}

describe('Model quality', () => {
  beforeEach(() => {
    clearMetricsCache()
  })

  it('shows the final test result of the chosen model', async () => {
    mockMetrics()
    render(<ModelsPage />)

    expect(
      await screen.findByText('0.75', { selector: '.final-score' }),
    ).toBeInTheDocument()
    expect(
      screen.getByText(/Groq on the final test, above the 0.70 target/),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('rowheader', { name: /Baseline/ }),
    ).toBeInTheDocument()
  })

  it('explains the most frequent mistake of the chosen field', async () => {
    mockMetrics()
    const user = userEvent.setup()
    render(<ModelsPage />)

    expect(
      await screen.findByText(/4 of 10 Backup tickets went to Archive/),
    ).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Severity' }))
    expect(
      screen.getByText(/1 of 3 medium tickets went to low/),
    ).toBeInTheDocument()
  })

  it('switches between the mistakes and the scores by value', async () => {
    mockMetrics()
    const user = userEvent.setup()
    render(<ModelsPage />)

    expect(await screen.findByText('Mistake')).toBeInTheDocument()
    expect(screen.queryByText('Precision')).not.toBeInTheDocument()

    await user.click(screen.getByRole('tab', { name: 'By value' }))
    expect(screen.getByText('Precision')).toBeInTheDocument()
    expect(screen.queryByText('Mistake')).not.toBeInTheDocument()
  })

  it('opens the form to try a ticket and comes back', async () => {
    mockMetrics()
    const user = userEvent.setup()
    render(<ModelsPage />)

    await user.click(
      await screen.findByRole('button', {
        name: 'Try a ticket with each model',
      }),
    )
    expect(screen.getByLabelText('Subject')).toBeInTheDocument()

    await user.click(
      screen.getByRole('button', { name: /Back to model quality/ }),
    )
    expect(
      screen.getByText('0.75', { selector: '.final-score' }),
    ).toBeInTheDocument()
  })

  it('says what to do when the metrics are missing', async () => {
    mockMetrics(503, { detail: 'Las métricas no están disponibles.' })
    render(<ModelsPage />)

    expect(await screen.findByRole('alert')).toHaveTextContent('compare.py')
  })
})
