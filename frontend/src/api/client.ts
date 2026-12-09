import { classifyTicketMock } from './mock'
import type { ClassifyRequest, ClassifyResponse } from './types'

type HealthResponse = {
  status: string
}

type ErrorResponse = {
  detail?: string
}

// Mientras la API real no esté lista (T-1.11), se usa la respuesta de ejemplo.
// Para usar la API real: VITE_USE_MOCK=false en frontend/.env.local.
const USE_MOCK = import.meta.env.VITE_USE_MOCK !== 'false'

export async function getApiStatus(): Promise<string> {
  const response = await fetch('/api/health')
  if (!response.ok) {
    throw new Error(`Error al consultar la API: ${response.status}`)
  }
  const data: HealthResponse = await response.json()
  return data.status
}

/** Clasifica un ticket con `POST /api/tickets/classify` (Contrato C). */
export async function classifyTicket(
  request: ClassifyRequest,
): Promise<ClassifyResponse> {
  if (USE_MOCK) {
    return classifyTicketMock(request)
  }

  const response = await fetch('/api/tickets/classify', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  })
  if (!response.ok) {
    // La API explica el error en `detail` (422, 503, 500 del Contrato C).
    const error: ErrorResponse = await response.json().catch(() => ({}))
    throw new Error(error.detail ?? `Unexpected error (${response.status})`)
  }
  return response.json()
}
