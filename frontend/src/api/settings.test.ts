import { describe, expect, it, vi } from 'vitest'
import { makeSettings } from '../test/settings'
import { getSettings, updateSettings } from './settings'

/** Sustituye la API real por una respuesta fija (no hace falta el backend). */
function mockApi(status: number, body: unknown) {
  return vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    new Response(JSON.stringify(body), {
      status,
      headers: { 'Content-Type': 'application/json' },
    }),
  )
}

describe('Settings API', () => {
  it('reads the current settings', async () => {
    const settings = makeSettings()
    const fetch = mockApi(200, settings)

    await expect(getSettings()).resolves.toEqual(settings)
    expect(fetch).toHaveBeenCalledWith('/api/settings', undefined)
  })

  it('saves the model and the fallback', async () => {
    const fetch = mockApi(
      200,
      makeSettings({ classifier: 'tfidf', fallback_to_tfidf: false }),
    )
    const update = { classifier: 'tfidf', fallback_to_tfidf: false } as const

    await updateSettings(update)

    const [url, init] = fetch.mock.calls[0]
    expect(url).toBe('/api/settings')
    expect(init?.method).toBe('PUT')
    expect(JSON.parse(init?.body as string)).toEqual(update)
  })

  it('shows why the backend rejected the model', async () => {
    mockApi(422, {
      detail: "El clasificador 'qwen' no está disponible en este entorno.",
    })

    await expect(
      updateSettings({ classifier: 'qwen', fallback_to_tfidf: true }),
    ).rejects.toThrow("El clasificador 'qwen' no está disponible")
  })

  it('rejects a response in an unexpected format', async () => {
    mockApi(200, { classifier: 'nope', fallback_to_tfidf: true })

    await expect(getSettings()).rejects.toThrow('unexpected format')
  })
})
