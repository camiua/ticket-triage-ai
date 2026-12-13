import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { makeSettings, mockSettings } from '../test/settings'
import { AiStatus } from './AiStatus'

describe('AI status', () => {
  it('shows the model when it is available', async () => {
    mockSettings(
      makeSettings({
        classifier: 'groq',
        available: { groq: true, qwen: false, tfidf: true },
      }),
    )
    render(<AiStatus />)

    expect(
      await screen.findByText('AI suggestions online'),
    ).toBeInTheDocument()
    expect(screen.getByText('Groq · TF-IDF fallback')).toBeInTheDocument()
  })

  it('shows backup mode when the model is unavailable but fallback is ready', async () => {
    mockSettings(
      makeSettings({
        classifier: 'groq',
        available: { groq: false, qwen: false, tfidf: true },
      }),
    )
    render(<AiStatus />)

    expect(await screen.findByText('Backup mode')).toBeInTheDocument()
    expect(screen.getByText('Groq unavailable · TF-IDF')).toBeInTheDocument()
  })

  it('shows unavailable when there is no way to classify', async () => {
    mockSettings(
      makeSettings({
        classifier: 'groq',
        fallback_to_tfidf: false,
        available: { groq: false, qwen: false, tfidf: true },
      }),
    )
    render(<AiStatus />)

    expect(await screen.findByText('AI unavailable')).toBeInTheDocument()
  })

  it('does not claim the AI is online when settings cannot be read', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('offline'))
    render(<AiStatus />)

    expect(
      await screen.findByText('AI status unavailable'),
    ).toBeInTheDocument()
    expect(screen.queryByText('AI suggestions online')).not.toBeInTheDocument()
  })
})
