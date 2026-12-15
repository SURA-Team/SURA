"""Cliente de `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange` (SPEC-013, T057).

Org-api substituido por `httpx.MockTransport`. O corpo segue `UserPropertyManagerChangeInput`;
os 409 e o 400 de `primaryManagers` viram erros proprios, e o resto vira indisponibilidade
(pesquisa D5 e D9).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from dataclasses import replace

import httpx
import pytest

from users_api.application.errors import InvalidFieldError
from users_api.application.ports.property_managers import (
    LastPropertyManagerError,
    PrimaryPropertyManagerError,
    PropertyManagersUnavailableError,
)
from users_api.domain.property_managers import (
    ManagerChangeKind,
    PrimaryManagerBlock,
    PrimaryManagerChoice,
    PropertyManagerChange,
    PropertyManagerChangeResult,
    PropertyManagerEffect,
    PropertyManagerWarning,
    RemainingManager,
)
from users_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from users_api.infrastructure.clients.org_api_property_managers import (
    OrgApiPropertyManagers,
)

TRANSFER = PropertyManagerChange(
    user_id="user-10",
    kind=ManagerChangeKind.TRANSFER,
    requested_by="user-1",
    origin_property_id="property-1",
    destination_property_id="property-2",
    primary_managers=(PrimaryManagerChoice("property-1", "user-14"),),
)
INACTIVATION = PropertyManagerChange(
    user_id="user-10", kind=ManagerChangeKind.INACTIVATION, requested_by="user-1"
)
RESULT = {
    "userId": "user-10",
    "kind": "transfer",
    "effects": [
        {
            "propertyId": "property-1",
            "propertyName": "Hotel Rede Andrade Lapa",
            "change": "ended",
            "newPrimaryUserId": "user-14",
        },
        {"propertyId": "property-2", "propertyName": "Hotel Rede Andrade Centro", "change": "added"},
    ],
    "warnings": [],
}


def _ok(data: dict) -> httpx.Response:
    return httpx.Response(200, json={"success": True, "data": data})


def _error(status: int, code: str, details: dict | None = None) -> httpx.Response:
    return httpx.Response(
        status,
        json={"success": False, "error": {"code": code, "message": "x", "details": details or {}}},
    )


def _client(
    responses: list[httpx.Response] | Callable[[httpx.Request], httpx.Response],
    requests: list[httpx.Request] | None = None,
    *,
    max_retries: int = 0,
    breaker: CircuitBreaker | None = None,
    service_token: Callable[[], str | None] | None = None,
    logger: logging.Logger | None = None,
) -> OrgApiPropertyManagers:
    queue = list(responses) if isinstance(responses, list) else None

    def handler(request: httpx.Request) -> httpx.Response:
        if requests is not None:
            requests.append(request)
        if queue is None:
            return responses(request)  # type: ignore[operator]
        return queue.pop(0)

    return OrgApiPropertyManagers(
        httpx.Client(base_url="http://org/api/v1/", transport=httpx.MockTransport(handler)),
        breaker or CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        max_retries=max_retries,
        env="test",
        service_token=service_token,
        logger=logger,
    )


# Corpo, caminho e cabecalhos -----------------------------------------------------------


def test_CheckEnviaOCorpoDaTransferenciaEACorrelacaoSemAuthorization() -> None:
    requests: list[httpx.Request] = []

    result = _client([_ok(RESULT)], requests).check(TRANSFER, "corr-1")

    [request] = requests
    assert (request.method, request.url.path) == (
        "POST",
        "/api/v1/property-managers/user-changes/check",
    )
    assert json.loads(request.content) == {
        "userId": "user-10",
        "kind": "transfer",
        "originPropertyId": "property-1",
        "destinationPropertyId": "property-2",
        "primaryManagers": [{"propertyId": "property-1", "userId": "user-14"}],
        "requestedBy": "user-1",
    }
    assert request.headers["X-Correlation-ID"] == "corr-1"
    # Sem token de servico ate a TASK-USER-034 (plan.md, "Acompanhamento de complexidade").
    assert "Authorization" not in request.headers
    assert result == PropertyManagerChangeResult(
        effects=(
            PropertyManagerEffect("property-1", "Hotel Rede Andrade Lapa", "ended", "user-14"),
            PropertyManagerEffect("property-2", "Hotel Rede Andrade Centro", "added"),
        ),
        warnings=(),
    )


def test_InativacaoNaoEnviaOrigemDestinoNemPrimaryManagersAusente() -> None:
    requests: list[httpx.Request] = []

    _client([_ok(RESULT | {"kind": "inactivation", "effects": []})], requests).check(
        INACTIVATION, None
    )

    [request] = requests
    assert json.loads(request.content) == {
        "userId": "user-10",
        "kind": "inactivation",
        "requestedBy": "user-1",
    }
    assert "X-Correlation-ID" not in request.headers


def test_SetorDeDestinoVaiNoCorpoEOsEfeitosNoSetorSaoAceitos() -> None:
    # SPEC-009, T048 (pesquisa D3): `destinationSectorId` na transferencia; `sectorEffects`
    # e do org-api, e o Servico de Usuarios nao precisa dele.
    requests: list[httpx.Request] = []
    change = replace(TRANSFER, primary_managers=None, destination_sector_id="sector-3")
    sector_effects = [{"propertyId": "property-1", "sectorId": "sector-2", "change": "ended"}]

    result = _client([_ok(RESULT | {"sectorEffects": sector_effects})], requests).check(
        change, None
    )

    [request] = requests
    assert json.loads(request.content)["destinationSectorId"] == "sector-3"
    assert len(result.effects) == 2


def test_ApplyUsaPutComAChaveDaOperacaoNoCaminho() -> None:
    requests: list[httpx.Request] = []

    _client([_ok(RESULT)], requests).apply("transfer/1 a", TRANSFER, "corr-2")

    [request] = requests
    assert request.method == "PUT"
    assert request.url.raw_path == b"/api/v1/property-managers/user-changes/transfer%2F1%20a"
    assert json.loads(request.content)["userId"] == "user-10"


def test_TokenDeServicoInjetadoVaiEmAuthorization() -> None:
    # Ponto de injecao para a TASK-USER-034 (ADR-031).
    requests: list[httpx.Request] = []

    _client([_ok(RESULT)], requests, service_token=lambda: "token-servico").check(
        TRANSFER, "corr-1"
    )
    _client([_ok(RESULT)], requests, service_token=lambda: None).check(TRANSFER, "corr-1")

    assert requests[0].headers["Authorization"] == "Bearer token-servico"
    assert "Authorization" not in requests[1].headers


def test_AvisoDeLimiteVoltaNoResultado() -> None:
    data = RESULT | {
        "effects": RESULT["effects"][:1],
        "warnings": [
            {
                "code": "PROPERTY_MANAGERS_LIMIT_REACHED",
                "propertyId": "property-5",
                "propertyName": "Hotel Cinco",
            },
            {"code": "PROPERTY_MANAGERS_LIMIT_REACHED", "propertyId": "property-6"},
        ],
    }

    result = _client([_ok(data)]).apply("op-1", TRANSFER, None)

    assert result.warnings == (
        PropertyManagerWarning("PROPERTY_MANAGERS_LIMIT_REACHED", "property-5", "Hotel Cinco"),
        PropertyManagerWarning("PROPERTY_MANAGERS_LIMIT_REACHED", "property-6"),
    )


# Bloqueios e validacao (pesquisa D6 e D9) ------------------------------------------------


@pytest.mark.parametrize("operation", ["check", "apply"])
def test_UltimoResponsavelViraLastPropertyManagerError(operation: str) -> None:
    client = _client(
        [_error(409, "USER_IS_LAST_PROPERTY_MANAGER", {"propertyIds": ["property-1", "property-3"]})]
    )

    with pytest.raises(LastPropertyManagerError) as error:
        _run(client, operation)

    assert error.value.property_ids == ("property-1", "property-3")


@pytest.mark.parametrize("operation", ["check", "apply"])
def test_PrincipalSemSubstitutoViraPrimaryPropertyManagerError(operation: str) -> None:
    details = {
        "properties": [
            {
                "propertyId": "property-1",
                "propertyName": "Hotel Rede Andrade Lapa",
                "remainingManagerIds": ["user-14", "user-15"],
            }
        ]
    }
    client = _client([_error(409, "USER_IS_PRIMARY_PROPERTY_MANAGER", details)])

    with pytest.raises(PrimaryPropertyManagerError) as error:
        _run(client, operation)

    assert error.value.properties == (
        PrimaryManagerBlock(
            "property-1",
            "Hotel Rede Andrade Lapa",
            (RemainingManager("user-14"), RemainingManager("user-15")),
        ),
    )


def test_PrimaryManagersRecusadoViraInvalidFieldError() -> None:
    client = _client([_error(400, "VALIDATION_ERROR", {"field": "primaryManagers"})])

    with pytest.raises(InvalidFieldError) as error:
        client.check(TRANSFER, "corr-1")

    assert error.value.field == "primaryManagers"


@pytest.mark.parametrize(
    "response",
    [
        _error(400, "VALIDATION_ERROR", {"field": "originPropertyId"}),
        _error(401, "UNAUTHORIZED"),
        _error(409, "OPERATION_ID_CONFLICT"),
        _error(409, "USER_IS_LAST_PROPERTY_MANAGER", {"propertyIds": "property-1"}),
        _error(409, "USER_IS_PRIMARY_PROPERTY_MANAGER", {"properties": [{"propertyId": "p"}]}),
        _error(404, "NOT_FOUND"),
        httpx.Response(503),
        httpx.Response(500, text="erro"),
        httpx.Response(200, json={"success": True}),
        httpx.Response(200, json={"success": True, "data": {"effects": "x", "warnings": []}}),
        httpx.Response(200, json={"success": True, "data": {"effects": [{"propertyId": "p"}], "warnings": []}}),
        httpx.Response(200, text="nao e json"),
    ],
    ids=[
        "400-de-outro-campo",
        "401-sem-token-de-servico",
        "409-chave-com-outro-corpo",
        "409-ultimo-sem-lista",
        "409-principal-incompleto",
        "404",
        "503",
        "500",
        "sem-data",
        "effects-nao-e-lista",
        "efeito-incompleto",
        "nao-e-json",
    ],
)
def test_RespostaInesperadaEhIndisponibilidade(response: httpx.Response) -> None:
    with pytest.raises(PropertyManagersUnavailableError):
        _client([response]).apply("op-1", TRANSFER, "corr-1")


def test_ErroDeRedeEhIndisponibilidade() -> None:
    def fail(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("sem rede", request=request)

    with pytest.raises(PropertyManagersUnavailableError):
        _client(fail).check(TRANSFER, "corr-1")


# Retentativa e circuit breaker (HLD 5.4) -------------------------------------------------


@pytest.mark.parametrize("operation", ["check", "apply"])
def test_RepeteCom5xxComAMesmaChaveEOMesmoCorpo(operation: str) -> None:
    # As duas operacoes sao idempotentes: `apply` pela chave da operacao (pesquisa D5).
    requests: list[httpx.Request] = []
    client = _client([httpx.Response(503), _ok(RESULT)], requests, max_retries=1)

    _run(client, operation)

    assert len(requests) == 2
    assert requests[0].url == requests[1].url
    assert requests[0].content == requests[1].content


def test_RepeteDepoisDeErroDeRede() -> None:
    calls: list[int] = []

    def flaky(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) == 1:
            raise httpx.ConnectTimeout("timeout", request=request)
        return _ok(RESULT)

    _client(flaky, max_retries=1).check(TRANSFER, "corr-1")

    assert len(calls) == 2


def test_CircuitoAbertoNaoChamaOOrgApi() -> None:
    requests: list[httpx.Request] = []
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    client = _client([httpx.Response(503)], requests, breaker=breaker)

    with pytest.raises(PropertyManagersUnavailableError):
        client.check(TRANSFER, "corr-1")
    with pytest.raises(PropertyManagersUnavailableError):
        client.check(TRANSFER, "corr-1")

    assert len(requests) == 1


def test_BloqueioNaoContaComoFalhaDoCircuito() -> None:
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    client = _client(
        [_error(409, "USER_IS_LAST_PROPERTY_MANAGER", {"propertyIds": ["property-1"]}), _ok(RESULT)],
        breaker=breaker,
    )

    with pytest.raises(LastPropertyManagerError):
        client.check(TRANSFER, "corr-1")

    assert not breaker.is_open
    assert client.check(TRANSFER, "corr-1").effects


class ListHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


def test_LogDaFalhaTemAChaveEACorrelacaoSemOCorpo() -> None:
    logger = logging.getLogger("test.org_api_property_managers")
    logger.propagate = False
    handler = ListHandler()
    logger.addHandler(handler)
    try:
        with pytest.raises(PropertyManagersUnavailableError):
            _client([_error(409, "OPERATION_ID_CONFLICT")], logger=logger).apply(
                "op-9", TRANSFER, "corr-9"
            )
    finally:
        logger.removeHandler(handler)

    [line] = handler.messages
    record = json.loads(line)
    assert record["dependency"] == "org-api"
    assert record["operationId"] == "op-9"
    assert record["correlationId"] == "corr-9"
    assert record["reason"] == "operation_id_conflict"
    assert "user-14" not in line


def _run(client: OrgApiPropertyManagers, operation: str) -> PropertyManagerChangeResult:
    if operation == "check":
        return client.check(TRANSFER, "corr-1")
    return client.apply("op-1", TRANSFER, "corr-1")
