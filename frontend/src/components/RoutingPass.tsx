import { useEffect, useState } from 'react'
import { modelLabel } from '../api/models'
import { PRODUCTS, productCode } from '../api/products'
import { LEVELS, type Review, type Routing } from '../api/review'
import type { Classification, ClassifyRequest, Level } from '../api/types'
import { isButtonTarget, isPlainKey, isTypingTarget } from '../keyboard'
import { LevelMeter } from './LevelMeter'

type Props = {
  request: ClassifyRequest
  result: Classification
  review: Review
  onConfirm: () => void
  onCorrect: (values: Routing) => void
  /** Última línea de la tarjeta; si no se pasa, el modelo y el tiempo. */
  meta?: string
  /** Equipo de destino ("Support team"); si no se pasa, el asunto. */
  destination?: string
  /** Nivel del talón; si no se pasa, la severidad. */
  stub?: { label: string; level: Level }
  /** Muestra las teclas de los atajos y las activa: ↵ confirma, E corrige, Esc cancela. */
  shortcuts?: boolean
}

const FIELDS = [
  { key: 'severity', label: 'Severity' },
  { key: 'urgency', label: 'Urgency' },
  { key: 'frustration', label: 'Frustration' },
] as const

/**
 * El resultado como una tarjeta de embarque: el ticket y su destino.
 * El talón es donde el agente confirma o corrige la sugerencia.
 */
export function RoutingPass({
  request,
  result,
  review,
  onConfirm,
  onCorrect,
  meta,
  destination,
  stub,
  shortcuts = false,
}: Props) {
  const suggested: Routing = {
    product: result.product,
    severity: result.severity,
    urgency: result.urgency,
    frustration: result.frustration,
  }
  const final = review.status === 'corrected' ? review.values : suggested
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState<Routing>(final)
  const model = modelLabel(result.classifier)
  const code = productCode(final.product)

  function startEditing() {
    setDraft(final)
    setEditing(true)
  }

  function save() {
    onCorrect(draft)
    setEditing(false)
  }

  // Atajos de la tarjeta (solo si se activan, como en el Inbox).
  useEffect(() => {
    if (!shortcuts) return
    function onKeyDown(event: KeyboardEvent) {
      if (!isPlainKey(event)) return
      if (editing) {
        if (event.key === 'Escape') setEditing(false)
        return
      }
      if (isTypingTarget(event.target)) return
      if (
        event.key === 'Enter' &&
        review.status === 'pending' &&
        !isButtonTarget(event.target)
      ) {
        event.preventDefault()
        onConfirm()
      } else if (event.key === 'e' || event.key === 'E') {
        event.preventDefault()
        setDraft(final)
        setEditing(true)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [shortcuts, editing, review.status, onConfirm, final])

  return (
    <section className="pass" aria-live="polite" aria-label="Triage suggestion">
      <div className="pass-main">
        <p className="pass-label">Route to</p>
        {editing ? (
          <select
            className="pass-select"
            aria-label="Product"
            value={draft.product}
            onChange={(event) =>
              setDraft({ ...draft, product: event.target.value })
            }
          >
            {PRODUCTS.map((product) => (
              <option key={product}>{product}</option>
            ))}
          </select>
        ) : (
          <p className="pass-product">{final.product}</p>
        )}
        {destination ? (
          <p className="pass-destination">→ {destination}</p>
        ) : (
          <p className="pass-subject">“{request.subject}”</p>
        )}

        <dl className="pass-levels">
          {FIELDS.map(({ key, label }) => (
            <div key={key}>
              <dt>{label}</dt>
              <dd>
                {editing ? (
                  <select
                    aria-label={label}
                    value={draft[key]}
                    onChange={(event) =>
                      setDraft({ ...draft, [key]: event.target.value as Level })
                    }
                  >
                    {LEVELS.map((level) => (
                      <option key={level}>{level}</option>
                    ))}
                  </select>
                ) : (
                  <LevelMeter level={final[key]} />
                )}
              </dd>
            </div>
          ))}
        </dl>

        <p className="pass-meta">
          {meta ??
            (review.status === 'corrected'
              ? `Corrected by the agent. ${model} suggested ${result.product}, ${result.severity} severity.`
              : `Via ${model} in ${result.seconds < 0.1 ? 'under 0.1' : result.seconds.toFixed(1)} s · Team: ${result.team}`)}
        </p>
      </div>

      <div className="pass-stub">
        <span className="stub-code">{code}</span>
        <span className="stub-label">{stub?.label ?? 'Severity'}</span>
        <LevelMeter
          level={stub?.level ?? (editing ? draft.severity : final.severity)}
        />

        <div className="stub-actions">
          {editing ? (
            <>
              <button type="button" className="stub-primary" onClick={save}>
                Save correction
              </button>
              <button
                type="button"
                className="stub-secondary"
                onClick={() => setEditing(false)}
              >
                Cancel
              </button>
            </>
          ) : review.status === 'pending' ? (
            <>
              <button
                type="button"
                className="stub-primary"
                onClick={onConfirm}
              >
                Confirm route
                {shortcuts && <kbd aria-hidden="true">↵</kbd>}
              </button>
              <button
                type="button"
                className="stub-secondary"
                onClick={startEditing}
              >
                Correct
                {shortcuts && <kbd aria-hidden="true">E</kbd>}
              </button>
            </>
          ) : (
            <button
              type="button"
              className="stub-secondary"
              onClick={startEditing}
            >
              Edit
            </button>
          )}
        </div>

        <span className={`stub-note stub-note-${review.status}`}>
          {review.status === 'pending' && 'Waiting for agent review'}
          {review.status === 'confirmed' && 'Confirmed by the agent'}
          {review.status === 'corrected' && 'Corrected by the agent'}
        </span>
      </div>
    </section>
  )
}
