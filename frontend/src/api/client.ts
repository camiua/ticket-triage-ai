import { classifyTicketMock } from './mock'
import { DEFAULT_MODEL } from './models'
import type { Classification, ClassifyRequest, ClassifyResponse } from './types'

type HealthResponse = {
  status: string
}

type ErrorResponse = {
  detail?: unknown
}

// Para trabajar en la interfaz sin backend: VITE_USE_MOCK=true en
// frontend/.env.local. Por defecto se usa la API real (T-1.11).
const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true'

export async function getApiStatus(): Promise<string> {
  const response = await fetch('/api/health')
  if (!response.ok) {
    throw new Error(`Error al consultar la API: ${response.status}`)
  }
  const data: HealthResponse = await response.json()
  return data.status
}

/** Mensaje para el agente según el error de la API (Contrato C). */
async function errorMessage(response: Response): Promise<string> {
  const body: ErrorResponse = await response.json().catch(() => ({}))
  const detail = typeof body.detail === 'string' ? body.detail : ''

  switch (response.status) {
    case 422: {
      // La API dice qué campo falla: "El ticket no es válido: subject".
      const field = detail.split(':').at(-1)?.trim()
      return field
        ? `The ticket is not valid: check the ${field}.`
        : 'The ticket is not valid.'
    }
    case 503:
      return 'This model is not available right now. For Qwen, start Ollama and set OLLAMA_ENABLED=true; otherwise, choose another model.'
    default:
      return 'Something went wrong on the server. Try again in a moment.'
  }
}

async function requestClassification(
  request: ClassifyRequest,
): Promise<ClassifyResponse> {
  if (USE_MOCK) {
    return classifyTicketMock(request)
  }

  let response: Response
  try {
    response = await fetch('/api/tickets/classify', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
    })
  } catch {
    throw new Error('Cannot reach the API. Check that the backend is running.')
  }
  if (!response.ok) {
    throw new Error(await errorMessage(response))
  }
  return response.json()
}

/**
 * Clasifica un ticket con `POST /api/tickets/classify` (Contrato C) y mide
 * cuánto tarda la petición completa.
 */
export async function classifyTicket(
  request: ClassifyRequest,
): Promise<Classification> {
  const start = performance.now()
  const result = await requestClassification(request)
  return {
    ...result,
    classifier: request.classifier ?? DEFAULT_MODEL,
    seconds: (performance.now() - start) / 1000,
  }
}
