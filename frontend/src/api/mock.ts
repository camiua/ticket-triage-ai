import type { ClassifyRequest, ClassifyResponse, Level } from './types'
import { DEFAULT_MODEL } from './models'

// Respuestas inventadas por clasificador, para trabajar en la interfaz sin
// arrancar el backend. No son resultados reales.
const EXAMPLES: Record<string, [Level, Level, Level]> = {
  groq: ['high', 'high', 'medium'],
  qwen: ['high', 'medium', 'medium'],
  tfidf: ['low', 'low', 'low'],
}

/** Respuesta de ejemplo con la forma exacta del Contrato C (nivel 1). */
export async function classifyTicketMock(
  request: ClassifyRequest,
): Promise<ClassifyResponse> {
  // Simula la espera de la red para poder ver el contador.
  await new Promise((resolve) => setTimeout(resolve, 800))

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
  const [severity, urgency, frustration] =
    EXAMPLES[request.classifier ?? DEFAULT_MODEL]
  return { product, severity, urgency, frustration, team: 'Support' }
}
