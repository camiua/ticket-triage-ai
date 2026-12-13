import { useEffect, useState } from 'react'
import { MODELS } from '../api/models'
import { getSettings } from '../api/settings'
import type { Settings } from '../api/settings'
import './AiStatus.css'

function shortName(id: string): string {
  return MODELS.find((option) => option.id === id)?.short ?? id
}

/**
 * Estado de la IA en la barra lateral (T-3.2).
 *
 * La API no cuenta si el último ticket usó el respaldo: solo la configuración
 * y qué modelos están disponibles. Por eso "Backup mode" significa que el
 * modelo elegido no está disponible y el respaldo está activo (los próximos
 * tickets irán por TF-IDF), no que un ticket concreto lo haya usado.
 */
export function AiStatus() {
  const [settings, setSettings] = useState<Settings | null>(null)
  const [error, setError] = useState(false)

  useEffect(() => {
    let active = true
    getSettings()
      .then((value) => {
        if (active) setSettings(value)
      })
      .catch(() => {
        if (active) setError(true)
      })
    return () => {
      active = false
    }
  }, [])

  if (error) {
    return (
      <section className="ai-status ai-offline" aria-label="AI status">
        <span className="ai-dot" aria-hidden="true" />
        <span>AI status unavailable</span>
      </section>
    )
  }

  if (settings === null) {
    return (
      <section className="ai-status" aria-label="AI status" aria-busy="true">
        <span className="ai-dot" aria-hidden="true" />
        <span>Checking AI…</span>
      </section>
    )
  }

  const primary = shortName(settings.classifier)
  const primaryAvailable = settings.available[settings.classifier]
  const backupReady = settings.fallback_to_tfidf && settings.available.tfidf

  if (primaryAvailable) {
    return (
      <section className="ai-status ai-online" aria-label="AI status">
        <span className="ai-dot" aria-hidden="true" />
        <span>
          <strong>AI suggestions online</strong>
          <span className="ai-detail">
            {primary}
            {settings.fallback_to_tfidf ? ' · TF-IDF fallback' : ''}
          </span>
        </span>
      </section>
    )
  }

  if (backupReady) {
    return (
      <section className="ai-status ai-backup" aria-label="AI status">
        <span className="ai-dot" aria-hidden="true" />
        <span>
          <strong>Backup mode</strong>
          <span className="ai-detail">{primary} unavailable · TF-IDF</span>
        </span>
      </section>
    )
  }

  return (
    <section className="ai-status ai-offline" aria-label="AI status">
      <span className="ai-dot" aria-hidden="true" />
      <span>
        <strong>AI unavailable</strong>
        <span className="ai-detail">{primary} unavailable</span>
      </span>
    </section>
  )
}
