// Cálculos de My activity (T-3.5): el día del agente, a partir de los tickets.
import type { Routing } from './api/review'
import type { Ticket } from './api/tickets'
import type { Level } from './api/types'

/** Objetivo para los tickets de prioridad alta: triados en 15 min o menos. */
export const HIGH_PRIORITY_TARGET_MINUTES = 15

const FIELDS: { id: keyof Routing; label: string }[] = [
  { id: 'product', label: 'Product' },
  { id: 'severity', label: 'Severity' },
  { id: 'urgency', label: 'Urgency' },
  { id: 'frustration', label: 'Frustration' },
]

const PRIORITIES: Level[] = ['high', 'medium', 'low']

/** ¿Ocurrió el mismo día que `now`, en la hora local del navegador? */
export function isSameDay(date: string, now: Date = new Date()): boolean {
  return new Date(date).toDateString() === now.toDateString()
}

/** Los tickets que el agente trió hoy. */
export function triagedToday(tickets: Ticket[], now: Date = new Date()) {
  return tickets.filter(
    (t) => t.reviewed_at !== null && isSameDay(t.reviewed_at, now),
  )
}

/** Minutos desde que llegó el ticket hasta que el agente decidió. */
export function minutesToTriage(ticket: Ticket): number {
  if (!ticket.reviewed_at) return 0
  const ms = Date.parse(ticket.reviewed_at) - Date.parse(ticket.received_at)
  return Math.max(0, ms / 60_000)
}

/** Resumen del día: todo lo que enseña My activity. */
export function summarize(tickets: Ticket[]) {
  const total = tickets.length
  const unchanged = tickets.filter((t) => t.decision === 'confirmed').length
  const averageWait =
    total === 0
      ? null
      : Math.round(
          tickets.reduce((sum, t) => sum + minutesToTriage(t), 0) / total,
        )
  const high = tickets.filter((t) => t.priority === 'high')
  const highOnTime = high.filter(
    (t) => minutesToTriage(t) <= HIGH_PRIORITY_TARGET_MINUTES,
  ).length

  // Un campo se "mantuvo" si el valor final es el que sugirió el modelo.
  const keptByField = FIELDS.map((field) => ({
    ...field,
    kept: tickets.filter((t) => t.suggestion[field.id] === t[field.id]).length,
    total,
  }))

  const counts = new Map<string, number>()
  for (const t of tickets)
    counts.set(t.product, (counts.get(t.product) ?? 0) + 1)
  const byProduct = [...counts.entries()]
    .map(([name, count]) => ({ name, count }))
    .sort((a, b) => b.count - a.count)

  const byPriority = PRIORITIES.map((level) => ({
    level,
    count: tickets.filter((t) => t.priority === level).length,
  }))

  return {
    total,
    unchanged,
    averageWait,
    high: { total: high.length, onTime: highOnTime },
    keptByField,
    byProduct,
    byPriority,
  }
}

/** Porcentaje redondeado; 0 si no hay nada que contar. */
export function percent(part: number, total: number): number {
  return total === 0 ? 0 : Math.round((part / total) * 100)
}
