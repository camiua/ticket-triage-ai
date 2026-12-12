"""Rutas del recurso tickets (Contrato C)."""

from __future__ import annotations

import logging
from typing import Annotated, cast

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db.session import get_session
from ..schemas.ticket import (
    TicketClassification,
    TicketClassifyRequest,
    TicketCreateRequest,
    TicketPatchRequest,
    TicketResponse,
    TicketStatus,
)
from ..services import classifier as classifier_service
from ..services import routing
from ..services import tickets as ticket_service
from ..services.errors import (
    ClassifierError,
    ClassifierExecutionError,
    ClassifierUnavailableError,
)
from ..services.inbox import classify_incoming_ticket
from ..services.tickets import save_classified_ticket
from ..services.types import ClassificationResult

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/tickets", tags=["tickets"])

_SERVICE_UNAVAILABLE = (
    "El servicio de respuestas no está disponible. Inténtalo de nuevo."
)
_INTERNAL_ERROR = "Error interno del servidor."
_NOT_FOUND = "Ticket no encontrado."


@router.get("", response_model=list[TicketResponse])
def list_tickets(
    status: TicketStatus,
    session: Annotated[Session, Depends(get_session)],
) -> list[TicketResponse]:
    """Devuelve los tickets de un estado, ordenados para la cola de trabajo."""

    tickets = ticket_service.list_tickets(session, status.value)
    return [TicketResponse.from_ticket(ticket) for ticket in tickets]


@router.post("", response_model=TicketResponse, status_code=201)
def create_ticket(
    payload: TicketCreateRequest,
    session: Annotated[Session, Depends(get_session)],
) -> TicketResponse:
    """Clasifica un ticket entrante con los ajustes activos y lo encola."""

    try:
        ticket = classify_incoming_ticket(
            session,
            subject=payload.subject,
            description=payload.description,
        )
    except ClassifierError as exc:
        raise HTTPException(status_code=503, detail=_SERVICE_UNAVAILABLE) from exc
    except Exception as exc:
        session.rollback()
        logger.exception("No se pudo crear el ticket de Inbox")
        raise HTTPException(status_code=500, detail=_INTERNAL_ERROR) from exc

    return TicketResponse.from_ticket(ticket)


@router.patch("/{ticket_id}", response_model=TicketResponse)
def update_ticket(
    ticket_id: str,
    payload: TicketPatchRequest,
    session: Annotated[Session, Depends(get_session)],
) -> TicketResponse:
    """Confirma o corrige la clasificación de un ticket."""

    ticket = ticket_service.get_ticket_by_code(session, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail=_NOT_FOUND)

    corrections: ClassificationResult | None = None
    if payload.decision.value == "corrected":
        corrections = cast(
            ClassificationResult,
            {
                "product": payload.product,
                "severity": payload.severity,
                "urgency": payload.urgency,
                "frustration": payload.frustration,
            },
        )

    try:
        updated = ticket_service.triage_ticket(
            session,
            ticket,
            decision=payload.decision.value,
            corrections=corrections,
        )
    except Exception as exc:
        session.rollback()
        logger.exception("No se pudo actualizar el ticket %s", ticket_id)
        raise HTTPException(status_code=500, detail=_INTERNAL_ERROR) from exc

    return TicketResponse.from_ticket(updated)


@router.post("/classify", response_model=TicketClassification)
def classify_ticket(
    payload: TicketClassifyRequest,
    session: Annotated[Session, Depends(get_session)],
) -> TicketClassification:
    """Clasifica un ticket, le asigna su equipo y lo guarda (Contrato C y D)."""

    name = payload.classifier.value

    try:
        engine = classifier_service.get_classifier(name)
    except ClassifierUnavailableError as exc:
        # El Contrato C define un único mensaje para el 503; no se expone el
        # detalle interno del clasificador al usuario.
        raise HTTPException(status_code=503, detail=_SERVICE_UNAVAILABLE) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=_INTERNAL_ERROR) from exc

    try:
        result = engine.classify(payload.subject, payload.description)
    except ClassifierExecutionError as exc:
        raise HTTPException(status_code=503, detail=_SERVICE_UNAVAILABLE) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=_INTERNAL_ERROR) from exc

    try:
        team = routing.team_for(result["product"])
    except Exception as exc:
        raise HTTPException(status_code=500, detail=_INTERNAL_ERROR) from exc

    classification = TicketClassification(**result, team=team)
    try:
        save_classified_ticket(
            session,
            subject=payload.subject,
            description=payload.description,
            classifier=name,
            result=result,
            team=team,
        )
    except Exception as exc:
        session.rollback()
        logger.exception("No se pudo guardar el ticket clasificado")
        raise HTTPException(status_code=500, detail=_INTERNAL_ERROR) from exc

    return classification
