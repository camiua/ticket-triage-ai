import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it } from 'vitest'
import App from './App'
import { makeTicket, mockQueue } from './test/tickets'

describe('Navigation', () => {
  // El Inbox pide la cola al abrirse: le damos una API falsa sin tickets.
  beforeEach(() => {
    mockQueue([])
  })

  it('opens the inbox first', () => {
    render(<App />)

    expect(screen.getByRole('button', { name: 'Inbox' })).toHaveAttribute(
      'aria-current',
      'page',
    )
  })

  it('shows how many tickets are waiting in the sidebar', async () => {
    mockQueue([makeTicket({ id: 'T-0001' }), makeTicket({ id: 'T-0002' })])
    render(<App />)

    expect(
      await screen.findByRole('button', { name: /^Inbox\s*2$/ }),
    ).toBeInTheDocument()
  })

  it('keeps the open ticket when the agent comes back to the inbox', async () => {
    mockQueue([makeTicket({ subject: 'Archive job stopped' })])
    const user = userEvent.setup()
    render(<App />)

    await user.click(
      await screen.findByRole('button', { name: /Start with the most urgent/ }),
    )
    await user.click(screen.getByRole('button', { name: 'My activity' }))
    await user.click(screen.getByRole('button', { name: /^Inbox/ }))

    expect(
      screen.getByRole('heading', { name: 'Archive job stopped' }),
    ).toBeInTheDocument()
  })

  it('changes page from the sidebar', async () => {
    const user = userEvent.setup()
    render(<App />)

    await user.click(screen.getByRole('button', { name: 'Settings' }))

    expect(
      screen.getByRole('heading', { name: 'Settings' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Settings' })).toHaveAttribute(
      'aria-current',
      'page',
    )
  })
})
