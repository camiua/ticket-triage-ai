"""Ajustes persistidos del flujo de Inbox."""

from __future__ import annotations

from sqlalchemy.orm import Session

from ..config import settings as app_settings
from ..db.models import InboxSettings
from . import classifier as classifier_service
from .errors import ClassifierUnavailableError

SETTINGS_ID = 1


def _default_classifier() -> str:
    name = app_settings.default_classifier.strip().lower()
    if name not in classifier_service.CLASSIFIER_NAMES:
        return classifier_service.CLASSIFIER_NAMES[0]
    return name


def get_current_settings(session: Session) -> InboxSettings:
    """Devuelve los ajustes guardados o los valores por defecto de configuración."""

    stored = session.get(InboxSettings, SETTINGS_ID)
    if stored is not None:
        return stored

    return InboxSettings(
        id=SETTINGS_ID,
        classifier=_default_classifier(),
        fallback_to_tfidf=app_settings.default_fallback_to_tfidf,
    )


def available_classifiers() -> dict[str, bool]:
    """Disponibilidad actual de cada clasificador en este entorno."""

    return {
        name: classifier_service.is_available(name)
        for name in classifier_service.CLASSIFIER_NAMES
    }


def update_settings(
    session: Session,
    *,
    classifier: str,
    fallback_to_tfidf: bool,
) -> InboxSettings:
    """Valida y persiste los ajustes de Inbox."""

    if not classifier_service.is_available(classifier):
        raise ClassifierUnavailableError(
            f"El clasificador '{classifier}' no está disponible en este entorno."
        )

    stored = session.get(InboxSettings, SETTINGS_ID)
    if stored is None:
        stored = InboxSettings(
            id=SETTINGS_ID,
            classifier=classifier,
            fallback_to_tfidf=fallback_to_tfidf,
        )
        session.add(stored)
    else:
        stored.classifier = classifier
        stored.fallback_to_tfidf = fallback_to_tfidf

    session.commit()
    return stored
