import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { makeTicket, mockQueue } from '../test/tickets'
import { InboxPage } from './InboxPage'

const URGENT = makeTicket({ id: 'T-0002', subject: 'Archive job stopped' })
const LATER = makeTicket({
  id: 'T-0003',
  subject: 'Question about ILM',
  priority: 'low',
})

describe('Inbox', () => {
  it('shows the queue from the API, most urgent first', async () => {
    const done = makeTicket({ status: 'triaged', decision: 'confirmed' })
    mockQueue([URGENT, LATER], [done])
    render(<InboxPage />)

    expect(
      await screen.findByRole('tab', { name: 'Waiting (2)' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'Triaged (1)' })).toBeInTheDocument()
    expect(screen.getByText(/First up:/)).toHaveTextContent(
      'Archive job stopped',
    )
  })

  it('opens the most urgent ticket from the welcome panel', async () => {
    mockQueue([URGENT, LATER])
    const user = userEvent.setup()
    render(<InboxPage />)

    await user.click(
      await screen.findByRole('button', { name: /Start with the most urgent/ }),
    )

    expect(
      screen.getByRole('heading', { name: 'Archive job stopped' }),
    ).toBeInTheDocument()
  })

  it('confirms the suggestion and moves the ticket to Triaged', async () => {
    const fetch = mockQueue([URGENT, LATER])
    const user = userEvent.setup()
    render(<InboxPage />)

    const start = await screen.findByRole('button', {
      name: /Start with the most urgent/,
    })
    expect(screen.queryByText('Your session today')).not.toBeInTheDocument()
    await user.click(start)
    expect(screen.getByText('Your session today')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Confirm route' }))

    expect(
      await screen.findByRole('tab', { name: 'Triaged (1)' }),
    ).toBeInTheDocument()
    expect(screen.getByText('Your session today')).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'Waiting (1)' })).toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent(
      'Previous ticket routed to Support · Backup',
    )
    expect(
      screen.getByRole('heading', { name: 'Question about ILM' }),
    ).toBeInTheDocument()
    const [url, init] = fetch.mock.calls.at(-1)!
    expect(url).toBe('/api/tickets/T-0002')
    expect(JSON.parse(String(init?.body))).toEqual({ decision: 'confirmed' })
  })

  it('saves a correction with the four fields', async () => {
    const fetch = mockQueue([URGENT])
    const user = userEvent.setup()
    render(<InboxPage />)

    await user.click(
      await screen.findByRole('button', { name: /Start with the most urgent/ }),
    )
    await user.click(screen.getByRole('button', { name: 'Correct' }))
    await user.selectOptions(screen.getByLabelText('Product'), 'Archive')
    await user.click(screen.getByRole('button', { name: 'Save correction' }))

    expect(
      await screen.findByRole('tab', { name: 'Triaged (1)' }),
    ).toBeInTheDocument()
    const [, init] = fetch.mock.calls.at(-1)!
    expect(JSON.parse(String(init?.body))).toEqual({
      decision: 'corrected',
      product: 'Archive',
      severity: 'high',
      urgency: 'medium',
      frustration: 'low',
    })
  })

  it('works with the keyboard: Enter, J, K and E', async () => {
    const fetch = mockQueue([URGENT, LATER])
    const user = userEvent.setup()
    render(<InboxPage />)
    await screen.findByRole('button', { name: /Start with the most urgent/ })

    await user.keyboard('{Enter}')
    expect(
      screen.getByRole('heading', { name: 'Archive job stopped' }),
    ).toBeInTheDocument()

    await user.keyboard('j')
    expect(
      screen.getByRole('heading', { name: 'Question about ILM' }),
    ).toBeInTheDocument()

    await user.keyboard('k')
    expect(
      screen.getByRole('heading', { name: 'Archive job stopped' }),
    ).toBeInTheDocument()

    await user.keyboard('{Enter}')
    expect(
      await screen.findByRole('tab', { name: 'Triaged (1)' }),
    ).toBeInTheDocument()
    const [, init] = fetch.mock.calls.at(-1)!
    expect(JSON.parse(String(init?.body))).toEqual({ decision: 'confirmed' })

    await user.keyboard('e')
    expect(
      screen.getByRole('button', { name: 'Save correction' }),
    ).toBeInTheDocument()
  })

  it('says when there is nothing waiting', async () => {
    mockQueue([])
    render(<InboxPage />)

    expect(
      await screen.findByText('All caught up. No tickets waiting.'),
    ).toBeInTheDocument()
  })

  it('explains when the API cannot be reached', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(
      new TypeError('Failed to fetch'),
    )
    render(<InboxPage />)

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Cannot reach the API',
    )
  })
})
