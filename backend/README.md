# Tarea: backend del nuevo flujo de la Inbox (T-2.1 base de datos + rutas de tickets y ajustes)

## Contexto
Proyecto TriageAI (FastAPI + React). Ya existe `POST /api/tickets/classify` (T-1.11), el
servicio de clasificadores (`backend/app/services/classifier.py`: groq, tfidf, qwen) y el
enrutado `backend/app/services/routing.py` con `team_for(product)` (T-2.2).
Nuevo flujo: el cliente envía un ticket, se clasifica solo, aparece en la cola del agente
ordenado por prioridad, y el agente lo confirma o corrige.
Seguir `.specify/2_plan.md` (capas api/ → services/ → db/, configuración en `config.py`,
base de datos en `db/session.py`) y la decisión D-13 (SQLAlchemy + SQLite, carga de
datos de ejemplo al arrancar si la base está vacía).
NO modificar el comportamiento de `POST /api/tickets/classify`: lo sigue usando la
pestaña Model quality.

## Rutas nuevas (Contrato C, ampliación)
1. `GET /api/tickets?status=waiting|triaged`
   - Devuelve la lista de tickets con ese estado.
   - Orden: primero por `priority` (high > medium > low) y, dentro de la misma
     prioridad, por `received_at` ascendente (el que más espera, primero).
2. `POST /api/tickets` con `{"subject": str, "description": str}`
   - Mismas validaciones que classify (subject 5-120, description 10-2000; 422 si no).
   - Clasifica al momento con el clasificador ACTIVO en los ajustes (por defecto Groq).
     Si no está disponible o falla y el respaldo está activado, clasifica con TF-IDF y
     guarda `classifier: "tfidf"`.
   - Guarda el ticket con `status: "waiting"` y lo devuelve (201).
3. `PATCH /api/tickets/{id}` con:
   - `{"decision": "confirmed"}`, o
   - `{"decision": "corrected", "product", "severity", "urgency", "frustration"}`
     (valores válidos según `config/labels.json`; 422 si no).
   - Pasa el ticket a `status: "triaged"`, guarda `reviewed_at` y, si se corrige,
     los valores finales; recalcula `priority` y `team` con los valores finales.
   - 404 si el id no existe.
4. `GET /api/settings`
   - Devuelve los ajustes actuales y qué clasificadores están disponibles ahora:
     `{"classifier": "groq", "fallback_to_tfidf": true,
       "available": {"groq": true, "qwen": false, "tfidf": true}}`
   - `available` usa las reglas que ya existen (`classifier.is_available`): Qwen no
     está disponible en Render.
5. `PUT /api/settings` con `{"classifier": "groq|qwen|tfidf", "fallback_to_tfidf": bool}`
   - 422 si el clasificador no existe o no está disponible en este entorno.
   - Afecta solo a los tickets que lleguen después; los que ya están en la cola no
     cambian.
   - Valores por defecto (si nunca se ha guardado nada): `groq` y respaldo activado,
     desde la configuración (`config.py` / `.env`). Guardar los ajustes en la base de
     datos; en Render se pierden al reiniciar y vuelven a los valores por defecto,
     no es grave.
   - Idea de Sergio (Syntax, 11/12): selector de modelo en un apartado de ajustes,
     para el responsable de soporte; el agente no elige modelo mientras trabaja.

## Forma de cada ticket en las respuestas

```json
{
  "id": "TCK-0107",
  "subject": "...",
  "description": "...",
  "received_at": "2026-12-15T09:12:00Z",
  "status": "waiting",
  "product": "Backup",
  "severity": "high",
  "urgency": "high",
  "frustration": "high",
  "priority": "high",
  "team": "Support",
  "classifier": "groq",
  "decision": null,
  "reviewed_at": null,
  "suggestion": {
    "product": "Backup",
    "severity": "high",
    "urgency": "high",
    "frustration": "high"
  }
}
```

- `status`: `"waiting"` | `"triaged"`
- `classifier`: `"groq"` | `"tfidf"`
- `decision`: `null` | `"confirmed"` | `"corrected"`

- `suggestion`: lo que propuso el clasificador, siempre presente. Los campos de arriba
  (`product`, `severity`, `urgency`, `frustration`) son los valores actuales: al llegar
  coinciden con `suggestion`; si el agente corrige, cambian los de arriba y `suggestion`
  se queda igual. Así se ve qué cambió el agente (para el informe y para mejorar el
  modelo más adelante).

## Reglas
- `priority` = la mayor entre `severity` y `urgency` (high > medium > low).
- `team` = `routing.team_for(product)`.
- Tickets de demo (se cargan al arrancar si la base está vacía, sin llamar a Groq):
  - Usar los 40 tickets escritos a mano de `ml/data/manual_test/` con la clasificación
    REAL que hizo Groq en `llm_gpt-oss-20b_manual_test_predictions_eval.csv`
    (comprobar su ruta en `ml/data/processed/`), unidos por `id`.
  - Unos 25 con `status: "waiting"` y 15 con `status: "triaged"`.
  - En los triaged: si Groq acertó todos los campos, `decision: "confirmed"`; si falló
    alguno, `decision: "corrected"` con los valores correctos del test manual como
    valores finales y la predicción de Groq en `suggestion`.
  - En lugar de una hora fija, cada ticket tiene `minutes_ago` y al cargar se calcula
    `received_at = ahora - minutes_ago`, para que la cola siempre parezca reciente.
  - Generar el CSV de demo con un script pequeño y versionarlo; proponer su ubicación
    según `2_plan.md`.
  - Estos tickets NO se usan para entrenar ni para elegir modelo: solo se muestran en
    la demo. El test manual ya está evaluado, así que D-7 se sigue cumpliendo.

## Lo que NO hace falta
- Ruta de estadísticas: la pantalla My activity se calcula en el frontend a partir de
  `GET /api/tickets?status=waiting` y `?status=triaged` (con `decision`, `received_at`,
  `reviewed_at` y `suggestion` es suficiente).
- Indicador de confianza (T-3.1): pasa a siguientes pasos, no entra en esta tarea.

## Tests (pytest, estilo de `backend/tests/test_classify.py`)
- Groq y Ollama siempre con dobles (nunca llamadas reales).
- GET: filtra por estado y respeta el orden (prioridad y luego antigüedad).
- POST: crea el ticket como waiting; si Groq falla, usa TF-IDF.
- PATCH: confirmar y corregir pasan a triaged; corregir recalcula priority y team y
  mantiene `suggestion` sin cambios; 404 y 422.
- Settings: GET devuelve los valores por defecto y la disponibilidad; PUT cambia el
  clasificador que usa POST; 422 con un clasificador desconocido o no disponible;
  con el respaldo desactivado, si el clasificador falla, POST devuelve 503.
- Carga de los datos de demo solo cuando la base está vacía.
- Base de datos de test aislada (no tocar la real).

## Forma de trabajar
- Rama `feature/T-2.1-base-datos` desde `develop`; commits convencionales (prefijo en
  inglés, mensaje en español).
- `uv run pytest backend -q`, `uv run ruff check backend` y
  `uv run ruff format --check backend` en verde.
- Sin secretos en el código: la clave de Groq solo en `.env`.
- Es una propuesta: si algo del contrato no encaja con el backend, avisar antes de
  cambiarlo, porque el frontend se hace a la vez con un mock de esta forma.

## Contexto del frontend y del despliegue (para tenerlo en cuenta)
- `POST /api/tickets` lo usará una página aparte del frontend, el portal del cliente
  (`/submit`), solo para la demo. El frontend (portal e Inbox) se hace en paralelo;
  el backend no necesita ninguna interfaz.
- Despliegue en Render (T-1.13), plan gratuito:
  - El archivo de SQLite se borra en cada reinicio o despliegue. No es grave, porque
    al arrancar se recargan los 40 tickets de demo, pero los tickets enviados durante
    una prueba se pierden. Documentarlo; en producción se usaría una base de datos
    persistente (por ejemplo, PostgreSQL).
  - El servidor se duerme si no se usa y la primera petición tarda unos 30-50 s:
    abrir la app unos minutos antes de presentar.
  - La ruta de la base de datos debe venir de la configuración (`config.py` / `.env`),
    no escrita fija en el código.
  - La clave de Groq se pega directamente en el panel de Render, nunca en el repo.
