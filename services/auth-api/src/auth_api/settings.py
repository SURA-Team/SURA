"""Configuracao central do modulo de autenticacao."""

from __future__ import annotations

import ipaddress
import os
from collections.abc import Mapping
from dataclasses import dataclass, field

from auth_api.domain.password_reset_request import (
    DEFAULT_CODE_TTL_SECONDS,
    DEFAULT_RESET_TOKEN_TTL_SECONDS,
)
from auth_api.domain.session import (
    DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS,
    DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS,
)

DEFAULT_ACCESS_TOKEN_TTL_SECONDS = 900
DEFAULT_REFRESH_TOKEN_TTL_SECONDS = 604800
# Codigo e `resetToken` valem 600 segundos cada (ADR-014, TASK-AUTH-027).
DEFAULT_PASSWORD_RESET_CODE_TTL_SECONDS = DEFAULT_CODE_TTL_SECONDS
DEFAULT_PASSWORD_RESET_TOKEN_TTL_SECONDS = DEFAULT_RESET_TOKEN_TTL_SECONDS
DEFAULT_REFRESH_ROTATION_ENABLED = True
# Access token em RS256 (ADR-005, TASK-AUTH-014). A chave privada nunca vem de variavel de
# ambiente: vem do AWS Secrets Manager ou, no local, de arquivo nao versionado (ADR-022).
DEFAULT_JWT_PRIVATE_KEY_SECRET_ID = ""
DEFAULT_JWT_PRIVATE_KEY_FILE = ""
DEFAULT_JWT_ADDITIONAL_PUBLIC_KEY_FILES: tuple[str, ...] = ()
# Valores das claims `iss` e `aud` (ADR-005), iguais em todos os ambientes: o que separa
# um ambiente do outro e a chave de assinatura propria de cada um. Decisao de Henrique Gravi
# de 2026-11-10 (TASK-AUTH-014).
DEFAULT_JWT_ISSUER = "sura-auth-api"
DEFAULT_JWT_AUDIENCE = "sura"
# Fora destes ambientes a chave privada vem obrigatoriamente do AWS Secrets Manager (HLD 7).
# `development` entra porque o .env.example o usa para a auth-api fora do Docker; nele a
# chave vem de arquivo ou do Secrets Manager, sem chave temporaria (signing_keys.py).
JWT_PRIVATE_KEY_FILE_ALLOWED_ENVS = frozenset({"local", "test", "development"})
# Token de servico (ADR-031, SPEC-004): par de chaves proprio, separado do access token, com
# as mesmas regras de origem (pesquisa, R2). Os hashes SHA-256 dos segredos dos servicos
# cadastrados vem de um JSON no AWS Secrets Manager ou, fora de producao, de arquivo nao
# versionado (pesquisa, R3).
DEFAULT_SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID = ""
DEFAULT_SERVICE_TOKEN_PRIVATE_KEY_FILE = ""
DEFAULT_SERVICE_TOKEN_ADDITIONAL_PUBLIC_KEY_FILES: tuple[str, ...] = ()
DEFAULT_SERVICE_CLIENT_SECRET_HASHES_SECRET_ID = ""
DEFAULT_SERVICE_CLIENT_SECRET_HASHES_FILE = ""
DEFAULT_REFRESH_SECRET = "dev-only-refresh-secret"
DEFAULT_REFRESH_TOKEN_PEPPER = "dev-only-refresh-token-pepper"
# Chave do HMAC do codigo e do `resetToken`: sem ela, o hash de um codigo de seis
# digitos seria revertido por tentativa (RNF-SEG-09).
DEFAULT_PASSWORD_RESET_PEPPER = "dev-only-password-reset-pepper"
DEFAULT_DATABASE_URL = ""
# Seleciona so onde fica a credencial local; e-mail e situacao vem sempre do Servico de
# Usuarios (ADR-025, TASK-AUTH-030).
DEFAULT_USER_REPOSITORY_BACKEND = "memory"
DEFAULT_SESSION_REPOSITORY_BACKEND = "memory"
DEFAULT_REFRESH_TOKEN_REPOSITORY_BACKEND = "memory"
DEFAULT_AUDIT_REPOSITORY_BACKEND = "stdout"
DEFAULT_PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND = "memory"
DEFAULT_RATE_LIMIT_BACKEND = "redis"
# Cache de autorizacao (TASK-AUTH-018, ADR-009); usa o mesmo REDIS_URL do rate limit.
DEFAULT_AUTHORIZATION_CACHE_BACKEND = "redis"
DEFAULT_REDIS_URL = "redis://localhost:6379/0"
DEFAULT_AUTH_DEV_USER_ENABLED = False
# Identificador dos exemplos do contrato de Usuarios, devolvido pelo mock (TASK-AUTH-030).
DEFAULT_AUTH_DEV_USER_ID = "user-1"
DEFAULT_AUTH_DEV_USER_PASSWORD = ""
DEFAULT_AUTH_DEV_USER_ROLES: tuple[str, ...] = ()
DEFAULT_LOGIN_RATE_LIMIT_MAX_REQUESTS = 5
DEFAULT_LOGIN_RATE_LIMIT_WINDOW_SECONDS = 60
DEFAULT_REFRESH_RATE_LIMIT_MAX_REQUESTS = 10
DEFAULT_REFRESH_RATE_LIMIT_WINDOW_SECONDS = 60
DEFAULT_REFRESH_IP_RATE_LIMIT_MAX_REQUESTS = 30
DEFAULT_REFRESH_IP_RATE_LIMIT_WINDOW_SECONDS = 60
DEFAULT_CORS_ALLOWED_ORIGINS: tuple[str, ...] = ("http://localhost:5173",)
# Cinco pedidos de codigo por e-mail e por IP em 15 minutos (`RNF-SEG-10`, ADR-014).
DEFAULT_PASSWORD_FORGOT_RATE_LIMIT_MAX_REQUESTS = 5
DEFAULT_PASSWORD_FORGOT_RATE_LIMIT_WINDOW_SECONDS = 900
# Acima das cinco tentativas do codigo, para que a sexta receba
# PASSWORD_CODE_ATTEMPTS_EXCEEDED e nao HTTP 429 (TASK-AUTH-027).
DEFAULT_PASSWORD_VERIFY_CODE_RATE_LIMIT_MAX_REQUESTS = 10
DEFAULT_PASSWORD_VERIFY_CODE_RATE_LIMIT_WINDOW_SECONDS = 900
DEFAULT_PASSWORD_RESET_RATE_LIMIT_MAX_REQUESTS = 5
DEFAULT_PASSWORD_RESET_RATE_LIMIT_WINDOW_SECONDS = 300
# `changePassword`: os mesmos valores do forgot e do reset (decisao de 2026-10-21, TASK-AUTH-039).
DEFAULT_PASSWORD_CHANGE_RATE_LIMIT_MAX_REQUESTS = 5
DEFAULT_PASSWORD_CHANGE_RATE_LIMIT_WINDOW_SECONDS = 300
# Bloqueio do login por tentativas invalidas (SPEC-003, ADR-041, data-model.md): 5 falhas
# consecutivas bloqueiam por 5 minutos; 15 minutos sem falha zeram a contagem; no maximo
# um e-mail de aviso por hora.
DEFAULT_LOGIN_LOCKOUT_MAX_FAILURES = 5
DEFAULT_LOGIN_LOCKOUT_DURATION_SECONDS = 300
DEFAULT_LOGIN_LOCKOUT_FAILURE_WINDOW_SECONDS = 900
DEFAULT_LOGIN_LOCKOUT_NOTICE_INTERVAL_SECONDS = 3600
# Redes dos proxies cujo `X-Forwarded-For` e aceito (SPEC-003, FR-008, R8). Vazio: a origem
# e sempre o endereco da conexao.
DEFAULT_TRUSTED_PROXY_CIDRS: tuple[str, ...] = ()
DEFAULT_SURA_ENV = "local"
DEFAULT_PASSWORD_RESET_EMAIL_SENDER_BACKEND = "noop"
DEFAULT_PASSWORD_RESET_EMAIL_FROM = ""
DEFAULT_SMTP_HOST = ""
DEFAULT_SMTP_PORT = 1025
DEFAULT_SMTP_USERNAME = ""
DEFAULT_SMTP_PASSWORD = ""
DEFAULT_SMTP_USE_TLS = False
DEFAULT_SMTP_STARTTLS = False
DEFAULT_SMTP_TIMEOUT_SECONDS = 10
# Link de download do aplicativo no e-mail do convite, igual para todos os convites
# (ADR-026, TASK-AUTH-041). Sem padrao: no local e no teste vem fixo do `.env`.
DEFAULT_APP_DOWNLOAD_URL = ""
# Ambientes em que o link pode faltar quando o e-mail nao e enviado (backend `noop`).
APP_DOWNLOAD_URL_OPTIONAL_ENVS = frozenset({"local", "test"})
# Servico de Usuarios (ADR-025): mesmos nomes e padroes do org-api (HLD 5.4).
DEFAULT_USERS_API_BASE_URL = "http://localhost:8020/api/v1"
DEFAULT_USERS_API_TIMEOUT_SECONDS = 2.0
DEFAULT_USERS_API_MAX_RETRIES = 1
DEFAULT_USERS_API_CIRCUIT_FAILURE_THRESHOLD = 5
DEFAULT_USERS_API_CIRCUIT_RESET_SECONDS = 30.0


@dataclass(frozen=True)
class AuthSettings:
    """Valores de configuracao usados por tokens e sessao."""

    access_token_ttl_seconds: int = DEFAULT_ACCESS_TOKEN_TTL_SECONDS
    refresh_token_ttl_seconds: int = DEFAULT_REFRESH_TOKEN_TTL_SECONDS
    session_inactivity_timeout_seconds: int = DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS
    session_absolute_timeout_seconds: int = DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS
    password_reset_code_ttl_seconds: int = DEFAULT_PASSWORD_RESET_CODE_TTL_SECONDS
    password_reset_token_ttl_seconds: int = DEFAULT_PASSWORD_RESET_TOKEN_TTL_SECONDS
    jwt_private_key_secret_id: str = DEFAULT_JWT_PRIVATE_KEY_SECRET_ID
    jwt_private_key_file: str = DEFAULT_JWT_PRIVATE_KEY_FILE
    jwt_additional_public_key_files: tuple[str, ...] = DEFAULT_JWT_ADDITIONAL_PUBLIC_KEY_FILES
    jwt_issuer: str = DEFAULT_JWT_ISSUER
    jwt_audience: str = DEFAULT_JWT_AUDIENCE
    service_token_private_key_secret_id: str = DEFAULT_SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID
    service_token_private_key_file: str = DEFAULT_SERVICE_TOKEN_PRIVATE_KEY_FILE
    service_token_additional_public_key_files: tuple[str, ...] = (
        DEFAULT_SERVICE_TOKEN_ADDITIONAL_PUBLIC_KEY_FILES
    )
    service_client_secret_hashes_secret_id: str = DEFAULT_SERVICE_CLIENT_SECRET_HASHES_SECRET_ID
    service_client_secret_hashes_file: str = DEFAULT_SERVICE_CLIENT_SECRET_HASHES_FILE
    refresh_secret: str = DEFAULT_REFRESH_SECRET
    refresh_token_pepper: str = field(default=DEFAULT_REFRESH_TOKEN_PEPPER, repr=False)
    password_reset_pepper: str = field(default=DEFAULT_PASSWORD_RESET_PEPPER, repr=False)
    database_url: str = field(default=DEFAULT_DATABASE_URL, repr=False)
    user_repository_backend: str = DEFAULT_USER_REPOSITORY_BACKEND
    session_repository_backend: str = DEFAULT_SESSION_REPOSITORY_BACKEND
    refresh_token_repository_backend: str = DEFAULT_REFRESH_TOKEN_REPOSITORY_BACKEND
    audit_repository_backend: str = DEFAULT_AUDIT_REPOSITORY_BACKEND
    password_reset_token_repository_backend: str = DEFAULT_PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND
    refresh_rotation_enabled: bool = DEFAULT_REFRESH_ROTATION_ENABLED
    rate_limit_backend: str = DEFAULT_RATE_LIMIT_BACKEND
    authorization_cache_backend: str = DEFAULT_AUTHORIZATION_CACHE_BACKEND
    redis_url: str = DEFAULT_REDIS_URL
    auth_dev_user_enabled: bool = DEFAULT_AUTH_DEV_USER_ENABLED
    auth_dev_user_id: str = DEFAULT_AUTH_DEV_USER_ID
    auth_dev_user_password: str = field(
        default=DEFAULT_AUTH_DEV_USER_PASSWORD,
        repr=False,
    )
    auth_dev_user_roles: tuple[str, ...] = DEFAULT_AUTH_DEV_USER_ROLES
    login_rate_limit_max_requests: int = DEFAULT_LOGIN_RATE_LIMIT_MAX_REQUESTS
    login_rate_limit_window_seconds: int = DEFAULT_LOGIN_RATE_LIMIT_WINDOW_SECONDS
    refresh_rate_limit_max_requests: int = DEFAULT_REFRESH_RATE_LIMIT_MAX_REQUESTS
    refresh_rate_limit_window_seconds: int = DEFAULT_REFRESH_RATE_LIMIT_WINDOW_SECONDS
    refresh_ip_rate_limit_max_requests: int = DEFAULT_REFRESH_IP_RATE_LIMIT_MAX_REQUESTS
    refresh_ip_rate_limit_window_seconds: int = DEFAULT_REFRESH_IP_RATE_LIMIT_WINDOW_SECONDS
    cors_allowed_origins: tuple[str, ...] = DEFAULT_CORS_ALLOWED_ORIGINS
    password_forgot_rate_limit_max_requests: int = DEFAULT_PASSWORD_FORGOT_RATE_LIMIT_MAX_REQUESTS
    password_forgot_rate_limit_window_seconds: int = (
        DEFAULT_PASSWORD_FORGOT_RATE_LIMIT_WINDOW_SECONDS
    )
    password_verify_code_rate_limit_max_requests: int = (
        DEFAULT_PASSWORD_VERIFY_CODE_RATE_LIMIT_MAX_REQUESTS
    )
    password_verify_code_rate_limit_window_seconds: int = (
        DEFAULT_PASSWORD_VERIFY_CODE_RATE_LIMIT_WINDOW_SECONDS
    )
    password_reset_rate_limit_max_requests: int = DEFAULT_PASSWORD_RESET_RATE_LIMIT_MAX_REQUESTS
    password_reset_rate_limit_window_seconds: int = (
        DEFAULT_PASSWORD_RESET_RATE_LIMIT_WINDOW_SECONDS
    )
    password_change_rate_limit_max_requests: int = DEFAULT_PASSWORD_CHANGE_RATE_LIMIT_MAX_REQUESTS
    password_change_rate_limit_window_seconds: int = (
        DEFAULT_PASSWORD_CHANGE_RATE_LIMIT_WINDOW_SECONDS
    )
    login_lockout_max_failures: int = DEFAULT_LOGIN_LOCKOUT_MAX_FAILURES
    login_lockout_duration_seconds: int = DEFAULT_LOGIN_LOCKOUT_DURATION_SECONDS
    login_lockout_failure_window_seconds: int = DEFAULT_LOGIN_LOCKOUT_FAILURE_WINDOW_SECONDS
    login_lockout_notice_interval_seconds: int = DEFAULT_LOGIN_LOCKOUT_NOTICE_INTERVAL_SECONDS
    trusted_proxy_cidrs: tuple[str, ...] = DEFAULT_TRUSTED_PROXY_CIDRS
    sura_env: str = DEFAULT_SURA_ENV
    password_reset_email_sender_backend: str = DEFAULT_PASSWORD_RESET_EMAIL_SENDER_BACKEND
    password_reset_email_from: str = DEFAULT_PASSWORD_RESET_EMAIL_FROM
    smtp_host: str = DEFAULT_SMTP_HOST
    smtp_port: int = DEFAULT_SMTP_PORT
    smtp_username: str = DEFAULT_SMTP_USERNAME
    smtp_password: str = field(default=DEFAULT_SMTP_PASSWORD, repr=False)
    smtp_use_tls: bool = DEFAULT_SMTP_USE_TLS
    smtp_starttls: bool = DEFAULT_SMTP_STARTTLS
    smtp_timeout_seconds: int = DEFAULT_SMTP_TIMEOUT_SECONDS
    app_download_url: str = DEFAULT_APP_DOWNLOAD_URL
    users_api_base_url: str = DEFAULT_USERS_API_BASE_URL
    users_api_timeout_seconds: float = DEFAULT_USERS_API_TIMEOUT_SECONDS
    users_api_max_retries: int = DEFAULT_USERS_API_MAX_RETRIES
    users_api_circuit_failure_threshold: int = DEFAULT_USERS_API_CIRCUIT_FAILURE_THRESHOLD
    users_api_circuit_reset_seconds: float = DEFAULT_USERS_API_CIRCUIT_RESET_SECONDS


def load_auth_settings(env: Mapping[str, str] | None = None) -> AuthSettings:
    """Carrega configuracoes a partir de variaveis de ambiente."""

    source = os.environ if env is None else env
    auth_dev_user_enabled = _read_bool(
        source,
        "AUTH_DEV_USER_ENABLED",
        DEFAULT_AUTH_DEV_USER_ENABLED,
    )
    auth_dev_user_password = _read_string(
        source,
        "AUTH_DEV_USER_PASSWORD",
        DEFAULT_AUTH_DEV_USER_PASSWORD,
    )
    database_url = _normalize_database_url(
        _read_string(source, "DATABASE_URL", DEFAULT_DATABASE_URL),
    )
    user_repository_backend = _read_user_repository_backend(source)
    session_repository_backend = _read_session_repository_backend(source)
    refresh_token_repository_backend = _read_refresh_token_repository_backend(source)
    audit_repository_backend = _read_audit_repository_backend(source)
    password_reset_token_repository_backend = _read_password_reset_token_repository_backend(source)
    sura_env = _read_sura_env(source)
    refresh_token_pepper = _read_string(
        source,
        "REFRESH_TOKEN_PEPPER",
        DEFAULT_REFRESH_TOKEN_PEPPER,
    )
    password_reset_pepper = _read_string(
        source,
        "PASSWORD_RESET_PEPPER",
        DEFAULT_PASSWORD_RESET_PEPPER,
    )
    password_reset_email_sender_backend = _read_password_reset_email_sender_backend(source)
    smtp_host = _read_string(source, "SMTP_HOST", DEFAULT_SMTP_HOST)
    smtp_use_tls = _read_bool(source, "SMTP_USE_TLS", DEFAULT_SMTP_USE_TLS)
    smtp_starttls = _read_bool(source, "SMTP_STARTTLS", DEFAULT_SMTP_STARTTLS)
    password_reset_email_from = _read_string(
        source,
        "PASSWORD_RESET_EMAIL_FROM",
        DEFAULT_PASSWORD_RESET_EMAIL_FROM,
    )
    app_download_url = _read_string(source, "APP_DOWNLOAD_URL", DEFAULT_APP_DOWNLOAD_URL)
    jwt_private_key_secret_id = _read_string(
        source,
        "JWT_PRIVATE_KEY_SECRET_ID",
        DEFAULT_JWT_PRIVATE_KEY_SECRET_ID,
    )
    jwt_private_key_file = _read_string(
        source,
        "JWT_PRIVATE_KEY_FILE",
        DEFAULT_JWT_PRIVATE_KEY_FILE,
    )
    service_token_private_key_secret_id = _read_string(
        source,
        "SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID",
        DEFAULT_SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID,
    )
    service_token_private_key_file = _read_string(
        source,
        "SERVICE_TOKEN_PRIVATE_KEY_FILE",
        DEFAULT_SERVICE_TOKEN_PRIVATE_KEY_FILE,
    )
    service_client_secret_hashes_secret_id = _read_string(
        source,
        "SERVICE_CLIENT_SECRET_HASHES_SECRET_ID",
        DEFAULT_SERVICE_CLIENT_SECRET_HASHES_SECRET_ID,
    )
    service_client_secret_hashes_file = _read_string(
        source,
        "SERVICE_CLIENT_SECRET_HASHES_FILE",
        DEFAULT_SERVICE_CLIENT_SECRET_HASHES_FILE,
    )

    _validate_auth_dev_user_settings(
        enabled=auth_dev_user_enabled,
        password=auth_dev_user_password,
    )
    _validate_user_repository_settings(
        backend=user_repository_backend,
        database_url=database_url,
    )
    _validate_session_repository_settings(
        backend=session_repository_backend,
        database_url=database_url,
    )
    _validate_refresh_token_repository_settings(
        backend=refresh_token_repository_backend,
        database_url=database_url,
    )
    _validate_session_and_refresh_token_backends_match(
        session_backend=session_repository_backend,
        refresh_token_backend=refresh_token_repository_backend,
    )
    _validate_password_reset_token_repository_settings(
        backend=password_reset_token_repository_backend,
        database_url=database_url,
    )
    _validate_password_reset_token_backend_in_production(
        sura_env=sura_env,
        backend=password_reset_token_repository_backend,
    )
    _validate_refresh_token_pepper_in_production(
        sura_env=sura_env,
        pepper=refresh_token_pepper,
    )
    _validate_password_reset_pepper_in_production(
        sura_env=sura_env,
        pepper=password_reset_pepper,
    )
    _validate_password_reset_email_sender_settings(
        backend=password_reset_email_sender_backend,
        smtp_host=smtp_host,
        sender_address=password_reset_email_from,
        smtp_use_tls=smtp_use_tls,
        smtp_starttls=smtp_starttls,
    )
    _validate_app_download_url(
        sura_env=sura_env,
        email_sender_backend=password_reset_email_sender_backend,
        app_download_url=app_download_url,
    )
    _validate_jwt_private_key_source(
        sura_env=sura_env,
        secret_id=jwt_private_key_secret_id,
        key_file=jwt_private_key_file,
    )
    _validate_secrets_manager_source(
        sura_env=sura_env,
        secret_id_name="SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID",
        secret_id=service_token_private_key_secret_id,
        file_name="SERVICE_TOKEN_PRIVATE_KEY_FILE",
        file_path=service_token_private_key_file,
        description="a chave privada do token de servico",
    )
    _validate_secrets_manager_source(
        sura_env=sura_env,
        secret_id_name="SERVICE_CLIENT_SECRET_HASHES_SECRET_ID",
        secret_id=service_client_secret_hashes_secret_id,
        file_name="SERVICE_CLIENT_SECRET_HASHES_FILE",
        file_path=service_client_secret_hashes_file,
        description="os hashes dos segredos dos servicos cadastrados",
    )

    return AuthSettings(
        access_token_ttl_seconds=_read_positive_int(
            source,
            "ACCESS_TOKEN_TTL_SECONDS",
            DEFAULT_ACCESS_TOKEN_TTL_SECONDS,
        ),
        refresh_token_ttl_seconds=_read_positive_int(
            source,
            "REFRESH_TOKEN_TTL_SECONDS",
            DEFAULT_REFRESH_TOKEN_TTL_SECONDS,
        ),
        session_inactivity_timeout_seconds=_read_positive_int(
            source,
            "SESSION_INACTIVITY_TIMEOUT_SECONDS",
            DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS,
        ),
        session_absolute_timeout_seconds=_read_positive_int(
            source,
            "SESSION_ABSOLUTE_TIMEOUT_SECONDS",
            DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS,
        ),
        password_reset_code_ttl_seconds=_read_positive_int(
            source,
            "PASSWORD_RESET_CODE_TTL_SECONDS",
            DEFAULT_PASSWORD_RESET_CODE_TTL_SECONDS,
        ),
        password_reset_token_ttl_seconds=_read_positive_int(
            source,
            "PASSWORD_RESET_TOKEN_TTL_SECONDS",
            DEFAULT_PASSWORD_RESET_TOKEN_TTL_SECONDS,
        ),
        jwt_private_key_secret_id=jwt_private_key_secret_id,
        jwt_private_key_file=jwt_private_key_file,
        jwt_additional_public_key_files=_read_csv_tuple(
            source,
            "JWT_ADDITIONAL_PUBLIC_KEY_FILES",
            DEFAULT_JWT_ADDITIONAL_PUBLIC_KEY_FILES,
        ),
        jwt_issuer=_read_string(source, "JWT_ISSUER", DEFAULT_JWT_ISSUER),
        jwt_audience=_read_string(source, "JWT_AUDIENCE", DEFAULT_JWT_AUDIENCE),
        service_token_private_key_secret_id=service_token_private_key_secret_id,
        service_token_private_key_file=service_token_private_key_file,
        service_token_additional_public_key_files=_read_csv_tuple(
            source,
            "SERVICE_TOKEN_ADDITIONAL_PUBLIC_KEY_FILES",
            DEFAULT_SERVICE_TOKEN_ADDITIONAL_PUBLIC_KEY_FILES,
        ),
        service_client_secret_hashes_secret_id=service_client_secret_hashes_secret_id,
        service_client_secret_hashes_file=service_client_secret_hashes_file,
        refresh_secret=_read_string(source, "REFRESH_SECRET", DEFAULT_REFRESH_SECRET),
        refresh_token_pepper=refresh_token_pepper,
        password_reset_pepper=password_reset_pepper,
        database_url=database_url,
        user_repository_backend=user_repository_backend,
        session_repository_backend=session_repository_backend,
        refresh_token_repository_backend=refresh_token_repository_backend,
        audit_repository_backend=audit_repository_backend,
        password_reset_token_repository_backend=password_reset_token_repository_backend,
        refresh_rotation_enabled=_read_bool(
            source,
            "REFRESH_ROTATION_ENABLED",
            DEFAULT_REFRESH_ROTATION_ENABLED,
        ),
        rate_limit_backend=_read_rate_limit_backend(source),
        authorization_cache_backend=_read_authorization_cache_backend(source),
        redis_url=_read_string(source, "REDIS_URL", DEFAULT_REDIS_URL),
        auth_dev_user_enabled=auth_dev_user_enabled,
        auth_dev_user_id=_read_string(
            source,
            "AUTH_DEV_USER_ID",
            DEFAULT_AUTH_DEV_USER_ID,
        ),
        auth_dev_user_password=auth_dev_user_password,
        auth_dev_user_roles=_read_csv_tuple(
            source,
            "AUTH_DEV_USER_ROLES",
            DEFAULT_AUTH_DEV_USER_ROLES,
        ),
        login_rate_limit_max_requests=_read_positive_int(
            source,
            "LOGIN_RATE_LIMIT_MAX_REQUESTS",
            DEFAULT_LOGIN_RATE_LIMIT_MAX_REQUESTS,
        ),
        login_rate_limit_window_seconds=_read_positive_int(
            source,
            "LOGIN_RATE_LIMIT_WINDOW_SECONDS",
            DEFAULT_LOGIN_RATE_LIMIT_WINDOW_SECONDS,
        ),
        refresh_rate_limit_max_requests=_read_positive_int(
            source,
            "REFRESH_RATE_LIMIT_MAX_REQUESTS",
            DEFAULT_REFRESH_RATE_LIMIT_MAX_REQUESTS,
        ),
        refresh_rate_limit_window_seconds=_read_positive_int(
            source,
            "REFRESH_RATE_LIMIT_WINDOW_SECONDS",
            DEFAULT_REFRESH_RATE_LIMIT_WINDOW_SECONDS,
        ),
        refresh_ip_rate_limit_max_requests=_read_positive_int(
            source,
            "REFRESH_IP_RATE_LIMIT_MAX_REQUESTS",
            DEFAULT_REFRESH_IP_RATE_LIMIT_MAX_REQUESTS,
        ),
        refresh_ip_rate_limit_window_seconds=_read_positive_int(
            source,
            "REFRESH_IP_RATE_LIMIT_WINDOW_SECONDS",
            DEFAULT_REFRESH_IP_RATE_LIMIT_WINDOW_SECONDS,
        ),
        cors_allowed_origins=_read_csv_tuple(
            source,
            "CORS_ALLOWED_ORIGINS",
            DEFAULT_CORS_ALLOWED_ORIGINS,
        ),
        password_forgot_rate_limit_max_requests=_read_positive_int(
            source,
            "PASSWORD_FORGOT_RATE_LIMIT_MAX_REQUESTS",
            DEFAULT_PASSWORD_FORGOT_RATE_LIMIT_MAX_REQUESTS,
        ),
        password_forgot_rate_limit_window_seconds=_read_positive_int(
            source,
            "PASSWORD_FORGOT_RATE_LIMIT_WINDOW_SECONDS",
            DEFAULT_PASSWORD_FORGOT_RATE_LIMIT_WINDOW_SECONDS,
        ),
        password_verify_code_rate_limit_max_requests=_read_positive_int(
            source,
            "PASSWORD_VERIFY_CODE_RATE_LIMIT_MAX_REQUESTS",
            DEFAULT_PASSWORD_VERIFY_CODE_RATE_LIMIT_MAX_REQUESTS,
        ),
        password_verify_code_rate_limit_window_seconds=_read_positive_int(
            source,
            "PASSWORD_VERIFY_CODE_RATE_LIMIT_WINDOW_SECONDS",
            DEFAULT_PASSWORD_VERIFY_CODE_RATE_LIMIT_WINDOW_SECONDS,
        ),
        password_reset_rate_limit_max_requests=_read_positive_int(
            source,
            "PASSWORD_RESET_RATE_LIMIT_MAX_REQUESTS",
            DEFAULT_PASSWORD_RESET_RATE_LIMIT_MAX_REQUESTS,
        ),
        password_reset_rate_limit_window_seconds=_read_positive_int(
            source,
            "PASSWORD_RESET_RATE_LIMIT_WINDOW_SECONDS",
            DEFAULT_PASSWORD_RESET_RATE_LIMIT_WINDOW_SECONDS,
        ),
        password_change_rate_limit_max_requests=_read_positive_int(
            source,
            "PASSWORD_CHANGE_RATE_LIMIT_MAX_REQUESTS",
            DEFAULT_PASSWORD_CHANGE_RATE_LIMIT_MAX_REQUESTS,
        ),
        password_change_rate_limit_window_seconds=_read_positive_int(
            source,
            "PASSWORD_CHANGE_RATE_LIMIT_WINDOW_SECONDS",
            DEFAULT_PASSWORD_CHANGE_RATE_LIMIT_WINDOW_SECONDS,
        ),
        login_lockout_max_failures=_read_positive_int(
            source,
            "LOGIN_LOCKOUT_MAX_FAILURES",
            DEFAULT_LOGIN_LOCKOUT_MAX_FAILURES,
        ),
        login_lockout_duration_seconds=_read_positive_int(
            source,
            "LOGIN_LOCKOUT_DURATION_SECONDS",
            DEFAULT_LOGIN_LOCKOUT_DURATION_SECONDS,
        ),
        login_lockout_failure_window_seconds=_read_positive_int(
            source,
            "LOGIN_LOCKOUT_FAILURE_WINDOW_SECONDS",
            DEFAULT_LOGIN_LOCKOUT_FAILURE_WINDOW_SECONDS,
        ),
        login_lockout_notice_interval_seconds=_read_positive_int(
            source,
            "LOGIN_LOCKOUT_NOTICE_INTERVAL_SECONDS",
            DEFAULT_LOGIN_LOCKOUT_NOTICE_INTERVAL_SECONDS,
        ),
        trusted_proxy_cidrs=_read_cidr_tuple(
            source,
            "TRUSTED_PROXY_CIDRS",
            DEFAULT_TRUSTED_PROXY_CIDRS,
        ),
        sura_env=sura_env,
        password_reset_email_sender_backend=password_reset_email_sender_backend,
        password_reset_email_from=password_reset_email_from,
        smtp_host=smtp_host,
        smtp_port=_read_positive_int(source, "SMTP_PORT", DEFAULT_SMTP_PORT),
        smtp_username=_read_string(source, "SMTP_USERNAME", DEFAULT_SMTP_USERNAME),
        smtp_password=_read_string(source, "SMTP_PASSWORD", DEFAULT_SMTP_PASSWORD),
        smtp_use_tls=smtp_use_tls,
        smtp_starttls=smtp_starttls,
        smtp_timeout_seconds=_read_positive_int(
            source,
            "SMTP_TIMEOUT_SECONDS",
            DEFAULT_SMTP_TIMEOUT_SECONDS,
        ),
        app_download_url=app_download_url,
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
    )


def _read_string(source: Mapping[str, str], name: str, default: str) -> str:
    raw_value = source.get(name)

    if raw_value is None or not raw_value.strip():
        return default

    return raw_value.strip()


def _normalize_database_url(database_url: str) -> str:
    """Normaliza URLs PostgreSQL para o driver psycopg 3 no SQLAlchemy."""

    if database_url.startswith("postgresql://"):
        return f"postgresql+psycopg://{database_url.removeprefix('postgresql://')}"

    return database_url


def _read_positive_int(source: Mapping[str, str], name: str, default: int) -> int:
    raw_value = source.get(name)

    if raw_value is None or not raw_value.strip():
        return default

    try:
        value = int(raw_value)
    except ValueError as exc:
        raise ValueError(f"{name} deve ser um inteiro positivo.") from exc

    if value <= 0:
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


def _read_bool(source: Mapping[str, str], name: str, default: bool) -> bool:
    raw_value = source.get(name)

    if raw_value is None or not raw_value.strip():
        return default

    normalized_value = raw_value.strip().lower()

    if normalized_value in {"1", "true", "yes", "y", "on"}:
        return True

    if normalized_value in {"0", "false", "no", "n", "off"}:
        return False

    raise ValueError(f"{name} deve ser booleano.")


def _read_rate_limit_backend(source: Mapping[str, str]) -> str:
    backend = _read_string(source, "RATE_LIMIT_BACKEND", DEFAULT_RATE_LIMIT_BACKEND).lower()

    if backend in {"memory", "redis"}:
        return backend

    raise ValueError("RATE_LIMIT_BACKEND deve ser 'memory' ou 'redis'.")


def _read_authorization_cache_backend(source: Mapping[str, str]) -> str:
    backend = _read_string(
        source,
        "AUTHORIZATION_CACHE_BACKEND",
        DEFAULT_AUTHORIZATION_CACHE_BACKEND,
    ).lower()

    if backend in {"memory", "redis"}:
        return backend

    raise ValueError("AUTHORIZATION_CACHE_BACKEND deve ser 'memory' ou 'redis'.")


def _read_user_repository_backend(source: Mapping[str, str]) -> str:
    backend = _read_string(
        source,
        "USER_REPOSITORY_BACKEND",
        DEFAULT_USER_REPOSITORY_BACKEND,
    ).lower()

    if backend in {"memory", "postgres"}:
        return backend

    raise ValueError("USER_REPOSITORY_BACKEND deve ser 'memory' ou 'postgres'.")


def _read_session_repository_backend(source: Mapping[str, str]) -> str:
    backend = _read_string(
        source,
        "SESSION_REPOSITORY_BACKEND",
        DEFAULT_SESSION_REPOSITORY_BACKEND,
    ).lower()

    if backend in {"memory", "postgres"}:
        return backend

    raise ValueError("SESSION_REPOSITORY_BACKEND deve ser 'memory' ou 'postgres'.")


def _read_refresh_token_repository_backend(source: Mapping[str, str]) -> str:
    backend = _read_string(
        source,
        "REFRESH_TOKEN_REPOSITORY_BACKEND",
        DEFAULT_REFRESH_TOKEN_REPOSITORY_BACKEND,
    ).lower()

    if backend in {"memory", "postgres"}:
        return backend

    raise ValueError("REFRESH_TOKEN_REPOSITORY_BACKEND deve ser 'memory' ou 'postgres'.")


def _read_audit_repository_backend(source: Mapping[str, str]) -> str:
    backend = _read_string(
        source,
        "AUDIT_REPOSITORY_BACKEND",
        DEFAULT_AUDIT_REPOSITORY_BACKEND,
    ).lower()

    # A auditoria nao e gravada no PostgreSQL (ADR-008, TASK-AUTH-034).
    if backend in {"stdout", "memory"}:
        return backend

    raise ValueError("AUDIT_REPOSITORY_BACKEND deve ser 'stdout' ou 'memory'.")


def _read_password_reset_token_repository_backend(source: Mapping[str, str]) -> str:
    backend = _read_string(
        source,
        "PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND",
        DEFAULT_PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND,
    ).lower()

    if backend in {"memory", "postgres"}:
        return backend

    raise ValueError(
        "PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND deve ser 'memory' ou 'postgres'."
    )


def _read_password_reset_email_sender_backend(source: Mapping[str, str]) -> str:
    backend = _read_string(
        source,
        "PASSWORD_RESET_EMAIL_SENDER_BACKEND",
        DEFAULT_PASSWORD_RESET_EMAIL_SENDER_BACKEND,
    ).lower()

    if backend in {"noop", "smtp"}:
        return backend

    raise ValueError("PASSWORD_RESET_EMAIL_SENDER_BACKEND deve ser 'noop' ou 'smtp'.")


def _read_csv_tuple(
    source: Mapping[str, str],
    name: str,
    default: tuple[str, ...],
) -> tuple[str, ...]:
    raw_value = source.get(name)

    if raw_value is None or not raw_value.strip():
        return default

    return tuple(part.strip() for part in raw_value.split(",") if part.strip())


def _read_cidr_tuple(
    source: Mapping[str, str],
    name: str,
    default: tuple[str, ...],
) -> tuple[str, ...]:
    """Le redes IPv4 ou IPv6 separadas por virgula, na forma normalizada.

    Um endereco sozinho vira a rede de um endereco so. Rede com bits de host ligados
    (`10.0.0.1/16`) e recusada, para que um erro de digitacao nao amplie a rede confiavel.
    """

    raw_value = source.get(name)

    if raw_value is None or not raw_value.strip():
        return default

    networks: list[str] = []

    for part in raw_value.split(","):
        candidate = part.strip()

        try:
            network = ipaddress.ip_network(candidate, strict=True)
        except ValueError as exc:
            raise ValueError(
                f"{name} deve listar redes CIDR validas separadas por virgula; "
                f"valor invalido: {candidate!r}."
            ) from exc

        networks.append(str(network))

    return tuple(networks)


def _validate_auth_dev_user_settings(
    *,
    enabled: bool,
    password: str,
) -> None:
    if not enabled:
        return

    if not password:
        raise ValueError(
            "AUTH_DEV_USER_PASSWORD deve ser informado quando AUTH_DEV_USER_ENABLED=true."
        )


def _validate_session_and_refresh_token_backends_match(
    *,
    session_backend: str,
    refresh_token_backend: str,
) -> None:
    """Exige o mesmo backend, porque o refresh altera sessao e token em uma unica transacao."""

    if session_backend != refresh_token_backend:
        raise ValueError(
            "SESSION_REPOSITORY_BACKEND e REFRESH_TOKEN_REPOSITORY_BACKEND devem ser iguais "
            f"(memory+memory ou postgres+postgres); recebido {session_backend}+"
            f"{refresh_token_backend}. O refresh exige uma unica unidade transacional."
        )


def _validate_user_repository_settings(*, backend: str, database_url: str) -> None:
    if backend != "postgres":
        return

    if not database_url:
        raise ValueError("DATABASE_URL deve ser informado quando USER_REPOSITORY_BACKEND=postgres.")


def _validate_session_repository_settings(*, backend: str, database_url: str) -> None:
    if backend != "postgres":
        return

    if not database_url:
        raise ValueError("DATABASE_URL deve ser informado quando SESSION_REPOSITORY_BACKEND=postgres.")


def _validate_refresh_token_repository_settings(*, backend: str, database_url: str) -> None:
    if backend != "postgres":
        return

    if not database_url:
        raise ValueError(
            "DATABASE_URL deve ser informado quando REFRESH_TOKEN_REPOSITORY_BACKEND=postgres."
        )


def _validate_password_reset_token_repository_settings(
    *,
    backend: str,
    database_url: str,
) -> None:
    if backend != "postgres":
        return

    if not database_url:
        raise ValueError(
            "DATABASE_URL deve ser informado quando "
            "PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND=postgres."
        )


def _read_sura_env(source: Mapping[str, str]) -> str:
    env = _read_string(source, "SURA_ENV", DEFAULT_SURA_ENV).lower()

    if env in {"local", "test", "development", "production"}:
        return env

    raise ValueError("SURA_ENV deve ser local, test, development ou production.")


def _validate_password_reset_email_sender_settings(
    *,
    backend: str,
    smtp_host: str,
    sender_address: str,
    smtp_use_tls: bool,
    smtp_starttls: bool,
) -> None:
    if backend != "smtp":
        return

    if smtp_use_tls and smtp_starttls:
        raise ValueError(
            "SMTP_USE_TLS e SMTP_STARTTLS nao podem ser true ao mesmo tempo: "
            "SMTP_USE_TLS=true significa TLS implicito e SMTP_STARTTLS=true significa "
            "conectar sem TLS e negociar STARTTLS depois. Escolha apenas uma estrategia."
        )

    if not smtp_host:
        raise ValueError(
            "SMTP_HOST deve ser informado quando PASSWORD_RESET_EMAIL_SENDER_BACKEND=smtp."
        )

    if not sender_address:
        raise ValueError(
            "PASSWORD_RESET_EMAIL_FROM deve ser informado quando "
            "PASSWORD_RESET_EMAIL_SENDER_BACKEND=smtp."
        )


def _validate_password_reset_token_backend_in_production(
    *,
    sura_env: str,
    backend: str,
) -> None:
    if sura_env != "production":
        return

    if backend == "memory":
        raise ValueError(
            "PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND=memory nao e permitido em SURA_ENV=production."
        )


def _validate_jwt_private_key_source(*, sura_env: str, secret_id: str, key_file: str) -> None:
    """Em producao, a chave privada vem do AWS Secrets Manager (ADR-005, HLD 7).

    O arquivo local e o meio de segredo do ambiente local (ADR-022); sem nenhum dos dois,
    `local` e `test` usam uma chave temporaria do processo.
    """

    if sura_env in JWT_PRIVATE_KEY_FILE_ALLOWED_ENVS:
        return

    if not secret_id:
        raise ValueError(
            f"JWT_PRIVATE_KEY_SECRET_ID deve ser informado em SURA_ENV={sura_env}: a chave "
            "privada do access token fica no AWS Secrets Manager (ADR-005, TASK-AUTH-014)."
        )

    if key_file:
        raise ValueError(
            f"JWT_PRIVATE_KEY_FILE nao e aceito em SURA_ENV={sura_env}: a chave privada vem "
            "de JWT_PRIVATE_KEY_SECRET_ID (ADR-022)."
        )


def _validate_secrets_manager_source(
    *,
    sura_env: str,
    secret_id_name: str,
    secret_id: str,
    file_name: str,
    file_path: str,
    description: str,
) -> None:
    """Fora de `local`, `test` e `development`, o segredo vem so do AWS Secrets Manager.

    Mesma regra da chave do access token (`_validate_jwt_private_key_source`), aplicada ao
    token de servico (ADR-031; pesquisa da SPEC-004, R2 e R3).
    """

    if sura_env in JWT_PRIVATE_KEY_FILE_ALLOWED_ENVS:
        return

    if not secret_id:
        raise ValueError(
            f"{secret_id_name} deve ser informado em SURA_ENV={sura_env}: {description} "
            "fica no AWS Secrets Manager (ADR-031)."
        )

    if file_path:
        raise ValueError(
            f"{file_name} nao e aceito em SURA_ENV={sura_env}: {description} vem de "
            f"{secret_id_name} (ADR-022)."
        )


def _validate_refresh_token_pepper_in_production(*, sura_env: str, pepper: str) -> None:
    """Exige pepper proprio em producao, vindo de segredo gerenciado (ADR-005)."""

    if sura_env != "production":
        return

    if pepper == DEFAULT_REFRESH_TOKEN_PEPPER:
        raise ValueError("REFRESH_TOKEN_PEPPER deve ser informado em SURA_ENV=production.")


def _validate_password_reset_pepper_in_production(*, sura_env: str, pepper: str) -> None:
    """Exige chave propria do HMAC do codigo e do `resetToken` em producao (TASK-AUTH-027)."""

    if sura_env != "production":
        return

    if pepper == DEFAULT_PASSWORD_RESET_PEPPER:
        raise ValueError("PASSWORD_RESET_PEPPER deve ser informado em SURA_ENV=production.")


def _validate_app_download_url(
    *,
    sura_env: str,
    email_sender_backend: str,
    app_download_url: str,
) -> None:
    """Sem o link, a Auth API nao inicia, para o e-mail do convite nunca sair sem ele.

    Fora do local e do teste (homologacao e producao), o link e sempre obrigatorio. No local
    e no teste, so pode faltar com o envio `noop`, que nao monta e-mail; com `smtp`, vem o
    link ficticio fixo do `.env` (decisao de 2026-10-22, ADR-026, TASK-AUTH-041).
    """

    if not app_download_url:
        if sura_env in APP_DOWNLOAD_URL_OPTIONAL_ENVS and email_sender_backend == "noop":
            return

        raise ValueError(
            "APP_DOWNLOAD_URL deve ser informado: o e-mail do convite leva o link de download "
            "do aplicativo (ADR-026). So pode faltar com SURA_ENV local ou test e "
            "PASSWORD_RESET_EMAIL_SENDER_BACKEND=noop."
        )

    if not app_download_url.startswith(("https://", "http://")):
        raise ValueError("APP_DOWNLOAD_URL deve ser uma URL http:// ou https://.")
