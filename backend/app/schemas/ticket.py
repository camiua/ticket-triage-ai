"""Esquemas Pydantic del recurso tickets (Contrato C).

`TicketClassifyRequest` valida la entrada de `POST /api/tickets/classify` con
las longitudes del Contrato A (subject 5-120, description 10-2000) y el
clasificador seleccionado (`groq` por defecto). `TicketClassification` modela
la salida de nivel 1: los cuatro campos de clasificación. `team`, `confidence`
y `needs_review` se añaden en tareas posteriores (T-1.12 y niveles 2-3).
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

SUBJECT_MIN_LENGTH = 5
SUBJECT_MAX_LENGTH = 120
DESCRIPTION_MIN_LENGTH = 10
DESCRIPTION_MAX_LENGTH = 2000


class ClassifierName(StrEnum):
    """Clasificadores que el usuario puede seleccionar."""

    GROQ = "groq"
    TFIDF = "tfidf"
    QWEN = "qwen"


class TicketClassifyRequest(BaseModel):
    """Entrada de `POST /api/tickets/classify` (Contrato C)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    subject: str = Field(min_length=SUBJECT_MIN_LENGTH, max_length=SUBJECT_MAX_LENGTH)
    description: str = Field(
        min_length=DESCRIPTION_MIN_LENGTH, max_length=DESCRIPTION_MAX_LENGTH
    )
    classifier: ClassifierName = ClassifierName.GROQ


class TicketClassification(BaseModel):
    """Salida de nivel 1: los cuatro campos de clasificación del Contrato C.

    Los valores permitidos viven en `config/labels.json` (producto y la escala
    low/medium/high) y los garantiza el servicio clasificador.
    """

    product: str
    severity: str
    urgency: str
    frustration: str
