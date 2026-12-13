import { vi } from 'vitest'
import type { Settings } from '../api/settings'
import type { ClassifierId } from '../api/types'

/** Una configuración de ejemplo para los tests; cada test cambia lo que necesita. */
export function makeSettings(changes: Partial<Settings> = {}): Settings {
  return {
    classifier: 'groq',
    fallback_to_tfidf: true,
    available: { groq: true, qwen: false, tfidf: true },
    ...changes,
  }
}

function json(body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status: 200,
    headers: { 'Content-Type': 'application/json' },
  })
}

/**
 * API falsa de Settings: GET devuelve la configuración actual y PUT devuelve
 * lo enviado, como el backend real.
 */
export function mockSettings(current: Settings) {
  return vi.spyOn(globalThis, 'fetch').mockImplementation(async (_url, init) => {
    if (init?.method === 'PUT') {
      const update = JSON.parse(String(init.body)) as {
        classifier: ClassifierId
        fallback_to_tfidf: boolean
      }
      return json({ ...current, ...update })
    }
    return json(current)
  })
}
