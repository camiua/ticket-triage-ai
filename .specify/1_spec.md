# 1. Spec — TriageAI

> *Cada ticket, al equipo correcto desde el primer momento.*

Fuente de verdad del diseño. Si algo de aquí cambia, se actualiza este archivo antes de tocar código. El progreso vive en GitHub Issues y en el tablero, no aquí.

> **Estado:** v2.3 · aprobada con pendientes (13/12/2026). Incorpora lo acordado en la reunión con Syntax del 25/11, la decisión sobre los idiomas (D-18, D-19), la elección del enfoque por defecto (D-20) y el reajuste tras el ensayo del 10/12: Inbox como flujo principal, selector de modelo y nuevo alcance de los niveles 2 y 3 (D-21 a D-23). Las decisiones pendientes (§1.9) se completan sin cambiar lo ya aprobado.

---

## 1.1 Objetivo

**Syntax** es una empresa de servicios IT que implanta, gestiona y da soporte a sistemas empresariales (sobre todo SAP) para otras empresas. Cuando un cliente escribe a soporte, alguien tiene que leer el mensaje, entender de qué trata y valorar su gravedad antes de atenderlo. Este primer paso se llama **triaje**. **TriageAI** es una prueba de concepto que automatiza el triaje: recibe el texto de un ticket (asunto y descripción) y propone su **producto**, su **severidad**, su **urgencia** y la **frustración** del cliente. Una persona revisa siempre la propuesta: ningún ticket se cierra de forma automática.

Por indicación de Syntax (reunión del 25/11), el proyecto **compara varios modelos**, locales y en la nube, sobre el mismo conjunto de test, y elige el que mejor resultado ofrece.

**Restricción principal:** coste cero. Todo es gratuito, como pide el briefing. Los portátiles del equipo no tienen GPU dedicada (12 GB de RAM, gráfica integrada). Syntax permite usar APIs gratuitas en la nube (25/11).

**Alcance comprometido:** los tres niveles del briefing completos (Base, Ampliación y Avanzado), con Docker y despliegue público.

**Código congelado:** lunes 14/12/2026 (antes 9/12; se amplía tras el ensayo del 10/12). **Entrega y presentación de ensayo ante Factoría F5:** jueves 10/12/2026 por la mañana (presencial). **Presentación final:** martes 15/12/2026 (presencial). Del 14 al 15/12 no se modifica el código: solo la presentación, el vídeo de la demo y el ensayo.

**Ámbito:**

| Aspecto | Valor |
|---|---|
| País | España |
| Idioma de los tickets | Inglés (idioma de los tickets de Syntax) y español (D-18) |
| Idioma de la interfaz | Inglés (D-19) |
| Usuarios | Agentes de soporte de Syntax |
| Entrada | Una persona escribe el ticket en un formulario (asunto y descripción), como en el sistema actual de Syntax |
| Datos | Tickets **sintéticos**: no se usan tickets reales (briefing) |
| Equipo | 2 personas |
| Disponibilidad | 3 h/día por persona, de lunes a viernes, del 24/11 al 9/12: 11–12 días laborables (~66–72 h en total; el 8/12 es festivo nacional). Fines de semana: también se trabaja; horas por confirmar (P-8) |

---

## 1.2 Alcance por niveles

| Nivel | Qué añade | Gate | Tag | Milestone |
|---|---|---|---|---|
| 🟢 **1 · Base** | Dataset de tickets etiquetado con producto, severidad, urgencia y frustración · **comparativa de cuatro enfoques** (dos modelos de ML entrenados, un LLM local y un LLM en la nube) sobre validation · elección del mejor enfoque y su medición en el test manual · interfaz mínima para escribir un ticket y ver la predicción | Desde el frontend se escribe un ticket y la API devuelve los cuatro campos con el enfoque elegido · tabla comparativa registrada · primera versión desplegada | `v1-base` | Se fija en `3_tasks.md` |
| 🟡 **2 · Ampliación** | Enrutado al equipo mediante una tabla configurable · **Inbox**: cola de tickets clasificados al llegar, que el agente confirma o corrige (D-21) · panel con la calidad del modelo por campo y por valor | La cola muestra los tickets con su equipo y la decisión del agente se guarda · el panel muestra precision, recall y F1 de cada campo | `v2-ampliacion` | Se fija en `3_tasks.md` |
| 🟠 **3 · Avanzado** | **Selector de modelo** con respaldo TF-IDF (D-23) · cuadro de mando del agente, **My activity** (D-22) · respuesta sugerida con un LLM, si hay tiempo | El responsable elige el modelo y, si falla, se clasifica con TF-IDF · My activity muestra el volumen por producto y prioridad | `v3-avanzado` | Se fija en `3_tasks.md` |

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
| D-7 | **Conjunto de test escrito a mano**, sin pasar por el LLM, y nunca usado para entrenar ni para ajustar prompts | Los tickets generados por un LLM son demasiado "limpios"; medir sobre ellos daría métricas infladas y poco creíbles |
| D-8 | **Comparativa de cuatro enfoques** sobre el mismo conjunto de **validation**: (1) TF-IDF + Regresión Logística, (2) embeddings + Regresión Logística, (3) LLM local con Ollama y (4) LLM en la nube con API gratuita. Se elige el enfoque con mejor F1 macro medio de los cuatro campos; a igualdad, el más rápido. El **test manual** se usa una sola vez, después de elegir, para medir el elegido y la alternativa local. *Revisada el 26/11: antes, dos modelos de scikit-learn. Revisada el 08/12: la comparativa se hace en validation; elegir con el test manual lo usaría para decidir (D-7)* | Syntax pide evaluar modelos locales y en la nube y escoger uno comparando resultados (25/11); el briefing pide entrenar un modelo y medirlo con F1; (1) es el modelo de referencia, sencillo y explicable; (2) capta el significado del texto y funciona sin GPU |
| D-9 | Duplicados con **embeddings** (`sentence-transformers`) de un modelo **multilingüe** y similitud coseno | Sugerido en el briefing; compara tickets por significado, no solo por palabras; el modelo multilingüe relaciona tickets en inglés y en español (D-18) |
| D-10 | En los modelos de ML, la confianza es la **probabilidad del modelo** para el valor predicho; por debajo de un umbral, el ticket se marca para revisión prioritaria. Si el enfoque elegido es un LLM, se decide cómo medir la confianza (P-12) | Reutiliza el modelo existente sin añadir complejidad; el umbral se ajusta con datos (Contrato D) |
| D-11 | El LLM **redacta** la respuesta sugerida y **genera** variaciones de tickets; además se evalúa como **clasificador candidato** dentro de la comparativa (D-8). *Revisada el 26/11: antes, el LLM no clasificaba* | Syntax quiere comparar modelos locales y en la nube (25/11); medir los cuatro enfoques con el mismo test permite decidir con datos |
| D-12 | El proveedor del LLM se elige por configuración (`.env`), sin cambiar código | Permite usar el LLM local y el de la nube con el mismo código, en la comparativa y en el despliegue |
| D-13 | Persistencia con **SQLAlchemy** y **SQLite**, en local y en la versión desplegada; se elige con `DATABASE_URL`. Al arrancar, si la base de datos está vacía, se carga el dataset de ejemplo | Con el tiempo disponible (R-5), una sola base de datos ahorra configuración y pruebas dobles; la demo funciona igual porque el cuadro de mando nunca sale vacío; SQLAlchemy permite pasar a PostgreSQL cambiando `DATABASE_URL` (E-1). *Cambiada el 23/11: antes SQLite + Supabase* |
| D-14 | Las consultas de estadísticas se escriben en **SQL**, siempre **con parámetros**; el resto del acceso a datos, con SQLAlchemy | Practicar SQL donde más aporta; evitar la inyección SQL; no escribir a mano lo que la herramienta ya hace bien |
| D-15 | Se predicen **cuatro campos**: producto, severidad, urgencia y frustración. Severidad, urgencia y frustración usan la escala **low · medium · high** (propuesta pendiente de validar, P-4) | Son los campos del ejemplo que mostró Syntax (25/11); una sola escala simplifica el etiquetado, el entrenamiento y la presentación |
| D-16 | El enrutado usa una **tabla configurable** producto → equipo. Hoy todos los productos van al único equipo de soporte | Syntax trabaja con un solo equipo (25/11); la tabla cumple el briefing sin inventar equipos y queda preparada para cuando haya más |
| D-17 | **Revisión humana siempre**: la herramienta propone y una persona decide; ningún ticket se cierra ni se responde de forma automática | Así trabaja Syntax (25/11); evita que un error del modelo llegue al cliente |
| D-18 | TriageAI trabaja con tickets en **inglés y en español**, con más peso del inglés en el dataset (Contrato A) | Los tickets de Syntax llegan en inglés (25/11); su sistema actual también admite consultas en español, y cubrir los dos idiomas hace la herramienta más útil |
| D-19 | La **interfaz** y los **valores de las etiquetas** (`low` · `medium` · `high`) están en **inglés**. La documentación, los commits, las issues y la presentación siguen en español | Coherente con los tickets y las respuestas sugeridas, que están mayoritariamente en inglés; más cercana al trabajo diario de Syntax |
| D-20 | **Enfoque por defecto: LLM en la nube, Groq `openai/gpt-oss-20b`**. Alternativa local: `qwen2.5:3b` con Ollama. Los demás enfoques se pueden elegir en la aplicación para comparar | Mayor F1 macro medio en validation (0,61, frente a 0,56 de qwen) y el LLM más rápido (4,2 s/ticket frente a 24); en el test manual, 0,75 frente a 0,49. En la versión desplegada no hay Ollama. Qwen se mantiene para cuando los tickets no puedan salir de la empresa. Comparativa completa en `ml/experiments.md` (T-1.10) |
| D-21 | El flujo principal es un **Inbox**: los tickets se clasifican al llegar y esperan en una cola ordenada por prioridad y, entre iguales, por tiempo de espera. El agente confirma la sugerencia o la corrige. Un solo agente, sin login | Comentarios del ensayo del 10/12: la demo debía ser más realista. Así trabaja un equipo de soporte; aplica la revisión humana siempre (D-17) |
| D-22 | **My activity** sustituye al cuadro de mando con `GET /api/stats`: muestra el día del agente (tickets triados, % confirmados sin cambios, volumen por producto y por prioridad) y se calcula en el frontend a partir de `GET /api/tickets`. `GET /api/stats` y las consultas en SQL (D-14) pasan a próximos pasos | Con un solo agente y pocos tickets, una ruta de estadísticas no aporta nada para la demo; libera tiempo para el Inbox antes del código congelado. Cubre el "cuadro de mando con estadísticas (volumen por categoría, prioridad y equipo)" del briefing |
| D-23 | **Selector de modelo** en Settings: Groq, Qwen o TF-IDF, y un interruptor de respaldo. Si el modelo elegido falla y el respaldo está activo, el ticket se clasifica con TF-IDF y la barra lateral lo indica en naranja ("backup mode") | Propuesta de Sergio (Syntax) del 11/12. Completa D-12 y D-20: el cambio de modelo se hace desde la aplicación, no solo desde el `.env` |

---

## 1.4 Contratos

### Contrato A — Datos: dataset de tickets

Formato: CSV, codificación UTF-8, un ticket por fila.

| Campo | Tipo | Obligatorio | Valores / regla |
|---|---|---|---|
| `id` | texto | Sí | Único. Ej.: `TCK-0001` |
| `subject` | texto | Sí | 5–120 caracteres |
| `description` | texto | Sí | 10–2000 caracteres |
| `product` | texto | Sí | Uno de la lista de productos |
| `severity` | texto | Sí | `low` · `medium` · `high` |
| `urgency` | texto | Sí | `low` · `medium` · `high` |
| `frustration` | texto | Sí | `low` · `medium` · `high` |
| `language` | texto | Sí | `en` (inglés) · `es` (español) |
| `source` | texto | Sí | `seed` (escrito a mano) · `generated` (LLM) · `manual_test` (test escrito a mano) |
| `split` | texto | Sí | `train` · `validation` · `test` |

**Qué mide cada campo:**

| Campo | Pregunta que responde | Pistas en el texto |
|---|---|---|
| Severidad | ¿Cuánto **impacto** tiene el problema en el negocio? | "nadie puede trabajar", "todo el departamento" frente a "un usuario", "un informe" |
| Urgencia | ¿Cuánta **prisa** corre resolverlo? | "ya", "hoy", "en 10 minutos" frente a "cuando podáis" |
| Frustración | ¿Cómo de **molesto** está el cliente? | Mayúsculas, "!!!", "otra vez", "nadie me responde" |

**Productos (provisionales hasta que Syntax confirme la lista, P-4):**

Los cinco forman parte de la familia de productos **CxLink** de Syntax, que conecta los sistemas SAP de sus clientes con servicios en la nube. CxLink, Data Lakes e ILM aparecieron en el ejemplo de Syntax (25/11); los cinco son productos públicos de Syntax. La etiqueta se escribe sin el prefijo "CxLink", común a todos.

| Producto | Qué hace |
|---|---|
| Archive | Archiva datos antiguos de SAP en la nube para reducir el tamaño de la base de datos |
| Data Lakes | Extrae datos de SAP a un *data lake* en la nube para analizarlos |
| Documents | Guarda y gestiona en la nube los documentos de SAP (facturas, PDF, adjuntos) |
| Backup | Copias de seguridad de los sistemas SAP |
| ILM | Reglas de retención y borrado de los datos de SAP (*Information Lifecycle Management*) |

**Reglas:**
- Todos los tickets con `source = manual_test` tienen `split = test`, y el test solo contiene tickets `manual_test`.
- El test **nunca** se usa para entrenar, para elegir modelo ni para ajustar prompts.
- La división train/validation usa una semilla fija y está estratificada por producto.
- **Tickets escritos a mano, por producto:** 10 semillas (7 en inglés y 3 en español) y 8 de test manual (5 en inglés y 3 en español). En total, 50 semillas y 40 de test (D-18).
- En los dos conjuntos aparecen los tres niveles de severidad, urgencia y frustración.
- Sin datos personales reales (nombres, correos, empresas reales de clientes).
- La lista de productos y las escalas se guardan en un único archivo de configuración, para cambiarlas sin tocar el código.
- No se etiqueta el dataset definitivo hasta confirmar los productos (P-4).

### Contrato C — API

Base: `/api`. Formato: JSON.

| Método y ruta | Nivel | Entrada | Salida |
|---|---|---|---|
| `GET /api/health` | 🟢 | — | `{ "status": "ok" }` |
| `POST /api/tickets/classify` | 🟢 🟡 🟠 | `{ "subject": str, "description": str }` | `{ "product": str, "severity": str, "urgency": str, "frustration": str, "team": str, "confidence": { "product": float, "severity": float, "urgency": float, "frustration": float }, "needs_review": bool }` |
| `GET /api/tickets?status=waiting\|triaged` | 🟡 | — | Lista de tickets del estado pedido, ordenada por prioridad y, entre iguales, por `received_at` ascendente |
| `POST /api/tickets` | 🟡 | `{ "subject": str, "description": str }` | El ticket creado (201), ya clasificado con el modelo activo |
| `PATCH /api/tickets/{id}` | 🟡 | `{ "decision": "confirmed" }` o `{ "decision": "corrected", "product", "severity", "urgency", "frustration" }` | El ticket triado |
| `POST /api/tickets/similar` | 🟡 | `{ "subject": str, "description": str, "top_k": int = 3 }` | `{ "results": [ { "id": str, "subject": str, "similarity": float } ] }` |
| `GET /api/metrics` | 🟡 | — | `{ "validation": {…}, "manual_test": {…} }`: por enfoque, F1 de cada campo, F1 medio, segundos por ticket, métricas por valor (`precision`, `recall`, `f1`, `support`) y matriz de confusión de cada campo |
| `GET /api/settings` | 🟠 | — | `{ "classifier": str, "fallback_to_tfidf": bool, "available": { "groq": bool, "qwen": bool, "tfidf": bool } }` |
| `PUT /api/settings` | 🟠 | `{ "classifier": "groq" \| "qwen" \| "tfidf", "fallback_to_tfidf": bool }` | Los ajustes guardados |
| `POST /api/tickets/suggest-reply` | 🟠 | `{ "subject": str, "description": str, "product": str, "severity": str, "urgency": str }` | `{ "reply": str }` |
| ~~`GET /api/stats`~~ | — | — | Pasa a próximos pasos (D-22) |

*En el nivel 1, `team`, `confidence` y `needs_review` pueden devolverse vacíos o con valor por defecto; se completan en los niveles 2 y 3.*

**Ticket** (salida de las rutas de tickets): `id`, `subject`, `description`, `received_at`, `status` (`waiting` · `triaged`), `product`, `severity`, `urgency`, `frustration`, `priority`, `team`, `classifier` (el que se usó), `decision` (`confirmed` · `corrected` · `null`), `reviewed_at` y `suggestion` (los cuatro campos que propuso el modelo, para comparar con la decisión del agente).

**Errores:**

| Código | Cuándo | Mensaje |
|---|---|---|
| 422 | Faltan campos o no cumplen las longitudes del Contrato A | `"El ticket no es válido: <campo>"` |
| 503 | El LLM no está disponible o tarda más del tiempo máximo | `"El servicio de respuestas no está disponible. Inténtalo de nuevo."` |
| 500 | Error interno no controlado | `"Error interno del servidor."` |
| 404 | El ticket no existe | `"Ticket no encontrado."` |
| 422 | En `PUT /api/settings`, el clasificador no está disponible en este entorno | `"El clasificador '<nombre>' no está disponible en este entorno."` |
| 503 | En `GET /api/metrics`, faltan los archivos de métricas | `"Las métricas no están disponibles."` |

### Contrato D — Reglas de negocio

| Regla | Definición | Valor |
|---|---|---|
| Enrutado | Tabla `producto → equipo` (D-16) | Hoy, todos al único equipo de soporte |
| Revisión prioritaria | `needs_review = true` si la confianza de algún campo es menor que `CONFIDENCE_THRESHOLD` | Se ajusta con el conjunto de validación |
| Duplicado | Un ticket es "similar" si `similarity ≥ SIMILARITY_THRESHOLD` | Se ajusta con un pequeño conjunto de pares etiquetados |
| Respuesta sugerida | En el idioma del ticket, tono profesional, sin inventar datos (plazos, nombres, soluciones) que no estén en el ticket | Se comprueba con el banco de pruebas (§1.5) |
| Clasificación con LLM | El LLM devuelve los cuatro campos en JSON y solo con valores permitidos; si devuelve un valor no permitido, cuenta como error en la comparativa | Se comprueba en código, no solo en el prompt |
| Prioridad | El mayor nivel entre severidad y urgencia | `high` > `medium` > `low` |
| Orden de la cola | Primero la prioridad más alta; entre iguales, el que más espera | — |
| Aviso de espera | Un ticket que espera más de un límite se marca en naranja en la cola | 30 min (constante del frontend) |
| Respaldo | Si el modelo elegido falla y `fallback_to_tfidf = true`, se clasifica con TF-IDF | Se indica en la barra lateral ("backup mode") |

### Contrato F — Configuración (`.env`)

| Variable | Ejemplo | Nivel |
|---|---|---|
| `LLM_PROVIDER` | `ollama` | 🟢 |
| `LLM_MODEL` | `qwen2.5:3b` | 🟢 |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | 🟢 |
| `LLM_API_KEY` | *(vacío; solo para el LLM en la nube; es un secreto)* | 🟢 |
| `LLM_TIMEOUT_SECONDS` | `30` | 🟢 |
| `CONFIDENCE_THRESHOLD` | `0.6` | 🟠 |
| `SIMILARITY_THRESHOLD` | `0.8` | 🟡 |
| `CORS_ORIGINS` | `http://localhost:5173` | 🟢 |
| `DATABASE_URL` | `sqlite:///./data/triageai.db` | 🟡 |
| `DEFAULT_CLASSIFIER` | `groq` | 🟠 |
| `DEFAULT_FALLBACK_TO_TFIDF` | `true` | 🟠 |

*Los valores de ejemplo son orientativos; los umbrales definitivos se fijan con datos. El proveedor del LLM en la nube se decide en P-13.*

### Contrato G — Archivos, datos y seguridad

- Los secretos solo van en `.env`, que nunca se sube. `.env.example` lleva las variables con valores vacíos. La clave de la API del LLM en la nube es un secreto.
- Las consultas SQL escritas a mano usan siempre parámetros, nunca valores insertados en el texto (D-14).
- El archivo de la base de datos SQLite local no se sube al repositorio.
- No se usan datos reales de clientes ni de Syntax. Al LLM en la nube solo se envían tickets sintéticos.
- Los modelos entrenados y los archivos pesados no se suben al repositorio sin decidirlo antes en el plan.

---

## 1.5 Evaluación

| Qué se evalúa | Cómo | Objetivo orientativo |
|---|---|---|
| Comparativa de los cuatro enfoques (D-8) | F1 macro de cada campo y F1 macro medio sobre **validation**, registrados en una tabla de experimentos. El enfoque elegido y la alternativa local se miden después sobre el **test manual** | Cada enfoque debe superar claramente al **modelo de referencia**. Enfoque por defecto (D-20): **F1 macro medio ≥ 0,70 en el test manual** (fijado el 08/12 con la primera medición: 0,75) |
| Rendimiento por idioma | F1 macro medio de cada enfoque por idioma (inglés y español) en validation, y del elegido y la alternativa local en el test manual | Medir y registrar |
| Velocidad | Segundos por ticket de cada enfoque, en los portátiles del equipo | Medir y registrar |
| Coste y límites | Coste por ticket y límites de uso de cada enfoque (cero en local; límites del plan gratuito en la nube) | Medir y registrar |
| Validez de las respuestas del LLM | % de respuestas con formato JSON correcto y valores permitidos | Medir y registrar |
| Duplicados | Precisión sobre un conjunto pequeño de pares etiquetados a mano | Se fija tras la primera medición |
| Indicador de confianza | % de errores que quedan marcados para revisión prioritaria | Se fija tras la primera medición |
| Respuesta sugerida | Banco de pruebas fijo (mismos tickets y mismo prompt), revisado con un checklist: idioma, tono, no inventa datos, relación con el ticket | Se fija tras la primera medición |

**Modelo de referencia:** un modelo que siempre predice el valor más frecuente de cada campo. Sirve para comprobar que los enfoques aprenden algo de verdad. Los objetivos no se inventan: se fijan con la primera medición y se anotan aquí con su fecha.

**Frustración:** es el campo más subjetivo. Antes de etiquetar se acuerdan ejemplos de referencia para cada nivel, para que el etiquetado sea coherente entre las dos personas (R-12).

---

## 1.6 Cobertura del briefing

| Requisito o criterio | Dónde se cumple |
|---|---|
| Crear y etiquetar el conjunto de tickets | Nivel 1 · D-6 · D-15 · Contrato A |
| No usar tickets reales; ampliar con un LLM gratuito | D-6 · Contrato G |
| Entrenar un modelo que prediga a partir del texto | Nivel 1 · D-8 (enfoques 1 y 2) |
| Medir la calidad con métricas claras (aciertos y F1) | Nivel 1 · D-7 · §1.5 |
| Interfaz mínima para escribir un ticket y ver la predicción | Nivel 1 · D-1 · D-2 · Contrato C |
| Enrutar automáticamente al equipo adecuado | Nivel 2 · D-16 · Contrato D |
| Detectar duplicados o incidencias ya conocidas | ⏭️ Próximos pasos (§1.7). Priorizado el Inbox tras el ensayo (D-21) |
| Panel con la calidad del modelo por categoría | Nivel 2 · `GET /api/metrics` (por campo y valor) · pantalla Model quality |
| Sugerir una primera respuesta | Nivel 3 · D-11 · D-12 · Contrato C · ⏳ si hay tiempo antes del código congelado |
| Cuadro de mando con estadísticas | Nivel 3 · My activity (D-22) |
| Indicador de confianza que derive a revisión humana los casos dudosos | ⏭️ Próximos pasos (§1.7). Mientras tanto, la revisión humana es siempre obligatoria (D-17) |
| Todo gratuito y ejecutable en local | Restricción principal · D-3 · D-4 · D-8 (enfoques 1–3 en local) |
| Rúbrica de evaluación | No existe rúbrica de evaluación; la cobertura se basa en los requisitos del briefing (P-7) |

**Peticiones de Syntax (reunión del 25/11):**

| Petición | Dónde se cumple |
|---|---|
| Evaluar modelos en local y en la nube y escoger uno comparando resultados | D-8 · §1.5 |
| Definir la categorización (producto, severidad, urgencia, frustración) | D-15 · Contrato A · P-4 |
| Escoger los modelos que se van a utilizar | D-8 · P-13 |
| Un primer ejemplo con varios modelos | ⏳ Para la próxima reunión (P-14) |
| Revisión humana siempre, sin cierre automático | D-17 · §1.7 |
| Selector de modelos en un apartado de ajustes (Sergio, 11/12) | D-23 · Contrato C |

---

## 1.7 Fuera de alcance

| Qué | Motivo |
|---|---|
| Uso de tickets reales | El briefing lo descarta; privacidad de los clientes |
| Integración con el sistema de tickets real de Syntax | Es una prueba de concepto; no hay acceso a sus sistemas |
| Entrenar o ajustar (fine-tuning) un LLM o un Transformer propio | Sin GPU y fuera del tiempo disponible |
| Cierre o respuesta automática de tickets | Syntax trabaja siempre con revisión humana (D-17) |
| Gestión de usuarios y autenticación | No lo pide el briefing |

**Extras:**

| # | Extra | Motivo |
|---|---|---|
| E-1 | PostgreSQL en Supabase para la versión desplegada | Los datos sobrevivirían a reinicios y despliegues; PostgreSQL aporta valor al portfolio. Solo si sobra tiempo: basta con cambiar `DATABASE_URL` |
| E-2 | Predecir también la categoría o el tipo de problema | Se mencionó en la reunión del 25/11, pero el ejemplo de Syntax no lo incluye; añade trabajo de etiquetado |

**Próximos pasos** (después del 15/12):

| Qué | Motivo |
|---|---|
| Tickets similares y duplicados (T-2.3) | Priorizado el Inbox tras el ensayo (D-21) |
| Indicador de confianza (T-3.1) | Con un LLM como enfoque elegido, medir la confianza requiere decidir P-12; la revisión humana sigue siendo obligatoria (D-17) |
| `GET /api/stats` con consultas SQL (T-3.4, D-14) | Sustituido por My activity (D-22) |
| Portal del cliente (`/submit`) | Demo opcional; los tickets de la demo se cargan al arrancar |
| Login con varios agentes, ficha del cliente, "por qué esta sugerencia", exportar CSV | Ideas del mockup tras el ensayo |

Las ideas nuevas se registran como `E-n` y su issue con la etiqueta `extras`.

---

## 1.8 Riesgos

| # | Riesgo | Impacto | Mitigación |
|---|---|---|---|
| R-1 | El LLM local es demasiado lento en portátiles sin GPU | Bajo | Medido en T-0.13: ~5 s por respuesta tras la carga inicial; LLM en la nube como alternativa (D-12) |
| R-2 | La aplicación no cabe en la memoria de un plan gratuito de despliegue | Medio | Desplegar una versión mínima al cerrar el nivel 1, no al final; modelos ligeros |
| R-3 | El LLM local no se puede desplegar gratis | Medio | Proveedor configurable (D-12); en la versión desplegada se usa el LLM en la nube |
| R-4 | Los datos sintéticos son demasiado limpios y las métricas salen infladas | Alto | Test escrito a mano (D-7); generar tickets con faltas, mensajes cortos y temas mezclados |
| R-5 | Tiempo muy ajustado: ~66–72 h para tres niveles, cuatro campos, cuatro enfoques, React, Docker y despliegue, con el código congelado el 9/12 | Muy alto | Contrato de API primero para trabajar en paralelo; nivel 1 cerrado el 2/12; código congelado ampliado al 14/12; reajuste del alcance el 13/12 (D-21 a D-23, próximos pasos en §1.7); plan de recorte (pulido primero). |
| R-6 | Los productos provisionales no coinciden con los de Syntax | Medio | Pedir la lista a Syntax (P-4); productos en un único archivo de configuración; no etiquetar el dataset definitivo hasta confirmarlos |
| R-7 | Con 12 GB de RAM, Docker, Ollama, backend, frontend y navegador a la vez van justos | Medio | Ollama fuera de Docker; cerrar lo que no se use; modelo pequeño |
| R-8 | Las ramas protegidas no están disponibles en un repositorio privado con cuenta gratuita (confirmado el 24/11) | Bajo | Regla del equipo (`2_plan.md` §2.7) y `no-commit-to-branch` en pre-commit |
| R-9 | En la versión desplegada, la base de datos SQLite se vacía al reiniciar o redesplegar el servidor | Bajo | Al arrancar se carga el dataset de ejemplo (D-13); los tickets clasificados durante la demo sí aparecen en el cuadro de mando |
| R-10 | El servidor gratuito se "duerme" sin uso y tarda en responder la primera vez | Medio | Abrir la demo unos minutos antes de cada presentación; demo en local con Docker como plan B; vídeo de la demo |
| R-11 | Etiquetar cuatro campos por ticket lleva más tiempo que etiquetar dos | Alto | Repartir el etiquetado; el LLM genera las variaciones y estas heredan las etiquetas del ticket semilla |
| R-12 | La frustración es subjetiva y cada persona puede etiquetarla distinto | Medio | Ejemplos de referencia acordados antes de etiquetar (§1.5); revisión cruzada de una muestra |
| R-13 | El plan gratuito del LLM en la nube tiene límites de uso | Medio | Medir con un número reducido de tickets; registrar los límites en la comparativa |
| R-14 | Con menos ejemplos en español, el rendimiento en español es más bajo | Medio | F1 por idioma (§1.5); modelo de embeddings multilingüe (D-9); ajustar la proporción si la diferencia es grande |

---

## 1.9 Decisiones pendientes

| # | Decisión | Cuándo se decide |
|---|---|---|
| P-3 | Permiso de Syntax para publicar la demo y el repositorio | Correo a Syntax o próxima reunión |
| P-4 | Lista definitiva de los 5 productos y validación de la escala low · medium · high | Correo a Syntax (productos) y próxima reunión (escala) |
| P-8 | Horas disponibles en los fines de semana (28–29/11 y 5–6/12) y en el festivo del 8/12 | Equipo, viernes 27/11 |
| P-11 | Confirmar que todos los portátiles del equipo tienen la misma configuración | Equipo |
| P-12 | Cómo medir la confianza si el enfoque elegido es un LLM | Tras la comparativa (D-8) |
| P-14 | Fecha de la próxima reunión con Syntax, en la que se presenta un primer ejemplo con varios modelos | Correo a Syntax |

### Decisiones resueltas

| # | Decisión | Resolución | Fecha |
|---|---|---|---|
| P-1 | LLM local o en la nube | Syntax permite la nube con API gratuita; se evalúan los dos en la comparativa (D-8) | 25/11 |
| P-2 | Plataforma de despliegue | Render (backend) y Vercel (frontend), ver `2_plan.md` §2.6. Render se confirma en el primer despliegue (T-1.13) | 23/11 |
| P-5 | Idioma de los tickets | Los tickets de Syntax llegan en inglés (reunión del 25/11). El equipo decide trabajar en inglés y en español (D-18) | 26/11 |
| P-6 | Fechas y formato de las presentaciones | 10/12 por la mañana: entrega y presentación de ensayo ante Factoría F5. 15/12: presentación final. Ambas presenciales | 23/11 |
| P-7 | Rúbrica de evaluación | No existe rúbrica de evaluación. La cobertura (§1.6) se basa en los requisitos del briefing | 23/11 |
| P-9 | Protección de ramas | Regla del equipo (`2_plan.md` §2.7): GitHub no aplica reglas de protección en repositorios privados con cuenta gratuita | 24/11 |
| P-10 | Persistencia de los tickets clasificados | SQLite con SQLAlchemy (D-13) y estadísticas en SQL (D-14) | 23/11 |
| P-13 | Qué LLM local y qué proveedor y modelo en la nube se comparan | En local, `qwen2.5:3b` y `llama3.2:3b` con Ollama (gemma y mistral no terminaron por lentitud); en la nube, Groq con `openai/gpt-oss-20b`. Elegidos D-20 | 08/12 |
