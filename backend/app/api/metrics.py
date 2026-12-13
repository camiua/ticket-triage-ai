"""Ruta de las métricas de calidad de los modelos (T-2.4, Contrato C)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..services import metrics as metrics_service

router = APIRouter(prefix="/api/metrics", tags=["metrics"])

_METRICS_UNAVAILABLE = "Las métricas no están disponibles."


@router.get("")
def get_metrics() -> dict:
    """Comparativa de validation y resultado del test manual, tal como los genera compare.py."""

    try:
        return metrics_service.load_metrics()
    except metrics_service.MetricsUnavailableError as exc:
        raise HTTPException(status_code=503, detail=_METRICS_UNAVAILABLE) from exc
