"""Falhas do cancelamento dos convites ao concluir (SPEC-010, T038; D1, D5, D13, D22 e D24).

Cenario 2.5 e a excecao da spec: o que fica registrado quando os convites podem ter sido
cancelados sem a estrutura mudar. A inativacao do setor representa as cinco operacoes, que usam
o mesmo `OperationCancellation`.
"""

from __future__ import annotations

import io
import json
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import httpx
import pytest
from sector_fixtures import FIXED_NOW, SECTOR_ADMIN, SectorContext, build_sector_context

from org_api.application.errors import (
    DependencyUnavailableError,
    StructureConfirmationError,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.invitation_canceller import (
    CancellationFailure,
    CancellationOutcome,
    CancellationRequest,
    CancellationTarget,
    InvitationCancellationError,
)
from org_api.domain.audit import AuditAction
from org_api.domain.sector import Sector, SectorType
from org_api.infrastructure.clients import (
    CircuitBreaker,
    UsersApiInvitationCancellationClient,
)
from org_api.infrastructure.clients.invitation_cancellation_log import (
    StructuredCancellationFailureLog,
)

EVENT = AuditAction.INVITATION_CANCELLATION_WITHOUT_STRUCTURE_CHANGE
KEY = "6f1d2c3e-8a4b-4f0e-9d21-7c5b3a1e9f40"
Reply = Callable[[httpx.Request], httpx.Response]


def _ok(count: int) -> Reply:
    def reply(request: httpx.Request) -> httpx.Response:
        key = json.loads(request.content)["operationKey"]
        return httpx.Response(
            200, json={"success": True, "data": {"operationKey": key, "cancelledCount": count}}
        )

    return reply


def _error(status: int, code: str | None = None) -> Reply:
    body = {"success": False, "error": {"code": code, "message": "x"}} if code else {}

    return lambda request: httpx.Response(status, json=body)


def _raise(error: type[httpx.TransportError]) -> Reply:
    def reply(request: httpx.Request) -> httpx.Response:
        raise error("falha simulada", request=request)

    return reply


@dataclass
class UsersApi:
    """Responde na ordem de `replies`; a ultima vale para as chamadas seguintes."""

    replies: list[Reply]
    requests: list[httpx.Request] = field(default_factory=list)

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        index = min(len(self.requests), len(self.replies)) - 1

        return self.replies[index](request)

    @property
    def keys(self) -> list[str]:
        return [json.loads(request.content)["operationKey"] for request in self.requests]


def _cancel(
    users: UsersApi,
    targets: int = 1,
    threshold: int = 5,
    service_token: Callable[[], str | None] | None = None,
) -> int:
    client = UsersApiInvitationCancellationClient(
        client=httpx.Client(
            base_url="http://users-api/api/v1", transport=httpx.MockTransport(users)
        ),
        circuit_breaker=CircuitBreaker(failure_threshold=threshold, reset_timeout_seconds=30),
        service_token=service_token,
    )

    return client.for_request("token-do-usuario", "corr-1").cancel(
        CancellationRequest(
            operation_key=KEY,
            reason="job_title_removed_from_sector",
            operation="replaceSectorJobTitles",
            resource_type="sector",
            resource_id="s-1",
            targets=tuple(
                CancellationTarget(sector_id="s-1", job_title_id=f"c-{n}") for n in range(targets)
            ),
        )
    )


def _failed(users: UsersApi, **options: Any) -> InvitationCancellationError:
    with pytest.raises(InvitationCancellationError) as raised:
        _cancel(users, **options)

    return raised.value


def test_AChamadaSegueOContratoELevaOsDoisTokens() -> None:
    users = UsersApi([_ok(2)])

    assert _cancel(users, service_token=lambda: "token-de-servico") == 2

    [request] = users.requests
    assert (request.method, request.url.path) == (
        "POST",
        "/api/v1/users/invitations/pending-cancellations",
    )
    assert request.headers["Authorization"] == "Bearer token-de-servico"
    assert request.headers["X-Forwarded-Authorization"] == "Bearer token-do-usuario"
    assert request.headers["X-Correlation-ID"] == "corr-1"
    assert json.loads(request.content) == {
        "operationKey": KEY,
        "reason": "job_title_removed_from_sector",
        "origin": {
            "operation": "replaceSectorJobTitles",
            "resourceType": "sector",
            "resourceId": "s-1",
        },
        "targets": [{"sectorId": "s-1", "jobTitleId": "c-0"}],
    }


@pytest.mark.parametrize(
    "first",
    [_raise(httpx.ReadTimeout), _error(500), _error(503, "SERVICE_UNAVAILABLE")],
    ids=["resposta-perdida", "500", "503"],
)
def test_D5_ARepeticaoComAMesmaChaveConclui(first: Reply) -> None:
    users = UsersApi([first, _ok(3)])

    assert _cancel(users) == 3
    assert users.keys == [KEY, KEY]


def test_D22_503DoServicoDeUsuariosNaoDeixaDuvida() -> None:
    users = UsersApi([_error(503, "SERVICE_UNAVAILABLE")])

    error = _failed(users)

    assert (error.outcome, error.status_code, error.refused) == (None, 503, False)
    assert len(users.requests) == 2


@pytest.mark.parametrize(
    "reply",
    [
        _raise(httpx.ReadTimeout),
        _raise(httpx.RemoteProtocolError),
        _error(500, "INTERNAL_ERROR"),
        _error(502),
        # Um 503 de outra origem, como o gateway, nao traz a garantia do Servico de Usuarios.
        _error(503),
        lambda request: httpx.Response(200, json={"success": True, "data": {}}),
        lambda request: httpx.Response(200, text="nao e json"),
    ],
    ids=["timeout", "conexao-caiu", "500", "502", "503-sem-codigo", "200-sem-dados", "200-texto"],
)
def test_D22_SemRespostaConclusivaOResultadoEDesconhecido(reply: Reply) -> None:
    users = UsersApi([reply])

    assert _failed(users).outcome is CancellationOutcome.UNKNOWN
    assert len(users.requests) == 2


@pytest.mark.parametrize(
    ("status", "code"),
    [(400, "VALIDATION_ERROR"), (401, None), (403, "FORBIDDEN"), (409, "IDEMPOTENCY_KEY_CONFLICT")],
)
def test_D22_O4xxNaoERepetido(status: int, code: str | None) -> None:
    users = UsersApi([_error(status, code)])

    error = _failed(users)

    assert (error.outcome, error.refused) == (None, True)
    assert (error.status_code, error.error_code) == (status, code)
    assert len(users.requests) == 1


def test_D22_ChamadaQueNaoSaiuNaoDeixaDuvida() -> None:
    assert _failed(UsersApi([_raise(httpx.ConnectError)])).outcome is None


def test_D22_ARepeticaoQueNaoSaiMantemADuvidaDaPrimeira() -> None:
    """A primeira foi enviada e ficou sem resposta: os convites podem ter sido cancelados."""

    users = UsersApi([_raise(httpx.ReadTimeout), _raise(httpx.ConnectError)])
    assert _failed(users).outcome is CancellationOutcome.UNKNOWN

    users = UsersApi([_raise(httpx.ReadTimeout)])
    assert _failed(users, threshold=1).outcome is CancellationOutcome.UNKNOWN
    assert len(users.requests) == 1


@pytest.mark.parametrize(
    ("last", "refused"),
    [(_error(503, "SERVICE_UNAVAILABLE"), False), (_error(403, "FORBIDDEN"), True)],
    ids=["503", "403"],
)
def test_D22_ARecusaDaRepeticaoNaoDesfazADuvidaDaPrimeira(last: Reply, refused: bool) -> None:
    error = _failed(UsersApi([_raise(httpx.ReadTimeout), last]))

    assert (error.outcome, error.refused) == (CancellationOutcome.UNKNOWN, refused)


@pytest.mark.parametrize(
    "last",
    [_error(503, "SERVICE_UNAVAILABLE"), _error(409, "IDEMPOTENCY_KEY_CONFLICT")],
    ids=["503", "409"],
)
def test_D24_BlocoQueFalhaDepoisDeOutroConcluidoEParcial(last: Reply) -> None:
    error = _failed(UsersApi([_ok(7), last]), targets=101)

    assert (error.outcome, error.cancelled_count) == (CancellationOutcome.PARTIAL, 7)


def _context() -> SectorContext:
    ctx = build_sector_context()
    ctx.repository.save(
        Sector.new("s-1", "Recepção", SectorType.OPERATIONAL, FIXED_NOW, code="SET-0001"),
        NO_HISTORY
    )

    return ctx


def _inactivate(ctx: SectorContext) -> object:
    return ctx.service.inactivate(
        SECTOR_ADMIN, "s-1", expected_version=1, correlation_id="corr-1"
    )


def _failure(**fields: Any) -> CancellationFailure:
    return CancellationFailure(
        operation_key="operation-1",
        operation="inactivateSector",
        resource_type="sector",
        resource_id="s-1",
        correlation_id="corr-1",
        **fields,
    )


def test_D22_503ConhecidoNaoGeraEventoNemLogDeErro() -> None:
    ctx = _context()
    ctx.canceller.error = InvitationCancellationError(status_code=503)

    with pytest.raises(DependencyUnavailableError):
        _inactivate(ctx)

    assert ctx.audit.list_events() == []
    assert ctx.failure_log.failures == []
    assert ctx.repository.get_by_id("s-1").is_active  # type: ignore[union-attr]


def test_D22_4xxGeraSoOLogDeErroComOStatusEOCodigo() -> None:
    ctx = _context()
    ctx.canceller.error = InvitationCancellationError(
        status_code=409, error_code="IDEMPOTENCY_KEY_CONFLICT", refused=True
    )

    with pytest.raises(DependencyUnavailableError):
        _inactivate(ctx)

    assert ctx.audit.list_events() == []
    assert ctx.failure_log.failures == [
        _failure(outcome=None, status_code=409, error_code="IDEMPOTENCY_KEY_CONFLICT")
    ]


@pytest.mark.parametrize(
    ("error", "count"),
    [
        (InvitationCancellationError(CancellationOutcome.UNKNOWN), None),
        (InvitationCancellationError(CancellationOutcome.PARTIAL, cancelled_count=7), 7),
    ],
    ids=["unknown", "partial"],
)
def test_D22ED24_ResultadoDesconhecidoOuParcialGeraOEventoEOLog(
    error: InvitationCancellationError, count: int | None
) -> None:
    ctx = _context()
    ctx.canceller.error = error

    with pytest.raises(DependencyUnavailableError):
        _inactivate(ctx)

    [event] = ctx.audit.list_events()
    assert (event.action, event.success) == (EVENT, False)
    assert (event.resource_type, event.resource_id) == ("sector", "s-1")
    assert (event.user_id, event.correlation_id) == ("user-1", "corr-1")
    expected: dict[str, Any] = {
        "operation": "inactivateSector",
        "operationKey": "operation-1",
        "cancellationOutcome": error.outcome.value,  # type: ignore[union-attr]
    }
    if count is not None:
        expected["cancelledInvitationsCount"] = count
    assert event.metadata == expected
    assert ctx.failure_log.failures == [
        _failure(outcome=error.outcome, cancelled_invitations_count=count)
    ]
    assert ctx.repository.get_by_id("s-1").is_active  # type: ignore[union-attr]


def test_D13_AConfirmacaoQueFalhaDepoisDoCancelamentoERegistrada(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ctx = _context()
    ctx.canceller.cancelled_count = 2

    def inactivate(sector: Sector, history: object, before_commit: Callable[[], None]) -> int:
        before_commit()
        raise ConnectionError("valor-sensivel-da-linha")

    monkeypatch.setattr(ctx.repository, "inactivate", inactivate)

    with pytest.raises(StructureConfirmationError):
        _inactivate(ctx)

    [event] = ctx.audit.list_events()
    assert (event.action, event.success) == (EVENT, False)
    assert event.metadata == {
        "operation": "inactivateSector",
        "operationKey": "operation-1",
        "cancellationOutcome": "confirmed",
        "cancelledInvitationsCount": 2,
    }
    assert ctx.failure_log.failures == [
        _failure(
            outcome=CancellationOutcome.CONFIRMED,
            cancelled_invitations_count=2,
            error_type="ConnectionError",
        )
    ]


def test_AFalhaAntesDoCancelamentoNaoEAExcecaoDaSpec(monkeypatch: pytest.MonkeyPatch) -> None:
    ctx = _context()

    def inactivate(sector: Sector, history: object, before_commit: Callable[[], None]) -> int:
        raise ConnectionError

    monkeypatch.setattr(ctx.repository, "inactivate", inactivate)

    with pytest.raises(ConnectionError):
        _inactivate(ctx)

    assert ctx.audit.list_events() == []
    assert ctx.canceller.requests == []


def test_OLogDeErroSaiEmJsonSemCampoVazio() -> None:
    output = io.StringIO()
    logger = logging.getLogger("teste.cancelamento")
    logger.handlers = [logging.StreamHandler(output)]
    logger.propagate = False

    StructuredCancellationFailureLog(env="test", logger=logger).record(
        _failure(outcome=CancellationOutcome.UNKNOWN, status_code=502)
    )

    record = json.loads(output.getvalue())
    del record["timestamp"], record["message"]
    assert record == {
        "level": "ERROR",
        "service": "org-api",
        "env": "test",
        "eventType": "invitation_cancellation_without_structure_change",
        "operation": "inactivateSector",
        "resourceType": "sector",
        "resourceId": "s-1",
        "operationKey": "operation-1",
        "cancellationOutcome": "unknown",
        "statusCode": 502,
        "correlationId": "corr-1",
    }
