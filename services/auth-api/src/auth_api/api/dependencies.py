"""Dependencias HTTP do auth-api."""

from __future__ import annotations

from collections.abc import Callable
from threading import RLock
from typing import Annotated, NoReturn

from fastapi import Depends, Header, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session as OrmSession
from sqlalchemy.orm import sessionmaker
from sura_common.responses import ErrorResponse, build_error_response
from sura_common.tracing import CORRELATION_ID_HEADER, get_or_create_correlation_id

from auth_api.application.admin_user_bootstrap import build_configured_credential
from auth_api.application.auth_service import (
    AUTH_ACCESS_TOKEN_FAILED_CODE,
    AUTH_ACCESS_TOKEN_FAILED_MESSAGE,
    AuthenticatedContext,
    AuthService,
    UserRepository,
)
from auth_api.application.authorization_service import AuthorizationService
from auth_api.application.directory_user_repository import DirectoryUserRepository
from auth_api.application.password_change_service import (
    PasswordChangeService,
)
from auth_api.application.password_service import PasswordService
from auth_api.application.ports.audit_repository import AuditRepository
from auth_api.application.ports.authorization import AuthorizationCache
from auth_api.application.ports.credential_repository import CredentialRepository
from auth_api.application.ports.device_repository import DeviceRepository
from auth_api.application.ports.invitation_email_sender import InvitationEmailSender
from auth_api.application.ports.login_lockout import LoginLockout
from auth_api.application.ports.login_lockout_email_sender import (
    LoginLockoutEmailSender,
)
from auth_api.application.ports.password_change_unit import (
    PasswordChangeUnit,
)
from auth_api.application.ports.password_code_failure_counter import (
    PasswordCodeFailureCounter,
)
from auth_api.application.ports.password_reset_email_sender import (
    PasswordResetEmailSender,
)
from auth_api.application.ports.password_reset_request_repository import (
    PasswordResetRequestRepository,
)
from auth_api.application.ports.rate_limiter import RateLimiter
from auth_api.application.ports.refresh_token_repository import RefreshTokenRepository
from auth_api.application.ports.session_repository import SessionRepository
from auth_api.application.ports.temporary_password_repository import (
    TemporaryPasswordRepository,
)
from auth_api.application.service_client_registry import (
    ServiceClientRegistry,
    load_service_client_registry,
)
from auth_api.application.service_token_service import (
    OwnServiceTokenSigner,
    ServiceTokenService,
)
from auth_api.application.signing_keys import (
    SigningKeySet,
    load_service_signing_key_set,
    load_signing_key_set,
)
from auth_api.application.temporary_password_service import TemporaryPasswordService
from auth_api.application.token_service import JwtTokenService
from auth_api.infrastructure.clients import (
    OwnServiceTokenProvider,
    build_users_api_user_directory,
)
from auth_api.infrastructure.clients.aws_secrets_manager_reader import (
    AwsSecretsManagerReader,
)
from auth_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.email_senders import (
    NoOpInvitationEmailSender,
    NoOpLoginLockoutEmailSender,
    NoOpPasswordResetEmailSender,
    SmtpInvitationEmailSender,
    SmtpLoginLockoutEmailSender,
    SmtpMailer,
    SmtpPasswordResetEmailSender,
)
from auth_api.infrastructure.repositories import (
    InMemoryAuditRepository,
    InMemoryAuthorizationCache,
    InMemoryCredentialRepository,
    InMemoryDeviceRepository,
    InMemoryPasswordChangeUnit,
    InMemoryPasswordCodeFailureCounter,
    InMemoryPasswordResetRequestRepository,
    InMemoryRateLimiter,
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
    InMemoryTemporaryPasswordRepository,
    PostgresCredentialRepository,
    PostgresDeviceRepository,
    PostgresPasswordChangeUnit,
    PostgresPasswordResetRequestRepository,
    PostgresRefreshTokenRepository,
    PostgresSessionRepository,
    PostgresTemporaryPasswordRepository,
    RedisAuthorizationCache,
    RedisPasswordCodeFailureCounter,
    RedisRateLimiter,
    StdoutAuditRepository,
    build_session_refresh_unit,
)
from auth_api.infrastructure.repositories.in_memory_login_lockout import (
    InMemoryLoginLockout,
)
from auth_api.infrastructure.repositories.redis_login_lockout import RedisLoginLockout
from auth_api.settings import AuthSettings, load_auth_settings

# A chave do access token e lida uma vez por configuracao, e nao a cada requisicao
# (ADR-005, TASK-AUTH-014). Por isso, depois de rotacionar o segredo no Secrets Manager,
# a chave nova so assina depois do redeploy da auth-api.
_signing_key_set: SigningKeySet | None = None
_signing_key_set_config: tuple[object, ...] | None = None
_signing_key_set_lock = RLock()
_service_signing_key_set: SigningKeySet | None = None
_service_signing_key_set_config: tuple[object, ...] | None = None
_service_signing_key_set_lock = RLock()
# Token de servico da propria Auth API para o Servico de Usuarios (DEC-118 q1), um por
# conjunto de chaves de servico, para guardar o token entre as requisicoes.
_own_service_tokens: OwnServiceTokenProvider | None = None
_own_service_tokens_config: tuple[str, str] | None = None
_own_service_tokens_lock = RLock()
_service_client_registry: ServiceClientRegistry | None = None
_service_client_registry_config: tuple[str, str] | None = None
_service_client_registry_lock = RLock()
_session_repository: SessionRepository | None = None
_session_repository_config: tuple[str, str, str] | None = None
_session_repository_lock = RLock()
_device_repository: DeviceRepository | None = None
_device_repository_config: tuple[str, str] | None = None
_device_repository_lock = RLock()
_refresh_token_repository: RefreshTokenRepository | None = None
_refresh_token_repository_config: tuple[str, str] | None = None
_refresh_token_repository_lock = RLock()
_audit_repository: AuditRepository | None = None
_audit_repository_config: tuple[str, str] | None = None
_audit_repository_lock = RLock()
_password_reset_request_repository: PasswordResetRequestRepository | None = None
_password_reset_request_repository_config: tuple[str, str] | None = None
_password_reset_request_repository_lock = RLock()
_user_repository: UserRepository | None = None
_user_repository_config: tuple[str, ...] | None = None
_user_repository_lock = RLock()
_password_code_failure_counter: PasswordCodeFailureCounter | None = None
_password_code_failure_counter_config: tuple[str, str] | None = None
_password_code_failure_counter_lock = RLock()
_login_lockout: LoginLockout | None = None
_login_lockout_config: tuple[object, ...] | None = None
_login_lockout_lock = RLock()
_rate_limiter: RateLimiter | None = None
_rate_limiter_config: tuple[str, str] | None = None
_rate_limiter_lock = RLock()
# Um so cliente do Servico de Usuarios, para um so circuit breaker (HLD 5.4).
_authorization_service: AuthorizationService | None = None
_authorization_service_config: tuple[object, ...] | None = None
_authorization_service_lock = RLock()
_temporary_password_repository: TemporaryPasswordRepository | None = None
_temporary_password_repository_owner: UserRepository | None = None
_temporary_password_repository_lock = RLock()
# Sessoes e refresh tokens compartilham o sessionmaker para o refresh caber em uma transacao.
_session_refresh_session_factory: sessionmaker[OrmSession] | None = None
_session_refresh_session_factory_url: str | None = None
_session_refresh_session_factory_lock = RLock()


def get_auth_settings() -> AuthSettings:
    """Carrega configuracoes de auth para dependencias HTTP."""

    return load_auth_settings()


def get_signing_key_set() -> SigningKeySet:
    """Conjunto de chaves do access token, com o Secrets Manager fora do local (HLD 7)."""

    return _get_or_create_signing_key_set(get_auth_settings())


def _get_or_create_signing_key_set(settings: AuthSettings) -> SigningKeySet:
    global _signing_key_set, _signing_key_set_config

    config = (
        settings.sura_env,
        settings.jwt_private_key_secret_id,
        settings.jwt_private_key_file,
        settings.jwt_additional_public_key_files,
    )

    with _signing_key_set_lock:
        if _signing_key_set is None or _signing_key_set_config != config:
            _signing_key_set = load_signing_key_set(
                settings,
                secret_reader=AwsSecretsManagerReader(),
            )
            _signing_key_set_config = config

        return _signing_key_set


def get_service_signing_key_set() -> SigningKeySet:
    """Conjunto de chaves do token de servico (ADR-031, SPEC-004), separado do access token."""

    return _get_or_create_service_signing_key_set(get_auth_settings())


ServiceSigningKeyLoader = Callable[[], SigningKeySet]


def get_service_signing_key_loader() -> ServiceSigningKeyLoader:
    """Carga adiada do conjunto de chaves de servico, para quem precisa tratar a falha.

    O `getJwks` continua publicando as chaves do access token quando a chave de servico
    falha (FR-004), e as rotas internas so carregam as chaves quando o token e exigido,
    com 503 na falha. Os testes substituem esta dependencia para simular a rotacao.
    """

    return get_service_signing_key_set


def _get_or_create_service_signing_key_set(settings: AuthSettings) -> SigningKeySet:
    global _service_signing_key_set, _service_signing_key_set_config

    access_token_keys = _get_or_create_signing_key_set(settings)
    # O conjunto do access token entra na chave do cache porque a carga recusa o `kid`
    # de servico igual a um `kid` do access token (pesquisa da SPEC-004, R2).
    config = (
        settings.sura_env,
        settings.service_token_private_key_secret_id,
        settings.service_token_private_key_file,
        settings.service_token_additional_public_key_files,
        access_token_keys.public_kids,
    )

    with _service_signing_key_set_lock:
        if _service_signing_key_set is None or _service_signing_key_set_config != config:
            _service_signing_key_set = load_service_signing_key_set(
                settings,
                access_token_keys=access_token_keys,
                secret_reader=AwsSecretsManagerReader(),
            )
            _service_signing_key_set_config = config

        return _service_signing_key_set


def _get_or_create_own_service_tokens(settings: AuthSettings) -> OwnServiceTokenProvider:
    """Token que a Auth API assina para si ao chamar o Servico de Usuarios (DEC-118 q1).

    Usa a chave dos tokens de servico, sem o cadastro dos segredos dos outros servicos. Um
    conjunto de chaves novo (outro `kid`) refaz o provedor e descarta o token guardado.
    """

    global _own_service_tokens, _own_service_tokens_config

    signing_keys = _get_or_create_service_signing_key_set(settings)
    config = (signing_keys.kid, settings.jwt_issuer)

    with _own_service_tokens_lock:
        if _own_service_tokens is None or _own_service_tokens_config != config:
            _own_service_tokens = OwnServiceTokenProvider(
                OwnServiceTokenSigner(signing_keys=signing_keys, issuer=settings.jwt_issuer)
            )
            _own_service_tokens_config = config

        return _own_service_tokens


def get_service_client_registry() -> ServiceClientRegistry:
    """Cadastro dos servicos com os hashes dos segredos (ADR-031, SPEC-004)."""

    return _get_or_create_service_client_registry(get_auth_settings())


def _get_or_create_service_client_registry(settings: AuthSettings) -> ServiceClientRegistry:
    global _service_client_registry, _service_client_registry_config

    config = (
        settings.service_client_secret_hashes_secret_id,
        settings.service_client_secret_hashes_file,
    )

    with _service_client_registry_lock:
        if _service_client_registry is None or _service_client_registry_config != config:
            _service_client_registry = load_service_client_registry(
                settings,
                secret_reader=AwsSecretsManagerReader(),
            )
            _service_client_registry_config = config

        return _service_client_registry


def get_service_token_service() -> ServiceTokenService:
    """Caso de uso de `issueServiceToken` (ADR-031, SPEC-004)."""

    settings = get_auth_settings()

    return ServiceTokenService(
        registry=_get_or_create_service_client_registry(settings),
        signing_keys=_get_or_create_service_signing_key_set(settings),
        issuer=settings.jwt_issuer,
        audit_repository=_get_or_create_audit_repository(settings),
    )


def get_auth_service() -> AuthService:
    """Monta AuthService com dependencias substituiveis nos testes HTTP."""

    settings = get_auth_settings()
    password_service = PasswordService()
    refresh_token_repository = _get_or_create_refresh_token_repository(settings)
    session_repository = _get_or_create_session_repository(settings)
    token_service = JwtTokenService(
        settings=settings,
        refresh_token_repository=refresh_token_repository,
        signing_keys=_get_or_create_signing_key_set(settings),
    )

    device_repository = _get_or_create_device_repository(settings)
    user_repository = _get_or_create_user_repository(settings, password_service)
    # O login aceita a senha temporaria do convite (TASK-AUTH-037).
    temporary_password_repository = (
        _get_or_create_temporary_password_repository(settings, user_repository)
        if isinstance(user_repository, DirectoryUserRepository)
        else None
    )

    return AuthService(
        user_repository,
        password_service,
        token_service,
        settings=settings,
        session_repository=session_repository,
        device_repository=device_repository,
        refresh_token_repository=refresh_token_repository,
        # Falha rapido se sessao e refresh token nao estiverem no mesmo backend.
        session_refresh_unit=build_session_refresh_unit(
            session_repository,
            refresh_token_repository,
        ),
        password_reset_request_repository=_get_or_create_password_reset_request_repository(
            settings
        ),
        password_reset_email_sender=_build_password_reset_email_sender(settings),
        audit_repository=_get_or_create_audit_repository(settings),
        # Perfis do access token vem do Servico de Usuarios, com o mesmo cache (TASK-AUTH-018).
        roles_resolver=get_authorization_service(),
        temporary_password_repository=temporary_password_repository,
        password_code_failure_counter=_get_or_create_password_code_failure_counter(settings),
        # Bloqueio por identidade no login (SPEC-003, ADR-041).
        login_lockout=_get_or_create_login_lockout(settings),
        login_lockout_email_sender=_build_login_lockout_email_sender(settings),
    )


def _get_or_create_login_lockout(settings: AuthSettings) -> LoginLockout:
    """Mesmo backend e mesmo Redis do rate limit: o bloqueio vale entre instancias (FR-002)."""

    global _login_lockout, _login_lockout_config

    policy = {
        "max_failures": settings.login_lockout_max_failures,
        "duration_seconds": settings.login_lockout_duration_seconds,
        "failure_window_seconds": settings.login_lockout_failure_window_seconds,
        "notice_interval_seconds": settings.login_lockout_notice_interval_seconds,
    }
    config = (settings.rate_limit_backend, settings.redis_url, *policy.values())

    with _login_lockout_lock:
        if _login_lockout is None or _login_lockout_config != config:
            if settings.rate_limit_backend == "redis":
                _login_lockout = RedisLoginLockout.from_url(settings.redis_url, **policy)
            else:
                _login_lockout = InMemoryLoginLockout(**policy)
            _login_lockout_config = config

        return _login_lockout


def _get_or_create_password_code_failure_counter(
    settings: AuthSettings,
) -> PasswordCodeFailureCounter:
    """Mesmo backend e mesmo Redis do rate limit: compartilhado entre instancias."""

    global _password_code_failure_counter, _password_code_failure_counter_config

    config = (settings.rate_limit_backend, settings.redis_url)

    with _password_code_failure_counter_lock:
        if (
            _password_code_failure_counter is None
            or _password_code_failure_counter_config != config
        ):
            if settings.rate_limit_backend == "redis":
                _password_code_failure_counter = RedisPasswordCodeFailureCounter.from_url(
                    settings.redis_url
                )
            else:
                _password_code_failure_counter = InMemoryPasswordCodeFailureCounter()
            _password_code_failure_counter_config = config

        return _password_code_failure_counter


def get_temporary_password_service() -> TemporaryPasswordService:
    """Emissao e revogacao da senha temporaria (TASK-AUTH-037, ADR-056)."""

    settings = get_auth_settings()
    password_service = PasswordService()
    user_repository = _get_or_create_user_repository(settings, password_service)

    if not isinstance(user_repository, DirectoryUserRepository):
        raise TypeError("A senha temporaria exige o repositorio de usuarios do diretorio.")

    return TemporaryPasswordService(
        directory=user_repository.directory,
        repository=_get_or_create_temporary_password_repository(settings, user_repository),
        password_service=password_service,
        email_sender=_build_invitation_email_sender(settings),
        auth_service=get_auth_service(),
        audit_repository=_get_or_create_audit_repository(settings),
        # O mesmo cache das rotas, invalidado na reativacao.
        authorization_service=get_authorization_service(),
    )


def get_password_change_service() -> PasswordChangeService:
    """Troca de senha no primeiro acesso e na sessao comum (TASK-AUTH-039, TASK-AUTH-032)."""

    settings = get_auth_settings()
    password_service = PasswordService()
    user_repository = _get_or_create_user_repository(settings, password_service)

    if not isinstance(user_repository, DirectoryUserRepository):
        raise TypeError("A troca de senha exige o repositorio de usuarios do diretorio.")

    repository = _get_or_create_temporary_password_repository(settings, user_repository)

    return PasswordChangeService(
        repository=repository,
        credentials=user_repository.credentials,
        unit=_build_password_change_unit(settings, repository),
        password_service=password_service,
        audit_repository=_get_or_create_audit_repository(settings),
    )


def _build_password_change_unit(
    settings: AuthSettings,
    repository: TemporaryPasswordRepository,
) -> PasswordChangeUnit:
    """Credencial, senha temporaria, sessoes e refresh tokens precisam do mesmo backend."""

    sessions = _get_or_create_session_repository(settings)
    refresh_tokens = _get_or_create_refresh_token_repository(settings)

    if isinstance(sessions, PostgresSessionRepository) and isinstance(
        repository, PostgresTemporaryPasswordRepository
    ):
        # Mesmo sessionmaker das sessoes e dos refresh tokens; as tabelas estao no mesmo banco.
        return PostgresPasswordChangeUnit(sessions.session_factory)

    if (
        isinstance(sessions, InMemorySessionRepository)
        and isinstance(refresh_tokens, InMemoryRefreshTokenRepository)
        and isinstance(repository, InMemoryTemporaryPasswordRepository)
    ):
        return InMemoryPasswordChangeUnit(repository, sessions, refresh_tokens)

    raise ValueError(
        "USER_REPOSITORY_BACKEND, SESSION_REPOSITORY_BACKEND e "
        "REFRESH_TOKEN_REPOSITORY_BACKEND devem usar o mesmo backend: a troca de senha "
        "exige uma unica transacao."
    )


def _get_or_create_temporary_password_repository(
    settings: AuthSettings,
    user_repository: DirectoryUserRepository,
) -> TemporaryPasswordRepository:
    """Mesmo backend e, em memoria, a mesma credencial do repositorio de usuarios."""

    global _temporary_password_repository, _temporary_password_repository_owner

    with _temporary_password_repository_lock:
        if (
            _temporary_password_repository is None
            or _temporary_password_repository_owner is not user_repository
        ):
            if settings.user_repository_backend == "postgres":
                engine = create_database_engine(settings.database_url)
                _temporary_password_repository = PostgresTemporaryPasswordRepository(
                    create_session_factory(engine)
                )
            else:
                _temporary_password_repository = InMemoryTemporaryPasswordRepository(
                    user_repository.credentials
                )
            _temporary_password_repository_owner = user_repository

        return _temporary_password_repository


def _build_invitation_email_sender(settings: AuthSettings) -> InvitationEmailSender:
    """O e-mail unico do convite usa o mesmo envio do reset (ADR-026): mesmo backend, SMTP e
    remetente; o link de download vem de `APP_DOWNLOAD_URL` (TASK-AUTH-041)."""

    if settings.password_reset_email_sender_backend == "noop":
        if settings.sura_env == "production":
            raise ValueError(
                "NoOpInvitationEmailSender nao e permitido em SURA_ENV=production. "
                "Configure PASSWORD_RESET_EMAIL_SENDER_BACKEND=smtp antes de habilitar producao."
            )

        return NoOpInvitationEmailSender()

    return SmtpInvitationEmailSender(
        mailer=SmtpMailer(
            host=settings.smtp_host,
            port=settings.smtp_port,
            username=settings.smtp_username,
            password=settings.smtp_password,
            use_tls=settings.smtp_use_tls,
            starttls=settings.smtp_starttls,
            timeout_seconds=settings.smtp_timeout_seconds,
        ),
        sender_address=settings.password_reset_email_from,
        app_download_url=settings.app_download_url,
    )


def _build_password_reset_email_sender(settings: AuthSettings) -> PasswordResetEmailSender:
    """Monta o sender de e-mail de reset conforme PASSWORD_RESET_EMAIL_SENDER_BACKEND."""

    backend = settings.password_reset_email_sender_backend

    if backend == "noop":
        if settings.sura_env == "production":
            raise ValueError(
                "NoOpPasswordResetEmailSender nao e permitido em SURA_ENV=production. "
                "Configure PASSWORD_RESET_EMAIL_SENDER_BACKEND=smtp antes de habilitar producao."
            )

        return NoOpPasswordResetEmailSender()

    if backend != "smtp":
        raise ValueError("PASSWORD_RESET_EMAIL_SENDER_BACKEND deve ser 'noop' ou 'smtp'.")

    return SmtpPasswordResetEmailSender(
        host=settings.smtp_host,
        port=settings.smtp_port,
        sender_address=settings.password_reset_email_from,
        username=settings.smtp_username,
        password=settings.smtp_password,
        use_tls=settings.smtp_use_tls,
        starttls=settings.smtp_starttls,
        timeout_seconds=settings.smtp_timeout_seconds,
    )


def _build_login_lockout_email_sender(settings: AuthSettings) -> LoginLockoutEmailSender:
    """Aviso de bloqueio pelo mesmo backend dos demais e-mails (SPEC-003, R7)."""

    backend = settings.password_reset_email_sender_backend

    if backend == "noop":
        if settings.sura_env == "production":
            raise ValueError(
                "NoOpLoginLockoutEmailSender nao e permitido em SURA_ENV=production. "
                "Configure PASSWORD_RESET_EMAIL_SENDER_BACKEND=smtp antes de habilitar producao."
            )

        return NoOpLoginLockoutEmailSender()

    if backend != "smtp":
        raise ValueError("PASSWORD_RESET_EMAIL_SENDER_BACKEND deve ser 'noop' ou 'smtp'.")

    return SmtpLoginLockoutEmailSender(
        host=settings.smtp_host,
        port=settings.smtp_port,
        sender_address=settings.password_reset_email_from,
        username=settings.smtp_username,
        password=settings.smtp_password,
        use_tls=settings.smtp_use_tls,
        starttls=settings.smtp_starttls,
        timeout_seconds=settings.smtp_timeout_seconds,
    )


def _get_or_create_audit_repository(settings: AuthSettings) -> AuditRepository:
    global _audit_repository, _audit_repository_config

    config = (settings.audit_repository_backend, settings.sura_env)

    with _audit_repository_lock:
        if _audit_repository is None or _audit_repository_config != config:
            _close_audit_repository(_audit_repository)
            _audit_repository = _build_audit_repository(settings)
            _audit_repository_config = config

        return _audit_repository


def _build_audit_repository(settings: AuthSettings) -> AuditRepository:
    # A auditoria vai para a saida padrao, e nao para o PostgreSQL (ADR-008, TASK-AUTH-034).
    if settings.audit_repository_backend == "stdout":
        return StdoutAuditRepository(env=settings.sura_env)

    if settings.audit_repository_backend != "memory":
        raise ValueError("AUDIT_REPOSITORY_BACKEND deve ser 'stdout' ou 'memory'.")

    return InMemoryAuditRepository()


def _close_audit_repository(repository: AuditRepository | None) -> None:
    if isinstance(repository, StdoutAuditRepository):
        repository.close()


def _get_or_create_password_reset_request_repository(
    settings: AuthSettings,
) -> PasswordResetRequestRepository:
    global _password_reset_request_repository, _password_reset_request_repository_config

    config = (settings.password_reset_token_repository_backend, settings.database_url)

    with _password_reset_request_repository_lock:
        if (
            _password_reset_request_repository is None
            or _password_reset_request_repository_config != config
        ):
            _password_reset_request_repository = _build_password_reset_request_repository(
                settings
            )
            _password_reset_request_repository_config = config

        return _password_reset_request_repository


def _build_password_reset_request_repository(
    settings: AuthSettings,
) -> PasswordResetRequestRepository:
    # A variavel mantem o nome anterior a TASK-AUTH-027 para nao mudar a configuracao.
    if settings.password_reset_token_repository_backend == "postgres":
        engine = create_database_engine(settings.database_url)
        return PostgresPasswordResetRequestRepository(create_session_factory(engine))

    if settings.password_reset_token_repository_backend != "memory":
        raise ValueError(
            "PASSWORD_RESET_TOKEN_REPOSITORY_BACKEND deve ser 'memory' ou 'postgres'."
        )

    return InMemoryPasswordResetRequestRepository()


def _get_or_create_refresh_token_repository(settings: AuthSettings) -> RefreshTokenRepository:
    global _refresh_token_repository, _refresh_token_repository_config

    config = (settings.refresh_token_repository_backend, settings.database_url)

    with _refresh_token_repository_lock:
        if _refresh_token_repository is None or _refresh_token_repository_config != config:
            _refresh_token_repository = _build_refresh_token_repository(settings)
            _refresh_token_repository_config = config

        return _refresh_token_repository


def _get_or_create_session_refresh_session_factory(database_url: str) -> sessionmaker[OrmSession]:
    """Fabrica de sessoes compartilhada entre sessoes e refresh tokens."""

    global _session_refresh_session_factory, _session_refresh_session_factory_url

    with _session_refresh_session_factory_lock:
        if (
            _session_refresh_session_factory is None
            or _session_refresh_session_factory_url != database_url
        ):
            _session_refresh_session_factory = create_session_factory(
                create_database_engine(database_url)
            )
            _session_refresh_session_factory_url = database_url

        return _session_refresh_session_factory


def _build_refresh_token_repository(settings: AuthSettings) -> RefreshTokenRepository:
    if settings.refresh_token_repository_backend == "postgres":
        return PostgresRefreshTokenRepository(
            _get_or_create_session_refresh_session_factory(settings.database_url)
        )

    if settings.refresh_token_repository_backend != "memory":
        raise ValueError("REFRESH_TOKEN_REPOSITORY_BACKEND deve ser 'memory' ou 'postgres'.")

    return InMemoryRefreshTokenRepository()


def _get_or_create_session_repository(settings: AuthSettings) -> SessionRepository:
    global _session_repository, _session_repository_config

    config = (
        settings.session_repository_backend,
        settings.database_url,
        str(settings.session_inactivity_timeout_seconds),
        str(settings.session_absolute_timeout_seconds),
    )

    with _session_repository_lock:
        if _session_repository is None or _session_repository_config != config:
            _session_repository = _build_session_repository(settings)
            _session_repository_config = config

        return _session_repository


def _build_session_repository(settings: AuthSettings) -> SessionRepository:
    if settings.session_repository_backend == "postgres":
        return PostgresSessionRepository(
            _get_or_create_session_refresh_session_factory(settings.database_url),
            inactivity_timeout_seconds=settings.session_inactivity_timeout_seconds,
            absolute_timeout_seconds=settings.session_absolute_timeout_seconds,
        )

    if settings.session_repository_backend != "memory":
        raise ValueError("SESSION_REPOSITORY_BACKEND deve ser 'memory' ou 'postgres'.")

    return InMemorySessionRepository(
        inactivity_timeout_seconds=settings.session_inactivity_timeout_seconds,
        absolute_timeout_seconds=settings.session_absolute_timeout_seconds,
    )


def _get_or_create_device_repository(settings: AuthSettings) -> DeviceRepository:
    global _device_repository, _device_repository_config

    config = (settings.session_repository_backend, settings.database_url)

    with _device_repository_lock:
        if _device_repository is None or _device_repository_config != config:
            _device_repository = _build_device_repository(settings)
            _device_repository_config = config

        return _device_repository


def _build_device_repository(settings: AuthSettings) -> DeviceRepository:
    """Dispositivos ficam no mesmo backend das sessoes, as quais referenciam (TASK-AUTH-016)."""

    if settings.session_repository_backend == "postgres":
        engine = create_database_engine(settings.database_url)
        return PostgresDeviceRepository(create_session_factory(engine))

    if settings.session_repository_backend != "memory":
        raise ValueError("SESSION_REPOSITORY_BACKEND deve ser 'memory' ou 'postgres'.")

    return InMemoryDeviceRepository()


def _get_or_create_user_repository(
    settings: AuthSettings,
    password_service: PasswordService,
) -> UserRepository:
    global _user_repository, _user_repository_config

    config = (
        settings.user_repository_backend,
        settings.database_url,
        str(settings.auth_dev_user_enabled),
        settings.auth_dev_user_id,
        settings.auth_dev_user_password,
        ",".join(settings.auth_dev_user_roles),
        settings.users_api_base_url,
        str(settings.users_api_timeout_seconds),
        str(settings.users_api_max_retries),
        str(settings.users_api_circuit_failure_threshold),
        str(settings.users_api_circuit_reset_seconds),
    )

    with _user_repository_lock:
        if _user_repository is None or _user_repository_config != config:
            _user_repository = _build_user_repository(settings, password_service)
            _user_repository_config = config

        return _user_repository


def _build_user_repository(
    settings: AuthSettings,
    password_service: PasswordService,
) -> UserRepository:
    """E-mail e situacao sempre do Servico de Usuarios; o backend escolhe so a credencial."""

    return DirectoryUserRepository(
        build_users_api_user_directory(
            settings, service_tokens=_get_or_create_own_service_tokens(settings)
        ),
        _build_credential_repository(settings, password_service),
    )


def _build_credential_repository(
    settings: AuthSettings,
    password_service: PasswordService,
) -> CredentialRepository:
    if settings.user_repository_backend == "postgres":
        engine = create_database_engine(settings.database_url)
        return PostgresCredentialRepository(create_session_factory(engine))

    if settings.user_repository_backend != "memory":
        raise ValueError("USER_REPOSITORY_BACKEND deve ser 'memory' ou 'postgres'.")

    if not settings.auth_dev_user_enabled:
        return InMemoryCredentialRepository()

    return InMemoryCredentialRepository([build_configured_credential(settings, password_service)])


def get_rate_limiter() -> RateLimiter:
    """Retorna rate limiter compartilhado para rotas sensiveis."""

    settings = get_auth_settings()

    return _get_or_create_rate_limiter(settings)


def _get_or_create_rate_limiter(settings: AuthSettings) -> RateLimiter:
    global _rate_limiter, _rate_limiter_config

    config = (settings.rate_limit_backend, settings.redis_url)

    with _rate_limiter_lock:
        if _rate_limiter is None or _rate_limiter_config != config:
            _rate_limiter = _build_rate_limiter(settings)
            _rate_limiter_config = config

        return _rate_limiter


def _build_rate_limiter(settings: AuthSettings) -> RateLimiter:
    if settings.rate_limit_backend == "memory":
        return InMemoryRateLimiter()

    if settings.rate_limit_backend == "redis":
        return RedisRateLimiter.from_url(settings.redis_url)

    raise ValueError("RATE_LIMIT_BACKEND deve ser 'memory' ou 'redis'.")


def get_authorization_service() -> AuthorizationService:
    """Resolucao de permissoes compartilhada pelas rotas (TASK-AUTH-018)."""

    settings = get_auth_settings()
    config = (
        settings.authorization_cache_backend,
        settings.redis_url,
        settings.users_api_base_url,
        settings.users_api_timeout_seconds,
        settings.users_api_max_retries,
        settings.users_api_circuit_failure_threshold,
        settings.users_api_circuit_reset_seconds,
    )

    global _authorization_service, _authorization_service_config

    with _authorization_service_lock:
        if _authorization_service is None or _authorization_service_config != config:
            _authorization_service = AuthorizationService(
                source=build_users_api_user_directory(
                    settings, service_tokens=_get_or_create_own_service_tokens(settings)
                ),
                cache=_build_authorization_cache(settings),
            )
            _authorization_service_config = config

        return _authorization_service


def _build_authorization_cache(settings: AuthSettings) -> AuthorizationCache:
    if settings.authorization_cache_backend == "memory":
        return InMemoryAuthorizationCache()

    if settings.authorization_cache_backend == "redis":
        return RedisAuthorizationCache.from_url(settings.redis_url)

    raise ValueError("AUTHORIZATION_CACHE_BACKEND deve ser 'memory' ou 'redis'.")


def get_correlation_id(
    correlation_id: Annotated[str | None, Header(alias=CORRELATION_ID_HEADER)] = None,
) -> str:
    """X-Correlation-ID recebido ou, sem ele, um novo (TASK-AUTH-038, TASK-AUTH-021).

    O FastAPI resolve a dependencia uma vez por requisicao: a validacao do token e a rota
    gravam a auditoria e consultam o Servico de Usuarios com o mesmo valor.
    """

    return get_or_create_correlation_id(correlation_id)


def get_current_access_token(
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> str | None:
    """Access token Bearer da requisicao, ja validado por get_current_auth_context."""

    return _extract_bearer_token(authorization)


class AuthenticationRequiredError(Exception):
    """Erro HTTP seguro para falhas de autenticacao de rotas protegidas."""

    def __init__(self, response: ErrorResponse) -> None:
        self.response = response


async def authentication_required_exception_handler(
    request: Request,
    exc: AuthenticationRequiredError,
) -> JSONResponse:
    """Converte falhas de autenticacao no envelope padrao do projeto."""

    del request

    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content=jsonable_encoder(exc.response),
    )


AUTH_PASSWORD_CHANGE_REQUIRED_CODE = "AUTH_PASSWORD_CHANGE_REQUIRED"
AUTH_PASSWORD_CHANGE_REQUIRED_MESSAGE = "Troque sua senha para continuar."


class PasswordChangeRequiredError(Exception):
    """Sessao restrita numa rota que ela nao pode usar (`RN-AUTH-38`, ADR-026)."""


async def password_change_required_exception_handler(
    request: Request,
    exc: PasswordChangeRequiredError,
) -> JSONResponse:
    """HTTP 403 sem `requiredPermission`: excecao do ADR-026 ao ADR-019."""

    del request, exc

    return JSONResponse(
        status_code=status.HTTP_403_FORBIDDEN,
        content=jsonable_encoder(
            build_error_response(
                code=AUTH_PASSWORD_CHANGE_REQUIRED_CODE,
                message=AUTH_PASSWORD_CHANGE_REQUIRED_MESSAGE,
            )
        ),
    )


AUTHENTICATED_SESSION_ID_STATE = "authenticated_session_id"
AUTHENTICATED_ACTIVITY_RECORDER_STATE = "authenticated_activity_recorder"


def get_auth_context_allowing_restricted_session(
    request: Request,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> AuthenticatedContext:
    """Valida o Bearer e marca a requisicao; o middleware grava a atividade depois da resposta.

    Aceita a sessao restrita: use so nas rotas liberadas a ela (`RN-AUTH-38`).
    """

    access_token = _extract_bearer_token(authorization)

    if access_token is None:
        auth_service.record_access_token_validation_failure(
            "missing_access_token", path=request.url.path, correlation_id=correlation_id
        )
        _raise_authentication_required()

    context = auth_service.get_authenticated_context(access_token, correlation_id=correlation_id)

    if context is None:
        auth_service.record_access_token_validation_failure(
            "invalid_access_token", path=request.url.path, correlation_id=correlation_id
        )
        _raise_authentication_required()

    setattr(request.state, AUTHENTICATED_SESSION_ID_STATE, context.session_id)
    setattr(
        request.state,
        AUTHENTICATED_ACTIVITY_RECORDER_STATE,
        auth_service.record_authenticated_activity,
    )

    return context


def get_current_auth_context(
    request: Request,
    context: Annotated[
        AuthenticatedContext,
        Depends(get_auth_context_allowing_restricted_session),
    ],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> AuthenticatedContext:
    """Contexto de toda rota protegida: a sessao restrita e negada por padrao (TASK-AUTH-039).

    So `getCurrentUser`, `logout` e `changePassword` usam a dependencia que a aceita. A
    restricao e lida da propria sessao, sem consulta a outro servico (ADR-026). A recusa
    gera o evento de seguranca `accessForbidden`, distinto do 401 (`RN-AUTH-29`,
    TASK-AUTH-021).
    """

    if context.session.password_change_required:
        auth_service.record_access_forbidden(
            "password_change_required",
            path=request.url.path,
            user_id=context.user_id,
            session_id=context.session_id,
            correlation_id=correlation_id,
        )
        raise PasswordChangeRequiredError

    return context


def _extract_bearer_token(authorization: str | None) -> str | None:
    """Extrai token Bearer sem aceitar header ausente, invalido ou vazio."""

    if authorization is None:
        return None

    scheme, separator, token = authorization.partition(" ")

    if not separator or scheme.lower() != "bearer":
        return None

    normalized_token = token.strip()

    if not normalized_token:
        return None

    return normalized_token


def _raise_authentication_required() -> NoReturn:
    raise AuthenticationRequiredError(
        build_error_response(
            code=AUTH_ACCESS_TOKEN_FAILED_CODE,
            message=AUTH_ACCESS_TOKEN_FAILED_MESSAGE,
        )
    )
