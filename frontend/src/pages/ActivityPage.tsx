import { useEffect, useState, type ReactNode } from 'react'
import { listTickets, type Ticket } from '../api/tickets'
import {
  HIGH_PRIORITY_TARGET_MINUTES,
  percent,
  summarize,
  triagedToday,
} from '../activity'
import { LevelMeter } from '../components/LevelMeter'
import type { Page } from '../pages'
import {
  WAIT_WARNING_MINUTES,
  formatWait,
  isWaitingTooLong,
  minutesWaiting,
} from '../queue'

type ActivityPageProps = {
  /** Para los enlaces a otras pantallas (Inbox, Model quality). */
  onNavigate: (page: Page) => void
}

/** "Sunday 13 December". */
function todayLabel(now: Date): string {
  return now.toLocaleDateString('en-GB', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  })
}

/** Una fila de barra: nombre, barra proporcional y valor. */
function BarRow({
  label,
  value,
  max,
  display,
  note,
  className,
}: {
  label: ReactNode
  value: number
  max: number
  display: string
  note?: string
  className?: string
}) {
  const width = max === 0 ? 0 : Math.round((value / max) * 100)
  return (
    <li className="bar-row">
      <span className="bar-label">{label}</span>
      <span className="bar-track">
        <span
          className={className ? `bar-fill ${className}` : 'bar-fill'}
          style={{ width: `${width}%` }}
        />
      </span>
      <span className="bar-value">
        {display}
        {note && <span className="bar-note">{note}</span>}
      </span>
    </li>
  )
}

/**
 * My activity (T-3.5): el día del agente, calculado en el frontend a partir
 * de GET /api/tickets (D-22). Se piden los datos cada vez que se abre, porque
 * cambian con cada decisión.
 */
export function ActivityPage({ onNavigate }: ActivityPageProps) {
  const [waiting, setWaiting] = useState<Ticket[] | null>(null)
  const [triaged, setTriaged] = useState<Ticket[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let ignore = false
    Promise.all([listTickets('waiting'), listTickets('triaged')])
      .then(([waitingTickets, triagedTickets]) => {
        if (ignore) return
        setWaiting(waitingTickets)
        setTriaged(triagedTickets)
      })
      .catch((err: unknown) => {
        if (!ignore) {
          setError(err instanceof Error ? err.message : 'Unexpected error')
        }
      })
    return () => {
      ignore = true
    }
  }, [])

  const now = new Date()

  if (error) {
    return (
      <main className="activity-page">
        <h1 className="activity-title">My activity</h1>
        <p className="error" role="alert">
          {error}
        </p>
      </main>
    )
  }

  if (!waiting) {
    return <main className="activity-page" aria-busy="true" />
  }

  const today = triagedToday(triaged, now)
  const summary = summarize(today)
  const oldest = Math.max(
    0,
    ...waiting.map((t) => minutesWaiting(t.received_at, now)),
  )
  const anyLate = waiting.some((t) => isWaitingTooLong(t.received_at, now))
  const maxProduct = Math.max(0, ...summary.byProduct.map((p) => p.count))
  const maxPriority = Math.max(0, ...summary.byPriority.map((p) => p.count))

  return (
    <main className="activity-page">
      <header>
        <h1 className="activity-title">My activity</h1>
        <p className="activity-date">{todayLabel(now)} · your work today</p>
      </header>

      <section className="right-now" aria-label="Right now">
        <strong>Right now</strong>
        <span>
          <span className="big">{waiting.length}</span> waiting
        </span>
        <span>
          <span className={anyLate ? 'big late' : 'big'}>
            {formatWait(oldest)}
          </span>{' '}
          oldest ticket waiting
        </span>
        <button
          type="button"
          className="link-button"
          onClick={() => onNavigate('inbox')}
        >
          Open the inbox
        </button>
      </section>

      {summary.total === 0 ? (
        <section className="activity-empty">
          <h2>No tickets triaged yet today</h2>
          <p>Your day will appear here as you confirm or correct tickets.</p>
        </section>
      ) : (
        <>
          <dl className="activity-stats">
            <div>
              <dt>tickets you triaged</dt>
              <dd>{summary.total}</dd>
            </div>
            <div>
              <dt>
                you confirmed without changes ({summary.unchanged} of{' '}
                {summary.total})
              </dt>
              <dd>{percent(summary.unchanged, summary.total)} %</dd>
            </div>
            <div>
              <dt>average wait until triage</dt>
              <dd
                className={
                  (summary.averageWait ?? 0) > WAIT_WARNING_MINUTES
                    ? 'late'
                    : undefined
                }
              >
                {formatWait(summary.averageWait ?? 0)}
              </dd>
            </div>
            <div>
              <dt>
                high-priority triaged within {HIGH_PRIORITY_TARGET_MINUTES} min
              </dt>
              <dd
                className={
                  summary.high.total > 0 &&
                  summary.high.onTime === summary.high.total
                    ? 'good'
                    : undefined
                }
              >
                {summary.high.onTime} of {summary.high.total}
              </dd>
            </div>
          </dl>

          <section className="card" aria-labelledby="kept-title">
            <div className="section-head">
              <h2 id="kept-title" className="section-title">
                How often you kept TriageAI’s suggestion
              </h2>
              <button
                type="button"
                className="link-button"
                onClick={() => onNavigate('models')}
              >
                Compare with the model tests
              </button>
            </div>
            <ul className="bar-list">
              {summary.keptByField.map((field) => (
                <BarRow
                  key={field.id}
                  label={field.label}
                  value={field.kept}
                  max={field.total}
                  display={`${percent(field.kept, field.total)} %`}
                  note={`${field.kept} of ${field.total}`}
                  className="kept"
                />
              ))}
            </ul>
            <p className="chart-note">
              Every correction is stored with the original suggestion, so it can
              be used to improve the model.
            </p>
          </section>

          <div className="activity-pair">
            <section className="card" aria-labelledby="product-title">
              <h2 id="product-title" className="section-title">
                You triaged, by product
              </h2>
              <ul className="bar-list">
                {summary.byProduct.map((p) => (
                  <BarRow
                    key={p.name}
                    label={p.name}
                    value={p.count}
                    max={maxProduct}
                    display={String(p.count)}
                  />
                ))}
              </ul>
            </section>
            <section className="card" aria-labelledby="priority-title">
              <h2 id="priority-title" className="section-title">
                You triaged, by priority
              </h2>
              <ul className="bar-list">
                {summary.byPriority.map((p) => (
                  <BarRow
                    key={p.level}
                    label={<LevelMeter level={p.level} />}
                    value={p.count}
                    max={maxPriority}
                    display={String(p.count)}
                    className={`priority-${p.level}`}
                  />
                ))}
              </ul>
            </section>
          </div>
        </>
      )}
    </main>
  )
}
