from typing import Any

import numpy as np
import pandas as pd
import pytest

from ml.src.embeddings_logistic import build_texts, embed_texts
from ml.src.embeddings_logistic_final import (
    GLOBAL_CONFIG,
    GLOBAL_FIELD_CONFIGS,
    HYBRID_CONFIG,
    fit_field_classifiers,
    predict_field_classifiers,
    run_final_evaluation,
    validate_field_configs,
    write_predictions,
)
from ml.src.evaluate import FIELDS

FEATURE_TOKENS = [
    "archive",
    "backup",
    "documents",
    "ilm",
    "data lakes",
    "sev-low",
    "sev-medium",
    "sev-high",
    "urg-low",
    "urg-medium",
    "urg-high",
    "fru-low",
    "fru-medium",
    "fru-high",
]


class FakeEmbedder:
    """Embedder determinista y separable para no cargar el modelo real."""

    def encode(self, sentences: list[str], **kwargs: Any) -> np.ndarray:
        return np.array(
            [
                [float(token in sentence.lower()) for token in FEATURE_TOKENS]
                for sentence in sentences
            ],
            dtype=float,
        )


def tickets(groups: int = 20, offset: int = 0) -> pd.DataFrame:
    rows = []
    products = ["Archive", "Data Lakes", "Documents", "Backup", "ILM"]
    levels = ["low", "medium", "high"]
    for group in range(groups):
        number = offset + group
        for variant in (1, 2):
            product = products[number % 5]
            severity = levels[number % 3]
            urgency = levels[(number + 1) % 3]
            frustration = levels[(number + 2) % 3]
            rows.append(
                {
                    "id": f"TCK-{number + 1:04d}-V{variant:02d}",
                    "subject": (
                        f"{product} sev-{severity} urg-{urgency} "
                        f"fru-{frustration} issue {number}"
                    ),
                    "description": (
                        f"{product} archive backup high urgent variant {variant}"
                    ),
                    "product": product,
                    "severity": severity,
                    "urgency": urgency,
                    "frustration": frustration,
                    "language": "en" if number % 2 == 0 else "es",
                }
            )
    return pd.DataFrame(rows)


def test_hybrid_config_matches_the_approved_values() -> None:
    assert HYBRID_CONFIG["product"].C == 0.1
    assert HYBRID_CONFIG["product"].class_weight == "balanced"
    assert HYBRID_CONFIG["severity"].C == 1.0
    assert HYBRID_CONFIG["severity"].class_weight == "balanced"
    assert HYBRID_CONFIG["urgency"].C == 5.0
    assert HYBRID_CONFIG["urgency"].class_weight is None
    assert HYBRID_CONFIG["frustration"].C == 5.0
    assert HYBRID_CONFIG["frustration"].class_weight == "balanced"


def test_global_comparator_uses_c5_balanced_for_every_field() -> None:
    assert GLOBAL_CONFIG.C == 5.0
    assert GLOBAL_CONFIG.class_weight == "balanced"
    assert set(GLOBAL_FIELD_CONFIGS) == set(FIELDS)
    assert all(config == GLOBAL_CONFIG for config in GLOBAL_FIELD_CONFIGS.values())


def test_validate_field_configs_rejects_incomplete_configuration() -> None:
    with pytest.raises(ValueError, match="faltan"):
        validate_field_configs({"product": HYBRID_CONFIG["product"]})


def test_fit_field_classifiers_uses_each_fields_explicit_config() -> None:
    train = tickets()
    embeddings = np.asarray(embed_texts(FakeEmbedder(), build_texts(train)))

    classifiers = fit_field_classifiers(train, embeddings, HYBRID_CONFIG)

    for field, config in HYBRID_CONFIG.items():
        assert classifiers[field].C == config.C
        assert classifiers[field].class_weight == config.class_weight
        assert classifiers[field].random_state == 42


def test_predict_field_classifiers_preserves_index_and_fields() -> None:
    train = tickets()
    validation = tickets(groups=5, offset=100)
    train_embeddings = np.asarray(embed_texts(FakeEmbedder(), build_texts(train)))
    validation_embeddings = np.asarray(
        embed_texts(FakeEmbedder(), build_texts(validation))
    )
    classifiers = fit_field_classifiers(train, train_embeddings, HYBRID_CONFIG)

    predictions = predict_field_classifiers(
        classifiers, validation_embeddings, validation.index
    )

    assert list(predictions.columns) == FIELDS
    assert list(predictions.index) == list(validation.index)
    for field in FIELDS:
        assert set(predictions[field]) <= set(train[field])


def test_run_final_evaluation_returns_both_candidates_and_confusion_matrices() -> None:
    train = tickets()
    validation = tickets(groups=6, offset=100)

    predictions, summaries = run_final_evaluation(train, validation, FakeEmbedder())

    assert set(predictions) == {"hybrid", "global_c5_balanced"}
    assert set(summaries) == {"hybrid", "global_c5_balanced"}
    for name in predictions:
        assert list(predictions[name].columns) == FIELDS
        assert len(predictions[name]) == len(validation)
        assert set(summaries[name]["field_scores"]) == set(FIELDS)
        assert set(summaries[name]["confusion_matrices"]) == set(FIELDS)
        assert set(summaries[name]["f1_by_language"]) == {"en", "es"}
        for field in FIELDS:
            assert len(summaries[name]["confusion_matrices"][field]) > 0


def test_write_predictions_adds_ids_in_validation_order(tmp_path) -> None:
    train = tickets()
    validation = tickets(groups=4, offset=100)
    predictions, _ = run_final_evaluation(train, validation, FakeEmbedder())
    outputs = {
        "hybrid": tmp_path / "hybrid.csv",
        "global_c5_balanced": tmp_path / "global.csv",
    }

    write_predictions(validation, predictions, outputs)

    for path in outputs.values():
        saved = pd.read_csv(path, dtype=str, keep_default_na=False)
        assert list(saved.columns) == ["id", *FIELDS]
        assert saved["id"].tolist() == validation["id"].tolist()
        assert len(saved) == len(validation)
