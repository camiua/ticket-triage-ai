import { useEffect, useState } from 'react'
import {
  FIELDS,
  chosenApproach,
  getMetrics,
  isBaseline,
  kindLabel,
  shortName,
  type ApproachResult,
  type FieldName,
  type Metrics,
} from '../api/metrics'
import { ConfusionHeatmap } from '../components/models/ConfusionHeatmap'
import { PerValueBars } from '../components/models/PerValueBars'
import { QualitySpeedChart } from '../components/models/QualitySpeedChart'
import { ClassifyPage } from './ClassifyPage'

type Dataset = 'validation' | 'manual_test'

const DATASETS: { id: Dataset; label: string }[] = [
  { id: 'validation', label: 'Validation' },
  { id: 'manual_test', label: 'Final test' },
]

type View = 'mistakes' | 'values'

/** Dos vistas del mismo campo: con qué se confunde y cómo acierta cada valor. */
const VIEWS: { id: View; label: string }[] = [
  { id: 'mistakes', label: 'Mistakes' },
  { id: 'values', label: 'By value' },
]

/** Objetivo de F1 fijado en la spec (§1.5). */
const F1_TARGET = 0.7

/** El mayor valor de una columna de la tabla, para ponerlo en negrita. */
function bestOf(
  results: ApproachResult[],
  read: (r: ApproachResult) => number,
) {
  return Math.max(...results.filter((r) => !isBaseline(r)).map(read))
}

/**
 * La confusión más frecuente (fuera de la diagonal) y el valor con más
 * aciertos, para explicar el mapa de calor con palabras.
 */
function findings(labels: string[], matrix: number[][]) {
  let worst = { real: '', predicted: '', count: 0, total: 0 }
  let best = { label: '', share: -1, correct: 0, total: 0 }
  matrix.forEach((row, i) => {
    const total = row.reduce((sum, n) => sum + n, 0)
    if (total === 0) return
    row.forEach((count, j) => {
      if (i !== j && count > worst.count) {
        worst = { real: labels[i], predicted: labels[j], count, total }
      }
    })
    const share = row[i] / total
    if (share > best.share) {
      best = { label: labels[i], share, correct: row[i], total }
    }
  })
  return { worst, best }
}

/** Model quality (T-2.4): por qué TriageAI usa Groq y dónde se equivoca. */
export function ModelsPage() {
  const [metrics, setMetrics] = useState<Metrics | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [field, setField] = useState<FieldName>('product')
  const [dataset, setDataset] = useState<Dataset>('validation')
  const [view, setView] = useState<View>('mistakes')
  const [trying, setTrying] = useState(false)

  useEffect(() => {
    let ignore = false
    getMetrics()
      .then((data) => {
        if (!ignore) setMetrics(data)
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

  if (trying) {
    return (
      <div className="models-try">
        <div className="try-bar">
          <button type="button" onClick={() => setTrying(false)}>
            ← Back to model quality
          </button>
        </div>
        <ClassifyPage />
      </div>
    )
  }

  if (error) {
    return (
      <main className="models-page">
        <h1 className="models-title">Why TriageAI uses Groq</h1>
        <p className="error" role="alert">
          {error}
        </p>
      </main>
    )
  }

  // Mientras llegan los datos, el espacio queda en blanco (sin un texto que
  // aparece y desaparece en un instante).
  if (!metrics) {
    return <main className="models-page" aria-busy="true" />
  }

  const validation = metrics.validation
  const chosen = chosenApproach(validation)
  const finalTest = metrics.manual_test.results.find(
    (r) => r.name === chosen.name,
  )
  const selectedSet = metrics[dataset]
  const selected =
    selectedSet.results.find((r) => r.name === chosen.name) ?? chosen
  const { labels, matrix } = selected.confusion[field]
  const fieldLabel = FIELDS.find((f) => f.id === field)?.label ?? field
  const setLabel =
    dataset === 'validation'
      ? `validation, ${selectedSet.tickets} tickets`
      : `final test, ${selectedSet.tickets} tickets`
  const { worst, best } = findings(labels, matrix)
  const emptyRows = labels.filter(
    (_, i) => matrix[i].reduce((sum, n) => sum + n, 0) === 0,
  )

  return (
    <main className="models-page">
      <header className="models-header">
        <div>
          <h1 className="models-title">Why TriageAI uses Groq</h1>
          <p>
            Six approaches, the same {validation.tickets} validation tickets,
            one metric: mean macro F1 of the four fields (0 to 1).
          </p>
        </div>
        <button
          type="button"
          className="secondary"
          onClick={() => setTrying(true)}
        >
          Try a ticket with each model
        </button>
      </header>

      <div className="models-grid">
        <div className="models-column">
          <QualitySpeedChart comparison={validation} />

          <section aria-labelledby="f1-title">
            <h2 id="f1-title" className="section-title">
              F1 by field · validation, {validation.tickets} tickets
            </h2>
            <table className="t f1-table">
              <thead>
                <tr>
                  <th scope="col" style={{ textAlign: 'left' }}>
                    Approach
                  </th>
                  {FIELDS.map((f) => (
                    <th key={f.id} scope="col">
                      {f.label}
                    </th>
                  ))}
                  <th scope="col">Mean</th>
                  <th scope="col">s / ticket</th>
                </tr>
              </thead>
              <tbody>
                {validation.results.map((r) => (
                  <tr
                    key={r.name}
                    className={
                      r.name === chosen.name
                        ? 'chosen'
                        : isBaseline(r)
                          ? 'baseline'
                          : undefined
                    }
                  >
                    <th scope="row">
                      {shortName(r.name)}
                      <span className="kind">{kindLabel(r.kind)}</span>
                    </th>
                    {FIELDS.map((f) => (
                      <td
                        key={f.id}
                        className={
                          r.f1[f.id] ===
                          bestOf(validation.results, (x) => x.f1[f.id])
                            ? 'best'
                            : undefined
                        }
                      >
                        {r.f1[f.id].toFixed(2)}
                      </td>
                    ))}
                    <td
                      className={
                        r.f1_mean ===
                        bestOf(validation.results, (x) => x.f1_mean)
                          ? 'best'
                          : undefined
                      }
                    >
                      {r.f1_mean.toFixed(2)}
                    </td>
                    <td>
                      {r.seconds_per_ticket === 0
                        ? '0'
                        : r.seconds_per_ticket < 0.01
                          ? '< 0.01'
                          : r.seconds_per_ticket < 1
                            ? r.seconds_per_ticket.toFixed(2)
                            : r.seconds_per_ticket.toFixed(1)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="chart-note">
              Bold: best in each column.{' '}
              {shortName(chosen.name).split(' · ')[0]} wins on the mean, not on
              every field.
            </p>
          </section>
        </div>

        <div className="models-column">
          {finalTest && (
            <section className="final-test" aria-label="Final test">
              <div className="final-main">
                <p className="final-score">{finalTest.f1_mean.toFixed(2)}</p>
                <div>
                  <p className="final-lead">
                    {shortName(chosen.name).split(' · ')[0]} on the final test,{' '}
                    {finalTest.f1_mean >= F1_TARGET ? 'above' : 'below'} the{' '}
                    {F1_TARGET.toFixed(2)} target
                  </p>
                  <p className="final-note">
                    {metrics.manual_test.tickets} hand-written tickets, used
                    once to confirm the choice
                  </p>
                </div>
              </div>
              <ul className="final-bars">
                {metrics.manual_test.results.map((r) => (
                  <li
                    key={r.name}
                    className={r.name === chosen.name ? 'chosen' : undefined}
                  >
                    <span className="final-name">
                      {shortName(r.name)}
                      {!isBaseline(r) && (
                        <span className="final-kind">
                          {' '}
                          · {kindLabel(r.kind)}
                        </span>
                      )}
                    </span>
                    <span className="final-track">
                      <span
                        className="final-fill"
                        style={{ width: `${Math.round(r.f1_mean * 100)}%` }}
                      />
                      <span
                        className="final-target"
                        style={{ left: `${F1_TARGET * 100}%` }}
                        aria-hidden="true"
                      />
                    </span>
                    <span className="final-value">{r.f1_mean.toFixed(2)}</span>
                  </li>
                ))}
              </ul>
              <p className="final-legend">
                Line: {F1_TARGET.toFixed(2)} target (spec §1.5)
              </p>
            </section>
          )}

          <section className="confusion card" aria-labelledby="confusion-title">
            <div className="section-head">
              <h2 id="confusion-title" className="section-title">
                Where {shortName(chosen.name).split(' · ')[0]} gets confused
              </h2>
              <span className="chart-note">
                Rows: real value · columns: prediction
              </span>
            </div>
            <div className="pill-row">
              <div role="group" aria-label="Field" className="pills">
                {FIELDS.map((f) => (
                  <button
                    key={f.id}
                    type="button"
                    className={f.id === field ? 'pill active' : 'pill'}
                    aria-pressed={f.id === field}
                    onClick={() => setField(f.id)}
                  >
                    {f.label}
                  </button>
                ))}
              </div>
              <div role="group" aria-label="Data" className="pills">
                {DATASETS.map((d) => (
                  <button
                    key={d.id}
                    type="button"
                    className={d.id === dataset ? 'pill active' : 'pill'}
                    aria-pressed={d.id === dataset}
                    onClick={() => setDataset(d.id)}
                  >
                    {d.label} · {metrics[d.id].tickets}
                  </button>
                ))}
              </div>
            </div>

            <div className="view-head">
              <div className="view-tabs" role="tablist" aria-label="View">
                {VIEWS.map((v) => (
                  <button
                    key={v.id}
                    type="button"
                    role="tab"
                    aria-selected={v.id === view}
                    className={v.id === view ? 'view-tab active' : 'view-tab'}
                    onClick={() => setView(v.id)}
                  >
                    {v.label}
                  </button>
                ))}
              </div>
              <p className="chart-caption">
                {fieldLabel} · {setLabel}
              </p>
            </div>

            <div className="view-body">
              {view === 'mistakes' ? (
                <>
                  <ConfusionHeatmap
                    labels={labels}
                    matrix={matrix}
                    title={`Confusion matrix of ${fieldLabel}, ${setLabel}`}
                  />
                  <p className="heatmap-legend">
                    <span>
                      <span
                        className="legend-dot square"
                        style={{ background: '#0632a0' }}
                      />
                      Right
                    </span>
                    <span>
                      <span
                        className="legend-dot square"
                        style={{ background: '#f0821e' }}
                      />
                      Mistake
                    </span>
                  </p>
                </>
              ) : (
                <PerValueBars
                  perClass={selected.per_class[field]}
                  title={`Precision, recall and F1 of each ${fieldLabel} value, ${setLabel}`}
                />
              )}
            </div>

            <div className="findings">
              {worst.count > 0 && (
                <p className="finding mistake">
                  <strong>Most mixed up:</strong> {worst.count} of {worst.total}{' '}
                  {worst.real} tickets went to {worst.predicted}.
                </p>
              )}
              {best.total > 0 && (
                <p className="finding">
                  <strong>Most reliable:</strong> {best.label}, {best.correct}{' '}
                  of {best.total}.
                </p>
              )}
              {emptyRows.length > 0 && (
                <p className="chart-note">
                  {emptyRows.join(', ')}: no tickets in this set.
                </p>
              )}
            </div>
          </section>
        </div>
      </div>
    </main>
  )
}
