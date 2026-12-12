"""Rutas de ajustes del flujo de Inbox."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db.models import InboxSettings
from ..db.session import get_session
from ..schemas.ticket import SettingsResponse, SettingsUpdateRequest
from ..services import settings as settings_service
from ..services.errors import ClassifierUnavailableError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/settings", tags=["settings"])

_INTERNAL_ERROR = "Error interno del servidor."


def _response(current: InboxSettings) -> SettingsResponse:
    return SettingsResponse(
        classifier=current.classifier,
        fallback_to_tfidf=current.fallback_to_tfidf,
        available=settings_service.available_classifiers(),
    )


@router.get("", response_model=SettingsResponse)
def read_settings(
    session: Annotated[Session, Depends(get_session)],
) -> SettingsResponse:
    """Devuelve los ajustes actuales y la disponibilidad de clasificadores."""

    return _response(settings_service.get_current_settings(session))


@router.put("", response_model=SettingsResponse)
def write_settings(
    payload: SettingsUpdateRequest,
    session: Annotated[Session, Depends(get_session)],
) -> SettingsResponse:
    """Valida y guarda los ajustes para los siguientes tickets."""

    try:
        current = settings_service.update_settings(
            session,
            classifier=payload.classifier.value,
            fallback_to_tfidf=payload.fallback_to_tfidf,
        )
    except ClassifierUnavailableError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        session.rollback()
        logger.exception("No se pudieron guardar los ajustes de Inbox")
        raise HTTPException(status_code=500, detail=_INTERNAL_ERROR) from exc

    return _response(current)
