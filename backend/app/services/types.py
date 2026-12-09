"""Tipos compartidos del servicio de clasificación (Contrato C)."""

from __future__ import annotations

from typing import TypedDict

CLASSIFICATION_FIELDS = ("product", "severity", "urgency", "frustration")


class ClassificationResult(TypedDict):
    """Los cuatro campos de clasificación con sus valores permitidos."""

    product: str
    severity: str
    urgency: str
    frustration: str
