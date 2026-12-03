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
