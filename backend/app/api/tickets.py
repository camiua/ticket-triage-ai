"""Rutas del recurso tickets (Contrato C)."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db.session import get_session
from ..schemas.ticket import TicketClassification, TicketClassifyRequest
from ..services import classifier as classifier_service
from ..services import routing
from ..services.errors import ClassifierExecutionError, ClassifierUnavailableError
from ..services.tickets import save_classified_ticket

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/tickets", tags=["tickets"])

_SERVICE_UNAVAILABLE = (
    "El servicio de respuestas no está disponible. Inténtalo de nuevo."
)
_INTERNAL_ERROR = "Error interno del servidor."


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
