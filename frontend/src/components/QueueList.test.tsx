import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import type { Ticket } from '../api/tickets'
import { QueueList } from './QueueList'

const NOW = new Date('2026-12-15T10:00:00Z')

/** Un ticket de ejemplo; cada test cambia solo lo que necesita. */
function ticket(changes: Partial<Ticket>): Ticket {
  return {
    id: 'T-0001',
    subject: 'Nightly backup to AWS failed again',
    description: 'The backup did not run.',
    received_at: '2026-12-15T09:52:00Z',
    status: 'waiting',
    product: 'Backup',
    severity: 'high',
    urgency: 'medium',
    frustration: 'low',
    priority: 'high',
    team: 'Support',
    classifier: 'groq',
    decision: null,
    reviewed_at: null,
    suggestion: {
      product: 'Backup',
      severity: 'high',
      urgency: 'medium',
      frustration: 'low',
    },
    ...changes,
  }
}

describe('Queue list', () => {
  it('shows how long each ticket has been waiting', () => {
    render(<QueueList tickets={[ticket({})]} selectedId={null} onSelect={() => {}} now={NOW} />)

    expect(screen.getByText('8 min')).toBeInTheDocument()
    expect(screen.queryByLabelText('Waiting too long')).not.toBeInTheDocument()
  })

  it('warns when a ticket waits more than 30 minutes', () => {
    const late = ticket({ received_at: '2026-12-15T09:19:00Z' })
    render(<QueueList tickets={[late]} selectedId={null} onSelect={() => {}} now={NOW} />)

    expect(screen.getByLabelText('Waiting too long')).toBeInTheDocument()
  })

  it('opens the ticket the agent clicks', async () => {
    const onSelect = vi.fn()
    const user = userEvent.setup()
    render(<QueueList tickets={[ticket({})]} selectedId={null} onSelect={onSelect} now={NOW} />)

    await user.click(screen.getByRole('button', { name: /Nightly backup/ }))

    expect(onSelect).toHaveBeenCalledWith('T-0001')
  })
})