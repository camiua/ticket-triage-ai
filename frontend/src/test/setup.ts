// Añade comprobaciones como toBeInTheDocument() o toBeDisabled().
import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach, vi } from 'vitest'

// Cada test empieza con la pantalla vacía y sin APIs falsas de otros tests.
afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})
