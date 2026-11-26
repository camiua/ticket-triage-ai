# Guía de etiquetado

Criterios comunes para etiquetar los tickets de TriageAI (Contrato A de `.specify/1_spec.md`). Todo el equipo etiqueta con esta guía, de modo que un mismo ticket reciba siempre las mismas etiquetas, con independencia de quién lo etiquete (R-12).

Los valores de las etiquetas van en inglés: `low` · `medium` · `high` (D-19). Los ejemplos están en inglés y en español, como los tickets (D-18).

---

## Reglas generales

- **Cada campo se etiqueta por separado.** Un ticket puede tener severidad alta y frustración baja: *"Our whole team can't log in, could you take a look when possible? Thanks."*
- **Se etiqueta lo que indica el texto**, sin suponer información que no aparece. Si el ticket no indica prisa, la urgencia no es alta.
- **En caso de duda entre dos niveles, se elige el más bajo**, y el ticket se anota para revisarlo en equipo.
- **Las etiquetas no dependen del producto.** Un problema en Backup no es más grave que uno en Documents por el producto en sí.

---

## Severidad: ¿cuánto impacto tiene en el negocio?

Mide **a cuántas personas o procesos afecta** y **cuánto les impide trabajar**.

| Nivel | Criterio | Ejemplo |
|---|---|---|
| `low` | Afecta a una sola persona y puede seguir trabajando, o es una duda, una petición o algo estético | "The preview of archived PDFs in Documents looks blurry." |
| `medium` | Afecta a varias personas, o una persona no puede hacer una parte de su trabajo, pero hay alternativa o el resto funciona | "Tres compañeros no pueden exportar informes desde Data Lakes, el resto de funciones va bien." |
| `high` | Un equipo entero o toda la empresa no puede trabajar, se para un proceso crítico (cierre, facturación, producción) o hay riesgo de perder datos | "Last night's Backup failed on all production systems and we have no recent copy." |

**Pistas en el texto:** "nobody", "whole team", "all users", "nadie", "todo el departamento" → más severidad. "only me", "one report", "a veces", "solo a mí" → menos severidad.

---

## Urgencia: ¿cuánta prisa corre resolverlo?

Mide **cuándo hace falta la solución**, según lo que dice el cliente o según un plazo que menciona.

| Nivel | Criterio | Ejemplo |
|---|---|---|
| `low` | No hay plazo o el cliente dice que puede esperar | "When you have a moment, could you explain how to change the ILM retention period?" |
| `medium` | Hace falta en los próximos días o antes de una fecha que no es inmediata | "Necesitamos que la carga de datos funcione antes del lunes." |
| `high` | Hace falta hoy o ya, o hay un plazo de horas | "The month-end close is today and Archive is blocking the SAP jobs. We need this fixed in the next hour." |

**Pistas en el texto:** "now", "today", "ASAP", "in one hour", "ya", "hoy", "urgente" → más urgencia. "when possible", "no rush", "next week", "cuando podáis" → menos urgencia.

**Nota:** la palabra "urgent" sola no basta. Si alguien escribe "urgent" para una duda sin plazo, la urgencia es `medium` como máximo.

---

## Frustración: ¿cómo de molesto está el cliente?

Mide **el tono** del mensaje, no la gravedad del problema.

| Nivel | Criterio | Ejemplo |
|---|---|---|
| `low` | Tono neutro o amable | "Hi, I think there is a small error in the Data Lakes extraction log. Thanks for your help." |
| `medium` | Molestia clara, pero educada: se queja, insiste o recuerda que ya pasó antes | "Es la segunda vez esta semana que falla la carga de datos en Data Lakes. Por favor, revisadlo." |
| `high` | Enfado evidente: mayúsculas, muchos signos de exclamación, quejas repetidas, amenazas de escalar o de cancelar | "THIS IS THE THIRD TIME I REPORT THIS!!! Nobody answers and we are losing money. I want to speak to a manager." |

**Pistas en el texto:** mayúsculas, "!!!", "again", "third time", "nobody answers", "unacceptable", "otra vez", "nadie responde" → más frustración. "thanks", "please", "gracias", "cuando podáis" → menos frustración.

---

## Ejemplo completo

> **Subject:** CxLink Documents not opening
> **Description:** Since this morning nobody in the sales team can open invoices in CxLink Documents. We have a client meeting this afternoon. Please help.

| Campo | Valor | Por qué |
|---|---|---|
| `product` | Documents | Lo nombra el ticket ("CxLink Documents") |
| `severity` | `high` | Un equipo entero no puede hacer su trabajo |
| `urgency` | `high` | Hay un plazo de horas (reunión esta tarde) |
| `frustration` | `low` | Tono neutro y educado ("Please help") |
| `language` | `en` | Escrito en inglés |

---

## Casos dudosos

| Caso | Cómo se etiqueta |
|---|---|
| El ticket mezcla dos problemas | Se etiqueta por el problema más importante |
| Mensaje muy corto, sin contexto ("System not working") | Severidad `medium`, urgencia `medium`, frustración `low`, salvo que el texto indique otra cosa |
| Mezcla inglés y español | `language` es el idioma de la mayor parte del texto |
| Duda entre dos niveles | El más bajo; el ticket se anota para revisarlo en equipo |
