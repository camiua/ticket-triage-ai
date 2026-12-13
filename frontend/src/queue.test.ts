import { describe, expect, it } from 'vitest'
import { formatWait, isWaitingTooLong, minutesWaiting } from './queue'

const NOW = new Date('2026-12-15T10:00:00Z')

describe('Waiting time', () => {
  it('counts the minutes since the ticket arrived', () => {
    expect(minutesWaiting('2026-12-15T09:52:00Z', NOW)).toBe(8)
  })

  it('warns only after more than 30 minutes', () => {
    expect(isWaitingTooLong('2026-12-15T09:30:00Z', NOW)).toBe(false)
    expect(isWaitingTooLong('2026-12-15T09:29:00Z', NOW)).toBe(true)
  })

  it('shows hours when the wait is long', () => {
    expect(formatWait(8)).toBe('8 min')
    expect(formatWait(60)).toBe('1 h')
    expect(formatWait(72)).toBe('1 h 12 min')
  })
})
