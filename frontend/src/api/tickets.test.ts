import { afterEach, describe, expect, it, vi } from 'vitest'
import { listTickets, triageTicket } from './tickets'

/** Sustituye la API real por una respuesta fija (no hace falta el backend). */
function mockApi(status: number, body: unknown) {
  return vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    new Response(JSON.stringify(body), {
      status,
      headers: { 'Content-Type': 'application/json' },
    }),
  )
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('Inbox API', () => {
  it('asks for the tickets of one status', async () => {
    const fetch = mockApi(200, [])

    await listTickets('waiting')

    expect(fetch).toHaveBeenCalledWith('/api/tickets?status=waiting', undefined)
  })

  it('sends a correction with the four fields', async () => {
    const fetch = mockApi(200, {})
    const correction = {
      decision: 'corrected',
      product: 'Backup',
      severity: 'high',
      urgency: 'high',
      frustration: 'low',
    } as const

    await triageTicket('T-0001', correction)

    const [url, init] = fetch.mock.calls[0]
    expect(url).toBe('/api/tickets/T-0001')
    expect(init?.method).toBe('PATCH')
    expect(JSON.parse(init?.body as string)).toEqual(correction)
  })

  it('explains when the ticket no longer exists', async () => {
    mockApi(404, { detail: 'Ticket no encontrado.' })

    await expect(
      triageTicket('T-9999', { decision: 'confirmed' }),
    ).rejects.toThrow('This ticket no longer exists')
  })
})
