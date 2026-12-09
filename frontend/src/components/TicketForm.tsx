import { useEffect, useState, type FormEvent } from 'react'
import { EXAMPLES } from '../api/examples'
import { DEFAULT_MODEL, MODELS, modelLabel } from '../api/models'
import type { ClassifierId, ClassifyRequest } from '../api/types'

// Longitudes del Contrato A: las mismas que comprueba la API.
const SUBJECT = { min: 5, max: 120 }
const DESCRIPTION = { min: 10, max: 2000 }

type Props = {
  onSubmit: (request: ClassifyRequest) => void
  loading: boolean
}

function lengthHint(length: number, min: number, max: number) {
  if (length === 0) return `Between ${min} and ${max} characters`
  if (length < min) return `${min - length} more characters needed`
  return `${length} of ${max} characters`
}

/** Segundos desde que empezó la clasificación: los LLM locales tardan. */
function useElapsedSeconds(running: boolean) {
  const [seconds, setSeconds] = useState(0)
  useEffect(() => {
    if (!running) return
    const start = Date.now()
    const timer = setInterval(
      () => setSeconds(Math.floor((Date.now() - start) / 1000)),
      250,
    )
    return () => {
      clearInterval(timer)
      setSeconds(0)
    }
  }, [running])
  return seconds
}

export function TicketForm({ onSubmit, loading }: Props) {
  const [subject, setSubject] = useState('')
  const [description, setDescription] = useState('')
  const [model, setModel] = useState<ClassifierId>(DEFAULT_MODEL)
  const elapsed = useElapsedSeconds(loading)

  const subjectLength = subject.trim().length
  const descriptionLength = description.trim().length
  const isValid =
    subjectLength >= SUBJECT.min &&
    subjectLength <= SUBJECT.max &&
    descriptionLength >= DESCRIPTION.min &&
    descriptionLength <= DESCRIPTION.max
  const selectedLabel = modelLabel(model)

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault() // evita que el navegador recargue la página
    if (!isValid || loading) return
    onSubmit({
      subject: subject.trim(),
      description: description.trim(),
      classifier: model,
    })
  }

  return (
    <form className="ticket-form" onSubmit={handleSubmit}>
      <div className="composer-head">
        <h1>New ticket</h1>
        <p className="examples">
          Load an example:{' '}
          {EXAMPLES.map((example, index) => (
            <span key={example.label}>
              <button
                type="button"
                className="example"
                onClick={() => {
                  setSubject(example.subject)
                  setDescription(example.description)
                }}
              >
                {example.label}
              </button>
              {index < EXAMPLES.length - 1 ? ', ' : ''}
            </span>
          ))}
        </p>
      </div>

      <div className="field">
        <label htmlFor="subject">Subject</label>
        <input
          id="subject"
          className="subject-input"
          value={subject}
          onChange={(event) => setSubject(event.target.value)}
          maxLength={SUBJECT.max}
          placeholder="Nightly backup to AWS failed again"
          required
        />
        <p className="hint">
          {lengthHint(subjectLength, SUBJECT.min, SUBJECT.max)}
        </p>
      </div>

      <div className="field">
        <label htmlFor="description">Description</label>
        <textarea
          id="description"
          value={description}
          onChange={(event) => setDescription(event.target.value)}
          maxLength={DESCRIPTION.max}
          rows={5}
          placeholder="Paste the message exactly as the customer wrote it."
          required
        />
        <p className="hint">
          {lengthHint(descriptionLength, DESCRIPTION.min, DESCRIPTION.max)}
        </p>
      </div>

      <fieldset className="models">
        <legend>Model</legend>
        <div className="pills">
          {MODELS.map((option) => (
            <label
              key={option.id}
              className={option.id === model ? 'pill selected' : 'pill'}
            >
              <input
                type="radio"
                name="model"
                value={option.id}
                checked={option.id === model}
                onChange={() => setModel(option.id)}
              />
              <span className="pill-name">{option.short}</span>
              <span className="pill-where">
                {option.where}, {option.speed}
              </span>
            </label>
          ))}
        </div>
      </fieldset>

      <div className="actions">
        <button type="submit" disabled={!isValid || loading}>
          {loading ? 'Classifying…' : 'Classify ticket'}
        </button>
      </div>

      {loading && (
        <p className="progress" role="status">
          Classifying with {selectedLabel}… {elapsed} s
        </p>
      )}
    </form>
  )
}
