import type { CSSProperties } from 'react'
import './LoadingScreen.css'

type Props = {
  exiting: boolean
}

type TicketConfig = {
  left: number
  size: number
  duration: number
  delay: number
  drift: number
  rotStart: number
  rotEnd: number
  peak: number
  restTop: number
  accent: string
  sway: boolean
}

const NAVY = '#0631A0'
const NAVY_DARK = '#04257A'
const CYAN = '#1EB4E6'
const GREEN = '#3CC858'
const BLUE = '#3E6BD6'

const TICKETS: TicketConfig[] = [
  {
    left: 6,
    size: 116,
    duration: 13,
    delay: -2,
    drift: 40,
    rotStart: -12,
    rotEnd: 18,
    peak: 0.9,
    restTop: 12,
    accent: NAVY,
    sway: true,
  },
  {
    left: 18,
    size: 84,
    duration: 16,
    delay: -9,
    drift: -30,
    rotStart: 10,
    rotEnd: -8,
    peak: 0.75,
    restTop: 30,
    accent: CYAN,
    sway: false,
  },
  {
    left: 30,
    size: 132,
    duration: 11,
    delay: -5,
    drift: 60,
    rotStart: -6,
    rotEnd: 14,
    peak: 0.85,
    restTop: 8,
    accent: NAVY_DARK,
    sway: true,
  },
  {
    left: 44,
    size: 92,
    duration: 15,
    delay: -12,
    drift: -50,
    rotStart: 16,
    rotEnd: -10,
    peak: 0.7,
    restTop: 44,
    accent: BLUE,
    sway: false,
  },
  {
    left: 57,
    size: 120,
    duration: 12,
    delay: -3,
    drift: 35,
    rotStart: -14,
    rotEnd: 6,
    peak: 0.8,
    restTop: 20,
    accent: NAVY,
    sway: false,
  },
  {
    left: 70,
    size: 78,
    duration: 17,
    delay: -14,
    drift: -40,
    rotStart: 8,
    rotEnd: -16,
    peak: 0.7,
    restTop: 55,
    accent: CYAN,
    sway: true,
  },
  {
    left: 82,
    size: 128,
    duration: 13.5,
    delay: -7,
    drift: 45,
    rotStart: 12,
    rotEnd: -8,
    peak: 0.88,
    restTop: 10,
    accent: NAVY_DARK,
    sway: false,
  },
  {
    left: 90,
    size: 96,
    duration: 15.5,
    delay: -10,
    drift: -35,
    rotStart: -8,
    rotEnd: 12,
    peak: 0.72,
    restTop: 38,
    accent: BLUE,
    sway: true,
  },
  {
    left: 12,
    size: 70,
    duration: 18,
    delay: -6,
    drift: 28,
    rotStart: 18,
    rotEnd: -12,
    peak: 0.6,
    restTop: 66,
    accent: GREEN,
    sway: false,
  },
  {
    left: 38,
    size: 108,
    duration: 14,
    delay: -1,
    drift: -55,
    rotStart: -10,
    rotEnd: 10,
    peak: 0.78,
    restTop: 58,
    accent: NAVY,
    sway: false,
  },
  {
    left: 64,
    size: 86,
    duration: 16.5,
    delay: -11,
    drift: 48,
    rotStart: 6,
    rotEnd: -14,
    peak: 0.68,
    restTop: 70,
    accent: NAVY_DARK,
    sway: true,
  },
  {
    left: 88,
    size: 112,
    duration: 12.5,
    delay: -4,
    drift: -42,
    rotStart: -16,
    rotEnd: 8,
    peak: 0.82,
    restTop: 25,
    accent: CYAN,
    sway: false,
  },
]

function TicketGlyph({ accent }: { accent: string }) {
  return (
    <svg viewBox="0 0 160 100" aria-hidden="true" focusable="false">
      <rect x="1.5" y="1.5" width="156" height="97" rx="12" fill="#ffffff" />
      <rect x="1.5" y="1.5" width="156" height="14" rx="12" fill={accent} />
      <rect x="1.5" y="8" width="156" height="8" fill={accent} />
      <rect
        x="1.5"
        y="1.5"
        width="156"
        height="97"
        rx="12"
        fill="none"
        stroke="#d7e0f2"
        strokeWidth="1.5"
      />
      <line
        x1="118"
        y1="16"
        x2="118"
        y2="85"
        stroke="#c3d0ea"
        strokeWidth="1.5"
        strokeDasharray="4 4"
      />
      <g fill="none" stroke={accent} strokeWidth="3.2" strokeLinecap="round">
        <path d="M22 45v-7a10 10 0 0 1 20 0v7" />
        <rect
          x="18"
          y="42"
          width="6"
          height="11"
          rx="2.5"
          fill={accent}
          stroke="none"
        />
        <rect
          x="40"
          y="42"
          width="6"
          height="11"
          rx="2.5"
          fill={accent}
          stroke="none"
        />
      </g>
      <rect x="16" y="64" width="66" height="5" rx="2.5" fill="#c9d5ec" />
      <rect x="16" y="74" width="50" height="5" rx="2.5" fill="#dbe4f4" />
      <rect x="16" y="84" width="38" height="4" rx="2" fill="#e6ecf8" />
      <rect
        x="90"
        y="64"
        width="20"
        height="9"
        rx="4.5"
        fill={accent}
        opacity="0.2"
      />
      <g fill={accent} opacity="0.8">
        <rect x="128" y="30" width="2.5" height="40" />
        <rect x="133" y="30" width="1.5" height="40" />
        <rect x="137" y="30" width="3" height="40" />
        <rect x="143" y="30" width="1.5" height="40" />
        <rect x="147" y="30" width="2.5" height="40" />
      </g>
      <rect x="128" y="76" width="20" height="6" rx="3" fill="#dbe4f4" />
    </svg>
  )
}

export function LoadingScreen({ exiting }: Props) {
  return (
    <div
      className={exiting ? 'loading-screen is-exiting' : 'loading-screen'}
      role="status"
      aria-live="polite"
      aria-label="Cargando TriageAI"
    >
      <div className="loading-tickets" aria-hidden="true">
        {TICKETS.map((ticket, index) => {
          const style = {
            '--x': `${ticket.left}%`,
            '--size': `${ticket.size}px`,
            '--duration': `${ticket.duration}s`,
            '--delay': `${ticket.delay}s`,
            '--drift': `${ticket.drift}px`,
            '--rot-start': `${ticket.rotStart}deg`,
            '--rot-end': `${ticket.rotEnd}deg`,
            '--peak': ticket.peak,
            '--rest-top': `${ticket.restTop}%`,
          } as CSSProperties

          return (
            <span
              key={index}
              className={
                ticket.sway ? 'loading-ticket is-sway' : 'loading-ticket'
              }
              style={style}
            >
              <span className="loading-ticket-sway">
                <TicketGlyph accent={ticket.accent} />
              </span>
            </span>
          )
        })}
      </div>

      <div className="loading-core">
        <h1 className="loading-wordmark" aria-label="TriageAI">
          <span aria-hidden="true">TRIAGE</span>
          <span className="loading-wordmark-accent" aria-hidden="true">
            AI
          </span>
        </h1>
        <span className="loading-rule" aria-hidden="true" />
        <p className="loading-message">Preparando tu espacio de trabajo...</p>
        <div className="loading-progress" aria-hidden="true">
          <span className="loading-progress-fill" />
        </div>
      </div>
    </div>
  )
}
