"""Permite importar el paquete `ml` desde el backend en cualquier arranque.

Con `uvicorn --app-dir backend` el paquete de nivel superior es `app` y `ml` no
está en `sys.path`; en Docker el backend se importa como `backend.app`. Añadir
la raíz del repositorio una sola vez cubre los tres modos (pytest, local y
contenedor) sin duplicar el cliente de LLM ni el clasificador TF-IDF.
"""

from __future__ import annotations

import sys

from ..config import REPO_ROOT


def ensure_ml_importable() -> None:
    """Añade la raíz del repositorio a `sys.path` si todavía no está."""

    root = str(REPO_ROOT)
    if root not in sys.path:
        sys.path.insert(0, root)
