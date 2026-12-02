"""Divide las semillas y sus variaciones en train y validation (T-1.6).

Uso (desde la raíz del repositorio):
    uv run python -m ml.src.split

Lee las semillas (ml/data/seed/) y las variaciones generadas por el LLM
(ml/data/processed/generated*.csv, si existen) y escribe:
    ml/data/processed/train.csv
    ml/data/processed/validation.csv

El test manual (ml/data/manual_test/) nunca se lee aquí: solo se usa para evaluar (D-7).
"""

from pathlib import Path

import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from ml.src.validate import read_csv

RANDOM_SEED = 42

# 5 partes: 4 para train y 1 para validation (~80 % / ~20 %).
N_FOLDS = 5

SEED_DIR = Path("ml/data/seed")
PROCESSED_DIR = Path("ml/data/processed")
MANUAL_TEST_DIR = Path("ml/data/manual_test")


def seed_id(ticket_id: str) -> str:
    """ID de la semilla de origen: 'TCK-0001-V03' -> 'TCK-0001'.

    Las variaciones llevan el ID de su semilla seguido de '-Vnn', para que
    semilla y variaciones vayan siempre al mismo conjunto.
    """
    return ticket_id[:8]


def load_training_pool() -> pd.DataFrame:
    """Semillas + variaciones generadas: todos los tickets que se pueden usar para entrenar."""
    files = sorted(SEED_DIR.glob("*.csv")) + sorted(
        PROCESSED_DIR.glob("generated*.csv")
    )
    return pd.concat([read_csv(path) for path in files], ignore_index=True)


def load_manual_test_ids() -> set[str]:
    """IDs del test manual, para comprobar que no se cuelan en train ni en validation."""
    files = sorted(MANUAL_TEST_DIR.glob("*.csv"))
    return {ticket_id for path in files for ticket_id in read_csv(path)["id"]}


def split_dataset(
    df: pd.DataFrame, seed: int = RANDOM_SEED
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Divide en train y validation, estratificado por producto y agrupado por semilla."""
    # Estratificado: cada producto mantiene su proporción en los dos conjuntos.
    # Agrupado: una semilla y sus variaciones nunca se separan (evita fuga de datos).
    splitter = StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=seed)
    groups = df["id"].map(seed_id)
    train_idx, val_idx = next(splitter.split(df, y=df["product"], groups=groups))

    train = df.iloc[train_idx].assign(split="train")
    validation = df.iloc[val_idx].assign(split="validation")
    return train, validation


def main() -> None:
    df = load_training_pool()
    train, validation = split_dataset(df)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    train.to_csv(PROCESSED_DIR / "train.csv", index=False, encoding="utf-8")
    validation.to_csv(PROCESSED_DIR / "validation.csv", index=False, encoding="utf-8")

    print(f"train: {len(train)} tickets · validation: {len(validation)} tickets")
    summary = (
        pd.concat([train, validation])
        .groupby(["product", "split"])
        .size()
        .unstack(fill_value=0)
    )
    print(summary.to_string())


if __name__ == "__main__":
    main()
