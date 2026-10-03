from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from threading import Barrier, local
from typing import Any

import pytest

from auth_api.infrastructure.repositories import build_session_refresh_unit
from auth_api.application.auth_service import AUTH_REFRESH_FAILED_CODE, AuthService
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.refresh_token import RefreshTokenStatus
from auth_api.domain.session import Session, SessionStatus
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
        inactivity_timeout_seconds=settings.session_inactivity_timeout_seconds,
        absolute_timeout_seconds=settings.session_absolute_timeout_seconds,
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
    )


def LoginValido(
    AuthServiceInstance: AuthService,
    Usuario: User,
) -> dict[str, Any]:
    response = AuthServiceInstance.login(Usuario.email, "senha-segura")

    assert response["success"] is True

    return response["data"]


def ListarSessoes(SessionRepositoryInstance: InMemorySessionRepository) -> list[Session]:
    """Lista todas as sessoes persistidas, para provar que nenhuma extra foi criada."""

    return list(SessionRepositoryInstance._sessions_by_id.values())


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
    assert session.started_at == relogio.CurrentTime
    assert session.last_activity_at == relogio.CurrentTime
    assert session.expires_at == relogio.CurrentTime + timedelta(seconds=43200)
    assert session.inactivity_expires_at == relogio.CurrentTime + timedelta(seconds=1800)
    assert access_payload is not None
    assert access_payload["session_id"] == session.session_id
    assert refresh_record.user_id == usuario.user_id
    assert refresh_record.session_id == session.session_id
    assert refresh_record.token_hash == token_service.hash_refresh_token(data["refresh_token"])
    assert data["refresh_token"] not in repr(refresh_record)
    assert data["expires_in"] == 900
    assert data["refresh_expires_in"] == 604800
    assert data["session_inactivity_timeout"] == 1800
    assert data["session_absolute_timeout"] == 43200
    assert "session_expires_at" not in data
    assert "session_expires_in" not in data
    assert "activity_prompt_after" not in data
    assert "requires_activity_confirmation" not in data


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
    # A mesma sessao e preservada: o teto nao se move e a janela de inatividade
    # avanca para o instante da renovacao.
    assert session_apos_refresh.session_id == session_original.session_id
    assert session_apos_refresh.started_at == session_original.started_at
    assert session_apos_refresh.expires_at == session_original.expires_at
    assert session_apos_refresh.last_activity_at == relogio.CurrentTime
    assert session_apos_refresh.status == SessionStatus.ACTIVE
    assert refresh_record_novo.session_id == session_original.session_id
    assert refresh_record_novo.device_id == refresh_record_antigo.device_id
    assert data["session_inactivity_timeout"] == 1800
    assert data["session_absolute_timeout"] == 43200


def test_RefreshConcorrenteComMesmoTokenAntigoApenasUmaChamadaRotacionaERestamSemFilhosDuplicados() -> None:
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
    relogio.CurrentTime += timedelta(minutes=10)

    # Trava as duas threads logo apos a leitura inicial do token (find_by_hash), garantindo
    # que ambas observem o registro ainda ACTIVE antes de qualquer uma seguir para o
    # consumo atomico. Isso reproduz a corrida real (duas requests quase simultaneas que
    # leem o mesmo estado) em vez de depender de uma janela de timing nao determinista -
    # sem alterar nenhuma regra de producao.
    leitura_inicial_sincronizada = Barrier(2)
    find_by_hash_original = refresh_repository.find_by_hash

    primeira_leitura_da_thread = local()

    def find_by_hash_apos_sincronizar_leitura(token_hash: str):
        registro = find_by_hash_original(token_hash)

        # Sincroniza apenas a primeira leitura de cada thread: a pre-leitura do servico.
        # A unidade de refresh tambem le o token, sob o lock, e nao pode esperar a barreira.
        if not getattr(primeira_leitura_da_thread, "feita", False):
            primeira_leitura_da_thread.feita = True
            leitura_inicial_sincronizada.wait()

        return registro

    refresh_repository.find_by_hash = find_by_hash_apos_sincronizar_leitura
    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            futuro_um = executor.submit(auth_service.refresh, refresh_token_antigo)
            futuro_dois = executor.submit(auth_service.refresh, refresh_token_antigo)
            resposta_um = futuro_um.result()
            resposta_dois = futuro_dois.result()
    finally:
        refresh_repository.find_by_hash = find_by_hash_original

    respostas = [resposta_um, resposta_dois]
    sucessos = [resposta for resposta in respostas if resposta["success"] is True]
    falhas = [resposta for resposta in respostas if resposta["success"] is False]

    assert len(sucessos) == 1
    assert len(falhas) == 1
    assert falhas[0]["error"]["code"] == AUTH_REFRESH_FAILED_CODE

    refresh_token_novo = sucessos[0]["data"]["refresh_token"]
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

    assert refresh_record_antigo.refresh_token_id == refresh_record_antigo_atualizado.refresh_token_id
    # Perder a corrida nao e reuse: o token fica ROTATED, nunca REUSED, e a sessao
    # nao pode ser comprometida apenas por duas requisicoes simultaneas.
    assert refresh_record_antigo_atualizado.status == RefreshTokenStatus.ROTATED
    assert refresh_record_antigo_atualizado.replaced_by_token_id == refresh_record_novo.refresh_token_id
    assert refresh_record_novo.status == RefreshTokenStatus.ACTIVE
    assert refresh_record_novo.refresh_token_id != refresh_record_antigo_atualizado.refresh_token_id
    assert all(
        sessao.status != SessionStatus.COMPROMISED
        for sessao in ListarSessoes(session_repository)
    )


def test_RefreshConcorrenteComTokenServiceCompartilhandoRepositorioNaoDeixaFilhoOrfaoAtivo() -> None:
    # Reproduz a composicao real do runtime HTTP: get_auth_service injeta o MESMO
    # refresh_token_repository tanto no JwtTokenService quanto no AuthService. Sem
    # persist=False em generate_refresh_token, o token novo seria salvo ACTIVE pelo
    # JwtTokenService antes mesmo do consumo atomico do token antigo - e a chamada
    # perdedora deixaria um filho orfao ativo.
    relogio = MutableClock(datetime.now(UTC))
    auth_service, token_service, _, refresh_repository, relogio, usuario = CriarAuthService(
        Relogio=relogio,
        TokenServiceUsesRefreshRepository=True,
    )
    login_data = LoginValido(auth_service, usuario)
    refresh_token_antigo = login_data["refresh_token"]
    refresh_record_antigo = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        refresh_token_antigo,
    )
    relogio.CurrentTime += timedelta(minutes=10)

    leitura_inicial_sincronizada = Barrier(2)
    find_by_hash_original = refresh_repository.find_by_hash

    primeira_leitura_da_thread = local()

    def find_by_hash_apos_sincronizar_leitura(token_hash: str):
        registro = find_by_hash_original(token_hash)

        # Sincroniza apenas a primeira leitura de cada thread: a pre-leitura do servico.
        # A unidade de refresh tambem le o token, sob o lock, e nao pode esperar a barreira.
        if not getattr(primeira_leitura_da_thread, "feita", False):
            primeira_leitura_da_thread.feita = True
            leitura_inicial_sincronizada.wait()

        return registro

    refresh_repository.find_by_hash = find_by_hash_apos_sincronizar_leitura
    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            futuro_um = executor.submit(auth_service.refresh, refresh_token_antigo)
            futuro_dois = executor.submit(auth_service.refresh, refresh_token_antigo)
            resposta_um = futuro_um.result()
            resposta_dois = futuro_dois.result()
    finally:
        refresh_repository.find_by_hash = find_by_hash_original

    respostas = [resposta_um, resposta_dois]
    sucessos = [resposta for resposta in respostas if resposta["success"] is True]
    falhas = [resposta for resposta in respostas if resposta["success"] is False]

    assert len(sucessos) == 1
    assert len(falhas) == 1
    assert falhas[0]["error"]["code"] == AUTH_REFRESH_FAILED_CODE

    refresh_token_novo = sucessos[0]["data"]["refresh_token"]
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
    tokens_ativos_da_sessao = refresh_repository.find_active_by_session(refresh_record_antigo.session_id)

    assert refresh_record_antigo_atualizado.status == RefreshTokenStatus.ROTATED
    assert refresh_record_antigo_atualizado.replaced_by_token_id == refresh_record_novo.refresh_token_id
    assert refresh_record_novo.status == RefreshTokenStatus.ACTIVE
    # Nenhum filho orfao: a unica entrada ACTIVE da sessao e o token vencedor.
    assert [token.refresh_token_id for token in tokens_ativos_da_sessao] == [
        refresh_record_novo.refresh_token_id
    ]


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
        session_refresh_unit=build_session_refresh_unit(session_repository, refresh_repository, clock=relogio),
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


def test_RefreshNaBordaDeInatividadeAindaMantemAMesmaSessao() -> None:
    # 1799 s sem atividade: a sessao continua valida e e preservada.
    auth_service, token_service, session_repository, refresh_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    refresh_record = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        login_data["refresh_token"],
    )
    relogio.CurrentTime += timedelta(seconds=1799)

    response = auth_service.refresh(login_data["refresh_token"])

    assert response["success"] is True

    refresh_record_novo = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        response["data"]["refresh_token"],
    )
    session = session_repository.get_by_id(refresh_record.session_id)

    assert refresh_record_novo.session_id == refresh_record.session_id
    assert session is not None
    assert session.status == SessionStatus.ACTIVE
    assert session.last_activity_at == relogio.CurrentTime


def test_RefreshExatamenteNaInatividadeCriaNovaSessao() -> None:
    # 1800 s sem atividade: a igualdade encerra a sessao, e a renovacao cria uma nova.
    auth_service, token_service, session_repository, refresh_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    refresh_record_antigo = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        login_data["refresh_token"],
    )
    sessao_antiga_id = refresh_record_antigo.session_id
    relogio.CurrentTime += timedelta(seconds=1800)

    response = auth_service.refresh(login_data["refresh_token"])

    assert response["success"] is True

    data = response["data"]
    refresh_record_novo = BuscarRegistroRefresh(refresh_repository, token_service, data["refresh_token"])
    refresh_record_antigo_atualizado = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        login_data["refresh_token"],
    )
    sessao_antiga = session_repository.get_by_id(sessao_antiga_id)
    sessao_nova = session_repository.get_by_id(refresh_record_novo.session_id)
    access_payload = token_service.validate_access_token(
        data["access_token"],
        user_id=usuario.user_id,
        current_time=relogio.CurrentTime,
    )

    assert sessao_antiga is not None
    assert sessao_antiga.status == SessionStatus.EXPIRED
    assert sessao_nova is not None
    assert sessao_nova.session_id != sessao_antiga_id
    assert sessao_nova.status == SessionStatus.ACTIVE
    assert sessao_nova.started_at == relogio.CurrentTime
    assert sessao_nova.last_activity_at == relogio.CurrentTime
    assert sessao_nova.expires_at == relogio.CurrentTime + timedelta(seconds=43200)
    assert sessao_nova.device_id == refresh_record_antigo.device_id
    assert refresh_record_antigo_atualizado.status == RefreshTokenStatus.ROTATED
    assert refresh_record_antigo_atualizado.replaced_by_token_id == refresh_record_novo.refresh_token_id
    assert refresh_record_novo.status == RefreshTokenStatus.ACTIVE
    assert refresh_record_novo.session_id == sessao_nova.session_id
    assert refresh_record_novo.device_id == refresh_record_antigo.device_id
    assert access_payload is not None
    assert access_payload["session_id"] == sessao_nova.session_id


def test_RefreshNaBordaDoTetoAbsolutoComAtividadeRecente() -> None:
    # 43199 s desde a criacao, com atividade recente: a sessao e preservada.
    # 43200 s: o teto encerra a sessao mesmo com atividade, e nasce uma nova.
    for segundos, deve_criar_nova in ((43199, False), (43200, True)):
        auth_service, token_service, session_repository, refresh_repository, relogio, usuario = (
            CriarAuthService()
        )
        login_data = LoginValido(auth_service, usuario)
        refresh_record = BuscarRegistroRefresh(
            refresh_repository,
            token_service,
            login_data["refresh_token"],
        )
        sessao_id = refresh_record.session_id
        # Mantem a atividade recente para isolar o teto da inatividade.
        relogio.CurrentTime += timedelta(seconds=segundos - 10)
        session_repository.update_last_activity(sessao_id, relogio.CurrentTime)
        relogio.CurrentTime += timedelta(seconds=10)

        response = auth_service.refresh(login_data["refresh_token"])

        assert response["success"] is True

        refresh_record_novo = BuscarRegistroRefresh(
            refresh_repository,
            token_service,
            response["data"]["refresh_token"],
        )
        sessao_antiga = session_repository.get_by_id(sessao_id)

        if deve_criar_nova:
            assert refresh_record_novo.session_id != sessao_id
            assert sessao_antiga.status == SessionStatus.EXPIRED
        else:
            assert refresh_record_novo.session_id == sessao_id
            assert sessao_antiga.status == SessionStatus.ACTIVE
            assert sessao_antiga.started_at + timedelta(seconds=43200) == sessao_antiga.expires_at


@pytest.mark.parametrize(
    ("Encerrar", "StatusEsperado"),
    [
        (lambda repo, session_id: repo.revoke(session_id, "admin"), SessionStatus.REVOKED),
        (
            lambda repo, session_id: repo.mark_compromised(session_id, "reuse"),
            SessionStatus.COMPROMISED,
        ),
        (lambda repo, session_id: repo.mark_logged_out(session_id, "logout"), SessionStatus.LOGGED_OUT),
    ],
)
def test_SessaoEncerradaPorDecisaoNuncaERenovadaNemRessuscitada(
    Encerrar,
    StatusEsperado: SessionStatus,
) -> None:
    # O status de seguranca e verificado ANTES da expiracao temporal: mesmo com o
    # relogio alem da janela de inatividade, estas sessoes nao viram sessao nova.
    auth_service, token_service, session_repository, refresh_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    refresh_record = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        login_data["refresh_token"],
    )
    Encerrar(session_repository, refresh_record.session_id)
    relogio.CurrentTime += timedelta(seconds=1801)

    response = auth_service.refresh(login_data["refresh_token"])
    refresh_record_atualizado = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        login_data["refresh_token"],
    )
    sessoes = ListarSessoes(session_repository)

    assert response["success"] is False
    assert response["error"]["code"] == AUTH_REFRESH_FAILED_CODE
    assert "access_token" not in response
    # Nenhuma sessao nova e o status original preservado.
    assert len(sessoes) == 1
    assert sessoes[0].status == StatusEsperado
    # O refresh token nao foi rotacionado.
    assert refresh_record_atualizado.status == RefreshTokenStatus.ACTIVE
    assert refresh_record_atualizado.replaced_by_token_id is None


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


def test_RefreshDeSessaoAtivaRotacionaMesmoQuandoAtividadeNaoAvanca() -> None:
    # `update_last_activity` retorna False quando `now` e igual ao valor ja gravado.
    # Isso nao pode impedir que a renovacao seja considerada bem-sucedida.
    auth_service, token_service, session_repository, refresh_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    refresh_record = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        login_data["refresh_token"],
    )

    # Sem avancar o relogio: `now` e exatamente o `last_activity_at` do login.
    assert session_repository.update_last_activity(refresh_record.session_id, relogio.CurrentTime) is False

    response = auth_service.refresh(login_data["refresh_token"])

    assert response["success"] is True

    refresh_record_novo = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        response["data"]["refresh_token"],
    )

    assert refresh_record_novo.session_id == refresh_record.session_id
    assert refresh_record_novo.status == RefreshTokenStatus.ACTIVE


def test_RefreshConcorrenteSobreSessaoEncerradaDeixaUmaUnicaSessaoAtiva() -> None:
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
    sessao_antiga_id = refresh_record_antigo.session_id
    relogio.CurrentTime += timedelta(seconds=1801)

    # Mesma tecnica de barreira dos testes de corrida existentes: as duas threads
    # observam R0 ainda ACTIVE antes de qualquer uma tentar rotacionar.
    leitura_inicial_sincronizada = Barrier(2)
    find_by_hash_original = refresh_repository.find_by_hash

    primeira_leitura_da_thread = local()

    def find_by_hash_apos_sincronizar_leitura(token_hash: str):
        registro = find_by_hash_original(token_hash)

        # Sincroniza apenas a primeira leitura de cada thread: a pre-leitura do servico.
        # A unidade de refresh tambem le o token, sob o lock, e nao pode esperar a barreira.
        if not getattr(primeira_leitura_da_thread, "feita", False):
            primeira_leitura_da_thread.feita = True
            leitura_inicial_sincronizada.wait()

        return registro

    refresh_repository.find_by_hash = find_by_hash_apos_sincronizar_leitura
    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            futuro_um = executor.submit(auth_service.refresh, refresh_token_antigo)
            futuro_dois = executor.submit(auth_service.refresh, refresh_token_antigo)
            resposta_um = futuro_um.result()
            resposta_dois = futuro_dois.result()
    finally:
        refresh_repository.find_by_hash = find_by_hash_original

    respostas = [resposta_um, resposta_dois]
    sucessos = [resposta for resposta in respostas if resposta["success"] is True]
    falhas = [resposta for resposta in respostas if resposta["success"] is False]
    refresh_record_antigo_atualizado = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        refresh_token_antigo,
    )
    sessoes = ListarSessoes(session_repository)
    sessoes_ativas = [sessao for sessao in sessoes if sessao.status == SessionStatus.ACTIVE]

    assert len(sucessos) == 1
    assert len(falhas) == 1
    assert falhas[0]["error"]["code"] == AUTH_REFRESH_FAILED_CODE
    # Perder a corrida nao e reuse: o token antigo fica ROTATED.
    assert refresh_record_antigo_atualizado.status == RefreshTokenStatus.ROTATED
    # Uma unica sessao nova sobrevive; a candidata da perdedora foi neutralizada.
    assert len(sessoes_ativas) == 1
    assert sessoes_ativas[0].session_id != sessao_antiga_id
    assert all(sessao.status != SessionStatus.COMPROMISED for sessao in sessoes)

    refresh_record_vencedor = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        sucessos[0]["data"]["refresh_token"],
    )

    assert refresh_record_vencedor.session_id == sessoes_ativas[0].session_id
    assert refresh_record_antigo_atualizado.replaced_by_token_id == (
        refresh_record_vencedor.refresh_token_id
    )


def test_RefreshNaoRetornaSucessoLigadoASessaoExpiradaPorCorridaNaBordaDaInatividade() -> None:
    # B1: o refresh A le S0 ainda valida em 1799 s. Antes de A rotacionar, outra
    # operacao alcanca 1800 s e expira S0. A decisao de A foi tomada sobre uma leitura
    # antiga, e nao pode terminar em sucesso com access token de uma sessao EXPIRED.
    auth_service, token_service, session_repository, refresh_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    refresh_token_r0 = login_data["refresh_token"]
    sessao_s0_id = BuscarRegistroRefresh(refresh_repository, token_service, refresh_token_r0).session_id
    inicio = relogio.CurrentTime
    relogio.CurrentTime = inicio + timedelta(seconds=1799)
    get_by_id_original = session_repository.get_by_id
    estado = {"disparou": False}

    def get_by_id_com_expiracao_concorrente(session_id: str):
        sessao = get_by_id_original(session_id)

        if not estado["disparou"] and session_id == sessao_s0_id:
            estado["disparou"] = True
            # B: em 1800 s, uma outra operacao observa S0 vencida e a expira. O
            # `now` de A ja foi fixado em 1799 s.
            relogio.CurrentTime = inicio + timedelta(seconds=1800)
            access_token_b = token_service.generate_access_token(
                usuario,
                session_id=sessao_s0_id,
                issued_at=relogio.CurrentTime,
            )
            assert auth_service.get_authenticated_context(access_token_b) is None
            relogio.CurrentTime = inicio + timedelta(seconds=1799)

        return sessao

    session_repository.get_by_id = get_by_id_com_expiracao_concorrente
    try:
        resposta_a = auth_service.refresh(refresh_token_r0)
    finally:
        session_repository.get_by_id = get_by_id_original

    assert estado["disparou"] is True
    # B expirou S0 de fato.
    assert session_repository.get_by_id(sessao_s0_id).status == SessionStatus.EXPIRED

    # Para observar o resultado de A como um cliente o veria logo depois.
    relogio.CurrentTime = inicio + timedelta(seconds=1800)
    sessoes = ListarSessoes(session_repository)
    registro_r0 = BuscarRegistroRefresh(refresh_repository, token_service, refresh_token_r0)

    # Invariante: sucesso nunca fica ligado a uma sessao EXPIRED.
    if resposta_a["success"] is True:
        contexto = auth_service.get_authenticated_context(resposta_a["data"]["access_token"])
        refresh_record_novo = BuscarRegistroRefresh(
            refresh_repository,
            token_service,
            resposta_a["data"]["refresh_token"],
        )
        sessao_do_token = session_repository.get_by_id(refresh_record_novo.session_id)

        assert contexto is not None
        assert sessao_do_token.status == SessionStatus.ACTIVE
        assert sessao_do_token.session_id != sessao_s0_id
        assert refresh_record_novo.status == RefreshTokenStatus.ACTIVE
        assert registro_r0.status == RefreshTokenStatus.ROTATED
    else:
        assert resposta_a["error"]["code"] == AUTH_REFRESH_FAILED_CODE

    # Corrida normal: nao ha reuse nem sessao comprometida, e nenhuma sessao
    # candidata perdedora permanece utilizavel sem refresh token que a alcance.
    assert registro_r0.status != RefreshTokenStatus.REUSED
    assert all(sessao.status != SessionStatus.COMPROMISED for sessao in sessoes)

    # Toda sessao ACTIVE tem um refresh token ACTIVE que a alcanca. Le o status dos
    # registros diretamente, porque `find_active_by_session` usa o relogio real.
    for sessao in sessoes:
        if sessao.status == SessionStatus.ACTIVE:
            assert any(
                registro.session_id == sessao.session_id
                and registro.status == RefreshTokenStatus.ACTIVE
                for registro in refresh_repository._tokens_by_id.values()
            )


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
    # A cadeia inteira cabia em S0: nenhuma sessao extra foi atingida.
    assert len(ListarSessoes(session_repository)) == 1


def test_ReuseCrossSessionComprometeASessaoCriadaPelaRenovacao() -> None:
    auth_service, token_service, session_repository, refresh_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    refresh_token_antigo = login_data["refresh_token"]
    sessao_antiga_id = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        refresh_token_antigo,
    ).session_id
    relogio.CurrentTime += timedelta(seconds=1801)

    primeiro_refresh = auth_service.refresh(refresh_token_antigo)

    assert primeiro_refresh["success"] is True

    access_token_s1 = primeiro_refresh["data"]["access_token"]
    refresh_token_novo = primeiro_refresh["data"]["refresh_token"]
    refresh_record_novo = BuscarRegistroRefresh(refresh_repository, token_service, refresh_token_novo)
    sessao_nova_id = refresh_record_novo.session_id

    assert sessao_nova_id != sessao_antiga_id
    # O access token de S1 autentica antes do reuse.
    assert auth_service.get_authenticated_context(access_token_s1) is not None

    relogio.CurrentTime += timedelta(minutes=1)

    replay = auth_service.refresh(refresh_token_antigo)

    refresh_record_antigo_atualizado = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        refresh_token_antigo,
    )
    refresh_record_novo_atualizado = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        refresh_token_novo,
    )
    sessao_antiga = session_repository.get_by_id(sessao_antiga_id)
    sessao_nova = session_repository.get_by_id(sessao_nova_id)

    assert replay["success"] is False
    assert replay["error"]["code"] == AUTH_REFRESH_FAILED_CODE
    assert refresh_record_antigo_atualizado.status == RefreshTokenStatus.REUSED
    assert refresh_record_novo_atualizado.status != RefreshTokenStatus.ACTIVE
    assert sessao_antiga.status == SessionStatus.COMPROMISED
    assert sessao_nova.status == SessionStatus.COMPROMISED
    # O token continua criptograficamente valido; quem o rejeita e a sessao.
    assert (
        token_service.validate_access_token(access_token_s1, current_time=relogio.CurrentTime)
        is not None
    )
    assert auth_service.get_authenticated_context(access_token_s1) is None


def test_ReuseContemCadeiaDeTresSessoes() -> None:
    auth_service, token_service, session_repository, refresh_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    refresh_token_r0 = login_data["refresh_token"]

    relogio.CurrentTime += timedelta(seconds=1801)
    primeiro = auth_service.refresh(refresh_token_r0)

    assert primeiro["success"] is True

    refresh_token_r1 = primeiro["data"]["refresh_token"]
    relogio.CurrentTime += timedelta(seconds=1801)
    segundo = auth_service.refresh(refresh_token_r1)

    assert segundo["success"] is True

    refresh_token_r2 = segundo["data"]["refresh_token"]
    sessoes_da_cadeia = {
        BuscarRegistroRefresh(refresh_repository, token_service, token).session_id
        for token in (refresh_token_r0, refresh_token_r1, refresh_token_r2)
    }

    assert len(sessoes_da_cadeia) == 3

    relogio.CurrentTime += timedelta(minutes=1)
    replay = auth_service.refresh(refresh_token_r0)

    assert replay["success"] is False

    for token in (refresh_token_r1, refresh_token_r2):
        registro = BuscarRegistroRefresh(refresh_repository, token_service, token)

        assert registro.status != RefreshTokenStatus.ACTIVE

    assert BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        refresh_token_r0,
    ).status == RefreshTokenStatus.REUSED

    for session_id in sessoes_da_cadeia:
        assert session_repository.get_by_id(session_id).status == SessionStatus.COMPROMISED


def test_ReuseNaoAlcancaSessaoIndependenteDoMesmoUsuario() -> None:
    auth_service, token_service, session_repository, refresh_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_cadeia = LoginValido(auth_service, usuario)
    login_independente = LoginValido(auth_service, usuario)
    refresh_token_r0 = login_cadeia["refresh_token"]
    refresh_token_independente = login_independente["refresh_token"]
    sessao_independente_id = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        refresh_token_independente,
    ).session_id

    relogio.CurrentTime += timedelta(seconds=1801)

    assert auth_service.refresh(refresh_token_r0)["success"] is True

    relogio.CurrentTime += timedelta(minutes=1)

    assert auth_service.refresh(refresh_token_r0)["success"] is False

    sessao_independente = session_repository.get_by_id(sessao_independente_id)
    registro_independente = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        refresh_token_independente,
    )

    # A sessao independente tambem venceu por inatividade, mas nao foi comprometida:
    # a contencao acompanha a cadeia, nao o usuario.
    assert sessao_independente.status != SessionStatus.COMPROMISED
    assert registro_independente.status == RefreshTokenStatus.ACTIVE
    # E o fluxo dela continua funcionando.
    assert auth_service.refresh(refresh_token_independente)["success"] is True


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
