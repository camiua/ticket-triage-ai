"""Clientes de LLM y registro de proveedores.

El proveedor confirmado para T-1.5 es Ollama con `qwen2.5:3b`. La conexión se
hace con `urllib` (biblioteca estándar) para no añadir dependencias. El registro
permite añadir otros proveedores en el futuro sin tocar la generación.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Protocol, runtime_checkable

DEFAULT_BASE_URL = "http://localhost:11434"
DEFAULT_MODEL = "qwen2.5:3b"
DEFAULT_TIMEOUT_SECONDS = 120.0
DEFAULT_GROQ_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-20b"
DEFAULT_OLLAMA_TEMPERATURE = 0.9
DEFAULT_GROQ_TEMPERATURE = 0.0


class LLMError(Exception):
    """Error base de cualquier cliente de LLM."""


class LLMConnectionError(LLMError):
    """No se puede conectar con el proveedor."""


class LLMTimeoutError(LLMError):
    """El proveedor no responde dentro del tiempo configurado."""


class LLMModelError(LLMError):
    """El modelo pedido no está disponible en el proveedor."""


class LLMResponseError(LLMError):
    """La respuesta HTTP del proveedor no es utilizables."""


class LLMAuthError(LLMError):
    """La autenticaci?n con el proveedor falla o falta la clave."""


class LLMRateLimitError(LLMError):
    """El proveedor rechaza la petici?n por l?mite de uso."""

    def __init__(self, message: str, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


@runtime_checkable
class LLMClient(Protocol):
    """Contrato mínimo de un cliente de LLM: recibe un prompt y devuelve texto."""

    def generate(self, prompt: str, *, temperature: float | None = None) -> str:
        """Devuelve la respuesta en bruto del modelo para el prompt indicado.

        `temperature` es opcional: si se omite, cada cliente usa su valor por
        defecto (Ollama 0.9 para generación, Groq 0 para clasificación).
        """
        ...


ClientFactory = Callable[[], LLMClient]

_PROVIDERS: dict[str, ClientFactory] = {}


def register_provider(name: str, factory: ClientFactory) -> None:
    """Registra una fábrica de clientes para un nombre de proveedor."""
    _PROVIDERS[name.strip().lower()] = factory


def available_providers() -> list[str]:
    """Devuelve los proveedores registrados, ordenados alfabéticamente."""
    return sorted(_PROVIDERS)


def create_client(name: str) -> LLMClient:
    """Crea un cliente del proveedor registrado que coincida con `name`."""
    key = name.strip().lower()
    try:
        factory = _PROVIDERS[key]
    except KeyError:
        providers = ", ".join(available_providers()) or "ninguno registrado"
        raise ValueError(
            f"Proveedor de LLM desconocido: '{name}' (disponibles: {providers})"
        ) from None
    return factory()


class OllamaClient:
    """Cliente de Ollama usando la API HTTP local, sin secretos ni dependencias."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float | None = None,
    ) -> None:
        self.base_url = (
            base_url or os.getenv("OLLAMA_BASE_URL") or DEFAULT_BASE_URL
        ).rstrip("/")
        self.model = model or os.getenv("LLM_MODEL") or DEFAULT_MODEL
        configured_timeout = os.getenv("LLM_TIMEOUT_SECONDS")
        self.timeout = float(
            timeout
            or (configured_timeout if configured_timeout else DEFAULT_TIMEOUT_SECONDS)
        )

    def _request_json(self, url: str, payload: dict | None = None) -> dict:
        """Hace una petición HTTP y devuelve el JSON, traduciendo los errores."""
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST" if data is not None else "GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            if exc.code == 404:
                raise LLMModelError(f"Modelo o ruta no encontrada: {url}") from exc
            raise LLMResponseError(
                f"HTTP {exc.code} al llamar a {url}: {detail[:200]}"
            ) from exc
        except TimeoutError as exc:
            raise LLMTimeoutError(
                f"Timeout de {self.timeout}s al llamar a {url}"
            ) from exc
        except urllib.error.URLError as exc:
            raise LLMConnectionError(
                f"No se puede conectar con {url}: {exc.reason}"
            ) from exc

        try:
            parsed = json.loads(body)
        except json.JSONDecodeError as exc:
            raise LLMResponseError(f"La respuesta de {url} no es JSON válido") from exc
        if not isinstance(parsed, dict):
            raise LLMResponseError(f"La respuesta de {url} no es un objeto JSON")
        return parsed

    def check_model(self) -> None:
        """Comprueba que Ollama responde y que el modelo está descargado."""
        data = self._request_json(f"{self.base_url}/api/tags")
        names = {str(model.get("name", "")) for model in data.get("models", [])}
        if self.model not in names and f"{self.model}:latest" not in names:
            raise LLMModelError(
                f"El modelo '{self.model}' no está disponible. "
                f"Modelos instalados: {', '.join(sorted(names)) or 'ninguno'}"
            )

    def generate(self, prompt: str, *, temperature: float | None = None) -> str:
        """Pide una respuesta al modelo configurado.

        Por defecto usa temperatura alta (0.9) para generar texto variado. La
        clasificación pasa `temperature=0` explícitamente para ser determinista.
        """
        resolved_temperature = (
            DEFAULT_OLLAMA_TEMPERATURE if temperature is None else temperature
        )
        data = self._request_json(
            f"{self.base_url}/api/generate",
            {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": resolved_temperature},
            },
        )
        text = str(data.get("response", "")).strip()
        if not text:
            raise LLMResponseError("La respuesta del modelo está vacía")
        return text


register_provider("ollama", OllamaClient)


class GroqClient:
    """Cliente de Groq usando la API compatible con OpenAI, sin SDK extra."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float | None = None,
        api_key: str | None = None,
    ) -> None:
        self.base_url = (base_url or DEFAULT_GROQ_BASE_URL).rstrip("/")
        self.model = model or os.getenv("LLM_MODEL") or DEFAULT_GROQ_MODEL
        configured_timeout = os.getenv("LLM_TIMEOUT_SECONDS")
        self.timeout = float(
            timeout
            or (configured_timeout if configured_timeout else DEFAULT_TIMEOUT_SECONDS)
        )
        self.api_key = (
            api_key if api_key is not None else os.getenv("LLM_API_KEY", "")
        ).strip()

    def _headers(self) -> dict[str, str]:
        if not self.api_key:
            raise LLMAuthError(
                "Falta LLM_API_KEY. Configura la clave en .env (no la subas al repositorio)."
            )
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
            "User-Agent": "ticket-triage-ai/1.0",
        }

    def _redact(self, text: str) -> str:
        if self.api_key and self.api_key in text:
            return text.replace(self.api_key, "[REDACTED]")
        return text

    def _extract_error_message(self, detail: str) -> str:
        """Extrae mensaje/codigo del error JSON de Groq sin exponer secretos."""
        safe_detail = self._redact(detail)
        try:
            payload = json.loads(safe_detail)
        except json.JSONDecodeError:
            return self._redact(safe_detail)[:200].strip()

        if not isinstance(payload, dict):
            return self._redact(safe_detail)[:200].strip()

        error = payload.get("error")
        if isinstance(error, dict):
            message = str(error.get("message", "")).strip()
            code = str(error.get("code", "")).strip()
            err_type = str(error.get("type", "")).strip()
            parts = [
                p
                for p in [
                    message,
                    f"code={code}" if code else "",
                    f"type={err_type}" if err_type else "",
                ]
                if p
            ]
            if parts:
                return self._redact(" | ".join(parts))[:300]
        if isinstance(error, str) and error.strip():
            return self._redact(error.strip())[:200]
        return self._redact(safe_detail)[:200].strip()

    def _request_json(self, url: str, payload: dict | None = None) -> dict:
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        method = "POST" if data is not None else "GET"
        request = urllib.request.Request(
            url,
            data=data,
            headers=self._headers(),
            method=method,
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            safe_message = self._extract_error_message(detail)
            if exc.code in {401, 403}:
                suffix = f" Detalle: {safe_message}" if safe_message else ""
                raise LLMAuthError(
                    f"Error de autenticaci?n con Groq (HTTP {exc.code}).{suffix}"
                ) from exc
            if exc.code == 404:
                suffix = f" Detalle: {safe_message}" if safe_message else ""
                raise LLMModelError(
                    f"Modelo o ruta no encontrada en Groq: {self.model}.{suffix}"
                ) from exc
            if exc.code == 429:
                retry_after_header = exc.headers.get("Retry-After")
                retry_after = None
                if retry_after_header:
                    try:
                        retry_after = max(0.0, float(str(retry_after_header).strip()))
                    except ValueError:
                        retry_after = None
                if retry_after is None:
                    # Groq a veces indica "Please try again in Xs" en el cuerpo.
                    import re

                    match = re.search(
                        r"try again in\s+([0-9]+(?:\.[0-9]+)?)s",
                        safe_message,
                        re.IGNORECASE,
                    )
                    if match:
                        try:
                            retry_after = max(0.0, float(match.group(1)))
                        except ValueError:
                            retry_after = None
                suffix = (
                    f" Reintenta en {retry_after:g}s."
                    if retry_after is not None
                    else ""
                )
                detail_suffix = f" Detalle: {safe_message}" if safe_message else ""
                raise LLMRateLimitError(
                    f"Groq rechaz? la petici?n por l?mite de uso (HTTP 429).{suffix}{detail_suffix}",
                    retry_after=retry_after,
                ) from exc
            raise LLMResponseError(
                f"HTTP {exc.code} al llamar a Groq: {safe_message}"
            ) from exc
        except TimeoutError as exc:
            raise LLMTimeoutError(
                f"Timeout de {self.timeout}s al llamar a Groq"
            ) from exc
        except urllib.error.URLError as exc:
            raise LLMConnectionError(
                f"No se puede conectar con Groq: {exc.reason}"
            ) from exc

        try:
            parsed = json.loads(body)
        except json.JSONDecodeError as exc:
            raise LLMResponseError("La respuesta de Groq no es JSON v?lido") from exc
        if not isinstance(parsed, dict):
            raise LLMResponseError("La respuesta de Groq no es un objeto JSON")
        return parsed

    def check_model(self) -> None:
        """Comprueba autenticacion y disponibilidad del modelo en Groq."""
        data = self._request_json(f"{self.base_url}/models")
        items = data.get("data", [])
        if not isinstance(items, list):
            raise LLMResponseError(
                "La respuesta de Groq /models no tiene el formato esperado"
            )
        names = {str(item.get("id", "")) for item in items if isinstance(item, dict)}
        if names and self.model not in names:
            raise LLMModelError(f"El modelo '{self.model}' no est? disponible en Groq.")

    def generate(self, prompt: str, *, temperature: float | None = None) -> str:
        """Pide una clasificacion al modelo configurado en Groq.

        Por defecto usa temperatura 0 (determinista) para clasificar tickets.
        """
        resolved_temperature = (
            DEFAULT_GROQ_TEMPERATURE if temperature is None else temperature
        )
        data = self._request_json(
            f"{self.base_url}/chat/completions",
            {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": resolved_temperature,
            },
        )
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise LLMResponseError("La respuesta de Groq no contiene choices")
        first = choices[0]
        if not isinstance(first, dict):
            raise LLMResponseError("La respuesta de Groq tiene un formato inv?lido")
        message = first.get("message")
        if not isinstance(message, dict):
            raise LLMResponseError("La respuesta de Groq no contiene message")
        content = message.get("content", "")
        if isinstance(content, list):
            parts = []
            for part in content:
                if isinstance(part, dict) and part.get("type") == "text":
                    parts.append(str(part.get("text", "")))
            content = "".join(parts)
        text = str(content).strip()
        if not text:
            raise LLMResponseError("La respuesta del modelo est? vac?a")
        return text


register_provider("groq", GroqClient)
