"""Mide un LLM sobre el test manual (T-1.10).

Uso (desde la raíz del repositorio, con el `.env` cargado):
    uv run --env-file .env python -m ml.src.manual_test_llm --provider groq --model openai/gpt-oss-20b
    uv run --env-file .env python -m ml.src.manual_test_llm --provider ollama --model qwen2.5:3b

El test manual es el examen final (D-7): se usa una sola vez por modelo
elegido, nunca para ajustar prompts ni configuraciones. Reutiliza el
clasificador de T-1.15 (mismo prompt, temperatura 0 y validación) y el
evaluador de T-1.7. Guarda en `ml/data/processed/`:
- `llm_<modelo>_manual_test_predictions.csv`: respuestas, tiempos y errores;
- `llm_<modelo>_manual_test_predictions_eval.csv`: `id` y los cuatro campos.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

import pandas as pd

from ml.src.evaluate import FIELDS, align_by_id, load_test, print_report
from ml.src.llm_classify import (
    ClassificationError,
    load_prompt_template,
    run_classification,
    write_predictions,
)
from ml.src.llm_client import LLMError, create_client
from ml.src.validate import load_labels, read_csv

PROCESSED = Path("ml/data/processed")


def model_slug(model: str) -> str:
    """Nombre de archivo a partir del modelo: `openai/gpt-oss-20b` → `gpt-oss-20b`."""
    name = model.split("/")[-1]
    return re.sub(r"[^A-Za-z0-9.-]+", "-", name).strip("-")


def output_paths(model: str) -> tuple[Path, Path]:
    """CSV de la ejecución y CSV para `evaluate.py`."""
    base = f"llm_{model_slug(model)}_manual_test_predictions"
    return PROCESSED / f"{base}.csv", PROCESSED / f"{base}_eval.csv"


def to_eval_frame(run: pd.DataFrame) -> pd.DataFrame:
    """`id` y los cuatro campos, quitando el prefijo `pred_` de la ejecución."""
    return run[["id", *[f"pred_{field}" for field in FIELDS]]].rename(
        columns={f"pred_{field}": field for field in FIELDS}
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", required=True, help="ollama o groq")
    parser.add_argument("--model", required=True, help="por ejemplo, qwen2.5:3b")
    args = parser.parse_args(argv)

    # El cliente de T-1.15 lee el modelo de LLM_MODEL.
    os.environ["LLM_MODEL"] = args.model
    run_path, eval_path = output_paths(args.model)
    tickets = load_test()

    try:
        client = create_client(args.provider)
        check_model = getattr(client, "check_model", None)
        if check_model is not None:
            check_model()
        predictions, report = run_classification(
            client, tickets, load_prompt_template(), load_labels()
        )
    except (ClassificationError, LLMError, ValueError) as exc:
        print(f"Error en la clasificación: {exc}", file=sys.stderr)
        return 1

    write_predictions(predictions, run_path)
    run = read_csv(run_path)
    to_eval_frame(run).to_csv(eval_path, index=False, encoding="utf-8")

    pred, missing = align_by_id(tickets, to_eval_frame(run))
    if missing:
        print(f"AVISO: faltan {len(missing)} predicciones (cuentan como error)")
    seconds = run["elapsed_seconds"].astype(float).mean()
    print(f"Predicciones en {run_path} y {eval_path}")
    print(f"Válidas: {report.valid}/{report.total} · reintentos: {report.retries}")
    print_report(f"{args.model} · test manual", tickets, pred, seconds)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
