"""Configuracao do chat-api, lida de variaveis de ambiente.

As URLs-base das dependencias ja incluem `/api/v1` (ADR-012). Os valores de timeout,
retentativa e circuit breaker sao padroes de desenvolvimento, os mesmos do org-api: o HLD
geral (secao 5.4) exige esses mecanismos, mas nao fixa os numeros.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field

DEFAULT_DATABASE_URL = ""
DEFAULT_SURA_ENV = "local"
# Ambientes em que as rotas internas dispensam o token de servico (ADR-031). Fora deles,
# o servico nao sobe sem `SERVICE_CLIENT_SECRET`: sem o token, toda chamada interna
# receberia 401 (SPEC-022, T086).
ENVS_WITHOUT_SERVICE_TOKEN = ("local", "test")
DEFAULT_JWT_ISSUER = "sura-auth-api"
DEFAULT_TIMEOUT_SECONDS = 2.0
DEFAULT_MAX_RETRIES = 1
DEFAULT_CIRCUIT_FAILURE_THRESHOLD = 5
DEFAULT_CIRCUIT_RESET_SECONDS = 30.0
DEFAULT_AUTH_API_BASE_URL = "http://localhost:8000/api/v1"
DEFAULT_USERS_API_BASE_URL = "http://localhost:8020/api/v1"
DEFAULT_FILES_API_BASE_URL = "http://localhost:8030/api/v1"
DEFAULT_ORG_API_BASE_URL = "http://localhost:8010/api/v1"
# Intervalo da rotina `chat-member-reconciliation` (pesquisa da SPEC-022, R3): 15 minutos.
DEFAULT_RECONCILIATION_INTERVAL_SECONDS = 900
# Conexao em tempo real (SPEC-024, ADR-043). O endereco publico e o `wss://` devolvido no
# ticket; vazio, o ticket nao pode ser emitido. A distribuicao entrega em paralelo, ate a
# concorrencia, com timeout por conexao (pesquisa R5), e cada instancia confere o prazo das
# proprias conexoes no intervalo da verificacao (pesquisa R12).
DEFAULT_REALTIME_PUBLIC_URL = ""
DEFAULT_REALTIME_FANOUT_CONCURRENCY = 50
DEFAULT_REALTIME_FANOUT_TIMEOUT_SECONDS = 2.0
DEFAULT_REALTIME_EXPIRY_CHECK_SECONDS = 30
# Expurgo das mensagens (SPEC-026, pesquisa R7; ADR-059, itens 1 e 2): prazo de guarda em
# meses, contado do envio, e tamanho de cada lote apagado numa transacao.
DEFAULT_MESSAGE_RETENTION_MONTHS = 60
DEFAULT_MESSAGE_PURGE_BATCH_SIZE = 500


@dataclass(frozen=True)
class DependencySettings:
    """Endereco e limites de chamada de um servico de que o Chat depende."""

    base_url: str
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS
    max_retries: int = DEFAULT_MAX_RETRIES
    circuit_failure_threshold: int = DEFAULT_CIRCUIT_FAILURE_THRESHOLD
    circuit_reset_seconds: float = DEFAULT_CIRCUIT_RESET_SECONDS


@dataclass(frozen=True)
class ChatSettings:
    """Valores de configuracao do Servico de Chat."""

    database_url: str = field(default=DEFAULT_DATABASE_URL, repr=False)
    sura_env: str = DEFAULT_SURA_ENV
    jwt_issuer: str = DEFAULT_JWT_ISSUER
    auth_api: DependencySettings = DependencySettings(DEFAULT_AUTH_API_BASE_URL)
    users_api: DependencySettings = DependencySettings(DEFAULT_USERS_API_BASE_URL)
    org_api: DependencySettings = DependencySettings(DEFAULT_ORG_API_BASE_URL)
    files_api: DependencySettings = DependencySettings(DEFAULT_FILES_API_BASE_URL)
    reconciliation_interval_seconds: int = DEFAULT_RECONCILIATION_INTERVAL_SECONDS
    # Segredo do Chat para pedir o token de servico a Auth API (ADR-031). Vazio, o Chat
    # nao envia o token, o que so `local` e `test` aceitam; fora deles, a carga recusa.
    service_client_secret: str = field(default="", repr=False)
    realtime_public_url: str = DEFAULT_REALTIME_PUBLIC_URL
    realtime_fanout_concurrency: int = DEFAULT_REALTIME_FANOUT_CONCURRENCY
    realtime_fanout_timeout_seconds: float = DEFAULT_REALTIME_FANOUT_TIMEOUT_SECONDS
    realtime_expiry_check_seconds: int = DEFAULT_REALTIME_EXPIRY_CHECK_SECONDS
    message_retention_months: int = DEFAULT_MESSAGE_RETENTION_MONTHS
    message_purge_batch_size: int = DEFAULT_MESSAGE_PURGE_BATCH_SIZE


def load_chat_settings(env: Mapping[str, str] | None = None) -> ChatSettings:
    """Carrega as configuracoes a partir das variaveis de ambiente."""

    source = os.environ if env is None else env
    sura_env = _read_string(source, "SURA_ENV", DEFAULT_SURA_ENV).lower()
    service_client_secret = _read_string(source, "SERVICE_CLIENT_SECRET", "")
    if sura_env not in ENVS_WITHOUT_SERVICE_TOKEN and not service_client_secret:
        raise ValueError("SERVICE_CLIENT_SECRET e obrigatorio fora de local e test (ADR-031).")

    return ChatSettings(
        database_url=_normalize_database_url(
            _read_string(source, "DATABASE_URL", DEFAULT_DATABASE_URL)
        ),
        sura_env=sura_env,
        jwt_issuer=_read_string(source, "JWT_ISSUER", DEFAULT_JWT_ISSUER),
        auth_api=_read_dependency(source, "AUTH_API", DEFAULT_AUTH_API_BASE_URL),
        users_api=_read_dependency(source, "USERS_API", DEFAULT_USERS_API_BASE_URL),
        org_api=_read_dependency(source, "ORG_API", DEFAULT_ORG_API_BASE_URL),
        files_api=_read_dependency(source, "FILES_API", DEFAULT_FILES_API_BASE_URL),
        reconciliation_interval_seconds=_read_positive_int(
            source,
            "CHAT_RECONCILIATION_INTERVAL_SECONDS",
            DEFAULT_RECONCILIATION_INTERVAL_SECONDS,
        ),
        service_client_secret=service_client_secret,
        realtime_public_url=_read_string(
            source, "CHAT_REALTIME_PUBLIC_URL", DEFAULT_REALTIME_PUBLIC_URL
        ),
        realtime_fanout_concurrency=_read_positive_int(
            source, "CHAT_REALTIME_FANOUT_CONCURRENCY", DEFAULT_REALTIME_FANOUT_CONCURRENCY
        ),
        realtime_fanout_timeout_seconds=_read_positive_float(
            source,
            "CHAT_REALTIME_FANOUT_TIMEOUT_SECONDS",
            DEFAULT_REALTIME_FANOUT_TIMEOUT_SECONDS,
        ),
        realtime_expiry_check_seconds=_read_positive_int(
            source, "CHAT_REALTIME_EXPIRY_CHECK_SECONDS", DEFAULT_REALTIME_EXPIRY_CHECK_SECONDS
        ),
        # Valor invalido (zero, negativo ou texto) impede a carga e, com ela, a rotina de
        # expurgo de comecar, sem apagar nada (pesquisa R7).
        message_retention_months=_read_positive_int(
            source, "CHAT_MESSAGE_RETENTION_MONTHS", DEFAULT_MESSAGE_RETENTION_MONTHS
        ),
        message_purge_batch_size=_read_positive_int(
            source, "CHAT_MESSAGE_PURGE_BATCH_SIZE", DEFAULT_MESSAGE_PURGE_BATCH_SIZE
        ),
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
