import pandas as pd

from ml.src.validate import load_labels, validate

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
