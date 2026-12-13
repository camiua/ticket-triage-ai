import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { makeTicket as ticket } from '../test/tickets'
import { QueueList } from './QueueList'

const NOW = new Date('2026-12-15T10:00:00Z')

describe('Queue list', () => {
  it('shows how long each ticket has been waiting', () => {
    render(
      <QueueList
        tickets={[ticket({})]}
        selectedId={null}
        onSelect={() => {}}
        now={NOW}
      />,
    )

    expect(screen.getByText('8 min')).toBeInTheDocument()
    expect(screen.queryByLabelText('Waiting too long')).not.toBeInTheDocument()
  })

  it('warns when a ticket waits more than 30 minutes', () => {
    const late = ticket({ received_at: '2026-12-15T09:19:00Z' })
    render(
      <QueueList
        tickets={[late]}
        selectedId={null}
        onSelect={() => {}}
        now={NOW}
      />,
    )

    expect(screen.getByLabelText('Waiting too long')).toBeInTheDocument()
  })

  it('groups the queue by priority, highest first', () => {
    const tickets = [
      ticket({ id: 'T-0001', priority: 'high' }),
      ticket({ id: 'T-0002', priority: 'low' }),
      ticket({ id: 'T-0003', priority: 'high' }),
    ]
    render(
      <QueueList
        tickets={tickets}
        selectedId={null}
        onSelect={() => {}}
        now={NOW}
      />,
    )

    const groups = screen.getAllByRole('region')
    expect(groups.map((group) => group.getAttribute('aria-label'))).toEqual([
      'high priority',
      'low priority',
    ])
  })

  it('opens the ticket the agent clicks', async () => {
    const onSelect = vi.fn()
    const user = userEvent.setup()
    render(
      <QueueList
        tickets={[ticket({})]}
        selectedId={null}
        onSelect={onSelect}
        now={NOW}
      />,
    )

    await user.click(screen.getByRole('button', { name: /Nightly backup/ }))

    expect(onSelect).toHaveBeenCalledWith('T-0001')
  })
})
