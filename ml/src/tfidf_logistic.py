"""Enfoque 1: TF-IDF + Regresión Logística (T-1.8).

Uso (desde la raíz del repositorio):
    uv run python -m ml.src.tfidf_logistic

Convierte cada ticket en un vector TF-IDF y entrena cuatro clasificadores,
uno por campo, con Regresión Logística. Escribe un CSV con `id` y los cuatro
campos para que lo evalúe `evaluate.py` (T-1.7). No lee el test manual.

Usa la misma estructura y los mismos ajustes de la Regresión Logística que
`embeddings_logistic.py` (T-1.9): así la comparativa (T-1.10) es justa.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from ml.src.embeddings_logistic import build_texts, predictions_for_evaluate
from ml.src.evaluate import FIELDS, print_report, timed_predict
from ml.src.validate import read_csv

RANDOM_SEED = 42

DEFAULT_TRAIN = Path("ml/data/processed/train.csv")
DEFAULT_INPUT = Path("ml/data/processed/validation.csv")
DEFAULT_OUTPUT = Path("ml/data/processed/tfidf_logistic_validation_predictions.csv")


def build_vectorizer() -> TfidfVectorizer:
    """TF-IDF con palabras sueltas y parejas de palabras (bigramas)."""
    return TfidfVectorizer(
        lowercase=True,
        ngram_range=(1, 2),
        sublinear_tf=True,
    )


class TfidfLogisticClassifier:
    """TF-IDF + una Regresión Logística independiente por campo."""

    def __init__(self, random_seed: int = RANDOM_SEED) -> None:
        self.random_seed = random_seed
        self.vectorizer: TfidfVectorizer | None = None
        self.classifiers: dict[str, LogisticRegression] = {}

    def fit(self, train: pd.DataFrame) -> TfidfLogisticClassifier:
        """Aprende el vocabulario y ajusta los cuatro clasificadores."""
        self.vectorizer = build_vectorizer()
        vectors = self.vectorizer.fit_transform(build_texts(train))
        self.classifiers = {
            field: LogisticRegression(
                max_iter=2000,
                random_state=self.random_seed,
                class_weight="balanced",
            ).fit(vectors, train[field])
            for field in FIELDS
        }
        return self

    def predict(self, tickets: pd.DataFrame) -> pd.DataFrame:
        """Predice los cuatro campos manteniendo el índice de las entradas."""
        if self.vectorizer is None or not self.classifiers:
            raise RuntimeError("El clasificador debe entrenarse antes de predecir")

        # transform (no fit_transform): usa solo el vocabulario de train.
        vectors = self.vectorizer.transform(build_texts(tickets))
        return pd.DataFrame(
            {
                field: [str(value) for value in classifier.predict(vectors)]
                for field, classifier in self.classifiers.items()
            },
            index=tickets.index,
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, default=DEFAULT_TRAIN)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)

    train = read_csv(args.train)
    tickets = read_csv(args.input)

    classifier = TfidfLogisticClassifier()
    training_start = time.perf_counter()
    classifier.fit(train)
    training_seconds = time.perf_counter() - training_start

    predictions, seconds_per_ticket = timed_predict(classifier.predict, tickets)
    output = predictions_for_evaluate(tickets, predictions)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(args.output, index=False, encoding="utf-8")

    print(f"Vocabulario TF-IDF: {len(classifier.vectorizer.vocabulary_)} términos")
    print(f"Entrenamiento: {training_seconds:.2f} s")
    print(f"Predicciones para evaluate.py en {args.output}: {len(output)}")
    print_report(
        f"TF-IDF + Regresión Logística · {args.input.name}",
        tickets,
        predictions,
        seconds_per_ticket,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
