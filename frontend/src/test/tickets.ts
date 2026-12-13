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

function json(body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status: 200,
    headers: { 'Content-Type': 'application/json' },
  })
}

/**
 * API falsa del Inbox: devuelve una lista distinta para cada estado de la
 * cola y, al recibir una decisión (PATCH), el ticket ya triado.
 */
export function mockQueue(waiting: Ticket[], triaged: Ticket[] = []) {
  return vi.spyOn(globalThis, 'fetch').mockImplementation(async (url, init) => {
    if (init?.method === 'PATCH') {
      const id = String(url).split('/').pop()
      const ticket = [...waiting, ...triaged].find((t) => t.id === id)
      const decision = JSON.parse(String(init.body))
      return json({
        ...ticket,
        ...decision,
        status: 'triaged',
        reviewed_at: new Date().toISOString(),
      })
    }
    return json(String(url).includes('status=waiting') ? waiting : triaged)
  })
}
