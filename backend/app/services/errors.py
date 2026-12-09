"""Errores del servicio de clasificación.

`ClassifierUnavailableError` se traduce a HTTP 503 (clasificador válido pero no
disponible en el entorno actual) y `ClassifierExecutionError` a HTTP 503
(fallo del proveedor externo). Los clasificadores desconocidos se rechazan
antes, con HTTP 422, mediante el enum del esquema de entrada.
"""

from __future__ import annotations


class ClassifierError(Exception):
    """Error base del servicio de clasificación."""


class ClassifierUnavailableError(ClassifierError):
    """El clasificador solicitado no está disponible en este entorno."""


class ClassifierExecutionError(ClassifierError):
    """El clasificador no pudo producir una clasificación válida."""
