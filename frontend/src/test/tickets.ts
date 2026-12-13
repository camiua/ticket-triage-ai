import { vi } from 'vitest'
import type { Ticket } from '../api/tickets'

/** Un ticket de ejemplo para los tests; cada test cambia solo lo que necesita. */
export function makeTicket(changes: Partial<Ticket> = {}): Ticket {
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

/** API falsa: devuelve una lista distinta para cada estado de la cola. */
export function mockQueue(waiting: Ticket[], triaged: Ticket[] = []) {
  return vi.spyOn(globalThis, 'fetch').mockImplementation(async (url) => {
    const body = String(url).includes('status=waiting') ? waiting : triaged
    return new Response(JSON.stringify(body), {
      status: 200,
      headers: { 'Content-Type': 'application/json' },
    })
  })
}
