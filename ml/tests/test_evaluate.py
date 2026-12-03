import pandas as pd

from ml.src.evaluate import (
    FIELDS,
    MostFrequentBaseline,
    align_by_id,
    evaluate,
    f1_by_language,
    load_test,
    timed_predict,
    valid_rate,
)


def tickets() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": ["TCK-0001", "TCK-0002", "TCK-0003", "TCK-0004"],
            "product": ["Backup", "Backup", "ILM", "Archive"],
            "severity": ["high", "low", "low", "medium"],
            "urgency": ["high", "low", "medium", "low"],
            "frustration": ["low", "low", "high", "medium"],
            "language": ["en", "en", "es", "es"],
        }
    )


def test_perfect_predictions_have_f1_one() -> None:
    true = tickets()
    results = evaluate(true, true[FIELDS])
    for field in FIELDS:
        assert results["fields"][field]["f1_macro"] == 1
    assert results["f1_macro_mean"] == 1


def test_confusion_matrix_has_all_values() -> None:
    results = evaluate(tickets(), tickets()[FIELDS])
    # 5 productos y 3 niveles, aunque no aparezcan todos en estos tickets.
    assert results["fields"]["product"]["confusion_matrix"].shape == (5, 5)
    assert results["fields"]["severity"]["confusion_matrix"].shape == (3, 3)


def test_wrong_predictions_have_low_f1() -> None:
    true = tickets()
    wrong = pd.DataFrame({field: ["xxx"] * len(true) for field in FIELDS})
    assert evaluate(true, wrong)["f1_macro_mean"] == 0


def test_baseline_predicts_most_frequent_value() -> None:
    baseline = MostFrequentBaseline().fit(tickets())
    predictions = baseline.predict(tickets())
    assert set(predictions["product"]) == {"Backup"}
    assert set(predictions["severity"]) == {"low"}
    assert len(predictions) == 4


def test_f1_by_language_returns_each_language() -> None:
    true = tickets()
    assert set(f1_by_language(true, true[FIELDS])) == {"en", "es"}


def test_timed_predict_measures_seconds_per_ticket() -> None:
    baseline = MostFrequentBaseline().fit(tickets())
    predictions, seconds = timed_predict(baseline.predict, tickets())
    assert len(predictions) == 4
    assert seconds >= 0


def test_manual_test_has_40_tickets() -> None:
    # Con los archivos reales: los dos tests manuales juntos (D-7).
    test = load_test()
    assert len(test) == 40
    assert set(test["split"]) == {"test"}


def test_align_by_id_handles_different_order() -> None:
    true = tickets()
    shuffled = true.iloc[::-1]  # mismas predicciones, en otro orden
    aligned, missing = align_by_id(true, shuffled)
    assert missing == []
    assert evaluate(true, aligned)["f1_macro_mean"] == 1


def test_missing_prediction_counts_as_error() -> None:
    true = tickets()
    aligned, missing = align_by_id(true, true.iloc[:3])
    assert missing == ["TCK-0004"]
    assert evaluate(true, aligned)["f1_macro_mean"] < 1


def test_valid_rate() -> None:
    pred = tickets()[FIELDS].copy()
    assert valid_rate(pred) == 100
    pred.loc[0, "severity"] = "alta"  # valor no permitido (Contrato D)
    assert valid_rate(pred) == 75
