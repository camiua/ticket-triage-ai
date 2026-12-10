"""Enrutado de un ticket a su equipo (T-2.2, Contrato D, D-16).

La tabla producto → equipo vive en `config/routing.json`, junto a las
etiquetas, para poder cambiarla sin tocar el código. Hoy Syntax tiene un
único equipo de soporte, los cinco productos van al mismo equipo.
"""

from __future__ import annotations

import json
from functools import lru_cache

from ..config import ROUTING_PATH
from .labels import load_labels


class RoutingConfigError(ValueError):
    """La tabla de enrutado no cubre todos los productos permitidos."""


@lru_cache(maxsize=1)
def load_routing() -> dict[str, str]:
    """Lee la tabla producto → equipo y comprueba que no falte ningún producto."""

    with ROUTING_PATH.open(encoding="utf-8") as routing_file:
        table: dict[str, str] = json.load(routing_file)

    missing = [p for p in load_labels()["product"] if not table.get(p)]
    if missing:
        raise RoutingConfigError(f"Productos sin equipo en routing.json: {missing}")
    return table


def team_for(product: str) -> str:
    """Devuelve el equipo que atiende un producto."""

    return load_routing()[product]
