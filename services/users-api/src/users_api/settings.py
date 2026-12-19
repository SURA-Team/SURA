"""Configuracao do users-api, lida de variaveis de ambiente."""

from __future__ import annotations

import math
import os
from collections.abc import Mapping
from dataclasses import dataclass, field

SURA_ENVS = ("local", "test", "development", "production")
DEFAULT_DATABASE_URL = ""
DEFAULT_SURA_ENV = "local"
# Ambientes em que as rotas internas dispensam o token de servico (ADR-031). Fora deles,
# o servico nao sobe sem `SERVICE_CLIENT_SECRET`: sem o token, toda chamada interna
# receberia 401 (SPEC-022, T086).
ENVS_WITHOUT_SERVICE_TOKEN = ("local", "test")
# Emissor dos tokens da Auth API, conferido no token de servico (ADR-031).
DEFAULT_JWT_ISSUER = "sura-auth-api"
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
# Consulta de endereco por CEP (TASK-USER-016, ADR-027): ViaCEP real em todos os ambientes,
# inclusive o local (decisao de Eduardo Kipper de 2026-10-22); os testes automatizados usam
# um duble. Sem cache nem limite proprio de consultas (decisao de 2026-10-23).
DEFAULT_VIACEP_BASE_URL = "https://viacep.com.br/ws"
DEFAULT_VIACEP_TIMEOUT_SECONDS = 2.0
DEFAULT_VIACEP_MAX_RETRIES = 1
DEFAULT_VIACEP_CIRCUIT_FAILURE_THRESHOLD = 5
DEFAULT_VIACEP_CIRCUIT_RESET_SECONDS = 30.0
# Servico de Arquivos, que registra o vinculo da foto de perfil (`linkFile`, ADR-015,
# TASK-USER-021). O files-api responde sob /api/v1 na porta 8030.
DEFAULT_FILES_API_BASE_URL = "http://localhost:8030/api/v1"
DEFAULT_FILES_API_TIMEOUT_SECONDS = 2.0
DEFAULT_FILES_API_MAX_RETRIES = 1
DEFAULT_FILES_API_CIRCUIT_FAILURE_THRESHOLD = 5
DEFAULT_FILES_API_CIRCUIT_RESET_SECONDS = 30.0
# Chat, que recebe a situacao e a lotacao do colaborador (`syncChatMember`, SPEC-022). O
# chat-api responde sob /api/v1 na porta 8040. Ate 3 tentativas (pesquisa da SPEC-022, R3).
DEFAULT_CHAT_API_BASE_URL = "http://localhost:8040/api/v1"
DEFAULT_CHAT_API_TIMEOUT_SECONDS = 2.0
DEFAULT_CHAT_API_MAX_RETRIES = 2
DEFAULT_CHAT_API_CIRCUIT_FAILURE_THRESHOLD = 5
DEFAULT_CHAT_API_CIRCUIT_RESET_SECONDS = 30.0
# Servico de Notificacoes, que recebe os pedidos de envio de avisos (`publishNotifications`,
# SPEC-040, D3). Responde sob /api/v1 na porta 8060. Tempo limite de 3 s; a repeticao e
# da rotina `users_api.jobs.publish_notifications`, e nao do cliente.
DEFAULT_NOTIFICATIONS_API_BASE_URL = "http://localhost:8060/api/v1"
DEFAULT_NOTIFICATIONS_API_TIMEOUT_SECONDS = 3.0


@dataclass(frozen=True)
class UsersSettings:
    """Valores de configuracao do Servico de Usuarios."""

    database_url: str = field(default=DEFAULT_DATABASE_URL, repr=False)
    sura_env: str = DEFAULT_SURA_ENV
    jwt_issuer: str = DEFAULT_JWT_ISSUER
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
    viacep_base_url: str = DEFAULT_VIACEP_BASE_URL
    viacep_timeout_seconds: float = DEFAULT_VIACEP_TIMEOUT_SECONDS
    viacep_max_retries: int = DEFAULT_VIACEP_MAX_RETRIES
    viacep_circuit_failure_threshold: int = DEFAULT_VIACEP_CIRCUIT_FAILURE_THRESHOLD
    viacep_circuit_reset_seconds: float = DEFAULT_VIACEP_CIRCUIT_RESET_SECONDS
    files_api_base_url: str = DEFAULT_FILES_API_BASE_URL
    files_api_timeout_seconds: float = DEFAULT_FILES_API_TIMEOUT_SECONDS
    files_api_max_retries: int = DEFAULT_FILES_API_MAX_RETRIES
    files_api_circuit_failure_threshold: int = DEFAULT_FILES_API_CIRCUIT_FAILURE_THRESHOLD
    files_api_circuit_reset_seconds: float = DEFAULT_FILES_API_CIRCUIT_RESET_SECONDS
    chat_api_base_url: str = DEFAULT_CHAT_API_BASE_URL
    chat_api_timeout_seconds: float = DEFAULT_CHAT_API_TIMEOUT_SECONDS
    chat_api_max_retries: int = DEFAULT_CHAT_API_MAX_RETRIES
    chat_api_circuit_failure_threshold: int = DEFAULT_CHAT_API_CIRCUIT_FAILURE_THRESHOLD
    chat_api_circuit_reset_seconds: float = DEFAULT_CHAT_API_CIRCUIT_RESET_SECONDS
    notifications_api_base_url: str = DEFAULT_NOTIFICATIONS_API_BASE_URL
    notifications_api_timeout_seconds: float = DEFAULT_NOTIFICATIONS_API_TIMEOUT_SECONDS
    # Segredo do users-api para pedir o token de servico a Auth API (ADR-031). Vazio, o
    # users-api nao envia o token ao Chat, o que so `local` e `test` aceitam; fora deles,
    # a carga recusa.
    service_client_secret: str = field(default="", repr=False)


def load_users_settings(env: Mapping[str, str] | None = None) -> UsersSettings:
    """Carrega as configuracoes a partir das variaveis de ambiente."""

    source = os.environ if env is None else env
    sura_env = _read_string(source, "SURA_ENV", DEFAULT_SURA_ENV).lower()

    if sura_env not in SURA_ENVS:
        raise ValueError(f"SURA_ENV deve ser um de: {', '.join(SURA_ENVS)}.")

    service_client_secret = _read_string(source, "SERVICE_CLIENT_SECRET", "")
    if sura_env not in ENVS_WITHOUT_SERVICE_TOKEN and not service_client_secret:
        raise ValueError("SERVICE_CLIENT_SECRET e obrigatorio fora de local e test (ADR-031).")

    return UsersSettings(
        database_url=_read_string(source, "DATABASE_URL", DEFAULT_DATABASE_URL),
        sura_env=sura_env,
        jwt_issuer=_read_string(source, "JWT_ISSUER", DEFAULT_JWT_ISSUER),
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
        files_api_base_url=_read_string(source, "FILES_API_BASE_URL", DEFAULT_FILES_API_BASE_URL),
        files_api_timeout_seconds=_read_number(
            source, "FILES_API_TIMEOUT_SECONDS", DEFAULT_FILES_API_TIMEOUT_SECONDS, float, 0
        ),
        files_api_max_retries=_read_number(
            source, "FILES_API_MAX_RETRIES", DEFAULT_FILES_API_MAX_RETRIES, int, -1
        ),
        files_api_circuit_failure_threshold=_read_number(
            source,
            "FILES_API_CIRCUIT_FAILURE_THRESHOLD",
            DEFAULT_FILES_API_CIRCUIT_FAILURE_THRESHOLD,
            int,
            0,
        ),
        files_api_circuit_reset_seconds=_read_number(
            source,
            "FILES_API_CIRCUIT_RESET_SECONDS",
            DEFAULT_FILES_API_CIRCUIT_RESET_SECONDS,
            float,
            0,
        ),
        chat_api_base_url=_read_string(source, "CHAT_API_BASE_URL", DEFAULT_CHAT_API_BASE_URL),
        chat_api_timeout_seconds=_read_number(
            source, "CHAT_API_TIMEOUT_SECONDS", DEFAULT_CHAT_API_TIMEOUT_SECONDS, float, 0
        ),
        chat_api_max_retries=_read_number(
            source, "CHAT_API_MAX_RETRIES", DEFAULT_CHAT_API_MAX_RETRIES, int, -1
        ),
        chat_api_circuit_failure_threshold=_read_number(
            source,
            "CHAT_API_CIRCUIT_FAILURE_THRESHOLD",
            DEFAULT_CHAT_API_CIRCUIT_FAILURE_THRESHOLD,
            int,
            0,
        ),
        chat_api_circuit_reset_seconds=_read_number(
            source,
            "CHAT_API_CIRCUIT_RESET_SECONDS",
            DEFAULT_CHAT_API_CIRCUIT_RESET_SECONDS,
            float,
            0,
        ),
        notifications_api_base_url=_read_string(
            source, "NOTIFICATIONS_API_BASE_URL", DEFAULT_NOTIFICATIONS_API_BASE_URL
        ),
        notifications_api_timeout_seconds=_read_number(
            source,
            "NOTIFICATIONS_API_TIMEOUT_SECONDS",
            DEFAULT_NOTIFICATIONS_API_TIMEOUT_SECONDS,
            float,
            0,
        ),
        service_client_secret=service_client_secret,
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
