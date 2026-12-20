"""Cliente de countPropertyUserLinks do Servico de Usuarios (ADR-016, HLD geral 5.4)."""

from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest

from org_api.application.errors import DependencyForbiddenError
from org_api.application.ports.collaborator_counter import (
    CollaboratorCountUnavailableError,
    PropertyLinkCount,
)
from org_api.infrastructure.clients import (
    CircuitBreaker,
    UsersApiCollaboratorCounter,
    UsersApiLinkCountClient,
)

Handler = Callable[[httpx.Request], httpx.Response]


def _client(
    handler: Handler,
    breaker: CircuitBreaker | None = None,
    base_url: str = "http://users-api/api/v1",
) -> UsersApiLinkCountClient:
    return UsersApiLinkCountClient(
        client=httpx.Client(base_url=base_url, transport=httpx.MockTransport(handler)),
        circuit_breaker=breaker or CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
    )


def _ok_for(request: httpx.Request) -> httpx.Response:
    ids = request.url.params.get_list("propertyId")
    items = [{"propertyId": pid, "collaboratorsCount": index * 10} for index, pid in enumerate(ids)]
    return httpx.Response(200, json={"success": True, "data": {"items": items}})


def _counter(
    client: UsersApiLinkCountClient,
    correlation_id: str | None = "corr-1",
) -> UsersApiCollaboratorCounter:
    return client.for_request("token-usuario", correlation_id)


def test_ContaAsPropriedadesEmUmaChamadaComTokenECorrelacao() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok_for(request)

    counts = _counter(_client(handler)).count_active_collaborators(["p-1", "p-2", "p-1"])

    assert counts == {"p-1": 0, "p-2": 10}
    [request] = seen
    assert request.url.path == "/api/v1/users/link-counts"
    assert request.url.params.get_list("propertyId") == ["p-1", "p-2"]
    assert request.headers["Authorization"] == "Bearer token-usuario"
    assert request.headers["X-Correlation-ID"] == "corr-1"


def test_BaseSemPrefixoChamaARotaDoMock() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.path)
        return _ok_for(request)

    _counter(_client(handler, base_url="http://toxiproxy:8668")).count_active_collaborators(["p"])

    assert seen == ["/users/link-counts"]


def test_ListaVaziaNaoChamaOServico() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("nao deveria chamar")

    assert _counter(_client(handler)).count_active_collaborators([]) == {}


def test_MaisDe100PropriedadesSaoDivididasEmChamadasDeAte100() -> None:
    sizes: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sizes.append(len(request.url.params.get_list("propertyId")))
        return _ok_for(request)

    ids = [f"p-{index}" for index in range(150)]
    counts = _counter(_client(handler)).count_active_collaborators(ids)

    assert sizes == [100, 50]
    assert set(counts) == set(ids)


def test_RepeteUmaVezDepoisDeFalhaDeRede() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        if len(attempts) == 1:
            raise httpx.ConnectError("queda", request=request)
        return _ok_for(request)

    assert _counter(_client(handler)).count_active_collaborators(["p-1"]) == {"p-1": 0}
    assert len(attempts) == 2


def test_TimeoutNasDuasTentativasTornaAContagemIndisponivel() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        raise httpx.ReadTimeout("lento", request=request)

    with pytest.raises(CollaboratorCountUnavailableError):
        _counter(_client(handler)).count_active_collaborators(["p-1"])

    assert len(attempts) == 2


def test_Erro5xxERepetidoEDepoisIndisponivel() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        return httpx.Response(503, json={})

    with pytest.raises(CollaboratorCountUnavailableError):
        _counter(_client(handler)).count_active_collaborators(["p-1"])

    assert len(attempts) == 2


def test_CircuitoAbreDepoisDoLimiteEOServicoDeixaDeSerChamado() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        raise httpx.ConnectError("queda", request=request)

    breaker = CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30)
    counter = _counter(_client(handler, breaker))

    for _ in range(3):
        with pytest.raises(CollaboratorCountUnavailableError):
            counter.count_active_collaborators(["p-1"])

    assert breaker.is_open
    assert len(attempts) == 4  # duas chamadas com retentativa; a terceira nem sai


@pytest.mark.parametrize("status_code", [400, 401, 403])
def test_Recusa4xxEIndisponivelSemAbrirOCircuito(status_code: int) -> None:
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    client = _client(lambda request: httpx.Response(status_code, json={}), breaker)

    with pytest.raises(CollaboratorCountUnavailableError):
        _counter(client).count_active_collaborators(["p-1"])

    assert not breaker.is_open


@pytest.mark.parametrize(
    "body",
    [
        {"success": True, "data": {"items": [{"propertyId": "outra", "collaboratorsCount": 1}]}},
        {"success": True, "data": {"items": [{"propertyId": "p-1", "collaboratorsCount": -1}]}},
        {"success": True, "data": {"items": [{"propertyId": "p-1", "collaboratorsCount": "1"}]}},
        {"success": True, "data": {"items": [{"propertyId": "p-1", "collaboratorsCount": True}]}},
        {"success": True, "data": {"items": "p-1"}},
        {"success": True},
    ],
)
def test_RespostaForaDoContratoEFalhaDoServico(body: object) -> None:
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    client = _client(lambda request: httpx.Response(200, json=body), breaker)

    with pytest.raises(CollaboratorCountUnavailableError):
        _counter(client).count_active_collaborators(["p-1"])

    assert breaker.is_open


def test_SemCorrelacaoNaoEnviaOCabecalho() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok_for(request)

    _counter(_client(handler), correlation_id=None).count_active_collaborators(["p-1"])

    assert "X-Correlation-ID" not in seen[0].headers


class _Relogio:
    """Relogio dos testes do cache: avanca so quando o teste manda."""

    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def _client_com_cache(handler: Handler, ttl: float, clock: _Relogio) -> UsersApiLinkCountClient:
    return UsersApiLinkCountClient(
        client=httpx.Client(
            base_url="http://users-api/api/v1", transport=httpx.MockTransport(handler)
        ),
        circuit_breaker=CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
        cache_ttl_seconds=ttl,
        clock=clock,
    )


def _handler_que_conta(calls: list[list[str]]) -> Handler:
    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.params.get_list("propertyId"))
        return _ok_for(request)

    return handler


def test_SegundaConsultaDentroDaValidadeDoCacheNaoChamaOServicoDeUsuarios() -> None:
    calls: list[list[str]] = []
    clock = _Relogio()
    counter = _counter(_client_com_cache(_handler_que_conta(calls), ttl=30, clock=clock))

    first = counter.count_active_collaborators(["p-1", "p-2"])
    clock.now += 29
    second = counter.count_active_collaborators(["p-1", "p-2"])

    assert second == first
    assert calls == [["p-1", "p-2"]]


def test_DepoisDaValidadeDoCacheOServicoDeUsuariosEConsultadoDeNovo() -> None:
    calls: list[list[str]] = []
    clock = _Relogio()
    counter = _counter(_client_com_cache(_handler_que_conta(calls), ttl=30, clock=clock))

    counter.count_active_collaborators(["p-1"])
    clock.now += 30
    counter.count_active_collaborators(["p-1"])

    assert calls == [["p-1"], ["p-1"]]


def test_SoAsPropriedadesForaDoCacheSaoPedidas() -> None:
    calls: list[list[str]] = []
    counter = _counter(_client_com_cache(_handler_que_conta(calls), ttl=30, clock=_Relogio()))

    counter.count_active_collaborators(["p-1"])
    counts = counter.count_active_collaborators(["p-1", "p-2"])

    assert calls == [["p-1"], ["p-2"]]
    assert set(counts) == {"p-1", "p-2"}


def test_SemValidadeConfiguradaOCacheFicaDesligado() -> None:
    calls: list[list[str]] = []
    counter = _counter(_client_com_cache(_handler_que_conta(calls), ttl=0, clock=_Relogio()))

    counter.count_active_collaborators(["p-1"])
    counter.count_active_collaborators(["p-1"])

    assert calls == [["p-1"], ["p-1"]]


def test_FalhaDoServicoNaoEntraNoCache() -> None:
    answers = iter([httpx.Response(503), httpx.Response(503)])
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        try:
            return next(answers)
        except StopIteration:
            return _ok_for(request)

    counter = _counter(_client_com_cache(handler, ttl=30, clock=_Relogio()))

    with pytest.raises(CollaboratorCountUnavailableError):
        counter.count_active_collaborators(["p-1"])

    assert counter.count_active_collaborators(["p-1"]) == {"p-1": 0}


def _vinculos(
    calls: list[list[str]], linked: int = 3, pending: object = 2
) -> Callable[[httpx.Request], httpx.Response]:
    def handler(request: httpx.Request) -> httpx.Response:
        ids = request.url.params.get_list("propertyId")
        calls.append(ids)
        items = [
            {"propertyId": pid, "collaboratorsCount": linked, "pendingInvitationsCount": pending}
            for pid in ids
        ]
        return httpx.Response(200, json={"success": True, "data": {"items": items}})

    return handler


def test_VinculosDaPropriedadePulamOCacheEOAtualizam() -> None:
    calls: list[list[str]] = []
    clock = _Relogio()
    counter = _counter(_client_com_cache(_vinculos(calls), ttl=30, clock=clock))

    counter.count_active_collaborators(["p-1"])
    links = counter.count_property_links(["p-1"])
    counter.count_active_collaborators(["p-1"])

    assert links == {"p-1": PropertyLinkCount(3, 2)}
    assert calls == [["p-1"], ["p-1"]]


def test_VinculosDaPropriedadeSaoPedidosEmBlocosDeCem() -> None:
    calls: list[list[str]] = []
    ids = [f"p-{index}" for index in range(101)]

    links = _counter(_client(_vinculos(calls))).count_property_links([*ids, "p-0"])

    assert list(links) == ids
    assert [len(call) for call in calls] == [100, 1]


def test_SemPropriedadesOsVinculosNaoSaoConsultados() -> None:
    calls: list[list[str]] = []

    assert _counter(_client(_vinculos(calls))).count_property_links([]) == {}
    assert calls == []


@pytest.mark.parametrize("pending", [None, -1, True, "2"])
def test_VinculosComConvitesForaDoContratoSaoIndisponibilidade(pending: object) -> None:
    counter = _counter(_client(_vinculos([], pending=pending)))

    with pytest.raises(CollaboratorCountUnavailableError):
        counter.count_property_links(["p-1"])


def test_VinculosSemAContagemDeConvitesSaoIndisponibilidade() -> None:
    with pytest.raises(CollaboratorCountUnavailableError):
        _counter(_client(_ok_for)).count_property_links(["p-1"])


def _forbidden(required: str = "users.links.read") -> httpx.Response:
    return httpx.Response(
        403,
        json={
            "success": False,
            "error": {
                "code": "FORBIDDEN",
                "message": "Sem permissão.",
                "details": {"requiredPermission": required},
            },
        },
    )


def test_403DoServicoDeUsuariosVemComAPermissaoExigida() -> None:
    # SPEC-020, D6; DEC-016, q3: as operacoes que dependem da consulta respondem 403.
    with pytest.raises(CollaboratorCountUnavailableError) as error:
        _counter(_client(lambda _: _forbidden())).count_active_collaborators(["p-1"])

    cause = error.value.__cause__
    assert isinstance(cause, DependencyForbiddenError)
    assert cause.required_permission == "users.links.read"


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(403, json={"success": False}),
        httpx.Response(403, json={"error": {"code": "OUTRO", "details": {"requiredPermission": "x"}}}),
        httpx.Response(403, text="sem json"),
        httpx.Response(401, json={"error": {"code": "FORBIDDEN", "details": {"requiredPermission": "x"}}}),
    ],
)
def test_RecusaSemOFormatoDoAdr019ContinuaIndisponibilidade(response: httpx.Response) -> None:
    with pytest.raises(CollaboratorCountUnavailableError) as error:
        _counter(_client(lambda _: response)).count_active_collaborators(["p-1"])

    assert not isinstance(error.value.__cause__, DependencyForbiddenError)
