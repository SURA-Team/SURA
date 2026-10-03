from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from threading import Barrier
from typing import Any

from auth_api.infrastructure.repositories import build_session_refresh_unit
from auth_api.application.auth_service import AuthService
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.audit import AuditEvent, AuditEventType
from auth_api.domain.session import SessionStatus
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.repositories import (
    InMemoryAuditRepository,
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


class FailingAuditRepository:
    def record(self, event: AuditEvent) -> None:
        del event

        raise RuntimeError("audit unavailable")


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
    PasswordServiceInstance: CapturingPasswordService | None = None,
    AuditRepositoryInstance: InMemoryAuditRepository | FailingAuditRepository | None = None,
) -> tuple[
    AuthService,
    JwtTokenService,
    InMemorySessionRepository,
    InMemoryRefreshTokenRepository,
    InMemoryAuditRepository | FailingAuditRepository,
    MutableClock,
    User,
]:
    settings = AuthSettings()
    usuario = Usuario or CriarUsuario()
    relogio = MutableClock(datetime(2026, 5, 9, 15, 0, tzinfo=UTC))
    session_repository = InMemorySessionRepository(
        inactivity_timeout_seconds=settings.session_inactivity_timeout_seconds,
        absolute_timeout_seconds=settings.session_absolute_timeout_seconds,
    )
    refresh_token_repository = InMemoryRefreshTokenRepository()
    audit_repository = AuditRepositoryInstance or InMemoryAuditRepository()
    token_service = JwtTokenService(settings=settings)
    auth_service = AuthService(
        CapturingUserRepository(UserByEmail={usuario.email: usuario}),
        PasswordServiceInstance or CapturingPasswordService(),
        token_service,
        settings=settings,
        session_repository=session_repository,
        refresh_token_repository=refresh_token_repository,
        session_refresh_unit=build_session_refresh_unit(session_repository, refresh_token_repository, clock=relogio),
        audit_repository=audit_repository,
        clock=relogio,
    )

    return (
        auth_service,
        token_service,
        session_repository,
        refresh_token_repository,
        audit_repository,
        relogio,
        usuario,
    )


def LoginValido(AuthServiceInstance: AuthService, Usuario: User) -> dict[str, Any]:
    response = AuthServiceInstance.login(Usuario.email, "senha-segura")

    assert response["success"] is True

    return response["data"]


def Eventos(AuditRepositoryInstance: InMemoryAuditRepository) -> list[AuditEvent]:
    return AuditRepositoryInstance.list_events()


def Tipos(EventosRegistrados: list[AuditEvent]) -> list[AuditEventType]:
    return [event.event_type for event in EventosRegistrados]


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


def test_LoginBemSucedidoEmiteLoginSucceededESessionCreated() -> None:
    auth_service, _, _, _, audit_repository, _, usuario = CriarAuthService()

    login_data = LoginValido(auth_service, usuario)
    eventos = Eventos(audit_repository)
    tipos = Tipos(eventos)

    assert login_data["access_token"]
    assert AuditEventType.LOGIN_SUCCEEDED in tipos
    assert AuditEventType.SESSION_CREATED in tipos
    assert all(event.user_id == usuario.user_id for event in eventos)


def test_LoginFalhoEmiteLoginFailedSemRevelarUsuarioOuSenha() -> None:
    auth_service, _, _, _, audit_repository, _, usuario = CriarAuthService(
        PasswordServiceInstance=CapturingPasswordService(VerificationResult=False),
    )

    response = auth_service.login(usuario.email, "senha-segura")
    eventos = Eventos(audit_repository)

    assert response["success"] is False
    assert Tipos(eventos) == [AuditEventType.LOGIN_FAILED]
    assert eventos[0].user_id is None
    assert "senha-segura" not in repr(eventos)
    assert usuario.password_hash not in repr(eventos)


def test_RefreshBemSucedidoEmiteRefreshSucceededERotated() -> None:
    auth_service, _, _, _, audit_repository, relogio, usuario = CriarAuthService()
    login_data = LoginValido(auth_service, usuario)
    relogio.CurrentTime += timedelta(minutes=10)

    response = auth_service.refresh(login_data["refresh_token"])

    assert response["success"] is True

    tipos = Tipos(Eventos(audit_repository))

    assert AuditEventType.TOKEN_REFRESH_SUCCEEDED in tipos
    assert AuditEventType.REFRESH_TOKEN_ROTATED in tipos


def test_RefreshSobreSessaoExpiradaEmiteSessionExpiredESessionCreated() -> None:
    # TASK-AUTH-015: a renovacao sobre sessao encerrada por tempo deixa de ser negada
    # e passa a criar sessao nova. A expiracao observada continua sendo auditada.
    auth_service, token_service, _, refresh_repository, audit_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    sessao_antiga_id = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        login_data["refresh_token"],
    ).session_id
    relogio.CurrentTime += timedelta(seconds=1801)

    response = auth_service.refresh(login_data["refresh_token"])

    assert response["success"] is True

    sessao_nova_id = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        response["data"]["refresh_token"],
    ).session_id
    eventos = Eventos(audit_repository)
    tipos = Tipos(eventos)

    assert sessao_nova_id != sessao_antiga_id
    # O login inicial ja emitiu um SessionCreated: a asserÃ§Ã£o precisa identificar a
    # sessao, e nao apenas o tipo.
    assert [
        evento.session_id for evento in eventos if evento.event_type == AuditEventType.SESSION_CREATED
    ] == [sessao_antiga_id, sessao_nova_id]
    assert [
        evento.session_id for evento in eventos if evento.event_type == AuditEventType.SESSION_EXPIRED
    ] == [sessao_antiga_id]
    assert AuditEventType.REFRESH_TOKEN_ROTATED in tipos
    assert AuditEventType.TOKEN_REFRESH_SUCCEEDED in tipos
    assert AuditEventType.TOKEN_REFRESH_DENIED not in tipos


def test_ReuseCrossSessionEmiteSessionCompromisedExatamenteParaAsSessoesDaCadeia() -> None:
    auth_service, token_service, _, refresh_repository, audit_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    refresh_token_r0 = login_data["refresh_token"]
    sessao_s0 = BuscarRegistroRefresh(refresh_repository, token_service, refresh_token_r0).session_id
    # Sessao independente do mesmo usuario, fora da cadeia.
    login_independente = LoginValido(auth_service, usuario)
    sessao_independente = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        login_independente["refresh_token"],
    ).session_id

    relogio.CurrentTime += timedelta(seconds=1801)
    primeiro = auth_service.refresh(refresh_token_r0)

    assert primeiro["success"] is True

    sessao_s1 = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        primeiro["data"]["refresh_token"],
    ).session_id

    relogio.CurrentTime += timedelta(minutes=1)

    assert auth_service.refresh(refresh_token_r0)["success"] is False

    eventos = Eventos(audit_repository)
    comprometidas = [
        evento.session_id for evento in eventos if evento.event_type == AuditEventType.SESSION_COMPROMISED
    ]
    reuses = [evento for evento in eventos if evento.event_type == AuditEventType.REFRESH_TOKEN_REUSE_DETECTED]

    # Uma entrada por sessao atingida, sem duplicar e sem incluir a sessao independente.
    assert sorted(comprometidas) == sorted([sessao_s0, sessao_s1])
    assert sessao_independente not in comprometidas
    # Um unico evento de reuse, para o token apresentado.
    assert len(reuses) == 1
    assert reuses[0].session_id == sessao_s0


def test_DuasObservacoesConcorrentesDaMesmaExpiracaoEmitemUmUnicoSessionExpired() -> None:
    # I2: duas requisicoes leem a mesma sessao ACTIVE ja vencida. Uma unica transicao
    # ACTIVE -> EXPIRED existe, entao deve haver um unico SessionExpired.
    auth_service, token_service, session_repository, refresh_repository, audit_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    sessao_id = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        login_data["refresh_token"],
    ).session_id
    relogio.CurrentTime += timedelta(seconds=1800)
    # Access token novo para a mesma sessao: o 401 so pode vir da sessao.
    access_token = token_service.generate_access_token(
        usuario,
        session_id=sessao_id,
        issued_at=relogio.CurrentTime,
    )
    leitura_sincronizada = Barrier(2)
    get_by_id_original = session_repository.get_by_id
    ja_sincronizou = threading.local()

    def get_by_id_apos_sincronizar(session_id: str):
        sessao = get_by_id_original(session_id)

        # Sincroniza apenas a PRIMEIRA leitura de cada thread: e a que faz as duas
        # observarem a sessao ACTIVE vencida. A releitura de quem perde a disputa
        # nao pode esperar pela barreira, que ja foi liberada.
        if not getattr(ja_sincronizou, "valor", False):
            ja_sincronizou.valor = True
            leitura_sincronizada.wait()

        return sessao

    session_repository.get_by_id = get_by_id_apos_sincronizar
    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            futuro_um = executor.submit(auth_service.get_authenticated_context, access_token)
            futuro_dois = executor.submit(auth_service.get_authenticated_context, access_token)
            contexto_um = futuro_um.result()
            contexto_dois = futuro_dois.result()
    finally:
        session_repository.get_by_id = get_by_id_original

    eventos_de_expiracao = [
        evento for evento in Eventos(audit_repository) if evento.event_type == AuditEventType.SESSION_EXPIRED
    ]

    assert contexto_um is None
    assert contexto_dois is None
    assert session_repository.get_by_id(sessao_id).status == SessionStatus.EXPIRED
    assert len(eventos_de_expiracao) == 1
    assert eventos_de_expiracao[0].session_id == sessao_id


def test_AtividadeMaisRecenteImpedeATentativaAntigaDeExpirar() -> None:
    # Disputa entre atividade valida e tentativa de expiracao baseada em leitura
    # antiga: se a atividade vence, a sessao nao pode ser encerrada.
    auth_service, token_service, session_repository, refresh_repository, audit_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    sessao_id = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        login_data["refresh_token"],
    ).session_id
    inicio = relogio.CurrentTime
    relogio.CurrentTime = inicio + timedelta(seconds=1800)
    access_token = token_service.generate_access_token(
        usuario,
        session_id=sessao_id,
        issued_at=relogio.CurrentTime,
    )
    get_by_id_original = session_repository.get_by_id
    ja_disparou = {"valor": False}

    def get_by_id_com_atividade_concorrente(session_id: str):
        # A leitura abaixo ainda ve a sessao vencida em 1800 s. Logo depois dela, uma
        # atividade valida de um instante anterior ao vencimento avanca a janela.
        sessao = get_by_id_original(session_id)

        if not ja_disparou["valor"]:
            ja_disparou["valor"] = True
            session_repository.update_last_activity(session_id, inicio + timedelta(seconds=1799))

        return sessao

    session_repository.get_by_id = get_by_id_com_atividade_concorrente
    try:
        contexto = auth_service.get_authenticated_context(access_token)
    finally:
        session_repository.get_by_id = get_by_id_original

    sessao_final = session_repository.get_by_id(sessao_id)

    # A sessao nao foi expirada pela leitura antiga: a atividade a manteve valida.
    assert sessao_final.status == SessionStatus.ACTIVE
    assert sessao_final.last_activity_at == inicio + timedelta(seconds=1799)
    assert contexto is not None
    assert contexto.session_id == sessao_id
    assert not [
        evento for evento in Eventos(audit_repository) if evento.event_type == AuditEventType.SESSION_EXPIRED
    ]


def test_RefreshNegadoPorSessaoRevogadaEmiteDeniedSemSessionExpired() -> None:
    # Encerramento por decisao nao e expiracao: nao emite SessionExpired e nao cria
    # sessao nova, mesmo com o relogio alem da janela de inatividade.
    auth_service, token_service, session_repository, refresh_repository, audit_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    refresh_record = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        login_data["refresh_token"],
    )
    session_repository.revoke(refresh_record.session_id, "admin")
    relogio.CurrentTime += timedelta(seconds=1801)

    response = auth_service.refresh(login_data["refresh_token"])

    assert response["success"] is False

    tipos = Tipos(Eventos(audit_repository))

    assert AuditEventType.TOKEN_REFRESH_DENIED in tipos
    assert AuditEventType.SESSION_EXPIRED not in tipos
    assert AuditEventType.SESSION_CREATED not in Tipos(
        [evento for evento in Eventos(audit_repository) if evento.session_id != refresh_record.session_id]
    )


def test_ReuseDeRefreshTokenEmiteReuseDetectedESessionCompromised() -> None:
    auth_service, _, session_repository, _, audit_repository, relogio, usuario = CriarAuthService()
    login_data = LoginValido(auth_service, usuario)
    relogio.CurrentTime += timedelta(minutes=10)

    primeiro_refresh = auth_service.refresh(login_data["refresh_token"])

    assert primeiro_refresh["success"] is True

    relogio.CurrentTime += timedelta(minutes=1)

    segundo_refresh = auth_service.refresh(login_data["refresh_token"])
    eventos = Eventos(audit_repository)
    tipos = Tipos(eventos)
    evento_reuse = next(
        event
        for event in eventos
        if event.event_type == AuditEventType.REFRESH_TOKEN_REUSE_DETECTED
    )
    session = session_repository.get_by_id(evento_reuse.session_id or "")

    assert segundo_refresh["success"] is False
    assert AuditEventType.REFRESH_TOKEN_REUSE_DETECTED in tipos
    assert AuditEventType.SESSION_COMPROMISED in tipos
    assert session is not None
    assert session.status == SessionStatus.COMPROMISED


def test_NenhumEventoDeConfirmacaoDeAtividadeExisteOuEEmitido() -> None:
    # Criterio 7 da TASK-AUTH-015: os dois eventos da confirmacao descontinuada nao
    # existem no catalogo e nao sao emitidos por nenhum fluxo.
    eventos_descontinuados = {"SessionActivityConfirmationRequested", "SessionActivityConfirmed"}

    assert {evento.value for evento in AuditEventType} & eventos_descontinuados == set()

    auth_service, token_service, _, refresh_repository, audit_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    auth_service.get_authenticated_context(login_data["access_token"])
    relogio.CurrentTime += timedelta(seconds=1801)
    renovacao = auth_service.refresh(login_data["refresh_token"])

    assert renovacao["success"] is True

    auth_service.refresh(login_data["refresh_token"])
    nomes_emitidos = {evento.event_type.value for evento in Eventos(audit_repository)}

    assert nomes_emitidos & eventos_descontinuados == set()
    assert not hasattr(auth_service, "confirm_activity")
    assert not hasattr(auth_service, "confirm_activity_with_refresh_token")


def test_LogoutEmiteLogoutSucceededESessionLoggedOut() -> None:
    auth_service, _, _, _, audit_repository, _, usuario = CriarAuthService()
    login_data = LoginValido(auth_service, usuario)
    contexto = auth_service.get_authenticated_context(login_data["access_token"])

    assert contexto is not None

    response = auth_service.logout(contexto)

    assert response["success"] is True

    tipos = Tipos(Eventos(audit_repository))

    assert AuditEventType.LOGOUT_SUCCEEDED in tipos
    assert AuditEventType.SESSION_LOGGED_OUT in tipos


def test_EventosNaoContemTokensHashesOuCredenciais() -> None:
    auth_service, token_service, _, refresh_repository, audit_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    refresh_record = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        login_data["refresh_token"],
    )
    relogio.CurrentTime += timedelta(minutes=10)
    refresh_response = auth_service.refresh(login_data["refresh_token"])

    assert refresh_response["success"] is True

    contexto = auth_service.get_authenticated_context(refresh_response["data"]["access_token"])

    assert contexto is not None
    assert auth_service.logout(contexto)["success"] is True

    serialized_events = repr(Eventos(audit_repository))

    assert login_data["access_token"] not in serialized_events
    assert login_data["refresh_token"] not in serialized_events
    assert refresh_response["data"]["access_token"] not in serialized_events
    assert refresh_response["data"]["refresh_token"] not in serialized_events
    assert refresh_record.token_hash not in serialized_events
    assert "senha-segura" not in serialized_events
    assert usuario.password_hash not in serialized_events


def test_FalhaNoRepositorioDeAuditoriaNaoQuebraLoginRefreshOuLogout() -> None:
    failing_audit_repository = FailingAuditRepository()
    auth_service, _, _, _, _, relogio, usuario = CriarAuthService(
        AuditRepositoryInstance=failing_audit_repository,
    )

    login_data = LoginValido(auth_service, usuario)
    relogio.CurrentTime += timedelta(minutes=10)
    refresh_response = auth_service.refresh(login_data["refresh_token"])
    contexto = auth_service.get_authenticated_context(refresh_response["data"]["access_token"])

    assert refresh_response["success"] is True
    assert contexto is not None
    assert auth_service.logout(contexto)["success"] is True

