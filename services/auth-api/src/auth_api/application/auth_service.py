"""Caso de uso de autenticacao dos fluxos de login e refresh.

O caminho canonico do monorepo passa a ser `services/auth-api`. A implementacao
abaixo replica o comportamento esperado sem depender do pacote legado em
`backend/auth`, mantendo o servico testavel de forma isolada.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Any, Literal, Protocol
from uuid import uuid4

from sura_common.responses import (
    ErrorResponse,
    SuccessResponse,
    build_error_response,
    build_success_response,
)

from auth_api.application.password_service import PasswordService, validate_new_password
from auth_api.application.ports.audit_repository import AuditRepository
from auth_api.application.ports.authorization import (
    UserAuthorization,
    UserNotAuthorizableError,
)
from auth_api.application.ports.device_repository import DeviceRepository
from auth_api.application.ports.login_lockout import (
    LoginLockout,
    LoginLockoutUnavailableError,
)
from auth_api.application.ports.login_lockout_email_sender import (
    LoginLockoutEmailSender,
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
from auth_api.application.ports.refresh_token_repository import RefreshTokenRepository
from auth_api.application.ports.session_refresh_unit import (
    RefreshArtifacts,
    RefreshTarget,
    SessionRefreshRequest,
    SessionRefreshUnit,
)
from auth_api.application.ports.session_repository import SessionRepository
from auth_api.application.ports.temporary_password_repository import (
    TemporaryPasswordRepository,
)
from auth_api.domain.audit import (
    LOGIN_BLOCKED_REASON_INVALID_ATTEMPTS,
    LOGIN_FAILED_REASON_BLOCKED,
    LOGIN_LOCKOUT_BLOCKED_UNTIL_METADATA_KEY,
    LOGIN_UNBLOCKED_REASON_EXPIRED,
    LOGIN_UNBLOCKED_REASON_PASSWORD_RESET,
    SENSITIVE_AUDIT_METADATA_KEYS,
    AuditEvent,
    AuditEventType,
    AuditResourceType,
    audit_resource_type,
)
from auth_api.domain.device import Device
from auth_api.domain.email_fingerprint import email_fingerprint
from auth_api.domain.password_reset_request import (
    CODE_LENGTH,
    CODE_MAX_ATTEMPTS,
    EMAIL_SEND_FAILED_REASON,
    CodeVerificationOutcome,
    PasswordResetRequest,
    ResetTokenOutcome,
)
from auth_api.domain.refresh_token import RefreshToken, RefreshTokenStatus
from auth_api.domain.session import Session, SessionStatus
from auth_api.domain.temporary_password import (
    PASSWORD_RESET_REASON,
    TemporaryPassword,
)
from auth_api.domain.user import User, UserStatus, normalize_role_codes
from auth_api.settings import AuthSettings, load_auth_settings

logger = logging.getLogger(__name__)

SessionOutcome = Literal["valid", "ended", "denied"]
AUTH_LOGIN_FAILED_CODE = "AUTH_LOGIN_FAILED"
AUTH_LOGIN_FAILED_MESSAGE = "Nao foi possivel autenticar com as credenciais informadas."
AUTH_REFRESH_FAILED_CODE = "AUTH_REFRESH_FAILED"
AUTH_REFRESH_FAILED_MESSAGE = "Nao foi possivel renovar a sessao com o token informado."
AUTH_ACCESS_TOKEN_FAILED_CODE = "AUTH_ACCESS_TOKEN_FAILED"
AUTH_ACCESS_TOKEN_FAILED_MESSAGE = "Nao foi possivel autenticar com o token informado."
AUTH_LOGOUT_FAILED_CODE = "AUTH_LOGOUT_FAILED"
AUTH_LOGOUT_FAILED_MESSAGE = "Nao foi possivel encerrar a sessao atual."
AUTH_PASSWORD_FORGOT_MESSAGE = (
    "Se o e-mail estiver cadastrado, enviaremos um codigo de verificacao."
)
AUTH_PASSWORD_RESET_MESSAGE = "Senha redefinida com sucesso."
# Erros do codigo e do `resetToken`: descrevem a credencial, nao a conta (ADR-014).
PASSWORD_CODE_INVALID_CODE = "PASSWORD_CODE_INVALID"
PASSWORD_CODE_EXPIRED_CODE = "PASSWORD_CODE_EXPIRED"
PASSWORD_CODE_ALREADY_USED_CODE = "PASSWORD_CODE_ALREADY_USED"
PASSWORD_CODE_ATTEMPTS_EXCEEDED_CODE = "PASSWORD_CODE_ATTEMPTS_EXCEEDED"
PASSWORD_RESET_TOKEN_INVALID_CODE = "PASSWORD_RESET_TOKEN_INVALID"
PASSWORD_RESET_TOKEN_EXPIRED_CODE = "PASSWORD_RESET_TOKEN_EXPIRED"
PASSWORD_RESET_TOKEN_ALREADY_USED_CODE = "PASSWORD_RESET_TOKEN_ALREADY_USED"
_PASSWORD_CODE_ERRORS: dict[CodeVerificationOutcome, tuple[str, str]] = {
    CodeVerificationOutcome.INVALID: (PASSWORD_CODE_INVALID_CODE, "Codigo invalido."),
    CodeVerificationOutcome.EXPIRED: (PASSWORD_CODE_EXPIRED_CODE, "O codigo expirou."),
    CodeVerificationOutcome.ALREADY_USED: (
        PASSWORD_CODE_ALREADY_USED_CODE,
        "Este codigo ja foi utilizado ou substituido.",
    ),
    CodeVerificationOutcome.ATTEMPTS_EXCEEDED: (
        PASSWORD_CODE_ATTEMPTS_EXCEEDED_CODE,
        "Limite de tentativas atingido. Solicite um novo codigo.",
    ),
}
_PASSWORD_RESET_TOKEN_ERRORS: dict[ResetTokenOutcome, tuple[str, str]] = {
    ResetTokenOutcome.INVALID: (
        PASSWORD_RESET_TOKEN_INVALID_CODE,
        "Token de redefinicao invalido.",
    ),
    ResetTokenOutcome.EXPIRED: (
        PASSWORD_RESET_TOKEN_EXPIRED_CODE,
        "O token de redefinicao expirou.",
    ),
    ResetTokenOutcome.ALREADY_USED: (
        PASSWORD_RESET_TOKEN_ALREADY_USED_CODE,
        "Este token de redefinicao ja foi utilizado.",
    ),
}
AUTH_RATE_LIMIT_EXCEEDED_CODE = "AUTH_RATE_LIMIT_EXCEEDED"
AUTH_RATE_LIMIT_EXCEEDED_MESSAGE = "Muitas tentativas. Tente novamente mais tarde."
AUTH_TEMPORARY_PASSWORD_EXPIRED_CODE = "AUTH_TEMPORARY_PASSWORD_EXPIRED"
AUTH_TEMPORARY_PASSWORD_EXPIRED_MESSAGE = (
    "Sua senha temporaria venceu. Peca um novo convite ao seu gestor ou a quem cuidou "
    "da sua contratacao."
)


# Convidado: entra com a senha temporaria e a troca por `changePassword` (ADR-026).
_INVITED_STATUS = "invited"


def _can_reset_password(user: User) -> bool:
    """So quem pode iniciar sessao redefine, menos o convidado ainda sem senha definitiva.

    Sem ela, a situacao separa o convidado, que entra com a temporaria, do reativado, que
    redefine quando a temporaria vence (ADR-056, item 5). O convidado que ja trocou a senha
    continua `invited` ate a primeira leitura do proprio perfil, e redefine (SPEC-016, D5).
    O convite expirado nao inicia sessao (RN-AUTH-01) e nao redefine, com ou sem senha.
    """

    awaits_first_password = (
        user.directory_status == _INVITED_STATUS and user.password_hash is None
    )

    return user.status == UserStatus.ACTIVE and not awaits_first_password


class UserRepository(Protocol):
    """Contrato minimo esperado de uma dependencia que busca e persiste usuarios.

    `correlation_id` so acompanha a consulta ao Servico de Usuarios (TASK-AUTH-038);
    nao decide nada, e o repositorio em memoria o ignora.
    """

    def get_by_email(self, email: str, *, correlation_id: str | None = None) -> User | None: ...

    def get_by_id(self, user_id: str, *, correlation_id: str | None = None) -> User | None: ...

    def save(self, user: User) -> None: ...


class RolesResolver(Protocol):
    """Fonte dos perfis do usuario para o access token (TASK-AUTH-018, ADR-007).

    Lanca AuthorizationUnavailableError quando a fonte ou o cache nao respondem, e
    UserNotAuthorizableError quando o usuario nao existe ou nao tem acesso.
    """

    def resolve(self, user_id: str, *, correlation_id: str | None = None) -> UserAuthorization: ...


class TokenService(Protocol):
    """Contrato minimo esperado de uma dependencia que emite e valida tokens."""

    def generate_access_token(
        self,
        user: User,
        session_id: str | None = None,
        issued_at: datetime | None = None,
    ) -> str: ...

    def generate_refresh_token(
        self,
        user: User,
        session_id: str | None = None,
        issued_at: datetime | None = None,
        persist: bool = True,
    ) -> str: ...

    def validate_refresh_token(
        self,
        refresh_token: str,
        user_id: str | None = None,
        session_id: str | None = None,
        current_time: datetime | None = None,
    ) -> User | None: ...

    def validate_access_token(
        self,
        access_token: str,
        user_id: str | None = None,
        session_id: str | None = None,
        current_time: datetime | None = None,
    ) -> dict[str, Any] | None: ...

    def decode_refresh_token_payload(
        self,
        refresh_token: str,
        current_time: datetime | None = None,
    ) -> dict[str, Any] | None: ...

    def hash_refresh_token(self, refresh_token: str) -> str: ...


@dataclass(frozen=True, slots=True)
class AuthenticatedContext:
    """Contexto autenticado derivado de um access token e sessao ativa."""

    user_id: str
    session_id: str
    roles: tuple[str, ...]
    session: Session
    claims: dict[str, Any]
    authenticated_at: datetime
    session_inactivity_timeout_seconds: int
    session_absolute_timeout_seconds: int


@dataclass(frozen=True, slots=True)
class CurrentUser:
    """Usuario autenticado devolvido por `GET /auth/me`, igual ao do login (ADR-013)."""

    user_id: str
    email: str
    roles: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class RevocationResult:
    """Resultado de uma revogacao de sessao, dispositivo ou usuario (TASK-AUTH-016)."""

    found: bool
    sessions_revoked: int = 0
    refresh_tokens_revoked: int = 0


@dataclass(frozen=True, slots=True)
class LoginLockoutNotice:
    """Pedido de e-mail de aviso do bloqueio, enviado pela rota depois da resposta (R7)."""

    email: str
    blocked_until: datetime


@dataclass(frozen=True, slots=True)
class LoginOutcome:
    """Resposta do login e o que a rota faz alem dela (SPEC-003).

    Com `retry_after_seconds`, a tentativa foi recusada pelo bloqueio: a rota responde 429
    com `Retry-After` (R4). Com `lockout_notice`, a rota agenda o e-mail de aviso.
    """

    response: SuccessResponse | ErrorResponse
    retry_after_seconds: int | None = None
    lockout_notice: LoginLockoutNotice | None = None


@dataclass(slots=True)
class _LoginTrace:
    """O usuario encontrado pelo e-mail, para o bloqueio saber se a identidade existe."""

    user: User | None = None


class AuthService:
    """Orquestra os fluxos de login e refresh do modulo de autenticacao."""

    def __init__(
        self,
        user_repository: UserRepository,
        password_service: PasswordService,
        token_service: TokenService,
        access_token_expires_in: int | None = None,
        settings: AuthSettings | None = None,
        session_repository: SessionRepository | None = None,
        refresh_token_repository: RefreshTokenRepository | None = None,
        device_repository: DeviceRepository | None = None,
        password_reset_request_repository: PasswordResetRequestRepository | None = None,
        password_reset_email_sender: PasswordResetEmailSender | None = None,
        audit_repository: AuditRepository | None = None,
        clock: Callable[[], datetime] | None = None,
        session_refresh_unit: SessionRefreshUnit | None = None,
        roles_resolver: RolesResolver | None = None,
        temporary_password_repository: TemporaryPasswordRepository | None = None,
        password_code_failure_counter: PasswordCodeFailureCounter | None = None,
        login_lockout: LoginLockout | None = None,
        login_lockout_email_sender: LoginLockoutEmailSender | None = None,
    ) -> None:
        auth_settings = settings or load_auth_settings()

        if (
            session_repository is not None
            and refresh_token_repository is not None
            and session_refresh_unit is None
        ):
            raise ValueError(
                "session_refresh_unit e obrigatorio quando ha repositorios de sessao e de "
                "refresh token: o refresh exige uma unica unidade transacional."
            )

        self._user_repository = user_repository
        self._password_service = password_service
        self._token_service = token_service
        self._access_token_expires_in = access_token_expires_in or auth_settings.access_token_ttl_seconds
        self._refresh_token_expires_in = auth_settings.refresh_token_ttl_seconds
        self._session_inactivity_timeout_seconds = auth_settings.session_inactivity_timeout_seconds
        self._session_absolute_timeout_seconds = auth_settings.session_absolute_timeout_seconds
        self._password_reset_code_ttl_seconds = auth_settings.password_reset_code_ttl_seconds
        self._password_reset_token_ttl_seconds = auth_settings.password_reset_token_ttl_seconds
        self._password_reset_pepper = auth_settings.password_reset_pepper.encode("utf-8")
        self._session_repository = session_repository
        self._refresh_token_repository = refresh_token_repository
        self._device_repository = device_repository
        self._password_reset_request_repository = password_reset_request_repository
        self._password_reset_email_sender = password_reset_email_sender
        self._audit_repository = audit_repository
        self._session_refresh_unit = session_refresh_unit
        # Sem resolvedor, os perfis vem da credencial local; o servico HTTP sempre o recebe.
        self._roles_resolver = roles_resolver
        # Sem repositorio, o login so aceita a senha definitiva (TASK-AUTH-037).
        self._temporary_password_repository = temporary_password_repository
        # Sem contador, codigo errado so responde INVALID; o servico HTTP sempre o recebe.
        self._password_code_failure_counter = password_code_failure_counter
        # Sem bloqueio, o login nao conta tentativas (SPEC-003); o servico HTTP sempre o recebe.
        self._login_lockout = login_lockout
        self._login_lockout_email_sender = login_lockout_email_sender
        self._clock = clock or (lambda: datetime.now(UTC))

    def request_password_reset(
        self,
        email: str,
        *,
        correlation_id: str | None = None,
    ) -> SuccessResponse:
        """Envia um codigo de seis digitos sem revelar se o e-mail existe (ADR-014).

        O intervalo de reenvio e aplicado na rota. As solicitacoes anteriores so sao
        revogadas depois que o novo codigo sai: se o e-mail falhar, o codigo anterior
        continua valendo. O contador de codigos errados do e-mail recomeca em qualquer
        pedido aceito, exista a conta ou nao.
        """

        normalized_email = email.strip().lower()

        if not normalized_email:
            self._record_audit_event(
                AuditEventType.PASSWORD_RESET_REQUEST_DENIED,
                correlation_id=correlation_id,
                reason="invalid_email",
                success=False,
            )
            return self._build_password_forgot_response()

        if self._password_code_failure_counter is not None:
            self._password_code_failure_counter.reset(self._email_key(normalized_email))

        self._record_audit_event(
            AuditEventType.PASSWORD_RESET_REQUESTED,
            correlation_id=correlation_id,
            reason="password_reset_requested",
            success=True,
        )

        user = self._user_repository.get_by_email(normalized_email, correlation_id=correlation_id)

        if user is None or not _can_reset_password(user):
            self._record_audit_event(
                AuditEventType.PASSWORD_RESET_REQUEST_DENIED,
                correlation_id=correlation_id,
                user_id=user.user_id if user is not None else None,
                reason="user_not_eligible",
                success=False,
            )
            return self._build_password_forgot_response()

        if (
            self._password_reset_request_repository is None
            or self._password_reset_email_sender is None
        ):
            self._record_audit_event(
                AuditEventType.PASSWORD_RESET_REQUEST_DENIED,
                correlation_id=correlation_id,
                user_id=user.user_id,
                reason="password_reset_not_available",
                success=False,
            )
            return self._build_password_forgot_response()

        now = self._clock()
        code = self._generate_password_reset_code()
        reset_request = PasswordResetRequest.create(
            request_id=str(uuid4()),
            user_id=user.user_id,
            code_hash=self._hash_password_reset_code(user.user_id, code),
            requested_at=now,
            code_ttl_seconds=self._password_reset_code_ttl_seconds,
        )
        self._password_reset_request_repository.add(reset_request)

        try:
            self._password_reset_email_sender.send_password_reset_code(
                email=user.email,
                code=code,
                expires_at=reset_request.code_expires_at,
            )
        # Qualquer falha no envio revoga o codigo emitido, sem expor o erro ao cliente.
        except Exception:  # noqa: BLE001
            self._password_reset_request_repository.revoke(
                reset_request.request_id,
                revoked_at=now,
                reason=EMAIL_SEND_FAILED_REASON,
            )
            self._record_audit_event(
                AuditEventType.PASSWORD_RESET_REQUEST_DENIED,
                correlation_id=correlation_id,
                user_id=user.user_id,
                resource_id=reset_request.request_id,
                reason=EMAIL_SEND_FAILED_REASON,
                success=False,
                metadata={"resetRequestId": reset_request.request_id},
            )
            return self._build_password_forgot_response()

        revoked_previous = self._password_reset_request_repository.revoke_previous(
            reset_request,
            revoked_at=now,
            reason="new_password_reset_requested",
        )
        self._record_audit_event(
            AuditEventType.PASSWORD_RESET_TOKEN_CREATED,
            correlation_id=correlation_id,
            user_id=user.user_id,
            resource_id=reset_request.request_id,
            reason="password_reset_code_sent",
            success=True,
            metadata={
                "resetRequestId": reset_request.request_id,
                "revokedPreviousResetRequests": revoked_previous,
            },
        )

        return self._build_password_forgot_response()

    def verify_password_code(
        self,
        email: str,
        code: str,
        *,
        correlation_id: str | None = None,
    ) -> SuccessResponse | ErrorResponse:
        """Valida o codigo e emite o `resetToken` de uso unico (ADR-014, TASK-AUTH-027).

        E-mail desconhecido, conta inapta e codigo errado respondem igual,
        `PASSWORD_CODE_INVALID`. Os erros contam no contador do e-mail, exista a conta
        ou nao, e a partir do quinto a resposta passa a `PASSWORD_CODE_ATTEMPTS_EXCEEDED`
        ate o proximo pedido: a sexta tentativa nao revela se a conta existe
        (`RNF-SEG-07`).
        """

        normalized_email = email.strip().lower()
        email_key = self._email_key(normalized_email)

        if self._password_reset_request_repository is None:
            return self._deny_password_code(
                CodeVerificationOutcome.INVALID,
                reason="password_reset_not_available",
                correlation_id=correlation_id,
            )

        if (
            self._password_code_failure_counter is not None
            and self._password_code_failure_counter.failures(email_key) >= CODE_MAX_ATTEMPTS
        ):
            return self._deny_password_code(
                CodeVerificationOutcome.ATTEMPTS_EXCEEDED,
                reason="code_attempts_exceeded",
                correlation_id=correlation_id,
            )

        user = self._user_repository.get_by_email(normalized_email, correlation_id=correlation_id)

        if user is None or not _can_reset_password(user):
            self._record_password_code_failure(email_key)
            return self._deny_password_code(
                CodeVerificationOutcome.INVALID,
                reason="user_not_eligible",
                correlation_id=correlation_id,
                user_id=user.user_id if user is not None else None,
            )

        now = self._clock()
        reset_token = secrets.token_urlsafe(32)
        verification = self._password_reset_request_repository.verify_code(
            user.user_id,
            self._hash_password_reset_code(user.user_id, code),
            current_time=now,
            reset_token_hash=self._hash_password_reset_token(reset_token),
            reset_token_ttl_seconds=self._password_reset_token_ttl_seconds,
        )
        request_id = verification.request.request_id if verification.request is not None else None

        if verification.outcome != CodeVerificationOutcome.VERIFIED:
            if verification.outcome == CodeVerificationOutcome.INVALID:
                self._record_password_code_failure(email_key)

            return self._deny_password_code(
                verification.outcome,
                reason=f"code_{verification.outcome.value.lower()}",
                correlation_id=correlation_id,
                user_id=user.user_id,
                request_id=request_id,
            )

        self._record_audit_event(
            AuditEventType.PASSWORD_RESET_CODE_VERIFIED,
            correlation_id=correlation_id,
            user_id=user.user_id,
            resource_id=request_id,
            reason="password_reset_code_verified",
            success=True,
            metadata={"resetRequestId": request_id},
        )

        return build_success_response(
            {
                "reset_token": reset_token,
                "expires_in": self._password_reset_token_ttl_seconds,
            }
        )

    def confirm_password_reset(
        self,
        reset_token: str,
        new_password: str,
        *,
        correlation_id: str | None = None,
    ) -> SuccessResponse | ErrorResponse:
        """Troca a senha com o `resetToken` e revoga todas as sessoes e refresh tokens.

        O usuario e consultado antes do consumo: se o Servico de Usuarios falhar, o
        `resetToken` continua valido. O consumo e atomico, para que dois usos
        simultaneos nao troquem a senha duas vezes (`RN-AUTH-11`).
        """

        validate_new_password(new_password)

        if self._password_reset_request_repository is None:
            return self._deny_password_reset(
                ResetTokenOutcome.INVALID,
                reason="password_reset_not_available",
                correlation_id=correlation_id,
            )

        reset_token_hash = self._hash_password_reset_token(reset_token)
        found = self._password_reset_request_repository.find_by_reset_token(reset_token_hash)

        if found is None:
            return self._deny_password_reset(
                ResetTokenOutcome.INVALID,
                reason="reset_token_invalid",
                correlation_id=correlation_id,
            )

        user = self._user_repository.get_by_id(found.user_id, correlation_id=correlation_id)

        if user is None or not _can_reset_password(user):
            return self._deny_password_reset(
                ResetTokenOutcome.INVALID,
                reason="user_not_eligible",
                correlation_id=correlation_id,
                user_id=found.user_id,
                request_id=found.request_id,
            )

        now = self._clock()
        consumption = self._password_reset_request_repository.consume_reset_token(
            reset_token_hash,
            current_time=now,
        )
        reset_request = consumption.request

        if consumption.outcome != ResetTokenOutcome.ACCEPTED or reset_request is None:
            return self._deny_password_reset(
                consumption.outcome,
                reason=f"reset_token_{consumption.outcome.value.lower()}",
                correlation_id=correlation_id,
                user_id=found.user_id,
                request_id=found.request_id,
            )

        new_password_hash = self._password_service.hash_password(new_password)
        # Antes de gravar a nova: se algo falhar no meio, nenhuma senha antiga continua valendo.
        # Sem a temporaria vigente, a troca obrigatoria fica desligada (ADR-056, item 4).
        if self._temporary_password_repository is not None:
            self._temporary_password_repository.invalidate_active(
                user.user_id, now, PASSWORD_RESET_REASON
            )
        updated_user = User(
            user_id=user.user_id,
            email=user.email,
            password_hash=new_password_hash,
            status=user.status,
            roles=user.roles,
        )
        self._user_repository.save(updated_user)

        revoked_reset_requests = self._password_reset_request_repository.revoke_active_by_user(
            user.user_id,
            revoked_at=now,
            reason="password_reset_completed",
        )

        revocation = self.revoke_user(
            user.user_id,
            reason="password_reset",
            correlation_id=correlation_id,
        )

        self._record_audit_event(
            AuditEventType.PASSWORD_RESET_SUCCEEDED,
            correlation_id=correlation_id,
            user_id=user.user_id,
            resource_id=reset_request.request_id,
            reason="password_reset_completed",
            success=True,
            metadata={
                "resetRequestId": reset_request.request_id,
                "sessionsRevoked": revocation.sessions_revoked,
                "refreshTokensRevoked": revocation.refresh_tokens_revoked,
                "resetRequestsRevoked": revoked_reset_requests,
            },
        )

        self._clear_login_lockout(user, correlation_id=correlation_id)

        return build_success_response({"message": AUTH_PASSWORD_RESET_MESSAGE})

    def _clear_login_lockout(self, user: User, *, correlation_id: str | None) -> None:
        """A redefinicao concluida encerra o bloqueio na hora (FR-015, R5).

        A senha ja foi trocada: uma falha do armazenamento vira log, e a resposta de
        sucesso se mantem.
        """

        if self._login_lockout is None or not user.email:
            return

        try:
            had_block = self._login_lockout.clear(email_fingerprint(user.email))
        except LoginLockoutUnavailableError as exc:
            logger.warning(
                "Falha ao encerrar o bloqueio do login na redefinicao de senha.",
                extra={"user_id": user.user_id, "error_type": type(exc).__name__},
            )
            return

        if had_block:
            self._record_login_unblocked(
                user.user_id,
                reason=LOGIN_UNBLOCKED_REASON_PASSWORD_RESET,
                blocked_until=None,
                correlation_id=correlation_id,
            )

    def revoke_session(
        self,
        session_id: str,
        *,
        reason: str,
        correlation_id: str | None = None,
    ) -> RevocationResult:
        """Revoga uma sessao ativa e os refresh tokens dela (TASK-AUTH-016, ADR-005)."""

        if self._session_repository is None or self._refresh_token_repository is None:
            return RevocationResult(found=False)

        now = self._clock()
        session = self._session_repository.get_by_id(session_id)

        if session is None:
            return RevocationResult(found=False)

        sessions_revoked = 0
        if session.status == SessionStatus.ACTIVE and self._session_repository.revoke(session_id, reason):
            sessions_revoked = 1

        refresh_tokens_revoked = self._refresh_token_repository.revoke_all_by_session(
            session_id,
            now,
            reason,
        )
        self._record_audit_event(
            AuditEventType.SESSION_REVOKED,
            correlation_id=correlation_id,
            user_id=session.user_id,
            session_id=session_id,
            reason=reason,
            success=True,
            metadata={"revokedRefreshTokens": refresh_tokens_revoked},
        )

        return RevocationResult(
            found=True,
            sessions_revoked=sessions_revoked,
            refresh_tokens_revoked=refresh_tokens_revoked,
        )

    def revoke_device(
        self,
        user_id: str,
        device_identifier: str,
        *,
        reason: str,
        correlation_id: str | None = None,
    ) -> RevocationResult:
        """Revoga um dispositivo, suas sessoes e seus refresh tokens (TASK-AUTH-016).

        Os demais dispositivos do usuario nao sao afetados. Pelo ADR-005, o dispositivo
        so volta a renovar depois de um novo login com senha.
        """

        if (
            self._device_repository is None
            or self._session_repository is None
            or self._refresh_token_repository is None
        ):
            return RevocationResult(found=False)

        device = self._device_repository.get_by_user_and_identifier(user_id, device_identifier)

        if device is None:
            return RevocationResult(found=False)

        now = self._clock()
        device.revoke(at=now, reason=reason)
        self._device_repository.save(device)
        sessions_revoked = self._session_repository.revoke_active_by_device(
            device.device_id,
            now,
            reason,
        )
        refresh_tokens_revoked = self._refresh_token_repository.revoke_active_by_device(
            device.device_id,
            now,
            reason,
        )
        self._record_audit_event(
            AuditEventType.DEVICE_REVOKED,
            correlation_id=correlation_id,
            user_id=user_id,
            # O identificador interno do dispositivo, nunca o `deviceIdentifier` do cliente.
            resource_id=device.device_id,
            reason=reason,
            success=True,
            metadata={
                "deviceId": device.device_id,
                "sessionsRevoked": sessions_revoked,
                "refreshTokensRevoked": refresh_tokens_revoked,
            },
        )

        return RevocationResult(
            found=True,
            sessions_revoked=sessions_revoked,
            refresh_tokens_revoked=refresh_tokens_revoked,
        )

    def revoke_user_on_inactivation(
        self,
        user_id: str,
        *,
        idempotency_key: str,
        correlation_id: str | None = None,
    ) -> RevocationResult:
        """Revogacao interna pedida pelo Servico de Usuarios na inativacao (TASK-AUTH-031, ADR-025).

        Idempotente: repetir com a mesma chave, inclusive depois de um timeout, mantem o
        usuario sem sessoes ativas. A chave vai so para a auditoria. A falha e auditada e
        sobe como excecao, para nunca ser confirmada como revogacao concluida.
        """

        request_metadata = {"idempotencyKey": idempotency_key, "requestedBy": "usuarios"}

        try:
            return self.revoke_user(
                user_id,
                reason="user_inactivated",
                audit_metadata=request_metadata,
                correlation_id=correlation_id,
            )
        except Exception:
            logger.warning("Falha ao revogar as sessoes do usuario na inativacao.", exc_info=True)
            self._record_audit_event(
                AuditEventType.USER_SESSIONS_REVOKED,
                correlation_id=correlation_id,
                user_id=user_id,
                reason="user_inactivated",
                success=False,
                metadata=request_metadata,
            )
            raise

    def revoke_user(
        self,
        user_id: str,
        *,
        reason: str,
        audit_metadata: dict[str, Any] | None = None,
        correlation_id: str | None = None,
    ) -> RevocationResult:
        """Revoga todas as sessoes e refresh tokens ativos do usuario (TASK-AUTH-016).

        Usado pela redefinicao de senha e pela inativacao (TASK-AUTH-031). Com a unidade
        transacional, sessoes e refresh tokens sao revogados juntos, sem renovacao
        concorrente no meio. Uma falha de persistencia sobe como excecao.
        """

        sessions_revoked = 0
        refresh_tokens_revoked = 0

        if self._session_refresh_unit is not None:
            outcome = self._session_refresh_unit.revoke_user(user_id, reason)
            sessions_revoked = outcome.sessions_revoked
            refresh_tokens_revoked = outcome.refresh_tokens_revoked
        else:
            now = self._clock()

            if self._session_repository is not None:
                sessions_revoked = self._session_repository.revoke_active_by_user(user_id, now, reason)

            if self._refresh_token_repository is not None:
                refresh_tokens_revoked = self._refresh_token_repository.revoke_active_by_user(
                    user_id,
                    now,
                    reason,
                )

        self._record_audit_event(
            AuditEventType.USER_SESSIONS_REVOKED,
            correlation_id=correlation_id,
            user_id=user_id,
            reason=reason,
            success=True,
            metadata={
                **(audit_metadata or {}),
                "sessionsRevoked": sessions_revoked,
                "refreshTokensRevoked": refresh_tokens_revoked,
            },
        )

        return RevocationResult(
            found=True,
            sessions_revoked=sessions_revoked,
            refresh_tokens_revoked=refresh_tokens_revoked,
        )

    def login(
        self,
        email: str,
        password: str,
        device_identifier: str | None = None,
        *,
        correlation_id: str | None = None,
    ) -> SuccessResponse | ErrorResponse:
        """Executa o login preservando resposta neutra em falhas.

        O identificador de dispositivo e obrigatorio no contrato HTTP (TASK-AUTH-016);
        quando ha repositorio de dispositivos, a sessao e o refresh token emitidos
        ficam vinculados ao dispositivo informado. A rota usa `login_with_lockout`, que
        devolve tambem o `Retry-After` e o pedido de aviso do bloqueio.
        """

        return self.login_with_lockout(
            email,
            password,
            device_identifier,
            correlation_id=correlation_id,
        ).response

    def login_with_lockout(
        self,
        email: str,
        password: str,
        device_identifier: str | None = None,
        *,
        correlation_id: str | None = None,
    ) -> LoginOutcome:
        """Login com o bloqueio por identidade, na ordem do plan.md da SPEC-003.

        A tentativa e reservada antes da credencial (R2): com bloqueio, ou com a contagem
        no limite, a senha nem e conferida (FR-003). `LoginLockoutUnavailableError` da
        reserva sobe ate a rota, que responde 503 (FR-006).
        """

        normalized_email = email.strip().lower()
        trace = _LoginTrace()

        if self._login_lockout is None or not normalized_email:
            return LoginOutcome(
                self._attempt_login(
                    normalized_email,
                    password,
                    device_identifier,
                    trace,
                    correlation_id=correlation_id,
                )
            )

        fp = email_fingerprint(normalized_email)
        reservation = self._login_lockout.reserve(fp)

        if reservation.pending_unlock is not None:
            self._record_login_unblocked(
                reservation.pending_unlock.user_id,
                reason=LOGIN_UNBLOCKED_REASON_EXPIRED,
                blocked_until=reservation.pending_unlock.blocked_until,
                correlation_id=correlation_id,
            )

        if not reservation.allowed:
            # A tentativa recusada pelo bloqueio tambem e `loginFailed` (RN-AUTH-16, R4).
            self._record_audit_event(
                AuditEventType.LOGIN_FAILED,
                correlation_id=correlation_id,
                reason=LOGIN_FAILED_REASON_BLOCKED,
                success=False,
            )
            return LoginOutcome(
                build_error_response(
                    code=AUTH_RATE_LIMIT_EXCEEDED_CODE,
                    message=AUTH_RATE_LIMIT_EXCEEDED_MESSAGE,
                ),
                retry_after_seconds=reservation.retry_after_seconds,
            )

        try:
            response = self._attempt_login(
                normalized_email,
                password,
                device_identifier,
                trace,
                correlation_id=correlation_id,
            )
        except Exception:
            # Servico de Usuarios ou perfis indisponiveis: a credencial nao foi recusada (R2).
            self._run_lockout_step(self._login_lockout.release, fp)
            raise

        if response["success"]:
            self._run_lockout_step(self._login_lockout.register_success, fp)
            return LoginOutcome(response)

        # So a recusa da credencial conta (R3); a senha temporaria vencida devolve a vaga.
        if response["error"]["code"] != AUTH_LOGIN_FAILED_CODE:
            self._run_lockout_step(self._login_lockout.release, fp)
            return LoginOutcome(response)

        return self._register_login_failure(
            fp, trace.user, response, correlation_id=correlation_id
        )

    def deliver_login_lockout_notice(self, notice: LoginLockoutNotice) -> None:
        """Envia o aviso do bloqueio; roda depois da resposta, e a falha so vira log (R7)."""

        if self._login_lockout_email_sender is None:
            return

        try:
            self._login_lockout_email_sender.send_login_lockout_notice(
                email=notice.email,
                blocked_until=notice.blocked_until,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Falha ao enviar o e-mail de aviso do bloqueio do login.",
                extra={"error_type": type(exc).__name__},
            )

    def _register_login_failure(
        self,
        fp: str,
        user: User | None,
        response: ErrorResponse,
        *,
        correlation_id: str | None,
    ) -> LoginOutcome:
        """Conta a falha; na que bloqueia, audita, toma a trava e pede o aviso (R7)."""

        if self._login_lockout is None:
            return LoginOutcome(response)

        user_id = user.user_id if user is not None else None

        try:
            failure = self._login_lockout.register_failure(fp, user_id)
        except LoginLockoutUnavailableError as exc:
            # A vaga ja foi contada na reserva: sem o bloqueio gravado, a contagem no
            # limite recusa as proximas tentativas ate expirar (R2).
            self._log_lockout_step_failure(exc)
            return LoginOutcome(response)

        if not failure.blocked or failure.blocked_until is None:
            return LoginOutcome(response)

        self._record_audit_event(
            AuditEventType.LOGIN_BLOCKED,
            correlation_id=correlation_id,
            user_id=user_id,
            reason=LOGIN_BLOCKED_REASON_INVALID_ATTEMPTS,
            # A acao auditada e o bloqueio, que foi aplicado; a tentativa ja e `loginFailed`.
            success=True,
            metadata={
                LOGIN_LOCKOUT_BLOCKED_UNTIL_METADATA_KEY: failure.blocked_until.isoformat(),
            },
        )

        try:
            claimed = self._login_lockout.claim_notice(fp)
        except LoginLockoutUnavailableError as exc:
            self._log_lockout_step_failure(exc)
            return LoginOutcome(response)

        # A trava e tomada para conta existente ou nao; o aviso so vai a quem pode entrar
        # (RN-AUTH-01: ativo, convidado ou cadastro pendente, mapeados para ACTIVE).
        if (
            not claimed
            or user is None
            or user.status != UserStatus.ACTIVE
            or self._login_lockout_email_sender is None
        ):
            return LoginOutcome(response)

        return LoginOutcome(
            response,
            lockout_notice=LoginLockoutNotice(
                email=user.email, blocked_until=failure.blocked_until
            ),
        )

    def _record_login_unblocked(
        self,
        user_id: str | None,
        *,
        reason: str,
        blocked_until: datetime | None,
        correlation_id: str | None,
    ) -> None:
        metadata = (
            {LOGIN_LOCKOUT_BLOCKED_UNTIL_METADATA_KEY: blocked_until.isoformat()}
            if blocked_until is not None
            else None
        )
        self._record_audit_event(
            AuditEventType.LOGIN_UNBLOCKED,
            correlation_id=correlation_id,
            user_id=user_id,
            reason=reason,
            success=True,
            metadata=metadata,
        )

    def _run_lockout_step(self, step: Callable[[str], None], fp: str) -> None:
        """Passos depois da credencial: a falha vira log e a resposta se mantem."""

        try:
            step(fp)
        except LoginLockoutUnavailableError as exc:
            self._log_lockout_step_failure(exc)

    @staticmethod
    def _log_lockout_step_failure(exc: Exception) -> None:
        logger.warning(
            "Falha no armazenamento do bloqueio do login depois da credencial.",
            extra={"error_type": type(exc).__name__},
        )

    def _attempt_login(
        self,
        normalized_email: str,
        password: str,
        device_identifier: str | None,
        trace: _LoginTrace,
        *,
        correlation_id: str | None,
    ) -> SuccessResponse | ErrorResponse:
        """Fluxo do login anterior a SPEC-003, sem o bloqueio."""

        if not normalized_email:
            return self._deny_login(correlation_id=correlation_id)

        if not password or password.isspace():
            return self._deny_login(correlation_id=correlation_id)

        user = self._user_repository.get_by_email(
            normalized_email, correlation_id=correlation_id
        )
        trace.user = user

        if user is None:
            return self._deny_login(correlation_id=correlation_id)

        if user.status != UserStatus.ACTIVE:
            # Convite expirado nao inicia sessao (RN-AUTH-01), mas a senha temporaria correta
            # e vencida ainda recebe a resposta propria, para orientar o reenvio (RN-AUTH-39).
            # O Servico de Usuarios passa o convite a `invitation_expired` quando o
            # `expiresAt` passa, entao sem isto a resposta nunca chegaria ao convidado.
            if self._is_expired_temporary_password(user.user_id, password):
                return self._deny_expired_temporary_password(
                    user.user_id,
                    correlation_id=correlation_id,
                )

            return self._deny_login(correlation_id=correlation_id)

        # Login com a senha temporaria abre sessao restrita (ADR-026, alternativa (a) da
        # TASK-AUTH-036): `passwordChangeRequired: true` ate a troca.
        password_change_required = False

        if not self._password_service.verify_password(password, user.password_hash):
            temporary_password = self._matching_temporary_password(user.user_id, password)

            if temporary_password is None:
                return self._deny_login(correlation_id=correlation_id)

            if temporary_password.is_expired(self._clock()):
                return self._deny_expired_temporary_password(
                    user.user_id,
                    correlation_id=correlation_id,
                )

            password_change_required = True

        # Antes de resolver os perfis, para gravar a credencial como ela esta guardada.
        # A senha temporaria nunca substitui o hash da senha definitiva (ADR-026).
        if not password_change_required:
            user = self._rehash_outdated_password(user, password)

        user = self._with_current_roles(user, correlation_id=correlation_id)

        if user is None:
            return self._deny_login(correlation_id=correlation_id)

        if self._session_repository is not None and self._refresh_token_repository is not None:
            return self._login_with_session(
                user,
                device_identifier,
                password_change_required=password_change_required,
                correlation_id=correlation_id,
            )

        # Sem sessao nao ha onde marcar a restricao: a senha temporaria nao emite token livre.
        if password_change_required:
            return self._deny_login(correlation_id=correlation_id)

        response = self._build_success_token_response(user)
        self._record_audit_event(
            AuditEventType.LOGIN_SUCCEEDED,
            correlation_id=correlation_id,
            user_id=user.user_id,
            success=True,
        )

        return response

    def _rehash_outdated_password(self, user: User, password: str) -> User:
        """Regrava em custo 12 o hash com custo defasado, apos a senha conferir (ADR-006).

        A regravacao e transparente ao usuario (TASK-AUTH-017): se a gravacao falhar, o
        login segue com o hash antigo e a proxima entrada tenta de novo. O log leva so o
        tipo do erro, porque a mensagem do banco pode conter o hash gravado.
        """

        if not user.password_hash or not PasswordService.needs_rehash(user.password_hash):
            return user

        rehashed_user = replace(
            user,
            password_hash=self._password_service.hash_password(password),
        )

        try:
            self._user_repository.save(rehashed_user)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Falha ao regravar o hash da senha com o custo vigente; login mantido.",
                extra={"user_id": user.user_id, "error_type": type(exc).__name__},
            )
            return user

        return rehashed_user

    def refresh(
        self,
        refresh_token: str,
        *,
        correlation_id: str | None = None,
    ) -> SuccessResponse | ErrorResponse:
        """Renova os tokens a partir de um refresh token valido."""

        normalized_refresh_token = refresh_token.strip()

        if not normalized_refresh_token:
            return self._deny_refresh("invalid_refresh_token", correlation_id=correlation_id)

        if self._session_repository is not None and self._refresh_token_repository is not None:
            return self._refresh_with_rotation(normalized_refresh_token, correlation_id=correlation_id)

        try:
            user = self._token_service.validate_refresh_token(normalized_refresh_token)
        except ValueError:
            return self._deny_refresh("invalid_refresh_token", correlation_id=correlation_id)

        if user is None:
            return self._deny_refresh("invalid_refresh_token", correlation_id=correlation_id)

        if not self._current_status_allows_session(user.user_id, correlation_id=correlation_id):
            return self._deny_refresh(
                "inactive_user",
                correlation_id=correlation_id,
                user_id=user.user_id,
            )

        current_user = self._with_current_roles(user, correlation_id=correlation_id)

        if current_user is None:
            return self._deny_refresh(
                "user_not_authorizable",
                correlation_id=correlation_id,
                user_id=user.user_id,
            )

        user = current_user
        response = self._build_success_token_response(user)
        self._record_audit_event(
            AuditEventType.TOKEN_REFRESH_SUCCEEDED,
            correlation_id=correlation_id,
            user_id=user.user_id,
            success=True,
        )

        return response

    def get_authenticated_context(
        self,
        access_token: str,
        *,
        correlation_id: str | None = None,
    ) -> AuthenticatedContext | None:
        """Valida access token e sessao vinculada sem renovar tokens ou sessao.

        `correlation_id` so acompanha o evento da sessao que expira nesta leitura.
        """

        if self._session_repository is None:
            return None

        normalized_access_token = access_token.strip()

        if not normalized_access_token:
            return None

        now = self._clock()

        try:
            payload = self._token_service.validate_access_token(
                normalized_access_token,
                current_time=now,
            )
        except ValueError:
            return None

        if payload is None:
            return None

        # Claims do ADR-005: o usuario vem em `sub` e a sessao em `sessionId` (TASK-AUTH-014).
        user_id = payload.get("sub")
        session_id = payload.get("sessionId")

        if not isinstance(user_id, str) or not user_id.strip():
            return None

        if not isinstance(session_id, str) or not session_id.strip():
            return None

        normalized_user_id = user_id.strip()
        normalized_session_id = session_id.strip()
        session = self._session_repository.get_by_id(normalized_session_id)

        if session is None:
            return None

        if session.user_id != normalized_user_id:
            return None

        outcome, session = self._classify_session(session, now, correlation_id=correlation_id)

        if outcome != "valid":
            return None

        # A atividade e gravada depois da resposta, porque depende do status final.
        return AuthenticatedContext(
            user_id=normalized_user_id,
            session_id=normalized_session_id,
            roles=self._read_roles_from_access_payload(payload),
            session=session,
            claims=dict(payload),
            authenticated_at=now,
            session_inactivity_timeout_seconds=self._session_inactivity_timeout_seconds,
            session_absolute_timeout_seconds=self._session_absolute_timeout_seconds,
        )

    def get_current_user(
        self,
        auth_context: AuthenticatedContext,
        *,
        correlation_id: str | None = None,
    ) -> CurrentUser | None:
        """`getCurrentUser`: o mesmo objeto `User` do login (ADR-013, TASK-AUTH-026).

        `roles` vem do access token, sem consulta por requisicao (ADR-013). O e-mail pertence
        ao Servico de Usuarios e e lido em `getUserIdentity` a cada chamada, sem cache
        (ADR-025); sem resposta, UserDirectoryUnavailableError sobe ate a rota, que responde
        HTTP 503. Devolve None quando o token nao traz perfil valido ou o usuario nao existe
        mais ou nao tem situacao que permita sessao: a credencial deixa de valer.
        """

        roles = normalize_role_codes(auth_context.roles)

        if not roles:
            return None

        user = self._user_repository.get_by_id(auth_context.user_id, correlation_id=correlation_id)

        if user is None or user.status != UserStatus.ACTIVE:
            return None

        return CurrentUser(user_id=user.user_id, email=user.email, roles=roles)

    def record_authenticated_activity(self, session_id: str) -> bool:
        """Registra a atividade; roda depois da resposta, entao uma falha so vai para o log."""

        if self._session_repository is None or not session_id:
            return False

        try:
            return self._session_repository.update_last_activity(session_id, self._clock())
        except Exception:
            logger.warning("Falha ao registrar a atividade da sessao.", exc_info=True)
            return False

    def record_access_token_validation_failure(
        self,
        reason: str,
        *,
        path: str,
        user_id: str | None = None,
        session_id: str | None = None,
        correlation_id: str | None = None,
    ) -> None:
        """Acesso negado por falha de autenticacao, o 401 de uma rota protegida.

        Distinto da falta de permissao (`RN-AUTH-28`, `RN-AUTH-29`, TASK-AUTH-028). Nunca
        recebe o token. O recurso e a rota, como no org-api.
        """

        self._record_audit_event(
            AuditEventType.ACCESS_TOKEN_VALIDATION_FAILED,
            correlation_id=correlation_id,
            user_id=user_id,
            session_id=session_id,
            resource_id=path,
            reason=reason,
            success=False,
            metadata={"path": path},
        )

    def record_access_forbidden(
        self,
        reason: str,
        *,
        path: str,
        user_id: str | None = None,
        session_id: str | None = None,
        correlation_id: str | None = None,
    ) -> None:
        """Acesso negado a uma sessao autenticada, o 403 de uma rota protegida.

        Hoje so a sessao restrita da senha temporaria (`RN-AUTH-38`, ADR-026). Distinto do
        401 (`RN-AUTH-29`, TASK-AUTH-021); o recurso e a rota, como no 401.
        """

        self._record_audit_event(
            AuditEventType.ACCESS_FORBIDDEN,
            correlation_id=correlation_id,
            user_id=user_id,
            session_id=session_id,
            resource_id=path,
            reason=reason,
            success=False,
            metadata={"path": path},
        )

    def logout(
        self,
        auth_context: AuthenticatedContext,
        *,
        correlation_id: str | None = None,
    ) -> SuccessResponse | ErrorResponse:
        """Revoga a sessao atual e seus refresh tokens ativos."""

        if self._session_repository is None or self._refresh_token_repository is None:
            return self._deny_logout("logout_not_available", correlation_id=correlation_id)

        now = self._clock()
        session = self._session_repository.get_by_id(auth_context.session_id)

        if session is None:
            return self._deny_logout(
                "session_not_found",
                correlation_id=correlation_id,
                user_id=auth_context.user_id,
                session_id=auth_context.session_id,
            )

        if session.user_id != auth_context.user_id:
            return self._deny_logout(
                "session_user_mismatch",
                correlation_id=correlation_id,
                user_id=auth_context.user_id,
                session_id=auth_context.session_id,
            )

        # Encerramento por decisao vem antes do tempo, para nao auditar como expirada uma sessao revogada.
        outcome, session = self._classify_session(session, now, correlation_id=correlation_id)

        if outcome == "denied":
            return self._deny_logout(
                self._session_denial_reason(session),
                correlation_id=correlation_id,
                user_id=session.user_id,
                session_id=session.session_id,
            )

        if outcome == "ended":
            return self._deny_logout(
                "session_expired",
                correlation_id=correlation_id,
                user_id=session.user_id,
                session_id=session.session_id,
            )

        was_logged_out = self._session_repository.mark_logged_out(session.session_id, "logout")

        if not was_logged_out:
            return self._deny_logout(
                "logout_failed",
                correlation_id=correlation_id,
                user_id=session.user_id,
                session_id=session.session_id,
            )

        revoked_refresh_tokens = self._refresh_token_repository.revoke_all_by_session(
            session.session_id,
            now,
            "logout",
        )
        self._record_audit_event(
            AuditEventType.SESSION_LOGGED_OUT,
            correlation_id=correlation_id,
            user_id=session.user_id,
            session_id=session.session_id,
            reason="logout",
            success=True,
            metadata={"revokedRefreshTokens": revoked_refresh_tokens},
        )
        self._record_audit_event(
            AuditEventType.LOGOUT_SUCCEEDED,
            correlation_id=correlation_id,
            user_id=session.user_id,
            session_id=session.session_id,
            success=True,
        )

        return build_success_response(
            {
                "logged_out": True,
                "session_id": session.session_id,
            }
        )

    def _login_with_session(
        self,
        user: User,
        device_identifier: str | None = None,
        *,
        password_change_required: bool = False,
        correlation_id: str | None,
    ) -> SuccessResponse:
        """Cria sessao e emite tokens vinculados a ela e ao dispositivo."""

        assert self._session_repository is not None

        now = self._clock()
        device = self._register_device_login(user, device_identifier, now)
        device_id = device.device_id if device is not None else None
        session = self._build_session(
            user_id=user.user_id,
            started_at=now,
            device_id=device_id,
            password_change_required=password_change_required,
        )
        self._session_repository.save(session)

        access_token = self._token_service.generate_access_token(
            user,
            session_id=session.session_id,
            issued_at=now,
        )
        refresh_token = self._token_service.generate_refresh_token(
            user,
            session_id=session.session_id,
            issued_at=now,
            persist=False,
        )
        self._persist_refresh_token(
            refresh_token,
            user,
            session.session_id,
            now,
            device_id=device_id,
        )
        self._record_audit_event(
            AuditEventType.SESSION_CREATED,
            correlation_id=correlation_id,
            user_id=user.user_id,
            session_id=session.session_id,
            success=True,
            metadata={"deviceId": device_id} if device_id is not None else None,
        )
        self._record_audit_event(
            AuditEventType.LOGIN_SUCCEEDED,
            correlation_id=correlation_id,
            user_id=user.user_id,
            session_id=session.session_id,
            success=True,
        )

        return self._build_session_token_response(
            access_token=access_token,
            refresh_token=refresh_token,
            user=user,
            password_change_required=session.password_change_required,
        )

    def _build_session(
        self,
        *,
        user_id: str,
        started_at: datetime,
        device_id: str | None,
        password_change_required: bool = False,
    ) -> Session:
        """Monta em memoria uma sessao com a politica da sessao deslizante (ADR-005).

        `password_change_required` e preenchido pelo login com a senha temporaria
        (TASK-AUTH-037); nos demais logins, a sessao nao e restrita.
        """

        return Session.create(
            session_id=str(uuid4()),
            user_id=user_id,
            started_at=started_at,
            inactivity_timeout_seconds=self._session_inactivity_timeout_seconds,
            absolute_timeout_seconds=self._session_absolute_timeout_seconds,
            device_id=device_id,
            password_change_required=password_change_required,
        )

    def _refresh_with_rotation(
        self,
        refresh_token: str,
        *,
        correlation_id: str | None = None,
    ) -> SuccessResponse | ErrorResponse:
        """Valida a sessao e rotaciona o refresh token."""

        assert self._session_repository is not None
        assert self._refresh_token_repository is not None
        assert self._session_refresh_unit is not None

        now = self._clock()
        payload = self._token_service.decode_refresh_token_payload(
            refresh_token,
            current_time=now,
        )

        if payload is None:
            return self._deny_refresh("invalid_refresh_token", correlation_id=correlation_id)

        token_hash = self._token_service.hash_refresh_token(refresh_token)
        refresh_token_record = self._refresh_token_repository.find_by_hash(token_hash)

        if refresh_token_record is None:
            return self._deny_refresh("refresh_token_not_found", correlation_id=correlation_id)

        if refresh_token_record.status in {RefreshTokenStatus.ROTATED, RefreshTokenStatus.REUSED}:
            self._handle_refresh_token_reuse(
                refresh_token_record,
                now,
                correlation_id=correlation_id,
            )
            return self._deny_refresh(
                "refresh_token_reuse_detected",
                correlation_id=correlation_id,
                user_id=refresh_token_record.user_id,
                session_id=refresh_token_record.session_id,
                refresh_token_id=refresh_token_record.refresh_token_id,
            )

        if refresh_token_record.status != RefreshTokenStatus.ACTIVE:
            return self._deny_refresh(
                f"refresh_token_{refresh_token_record.status.value.lower()}",
                correlation_id=correlation_id,
                user_id=refresh_token_record.user_id,
                session_id=refresh_token_record.session_id,
                refresh_token_id=refresh_token_record.refresh_token_id,
            )

        if refresh_token_record.is_expired(now):
            return self._deny_refresh(
                "refresh_token_expired",
                correlation_id=correlation_id,
                user_id=refresh_token_record.user_id,
                session_id=refresh_token_record.session_id,
                refresh_token_id=refresh_token_record.refresh_token_id,
            )

        if not self._payload_matches_refresh_record(payload, refresh_token_record):
            return self._deny_refresh(
                "refresh_token_payload_mismatch",
                correlation_id=correlation_id,
                user_id=refresh_token_record.user_id,
                session_id=refresh_token_record.session_id,
                refresh_token_id=refresh_token_record.refresh_token_id,
            )

        session = self._session_repository.get_by_id(refresh_token_record.session_id)

        if session is None:
            return self._deny_refresh(
                "session_not_found",
                correlation_id=correlation_id,
                user_id=refresh_token_record.user_id,
                session_id=refresh_token_record.session_id,
                refresh_token_id=refresh_token_record.refresh_token_id,
            )

        # Nega cedo; a decisao final e a da unidade de refresh, sob lock.
        if session.status not in {SessionStatus.ACTIVE, SessionStatus.EXPIRED}:
            return self._deny_refresh(
                self._session_denial_reason(session),
                correlation_id=correlation_id,
                user_id=refresh_token_record.user_id,
                session_id=refresh_token_record.session_id,
                refresh_token_id=refresh_token_record.refresh_token_id,
            )

        user = self._read_user_from_refresh_token(refresh_token, refresh_token_record, now)

        # Fora da unidade de refresh: a consulta vai a rede e nao pode acontecer sob lock.
        if not self._current_status_allows_session(
            refresh_token_record.user_id,
            correlation_id=correlation_id,
        ):
            return self._deny_refresh(
                "inactive_user",
                correlation_id=correlation_id,
                user_id=refresh_token_record.user_id,
                session_id=refresh_token_record.session_id,
                refresh_token_id=refresh_token_record.refresh_token_id,
            )

        # Perfis atuais, e nao os gravados no refresh token; tambem fora da unidade.
        current_user = self._with_current_roles(user, correlation_id=correlation_id)

        if current_user is None:
            return self._deny_refresh(
                "user_not_authorizable",
                correlation_id=correlation_id,
                user_id=refresh_token_record.user_id,
                session_id=refresh_token_record.session_id,
                refresh_token_id=refresh_token_record.refresh_token_id,
            )

        user = current_user
        device_denial_reason = self._check_refresh_device(refresh_token_record)

        if device_denial_reason is not None:
            return self._deny_refresh(
                device_denial_reason,
                correlation_id=correlation_id,
                user_id=refresh_token_record.user_id,
                session_id=refresh_token_record.session_id,
                refresh_token_id=refresh_token_record.refresh_token_id,
            )

        refresh_user = user
        refresh_device_id = refresh_token_record.device_id

        def build_artifacts(target: RefreshTarget, decision_now: datetime) -> RefreshArtifacts:
            """Gera o material sob os locks da unidade; por isso nao acessa rede, banco ou auditoria."""

            new_refresh_token, replacement = self._issue_replacement_refresh_token(
                refresh_user,
                target.session_id,
                decision_now,
                device_id=target.device_id,
            )
            access_token = self._token_service.generate_access_token(
                refresh_user,
                session_id=target.session_id,
                issued_at=decision_now,
            )

            return RefreshArtifacts(access_token, new_refresh_token, replacement)

        # Falha de infraestrutura sobe como 5xx; o rollback preserva o refresh token.
        outcome = self._session_refresh_unit.refresh(
            SessionRefreshRequest(
                token_hash=token_hash,
                session_id=session.session_id,
                user_id=user.user_id,
                device_id=refresh_device_id,
                successor_session_id=str(uuid4()),
                artifacts_factory=build_artifacts,
            )
        )

        if outcome.kind == "denied":
            return self._deny_refresh(
                self._session_denial_reason(outcome.session)
                if outcome.session is not None
                else "session_not_found",
                correlation_id=correlation_id,
                user_id=refresh_token_record.user_id,
                session_id=refresh_token_record.session_id,
                refresh_token_id=refresh_token_record.refresh_token_id,
            )

        if outcome.kind == "conflict" or outcome.session is None or outcome.artifacts is None:
            return self._deny_refresh(
                "refresh_token_rotation_conflict",
                correlation_id=correlation_id,
                user_id=refresh_token_record.user_id,
                session_id=refresh_token_record.session_id,
                refresh_token_id=refresh_token_record.refresh_token_id,
            )

        target_session = outcome.session
        new_refresh_token_record = outcome.artifacts.replacement
        new_refresh_token = outcome.artifacts.refresh_token
        new_access_token = outcome.artifacts.access_token

        # Auditoria e resposta, somente apos o commit.
        if outcome.kind == "new_session":
            if outcome.session_expired_now:
                self._record_session_expired(
                    session,
                    outcome.decision_now,
                    correlation_id=correlation_id,
                )

            self._record_audit_event(
                AuditEventType.SESSION_CREATED,
                correlation_id=correlation_id,
                user_id=target_session.user_id,
                session_id=target_session.session_id,
                success=True,
                metadata={
                    "deviceId": target_session.device_id,
                    "replacedSessionId": session.session_id,
                }
                if target_session.device_id is not None
                else {"replacedSessionId": session.session_id},
            )

        self._record_audit_event(
            AuditEventType.REFRESH_TOKEN_ROTATED,
            correlation_id=correlation_id,
            user_id=refresh_token_record.user_id,
            session_id=refresh_token_record.session_id,
            refresh_token_id=refresh_token_record.refresh_token_id,
            success=True,
            metadata={
                "replacedByRefreshTokenId": new_refresh_token_record.refresh_token_id,
            },
        )
        self._record_audit_event(
            AuditEventType.TOKEN_REFRESH_SUCCEEDED,
            correlation_id=correlation_id,
            user_id=refresh_token_record.user_id,
            session_id=target_session.session_id,
            refresh_token_id=new_refresh_token_record.refresh_token_id,
            success=True,
        )

        return self._build_session_token_response(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            user=None,
            # Da sessao renovada ou da sucessora, que herda a restricao.
            password_change_required=target_session.password_change_required,
        )

    def _current_status_allows_session(
        self,
        user_id: str,
        *,
        correlation_id: str | None = None,
    ) -> bool:
        """Consulta a situacao atual a cada renovacao, nunca a gravada no token (RN-AUTH-03).

        Sem resposta do Servico de Usuarios, UserDirectoryUnavailableError sobe ate a rota.
        """

        current_user = self._user_repository.get_by_id(user_id, correlation_id=correlation_id)

        return current_user is not None and current_user.status == UserStatus.ACTIVE

    def _with_current_roles(
        self,
        user: User,
        *,
        correlation_id: str | None = None,
    ) -> User | None:
        """Troca os perfis do usuario pelos do Servico de Usuarios (`getUserAuthorization`).

        Devolve None quando o usuario nao existe ou esta em `USER_INVALID_STATE`: o login
        e a renovacao sao recusados com 401, como a situacao vinda da identidade (ADR-025).
        Sem resposta da fonte ou do cache, AuthorizationUnavailableError sobe ate a rota,
        que responde HTTP 503, sem token emitido (ADR-007).
        """

        if self._roles_resolver is None:
            roles = normalize_role_codes(user.roles)
        else:
            try:
                authorization = self._roles_resolver.resolve(
                    user.user_id,
                    correlation_id=correlation_id,
                )
            except UserNotAuthorizableError:
                return None

            roles = normalize_role_codes(authorization.roles)

        # Sem ao menos um perfil valido, nenhum token e emitido (RN-AUTH-12, TASK-AUTH-026).
        if not roles:
            return None

        return User(
            user_id=user.user_id,
            email=user.email,
            password_hash=user.password_hash,
            status=user.status,
            roles=roles,
        )

    def _issue_replacement_refresh_token(
        self,
        user: User,
        session_id: str,
        issued_at: datetime,
        *,
        device_id: str | None,
    ) -> tuple[str, RefreshToken]:
        """Gera, sem persistir, um refresh token sucessor e o seu registro."""

        raw_refresh_token = self._token_service.generate_refresh_token(
            user,
            session_id=session_id,
            issued_at=issued_at,
            persist=False,
        )
        record = self._build_refresh_token_record(
            raw_refresh_token,
            user,
            session_id,
            issued_at,
            device_id=device_id,
        )

        return raw_refresh_token, record

    def _classify_session(
        self,
        session: Session,
        now: datetime,
        *,
        correlation_id: str | None,
    ) -> tuple[SessionOutcome, Session]:
        """Classifica em `valid`, `ended` (expirada por tempo) ou `denied`; rele uma vez se perder a disputa."""

        assert self._session_repository is not None

        if session.status == SessionStatus.EXPIRED:
            return "ended", session

        if session.status != SessionStatus.ACTIVE:
            return "denied", session

        if not session.is_expired(now):
            return "valid", session

        if self._expire_session_if_due(session, now, correlation_id=correlation_id):
            return "ended", session

        reloaded_session = self._session_repository.get_by_id(session.session_id)

        if reloaded_session is None:
            return "denied", session

        if reloaded_session.status == SessionStatus.EXPIRED:
            return "ended", reloaded_session

        if reloaded_session.status == SessionStatus.ACTIVE and not reloaded_session.is_expired(now):
            return "valid", reloaded_session

        return "denied", reloaded_session

    def _expire_session_if_due(
        self,
        session: Session,
        now: datetime,
        *,
        correlation_id: str | None,
    ) -> bool:
        """Expira a sessao de forma condicional e audita somente a transicao efetivada."""

        assert self._session_repository is not None

        if not self._session_repository.mark_expired_if_due(session.session_id, now):
            return False

        self._record_session_expired(session, now, correlation_id=correlation_id)

        return True

    @staticmethod
    def _session_denial_reason(session: Session) -> str:
        """Motivo interno de negacao para uma sessao classificada como `denied`."""

        if session.status == SessionStatus.ACTIVE:
            return "session_state_changed"

        return f"session_{session.status.value.lower()}"

    def _check_refresh_device(self, refresh_token_record: RefreshToken) -> str | None:
        """Retorna o motivo da negacao quando o dispositivo do token nao pode renovar.

        TASK-AUTH-016 e ADR-005: um dispositivo revogado nao renova, e so um novo login
        com senha o reativa. Os demais dispositivos do usuario nao sao afetados.
        """

        if self._device_repository is None:
            return None

        if refresh_token_record.device_id is None:
            return "refresh_token_without_device"

        device = self._device_repository.get_by_id(refresh_token_record.device_id)

        if device is None:
            return "device_not_found"

        if device.user_id != refresh_token_record.user_id:
            return "device_user_mismatch"

        if device.is_revoked():
            return "device_revoked"

        return None

    def _register_device_login(
        self,
        user: User,
        device_identifier: str | None,
        seen_at: datetime,
    ) -> Device | None:
        """Registra ou reativa o dispositivo do login (ADR-005, TASK-AUTH-016).

        O identificador e opaco: e comparado como recebido, sem interpretacao. Um
        login com senha reativa um dispositivo revogado, porque a revogacao apenas
        volta a exigir a senha.
        """

        if self._device_repository is None or device_identifier is None:
            return None

        device = self._device_repository.get_by_user_and_identifier(
            user.user_id,
            device_identifier,
        )

        if device is None:
            device = Device.create(
                device_id=str(uuid4()),
                user_id=user.user_id,
                device_identifier=device_identifier,
                seen_at=seen_at,
            )
        else:
            device.register_login(at=seen_at)

        self._device_repository.save(device)

        return device

    def _persist_refresh_token(
        self,
        refresh_token: str,
        user: User,
        session_id: str,
        issued_at: datetime,
        device_id: str | None = None,
    ) -> RefreshToken:
        """Monta e salva o registro de refresh token no repositorio estruturado."""

        assert self._refresh_token_repository is not None

        refresh_token_record = self._build_refresh_token_record(
            refresh_token,
            user,
            session_id,
            issued_at,
            device_id=device_id,
        )
        self._refresh_token_repository.save(refresh_token_record)

        return refresh_token_record

    def _build_refresh_token_record(
        self,
        refresh_token: str,
        user: User,
        session_id: str,
        issued_at: datetime,
        device_id: str | None = None,
    ) -> RefreshToken:
        """Monta o registro de refresh token sem persisti-lo, sem armazenar o token bruto."""

        payload = self._token_service.decode_refresh_token_payload(
            refresh_token,
            current_time=issued_at,
        )

        if payload is None:
            raise ValueError("Refresh token gerado nao pode ser validado.")

        return RefreshToken.create(
            refresh_token_id=str(payload["token_id"]),
            user_id=user.user_id,
            session_id=session_id,
            token_hash=self._token_service.hash_refresh_token(refresh_token),
            issued_at=issued_at,
            refresh_token_ttl_seconds=self._refresh_token_expires_in,
            user_roles=tuple(user.roles),
            device_id=device_id,
        )

    def _payload_matches_refresh_record(
        self,
        payload: dict[str, Any],
        refresh_token_record: RefreshToken,
    ) -> bool:
        """Confere se o payload assinado bate com o registro persistido."""

        return (
            payload.get("token_id") == refresh_token_record.refresh_token_id
            and payload.get("user_id") == refresh_token_record.user_id
            and payload.get("session_id") == refresh_token_record.session_id
        )

    def _read_roles_from_access_payload(self, payload: dict[str, Any]) -> tuple[str, ...]:
        """Normaliza roles do access token sem aceitar tipos inesperados."""

        roles = payload.get("roles", ())

        if not isinstance(roles, (list, tuple)):
            return ()

        if not all(isinstance(role, str) for role in roles):
            return ()

        return tuple(roles)

    def _read_user_from_refresh_token(
        self,
        refresh_token: str,
        refresh_token_record: RefreshToken,
        current_time: datetime,
    ) -> User:
        """Recupera o usuario validado quando possivel, mantendo fallback seguro."""

        user = self._token_service.validate_refresh_token(
            refresh_token,
            user_id=refresh_token_record.user_id,
            session_id=refresh_token_record.session_id,
            current_time=current_time,
        )

        if user is not None:
            if user.roles or not refresh_token_record.user_roles:
                return user

            return User(
                user_id=user.user_id,
                email=user.email,
                password_hash=user.password_hash,
                status=user.status,
                roles=tuple(refresh_token_record.user_roles),
            )

        return User(
            user_id=refresh_token_record.user_id,
            email="",
            password_hash="",
            status=UserStatus.ACTIVE,
            roles=tuple(refresh_token_record.user_roles),
        )

    def _handle_refresh_token_reuse(
        self,
        refresh_token_record: RefreshToken,
        reused_at: datetime,
        *,
        correlation_id: str | None,
    ) -> None:
        """Marca o reuse e contem a cadeia, que atravessa sessoes porque o refresh cria sessao nova."""

        assert self._session_repository is not None
        assert self._refresh_token_repository is not None

        affected_session_ids = self._refresh_token_repository.mark_reused_and_revoke_chain(
            refresh_token_record.refresh_token_id,
            reused_at,
        )
        self._record_audit_event(
            AuditEventType.REFRESH_TOKEN_REUSE_DETECTED,
            correlation_id=correlation_id,
            user_id=refresh_token_record.user_id,
            session_id=refresh_token_record.session_id,
            refresh_token_id=refresh_token_record.refresh_token_id,
            reason="refresh_token_reuse_detected",
            success=False,
            metadata={"compromisedSessions": len(affected_session_ids)},
        )

        for affected_session_id in affected_session_ids:
            self._session_repository.mark_compromised(
                affected_session_id,
                "refresh_token_reuse_detected",
            )
            # Tambem revoga tokens ativos da sessao que estejam fora da cadeia.
            self._refresh_token_repository.revoke_all_by_session(
                affected_session_id,
                reused_at,
                "refresh_token_reuse_detected",
            )
            self._record_audit_event(
                AuditEventType.SESSION_COMPROMISED,
                correlation_id=correlation_id,
                user_id=refresh_token_record.user_id,
                session_id=affected_session_id,
                refresh_token_id=refresh_token_record.refresh_token_id,
                reason="refresh_token_reuse_detected",
                success=False,
            )

    def _matching_temporary_password(self, user_id: str, password: str) -> TemporaryPassword | None:
        """Senha temporaria vigente que confere com a informada (ADR-026, TASK-AUTH-037).

        A invalidada (reenvio ou cancelamento) nunca confere: cai na resposta neutra.
        """

        if self._temporary_password_repository is None:
            return None

        temporary_password = self._temporary_password_repository.find_active(user_id)

        if temporary_password is None or not self._password_service.verify_password(
            password, temporary_password.password_hash
        ):
            return None

        return temporary_password

    def _is_expired_temporary_password(self, user_id: str, password: str) -> bool:
        """A senha informada e a temporaria vigente do usuario, mas ja vencida."""

        temporary_password = self._matching_temporary_password(user_id, password)

        return temporary_password is not None and temporary_password.is_expired(self._clock())

    def _deny_expired_temporary_password(
        self,
        user_id: str,
        *,
        correlation_id: str | None,
    ) -> ErrorResponse:
        """Senha temporaria correta, mas vencida: 401 proprio, para orientar o reenvio.

        So ocorre com a senha correta, entao nao revela o e-mail a quem nao foi convidado
        (`RN-AUTH-39`, decisao de 2026-10-07 registrada no contrato).
        """

        self._record_audit_event(
            AuditEventType.TEMPORARY_PASSWORD_EXPIRED,
            correlation_id=correlation_id,
            user_id=user_id,
            reason="temporary_password_expired",
            success=False,
        )

        return build_error_response(
            code=AUTH_TEMPORARY_PASSWORD_EXPIRED_CODE,
            message=AUTH_TEMPORARY_PASSWORD_EXPIRED_MESSAGE,
        )

    def _deny_login(self, *, correlation_id: str | None) -> ErrorResponse:
        """Audita falha de login sem revelar se o usuario existe."""

        self._record_audit_event(
            AuditEventType.LOGIN_FAILED,
            correlation_id=correlation_id,
            reason="authentication_failed",
            success=False,
        )

        return self._build_login_failed_response()

    def _deny_refresh(
        self,
        reason: str,
        *,
        correlation_id: str | None,
        user_id: str | None = None,
        session_id: str | None = None,
        refresh_token_id: str | None = None,
    ) -> ErrorResponse:
        """Audita negacao de refresh sem expor o refresh token bruto."""

        self._record_audit_event(
            AuditEventType.TOKEN_REFRESH_DENIED,
            correlation_id=correlation_id,
            user_id=user_id,
            session_id=session_id,
            refresh_token_id=refresh_token_id,
            reason=reason,
            success=False,
        )

        return self._build_refresh_failed_response()

    def _deny_logout(
        self,
        reason: str,
        *,
        correlation_id: str | None,
        user_id: str | None = None,
        session_id: str | None = None,
    ) -> ErrorResponse:
        """Audita falha de logout sem interferir no fluxo principal."""

        self._record_audit_event(
            AuditEventType.LOGOUT_FAILED,
            correlation_id=correlation_id,
            user_id=user_id,
            session_id=session_id,
            reason=reason,
            success=False,
        )

        return self._build_logout_failed_response()

    def _record_session_expired(
        self,
        session: Session,
        expired_at: datetime,
        *,
        correlation_id: str | None,
    ) -> None:
        """Audita expiracao observada de sessao ativa."""

        self._record_audit_event(
            AuditEventType.SESSION_EXPIRED,
            correlation_id=correlation_id,
            user_id=session.user_id,
            session_id=session.session_id,
            reason="session_expired",
            success=False,
            created_at=expired_at,
        )

    def _record_audit_event(
        self,
        event_type: AuditEventType,
        *,
        correlation_id: str | None,
        user_id: str | None = None,
        session_id: str | None = None,
        refresh_token_id: str | None = None,
        resource_id: str | None = None,
        reason: str | None = None,
        success: bool | None = None,
        metadata: dict[str, Any] | None = None,
        created_at: datetime | None = None,
    ) -> None:
        """Registra evento de auditoria sem permitir que falhas afetem autenticacao.

        `correlation_id` nao tem valor padrao, para nenhum ponto de emissao esquece-lo
        (TASK-AUTH-021). O tipo do recurso vem do tipo do evento; sem `resource_id`, o
        identificador e o campo do proprio recurso (sessao, refresh token ou usuario).
        """

        if self._audit_repository is None:
            return

        resource_type = audit_resource_type(event_type)

        if resource_id is None:
            resource_id = {
                AuditResourceType.SESSION: session_id,
                AuditResourceType.REFRESH_TOKEN: refresh_token_id,
                AuditResourceType.USER: user_id,
            }.get(resource_type)

        safe_metadata = self._filter_audit_metadata(metadata or {})
        event = AuditEvent(
            event_id=str(uuid4()),
            event_type=event_type,
            user_id=user_id,
            session_id=session_id,
            refresh_token_id=refresh_token_id,
            reason=reason,
            success=success,
            metadata=safe_metadata,
            created_at=created_at or self._clock(),
            resource_type=resource_type,
            resource_id=resource_id,
            correlation_id=correlation_id,
        )

        try:
            self._audit_repository.record(event)
        # Falha de auditoria nao interrompe o fluxo de autenticacao.
        except Exception:  # noqa: BLE001
            return

    def _filter_audit_metadata(self, metadata: dict[str, Any]) -> dict[str, Any]:
        """Remove campos sensiveis de metadados antes de gravar auditoria."""

        return {
            key: value
            for key, value in metadata.items()
            if key.lower() not in SENSITIVE_AUDIT_METADATA_KEYS
        }

    def _generate_password_reset_code(self) -> str:
        """Gera o codigo de seis digitos por fonte criptograficamente segura."""

        return f"{secrets.randbelow(10**CODE_LENGTH):0{CODE_LENGTH}d}"

    def _hash_password_reset_code(self, user_id: str, code: str) -> str:
        """HMAC do codigo, ligado ao usuario: sem a chave, o hash nao revela o codigo."""

        return self._password_reset_hmac(f"code:{user_id}:{code}")

    def _hash_password_reset_token(self, reset_token: str) -> str:
        """HMAC do `resetToken`, a chave de busca na conclusao."""

        return self._password_reset_hmac(f"reset-token:{reset_token}")

    def _email_key(self, normalized_email: str) -> str:
        """Fingerprint do e-mail para o contador, sem o e-mail em claro."""

        return self._password_reset_hmac(f"email:{normalized_email}")

    def _record_password_code_failure(self, email_key: str) -> None:
        if self._password_code_failure_counter is not None:
            self._password_code_failure_counter.record_failure(
                email_key,
                window_seconds=self._password_reset_code_ttl_seconds,
            )

    def _password_reset_hmac(self, value: str) -> str:
        return hmac.new(self._password_reset_pepper, value.encode("utf-8"), hashlib.sha256).hexdigest()

    def _deny_password_code(
        self,
        outcome: CodeVerificationOutcome,
        *,
        reason: str,
        correlation_id: str | None,
        user_id: str | None = None,
        request_id: str | None = None,
    ) -> ErrorResponse:
        """Audita a falha na validacao do codigo (`RN-AUTH-23`) sem o codigo."""

        self._record_password_reset_denied(
            reason,
            correlation_id=correlation_id,
            user_id=user_id,
            request_id=request_id,
        )
        code, message = _PASSWORD_CODE_ERRORS[outcome]

        return build_error_response(code=code, message=message)

    def _deny_password_reset(
        self,
        outcome: ResetTokenOutcome,
        *,
        reason: str,
        correlation_id: str | None,
        user_id: str | None = None,
        request_id: str | None = None,
    ) -> ErrorResponse:
        """Audita a falha no uso do `resetToken` (`RN-AUTH-23`) sem o token."""

        self._record_password_reset_denied(
            reason,
            correlation_id=correlation_id,
            user_id=user_id,
            request_id=request_id,
        )
        code, message = _PASSWORD_RESET_TOKEN_ERRORS[outcome]

        return build_error_response(code=code, message=message)

    def _record_password_reset_denied(
        self,
        reason: str,
        *,
        correlation_id: str | None,
        user_id: str | None,
        request_id: str | None,
    ) -> None:
        metadata: dict[str, Any] = {}
        if request_id is not None:
            metadata["resetRequestId"] = request_id

        self._record_audit_event(
            AuditEventType.PASSWORD_RESET_DENIED,
            correlation_id=correlation_id,
            user_id=user_id,
            resource_id=request_id,
            reason=reason,
            success=False,
            metadata=metadata,
        )

    def _build_session_token_response(
        self,
        *,
        access_token: str,
        refresh_token: str,
        user: User | None,
        password_change_required: bool,
    ) -> SuccessResponse:
        """Monta a resposta com os tokens, os dois limites da janela de sessao (politica, nao
        estado) e a restricao lida da propria sessao (TASK-AUTH-036)."""

        data: dict[str, Any] = {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "Bearer",
            "expires_in": self._access_token_expires_in,
            "refresh_expires_in": self._refresh_token_expires_in,
            "password_change_required": password_change_required,
            "session_inactivity_timeout": self._session_inactivity_timeout_seconds,
            "session_absolute_timeout": self._session_absolute_timeout_seconds,
        }

        if user is not None:
            data["user"] = self._build_user_payload(user)

        return build_success_response(data)

    def _build_user_payload(self, user: User) -> dict[str, Any]:
        """Objeto `User` do contrato: os mesmos `roles` gravados no access token (ADR-013)."""

        return {
            "id": user.user_id,
            "email": user.email,
            "roles": list(user.roles),
        }

    def _build_success_token_response(self, user: User) -> SuccessResponse:
        """Centraliza o payload padrao de sucesso para emissao de tokens."""

        return build_success_response(
            {
                "access_token": self._token_service.generate_access_token(user),
                "refresh_token": self._token_service.generate_refresh_token(user),
                "token_type": "Bearer",
                "expires_in": self._access_token_expires_in,
                "user": self._build_user_payload(user),
            }
        )

    def _build_password_forgot_response(self) -> SuccessResponse:
        """Cria resposta generica para evitar enumeracao de e-mail."""

        return build_success_response({"message": AUTH_PASSWORD_FORGOT_MESSAGE})

    def _build_login_failed_response(self) -> ErrorResponse:
        """Cria a resposta neutra de falha de autenticacao do RF-A01."""

        return build_error_response(
            code=AUTH_LOGIN_FAILED_CODE,
            message=AUTH_LOGIN_FAILED_MESSAGE,
        )

    def _build_refresh_failed_response(self) -> ErrorResponse:
        """Cria a resposta neutra de falha de refresh do RF-A04."""

        return build_error_response(
            code=AUTH_REFRESH_FAILED_CODE,
            message=AUTH_REFRESH_FAILED_MESSAGE,
        )

    def _build_logout_failed_response(self) -> ErrorResponse:
        """Cria resposta neutra de falha para logout."""

        return build_error_response(
            code=AUTH_LOGOUT_FAILED_CODE,
            message=AUTH_LOGOUT_FAILED_MESSAGE,
        )
