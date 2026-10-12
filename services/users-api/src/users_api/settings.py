"""Configuracao do users-api, lida de variaveis de ambiente."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field

SURA_ENVS = ("local", "test", "development", "production")
DEFAULT_DATABASE_URL = ""
DEFAULT_SURA_ENV = "local"


@dataclass(frozen=True)
class UsersSettings:
    """Valores de configuracao do Servico de Usuarios."""

    database_url: str = field(default=DEFAULT_DATABASE_URL, repr=False)
    sura_env: str = DEFAULT_SURA_ENV


def load_users_settings(env: Mapping[str, str] | None = None) -> UsersSettings:
    """Carrega as configuracoes a partir das variaveis de ambiente."""

    source = os.environ if env is None else env
    sura_env = _read_string(source, "SURA_ENV", DEFAULT_SURA_ENV).lower()

    if sura_env not in SURA_ENVS:
        raise ValueError(f"SURA_ENV deve ser um de: {', '.join(SURA_ENVS)}.")

    return UsersSettings(
        database_url=_read_string(source, "DATABASE_URL", DEFAULT_DATABASE_URL),
        sura_env=sura_env,
    )


def _read_string(source: Mapping[str, str], name: str, default: str) -> str:
    raw_value = source.get(name)

    if raw_value is None or not raw_value.strip():
        return default

    return raw_value.strip()
