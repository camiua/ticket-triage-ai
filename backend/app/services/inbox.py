"""Clasificación y alta de tickets del flujo de Inbox."""

from __future__ import annotations

from sqlalchemy.orm import Session

from ..db.models import Ticket
from . import classifier as classifier_service
from . import routing
from .errors import ClassifierError
from .settings import get_current_settings
from .tickets import create_inbox_ticket
from .types import ClassificationResult


def _classify(name: str, subject: str, description: str) -> ClassificationResult:
    classifier = classifier_service.get_classifier(name)
    return classifier.classify(subject, description)


def classify_incoming_ticket(
    session: Session,
    *,
    subject: str,
    description: str,
) -> Ticket:
    """Clasifica con los ajustes activos, aplica el respaldo y guarda el ticket."""

    current = get_current_settings(session)
    primary = current.classifier

    try:
        result = _classify(primary, subject, description)
        used = primary
    except ClassifierError:
        if not current.fallback_to_tfidf or primary == "tfidf":
            raise
        result = _classify("tfidf", subject, description)
        used = "tfidf"

    team = routing.team_for(result["product"])
    return create_inbox_ticket(
        session,
        subject=subject,
        description=description,
        classifier=used,
        result=result,
        team=team,
    )
