// Tipos del Contrato C (spec §1.4) para clasificar un ticket.

/** Clasificadores que ofrece la API (T-1.11). */
export type ClassifierId = 'groq' | 'qwen' | 'tfidf'

/** Lo que el formulario envía a `POST /api/tickets/classify`. */
export type ClassifyRequest = {
  subject: string
  description: string
  /** Si se omite, la API usa Groq, el clasificador por defecto (D-20). */
  classifier?: ClassifierId
}

export type Level = 'low' | 'medium' | 'high'

/** Lo que devuelve la API: los cuatro campos y el equipo (T-2.2). */
export type ClassifyResponse = {
  product: string
  severity: Level
  urgency: Level
  frustration: Level
  team: string
}

/**
 * La respuesta de la API más lo que añade el frontend: qué clasificador se
 * usó y cuánto tardó la petición completa, medido en el navegador.
 */
export type Classification = ClassifyResponse & {
  classifier: ClassifierId
  seconds: number
}
