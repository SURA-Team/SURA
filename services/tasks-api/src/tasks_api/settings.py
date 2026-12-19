"""Configuracao do tasks-api, lida de variaveis de ambiente.

As URLs-base das dependencias ja incluem `/api/v1` (ADR-012). Os valores de timeout,
retentativa e circuit breaker sao padroes de desenvolvimento, os mesmos do chat-api e do
org-api: o HLD geral (secao 5.4) exige esses mecanismos, mas nao fixa os numeros.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DEFAULT_DATABASE_URL = ""
DEFAULT_SURA_ENV = "local"
# Ambientes em que as rotas internas dispensam o token de servico (ADR-031). Fora deles,
# o servico nao sobe sem `SERVICE_CLIENT_SECRET`: sem o token, toda chamada as rotas
# internas de Usuarios e de Estrutura receberia 401, como no chat-api (SPEC-022, T086).
ENVS_WITHOUT_SERVICE_TOKEN = ("local", "test")
DEFAULT_TIMEOUT_SECONDS = 2.0
DEFAULT_MAX_RETRIES = 1
DEFAULT_CIRCUIT_FAILURE_THRESHOLD = 5
DEFAULT_CIRCUIT_RESET_SECONDS = 30.0
DEFAULT_AUTH_API_BASE_URL = "http://localhost:8000/api/v1"
DEFAULT_USERS_API_BASE_URL = "http://localhost:8020/api/v1"
DEFAULT_FILES_API_BASE_URL = "http://localhost:8030/api/v1"
DEFAULT_ORG_API_BASE_URL = "http://localhost:8010/api/v1"
DEFAULT_NOTIFICATIONS_API_BASE_URL = "http://localhost:8060/api/v1"
# Tempo limite da publicacao dos avisos (SPEC-037, D3), como no files-api.
DEFAULT_NOTIFICATIONS_API_TIMEOUT_SECONDS = 3.0
# Fuso do calculo de `overdue` na leitura (pesquisa da SPEC-035, D7).
DEFAULT_TIME_ZONE = "America/Sao_Paulo"
# Emissor dos tokens da Auth API, conferido no token de servico das operacoes internas
# (ADR-031; SPEC-030, `getTaskSummary`).
DEFAULT_JWT_ISSUER = "sura-auth-api"
# Intervalo da rotina `tasks-assignee-reconciliation` (D10): 15 minutos.
DEFAULT_RECONCILIATION_INTERVAL_SECONDS = 900
# Guarda das tarefas, contada da conclusao ou da exclusao (D14; DEC-024 q1).
DEFAULT_RETENTION_YEARS = 5


@dataclass(frozen=True)
class DependencySettings:
    """Endereco e limites de chamada de um servico de que o tasks-api depende."""

    base_url: str
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS
    max_retries: int = DEFAULT_MAX_RETRIES
    circuit_failure_threshold: int = DEFAULT_CIRCUIT_FAILURE_THRESHOLD
    circuit_reset_seconds: float = DEFAULT_CIRCUIT_RESET_SECONDS


@dataclass(frozen=True)
class TasksSettings:
    """Valores de configuracao do Servico de Gerenciamento de Tarefas."""

    database_url: str = field(default=DEFAULT_DATABASE_URL, repr=False)
    # Conexao do papel `sura_tarefas_expurgo`, so da rotina de expurgo (D12 e D14).
    purge_database_url: str = field(default=DEFAULT_DATABASE_URL, repr=False)
    sura_env: str = DEFAULT_SURA_ENV
    auth_api: DependencySettings = DependencySettings(DEFAULT_AUTH_API_BASE_URL)
    users_api: DependencySettings = DependencySettings(DEFAULT_USERS_API_BASE_URL)
    org_api: DependencySettings = DependencySettings(DEFAULT_ORG_API_BASE_URL)
    files_api: DependencySettings = DependencySettings(DEFAULT_FILES_API_BASE_URL)
    # Publicacao dos avisos de tarefa (SPEC-037, D3): sem retentativa nem circuit breaker,
    # porque quem repete e a rotina do pedido de envio.
    notifications_api: DependencySettings = DependencySettings(
        DEFAULT_NOTIFICATIONS_API_BASE_URL,
        timeout_seconds=DEFAULT_NOTIFICATIONS_API_TIMEOUT_SECONDS,
    )
    time_zone: str = DEFAULT_TIME_ZONE
    reconciliation_interval_seconds: int = DEFAULT_RECONCILIATION_INTERVAL_SECONDS
    retention_years: int = DEFAULT_RETENTION_YEARS
    # Segredo do tasks-api para pedir o token de servico a Auth API (ADR-031). Vazio, o
    # servico nao envia o token, o que so `local` e `test` aceitam; fora deles, a carga
    # recusa.
    service_client_secret: str = field(default="", repr=False)
    jwt_issuer: str = DEFAULT_JWT_ISSUER


def load_tasks_settings(env: Mapping[str, str] | None = None) -> TasksSettings:
    """Carrega as configuracoes a partir das variaveis de ambiente."""

    source = os.environ if env is None else env
    sura_env = _read_string(source, "SURA_ENV", DEFAULT_SURA_ENV).lower()
    service_client_secret = _read_string(source, "SERVICE_CLIENT_SECRET", "")
    if sura_env not in ENVS_WITHOUT_SERVICE_TOKEN and not service_client_secret:
        raise ValueError("SERVICE_CLIENT_SECRET e obrigatorio fora de local e test (ADR-031).")

    return TasksSettings(
        database_url=_normalize_database_url(
            _read_string(source, "DATABASE_URL", DEFAULT_DATABASE_URL)
        ),
        purge_database_url=_normalize_database_url(
            _read_string(source, "TASKS_PURGE_DATABASE_URL", DEFAULT_DATABASE_URL)
        ),
        sura_env=sura_env,
        auth_api=_read_dependency(source, "AUTH_API", DEFAULT_AUTH_API_BASE_URL),
        users_api=_read_dependency(source, "USERS_API", DEFAULT_USERS_API_BASE_URL),
        org_api=_read_dependency(source, "ORG_API", DEFAULT_ORG_API_BASE_URL),
        files_api=_read_dependency(source, "FILES_API", DEFAULT_FILES_API_BASE_URL),
        notifications_api=DependencySettings(
            base_url=_read_string(
                source, "NOTIFICATIONS_API_BASE_URL", DEFAULT_NOTIFICATIONS_API_BASE_URL
            ),
            timeout_seconds=_read_positive_float(
                source,
                "NOTIFICATIONS_API_TIMEOUT_SECONDS",
                DEFAULT_NOTIFICATIONS_API_TIMEOUT_SECONDS,
            ),
        ),
        time_zone=_read_time_zone(source, "TASKS_TIME_ZONE", DEFAULT_TIME_ZONE),
        reconciliation_interval_seconds=_read_positive_int(
            source,
            "TASKS_RECONCILIATION_INTERVAL_SECONDS",
            DEFAULT_RECONCILIATION_INTERVAL_SECONDS,
        ),
        retention_years=_read_positive_int(
            source, "TASKS_RETENTION_YEARS", DEFAULT_RETENTION_YEARS
        ),
        service_client_secret=service_client_secret,
        jwt_issuer=_read_string(source, "JWT_ISSUER", DEFAULT_JWT_ISSUER),
    )


def _read_dependency(
    source: Mapping[str, str], prefix: str, default_base_url: str
) -> DependencySettings:
    """Le `<PREFIXO>_BASE_URL`, `_TIMEOUT_SECONDS`, `_MAX_RETRIES` e os do circuit breaker."""

    return DependencySettings(
        base_url=_read_string(source, f"{prefix}_BASE_URL", default_base_url),
        timeout_seconds=_read_positive_float(
            source, f"{prefix}_TIMEOUT_SECONDS", DEFAULT_TIMEOUT_SECONDS
        ),
        max_retries=_read_non_negative_int(source, f"{prefix}_MAX_RETRIES", DEFAULT_MAX_RETRIES),
        circuit_failure_threshold=_read_positive_int(
            source, f"{prefix}_CIRCUIT_FAILURE_THRESHOLD", DEFAULT_CIRCUIT_FAILURE_THRESHOLD
        ),
        circuit_reset_seconds=_read_positive_float(
            source, f"{prefix}_CIRCUIT_RESET_SECONDS", DEFAULT_CIRCUIT_RESET_SECONDS
        ),
    )


def _read_time_zone(source: Mapping[str, str], name: str, default: str) -> str:
    """Le um fuso da base IANA, como `America/Sao_Paulo`; recusa o que nao existe."""

    value = _read_string(source, name, default)
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(f"{name} deve ser um fuso valido, como {DEFAULT_TIME_ZONE}.") from exc
    return value


def _read_string(source: Mapping[str, str], name: str, default: str) -> str:
    value = source.get(name)
    if value is None or not value.strip():
        return default
    return value.strip()


def _read_positive_float(source: Mapping[str, str], name: str, default: float) -> float:
    raw_value = source.get(name)
    if raw_value is None or not raw_value.strip():
        return default
    try:
        value = float(raw_value)
    except ValueError as exc:
        raise ValueError(f"{name} deve ser um numero positivo.") from exc
    if value <= 0:
        raise ValueError(f"{name} deve ser um numero positivo.")
    return value


def _read_positive_int(source: Mapping[str, str], name: str, default: int) -> int:
    value = _read_non_negative_int(source, name, default)
    if value == 0:
        raise ValueError(f"{name} deve ser um inteiro positivo.")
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


def _normalize_database_url(database_url: str) -> str:
    """Normaliza URLs PostgreSQL para o driver psycopg 3 no SQLAlchemy."""

    if database_url.startswith("postgresql://"):
        return f"postgresql+psycopg://{database_url.removeprefix('postgresql://')}"
    return database_url
