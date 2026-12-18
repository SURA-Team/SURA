"""Aviso de situacao e lotacao ao Chat (`syncChatMember`, SPEC-022, T037).

O aviso sai depois do commit de `completeMyRegistration`, de `transferUser` (so com troca
de propriedade) e de `inactivateUser` (depois de confirmada a revogacao), com o estado
atual e o `effectiveAt`. Com o Chat fora, a operacao conclui e o log traz
`chat_member_sync_failed`, com a correlacao e sem dado pessoal; ate 3 tentativas
(pesquisa da SPEC-022, R3).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import httpx
import pytest
from sura_common.service_auth import ServiceTokenProvider, ServiceTokenUnavailableError

from users_api.application.errors import (
    AuthorizationCacheUnavailableError,
    SessionRevocationUnavailableError,
    UserInvalidStateError,
)
from users_api.application.ports.chat_member_sync import (
    ChatMemberState,
    ChatMemberStatus,
)
from users_api.application.ports.invitation import StructureUnavailableError
from users_api.application.self_registration_service import SelfRegistrationService
from users_api.application.user_inactivation_service import UserInactivationService
from users_api.application.user_transfer_service import UserTransferService
from users_api.domain.inactivation import InactivatedUser
from users_api.domain.permissions import (
    USERS_INACTIVATE,
    USERS_TRANSFER,
    GrantedPermission,
    Principal,
)
from users_api.domain.property_managers import PropertyManagerChangeResult
from users_api.domain.registration import PersonalAddress, PersonalData, Registration
from users_api.domain.transfer import (
    Requester,
    TransferRequest,
    TransferResult,
    TransferSubject,
)
from users_api.domain.user import UserStatus
from users_api.domain.user_query import OfficialLinkIds, UserRecord
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.clients.chat_api_member_sync import (
    SYNC_FAILED_EVENT,
    ChatApiMemberSync,
)
from users_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from users_api.infrastructure.clients.service_token import build_service_token_provider
from users_api.settings import load_users_settings

USER_ID = "user-1"
CORRELATION_ID = "corr-chat-1"
TOKEN = "token-secreto-do-usuario"
EMAIL = "adriana.almeida@exemplo.com"
FIRST_NAME = "Adriana"
LAST_NAME = "Almeida"
PHONE = "11987654321"
CPF = "52998224725"
START = datetime(2026, 12, 1, 13, 0, tzinfo=UTC)
OLD_LINK = OfficialLinkIds("property-1", "sector-1", "job-1")
LOGGER_NAME = "teste.users_api.chat_member_sync"


class Clock:
    """Relogio que avanca um segundo a cada leitura, para distinguir os momentos."""

    def __init__(self) -> None:
        self.calls = 0

    def __call__(self) -> datetime:
        self.calls += 1
        return START + timedelta(seconds=self.calls)


class Events:
    """Linha do tempo compartilhada pelos dubles: commits e avisos, na ordem."""

    def __init__(self) -> None:
        self.items: list[tuple[str, object]] = []

    def add(self, name: str, value: object = None) -> None:
        self.items.append((name, value))

    def names(self) -> list[str]:
        return [name for name, _ in self.items]

    def value(self, name: str) -> object:
        [value] = [value for item, value in self.items if item == name]
        return value


class FakeChatMembers:
    def __init__(self, events: Events) -> None:
        self.events = events
        self.calls: list[tuple[ChatMemberState, str | None]] = []

    def sync(self, state: ChatMemberState, correlation_id: str | None) -> None:
        self.calls.append((state, correlation_id))
        self.events.add("sync", state)


def _record(status: UserStatus = UserStatus.ACTIVE, link: OfficialLinkIds | None = OLD_LINK) -> UserRecord:
    return UserRecord(
        user_id=USER_ID,
        email=EMAIL,
        status=status,
        created_at=START - timedelta(days=10),
        first_name=FIRST_NAME,
        last_name=LAST_NAME,
        admission_date=None,
        link=link,
        inviter=None,
        sent_at=None,
        expires_at=None,
    )


class FakeUsers:
    def __init__(self, record: UserRecord | None) -> None:
        self.record = record

    def get(self, user_id: str) -> UserRecord | None:
        return self.record


def _chat_client(
    handler: Callable[[httpx.Request], httpx.Response],
    *,
    retries: int | None = None,
    failure_threshold: int = 5,
    logger: logging.Logger | None = None,
    service_tokens: ServiceTokenProvider | None = None,
    circuit_breaker: CircuitBreaker | None = None,
) -> ChatApiMemberSync:
    settings = load_users_settings({})

    return ChatApiMemberSync(
        client=httpx.Client(
            base_url=settings.chat_api_base_url, transport=httpx.MockTransport(handler)
        ),
        circuit_breaker=circuit_breaker
        or CircuitBreaker(failure_threshold=failure_threshold, reset_timeout_seconds=30),
        max_retries=settings.chat_api_max_retries if retries is None else retries,
        env="test",
        logger=logger or logging.getLogger(LOGGER_NAME),
        service_tokens=service_tokens,
    )


def _chat_down(calls: list[httpx.Request]) -> Callable[[httpx.Request], httpx.Response]:
    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        raise httpx.ConnectError("chat fora")

    return handler


def _failure_logs(caplog: pytest.LogCaptureFixture) -> list[dict]:
    return [
        json.loads(record.getMessage())
        for record in caplog.records
        if record.name == LOGGER_NAME
    ]


def _assert_no_personal_data(caplog: pytest.LogCaptureFixture) -> None:
    for value in (EMAIL, FIRST_NAME, LAST_NAME, PHONE, CPF, TOKEN, USER_ID, "property-"):
        assert value not in caplog.text


# --- Estado enviado ---------------------------------------------------------------


def test_AtivoLevaAPropriedadeDoVinculoVigente() -> None:
    state = ChatMemberState.from_record(_record(), START)

    assert state == ChatMemberState(USER_ID, ChatMemberStatus.ACTIVE, "property-1", START)


def test_AtivoSemVinculoLevaPropriedadeNula() -> None:
    state = ChatMemberState.from_record(_record(link=None), START)

    assert state == ChatMemberState(USER_ID, ChatMemberStatus.ACTIVE, None, START)


def test_InativoLevaPropriedadeNula() -> None:
    state = ChatMemberState.from_record(_record(UserStatus.INACTIVE), START)

    assert state == ChatMemberState(USER_ID, ChatMemberStatus.INACTIVE, None, START)


@pytest.mark.parametrize(
    "status",
    [UserStatus.REGISTRATION_PENDING, UserStatus.BLOCKED, UserStatus.INVITED],
)
def test_SituacoesForaDeAtivoEInativoNaoSaoEnviadas(status: UserStatus) -> None:
    assert ChatMemberState.from_record(_record(status), START) is None


# --- Cliente de syncChatMember ------------------------------------------------------


def test_AvisoUsaPutComOEstadoEACorrelacaoSemToken() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(204)

    _chat_client(handler).sync(
        ChatMemberState(USER_ID, ChatMemberStatus.ACTIVE, "property-2", START), CORRELATION_ID
    )

    [request] = requests
    assert request.method == "PUT"
    assert request.url.host == "localhost"
    assert request.url.port == 8040
    assert request.url.path == f"/api/v1/chat/members/{USER_ID}"
    assert request.headers["X-Correlation-ID"] == CORRELATION_ID
    # Sem `SERVICE_CLIENT_SECRET`, sem token de servico (ADR-031); nunca o token do usuario.
    assert "Authorization" not in request.headers
    assert json.loads(request.content) == {
        "status": "active",
        "propertyId": "property-2",
        "effectiveAt": "2026-12-01T13:00:00Z",
    }


def test_InativacaoEnviaPropriedadeNula() -> None:
    bodies: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(204)

    _chat_client(handler).sync(ChatMemberState.inactive(USER_ID, START), None)

    assert bodies == [{"status": "inactive", "propertyId": None, "effectiveAt": "2026-12-01T13:00:00Z"}]


def test_IdentificadorComBarraOuPontoFicaNumSoSegmento() -> None:
    paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.raw_path.decode())
        return httpx.Response(204)

    _chat_client(handler).sync(ChatMemberState.inactive("../x", START), None)

    assert paths == ["/api/v1/chat/members/%2E%2E%2Fx"]


def test_PadraoDoSettingsETimeoutDe2sEAte3Tentativas() -> None:
    settings = load_users_settings({})

    assert settings.chat_api_base_url == "http://localhost:8040/api/v1"
    assert settings.chat_api_timeout_seconds == 2.0
    assert settings.chat_api_max_retries + 1 == 3
    assert load_users_settings({"CHAT_API_BASE_URL": "http://chat-api:8040/api/v1"}).chat_api_base_url == (
        "http://chat-api:8040/api/v1"
    )


def test_ChatForaETentadoAte3VezesENaoLanca(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, logger=LOGGER_NAME)
    calls: list[httpx.Request] = []

    _chat_client(_chat_down(calls)).sync(ChatMemberState.inactive(USER_ID, START), CORRELATION_ID)

    assert len(calls) == 3
    [record] = _failure_logs(caplog)
    assert record["eventType"] == SYNC_FAILED_EVENT == "chat_member_sync_failed"
    assert record["dependency"] == "chat-api"
    assert record["reason"] == "network_error"
    assert record["attempts"] == 3
    assert record["correlationId"] == CORRELATION_ID
    _assert_no_personal_data(caplog)


def test_TimeoutTambemETentadoDeNovo(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, logger=LOGGER_NAME)
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        raise httpx.ReadTimeout("demorou")

    _chat_client(handler).sync(ChatMemberState.inactive(USER_ID, START), CORRELATION_ID)

    assert len(calls) == 3
    [record] = _failure_logs(caplog)
    assert record["errorType"] == "ReadTimeout"


def test_ErroDoServidorETentadoAte3Vezes(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, logger=LOGGER_NAME)
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503)

    _chat_client(handler).sync(ChatMemberState.inactive(USER_ID, START), CORRELATION_ID)

    assert len(calls) == 3
    [record] = _failure_logs(caplog)
    assert record["reason"] == "http_status"
    assert record["statusCode"] == 503
    assert record["attempts"] == 3


def test_SucessoNaTerceiraTentativaNaoRegistraFalha(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, logger=LOGGER_NAME)
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) < 3:
            raise httpx.ConnectError("oscilou")
        return httpx.Response(204)

    _chat_client(handler).sync(ChatMemberState.inactive(USER_ID, START), CORRELATION_ID)

    assert len(calls) == 3
    assert _failure_logs(caplog) == []


def test_RecusaDoChatNaoETentadaDeNovoNemAbreOCircuito(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, logger=LOGGER_NAME)
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(400)

    client = _chat_client(handler, failure_threshold=1)
    for _ in range(2):
        client.sync(ChatMemberState.inactive(USER_ID, START), CORRELATION_ID)

    assert len(calls) == 2
    assert [record["statusCode"] for record in _failure_logs(caplog)] == [400, 400]


def test_CircuitoAbertoNaoChamaOChatERegistraAFalha(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, logger=LOGGER_NAME)
    calls: list[httpx.Request] = []
    client = _chat_client(_chat_down(calls), failure_threshold=1)

    client.sync(ChatMemberState.inactive(USER_ID, START), CORRELATION_ID)
    client.sync(ChatMemberState.inactive(USER_ID, START), "corr-2")

    assert len(calls) == 3
    last = _failure_logs(caplog)[-1]
    assert last["eventType"] == SYNC_FAILED_EVENT
    assert last["reason"] == "circuit_open"
    assert last["attempts"] == 0
    assert last["correlationId"] == "corr-2"


# --- Token de servico (ADR-031; SPEC-022, T086) ---------------------------------------

SERVICE_SECRET = "segredo-do-usuarios-de-teste-com-mais-de-32-caracteres"


class FakeTokens:
    """Auth API de mentira: emite `token-1`, `token-2`... e guarda os destinos pedidos."""

    def __init__(self, error: ServiceTokenUnavailableError | None = None) -> None:
        self.audiences: list[str] = []
        self.error = error

    def __call__(self, body: dict, correlation_id: str | None) -> dict:
        if self.error is not None:
            raise self.error
        self.audiences.append(body["audience"])
        return {"data": {"serviceToken": f"token-{len(self.audiences)}", "expiresIn": 900}}


def _tokens(fake: FakeTokens) -> ServiceTokenProvider:
    # Sem a espera depois de falha, testada no sura-common: aqui conta o aviso ao Chat.
    return ServiceTokenProvider(
        service_id="usuarios",
        service_secret=SERVICE_SECRET,
        request_token=fake,
        failure_backoff_seconds=0,
    )


def test_ComProvedorOAvisoLevaOTokenDeServicoParaOChat() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(204)

    fake = FakeTokens()
    client = _chat_client(handler, service_tokens=_tokens(fake))
    client.sync(ChatMemberState.inactive(USER_ID, START), CORRELATION_ID)
    client.sync(ChatMemberState.inactive(USER_ID, START), "corr-2")

    assert [request.headers["Authorization"] for request in requests] == ["Bearer token-1"] * 2
    assert fake.audiences == ["chat"]


def test_TokenRecusadoPeloChatSaiDoCache(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, logger=LOGGER_NAME)
    statuses = iter([401, 204])
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(next(statuses))

    client = _chat_client(handler, service_tokens=_tokens(FakeTokens()))
    client.sync(ChatMemberState.inactive(USER_ID, START), CORRELATION_ID)
    client.sync(ChatMemberState.inactive(USER_ID, START), "corr-2")

    assert [request.headers["Authorization"] for request in requests] == [
        "Bearer token-1",
        "Bearer token-2",
    ]
    assert [record["statusCode"] for record in _failure_logs(caplog)] == [401]


def test_SemTokenDeServicoOAvisoNaoSaiNemAbreOCircuito(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, logger=LOGGER_NAME)
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(204)

    fake = FakeTokens(ServiceTokenUnavailableError(status_code=401))
    client = _chat_client(handler, failure_threshold=1, service_tokens=_tokens(fake))
    client.sync(ChatMemberState.inactive(USER_ID, START), CORRELATION_ID)

    assert requests == []
    [record] = _failure_logs(caplog)
    assert record["eventType"] == SYNC_FAILED_EVENT
    assert record["reason"] == "service_token_unavailable"
    assert record["statusCode"] == 401
    assert record["attempts"] == 0
    assert SERVICE_SECRET not in caplog.text

    # A falha foi na Auth API: o circuito do Chat continua fechado.
    fake.error = None
    client.sync(ChatMemberState.inactive(USER_ID, START), "corr-2")
    assert len(requests) == 1


def test_FalhaDoTokenNoTesteDoCircuitoNaoOTrava(caplog: pytest.LogCaptureFixture) -> None:
    # Circuito meio aberto e Auth API fora: a chamada de teste nao fica reservada (T086).
    caplog.set_level(logging.WARNING, logger=LOGGER_NAME)
    answers = iter(["fora", 204])
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        answer = next(answers)
        if answer == "fora":
            raise httpx.ConnectError("chat fora")
        return httpx.Response(answer)

    now = [0.0]
    circuit_breaker = CircuitBreaker(
        failure_threshold=1, reset_timeout_seconds=30, clock=lambda: now[0]
    )
    fake = FakeTokens()
    tokens = _tokens(fake)
    client = _chat_client(
        handler, retries=0, service_tokens=tokens, circuit_breaker=circuit_breaker
    )

    client.sync(ChatMemberState.inactive(USER_ID, START), CORRELATION_ID)  # abre o circuito
    now[0] = 31  # meio aberto
    tokens.invalidate("chat")  # o token venceu
    fake.error = ServiceTokenUnavailableError(error_type="ConnectTimeout")
    client.sync(ChatMemberState.inactive(USER_ID, START), "corr-2")
    fake.error = None
    client.sync(ChatMemberState.inactive(USER_ID, START), "corr-3")

    assert len(requests) == 2
    assert [record["reason"] for record in _failure_logs(caplog)] == [
        "network_error",
        "service_token_unavailable",
    ]


@pytest.mark.parametrize("env", ["development", "production"])
def test_ForaDeLocalETestOSegredoDoServicoEObrigatorio(env: str) -> None:
    with pytest.raises(ValueError, match="SERVICE_CLIENT_SECRET"):
        load_users_settings({"SURA_ENV": env})

    settings = load_users_settings({"SURA_ENV": env, "SERVICE_CLIENT_SECRET": SERVICE_SECRET})
    assert settings.service_client_secret == SERVICE_SECRET


@pytest.mark.parametrize("env", ["local", "test"])
def test_EmLocalETestOSegredoDoServicoEOpcional(env: str) -> None:
    assert load_users_settings({"SURA_ENV": env}).service_client_secret == ""


def test_SegredoDoServicoLidoDoAmbienteENaoApareceNoRepr() -> None:
    settings = load_users_settings({"SERVICE_CLIENT_SECRET": SERVICE_SECRET})

    assert settings.service_client_secret == SERVICE_SECRET
    assert SERVICE_SECRET not in repr(settings)
    assert build_service_token_provider(load_users_settings({})) is None
    provider = build_service_token_provider(settings)
    assert provider is not None and provider.service_id == "usuarios"


# --- completeMyRegistration ----------------------------------------------------------


class FakeSelfProfileRepository:
    def __init__(self, events: Events, users: FakeUsers, *, fail: bool = False) -> None:
        self.events = events
        self.users = users
        self.fail = fail

    def start_registration(self, user_id: str) -> bool:
        return False

    def complete(self, user_id: str, registration: Registration, now: datetime, before_commit) -> None:
        before_commit()
        if self.fail:
            raise UserInvalidStateError
        self.users.record = _record(UserStatus.ACTIVE)
        self.events.add("commit", now)

    def personal_data(self, user_id: str) -> PersonalData:
        return PersonalData(cpf=CPF, phone=PHONE, address=None, photo_file_id=None, registered_at=START)


class NoStructure:
    def names(self, *args, **kwargs):
        raise StructureUnavailableError


class NoPhotoLinks:
    def link(self, file_id: str, user_id: str) -> None:  # pragma: no cover - sem foto
        raise AssertionError


REGISTRATION = Registration(
    first_name=FIRST_NAME,
    last_name=LAST_NAME,
    cpf=CPF,
    phone=PHONE,
    address=PersonalAddress("01001000", "Praca da Se", "Se", "Sao Paulo", "SP"),
)


def _registration_service(chat, *, fail: bool = False) -> tuple[SelfRegistrationService, Events]:
    events = chat.events if isinstance(chat, FakeChatMembers) else Events()
    users = FakeUsers(_record(UserStatus.REGISTRATION_PENDING))
    service = SelfRegistrationService(
        FakeSelfProfileRepository(events, users, fail=fail),
        users,
        NoStructure(),
        InMemoryAuditTrail(),
        chat,
        clock=Clock(),
    )

    return service, events


def _complete(service: SelfRegistrationService):
    return service.complete(
        Principal(permissions=(), user_id=USER_ID), REGISTRATION, NoPhotoLinks(), TOKEN, CORRELATION_ID
    )


def test_AutocadastroAvisaOChatDepoisDoCommitComOEstadoAtual() -> None:
    chat = FakeChatMembers(Events())
    service, events = _registration_service(chat)

    _complete(service)

    assert events.names() == ["commit", "sync"]
    [(state, correlation_id)] = chat.calls
    assert (state.user_id, state.status, state.property_id) == (USER_ID, ChatMemberStatus.ACTIVE, "property-1")
    assert state.effective_at > events.value("commit")
    assert correlation_id == CORRELATION_ID


def test_AutocadastroQueFalhaNaoAvisaOChat() -> None:
    chat = FakeChatMembers(Events())
    service, _ = _registration_service(chat, fail=True)

    with pytest.raises(UserInvalidStateError):
        _complete(service)

    assert chat.calls == []


def test_AutocadastroConcluiComOChatFora(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, logger=LOGGER_NAME)
    calls: list[httpx.Request] = []
    service, _ = _registration_service(_chat_client(_chat_down(calls)))

    profile = _complete(service)

    assert profile.view.record.status == UserStatus.ACTIVE
    assert len(calls) == 3
    [record] = _failure_logs(caplog)
    assert record["eventType"] == SYNC_FAILED_EVENT
    assert record["correlationId"] == CORRELATION_ID
    _assert_no_personal_data(caplog)


# --- transferUser ---------------------------------------------------------------------


class NoManagerChanges:
    """Responsaveis de propriedade sem efeito (SPEC-013): o assunto aqui e o Chat."""

    def check(self, change, correlation_id: str | None) -> PropertyManagerChangeResult:
        return PropertyManagerChangeResult()

    def apply(
        self, operation_id: str, change, correlation_id: str | None
    ) -> PropertyManagerChangeResult:
        return PropertyManagerChangeResult()

    def names_by_ids(self, user_ids) -> dict[str, str | None]:  # pragma: no cover
        return {}


class FakeTransferRepository:
    def __init__(self, events: Events, users: FakeUsers, subject: TransferSubject) -> None:
        self.events = events
        self.users = users
        self._subject = subject

    def subject(self, user_id: str) -> TransferSubject:
        return self._subject

    def requester(self, user_id: str | None) -> Requester:
        return Requester(link=None, is_admin=True)

    def unknown_roles(self, codes) -> frozenset[str]:
        return frozenset()

    def transfer(self, subject, target, roles, actor_id, now, before_commit) -> TransferResult:
        result = TransferResult(subject.link, subject.roles, subject.roles, now)
        before_commit(result)
        status = UserStatus(subject.status)
        self.users.record = _record(status, target)
        self.events.add("commit", now)
        return result


class FakeTransferStructure:
    def resolve_link(self, *args, **kwargs):
        return None

    def names(self, *args, **kwargs):
        return SimpleNamespace(managers={})


class FakeInvalidator:
    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail

    def invalidate_users(self, user_ids, correlation_id) -> None:
        if self.fail:
            raise AuthorizationCacheUnavailableError


class NoHierarchy:
    def ancestors(self, *args, **kwargs):  # pragma: no cover - quem transfere tem o `admin`
        raise AssertionError


def _transfer(
    chat,
    target: OfficialLinkIds,
    *,
    status: UserStatus = UserStatus.ACTIVE,
    link: OfficialLinkIds | None = OLD_LINK,
    invalidator: FakeInvalidator | None = None,
    roles: tuple[str, ...] | None = None,
) -> Events:
    events = chat.events if isinstance(chat, FakeChatMembers) else Events()
    users = FakeUsers(_record(status, link))
    subject = TransferSubject(USER_ID, status.value, link, frozenset({"recepcao"}))
    service = UserTransferService(
        FakeTransferRepository(events, users, subject),
        users,
        FakeTransferStructure(),
        NoHierarchy(),
        invalidator or FakeInvalidator(),
        InMemoryAuditTrail(),
        chat,
        clock=Clock(),
        property_managers=NoManagerChanges(),
        names=NoManagerChanges(),
    )
    principal = Principal(permissions=(GrantedPermission(USERS_TRANSFER),), user_id="admin-1")
    request = TransferRequest(target.property_id, target.sector_id, target.job_title_id, roles)
    service.transfer(principal, USER_ID, request, TOKEN, CORRELATION_ID)

    return events


def test_TransferenciaDePropriedadeAvisaOChatDepoisDoCommit() -> None:
    chat = FakeChatMembers(Events())

    events = _transfer(chat, OfficialLinkIds("property-2", "sector-9", "job-1"))

    assert events.names() == ["commit", "sync"]
    [(state, correlation_id)] = chat.calls
    assert (state.user_id, state.status, state.property_id) == (USER_ID, ChatMemberStatus.ACTIVE, "property-2")
    assert state.effective_at > events.value("commit")
    assert correlation_id == CORRELATION_ID


def test_TransferenciaNaMesmaPropriedadeNaoAvisaOChat() -> None:
    chat = FakeChatMembers(Events())

    events = _transfer(chat, OfficialLinkIds("property-1", "sector-2", "job-1"))

    assert events.names() == ["commit"]
    assert chat.calls == []


def test_PrimeiroVinculoContaComoTrocaDePropriedade() -> None:
    chat = FakeChatMembers(Events())

    # Sem vinculo, ha troca de cargo: a lista final de perfis vai junto.
    _transfer(chat, OfficialLinkIds("property-2", "sector-1", "job-1"), link=None, roles=("recepcao",))

    [(state, _)] = chat.calls
    assert state.property_id == "property-2"


@pytest.mark.parametrize("status", [UserStatus.REGISTRATION_PENDING, UserStatus.BLOCKED])
def test_TransferenciaDeQuemNaoEstaAtivoNaoAvisaOChat(status: UserStatus) -> None:
    chat = FakeChatMembers(Events())

    _transfer(chat, OfficialLinkIds("property-2", "sector-1", "job-1"), status=status)

    assert chat.calls == []


def test_TransferenciaQueNaoConfirmaNaoAvisaOChat() -> None:
    chat = FakeChatMembers(Events())

    with pytest.raises(AuthorizationCacheUnavailableError):
        _transfer(
            chat,
            OfficialLinkIds("property-2", "sector-1", "job-1"),
            invalidator=FakeInvalidator(fail=True),
        )

    assert chat.calls == []


def test_TransferenciaConcluiComOChatFora(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, logger=LOGGER_NAME)
    calls: list[httpx.Request] = []

    events = _transfer(_chat_client(_chat_down(calls)), OfficialLinkIds("property-2", "sector-1", "job-1"))

    assert events.names() == ["commit"]
    assert len(calls) == 3
    [record] = _failure_logs(caplog)
    assert record["eventType"] == SYNC_FAILED_EVENT
    assert record["correlationId"] == CORRELATION_ID
    _assert_no_personal_data(caplog)


# --- inactivateUser -------------------------------------------------------------------


class FakeInactivationRepository:
    def __init__(self, events: Events, *, resumed: bool = False) -> None:
        self.events = events
        self.resumed = resumed

    def check(self, user_id: str) -> bool:
        return self.resumed

    def start(self, user_id: str, reason: str, now: datetime) -> InactivatedUser:
        self.events.add("start", now)
        return InactivatedUser(
            user_id=user_id,
            email=EMAIL,
            first_name=FIRST_NAME,
            last_name=LAST_NAME,
            created_at=START - timedelta(days=10),
            inactivation_id="inactivation-1",
            reason=reason,
            resumed=self.resumed,
        )

    def confirm_revocation(self, inactivation_id: str, now: datetime) -> None:
        self.events.add("confirm", now)


class FakeRevoker:
    def __init__(self, events: Events, *, fail: bool = False) -> None:
        self.events = events
        self.fail = fail

    def revoke_all(self, user_id: str, idempotency_key: str, correlation_id: str | None) -> None:
        if self.fail:
            raise SessionRevocationUnavailableError
        self.events.add("revoke")


class _AdminRequester:
    """Quem inativa tem o `admin`: as travas do ADR-030 nao sao o assunto aqui."""

    def subject(self, user_id: str):
        return None

    def requester(self, user_id: str | None):
        from users_api.domain.transfer import Requester

        return Requester(None, True)

    def ancestors(self, job_title_id: str, access_token: str, correlation_id: str | None):
        return ()


def _inactivate(chat, *, fail: bool = False, resumed: bool = False) -> tuple[InactivatedUser, Events]:
    events = chat.events if isinstance(chat, FakeChatMembers) else Events()
    service = UserInactivationService(
        FakeInactivationRepository(events, resumed=resumed),
        FakeRevoker(events, fail=fail),
        InMemoryAuditTrail(),
        chat,
        clock=Clock(),
        property_managers=NoManagerChanges(),
        names=NoManagerChanges(),
        transfers=_AdminRequester(),
        hierarchy=_AdminRequester(),
    )
    principal = Principal(permissions=(GrantedPermission(USERS_INACTIVATE),), user_id="admin-1")

    return service.inactivate(principal, USER_ID, "Desligamento", CORRELATION_ID), events


@pytest.mark.parametrize("resumed", [False, True])
def test_InativacaoAvisaOChatDepoisDeConfirmadaARevogacao(resumed: bool) -> None:
    chat = FakeChatMembers(Events())

    _, events = _inactivate(chat, resumed=resumed)

    assert events.names() == ["start", "revoke", "confirm", "sync"]
    [(state, correlation_id)] = chat.calls
    assert state == ChatMemberState.inactive(USER_ID, events.value("confirm"))
    assert state.property_id is None
    assert state.effective_at > events.value("start")
    assert correlation_id == CORRELATION_ID


def test_InativacaoSemRevogacaoConfirmadaNaoAvisaOChat() -> None:
    chat = FakeChatMembers(Events())

    with pytest.raises(SessionRevocationUnavailableError):
        _inactivate(chat, fail=True)

    assert chat.calls == []


def test_InativacaoConcluiComOChatFora(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, logger=LOGGER_NAME)
    calls: list[httpx.Request] = []

    user, events = _inactivate(_chat_client(_chat_down(calls)))

    assert user.user_id == USER_ID
    assert events.names() == ["start", "revoke", "confirm"]
    assert len(calls) == 3
    [record] = _failure_logs(caplog)
    assert record["eventType"] == SYNC_FAILED_EVENT
    assert record["correlationId"] == CORRELATION_ID
    _assert_no_personal_data(caplog)
