from pathlib import Path

import pandas as pd

from ml.src.compare import (
    Approach,
    build_report,
    file_sha256,
    format_seconds,
    markdown_table,
    per_class,
    run_stats,
    score_approach,
)


def tickets() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": ["TCK-0001", "TCK-0002", "TCK-0003", "TCK-0004"],
            "product": ["Backup", "Archive", "Backup", "Archive"],
            "severity": ["high", "low", "high", "low"],
            "urgency": ["low", "low", "high", "high"],
            "frustration": ["low", "low", "high", "high"],
            "language": ["en", "en", "es", "es"],
        }
    )


def write(df: pd.DataFrame, path: Path) -> Path:
    df.to_csv(path, index=False)
    return path


def test_perfect_predictions_score_one(tmp_path: Path) -> None:
    true = tickets()
    predictions = write(true.drop(columns="language"), tmp_path / "pred.csv")
    approach = Approach("Perfecto", "ML clásico", predictions, seconds_per_ticket=0.1)

    row = score_approach(approach, true)

    assert row["f1_mean"] == 1.0
    assert row["f1_by_language"] == {"en": 1.0, "es": 1.0}
    assert row["valid_percent"] == 100.0
    assert row["seconds_per_ticket"] == 0.1
    assert row["missing_predictions"] == 0


def test_missing_predictions_are_counted(tmp_path: Path) -> None:
    true = tickets()
    partial = true.drop(columns="language").iloc[:3]
    approach = Approach("Incompleto", "ML clásico", write(partial, tmp_path / "p.csv"))

    row = score_approach(approach, true)

    assert row["missing_predictions"] == 1
    assert row["f1_mean"] < 1.0


def test_llm_time_and_validity_come_from_the_run_file(tmp_path: Path) -> None:
    run = write(
        pd.DataFrame(
            {
                "id": ["TCK-0001", "TCK-0002"],
                "elapsed_seconds": ["2.0", "4.0"],
                "valid": ["True", "False"],
            }
        ),
        tmp_path / "run.csv",
    )

    seconds, valid = run_stats(run)

    assert seconds == 3.0
    assert valid == 50.0


def test_markdown_table_uses_decimal_comma_but_keeps_model_names() -> None:
    row = {
        "name": "qwen2.5:3b",
        "kind": "LLM local",
        "f1": {"product": 0.84, "severity": 0.4, "urgency": 0.52, "frustration": 0.53},
        "f1_mean": 0.5725,
        "f1_by_language": {"en": 0.54, "es": 0.46},
        "valid_percent": 100.0,
        "seconds_per_ticket": 28.93,
    }

    table = markdown_table([row])

    assert "| qwen2.5:3b |" in table
    assert "**0,57**" in table
    assert "| 28,9 |" in table


def test_format_seconds_keeps_small_times_visible() -> None:
    assert format_seconds(None) == "—"
    assert format_seconds(0.0002) == "0,0002"
    assert format_seconds(0.034) == "0,034"
    assert format_seconds(4.219) == "4,2"


def test_file_hash_changes_when_the_file_changes(tmp_path: Path) -> None:
    path = tmp_path / "data.csv"
    path.write_text("a\n1\n", encoding="utf-8")
    before = file_sha256(path)

    path.write_text("a\n2\n", encoding="utf-8")

    assert file_sha256(path) != before


def test_per_class_gives_the_four_numbers_for_each_value() -> None:
    true = tickets()

    result = per_class(true, true.copy())

    backup = result["product"]["Backup"]
    assert backup == {"precision": 1.0, "recall": 1.0, "f1": 1.0, "support": 2}


def test_value_without_tickets_has_support_zero() -> None:
    true = tickets()

    result = per_class(true, true.copy())

    assert result["product"]["ILM"]["support"] == 0
    assert result["urgency"]["medium"]["support"] == 0


def test_confusion_matrix_shows_where_the_model_gets_confused(tmp_path: Path) -> None:
    true = tickets()
    pred = true.drop(columns="language").copy()
    pred.loc[0, "product"] = "Archive"  # era Backup y el modelo dice Archive
    approach = Approach("Un error", "ML clásico", write(pred, tmp_path / "p.csv"))

    confusion = score_approach(approach, true)["confusion"]["product"]

    labels = confusion["labels"]
    row = confusion["matrix"][labels.index("Backup")]
    assert row[labels.index("Archive")] == 1
    assert row[labels.index("Backup")] == 1


def test_report_records_which_dataset_and_files_it_used(tmp_path: Path) -> None:
    true = tickets()
    true_file = write(true, tmp_path / "manual_test_1.csv")
    predictions = write(true.drop(columns="language"), tmp_path / "pred.csv")
    approach = Approach(
        "Perfecto", "LLM en la nube", predictions, seconds_per_ticket=1.0
    )

    report = build_report(
        [approach], true, dataset="manual_test", true_files=[true_file]
    )

    assert report["dataset"] == "manual_test"
    assert report["tickets"] == 4
    assert true_file.as_posix() in report["inputs"]
    assert predictions.as_posix() in report["inputs"]
