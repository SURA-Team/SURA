from __future__ import annotations

import base64
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from auth_api.application.auth_service import AuthService
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.session import SessionStatus
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.repositories import (
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
    build_session_refresh_unit,
)
from auth_api.settings import AuthSettings


@dataclass
class CapturingUserRepository:
    UserByEmail: dict[str, User] = field(default_factory=dict)

    def get_by_email(self, email: str, *, correlation_id: str | None = None) -> User | None:
        return self.UserByEmail.get(email)


@dataclass
class CapturingPasswordService:
    VerificationResult: bool = True

    def verify_password(self, plain_password: str, stored_password_hash: str) -> bool:
        del plain_password, stored_password_hash

        return self.VerificationResult


@dataclass
class MutableClock:
    CurrentTime: datetime

    def __call__(self) -> datetime:
        return self.CurrentTime


def CriarUsuario(
    *,
    UserId: str = "user-001",
    Email: str = "alice@example.com",
    Status: UserStatus = UserStatus.ACTIVE,
) -> User:
    return User(
        user_id=UserId,
        email=Email,
        password_hash="hashed-password",
        status=Status,
        roles=("operador",),
    )


def CriarAuthService() -> tuple[
    AuthService,
    JwtTokenService,
    InMemorySessionRepository,
    InMemoryRefreshTokenRepository,
    MutableClock,
    User,
    AuthSettings,
]:
    settings = AuthSettings()
    usuario = CriarUsuario()
    relogio = MutableClock(datetime(2026, 5, 9, 15, 0, tzinfo=UTC))
    session_repository = InMemorySessionRepository(
        inactivity_timeout_seconds=settings.session_inactivity_timeout_seconds,
        absolute_timeout_seconds=settings.session_absolute_timeout_seconds,
    )
    refresh_token_repository = InMemoryRefreshTokenRepository()
    token_service = JwtTokenService(settings=settings)
    auth_service = AuthService(
        CapturingUserRepository(UserByEmail={usuario.email: usuario}),
        CapturingPasswordService(),
        token_service,
        settings=settings,
        session_repository=session_repository,
        refresh_token_repository=refresh_token_repository,
        session_refresh_unit=build_session_refresh_unit(session_repository, refresh_token_repository, clock=relogio),
        clock=relogio,
    )

    return (
        auth_service,
        token_service,
        session_repository,
        refresh_token_repository,
        relogio,
        usuario,
        settings,
    )


def LoginValido(AuthServiceInstance: AuthService, Usuario: User) -> dict[str, Any]:
    response = AuthServiceInstance.login(Usuario.email, "senha-segura")

    assert response["success"] is True

    return response["data"]


def LerSessionId(
    TokenServiceInstance: JwtTokenService,
    AccessToken: str,
    CurrentTime: datetime,
) -> str:
    payload = TokenServiceInstance.validate_access_token(AccessToken, current_time=CurrentTime)

    assert payload is not None

    session_id = payload["sessionId"]

    assert isinstance(session_id, str)

    return session_id


def CriarAccessTokenCustomizado(
    *,
    TokenService: JwtTokenService,
    Payload: dict[str, Any],
) -> str:
    """Monta um access token RS256 com payload livre, assinado pela chave vigente."""

    signing_keys = TokenService.signing_keys
    encoded_header = CodificarSegmento(
        {
            "alg": "RS256",
            "kid": signing_keys.kid,
            "typ": "JWT",
        }
    )
    encoded_payload = CodificarSegmento(Payload)
    signing_input = f"{encoded_header}.{encoded_payload}"
    signature = signing_keys.sign(signing_input.encode("ascii"))
    encoded_signature = base64.urlsafe_b64encode(signature).rstrip(b"=").decode("utf-8")

    return f"{signing_input}.{encoded_signature}"


def CodificarSegmento(value: dict[str, Any]) -> str:
    raw_bytes = json.dumps(value, separators=(",", ":"), sort_keys=True).encode("utf-8")

    return base64.urlsafe_b64encode(raw_bytes).rstrip(b"=").decode("utf-8")


def test_AccessTokenValidoRetornaContextoAutenticado() -> None:
    auth_service, token_service, _, _, relogio, usuario, _ = CriarAuthService()
    login_data = LoginValido(auth_service, usuario)
    session_id = LerSessionId(token_service, login_data["access_token"], relogio.CurrentTime)

    contexto = auth_service.get_authenticated_context(login_data["access_token"])

    assert contexto is not None
    assert contexto.user_id == usuario.user_id
    assert contexto.session_id == session_id
    # O token leva os codigos de perfil em minusculas (ADR-013, TASK-AUTH-026).
    assert contexto.roles == ("operador",)
    assert contexto.session.session_id == session_id
    assert contexto.session.user_id == usuario.user_id
    assert contexto.authenticated_at == relogio.CurrentTime
    assert contexto.session_inactivity_timeout_seconds == 1800
    assert contexto.session_absolute_timeout_seconds == 43200
    # A gravacao de atividade e feita depois da resposta, nao aqui.
    assert contexto.session.last_activity_at == contexto.session.started_at


def test_AccessTokenInvalidoExpiradoOuRefreshTokenNaoRetornaContexto() -> None:
    auth_service, _, _, _, relogio, usuario, _ = CriarAuthService()
    login_data = LoginValido(auth_service, usuario)

    assert auth_service.get_authenticated_context("access-token-invalido") is None
    assert auth_service.get_authenticated_context(login_data["refresh_token"]) is None

    relogio.CurrentTime += timedelta(seconds=901)

    assert auth_service.get_authenticated_context(login_data["access_token"]) is None


def test_AccessTokenSemUserIdOuSessionIdNaoRetornaContexto() -> None:
    auth_service, token_service, _, _, relogio, usuario, settings = CriarAuthService()
    login_data = LoginValido(auth_service, usuario)
    session_id = LerSessionId(token_service, login_data["access_token"], relogio.CurrentTime)
    issued_at = int(relogio.CurrentTime.timestamp())
    expires_at = int((relogio.CurrentTime + timedelta(minutes=15)).timestamp())

    # Assinado com a chave vigente: so a ausencia de `sub` deve recusar o contexto (ADR-005).
    token_sem_user_id = CriarAccessTokenCustomizado(
        TokenService=token_service,
        Payload={
            "sessionId": session_id,
            "roles": ["operador"],
            "iat": issued_at,
            "exp": expires_at,
            "iss": settings.jwt_issuer,
            "aud": settings.jwt_audience,
        },
    )
    token_sem_session_id = token_service.generate_access_token(
        usuario,
        session_id=None,
        issued_at=relogio.CurrentTime,
    )

    assert auth_service.get_authenticated_context(token_sem_user_id) is None
    assert auth_service.get_authenticated_context(token_sem_session_id) is None


def test_SessaoInexistenteExpiradaOuComStatusInvalidoBloqueiaContexto() -> None:
    auth_service, token_service, session_repository, _, relogio, usuario, _ = CriarAuthService()
    login_data = LoginValido(auth_service, usuario)
    session_id = LerSessionId(token_service, login_data["access_token"], relogio.CurrentTime)
    token_sessao_inexistente = token_service.generate_access_token(
        usuario,
        session_id="session-inexistente",
        issued_at=relogio.CurrentTime,
    )

    assert auth_service.get_authenticated_context(token_sessao_inexistente) is None

    relogio.CurrentTime += timedelta(seconds=3601)
    token_com_access_valido_para_sessao_expirada = token_service.generate_access_token(
        usuario,
        session_id=session_id,
        issued_at=relogio.CurrentTime,
    )

    assert auth_service.get_authenticated_context(token_com_access_valido_para_sessao_expirada) is None

    sessao_expirada = session_repository.get_by_id(session_id)

    assert sessao_expirada is not None
    assert sessao_expirada.status == SessionStatus.EXPIRED

    for status in [SessionStatus.REVOKED, SessionStatus.COMPROMISED, SessionStatus.LOGGED_OUT]:
        auth_service, token_service, session_repository, _, relogio, usuario, _ = CriarAuthService()
        login_data = LoginValido(auth_service, usuario)
        session_id = LerSessionId(token_service, login_data["access_token"], relogio.CurrentTime)
        sessao = session_repository.get_by_id(session_id)

        assert sessao is not None

        if status == SessionStatus.REVOKED:
            sessao.revoke(at=relogio.CurrentTime, reason="teste")
        elif status == SessionStatus.COMPROMISED:
            sessao.mark_compromised(at=relogio.CurrentTime, reason="teste")
        else:
            sessao.mark_logged_out(at=relogio.CurrentTime, reason="teste")

        session_repository.save(sessao)

        assert auth_service.get_authenticated_context(login_data["access_token"]) is None


def test_UserIdDivergenteDaSessaoBloqueiaContexto() -> None:
    auth_service, token_service, _, _, relogio, usuario, _ = CriarAuthService()
    login_data = LoginValido(auth_service, usuario)
    session_id = LerSessionId(token_service, login_data["access_token"], relogio.CurrentTime)
    usuario_divergente = CriarUsuario(UserId="user-002", Email="bob@example.com")
    access_token_divergente = token_service.generate_access_token(
        usuario_divergente,
        session_id=session_id,
        issued_at=relogio.CurrentTime,
    )

    assert auth_service.get_authenticated_context(access_token_divergente) is None
