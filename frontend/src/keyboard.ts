// Atajos de teclado del Inbox (↵, E, J, K, Esc).

/**
 * ¿La tecla se pulsó mientras el agente escribe o elige en un campo?
 * Entonces la letra es texto, no un atajo.
 */
export function isTypingTarget(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false
  return (
    target.isContentEditable ||
    ['INPUT', 'SELECT', 'TEXTAREA'].includes(target.tagName)
  )
}

/** ¿El foco está en un botón? Enter ya lo pulsa: el atajo no debe repetirlo. */
export function isButtonTarget(target: EventTarget | null): boolean {
  return target instanceof HTMLElement && target.tagName === 'BUTTON'
}

/** ¿Es un atajo simple, sin Ctrl, Alt ni Cmd? */
export function isPlainKey(event: KeyboardEvent): boolean {
  return !event.ctrlKey && !event.altKey && !event.metaKey
}
