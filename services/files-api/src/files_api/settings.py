"""Configuracao do files-api, lida de variaveis de ambiente.

As variaveis `S3_*` tem os mesmos nomes do `infra/compose/.env.example` (ADR-022):
`S3_PUBLIC_ENDPOINT_URL` assina as URLs que o cliente abre, e `S3_ENDPOINT_URL` e o
endereco que o proprio servico usa nas rotinas internas.
Os valores de timeout, retentativa e circuit breaker sao padroes de desenvolvimento:
o HLD geral exige esses mecanismos, mas nao fixa os numeros. A validade da URL de
escrita e PENDENTE no contrato de Arquivos; o padrao de 10 minutos segue o exemplo
do `createFile` e pode ser ajustado sem mudar o codigo.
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
DEFAULT_REPOSITORY_BACKEND = "memory"
DEFAULT_DATABASE_URL = ""
DEFAULT_SURA_ENV = "local"
DEFAULT_S3_REGION = "us-east-1"
DEFAULT_UPLOAD_URL_TTL_SECONDS = 600


@dataclass(frozen=True)
class FilesSettings:
    """Valores de configuracao do Servico de Arquivos."""

    auth_api_base_url: str = DEFAULT_AUTH_API_BASE_URL
    auth_api_timeout_seconds: float = DEFAULT_AUTH_API_TIMEOUT_SECONDS
    auth_api_max_retries: int = DEFAULT_AUTH_API_MAX_RETRIES
    auth_api_circuit_failure_threshold: int = DEFAULT_AUTH_API_CIRCUIT_FAILURE_THRESHOLD
    auth_api_circuit_reset_seconds: float = DEFAULT_AUTH_API_CIRCUIT_RESET_SECONDS
    repository_backend: str = DEFAULT_REPOSITORY_BACKEND
    database_url: str = field(default=DEFAULT_DATABASE_URL, repr=False)
    sura_env: str = DEFAULT_SURA_ENV
    s3_public_endpoint_url: str = ""
    s3_endpoint_url: str = ""
    s3_region: str = DEFAULT_S3_REGION
    s3_bucket: str = ""
    s3_access_key_id: str = field(default="", repr=False)
    s3_secret_access_key: str = field(default="", repr=False)
    upload_url_ttl_seconds: int = DEFAULT_UPLOAD_URL_TTL_SECONDS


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
        repository_backend=repository_backend,
        database_url=database_url,
        sura_env=_read_string(source, "SURA_ENV", DEFAULT_SURA_ENV).lower(),
        s3_public_endpoint_url=_read_string(source, "S3_PUBLIC_ENDPOINT_URL", ""),
        s3_endpoint_url=_read_string(source, "S3_ENDPOINT_URL", ""),
        s3_region=_read_string(source, "S3_REGION", DEFAULT_S3_REGION),
        s3_bucket=_read_string(source, "S3_BUCKET_ARQUIVOS", ""),
        s3_access_key_id=_read_string(source, "S3_ACCESS_KEY_ID", ""),
        s3_secret_access_key=_read_string(source, "S3_SECRET_ACCESS_KEY", ""),
        upload_url_ttl_seconds=_read_positive_int(
            source,
            "FILES_UPLOAD_URL_TTL_SECONDS",
            DEFAULT_UPLOAD_URL_TTL_SECONDS,
        ),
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
