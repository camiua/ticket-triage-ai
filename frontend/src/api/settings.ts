// Configuración del clasificador (T-3.2): modelo del triaje y respaldo.
import type { ClassifierId } from './types'

/** Los clasificadores que acepta la API (T-1.11), en el orden que se muestran. */
export const CLASSIFIERS: ClassifierId[] = ['groq', 'qwen', 'tfidf']

/** `GET /api/settings`: la configuración actual y qué modelos están disponibles. */
export type Settings = {
  classifier: ClassifierId
  fallback_to_tfidf: boolean
  /** Disponibilidad real en este entorno, por clasificador. */
  available: Record<ClassifierId, boolean>
}

/** `PUT /api/settings`: lo que se guarda (el backend solo espera estos dos campos). */
export type SettingsUpdate = {
  classifier: ClassifierId
  fallback_to_tfidf: boolean
}

function isSettings(value: unknown): value is Settings {
  if (typeof value !== 'object' || value === null) return false
  const data = value as Record<string, unknown>
  const available = data.available
  if (typeof available !== 'object' || available === null) return false
  return (
    CLASSIFIERS.includes(data.classifier as ClassifierId) &&
    typeof data.fallback_to_tfidf === 'boolean' &&
    CLASSIFIERS.every(
      (id) => typeof (available as Record<string, unknown>)[id] === 'boolean',
    )
  )
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(url, init)
  } catch {
    throw new Error('Cannot reach the API. Check that the backend is running.')
  }
  if (!response.ok) {
    // El backend explica en `detail` por qué no se puede guardar (por ejemplo,
    // un clasificador que no está disponible en este entorno).
    let detail: unknown
    try {
      const body = (await response.json()) as { detail?: unknown }
      detail = body.detail
    } catch {
      // Sin cuerpo JSON: se usa el mensaje genérico.
    }
    if (typeof detail === 'string') throw new Error(detail)
    throw new Error('Something went wrong on the server. Try again in a moment.')
  }
  return response.json()
}

/** `GET /api/settings`: configuración actual y disponibilidad de cada modelo. */
export async function getSettings(): Promise<Settings> {
  const settings = await request<unknown>('/api/settings')
  if (!isSettings(settings)) {
    throw new Error('The API returned settings in an unexpected format.')
  }
  return settings
}

/** `PUT /api/settings`: guarda el modelo y el respaldo. */
export async function updateSettings(update: SettingsUpdate): Promise<Settings> {
  const settings = await request<unknown>('/api/settings', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(update),
  })
  if (!isSettings(settings)) {
    throw new Error('The API returned settings in an unexpected format.')
  }
  return settings
}
