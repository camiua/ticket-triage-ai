import { describe, expect, it } from 'vitest'
import { percent, summarize, triagedToday } from './activity'
import { makeTicket } from './test/tickets'

const NOW = new Date('2026-12-15T12:00:00')

describe('My activity', () => {
  it('keeps only the tickets triaged today', () => {
    const today = makeTicket({ reviewed_at: '2026-12-15T09:00:00' })
    const yesterday = makeTicket({ reviewed_at: '2026-12-14T09:00:00' })
    const waiting = makeTicket({ reviewed_at: null })

    expect(triagedToday([today, yesterday, waiting], NOW)).toEqual([today])
  })

  it('summarizes the decisions of the day', () => {
    const tickets = [
      // Confirmado a los 10 min, prioridad alta: dentro del objetivo.
      makeTicket({
        received_at: '2026-12-15T09:00:00',
        reviewed_at: '2026-12-15T09:10:00',
        decision: 'confirmed',
        priority: 'high',
      }),
      // Corregido a los 30 min: el agente cambió el producto.
      makeTicket({
        received_at: '2026-12-15T09:00:00',
        reviewed_at: '2026-12-15T09:30:00',
        decision: 'corrected',
        priority: 'high',
        product: 'Archive',
      }),
    ]

    const summary = summarize(tickets)

    expect(summary.total).toBe(2)
    expect(summary.unchanged).toBe(1)
    expect(summary.averageWait).toBe(20)
    expect(summary.high).toEqual({ total: 2, onTime: 1 })
    expect(summary.keptByField[0]).toMatchObject({ id: 'product', kept: 1 })
    expect(summary.byProduct).toEqual([
      { name: 'Backup', count: 1 },
      { name: 'Archive', count: 1 },
    ])
  })

  it('avoids dividing by zero', () => {
    expect(percent(0, 0)).toBe(0)
    expect(summarize([]).averageWait).toBeNull()
  })
})
