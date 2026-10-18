"""Configuracao do users-api, lida de variaveis de ambiente."""

from __future__ import annotations

import math
import os
from collections.abc import Mapping
from dataclasses import dataclass, field

SURA_ENVS = ("local", "test", "development", "production")
DEFAULT_DATABASE_URL = ""
DEFAULT_SURA_ENV = "local"
DEFAULT_AUTH_API_BASE_URL = "http://localhost:8000"
DEFAULT_AUTH_API_TIMEOUT_SECONDS = 2.0
DEFAULT_AUTH_API_MAX_RETRIES = 1


@dataclass(frozen=True)
class UsersSettings:
    """Valores de configuracao do Servico de Usuarios."""

    database_url: str = field(default=DEFAULT_DATABASE_URL, repr=False)
    sura_env: str = DEFAULT_SURA_ENV
    # Auth API, chamada para invalidar o cache de autorizacao (ADR-030).
    auth_api_base_url: str = DEFAULT_AUTH_API_BASE_URL
    auth_api_timeout_seconds: float = DEFAULT_AUTH_API_TIMEOUT_SECONDS
    auth_api_max_retries: int = DEFAULT_AUTH_API_MAX_RETRIES


def load_users_settings(env: Mapping[str, str] | None = None) -> UsersSettings:
    """Carrega as configuracoes a partir das variaveis de ambiente."""

    source = os.environ if env is None else env
    sura_env = _read_string(source, "SURA_ENV", DEFAULT_SURA_ENV).lower()

    if sura_env not in SURA_ENVS:
        raise ValueError(f"SURA_ENV deve ser um de: {', '.join(SURA_ENVS)}.")

    return UsersSettings(
        database_url=_read_string(source, "DATABASE_URL", DEFAULT_DATABASE_URL),
        sura_env=sura_env,
        auth_api_base_url=_read_string(source, "AUTH_API_BASE_URL", DEFAULT_AUTH_API_BASE_URL),
        auth_api_timeout_seconds=_read_positive_float(
            source, "AUTH_API_TIMEOUT_SECONDS", DEFAULT_AUTH_API_TIMEOUT_SECONDS
        ),
        auth_api_max_retries=_read_non_negative_int(
            source, "AUTH_API_MAX_RETRIES", DEFAULT_AUTH_API_MAX_RETRIES
        ),
    )


def _read_string(source: Mapping[str, str], name: str, default: str) -> str:
    raw_value = source.get(name)

    if raw_value is None or not raw_value.strip():
        return default

    return raw_value.strip()


def _read_positive_float(source: Mapping[str, str], name: str, default: float) -> float:
    raw_value = source.get(name)
    if raw_value is None or not raw_value.strip():
        return default
    try:
        value = float(raw_value)
    except ValueError as exc:
        raise ValueError(f"{name} deve ser um numero positivo.") from exc
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} deve ser um numero positivo.")
    return value


def _read_non_negative_int(source: Mapping[str, str], name: str, default: int) -> int:
    raw_value = source.get(name)
    if raw_value is None or not raw_value.strip():
        return default
    try:
        value = int(raw_value)
    except ValueError as exc:
        raise ValueError(f"{name} deve ser um inteiro nao negativo.") from exc
    if value < 0:
        raise ValueError(f"{name} deve ser um inteiro nao negativo.")
    return value
