import { useEffect, useRef, useState } from 'react'
import { modelLabel } from '../api/models'
import { productCode } from '../api/products'
import type { Review } from '../api/review'
import {
  listTickets,
  triageTicket,
  type Decision,
  type Ticket,
  type TicketStatus,
} from '../api/tickets'
import { QueueList } from '../components/QueueList'
import { isButtonTarget, isPlainKey, isTypingTarget } from '../keyboard'
import { RoutingPass } from '../components/RoutingPass'
import { WAIT_WARNING_MINUTES, formatWait, minutesWaiting } from '../queue'

const TABS: { id: TicketStatus; label: string }[] = [
  { id: 'waiting', label: 'Waiting' },
  { id: 'triaged', label: 'Triaged' },
]

/** Cuántas decisiones recientes se muestran debajo de la tarjeta. */
const RECENT_DECISIONS = 4

/** Saludo según la hora del día. */
function greeting(now: Date): string {
  const hour = now.getHours()
  if (hour < 12) return 'Good morning'
  if (hour < 20) return 'Good afternoon'
  return 'Good evening'
}

/** Lo que ya decidió el agente sobre un ticket, en el formato de la tarjeta. */
function reviewOf(ticket: Ticket): Review {
  if (ticket.decision === 'corrected') {
    const { product, severity, urgency, frustration } = ticket
    return {
      status: 'corrected',
      values: { product, severity, urgency, frustration },
    }
  }
  if (ticket.decision === 'confirmed') return { status: 'confirmed' }
  return { status: 'pending' }
}

/** Última línea de la tarjeta: quién sugirió la clasificación. */
function cardMeta(ticket: Ticket): string {
  const model = modelLabel(ticket.classifier)
  if (ticket.decision === 'corrected') {
    return `Corrected by the agent. ${model} suggested ${ticket.suggestion.product}, ${ticket.suggestion.severity} severity.`
  }
  if (ticket.decision === 'confirmed') {
    return `Suggested by ${model} · confirmed by the agent`
  }
  return `Suggested by ${model}`
}

/** "just now", "2 min ago", "1 h 12 min ago". */
function ago(date: string): string {
  const minutes = minutesWaiting(date)
  return minutes < 1 ? 'just now' : `${formatWait(minutes)} ago`
}

type InboxPageProps = {
  /** Oculta la página sin perder su estado (al ir a otra pantalla). */
  hidden?: boolean
  /** Avisa de cuántos tickets esperan, para el contador de la barra lateral. */
  onWaitingChange?: (count: number) => void
}

/** Inbox (T-2.5): la cola de tickets ya clasificados y el ticket abierto. */
export function InboxPage({ hidden = false, onWaitingChange }: InboxPageProps) {
  const [tab, setTab] = useState<TicketStatus>('waiting')
  const [waiting, setWaiting] = useState<Ticket[]>([])
  const [triaged, setTriaged] = useState<Ticket[]>([])
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  /** El último ticket enrutado, para el aviso verde. */
  const [lastRouted, setLastRouted] = useState<Ticket | null>(null)
  /** Cuándo abrió el agente la app: "Your session" cuenta desde aquí. */
  const [sessionStart] = useState(() => Date.now())
  /** Título del ticket abierto: recibe el foco al abrir cada ticket. */
  const titleRef = useRef<HTMLHeadingElement>(null)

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

  // El contador de la barra lateral sigue a la cola.
  useEffect(() => {
    if (!loading) onWaitingChange?.(waiting.length)
  }, [loading, waiting.length, onWaitingChange])

  // Al abrir un ticket, el foco pasa a su título: los atajos (↵, E) actúan
  // sobre él y un lector de pantalla anuncia el ticket nuevo.
  useEffect(() => {
    if (!hidden && selectedId) titleRef.current?.focus()
  }, [hidden, selectedId])

  // Atajos de la cola: ↵ empieza por el más urgente; J / K, siguiente / anterior.
  useEffect(() => {
    if (hidden) return
    function onKeyDown(event: KeyboardEvent) {
      if (!isPlainKey(event) || isTypingTarget(event.target)) return
      const position = waiting.findIndex((t) => t.id === selectedId)
      if (
        event.key === 'Enter' &&
        !selectedId &&
        waiting[0] &&
        !isButtonTarget(event.target)
      ) {
        event.preventDefault()
        setSelectedId(waiting[0].id)
      } else if (event.key === 'j' || event.key === 'J') {
        const next = waiting[position + 1] ?? waiting[0]
        if (next && next.id !== selectedId) setSelectedId(next.id)
      } else if ((event.key === 'k' || event.key === 'K') && position > 0) {
        setSelectedId(waiting[position - 1].id)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [hidden, waiting, selectedId])

  /**
   * Guarda la decisión del agente (PATCH) y mueve el ticket a Triaged con lo
   * que devuelve la API. Si el ticket estaba esperando, abre el siguiente.
   */
  async function decide(ticket: Ticket, decision: Decision) {
    setActionError(null)
    const next = waiting.find((t) => t.id !== ticket.id)
    try {
      const updated = await triageTicket(ticket.id, decision)
      setWaiting((previous) => previous.filter((t) => t.id !== updated.id))
      setTriaged((previous) => [
        updated,
        ...previous.filter((t) => t.id !== updated.id),
      ])
      setLastRouted(updated)
      if (ticket.status === 'waiting') {
        setSelectedId(next?.id ?? null)
      }
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Unexpected error')
    }
  }

  const tickets = tab === 'waiting' ? waiting : triaged
  const selected = [...waiting, ...triaged].find((t) => t.id === selectedId)
  const firstUp = waiting[0]
  const nextUp = waiting.find((t) => t.id !== selectedId)
  const recent = triaged.slice(0, RECENT_DECISIONS)
  const session = triaged.filter(
    (t) => t.reviewed_at !== null && Date.parse(t.reviewed_at) >= sessionStart,
  )
  const unchanged = session.filter((t) => t.decision === 'confirmed').length
  const highPriority = waiting.filter((t) => t.priority === 'high').length
  const oldest = Math.max(
    0,
    ...waiting.map((t) => minutesWaiting(t.received_at)),
  )

  return (
    <div className="inbox-page" hidden={hidden}>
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

        <div className="queue-scroll">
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
        </div>

        {(selected || session.length > 0) && (
          <section className="session" aria-labelledby="session-title">
            <h2 id="session-title">Your session today</h2>
            <dl>
              <div>
                <dt>triaged</dt>
                <dd>{session.length}</dd>
              </div>
              <div>
                <dt>confirmed unchanged</dt>
                <dd>
                  {unchanged} of {session.length}
                </dd>
              </div>
              <div>
                <dt>corrected</dt>
                <dd>{session.length - unchanged}</dd>
              </div>
            </dl>
          </section>
        )}
      </section>

      <main className={selected ? 'desk' : 'desk desk-center'}>
        {selected ? (
          <section aria-label="Open ticket" className="ticket-view">
            <p className="ticket-meta">
              <span className="open-pill">Open · you</span>
              {selected.id} ·{' '}
              {selected.status === 'waiting'
                ? `received ${ago(selected.received_at)}`
                : `triaged ${ago(selected.reviewed_at ?? selected.received_at)}`}
            </p>
            <h1 className="ticket-title" ref={titleRef} tabIndex={-1}>
              {selected.subject}
            </h1>
            <p className="ticket-description">{selected.description}</p>

            <RoutingPass
              key={`${selected.id}-${selected.decision ?? 'pending'}`}
              request={{
                subject: selected.subject,
                description: selected.description,
              }}
              result={{
                ...selected.suggestion,
                team: selected.team,
                classifier: selected.classifier,
                seconds: 0,
              }}
              review={reviewOf(selected)}
              meta={cardMeta(selected)}
              destination={`${selected.team} team`}
              stub={{ label: 'Priority', level: selected.priority }}
              shortcuts={!hidden}
              onConfirm={() => decide(selected, { decision: 'confirmed' })}
              onCorrect={(values) =>
                decide(selected, { decision: 'corrected', ...values })
              }
            />
            {actionError && (
              <p className="error" role="alert">
                {actionError}
              </p>
            )}

            {nextUp && (
              <div className="next-bar">
                <p>
                  Next in queue · <strong>{nextUp.subject}</strong> ·{' '}
                  {productCode(nextUp.product)} · {nextUp.priority} ·{' '}
                  {formatWait(minutesWaiting(nextUp.received_at))}
                </p>
                <button type="button" onClick={() => setSelectedId(nextUp.id)}>
                  Open next <kbd aria-hidden="true">J</kbd>
                </button>
              </div>
            )}

            {lastRouted && <RoutedToast ticket={lastRouted} />}

            {recent.length > 0 && (
              <RecentDecisions tickets={recent} onEdit={setSelectedId} />
            )}
          </section>
        ) : (
          <section className="welcome" aria-labelledby="welcome-title">
            {lastRouted && <RoutedToast ticket={lastRouted} />}
            <h1 id="welcome-title">{greeting(new Date())}</h1>
            <p>
              {firstUp
                ? 'Your queue is ready. Every ticket is already classified and sorted by priority.'
                : 'All caught up. New tickets will appear here, already classified.'}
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
              Start with the most urgent <kbd aria-hidden="true">↵</kbd>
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

/** Aviso verde tras enrutar un ticket: confirma al agente adónde fue. */
function RoutedToast({ ticket }: { ticket: Ticket }) {
  return (
    <p className="routed-toast" role="status">
      ✓ Previous ticket routed to {ticket.team} · {ticket.product}{' '}
      <span>(“{ticket.subject}”)</span>
    </p>
  )
}

type RecentDecisionsProps = {
  tickets: Ticket[]
  onEdit: (id: string) => void
}

/** Las últimas decisiones del agente, por si quiere cambiar alguna. */
function RecentDecisions({ tickets, onEdit }: RecentDecisionsProps) {
  return (
    <section className="recent" aria-labelledby="recent-title">
      <h2 id="recent-title">Your recent decisions</h2>
      <ul>
        {tickets.map((ticket) => (
          <li key={ticket.id}>
            <span className="group-code">{productCode(ticket.product)}</span>
            <span className="recent-subject">{ticket.subject}</span>
            <span className={`recent-decision recent-${ticket.decision}`}>
              {ticket.decision === 'corrected' ? '✎ Corrected' : '✓ Confirmed'}{' '}
              · → {ticket.team}
            </span>
            <span className="recent-ago">
              {ticket.reviewed_at ? ago(ticket.reviewed_at) : ''}
            </span>
            <button
              type="button"
              onClick={() => onEdit(ticket.id)}
              aria-label={`Edit decision on ${ticket.subject}`}
            >
              Edit
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}
