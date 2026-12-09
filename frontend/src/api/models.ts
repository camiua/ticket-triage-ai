import type { ModelId } from './types'

type ModelOption = {
  id: ModelId
  label: string
  /** Nombre corto para el selector. */
  short: string
  /** Dónde se ejecuta: explica por qué tarda más o menos. */
  where: string
  /** Tiempo medio por ticket medido en la comparativa (T-1.10). */
  speed: string
}

// Opciones del selector. El primero es el modelo por defecto (D-20).
export const MODELS: ModelOption[] = [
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
    where: 'local',
    speed: '~24 s',
  },
  {
    id: 'llama',
    label: 'llama3.2:3b',
    short: 'Llama',
    where: 'local',
    speed: '~24 s',
  },
  {
    id: 'embeddings',
    label: 'Embeddings + logistic regression',
    short: 'Embeddings',
    where: 'classic ML',
    speed: 'instant',
  },
  {
    id: 'tfidf',
    label: 'TF-IDF + logistic regression',
    short: 'TF-IDF',
    where: 'classic ML',
    speed: 'instant',
  },
]

export const DEFAULT_MODEL: ModelId = MODELS[0].id
