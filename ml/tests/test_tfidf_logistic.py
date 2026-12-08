from pathlib import Path

import pandas as pd
import pytest

from ml.src.tfidf_logistic import TfidfLogisticClassifier, main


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
            "language": ["en", "en", "en", "en"],
        }
    )


def test_predict_returns_the_four_fields_with_the_original_index() -> None:
    data = tickets()
    classifier = TfidfLogisticClassifier().fit(data)

    predictions = classifier.predict(data)

    assert list(predictions.columns) == [
        "product",
        "severity",
        "urgency",
        "frustration",
    ]
    assert list(predictions.index) == list(data.index)
    assert set(predictions["product"]) <= set(data["product"])


def test_learns_simple_words_from_the_training_tickets() -> None:
    data = tickets()
    classifier = TfidfLogisticClassifier().fit(data)

    predictions = classifier.predict(data)

    assert predictions["product"].tolist() == data["product"].tolist()


def test_vocabulary_comes_only_from_training_data() -> None:
    data = tickets()
    classifier = TfidfLogisticClassifier().fit(data)
    new_ticket = data.iloc[[0]].assign(subject="zebra", description="zebra")

    classifier.predict(new_ticket)

    assert "zebra" not in classifier.vectorizer.vocabulary_


def test_training_is_reproducible_with_the_fixed_seed() -> None:
    data = tickets()
    first = TfidfLogisticClassifier().fit(data).predict(data)
    second = TfidfLogisticClassifier().fit(data).predict(data)

    pd.testing.assert_frame_equal(first, second)


def test_predict_before_fit_is_rejected() -> None:
    with pytest.raises(RuntimeError, match="entrenarse"):
        TfidfLogisticClassifier().predict(tickets())


def test_main_writes_a_predictions_csv_for_evaluate(tmp_path: Path) -> None:
    train_path = tmp_path / "train.csv"
    input_path = tmp_path / "validation.csv"
    output_path = tmp_path / "predictions" / "tfidf.csv"
    tickets().to_csv(train_path, index=False)
    tickets().to_csv(input_path, index=False)

    exit_code = main(
        [
            "--train",
            str(train_path),
            "--input",
            str(input_path),
            "--output",
            str(output_path),
        ]
    )

    output = pd.read_csv(output_path, dtype=str)
    assert exit_code == 0
    assert list(output.columns) == [
        "id",
        "product",
        "severity",
        "urgency",
        "frustration",
    ]
    assert output["id"].tolist() == tickets()["id"].tolist()
