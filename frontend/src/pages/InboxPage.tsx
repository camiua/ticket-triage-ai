import { useEffect, useState } from 'react'
import { productCode } from '../api/products'
import { listTickets, type Ticket, type TicketStatus } from '../api/tickets'
import { QueueList } from '../components/QueueList'
import { WAIT_WARNING_MINUTES, formatWait, minutesWaiting } from '../queue'

const TABS: { id: TicketStatus; label: string }[] = [
  { id: 'waiting', label: 'Waiting' },
  { id: 'triaged', label: 'Triaged' },
]

/** Saludo según la hora del día. */
function greeting(now: Date): string {
  const hour = now.getHours()
  if (hour < 12) return 'Good morning'
  if (hour < 20) return 'Good afternoon'
  return 'Good evening'
}

/** Inbox (T-2.5): la cola de tickets ya clasificados y el ticket abierto. */
export function InboxPage() {
  const [tab, setTab] = useState<TicketStatus>('waiting')
  const [waiting, setWaiting] = useState<Ticket[]>([])
  const [triaged, setTriaged] = useState<Ticket[]>([])
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // Al abrir la página, pide las dos colas a la API a la vez.
  useEffect(() => {
    let ignore = false
    Promise.all([listTickets('waiting'), listTickets('triaged')])
      .then(([waitingTickets, triagedTickets]) => {
        if (ignore) return
        setWaiting(waitingTickets)
        setTriaged(triagedTickets)
      })
      .catch((err: unknown) => {
        if (ignore) return
        setError(err instanceof Error ? err.message : 'Unexpected error')
      })
      .finally(() => {
        if (!ignore) setLoading(false)
      })
    return () => {
      ignore = true
    }
  }, [])

  const tickets = tab === 'waiting' ? waiting : triaged
  const selected = [...waiting, ...triaged].find((t) => t.id === selectedId)
  const firstUp = waiting[0]
  const highPriority = waiting.filter((t) => t.priority === 'high').length
  const oldest = Math.max(
    0,
    ...waiting.map((t) => minutesWaiting(t.received_at)),
  )

  return (
    <div className="inbox-page">
      <section className="queue" aria-label="Ticket queue">
        <div className="tabs" role="tablist" aria-label="Queue">
          {TABS.map((item) => (
            <button
              key={item.id}
              type="button"
              role="tab"
              aria-selected={item.id === tab}
              className={item.id === tab ? 'tab active' : 'tab'}
              onClick={() => setTab(item.id)}
            >
              {item.label} (
              {item.id === 'waiting' ? waiting.length : triaged.length})
            </button>
          ))}
        </div>
        <p className="queue-hint">
          Priority first, then the one waiting longest
        </p>

        {loading ? (
          <p className="queue-empty">Loading the queue…</p>
        ) : error ? (
          <p className="error queue-error" role="alert">
            {error}
          </p>
        ) : tickets.length === 0 ? (
          <p className="queue-empty">
            {tab === 'waiting'
              ? 'All caught up. No tickets waiting.'
              : 'No tickets triaged yet.'}
          </p>
        ) : (
          <QueueList
            tickets={tickets}
            selectedId={selectedId}
            onSelect={setSelectedId}
          />
        )}
      </section>

      <main className={selected ? 'desk' : 'desk desk-center'}>
        {selected ? (
          <section aria-label="Open ticket">
            <h1 className="ticket-title">{selected.subject}</h1>
            <p>{selected.description}</p>
          </section>
        ) : (
          <section className="welcome" aria-labelledby="welcome-title">
            <h1 id="welcome-title">{greeting(new Date())}</h1>
            <p>
              Your queue is ready. Every ticket is already classified and sorted
              by priority.
            </p>
            <dl className="welcome-stats">
              <div>
                <dt>waiting</dt>
                <dd>{waiting.length}</dd>
              </div>
              <div>
                <dt>high priority</dt>
                <dd>{highPriority}</dd>
              </div>
              <div>
                <dt>oldest waiting</dt>
                <dd
                  className={oldest > WAIT_WARNING_MINUTES ? 'late' : undefined}
                >
                  {formatWait(oldest)}
                </dd>
              </div>
            </dl>
            <button
              type="button"
              className="primary"
              disabled={!firstUp}
              onClick={() => firstUp && setSelectedId(firstUp.id)}
            >
              Start with the most urgent <kbd>↵</kbd>
            </button>
            {firstUp && (
              <p className="welcome-next">
                First up: <strong>{firstUp.subject}</strong> ·{' '}
                {productCode(firstUp.product)} · {firstUp.priority} ·{' '}
                {formatWait(minutesWaiting(firstUp.received_at))}
              </p>
            )}
          </section>
        )}
      </main>
    </div>
  )
}
