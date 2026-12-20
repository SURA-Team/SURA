"""Configuracao do files-api, lida de variaveis de ambiente.

As variaveis `S3_*` tem os mesmos nomes do `infra/compose/.env.example` (ADR-022):
`S3_PUBLIC_ENDPOINT_URL` assina as URLs que o cliente abre, e `S3_ENDPOINT_URL` e o
endereco que o proprio servico usa nas rotinas internas.
Os valores de timeout, retentativa e circuit breaker sao padroes de desenvolvimento:
o HLD geral exige esses mecanismos, mas nao fixa os numeros. A URL de escrita vale 10
minutos (contrato de Arquivos, `FileUpload`; decisao tecnica do Tech Lead de 2026-12-09,
SPEC-001), ajustavel sem mudar o codigo.

`S3_BUCKET_QUARENTENA` recebe os envios ate a verificacao do ADR-023, e
`S3_BUCKET_ARQUIVOS` guarda so o conteudo liberado. Os dois precisam ser diferentes.

`FILES_SCAN_BACKEND` escolhe a implementacao da varredura antimalware (ADR-021). Vazio,
nenhuma varredura esta configurada e nenhum arquivo e liberado. `simulated` so e aceito
com `SURA_ENV` `local` ou `test`: em qualquer outro ambiente, a configuracao e recusada.

As variaveis `USERS_API_*` servem ao comando de registro do catalogo de permissoes
(`files_api.register_permission_catalog`, TASK-ARQ-006) e, desde a SPEC-001, a consulta
do nome de quem enviou (`lookupUsersByIds`, R6): timeout de 2 s, uma retentativa e
circuit breaker de 5 falhas e 30 s. Ate a SPEC-009, `USERS_API_BASE_URL` aponta para o
mock de Usuarios do Compose (ADR-021).

As variaveis `ORG_API_*` servem as consultas de Estrutura Organizacional do acesso as
pastas (SPEC-002, R1): responsabilidades, tipo e nome da propriedade e a lista das
propriedades com os setores. Timeout de 2 s, uma retentativa e circuit breaker de 5
falhas e 30 s, como em Usuarios. Ate a SPEC-009, o Compose aponta para o mock (ADR-021).

`SERVICE_CLIENT_SECRET` e o segredo de `arquivos` para pedir o token de servico a Auth
API (ADR-031). Vazio, o servico nao envia o token, o que so `local` e `test` aceitam;
fora deles, a carga da configuracao recusa.

`NOTIFICATIONS_API_BASE_URL` e o Servico de Notificacoes, que recebe os avisos do
resultado da verificacao (`publishNotifications`, SPEC-040, D3 e D17), com tempo limite
de 3 s em `NOTIFICATIONS_API_TIMEOUT_SECONDS`. A repeticao e da rotina
`files_api.jobs.publish_notifications`. Os avisos so saem com `FILES_REPOSITORY_BACKEND`
`postgres`: o pedido de envio e gravado no banco.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

REPOSITORY_BACKENDS = ("memory", "postgres")

SCAN_BACKEND_NONE = ""
SCAN_BACKEND_SIMULATED = "simulated"
SCAN_BACKENDS = (SCAN_BACKEND_NONE, SCAN_BACKEND_SIMULATED)
SIMULATED_SCAN_RESULTS = ("approve", "reject", "no_response", "unavailable")
# A varredura simulada e exclusiva do ambiente local de desenvolvimento (ADR-021,
# limite de uso 1), como as operacoes internas do files-api.
SIMULATED_SCAN_ENVIRONMENTS = frozenset({"local", "test"})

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
DEFAULT_ORG_API_BASE_URL = "http://localhost:8010/api/v1"
DEFAULT_ORG_API_TIMEOUT_SECONDS = 2.0
DEFAULT_ORG_API_MAX_RETRIES = 1
DEFAULT_ORG_API_CIRCUIT_FAILURE_THRESHOLD = 5
DEFAULT_ORG_API_CIRCUIT_RESET_SECONDS = 30.0
DEFAULT_NOTIFICATIONS_API_BASE_URL = "http://localhost:8060/api/v1"
DEFAULT_NOTIFICATIONS_API_TIMEOUT_SECONDS = 3.0
# Fuso dos horarios que o servico escreve nos avisos (SPEC-002, D4).
DEFAULT_TIME_ZONE = "America/Sao_Paulo"
# Ambientes em que o servico sobe sem o segredo do token de servico (ADR-031), como no
# chat-api.
ENVS_WITHOUT_SERVICE_TOKEN = frozenset({"local", "test"})
DEFAULT_REPOSITORY_BACKEND = "memory"
DEFAULT_DATABASE_URL = ""
DEFAULT_SURA_ENV = "local"
# Emissor dos tokens da Auth API, conferido no token de servico (ADR-031).
DEFAULT_JWT_ISSUER = "sura-auth-api"
DEFAULT_S3_REGION = "us-east-1"
DEFAULT_UPLOAD_URL_TTL_SECONDS = 600
DEFAULT_SIMULATED_SCAN_RESULT = "approve"


@dataclass(frozen=True)
class FilesSettings:
    """Valores de configuracao do Servico de Arquivos."""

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
    org_api_base_url: str = DEFAULT_ORG_API_BASE_URL
    org_api_timeout_seconds: float = DEFAULT_ORG_API_TIMEOUT_SECONDS
    org_api_max_retries: int = DEFAULT_ORG_API_MAX_RETRIES
    org_api_circuit_failure_threshold: int = DEFAULT_ORG_API_CIRCUIT_FAILURE_THRESHOLD
    org_api_circuit_reset_seconds: float = DEFAULT_ORG_API_CIRCUIT_RESET_SECONDS
    notifications_api_base_url: str = DEFAULT_NOTIFICATIONS_API_BASE_URL
    notifications_api_timeout_seconds: float = DEFAULT_NOTIFICATIONS_API_TIMEOUT_SECONDS
    repository_backend: str = DEFAULT_REPOSITORY_BACKEND
    database_url: str = field(default=DEFAULT_DATABASE_URL, repr=False)
    sura_env: str = DEFAULT_SURA_ENV
    jwt_issuer: str = DEFAULT_JWT_ISSUER
    s3_public_endpoint_url: str = ""
    s3_endpoint_url: str = ""
    s3_region: str = DEFAULT_S3_REGION
    s3_bucket: str = ""
    s3_quarantine_bucket: str = ""
    s3_access_key_id: str = field(default="", repr=False)
    s3_secret_access_key: str = field(default="", repr=False)
    upload_url_ttl_seconds: int = DEFAULT_UPLOAD_URL_TTL_SECONDS
    scan_backend: str = SCAN_BACKEND_NONE
    simulated_scan_result: str = DEFAULT_SIMULATED_SCAN_RESULT
    service_client_secret: str = field(default="", repr=False)
    time_zone: str = DEFAULT_TIME_ZONE


def load_files_settings(env: Mapping[str, str] | None = None) -> FilesSettings:
    """Carrega as configuracoes a partir das variaveis de ambiente."""

    source = os.environ if env is None else env
    repository_backend = _read_string(
        source,
        "FILES_REPOSITORY_BACKEND",
        DEFAULT_REPOSITORY_BACKEND,
    ).lower()

    if repository_backend not in REPOSITORY_BACKENDS:
        raise ValueError("FILES_REPOSITORY_BACKEND deve ser memory ou postgres.")

    database_url = _normalize_database_url(
        _read_string(source, "DATABASE_URL", DEFAULT_DATABASE_URL)
    )
    if repository_backend == "postgres" and not database_url:
        raise ValueError("DATABASE_URL deve ser informado quando o backend for postgres.")

    sura_env = _read_string(source, "SURA_ENV", DEFAULT_SURA_ENV).lower()
    s3_bucket = _read_string(source, "S3_BUCKET_ARQUIVOS", "")
    s3_quarantine_bucket = _read_string(source, "S3_BUCKET_QUARENTENA", "")
    if s3_bucket and s3_bucket == s3_quarantine_bucket:
        raise ValueError("S3_BUCKET_QUARENTENA deve ser diferente de S3_BUCKET_ARQUIVOS.")

    scan_backend = _read_string(source, "FILES_SCAN_BACKEND", SCAN_BACKEND_NONE).lower()
    if scan_backend not in SCAN_BACKENDS:
        raise ValueError("FILES_SCAN_BACKEND deve ser vazio ou simulated.")
    if scan_backend == SCAN_BACKEND_SIMULATED and sura_env not in SIMULATED_SCAN_ENVIRONMENTS:
        raise ValueError(
            "FILES_SCAN_BACKEND=simulated so pode ser usado com SURA_ENV local ou test."
        )

    simulated_scan_result = _read_string(
        source,
        "FILES_SCAN_SIMULATED_RESULT",
        DEFAULT_SIMULATED_SCAN_RESULT,
    ).lower()
    if simulated_scan_result not in SIMULATED_SCAN_RESULTS:
        raise ValueError(
            "FILES_SCAN_SIMULATED_RESULT deve ser approve, reject, no_response ou unavailable."
        )

    service_client_secret = _read_string(source, "SERVICE_CLIENT_SECRET", "")
    if sura_env not in ENVS_WITHOUT_SERVICE_TOKEN and not service_client_secret:
        raise ValueError("SERVICE_CLIENT_SECRET e obrigatorio fora de local e test (ADR-031).")

    return FilesSettings(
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
        users_api_base_url=_read_string(source, "USERS_API_BASE_URL", DEFAULT_USERS_API_BASE_URL),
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
        org_api_base_url=_read_string(source, "ORG_API_BASE_URL", DEFAULT_ORG_API_BASE_URL),
        org_api_timeout_seconds=_read_positive_float(
            source,
            "ORG_API_TIMEOUT_SECONDS",
            DEFAULT_ORG_API_TIMEOUT_SECONDS,
        ),
        org_api_max_retries=_read_non_negative_int(
            source,
            "ORG_API_MAX_RETRIES",
            DEFAULT_ORG_API_MAX_RETRIES,
        ),
        org_api_circuit_failure_threshold=_read_positive_int(
            source,
            "ORG_API_CIRCUIT_FAILURE_THRESHOLD",
            DEFAULT_ORG_API_CIRCUIT_FAILURE_THRESHOLD,
        ),
        org_api_circuit_reset_seconds=_read_positive_float(
            source,
            "ORG_API_CIRCUIT_RESET_SECONDS",
            DEFAULT_ORG_API_CIRCUIT_RESET_SECONDS,
        ),
        notifications_api_base_url=_read_string(
            source, "NOTIFICATIONS_API_BASE_URL", DEFAULT_NOTIFICATIONS_API_BASE_URL
        ),
        notifications_api_timeout_seconds=_read_positive_float(
            source,
            "NOTIFICATIONS_API_TIMEOUT_SECONDS",
            DEFAULT_NOTIFICATIONS_API_TIMEOUT_SECONDS,
        ),
        repository_backend=repository_backend,
        database_url=database_url,
        sura_env=sura_env,
        time_zone=_read_time_zone(source, "FILES_TIME_ZONE", DEFAULT_TIME_ZONE),
        jwt_issuer=_read_string(source, "JWT_ISSUER", DEFAULT_JWT_ISSUER),
        s3_public_endpoint_url=_read_string(source, "S3_PUBLIC_ENDPOINT_URL", ""),
        s3_endpoint_url=_read_string(source, "S3_ENDPOINT_URL", ""),
        s3_region=_read_string(source, "S3_REGION", DEFAULT_S3_REGION),
        s3_bucket=s3_bucket,
        s3_quarantine_bucket=s3_quarantine_bucket,
        s3_access_key_id=_read_string(source, "S3_ACCESS_KEY_ID", ""),
        s3_secret_access_key=_read_string(source, "S3_SECRET_ACCESS_KEY", ""),
        upload_url_ttl_seconds=_read_positive_int(
            source,
            "FILES_UPLOAD_URL_TTL_SECONDS",
            DEFAULT_UPLOAD_URL_TTL_SECONDS,
        ),
        scan_backend=scan_backend,
        simulated_scan_result=simulated_scan_result,
        service_client_secret=service_client_secret,
    )


def _read_time_zone(source: Mapping[str, str], name: str, default: str) -> str:
    """Le um fuso da base IANA, como `America/Sao_Paulo`; recusa o que nao existe."""

    value = _read_string(source, name, default)
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(f"{name} deve ser um fuso da base IANA.") from exc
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
