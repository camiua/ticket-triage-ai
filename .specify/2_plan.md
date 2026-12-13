# 2. Plan — organización y ejecución

Repo: `ticket-triage-ai` · rama de trabajo: `develop` · rama estable: `main`

> **Estado:** v2.1 · aprobado (26/11/2026). Adapta el plan a la spec v2.1 (cuatro campos, comparativa de cuatro enfoques y tickets en inglés y en español).
> Desarrolla cómo se construye lo definido en `.specify/1_spec.md`. Si algo de aquí contradice la spec, manda la spec.

---

## 2.1 Principios de trabajo

- Entender antes de implementar.
- Incrementos pequeños y verificables.
- Decisiones con su motivo.
- Medir en lugar de opinar.
- La complejidad entra cuando hace falta, no antes.
- Lo aprendido se anota al momento.

---

## 2.2 Stack

| Capa | Tecnología | Referencia |
|---|---|---|
| Lenguaje backend y ML | Python 3.12 | — |
| Entorno y dependencias | `uv` (`pyproject.toml` + `uv.lock`) | D-3 |
| API | FastAPI + Uvicorn | D-1 |
| Validación y configuración | Pydantic + pydantic-settings | Contrato C · Contrato F |
| Acceso a datos | SQLAlchemy | D-13 · D-14 |
| Base de datos | SQLite (local y desplegado) | D-13 |
| Datos y ML | pandas · scikit-learn · joblib | D-8 |
| Embeddings | sentence-transformers con un modelo multilingüe: enfoque 2 de la comparativa (nivel 1) y duplicados (nivel 2) | D-8 · D-9 · D-18 |
| LLM | Ollama (local) y una API gratuita en la nube (proveedor por decidir, P-13), según `LLM_PROVIDER` | D-8 · D-11 · D-12 |
| Notebooks | Jupyter (solo exploración) | — |
| Frontend | React + TypeScript + Vite | D-2 |
| Gráficos del panel y del cuadro de mando | Nivo (barras, tartas y mapa de calor para la matriz de confusión) | Niveles 2 y 3 |
| Tests | pytest (backend y ML) · Vitest (frontend, mínimo) | §2.9 |
| Linter y formato | ruff (Python) · ESLint + Prettier (frontend) | §2.9 |
| Seguridad del repositorio | pre-commit + gitleaks | §2.12 |
| CI | GitHub Actions | §2.9 |
| Contenedores | Docker + Docker Compose | D-4 |
| Despliegue | Render (backend) · Vercel (frontend) | D-5 |

---

## 2.3 Estructura del repositorio

```
ticket-triage-ai/
├── .specify/
│   ├── 1_spec.md
│   ├── 2_plan.md
│   └── 3_tasks.md
├── .github/
│   ├── workflows/ci.yml
│   ├── pull_request_template.md
│   └── ISSUE_TEMPLATE/
├── backend/
│   ├── app/
│   │   ├── main.py              ← crea la app FastAPI y registra las rutas
│   │   ├── config.py            ← único punto de lectura del .env
│   │   ├── api/                 ← rutas (una por recurso)
│   │   ├── schemas/             ← modelos Pydantic de entrada y salida (Contrato C)
│   │   ├── services/
│   │   │   ├── classifier.py    ← carga el enfoque elegido y predice   🟢
│   │   │   ├── routing.py       ← producto → equipo (D-16)             🟡
│   │   │   ├── similarity.py    ← tickets similares                    🟡
│   │   │   ├── llm.py           ← único cliente del LLM                🟢
│   │   │   └── stats.py         ← estadísticas en SQL                  🟠
│   │   └── db/
│   │       ├── session.py       ← único punto de conexión a la BD
│   │       └── models.py        ← tablas (SQLAlchemy)
│   ├── tests/
│   └── Dockerfile
├── config/
│   └── labels.json              ← productos y escalas (Contrato A); único sitio donde se definen
├── ml/
│   ├── data/
│   │   ├── seed/                ← tickets semilla escritos a mano
│   │   ├── manual_test/         ← test escrito a mano (nunca se entrena con él)
│   │   └── processed/           ← dataset final (Contrato A)
│   ├── src/
│   │   ├── generate_data.py     ← variaciones con el LLM
│   │   ├── split.py             ← división train / validation
│   │   ├── train.py             ← entrena los enfoques 1 y 2 (ML)
│   │   ├── llm_classify.py      ← clasifica con el LLM: enfoques 3 y 4
│   │   └── evaluate.py          ← métricas de los cuatro enfoques sobre validation y test
│   ├── prompts/                 ← prompts versionados (clasificación, variaciones, respuesta)
│   ├── notebooks/               ← exploración (sin tests)
│   ├── tests/
│   ├── labeling_guide.md        ← guía de etiquetado con ejemplos de referencia (R-12)
│   └── experiments.md           ← tabla de experimentos y comparativa
├── models/                      ← modelo final elegido (ver §2.12)
├── frontend/
│   ├── src/
│   │   ├── api/client.ts        ← único cliente HTTP
│   │   ├── types/               ← tipos que reflejan el Contrato C
│   │   ├── components/
│   │   └── pages/
│   └── Dockerfile
├── docs/
│   └── learnings.md             ← aprendizajes, escritos al cerrar cada nivel
├── docker-compose.yml
├── pyproject.toml
├── uv.lock
├── .env.example
├── .pre-commit-config.yaml
├── .gitignore
└── README.md
```

**Motivos:**
- Un solo `pyproject.toml` para `backend/` y `ml/`: el backend necesita las mismas librerías de ML para cargar el modelo, y así solo hay un entorno.
- `ml/` separado de `backend/`: entrenar y servir son tareas distintas; el backend solo **carga** el modelo ya entrenado.
- `config/labels.json` en la raíz: lo leen tanto `ml/` como `backend/`, así los productos y las escalas se cambian en un solo sitio (Contrato A).
- `ml/prompts/`: los prompts se guardan como archivos, igual que el código, para poder repetir los experimentos con el LLM.
- Lo marcado con 🟡 y 🟠 se crea en el nivel correspondiente, no antes.

---

## 2.4 Reglas del código

| Regla | Detalle |
|---|---|
| Capas | `api/` (rutas) → `services/` (lógica) → `db/` (datos). Las rutas no contienen lógica de negocio |
| Un único punto de acceso por dependencia | Configuración: `config.py` · BD: `db/session.py` · LLM: `services/llm.py` · Modelo: `services/classifier.py` |
| Nada de configuración fija en el código | Todo valor configurable (umbrales, URLs, modelo del LLM) sale del `.env` (Contrato F) |
| Errores controlados | Los errores devuelven el código y el mensaje del Contrato C. Ningún error interno muestra detalles técnicos al usuario |
| Tipos | Type hints en todas las funciones de Python; Pydantic para entrada y salida de la API |
| SQL | Consultas de estadísticas en SQL con parámetros (D-14). Nunca valores insertados en el texto |
| Comentarios | En español, breves: explican el **porqué**, no el qué |
| Reproducibilidad (ML) | Semilla fija (`RANDOM_SEED`) en todas las divisiones y entrenamientos |
| Test manual (ML) | `ml/data/manual_test/` solo se lee en `evaluate.py`. Un test comprueba que no entra en el entrenamiento. Tampoco se usa para ajustar los prompts del LLM (D-7) |
| Experimentos (ML) | Cada experimento se anota en `ml/experiments.md`: fecha, enfoque, modelo o prompt, parámetros, datos usados, F1 macro de cada campo, segundos por ticket y, en el LLM, % de respuestas válidas |
| Salida del LLM | La clasificación con LLM se pide en JSON y se valida en código contra `config/labels.json`; un valor no permitido cuenta como error (Contrato D) |
| Idiomas | Código, ramas, nombres de archivo e interfaz en inglés (D-19). Commits, issues, PR y documentación en español |

---

## 2.5 Reglas del frontend

| Regla | Detalle |
|---|---|
| Un único cliente HTTP | Todas las llamadas a la API pasan por `src/api/client.ts` |
| Tipos del contrato | `src/types/` refleja el Contrato C. Si el contrato cambia, se cambian a la vez |
| Trabajo en paralelo | Mientras la API no esté lista, el frontend usa respuestas de ejemplo con la forma del Contrato C |
| Estados visibles | Cada llamada muestra carga, error y resultado |
| Variables públicas | Toda variable `VITE_` es pública: nunca lleva secretos. Solo `VITE_API_URL` |
| Interfaz | En inglés (D-19). Diseño limpio y sencillo; el pulido visual va al final (plan de recorte) |

---

## 2.6 Docker y despliegue

| Aspecto | Decisión | Motivo |
|---|---|---|
| Local | `docker compose up` arranca backend y frontend | D-4: mismo arranque en cualquier ordenador |
| Ollama | Se ejecuta **fuera** de Docker; el backend se conecta con `OLLAMA_BASE_URL` | Con 12 GB de RAM, Ollama dentro de Docker va justo (R-7) |
| Base de datos desplegada | SQLite; al arrancar, si está vacía, se carga el dataset de ejemplo | D-13 · R-9 |
| Primer despliegue | Al cerrar el nivel 1, aunque sea mínimo | R-2: detectar problemas de memoria pronto |
| Plataforma | **Render** para el backend y **Vercel** para el frontend | Planes gratuitos y experiencia previa del equipo. Render se confirma en el primer despliegue (T-1.13): si el backend no cabe en la memoria del plan gratuito (R-2), se elige una alternativa en ese momento |

---

## 2.7 Ramas, commits y PRs

- `main` solo recibe merges desde `develop` al cerrar cada nivel. `develop` es la rama por defecto y nunca se trabaja directamente en ella.
- **Protección de ramas (P-9):** GitHub no aplica reglas de protección en un repositorio privado con cuenta gratuita (comprobado el 24/11). Se aplica como **regla del equipo**: nadie hace push directo a `main` ni a `develop`; todo entra mediante PR, con la revisión que indica la tabla de abajo y con el CI en verde; sin force push y sin borrar estas ramas. El hook `no-commit-to-branch` de pre-commit bloquea en local los commits directos en `main` y `develop` (T-0.6). Si más adelante el repositorio pasa a público o se dispone de un plan que lo permita, se activa la protección en GitHub.
- Una rama por tarea desde `develop` actualizado: `feature/`, `fix/`, `docs/`, `chore/` + `T-x.y-<descripción>`.
- Commits convencionales, uno por idea: `tipo(ámbito): verbo en infinitivo + descripción`, con el prefijo en inglés y el mensaje en español. Prefijos: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `ci`.
- PR: título = commit convencional + ID de la tarea. Descripción: `## Qué hace` → `Closes #N` → `## Cómo probarlo` → `## Checklist`. En el checklist, cada casilla indica de dónde sale y solo se marca `[x]` lo comprobado. Merge siempre con *merge commit*.
- **Revisión según el tipo de PR:**

| Tipo de PR | Revisión | Motivo |
|---|---|---|
| `feature/` y `fix/` | Obligatoria: la aprueba la otra persona en menos de 24 h | Es donde un error rompe la aplicación; además, todo el equipo conoce el código |
| `docs/` y `chore/` | No obligatoria: quien abre el PR lo fusiona y avisa al resto del equipo | Riesgo bajo; no debe bloquear el trabajo |
| `develop` → `main` (gates) | Obligatoria, con todo el equipo | Cierra un nivel completo |

- Al cerrar una tarea: merge → `git switch develop` → `git pull` → `git branch -d <rama>`.
- Un tag al cerrar cada nivel (`v1-base`, `v2-ampliacion`, `v3-avanzado`) y `v1.0` al congelar el código (14/12, ver `3_tasks.md`).

---

## 2.8 Issues, labels, milestones y tablero

| Elemento | Definición |
|---|---|
| Issues | Una por tarea, con su ID en el título (`T-1.4 · …`) |
| Labels de fase | `fase-0`, `nivel-1`, `nivel-2`, `nivel-3`, `entrega` |
| Labels de área | `ml`, `backend`, `frontend`, `infra`, `docs` |
| Labels especiales | `extras`, `gate` |
| Labels de rol | `rol-a`, `rol-b` (ver §2.13) |
| Milestones | Uno por fase, con su fecha (⏳ P-6) |
| Tablero | **Backlog · To Do · In Progress · In Review · Done** |

---

## 2.9 Calidad

| Herramienta | Qué hace | Dónde se ejecuta |
|---|---|---|
| ruff | Linter y formato de Python | pre-commit y CI |
| ESLint + Prettier | Linter y formato del frontend | pre-commit y CI |
| pytest | Tests del backend y del ML | CI |
| Vitest | Tests mínimos del frontend (formulario y resultado) | CI |
| gitleaks | Bloquea commits con secretos | pre-commit y CI |
| GitHub Actions | En cada PR a `develop` y a `main`: lint, tests y build del frontend | CI |

**Qué se testea:**

| Parte | Tests |
|---|---|
| API | Rutas del Contrato C: respuestas correctas y errores 422 y 503 |
| Reglas de negocio | Umbral de confianza, enrutado, umbral de similitud (Contrato D) |
| ML | El modelo carga y predice una categoría válida · el test manual nunca entra en el entrenamiento |
| Frontend | Formulario y resultado (mínimo; primero del plan de recorte de tests) |
| Notebooks | Sin tests: son exploración |

El CI y el linter se configuran en la **fase de arranque**, no al final.

---

## 2.10 Documentación

| Documento | Qué recoge | Cuándo se actualiza |
|---|---|---|
| `.specify/1_spec.md` | Qué y por qué (fuente de verdad) | Antes de tocar código, si algo cambia |
| `.specify/2_plan.md` | Cómo se trabaja | Si cambia una regla |
| `.specify/3_tasks.md` | Tareas, calendario y plan de recorte | En cada reajuste |
| `README.md` | Qué es, cómo arrancarlo, arquitectura, resultados y equipo | Al cerrar cada nivel |
| `ml/experiments.md` | Tabla de experimentos del ML | Tras cada entrenamiento |
| `docs/learnings.md` | Aprendizajes y problemas resueltos | Al cerrar cada nivel, no al final |
| `/docs` de FastAPI | Documentación automática de la API | Automática |
| Presentación | Problema, solución, arquitectura, resultados y aprendizajes | De forma progresiva en cada gate (T-4.1) |

---

## 2.11 Definición de "hecho"

Una tarea está hecha cuando:

- [ ] Cumple su criterio "Hecho" de `3_tasks.md`.
- [ ] Funciona en local.
- [ ] No hay secretos en el código (gitleaks en verde).
- [ ] Tests y linter en verde.
- [ ] PR revisado según su tipo (§2.7) y fusionado en `develop`, con la issue cerrada.
- [ ] Documentación actualizada si hacía falta.
- [ ] **Tareas de ML:** el resultado está anotado en `ml/experiments.md` y es reproducible con la semilla fija.
- [ ] La sección `## Qué hace` del PR describe cada pieza y su función.

---

## 2.12 Seguridad y datos

| Regla | Detalle |
|---|---|
| Secretos | Solo en `.env`, que nunca se sube. `.env.example` con valores vacíos |
| pre-commit con gitleaks | Desde la fase de arranque |
| Claves | Nunca se pegan en el chat. En los paneles de despliegue las introduce el equipo directamente |
| SQL | Siempre con parámetros (D-14) |
| Datos | Solo sintéticos. Sin datos reales de clientes ni de Syntax (Contrato G) |
| Datasets en el repositorio | Los CSV del dataset **sí se suben**: son sintéticos, pequeños y necesarios para reproducir los resultados |
| Modelos en el repositorio | Solo el **modelo final elegido**, si ocupa menos de 10 MB. Los modelos intermedios no se suben. Si el modelo final supera 10 MB, se adjunta a una Release de GitHub y se anota como reajuste |
| `.gitignore` | `.env`, `.venv/`, `node_modules/`, `__pycache__/`, la base de datos SQLite local, modelos intermedios y archivos pesados |

---

## 2.13 Equipo y coordinación

| Fase | Reparto | Motivo |
|---|---|---|
| Nivel 1 | Dataset compartido · **Rol A**: enfoque 1 (TF-IDF) y enfoque 3 (LLM local) · **Rol B**: enfoque 2 (embeddings) y enfoque 4 (LLM en la nube) · comparativa conjunta · después, Rol A: API y Rol B: frontend | Trabajo en paralelo; cada rol trabaja con un modelo de ML y un LLM, así ambos aprenden los dos tipos de enfoque |
| Niveles 2 y 3 | Por funcionalidades completas (de la API al frontend), alternando | Todo el equipo conoce el proyecto completo de cara a las presentaciones |
| Siempre | Revisión cruzada de los PR de código (§2.7) | Calidad y conocimiento compartido |

| Ritual | Cuándo | Para qué |
|---|---|---|
| Daily (10 min) | Al empezar cada mañana | Qué hice, qué haré, bloqueos |
| Revisión de PR de código | En menos de 24 h | Evitar bloqueos entre tareas |
| Revisión semanal (20–30 min) | Viernes | Tablero, ritmo frente al calendario y plan de recorte si hace falta |
| Canal del proyecto | Siempre | Comunicación diaria |

---

## 2.14 Decisiones pendientes del plan

No quedan decisiones pendientes en el plan.

### Decisiones resueltas

| # | Decisión | Resolución | Fecha |
|---|---|---|---|
| P-2 | Plataforma de despliegue | Render (backend) y Vercel (frontend), ver §2.6. Render se confirma en el primer despliegue (T-1.13) | 23/11 |
| P-9 | Protección de ramas | Regla del equipo (§2.7): GitHub no aplica reglas de protección en repositorios privados con cuenta gratuita | 24/11 |
