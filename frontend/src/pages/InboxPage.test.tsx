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
