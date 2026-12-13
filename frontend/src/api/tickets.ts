// Rutas del Inbox (Contrato C, spec v2.3): la cola y la decisión del agente.
import type { Routing } from './review'
import type { ClassifierId, Level } from './types'

export type TicketStatus = 'waiting' | 'triaged'

/** Un ticket de la cola, tal como lo devuelve la API. */
export type Ticket = Routing & {
  id: string
  subject: string
  description: string
  /** Fecha ISO en UTC, por ejemplo "2026-12-13T09:41:00Z". */
  received_at: string
  status: TicketStatus
  /** La mayor entre severidad y urgencia (Contrato D). */
  priority: Level
  team: string
  /** El clasificador que se usó (puede ser TF-IDF si saltó el respaldo). */
  classifier: ClassifierId
  decision: 'confirmed' | 'corrected' | null
  reviewed_at: string | null
  /** Lo que propuso el modelo, para compararlo con la decisión del agente. */
  suggestion: Routing
}

/** Lo que envía el agente: confirmar, o corregir con los cuatro campos. */
export type Decision =
  { decision: 'confirmed' } | ({ decision: 'corrected' } & Routing)

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(url, init)
  } catch {
    throw new Error('Cannot reach the API. Check that the backend is running.')
  }
  if (response.status === 404) {
    throw new Error('This ticket no longer exists. Refresh the queue.')
  }
  if (!response.ok) {
    throw new Error(
      'Something went wrong on the server. Try again in a moment.',
    )
  }
  return response.json()
}

/** `GET /api/tickets?status=…`: la cola, ya ordenada por el backend. */
export function listTickets(status: TicketStatus): Promise<Ticket[]> {
  return request<Ticket[]>(`/api/tickets?status=${status}`)
}

/** `PATCH /api/tickets/{id}`: guarda la decisión del agente. */
export function triageTicket(id: string, decision: Decision): Promise<Ticket> {
  return request<Ticket>(`/api/tickets/${encodeURIComponent(id)}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(decision),
  })
}
