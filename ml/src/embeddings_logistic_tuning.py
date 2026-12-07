"""Optimización de T-1.9 con validación cruzada interna (sin validation final).

Uso (desde la raíz del repositorio):
    uv run python -m ml.src.embeddings_logistic_tuning

Compara C y class_weight con predicciones out-of-fold sobre train. Agrupa por
semilla y estratifica cada campo por separado. No lee validation ni modifica el
baseline de T-1.9.
"""

from __future__ import annotations

import argparse
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold

from ml.src.embeddings_logistic import (
    MODEL_NAME,
    build_texts,
    embed_texts,
    load_embedder,
)
from ml.src.evaluate import FIELDS, evaluate, f1_by_language
from ml.src.split import seed_id
from ml.src.validate import read_csv

RANDOM_SEED = 42
N_SPLITS = 5
MAX_ITER = 2000
C_VALUES = (0.1, 0.5, 1.0, 2.0, 5.0)
CLASS_WEIGHTS: tuple[str | None, ...] = (None, "balanced")
PRODUCT_TOLERANCE = 0.03

DEFAULT_TRAIN = Path("ml/data/processed/train.csv")
DEFAULT_RESULTS = Path("ml/data/processed/embeddings_logistic_cv_results.csv")
DEFAULT_PREDICTIONS = Path("ml/data/processed/embeddings_logistic_cv_predictions.csv")


@dataclass(frozen=True)
class Config:
    """Una combinación de C y class_weight."""

    C: float
    class_weight: str | None

    @property
    def class_weight_label(self) -> str:
        return self.class_weight or "none"

    @property
    def name(self) -> str:
        return f"C={self.C:g}/{self.class_weight_label}"


def build_configs() -> list[Config]:
    """Devuelve las 10 combinaciones del experimento."""
    return [Config(C, weight) for C in C_VALUES for weight in CLASS_WEIGHTS]


def make_classifier(config: Config) -> LogisticRegression:
    """Crea una Regresión Logística con la semilla fija del proyecto."""
    return LogisticRegression(
        C=config.C,
        class_weight=config.class_weight,
        max_iter=MAX_ITER,
        random_state=RANDOM_SEED,
    )


def field_folds(
    train: pd.DataFrame,
    field: str,
    n_splits: int = N_SPLITS,
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Folds estratificados por campo y agrupados por seed_id."""
    splitter = StratifiedGroupKFold(
        n_splits=n_splits,
        shuffle=True,
        random_state=RANDOM_SEED,
    )
    groups = train["id"].map(seed_id)
    return list(splitter.split(train, train[field], groups))


def cross_validate_config(
    train: pd.DataFrame,
    embeddings: np.ndarray,
    config: Config,
    n_splits: int = N_SPLITS,
) -> pd.DataFrame:
    """Genera predicciones out-of-fold de los cuatro campos."""
    predictions = pd.DataFrame(index=train.index, columns=FIELDS, dtype=object)

    for field in FIELDS:
        field_predictions = pd.Series(index=train.index, dtype=object)
        for fit_idx, holdout_idx in field_folds(train, field, n_splits):
            classifier = make_classifier(config)
            classifier.fit(embeddings[fit_idx], train[field].iloc[fit_idx])
            field_predictions.iloc[holdout_idx] = classifier.predict(
                embeddings[holdout_idx]
            )
        predictions[field] = field_predictions.astype(str)

    return predictions


def evaluate_config(
    train: pd.DataFrame,
    predictions: pd.DataFrame,
    config: Config,
) -> dict:
    """Resume las métricas OOF de una configuración con el evaluador T-1.7."""
    results = evaluate(train, predictions)
    by_language = f1_by_language(train, predictions)
    field_scores = {field: results["fields"][field]["f1_macro"] for field in FIELDS}

    row = {
        "config": config.name,
        "C": config.C,
        "class_weight": config.class_weight_label,
        **{f"f1_{field}": score for field, score in field_scores.items()},
        "f1_mean": results["f1_macro_mean"],
        "f1_mean_target3": sum(
            field_scores[field] for field in ("severity", "urgency", "frustration")
        )
        / 3,
        "worst_field_f1": min(field_scores.values()),
        "f1_en": by_language.get("en", float("nan")),
        "f1_es": by_language.get("es", float("nan")),
    }
    return row


def predictions_table(
    train: pd.DataFrame,
    predictions: pd.DataFrame,
    config: Config,
) -> pd.DataFrame:
    """Guarda las predicciones OOF de una configuración con sus etiquetas reales."""
    frame = train[["id", "language", *FIELDS]].copy()
    frame = frame.rename(columns={field: f"true_{field}" for field in FIELDS})
    frame.insert(0, "class_weight", config.class_weight_label)
    frame.insert(0, "C", config.C)
    frame.insert(0, "config", config.name)
    for field in FIELDS:
        frame[f"pred_{field}"] = predictions[field].to_numpy()
    return frame


def run_experiment(
    train: pd.DataFrame,
    embedder,
    configs: list[Config] | None = None,
    n_splits: int = N_SPLITS,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Ejecuta todas las configuraciones y devuelve resumen y predicciones OOF."""
    configs = configs or build_configs()
    embeddings = np.asarray(embed_texts(embedder, build_texts(train)))
    result_rows: list[dict] = []
    prediction_frames: list[pd.DataFrame] = []

    for config in configs:
        oof = cross_validate_config(train, embeddings, config, n_splits)
        result_rows.append(evaluate_config(train, oof, config))
        prediction_frames.append(predictions_table(train, oof, config))

    return pd.DataFrame(result_rows), pd.concat(prediction_frames, ignore_index=True)


def select_best_config(
    results: pd.DataFrame,
    product_tolerance: float = PRODUCT_TOLERANCE,
) -> pd.Series:
    """Elige la mejor media OOF sin degradar product más de la tolerancia."""
    baseline = results[(results["C"] == 1.0) & (results["class_weight"] == "balanced")]
    if baseline.empty:
        raise ValueError("Falta la configuración baseline C=1/balanced")

    product_floor = baseline.iloc[0]["f1_product"] - product_tolerance
    eligible = results[results["f1_product"] >= product_floor]
    ordered = eligible.sort_values(
        ["f1_mean", "worst_field_f1", "f1_mean_target3"],
        ascending=False,
    )
    return ordered.iloc[0]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, default=DEFAULT_TRAIN)
    parser.add_argument("--results-output", type=Path, default=DEFAULT_RESULTS)
    parser.add_argument("--predictions-output", type=Path, default=DEFAULT_PREDICTIONS)
    parser.add_argument("--model-name", default=MODEL_NAME)
    parser.add_argument("--n-splits", type=int, default=N_SPLITS)
    args = parser.parse_args(argv)

    train = read_csv(args.train)
    embedder = load_embedder(args.model_name)

    start = time.perf_counter()
    results, predictions = run_experiment(
        train,
        embedder,
        n_splits=args.n_splits,
    )
    elapsed = time.perf_counter() - start

    args.results_output.parent.mkdir(parents=True, exist_ok=True)
    results.to_csv(args.results_output, index=False, encoding="utf-8")
    predictions.to_csv(args.predictions_output, index=False, encoding="utf-8")

    display_columns = [
        "config",
        "f1_product",
        "f1_severity",
        "f1_urgency",
        "f1_frustration",
        "f1_mean",
        "f1_mean_target3",
        "f1_en",
        "f1_es",
    ]
    print(f"Validación cruzada: {args.n_splits} folds agrupados por seed_id")
    print(results[display_columns].round(4).to_string(index=False))
    print(f"Tiempo total: {elapsed:.2f} s")

    best = select_best_config(results)
    print(
        "\nMejor configuración OOF con guardrail de product: "
        f"{best['config']} (media {best['f1_mean']:.4f})"
    )
    for field in FIELDS:
        field_best = results.loc[results[f"f1_{field}"].idxmax()]
        print(
            f"  mejor {field}: {field_best['config']} ({field_best[f'f1_{field}']:.4f})"
        )

    print(f"Resultados en {args.results_output}")
    print(f"Predicciones OOF en {args.predictions_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
