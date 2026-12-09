import type { Level } from './types'

/** Lo que decide el agente sobre una sugerencia (revisión humana, D-17). */
export type Review =
  | { status: 'pending' }
  | { status: 'confirmed' }
  | { status: 'corrected'; values: Routing }

/** Los cuatro campos que el agente puede confirmar o corregir. */
export type Routing = {
  product: string
  severity: Level
  urgency: Level
  frustration: Level
}

export const LEVELS: Level[] = ['low', 'medium', 'high']
