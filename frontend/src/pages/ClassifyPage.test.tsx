import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { ClassifyPage } from './ClassifyPage'

/** Sustituye la API real por una respuesta fija (no hace falta el backend). */
function mockApi(status: number, body: unknown) {
  return vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    new Response(JSON.stringify(body), {
      status,
      headers: { 'Content-Type': 'application/json' },
    }),
  )
}

const BACKUP = {
  product: 'Backup',
  severity: 'high',
  urgency: 'high',
  frustration: 'medium',
  team: 'Support',
}

describe('Ticket form', () => {
  it('keeps the button disabled until the ticket is long enough', async () => {
    const user = userEvent.setup()
    render(<ClassifyPage />)
    const button = screen.getByRole('button', { name: 'Classify ticket' })

    await user.type(screen.getByLabelText('Subject'), 'Hi')
    expect(button).toBeDisabled()

    await user.type(screen.getByLabelText('Subject'), ' there')
    await user.type(
      screen.getByLabelText('Description'),
      'The backup did not run.',
    )
    expect(button).toBeEnabled()
  })

  it('fills the form with an example ticket', async () => {
    const user = userEvent.setup()
    render(<ClassifyPage />)

    await user.click(screen.getByRole('button', { name: 'Backup' }))

    expect(screen.getByLabelText('Subject')).toHaveValue(
      'Nightly backup to AWS failed again',
    )
  })
})

describe('Classification', () => {
  it('sends the ticket with the chosen classifier and shows the result', async () => {
    const fetch = mockApi(200, BACKUP)
    const user = userEvent.setup()
    render(<ClassifyPage />)

    await user.click(screen.getByRole('button', { name: 'Backup' }))
    await user.click(screen.getByRole('radio', { name: /TF-IDF/ }))
    await user.click(screen.getByRole('button', { name: 'Classify ticket' }))

    const [url, options] = fetch.mock.calls[0]
    expect(url).toBe('/api/tickets/classify')
    expect(JSON.parse(String(options?.body))).toMatchObject({
      classifier: 'tfidf',
    })
    const pass = await screen.findByRole('region', {
      name: 'Triage suggestion',
    })
    expect(within(pass).getByText('Backup')).toBeInTheDocument()
    expect(within(pass).getByText('BKP')).toBeInTheDocument()
    expect(within(pass).getByText(/Team: Support/)).toBeInTheDocument()
    expect(
      within(pass).getByText('Waiting for agent review'),
    ).toBeInTheDocument()
  })

  it('records the agent confirmation', async () => {
    mockApi(200, BACKUP)
    const user = userEvent.setup()
    render(<ClassifyPage />)

    await user.click(screen.getByRole('button', { name: 'Backup' }))
    await user.click(screen.getByRole('button', { name: 'Classify ticket' }))
    await user.click(
      await screen.findByRole('button', { name: 'Confirm route' }),
    )

    expect(screen.getByText('Confirmed by the agent')).toBeInTheDocument()
  })

  it('explains what to do when a model is not available', async () => {
    mockApi(503, { detail: 'El servicio de respuestas no está disponible.' })
    const user = userEvent.setup()
    render(<ClassifyPage />)

    await user.click(screen.getByRole('button', { name: 'Backup' }))
    await user.click(screen.getByRole('radio', { name: /Qwen/ }))
    await user.click(screen.getByRole('button', { name: 'Classify ticket' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'This model is not available right now',
    )
  })
})
