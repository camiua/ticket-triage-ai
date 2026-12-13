// Métricas de la comparativa de modelos (T-2.4): GET /api/metrics.

export type FieldName = 'product' | 'severity' | 'urgency' | 'frustration'

export const FIELDS: { id: FieldName; label: string }[] = [
  { id: 'product', label: 'Product' },
  { id: 'severity', label: 'Severity' },
  { id: 'urgency', label: 'Urgency' },
  { id: 'frustration', label: 'Frustration' },
]

/** Métricas de un valor de un campo (por ejemplo, Backup en product). */
export type ClassMetrics = {
  precision: number
  recall: number
  f1: number
  /** Tickets reales con ese valor. Con 0 no hay nada que medir. */
  support: number
}

/** Resultado de un enfoque en un conjunto (validation o test manual). */
export type ApproachResult = {
  name: string
  kind: string
  f1: Record<FieldName, number>
  f1_mean: number
  seconds_per_ticket: number
  per_class: Record<FieldName, Record<string, ClassMetrics>>
  /** Filas: valor real. Columnas: valor predicho. Mismo orden que labels. */
  confusion: Record<FieldName, { labels: string[]; matrix: number[][] }>
}

export type Comparison = {
  dataset: string
  tickets: number
  results: ApproachResult[]
}

export type Metrics = {
  validation: Comparison
  manual_test: Comparison
}

/** `GET /api/metrics`: las dos comparativas que genera `ml/src/compare.py`. */
async function fetchMetrics(): Promise<Metrics> {
  let response: Response
  try {
    response = await fetch('/api/metrics')
  } catch {
    throw new Error('Cannot reach the API. Check that the backend is running.')
  }
  if (response.status === 503) {
    throw new Error(
      'The model metrics are not available. Run ml/src/compare.py to generate them.',
    )
  }
  if (!response.ok) {
    throw new Error(
      'Something went wrong on the server. Try again in a moment.',
    )
  }
  const data = (await response.json()) as Partial<Metrics>
  if (!data.validation?.results || !data.manual_test?.results) {
    throw new Error('The model metrics have an unexpected format.')
  }
  return data as Metrics
}

/**
 * Las métricas no cambian mientras la app está abierta, así que se piden una
 * sola vez y se guardan. Si la petición falla, se olvida para reintentar.
 */
let cached: Promise<Metrics> | null = null

export function getMetrics(): Promise<Metrics> {
  cached ??= fetchMetrics().catch((err: unknown) => {
    cached = null
    throw err
  })
  return cached
}

/** Pide las métricas en segundo plano, para que Model quality abra al momento. */
export function preloadMetrics(): void {
  getMetrics().catch(() => {
    // Si falla, Model quality lo volverá a intentar y enseñará el error.
  })
}

/** Solo para los tests: empezar cada uno sin métricas guardadas. */
export function clearMetricsCache(): void {
  cached = null
}

const SHORT_NAMES: Record<string, string> = {
  'gpt-oss-20b (Groq)': 'Groq · gpt-oss-20b',
  'qwen2.5:3b': 'Qwen 2.5 3B',
  'llama3.2:3b': 'Llama 3.2 3B',
  'Embeddings + Regresión Logística (híbrido)': 'Embeddings + LogReg',
  'TF-IDF + Regresión Logística': 'TF-IDF + LogReg',
  'Modelo de referencia': 'Baseline',
}

const KINDS: Record<string, string> = {
  'LLM en la nube': 'Cloud LLM',
  'LLM local': 'Local LLM',
  'ML clásico': 'Classic ML',
  Referencia: 'Reference',
}

/** Nombre corto para la interfaz (en inglés, D-19). */
export function shortName(name: string): string {
  return SHORT_NAMES[name] ?? name
}

/** Tipo de enfoque en inglés. */
export function kindLabel(kind: string): string {
  return KINDS[kind] ?? kind
}

export function isBaseline(result: ApproachResult): boolean {
  return result.kind === 'Referencia'
}

/** El enfoque elegido: el de mayor F1 medio en validation (D-8, D-20). */
export function chosenApproach(comparison: Comparison): ApproachResult {
  return comparison.results
    .filter((result) => !isBaseline(result))
    .reduce((best, result) => (result.f1_mean > best.f1_mean ? result : best))
}
