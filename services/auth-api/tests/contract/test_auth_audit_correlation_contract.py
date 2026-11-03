"""Recurso e correlacao nos eventos de auditoria gravados pelas rotas (TASK-AUTH-021).

Secao 7 do HLD geral e ADR-008: o evento registra o recurso e o identificador de
correlacao. O valor e o `X-Correlation-ID` recebido ou, sem ele, um so valor gerado para
toda a requisicao, usado pela validacao do token e pela rota.
"""

from __future__ import annotations

import json
from uuid import UUID

from sura_common.tracing import CORRELATION_ID_HEADER

from auth_api.domain.audit import (
    AUDIT_EVENT_RESOURCE_TYPES,
    AuditEvent,
    AuditEventType,
    AuditResourceType,
)

LOGIN_PATH = "/api/v1/auth/login"
ME_PATH = "/api/v1/auth/me"
LOGOUT_PATH = "/api/v1/auth/logout"
REVOKE_PATH = "/api/v1/auth/users/{user_id}/sessions/revoke"


def _new_events(ctx, before: int) -> list[AuditEvent]:
    return ctx.AuditRepository.list_events()[before:]


def _login(ctx, correlation_id: str | None = None):
    headers = {CORRELATION_ID_HEADER: correlation_id} if correlation_id else {}
    return ctx.Client.post(
        LOGIN_PATH,
        json={"email": ctx.User.email, "password": "senha-segura", "deviceIdentifier": "aparelho-1"},
        headers=headers,
    )


def test_LoginGravaEventosComOValorRecebidoEORecursoSessao(auth_http_context) -> None:
    ctx = auth_http_context

    response = _login(ctx, "corr-021-login")

    events = _new_events(ctx, 0)
    assert response.status_code == 200
    assert [e.event_type for e in events] == [AuditEventType.SESSION_CREATED, AuditEventType.LOGIN_SUCCEEDED]
    assert {e.correlation_id for e in events} == {"corr-021-login"}
    assert {(e.resource_type, e.resource_id) for e in events} == {
        (AuditResourceType.SESSION, events[0].session_id)
    }


def test_LoginRecusadoTemRecursoSessaoSemIdentificador(auth_http_context) -> None:
    ctx = auth_http_context
    ctx.PasswordService.VerificationResult = False

    response = _login(ctx, "corr-021-falha")

    [event] = _new_events(ctx, 0)
    assert response.status_code == 401
    assert event.event_type == AuditEventType.LOGIN_FAILED
    assert (event.resource_type, event.resource_id) == (AuditResourceType.SESSION, None)
    assert event.correlation_id == "corr-021-falha"


def test_TokenAusenteGravaRotaComoRecursoECorrelacao(auth_http_context) -> None:
    ctx = auth_http_context

    response = ctx.Client.get(ME_PATH, headers={CORRELATION_ID_HEADER: "corr-021-401"})

    [event] = _new_events(ctx, 0)
    assert response.status_code == 401
    assert event.event_type == AuditEventType.ACCESS_TOKEN_VALIDATION_FAILED
    assert (event.resource_type, event.resource_id) == (AuditResourceType.ROUTE, ME_PATH)
    assert event.correlation_id == "corr-021-401"


def test_SemCabecalhoARequisicaoUsaUmSoValorGerado(auth_http_context) -> None:
    ctx = auth_http_context
    access_token = ctx.login()["accessToken"]
    before = len(ctx.AuditRepository.list_events())

    response = ctx.Client.post(LOGOUT_PATH, headers={"Authorization": f"Bearer {access_token}"})

    events = _new_events(ctx, before)
    assert response.status_code == 200
    assert [e.event_type for e in events] == [
        AuditEventType.SESSION_LOGGED_OUT,
        AuditEventType.LOGOUT_SUCCEEDED,
    ]
    values = {e.correlation_id for e in events}
    assert len(values) == 1
    (value,) = values
    UUID(value)


def test_OperacaoInternaGravaOValorRecebidoDoServicoDeUsuarios(auth_http_context) -> None:
    ctx = auth_http_context
    ctx.login()
    before = len(ctx.AuditRepository.list_events())

    response = ctx.Client.post(
        REVOKE_PATH.format(user_id=ctx.User.user_id),
        headers={"Idempotency-Key": "inativacao-021", CORRELATION_ID_HEADER: "corr-021-usuarios"},
    )

    [event] = _new_events(ctx, before)
    assert response.status_code == 200
    assert event.event_type == AuditEventType.USER_SESSIONS_REVOKED
    assert (event.resource_type, event.resource_id) == (AuditResourceType.USER, ctx.User.user_id)
    assert event.correlation_id == "corr-021-usuarios"


def test_SaidaJsonTrazRecursoECorrelacao(auth_http_stdout_audit_context) -> None:
    ctx, stream = auth_http_stdout_audit_context

    assert _login(ctx, "corr-021-json").status_code == 200

    ctx.AuditRepository.close()
    records = [json.loads(line)["audit"] for line in stream.getvalue().splitlines()]
    assert [r["eventType"] for r in records] == ["sessionCreated", "loginSucceeded"]
    for record in records:
        assert record["correlationId"] == "corr-021-json"
        assert record["resourceType"] == AUDIT_EVENT_RESOURCE_TYPES[AuditEventType(record["eventType"])].value
        assert record["resourceId"] == record["sessionId"]
