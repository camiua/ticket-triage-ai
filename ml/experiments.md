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

## T-1.8 — Enfoque 1: TF-IDF + Regresión Logística (resultados reales)

### Configuración utilizada

- Script: `ml/src/tfidf_logistic.py` · uso: `uv run python -m ml.src.tfidf_logistic`
- Texto: asunto + descripción (misma función `build_texts` que T-1.9).
- TF-IDF: minúsculas, palabras sueltas y bigramas (`ngram_range=(1, 2)`), `sublinear_tf=True`. Vocabulario aprendido solo con train: 6399 términos.
- Regresión Logística: una por campo, `class_weight="balanced"`, `max_iter=2000`, `random_state=42`. Mismos ajustes que la configuración base de T-1.9, para que la comparación sea justa.
- Sin ajuste de hiperparámetros: no se eligió ninguna configuración mirando validation.
- Predicciones: `ml/data/processed/tfidf_logistic_validation_predictions.csv`.

### Métricas en validation (90 tickets)

| Campo | F1 macro |
|---|---|
| product | 0,54 |
| severity | 0,22 |
| urgency | 0,30 |
| frustration | 0,28 |
| **Media de los cuatro campos** | **0,33** |

- F1 medio por idioma: en 0,37 · es 0,26
- Respuestas válidas: 100 %
- Entrenamiento: ~0,5 s · predicción: ~0,0002 s por ticket
- Reproducible: dos ejecuciones dan los mismos resultados (semilla fija).

### Matrices de confusión (filas = real, columnas = predicho)

**product**

| real \ predicho | Archive | Data Lakes | Documents | Backup | ILM |
|---|---|---|---|---|---|
| Archive | 6 | 5 | 1 | 6 | 0 |
| Data Lakes | 0 | 11 | 2 | 5 | 0 |
| Documents | 3 | 3 | 7 | 5 | 0 |
| Backup | 6 | 0 | 3 | 9 | 0 |
| ILM | 2 | 0 | 1 | 0 | 15 |

**severity**

| real \ predicho | low | medium | high |
|---|---|---|---|
| low | 30 | 3 | 12 |
| medium | 14 | 1 | 21 |
| high | 9 | 0 | 0 |

**urgency**

| real \ predicho | low | medium | high |
|---|---|---|---|
| low | 62 | 1 | 0 |
| medium | 0 | 0 | 0 |
| high | 26 | 0 | 1 |

**frustration**

| real \ predicho | low | medium | high |
|---|---|---|---|
| low | 52 | 1 | 1 |
| medium | 18 | 0 | 0 |
| high | 17 | 0 | 1 |

### Observaciones

- Supera al modelo de referencia (0,24), pero es el enfoque con menor F1 medio de los medidos.
- **product** es el campo que mejor aprende; ILM se reconoce bien (15/18). Archive, Documents y Backup se confunden entre sí, porque comparten vocabulario (archivos, copias, almacenamiento).
- **severity, urgency y frustration** dependen del tono y del contexto, no de palabras concretas. El modelo predice casi siempre `low`: no acierta ningún ticket de severidad `high` y solo uno de urgencia `high`.
- Peor en español (0,26) que en inglés (0,37): hay más tickets en inglés y TF-IDF no relaciona palabras de distintos idiomas.
- Es el enfoque más rápido con diferencia: entrena en menos de un segundo y predice al instante, sin GPU ni conexión.

### Limitaciones

- TF-IDF solo compara palabras exactas: no reconoce sinónimos ni traducciones ("slow" y "lento" son términos distintos).
- Pocos datos de entrenamiento (360 tickets) para el tamaño del vocabulario.
- No se ajustaron hiperparámetros. Un ajuste con validación cruzada interna, como en T-1.9, podría mejorar algo los resultados.
- Los metadatos de la ejecución (fecha, parámetros, commit) no se guardan junto a las predicciones; queda pendiente para T-1.10, igual para todos los enfoques.

## T-1.9 — Enfoque 2: embeddings + Regresión Logística (resultados reales)

### Configuración utilizada

- Fecha: 07/12/2026.
- Enfoque: embeddings multilingües + una Regresión Logística independiente por campo (D-8, D-9).
- Modelo: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, 384 dimensiones, en CPU; embeddings normalizados.
- Entrada: `subject` + `description`; el idioma no se añadió como variable.
- Dataset: `ml/data/processed/train.csv` (360 tickets) para entrenar; `validation.csv` (90 tickets) para medir. No se usó el test manual.
- Etiquetas: `config/labels.json` sin cambios.
- Semilla: `42`, la misma convención de T-1.6.
- Regresión Logística: `max_iter=2000`, `class_weight="balanced"`, `random_state=42`.
- Dependencia añadida: `sentence-transformers>=6.3.0` (`pyproject.toml` y `uv.lock`).
- Comando: `uv run python -m ml.src.embeddings_logistic`.
- Salida para `evaluate.py`: `ml/data/processed/embeddings_logistic_validation_predictions.csv` (90 IDs únicos, sin predicciones ausentes).

### Tiempo real

| Métrica | Ejecución 1 | Ejecución 2 (reproducibilidad) |
|---|---:|---:|
| Entrenamiento (incluye embeddings de train) | 48,42 s | 44,92 s |
| Predicción | 0,0340 s/ticket | 0,0261 s/ticket |
| Predicciones válidas | 90/90 (100 %) | 90/90 (100 %) |

Las dos ejecuciones produjeron el mismo SHA-256 en el CSV (`86DDF5A6AE274FF90FE3095EA514AF87FE4BCA187F92884B1100C2221D2B0BDC`), por lo que el resultado es reproducible con el modelo ya descargado.

### Métricas reales con `evaluate.py` (T-1.7)

| Campo | F1 macro exacto | F1 macro redondeado |
|---|---:|---:|
| product | 0,8522246031197438 | 0,85 |
| severity | 0,4234181615908775 | 0,42 |
| urgency | 0,36161757830762037 | 0,36 |
| frustration | 0,24444444444444444 | 0,24 |
| **Media de los cuatro campos** | **0,4704261968656715** | **0,47** |

| Idioma | F1 macro medio de los cuatro campos |
|---|---:|
| en | 0,394967076842697 |
| es | 0,661186974789916 |

Respuestas válidas según el evaluador: **100 %**. No faltó ninguna predicción y los 90 IDs coinciden con validation.

### Matrices de confusión (filas = real, columnas = predicho)

Producto:

| real \ predicho | Archive | Data Lakes | Documents | Backup | ILM |
|---|---:|---:|---:|---:|---:|
| Archive | 17 | 0 | 0 | 0 | 1 |
| Data Lakes | 3 | 15 | 0 | 0 | 0 |
| Documents | 8 | 1 | 9 | 0 | 0 |
| Backup | 0 | 0 | 0 | 18 | 0 |
| ILM | 0 | 0 | 0 | 0 | 18 |

Severidad:

| real \ predicho | low | medium | high |
|---|---:|---:|---:|
| low | 28 | 8 | 9 |
| medium | 19 | 7 | 10 |
| high | 2 | 0 | 7 |

Urgencia:

| real \ predicho | low | medium | high |
|---|---:|---:|---:|
| low | 43 | 10 | 10 |
| medium | 0 | 0 | 0 |
| high | 18 | 0 | 9 |

Frustración:

| real \ predicho | low | medium | high |
|---|---:|---:|---:|
| low | 44 | 9 | 1 |
| medium | 16 | 0 | 2 |
| high | 6 | 12 | 0 |

### Observaciones

- El F1 macro medio (0,47) supera al modelo de referencia (0,24) y se obtiene en 0,0340 s/ticket de predicción.
- `product` fue el mejor campo (0,85): `Backup` e `ILM` se clasificaron perfectamente; los errores principales fueron `Documents` → `Archive` (8) y `Data Lakes` → `Archive` (3).
- `severity` (0,42) y `urgency` (0,36) confunden sobre todo `low` con `medium`/`high`; en urgencia el modelo predijo `medium` 10 veces, todas sobre casos reales `low` (validation no contiene `medium`), y clasificó 18 tickets `high` como `low`.
- `frustration` fue el campo más débil (0,24): nunca predijo `high`; los casos `high` se repartieron entre `medium` (12) y `low` (6), y los `medium` se predijeron mayoritariamente como `low` (16).
- El resultado en español (0,66) fue mejor que en inglés (0,39) sobre estos 90 tickets; no se ha ajustado nada con validation.
- Esta sección registra el resultado de T-1.9; la comparativa formal de los cuatro enfoques corresponde a T-1.10.

### Limitaciones

- Una única partición de validation y una sola configuración del modelo; no se hizo búsqueda de hiperparámetros ni de modelo de embeddings.
- No se usó el test manual para entrenar, ajustar ni seleccionar, de acuerdo con D-7.
- Los tiempos incluyen la carga del modelo y dependen del equipo; la descarga inicial del modelo no se repite si ya está en caché.
- Las pruebas unitarias usan un embedder simulado y no descargan el modelo; las métricas de esta sección provienen de la ejecución real con `sentence-transformers`.

## T-1.9 — Optimización con validación cruzada interna (sin validation)

### Configuración del experimento

- Fecha: 07/12/2026.
- Objetivo: elegir `C` y `class_weight` para la regresión logística sin usar `validation.csv`; la evaluación final sobre validation queda pendiente.
- Dataset: `ml/data/processed/train.csv` (**360 tickets**). No se leyó `validation.csv` ni `test.csv`.
- Embeddings: mismo modelo multilingüe de la implementación base, calculados una sola vez sobre todo train.
- Validación cruzada: 5 folds con `StratifiedGroupKFold` (`shuffle=True`, `random_state=42`), agrupando por `seed_id` y estratificando cada campo por separado.
- Grid: `C ∈ {0,1; 0,5; 1,0; 2,0; 5,0}` × `class_weight ∈ {None, balanced}` (`max_iter=2000`, semilla 42).
- Selección: mayor F1 macro medio OOF, con guardrail para no degradar `product` más de 0,03 respecto a `C=1/balanced`. Las 10 configuraciones respetan el guardrail (suelo 0,8053; mínimo observado 0,8178).
- Salidas: `ml/data/processed/embeddings_logistic_cv_results.csv` y `ml/data/processed/embeddings_logistic_cv_predictions.csv` (predicciones OOF). No se sobrescribió ningún artefacto del baseline.

### Resultados OOF

`Media 3*` es la media de `severity`, `urgency` y `frustration`. `Δ media` es la diferencia frente a `C=1/balanced` bajo la misma CV.

| Configuración | product | severity | urgency | frustration | Media 4 | Δ media | Media 3* | en | es |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `C=0,1/none` | 0,8178 | 0,4516 | 0,2626 | 0,2626 | 0,4487 | -0,1637 | 0,3256 | 0,4448 | 0,4555 |
| `C=0,1/balanced` | 0,8453 | 0,5651 | 0,4724 | 0,4548 | 0,5844 | -0,0280 | 0,4974 | 0,5663 | 0,6092 |
| `C=0,5/none` | 0,8299 | 0,5543 | 0,4703 | 0,5095 | 0,5910 | -0,0214 | 0,5114 | 0,5587 | 0,6386 |
| `C=0,5/balanced` | 0,8361 | 0,5774 | 0,4950 | 0,5086 | 0,6043 | -0,0081 | 0,5270 | 0,5887 | 0,6221 |
| `C=1/none` | 0,8328 | 0,5628 | 0,5110 | 0,5335 | 0,6100 | -0,0024 | 0,5358 | 0,5876 | 0,6423 |
| `C=1/balanced` (baseline CV) | 0,8353 | 0,5782 | 0,5017 | 0,5343 | 0,6124 | 0,0000 | 0,5381 | 0,5920 | 0,6353 |
| `C=2/none` | 0,8346 | 0,5661 | 0,5121 | 0,5509 | 0,6159 | +0,0035 | 0,5430 | 0,5926 | 0,6483 |
| `C=2/balanced` | 0,8346 | 0,5777 | 0,5052 | 0,5515 | 0,6172 | +0,0048 | 0,5448 | 0,5939 | 0,6440 |
| `C=5/none` | 0,8370 | 0,5584 | 0,5158 | 0,5637 | 0,6187 | +0,0063 | 0,5460 | 0,5958 | 0,6510 |
| `C=5/balanced` | 0,8370 | 0,5663 | 0,5018 | 0,5745 | 0,6199 | +0,0075 | 0,5475 | 0,5941 | 0,6502 |

Referencia original de T-1.9 sobre validation (no directamente comparable con la tabla OOF): product 0,8522; severity 0,4234; urgency 0,3616; frustration 0,2444; media 0,4704. La comparación justa con la tabla es la fila `C=1/balanced` bajo la misma CV: media 0,6124.

### Mejor configuración

- **Mejor configuración global: `C=5/balanced`**, con media OOF 0,6199 y media de los tres campos objetivo 0,5475.
- Frente a `C=1/balanced` en la misma CV: product +0,0017, severity -0,0120, urgency +0,0001, frustration +0,0401, media +0,0075, media objetivo +0,0094, en +0,0021, es +0,0149.
- La mejora global viene sobre todo de `frustration`; `urgency` queda prácticamente igual y `severity` baja ligeramente. No se degrada `product`.
- Mejores configuraciones por campo: `product` = `C=0,1/balanced` (0,8453); `severity` = `C=1/balanced` (0,5782); `urgency` = `C=5/none` (0,5158); `frustration` = `C=5/balanced` (0,5745).
- Combinando esas cuatro elecciones por campo sobre las mismas predicciones OOF, la media sería 0,6284 (objetivo 0,5562; en 0,6095; es 0,6491). Es un cálculo derivado, no una configuración nueva reentrenada ni evaluada en validation.
- Recomendación: si se acepta una configuración por campo, llevar a evaluación final esa variante; si se exige una única configuración global, llevar `C=5/balanced`. En ambos casos la evaluación sobre validation sigue pendiente.

### Limitaciones

- La selección se hizo solo con train; no se usó validation para elegir hiperparámetros.
- La distribución de validation difiere de train: no hay `urgency=medium`, `severity=high` tiene solo 9 casos y el subconjunto español es pequeño y poco representativo. El rendimiento final puede cambiar, sobre todo en urgency.
- Las métricas OOF no son directamente comparables con las métricas originales de validation: distinto conjunto, distinta partición y todos los campos se predicen fuera de fold.
- Una sola semilla y 5 folds; no se hizo validación cruzada repetida ni búsqueda fuera del grid aprobado.
- No se probaron cambios de embeddings, preprocesamiento, calibración ni otros modelos; el alcance es únicamente `C` y `class_weight`.
- La variante por campo se deriva de predicciones OOF ya existentes; no se ha implementado todavía como configuración de evaluación final.

## T-1.9 — Evaluación final en validation: híbrido por campo vs global C=5/balanced

### Configuración evaluada

- Fecha: 07/12/2026.
- La configuración híbrida se eligió antes de mirar validation, usando solo las métricas OOF de la sección anterior.
- Evaluación final ejecutada **una sola vez**, sin reentrenar ni reajustar después de ver validation.
- Mismo modelo de embeddings, mismo `train.csv` (360), mismo `validation.csv` (90) y mismo evaluador de T-1.7.
- No se usó el test manual.
- Configuración híbrida:
  - `product`: `C=0,1`, `class_weight="balanced"`.
  - `severity`: `C=1,0`, `class_weight="balanced"`.
  - `urgency`: `C=5,0`, `class_weight=None`.
  - `frustration`: `C=5,0`, `class_weight="balanced"`.
- Comparador solicitado: configuración global `C=5/balanced` en los cuatro campos.
- Predicciones nuevas:
  - `ml/data/processed/embeddings_logistic_hybrid_validation_predictions.csv`.
  - `ml/data/processed/embeddings_logistic_global_c5_balanced_validation_predictions.csv`.
- Baseline y resultados de CV conservados; sus hashes no cambiaron.

### Métricas por campo, media e idioma

| Enfoque | product | severity | urgency | frustration | Media | Δ media vs baseline | en | es | Válidas |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline original T-1.9 | 0,8522 | 0,4234 | 0,3616 | 0,2444 | 0,4704 | — | 0,3950 | 0,6612 | 100 % |
| Híbrido por campo | 0,8192 | 0,4234 | 0,3548 | 0,2552 | 0,4631 | -0,0073 | 0,3954 | 0,6103 | 100 % |
| Global `C=5/balanced` | 0,8605 | 0,4557 | 0,3676 | 0,2552 | 0,4847 | +0,0143 | 0,4030 | 0,6609 | 100 % |

### Comparación

- **El híbrido no mejora el resultado en validation.** Su media es 0,4631, inferior al baseline original (0,4704) y al global `C=5/balanced` (0,4847).
- Frente al baseline, el híbrido solo mejora `frustration` (+0,0108); `severity` queda igual, `product` cae -0,0331 y `urgency` cae -0,0068. En español baja -0,0509 y en inglés queda prácticamente igual (+0,0005).
- La mejora OOF de frustration no compensó la pérdida de product y urgency. La ganancia de CV no se transfirió a validation.
- El global `C=5/balanced` supera al híbrido en product (+0,0414), severity (+0,0322) y urgency (+0,0128), y empata en frustration. Su media es +0,0216 superior a la del híbrido.
- El global `C=5/balanced` también supera al baseline original en los cuatro campos y en la media (+0,0143), aunque esta comparación no lo convierte automáticamente en la configuración seleccionada: el híbrido fue el candidato elegido por CV y cambiar la decisión después de ver validation sería una selección post-hoc.
- `severity` del híbrido es idéntica al baseline porque usa la misma configuración (`C=1/balanced`). `frustration` es idéntica al global porque ambos usan `C=5/balanced`. La diferencia entre híbrido y global está en product y urgency.

### Matrices de confusión del híbrido (filas = real, columnas = predicho)

Producto:

| real \ predicho | Archive | Data Lakes | Documents | Backup | ILM |
|---|---:|---:|---:|---:|---:|
| Archive | 15 | 1 | 0 | 0 | 2 |
| Data Lakes | 4 | 14 | 0 | 0 | 0 |
| Documents | 7 | 2 | 9 | 0 | 0 |
| Backup | 0 | 0 | 0 | 18 | 0 |
| ILM | 0 | 0 | 0 | 0 | 18 |

Severidad:

| real \ predicho | low | medium | high |
|---|---:|---:|---:|
| low | 28 | 8 | 9 |
| medium | 19 | 7 | 10 |
| high | 2 | 0 | 7 |

Urgencia:

| real \ predicho | low | medium | high |
|---|---:|---:|---:|
| low | 60 | 1 | 2 |
| medium | 0 | 0 | 0 |
| high | 23 | 0 | 4 |

Frustración:

| real \ predicho | low | medium | high |
|---|---:|---:|---:|
| low | 49 | 4 | 1 |
| medium | 18 | 0 | 0 |
| high | 7 | 11 | 0 |

### Matrices de confusión del global C=5/balanced (filas = real, columnas = predicho)

Producto:

| real \ predicho | Archive | Data Lakes | Documents | Backup | ILM |
|---|---:|---:|---:|---:|---:|
| Archive | 16 | 0 | 0 | 0 | 2 |
| Data Lakes | 1 | 17 | 0 | 0 | 0 |
| Documents | 8 | 1 | 9 | 0 | 0 |
| Backup | 0 | 0 | 0 | 18 | 0 |
| ILM | 0 | 0 | 0 | 0 | 18 |

Severidad:

| real \ predicho | low | medium | high |
|---|---:|---:|---:|
| low | 28 | 8 | 9 |
| medium | 19 | 8 | 9 |
| high | 1 | 0 | 8 |

Urgencia:

| real \ predicho | low | medium | high |
|---|---:|---:|---:|
| low | 51 | 5 | 7 |
| medium | 0 | 0 | 0 |
| high | 20 | 0 | 7 |

Frustración:

| real \ predicho | low | medium | high |
|---|---:|---:|---:|
| low | 49 | 4 | 1 |
| medium | 18 | 0 | 0 |
| high | 7 | 11 | 0 |

### Limitaciones

- Validation tiene solo 90 tickets y una única partición; no hay intervalos de confianza ni prueba de significación estadística.
- No contiene ningún caso `urgency=medium`: el modelo predice esa clase en 1 caso del híbrido (desde `low`) y 5 del global, pero no puede acertarla.
- `severity=high` tiene solo 9 casos y `frustration=medium/high` 18 cada uno; los F1 por clase son sensibles a pocos errores.
- El español son solo 18 tickets y su composición no representa todo el dominio; las diferencias por idioma deben interpretarse con cautela.
- La comparación global vs híbrido usa validation, pero la selección inicial se hizo por CV. Cambiar ahora al global porque gana en validation sería usar validation para seleccionar; requiere una decisión metodológica explícita y, preferiblemente, confirmación en un conjunto no usado.
- No se probó calibración, umbrales por clase, otros embeddings ni el test manual.
- La evaluación final se ejecutó una sola vez para ambos candidatos; no se hizo una segunda pasada ni ajuste posterior.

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
- Temperatura del cliente en esta ejecución: `0.9` (valor por defecto de `OllamaClient`).

> **Control de temperatura (T-1.15).** Todos los resultados históricos de Qwen registrados en esta sección se obtuvieron con `temperature=0.9`. El cliente ahora permite fijar `temperature` por llamada: la **clasificación de tickets** usa `temperature=0` (determinista) y la **generación de variaciones** conserva `0.9`. Los CSV de Qwen no se sobrescriben: una nueva evaluación de clasificación con `temperature=0` se guardará en un archivo de salida distinto.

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

## T-1.15 — Ajuste de temperatura y evaluación final de Qwen (`temperature=0`)

### Motivación y cambio de código

Ollama clasificaba con `temperature=0.9` (mismo valor que la generación de variaciones), mientras que Groq clasificaba con `0`. Para que la comparativa fuera justa y reproducible se pasó la temperatura como parámetro del cliente:

- `ml/src/llm_client.py`: `generate(prompt, *, temperature=None)` en el `Protocol` y en ambos clientes. Ollama usa `0.9` por defecto (generación), Groq `0` por defecto (clasificación). Las llamadas existentes `generate(prompt)` siguen funcionando.
- `ml/src/llm_classify.py`: la clasificación de tickets pasa `temperature=0` explícitamente.
- `ml/src/generate_data.py`: la generación de variaciones conserva `temperature=0.9` (valor por defecto de Ollama); no se tocó.
- Se añadió un guardado incremental opt-in (`--resume` + `PredictionCheckpoint`) que escribe el CSV de forma atómica tras cada ticket y omite IDs ya guardados, para proteger ejecuciones largas sin duplicar ni reejecutar tickets. No altera predicciones, prompt, etiquetas ni modelo.

### Configuración utilizada

- Fecha: 08/12/2026.
- Proveedor: Ollama local (`http://localhost:11434`), sin nube.
- Modelo: `qwen2.5:3b`, verificado con `--check-model`.
- **Temperatura: `0`** (clasificación).
- Entrada: `ml/data/processed/validation.csv`, **90 tickets** (los mismos que Qwen 0.9, Llama y Groq).
- Prompt y etiquetas sin cambios: `ml/prompts/classify_ticket.txt`, `config/labels.json`.
- `--max-attempts 2`.
- Salida (nueva, sin sobrescribir históricos): `ml/data/processed/llm_local_qwen2.5-3b_temp0_predictions.csv`.
- Adaptador para `evaluate.py`: `ml/data/processed/llm_local_qwen2.5-3b_temp0_predictions_eval.csv`.

### Respuestas, errores y tiempo

| Métrica | Resultado |
|---|---:|
| Tickets procesados | 90 |
| Predicciones en el CSV | 90 (IDs únicos, en el orden de `validation.csv`) |
| Respuestas válidas | 90 (100%) |
| Respuestas inválidas | 0 |
| Reintentos | 0 |
| Errores JSON | 0 |
| Errores de etiquetas | 0 |
| Errores LLM | 0 |
| Tiempo medio por ticket | 24,05 s |
| Tiempo total (suma por ticket) | 2.164,2 s (~36,1 min) |

### Métricas reales con `evaluate.py` (T-1.7)

| Campo | F1 macro |
|---|---:|
| product | 0,859 |
| severity | 0,380 |
| urgency | 0,529 |
| frustration | 0,479 |
| **Media de los cuatro campos** | **0,562** |

| Idioma | F1 macro medio de los cuatro campos |
|---|---:|
| en | 0,584 |
| es | 0,505 |

Porcentaje de respuestas válidas según `evaluate.py`: **100%**. No hubo predicciones ausentes ni inválidas.

### Comparación Qwen 0.9 · Qwen 0 · Groq 0 (mismos 90 tickets)

| Métrica | Qwen 2.5 3B `temp=0.9` | Qwen 2.5 3B `temp=0` | Groq `gpt-oss-20b` `temp=0` |
|---|---:|---:|---:|
| F1 product | 0,84 | 0,859 | **0,88** |
| F1 severity | 0,40 | 0,380 | **0,59** |
| F1 urgency | 0,52 | 0,529 | **0,59** |
| F1 frustration | 0,53 | 0,479 | 0,39 |
| **F1 macro medio** | 0,57 | 0,562 | **0,61** |
| F1 medio EN / ES | 0,54 / 0,46 | 0,584 / 0,505 | **0,58 / 0,54** |
| Respuestas válidas finales | 100% | 100% | 100% |
| Tiempo medio / ticket | 28,93 s | 24,05 s | **4,22 s** |
| Tiempo total (90) | 2.605,6 s (43,4 min) | 2.164,2 s (~36,1 min) | **379,7 s** (6,33 min, con 429/backoff) |
| Dependencia externa | No (Ollama local) | No (Ollama local) | Sí (API Groq + cuota/rate limits) |

### Diferencia Qwen 0 vs Qwen 0.9

- F1 macro medio: **0,562 frente a 0,57 → −0,008** (dentro de la variabilidad de una única ejecución por modelo).
- Por campo: product +0,019, urgency +0,009; severity −0,020, frustration −0,051.
- Por idioma: EN +0,044 y ES +0,045 (ligera mejora en ambas).
- Velocidad: 24,05 s/ticket frente a 28,93 s/ticket (~17% más rápido en esta corrida; el tiempo local varía con la carga de la máquina).
- La temperatura `0` no degrada el F1 medio de forma significativa y aporta **reproducibilidad** (menos varianza entre ejecuciones).

### Diferencia Qwen 0 vs Groq 0

- F1 macro medio: **0,562 frente a 0,61 → −0,048 a favor de Groq**.
- Por campo: Groq gana en product (−0,021), severity (−0,210) y urgency (−0,061); Qwen 0 gana en frustration (+0,089).
- Por idioma: EN prácticamente empatados (0,584 vs 0,58); ES gana Groq (0,505 vs 0,54).
- Velocidad: **Groq es ~5,7× más rápido** (4,22 s/ticket y 6,33 min total frente a 24,05 s/ticket y ~36,1 min).

### Conclusión T-1.15 (temperature=0)

- Con la misma `temperature=0`, la comparación Qwen vs Groq es justa y reproducible.
- **Groq `gpt-oss-20b` mantiene mejor F1 macro medio (0,61) y es claramente más rápido**, sobre todo por `severity` y `urgency`; su punto débil sigue siendo `frustration` (0,39).
- **Qwen 2.5 3B `temperature=0`** ofrece el mejor `frustration` (0,479), ejecución local sin dependencia de cuota y un F1 medio (0,562) muy cercano al de su versión `0.9` (0,57), ahora con resultados más reproducibles.
- Recomendación sin cambios respecto a T-1.16: Groq como mejor candidato por calidad media y velocidad; Qwen local como fallback por disponibilidad/coste.
- Limitaciones: una ejecución por configuración en `validation.csv` (sin test manual); la mejora de reproducibilidad es conceptual (temperatura 0) y no se midió varianza entre repeticiones.

## T-1.10 — Comparativa de los cuatro enfoques (validation)

Generada con `uv run python -m ml.src.compare`, que evalúa las predicciones ya guardadas de cada enfoque con `evaluate.py` (T-1.7), sin volver a ejecutar los modelos y sin leer el test manual (D-7). Las métricas y los metadatos (fecha, commit y huella sha256 de cada archivo de entrada) se guardan en `ml/results/comparison_validation.json`, que usará el frontend para las gráficas.

| Enfoque | Tipo | F1 product | F1 severity | F1 urgency | F1 frustration | **F1 medio** | F1 en | F1 es | Válidas | s/ticket |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-oss-20b (Groq) | LLM en la nube | 0,88 | 0,59 | 0,59 | 0,39 | **0,61** | 0,58 | 0,54 | 100 % | 4,2 |
| qwen2.5:3b | LLM local | 0,86 | 0,38 | 0,53 | 0,48 | **0,56** | 0,58 | 0,50 | 100 % | 24,0 |
| llama3.2:3b | LLM local | 0,69 | 0,48 | 0,31 | 0,58 | **0,51** | 0,44 | 0,42 | 100 % | 23,9 |
| Embeddings + Regresión Logística (híbrido) | ML clásico | 0,82 | 0,42 | 0,35 | 0,26 | **0,46** | 0,40 | 0,61 | 100 % | 0,034 |
| TF-IDF + Regresión Logística | ML clásico | 0,54 | 0,22 | 0,30 | 0,28 | **0,33** | 0,37 | 0,26 | 100 % | 0,0002 |
| Modelo de referencia | Referencia | 0,07 | 0,22 | 0,41 | 0,25 | **0,24** | 0,29 | 0,17 | 100 % | 0,0000 |

### Notas

- Qwen: se usa la ejecución con `temperature=0` (sección anterior), la misma temperatura que Groq, para que la comparación sea justa y reproducible.
- Llama: se mantiene la ejecución con `temperature=0,9`; no se repitió con `0` porque Qwen es el candidato local.
- Embeddings: se usa la configuración híbrida, elegida por validación cruzada en T-1.9. Elegir otra después de ver validation sería una selección a posteriori.
- Segundos por ticket: en los LLM, media de `elapsed_seconds` de cada ejecución (en Groq incluye las esperas por el límite de uso); en el ML clásico, el tiempo de predicción medido en T-1.8 y T-1.9.

### Observaciones

- Los LLM aciertan más en severidad, urgencia y frustración, que dependen del tono y del contexto.
- El ML clásico es miles de veces más rápido. En producto, los embeddings (0,82) se acercan a los LLM.
- Groq ofrece el mejor equilibrio: el mayor F1 medio y el LLM más rápido. Qwen es la mejor alternativa local, sin enviar datos fuera.
- Con 90 tickets y una sola ejecución por modelo, las diferencias pequeñas de F1 (por ejemplo, 0,61 frente a 0,56) pueden deberse al azar. Las diferencias de tiempo sí son claras.

### Decisión (D-20)

- **Enfoque por defecto: Groq `openai/gpt-oss-20b`** (LLM en la nube). Es el de mayor F1 medio en validation (0,61) y el LLM más rápido (4,2 s/ticket). Además, en la versión desplegada no hay Ollama.
- **Alternativa local: `qwen2.5:3b`** con Ollama, para cuando los tickets no puedan salir de la empresa.
- La elección se hizo con validation. El test manual se usó después, una sola vez, para medir el elegido y la alternativa local (D-7).

### Test manual (40 tickets, escritos a mano)

Medido con `uv run --env-file .env python -m ml.src.manual_test_llm --provider <proveedor> --model <modelo>`, que reutiliza el clasificador de T-1.15 (mismo prompt, `temperature=0` y validación de las respuestas) y el evaluador de T-1.7. No se cambió nada después de ver los resultados.

| Modelo | F1 product | F1 severity | F1 urgency | F1 frustration | **F1 medio** | F1 en | F1 es | Válidas | s/ticket |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-oss-20b (Groq) | 0,84 | 0,73 | 0,77 | 0,64 | **0,75** | 0,71 | 0,77 | 100 % | 5,1 |
| qwen2.5:3b (local) | 0,67 | 0,28 | 0,37 | 0,65 | **0,49** | 0,55 | 0,41 | 100 % | 14,8 |

- Predicciones: `ml/data/processed/llm_gpt-oss-20b_manual_test_predictions(_eval).csv` y `ml/data/processed/llm_qwen2.5-3b_manual_test_predictions(_eval).csv`.
- Groq: 36 reintentos por el límite de uso del plan gratuito (error 429); el tiempo por ticket incluye esas esperas.
- Qwen se ejecutó en otro portátil que en validation (14,8 s/ticket frente a 24,0): el tiempo local depende del equipo.

### Observaciones del test manual

- **Groq confirma la decisión:** 0,75 de F1 medio, por encima del objetivo de 0,70 fijado con esta medición (§1.5 de la spec).
- **Groq sube respecto a validation** (0,61 → 0,75), sobre todo en severidad, urgencia y frustración. La explicación más probable está en los datos: el test manual se etiquetó a mano con la guía, mientras que las variaciones de validation heredan las etiquetas de su semilla aunque el LLM cambie el tono al reescribirlas. Con 40 tickets, además, unos pocos aciertos mueven bastante el F1.
- **Qwen baja respecto a validation** (0,56 → 0,49), sobre todo en severidad (0,28), urgencia (0,37) y en español (0,41). Como alternativa local, cumple su función de no enviar datos fuera, pero con una pérdida clara de acierto.
- Las dos respuestas válidas al 100 %: el prompt y la validación de T-1.15 funcionan también con tickets escritos a mano.

## T-2.4 · Métricas por valor y matrices de confusión

`compare.py` guarda ahora en `ml/results/comparison_validation.json`, para cada enfoque:
- `per_class`: precisión, recall, F1 y número de tickets (support) de cada valor de cada campo.
- `confusion`: la matriz de confusión de cada campo (`labels` y `matrix`; fila = valor real, columna = valor predicho).

Son los datos del panel de calidad del modelo (pestaña Model quality).

### Lo que muestran para Groq (validation)
- **Producto:** Documents es el más difícil (F1 0,72): 5 tickets de Documents se clasifican como Data Lakes y 4 de Backup como Documents.
- **Frustración:** de 18 tickets con frustración alta, Groq solo detecta 1 (recall 0,06). Casi siempre responde "low".

### Validation no tiene urgencia "medium"
La división train/validation va por semillas (cada semilla con sus 8 variaciones queda entera en un lado, para no filtrar tickets casi iguales). Solo 7 de las 50 semillas tienen urgencia media y las 7 quedaron en train, así que validation tiene 0 tickets con urgencia media (train: 63; test manual: 6).

El F1 macro de urgencia promedia los tres valores, y "medium" cuenta como 0 en todos los modelos. Recalculado sin esa clase vacía:

| Enfoque | F1 medio (oficial) | F1 medio sin la clase vacía |
|---|---:|---:|
| gpt-oss-20b (Groq) | 0,61 | 0,69 |
| qwen2.5:3b | 0,56 | 0,63 |
| llama3.2:3b | 0,51 | 0,55 |
| Embeddings + Regresión Logística | 0,46 | 0,51 |
| TF-IDF + Regresión Logística | 0,33 | 0,37 |

**El orden de los enfoques no cambia** y la decisión D-20 se mantiene. Los números oficiales se quedan como están (mismo método para todos, según la spec). El test manual sí incluye urgencia media, así que su resultado (Groq 0,75) no está afectado. Mejora para el futuro: dividir por semillas equilibrando también la urgencia, o escribir más semillas con urgencia media.
