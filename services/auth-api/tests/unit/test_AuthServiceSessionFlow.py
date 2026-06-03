from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from auth_api.application.auth_service import AUTH_REFRESH_FAILED_CODE, AuthService
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.refresh_token import RefreshTokenStatus
from auth_api.domain.session import SessionStatus
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.repositories import (
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
)
from auth_api.settings import AuthSettings


@dataclass
class CapturingUserRepository:
    UserByEmail: dict[str, User] = field(default_factory=dict)

    def get_by_email(self, email: str) -> User | None:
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
    Roles: tuple[str, ...] = ("OPERADOR",),
) -> User:
    return User(
        user_id=UserId,
        email=Email,
        password_hash="hashed-password",
        status=Status,
        roles=Roles,
    )


def CriarAuthService(
    *,
    Usuario: User | None = None,
    Settings: AuthSettings | None = None,
    Relogio: MutableClock | None = None,
    TokenServiceUsesRefreshRepository: bool = False,
) -> tuple[
    AuthService,
    JwtTokenService,
    InMemorySessionRepository,
    InMemoryRefreshTokenRepository,
    MutableClock,
    User,
]:
    usuario = Usuario or CriarUsuario()
    settings = Settings or AuthSettings()
    relogio = Relogio or MutableClock(datetime(2026, 5, 9, 15, 0, tzinfo=UTC))
    session_repository = InMemorySessionRepository(
        activity_prompt_after_seconds=settings.session_activity_prompt_after_seconds,
    )
    refresh_token_repository = InMemoryRefreshTokenRepository()
    token_service = JwtTokenService(
        settings=settings,
        refresh_token_repository=refresh_token_repository if TokenServiceUsesRefreshRepository else None,
    )
    auth_service = AuthService(
        CapturingUserRepository(UserByEmail={usuario.email: usuario}),
        CapturingPasswordService(),
        token_service,
        settings=settings,
        session_repository=session_repository,
        refresh_token_repository=refresh_token_repository,
        clock=relogio,
    )

    return (
        auth_service,
        token_service,
        session_repository,
        refresh_token_repository,
        relogio,
        usuario,
    )


def LoginValido(
    AuthServiceInstance: AuthService,
    Usuario: User,
) -> dict[str, Any]:
    response = AuthServiceInstance.login(Usuario.email, "senha-segura")

    assert response["success"] is True

    return response["data"]


def BuscarRegistroRefresh(
    RefreshTokenRepositoryInstance: InMemoryRefreshTokenRepository,
    TokenServiceInstance: JwtTokenService,
    RefreshToken: str,
):
    registro = RefreshTokenRepositoryInstance.find_by_hash(
        TokenServiceInstance.hash_refresh_token(RefreshToken)
    )

    assert registro is not None

    return registro


def test_LoginValidoCriaSessaoTokensVinculadosESalvaHashDoRefreshToken() -> None:
    auth_service, token_service, session_repository, refresh_repository, relogio, usuario = (
        CriarAuthService()
    )

    data = LoginValido(auth_service, usuario)
    refresh_record = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        data["refresh_token"],
    )
    session = session_repository.get_by_id(refresh_record.session_id)
    access_payload = token_service.validate_access_token(
        data["access_token"],
        user_id=usuario.user_id,
        session_id=refresh_record.session_id,
        current_time=relogio.CurrentTime,
    )

    assert session is not None
    assert session.status == SessionStatus.ACTIVE
    assert session.user_id == usuario.user_id
    assert session.expires_at == relogio.CurrentTime + timedelta(seconds=3600)
    assert session.activity_confirmation_required_at == relogio.CurrentTime + timedelta(seconds=2700)
    assert access_payload is not None
    assert access_payload["session_id"] == session.session_id
    assert refresh_record.user_id == usuario.user_id
    assert refresh_record.session_id == session.session_id
    assert refresh_record.token_hash == token_service.hash_refresh_token(data["refresh_token"])
    assert data["refresh_token"] not in repr(refresh_record)
    assert data["expires_in"] == 900
    assert data["refresh_expires_in"] == 86400
    assert data["session_expires_in"] == 3600
    assert data["activity_prompt_after"] == 2700
    assert data["requires_activity_confirmation"] is False


def test_RefreshValidoRotacionaRefreshTokenSemEstenderSessao() -> None:
    auth_service, token_service, session_repository, refresh_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    refresh_token_antigo = login_data["refresh_token"]
    refresh_record_antigo = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        refresh_token_antigo,
    )
    session_original = session_repository.get_by_id(refresh_record_antigo.session_id)

    assert session_original is not None

    relogio.CurrentTime += timedelta(minutes=10)

    response = auth_service.refresh(refresh_token_antigo)

    assert response["success"] is True

    data = response["data"]
    refresh_token_novo = data["refresh_token"]
    access_payload_novo = token_service.validate_access_token(
        data["access_token"],
        user_id=usuario.user_id,
        session_id=session_original.session_id,
        current_time=relogio.CurrentTime,
    )
    refresh_record_antigo_atualizado = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        refresh_token_antigo,
    )
    refresh_record_novo = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        refresh_token_novo,
    )
    session_apos_refresh = session_repository.get_by_id(session_original.session_id)

    assert refresh_token_novo != refresh_token_antigo
    assert refresh_record_antigo_atualizado.status == RefreshTokenStatus.ROTATED
    assert refresh_record_antigo_atualizado.replaced_by_token_id == refresh_record_novo.refresh_token_id
    assert refresh_record_novo.status == RefreshTokenStatus.ACTIVE
    assert refresh_record_novo.user_roles == ("OPERADOR",)
    assert access_payload_novo is not None
    assert access_payload_novo["roles"] == ["OPERADOR"]
    assert session_apos_refresh is not None
    assert session_apos_refresh.expires_at == session_original.expires_at
    assert data["session_expires_at"] == session_original.expires_at.isoformat()
    assert data["session_expires_in"] == 3000
    assert data["requires_activity_confirmation"] is False


def test_RefreshValidoPreservaRolesComRepositorioEstruturado() -> None:
    auth_service, token_service, _, _, relogio, usuario = CriarAuthService(
        TokenServiceUsesRefreshRepository=True,
    )
    login_data = LoginValido(auth_service, usuario)
    relogio.CurrentTime += timedelta(minutes=10)

    response = auth_service.refresh(login_data["refresh_token"])

    assert response["success"] is True

    payload = token_service.validate_access_token(
        response["data"]["access_token"],
        user_id=usuario.user_id,
        current_time=relogio.CurrentTime,
    )

    assert payload is not None
    assert payload["roles"] == ["OPERADOR"]


def test_RefreshPreservaRolesQuandoAuthServiceETokenServiceSaoRecriadosEntreRequests() -> None:
    settings = AuthSettings()
    relogio = MutableClock(datetime(2026, 5, 9, 15, 0, tzinfo=UTC))
    auth_service, token_service_login, session_repository, refresh_repository, _, usuario = (
        CriarAuthService(Settings=settings, Relogio=relogio)
    )
    login_data = LoginValido(auth_service, usuario)
    refresh_record_original = BuscarRegistroRefresh(
        refresh_repository,
        token_service_login,
        login_data["refresh_token"],
    )

    assert refresh_record_original.user_roles == ("OPERADOR",)

    relogio.CurrentTime += timedelta(minutes=10)

    token_service_recriado = JwtTokenService(settings=settings)
    auth_service_recriado = AuthService(
        CapturingUserRepository(UserByEmail={usuario.email: usuario}),
        CapturingPasswordService(),
        token_service_recriado,
        settings=settings,
        session_repository=session_repository,
        refresh_token_repository=refresh_repository,
        clock=relogio,
    )

    response = auth_service_recriado.refresh(login_data["refresh_token"])

    assert response["success"] is True

    payload = token_service_recriado.validate_access_token(
        response["data"]["access_token"],
        user_id=usuario.user_id,
        current_time=relogio.CurrentTime,
    )
    refresh_record_novo = BuscarRegistroRefresh(
        refresh_repository,
        token_service_recriado,
        response["data"]["refresh_token"],
    )

    assert payload is not None
    assert payload["roles"] == ["OPERADOR"]
    assert refresh_record_novo.user_roles == ("OPERADOR",)


def test_RefreshNaoInventaRolesQuandoUsuarioNaoTemRoles() -> None:
    usuario = CriarUsuario(Roles=())
    auth_service, token_service, _, _, relogio, _ = CriarAuthService(
        Usuario=usuario,
        TokenServiceUsesRefreshRepository=True,
    )
    login_data = LoginValido(auth_service, usuario)
    relogio.CurrentTime += timedelta(minutes=10)

    response = auth_service.refresh(login_data["refresh_token"])

    assert response["success"] is True

    payload = token_service.validate_access_token(
        response["data"]["access_token"],
        user_id=usuario.user_id,
        current_time=relogio.CurrentTime,
    )

    assert payload is not None
    assert payload["roles"] == []


def test_RefreshRetornaConfirmacaoDeAtividadeQuandoSessaoEstaNaJanelaFinal() -> None:
    auth_service, token_service, _, _, relogio, usuario = CriarAuthService()
    login_data = LoginValido(auth_service, usuario)
    relogio.CurrentTime += timedelta(minutes=50)

    response = auth_service.refresh(login_data["refresh_token"])

    assert response["success"] is True
    assert response["data"]["session_expires_in"] == 600
    assert response["data"]["requires_activity_confirmation"] is True


def test_SessaoExpiradaBloqueiaRefreshMesmoComRefreshTokenValido() -> None:
    auth_service, token_service, session_repository, refresh_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    refresh_record = BuscarRegistroRefresh(refresh_repository, token_service, login_data["refresh_token"])
    relogio.CurrentTime += timedelta(seconds=3601)

    response = auth_service.refresh(login_data["refresh_token"])
    session = session_repository.get_by_id(refresh_record.session_id)

    assert response["success"] is False
    assert response["error"]["code"] == AUTH_REFRESH_FAILED_CODE
    assert session is not None
    assert session.status == SessionStatus.EXPIRED


def test_RefreshTokenExpiradoBloqueiaRefresh() -> None:
    auth_service, _, _, _, relogio, usuario = CriarAuthService(
        Settings=AuthSettings(refresh_token_ttl_seconds=1),
    )
    login_data = LoginValido(auth_service, usuario)
    relogio.CurrentTime += timedelta(seconds=2)

    response = auth_service.refresh(login_data["refresh_token"])

    assert response["success"] is False
    assert response["error"]["code"] == AUTH_REFRESH_FAILED_CODE


def test_RefreshTokenRevogadoBloqueiaRefresh() -> None:
    auth_service, token_service, _, refresh_repository, relogio, usuario = CriarAuthService()
    login_data = LoginValido(auth_service, usuario)
    refresh_record = BuscarRegistroRefresh(refresh_repository, token_service, login_data["refresh_token"])
    refresh_repository.mark_revoked(refresh_record.refresh_token_id, relogio.CurrentTime, "teste")
    relogio.CurrentTime += timedelta(minutes=1)

    response = auth_service.refresh(login_data["refresh_token"])

    assert response["success"] is False
    assert response["error"]["code"] == AUTH_REFRESH_FAILED_CODE


def test_ReuseDeRefreshTokenRotacionadoComprometeSessaoERevogaTokensAtivos() -> None:
    auth_service, token_service, session_repository, refresh_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    refresh_token_antigo = login_data["refresh_token"]
    relogio.CurrentTime += timedelta(minutes=10)
    primeiro_refresh = auth_service.refresh(refresh_token_antigo)

    assert primeiro_refresh["success"] is True

    refresh_token_novo = primeiro_refresh["data"]["refresh_token"]
    relogio.CurrentTime += timedelta(minutes=1)

    segundo_uso_do_token_antigo = auth_service.refresh(refresh_token_antigo)
    refresh_record_antigo = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        refresh_token_antigo,
    )
    refresh_record_novo = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        refresh_token_novo,
    )
    session = session_repository.get_by_id(refresh_record_antigo.session_id)

    assert segundo_uso_do_token_antigo["success"] is False
    assert refresh_record_antigo.status == RefreshTokenStatus.REUSED
    assert refresh_record_novo.status == RefreshTokenStatus.REVOKED
    assert session is not None
    assert session.status == SessionStatus.COMPROMISED


def test_DivergenciaDeUserIdOuSessionIdBloqueiaRefresh() -> None:
    auth_service, token_service, _, refresh_repository, _, usuario = CriarAuthService()
    login_data = LoginValido(auth_service, usuario)
    refresh_token = login_data["refresh_token"]
    refresh_record = BuscarRegistroRefresh(refresh_repository, token_service, refresh_token)
    refresh_record.user_id = "user-002"
    refresh_repository.save(refresh_record)

    response_user_divergente = auth_service.refresh(refresh_token)

    assert response_user_divergente["success"] is False

    auth_service, token_service, _, refresh_repository, _, usuario = CriarAuthService()
    login_data = LoginValido(auth_service, usuario)
    refresh_token = login_data["refresh_token"]
    refresh_record = BuscarRegistroRefresh(refresh_repository, token_service, refresh_token)
    refresh_record.session_id = "session-002"
    refresh_repository.save(refresh_record)

    response_session_divergente = auth_service.refresh(refresh_token)

    assert response_session_divergente["success"] is False


def test_RefreshTokenAusenteOuInvalidoRetornaErroSeguro() -> None:
    auth_service, _, _, _, _, _ = CriarAuthService()

    response_vazio = auth_service.refresh("   ")
    response_invalido = auth_service.refresh("refresh-token-invalido")

    assert response_vazio["success"] is False
    assert response_vazio["error"]["code"] == AUTH_REFRESH_FAILED_CODE
    assert response_invalido["success"] is False
    assert response_invalido["error"]["code"] == AUTH_REFRESH_FAILED_CODE
