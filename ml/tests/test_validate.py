import pandas as pd

from ml.src.validate import (
    is_cv_predictions_csv,
    is_cv_results_csv,
    is_prediction_eval_csv,
    is_prediction_run_csv,
    load_labels,
    validate,
    validate_file,
)

LABELS = load_labels()


def valid_row(**changes: str) -> dict[str, str]:
    """Una fila que cumple el Contrato A. Cada test cambia solo lo que quiere probar."""
    row = {
        "id": "TCK-0001",
        "subject": "Backup failed last night",
        "description": "The CxLink Backup job failed on our production system.",
        "product": "Backup",
        "severity": "high",
        "urgency": "high",
        "frustration": "low",
        "language": "en",
        "source": "seed",
        "split": "train",
    }
    row.update(changes)
    return row


def valid_cv_result_row(**changes: str) -> dict[str, str]:
    row = {
        "config": "C=1/balanced",
        "C": "1.0",
        "class_weight": "balanced",
        "f1_product": "0.8",
        "f1_severity": "0.5",
        "f1_urgency": "0.5",
        "f1_frustration": "0.5",
        "f1_mean": "0.575",
        "f1_mean_target3": "0.5",
        "worst_field_f1": "0.5",
        "f1_en": "0.6",
        "f1_es": "0.6",
    }
    row.update(changes)
    return row


def valid_cv_prediction_row(**changes: str) -> dict[str, str]:
    row = {
        "config": "C=1/balanced",
        "C": "1.0",
        "class_weight": "balanced",
        "id": "TCK-0001",
        "language": "en",
        "true_product": "Archive",
        "true_severity": "low",
        "true_urgency": "low",
        "true_frustration": "low",
        "pred_product": "Archive",
        "pred_severity": "low",
        "pred_urgency": "low",
        "pred_frustration": "low",
    }
    row.update(changes)
    return row


def test_valid_csv_has_no_errors() -> None:
    df = pd.DataFrame([valid_row(), valid_row(id="TCK-0002", language="es")])
    assert validate(df, LABELS) == []


def test_missing_column() -> None:
    df = pd.DataFrame([valid_row()]).drop(columns=["urgency"])
    errors = validate(df, LABELS)
    assert errors == ["Faltan columnas: urgency"]


def test_value_not_allowed() -> None:
    df = pd.DataFrame([valid_row(severity="alta")])
    errors = validate(df, LABELS)
    assert len(errors) == 1
    assert "'severity' = 'alta' no es válido" in errors[0]


def test_empty_field() -> None:
    df = pd.DataFrame([valid_row(description="")])
    errors = validate(df, LABELS)
    assert any("'description' está vacío" in error for error in errors)


def test_subject_too_short() -> None:
    df = pd.DataFrame([valid_row(subject="Hi")])
    errors = validate(df, LABELS)
    assert len(errors) == 1
    assert "'subject' tiene 2 caracteres" in errors[0]


def test_duplicated_id() -> None:
    df = pd.DataFrame([valid_row(), valid_row()])
    assert validate(df, LABELS) == ["El id 'TCK-0001' está repetido"]


def test_manual_test_must_be_in_test_split() -> None:
    df = pd.DataFrame([valid_row(source="manual_test", split="train")])
    errors = validate(df, LABELS)
    assert len(errors) == 1
    assert "no es compatible" in errors[0]


def test_only_manual_test_in_test_split() -> None:
    df = pd.DataFrame([valid_row(source="seed", split="test")])
    errors = validate(df, LABELS)
    assert len(errors) == 1
    assert "no es compatible" in errors[0]


def test_prediction_eval_csv_is_detected() -> None:
    columns = ["id", "product", "severity", "urgency", "frustration"]
    assert is_prediction_eval_csv(columns)
    assert not is_prediction_run_csv(columns)
    assert not is_cv_results_csv(columns)
    assert not is_cv_predictions_csv(columns)


def test_prediction_run_csv_is_detected() -> None:
    columns = [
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
    assert is_prediction_run_csv(columns)
    assert not is_prediction_eval_csv(columns)


def test_cv_results_csv_is_detected() -> None:
    columns = [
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
    assert is_cv_results_csv(columns)
    assert not is_cv_predictions_csv(columns)
    assert not is_prediction_eval_csv(columns)


def test_cv_predictions_csv_is_detected() -> None:
    columns = [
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
    assert is_cv_predictions_csv(columns)
    assert not is_cv_results_csv(columns)
    assert not is_prediction_run_csv(columns)


def test_validate_file_accepts_prediction_eval_csv(tmp_path) -> None:
    path = tmp_path / "llm_local_predictions_eval.csv"
    pd.DataFrame(
        [
            {
                "id": "TCK-0001",
                "product": "Archive",
                "severity": "medium",
                "urgency": "high",
                "frustration": "low",
            },
            {
                "id": "TCK-0002",
                "product": "",
                "severity": "",
                "urgency": "",
                "frustration": "",
            },
        ]
    ).to_csv(path, index=False)

    assert validate_file(path, LABELS) == []


def test_validate_file_accepts_prediction_run_csv(tmp_path) -> None:
    path = tmp_path / "llm_local_predictions.csv"
    pd.DataFrame(
        [
            {
                "id": "TCK-0001",
                "subject": "Archive issue",
                "description": "The archive job failed with a connection error.",
                "language": "en",
                "model": "qwen2.5:3b",
                "true_product": "Archive",
                "true_severity": "medium",
                "true_urgency": "high",
                "true_frustration": "low",
                "pred_product": "Archive",
                "pred_severity": "medium",
                "pred_urgency": "high",
                "pred_frustration": "low",
                "valid": "True",
                "attempts": "1",
                "elapsed_seconds": "1.23",
                "errors": "",
                "raw_response": '{"product":"Archive"}',
            }
        ]
    ).to_csv(path, index=False)

    assert validate_file(path, LABELS) == []


def test_validate_file_rejects_invalid_prediction_run_csv(tmp_path) -> None:
    path = tmp_path / "llm_local_predictions.csv"
    pd.DataFrame(
        [
            {
                "id": "TCK-0001",
                "subject": "Archive issue",
                "description": "The archive job failed with a connection error.",
                "language": "en",
                "model": "qwen2.5:3b",
                "true_product": "Archive",
                "true_severity": "medium",
                "true_urgency": "high",
                "true_frustration": "low",
                "pred_product": "",
                "pred_severity": "",
                "pred_urgency": "",
                "pred_frustration": "",
                "valid": "maybe",
                "attempts": "one",
                "elapsed_seconds": "",
                "errors": "bad",
                "raw_response": "",
            }
        ]
    ).to_csv(path, index=False)

    errors = validate_file(path, LABELS)
    assert any("'valid' = 'maybe' no es válido" in error for error in errors)
    assert any("'attempts' debe ser un entero" in error for error in errors)
    assert any("'elapsed_seconds' está vacío" in error for error in errors)


def test_validate_file_accepts_cv_results_csv(tmp_path) -> None:
    path = tmp_path / "embeddings_logistic_cv_results.csv"
    pd.DataFrame(
        [
            valid_cv_result_row(),
            valid_cv_result_row(
                config="C=0.1/none",
                C="0.1",
                class_weight="none",
                f1_product="0.7",
                f1_mean="0.4",
            ),
        ]
    ).to_csv(path, index=False)

    assert validate_file(path, LABELS) == []


def test_validate_file_rejects_invalid_cv_results_csv(tmp_path) -> None:
    path = tmp_path / "embeddings_logistic_cv_results.csv"
    pd.DataFrame(
        [
            valid_cv_result_row(),
            valid_cv_result_row(
                config="C=1/balanced",
                class_weight="weighted",
                C="0",
                f1_product="1.2",
                f1_en="",
            ),
        ]
    ).to_csv(path, index=False)

    errors = validate_file(path, LABELS)
    assert any("configuración 'C=1/balanced' está repetida" in e for e in errors)
    assert any("'class_weight' = 'weighted' no es válido" in e for e in errors)
    assert any("'C' = '0' no es un número válido" in e for e in errors)
    assert any(
        "'f1_product' = '1.2' debe ser un número entre 0 y 1" in e for e in errors
    )
    assert any("'f1_en' está vacío" in e for e in errors)


def test_validate_file_accepts_cv_predictions_csv(tmp_path) -> None:
    path = tmp_path / "embeddings_logistic_cv_predictions.csv"
    pd.DataFrame(
        [
            valid_cv_prediction_row(),
            valid_cv_prediction_row(id="TCK-0002", pred_product="Data Lakes"),
            valid_cv_prediction_row(
                config="C=0.1/none",
                C="0.1",
                class_weight="none",
                id="TCK-0001",
            ),
        ]
    ).to_csv(path, index=False)

    assert validate_file(path, LABELS) == []


def test_validate_file_rejects_invalid_cv_predictions_csv(tmp_path) -> None:
    path = tmp_path / "embeddings_logistic_cv_predictions.csv"
    pd.DataFrame(
        [
            valid_cv_prediction_row(),
            valid_cv_prediction_row(
                class_weight="weighted",
                C="oops",
                language="fr",
                true_product="Nope",
                pred_urgency="urgent",
                id="",
            ),
        ]
    ).to_csv(path, index=False)

    errors = validate_file(path, LABELS)
    assert any("'class_weight' = 'weighted' no es válido" in e for e in errors)
    assert any("'C' = 'oops' no es un número válido" in e for e in errors)
    assert any("'language' = 'fr' no es válido" in e for e in errors)
    assert any("'true_product' = 'Nope' no es válido" in e for e in errors)
    assert any("'pred_urgency' = 'urgent' no es válido" in e for e in errors)
    assert any("'id' está vacío" in e for e in errors)


def test_validate_file_rejects_duplicate_cv_prediction_config_id(tmp_path) -> None:
    path = tmp_path / "embeddings_logistic_cv_predictions.csv"
    pd.DataFrame(
        [
            valid_cv_prediction_row(),
            valid_cv_prediction_row(pred_severity="medium"),
        ]
    ).to_csv(path, index=False)

    errors = validate_file(path, LABELS)
    assert errors == [
        "La combinación config/id 'C=1/balanced' + 'TCK-0001' está repetida"
    ]


def test_validate_file_keeps_dataset_contract_validation(tmp_path) -> None:
    path = tmp_path / "train.csv"
    pd.DataFrame([valid_row(severity="alta")]).to_csv(path, index=False)

    errors = validate_file(path, LABELS)
    assert len(errors) == 1
    assert "'severity' = 'alta' no es válido" in errors[0]
