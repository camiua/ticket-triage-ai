import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it } from 'vitest'
import App from './App'
import { mockQueue } from './test/tickets'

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
