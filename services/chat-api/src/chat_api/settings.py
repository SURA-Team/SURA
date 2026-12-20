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
# SPEC-030: conferencia da tarefa do aviso "criou a tarefa" (`getTaskSummary`).
DEFAULT_TASKS_API_BASE_URL = "http://localhost:8050/api/v1"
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
# Presenca (SPEC-027, pesquisa R2 e R3; decisao D3): batimento, validade da linha aberta,
# carencia depois do fechamento e varredura das linhas vencidas.
DEFAULT_PRESENCE_HEARTBEAT_SECONDS = 10.0
DEFAULT_PRESENCE_TTL_SECONDS = 30.0
DEFAULT_PRESENCE_GRACE_SECONDS = 15.0
DEFAULT_PRESENCE_SWEEP_SECONDS = 5.0
# Expurgo das mensagens (SPEC-026, pesquisa R7; ADR-059, itens 1 e 2): prazo de guarda em
# meses, contado do envio, e tamanho de cada lote apagado numa transacao.
DEFAULT_MESSAGE_RETENTION_MONTHS = 60
DEFAULT_MESSAGE_PURGE_BATCH_SIZE = 500
# Verificacao dos anexos (SPEC-029, pesquisa R4): intervalo da rotina, prazo sem resposta
# ate a reprovacao e tamanho do lote de cada transacao.
DEFAULT_ATTACHMENT_VERIFY_INTERVAL_SECONDS = 5
DEFAULT_ATTACHMENT_VERIFY_TIMEOUT_SECONDS = 1800
DEFAULT_ATTACHMENT_VERIFY_BATCH_SIZE = 50
# Previa de links (SPEC-032, ADR-051; pesquisa R6 e R9). Os padroes sao os do modelo de
# dados da spec. `CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS` libera nomes internos para a busca
# nos testes de integracao e so e aceita nos mesmos ambientes sem token de servico (N14).
DEFAULT_LINK_PREVIEW_ENABLED = True
DEFAULT_LINK_PREVIEW_TTL_SECONDS = 3600
DEFAULT_LINK_PREVIEW_MAX_PER_MINUTE = 20
# Imagens buscadas na origem por colaborador por minuto (decisao da Tech Lead de 2026-12-14).
DEFAULT_LINK_PREVIEW_IMAGE_MAX_PER_MINUTE = 60
DEFAULT_LINK_PREVIEW_PAGE_TIMEOUT_SECONDS = 2.5
DEFAULT_LINK_PREVIEW_PAGE_MAX_BYTES = 524288
DEFAULT_LINK_PREVIEW_IMAGE_TIMEOUT_SECONDS = 3.0
DEFAULT_LINK_PREVIEW_IMAGE_MAX_BYTES = 5242880
DEFAULT_LINK_PREVIEW_MAX_REDIRECTS = 3
ENVS_WITH_LINK_PREVIEW_TEST_HOSTS = ENVS_WITHOUT_SERVICE_TOKEN
# Prazo para editar e excluir a propria mensagem, contado do envio (SPEC-031, pesquisa R3,
# DEC-004 q1): 15 minutos.
DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS = 900
# Servico de Notificacoes (SPEC-028, pesquisa R4): recebe os avisos do Chat por
# `publishNotifications`, com o token de servico (ADR-031) e tempo limite de 3 s, como o
# files-api (SPEC-040). A repeticao e da rotina `publish_notifications`.
DEFAULT_NOTIFICATIONS_API_URL = "http://localhost:8060/api/v1"
DEFAULT_NOTIFICATIONS_API_TIMEOUT_SECONDS = 3.0


@dataclass(frozen=True)
class DependencySettings:
    """Endereco e limites de chamada de um servico de que o Chat depende."""

    base_url: str
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS
    max_retries: int = DEFAULT_MAX_RETRIES
    circuit_failure_threshold: int = DEFAULT_CIRCUIT_FAILURE_THRESHOLD
    circuit_reset_seconds: float = DEFAULT_CIRCUIT_RESET_SECONDS


@dataclass(frozen=True)
class LinkPreviewSettings:
    """Limites da busca da previa de link (SPEC-032, ADR-051, pesquisa R6).

    Os nomes de `blocked_hosts` e `test_allowed_hosts` ficam em minusculas e valem tambem
    para os subdominios.
    """

    enabled: bool = DEFAULT_LINK_PREVIEW_ENABLED
    ttl_seconds: int = DEFAULT_LINK_PREVIEW_TTL_SECONDS
    max_per_minute: int = DEFAULT_LINK_PREVIEW_MAX_PER_MINUTE
    image_max_per_minute: int = DEFAULT_LINK_PREVIEW_IMAGE_MAX_PER_MINUTE
    page_timeout_seconds: float = DEFAULT_LINK_PREVIEW_PAGE_TIMEOUT_SECONDS
    page_max_bytes: int = DEFAULT_LINK_PREVIEW_PAGE_MAX_BYTES
    image_timeout_seconds: float = DEFAULT_LINK_PREVIEW_IMAGE_TIMEOUT_SECONDS
    image_max_bytes: int = DEFAULT_LINK_PREVIEW_IMAGE_MAX_BYTES
    max_redirects: int = DEFAULT_LINK_PREVIEW_MAX_REDIRECTS
    blocked_hosts: tuple[str, ...] = ()
    test_allowed_hosts: tuple[str, ...] = ()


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
    tasks_api: DependencySettings = DependencySettings(DEFAULT_TASKS_API_BASE_URL)
    reconciliation_interval_seconds: int = DEFAULT_RECONCILIATION_INTERVAL_SECONDS
    # Segredo do Chat para pedir o token de servico a Auth API (ADR-031). Vazio, o Chat
    # nao envia o token, o que so `local` e `test` aceitam; fora deles, a carga recusa.
    service_client_secret: str = field(default="", repr=False)
    realtime_public_url: str = DEFAULT_REALTIME_PUBLIC_URL
    realtime_fanout_concurrency: int = DEFAULT_REALTIME_FANOUT_CONCURRENCY
    realtime_fanout_timeout_seconds: float = DEFAULT_REALTIME_FANOUT_TIMEOUT_SECONDS
    realtime_expiry_check_seconds: int = DEFAULT_REALTIME_EXPIRY_CHECK_SECONDS
    presence_heartbeat_seconds: float = DEFAULT_PRESENCE_HEARTBEAT_SECONDS
    presence_ttl_seconds: float = DEFAULT_PRESENCE_TTL_SECONDS
    presence_grace_seconds: float = DEFAULT_PRESENCE_GRACE_SECONDS
    presence_sweep_seconds: float = DEFAULT_PRESENCE_SWEEP_SECONDS
    message_retention_months: int = DEFAULT_MESSAGE_RETENTION_MONTHS
    message_purge_batch_size: int = DEFAULT_MESSAGE_PURGE_BATCH_SIZE
    attachment_verify_interval_seconds: int = DEFAULT_ATTACHMENT_VERIFY_INTERVAL_SECONDS
    attachment_verify_timeout_seconds: int = DEFAULT_ATTACHMENT_VERIFY_TIMEOUT_SECONDS
    attachment_verify_batch_size: int = DEFAULT_ATTACHMENT_VERIFY_BATCH_SIZE
    link_preview: LinkPreviewSettings = LinkPreviewSettings()
    message_edit_window_seconds: int = DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS
    notifications_api_url: str = DEFAULT_NOTIFICATIONS_API_URL
    notifications_api_timeout_seconds: float = DEFAULT_NOTIFICATIONS_API_TIMEOUT_SECONDS


def load_chat_settings(env: Mapping[str, str] | None = None) -> ChatSettings:
    """Carrega as configuracoes a partir das variaveis de ambiente."""

    source = os.environ if env is None else env
    sura_env = _read_string(source, "SURA_ENV", DEFAULT_SURA_ENV).lower()
    service_client_secret = _read_string(source, "SERVICE_CLIENT_SECRET", "")
    if sura_env not in ENVS_WITHOUT_SERVICE_TOKEN and not service_client_secret:
        raise ValueError(
            "SERVICE_CLIENT_SECRET e obrigatorio fora de local e test (ADR-031)."
        )
    link_preview = _read_link_preview(source, sura_env)
    presence_heartbeat = _read_positive_float(
        source, "CHAT_PRESENCE_HEARTBEAT_SECONDS", DEFAULT_PRESENCE_HEARTBEAT_SECONDS
    )
    presence_ttl = _read_positive_float(
        source, "CHAT_PRESENCE_TTL_SECONDS", DEFAULT_PRESENCE_TTL_SECONDS
    )
    if presence_ttl <= presence_heartbeat:
        # A linha aberta venceria entre dois batimentos e o colega piscaria (pesquisa R2).
        raise ValueError(
            "CHAT_PRESENCE_TTL_SECONDS deve ser maior que CHAT_PRESENCE_HEARTBEAT_SECONDS."
        )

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
        tasks_api=_read_dependency(source, "TASKS_API", DEFAULT_TASKS_API_BASE_URL),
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
            source,
            "CHAT_REALTIME_FANOUT_CONCURRENCY",
            DEFAULT_REALTIME_FANOUT_CONCURRENCY,
        ),
        realtime_fanout_timeout_seconds=_read_positive_float(
            source,
            "CHAT_REALTIME_FANOUT_TIMEOUT_SECONDS",
            DEFAULT_REALTIME_FANOUT_TIMEOUT_SECONDS,
        ),
        realtime_expiry_check_seconds=_read_positive_int(
            source,
            "CHAT_REALTIME_EXPIRY_CHECK_SECONDS",
            DEFAULT_REALTIME_EXPIRY_CHECK_SECONDS,
        ),
        presence_heartbeat_seconds=presence_heartbeat,
        presence_ttl_seconds=presence_ttl,
        presence_grace_seconds=_read_positive_float(
            source, "CHAT_PRESENCE_GRACE_SECONDS", DEFAULT_PRESENCE_GRACE_SECONDS
        ),
        presence_sweep_seconds=_read_positive_float(
            source, "CHAT_PRESENCE_SWEEP_SECONDS", DEFAULT_PRESENCE_SWEEP_SECONDS
        ),
        # Valor invalido (zero, negativo ou texto) impede a carga e, com ela, a rotina de
        # expurgo de comecar, sem apagar nada (pesquisa R7).
        message_retention_months=_read_positive_int(
            source, "CHAT_MESSAGE_RETENTION_MONTHS", DEFAULT_MESSAGE_RETENTION_MONTHS
        ),
        message_purge_batch_size=_read_positive_int(
            source, "CHAT_MESSAGE_PURGE_BATCH_SIZE", DEFAULT_MESSAGE_PURGE_BATCH_SIZE
        ),
        attachment_verify_interval_seconds=_read_positive_int(
            source,
            "CHAT_ATTACHMENT_VERIFY_INTERVAL_SECONDS",
            DEFAULT_ATTACHMENT_VERIFY_INTERVAL_SECONDS,
        ),
        attachment_verify_timeout_seconds=_read_positive_int(
            source,
            "CHAT_ATTACHMENT_VERIFY_TIMEOUT_SECONDS",
            DEFAULT_ATTACHMENT_VERIFY_TIMEOUT_SECONDS,
        ),
        attachment_verify_batch_size=_read_positive_int(
            source,
            "CHAT_ATTACHMENT_VERIFY_BATCH_SIZE",
            DEFAULT_ATTACHMENT_VERIFY_BATCH_SIZE,
        ),
        message_edit_window_seconds=_read_positive_int(
            source,
            "CHAT_MESSAGE_EDIT_WINDOW_SECONDS",
            DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS,
        ),
        link_preview=link_preview,
        notifications_api_url=_read_string(
            source, "CHAT_NOTIFICATIONS_API_URL", DEFAULT_NOTIFICATIONS_API_URL
        ),
    )


def _read_link_preview(source: Mapping[str, str], sura_env: str) -> LinkPreviewSettings:
    """Le as variaveis `CHAT_LINK_PREVIEW_*` (SPEC-032, modelo de dados)."""

    test_allowed_hosts = _read_host_list(source, "CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS")
    if test_allowed_hosts and sura_env not in ENVS_WITH_LINK_PREVIEW_TEST_HOSTS:
        raise ValueError(
            "CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS so e aceita em local e test (SPEC-032, N14)."
        )
    return LinkPreviewSettings(
        enabled=_read_bool(
            source, "CHAT_LINK_PREVIEW_ENABLED", DEFAULT_LINK_PREVIEW_ENABLED
        ),
        ttl_seconds=_read_positive_int(
            source, "CHAT_LINK_PREVIEW_TTL_SECONDS", DEFAULT_LINK_PREVIEW_TTL_SECONDS
        ),
        max_per_minute=_read_positive_int(
            source,
            "CHAT_LINK_PREVIEW_MAX_PER_MINUTE",
            DEFAULT_LINK_PREVIEW_MAX_PER_MINUTE,
        ),
        image_max_per_minute=_read_positive_int(
            source,
            "CHAT_LINK_PREVIEW_IMAGE_MAX_PER_MINUTE",
            DEFAULT_LINK_PREVIEW_IMAGE_MAX_PER_MINUTE,
        ),
        page_timeout_seconds=_read_positive_float(
            source,
            "CHAT_LINK_PREVIEW_PAGE_TIMEOUT_SECONDS",
            DEFAULT_LINK_PREVIEW_PAGE_TIMEOUT_SECONDS,
        ),
        page_max_bytes=_read_positive_int(
            source,
            "CHAT_LINK_PREVIEW_PAGE_MAX_BYTES",
            DEFAULT_LINK_PREVIEW_PAGE_MAX_BYTES,
        ),
        image_timeout_seconds=_read_positive_float(
            source,
            "CHAT_LINK_PREVIEW_IMAGE_TIMEOUT_SECONDS",
            DEFAULT_LINK_PREVIEW_IMAGE_TIMEOUT_SECONDS,
        ),
        image_max_bytes=_read_positive_int(
            source,
            "CHAT_LINK_PREVIEW_IMAGE_MAX_BYTES",
            DEFAULT_LINK_PREVIEW_IMAGE_MAX_BYTES,
        ),
        max_redirects=_read_non_negative_int(
            source,
            "CHAT_LINK_PREVIEW_MAX_REDIRECTS",
            DEFAULT_LINK_PREVIEW_MAX_REDIRECTS,
        ),
        blocked_hosts=_read_host_list(source, "CHAT_LINK_PREVIEW_BLOCKED_HOSTS"),
        test_allowed_hosts=test_allowed_hosts,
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
        max_retries=_read_non_negative_int(
            source, f"{prefix}_MAX_RETRIES", DEFAULT_MAX_RETRIES
        ),
        circuit_failure_threshold=_read_positive_int(
            source,
            f"{prefix}_CIRCUIT_FAILURE_THRESHOLD",
            DEFAULT_CIRCUIT_FAILURE_THRESHOLD,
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


def _read_bool(source: Mapping[str, str], name: str, default: bool) -> bool:
    raw_value = source.get(name)
    if raw_value is None or not raw_value.strip():
        return default
    value = raw_value.strip().lower()
    if value in ("true", "1", "yes", "sim"):
        return True
    if value in ("false", "0", "no", "nao"):
        return False
    raise ValueError(f"{name} deve ser true ou false.")


def _read_host_list(source: Mapping[str, str], name: str) -> tuple[str, ...]:
    """Le nomes separados por virgula, em minusculas, sem vazios e sem o ponto final."""

    raw_value = source.get(name) or ""
    hosts = (item.strip().lower().rstrip(".") for item in raw_value.split(","))
    return tuple(dict.fromkeys(host for host in hosts if host))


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
