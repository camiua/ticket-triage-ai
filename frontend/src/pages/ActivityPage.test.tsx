import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { makeTicket, mockQueue } from '../test/tickets'
import { ActivityPage } from './ActivityPage'

/** Hace `minutes` minutos, en formato ISO como lo devuelve la API. */
function minutesAgo(minutes: number): string {
  return new Date(Date.now() - minutes * 60_000).toISOString()
}

const WAITING = makeTicket({ id: 'T-0009', received_at: minutesAgo(5) })
const CONFIRMED = makeTicket({
  id: 'T-0001',
  status: 'triaged',
  decision: 'confirmed',
  received_at: minutesAgo(20),
  reviewed_at: minutesAgo(10),
})
const CORRECTED = makeTicket({
  id: 'T-0002',
  status: 'triaged',
  decision: 'corrected',
  product: 'Archive',
  received_at: minutesAgo(40),
  reviewed_at: minutesAgo(10),
})

describe('My activity', () => {
  it('shows the day of the agent from the tickets', async () => {
    mockQueue([WAITING], [CONFIRMED, CORRECTED])
    render(<ActivityPage onNavigate={() => {}} />)

    expect(await screen.findByText('tickets you triaged')).toBeInTheDocument()
    expect(screen.getByText('50 %', { selector: 'dd' })).toBeInTheDocument()
    expect(
      screen.getByText('you confirmed without changes (1 of 2)'),
    ).toBeInTheDocument()
    expect(screen.getByText('20 min', { selector: 'dd' })).toBeInTheDocument()
  })

  it('invites the agent to start when nothing is triaged today', async () => {
    mockQueue([WAITING], [])
    render(<ActivityPage onNavigate={() => {}} />)

    expect(
      await screen.findByText('No tickets triaged yet today'),
    ).toBeInTheDocument()
  })

  it('opens the inbox and the model tests', async () => {
    mockQueue([WAITING], [CONFIRMED])
    const onNavigate = vi.fn()
    const user = userEvent.setup()
    render(<ActivityPage onNavigate={onNavigate} />)

    await user.click(
      await screen.findByRole('button', { name: 'Open the inbox' }),
    )
    await user.click(
      screen.getByRole('button', { name: 'Compare with the model tests' }),
    )

    expect(onNavigate).toHaveBeenNthCalledWith(1, 'inbox')
    expect(onNavigate).toHaveBeenNthCalledWith(2, 'models')
  })
})
