"""Enfoque 2: embeddings multilingües + Regresión Logística (T-1.9).

Uso (desde la raíz del repositorio):
    uv run python -m ml.src.embeddings_logistic

Entrena cuatro clasificadores, uno por campo, usando embeddings del modelo
multilingüe D-9 y Regresión Logística. Escribe un CSV con `id` y los cuatro
campos para que lo evalúe `evaluate.py` (T-1.7). No lee el test manual.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path
from typing import Any, Protocol

import pandas as pd
from sklearn.linear_model import LogisticRegression

from ml.src.evaluate import FIELDS, print_report, timed_predict
from ml.src.validate import read_csv

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
RANDOM_SEED = 42
BATCH_SIZE = 32

DEFAULT_TRAIN = Path("ml/data/processed/train.csv")
DEFAULT_INPUT = Path("ml/data/processed/validation.csv")
DEFAULT_OUTPUT = Path(
    "ml/data/processed/embeddings_logistic_validation_predictions.csv"
)


class Embedder(Protocol):
    """Interfaz mínima de un modelo de embeddings."""

    def encode(self, sentences: list[str], **kwargs: Any) -> Any: ...


def build_texts(tickets: pd.DataFrame) -> list[str]:
    """Une asunto y descripción en el texto que se vectoriza."""
    subjects = tickets["subject"].str.strip()
    descriptions = tickets["description"].str.strip()
    return (subjects + "\n" + descriptions).tolist()


def load_embedder(model_name: str = MODEL_NAME) -> Embedder:
    """Carga el modelo multilingüe en CPU para que el resultado sea reproducible."""
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name, device="cpu")


def embed_texts(embedder: Embedder, texts: list[str]) -> Any:
    """Genera embeddings normalizados, sin barra de progreso en la CLI."""
    return embedder.encode(
        texts,
        batch_size=BATCH_SIZE,
        normalize_embeddings=True,
        show_progress_bar=False,
    )


class EmbeddingLogisticClassifier:
    """Embeddings + una Regresión Logística independiente por campo."""

    def __init__(
        self,
        embedder: Embedder | None = None,
        model_name: str = MODEL_NAME,
        random_seed: int = RANDOM_SEED,
    ) -> None:
        self.embedder = embedder
        self.model_name = model_name
        self.random_seed = random_seed
        self.classifiers: dict[str, LogisticRegression] = {}

    def _get_embedder(self) -> Embedder:
        if self.embedder is None:
            self.embedder = load_embedder(self.model_name)
        return self.embedder

    def fit(self, train: pd.DataFrame) -> EmbeddingLogisticClassifier:
        """Ajusta los cuatro clasificadores sobre el mismo conjunto de embeddings."""
        embeddings = embed_texts(self._get_embedder(), build_texts(train))
        self.classifiers = {
            field: LogisticRegression(
                max_iter=2000,
                random_state=self.random_seed,
                class_weight="balanced",
            ).fit(embeddings, train[field])
            for field in FIELDS
        }
        return self

    def predict(self, tickets: pd.DataFrame) -> pd.DataFrame:
        """Predice los cuatro campos manteniendo el índice de las entradas."""
        if not self.classifiers:
            raise RuntimeError("El clasificador debe entrenarse antes de predecir")

        embeddings = embed_texts(self._get_embedder(), build_texts(tickets))
        return pd.DataFrame(
            {
                field: [str(value) for value in classifier.predict(embeddings)]
                for field, classifier in self.classifiers.items()
            },
            index=tickets.index,
        )


def predictions_for_evaluate(
    tickets: pd.DataFrame, predictions: pd.DataFrame
) -> pd.DataFrame:
    """Añade `id` para que el CSV lo pueda consumir `evaluate.py --predictions`."""
    return pd.concat(
        [
            tickets[["id"]].reset_index(drop=True),
            predictions.reset_index(drop=True),
        ],
        axis=1,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-name", default=MODEL_NAME)
    parser.add_argument("--train", type=Path, default=DEFAULT_TRAIN)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)

    train = read_csv(args.train)
    tickets = read_csv(args.input)

    classifier = EmbeddingLogisticClassifier(model_name=args.model_name)
    training_start = time.perf_counter()
    classifier.fit(train)
    training_seconds = time.perf_counter() - training_start

    predictions, seconds_per_ticket = timed_predict(classifier.predict, tickets)
    output = predictions_for_evaluate(tickets, predictions)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(args.output, index=False, encoding="utf-8")

    print(f"Modelo: {args.model_name}")
    print(f"Entrenamiento: {training_seconds:.2f} s")
    print(f"Predicciones para evaluate.py en {args.output}: {len(output)}")
    print_report(
        f"embeddings + Regresión Logística · {args.input.name}",
        tickets,
        predictions,
        seconds_per_ticket,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
