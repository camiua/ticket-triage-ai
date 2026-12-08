import json
from pathlib import Path

import pandas as pd
import pytest

from ml.src import llm_client, manual_test_llm
from ml.src.manual_test_llm import main, model_slug, output_paths, to_eval_frame


class FakeClient:
    """Responde siempre lo mismo, sin red ni Ollama."""

    def generate(self, prompt: str, **kwargs: object) -> str:
        return json.dumps(
            {
                "product": "Backup",
                "severity": "low",
                "urgency": "low",
                "frustration": "low",
            }
        )


def test_model_slug_makes_safe_file_names() -> None:
    assert model_slug("openai/gpt-oss-20b") == "gpt-oss-20b"
    assert model_slug("qwen2.5:3b") == "qwen2.5-3b"


def test_output_paths_are_separate_from_validation_files() -> None:
    run, evaluation = output_paths("qwen2.5:3b")

    assert run.name == "llm_qwen2.5-3b_manual_test_predictions.csv"
    assert evaluation.name == "llm_qwen2.5-3b_manual_test_predictions_eval.csv"


def test_to_eval_frame_keeps_id_and_the_four_fields() -> None:
    run = pd.DataFrame(
        {
            "id": ["TCK-0101"],
            "true_product": ["Backup"],
            "pred_product": ["Archive"],
            "pred_severity": ["low"],
            "pred_urgency": ["high"],
            "pred_frustration": ["medium"],
            "elapsed_seconds": ["1.0"],
        }
    )

    evaluation = to_eval_frame(run)

    assert list(evaluation.columns) == [
        "id",
        "product",
        "severity",
        "urgency",
        "frustration",
    ]
    assert evaluation.iloc[0].tolist() == [
        "TCK-0101",
        "Archive",
        "low",
        "high",
        "medium",
    ]


def test_main_classifies_the_whole_manual_test(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    llm_client.register_provider("fake", FakeClient)
    monkeypatch.setattr(manual_test_llm, "PROCESSED", tmp_path)
    monkeypatch.setenv("LLM_MODEL", "sin-cambios")

    exit_code = main(["--provider", "fake", "--model", "fake-model"])

    evaluation = pd.read_csv(
        tmp_path / "llm_fake-model_manual_test_predictions_eval.csv", dtype=str
    )
    assert exit_code == 0
    assert len(evaluation) == 40
    assert evaluation["id"].is_unique
