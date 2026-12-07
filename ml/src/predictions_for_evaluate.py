"""Adapta las predicciones de T-1.15 al formato que consume T-1.7.

`llm_classify.py` guarda  los campos como `pred_product`, `pred_severity`,
`pred_urgency` y `pred_frustration`. `evaluate.py --predictions` espera `id`
y los cuatro campos sin prefijo. Este adaptador solo renombra esas columnas,
sin rellenar predicciones inválidas ni modificar sus valores.

Uso (desde la raíz del repositorio):
    uv run python -m ml.src.predictions_for_evaluate
    uv run python -m ml.src.predictions_for_evaluate \
        --input ml/data/processed/llm_local_predictions.csv \
        --output ml/data/processed/llm_local_predictions_eval.csv
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from ml.src.evaluate import FIELDS
from ml.src.llm_classify import DEFAULT_OUTPUT
from ml.src.validate import read_csv

DEFAULT_EVAL_OUTPUT = Path("ml/data/processed/llm_local_predictions_eval.csv")


class AdapterError(Exception):
    """El CSV de predicciones no tiene las columnas esperadas."""


def to_evaluate_format(predictions: pd.DataFrame) -> pd.DataFrame:
    """Devuelve `id` y los cuatro campos, copiando tal cual las predicciones."""
    required = ["id", *(f"pred_{field}" for field in FIELDS)]
    missing = [column for column in required if column not in predictions.columns]
    if missing:
        raise AdapterError(f"Faltan columnas en las predicciones: {', '.join(missing)}")

    adapted = predictions[["id", *(f"pred_{field}" for field in FIELDS)]].copy()
    adapted.columns = ["id", *FIELDS]
    return adapted


def main(argv: list[str] | None = None) -> int:
    """Convierte un CSV de T-1.15 en uno compatible con `evaluate.py`."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_EVAL_OUTPUT)
    args = parser.parse_args(argv)

    try:
        predictions = read_csv(args.input)
        adapted = to_evaluate_format(predictions)
    except (OSError, AdapterError) as exc:
        print(f"Error al adaptar las predicciones: {exc}", file=sys.stderr)
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    adapted.to_csv(args.output, index=False, encoding="utf-8")
    print(f"Predicciones adaptadas para evaluate.py en {args.output}: {len(adapted)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
