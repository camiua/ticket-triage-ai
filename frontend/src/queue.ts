// Reglas de la cola del Inbox (Contrato D, spec v2.3).

/** Minutos de espera a partir de los que un ticket se marca en naranja. */
export const WAIT_WARNING_MINUTES = 30

/** Minutos completos que lleva esperando un ticket. */
export function minutesWaiting(
  receivedAt: string,
  now: Date = new Date(),
): number {
  const milliseconds = now.getTime() - new Date(receivedAt).getTime()
  return Math.max(0, Math.floor(milliseconds / 60_000))
}

/** ¿Lleva esperando más del límite? */
export function isWaitingTooLong(
  receivedAt: string,
  now: Date = new Date(),
): boolean {
  return minutesWaiting(receivedAt, now) > WAIT_WARNING_MINUTES
}

/** Texto corto para la cola: "8 min", "1 h", "1 h 12 min". */
export function formatWait(minutes: number): string {
  if (minutes < 60) return `${minutes} min`
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  return rest === 0 ? `${hours} h` : `${hours} h ${rest} min`
}
