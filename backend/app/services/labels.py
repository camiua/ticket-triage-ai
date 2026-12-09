"""Carga de las etiquetas permitidas desde `config/labels.json`."""

from __future__ import annotations

import json
from functools import lru_cache

from ..config import LABELS_PATH


@lru_cache(maxsize=1)
def load_labels() -> dict[str, list[str]]:
    """Devuelve las etiquetas permitidas (único sitio donde se definen)."""

    with LABELS_PATH.open(encoding="utf-8") as labels_file:
        return json.load(labels_file)
