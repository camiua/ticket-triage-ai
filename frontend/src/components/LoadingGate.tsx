import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { LoadingScreen } from './LoadingScreen'

const MIN_VISIBLE_MS = 9400
const FADE_MS = 600
const READY_CAP_MS = 2500

type Phase = 'loading' | 'exiting' | 'done'

export function LoadingGate({ children }: { children: ReactNode }) {
  const [phase, setPhase] = useState<Phase>('loading')

  useEffect(() => {
    let cancelled = false
    let finished = false
    let minElapsed = false
    let appReady = false
    let fadeTimer: ReturnType<typeof setTimeout> | undefined

    const maybeFinish = () => {
      if (cancelled || finished || !minElapsed || !appReady) return
      finished = true
      setPhase('exiting')
      fadeTimer = setTimeout(() => {
        if (!cancelled) setPhase('done')
      }, FADE_MS)
    }

    const markReady = () => {
      if (appReady) return
      appReady = true
      clearTimeout(readyTimer)
      maybeFinish()
    }

    const readyTimer = setTimeout(markReady, READY_CAP_MS)

    const fonts = document.fonts
    if (fonts?.ready) {
      fonts.ready.then(markReady).catch(markReady)
    } else {
      markReady()
    }

    const minTimer = setTimeout(() => {
      minElapsed = true
      maybeFinish()
    }, MIN_VISIBLE_MS)

    return () => {
      cancelled = true
      clearTimeout(minTimer)
      clearTimeout(readyTimer)
      if (fadeTimer) clearTimeout(fadeTimer)
    }
  }, [])

  const loading = phase !== 'done'

  return (
    <>
      <div
        className="loading-app"
        {...(loading ? { inert: true, 'aria-hidden': true } : {})}
      >
        {children}
      </div>
      {loading && <LoadingScreen exiting={phase === 'exiting'} />}
    </>
  )
}
