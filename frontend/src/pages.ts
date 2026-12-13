/** Pantallas de la aplicación (mockup tras el ensayo del 10/12). */
export type Page = 'inbox' | 'models' | 'activity' | 'settings'

export const PAGES: { id: Page; label: string }[] = [
  { id: 'inbox', label: 'Inbox' },
  { id: 'models', label: 'Model quality' },
  { id: 'activity', label: 'My activity' },
  { id: 'settings', label: 'Settings' },
]
