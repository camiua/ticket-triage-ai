import io
import json
import urllib.error

import pytest

from ml.src.llm_client import (
    DEFAULT_GROQ_MODEL,
    DEFAULT_GROQ_TEMPERATURE,
    DEFAULT_OLLAMA_TEMPERATURE,
    GroqClient,
    LLMAuthError,
    LLMConnectionError,
    LLMModelError,
    LLMRateLimitError,
    LLMResponseError,
    LLMTimeoutError,
    OllamaClient,
    available_providers,
    create_client,
)


class _FakeResponse:
    def __init__(self, payload: dict):
        self._body = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def test_groq_provider_is_registered() -> None:
    assert "groq" in available_providers()
    client = create_client("groq")
    assert isinstance(client, GroqClient)


def test_groq_requires_api_key(monkeypatch) -> None:
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    client = GroqClient(api_key="")
    with pytest.raises(LLMAuthError, match="Falta LLM_API_KEY"):
        client.generate("hola")


def test_groq_generate_sends_request_and_parses_response(monkeypatch) -> None:
    captured = {}

    def fake_urlopen(request, timeout=None):
        captured["url"] = request.full_url
        captured["timeout"] = timeout
        captured["auth"] = request.headers.get("Authorization")
        captured["content_type"] = request.headers.get("Content-type")
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return _FakeResponse(
            {
                "choices": [
                    {
                        "message": {
                            "content": '{"product":"Archive","severity":"low","urgency":"low","frustration":"low"}'
                        }
                    }
                ]
            }
        )

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", fake_urlopen)
    client = GroqClient(api_key="test-key", model="openai/gpt-oss-20b", timeout=30)
    result = client.generate("clasifica este ticket")

    assert result.startswith("{")
    assert captured["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert captured["timeout"] == 30
    assert captured["auth"] == "Bearer test-key"
    assert captured["content_type"] == "application/json"
    assert captured["body"]["model"] == "openai/gpt-oss-20b"
    assert captured["body"]["messages"] == [
        {"role": "user", "content": "clasifica este ticket"}
    ]
    assert captured["body"]["temperature"] == 0


def test_groq_generate_uses_default_model(monkeypatch) -> None:
    monkeypatch.delenv("LLM_MODEL", raising=False)
    captured = {}

    def fake_urlopen(request, timeout=None):
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return _FakeResponse({"choices": [{"message": {"content": "{}"}}]})

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", fake_urlopen)
    client = GroqClient(api_key="test-key")
    client.generate("hola")
    assert captured["body"]["model"] == DEFAULT_GROQ_MODEL


@pytest.mark.parametrize("status", [401, 403])
def test_groq_maps_auth_errors(monkeypatch, status: int) -> None:
    def fake_urlopen(request, timeout=None):
        raise urllib.error.HTTPError(
            request.full_url, status, "unauthorized", {}, io.BytesIO(b"nope")
        )

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", fake_urlopen)
    client = GroqClient(api_key="bad-key")
    with pytest.raises(LLMAuthError, match="autenticaci"):
        client.generate("hola")


def test_groq_maps_rate_limit(monkeypatch) -> None:
    headers = {"Retry-After": "12"}

    def fake_urlopen(request, timeout=None):
        raise urllib.error.HTTPError(
            request.full_url, 429, "too many", headers, io.BytesIO(b"slow down")
        )

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", fake_urlopen)
    client = GroqClient(api_key="test-key")
    with pytest.raises(LLMRateLimitError, match="429") as exc:
        client.generate("hola")
    assert exc.value.retry_after == 12.0


def test_groq_maps_rate_limit_from_body_when_header_missing(monkeypatch) -> None:
    body = b'{"error":{"message":"Rate limit reached ... Please try again in 2.67s.","type":"tokens","code":"rate_limit_exceeded"}}'

    def fake_urlopen(request, timeout=None):
        raise urllib.error.HTTPError(
            request.full_url, 429, "too many", {}, io.BytesIO(body)
        )

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", fake_urlopen)
    client = GroqClient(api_key="test-key")
    with pytest.raises(LLMRateLimitError) as exc:
        client.generate("hola")
    assert exc.value.retry_after == 2.67
    assert "rate_limit_exceeded" in str(exc.value)


def test_groq_maps_timeout(monkeypatch) -> None:
    def fake_urlopen(request, timeout=None):
        raise TimeoutError("timed out")

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", fake_urlopen)
    client = GroqClient(api_key="test-key")
    with pytest.raises(LLMTimeoutError, match="Timeout"):
        client.generate("hola")


def test_groq_maps_connection_error(monkeypatch) -> None:
    def fake_urlopen(request, timeout=None):
        raise urllib.error.URLError("offline")

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", fake_urlopen)
    client = GroqClient(api_key="test-key")
    with pytest.raises(LLMConnectionError, match="No se puede conectar"):
        client.generate("hola")


def test_groq_rejects_invalid_json(monkeypatch) -> None:
    class BadResponse(_FakeResponse):
        def read(self) -> bytes:
            return b"not-json"

    def fake_urlopen(request, timeout=None):
        return BadResponse({})

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", fake_urlopen)
    client = GroqClient(api_key="test-key")
    with pytest.raises(LLMResponseError, match="JSON v"):
        client.generate("hola")


def test_groq_rejects_missing_choices(monkeypatch) -> None:
    def fake_urlopen(request, timeout=None):
        return _FakeResponse({"nope": []})

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", fake_urlopen)
    client = GroqClient(api_key="test-key")
    with pytest.raises(LLMResponseError, match="choices"):
        client.generate("hola")


def test_groq_rejects_empty_content(monkeypatch) -> None:
    def fake_urlopen(request, timeout=None):
        return _FakeResponse({"choices": [{"message": {"content": "   "}}]})

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", fake_urlopen)
    client = GroqClient(api_key="test-key")
    with pytest.raises(LLMResponseError, match="vac"):
        client.generate("hola")


def test_groq_does_not_expose_api_key_in_http_error(monkeypatch) -> None:
    secret = "super-secret-key"

    def fake_urlopen(request, timeout=None):
        body = b'{"error":{"message":"bad key super-secret-key","type":"invalid_request_error","code":"invalid_api_key"}}'
        raise urllib.error.HTTPError(
            request.full_url, 500, "server error", {}, io.BytesIO(body)
        )

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", fake_urlopen)
    client = GroqClient(api_key=secret)
    with pytest.raises(LLMResponseError) as exc:
        client.generate("hola")
    assert secret not in str(exc.value)
    assert "invalid_api_key" in str(exc.value)


def test_groq_check_model_accepts_known_model(monkeypatch) -> None:
    def fake_urlopen(request, timeout=None):
        assert request.full_url == "https://api.groq.com/openai/v1/models"
        return _FakeResponse({"data": [{"id": "openai/gpt-oss-20b"}, {"id": "other"}]})

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", fake_urlopen)
    client = GroqClient(api_key="test-key", model="openai/gpt-oss-20b")
    client.check_model()


def test_groq_check_model_rejects_unknown_model(monkeypatch) -> None:
    def fake_urlopen(request, timeout=None):
        return _FakeResponse({"data": [{"id": "other"}]})

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", fake_urlopen)
    client = GroqClient(api_key="test-key", model="openai/gpt-oss-20b")
    with pytest.raises(LLMModelError, match="no est"):
        client.check_model()


def test_default_temperature_constants() -> None:
    assert DEFAULT_OLLAMA_TEMPERATURE == 0.9
    assert DEFAULT_GROQ_TEMPERATURE == 0.0


def test_ollama_generate_uses_default_temperature(monkeypatch) -> None:
    captured = {}

    def fake_urlopen(request, timeout=None):
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return _FakeResponse({"response": "ok"})

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", fake_urlopen)
    client = OllamaClient()
    assert client.generate("hola") == "ok"
    assert captured["body"]["options"]["temperature"] == DEFAULT_OLLAMA_TEMPERATURE


def test_ollama_generate_accepts_explicit_temperature(monkeypatch) -> None:
    captured = {}

    def fake_urlopen(request, timeout=None):
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return _FakeResponse({"response": "ok"})

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", fake_urlopen)
    client = OllamaClient()
    client.generate("clasifica", temperature=0)
    assert captured["body"]["options"]["temperature"] == 0


def test_groq_generate_uses_zero_temperature_by_default(monkeypatch) -> None:
    captured = {}

    def fake_urlopen(request, timeout=None):
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return _FakeResponse({"choices": [{"message": {"content": "ok"}}]})

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", fake_urlopen)
    client = GroqClient(api_key="test-key")
    client.generate("clasifica")
    assert captured["body"]["temperature"] == DEFAULT_GROQ_TEMPERATURE


def test_groq_generate_accepts_explicit_temperature(monkeypatch) -> None:
    captured = {}

    def fake_urlopen(request, timeout=None):
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return _FakeResponse({"choices": [{"message": {"content": "ok"}}]})

    monkeypatch.setattr("ml.src.llm_client.urllib.request.urlopen", fake_urlopen)
    client = GroqClient(api_key="test-key")
    client.generate("genera", temperature=0.9)
    assert captured["body"]["temperature"] == 0.9
