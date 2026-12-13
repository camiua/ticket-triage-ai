import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import App from './App'

describe('Navigation', () => {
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
