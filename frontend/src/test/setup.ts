// Añade comprobaciones como toBeInTheDocument() o toBeDisabled().
import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach, vi } from 'vitest'

// jsdom no trae ResizeObserver y los gráficos de Nivo lo usan para medirse.
globalThis.ResizeObserver ??= class {
  observe() {}
  unobserve() {}
  disconnect() {}
}

// Cada test empieza con la pantalla vacía y sin APIs falsas de otros tests.
afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})
