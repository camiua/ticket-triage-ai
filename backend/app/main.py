import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api import tickets
from .config import settings
from .db.session import init_db
from .services import classifier as classifier_service

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Prepara la base de datos y ajusta el TF-IDF al arrancar el servicio."""

    init_db()

    # Un fallo de precarga no debe impedir que el resto de clasificadores arranque.
    try:
        classifier_service.get_classifier("tfidf")
    except Exception as exc:  # noqa: BLE001
        logger.warning("No se pudo precargar el clasificador TF-IDF: %s", exc)
    yield


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(tickets.router)


def _invalid_field(exc: RequestValidationError) -> str:
    for error in exc.errors():
        location = [
            str(part)
            for part in error.get("loc", ())
            if part not in ("body", "query") and not isinstance(part, int)
        ]
        if location:
            return location[-1]
    return "ticket"


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Devuelve el error 422 con el mensaje del Contrato C."""

    return JSONResponse(
        status_code=422,
        content={"detail": f"El ticket no es válido: {_invalid_field(exc)}"},
    )


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
