"""Esquemas Pydantic del recurso tickets (Contrato C).

`TicketClassifyRequest` valida la entrada de `POST /api/tickets/classify` con
las longitudes del Contrato A (subject 5-120, description 10-2000) y el
clasificador seleccionado (`groq` por defecto). `TicketClassification` modela
la salida: los cuatro campos de clasificación y el equipo (T-2.2).
`confidence` y `needs_review` se añaden en el nivel 3.

Los esquemas de Inbox amplían el contrato con el ciclo waiting/triaged, la
sugerencia original del clasificador y los ajustes persistidos.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SerializationInfo,
    ValidationInfo,
    field_serializer,
    field_validator,
    model_validator,
)

from ..db.models import Ticket
from ..services.labels import load_labels

SUBJECT_MIN_LENGTH = 5
SUBJECT_MAX_LENGTH = 120
DESCRIPTION_MIN_LENGTH = 10
DESCRIPTION_MAX_LENGTH = 2000


class ClassifierName(StrEnum):
    """Clasificadores que el usuario puede seleccionar."""

    GROQ = "groq"
    TFIDF = "tfidf"
    QWEN = "qwen"


class TicketStatus(StrEnum):
    """Estados del ciclo de vida de un ticket en la Inbox."""

    WAITING = "waiting"
    TRIAGED = "triaged"


class TicketDecision(StrEnum):
    """Decisión del agente sobre la sugerencia del clasificador."""

    CONFIRMED = "confirmed"
    CORRECTED = "corrected"


class Priority(StrEnum):
    """Prioridad calculada a partir de severidad y urgencia."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class TicketInput(BaseModel):
    """Campos comunes de entrada de un ticket."""

    model_config = ConfigDict(str_strip_whitespace=True)

    subject: str = Field(min_length=SUBJECT_MIN_LENGTH, max_length=SUBJECT_MAX_LENGTH)
    description: str = Field(
        min_length=DESCRIPTION_MIN_LENGTH, max_length=DESCRIPTION_MAX_LENGTH
    )


class TicketClassifyRequest(TicketInput):
    """Entrada de `POST /api/tickets/classify` (Contrato C)."""

    classifier: ClassifierName = ClassifierName.GROQ


class TicketCreateRequest(TicketInput):
    """Entrada de `POST /api/tickets`; el clasificador lo eligen los ajustes."""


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


class TicketSuggestion(BaseModel):
    """Clasificación original propuesta por el clasificador."""

    product: str
    severity: str
    urgency: str
    frustration: str


class TicketPatchRequest(BaseModel):
    """Entrada de `PATCH /api/tickets/{id}`."""

    model_config = ConfigDict(str_strip_whitespace=True)

    decision: TicketDecision
    product: str | None = None
    severity: str | None = None
    urgency: str | None = None
    frustration: str | None = None

    @field_validator("product", "severity", "urgency", "frustration")
    @classmethod
    def _validate_label(cls, value: str | None, info: ValidationInfo) -> str | None:
        if value is None:
            return None
        labels = load_labels()
        if value not in labels[info.field_name]:
            raise ValueError(f"Valor no permitido para {info.field_name}: {value}")
        return value

    @model_validator(mode="after")
    def _validate_decision_shape(self) -> TicketPatchRequest:
        fields = ("product", "severity", "urgency", "frustration")
        corrections = {field: getattr(self, field) for field in fields}

        if self.decision is TicketDecision.CONFIRMED:
            provided = [
                field for field, value in corrections.items() if value is not None
            ]
            if provided:
                raise ValueError("La decisión confirmed no admite correcciones")
            return self

        missing = [field for field, value in corrections.items() if value is None]
        if missing:
            raise ValueError(
                "La decisión corrected requiere product, severity, urgency y "
                "frustration"
            )
        return self


class TicketResponse(BaseModel):
    """Forma pública de un ticket de Inbox."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    subject: str
    description: str
    received_at: datetime
    status: TicketStatus
    product: str
    severity: str
    urgency: str
    frustration: str
    priority: Priority
    team: str
    classifier: ClassifierName
    decision: TicketDecision | None
    reviewed_at: datetime | None
    suggestion: TicketSuggestion

    @field_serializer("received_at", "reviewed_at")
    def _serialize_datetime(
        self, value: datetime | None, _info: SerializationInfo
    ) -> str | None:
        if value is None:
            return None
        if value.tzinfo is None:
            value = value.replace(tzinfo=UTC)
        return value.astimezone(UTC).isoformat().replace("+00:00", "Z")

    @classmethod
    def from_ticket(cls, ticket: Ticket) -> TicketResponse:
        """Construye la respuesta anidando la sugerencia original."""

        return cls(
            id=ticket.code,
            subject=ticket.subject,
            description=ticket.description,
            received_at=ticket.received_at,
            status=ticket.status,
            product=ticket.product,
            severity=ticket.severity,
            urgency=ticket.urgency,
            frustration=ticket.frustration,
            priority=ticket.priority,
            team=ticket.team,
            classifier=ticket.classifier,
            decision=ticket.decision,
            reviewed_at=ticket.reviewed_at,
            suggestion=TicketSuggestion(
                product=ticket.suggestion_product,
                severity=ticket.suggestion_severity,
                urgency=ticket.suggestion_urgency,
                frustration=ticket.suggestion_frustration,
            ),
        )


class SettingsResponse(BaseModel):
    """Ajustes actuales y disponibilidad de clasificadores."""

    classifier: ClassifierName
    fallback_to_tfidf: bool
    available: dict[str, bool]


class SettingsUpdateRequest(BaseModel):
    """Entrada de `PUT /api/settings`."""

    classifier: ClassifierName
    fallback_to_tfidf: bool
