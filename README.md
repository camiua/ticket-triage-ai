# Ticket Triage AI

Asistente de IA para el triaje de tickets de soporte. La prueba de concepto recibe el asunto y la descripción de un ticket y propone su producto, severidad, urgencia y frustración; una persona revisa siempre la propuesta. Proyecto final de Factoría F5 en colaboración con Syntax.

La definición completa está en `.specify/1_spec.md`, el plan de trabajo en `.specify/2_plan.md` y las tareas en `.specify/3_tasks.md`.

## Estado actual

En esta fase inicial (Fase 0) la API expone `GET /api/health` y el frontend muestra su estado. La clasificación, el resto de endpoints y el modelo todavía no están implementados: las variables del Contrato F que no se indican como "en uso" más abajo están reservadas para esas tareas futuras.

## Tecnologías

Según las dependencias reales del repositorio:

- **Backend y ML:** Python 3.12, `uv` (`pyproject.toml` + `uv.lock`), FastAPI, Uvicorn y pydantic-settings; pandas, scikit-learn, joblib y sentence-transformers.
- **Desarrollo Python:** pytest, ruff y pre-commit.
- **Frontend:** React 19, TypeScript, Vite, ESLint y Prettier. Las dependencias se fijan en `frontend/package.json` y `frontend/package-lock.json`.
- **Contenedores:** Docker y Docker Compose (`backend/Dockerfile`, `frontend/Dockerfile` y `docker-compose.yml`).

SQLAlchemy ya está integrado y SQLite se utiliza como base de datos local; Nivo sigue previsto para fases posteriores.

## Estructura principal

```text
ticket-triage-ai/
├── .specify/                 # spec, plan y tareas (fuente de verdad del diseño)
├── .github/                  # workflow de CI, plantillas y scripts
├── backend/
│   ├── app/
│   │   ├── main.py           # app FastAPI, CORS y endpoint /api/health
│   │   ├── config.py         # lectura de .env con pydantic-settings
│   │   └── api/              # paquete de rutas
│   ├── tests/                # tests de pytest
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/client.ts     # cliente HTTP único (llama a /api/health)
│   │   ├── App.tsx
│   │   └── index.css
│   ├── package.json
│   └── Dockerfile
├── ml/                       # datos, notebooks, código y tests de ML
├── models/                   # modelo final
├── docs/                     # aprendizajes del proyecto
├── docker-compose.yml
├── pyproject.toml
├── uv.lock
├── .env.example              # plantilla de variables del Contrato F
└── README.md
```

Un único `pyproject.toml` cubre backend y ML; el frontend tiene su propio `package.json` dentro de `frontend/`.

## Requisitos previos

- Python 3.12 o superior (el proyecto fija `>=3.12` en `pyproject.toml`).
- `uv` para instalar y ejecutar el entorno Python.
- Node.js 22.13.0 y npm (versiones usadas en `.github/workflows/ci.yml` y `frontend/Dockerfile`).
- Docker con Docker Compose, solo si se quiere arrancar con contenedores.
- Ollama, cuando se trabaje con el LLM local: según `.specify/2_plan.md` se ejecuta fuera de Docker y el backend se conecta a través de `OLLAMA_BASE_URL`.

## Variables de entorno

La plantilla `.env.example` recoge las variables del Contrato F (`.specify/1_spec.md` §1.4) y los ajustes de la Inbox. Para configurar el proyecto:

```bash
cp .env.example .env
```

Después rellena en `.env` solo los valores que necesites. `.env` está excluido de Git por `.gitignore` y no debe subirse al repositorio. `LLM_API_KEY` es un secreto: nunca se pone en el código ni en la documentación.

- El backend lee `.env` desde el directorio de trabajo actual mediante pydantic-settings (`backend/app/config.py`): base de datos, LLM/clasificadores y ajustes iniciales de la Inbox (`DEFAULT_CLASSIFIER`, `DEFAULT_FALLBACK_TO_TFIDF`).
- Docker Compose lee `CORS_ORIGINS` y `OLLAMA_BASE_URL` desde el entorno o desde el `.env` de la raíz; si no están definidos, aplica los valores alternativos indicados en `docker-compose.yml`.
- Compose fija internamente `VITE_API_PROXY_TARGET=http://backend:8000` para que el proxy de Vite llegue al backend dentro de la red de Docker. En local, sin Docker, `frontend/vite.config.ts` usa `http://127.0.0.1:8000` por defecto.

Los valores de ejemplo de cada variable están en `.env.example`.

## Arranque en local

### Backend

Desde la raíz del repositorio:

```bash
uv sync
uv run uvicorn backend.app.main:app --reload
```

La API queda en `http://localhost:8000`. Para ejecutar sus tests:

```bash
uv run pytest backend/tests
```

Endpoints de Inbox: `GET /api/tickets?status=waiting|triaged`, `POST /api/tickets`, `PATCH /api/tickets/{id}` y `GET/PUT /api/settings`. Si la base de datos está vacía, el arranque carga 40 tickets de demostración desde `ml/data/demo/inbox_demo.csv`.

En Render (plan gratuito) el archivo SQLite no persiste entre reinicios: se recargan los 40 tickets de demo y se pierden los enviados durante una prueba; los ajustes de Inbox vuelven a los valores por defecto.

### Frontend

En otra terminal, desde la raíz del repositorio:

```bash
cd frontend
npm ci
npm run dev
```

Abre `http://localhost:5173`. El servidor de Vite redirige las peticiones `/api` al backend en `http://127.0.0.1:8000`, así que el backend debe estar arrancado para ver `API: ok`.

Otros comandos disponibles en `frontend/package.json`: `npm run lint`, `npm run format`, `npm run build` y `npm run preview`.

## Arranque con Docker Compose

Desde la raíz del repositorio:

```bash
docker compose up --build
```

La primera vez construye las dos imágenes; en arranques posteriores también funciona `docker compose up`. Los contenedores exponen el backend en `http://localhost:8000` y el frontend en `http://localhost:5173`. El healthcheck del backend consulta `http://127.0.0.1:8000/api/health`, y el frontend espera a que esté sano antes de arrancar.

Ollama no forma parte de Compose: se ejecuta fuera y se conecta mediante `OLLAMA_BASE_URL`.

## Detener los servicios

Con `docker compose up` en primer plano, `Ctrl+C` detiene los contenedores. Para bajarlos desde otra terminal, en la raíz del repositorio:

```bash
docker compose down
```

## Puertos

| Servicio | Puerto | Origen |
|---|---|---|
| Backend (FastAPI / Uvicorn) | 8000 | `backend/Dockerfile`, `docker-compose.yml` y arranque local |
| Frontend (Vite) | 5173 | `docker-compose.yml` y servidor de desarrollo de Vite |
| Ollama (externo, cuando se use) | 11434 | Valor por defecto de `OLLAMA_BASE_URL` en `docker-compose.yml` |

## Comprobar que funciona

- API: `GET http://localhost:8000/api/health` devuelve `{"status": "ok"}` (`backend/app/main.py`).
- Frontend: al abrir `http://localhost:5173` se muestra el estado de la API; con el backend encendido debe aparecer `API: ok` (`frontend/src/api/client.ts`).
- Tests del backend: `uv run pytest backend/tests` desde la raíz.
- Con Docker Compose, `docker compose up` muestra el healthcheck del backend en verde y el frontend queda disponible en el puerto 5173.
