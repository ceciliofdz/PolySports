"""Cliente HTTP compartido con timeouts y manejo de errores."""

from __future__ import annotations

import os
from typing import Any

import requests

DEFAULT_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "20"))


class ApiError(Exception):
    """Error al consultar una API externa."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


def get_json(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    timeout: int = DEFAULT_TIMEOUT,
) -> Any:
    """GET con validación básica. Sustituir aquí si cambia el transporte."""
    try:
        response = requests.get(url, params=params, timeout=timeout)
        response.raise_for_status()
        return response.json()
    except requests.Timeout as exc:
        raise ApiError(f"Timeout al conectar con {url}") from exc
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else None
        raise ApiError(f"HTTP {status} en {url}", status_code=status) from exc
    except requests.RequestException as exc:
        raise ApiError(f"Error de red: {exc}") from exc
    except ValueError as exc:
        raise ApiError(f"Respuesta JSON inválida desde {url}") from exc
