"""Nomes de quem enviou pelo Servico de Usuarios (SPEC-001, R6; T077)."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

import httpx
import pytest

from files_api.infrastructure.clients import CircuitBreaker, UsersApiLookupClient
from files_api.infrastructure.clients.dependency_failure_log import DependencyFailureLog
from files_api.infrastructure.clients.users_api_lookup import USERS_LOOKUP_FAILED

Handler = Callable[[httpx.Request], httpx.Response]
CORRELATION = "corr-1"


class Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(record.getMessage())

    @property
    def records(self) -> list[dict[str, Any]]:
        return [json.loads(line) for line in self.lines]


def _client(
    handler: Handler,
    capture: Capture | None = None,
    breaker: CircuitBreaker | None = None,
    base_url: str = "http://users/api/v1",
) -> UsersApiLookupClient:
    logger = logging.getLogger(f"tests.files.users_lookup.{id(handler)}")
    logger.handlers = [capture or Capture()]
    logger.propagate = False
    return UsersApiLookupClient(
        client=httpx.Client(base_url=base_url, transport=httpx.MockTransport(handler)),
        circuit_breaker=breaker or CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        failure_log=DependencyFailureLog("users-api", logger=logger, event_type=USERS_LOOKUP_FAILED),
    )


def _ok(*items: dict[str, Any]) -> httpx.Response:
    return httpx.Response(200, json={"success": True, "data": {"items": list(items)}})


def _echo(request: httpx.Request) -> httpx.Response:
    return _ok(
        *(
            {"id": user_id, "name": f"Nome {user_id}", "managerCandidate": False}
            for user_id in request.url.params.get_list("id")
        )
    )


def test_ConsultaPorIdentificadorComACorrelacaoESoUsaIdENome() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok(
            {"id": "user-10", "name": "Ana Prado", "managerCandidate": True},
            # Autocadastro nao concluido: sem nome.
            {"id": "user-12", "managerCandidate": False},
        )

    names = _client(handler).names_by_id(["user-10", "user-12", "user-10", "user-99"], CORRELATION)

    assert names == {"user-10": "Ana Prado"}
    [request] = seen
    assert (request.method, request.url.path) == ("GET", "/api/v1/users/lookup")
    assert request.url.params.get_list("id") == ["user-10", "user-12", "user-99"]
    assert request.headers["X-Correlation-ID"] == CORRELATION


def test_AteCemIdentificadoresPorChamada() -> None:
    sizes: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sizes.append(len(request.url.params.get_list("id")))
        return _echo(request)

    names = _client(handler).names_by_id([f"user-{index}" for index in range(150)], CORRELATION)

    assert sizes == [100, 50]
    assert len(names) == 150


def test_SemIdentificadoresNaoChama() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("nao deveria chamar")

    assert _client(handler).names_by_id([], CORRELATION) == {}


@pytest.mark.parametrize("first", ["rede", 503])
def test_UmaRetentativaDepoisDeFalhaDeRedeOu5xx(first: str | int) -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) == 1:
            if first == "rede":
                raise httpx.ReadTimeout("lento", request=request)
            return httpx.Response(503)
        return _echo(request)

    assert _client(handler).names_by_id(["user-1"], CORRELATION) == {"user-1": "Nome user-1"}
    assert len(calls) == 2


def _timeout(request: httpx.Request) -> httpx.Response:
    raise httpx.ReadTimeout("lento", request=request)


@pytest.mark.parametrize(
    ("handler", "expected"),
    [
        (_timeout, {"reason": "network_error", "errorType": "ReadTimeout"}),
        (lambda r: httpx.Response(500), {"reason": "http_status", "statusCode": 500}),
        (lambda r: httpx.Response(403, json={}), {"reason": "http_status", "statusCode": 403}),
        (lambda r: httpx.Response(200, text="<html>"), {"reason": "invalid_response"}),
        (lambda r: httpx.Response(200, json=[]), {"reason": "invalid_response"}),
        (lambda r: httpx.Response(200, json={"data": {}}), {"reason": "invalid_response"}),
        (lambda r: _ok({"id": "user-1", "name": 7}), {"reason": "invalid_response"}),
        (
            lambda r: httpx.Response(200, json={"data": {"items": ["user-1"]}}),
            {"reason": "invalid_response"},
        ),
    ],
)
def test_FalhaDevolveSemNomesERegistraComACorrelacaoSemDadoDoUsuario(
    handler: Handler, expected: dict[str, Any]
) -> None:
    capture = Capture()

    assert _client(handler, capture).names_by_id(["user-1"], CORRELATION) == {}

    [record] = capture.records
    assert record["eventType"] == "users_lookup_failed"
    assert record["dependency"] == "users-api"
    assert record["correlationId"] == CORRELATION
    assert expected.items() <= record.items()
    assert "user-1" not in capture.lines[0]


def test_FalhaNaSegundaChamadaGuardaOsNomesDaPrimeira() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return _echo(request) if len(calls) == 1 else httpx.Response(400, json={})

    names = _client(handler).names_by_id([f"user-{index}" for index in range(250)], CORRELATION)

    assert len(names) == 100
    # A terceira chamada nao e feita.
    assert len(calls) == 2


def test_CircuitoAbertoNaoChamaOServico() -> None:
    calls: list[int] = []
    capture = Capture()

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(500)

    client = _client(
        handler, capture, CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    )
    client.names_by_id(["user-1"], CORRELATION)
    assert len(calls) == 2  # a chamada e a retentativa

    assert client.names_by_id(["user-1"], CORRELATION) == {}

    assert len(calls) == 2
    assert [record["reason"] for record in capture.records] == ["http_status", "circuit_open"]


def test_RecusaDoServicoNaoAbreOCircuito() -> None:
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)

    _client(lambda r: httpx.Response(400, json={}), breaker=breaker).names_by_id(
        ["user-1"], CORRELATION
    )

    assert breaker.is_open is False


def test_BaseSemPrefixoChamaARotaDoMock() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.path)
        return _echo(request)

    _client(handler, base_url="http://toxiproxy:8667").names_by_id(["user-1"], None)

    assert seen == ["/users/lookup"]
