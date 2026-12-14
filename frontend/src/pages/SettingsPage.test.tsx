import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { clearMetricsCache } from '../api/metrics'
import { makeMetrics } from '../test/metrics'
import { makeSettings, mockSettings } from '../test/settings'
import { SettingsPage } from './SettingsPage'

describe('Settings page', () => {
  beforeEach(() => {
    clearMetricsCache()
  })

  it('loads the current model and disables the unavailable ones', async () => {
    mockSettings(makeSettings())
    render(<SettingsPage />)

    expect(await screen.findByRole('radio', { name: /Groq/ })).toBeChecked()
    expect(screen.getByRole('radio', { name: /Qwen/ })).toBeDisabled()
    expect(screen.getByRole('radio', { name: /TF-IDF/ })).toBeEnabled()
    expect(
      screen.getByRole('checkbox', { name: /Fall back to TF-IDF/ }),
    ).toBeChecked()
  })

  it('keeps save disabled until something changes', async () => {
    mockSettings(makeSettings())
    const user = userEvent.setup()
    render(<SettingsPage />)

    const save = await screen.findByRole('button', { name: 'Save changes' })
    expect(save).toBeDisabled()

    await user.click(screen.getByRole('radio', { name: /TF-IDF/ }))
    expect(save).toBeEnabled()
  })

  it('saves the chosen model and the fallback', async () => {
    const fetch = mockSettings(makeSettings())
    const user = userEvent.setup()
    render(<SettingsPage />)

    await user.click(await screen.findByRole('radio', { name: /TF-IDF/ }))
    await user.click(await screen.findByRole('checkbox', { name: /Fall back to TF-IDF/ }))
    await user.click(screen.getByRole('button', { name: 'Save changes' }))

    expect(await screen.findByText('Saved.')).toBeInTheDocument()
    const put = fetch.mock.calls.find(([, init]) => init?.method === 'PUT')
    expect(JSON.parse(String(put?.[1]?.body))).toEqual({
      classifier: 'tfidf',
      fallback_to_tfidf: false,
    })
  })

  it('shows the real model metrics and links to Model quality', async () => {
    const onNavigate = vi.fn()
    mockSettings(makeSettings(), makeMetrics())
    const user = userEvent.setup()
    render(<SettingsPage onNavigate={onNavigate} />)

    expect(await screen.findByText('0.61')).toBeInTheDocument()
    expect(screen.getByText('4.2 s/ticket')).toBeInTheDocument()
    expect(screen.getByText('0.56')).toBeInTheDocument()
    expect(screen.getByText('24.0 s/ticket')).toBeInTheDocument()
    expect(screen.getByText('0.33')).toBeInTheDocument()
    expect(screen.getByText('< 0.01 s/ticket')).toBeInTheDocument()
    expect(screen.getByText('Selected')).toBeInTheDocument()

    await user.click(
      screen.getByRole('button', {
        name: /View full analysis of gpt-oss-20b/,
      }),
    )
    expect(onNavigate).toHaveBeenCalledWith('models')
  })

  it('marks models without metrics as having no data', async () => {
    mockSettings(
      makeSettings(),
      makeMetrics([
        {
          name: 'gpt-oss-20b (Groq)',
          f1_mean: 0.6131,
          seconds_per_ticket: 4.219,
        },
      ]),
    )
    render(<SettingsPage />)

    expect(await screen.findByText('0.61')).toBeInTheDocument()
    expect(screen.getAllByText('No data available')).toHaveLength(2)
  })

  it('shows the reason when the backend rejects the model', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (url, init) => {
      if (String(url).includes('/api/metrics')) {
        return new Response(JSON.stringify({ detail: 'Metrics unavailable.' }), {
          status: 503,
          headers: { 'Content-Type': 'application/json' },
        })
      }
      const body =
        init?.method === 'PUT'
          ? {
              detail:
                "El clasificador 'qwen' no está disponible en este entorno.",
            }
          : makeSettings({ available: { groq: true, qwen: true, tfidf: true } })
      return new Response(JSON.stringify(body), {
        status: init?.method === 'PUT' ? 422 : 200,
        headers: { 'Content-Type': 'application/json' },
      })
    })
    const user = userEvent.setup()
    render(<SettingsPage />)

    await user.click(await screen.findByRole('radio', { name: /Qwen/ }))
    await user.click(screen.getByRole('button', { name: 'Save changes' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'no está disponible',
    )
  })

  it('shows a load error but still renders the page heading', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('offline'))
    render(<SettingsPage />)

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Cannot reach the API',
    )
    expect(screen.getByRole('heading', { name: 'Settings' })).toBeInTheDocument()
  })
})
