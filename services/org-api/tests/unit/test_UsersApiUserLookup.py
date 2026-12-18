"""Cliente de `lookupUsersByIds` do Servico de Usuarios (SPEC-013, T015; research D3 e D4)."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest

from org_api.api import dependencies
from org_api.application.ports.user_lookup import (
    UserLookupItem,
    UserLookupUnavailableError,
)
from org_api.domain.history import HistoryActor, job_title_entries
from org_api.domain.job_title import JobTitle, JobTitleData
from org_api.infrastructure.clients import CircuitBreaker, UsersApiUserLookupClient
from org_api.settings import load_org_settings

Handler = Callable[[httpx.Request], httpx.Response]


def _client(handler: Handler, breaker: CircuitBreaker | None = None) -> UsersApiUserLookupClient:
    return UsersApiUserLookupClient(
        client=httpx.Client(
            base_url="http://users-api/api/v1", transport=httpx.MockTransport(handler)
        ),
        circuit_breaker=breaker or CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
    )


def _ok(*items: dict[str, Any]) -> httpx.Response:
    return httpx.Response(200, json={"success": True, "data": {"items": list(items)}})


def test_ConsultaPelosIdsSemTokenComCorrelacaoEPropertyId() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok(
            {"id": "user-10", "name": "Ana Prado", "managerCandidate": True},
            {"id": "user-20", "managerCandidate": False},
        )

    found = _client(handler).for_request("corr-1").lookup(
        ["user-10", "user-20", "user-99"], "property-1"
    )

    assert found == {
        "user-10": UserLookupItem("user-10", "Ana Prado", True),
        "user-20": UserLookupItem("user-20", None, False),
    }
    [request] = seen
    assert request.method == "GET"
    assert request.url.path == "/api/v1/users/lookup"
    assert request.url.params.multi_items() == [
        ("id", "user-10"),
        ("id", "user-20"),
        ("id", "user-99"),
        ("propertyId", "property-1"),
    ]
    assert "Authorization" not in request.headers
    assert request.headers["X-Correlation-ID"] == "corr-1"


def test_SemPropertyIdNaoEnviaOParametro() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok()

    assert _client(handler).for_request(None).lookup(["user-10"]) == {}
    assert seen[0].url.params.multi_items() == [("id", "user-10")]
    assert "X-Correlation-ID" not in seen[0].headers


def test_ListaVaziaNaoChamaOServico() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("nao deveria chamar")

    assert _client(handler).for_request("corr-1").lookup([]) == {}


def test_DivideEmLotesDe100IdentificadoresSemRepetir() -> None:
    seen: list[list[str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        ids = request.url.params.get_list("id")
        seen.append(ids)
        return _ok(*({"id": user_id, "managerCandidate": False} for user_id in ids))

    ids = [f"user-{n}" for n in range(1, 151)] + ["user-1"]
    found = _client(handler).for_request("corr-1").lookup(ids)

    assert [len(batch) for batch in seen] == [100, 50]
    assert len(found) == 150


@pytest.mark.parametrize("status", [500, 503, 400, 401])
def test_RespostaDeErroViraIndisponibilidade(status: int) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json={"success": False})

    with pytest.raises(UserLookupUnavailableError):
        _client(handler).for_request("corr-1").lookup(["user-10"])


def test_FalhaDeRedeViraIndisponibilidadeDepoisDaRetentativa() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        raise httpx.ConnectError("sem rede")

    with pytest.raises(UserLookupUnavailableError):
        _client(handler).for_request("corr-1").lookup(["user-10"])

    assert len(calls) == 2


def test_RespostaEmFormatoInvalidoViraIndisponibilidade() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"success": True, "data": {"items": [{"id": 10}]}})

    with pytest.raises(UserLookupUnavailableError):
        _client(handler).for_request("corr-1").lookup(["user-10"])


def test_CircuitoAbertoNaoChamaOServico() -> None:
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(500)

    client = _client(handler, breaker)
    with pytest.raises(UserLookupUnavailableError):
        client.for_request("corr-1").lookup(["user-10"])
    calls.clear()

    with pytest.raises(UserLookupUnavailableError):
        client.for_request("corr-1").lookup(["user-10"])

    assert calls == []


# SPEC-009 (T015): setor, situacao e colaborador do setor.


def test_EnviaOSetorELeASituacaoEOColaboradorDoSetor() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok(
            {
                "id": "user-10",
                "name": "Ana Prado",
                "managerCandidate": False,
                "status": "active",
                "sectorCollaborator": True,
            },
            {"id": "user-20", "managerCandidate": False, "status": "blocked", "sectorCollaborator": False},
        )

    found = _client(handler).for_request("corr-9").lookup(
        ["user-10", "user-20"], property_id="property-1", sector_id="sector-a"
    )

    assert seen[0].url.params.get_list("sectorId") == ["sector-a"]
    assert seen[0].url.params.get_list("propertyId") == ["property-1"]
    assert found["user-10"] == UserLookupItem(
        id="user-10",
        name="Ana Prado",
        manager_candidate=False,
        status="active",
        sector_collaborator=True,
    )
    assert (found["user-20"].status, found["user-20"].sector_collaborator) == ("blocked", False)


def test_SemSetorNaoEnviaOParametroENaoTrazColaborador() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok({"id": "user-10", "managerCandidate": True, "status": "active"})

    found = _client(handler).for_request(None).lookup(["user-10"], property_id="property-1")

    assert "sectorId" not in seen[0].url.params
    assert found["user-10"].sector_collaborator is None


@pytest.mark.parametrize(
    "item",
    [
        {"id": "user-10", "managerCandidate": True, "status": 1},
        {"id": "user-10", "managerCandidate": True, "status": "active", "sectorCollaborator": "sim"},
    ],
)
def test_SituacaoOuColaboradorEmFormatoInvalidoViraIndisponibilidade(item) -> None:
    client = _client(lambda request: _ok(item))

    with pytest.raises(UserLookupUnavailableError):
        client.for_request(None).lookup(["user-10"], property_id="p-1", sector_id="s-1")


def test_LePropriedadeECargoDoVinculoQuandoVem() -> None:
    # SPEC-013, research D10: opcionais, ausentes sem vinculo.
    def handler(request: httpx.Request) -> httpx.Response:
        return _ok(
            {
                "id": "user-10",
                "name": "Ana Prado",
                "managerCandidate": True,
                "propertyId": "property-1",
                "jobTitleId": "jt-gerente",
            },
            {"id": "user-20", "name": "Bruno Lima", "managerCandidate": False},
        )

    found = _client(handler).for_request("corr-1").lookup(["user-10", "user-20"])

    assert found["user-10"] == UserLookupItem(
        "user-10", "Ana Prado", True, property_id="property-1", job_title_id="jt-gerente"
    )
    assert found["user-20"] == UserLookupItem("user-20", "Bruno Lima", False)


def test_VinculoEmFormatoInvalidoViraIndisponibilidade() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return _ok({"id": "user-10", "managerCandidate": True, "propertyId": 10})

    with pytest.raises(UserLookupUnavailableError):
        _client(handler).for_request("corr-1").lookup(["user-10"])


# SPEC-012 (T009): consulta de nomes do historico, com limite e circuito proprios.


@pytest.fixture
def slow_users_api(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[httpx.Request]]:
    """Os clientes de `dependencies.py` contra um Servico de Usuarios que nao responde;
    devolve as chamadas que sairam. O circuito abre na segunda falha."""

    cached = (
        dependencies.get_users_api_circuit_breaker,
        dependencies.get_user_lookup_client,
        dependencies.get_history_names_client,
    )
    for provider in cached:
        provider.cache_clear()
    settings = load_org_settings({"USERS_API_CIRCUIT_FAILURE_THRESHOLD": "2"})
    monkeypatch.setattr(dependencies, "get_org_settings", lambda: settings)
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        raise httpx.ReadTimeout("demorou")

    real_client = httpx.Client
    monkeypatch.setattr(
        dependencies.httpx,
        "Client",
        lambda **options: real_client(transport=httpx.MockTransport(handler), **options),
    )

    yield calls

    for provider in cached:
        provider.cache_clear()


def _fail(client: UsersApiUserLookupClient) -> None:
    with pytest.raises(UserLookupUnavailableError):
        client.for_request("corr-1").lookup(["user-10"])


def test_HistoricoConsultaUmaVezSoComOLimiteDeUmSegundo(slow_users_api) -> None:
    _fail(dependencies.get_history_names_client())

    [request] = slow_users_api
    assert request.extensions["timeout"] == {"connect": 1, "read": 1, "write": 1, "pool": 1}
    assert request.headers["X-Correlation-ID"] == "corr-1"


def test_FalhaDoHistoricoNaoAbreOCircuitoDasOutrasConsultas(slow_users_api) -> None:
    for _ in range(3):
        _fail(dependencies.get_history_names_client())
    # O circuito do historico abriu: a terceira consulta nem saiu.
    assert len(slow_users_api) == 2
    assert dependencies.get_users_api_circuit_breaker().is_open is False
    slow_users_api.clear()

    _fail(dependencies.get_user_lookup_client())

    # A conferencia dos responsaveis continua saindo, com a retentativa dela.
    assert len(slow_users_api) == 2


def test_RegistradorUsaOClienteDoHistoricoEDeixaONomeNulo(slow_users_api) -> None:
    for _ in range(2):
        _fail(dependencies.get_user_lookup_client())
    assert dependencies.get_users_api_circuit_breaker().is_open is True
    slow_users_api.clear()

    recorder = dependencies.get_history_recorder(dependencies.get_history_names_client(), "corr-1")
    history = recorder.prepare(
        job_title_entries, actor_id="user-10", occurred_at=datetime(2026, 12, 14, tzinfo=UTC)
    )

    # O circuito das outras consultas, aberto, nao impede a do historico.
    assert len(slow_users_api) == 1
    job_title = JobTitle.new(
        "c-1", "CAR-0001", JobTitleData("Gerente"), datetime(2026, 12, 14, tzinfo=UTC)
    )
    [entry] = history(None, job_title)
    assert entry.actor == HistoryActor("user-10", None)
