"""Clasificador TF-IDF + Regresión Logística del backend.

Reutiliza `ml/src/tfidf_logistic.py` y la misma configuración de la comparativa
de ML. El modelo se ajusta una sola vez con `ml/data/processed/train.csv` y se
mantiene en memoria; no se entrena en cada petición ni se tocan experimentos.
"""

from __future__ import annotations

import pandas as pd

from ..config import Settings
from ._mlpath import ensure_ml_importable
from .errors import ClassifierExecutionError
from .types import ClassificationResult


class TfidfClassifier:
    """Clasificador TF-IDF + Regresión Logística (4 campos)."""

    def __init__(self, settings: Settings) -> None:
        ensure_ml_importable()

        from ml.src.tfidf_logistic import TfidfLogisticClassifier
        from ml.src.validate import read_csv

        train = read_csv(settings.tfidf_train_path)
        self._predictor = TfidfLogisticClassifier().fit(train)

    def classify(self, subject: str, description: str) -> ClassificationResult:
        """Clasifica un ticket y devuelve los cuatro campos del Contrato C."""

        tickets = pd.DataFrame({"subject": [subject], "description": [description]})
        try:
            row = self._predictor.predict(tickets).iloc[0]
        except Exception as exc:
            raise ClassifierExecutionError(
                "El clasificador TF-IDF no pudo clasificar el ticket."
            ) from exc

        return ClassificationResult(
            product=str(row["product"]),
            severity=str(row["severity"]),
            urgency=str(row["urgency"]),
            frustration=str(row["frustration"]),
        )
