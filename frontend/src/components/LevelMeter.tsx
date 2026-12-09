import type { Level } from '../api/types'

const FILLED: Record<Level, number> = { low: 1, medium: 2, high: 3 }

/**
 * Nivel con tres triángulos: low ▲△△, medium ▲▲△, high ▲▲▲.
 * El color sigue la escala de Syntax (verde, cian, azul marino), pero la
 * palabra se ve siempre: el nivel no depende solo del color.
 */
export function LevelMeter({ level }: { level: Level }) {
  return (
    <span className={`meter meter-${level}`}>
      <span className="triangles" aria-hidden="true">
        {[1, 2, 3].map((step) => (
          <svg key={step} viewBox="0 0 12 10" className="triangle">
            <polygon
              points="6,0.8 11.2,9.2 0.8,9.2"
              className={step <= FILLED[level] ? 'on' : 'off'}
            />
          </svg>
        ))}
      </span>
      <span className="level">{level}</span>
    </span>
  )
}
