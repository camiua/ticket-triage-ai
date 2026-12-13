"""Métricas de calidad de los modelos para el panel (T-2.4, Contrato C).

Lee las comparativas que genera `ml/src/compare.py`: validation (elección del
modelo) y test manual (medición final, D-7). El backend no calcula nada: solo
entrega los JSON, para que el panel muestre los mismos números que
`ml/experiments.md`.
"""

from __future__ import annotations

import json
from pathlib import Path

from ..config import METRICS_MANUAL_TEST_PATH, METRICS_VALIDATION_PATH


class MetricsUnavailableError(RuntimeError):
    """Falta alguna comparativa o no se puede leer."""


def _read(path: Path) -> dict:
    try:
        with path.open(encoding="utf-8") as metrics_file:
            return json.load(metrics_file)
    except (OSError, json.JSONDecodeError) as exc:
        raise MetricsUnavailableError(f"No se pudo leer {path.name}") from exc


def load_metrics() -> dict:
    """Devuelve las dos comparativas juntas."""

    return {
        "validation": _read(METRICS_VALIDATION_PATH),
        "manual_test": _read(METRICS_MANUAL_TEST_PATH),
    }
