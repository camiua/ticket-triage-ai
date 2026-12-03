"""Evaluación común a los cuatro enfoques (T-1.7) y modelo de referencia.

Uso (desde la raíz del repositorio):
    uv run python -m ml.src.evaluate
        Modelo de referencia (predice siempre el valor más frecuente de cada campo
        en train), con sus métricas en validation y en el test manual.

    uv run python -m ml.src.evaluate --predictions ml/data/predictions/qwen2.5-3b_validation.csv
        Evalúa un CSV de predicciones (columnas: id y los cuatro campos) contra
        validation. Con --dataset test, contra el test manual.

Los demás enfoques reutilizan estas funciones: cada uno solo tiene que devolver
una tabla con las columnas de FIELDS, una fila por ticket.
"""

import argparse
import time
from collections.abc import Callable
from pathlib import Path

import pandas as pd
from sklearn.metrics import confusion_matrix, f1_score

from ml.src.validate import load_labels, read_csv

# Los cuatro campos que predice TriageAI (Contrato A).
FIELDS = ["product", "severity", "urgency", "frustration"]

PROCESSED_DIR = Path("ml/data/processed")
MANUAL_TEST_DIR = Path("ml/data/manual_test")

# Un enfoque recibe tickets (asunto y descripción) y devuelve los cuatro campos.
Predictor = Callable[[pd.DataFrame], pd.DataFrame]


def load_train() -> pd.DataFrame:
    return read_csv(PROCESSED_DIR / "train.csv")


def load_validation() -> pd.DataFrame:
    return read_csv(PROCESSED_DIR / "validation.csv")


def load_test() -> pd.DataFrame:
    """El test manual: solo para la medición final, nunca para entrenar ni ajustar (D-7)."""
    files = sorted(MANUAL_TEST_DIR.glob("*.csv"))
    return pd.concat([read_csv(path) for path in files], ignore_index=True)


def align_by_id(
    true: pd.DataFrame, pred: pd.DataFrame
) -> tuple[pd.DataFrame, list[str]]:
    """Ordena las predicciones como los tickets reales, emparejando por id.

    Un ticket sin predicción se deja vacío, así que cuenta como error (Contrato D).
    Devuelve las predicciones alineadas y la lista de ids que faltaban.
    """
    aligned = true[["id"]].merge(pred[["id", *FIELDS]], on="id", how="left").fillna("")
    predicted_ids = set(pred["id"])
    missing = [ticket_id for ticket_id in true["id"] if ticket_id not in predicted_ids]
    return aligned.set_index(true.index), missing


def valid_rate(pred: pd.DataFrame) -> float:
    """% de predicciones con los cuatro campos dentro de los valores permitidos."""
    labels = load_labels()
    valid = pd.Series(True, index=pred.index)
    for field in FIELDS:
        valid &= pred[field].isin(labels[field])
    return 100 * valid.mean()


def evaluate(true: pd.DataFrame, pred: pd.DataFrame) -> dict:
    """F1 macro y matriz de confusión de cada campo, y F1 macro medio de los cuatro."""
    labels = load_labels()
    results: dict = {"fields": {}}
    for field in FIELDS:
        values = labels[field]
        results["fields"][field] = {
            # El F1 se calcula sobre los valores permitidos que aparecen en estos tickets.
            # Un valor no permitido (o vacío) cuenta como fallo, pero no como una clase más.
            "f1_macro": f1_score(
                true[field],
                pred[field],
                labels=[v for v in values if v in set(true[field]) | set(pred[field])],
                average="macro",
                zero_division=0,
            ),
            # La matriz incluye todos los valores posibles, para que tenga siempre el mismo tamaño.
            "confusion_matrix": pd.DataFrame(
                confusion_matrix(true[field], pred[field], labels=values),
                index=values,
                columns=values,
            ),
        }
    results["f1_macro_mean"] = sum(
        r["f1_macro"] for r in results["fields"].values()
    ) / len(FIELDS)
    return results


def f1_by_language(true: pd.DataFrame, pred: pd.DataFrame) -> dict[str, float]:
    """F1 macro medio de los cuatro campos, por idioma (§1.5 de la spec)."""
    pred = pred.set_axis(true.index)
    return {
        language: evaluate(
            true[true["language"] == language], pred[true["language"] == language]
        )["f1_macro_mean"]
        for language in sorted(true["language"].unique())
    }


def timed_predict(
    predictor: Predictor, tickets: pd.DataFrame
) -> tuple[pd.DataFrame, float]:
    """Ejecuta un enfoque y mide los segundos por ticket (se comparan en T-1.10)."""
    start = time.perf_counter()
    predictions = predictor(tickets)
    seconds_per_ticket = (time.perf_counter() - start) / len(tickets)
    return predictions, seconds_per_ticket


class MostFrequentBaseline:
    """Modelo de referencia: predice siempre el valor más frecuente de cada campo en train.

    Sirve para comprobar que los enfoques aprenden algo de verdad: deben superarlo claramente.
    """

    def fit(self, train: pd.DataFrame) -> "MostFrequentBaseline":
        self.most_frequent = {field: train[field].mode()[0] for field in FIELDS}
        return self

    def predict(self, tickets: pd.DataFrame) -> pd.DataFrame:
        return pd.DataFrame(
            {
                field: [value] * len(tickets)
                for field, value in self.most_frequent.items()
            }
        )


def print_report(
    name: str,
    true: pd.DataFrame,
    pred: pd.DataFrame,
    seconds_per_ticket: float | None = None,
) -> None:
    results = evaluate(true, pred)
    print(f"\n=== {name} ({len(true)} tickets) ===")
    for field, r in results["fields"].items():
        print(f"{field:12} F1 macro: {r['f1_macro']:.2f}")
    print(f"{'MEDIA':12} F1 macro: {results['f1_macro_mean']:.2f}")
    for language, f1 in f1_by_language(true, pred).items():
        print(f"  idioma {language}: {f1:.2f}")
    print(f"  respuestas válidas: {valid_rate(pred):.0f} %")
    if seconds_per_ticket is not None:
        print(f"  segundos por ticket: {seconds_per_ticket:.4f}")


def evaluate_predictions_file(path: Path, dataset: str) -> None:
    """Evalúa un CSV de predicciones guardado (por ejemplo, de un LLM) sin volver a ejecutarlo."""
    true = load_validation() if dataset == "validation" else load_test()
    pred, missing = align_by_id(true, read_csv(path))
    if missing:
        print(
            f"AVISO: faltan {len(missing)} predicciones (cuentan como error): {', '.join(missing[:10])}"
        )
    print_report(f"{path.name} · {dataset}", true, pred)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--predictions", type=Path, help="CSV de predicciones: id y los cuatro campos"
    )
    parser.add_argument(
        "--dataset", choices=["validation", "test"], default="validation"
    )
    args = parser.parse_args()

    if args.predictions:
        evaluate_predictions_file(args.predictions, args.dataset)
        return

    baseline = MostFrequentBaseline().fit(load_train())
    print("Modelo de referencia (valor más frecuente):", baseline.most_frequent)
    for name, data in [("validation", load_validation()), ("test manual", load_test())]:
        predictions, seconds = timed_predict(baseline.predict, data)
        print_report(name, data, predictions, seconds)


if __name__ == "__main__":
    main()
