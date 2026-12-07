"""Comprueba que un CSV de tickets cumple el Contrato A (.specify/1_spec.md).

Uso (desde la raíz del repositorio):
    uv run python -m ml.src.validate ml/data/seed/seeds_1.csv
    uv run python -m ml.src.validate ml/data/seed/*.csv ml/data/manual_test/*.csv

Si encuentra errores, los muestra con la fila y el campo, y termina con código 1.
"""

import argparse
import json
import math
import sys
from pathlib import Path

import pandas as pd

LABELS_FILE = Path("config/labels.json")

# Columnas del Contrato A, en orden.
COLUMNS = [
    "id",
    "subject",
    "description",
    "product",
    "severity",
    "urgency",
    "frustration",
    "language",
    "source",
    "split",
]

# Longitudes permitidas (mínimo, máximo) del Contrato A.
LENGTHS = {"subject": (5, 120), "description": (10, 2000)}

# Valores fijos del contrato. Los que pueden cambiar (productos, escalas, idiomas)
# se leen de config/labels.json.
FIXED_VALUES = {
    "source": ["seed", "generated", "manual_test"],
    "split": ["train", "validation", "test"],
}

# Archivos de resultados de experimentos (no Contrato A).
PREDICTION_EVAL_COLUMNS = ["id", "product", "severity", "urgency", "frustration"]
PREDICTION_RUN_REQUIRED_COLUMNS = [
    "id",
    "subject",
    "description",
    "language",
    "model",
    "true_product",
    "true_severity",
    "true_urgency",
    "true_frustration",
    "pred_product",
    "pred_severity",
    "pred_urgency",
    "pred_frustration",
    "valid",
    "attempts",
    "elapsed_seconds",
    "errors",
    "raw_response",
]

CLASSIFICATION_FIELDS = ["product", "severity", "urgency", "frustration"]
CV_CLASS_WEIGHTS = {"none", "balanced"}

CV_RESULTS_REQUIRED_COLUMNS = [
    "config",
    "C",
    "class_weight",
    "f1_product",
    "f1_severity",
    "f1_urgency",
    "f1_frustration",
    "f1_mean",
    "f1_mean_target3",
    "worst_field_f1",
    "f1_en",
    "f1_es",
]
CV_RESULTS_METRIC_COLUMNS = [
    "f1_product",
    "f1_severity",
    "f1_urgency",
    "f1_frustration",
    "f1_mean",
    "f1_mean_target3",
    "worst_field_f1",
    "f1_en",
    "f1_es",
]

CV_PREDICTIONS_REQUIRED_COLUMNS = [
    "config",
    "C",
    "class_weight",
    "id",
    "language",
    "true_product",
    "true_severity",
    "true_urgency",
    "true_frustration",
    "pred_product",
    "pred_severity",
    "pred_urgency",
    "pred_frustration",
]


def load_labels(path: Path = LABELS_FILE) -> dict[str, list[str]]:
    """Lee los valores permitidos de cada etiqueta."""
    return json.loads(path.read_text(encoding="utf-8"))


def validate(df: pd.DataFrame, labels: dict[str, list[str]]) -> list[str]:
    """Devuelve la lista de errores del CSV. Si está vacía, el CSV cumple el contrato."""
    missing = [col for col in COLUMNS if col not in df.columns]
    if missing:
        # Sin todas las columnas no tiene sentido revisar las filas.
        return [f"Faltan columnas: {', '.join(missing)}"]

    errors = []
    allowed = {**labels, **FIXED_VALUES}

    for index, row in df.iterrows():
        # +2: la fila 1 del archivo es la cabecera y pandas cuenta desde 0.
        where = f"Fila {index + 2} ({row['id'] or 'sin id'})"

        for col in COLUMNS:
            if not row[col].strip():
                errors.append(f"{where}: '{col}' está vacío")

        for col, (minimum, maximum) in LENGTHS.items():
            length = len(row[col].strip())
            if row[col].strip() and not minimum <= length <= maximum:
                errors.append(
                    f"{where}: '{col}' tiene {length} caracteres (debe tener entre {minimum} y {maximum})"
                )

        for col, values in allowed.items():
            if row[col].strip() and row[col] not in values:
                errors.append(
                    f"{where}: '{col}' = '{row[col]}' no es válido (opciones: {', '.join(values)})"
                )

        # El test manual solo va en test, y en test solo hay test manual (Contrato A).
        if (row["source"] == "manual_test") != (row["split"] == "test"):
            errors.append(
                f"{where}: source '{row['source']}' no es compatible con split '{row['split']}'"
            )

    duplicated = df.loc[df["id"].duplicated(), "id"].unique()
    for ticket_id in duplicated:
        errors.append(f"El id '{ticket_id}' está repetido")

    return errors


def read_csv(path: Path) -> pd.DataFrame:
    """Lee el CSV como texto, sin convertir las celdas vacías en NaN."""
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")


def is_prediction_eval_csv(columns: list[str]) -> bool:
    """CSV adaptado para `evaluate.py --predictions` (id + 4 campos)."""
    return columns == PREDICTION_EVAL_COLUMNS


def is_prediction_run_csv(columns: list[str]) -> bool:
    """CSV de salida de `llm_classify.py` (predicción + trazabilidad)."""
    return all(column in columns for column in PREDICTION_RUN_REQUIRED_COLUMNS)


def is_cv_results_csv(columns: list[str]) -> bool:
    """CSV de métricas agregadas de validación cruzada de T-1.9."""
    return columns == CV_RESULTS_REQUIRED_COLUMNS


def is_cv_predictions_csv(columns: list[str]) -> bool:
    """CSV de predicciones out-of-fold de validación cruzada de T-1.9."""
    return columns == CV_PREDICTIONS_REQUIRED_COLUMNS


def _parse_finite_float(value: str) -> float | None:
    """Convierte texto a float finito; devuelve None si no es válido."""
    try:
        number = float(value)
    except ValueError:
        return None
    if not math.isfinite(number):
        return None
    return number


def validate_prediction_eval_csv(df: pd.DataFrame) -> list[str]:
    """Valida el formato mínimo de un CSV de predicciones para evaluación."""
    errors = []
    if df["id"].duplicated().any():
        duplicated = df.loc[df["id"].duplicated(), "id"].unique()
        for ticket_id in duplicated:
            errors.append(f"El id '{ticket_id}' está repetido")
    for index, row in df.iterrows():
        where = f"Fila {index + 2} ({row['id'] or 'sin id'})"
        if not row["id"].strip():
            errors.append(f"{where}: 'id' está vacío")
    return errors


def validate_prediction_run_csv(df: pd.DataFrame) -> list[str]:
    """Valida el formato mínimo de un CSV de predicciones generado por un LLM."""
    missing = [col for col in PREDICTION_RUN_REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        return [f"Faltan columnas: {', '.join(missing)}"]

    errors = []
    if df["id"].duplicated().any():
        duplicated = df.loc[df["id"].duplicated(), "id"].unique()
        for ticket_id in duplicated:
            errors.append(f"El id '{ticket_id}' está repetido")

    for index, row in df.iterrows():
        where = f"Fila {index + 2} ({row['id'] or 'sin id'})"
        for col in [
            "id",
            "subject",
            "description",
            "language",
            "model",
            "true_product",
            "true_severity",
            "true_urgency",
            "true_frustration",
            "valid",
            "attempts",
            "elapsed_seconds",
        ]:
            if not row[col].strip():
                errors.append(f"{where}: '{col}' está vacío")
        if row["valid"].strip() not in {"True", "False"}:
            errors.append(f"{where}: 'valid' = '{row['valid']}' no es válido")
        if row["attempts"].strip() and not row["attempts"].strip().isdigit():
            errors.append(f"{where}: 'attempts' debe ser un entero")
    return errors


def validate_cv_results_csv(df: pd.DataFrame) -> list[str]:
    """Valida métricas agregadas de validación cruzada (no Contrato A)."""
    missing = [col for col in CV_RESULTS_REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        return [f"Faltan columnas: {', '.join(missing)}"]

    errors = []
    duplicated = df.loc[df["config"].duplicated(), "config"].unique()
    for config in duplicated:
        errors.append(f"La configuración '{config}' está repetida")

    for index, row in df.iterrows():
        where = f"Fila {index + 2} ({row['config'] or 'sin config'})"

        for col in CV_RESULTS_REQUIRED_COLUMNS:
            if not row[col].strip():
                errors.append(f"{where}: '{col}' está vacío")

        if row["class_weight"].strip() and row["class_weight"] not in CV_CLASS_WEIGHTS:
            errors.append(
                f"{where}: 'class_weight' = '{row['class_weight']}' no es válido (opciones: balanced, none)"
            )

        if row["C"].strip():
            c_value = _parse_finite_float(row["C"])
            if c_value is None or c_value <= 0:
                errors.append(f"{where}: 'C' = '{row['C']}' no es un número válido")

        for col in CV_RESULTS_METRIC_COLUMNS:
            if not row[col].strip():
                continue
            value = _parse_finite_float(row[col])
            if value is None or not 0 <= value <= 1:
                errors.append(
                    f"{where}: '{col}' = '{row[col]}' debe ser un número entre 0 y 1"
                )

    return errors


def validate_cv_predictions_csv(
    df: pd.DataFrame, labels: dict[str, list[str]]
) -> list[str]:
    """Valida predicciones out-of-fold de validación cruzada (no Contrato A)."""
    missing = [col for col in CV_PREDICTIONS_REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        return [f"Faltan columnas: {', '.join(missing)}"]

    errors = []
    duplicated = df.loc[df.duplicated(["config", "id"]), ["config", "id"]]
    for _, row in duplicated.drop_duplicates().iterrows():
        errors.append(
            f"La combinación config/id '{row['config']}' + '{row['id']}' está repetida"
        )

    for index, row in df.iterrows():
        where = f"Fila {index + 2} ({row['id'] or 'sin id'}, {row['config'] or 'sin config'})"

        for col in CV_PREDICTIONS_REQUIRED_COLUMNS:
            if not row[col].strip():
                errors.append(f"{where}: '{col}' está vacío")

        if row["class_weight"].strip() and row["class_weight"] not in CV_CLASS_WEIGHTS:
            errors.append(
                f"{where}: 'class_weight' = '{row['class_weight']}' no es válido (opciones: balanced, none)"
            )

        if row["C"].strip():
            c_value = _parse_finite_float(row["C"])
            if c_value is None or c_value <= 0:
                errors.append(f"{where}: 'C' = '{row['C']}' no es un número válido")

        if row["language"].strip() and row["language"] not in labels["language"]:
            errors.append(
                f"{where}: 'language' = '{row['language']}' no es válido (opciones: {', '.join(labels['language'])})"
            )

        for field in CLASSIFICATION_FIELDS:
            for prefix in ("true_", "pred_"):
                col = f"{prefix}{field}"
                value = row[col].strip()
                if value and value not in labels[field]:
                    errors.append(
                        f"{where}: '{col}' = '{row[col]}' no es válido (opciones: {', '.join(labels[field])})"
                    )

    return errors


def validate_file(path: Path, labels: dict[str, list[str]]) -> list[str]:
    """Valida un CSV según su tipo (dataset de contrato o resultado de experimento)."""
    dataframe = read_csv(path)
    columns = list(dataframe.columns)
    if is_prediction_eval_csv(columns):
        return validate_prediction_eval_csv(dataframe)
    if is_prediction_run_csv(columns):
        return validate_prediction_run_csv(dataframe)
    if is_cv_results_csv(columns):
        return validate_cv_results_csv(dataframe)
    if is_cv_predictions_csv(columns):
        return validate_cv_predictions_csv(dataframe, labels)
    return validate(dataframe, labels)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("files", nargs="+", type=Path, help="CSV que se van a validar")
    args = parser.parse_args()

    labels = load_labels()
    total_errors = 0
    for path in args.files:
        errors = validate_file(path, labels)
        total_errors += len(errors)
        status = "OK" if not errors else f"{len(errors)} errores"
        print(f"{path}: {status}")
        for error in errors:
            print(f"  - {error}")

    sys.exit(1 if total_errors else 0)


if __name__ == "__main__":
    main()
