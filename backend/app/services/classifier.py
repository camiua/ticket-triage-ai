"""Servicio de clasificación de tickets y registro de clasificadores (T-1.11).

Clasificadores disponibles:
- ``groq`` (predeterminado): LLM en la nube, funciona en local y en Render.
- ``tfidf``: TF-IDF + Regresión Logística, funciona en local y en Render.
- ``qwen``: Qwen mediante Ollama, solo en local (requiere ``OLLAMA_ENABLED``).

Cada clasificador se construye una sola vez (se mantiene en memoria) y el
endpoint ejecuta únicamente el seleccionado. ``StubClassifier`` se conserva
hasta verificar los tres clasificadores reales.
"""

from __future__ import annotations

import threading
from typing import Protocol, runtime_checkable

from ..config import DEFAULT_CLASSIFIER, Settings, settings
from .errors import ClassifierUnavailableError
from .labels import load_labels
from .types import CLASSIFICATION_FIELDS, ClassificationResult

CLASSIFIER_NAMES = ("groq", "tfidf", "qwen")

__all__ = [
    "CLASSIFICATION_FIELDS",
    "CLASSIFIER_NAMES",
    "Classifier",
    "StubClassifier",
    "get_classifier",
    "is_available",
    "reset_classifiers",
]


@runtime_checkable
class Classifier(Protocol):
    """Interfaz del clasificador que consumirá el endpoint."""

    def classify(self, subject: str, description: str) -> ClassificationResult: ...


class StubClassifier:
    """Clasificador simulado TEMPORAL (no son predicciones reales).

    Aplica reglas muy simples solo para ejercitar el endpoint y devolver
    siempre valores válidos según `config/labels.json`.
    """

    def classify(self, subject: str, description: str) -> ClassificationResult:
        labels = load_labels()
        text = f"{subject} {description}".lower()

        products = labels["product"]
        product = next(
            (candidate for candidate in products if candidate.lower() in text),
            products[0],
        )

        emphatic = text.count("!") + sum(
            marker in text for marker in ("urgent", "asap", "immediately")
        )
        level = "high" if emphatic >= 2 else "medium" if emphatic == 1 else "low"

        return ClassificationResult(
            product=product,
            severity=level,
            urgency=level,
            frustration=level,
        )


_instances: dict[str, Classifier] = {}
_lock = threading.Lock()


def is_available(name: str, current: Settings | None = None) -> bool:
    """Indica si un clasificador está disponible en el entorno actual."""

    resolved = current or settings
    match name:
        case "groq":
            return bool(resolved.llm_api_key.get_secret_value().strip())
        case "tfidf":
            return resolved.tfidf_train_path.exists()
        case "qwen":
            # En Render siempre deshabilitado, aunque OLLAMA_ENABLED esté activo.
            return resolved.ollama_enabled and not resolved.render
        case _:
            return False


def _build_classifier(name: str, current: Settings) -> Classifier:
    if name == "groq":
        from .llm import LLMClassifier

        return LLMClassifier("groq", current)
    if name == "qwen":
        from .llm import LLMClassifier

        return LLMClassifier("ollama", current)
    if name == "tfidf":
        from .tfidf import TfidfClassifier

        return TfidfClassifier(current)
    raise ValueError(f"Clasificador desconocido: '{name}'")


def get_classifier(
    name: str = DEFAULT_CLASSIFIER, current: Settings | None = None
) -> Classifier:
    """Devuelve el clasificador pedido, cargándolo una sola vez."""

    resolved = current or settings
    key = name.strip().lower()
    if key not in CLASSIFIER_NAMES:
        raise ValueError(f"Clasificador desconocido: '{name}'")
    if not is_available(key, resolved):
        raise ClassifierUnavailableError(
            f"El clasificador '{key}' no está disponible en este entorno."
        )
    if key not in _instances:
        # Doble comprobación: si dos primeras peticiones llegan a la vez, solo
        # una construye el clasificador (TF-IDF tarda en ajustarse).
        with _lock:
            if key not in _instances:
                _instances[key] = _build_classifier(key, resolved)
    return _instances[key]


def reset_classifiers() -> None:
    """Vacía la caché de clasificadores (útil en pruebas)."""

    with _lock:
        _instances.clear()
