import { productCode } from '../api/products'
import type { Ticket } from '../api/tickets'
import { formatWait, isWaitingTooLong, minutesWaiting } from '../queue'
import { LevelMeter } from './LevelMeter'

type QueueListProps = {
  tickets: Ticket[]
  selectedId: string | null
  onSelect: (id: string) => void
  /** Hora de referencia; en los tests se fija para que no cambie. */
  now?: Date
}

const DECISION_TEXT = { confirmed: 'Confirmed', corrected: 'Corrected' }

/** Filas de la cola: lo más prioritario arriba*/
export function QueueList({
  tickets,
  selectedId,
  onSelect,
  now = new Date(),
}: QueueListProps) {
  return (
    <ul>
      {tickets.map((ticket) => {
        const open = ticket.id === selectedId
        const late =
          ticket.status === 'waiting' &&
          isWaitingTooLong(ticket.received_at, now)

        return (
          <li key={ticket.id}>
            <button
              type="button"
              className={open ? 'mini-pass selected' : 'mini-pass'}
              aria-current={open ? 'true' : undefined}
              onClick={() => onSelect(ticket.id)}
            >
              <span className="mini-subject">{ticket.subject}</span>
              <span className="mini-line">
                <span>
                  <span className="group-code">
                    {productCode(ticket.product)}
                  </span>{' '}
                  {ticket.id}
                  {open && <span className="review-tag">Open</span>}
                </span>
                {ticket.status === 'waiting' ? (
                  <span className={late ? 'wait wait-late' : 'wait'}>
                    {late && <span aria-label="Waiting too long">⚠ </span>}
                    {formatWait(minutesWaiting(ticket.received_at, now))}
                  </span>
                ) : (
                  ticket.decision && (
                    <span>{DECISION_TEXT[ticket.decision]}</span>
                  )
                )}
              </span>
              <LevelMeter level={ticket.priority} />
            </button>
          </li>
        )
      })}
    </ul>
  )
}
