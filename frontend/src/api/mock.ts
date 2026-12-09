import type { ClassifyRequest, ClassifyResponse, Level, ModelId } from './types'
import { DEFAULT_MODEL } from './models'

// Respuestas inventadas por modelo, para ver en la interfaz que cada modelo
// puede clasificar distinto el mismo ticket. No son resultados reales.
const EXAMPLES: Record<ModelId, [Level, Level, Level, number]> = {
  groq: ['high', 'high', 'medium', 4.2],
  qwen: ['high', 'medium', 'medium', 24.0],
  llama: ['medium', 'medium', 'low', 23.9],
  embeddings: ['medium', 'low', 'low', 0.03],
  tfidf: ['low', 'low', 'low', 0.01],
}

/**
 * Respuesta de ejemplo con la forma exacta del Contrato C.
 * Sirve para construir la interfaz antes de que exista la API real (T-1.11).
 */
export async function classifyTicketMock(
  request: ClassifyRequest,
): Promise<ClassifyResponse> {
  // Simula la espera de la red para poder ver el estado "Classifying…".
  await new Promise((resolve) => setTimeout(resolve, 800))

  const model = request.model ?? DEFAULT_MODEL
  const text = `${request.subject} ${request.description}`.toLowerCase()
  const product = text.includes('reten')
    ? 'ILM'
    : text.includes('data lake')
      ? 'Data Lakes'
      : text.includes('archiv')
        ? 'Archive'
        : text.includes('document')
          ? 'Documents'
          : 'Backup'
  const [severity, urgency, frustration, seconds] = EXAMPLES[model]
  return {
    product,
    severity,
    urgency,
    frustration,
    team: '',
    confidence: { product: 0, severity: 0, urgency: 0, frustration: 0 },
    needs_review: false,
    model,
    seconds,
  }
}
