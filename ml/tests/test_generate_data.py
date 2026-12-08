import io
import json
import urllib.error

import pandas as pd
import pytest

from ml.src.generate_data import (
    DuplicateIdError,
    SeedError,
    VariationParseError,
    VariationReport,
    build_prompt,
    build_variation,
    generate_seed_variations,
    generate_variations,
    load_existing_records,
    load_prompt_template,
    load_seeds,
    make_variation_id,
    parse_variation,
    run_generation,
    validate_records,
    write_dataset,
)
from ml.src.llm_client import (
    LLMConnectionError,
    LLMModelError,
    LLMTimeoutError,
    OllamaClient,
    available_providers,
    create_client,
    register_provider,
)
from ml.src.validate import COLUMNS


class MockClient:
    """Cliente LLM simulado: devuelve respuestas prefijadas, sin red ni claves."""

    def __init__(self, responses: list[str]) -> None:
        self._responses = list(responses)
        self.prompts: list[str] = []
        self.temperatures: list[float | None] = []

    def generate(self, prompt: str, *, temperature: float | None = None) -> str:
        self.prompts.append(prompt)
        self.temperatures.append(temperature)
        return self._responses.pop(0)


def json_response(
    subject: str = "Archived document is missing",
    description: str = "A document cannot be found in the archive search.",
) -> str:
    return json.dumps({"subject": subject, "description": description})


def make_seeds(**changes: str) -> pd.DataFrame:
    row = {
        "id": "TCK-0001",
        "subject": "Archive search fails",
        "description": "The archive search does not return the expected document.",
        "product": "Archive",
        "severity": "low",
        "urgency": "low",
        "frustration": "low",
        "language": "en",
        "source": "seed",
        "split": "train",
    }
    row.update(changes)
    return pd.DataFrame([row], columns=COLUMNS)


def test_load_seeds_reads_all_fifty() -> None:
    seeds = load_seeds()
    assert len(seeds) == 50
    for column in COLUMNS:
        assert column in seeds.columns


def test_load_seeds_without_files_raises(tmp_path) -> None:
    with pytest.raises(SeedError):
        load_seeds(tmp_path)


def test_load_seeds_missing_columns_raises(tmp_path) -> None:
    dataframe = pd.DataFrame([{"id": "TCK-0001", "subject": "Only two columns"}])
    dataframe.to_csv(tmp_path / "seeds.csv", index=False)
    with pytest.raises(SeedError):
        load_seeds(tmp_path)


def test_build_prompt_inserts_seed_values() -> None:
    template = "S={{subject}} D={{description}} L={{language}}"
    prompt = build_prompt(template, make_seeds().iloc[0])
    assert "Archive search fails" in prompt
    assert "The archive search does not return the expected document." in prompt
    assert "L=en" in prompt


def test_load_prompt_template_has_placeholders() -> None:
    template = load_prompt_template()
    assert "{{subject}}" in template
    assert "{{description}}" in template
    assert "{{language}}" in template


def test_parse_variation_accepts_plain_json() -> None:
    variation = parse_variation(json_response())
    assert variation["subject"] == "Archived document is missing"
    assert (
        variation["description"] == "A document cannot be found in the archive search."
    )


def test_parse_variation_extracts_json_from_text() -> None:
    raw = f"Here is the result:\n```json\n{json_response()}\n```"
    assert parse_variation(raw)["subject"] == "Archived document is missing"


def test_parse_variation_rejects_invalid_responses() -> None:
    with pytest.raises(VariationParseError):
        parse_variation("this is not json")
    with pytest.raises(VariationParseError):
        parse_variation(json.dumps({"subject": "Only a subject"}))


def test_build_variation_inherits_labels_and_language() -> None:
    seed = make_seeds(
        product="Data Lakes",
        severity="high",
        urgency="medium",
        frustration="low",
        language="es",
    ).iloc[0]
    record = build_variation(
        seed,
        {"subject": "Nuevo asunto", "description": "Nueva descripción del problema."},
        ticket_id="TCK-9001",
        split="validation",
    )
    assert record["id"] == "TCK-9001"
    assert record["product"] == "Data Lakes"
    assert record["severity"] == "high"
    assert record["urgency"] == "medium"
    assert record["frustration"] == "low"
    assert record["language"] == "es"
    assert record["source"] == "generated"
    assert record["split"] == "validation"


def test_generate_variations_uses_mock_client() -> None:
    client = MockClient([json_response(), json_response()])
    records = generate_variations(
        client,
        make_seeds(language="es"),
        per_seed=2,
        split="train",
        id_factory=lambda counter: f"TCK-90{counter:02d}",
        prompt_template=load_prompt_template(),
    )
    assert len(records) == 2
    assert [record["id"] for record in records] == ["TCK-9001", "TCK-9002"]
    assert all(record["language"] == "es" for record in records)
    assert all(record["product"] == "Archive" for record in records)
    assert all(record["source"] == "generated" for record in records)
    assert len(client.prompts) == 2


def test_generate_variations_retries_invalid_response() -> None:
    client = MockClient(["not json", json_response()])
    records = generate_variations(
        client,
        make_seeds(),
        per_seed=1,
        split="train",
        id_factory=lambda counter: f"TCK-90{counter:02d}",
        prompt_template=load_prompt_template(),
        max_attempts=2,
    )
    assert len(records) == 1
    assert len(client.prompts) == 2


def test_generate_variations_raises_after_invalid_attempts() -> None:
    client = MockClient(["not json", "still not json"])
    with pytest.raises(VariationParseError):
        generate_variations(
            client,
            make_seeds(),
            per_seed=1,
            split="train",
            id_factory=lambda counter: f"TCK-90{counter:02d}",
            prompt_template=load_prompt_template(),
            max_attempts=2,
        )


def test_generate_variations_detects_duplicate_ids() -> None:
    client = MockClient([json_response(), json_response()])
    with pytest.raises(DuplicateIdError):
        generate_variations(
            client,
            make_seeds(),
            per_seed=2,
            split="train",
            id_factory=lambda counter: "TCK-9001",
            prompt_template=load_prompt_template(),
        )


def test_generate_variations_detects_id_collision_with_seed() -> None:
    client = MockClient([json_response()])
    with pytest.raises(DuplicateIdError):
        generate_variations(
            client,
            make_seeds(),
            per_seed=1,
            split="train",
            id_factory=lambda counter: "TCK-0001",
            prompt_template=load_prompt_template(),
        )


def test_generate_variations_validates_with_contract_a() -> None:
    client = MockClient([json_response()])
    records = generate_variations(
        client,
        make_seeds(),
        per_seed=1,
        split="train",
        id_factory=lambda counter: f"TCK-90{counter:02d}",
        prompt_template=load_prompt_template(),
    )
    assert validate_records(records) == []


def test_validate_records_rejects_test_split_for_generated() -> None:
    client = MockClient([json_response()])
    records = generate_variations(
        client,
        make_seeds(),
        per_seed=1,
        split="test",
        id_factory=lambda counter: f"TCK-90{counter:02d}",
        prompt_template=load_prompt_template(),
    )
    assert validate_records(records) != []


def test_create_client_unknown_provider_raises() -> None:
    with pytest.raises(ValueError):
        create_client("definitely-not-registered")


def test_register_provider_allows_create_client() -> None:
    register_provider("mock-provider", lambda: MockClient([json_response()]))
    assert "mock-provider" in available_providers()
    client = create_client("mock-provider")
    assert parse_variation(client.generate("prompt"))["subject"]


def test_ollama_client_sends_prompt_and_parses_response(monkeypatch) -> None:
    calls = []

    def fake_urlopen(request, timeout=None):
        calls.append((request, timeout))
        return io.BytesIO(json.dumps({"response": json_response()}).encode())

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", fake_urlopen)
    client = OllamaClient(
        base_url="http://localhost:11434", model="qwen2.5:3b", timeout=10
    )
    assert client.generate("prompt") == json_response()
    assert calls[0][0].full_url == "http://localhost:11434/api/generate"
    assert json.loads(calls[0][0].data)["model"] == "qwen2.5:3b"
    assert calls[0][1] == 10


def test_variation_generation_uses_ollama_default_temperature(monkeypatch) -> None:
    calls = []

    def fake_urlopen(request, timeout=None):
        calls.append(json.loads(request.data.decode("utf-8")))
        return io.BytesIO(json.dumps({"response": json_response()}).encode())

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", fake_urlopen)
    client = OllamaClient(
        base_url="http://localhost:11434", model="qwen2.5:3b", timeout=10
    )
    records = generate_seed_variations(
        client,
        make_seeds().iloc[0],
        per_seed=1,
        split="train",
        prompt_template=load_prompt_template(),
    )
    assert len(records) == 1
    assert calls[0]["options"]["temperature"] == 0.9


def test_ollama_check_model(monkeypatch) -> None:
    tags = {"models": [{"name": "qwen2.5:3b"}]}
    monkeypatch.setattr(
        "ml.src.llm_client.urllib.request.urlopen",
        lambda request, timeout=None: io.BytesIO(json.dumps(tags).encode()),
    )
    OllamaClient(model="qwen2.5:3b").check_model()
    with pytest.raises(LLMModelError):
        OllamaClient(model="missing-model").check_model()


def test_ollama_client_maps_connection_errors(monkeypatch) -> None:
    def refuse(request, timeout=None):
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", refuse)
    with pytest.raises(LLMConnectionError):
        OllamaClient().generate("prompt")


def test_ollama_client_maps_timeout(monkeypatch) -> None:
    def timeout(request, timeout=None):
        raise TimeoutError

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", timeout)
    with pytest.raises(LLMTimeoutError):
        OllamaClient().generate("prompt")


def test_ollama_client_maps_missing_model(monkeypatch) -> None:
    def not_found(request, timeout=None):
        raise urllib.error.HTTPError(str(request.full_url), 404, "not found", {}, None)

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", not_found)
    with pytest.raises(LLMModelError):
        OllamaClient().generate("prompt")


def test_make_variation_id_uses_confirmed_format() -> None:
    assert make_variation_id("TCK-0001", 1) == "TCK-0001-V01"
    assert make_variation_id("TCK-0001", 8) == "TCK-0001-V08"


def test_eight_variations_per_seed_inherit_everything() -> None:
    responses = [
        json.dumps(
            {
                "subject": f"Archived file missing case {index}",
                "description": f"The archive search misses a document in case {index}.",
            }
        )
        for index in range(1, 9)
    ]
    seed = make_seeds(severity="high", urgency="medium", language="es").iloc[0]
    records = generate_seed_variations(
        MockClient(responses),
        seed,
        per_seed=8,
        split="train",
        prompt_template=load_prompt_template(),
        max_attempts=1,
    )
    assert [record["id"] for record in records] == [
        f"TCK-0001-V{index:02d}" for index in range(1, 9)
    ]
    assert all(record["language"] == "es" for record in records)
    assert all(record["severity"] == "high" for record in records)
    assert all(record["urgency"] == "medium" for record in records)
    assert all(record["product"] == "Archive" for record in records)
    assert all(record["source"] == "generated" for record in records)
    assert all(record["split"] == "train" for record in records)
    assert validate_records(records) == []


def test_resume_skips_already_generated_ids(tmp_path) -> None:
    output = tmp_path / "generated.csv"
    seed = make_seeds().iloc[0]
    existing = build_variation(
        seed,
        {
            "subject": "Existing title",
            "description": "Existing description of the issue.",
        },
        ticket_id="TCK-0001-V01",
        split="train",
    )
    write_dataset([existing], output)
    responses = [
        json.dumps(
            {
                "subject": f"Missing archived document {index}",
                "description": f"The archive search misses a document in case {index}.",
            }
        )
        for index in range(2, 9)
    ]
    records, report = run_generation(
        MockClient(responses),
        make_seeds(),
        output=output,
        prompt_template=load_prompt_template(),
        per_seed=8,
        max_attempts=1,
    )
    assert len(records) == 8
    assert len(load_existing_records(output)) == 8
    assert report.resumed == 1
    assert report.generated == 7
    assert report.skipped == 1
    assert len({record["id"] for record in records}) == 8
    assert validate_records(records) == []


def test_connection_errors_are_counted_and_not_silently_dropped() -> None:
    class FailingClient:
        def generate(self, prompt: str, *, temperature: float | None = None) -> str:
            raise LLMConnectionError("Ollama caído")

    report = VariationReport()
    records = generate_seed_variations(
        FailingClient(),
        make_seeds().iloc[0],
        per_seed=2,
        split="train",
        prompt_template=load_prompt_template(),
        max_attempts=2,
        report=report,
    )
    assert records == []
    assert report.errors == 2
    assert report.retries == 4
    assert report.failed_ids == ["TCK-0001-V01", "TCK-0001-V02"]
