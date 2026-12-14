import type { Metrics } from '../api/metrics'

/** Lo que las tarjetas de Settings leen de cada resultado. */
type CardResult = {
  name: string
  f1_mean: number
  seconds_per_ticket: number
}

const REAL_RESULTS: CardResult[] = [
  { name: 'gpt-oss-20b (Groq)', f1_mean: 0.6131, seconds_per_ticket: 4.219 },
  { name: 'qwen2.5:3b', f1_mean: 0.5616, seconds_per_ticket: 24.047 },
  {
    name: 'TF-IDF + Regresión Logística',
    f1_mean: 0.3345,
    seconds_per_ticket: 0.0002,
  },
]

function comparison(results: CardResult[]) {
  return { dataset: 'validation', tickets: 300, results }
}

/**
 * Métricas mínimas para las tarjetas de Settings: solo lo que se muestra
 * (nombre, F1 medio y segundos por ticket). El componente no lee el resto.
 */
export function makeMetrics(results: CardResult[] = REAL_RESULTS): Metrics {
  return {
    validation: comparison(results),
    manual_test: comparison(results),
  } as unknown as Metrics
}
