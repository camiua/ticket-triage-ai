import { useState } from 'react'
import { classifyTicket } from './api/client'
import { MODELS } from './api/models'
import { PRODUCTS, productCode } from './api/products'
import type { Review, Routing } from './api/review'
import type { ClassifyRequest, ClassifyResponse } from './api/types'
import { LevelMeter } from './components/LevelMeter'
import { RoutingPass } from './components/RoutingPass'
import { TicketForm } from './components/TicketForm'
import './App.css'

/** Un ticket clasificado en esta sesión (solo en memoria, no se guarda). */
type Classified = {
  id: number
  request: ClassifyRequest
  result: ClassifyResponse
  review: Review
}

const REVIEW_TEXT: Record<Review['status'], string> = {
  pending: 'To review',
  confirmed: 'Confirmed',
  corrected: 'Corrected',
}

function modelLabel(id: string) {
  return MODELS.find((option) => option.id === id)?.label ?? id
}

function App() {
  const [history, setHistory] = useState<Classified[]>([])
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const selected = history.find((item) => item.id === selectedId) ?? null
  const groups = PRODUCTS.map((product) => ({
    product,
    items: history.filter((item) => finalRouting(item).product === product),
  })).filter((group) => group.items.length > 0)

  function updateReview(id: number, review: Review) {
    setHistory((previous) =>
      previous.map((item) => (item.id === id ? { ...item, review } : item)),
    )
  }

  /** Producto final: el corregido por el agente, si lo hay. */
  function finalRouting(item: Classified): Routing {
    return item.review.status === 'corrected' ? item.review.values : item.result
  }

  async function handleClassify(request: ClassifyRequest) {
    setLoading(true)
    setError(null)
    try {
      const result = await classifyTicket(request)
      const item: Classified = {
        id: Date.now(),
        request,
        result,
        review: { status: 'pending' },
      }
      setHistory((previous) => [item, ...previous])
      setSelectedId(item.id)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unexpected error')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="shell">
      <nav className="sidebar" aria-label="Main">
        <span className="wordmark">TriageAI</span>
        <a className="nav-item active" href="#" aria-current="page">
          Classify
        </a>
        <p className="sidebar-foot">Prototype for Syntax CxLink support</p>
      </nav>

      <section
        className="queue"
        aria-label="Tickets classified in this session"
      >
        <h2>This session</h2>
        {groups.length === 0 ? (
          <p className="queue-empty">
            Classified tickets are sorted here by product. Classify the same
            ticket with several models to compare them.
          </p>
        ) : (
          groups.map((group) => (
            <div key={group.product} className="queue-group">
              <h3>
                <span className="group-code">{productCode(group.product)}</span>
                {group.product}
              </h3>
              <ul>
                {group.items.map((item) => (
                  <li key={item.id}>
                    <button
                      type="button"
                      className={
                        item.id === selectedId
                          ? 'mini-pass selected'
                          : 'mini-pass'
                      }
                      onClick={() => setSelectedId(item.id)}
                    >
                      <span className="mini-subject">
                        {item.request.subject}
                      </span>
                      <span className="mini-line">
                        <span>
                          {modelLabel(item.result.model)}
                          <span
                            className={`review-tag review-${item.review.status}`}
                          >
                            {REVIEW_TEXT[item.review.status]}
                          </span>
                        </span>
                        <LevelMeter level={finalRouting(item).severity} />
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          ))
        )}
      </section>

      <main className="desk">
        <section className="composer" aria-label="New ticket">
          <TicketForm onSubmit={handleClassify} loading={loading} />
        </section>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        {selected && (
          <RoutingPass
            key={selected.id}
            request={selected.request}
            result={selected.result}
            review={selected.review}
            onConfirm={() => updateReview(selected.id, { status: 'confirmed' })}
            onCorrect={(values) =>
              updateReview(selected.id, { status: 'corrected', values })
            }
          />
        )}
      </main>
    </div>
  )
}

export default App
