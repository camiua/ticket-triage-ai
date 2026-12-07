import pandas as pd
import pytest

from ml.src.predictions_for_evaluate import AdapterError, to_evaluate_format


def test_renames_prediction_columns_and_preserves_invalid_rows() -> None:
    predictions = pd.DataFrame(
        {
            "id": ["TCK-0001", "TCK-0002"],
            "pred_product": ["Archive", ""],
            "pred_severity": ["medium", ""],
            "pred_urgency": ["high", ""],
            "pred_frustration": ["low", ""],
            "valid": ["True", "False"],
        }
    )

    adapted = to_evaluate_format(predictions)

    assert list(adapted.columns) == [
        "id",
        "product",
        "severity",
        "urgency",
        "frustration",
    ]
    assert adapted.loc[0, "product"] == "Archive"
    assert adapted.loc[1, "product"] == ""
    assert adapted.loc[1, "frustration"] == ""


def test_rejects_missing_prediction_columns() -> None:
    with pytest.raises(AdapterError, match="Faltan columnas"):
        to_evaluate_format(pd.DataFrame({"id": ["TCK-0001"]}))
