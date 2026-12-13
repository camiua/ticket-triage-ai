import { productCode } from '../api/products'
import type { Ticket } from '../api/tickets'
import type { Level } from '../api/types'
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

/** Los grupos de la cola, de la prioridad más alta a la más baja. */
const PRIORITY_GROUPS: Level[] = ['high', 'medium', 'low']

/**
 * La cola agrupada por prioridad (Contrato D). Dentro de cada grupo se
 * mantiene el orden del backend: el que más espera, primero.
 */
export function QueueList({
  tickets,
  selectedId,
  onSelect,
  now = new Date(),
}: QueueListProps) {
  const groups = PRIORITY_GROUPS.map((priority) => ({
    priority,
    items: tickets.filter((ticket) => ticket.priority === priority),
  })).filter((group) => group.items.length > 0)

  return (
    <>
      {groups.map((group) => (
        <section
          key={group.priority}
          className="queue-group"
          aria-label={`${group.priority} priority`}
        >
          <h3 className="priority-head">
            <LevelMeter level={group.priority} />
            <span>{group.items.length}</span>
          </h3>
          <ul>
            {group.items.map((ticket) => {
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
                    <span className="mini-top">
                      <span className="mini-subject">{ticket.subject}</span>
                      {open && <span className="open-pill">Open</span>}
                    </span>
                    <span className="mini-line">
                      <span>
                        <span className="group-code">
                          {productCode(ticket.product)}
                        </span>{' '}
                        {ticket.id}
                      </span>
                      {ticket.status === 'waiting' ? (
                        <span className={late ? 'wait wait-late' : 'wait'}>
                          {late && (
                            <span aria-label="Waiting too long">⚠ </span>
                          )}
                          {formatWait(minutesWaiting(ticket.received_at, now))}
                        </span>
                      ) : (
                        ticket.decision && (
                          <span>{DECISION_TEXT[ticket.decision]}</span>
                        )
                      )}
                    </span>
                  </button>
                </li>
              )
            })}
          </ul>
        </section>
      ))}
    </>
  )
}
