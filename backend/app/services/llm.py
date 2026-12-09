"""Clasificador LLM del backend (Groq y Qwen/Ollama).

Reutiliza `ml/src/llm_client.py` (clientes sin SDK, con manejo de errores) y
`ml/src/llm_classify.py` (prompt versionado y validación contra las etiquetas).
El cliente se construye una sola vez al crear el clasificador y se pasa a
temperatura 0, igual que en la comparativa de ML.
"""

from __future__ import annotations

from typing import Literal

from ..config import CLASSIFY_PROMPT_PATH, Settings
from ._mlpath import ensure_ml_importable
from .errors import ClassifierExecutionError
from .labels import load_labels
from .types import ClassificationResult

ProviderName = Literal["groq", "ollama"]


class LLMClassifier:
    """Clasificador basado en un proveedor LLM configurable."""

    def __init__(self, provider: ProviderName, settings: Settings) -> None:
        ensure_ml_importable()

        from ml.src.llm_classify import (
            ClassificationError,
            build_prompt,
            load_prompt_template,
            parse_classification,
        )
        from ml.src.llm_client import GroqClient, LLMError, OllamaClient

        self.provider = provider
        self._labels = load_labels()
        self._template = load_prompt_template(CLASSIFY_PROMPT_PATH)
        self._build_prompt = build_prompt
        self._parse_classification = parse_classification
        self._errors = (LLMError, ClassificationError)

        if provider == "groq":
            self._client = GroqClient(
                base_url=settings.groq_base_url,
                model=settings.groq_model,
                timeout=settings.llm_timeout_seconds,
                api_key=settings.llm_api_key.get_secret_value(),
            )
        elif provider == "ollama":
            self._client = OllamaClient(
                base_url=settings.ollama_base_url,
                model=settings.ollama_model,
                timeout=settings.llm_timeout_seconds,
            )
        else:
            raise ValueError(f"Proveedor LLM no soportado: '{provider}'")

    def classify(self, subject: str, description: str) -> ClassificationResult:
        """Clasifica un ticket y devuelve los cuatro campos del Contrato C."""

        prompt = self._build_prompt(
            self._template,
            {"subject": subject, "description": description},
            self._labels,
        )

        try:
            raw = self._client.generate(prompt, temperature=0)
            return self._parse_classification(raw, self._labels)
        except self._errors as exc:
            raise ClassifierExecutionError(
                f"El clasificador '{self.provider}' no pudo clasificar el ticket."
            ) from exc
