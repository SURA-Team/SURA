"""Configuracao do org-api, lida de variaveis de ambiente.

Os valores de timeout, retentativa e circuit breaker sao padroes de desenvolvimento:
o HLD geral exige esses mecanismos, mas nao fixa os numeros.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field

REPOSITORY_BACKENDS = ("memory", "postgres")

DEFAULT_AUTH_API_BASE_URL = "http://localhost:8000/api/v1"
DEFAULT_AUTH_API_TIMEOUT_SECONDS = 2.0
DEFAULT_AUTH_API_MAX_RETRIES = 1
DEFAULT_AUTH_API_CIRCUIT_FAILURE_THRESHOLD = 5
DEFAULT_AUTH_API_CIRCUIT_RESET_SECONDS = 30.0
DEFAULT_USERS_API_BASE_URL = "http://localhost:8020/api/v1"
DEFAULT_USERS_API_TIMEOUT_SECONDS = 2.0
DEFAULT_USERS_API_MAX_RETRIES = 1
DEFAULT_USERS_API_CIRCUIT_FAILURE_THRESHOLD = 5
DEFAULT_USERS_API_CIRCUIT_RESET_SECONDS = 30.0
# Validade do cache da contagem de colaboradores. O ADR-016 pede vida curta sem fixar o prazo;
# 60 segundos foi decisao do responsavel pela TASK-ORG-005 em 2026-10-15. Com 0, o cache
# fica desligado.
DEFAULT_USERS_API_LINK_COUNT_CACHE_TTL_SECONDS = 60.0
# O cancelamento dos convites revoga uma credencial por convite na Auth API, e por isso tem
# timeout proprio, maior que o das contagens (SPEC-010, D10).
DEFAULT_USERS_API_CANCELLATION_TIMEOUT_SECONDS = 15.0
# Nomes gravados no historico (SPEC-012, D3): uma tentativa, com este limite. Menor que o do
# users-api, que espera 2 segundos por tentativa de `applyUserPropertyManagerChange`.
DEFAULT_HISTORY_NAMES_TIMEOUT_SECONDS = 1.0
# Teto de itens da exportacao do historico (SPEC-012, D9): acima dele, a resposta e 400, sem
# arquivo cortado.
DEFAULT_HISTORY_EXPORT_MAX_ITEMS = 50_000
DEFAULT_FILES_API_BASE_URL = "http://localhost:8030/api/v1"
DEFAULT_FILES_API_TIMEOUT_SECONDS = 2.0
DEFAULT_FILES_API_MAX_RETRIES = 1
DEFAULT_FILES_API_CIRCUIT_FAILURE_THRESHOLD = 5
DEFAULT_FILES_API_CIRCUIT_RESET_SECONDS = 30.0
# Consulta de empresa por CNPJ (TASK-ORG-054, ADR-033): BrasilAPI real em todos os
# ambientes, inclusive o local; os testes automatizados usam um duble. Sem cache nem limite
# proprio de consultas (ADR-033). Os numeros seguem a consulta por CEP do ADR-027.
DEFAULT_BRASILAPI_BASE_URL = "https://brasilapi.com.br/api"
DEFAULT_BRASILAPI_TIMEOUT_SECONDS = 2.0
DEFAULT_BRASILAPI_MAX_RETRIES = 1
DEFAULT_BRASILAPI_CIRCUIT_FAILURE_THRESHOLD = 5
DEFAULT_BRASILAPI_CIRCUIT_RESET_SECONDS = 30.0
# Consulta de endereco por CEP da propriedade (SPEC-005, D4; ADR-027): ViaCEP real em todos
# os ambientes, inclusive o local; os testes automatizados usam um duble. Os mesmos padroes
# do users-api, sem cache nem limite proprio de consultas (ADR-027).
DEFAULT_VIACEP_BASE_URL = "https://viacep.com.br/ws"
DEFAULT_VIACEP_TIMEOUT_SECONDS = 2.0
DEFAULT_VIACEP_MAX_RETRIES = 1
DEFAULT_VIACEP_CIRCUIT_FAILURE_THRESHOLD = 5
DEFAULT_VIACEP_CIRCUIT_RESET_SECONDS = 30.0
DEFAULT_REPOSITORY_BACKEND = "memory"
DEFAULT_DATABASE_URL = ""
DEFAULT_SURA_ENV = "local"
# Emissor esperado no token de servico das operacoes internas (ADR-031), como no files-api.
DEFAULT_JWT_ISSUER = "sura-auth-api"
# Ambientes em que as rotas internas dos outros servicos dispensam o token de servico
# (ADR-031). Fora deles, o org-api nao sobe sem `SERVICE_CLIENT_SECRET`: sem o token, as
# chamadas aos Servicos de Arquivos e de Usuarios seriam recusadas (TASK-USER-034).
ENVS_WITHOUT_SERVICE_TOKEN = ("local", "test")


@dataclass(frozen=True)
class OrgSettings:
    """Valores de configuracao do servico de Estrutura Organizacional."""

    auth_api_base_url: str = DEFAULT_AUTH_API_BASE_URL
    auth_api_timeout_seconds: float = DEFAULT_AUTH_API_TIMEOUT_SECONDS
    auth_api_max_retries: int = DEFAULT_AUTH_API_MAX_RETRIES
    auth_api_circuit_failure_threshold: int = DEFAULT_AUTH_API_CIRCUIT_FAILURE_THRESHOLD
    auth_api_circuit_reset_seconds: float = DEFAULT_AUTH_API_CIRCUIT_RESET_SECONDS
    users_api_base_url: str = DEFAULT_USERS_API_BASE_URL
    users_api_timeout_seconds: float = DEFAULT_USERS_API_TIMEOUT_SECONDS
    users_api_max_retries: int = DEFAULT_USERS_API_MAX_RETRIES
    users_api_circuit_failure_threshold: int = DEFAULT_USERS_API_CIRCUIT_FAILURE_THRESHOLD
    users_api_circuit_reset_seconds: float = DEFAULT_USERS_API_CIRCUIT_RESET_SECONDS
    users_api_link_count_cache_ttl_seconds: float = DEFAULT_USERS_API_LINK_COUNT_CACHE_TTL_SECONDS
    users_api_cancellation_timeout_seconds: float = DEFAULT_USERS_API_CANCELLATION_TIMEOUT_SECONDS
    history_names_timeout_seconds: float = DEFAULT_HISTORY_NAMES_TIMEOUT_SECONDS
    history_export_max_items: int = DEFAULT_HISTORY_EXPORT_MAX_ITEMS
    files_api_base_url: str = DEFAULT_FILES_API_BASE_URL
    files_api_timeout_seconds: float = DEFAULT_FILES_API_TIMEOUT_SECONDS
    files_api_max_retries: int = DEFAULT_FILES_API_MAX_RETRIES
    files_api_circuit_failure_threshold: int = DEFAULT_FILES_API_CIRCUIT_FAILURE_THRESHOLD
    files_api_circuit_reset_seconds: float = DEFAULT_FILES_API_CIRCUIT_RESET_SECONDS
    brasilapi_base_url: str = DEFAULT_BRASILAPI_BASE_URL
    brasilapi_timeout_seconds: float = DEFAULT_BRASILAPI_TIMEOUT_SECONDS
    brasilapi_max_retries: int = DEFAULT_BRASILAPI_MAX_RETRIES
    brasilapi_circuit_failure_threshold: int = DEFAULT_BRASILAPI_CIRCUIT_FAILURE_THRESHOLD
    brasilapi_circuit_reset_seconds: float = DEFAULT_BRASILAPI_CIRCUIT_RESET_SECONDS
    viacep_base_url: str = DEFAULT_VIACEP_BASE_URL
    viacep_timeout_seconds: float = DEFAULT_VIACEP_TIMEOUT_SECONDS
    viacep_max_retries: int = DEFAULT_VIACEP_MAX_RETRIES
    viacep_circuit_failure_threshold: int = DEFAULT_VIACEP_CIRCUIT_FAILURE_THRESHOLD
    viacep_circuit_reset_seconds: float = DEFAULT_VIACEP_CIRCUIT_RESET_SECONDS
    repository_backend: str = DEFAULT_REPOSITORY_BACKEND
    database_url: str = field(default=DEFAULT_DATABASE_URL, repr=False)
    sura_env: str = DEFAULT_SURA_ENV
    jwt_issuer: str = DEFAULT_JWT_ISSUER
    # Segredo do org-api para pedir o token de servico a Auth API (ADR-031). Vazio, o
    # org-api chama as rotas internas sem o token, o que so `local` e `test` aceitam.
    service_client_secret: str = field(default="", repr=False)


def load_org_settings(env: Mapping[str, str] | None = None) -> OrgSettings:
    """Carrega as configuracoes a partir das variaveis de ambiente."""

    source = os.environ if env is None else env
    sura_env = _read_string(source, "SURA_ENV", DEFAULT_SURA_ENV).lower()
    service_client_secret = _read_string(source, "SERVICE_CLIENT_SECRET", "")
    if sura_env not in ENVS_WITHOUT_SERVICE_TOKEN and not service_client_secret:
        raise ValueError("SERVICE_CLIENT_SECRET e obrigatorio fora de local e test (ADR-031).")

    repository_backend = _read_string(
        source,
        "ORG_REPOSITORY_BACKEND",
        DEFAULT_REPOSITORY_BACKEND,
    ).lower()

    if repository_backend not in REPOSITORY_BACKENDS:
        raise ValueError("ORG_REPOSITORY_BACKEND deve ser memory ou postgres.")

    database_url = _normalize_database_url(
        _read_string(source, "DATABASE_URL", DEFAULT_DATABASE_URL)
    )
    if repository_backend == "postgres" and not database_url:
        raise ValueError("DATABASE_URL deve ser informado quando o backend for postgres.")

    return OrgSettings(
        auth_api_base_url=_read_string(source, "AUTH_API_BASE_URL", DEFAULT_AUTH_API_BASE_URL),
        auth_api_timeout_seconds=_read_positive_float(
            source,
            "AUTH_API_TIMEOUT_SECONDS",
            DEFAULT_AUTH_API_TIMEOUT_SECONDS,
        ),
        auth_api_max_retries=_read_non_negative_int(
            source,
            "AUTH_API_MAX_RETRIES",
            DEFAULT_AUTH_API_MAX_RETRIES,
        ),
        auth_api_circuit_failure_threshold=_read_positive_int(
            source,
            "AUTH_API_CIRCUIT_FAILURE_THRESHOLD",
            DEFAULT_AUTH_API_CIRCUIT_FAILURE_THRESHOLD,
        ),
        auth_api_circuit_reset_seconds=_read_positive_float(
            source,
            "AUTH_API_CIRCUIT_RESET_SECONDS",
            DEFAULT_AUTH_API_CIRCUIT_RESET_SECONDS,
        ),
        users_api_base_url=_read_string(
            source,
            "USERS_API_BASE_URL",
            DEFAULT_USERS_API_BASE_URL,
        ),
        users_api_timeout_seconds=_read_positive_float(
            source,
            "USERS_API_TIMEOUT_SECONDS",
            DEFAULT_USERS_API_TIMEOUT_SECONDS,
        ),
        users_api_max_retries=_read_non_negative_int(
            source,
            "USERS_API_MAX_RETRIES",
            DEFAULT_USERS_API_MAX_RETRIES,
        ),
        users_api_circuit_failure_threshold=_read_positive_int(
            source,
            "USERS_API_CIRCUIT_FAILURE_THRESHOLD",
            DEFAULT_USERS_API_CIRCUIT_FAILURE_THRESHOLD,
        ),
        users_api_circuit_reset_seconds=_read_positive_float(
            source,
            "USERS_API_CIRCUIT_RESET_SECONDS",
            DEFAULT_USERS_API_CIRCUIT_RESET_SECONDS,
        ),
        users_api_link_count_cache_ttl_seconds=_read_non_negative_float(
            source,
            "USERS_API_LINK_COUNT_CACHE_TTL_SECONDS",
            DEFAULT_USERS_API_LINK_COUNT_CACHE_TTL_SECONDS,
        ),
        users_api_cancellation_timeout_seconds=_read_positive_float(
            source,
            "USERS_API_CANCELLATION_TIMEOUT_SECONDS",
            DEFAULT_USERS_API_CANCELLATION_TIMEOUT_SECONDS,
        ),
        history_names_timeout_seconds=_read_positive_float(
            source,
            "HISTORY_NAMES_TIMEOUT_SECONDS",
            DEFAULT_HISTORY_NAMES_TIMEOUT_SECONDS,
        ),
        history_export_max_items=_read_positive_int(
            source,
            "HISTORY_EXPORT_MAX_ITEMS",
            DEFAULT_HISTORY_EXPORT_MAX_ITEMS,
        ),
        files_api_base_url=_read_string(
            source,
            "FILES_API_BASE_URL",
            DEFAULT_FILES_API_BASE_URL,
        ),
        files_api_timeout_seconds=_read_positive_float(
            source,
            "FILES_API_TIMEOUT_SECONDS",
            DEFAULT_FILES_API_TIMEOUT_SECONDS,
        ),
        files_api_max_retries=_read_non_negative_int(
            source,
            "FILES_API_MAX_RETRIES",
            DEFAULT_FILES_API_MAX_RETRIES,
        ),
        files_api_circuit_failure_threshold=_read_positive_int(
            source,
            "FILES_API_CIRCUIT_FAILURE_THRESHOLD",
            DEFAULT_FILES_API_CIRCUIT_FAILURE_THRESHOLD,
        ),
        files_api_circuit_reset_seconds=_read_positive_float(
            source,
            "FILES_API_CIRCUIT_RESET_SECONDS",
            DEFAULT_FILES_API_CIRCUIT_RESET_SECONDS,
        ),
        brasilapi_base_url=_read_string(
            source,
            "BRASILAPI_BASE_URL",
            DEFAULT_BRASILAPI_BASE_URL,
        ),
        brasilapi_timeout_seconds=_read_positive_float(
            source,
            "BRASILAPI_TIMEOUT_SECONDS",
            DEFAULT_BRASILAPI_TIMEOUT_SECONDS,
        ),
        brasilapi_max_retries=_read_non_negative_int(
            source,
            "BRASILAPI_MAX_RETRIES",
            DEFAULT_BRASILAPI_MAX_RETRIES,
        ),
        brasilapi_circuit_failure_threshold=_read_positive_int(
            source,
            "BRASILAPI_CIRCUIT_FAILURE_THRESHOLD",
            DEFAULT_BRASILAPI_CIRCUIT_FAILURE_THRESHOLD,
        ),
        brasilapi_circuit_reset_seconds=_read_positive_float(
            source,
            "BRASILAPI_CIRCUIT_RESET_SECONDS",
            DEFAULT_BRASILAPI_CIRCUIT_RESET_SECONDS,
        ),
        viacep_base_url=_read_string(source, "VIACEP_BASE_URL", DEFAULT_VIACEP_BASE_URL),
        viacep_timeout_seconds=_read_positive_float(
            source,
            "VIACEP_TIMEOUT_SECONDS",
            DEFAULT_VIACEP_TIMEOUT_SECONDS,
        ),
        viacep_max_retries=_read_non_negative_int(
            source,
            "VIACEP_MAX_RETRIES",
            DEFAULT_VIACEP_MAX_RETRIES,
        ),
        viacep_circuit_failure_threshold=_read_positive_int(
            source,
            "VIACEP_CIRCUIT_FAILURE_THRESHOLD",
            DEFAULT_VIACEP_CIRCUIT_FAILURE_THRESHOLD,
        ),
        viacep_circuit_reset_seconds=_read_positive_float(
            source,
            "VIACEP_CIRCUIT_RESET_SECONDS",
            DEFAULT_VIACEP_CIRCUIT_RESET_SECONDS,
        ),
        repository_backend=repository_backend,
        database_url=database_url,
        sura_env=sura_env,
        jwt_issuer=_read_string(source, "JWT_ISSUER", DEFAULT_JWT_ISSUER),
        service_client_secret=service_client_secret,
    )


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


def _read_non_negative_float(source: Mapping[str, str], name: str, default: float) -> float:
    raw_value = source.get(name)
    if raw_value is None or not raw_value.strip():
        return default
    try:
        value = float(raw_value)
    except ValueError as exc:
        raise ValueError(f"{name} deve ser um numero nao negativo.") from exc
    if value < 0:
        raise ValueError(f"{name} deve ser um numero nao negativo.")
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
