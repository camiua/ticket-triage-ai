import type { ClassifierId } from './types'

type ClassifierOption = {
  id: ClassifierId
  /** Nombre completo, para la tarjeta de resultado. */
  label: string
  /** Nombre corto, para el selector. */
  short: string
  /** Dónde se ejecuta: explica por qué tarda más o menos. */
  where: string
  /** Tiempo orientativo por ticket, medido en la comparativa (T-1.10). */
  speed: string
}

// Los clasificadores de la API (T-1.11). El primero es el de por defecto (D-20).
export const MODELS: ClassifierOption[] = [
  {
    id: 'groq',
    label: 'gpt-oss-20b',
    short: 'Groq',
    where: 'cloud',
    speed: '~4 s',
  },
  {
    id: 'qwen',
    label: 'qwen2.5:3b',
    short: 'Qwen',
    where: 'local only',
    speed: '~15-25 s',
  },
  {
    id: 'tfidf',
    label: 'TF-IDF + logistic regression',
    short: 'TF-IDF',
    where: 'classic ML',
    speed: 'instant',
  },
]

export const DEFAULT_MODEL: ClassifierId = MODELS[0].id

export function modelLabel(id: string): string {
  return MODELS.find((option) => option.id === id)?.label ?? id
}
