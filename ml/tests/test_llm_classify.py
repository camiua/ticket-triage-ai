import json

import pandas as pd
import pytest

from ml.src.llm_classify import (
    CLASSIFICATION_FIELDS,
    PREDICTION_COLUMNS,
    PROMPT_FILE,
    PROMPT_PLACEHOLDERS,
    ClassificationParseError,
    ClassificationValidationError,
    DatasetError,
    build_prompt,
    classify_ticket,
    load_prompt_template,
    load_tickets,
    main,
    parse_classification,
    run_classification,
    validate_classification,
    write_predictions,
)
from ml.src.llm_client import LLMConnectionError, LLMRateLimitError
from ml.src.validate import load_labels


class MockClient:
    """Cliente simulado: devuelve respuestas prefijadas sin red ni Ollama."""

    model = "mock-model"

    def __init__(self, responses: list[object]) -> None:
        self._responses = list(responses)
        self.prompts: list[str] = []
        self.temperatures: list[float | None] = []

    def generate(self, prompt: str, *, temperature: float | None = None) -> str:
        self.prompts.append(prompt)
        self.temperatures.append(temperature)
        response = self._responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def classification_response(**changes: str) -> str:
    data = {
        "product": "Archive",
        "severity": "medium",
        "urgency": "high",
        "frustration": "low",
    }
    data.update(changes)
    return json.dumps(data)


def make_tickets(rows: int = 2) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "id": f"TCK-{index:04d}",
                "subject": f"Archive issue {index}",
                "description": f"The archive job failed with a connection error {index}.",
                "product": "Archive",
                "severity": "medium",
                "urgency": "high",
                "frustration": "low",
                "language": "en",
            }
            for index in range(1, rows + 1)
        ]
    )


@pytest.fixture
def labels() -> dict[str, list[str]]:
    return load_labels()


def test_classification_fields_are_the_four_contract_fields() -> None:
    assert CLASSIFICATION_FIELDS == ("product", "severity", "urgency", "frustration")
    assert "language" not in CLASSIFICATION_FIELDS


def test_prompt_template_has_all_placeholders() -> None:
    template = load_prompt_template()
    for placeholder in PROMPT_PLACEHOLDERS:
        assert placeholder in template


def test_build_prompt_includes_ticket_and_allowed_labels(
    labels: dict[str, list[str]],
) -> None:
    prompt = build_prompt(load_prompt_template(), make_tickets().iloc[0], labels)
    assert "Archive issue 1" in prompt
    assert "The archive job failed" in prompt
    for field_name in CLASSIFICATION_FIELDS:
        for value in labels[field_name]:
            assert value in prompt


def test_parse_classification_accepts_plain_json(labels) -> None:
    result = parse_classification(classification_response(), labels)
    assert result == {
        "product": "Archive",
        "severity": "medium",
        "urgency": "high",
        "frustration": "low",
    }


def test_parse_classification_accepts_fenced_json(labels) -> None:
    raw = f"```json\n{classification_response()}\n```"
    assert parse_classification(raw, labels)["product"] == "Archive"


def test_parse_classification_accepts_outer_whitespace(labels) -> None:
    raw = classification_response(product="  Archive  ")
    assert parse_classification(raw, labels)["product"] == "Archive"


def test_parse_classification_rejects_empty_response(labels) -> None:
    with pytest.raises(ClassificationParseError):
        parse_classification("   ", labels)


def test_parse_classification_rejects_invalid_json(labels) -> None:
    with pytest.raises(ClassificationParseError):
        parse_classification("not json", labels)


def test_parse_classification_rejects_non_object_json(labels) -> None:
    with pytest.raises(ClassificationParseError):
        parse_classification("[]", labels)


def test_parse_classification_rejects_missing_field(labels) -> None:
    data = json.loads(classification_response())
    del data["frustration"]
    with pytest.raises(
        ClassificationValidationError, match="Faltan campos: frustration"
    ):
        parse_classification(json.dumps(data), labels)


def test_parse_classification_rejects_extra_field(labels) -> None:
    data = json.loads(classification_response())
    data["language"] = "en"
    with pytest.raises(ClassificationValidationError, match="Campos no permitidos"):
        parse_classification(json.dumps(data), labels)


def test_parse_classification_rejects_invalid_label(labels) -> None:
    with pytest.raises(ClassificationValidationError, match="no es válido"):
        parse_classification(classification_response(severity="HIGH"), labels)


def test_parse_classification_rejects_non_string_value(labels) -> None:
    data = json.loads(classification_response())
    data["severity"] = 1
    with pytest.raises(ClassificationValidationError, match="debe ser texto"):
        parse_classification(json.dumps(data), labels)


def test_validate_classification_reports_multiple_problems(labels) -> None:
    data = {
        "product": "Unknown",
        "severity": "medium",
        "urgency": "high",
    }
    with pytest.raises(ClassificationValidationError) as error:
        validate_classification(data, labels)
    message = str(error.value)
    assert "Faltan campos: frustration" in message
    assert "'product' = 'Unknown'" in message


def test_load_tickets_missing_file(tmp_path) -> None:
    with pytest.raises(DatasetError, match="No existe"):
        load_tickets(tmp_path / "validation.csv")


def test_load_tickets_requires_classification_labels(tmp_path) -> None:
    path = tmp_path / "validation.csv"
    pd.DataFrame(
        [
            {
                "id": "TCK-0001",
                "subject": "Archive issue",
                "description": "The archive job failed.",
            }
        ]
    ).to_csv(path, index=False)
    with pytest.raises(DatasetError, match="Faltan columnas"):
        load_tickets(path)


def test_classify_ticket_valid(labels) -> None:
    client = MockClient([classification_response()])
    prediction = classify_ticket(
        client, load_prompt_template(), make_tickets().iloc[0], labels
    )
    assert prediction.valid
    assert prediction.attempts == 1
    assert prediction.predicted["product"] == "Archive"
    assert prediction.raw_response == classification_response()
    assert prediction.errors == []
    assert prediction.elapsed_seconds >= 0
    assert prediction.model == "mock-model"


def test_classify_ticket_requests_temperature_zero(labels) -> None:
    client = MockClient([classification_response()])
    classify_ticket(client, load_prompt_template(), make_tickets().iloc[0], labels)
    assert client.temperatures == [0]


def test_classify_ticket_retries_after_invalid_json(labels) -> None:
    client = MockClient(["not json", classification_response()])
    prediction = classify_ticket(
        client, load_prompt_template(), make_tickets().iloc[0], labels, max_attempts=2
    )
    assert prediction.valid
    assert prediction.attempts == 2
    assert prediction.errors[0].kind == "json"
    assert len(client.prompts) == 2


def test_classify_ticket_records_invalid_labels(labels) -> None:
    client = MockClient([classification_response(product="Unknown")])
    prediction = classify_ticket(
        client, load_prompt_template(), make_tickets().iloc[0], labels, max_attempts=1
    )
    assert not prediction.valid
    assert prediction.predicted == {}
    assert prediction.errors[0].kind == "labels"
    assert "no es válido" in prediction.error_text


def test_classify_ticket_records_llm_errors(labels) -> None:
    client = MockClient([LLMConnectionError("Ollama caído")])
    prediction = classify_ticket(
        client, load_prompt_template(), make_tickets().iloc[0], labels, max_attempts=1
    )
    assert not prediction.valid
    assert prediction.errors[0].kind == "llm"
    assert "Ollama caído" in prediction.error_text


def test_classify_ticket_rejects_invalid_attempts(labels) -> None:
    with pytest.raises(ValueError):
        classify_ticket(
            MockClient([]),
            load_prompt_template(),
            make_tickets().iloc[0],
            labels,
            max_attempts=0,
        )


def test_run_classification_counts_and_preserves_invalid(labels) -> None:
    client = MockClient(
        [
            classification_response(),
            classification_response(product="Unknown"),
        ]
    )
    predictions, report = run_classification(
        client,
        make_tickets(),
        load_prompt_template(),
        labels,
        max_attempts=1,
    )
    assert len(predictions) == 2
    assert report.total == 2
    assert report.valid == 1
    assert report.invalid == 1
    assert report.valid_rate == 0.5
    assert report.retries == 0
    assert report.label_errors == 1
    assert predictions[1].predicted == {}


def test_write_predictions_preserves_invalid_rows(labels, tmp_path) -> None:
    client = MockClient([classification_response(product="Unknown")])
    prediction = classify_ticket(
        client,
        load_prompt_template(),
        make_tickets(rows=1).iloc[0],
        labels,
        max_attempts=1,
    )
    output = tmp_path / "nested" / "predictions.csv"
    write_predictions([prediction], output)

    dataframe = pd.read_csv(output, dtype=str, keep_default_na=False)
    assert list(dataframe.columns) == PREDICTION_COLUMNS
    assert len(dataframe) == 1
    assert dataframe.loc[0, "valid"] == "False"
    assert dataframe.loc[0, "pred_product"] == ""
    assert dataframe.loc[0, "true_product"] == "Archive"
    assert dataframe.loc[0, "raw_response"]
    assert "labels:" in dataframe.loc[0, "errors"]


def test_main_writes_predictions_with_mocked_client(monkeypatch, tmp_path) -> None:
    input_path = tmp_path / "validation.csv"
    output_path = tmp_path / "predictions.csv"
    make_tickets(rows=1).to_csv(input_path, index=False)
    monkeypatch.setattr(
        "ml.src.llm_classify.create_client",
        lambda provider: MockClient([classification_response()]),
    )

    exit_code = main(
        [
            "--input",
            str(input_path),
            "--output",
            str(output_path),
            "--prompt",
            str(PROMPT_FILE),
            "--max-attempts",
            "1",
        ]
    )

    assert exit_code == 0
    dataframe = pd.read_csv(output_path, dtype=str, keep_default_na=False)
    assert len(dataframe) == 1
    assert dataframe.loc[0, "valid"] == "True"
    assert dataframe.loc[0, "pred_product"] == "Archive"


def test_classify_ticket_waits_on_rate_limit_then_retries(labels) -> None:
    sleeps: list[float] = []
    client = MockClient(
        [LLMRateLimitError("429", retry_after=2.5), classification_response()]
    )
    prediction = classify_ticket(
        client,
        load_prompt_template(),
        make_tickets().iloc[0],
        labels,
        max_attempts=2,
        rate_limit_max_attempts=3,
        sleep=sleeps.append,
    )
    assert prediction.valid
    assert prediction.attempts == 2
    assert sleeps == [2.5]
    assert prediction.errors[0].kind == "llm_rate_limit"


def test_classify_ticket_uses_backoff_when_retry_after_missing(labels) -> None:
    sleeps: list[float] = []
    client = MockClient(
        [
            LLMRateLimitError("429-1"),
            LLMRateLimitError("429-2"),
            classification_response(),
        ]
    )
    prediction = classify_ticket(
        client,
        load_prompt_template(),
        make_tickets().iloc[0],
        labels,
        max_attempts=2,
        rate_limit_max_attempts=4,
        sleep=sleeps.append,
    )
    assert prediction.valid
    assert sleeps == [2.0, 4.0]


def test_classify_ticket_stops_after_rate_limit_budget(labels) -> None:
    sleeps: list[float] = []
    client = MockClient(
        [
            LLMRateLimitError("429-1", retry_after=1),
            LLMRateLimitError("429-2", retry_after=1),
        ]
    )
    prediction = classify_ticket(
        client,
        load_prompt_template(),
        make_tickets().iloc[0],
        labels,
        max_attempts=2,
        rate_limit_max_attempts=2,
        sleep=sleeps.append,
    )
    assert not prediction.valid
    assert prediction.errors[-1].kind == "llm_rate_limit"
    assert sleeps == [1]
