import { useEffect, useState } from 'react'
import { getMetrics } from '../api/metrics'
import type { ApproachResult, Metrics } from '../api/metrics'
import { MODELS } from '../api/models'
import { getSettings, updateSettings } from '../api/settings'
import type { Settings } from '../api/settings'
import type { ClassifierId } from '../api/types'
import type { Page } from '../pages'
import './SettingsPage.css'

type SettingsPageProps = {
  /** Sistema de rutas actual: lleva a Model quality. */
  onNavigate?: (page: Page) => void
}

/** Cómo reconocer cada clasificador dentro de la comparativa de modelos. */
const METRIC_MATCHERS: Record<ClassifierId, (name: string) => boolean> = {
  groq: (name) => name.includes('Groq'),
  qwen: (name) => name.toLowerCase().includes('qwen'),
  tfidf: (name) => name.toUpperCase().includes('TF-IDF'),
}

function metricFor(
  metrics: Metrics | null,
  classifier: ClassifierId,
): ApproachResult | undefined {
  return metrics?.validation.results.find((result) =>
    METRIC_MATCHERS[classifier](result.name),
  )
}

/** Segundos por ticket, con el mismo formato que Model quality. */
function formatSeconds(seconds: number): string {
  if (seconds === 0) return '0'
  if (seconds < 0.01) return '< 0.01'
  if (seconds < 1) return seconds.toFixed(2)
  return seconds.toFixed(1)
}

/** Pantalla de configuración (T-3.2): modelo, respaldo y comparativa. */
export function SettingsPage({ onNavigate }: SettingsPageProps) {
  const [settings, setSettings] = useState<Settings | null>(null)
  const [classifier, setClassifier] = useState<ClassifierId>('groq')
  const [fallback, setFallback] = useState(true)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [saved, setSaved] = useState(false)
  const [metrics, setMetrics] = useState<Metrics | null>(null)
  const [metricsError, setMetricsError] = useState(false)

  useEffect(() => {
    let active = true
    getSettings()
      .then((value) => {
        if (!active) return
        setSettings(value)
        setClassifier(value.classifier)
        setFallback(value.fallback_to_tfidf)
      })
      .catch((err: unknown) => {
        if (active) {
          setError(err instanceof Error ? err.message : 'Unexpected error')
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    let active = true
    getMetrics()
      .then((value) => {
        if (active) setMetrics(value)
      })
      .catch(() => {
        if (active) setMetricsError(true)
      })
    return () => {
      active = false
    }
  }, [])

  const chosen = MODELS.find((option) => option.id === classifier)
  const chosenAvailable = settings?.available[classifier] ?? false
  const dirty =
    settings !== null &&
    (classifier !== settings.classifier ||
      fallback !== settings.fallback_to_tfidf)
  const canSave = settings !== null && !saving && dirty && chosenAvailable

  async function handleSave() {
    if (settings === null) return
    setSaving(true)
    setError(null)
    setSaved(false)
    try {
      const updated = await updateSettings({
        classifier,
        fallback_to_tfidf: fallback,
      })
      setSettings(updated)
      setClassifier(updated.classifier)
      setFallback(updated.fallback_to_tfidf)
      setSaved(true)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unexpected error')
    } finally {
      setSaving(false)
    }
  }

  return (
    <main className="settings-page">
      <div className="settings-container">
        <header className="settings-header">
          <h1 className="settings-title">Settings</h1>
          <p>
            Choose the model that triages tickets and how it should fall back.
          </p>
        </header>

        {loading ? (
          <p className="settings-note" role="status">
            Loading settings…
          </p>
        ) : settings === null ? (
          error !== null && (
            <p className="error" role="alert">
              {error}
            </p>
          )
        ) : (
          <>
            <section className="settings-models" aria-labelledby="models-title">
              <div className="settings-section-head">
                <h2 id="models-title" className="section-title">
                  Models
                </h2>
                <p className="settings-hint">
                  Mean macro F1 on validation and speed, from the same
                  comparison as Model quality.
                </p>
              </div>

              {metrics === null && !metricsError ? (
                <p className="settings-note" role="status">
                  Loading model metrics…
                </p>
              ) : (
                <>
                  <div className="model-cards">
                    {MODELS.map((option) => {
                      const metric = metricFor(metrics, option.id)
                      const available = settings.available[option.id]
                      return (
                        <article key={option.id} className="card model-card">
                          <header className="model-card-head">
                            <h3 className="model-card-name">{option.short}</h3>
                            <p className="model-card-label">{option.label}</p>
                          </header>
                          <div className="model-card-badges">
                            {option.id === settings.classifier && (
                              <span className="model-badge selected">
                                Selected
                              </span>
                            )}
                            <span
                              className={
                                available
                                  ? 'model-badge available'
                                  : 'model-badge unavailable'
                              }
                            >
                              {available ? 'Available' : 'Not available'}
                            </span>
                          </div>
                          {metric ? (
                            <dl className="model-card-metrics">
                              <div>
                                <dt>Mean F1</dt>
                                <dd>{metric.f1_mean.toFixed(2)}</dd>
                              </div>
                              <div>
                                <dt>Speed</dt>
                                <dd>
                                  {formatSeconds(metric.seconds_per_ticket)}{' '}
                                  s/ticket
                                </dd>
                              </div>
                            </dl>
                          ) : (
                            <p className="model-card-empty">
                              No data available
                            </p>
                          )}
                          <button
                            type="button"
                            className="link-button"
                            aria-label={`View full analysis of ${option.label}`}
                            onClick={() => onNavigate?.('models')}
                          >
                            View full analysis
                          </button>
                        </article>
                      )
                    })}
                  </div>
                  {metricsError && (
                    <p className="settings-hint">
                      The model metrics aren't available right now.
                    </p>
                  )}
                </>
              )}
            </section>

            <form
              className="settings-form"
              onSubmit={(event) => {
                event.preventDefault()
                void handleSave()
              }}
            >
              <section className="card settings-card">
                <h2 className="section-title">Classifier</h2>
                <p className="settings-hint">
                  Models that are not available in this environment can't be
                  selected.
                </p>
                <fieldset className="models">
                  <legend>Model</legend>
                  <div className="pills">
                    {MODELS.map((option) => {
                      const available = settings.available[option.id]
                      return (
                        <label
                          key={option.id}
                          className={[
                            'pill',
                            option.id === classifier ? 'selected' : '',
                            available ? '' : 'unavailable',
                          ]
                            .filter(Boolean)
                            .join(' ')}
                        >
                          <input
                            type="radio"
                            name="classifier"
                            value={option.id}
                            checked={option.id === classifier}
                            disabled={!available}
                            onChange={() => {
                              setClassifier(option.id)
                              setSaved(false)
                            }}
                          />
                          <span className="pill-name">{option.short}</span>
                          <span className="pill-where">
                            {option.where}, {option.speed}
                            {available ? '' : ' · not available'}
                          </span>
                        </label>
                      )
                    })}
                  </div>
                </fieldset>
                {!chosenAvailable && (
                  <p className="settings-warning">
                    {chosen?.short ?? classifier} isn't available here. Pick
                    another model to save.
                  </p>
                )}
              </section>

              <section className="card settings-card">
                <h2 className="section-title">Fallback</h2>
                <label className="switch">
                  <input
                    type="checkbox"
                    checked={fallback}
                    onChange={(event) => {
                      setFallback(event.target.checked)
                      setSaved(false)
                    }}
                  />
                  <span className="switch-track" aria-hidden="true" />
                  <span>
                    <strong>Fall back to TF-IDF</strong>
                    <span className="switch-hint">
                      If the selected model fails, classify the ticket with
                      TF-IDF instead.
                    </span>
                  </span>
                </label>
              </section>

              <div className="settings-actions">
                <button type="submit" className="primary" disabled={!canSave}>
                  {saving ? 'Saving…' : 'Save changes'}
                </button>
                {saved && (
                  <p className="settings-saved" role="status">
                    Saved.
                  </p>
                )}
              </div>
              {error !== null && (
                <p className="error" role="alert">
                  {error}
                </p>
              )}
            </form>
          </>
        )}
      </div>
    </main>
  )
}
