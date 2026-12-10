"""Pruebas de T-1.11: endpoint de clasificación multi-clasificador (Contrato C).

Las llamadas a Groq y Ollama se sustituyen por dobles; el único clasificador
real que se ejecuta es TF-IDF, que es local y rápido.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.config import REPO_ROOT, Settings
from backend.app.main import app
from backend.app.services import classifier as classifier_service
from backend.app.services.errors import ClassifierExecutionError

client = TestClient(app)

_FIELDS = set(classifier_service.CLASSIFICATION_FIELDS)
_LABELS = json.loads((REPO_ROOT / "config" / "labels.json").read_text(encoding="utf-8"))
_VALID_RESULT = {
    "product": "Archive",
    "severity": "low",
    "urgency": "low",
    "frustration": "low",
}
_SERVICE_UNAVAILABLE = (
    "El servicio de respuestas no está disponible. Inténtalo de nuevo."
)

VALID_PAYLOAD = {
    "subject": "Cannot access archived documents",
    "description": "Since this morning the archive module returns an error for everyone.",
}


class FakeClassifier:
    """Doble de clasificador que registra sus invocaciones."""

    def __init__(
        self,
        result: dict[str, str] | None = None,
        error: Exception | None = None,
    ) -> None:
        self.result = dict(result or _VALID_RESULT)
        self.error = error
        self.calls = 0

    def classify(self, subject: str, description: str) -> dict[str, str]:
        self.calls += 1
        if self.error is not None:
            raise self.error
        return dict(self.result)


def make_settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "llm_api_key": "test-key",
        "ollama_enabled": True,
        "render": False,
        "tfidf_train_path": REPO_ROOT / "ml" / "data" / "processed" / "train.csv",
    }
    values.update(overrides)
    return Settings(**values)


def install_builder(
    monkeypatch: pytest.MonkeyPatch,
    *,
    result: dict[str, str] | None = None,
    error: Exception | None = None,
) -> tuple[list[str], list[FakeClassifier]]:
    built: list[str] = []
    created: list[FakeClassifier] = []

    def builder(name: str, current: Settings) -> FakeClassifier:
        fake = FakeClassifier(result=result, error=error)
        built.append(name)
        created.append(fake)
        return fake

    monkeypatch.setattr(classifier_service, "_build_classifier", builder)
    return built, created


def forbid_building(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    called: list[str] = []

    def builder(name: str, current: Settings) -> FakeClassifier:
        called.append(name)
        raise AssertionError(f"No se debía construir el clasificador '{name}'")

    monkeypatch.setattr(classifier_service, "_build_classifier", builder)
    return called


@pytest.fixture(autouse=True)
def _reset_classifiers(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(classifier_service, "settings", make_settings())
    classifier_service.reset_classifiers()
    yield
    classifier_service.reset_classifiers()


def test_groq_is_the_default_classifier(monkeypatch: pytest.MonkeyPatch) -> None:
    built, _ = install_builder(monkeypatch)

    response = client.post("/api/tickets/classify", json=VALID_PAYLOAD)

    assert response.status_code == 200
    assert built == ["groq"]
    assert set(response.json()) == _FIELDS | {"team"}


def test_groq_can_be_selected_explicitly(monkeypatch: pytest.MonkeyPatch) -> None:
    built, _ = install_builder(monkeypatch)

    response = client.post(
        "/api/tickets/classify", json={**VALID_PAYLOAD, "classifier": "groq"}
    )

    assert response.status_code == 200
    assert built == ["groq"]


def test_tfidf_can_be_selected(monkeypatch: pytest.MonkeyPatch) -> None:
    built, _ = install_builder(monkeypatch)

    response = client.post(
        "/api/tickets/classify", json={**VALID_PAYLOAD, "classifier": "tfidf"}
    )

    assert response.status_code == 200
    assert built == ["tfidf"]


def test_qwen_can_be_selected_locally(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        classifier_service, "settings", make_settings(ollama_enabled=True, render=False)
    )
    built, _ = install_builder(monkeypatch)

    response = client.post(
        "/api/tickets/classify", json={**VALID_PAYLOAD, "classifier": "qwen"}
    )

    assert response.status_code == 200
    assert built == ["qwen"]


def test_qwen_is_unavailable_on_render(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        classifier_service, "settings", make_settings(ollama_enabled=True, render=True)
    )
    called = forbid_building(monkeypatch)

    response = client.post(
        "/api/tickets/classify", json={**VALID_PAYLOAD, "classifier": "qwen"}
    )

    assert response.status_code == 503
    assert response.json()["detail"] == _SERVICE_UNAVAILABLE
    assert called == []


def test_unknown_classifier_is_rejected_with_422() -> None:
    response = client.post(
        "/api/tickets/classify", json={**VALID_PAYLOAD, "classifier": "banana"}
    )

    assert response.status_code == 422
    assert "classifier" in response.json()["detail"]


@pytest.mark.parametrize("classifier", ["groq", "tfidf", "qwen"])
def test_all_classifiers_return_the_four_contract_fields(
    monkeypatch: pytest.MonkeyPatch, classifier: str
) -> None:
    install_builder(monkeypatch)

    response = client.post(
        "/api/tickets/classify", json={**VALID_PAYLOAD, "classifier": classifier}
    )

    assert response.status_code == 200
    data = response.json()
    assert set(data) == _FIELDS | {"team"}
    assert data["product"] in _LABELS["product"]
    for field in ("severity", "urgency", "frustration"):
        assert data[field] in _LABELS[field]


def test_execution_error_is_reported_as_503(monkeypatch: pytest.MonkeyPatch) -> None:
    install_builder(monkeypatch, error=ClassifierExecutionError("boom"))

    response = client.post(
        "/api/tickets/classify", json={**VALID_PAYLOAD, "classifier": "groq"}
    )

    assert response.status_code == 503
    assert response.json()["detail"] == _SERVICE_UNAVAILABLE


def test_groq_without_api_key_is_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(classifier_service, "settings", make_settings(llm_api_key=""))
    called = forbid_building(monkeypatch)

    response = client.post("/api/tickets/classify", json=VALID_PAYLOAD)

    assert response.status_code == 503
    assert response.json()["detail"] == _SERVICE_UNAVAILABLE
    assert called == []


def test_tfidf_without_train_file_is_unavailable(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        classifier_service,
        "settings",
        make_settings(tfidf_train_path=tmp_path / "missing.csv"),
    )
    called = forbid_building(monkeypatch)

    response = client.post(
        "/api/tickets/classify", json={**VALID_PAYLOAD, "classifier": "tfidf"}
    )

    assert response.status_code == 503
    assert response.json()["detail"] == _SERVICE_UNAVAILABLE
    assert called == []


def test_classifier_is_loaded_only_once(monkeypatch: pytest.MonkeyPatch) -> None:
    built, created = install_builder(monkeypatch)

    first = client.post("/api/tickets/classify", json=VALID_PAYLOAD)
    second = client.post("/api/tickets/classify", json=VALID_PAYLOAD)

    assert first.status_code == 200
    assert second.status_code == 200
    assert built == ["groq"]
    assert len(created) == 1
    assert created[0].calls == 2


def test_availability_rules() -> None:
    assert classifier_service.is_available("groq", make_settings(llm_api_key="x"))
    assert not classifier_service.is_available("groq", make_settings(llm_api_key=""))
    assert classifier_service.is_available("tfidf", make_settings())
    assert not classifier_service.is_available(
        "tfidf", make_settings(tfidf_train_path=Path("missing.csv"))
    )
    assert classifier_service.is_available(
        "qwen", make_settings(ollama_enabled=True, render=False)
    )
    assert not classifier_service.is_available(
        "qwen", make_settings(ollama_enabled=False, render=False)
    )
    assert not classifier_service.is_available(
        "qwen", make_settings(ollama_enabled=True, render=True)
    )


def test_stub_classifier_is_retained() -> None:
    result = classifier_service.StubClassifier().classify(
        VALID_PAYLOAD["subject"], VALID_PAYLOAD["description"]
    )

    assert set(result) == _FIELDS
    assert result["product"] in _LABELS["product"]


def test_tfidf_classifier_produces_contract_fields() -> None:
    from backend.app.services.tfidf import TfidfClassifier

    result = TfidfClassifier(make_settings()).classify(
        VALID_PAYLOAD["subject"], VALID_PAYLOAD["description"]
    )

    assert set(result) == _FIELDS
    assert result["product"] in _LABELS["product"]
    for field in ("severity", "urgency", "frustration"):
        assert result[field] in _LABELS[field]


def test_tfidf_classifier_is_cached_and_reused() -> None:
    from backend.app.services.tfidf import TfidfClassifier

    first = classifier_service.get_classifier("tfidf")
    second = classifier_service.get_classifier("tfidf")

    assert isinstance(first, TfidfClassifier)
    assert first is second


def test_llm_classifier_reuses_prompt_and_parses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from backend.app.services.llm import LLMClassifier
    from ml.src import llm_client

    captured: dict[str, object] = {}

    class FakeGroq:
        def __init__(self, **kwargs: object) -> None:
            captured["init"] = kwargs

        def generate(self, prompt: str, *, temperature: float | None = None) -> str:
            captured["temperature"] = temperature
            captured["prompt"] = prompt
            return (
                '{"product": "Archive", "severity": "low", '
                '"urgency": "medium", "frustration": "high"}'
            )

    monkeypatch.setattr(llm_client, "GroqClient", FakeGroq)

    result = LLMClassifier("groq", make_settings()).classify(
        "Archive is down",
        "Nobody can access archived documents right now.",
    )

    assert captured["temperature"] == 0
    assert "Archive" in str(captured["prompt"])
    assert result == {
        "product": "Archive",
        "severity": "low",
        "urgency": "medium",
        "frustration": "high",
    }


def test_llm_classifier_wraps_provider_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from backend.app.services.llm import LLMClassifier
    from ml.src import llm_client

    class FailingGroq:
        def __init__(self, **kwargs: object) -> None:
            pass

        def generate(self, prompt: str, *, temperature: float | None = None) -> str:
            raise llm_client.LLMConnectionError("down")

    monkeypatch.setattr(llm_client, "GroqClient", FailingGroq)

    with pytest.raises(ClassifierExecutionError):
        LLMClassifier("groq", make_settings()).classify(
            "Archive is down",
            "Nobody can access archived documents right now.",
        )


def test_classify_rejects_subject_outside_contract_length() -> None:
    response = client.post(
        "/api/tickets/classify",
        json={"subject": "Hi", "description": VALID_PAYLOAD["description"]},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "El ticket no es válido: subject"


def test_classify_rejects_description_outside_contract_length() -> None:
    response = client.post(
        "/api/tickets/classify",
        json={"subject": VALID_PAYLOAD["subject"], "description": "too short"},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "El ticket no es válido: description"


def test_classify_rejects_missing_fields() -> None:
    response = client.post("/api/tickets/classify", json={"subject": "Valid subject"})

    assert response.status_code == 422
    assert response.json()["detail"].startswith("El ticket no es válido:")


def test_classify_rejects_malformed_json() -> None:
    response = client.post(
        "/api/tickets/classify",
        content="{not json",
        headers={"content-type": "application/json"},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "El ticket no es válido: ticket"
