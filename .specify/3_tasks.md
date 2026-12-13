# 3. Tasks

Cada tarea se convierte en una issue de GitHub con el mismo ID en el título. **Hecho** = criterio verificable, no "creo que funciona". **Conceptos** = lo que hay que tener claro antes de implementar la tarea.

> **Estado:** v2.2 · aprobado (13/12/2026). Reajuste tras el ensayo del 10/12 (ver "Reajuste del 13/12").

Leyenda: 🟢 Nivel 1 · 🟡 Nivel 2 · 🟠 Nivel 3 · 🔐 Seguridad · ⚪ Soporte

Roles (ver `2_plan.md` §2.13): **A** y **B**, indicados en la descripción y como label (`rol-a`, `rol-b`). Las tareas sin rol las puede asumir cualquier miembro del equipo.

---

## Fase 0 — Arranque (23/11 – 26/11)

**T-0.1 · Configuración del repositorio** ⚪ · 23/11
Crear la rama `develop` desde `main` y ponerla como rama por defecto. En *Settings → General → Pull Requests*, dejar activado solo *Allow merge commits*. Comprobar si GitHub Education permite proteger las ramas (P-9); si no, aplicar la regla del equipo (`2_plan.md` §2.7).
Conceptos: ramas `main` y `develop`, rama por defecto, métodos de merge, protección de ramas.
Hecho: `develop` aparece como rama por defecto en GitHub y P-9 está resuelta y anotada en `2_plan.md`.

**T-0.2 · Specs en el repositorio** ⚪ · 23/11 · dep: T-0.1
Crear la carpeta `.specify/` con `1_spec.md`, `2_plan.md` y `3_tasks.md`, en la rama `docs/T-0.2-specs`, y abrir el PR a `develop`.
Conceptos: spec-driven development, PR, commits convencionales.
Hecho: PR fusionado en `develop` y los tres archivos visibles en `.specify/`.

**T-0.3 · Plantillas de issue y PR** ⚪ · 24/11 · dep: T-0.1
Crear `.github/pull_request_template.md` (`## Qué hace` → `Closes #N` → `## Cómo probarlo` → `## Checklist` con las casillas fijas del plan) y `.github/ISSUE_TEMPLATE/task.md` (descripción, Conceptos, Hecho).
Conceptos: plantillas de GitHub.
Hecho: al abrir un PR o una issue nueva aparece la plantilla.

**T-0.4 · Labels, milestones, issues y tablero** ⚪ · 24/11 · dep: T-0.2
Crear los labels y milestones de `2_plan.md` §2.8, una issue por tarea de este archivo y el tablero con sus cinco columnas. Puede hacerse con un script con `gh` que lea `3_tasks.md` y no duplique nada si se ejecuta dos veces.
Conceptos: GitHub Issues, Projects, labels, milestones, GitHub CLI, idempotencia.
Hecho: todas las tareas tienen su issue con labels y milestone, y aparecen en el tablero.

**T-0.5 · Estructura y entorno de Python** ⚪ · 24/11 · dep: T-0.2
Crear la estructura de `2_plan.md` §2.3 (solo las carpetas del nivel 1). Inicializar `uv` con Python 3.12 y añadir las dependencias base: fastapi, uvicorn, pydantic-settings, pandas, scikit-learn, joblib; y de desarrollo: pytest, ruff, pre-commit. Completar el `.gitignore` según `2_plan.md` §2.12.
Conceptos: `uv`, `pyproject.toml`, `uv.lock`, entorno virtual, `.gitignore`.
Hecho: `uv sync` termina sin errores y `uv run python -c "import fastapi, sklearn"` no da error.

**T-0.6 · pre-commit con gitleaks y ruff** 🔐 · 24/11 · dep: T-0.5
Crear `.pre-commit-config.yaml` con gitleaks, ruff y `no-commit-to-branch` (bloquea los commits directos en `main` y `develop`, `2_plan.md` §2.7), e instalarlo.
Conceptos: hooks de Git, pre-commit, detección de secretos, protección de ramas en local.
Hecho: un commit de prueba con una clave falsa queda bloqueado por gitleaks, y un commit de prueba en `develop` queda bloqueado por `no-commit-to-branch`.

**T-0.7 · Backend mínimo** 🟢 · 24/11 · dep: T-0.5
`backend/app/config.py` con pydantic-settings, `main.py` con `GET /api/health` (Contrato C) y CORS desde `CORS_ORIGINS`. Un test con pytest.
Conceptos: FastAPI, rutas, pydantic-settings, CORS, pytest.
Hecho: `uv run uvicorn backend.app.main:app --reload` arranca, `/api/health` responde `{"status": "ok"}` y `uv run pytest` sale en verde.

**T-0.8 · Frontend mínimo** 🟢 · 24/11 · dep: T-0.7
Crear el proyecto con Vite (React + TypeScript), ESLint y Prettier. `src/api/client.ts` llama a `/api/health` y la página muestra el estado de la API.
Conceptos: Vite, componentes de React, `fetch`, variables `VITE_`.
Hecho: `npm run dev` muestra "API: ok" con el backend encendido, y `npm run lint` sale sin errores.

**T-0.9 · Docker** ⚪ · 26/11 · dep: T-0.7, T-0.8
`Dockerfile` del backend y del frontend, y `docker-compose.yml` que arranca los dos (`2_plan.md` §2.6). El destino del proxy de Vite pasa a ser configurable (`API_PROXY_TARGET`), porque dentro de Docker `127.0.0.1` no apunta al backend.
Conceptos: imagen, contenedor, Dockerfile, Docker Compose, puertos, red entre contenedores.
Hecho: `docker compose up` arranca todo y el frontend muestra "API: ok".

**T-0.10 · CI con GitHub Actions** ⚪ · 26/11 · dep: T-0.7, T-0.8
`.github/workflows/ci.yml`: ruff, pytest, ESLint y build del frontend en cada PR a `develop` y a `main`.
Conceptos: integración continua, workflows, jobs.
Hecho: un PR de prueba muestra el check del CI en verde.

**T-0.11 · README y `.env.example`** ⚪ · 26/11 · dep: T-0.9
README inicial (qué es, cómo arrancarlo en local y con Docker) y `.env.example` con todas las variables del Contrato F vacías.
Conceptos: documentación de un proyecto, variables de entorno.
Hecho: otra persona puede arrancar el proyecto siguiendo solo el README.

**T-0.12 · Preparar la reunión con Syntax** ⚪ · 24/11
Lista de preguntas para resolver P-1, P-3, P-4 y P-5, y propuesta provisional de categorías, prioridades y equipos (Contrato A).
Conceptos: validación de requisitos con el cliente.
Hecho: documento de preguntas compartido con el equipo antes del 25/11.

**T-0.13 · Medir el LLM local** ⚪ · 24/11
Instalar Ollama y probar un modelo pequeño con 5 tickets de ejemplo. Anotar los segundos por respuesta y la calidad del español.
Conceptos: LLM local, Ollama, latencia.
Hecho: tiempos y observaciones anotados en `docs/learnings.md`, listos para decidir P-1.

---

## Fase 1 — 🟢 Nivel 1 · Base (26/11 – 2/12)

**T-1.1 · Actualizar la spec tras la reunión** ⚪ · 26/11 · dep: T-0.12
Actualizar `1_spec.md`, `2_plan.md` y `3_tasks.md` con lo acordado con Syntax el 25/11: campos a predecir, comparativa de cuatro enfoques, LLM en la nube permitido, un solo equipo y revisión humana siempre. Fijar el número de tickets semilla y del test manual por producto, y anotarlo en el criterio "Hecho" de T-1.2 y T-1.3.
Conceptos: la spec como fuente de verdad.
Hecho: PR `docs/T-1.1-…` fusionado, spec v2.0 aprobada y cantidades de T-1.2 y T-1.3 fijadas.

**T-1.14 · Etiquetas y guía de etiquetado** 🟢 · 26/11 · dep: T-1.1
Crear `config/labels.json` con los productos y las escalas del Contrato A. Escribir `ml/labeling_guide.md` con ejemplos de referencia de cada nivel de severidad, urgencia y frustración, acordados por todo el equipo (R-12).
Conceptos: etiquetado de datos, coherencia entre etiquetadores.
Hecho: `config/labels.json` contiene los productos y las escalas del Contrato A, y la guía tiene al menos un ejemplo por nivel de cada campo, revisado por todo el equipo.

**T-1.2 · Tickets semilla** 🟢 · 27/11 · dep: T-1.14
Escribir a mano tickets semilla de cada producto en `ml/data/seed/`, con el formato del Contrato A (`source = seed`) y siguiendo la guía de etiquetado. Los productos se reparten entre los dos roles. Si la lista de productos (P-4) no está confirmada, se usan los provisionales y se revisa el campo `product` cuando llegue.
Conceptos: etiquetado de datos, clases equilibradas.
Hecho: CSV con 10 tickets por producto (7 en inglés y 3 en español; 50 en total), con los tres niveles de cada campo representados, que pasa la validación de T-1.4.

**T-1.3 · Test manual** 🟢 · 27/11 · dep: T-1.14
Escribir a mano el conjunto de test en `ml/data/manual_test/` (`source = manual_test`, `split = test`), con tickets realistas: faltas de ortografía, mensajes cortos y temas mezclados (D-7).
Conceptos: conjunto de test, fuga de datos (*data leakage*).
Hecho: CSV con 8 tickets por producto (5 en inglés y 3 en español; 40 en total), con los tres niveles de cada campo representados, escrito sin LLM, que pasa la validación de T-1.4.

**T-1.4 · Validación del Contrato A** 🟢 · 26/11 · dep: T-1.14
Script que comprueba que un CSV cumple el Contrato A (campos, longitudes y valores permitidos, leídos de `config/labels.json`). Con tests.
Conceptos: validación de datos, pandas.
Hecho: el script detecta un CSV incorrecto de prueba y `uv run pytest` sale en verde.

**T-1.5 · Generar variaciones con el LLM** 🟢 · 28/11 · dep: T-1.2, T-1.4
`ml/src/generate_data.py`: a partir de los tickets semilla, genera variaciones realistas con el LLM (`source = generated`), en el mismo idioma del ticket semilla y con sus mismas etiquetas. El prompt se guarda en `ml/prompts/`. Las variaciones pasan la validación de T-1.4. Con un LLM local sin GPU la generación puede tardar horas (R-1): se ejecuta en segundo plano o con el LLM en la nube.
Conceptos: generación de datos sintéticos, prompts, diversidad de los datos.
Hecho: dataset en `ml/data/processed/` que cumple el Contrato A, con el número de tickets por producto y por idioma anotado en `ml/experiments.md`.

**T-1.6 · División train / validation** 🟢 · 28/11 · dep: T-1.5
`ml/src/split.py`: división estratificada por producto con semilla fija. Un test comprueba que ningún ticket del test manual está en train ni en validation.
Conceptos: train, validation y test; estratificación; semilla.
Hecho: archivos de train y validation generados y el test de fuga de datos en verde.

**T-1.7 · Modelo de referencia y evaluación** 🟢 · 28/11 · dep: T-1.6
`ml/src/evaluate.py`: F1 macro y matriz de confusión de cada uno de los cuatro campos, y F1 macro medio, sobre validation y test; F1 macro medio por idioma; segundos por ticket. Incluye el modelo de referencia que siempre predice el valor más frecuente de cada campo (§1.5). Sirve para los cuatro enfoques.
Conceptos: F1 macro, accuracy, matriz de confusión, clasificación multisalida, modelo de referencia.
Hecho: resultados del modelo de referencia anotados en `ml/experiments.md`.

**T-1.8 · Enfoque 1 · TF-IDF + Regresión Logística** 🟢 · 29/11 · dep: T-1.7
Rol: A (label `rol-a`).
Entrenar y evaluar el enfoque 1 para los cuatro campos (D-8).
Conceptos: TF-IDF, Regresión Logística, pipeline de scikit-learn.
Hecho: resultados en validation anotados en `ml/experiments.md` y reproducibles con la semilla.

**T-1.9 · Enfoque 2 · Embeddings + Regresión Logística** 🟢 · 29/11 · dep: T-1.7
Rol: B (label `rol-b`).
Entrenar y evaluar el enfoque 2 para los cuatro campos, con embeddings de un modelo multilingüe de `sentence-transformers` (D-8, D-9).
Conceptos: embeddings, `sentence-transformers`, Regresión Logística.
Hecho: resultados en validation anotados en `ml/experiments.md` y reproducibles con la semilla.

**T-1.15 · Enfoque 3 · LLM local como clasificador** 🟢 · 29/11 · dep: T-1.7
Rol: A (label `rol-a`).
`ml/src/llm_classify.py`: clasificar con el LLM local (Ollama) pidiendo los cuatro campos en JSON. El prompt se guarda en `ml/prompts/` y las respuestas se validan en código contra `config/labels.json` (Contrato D). Elegir el modelo local (P-13).
Conceptos: prompts, salida estructurada en JSON, validación de la respuesta de un LLM.
Hecho: F1 de cada campo en validation, segundos por ticket y % de respuestas válidas anotados en `ml/experiments.md`.

**T-1.16 · Enfoque 4 · LLM en la nube como clasificador** 🟢 · 29/11 · dep: T-1.15
Rol: B (label `rol-b`).
Elegir el proveedor y el modelo de la API gratuita (P-13) y clasificar con el mismo prompt y el mismo código que T-1.15, cambiando solo el `.env` (D-12). La clave va solo en `.env`.
Conceptos: APIs de LLM, claves secretas, límites de uso.
Hecho: F1 de cada campo en validation, segundos por ticket, % de respuestas válidas y límites del plan gratuito anotados en `ml/experiments.md`.

**T-1.10 · Comparativa y elección del enfoque** 🟢 · 30/11 · dep: T-1.8, T-1.9, T-1.15, T-1.16
Comparar los cuatro enfoques y el modelo de referencia con los criterios de D-8; medir el elegido sobre el test manual; fijar el objetivo de F1 en `1_spec.md` §1.5. Si gana un enfoque de ML, guardar el modelo en `models/`. Preparar la tabla comparativa como primer ejemplo para Syntax (P-14).
Conceptos: selección de modelos, sobreajuste, compromiso entre calidad, velocidad y coste.
Hecho: tabla comparativa en `ml/experiments.md`, decisión anotada como D-x en la spec con su motivo y resultados del test manual registrados.

**T-1.11 · Endpoint de clasificación** 🟢 · 30/11 · dep: T-1.10
Rol: A (label `rol-a`).
`services/classifier.py` carga el enfoque elegido una sola vez (si es un LLM, usa `services/llm.py`). `POST /api/tickets/classify` devuelve los cuatro campos (Contrato C). Tests de respuesta correcta y de error 422.
Conceptos: servicio, carga del modelo, esquemas Pydantic, códigos de error.
Hecho: la ruta responde según el Contrato C y `uv run pytest` sale en verde.

**T-1.12 · Formulario y resultado** 🟢 · 30/11 · dep: T-0.8
Rol: B (label `rol-b`).
Formulario (asunto y descripción) y vista del resultado con los cuatro campos. Primero con respuestas de ejemplo con la forma del Contrato C; después, conectado a la API real. Test mínimo con Vitest.
Conceptos: formularios en React, estado, tipos de TypeScript, *mocks*.
Hecho: desde el navegador se escribe un ticket y se ven el producto, la severidad, la urgencia y la frustración devueltos por la API.

**T-1.13 · Primer despliegue** 🟢 · 1/12 · dep: T-1.11, T-1.12
Desplegar el backend en Render y el frontend en Vercel (`2_plan.md` §2.6). El frontend llama a la API con `VITE_API_URL`. Medir la memoria que usa el backend.
Conceptos: despliegue, variables de entorno en producción, límites de los planes gratuitos.
Hecho: la aplicación funciona en una URL pública (si Syntax lo permite, P-3) y Render queda confirmado en el plan, o sustituido por una alternativa con su motivo.

**T-1.GATE · Nivel 1 · Base** 🟢 · 2/12 · dep: T-1.1 a T-1.16
Conceptos: —
Hecho: gate de la spec §1.2 cumplido, PR `develop` → `main` fusionado, tag `v1-base` y release. `docs/learnings.md` y README actualizados.

---

## Fase 2 — 🟡 Nivel 2 · Ampliación (3/12 – 5/12)

**T-2.1 · Base de datos** 🟡 · 3/12 · dep: T-1.GATE
`db/session.py` y `db/models.py` con SQLAlchemy (D-13). Los tickets clasificados se guardan en SQLite.
Conceptos: ORM, SQLAlchemy, tablas, sesión, SQLite.
Hecho: tras clasificar un ticket, aparece guardado en la base de datos local; tests en verde.

**T-2.2 · Enrutado al equipo** 🟡 · 3/12 · dep: T-1.GATE
`services/routing.py` con la tabla configurable producto → equipo (D-16, Contrato D); hoy todos los productos van al único equipo. `classify` devuelve también `team`. Frontend: mostrar el equipo.
Conceptos: reglas de negocio, separación de responsabilidades.
Hecho: la API y la interfaz muestran el equipo de la tabla para cada producto, y cambiar la tabla cambia el equipo sin tocar el código; tests en verde.

**T-2.3 · Tickets similares** 🟡 · 4/12 · dep: T-2.1
`services/similarity.py` con embeddings (D-9) y `POST /api/tickets/similar`. Ajustar `SIMILARITY_THRESHOLD` con un pequeño conjunto de pares etiquetados a mano. Frontend: mostrar los similares.
Conceptos: embeddings, similitud coseno, umbral.
Hecho: la ruta responde según el Contrato C, el umbral elegido y su precisión están anotados en `ml/experiments.md`, y la interfaz muestra los similares.
⏭️ **Pasa a próximos pasos** (reajuste del 13/12).

**T-2.4 · Panel de calidad del modelo (Model quality)** 🟡 · 14/12 · dep: T-1.GATE
`GET /api/metrics` (Contrato C) con las comparativas de validation y del test manual. Página Model quality con Nivo, en una sola pantalla: gráfico de calidad frente a velocidad (F1 medio y segundos por ticket, eje en escala logarítmica), resultado del test final, tabla comparativa de los enfoques, matriz de confusión de cada campo como mapa de calor (selector de campo y de conjunto) y barras de precision, recall y F1 por valor. Incluye el acceso al formulario de T-1.12 ("Try a ticket with each model").
Conceptos: métricas por clase, matriz de confusión, escala logarítmica, Nivo, visualización de datos.
Hecho: el panel muestra las métricas del enfoque elegido y la comparativa, y coinciden con `ml/experiments.md`.

**T-2.5 · Inbox** 🟡 · 14/12 · dep: T-2.1, T-2.2
Backend (PR #88): rutas de tickets del Contrato C, prioridad y orden de la cola (Contrato D) y tickets de demo al arrancar con la base de datos vacía. Frontend: pantalla de bienvenida al abrir la app, cola con las pestañas *Waiting* y *Triaged*, aviso de espera en naranja, tarjeta del ticket con la sugerencia y el equipo, **Confirm** (↵) y **Correct** (E), aviso del ticket anterior, siguiente en la cola y decisiones recientes editables. Con la cola vacía: "All caught up".
Conceptos: estado en React, llamadas a la API, atajos de teclado, revisión humana (D-17).
Hecho: al abrir la app se ve la cola ordenada según el Contrato D; confirmar o corregir un ticket lo pasa a *Triaged* con la decisión guardada en la base de datos; tests en verde.

**T-2.GATE · Nivel 2 · Ampliación** 🟡 · 5/12 · dep: T-2.1, T-2.2, T-2.4, T-2.5
Conceptos: —
Hecho: gate de la spec §1.2 cumplido, desplegado, PR `develop` → `main` fusionado, tag `v2-ampliacion` y release. `docs/learnings.md` actualizado.

---

## Fase 3 — 🟠 Nivel 3 · Avanzado (6/12 – 9/12)

**T-3.1 · Indicador de confianza** 🟠 · 6/12 · dep: T-2.GATE
`classify` devuelve la confianza de cada campo y `needs_review` (D-10). Ajustar `CONFIDENCE_THRESHOLD` con el conjunto de validación. Frontend: aviso visible de "revisar con prioridad". Si el enfoque elegido es un LLM, aplicar lo decidido en P-12.
Conceptos: probabilidades de un clasificador, umbral, compromiso entre errores y revisión.
Hecho: el umbral y el % de errores que quedan marcados están anotados en `ml/experiments.md`; tests en verde.
⏭️ **Pasa a próximos pasos** (reajuste del 13/12).

**T-3.2 · Cliente del LLM y selector de modelo (Settings)** 🟠 · 14/12 · dep: T-2.GATE
Backend: `services/llm.py`, único cliente del LLM, con proveedor configurable (D-12), tiempo máximo y error 503 (Contrato C). `GET` y `PUT /api/settings`; si el modelo elegido falla y el respaldo está activo, se clasifica con TF-IDF (Contrato D). Frontend: página Settings con el selector de modelo (Groq · Qwen · TF-IDF, desactivando los que no estén disponibles) y el interruptor de respaldo; estado del modelo en la barra lateral ("online" o "backup mode" en naranja) (D-23).
Conceptos: cliente HTTP, configuración, *timeouts*, manejo de errores, respaldo.
Hecho: el modelo elegido en Settings clasifica los tickets nuevos; si falla, se clasifica con TF-IDF y la barra lateral lo indica; tests en verde.

**T-3.3 · Respuesta sugerida** 🟠 · 7/12 · dep: T-3.2
`POST /api/tickets/suggest-reply` y su vista en el frontend. Banco de pruebas fijo de tickets y prompt, revisado con el checklist de §1.5 (idioma, tono, no inventa datos).
Conceptos: diseño de prompts, evaluación de IA generativa.
Hecho: la interfaz muestra el borrador de respuesta y los resultados del banco de pruebas están anotados.
⏳ **Solo si hay tiempo** antes del código congelado (14/12); si no, pasa a próximos pasos.

**T-3.4 · Estadísticas** 🟠 · 8/12 · dep: T-2.1
`services/stats.py` con consultas SQL con parámetros (D-14) y `GET /api/stats`. Al arrancar, si la base de datos está vacía, se cargan tickets de ejemplo del dataset.
Conceptos: SQL (`SELECT`, `GROUP BY`, `COUNT`), consultas parametrizadas, inyección SQL.
Hecho: la ruta devuelve el volumen por producto, severidad, urgencia y frustración, y el dataset de ejemplo se carga al arrancar con la base de datos vacía; tests en verde.
⏭️ **Pasa a próximos pasos**: sustituida por My activity (D-22).

**T-3.5 · My activity (cuadro de mando del agente)** 🟠 · 14/12 · dep: T-2.5
Página con el día del agente: tickets en espera y el más antiguo, tickets triados, % confirmados sin cambios, % de sugerencias aceptadas por campo y volumen triado por producto y por prioridad. Se calcula en el frontend a partir de `GET /api/tickets` (D-22).
Conceptos: dashboards, datos derivados en el frontend, Nivo.
Hecho: My activity muestra los datos de los tickets de la base de datos y cambia al triar un ticket.

**T-3.6 · Despliegue final** 🟠 · 14/12 · dep: T-3.2, T-3.5 (y T-3.3 si se hace)
Desplegar con el LLM en la nube como proveedor (R-3). Comprobar toda la aplicación en la URL pública.
Conceptos: despliegue completo, variables de entorno en producción.
Hecho: las funcionalidades de los tres niveles funcionan en la versión desplegada.

**T-3.GATE · Nivel 3 · Avanzado** 🟠 · 14/12 · dep: T-3.2, T-3.5, T-3.6 (y T-3.3 si se hace)
Conceptos: —
Hecho: gate de la spec §1.2 cumplido, PR `develop` → `main` fusionado, tag `v3-avanzado` y release. `docs/learnings.md` actualizado.

---

## Fase 4 — Entrega y presentaciones (6/12 – 15/12)

**T-4.1 · Presentación** ⚪ · 6/12 – 9/12 · dep: T-1.GATE
Diapositivas preparadas en paralelo al nivel 3: problema, solución, arquitectura, datos y modelo, demo, resultados y aprendizajes. Cada gate cerrado aporta sus resultados y capturas.
Conceptos: —
Hecho: presentación completa, revisada por todo el equipo, antes del cierre del 9/12.

**T-4.2 · README final y documentación** ⚪ · 9/12 · dep: T-3.GATE
README completo (qué es, arquitectura, cómo arrancarlo, resultados del modelo, equipo). `ml/experiments.md` y `docs/learnings.md` revisados. Al haberse actualizado en cada gate, solo requiere una revisión final.
Conceptos: —
Hecho: README revisado por todo el equipo.

**T-4.3 · Código congelado y entrega** ⚪ · 14/12 · dep: T-4.2
Tag `v1.0` y release. A partir de aquí no se modifica el código.
Conceptos: —
Hecho: release `v1.0` publicada el 14/12 y entrega realizada según las condiciones de Factoría F5.

**T-4.4 · Presentación de ensayo ante Factoría F5** ⚪ · 10/12 (mañana, presencial) · dep: T-4.1, T-4.3
Presentación y demo en directo. Anotar los comentarios recibidos. Abrir la demo desplegada unos minutos antes para que el servidor esté despierto (R-10).
Conceptos: —
Hecho: presentación realizada y comentarios anotados.

**T-4.5 · Vídeo de la demo** ⚪ · 11/12 · dep: T-4.3
Grabar la demo completa como plan B por si algo falla en directo.
Conceptos: —
Hecho: vídeo guardado y probado.

**T-4.6 · Mejoras de la presentación** ⚪ · 11/12 – 14/12 · dep: T-4.4
Aplicar a la presentación los comentarios de Factoría F5 del ensayo.
Conceptos: —
Hecho: presentación actualizada y revisada por todo el equipo.

**T-4.7 · Ensayo final** ⚪ · 14/12 · dep: T-4.5, T-4.6
Ensayo completo con tiempos y preguntas de prueba sobre cualquier parte del proyecto.
Conceptos: —
Hecho: ensayo completo dentro del tiempo disponible.

**T-4.8 · Presentación final** ⚪ · 15/12 (presencial) · dep: T-4.7
Abrir la demo desplegada unos minutos antes (R-10). Tener preparados la demo en local con Docker y el vídeo como plan B.
Conceptos: —
Hecho: proyecto presentado.

---

## Extras (después de la entrega, o antes si hay margen)

Ninguno por ahora. Las ideas nuevas se registran como `E-n` en la spec y su issue con la etiqueta `extras`.

---

## Calendario (provisional)

| Día | Trabajo | Cierre |
|---|---|---|
| Lun 23/11 | T-0.1, T-0.2 | Specs en `develop` |
| Mar 24/11 | T-0.3 a T-0.8, T-0.13 | Backend y frontend mínimos |
| Mié 25/11 | T-0.12 · **reunión con Syntax** | |
| Jue 26/11 | T-0.9 a T-0.11 · T-1.1 · T-1.14 · T-1.4 | Fase 0 cerrada · spec v2.0 |
| Vie 27/11 | T-1.2, T-1.3 · confirmar horas de fin de semana | Datos manuales listos |
| Sáb 28/11 | T-1.5, T-1.6, T-1.7 | Dataset completo · ⏳ según P-8 |
| Dom 29/11 | T-1.8, T-1.9, T-1.15, T-1.16 | Cuatro enfoques medidos · ⏳ según P-8 |
| Lun 30/11 | T-1.10, T-1.11, T-1.12 | Enfoque elegido |
| Mar 1/12 | T-1.13 | Primer despliegue |
| Mié 2/12 | T-1.GATE | 🟢 `v1-base` |
| Jue 3/12 | T-2.1, T-2.2 | |
| Vie 4/12 | T-2.3 | |
| Sáb 5/12 | T-2.4, T-2.GATE | 🟡 `v2-ampliacion` · ⏳ según P-8 |
| Dom 6/12 | T-3.1, T-3.2 · inicio de T-4.1 | ⏳ según P-8 |
| Lun 7/12 | T-3.3 · T-4.1 | |
| Mar 8/12 | T-3.4, T-3.5 · T-4.1 | Festivo nacional · ⏳ confirmar si se trabaja |
| Mié 9/12 | T-3.6, T-3.GATE, T-4.1, T-4.2, T-4.3 | 🟠 `v3-avanzado` · **código congelado** · `v1.0` |
| Jue 10/12 | T-4.4 (mañana) | **Presentación de ensayo ante Factoría F5 (presencial)** |
| Vie 11/12 | T-4.5, T-4.6 | Vídeo de la demo |
| Sáb 12/12 | T-4.6 | Presentación mejorada |
| Dom 13/12 | **Colchón** (sin planificar) | |
| Lun 14/12 | T-4.7 | Ensayo final |
| Mar 15/12 | T-4.8 | **Presentación final (presencial)** |

**Aviso:** antes del código congelado no queda ningún día de colchón, y el 9/12 concentra el cierre del nivel 3 y la entrega. El nivel 1 tiene ahora más tareas (cuatro campos y cuatro enfoques). Se revisará el 27/11, al confirmar las horas de fin de semana (P-8), y se aplicará el plan de recorte si es necesario. La próxima reunión con Syntax (P-14) puede requerir adelantar una primera versión de la comparativa.

---

## Plan de recorte

Si hay retraso, se recorta en este orden:

1. Pulido visual del frontend (estilos, animaciones).
2. Tests del frontend con Vitest.
3. Gráficos de Nivo del cuadro de mando → tabla sencilla con los mismos datos.
4. Banco de pruebas de la respuesta sugerida → reducido a pocos tickets.
5. Tickets evaluados con los LLM (enfoques 3 y 4) → un subconjunto del test, si el tiempo o los límites del plan gratuito no permiten el test completo.

**No se recortan:** las funcionalidades de los tres niveles del briefing · el test manual y las métricas · la comparativa entre modelos locales y en la nube (petición de Syntax) · Docker · el despliegue · las reglas de seguridad · la presentación del 10/12 · el vídeo de la demo y el ensayo final.

### Reajuste del 26/11

Tras la reunión con Syntax del 25/11 cambian los campos a predecir y se añade la comparativa de cuatro enfoques (spec v2.0):

- T-0.9, T-0.10 y T-0.11 pasan del 25/11 al 26/11.
- T-1.1 actualiza la spec, el plan y las tareas.
- Nuevas tareas: T-1.14 (etiquetas y guía de etiquetado), T-1.15 (LLM local como clasificador) y T-1.16 (LLM en la nube como clasificador). Los IDs existentes se mantienen para no romper las issues.
- T-1.8 y T-1.9 pasan a ser los enfoques 1 y 2, y T-1.10 compara los cuatro.
- Se adaptan T-1.2 a T-1.7, T-1.11 a T-1.13, T-2.2, T-2.4, T-3.1, T-3.2, T-3.4, T-3.5 y T-3.6 a los nuevos campos.
- Lo que se pierde: ningún nivel del briefing. Aumenta el riesgo de tiempo del nivel 1 (R-5).
- Idiomas (spec v2.1): los tickets de Syntax llegan en inglés y el equipo trabaja en inglés y en español (D-18); la interfaz pasa a inglés (D-19). Se fijan las cantidades de T-1.2 y T-1.3. No cambia el calendario.

### Reajuste del 13/12

Tras el ensayo del 10/12 (pedían una demo más realista y explicar mejor la elección del modelo) y la reunión con Sergio del 11/12 (spec v2.3):

- El código congelado pasa del 9/12 al **14/12**.
- **Nueva tarea:** T-2.5 · Inbox (D-21). Recoge el backend del PR #88.
- **Reescritas:** T-2.4 (Model quality, una sola pantalla), T-3.2 (añade el selector de modelo, D-23) y T-3.5 (My activity, D-22).
- **Pasan a próximos pasos:** T-2.3 (similares), T-3.1 (confianza) y T-3.4 (`/api/stats`). T-3.3 (respuesta sugerida), solo si hay tiempo.
- Reparto (`2_plan.md` §2.13): Rol A, frontend de T-2.5, T-2.4 y T-3.5; Rol B, T-3.2 completa.
- Lo que se pierde del briefing: duplicados (nivel 2) e indicador de confianza (nivel 3), documentados en la spec §1.6 y §1.7.
