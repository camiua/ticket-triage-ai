"""Comparativa de los cuatro enfoques y del modelo de referencia (T-1.10).

Uso (desde la raíz del repositorio):
    uv run python -m ml.src.compare

Lee las predicciones ya guardadas de cada enfoque sobre validation, las evalúa
con `evaluate.py` (T-1.7) y escribe:
- una tabla en Markdown por pantalla, para copiarla en `ml/experiments.md`;
- `ml/results/comparison_validation.json`, con las métricas y los metadatos de
  la comparativa (fecha, commit y huella de cada archivo de entrada), para las
  gráficas y, más adelante, para el panel de la aplicación.

Además escribe `ml/results/comparison_manual_test.json` con el resultado del test
manual: solo puntúa predicciones ya guardadas (T-1.10). No vuelve a ejecutar ningún
modelo ni ajusta nada con el test (D-7).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from sklearn.metrics import precision_recall_fscore_support

from ml.src.evaluate import (
    FIELDS,
    MANUAL_TEST_DIR,
    MostFrequentBaseline,
    align_by_id,
    evaluate,
    f1_by_language,
    load_labels,
    load_test,
    load_train,
    valid_rate,
)
from ml.src.validate import read_csv

PROCESSED = Path("ml/data/processed")
VALIDATION_FILE = PROCESSED / "validation.csv"
DEFAULT_OUTPUT = Path("ml/results/comparison_validation.json")
MANUAL_TEST_OUTPUT = Path("ml/results/comparison_manual_test.json")


@dataclass(frozen=True)
class Approach:
    """Un enfoque de la comparativa y dónde están sus resultados."""

    name: str
    kind: str
    predictions: Path
    # LLM: CSV de la ejecución, con `elapsed_seconds` y `valid` por ticket.
    run: Path | None = None
    # ML: segundos por ticket medidos al predecir (anotados en experiments.md).
    seconds_per_ticket: float | None = None


# Un enfoque nuevo (por ejemplo, otro modelo de Groq) se añade aquí.
APPROACHES = [
    Approach(
        name="TF-IDF + Regresión Logística",
        kind="ML clásico",
        predictions=PROCESSED / "tfidf_logistic_validation_predictions.csv",
        seconds_per_ticket=0.0002,
    ),
    Approach(
        name="Embeddings + Regresión Logística (híbrido)",
        kind="ML clásico",
        predictions=PROCESSED / "embeddings_logistic_hybrid_validation_predictions.csv",
        seconds_per_ticket=0.0340,
    ),
    Approach(
        name="qwen2.5:3b",
        kind="LLM local",
        predictions=PROCESSED / "llm_local_qwen2.5-3b_temp0_predictions_eval.csv",
        run=PROCESSED / "llm_local_qwen2.5-3b_temp0_predictions.csv",
    ),
    Approach(
        name="llama3.2:3b",
        kind="LLM local",
        predictions=PROCESSED / "llm_local_llama3.2-3b_predictions_eval.csv",
        run=PROCESSED / "llm_local_llama3.2-3b_predictions.csv",
    ),
    Approach(
        name="gpt-oss-20b (Groq)",
        kind="LLM en la nube",
        predictions=PROCESSED / "llm_cloud_gpt-oss-20b_predictions_complete_eval.csv",
        run=PROCESSED / "llm_cloud_gpt-oss-20b_predictions_complete.csv",
    ),
]

# Test manual: solo los dos LLM que se midieron en él (T-1.10).
MANUAL_TEST_APPROACHES = [
    Approach(
        name="gpt-oss-20b (Groq)",
        kind="LLM en la nube",
        predictions=PROCESSED / "llm_gpt-oss-20b_manual_test_predictions_eval.csv",
        run=PROCESSED / "llm_gpt-oss-20b_manual_test_predictions.csv",
    ),
    Approach(
        name="qwen2.5:3b",
        kind="LLM local",
        predictions=PROCESSED / "llm_qwen2.5-3b_manual_test_predictions_eval.csv",
        run=PROCESSED / "llm_qwen2.5-3b_manual_test_predictions.csv",
    ),
]


def file_sha256(path: Path) -> str:
    """Huella del archivo: si cambia un solo byte, cambia la huella."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def current_commit() -> str | None:
    """Commit de git desde el que se genera la comparativa, si se puede saber."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return result.stdout.strip()


def run_stats(run: Path) -> tuple[float, float]:
    """Segundos medios por ticket y % de respuestas válidas de una ejecución LLM."""
    data = read_csv(run)
    seconds = data["elapsed_seconds"].astype(float).mean()
    valid = 100 * (data["valid"].str.lower() == "true").mean()
    return seconds, valid


def per_class(true: pd.DataFrame, pred: pd.DataFrame) -> dict:
    """Precision, recall, F1 y número de tickets de cada valor, campo a campo."""
    labels = load_labels()
    result = {}
    for field in FIELDS:
        values = labels[field]
        precision, recall, f1, support = precision_recall_fscore_support(
            true[field], pred[field], labels=values, zero_division=0
        )
        result[field] = {
            value: {
                "precision": round(float(p), 4),
                "recall": round(float(r), 4),
                "f1": round(float(f), 4),
                "support": int(s),
            }
            for value, p, r, f, s in zip(values, precision, recall, f1, support)
        }
    return result


def score(
    name: str,
    kind: str,
    true: pd.DataFrame,
    pred: pd.DataFrame,
    seconds_per_ticket: float | None,
    valid_percent: float | None = None,
    missing: list[str] | None = None,
) -> dict:
    """Métricas de un enfoque en el formato de la comparativa."""
    results = evaluate(true, pred)
    return {
        "name": name,
        "kind": kind,
        "f1": {
            field: round(results["fields"][field]["f1_macro"], 4) for field in FIELDS
        },
        "f1_mean": round(results["f1_macro_mean"], 4),
        "f1_by_language": {
            language: round(value, 4)
            for language, value in f1_by_language(true, pred).items()
        },
        "valid_percent": round(
            valid_rate(pred) if valid_percent is None else valid_percent, 1
        ),
        "seconds_per_ticket": seconds_per_ticket,
        "missing_predictions": len(missing or []),
        "per_class": per_class(true, pred),
        "confusion": {
            field: {
                "labels": list(results["fields"][field]["confusion_matrix"].index),
                "matrix": results["fields"][field]["confusion_matrix"].values.tolist(),
            }
            for field in FIELDS
        },
    }


def score_approach(approach: Approach, true: pd.DataFrame) -> dict:
    """Evalúa las predicciones guardadas de un enfoque."""
    pred, missing = align_by_id(true, read_csv(approach.predictions))
    seconds = approach.seconds_per_ticket
    valid = None
    if approach.run is not None:
        seconds, valid = run_stats(approach.run)
    return score(approach.name, approach.kind, true, pred, seconds, valid, missing)


def compare(approaches: list[Approach], true: pd.DataFrame) -> list[dict]:
    """Modelo de referencia + cada enfoque, ordenados de mayor a menor F1 medio."""
    baseline = MostFrequentBaseline().fit(load_train())
    rows = [
        score(
            "Modelo de referencia",
            "Referencia",
            true,
            baseline.predict(true).set_axis(true.index),
            seconds_per_ticket=0.0,
        )
    ]
    rows += [score_approach(approach, true) for approach in approaches]
    return sorted(rows, key=lambda row: row["f1_mean"], reverse=True)


def decimal_comma(text: str) -> str:
    """Escribe los números con coma decimal, como el resto de `experiments.md`."""
    return text.replace(".", ",")


def format_seconds(seconds: float | None) -> str:
    if seconds is None:
        return "—"
    if seconds < 0.01:
        return decimal_comma(f"{seconds:.4f}")
    if seconds < 1:
        return decimal_comma(f"{seconds:.3f}")
    return decimal_comma(f"{seconds:.1f}")


def markdown_table(rows: list[dict]) -> str:
    """Tabla de la comparativa en Markdown, con coma decimal como el resto del documento."""
    languages = sorted({lang for row in rows for lang in row["f1_by_language"]})
    header = (
        "| Enfoque | Tipo | "
        + " | ".join(f"F1 {field}" for field in FIELDS)
        + " | **F1 medio** | "
        + " | ".join(f"F1 {lang}" for lang in languages)
        + " | Válidas | s/ticket |"
    )
    separator = "|---|---|" + "---:|" * (len(FIELDS) + 1 + len(languages) + 2)
    lines = [header, separator]
    for row in rows:
        cells = [
            row["name"],
            row["kind"],
            *[decimal_comma(f"{row['f1'][field]:.2f}") for field in FIELDS],
            decimal_comma(f"**{row['f1_mean']:.2f}**"),
            *[
                decimal_comma(f"{row['f1_by_language'].get(lang, 0):.2f}")
                for lang in languages
            ],
            f"{row['valid_percent']:.0f} %",
            format_seconds(row["seconds_per_ticket"]),
        ]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def build_report(
    approaches: list[Approach],
    true: pd.DataFrame,
    dataset: str = "validation",
    true_files: list[Path] | None = None,
) -> dict:
    """Comparativa con sus metadatos, para que se pueda rastrear de dónde sale."""
    inputs = [*(true_files or [VALIDATION_FILE]), *[a.predictions for a in approaches]]
    inputs += [a.run for a in approaches if a.run is not None]
    return {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "git_commit": current_commit(),
        "dataset": dataset,
        "tickets": len(true),
        "inputs": {str(path.as_posix()): file_sha256(path) for path in inputs},
        "results": compare(approaches, true),
    }


def write_report(report: dict, path: Path) -> None:
    """Guarda una comparativa en JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--manual-output", type=Path, default=MANUAL_TEST_OUTPUT)
    args = parser.parse_args(argv)

    true = read_csv(VALIDATION_FILE)
    report = build_report(APPROACHES, true)
    write_report(report, args.output)

    print(markdown_table(report["results"]))
    print(f"\nComparativa guardada en {args.output}")
    for row in report["results"]:
        if row["missing_predictions"]:
            print(
                f"AVISO: {row['name']} no tiene predicción para "
                f"{row['missing_predictions']} tickets (cuentan como error)."
            )

    test = load_test()
    manual = build_report(
        MANUAL_TEST_APPROACHES,
        test,
        dataset="manual_test",
        true_files=sorted(MANUAL_TEST_DIR.glob("*.csv")),
    )
    write_report(manual, args.manual_output)

    print("\nTest manual (predicciones ya guardadas, D-7):\n")
    print(markdown_table(manual["results"]))
    print(f"\nTest manual guardado en {args.manual_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
