"""Genera el CSV de tickets de demostración para la Inbox.

Uso (desde la raíz del repositorio):
    uv run python -m ml.src.build_demo_tickets

Une los 40 tickets del test manual con la clasificación real de Groq, marca
15 como triaged (los más antiguos) y 25 como waiting, y calcula ``minutes_ago``
para que la cola parezca reciente al cargar la demo. No entrena ni evalúa.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ml.src.validate import read_csv

REPO_ROOT = Path(__file__).resolve().parents[2]
MANUAL_TEST_DIR = REPO_ROOT / "ml" / "data" / "manual_test"
PREDICTIONS_PATH = (
    REPO_ROOT
    / "ml"
    / "data"
    / "processed"
    / "llm_gpt-oss-20b_manual_test_predictions_eval.csv"
)
OUTPUT_PATH = REPO_ROOT / "ml" / "data" / "demo" / "inbox_demo.csv"

FIELDS = ("product", "severity", "urgency", "frustration")
TRIAGED_COUNT = 15
# Los tickets que esperan son recientes: entre 2 y 58 minutos y solo unos pocos
# superan el aviso de 30 min, para que la cola no salga casi entera en naranja.
WAITING_MINUTES = (
    18,
    6,
    27,
    3,
    12,
    44,
    9,
    33,
    2,
    21,
    15,
    58,
    7,
    25,
    11,
    38,
    4,
    19,
    29,
    13,
    52,
    8,
    24,
    16,
    30,
)
OUTPUT_COLUMNS = [
    "id",
    "subject",
    "description",
    "true_product",
    "true_severity",
    "true_urgency",
    "true_frustration",
    "pred_product",
    "pred_severity",
    "pred_urgency",
    "pred_frustration",
    "status",
    "decision",
    "minutes_ago",
]


def load_demo_rows() -> pd.DataFrame:
    """Combina el test manual con las predicciones reales de Groq."""

    manual = pd.concat(
        [read_csv(path) for path in sorted(MANUAL_TEST_DIR.glob("manual_test_*.csv"))],
        ignore_index=True,
    )
    predictions = read_csv(PREDICTIONS_PATH)
    merged = manual.merge(
        predictions,
        on="id",
        how="inner",
        suffixes=("_true", "_pred"),
        validate="one_to_one",
    )
    merged = merged.rename(
        columns={
            **{f"{field}_true": f"true_{field}" for field in FIELDS},
            **{f"{field}_pred": f"pred_{field}" for field in FIELDS},
        }
    )
    return merged.sort_values("id").reset_index(drop=True)


def build_demo_frame() -> pd.DataFrame:
    """Asigna estado, decisión y antigüedad a cada ticket."""

    merged = load_demo_rows()

    matches = (
        merged[[f"true_{field}" for field in FIELDS]].to_numpy()
        == merged[[f"pred_{field}" for field in FIELDS]].to_numpy()
    )
    all_correct = matches.all(axis=1)

    triaged = merged.index < TRIAGED_COUNT
    merged["status"] = ["triaged" if value else "waiting" for value in triaged]
    merged["decision"] = [
        ("confirmed" if is_correct else "corrected") if is_triaged else ""
        for is_triaged, is_correct in zip(triaged, all_correct, strict=True)
    ]

    waiting_count = len(merged) - TRIAGED_COUNT
    if len(WAITING_MINUTES) != waiting_count:
        raise ValueError(
            f"WAITING_MINUTES tiene {len(WAITING_MINUTES)} valores para "
            f"{waiting_count} tickets en espera"
        )

    merged["minutes_ago"] = [
        # Los triados son los más antiguos; los que esperan, recientes.
        5 + (len(merged) - index) * 12
        if index < TRIAGED_COUNT
        else WAITING_MINUTES[index - TRIAGED_COUNT]
        for index in range(len(merged))
    ]
    return merged[OUTPUT_COLUMNS]


def main() -> None:
    demo = build_demo_frame()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    demo.to_csv(OUTPUT_PATH, index=False, encoding="utf-8", lineterminator="\n")

    triaged = int((demo["status"] == "triaged").sum())
    waiting = int((demo["status"] == "waiting").sum())
    print(f"{OUTPUT_PATH}: {len(demo)} tickets ({waiting} waiting, {triaged} triaged)")


if __name__ == "__main__":
    main()
