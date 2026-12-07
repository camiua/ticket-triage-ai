# Experimentos

## T-1.5 — Generación de 400 variaciones con LLM

### Configuración utilizada

- Proveedor: Ollama local, sin cambio de proveedor ni uso de nube.
- Modelo: `qwen2.5:3b`, endpoint `http://localhost:11434`.
- 50 semillas (`TCK-0001`…`TCK-0050`), 8 variaciones por semilla = 400 registros.
- IDs: `TCK-0001-V01` … `TCK-0050-V08`.
- Herencia desde la semilla: `product`, `severity`, `urgency`, `frustration`, `language`.
- `source=generated`, `split=train` en los 400 registros.
- Salida: `ml/data/processed/generated.csv`.
- Checkpoint guardado tras completar cada semilla; reanudación sin duplicar IDs.

### Tiempo real de generación

| Sesión | Semillas | Variaciones nuevas | Tiempo |
|---|---:|---:|---:|
| Prueba de una semilla | 1 | 8 | 85,3 s |
| Ejecución inicial (detenida por el usuario) | 21 (`TCK-0001`…`TCK-0021`) | 168 | 2.198,1 s (36,6 min) |
| Reanudación (`--seed-offset 21`) | 29 (`TCK-0022`…`TCK-0050`) | 232 | 2.348,4 s (39,1 min) |
| **Total de la generación real** | **50** | **400** | **4.546,5 s (75,8 min)** |

- Media real: ~90,9 s por semilla y ~11,4 s por respuesta.
- Estimación inicial: ~35 min. Tiempo real: ~75,8 min (≈2,2×). Se informó de la desviación y se mantuvo Ollama según lo acordado.
- Errores: 0. Reintentos: 0.
- Durante la reanudación se conservaron las 168 variaciones existentes y se generaron solo las 232 restantes.

### Verificación final

- Filas: **400**. Semillas: **50**. **8 variaciones por semilla** en todas.
- Formato de IDs correcto y sufijos `V01`…`V08` completos en cada semilla.
- IDs duplicados: **0**. `subject`/`description` vacíos: **0**.
- Herencia de etiquetas e idioma desde la semilla: correcta en los 400 registros.
- Validador T-1.4: `ml\data\processed\generated.csv: OK`.

### Distribución resultante

- Producto: Archive 80 · Data Lakes 80 · ILM 80 · Documents 80 · Backup 80.
- Idioma: en 272 · es 128.
- Severity: low 168 · medium 128 · high 104.
- Urgency: low 264 · high 80 · medium 56.
- Frustration: low 256 · medium 80 · high 64.

Las distribuciones reflejan las etiquetas heredadas de las semillas T-1.2, incluidas sus desviaciones ya conocidas, sin normalizar ni modificar las semillas.

### Archivos implicados

- `ml/data/processed/generated.csv`: dataset final de 400 variaciones.
- `ml/src/generate_data.py`: orquestación, reanudación, checkpoints y CLI.
- `ml/src/llm_client.py`: cliente Ollama y manejo de errores.
- `ml/prompts/generate_variations.txt`: prompt de generación.
- `ml/tests/test_generate_data.py`: 35 pruebas, todas pasan.

## T-1.6 — División train / validation

- Fecha: 03/12/2026. Semilla: `RANDOM_SEED = 42`.
- Datos: 50 semillas + 400 variaciones (`generated.csv`) = 450 tickets.
- Reparto estratificado por producto y agrupado por semilla (cada semilla y sus 8 variaciones van al mismo conjunto).

| Conjunto | Tickets | Por producto |
|---|---:|---:|
| train | 360 | 72 |
| validation | 90 | 18 |
| test manual | 40 | 8 |

## T-1.7 — Modelo de referencia

Predice siempre el valor más frecuente de cada campo en train: `Archive` · `low` · `low` · `low`. Es la nota mínima que deben superar claramente los cuatro enfoques.

| Fecha | Enfoque | F1 producto | F1 severidad | F1 urgencia | F1 frustración | F1 medio validation | F1 medio test | F1 test (en / es) | s/ticket |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|
| 03/12/2026 | Modelo de referencia | 0.07 | 0.22 | 0.27 | 0.29 | 0.24 | 0.21 | 0.21 / 0.21 | 0.0000 |

*F1 por campo medido sobre el test manual.*

## T-1.15 — LLM local como clasificador (resultados reales)

### Configuración utilizada

- Fecha: 03/12/2026.
- Enfoque: clasificación directa con LLM local, sin entrenamiento.
- Proveedor: Ollama (`http://localhost:11434`), sin servicios en la nube.
- Modelo: `qwen2.5:3b` (1.9 GB), ya instalado y verificado con `--check-model`.
- Dataset: `ml/data/processed/validation.csv`, **90 tickets**, sin usar `test.csv` ni `manual_test_2.csv`.
- Prompt: `ml/prompts/classify_ticket.txt`, sin cambios, con las cuatro etiquetas del Contrato A.
- Etiquetas permitidas: `config/labels.json` (sin cambios).
- Salida de T-1.15: `ml/data/processed/llm_local_predictions.csv`.
- Adaptador nuevo: `ml/src/predictions_for_evaluate.py`, que solo renombra `pred_*` a `product`, `severity`, `urgency` y `frustration` para que lo lea `evaluate.py` sin modificarlo.
- Entrada del evaluador: `ml/data/processed/llm_local_predictions_eval.csv`.

### Respuestas y tiempo real

| Métrica | Resultado |
|---|---:|
| Tickets procesados | 90 |
| Respuestas válidas | 90 (100%) |
| Respuestas inválidas | 0 |
| Reintentos | 0 (todos los tickets: 1 intento) |
| Errores JSON | 0 |
| Errores de etiquetas | 0 |
| Errores de conexión LLM | 0 |
| Tiempo de generación acumulado | 2.603,55 s (43,4 min) |
| Tiempo medio por ticket | 28,93 s |
| Tiempo total de pared del comando | 2.605,6 s |

### Métricas reales con `evaluate.py` (T-1.7)

| Campo | F1 macro |
|---|---:|
| product | 0,84 |
| severity | 0,40 |
| urgency | 0,52 |
| frustration | 0,53 |
| **Media de los cuatro campos** | **0,57** |

| Idioma | F1 macro medio de los cuatro campos |
|---|---:|
| en | 0,54 |
| es | 0,46 |

Porcentaje de respuestas válidas según `evaluate.py`: **100%**. No hubo predicciones ausentes ni predicciones inválidas que el evaluador tuviera que descartar.

### Matrices de confusión

Producto (filas = real, columnas = predicho):

| real \ predicho | Archive | Data Lakes | Documents | Backup | ILM |
|---|---:|---:|---:|---:|---:|
| Archive | 12 | 0 | 2 | 4 | 0 |
| Data Lakes | 0 | 15 | 0 | 3 | 0 |
| Documents | 0 | 1 | 17 | 0 | 0 |
| Backup | 0 | 0 | 3 | 15 | 0 |
| ILM | 0 | 0 | 0 | 2 | 16 |

Severidad:

| real \ predicho | low | medium | high |
|---|---:|---:|---:|
| low | 16 | 28 | 1 |
| medium | 15 | 21 | 0 |
| high | 0 | 7 | 2 |

Urgencia:

| real \ predicho | low | medium | high |
|---|---:|---:|---:|
| low | 60 | 2 | 1 |
| medium | 0 | 0 | 0 |
| high | 11 | 2 | 14 |

Frustración:

| real \ predicho | low | medium | high |
|---|---:|---:|---:|
| low | 15 | 39 | 0 |
| medium | 2 | 16 | 0 |
| high | 0 | 7 | 11 |

### Observaciones

- La respuesta del modelo fue siempre JSON válido con las cuatro claves y valores permitidos; no se descartó ninguna predicción.
- El mejor campo fue `product` (0,84). La confusión principal fue `Archive` → `Backup` y `Backup` → `Documents`.
- `severity` fue el campo más débil (0,40): confunde especialmente `low` con `medium` en ambos sentidos (28 y 15 casos).
- `urgency` y `frustration` quedan en torno a 0,52–0,53, con sesgo hacia `medium` en frustración (39 casos reales `low` predichos como `medium`).
- El rendimiento es mejor en inglés (0,54) que en español (0,46), aunque la diferencia se basa en 90 tickets y no se ha ajustado nada con ellos.

### Limitaciones

- Es una única ejecución sobre `validation.csv`; no se ha usado el test manual para seleccionar ni ajustar el modelo.
- El cliente usa `temperature=0.9`, por lo que otra ejecución puede dar resultados distintos; no se ha medido varianza entre ejecuciones.
- No se ha comparado todavía con los demás enfoques ni se ha hecho búsqueda de prompt o parámetros.
- Los resultados de las pruebas unitarias de T-1.15 usan `MockClient` y **no** son métricas del modelo real; las cifras de esta sección provienen únicamente de respuestas reales de Ollama.
- Los tiempos incluyen la latencia del modelo local y pueden variar según la carga de la máquina.

## T-1.15 — Llama 3.2 3B (evaluación real, continuación)

### Estado de Gemma (prueba incompleta)

- Gemma 3 4B (`gemma3:4b`) se intentó antes de esta ejecución, pero la prueba quedó **incompleta** por ejecución demasiado lenta tras reinicio/contexto previo.
- No se registran resultados definitivos de Gemma y no se mezclan con las métricas de Qwen ni de Llama.

### Configuración utilizada

- Fecha: 04/12/2026.
- Enfoque: el mismo clasificador de T-1.15 (`ml/src/llm_classify.py`), mismo prompt (`ml/prompts/classify_ticket.txt`), mismas etiquetas (`config/labels.json`), misma configuración de generación del cliente (Ollama, `temperature=0.9`, timeout por defecto).
- Proveedor: Ollama local (`http://localhost:11434`), sin nube, sin mocks.
- Modelo: `llama3.2:3b` (2.0 GB), verificado con `--check-model`.
- Dataset: `ml/data/processed/validation.csv`, **90 tickets**.
- Salida de predicciones (sin sobrescribir Qwen/Gemma): `ml/data/processed/llm_local_llama3.2-3b_predictions.csv`.
- Adaptador T-1.7 (sin modificar `evaluate.py`): `ml/data/processed/llm_local_llama3.2-3b_predictions_eval.csv`.

### Respuestas y tiempo real

| Métrica | Resultado |
|---|---:|
| Tickets procesados | 90 |
| Respuestas válidas (finales) | 90 (100%) |
| Respuestas inválidas (finales) | 0 |
| Reintentos | 1 |
| Errores JSON | 0 |
| Errores de etiquetas | 1 (`TCK-0048`, intento 1: `product='CxLink'` no permitido; reintento válido) |
| Errores de conexión LLM | 0 |
| Tiempo acumulado (suma por ticket) | 2.147,34 s (35,8 min) |
| Tiempo medio por ticket | 23,86 s |
| Tiempo total de pared del comando | 2.148,3 s |

No se eliminaron predicciones; la respuesta inválida se conservó en el CSV (registro de error + respuesta final válida).

### Métricas reales con `evaluate.py` (T-1.7)

| Campo | F1 macro |
|---|---:|
| product | 0,69 |
| severity | 0,48 |
| urgency | 0,31 |
| frustration | 0,58 |
| **Media de los cuatro campos** | **0,51** |

| Idioma | F1 macro medio de los cuatro campos |
|---|---:|
| en | 0,44 |
| es | 0,42 |

Porcentaje de respuestas válidas según `evaluate.py`: **100%**.

### Matrices de confusión

Producto:

| real \ predicho | Archive | Data Lakes | Documents | Backup | ILM |
|---|---:|---:|---:|---:|---:|
| Archive | 17 | 1 | 0 | 0 | 0 |
| Data Lakes | 0 | 18 | 0 | 0 | 0 |
| Documents | 1 | 5 | 12 | 0 | 0 |
| Backup | 5 | 0 | 1 | 12 | 0 |
| ILM | 9 | 4 | 0 | 0 | 5 |

Severidad:

| real \ predicho | low | medium | high |
|---|---:|---:|---:|
| low | 12 | 30 | 3 |
| medium | 13 | 23 | 0 |
| high | 0 | 4 | 5 |

Urgencia:

| real \ predicho | low | medium | high |
|---|---:|---:|---:|
| low | 20 | 34 | 9 |
| medium | 0 | 0 | 0 |
| high | 5 | 11 | 11 |

Frustración:

| real \ predicho | low | medium | high |
|---|---:|---:|---:|
| low | 25 | 26 | 3 |
| medium | 2 | 16 | 0 |
| high | 0 | 8 | 10 |

### Comparación con Qwen 2.5 3B (misma evaluación)

| Métrica | Qwen 2.5 3B | Llama 3.2 3B |
|---|---:|---:|
| Respuestas válidas finales | 90/90 (100%) | 90/90 (100%) |
| F1 product | 0,84 | 0,69 |
| F1 severity | 0,40 | 0,48 |
| F1 urgency | 0,52 | 0,31 |
| F1 frustration | 0,53 | 0,58 |
| F1 macro medio | 0,57 | 0,51 |
| F1 medio EN / ES | 0,54 / 0,46 | 0,44 / 0,42 |
| Tiempo medio / ticket | 28,93 s | 23,86 s |
| Tiempo total (pared) | 2.605,6 s | 2.148,3 s |

- Llama fue ~17,5% más rápido por ticket, pero con F1 macro medio menor (0,51 vs 0,57).
- Llama mejora en `severity` y `frustration`; cae notablemente en `product` y `urgency` (confunde mucho `ILM` y sobrepredice `medium` en urgencia).
- Qwen sigue siendo el mejor resultado real registrado hasta ahora en esta tarea.

### Limitaciones

- Misma limitación de ejecución única sobre `validation.csv`; sin ajuste ni uso de test manual.
- `temperature=0.9` implica variabilidad entre ejecuciones.
- El 1 error de etiqueta fue recuperado por reintento; no se descartaron filas.


## T-1.16 — Enfoque 4 (LLM en la nube, Groq) — resultados reales

### Configuración utilizada

- Fecha: 07/12/2026.
- Enfoque: mismo clasificador y prompt de T-1.15 (sin cambios), ejecutado con proveedor cloud.
- Proveedor: Groq (`https://api.groq.com/openai/v1`, cliente `urllib`, sin SDK nuevo).
- Modelo: `openai/gpt-oss-20b` (`LLM_PROVIDER=groq`, `LLM_MODEL=openai/gpt-oss-20b`, `.env` vía `--env-file`; API key no expuesta).
- Dataset: `ml/data/processed/validation.csv`, **90 tickets** (mismo conjunto que Qwen/Llama).
- Prompt/etiquetas: `ml/prompts/classify_ticket.txt` y `config/labels.json` sin modificaciones.
- Mecanismo 429: reintentos con espera por `Retry-After`/`try again in Xs` + backoff exponencial (cap 60s), `rate_limit_max_attempts=6`.

### Ejecución real (por lotes controlados)

La corrida completa directa de 90 tickets no fue usable por límite TPM 8000 (on_demand): 13/90 válidas, 77/90 inválidas, 154 errores HTTP 429 (`llm_cloud_gpt-oss-20b_predictions.csv`, conservado). Se reejecutó en lotes controlados (piloto 5 + 4 lotes de 25/10) guardando parciales por ticket; todos los lotes completaron con 100% JSON válido final.

| Lote | IDs | Válidas | 429 (eventos) | Reintentos | Espera total | Tiempo total | Tiempo medio/ticket* |
|---|---:|---:|---:|---:|---:|---:|---:|
| Piloto | 5 | 5/5 | 0 | 0 | 0.0 s | 4.1 s | 0.804 s |
| Batch 02 | 10 | 10/10 | 1 | 1 | 6.0 s | 13.8 s | 1.373 s |
| Batch 03 | 25 | 25/25 | 19 | 19 | 110.0 s | 134.0 s | 5.351 s |
| Batch 04 | 25 | 25/25 | 21 | 21 | 93.0 s | 114.9 s | 4.583 s |
| Batch 05 | 25 | 25/25 | 16 | 16 | 93.0 s | 113.9 s | 4.545 s |
| **Total (90)** | **90** | **90/90** | **57** | **57** | **302.0 s** | **380.7 s** (suma elapsed) | **4.219 s** |

\*Tiempo medio por ticket = media de `elapsed_seconds` por ticket (incluye esperas de backoff cuando aplican). La suma de `elapsed_seconds` es 379.7 s; el tiempo de pared por lote suma ~380.7 s (lotes ejecutados por separado).

### Respuestas y validez

| Métrica | Resultado |
|---|---:|
| Tickets procesados | 90 |
| Respuestas válidas (JSON + etiquetas permitidas) | 90 (100%) |
| Respuestas inválidas finales | 0 |
| Reintentos totales | 57 |
| Intentos totales | 147 |
| Errores HTTP 429 (eventos) | 57 (en 50 tickets; todos recuperados) |
| Errores JSON / etiquetas finales | 0 / 0 |
| Tiempo medio por ticket | 4.22 s |
| Tiempo total (suma elapsed) | 379.7 s (6.33 min) |

### Métricas reales con `evaluate.py` (T-1.7)

Evaluación sobre `llm_cloud_gpt-oss-20b_predictions_complete.csv` (consolidado 90 IDs = validation) adaptado con `predictions_for_evaluate.py`.

| Campo | F1 macro |
|---|---:|
| product | 0.88 |
| severity | 0.59 |
| urgency | 0.59 |
| frustration | 0.39 |
| **Media de los cuatro campos** | **0.61** |

| Idioma | F1 macro medio |
|---|---:|
| en | 0.58 |
| es | 0.54 |

Respuestas válidas según evaluador: **100%**.

### Matrices de confusión (filas=real, columnas=predicho)

Producto:

| real \ predicho | Archive | Data Lakes | Documents | Backup | ILM |
|---|---:|---:|---:|---:|---:|
| Archive | 17 | 0 | 1 | 0 | 0 |
| Data Lakes | 0 | 18 | 0 | 0 | 0 |
| Documents | 0 | 5 | 13 | 0 | 0 |
| Backup | 0 | 0 | 4 | 14 | 0 |
| ILM | 0 | 0 | 0 | 1 | 17 |

Severidad:

| real \ predicho | low | medium | high |
|---|---:|---:|---:|
| low | 23 | 22 | 0 |
| medium | 17 | 15 | 4 |
| high | 0 | 0 | 9 |

Urgencia:

| real \ predicho | low | medium | high |
|---|---:|---:|---:|
| low | 43 | 19 | 1 |
| medium | 0 | 0 | 0 |
| high | 0 | 1 | 26 |

Frustración:

| real \ predicho | low | medium | high |
|---|---:|---:|---:|
| low | 53 | 1 | 0 |
| medium | 14 | 4 | 0 |
| high | 2 | 15 | 1 |

### Comparación Qwen vs Llama vs Groq (mismos 90 tickets de validation)

| Métrica | Qwen 2.5 3B (local) | Llama 3.2 3B (local) | Groq `gpt-oss-20b` (cloud) |
|---|---:|---:|---:|
| F1 product | 0.84 | 0.69 | **0.88** |
| F1 severity | 0.40 | 0.48 | **0.59** |
| F1 urgency | 0.52 | 0.31 | **0.59** |
| F1 frustration | 0.53 | **0.58** | 0.39 |
| **F1 macro medio** | 0.57 | 0.51 | **0.61** |
| F1 medio EN / ES | 0.54 / 0.46 | 0.44 / 0.42 | **0.58 / 0.54** |
| Respuestas válidas finales | 100% | 100% | 100% |
| Tiempo medio / ticket | 28.93 s | 23.86 s | **4.22 s** |
| Tiempo total (90) | 2605.6 s (43.4 min) | 2148.3 s (35.8 min) | **379.7 s** (6.33 min, con 429/backoff) |
| Dependencia externa | No (Ollama local) | No (Ollama local) | Sí (API Groq + cuota/rate limits) |

### Conclusión T-1.16

- **Calidad (F1 macro medio):** Groq `gpt-oss-20b` gana (0.61) sobre Qwen (0.57) y Llama (0.51). También gana en product/severity/urgency y EN/ES; pierde en frustration (0.39, peor de los tres) con sesgo a subestimar `medium/high`.
- **Velocidad:** Groq gana claramente (~4.22 s/ticket, 6.3 min total) pese a 57 rate-limit waits; ~6.9x más rápido que Qwen y ~5.7x que Llama en este entorno.
- **Validez operativa:** 100% JSON válido final en los 90 tickets, pero con fragilidad de cuota: la corrida directa de 90 falló por TPM 8000; en lotes + backoff fue viable.
- **Limitaciones:** una ejecución por modelo en validation (sin test manual); temperatura 0.9 implica variabilidad; resultados dependen de límites de cuenta Groq (TPM 8000 observado en esta cuenta) y no prueban otros modelos/proveedores.
- **Recomendación:** usar Groq `gpt-oss-20b` como mejor candidato por calidad media y velocidad, manteniendo fallback local (Qwen) por disponibilidad/coste/cuota; revisar prompt/datos para mejorar `frustration` antes de cerrar T-1.16 como definitivo.
