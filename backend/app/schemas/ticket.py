"""Esquemas Pydantic del recurso tickets (Contrato C).

`TicketClassifyRequest` valida la entrada de `POST /api/tickets/classify` con
las longitudes del Contrato A (subject 5-120, description 10-2000) y el
clasificador seleccionado (`groq` por defecto). `TicketClassification` modela
la salida: los cuatro campos de clasificación y el equipo (T-2.2).
`confidence` y `needs_review` se añaden en el nivel 3.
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
    """Salida de `classify`: los cuatro campos del Contrato C y el equipo.

    Los valores permitidos viven en `config/labels.json` (producto y la escala
    low/medium/high) y los garantiza el servicio clasificador. El equipo sale
    de la tabla de `config/routing.json` (T-2.2).
    """

    product: str
    severity: str
    urgency: str
    frustration: str
    team: str
