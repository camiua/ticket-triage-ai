// Tipos del Contrato C (spec §1.4) para clasificar un ticket.

/** Lo que el formulario envía a `POST /api/tickets/classify`. */
export type ClassifyRequest = {
  subject: string
  description: string
  /** Modelo con el que clasificar. Si se omite, la API usa el de por defecto (D-20). */
  model?: ModelId
}

export type Level = 'low' | 'medium' | 'high'

/** Lo que devuelve la API. `team`, `confidence` y `needs_review` llegan en los niveles 2 y 3. */
export type ClassifyResponse = {
  product: string
  severity: Level
  urgency: Level
  frustration: Level
  team: string
  confidence: Record<'product' | 'severity' | 'urgency' | 'frustration', number>
  needs_review: boolean
  /** Modelo que se ha usado y segundos que ha tardado (pendiente de añadir al Contrato C). */
  model: ModelId
  seconds: number
}

export type ModelId = 'groq' | 'qwen' | 'llama' | 'embeddings' | 'tfidf'
