"""Configuracao do users-api, lida de variaveis de ambiente."""

from __future__ import annotations

import math
import os
from collections.abc import Mapping
from dataclasses import dataclass, field

SURA_ENVS = ("local", "test", "development", "production")
DEFAULT_DATABASE_URL = ""
DEFAULT_SURA_ENV = "local"
# Auth API, que resolve as permissoes de quem chama (ADR-007). Mesmos nomes e padroes
# do org-api. Sem /api/v1 ate a TASK-AUTH-023: hoje a auth-api responde em /auth. Tambem
# invalida o cache de autorizacao no registro do catalogo (ADR-030).
DEFAULT_AUTH_API_BASE_URL = "http://localhost:8000"
DEFAULT_AUTH_API_TIMEOUT_SECONDS = 2.0
DEFAULT_AUTH_API_MAX_RETRIES = 1
DEFAULT_AUTH_API_CIRCUIT_FAILURE_THRESHOLD = 5
DEFAULT_AUTH_API_CIRCUIT_RESET_SECONDS = 30.0
# Estrutura Organizacional, que confirma o cargo nos perfis do cargo (TASK-USER-010). O
# org-api responde sob /api/v1 na porta 8010.
DEFAULT_ORG_API_BASE_URL = "http://localhost:8010/api/v1"
DEFAULT_ORG_API_TIMEOUT_SECONDS = 2.0
DEFAULT_ORG_API_MAX_RETRIES = 1
DEFAULT_ORG_API_CIRCUIT_FAILURE_THRESHOLD = 5
DEFAULT_ORG_API_CIRCUIT_RESET_SECONDS = 30.0
# E-mail com o link de download do convite (TASK-USER-005): mesmo mecanismo local da Auth
# API, SMTP para o Mailpit (ADR-026). PENDENTE: o link definitivo (TASK-INFRA-012).
EMAIL_SENDER_BACKENDS = ("noop", "smtp")
DEFAULT_EMAIL_SENDER_BACKEND = "noop"
DEFAULT_EMAIL_FROM = "no-reply@sura.local"
DEFAULT_SMTP_HOST = "localhost"
DEFAULT_SMTP_PORT = 1025
DEFAULT_SMTP_TIMEOUT_SECONDS = 10.0
DEFAULT_APP_DOWNLOAD_URL = "https://sura.local/app"
# Consulta de endereco por CEP (TASK-USER-016, ADR-027): ViaCEP real em todos os ambientes,
# inclusive o local (decisao de Eduardo Kipper de 2026-10-22); os testes automatizados usam
# um duble. Cache e limite de consultas no Redis (ADR-009), o mesmo da Auth API.
DEFAULT_REDIS_URL = "redis://localhost:6379/0"
DEFAULT_VIACEP_BASE_URL = "https://viacep.com.br/ws"
DEFAULT_VIACEP_TIMEOUT_SECONDS = 2.0
DEFAULT_VIACEP_MAX_RETRIES = 1
DEFAULT_VIACEP_CIRCUIT_FAILURE_THRESHOLD = 5
DEFAULT_VIACEP_CIRCUIT_RESET_SECONDS = 30.0


@dataclass(frozen=True)
class UsersSettings:
    """Valores de configuracao do Servico de Usuarios."""

    database_url: str = field(default=DEFAULT_DATABASE_URL, repr=False)
    sura_env: str = DEFAULT_SURA_ENV
    auth_api_base_url: str = DEFAULT_AUTH_API_BASE_URL
    auth_api_timeout_seconds: float = DEFAULT_AUTH_API_TIMEOUT_SECONDS
    auth_api_max_retries: int = DEFAULT_AUTH_API_MAX_RETRIES
    auth_api_circuit_failure_threshold: int = DEFAULT_AUTH_API_CIRCUIT_FAILURE_THRESHOLD
    auth_api_circuit_reset_seconds: float = DEFAULT_AUTH_API_CIRCUIT_RESET_SECONDS
    org_api_base_url: str = DEFAULT_ORG_API_BASE_URL
    org_api_timeout_seconds: float = DEFAULT_ORG_API_TIMEOUT_SECONDS
    org_api_max_retries: int = DEFAULT_ORG_API_MAX_RETRIES
    org_api_circuit_failure_threshold: int = DEFAULT_ORG_API_CIRCUIT_FAILURE_THRESHOLD
    org_api_circuit_reset_seconds: float = DEFAULT_ORG_API_CIRCUIT_RESET_SECONDS
    email_sender_backend: str = DEFAULT_EMAIL_SENDER_BACKEND
    email_from: str = DEFAULT_EMAIL_FROM
    smtp_host: str = DEFAULT_SMTP_HOST
    smtp_port: int = DEFAULT_SMTP_PORT
    smtp_timeout_seconds: float = DEFAULT_SMTP_TIMEOUT_SECONDS
    app_download_url: str = DEFAULT_APP_DOWNLOAD_URL
    redis_url: str = field(default=DEFAULT_REDIS_URL, repr=False)
    viacep_base_url: str = DEFAULT_VIACEP_BASE_URL
    viacep_timeout_seconds: float = DEFAULT_VIACEP_TIMEOUT_SECONDS
    viacep_max_retries: int = DEFAULT_VIACEP_MAX_RETRIES
    viacep_circuit_failure_threshold: int = DEFAULT_VIACEP_CIRCUIT_FAILURE_THRESHOLD
    viacep_circuit_reset_seconds: float = DEFAULT_VIACEP_CIRCUIT_RESET_SECONDS


def load_users_settings(env: Mapping[str, str] | None = None) -> UsersSettings:
    """Carrega as configuracoes a partir das variaveis de ambiente."""

    source = os.environ if env is None else env
    sura_env = _read_string(source, "SURA_ENV", DEFAULT_SURA_ENV).lower()

    if sura_env not in SURA_ENVS:
        raise ValueError(f"SURA_ENV deve ser um de: {', '.join(SURA_ENVS)}.")

    email_sender_backend = _read_string(
        source, "EMAIL_SENDER_BACKEND", DEFAULT_EMAIL_SENDER_BACKEND
    ).lower()
    if email_sender_backend not in EMAIL_SENDER_BACKENDS:
        raise ValueError("EMAIL_SENDER_BACKEND deve ser 'noop' ou 'smtp'.")
    if email_sender_backend == "noop" and sura_env == "production":
        raise ValueError("EMAIL_SENDER_BACKEND=noop nao e permitido em SURA_ENV=production.")

    return UsersSettings(
        email_sender_backend=email_sender_backend,
        email_from=_read_string(source, "EMAIL_FROM", DEFAULT_EMAIL_FROM),
        smtp_host=_read_string(source, "SMTP_HOST", DEFAULT_SMTP_HOST),
        smtp_port=_read_number(source, "SMTP_PORT", DEFAULT_SMTP_PORT, int, 0),
        smtp_timeout_seconds=_read_number(
            source, "SMTP_TIMEOUT_SECONDS", DEFAULT_SMTP_TIMEOUT_SECONDS, float, 0
        ),
        app_download_url=_read_string(source, "APP_DOWNLOAD_URL", DEFAULT_APP_DOWNLOAD_URL),
        database_url=_read_string(source, "DATABASE_URL", DEFAULT_DATABASE_URL),
        sura_env=sura_env,
        auth_api_base_url=_read_string(source, "AUTH_API_BASE_URL", DEFAULT_AUTH_API_BASE_URL),
        auth_api_timeout_seconds=_read_number(
            source, "AUTH_API_TIMEOUT_SECONDS", DEFAULT_AUTH_API_TIMEOUT_SECONDS, float, 0
        ),
        auth_api_max_retries=_read_number(
            source, "AUTH_API_MAX_RETRIES", DEFAULT_AUTH_API_MAX_RETRIES, int, -1
        ),
        auth_api_circuit_failure_threshold=_read_number(
            source,
            "AUTH_API_CIRCUIT_FAILURE_THRESHOLD",
            DEFAULT_AUTH_API_CIRCUIT_FAILURE_THRESHOLD,
            int,
            0,
        ),
        auth_api_circuit_reset_seconds=_read_number(
            source,
            "AUTH_API_CIRCUIT_RESET_SECONDS",
            DEFAULT_AUTH_API_CIRCUIT_RESET_SECONDS,
            float,
            0,
        ),
        org_api_base_url=_read_string(source, "ORG_API_BASE_URL", DEFAULT_ORG_API_BASE_URL),
        org_api_timeout_seconds=_read_number(
            source, "ORG_API_TIMEOUT_SECONDS", DEFAULT_ORG_API_TIMEOUT_SECONDS, float, 0
        ),
        org_api_max_retries=_read_number(
            source, "ORG_API_MAX_RETRIES", DEFAULT_ORG_API_MAX_RETRIES, int, -1
        ),
        org_api_circuit_failure_threshold=_read_number(
            source,
            "ORG_API_CIRCUIT_FAILURE_THRESHOLD",
            DEFAULT_ORG_API_CIRCUIT_FAILURE_THRESHOLD,
            int,
            0,
        ),
        org_api_circuit_reset_seconds=_read_number(
            source,
            "ORG_API_CIRCUIT_RESET_SECONDS",
            DEFAULT_ORG_API_CIRCUIT_RESET_SECONDS,
            float,
            0,
        ),
        redis_url=_read_string(source, "REDIS_URL", DEFAULT_REDIS_URL),
        viacep_base_url=_read_string(source, "VIACEP_BASE_URL", DEFAULT_VIACEP_BASE_URL),
        viacep_timeout_seconds=_read_number(
            source, "VIACEP_TIMEOUT_SECONDS", DEFAULT_VIACEP_TIMEOUT_SECONDS, float, 0
        ),
        viacep_max_retries=_read_number(
            source, "VIACEP_MAX_RETRIES", DEFAULT_VIACEP_MAX_RETRIES, int, -1
        ),
        viacep_circuit_failure_threshold=_read_number(
            source,
            "VIACEP_CIRCUIT_FAILURE_THRESHOLD",
            DEFAULT_VIACEP_CIRCUIT_FAILURE_THRESHOLD,
            int,
            0,
        ),
        viacep_circuit_reset_seconds=_read_number(
            source,
            "VIACEP_CIRCUIT_RESET_SECONDS",
            DEFAULT_VIACEP_CIRCUIT_RESET_SECONDS,
            float,
            0,
        ),
    )


def _read_string(source: Mapping[str, str], name: str, default: str) -> str:
    raw_value = source.get(name)

    if raw_value is None or not raw_value.strip():
        return default

    return raw_value.strip()


def _read_number[T: (int, float)](
    source: Mapping[str, str],
    name: str,
    default: T,
    kind: type[T],
    must_exceed: int,
) -> T:
    """Le um numero maior que `must_exceed`; vazio ou ausente usa o padrao."""

    raw_value = source.get(name)

    if raw_value is None or not raw_value.strip():
        return default

    try:
        value = kind(raw_value.strip())
    except ValueError as exc:
        raise ValueError(f"{name} deve ser um numero maior que {must_exceed}.") from exc

    if not math.isfinite(value) or value <= must_exceed:
        raise ValueError(f"{name} deve ser um numero maior que {must_exceed}.")

    return value
