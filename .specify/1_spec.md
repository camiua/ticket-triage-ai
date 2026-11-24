# 1. Spec — TriageAI

> *Cada ticket, al equipo correcto desde el primer momento.*

Fuente de verdad del diseño. Si algo de aquí cambia, se actualiza este archivo antes de tocar código. El progreso vive en GitHub Issues y en el tablero, no aquí.

> **Estado:** v1.7 · aprobada con pendientes (23/11/2026). Las decisiones pendientes (§1.9) se completan sin cambiar lo ya aprobado.

---

## 1.1 Objetivo

**Syntax** es una empresa de servicios IT que implanta, gestiona y da soporte a sistemas empresariales (sobre todo SAP) para otras empresas. Cuando un cliente escribe a soporte, alguien tiene que leer el mensaje, entender de qué trata, decidir su urgencia y enviarlo al equipo correcto. Este primer paso se llama **triaje**. **TriageAI** es una prueba de concepto que automatiza el triaje: recibe el texto de un ticket (asunto y descripción) y propone su **categoría**, su **prioridad** y el **equipo** al que debe derivarse.

**Restricción principal:** coste cero. Todo es gratuito, como pide el briefing. Los portátiles del equipo no tienen GPU dedicada (12 GB de RAM, gráfica integrada).

**Alcance comprometido:** los tres niveles del briefing completos (Base, Ampliación y Avanzado), con Docker y despliegue público.

**Código congelado:** miércoles 9/12/2026. **Entrega y presentación de ensayo ante Factoría F5:** jueves 10/12/2026 por la mañana (presencial). **Presentación final:** martes 15/12/2026 (presencial). Del 10 al 15/12 no se modifica el código: solo la presentación, el vídeo de la demo y el ensayo.

**Ámbito:**

| Aspecto | Valor |
|---|---|
| País | España |
| Idioma de los tickets | Español (inglés: pendiente, P-5) |
| Usuarios | Agentes de soporte de Syntax |
| Datos | Tickets **sintéticos**: no se usan tickets reales (briefing) |
| Equipo | 2 personas |
| Disponibilidad | 3 h/día por persona, de lunes a viernes, del 24/11 al 9/12: 11–12 días laborables (~66–72 h en total; el 8/12 es festivo nacional). Fines de semana: también se trabaja; horas por confirmar (P-8) |

---

## 1.2 Alcance por niveles

| Nivel | Qué añade | Gate | Tag | Milestone |
|---|---|---|---|---|
| 🟢 **1 · Base** | Dataset de tickets etiquetado con categoría y prioridad · modelo que predice categoría y prioridad · métricas (accuracy y F1) · interfaz mínima para escribir un ticket y ver la predicción | Desde el frontend se escribe un ticket y la API devuelve categoría y prioridad · métricas registradas sobre el test manual · primera versión desplegada | `v1-base` | Se fija en `3_tasks.md` |
| 🟡 **2 · Ampliación** | Enrutado automático al equipo · detección de duplicados e incidencias ya conocidas · panel con la calidad del modelo por categoría | La API devuelve el equipo y los tickets similares · el panel muestra precision, recall y F1 por categoría | `v2-ampliacion` | Se fija en `3_tasks.md` |
| 🟠 **3 · Avanzado** | Respuesta sugerida con un LLM · cuadro de mando con estadísticas (volumen por categoría, prioridad y equipo) · indicador de confianza que deriva a revisión humana los casos dudosos | La API devuelve un borrador de respuesta y la confianza · los casos por debajo del umbral se marcan "revisión humana" · el cuadro de mando muestra las estadísticas | `v3-avanzado` | Se fija en `3_tasks.md` |

---

## 1.3 Decisiones de arquitectura

| # | Decisión | Motivo |
|---|---|---|
| D-1 | Backend con **FastAPI** y frontend con **React** | Separa el modelo de la interfaz, como en una aplicación real; aporta más valor al portfolio de desarrolladora; el equipo ya tiene experiencia con React |
| D-2 | Frontend con **React + TypeScript + Vite** | Es el stack que el equipo ya conoce; TypeScript evita errores al conectar con la API |
| D-3 | Entorno y dependencias de Python con **`uv`** | Rápido; `uv.lock` garantiza las mismas versiones en los dos portátiles, clave para que el modelo dé el mismo resultado |
| D-4 | **Docker** desde la fase de arranque | El proyecto arranca igual en cualquier ordenador con un solo comando |
| D-5 | **Despliegue público** de la aplicación | Permite enseñar la demo con una URL en la exposición y en el portfolio |
| D-6 | **Datos sintéticos**: tickets semilla escritos a mano y ampliados con un LLM | El briefing indica que no se usan tickets reales; protege la privacidad de los clientes |
| D-7 | **Conjunto de test escrito a mano**, sin pasar por el LLM, y nunca usado para entrenar | Los tickets generados por un LLM son demasiado "limpios"; medir sobre ellos daría métricas infladas y poco creíbles |
| D-8 | Clasificación con **scikit-learn**; se comparan al menos dos modelos y se elige por F1 macro en validación | Sugerido en el briefing; ligero, rápido y explicable; funciona sin GPU |
| D-9 | Duplicados con **embeddings** (`sentence-transformers`) y similitud coseno | Sugerido en el briefing; compara tickets por significado, no solo por palabras |
| D-10 | La confianza es la **probabilidad del modelo** para la categoría predicha; por debajo de un umbral, el ticket va a revisión humana | Reutiliza el modelo existente sin añadir complejidad; el umbral se ajusta con datos (Contrato D) |
| D-11 | El LLM **redacta** y el clasificador **decide**: el LLM nunca clasifica | El clasificador es rápido, medible con métricas y siempre devuelve una categoría válida |
| D-12 | El proveedor del LLM se elige por configuración (`.env`), sin cambiar código | Permite usar Ollama en local y una API gratuita en la versión desplegada (ver P-1) |
| D-13 | Persistencia con **SQLAlchemy** y **SQLite**, en local y en la versión desplegada; se elige con `DATABASE_URL`. Al arrancar, si la base de datos está vacía, se carga el dataset de ejemplo | Con el tiempo disponible (R-5), una sola base de datos ahorra configuración y pruebas dobles; la demo funciona igual porque el cuadro de mando nunca sale vacío; SQLAlchemy permite pasar a PostgreSQL cambiando `DATABASE_URL` (E-1). *Cambiada el 23/11: antes SQLite + Supabase* |
| D-14 | Las consultas de estadísticas se escriben en **SQL**, siempre **con parámetros**; el resto del acceso a datos, con SQLAlchemy | Practicar SQL donde más aporta; evitar la inyección SQL; no escribir a mano lo que la herramienta ya hace bien |

---

## 1.4 Contratos

### Contrato A — Datos: dataset de tickets

Formato: CSV, codificación UTF-8, un ticket por fila.

| Campo | Tipo | Obligatorio | Valores / regla |
|---|---|---|---|
| `id` | texto | Sí | Único. Ej.: `TCK-0001` |
| `subject` | texto | Sí | 5–120 caracteres |
| `description` | texto | Sí | 10–2000 caracteres |
| `category` | texto | Sí | Uno de la lista de categorías (P-4) |
| `priority` | texto | Sí | Uno de la lista de prioridades (P-4) |
| `team` | texto | Sí | Uno de la lista de equipos (P-4) |
| `source` | texto | Sí | `seed` (escrito a mano) · `generated` (LLM) · `manual_test` (test escrito a mano) |
| `split` | texto | Sí | `train` · `validation` · `test` |

**Reglas:**
- Todos los tickets con `source = manual_test` tienen `split = test`, y el test solo contiene tickets `manual_test`.
- El test **nunca** se usa para entrenar ni para elegir modelo.
- La división train/validation usa una semilla fija y está estratificada por categoría.
- Sin datos personales reales (nombres, correos, empresas reales de clientes).

**Propuesta provisional de categorías, prioridades y equipos** (del briefing; se valida con Syntax, P-4):

| Categoría | Equipo provisional |
|---|---|
| Incidencia técnica | Soporte técnico |
| Acceso | Cuentas y accesos |
| Facturación | Facturación |
| Consulta de uso | Atención al cliente |

Prioridades provisionales: `baja` · `media` · `alta` · `crítica`.

### Contrato C — API

Base: `/api`. Formato: JSON.

| Método y ruta | Nivel | Entrada | Salida |
|---|---|---|---|
| `GET /api/health` | 🟢 | — | `{ "status": "ok" }` |
| `POST /api/tickets/classify` | 🟢 🟡 🟠 | `{ "subject": str, "description": str }` | `{ "category": str, "priority": str, "team": str, "confidence": float, "needs_review": bool }` |
| `POST /api/tickets/similar` | 🟡 | `{ "subject": str, "description": str, "top_k": int = 3 }` | `{ "results": [ { "id": str, "subject": str, "similarity": float } ] }` |
| `GET /api/metrics` | 🟡 | — | Métricas por categoría: `precision`, `recall`, `f1`, `support` |
| `POST /api/tickets/suggest-reply` | 🟠 | `{ "subject": str, "description": str, "category": str, "priority": str }` | `{ "reply": str }` |
| `GET /api/stats` | 🟠 | — | Volumen por categoría, prioridad y equipo |

*En el nivel 1, `team`, `confidence` y `needs_review` pueden devolverse vacíos o con valor por defecto; se completan en los niveles 2 y 3.*

**Errores:**

| Código | Cuándo | Mensaje |
|---|---|---|
| 422 | Faltan campos o no cumplen las longitudes del Contrato A | `"El ticket no es válido: <campo>"` |
| 503 | El LLM no está disponible o tarda más del tiempo máximo | `"El servicio de respuestas no está disponible. Inténtalo de nuevo."` |
| 500 | Error interno no controlado | `"Error interno del servidor."` |

### Contrato D — Reglas de negocio

| Regla | Definición | Valor |
|---|---|---|
| Enrutado | Tabla `categoría → equipo` (Contrato A) | P-4 |
| Revisión humana | `needs_review = true` si `confidence < CONFIDENCE_THRESHOLD` | Se ajusta con el conjunto de validación |
| Duplicado | Un ticket es "similar" si `similarity ≥ SIMILARITY_THRESHOLD` | Se ajusta con un pequeño conjunto de pares etiquetados |
| Respuesta sugerida | Siempre en español, tono profesional, sin inventar datos (plazos, nombres, soluciones) que no estén en el ticket | Se comprueba con el banco de pruebas (§1.5) |

### Contrato F — Configuración (`.env`)

| Variable | Ejemplo | Nivel |
|---|---|---|
| `LLM_PROVIDER` | `ollama` | 🟠 |
| `LLM_MODEL` | `llama3.2:3b` | 🟠 |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | 🟠 |
| `LLM_API_KEY` | *(vacío; solo si se usa una API, P-1)* | 🟠 |
| `LLM_TIMEOUT_SECONDS` | `30` | 🟠 |
| `CONFIDENCE_THRESHOLD` | `0.6` | 🟠 |
| `SIMILARITY_THRESHOLD` | `0.8` | 🟡 |
| `CORS_ORIGINS` | `http://localhost:5173` | 🟢 |
| `DATABASE_URL` | `sqlite:///./data/triageai.db` | 🟢 |

*Los valores de ejemplo son orientativos; los umbrales definitivos se fijan con datos.*

### Contrato G — Archivos, datos y seguridad

- Los secretos solo van en `.env`, que nunca se sube. `.env.example` lleva las variables con valores vacíos.
- Las consultas SQL escritas a mano usan siempre parámetros, nunca valores insertados en el texto (D-14).
- El archivo de la base de datos SQLite local no se sube al repositorio.
- No se usan datos reales de clientes ni de Syntax.
- Los modelos entrenados y los archivos pesados no se suben al repositorio sin decidirlo antes en el plan.

---

## 1.5 Evaluación

| Qué se evalúa | Cómo | Objetivo orientativo |
|---|---|---|
| Clasificación de categoría | F1 macro y matriz de confusión sobre el **test manual** | Se fija al medir el primer modelo, antes del gate del nivel 1. Debe superar claramente al **modelo de referencia** |
| Clasificación de prioridad | F1 macro y matriz de confusión sobre el **test manual** | Se fija al medir el primer modelo, antes del gate del nivel 1. Debe superar claramente al **modelo de referencia** |
| Comparación de modelos | Al menos 2 modelos, con F1 macro en validación, registrados en una tabla de experimentos | Elegir el mejor con motivo |
| Duplicados | Precisión sobre un conjunto pequeño de pares etiquetados a mano | Se fija tras la primera medición |
| Indicador de confianza | % de errores que quedan marcados como "revisión humana" | Se fija tras la primera medición |
| Respuesta sugerida | Banco de pruebas fijo (mismos tickets y mismo prompt), revisado con un checklist: idioma, tono, no inventa datos, relación con el ticket | Se fija tras la primera medición |
| Velocidad del LLM | Segundos por respuesta en los portátiles del equipo y en la versión desplegada | Medir antes de decidir P-1 |

**Modelo de referencia:** un modelo que siempre predice la clase más frecuente. Sirve para comprobar que el clasificador aprende algo de verdad. Los objetivos no se inventan: se fijan con la primera medición y se anotan aquí con su fecha.

---

## 1.6 Cobertura del briefing

| Requisito o criterio | Dónde se cumple |
|---|---|
| Crear y etiquetar el conjunto de tickets (categoría y prioridad) | Nivel 1 · D-6 · Contrato A |
| No usar tickets reales; ampliar con un LLM gratuito | D-6 · Contrato G |
| Entrenar un modelo que prediga categoría y prioridad | Nivel 1 · D-8 |
| Medir la calidad con métricas claras (aciertos y F1) | Nivel 1 · D-7 · §1.5 |
| Interfaz mínima para escribir un ticket y ver la predicción | Nivel 1 · D-1 · D-2 · Contrato C |
| Enrutar automáticamente al equipo adecuado | Nivel 2 · Contrato C · Contrato D |
| Detectar duplicados o incidencias ya conocidas | Nivel 2 · D-9 · Contrato C |
| Panel con la calidad del modelo por categoría | Nivel 2 · `GET /api/metrics` |
| Sugerir una primera respuesta | Nivel 3 · D-11 · D-12 · Contrato C |
| Cuadro de mando con estadísticas | Nivel 3 · `GET /api/stats` · D-13 · D-14 |
| Indicador de confianza que derive a revisión humana | Nivel 3 · D-10 · Contrato D |
| Todo gratuito y ejecutable en local | Restricción principal · D-3 · D-4 · P-1 |
| Rúbrica de evaluación | No existe rúbrica de evaluación; la cobertura se basa en los requisitos del briefing (P-7) |

---

## 1.7 Fuera de alcance

| Qué | Motivo |
|---|---|
| Uso de tickets reales | El briefing lo descarta; privacidad de los clientes |
| Integración con el sistema de tickets real de Syntax | Es una prueba de concepto; no hay acceso a sus sistemas |
| Entrenar o ajustar (fine-tuning) un LLM propio | Sin GPU y fuera de las 4 semanas |
| Envío automático de respuestas al cliente | La respuesta es un borrador que revisa una persona |
| Gestión de usuarios y autenticación | No lo pide el briefing |

**Extras:**

| # | Extra | Motivo |
|---|---|---|
| E-1 | PostgreSQL en Supabase para la versión desplegada | Los datos sobrevivirían a reinicios y despliegues; PostgreSQL aporta valor al portfolio. Solo si sobra tiempo: basta con cambiar `DATABASE_URL` |

Las ideas nuevas se registran como `E-n` y su issue con la etiqueta `extras`.

---

## 1.8 Riesgos

| # | Riesgo | Impacto | Mitigación |
|---|---|---|---|
| R-1 | El LLM local es demasiado lento en portátiles sin GPU | Medio | Medir antes de decidir; modelo pequeño; API gratuita como alternativa (P-1); el LLM solo se usa en el nivel 3 |
| R-2 | La aplicación no cabe en la memoria de un plan gratuito de despliegue | Medio | Desplegar una versión mínima al cerrar el nivel 1, no al final; modelos ligeros |
| R-3 | El LLM local no se puede desplegar gratis | Medio | Proveedor configurable (D-12); API gratuita en la versión desplegada si Syntax lo permite |
| R-4 | Los datos sintéticos son demasiado limpios y las métricas salen infladas | Alto | Test escrito a mano (D-7); generar tickets con faltas, mensajes cortos y temas mezclados |
| R-5 | Tiempo muy ajustado: ~66–72 h para tres niveles, React, Docker y despliegue, con el código congelado el 9/12 y la presentación preparada en paralelo | Muy alto | Contrato de API primero para trabajar en paralelo; nivel 1 cerrado el 2/12; horas de fin de semana (P-8); presentación construida de forma progresiva en cada gate; plan de recorte (pulido primero, nunca funcionalidades) |
| R-6 | Las categorías provisionales no coinciden con las de Syntax | Medio | Validarlas el 25/11 antes de generar el dataset |
| R-7 | Con 12 GB de RAM, Docker, Ollama, backend, frontend y navegador a la vez van justos | Medio | Ollama fuera de Docker; cerrar lo que no se use; modelo pequeño |
| R-8 | Las ramas protegidas no están disponibles en un repositorio privado con cuenta gratuita (confirmado el 24/11) | Bajo | Regla del equipo (`2_plan.md` §2.7): nada entra en `main` ni en `develop` sin PR revisado por la otra persona y con el CI en verde |
| R-9 | En la versión desplegada, la base de datos SQLite se vacía al reiniciar o redesplegar el servidor | Bajo | Al arrancar se carga el dataset de ejemplo (D-13); los tickets clasificados durante la demo sí aparecen en el cuadro de mando |
| R-10 | El servidor gratuito se "duerme" sin uso y tarda en responder la primera vez | Medio | Abrir la demo unos minutos antes de cada presentación; demo en local con Docker como plan B; vídeo de la demo (T-4.5) |

---

## 1.9 Decisiones pendientes

| # | Decisión | Cuándo se decide |
|---|---|---|
| P-1 | LLM local (Ollama) o API gratuita en la nube | Tras medir la velocidad y confirmar con Syntax (25/11) |
| P-3 | Permiso de Syntax para publicar la demo y el repositorio | Reunión del 25/11 |
| P-4 | Categorías, prioridades y equipos definitivos | Reunión del 25/11 |
| P-5 | ¿Tickets también en inglés? | Reunión del 25/11 |
| P-8 | Horas disponibles en los fines de semana (28–29/11 y 5–6/12) y en el festivo del 8/12 | Equipo, viernes 27/11 |
| P-11 | Confirmar que todos los portátiles del equipo tienen la misma configuración | Equipo |

### Decisiones resueltas

| # | Decisión | Resolución | Fecha |
|---|---|---|---|
| P-2 | Plataforma de despliegue | Render (backend) y Vercel (frontend), ver `2_plan.md` §2.6. Render se confirma en el primer despliegue (T-1.13) | 23/11 |
| P-6 | Fechas y formato de las presentaciones | 10/12 por la mañana: entrega y presentación de ensayo ante Factoría F5. 15/12: presentación final. Ambas presenciales | 23/11 |
| P-7 | Rúbrica de evaluación | No existe rúbrica de evaluación. La cobertura (§1.6) se basa en los requisitos del briefing | 23/11 |
| P-9 | Protección de ramas | Regla del equipo (`2_plan.md` §2.7): GitHub no aplica reglas de protección en repositorios privados con cuenta gratuita | 24/11 |
| P-10 | Persistencia de los tickets clasificados | SQLite con SQLAlchemy (D-13) y estadísticas en SQL (D-14) | 23/11 |
