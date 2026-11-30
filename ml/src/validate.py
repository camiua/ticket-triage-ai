"""Comprueba que un CSV de tickets cumple el Contrato A (.specify/1_spec.md).

Uso (desde la raíz del repositorio):
    uv run python -m ml.src.validate ml/data/seed/seeds_1.csv
    uv run python -m ml.src.validate ml/data/seed/*.csv ml/data/manual_test/*.csv

Si encuentra errores, los muestra con la fila y el campo, y termina con código 1.
"""

import argparse
import json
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


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("files", nargs="+", type=Path, help="CSV que se van a validar")
    args = parser.parse_args()

    labels = load_labels()
    total_errors = 0
    for path in args.files:
        errors = validate(read_csv(path), labels)
        total_errors += len(errors)
        status = "OK" if not errors else f"{len(errors)} errores"
        print(f"{path}: {status}")
        for error in errors:
            print(f"  - {error}")

    sys.exit(1 if total_errors else 0)


if __name__ == "__main__":
    main()
