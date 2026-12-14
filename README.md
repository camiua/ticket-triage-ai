# TriageAI

[![CI](https://github.com/camiua/ticket-triage-ai/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/camiua/ticket-triage-ai/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?style=flat-square&logo=scikitlearn&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-LLM-F55036?style=flat-square)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)

Asistente de triaje de tickets de soporte basado en IA. Clasifica cada ticket en el momento en que llega (producto, severidad, urgencia y frustración del cliente) y lo sitúa en una cola priorizada, de modo que el agente solo tiene que confirmar o corregir la propuesta.

Proyecto final del bootcamp de Inteligencia Artificial de Factoría F5, desarrollado a partir de un reto propuesto por Syntax.

**Demo:** https://triageai-web.onrender.com/

La demo está desplegada en el plan gratuito de Render: tras un periodo sin uso, el backend puede tardar alrededor de un minuto en responder.

<!-- Capturas: añadir las imágenes en docs/images/ y quitar este comentario.
![Inbox con la cola de tickets y un ticket abierto](docs/images/inbox.png)
-->

## El problema

Syntax presta servicios de soporte sobre sistemas SAP a otras empresas. Antes de atender cada ticket, alguien debe leerlo, identificar el producto afectado y valorar su gravedad y su urgencia. Este primer paso, el triaje, consume tiempo y depende del criterio de cada persona, por lo que dos agentes pueden valorar el mismo ticket de forma distinta.

## Qué hace

Para cada ticket, TriageAI propone cuatro campos:

| Campo | Qué mide | Valores |
|---|---|---|
| Producto | De qué producto CxLink habla | Archive, Data Lakes, Documents, Backup, ILM |
| Severidad | Cómo de grave es el problema | low, medium, high |
| Urgencia | Para cuándo lo necesita el cliente | low, medium, high |
| Frustración | Cómo de molesto está el cliente | low, medium, high |

La prioridad se calcula como el valor más alto entre severidad y urgencia, y el producto determina el equipo de destino. Ningún ticket se enruta de forma automática: un agente revisa siempre la propuesta, tal como trabaja Syntax, ya que ningún modelo acierta en todos los casos.

```mermaid
flowchart LR
    A["Llega un ticket"] --> B["El modelo propone<br/>los cuatro campos"]
    B --> C["Prioridad y equipo"]
    C --> D["Cola del Inbox"]
    D --> E{"El agente revisa"}
    E -- "Confirma" --> F["Se enruta"]
    E -- "Corrige" --> G["Se enruta con la corrección"]
```

La aplicación tiene cuatro pantallas:

- Inbox: la cola de tickets, ordenada por prioridad y, dentro de cada prioridad, por el que más lleva esperando. Los que pasan de 30 minutos se marcan en naranja. El agente abre un ticket, revisa la sugerencia y la confirma con Enter o la corrige con E. Con J y K se mueve por la cola.
- Model quality: cómo elegimos el modelo y cómo de bien acierta. Tiene la comparativa de calidad frente a velocidad, el resultado del test final y la matriz de confusión de cada campo.
- My activity: el resumen del día del agente, incluido cuántas veces mantuvo la sugerencia del modelo en cada campo.
- Settings: pensada para el responsable del equipo. Permite cambiar el modelo activo y activar un respaldo para cuando el modelo elegido no responda.

<!-- Capturas: añadir las imágenes en docs/images/ y quitar este comentario.
| Model quality | My activity | Settings |
|---|---|---|
| ![Model quality](docs/images/model-quality.png) | ![My activity](docs/images/my-activity.png) | ![Settings](docs/images/settings.png) |
-->

## Cómo elegimos el modelo

El proyecto no utiliza tickets reales. Redactamos a mano 50 tickets de ejemplo, en inglés y en español, y generamos 400 variaciones con un LLM. Este conjunto se dividió en un 80 % para entrenamiento y un 20 % para validación. Además, escribimos 40 tickets adicionales que se reservaron hasta el final como conjunto de test, para obtener una medición imparcial.

Comparamos cinco enfoques, desde modelos clásicos hasta un LLM en la nube, mediante F1 macro: una métrica de 0 a 1 en la que todas las clases pesan lo mismo, aunque tengan pocos ejemplos.

| Enfoque | F1 medio en validación | Segundos por ticket |
|---|---:|---:|
| Groq, gpt-oss-20b (LLM en la nube) | 0,61 | 4,2 |
| Qwen 2.5 3B (LLM local con Ollama) | 0,56 | 24,0 |
| Llama 3.2 3B (LLM local con Ollama) | 0,51 | 23,9 |
| Embeddings + regresión logística | 0,46 | 0,034 |
| TF-IDF + regresión logística | 0,33 | 0,0002 |
| Modelo de referencia | 0,24 | - |

Elegimos Groq por ser el enfoque con mejor resultado y el LLM más rápido. Evaluado una única vez sobre el conjunto de test, obtuvo un F1 medio de 0,75, por encima del objetivo de 0,70 (producto 0,84, severidad 0,73, urgencia 0,77 y frustración 0,64).

Limitaciones conocidas:

- La frustración es el campo más difícil de predecir, ya que depende del tono y es más subjetiva.
- Debido a la división de los datos, el conjunto de validación no contiene tickets con urgencia media. El conjunto de test sí los incluye, por lo que el resultado de 0,75 no se ve afectado.
- Groq procesa los tickets en una API externa. Para entornos en los que los datos no pueden salir de la empresa, Qwen puede ejecutarse en servidores propios, con algo menos de precisión y mayor latencia. En la demo online aparece como no disponible porque requiere Ollama.

El detalle de todos los experimentos está documentado en [`ml/experiments.md`](ml/experiments.md).

## Arquitectura

```mermaid
flowchart LR
    UI["Frontend<br/>React + TypeScript"] -- "JSON" --> API["Backend<br/>FastAPI"]
    API --> DB[("SQLite")]
    API --> G["Groq<br/>(en la nube)"]
    API --> Q["Qwen con Ollama<br/>(en local)"]
    API --> T["TF-IDF<br/>(también respaldo)"]
```

- Frontend: React 19, TypeScript y Vite. Los gráficos de Model quality están hechos con Nivo. Tests con Vitest y Testing Library.
- Backend: Python 3.12, FastAPI, Pydantic y SQLAlchemy con SQLite. Tests con pytest.
- Modelos: scikit-learn y sentence-transformers para los enfoques clásicos, la API de Groq y Ollama para los LLM.
- Herramientas: uv, Docker Compose, GitHub Actions, pre-commit con gitleaks y Ruff, ESLint y Prettier.
- Despliegue: Render.

Rutas principales de la API:

| Ruta | Para qué |
|---|---|
| `GET /api/tickets?status=waiting` | La cola (o `triaged` para los ya revisados) |
| `POST /api/tickets` | Crear un ticket, que se clasifica al guardarse |
| `PATCH /api/tickets/{id}` | Guardar la decisión del agente |
| `POST /api/tickets/classify` | Clasificar un texto sin guardarlo |
| `GET /api/metrics` | Los datos de Model quality |
| `GET` y `PUT /api/settings` | Ver y cambiar el modelo activo |
| `GET /api/health` | Comprobar que la API responde |

El contrato completo está en [`.specify/1_spec.md`](.specify/1_spec.md).

## Instalación y uso en local

Requisitos: Python 3.12, [uv](https://docs.astral.sh/uv/), Node.js 22 y npm. Ollama solo es necesario para usar Qwen.

```bash
cp .env.example .env
```

En `.env` se indica la clave de Groq en `LLM_API_KEY`. Para usar Qwen, se añade `OLLAMA_ENABLED=true` con Ollama en ejecución y el modelo `qwen2.5:3b` descargado. El archivo `.env` está excluido del repositorio.

Backend, desde la raíz del repositorio:

```bash
uv sync
uv run uvicorn backend.app.main:app --reload
```

Frontend, en otra terminal:

```bash
cd frontend
npm ci
npm run dev
```

La aplicación queda disponible en http://localhost:5173. Si la base de datos está vacía, se cargan automáticamente 40 tickets de demostración.

También es posible levantar todo el entorno con `docker compose up --build`.

Tests:

```bash
uv run pytest backend
uv run pytest ml
cd frontend && npm test
```

## Metodología

Seguimos un enfoque *spec-driven*: antes de programar definimos la especificación, el plan y las tareas en [`.specify/`](.specify/), donde cada decisión relevante queda registrada junto con su motivo. El trabajo se organizó con una rama y una issue por tarea, y cada cambio se integró en `develop` mediante una pull request. El CI ejecuta los tests y los linters en cada PR, y gitleaks impide subir credenciales por error.

El desarrollo avanzó por niveles (base, ampliación y avanzado). Tras el ensayo del 10 de diciembre replanteamos la interfaz: sustituimos el formulario inicial por una cola de tickets, más cercana al trabajo real de un equipo de soporte.

Los aprendizajes del proyecto están recogidos en [`docs/learnings.md`](docs/learnings.md).

## Próximos pasos

- Detección de tickets similares o duplicados.
- Indicador de confianza para señalar los casos dudosos.
- Propuesta de una primera respuesta al cliente.
- Autenticación para varios agentes y una base de datos persistente (PostgreSQL).
- Reentrenamiento del modelo a partir de las correcciones de los agentes.

## Equipo

- Camila Uceda ([@camiua](https://github.com/camiua))
- Naimireth Castrillo ([@naimireth](https://github.com/naimireth))

Todos los tickets del proyecto son sintéticos y no contienen datos de clientes reales.
