"""Rutas del recurso tickets (Contrato C)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..schemas.ticket import TicketClassification, TicketClassifyRequest
from ..services import classifier as classifier_service
from ..services import routing
from ..services.errors import ClassifierExecutionError, ClassifierUnavailableError

router = APIRouter(prefix="/api/tickets", tags=["tickets"])

_SERVICE_UNAVAILABLE = (
    "El servicio de respuestas no está disponible. Inténtalo de nuevo."
)
_INTERNAL_ERROR = "Error interno del servidor."


@router.post("/classify", response_model=TicketClassification)
def classify_ticket(payload: TicketClassifyRequest) -> TicketClassification:
    """Clasifica un ticket y le asigna su equipo (Contrato C y Contrato D)."""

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

    return TicketClassification(**result, team=team)
