import { useEffect, useState } from 'react'
import { MODELS } from '../api/models'
import { getSettings, updateSettings } from '../api/settings'
import type { Settings } from '../api/settings'
import type { ClassifierId } from '../api/types'
import './SettingsPage.css'

/** Pantalla de configuración (T-3.2): elige el modelo y el respaldo. */
export function SettingsPage() {
  const [settings, setSettings] = useState<Settings | null>(null)
  const [classifier, setClassifier] = useState<ClassifierId>('groq')
  const [fallback, setFallback] = useState(true)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [saved, setSaved] = useState(false)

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
      <header className="settings-header">
        <h1 className="settings-title">Settings</h1>
        <p>Choose the model that triages tickets and how it should fall back.</p>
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
                {chosen?.short ?? classifier} isn't available here. Pick another
                model to save.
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
                  If the selected model fails, classify the ticket with TF-IDF
                  instead.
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
      )}
    </main>
  )
}
