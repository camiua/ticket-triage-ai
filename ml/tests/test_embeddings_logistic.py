from typing import Any

import pandas as pd
import pytest

from ml.src.embeddings_logistic import (
    EmbeddingLogisticClassifier,
    build_texts,
    predictions_for_evaluate,
)


class FakeEmbedder:
    """Sustituye al modelo real para que las pruebas no descarguen nada."""

    def __init__(self) -> None:
        self.calls = 0

    def encode(self, sentences: list[str], **kwargs: Any) -> list[list[float]]:
        self.calls += 1
        return [
            [
                float("backup" in sentence.lower()),
                float("archive" in sentence.lower()),
                float("urgent" in sentence.lower()),
                float("high" in sentence.lower()),
                float("angry" in sentence.lower()),
            ]
            for sentence in sentences
        ]


def tickets() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": ["TCK-0001", "TCK-0002", "TCK-0003", "TCK-0004"],
            "subject": [
                "backup failed",
                "archive unavailable",
                "backup urgent",
                "archive urgent",
            ],
            "description": [
                "backup is down",
                "archive is down",
                "backup high priority",
                "archive high priority",
            ],
            "product": ["Backup", "Archive", "Backup", "Archive"],
            "severity": ["high", "medium", "high", "medium"],
            "urgency": ["low", "low", "high", "high"],
            "frustration": ["low", "low", "high", "high"],
        }
    )


def test_build_texts_combines_subject_and_description() -> None:
    texts = build_texts(tickets())
    assert texts[0] == "backup failed\nbackup is down"


def test_classifier_uses_injected_embedder_without_loading_model() -> None:
    embedder = FakeEmbedder()
    classifier = EmbeddingLogisticClassifier(embedder=embedder)

    classifier.fit(tickets())

    assert classifier.embedder is embedder
    assert embedder.calls == 1


def test_predict_returns_the_four_fields_with_the_original_index() -> None:
    data = tickets()
    classifier = EmbeddingLogisticClassifier(embedder=FakeEmbedder()).fit(data)

    predictions = classifier.predict(data)

    assert list(predictions.columns) == [
        "product",
        "severity",
        "urgency",
        "frustration",
    ]
    assert list(predictions.index) == list(data.index)
    assert set(predictions["product"]) <= set(data["product"])
    assert set(predictions["urgency"]) <= set(data["urgency"])


def test_predictions_for_evaluate_adds_ids_in_input_order() -> None:
    data = tickets()
    predictions = pd.DataFrame(
        {
            "product": ["Backup", "Archive", "Backup", "Archive"],
            "severity": ["high"] * 4,
            "urgency": ["low", "low", "high", "high"],
            "frustration": ["low", "low", "high", "high"],
        },
        index=[10, 11, 12, 13],
    )

    output = predictions_for_evaluate(data, predictions)

    assert list(output.columns) == ["id", *predictions.columns]
    assert output["id"].tolist() == data["id"].tolist()
    assert output["product"].tolist() == predictions["product"].tolist()


def test_training_is_reproducible_with_the_fixed_seed() -> None:
    data = tickets()
    first = EmbeddingLogisticClassifier(embedder=FakeEmbedder()).fit(data).predict(data)
    second = (
        EmbeddingLogisticClassifier(embedder=FakeEmbedder()).fit(data).predict(data)
    )

    pd.testing.assert_frame_equal(first, second)


def test_predict_before_fit_is_rejected() -> None:
    with pytest.raises(RuntimeError, match="entrenarse"):
        EmbeddingLogisticClassifier(embedder=FakeEmbedder()).predict(tickets())
