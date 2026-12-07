"""Evaluación final de T-1.9: configuración híbrida por campo.

Uso (desde la raíz del repositorio):
    uv run python -m ml.src.embeddings_logistic_final

Entrena una Regresión Logística por campo con la configuración híbrida elegida
por validación cruzada y, como comparador solicitado, la configuración global
`C=5/balanced`. Usa el mismo modelo de embeddings, train, validation y evaluador
de T-1.7. No modifica el baseline ni los resultados de validación cruzada.
"""

from __future__ import annotations

import argparse
from collections.abc import Mapping
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from ml.src.embeddings_logistic import (
    MODEL_NAME,
    Embedder,
    build_texts,
    embed_texts,
    load_embedder,
    predictions_for_evaluate,
)
from ml.src.embeddings_logistic_tuning import Config, make_classifier
from ml.src.evaluate import FIELDS, evaluate, f1_by_language, valid_rate
from ml.src.validate import read_csv

DEFAULT_TRAIN = Path("ml/data/processed/train.csv")
DEFAULT_VALIDATION = Path("ml/data/processed/validation.csv")
DEFAULT_HYBRID_OUTPUT = Path(
    "ml/data/processed/embeddings_logistic_hybrid_validation_predictions.csv"
)
DEFAULT_GLOBAL_OUTPUT = Path(
    "ml/data/processed/embeddings_logistic_global_c5_balanced_validation_predictions.csv"
)

HYBRID_CONFIG: dict[str, Config] = {
    "product": Config(0.1, "balanced"),
    "severity": Config(1.0, "balanced"),
    "urgency": Config(5.0, None),
    "frustration": Config(5.0, "balanced"),
}
GLOBAL_CONFIG = Config(5.0, "balanced")
GLOBAL_FIELD_CONFIGS: dict[str, Config] = {field: GLOBAL_CONFIG for field in FIELDS}

CANDIDATES: dict[str, dict[str, Config]] = {
    "hybrid": HYBRID_CONFIG,
    "global_c5_balanced": GLOBAL_FIELD_CONFIGS,
}
CANDIDATE_LABELS = {
    "hybrid": "Híbrido por campo",
    "global_c5_balanced": "Global C=5/balanced",
}
DEFAULT_OUTPUTS = {
    "hybrid": DEFAULT_HYBRID_OUTPUT,
    "global_c5_balanced": DEFAULT_GLOBAL_OUTPUT,
}


def validate_field_configs(field_configs: Mapping[str, Config]) -> None:
    """Comprueba que la configuración cubra exactamente los cuatro campos."""
    if set(field_configs) != set(FIELDS):
        missing = sorted(set(FIELDS) - set(field_configs))
        extra = sorted(set(field_configs) - set(FIELDS))
        raise ValueError(
            f"Configuración de campos incompleta; faltan={missing}, sobran={extra}"
        )


def fit_field_classifiers(
    train: pd.DataFrame,
    embeddings: np.ndarray,
    field_configs: Mapping[str, Config],
) -> dict[str, LogisticRegression]:
    """Ajusta un clasificador por campo con su configuración explícita."""
    validate_field_configs(field_configs)
    return {
        field: make_classifier(field_configs[field]).fit(embeddings, train[field])
        for field in FIELDS
    }


def predict_field_classifiers(
    classifiers: Mapping[str, LogisticRegression],
    embeddings: np.ndarray,
    index: pd.Index,
) -> pd.DataFrame:
    """Predice los cuatro campos con los clasificadores ya ajustados."""
    return pd.DataFrame(
        {
            field: [str(value) for value in classifiers[field].predict(embeddings)]
            for field in FIELDS
        },
        index=index,
    )


def summarize_predictions(
    true: pd.DataFrame,
    predictions: pd.DataFrame,
) -> dict:
    """Resume F1 por campo, media, idioma, validez y matrices de confusión."""
    results = evaluate(true, predictions)
    field_scores = {field: results["fields"][field]["f1_macro"] for field in FIELDS}
    return {
        "field_scores": field_scores,
        "f1_macro_mean": results["f1_macro_mean"],
        "f1_by_language": f1_by_language(true, predictions),
        "valid_rate": valid_rate(predictions),
        "confusion_matrices": {
            field: results["fields"][field]["confusion_matrix"] for field in FIELDS
        },
    }


def run_final_evaluation(
    train: pd.DataFrame,
    validation: pd.DataFrame,
    embedder: Embedder,
    candidates: Mapping[str, Mapping[str, Config]] = CANDIDATES,
) -> tuple[dict[str, pd.DataFrame], dict[str, dict]]:
    """Entrena cada candidato y evalúa sus predicciones sobre validation."""
    train_embeddings = np.asarray(embed_texts(embedder, build_texts(train)))
    validation_embeddings = np.asarray(embed_texts(embedder, build_texts(validation)))

    predictions_by_candidate: dict[str, pd.DataFrame] = {}
    summaries: dict[str, dict] = {}
    for name, field_configs in candidates.items():
        classifiers = fit_field_classifiers(train, train_embeddings, field_configs)
        predictions = predict_field_classifiers(
            classifiers,
            validation_embeddings,
            validation.index,
        )
        predictions_by_candidate[name] = predictions
        summaries[name] = summarize_predictions(validation, predictions)

    return predictions_by_candidate, summaries


def print_summary(name: str, summary: dict) -> None:
    """Imprime métricas y matrices de un candidato."""
    print(f"\n=== {CANDIDATE_LABELS.get(name, name)} ===")
    for field in FIELDS:
        print(f"{field:12} F1 macro: {summary['field_scores'][field]:.4f}")
    print(f"{'MEDIA':12} F1 macro: {summary['f1_macro_mean']:.4f}")
    for language, score in summary["f1_by_language"].items():
        print(f"  idioma {language}: {score:.4f}")
    print(f"  respuestas válidas: {summary['valid_rate']:.0f} %")
    for field, matrix in summary["confusion_matrices"].items():
        print(f"\nMatriz de confusión — {field}")
        print(matrix.to_string())


def write_predictions(
    validation: pd.DataFrame,
    predictions_by_candidate: Mapping[str, pd.DataFrame],
    outputs: Mapping[str, Path],
) -> None:
    """Guarda un CSV por candidato sin tocar los artefactos anteriores."""
    for name, predictions in predictions_by_candidate.items():
        output = predictions_for_evaluate(validation, predictions)
        outputs[name].parent.mkdir(parents=True, exist_ok=True)
        output.to_csv(outputs[name], index=False, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, default=DEFAULT_TRAIN)
    parser.add_argument("--validation", type=Path, default=DEFAULT_VALIDATION)
    parser.add_argument("--model-name", default=MODEL_NAME)
    parser.add_argument("--hybrid-output", type=Path, default=DEFAULT_HYBRID_OUTPUT)
    parser.add_argument("--global-output", type=Path, default=DEFAULT_GLOBAL_OUTPUT)
    args = parser.parse_args(argv)

    train = read_csv(args.train)
    validation = read_csv(args.validation)
    embedder = load_embedder(args.model_name)

    predictions, summaries = run_final_evaluation(train, validation, embedder)
    outputs = {
        "hybrid": args.hybrid_output,
        "global_c5_balanced": args.global_output,
    }
    write_predictions(validation, predictions, outputs)

    print(f"Modelo: {args.model_name}")
    print(f"Train: {len(train)} tickets; validation: {len(validation)} tickets")
    print("Configuración híbrida:")
    for field, config in HYBRID_CONFIG.items():
        print(f"  {field}: {config.name}")
    print("Comparador: global C=5/balanced")

    for name in predictions:
        print_summary(name, summaries[name])

    for name, path in outputs.items():
        print(f"\nPredicciones de {CANDIDATE_LABELS[name]} en {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
