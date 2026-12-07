from typing import Any

import numpy as np
import pandas as pd

from ml.src.embeddings_logistic import embed_texts
from ml.src.embeddings_logistic_tuning import (
    Config,
    build_configs,
    cross_validate_config,
    field_folds,
    make_classifier,
    run_experiment,
    select_best_config,
)
from ml.src.evaluate import FIELDS
from ml.src.split import seed_id


class FakeEmbedder:
    """Embedder determinista para probar la CV sin cargar sentence-transformers."""

    def encode(self, sentences: list[str], **kwargs: Any) -> np.ndarray:
        return np.array(
            [
                [
                    float(len(sentence)),
                    float(sentence.count("a")),
                    float(sentence.count("e")),
                    float(sentence.count("i")),
                    float(sentence.count("o")),
                ]
                for sentence in sentences
            ],
            dtype=float,
        )


def training_tickets() -> pd.DataFrame:
    rows = []
    products = ["Archive", "Data Lakes", "Documents", "Backup", "ILM"]
    levels = ["low", "medium", "high"]
    for group in range(50):
        base = f"TCK-{group + 1:04d}"
        for variant in (1, 2):
            rows.append(
                {
                    "id": f"{base}-V{variant:02d}",
                    "subject": f"{products[group % 5]} issue {group}",
                    "description": f"Ticket del grupo {group} con variante {variant}",
                    "product": products[group % 5],
                    "severity": levels[group % 3],
                    "urgency": levels[(group + 1) % 3],
                    "frustration": levels[(group + 2) % 3],
                    "language": "en" if group % 2 == 0 else "es",
                }
            )
    return pd.DataFrame(rows)


def test_build_configs_returns_the_ten_combinations() -> None:
    configs = build_configs()
    assert len(configs) == 10
    assert {config.C for config in configs} == {0.1, 0.5, 1.0, 2.0, 5.0}
    assert {config.class_weight for config in configs} == {None, "balanced"}


def test_make_classifier_uses_the_requested_configuration() -> None:
    classifier = make_classifier(Config(0.5, None))
    assert classifier.C == 0.5
    assert classifier.class_weight is None
    assert classifier.random_state == 42


def test_folds_cover_all_rows_once_and_keep_groups_apart() -> None:
    train = training_tickets()
    for field in FIELDS:
        folds = field_folds(train, field)
        assert len(folds) == 5
        holdout_indices = np.concatenate([holdout for _, holdout in folds])
        assert sorted(holdout_indices) == list(range(len(train)))

        groups = train["id"].map(seed_id).to_numpy()
        for fit_idx, holdout_idx in folds:
            assert set(groups[fit_idx]).isdisjoint(groups[holdout_idx])


def test_cross_validation_returns_oof_predictions_for_every_ticket() -> None:
    train = training_tickets()
    embeddings = embed_texts(FakeEmbedder(), train["subject"].tolist())
    config = Config(1.0, "balanced")

    predictions = cross_validate_config(train, embeddings, config)

    assert list(predictions.columns) == FIELDS
    assert len(predictions) == len(train)
    assert predictions.notna().all().all()
    for field in FIELDS:
        assert set(predictions[field]) <= set(train[field])


def test_cross_validation_is_reproducible() -> None:
    train = training_tickets()
    embeddings = np.asarray(embed_texts(FakeEmbedder(), train["subject"].tolist()))
    config = Config(0.5, None)

    first = cross_validate_config(train, embeddings, config)
    second = cross_validate_config(train, embeddings, config)

    pd.testing.assert_frame_equal(first, second)


def test_run_experiment_keeps_results_and_predictions_for_each_config() -> None:
    train = training_tickets()
    configs = [Config(0.1, None), Config(1.0, "balanced")]

    results, predictions = run_experiment(train, FakeEmbedder(), configs=configs)

    assert len(results) == len(configs)
    assert set(results["config"]) == {config.name for config in configs}
    assert len(predictions) == len(train) * len(configs)
    assert set(predictions["config"]) == {config.name for config in configs}


def test_select_best_config_applies_the_product_guardrail() -> None:
    results = pd.DataFrame(
        [
            {
                "config": "baseline",
                "C": 1.0,
                "class_weight": "balanced",
                "f1_product": 0.80,
                "f1_mean": 0.50,
                "worst_field_f1": 0.20,
                "f1_mean_target3": 0.40,
            },
            {
                "config": "mejor-media-pero-product-bajo",
                "C": 0.1,
                "class_weight": "none",
                "f1_product": 0.70,
                "f1_mean": 0.60,
                "worst_field_f1": 0.30,
                "f1_mean_target3": 0.50,
            },
            {
                "config": "candidata-valida",
                "C": 0.5,
                "class_weight": "none",
                "f1_product": 0.79,
                "f1_mean": 0.55,
                "worst_field_f1": 0.35,
                "f1_mean_target3": 0.48,
            },
        ]
    )

    best = select_best_config(results)

    assert best["config"] == "candidata-valida"
