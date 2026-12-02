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


@runtime_checkable
class LLMClient(Protocol):
    """Contrato mínimo de un cliente de LLM: recibe un prompt y devuelve texto."""

    def generate(self, prompt: str) -> str:
        """Devuelve la respuesta en bruto del modelo para el prompt indicado."""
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

    def generate(self, prompt: str) -> str:
        """Pide una respuesta al modelo configurado con temperatura alta."""
        data = self._request_json(
            f"{self.base_url}/api/generate",
            {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.9},
            },
        )
        text = str(data.get("response", "")).strip()
        if not text:
            raise LLMResponseError("La respuesta del modelo está vacía")
        return text


register_provider("ollama", OllamaClient)
