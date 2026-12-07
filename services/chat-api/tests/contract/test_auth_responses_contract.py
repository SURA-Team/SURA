"""Respostas transversais do contrato de Chat (T021).

As operacoes de conversa entram nas historias da SPEC-022; aqui um roteador de prova,
montado no app real, usa as mesmas dependencias de autenticacao e a mesma validacao
estrita das rotas, para conferir:

- 401 `AUTH_ACCESS_TOKEN_FAILED` sem token e com token recusado pela Auth API;
- 403 `AUTH_PASSWORD_CHANGE_REQUIRED` na sessao com senha temporaria (ADR-026);
- 503 `SERVICE_UNAVAILABLE` com a Auth API fora (fail closed, ADR-007);
- 400 `VALIDATION_ERROR` com campo ou parametro desconhecido, sem ecoar o valor (ADR-011);
- o envelope `{ success, error }` e a correlacao devolvida em `X-Correlation-ID`.
"""

from __future__ import annotations

import base64
import json
import logging
from collections.abc import Callable, Iterator
from typing import Annotated

import httpx
import pytest
from fastapi import APIRouter, Body, Depends, FastAPI, Request
from fastapi.testclient import TestClient
from sura_common.responses import build_success_response

from chat_api.api import access_audit
from chat_api.api.dependencies import (
    get_audit_trail,
    get_permission_resolver,
    get_principal,
)
from chat_api.api.validation import StrictModel, validate_query
from chat_api.domain.permissions import Principal
from chat_api.infrastructure.audit import InMemoryAuditTrail
from chat_api.infrastructure.clients.auth_api_permission_resolver import (
    AuthApiPermissionResolver,
)
from chat_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from chat_api.main import create_app

SECRET_VALUE = "valor-secreto-que-nao-pode-voltar"
Handler = Callable[[httpx.Request], httpx.Response]


class ProbeQuery(StrictModel):
    limit: int = 30


class ProbeInput(StrictModel):
    name: str


def _probe_router() -> APIRouter:
    router = APIRouter(prefix="/api/v1/chat")

    @router.get("/probe")
    def probe_get(
        request: Request, principal: Annotated[Principal, Depends(get_principal)]
    ) -> object:
        query = validate_query(ProbeQuery, request)
        return build_success_response({"userId": principal.user_id, "limit": query.limit})

    @router.post("/probe")
    def probe_post(
        body: Annotated[ProbeInput, Body()],
        principal: Annotated[Principal, Depends(get_principal)],
    ) -> object:
        return build_success_response({"userId": principal.user_id, "name": body.name})

    return router


def _token(sub: str | None = "user-1") -> str:
    def part(value: dict[str, object]) -> str:
        return base64.urlsafe_b64encode(json.dumps(value).encode()).rstrip(b"=").decode()

    claims = {"sub": sub} if sub is not None else {}
    return f"{part({'alg': 'none'})}.{part(claims)}.assinatura"


def _permissions_ok(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json={"success": True, "data": {"permissions": []}})


def _resolver(handler: Handler) -> AuthApiPermissionResolver:
    return AuthApiPermissionResolver(
        client=httpx.Client(
            base_url="http://auth-api/api/v1", transport=httpx.MockTransport(handler)
        ),
        circuit_breaker=CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        max_retries=1,
    )


@pytest.fixture
def audit() -> InMemoryAuditTrail:
    return InMemoryAuditTrail()


@pytest.fixture
def make_client(audit: InMemoryAuditTrail) -> Iterator[Callable[[Handler], TestClient]]:
    apps: list[FastAPI] = []

    def build(handler: Handler) -> TestClient:
        app = create_app()
        app.include_router(_probe_router())
        app.dependency_overrides[get_permission_resolver] = lambda: _resolver(handler)
        app.dependency_overrides[get_audit_trail] = lambda: audit
        apps.append(app)
        return TestClient(app)

    yield build
    for app in apps:
        app.dependency_overrides.clear()


def _assert_error(response: httpx.Response, status: int, code: str) -> dict[str, object]:
    assert response.status_code == status
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == code
    assert isinstance(body["error"]["message"], str) and body["error"]["message"]
    assert set(body["error"]) <= {"code", "message", "details"}
    return body["error"]


# Sucesso, para conferir que o roteador de prova funciona


def test_com_token_aceito_responde_200(make_client: Callable[[Handler], TestClient]) -> None:
    response = make_client(_permissions_ok).get(
        "/api/v1/chat/probe", headers={"Authorization": f"Bearer {_token()}"}
    )
    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"userId": "user-1", "limit": 30}}


# 401


def test_sem_token_responde_401_sem_consultar_a_auth(
    make_client: Callable[[Handler], TestClient], audit: InMemoryAuditTrail
) -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return _permissions_ok(request)

    response = make_client(handler).get("/api/v1/chat/probe")

    _assert_error(response, 401, "AUTH_ACCESS_TOKEN_FAILED")
    assert calls == []
    [event] = audit.list_events()
    assert event.action.value == "AccessTokenValidationFailed"


@pytest.mark.parametrize("authorization", ["Basic abc", "Bearer", "Bearer   "])
def test_authorization_sem_bearer_responde_401(
    make_client: Callable[[Handler], TestClient], authorization: str
) -> None:
    response = make_client(_permissions_ok).get(
        "/api/v1/chat/probe", headers={"Authorization": authorization}
    )
    _assert_error(response, 401, "AUTH_ACCESS_TOKEN_FAILED")


def test_token_recusado_pela_auth_responde_401(
    make_client: Callable[[Handler], TestClient], audit: InMemoryAuditTrail
) -> None:
    response = make_client(lambda request: httpx.Response(401)).get(
        "/api/v1/chat/probe", headers={"Authorization": f"Bearer {_token()}"}
    )
    _assert_error(response, 401, "AUTH_ACCESS_TOKEN_FAILED")
    # O evento de auditoria nunca leva o token.
    assert _token() not in repr(audit.list_events())


def test_token_sem_sub_responde_401(make_client: Callable[[Handler], TestClient]) -> None:
    # Sem saber quem chama, o Chat nao sabe de quem sao as conversas (fail closed).
    response = make_client(_permissions_ok).get(
        "/api/v1/chat/probe", headers={"Authorization": f"Bearer {_token(sub=None)}"}
    )
    _assert_error(response, 401, "AUTH_ACCESS_TOKEN_FAILED")


# 403 da senha temporaria


def test_senha_temporaria_responde_403_sem_auditoria_de_acesso_negado(
    make_client: Callable[[Handler], TestClient], audit: InMemoryAuditTrail
) -> None:
    response = make_client(lambda request: httpx.Response(403)).get(
        "/api/v1/chat/probe", headers={"Authorization": f"Bearer {_token()}"}
    )
    error = _assert_error(response, 403, "AUTH_PASSWORD_CHANGE_REQUIRED")
    assert not error.get("details")
    assert audit.list_events() == []


# 503


def test_auth_fora_do_ar_responde_503(make_client: Callable[[Handler], TestClient]) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("fora do ar", request=request)

    response = make_client(handler).get(
        "/api/v1/chat/probe", headers={"Authorization": f"Bearer {_token()}"}
    )
    _assert_error(response, 503, "SERVICE_UNAVAILABLE")


def test_auth_com_erro_interno_responde_503(make_client: Callable[[Handler], TestClient]) -> None:
    response = make_client(lambda request: httpx.Response(500)).get(
        "/api/v1/chat/probe", headers={"Authorization": f"Bearer {_token()}"}
    )
    _assert_error(response, 503, "SERVICE_UNAVAILABLE")


def test_resposta_invalida_da_auth_responde_503(
    make_client: Callable[[Handler], TestClient],
) -> None:
    response = make_client(lambda request: httpx.Response(200, json={"x": 1})).get(
        "/api/v1/chat/probe", headers={"Authorization": f"Bearer {_token()}"}
    )
    _assert_error(response, 503, "SERVICE_UNAVAILABLE")


# 400


def test_campo_desconhecido_no_corpo_responde_400_sem_ecoar_o_valor(
    make_client: Callable[[Handler], TestClient],
) -> None:
    response = make_client(_permissions_ok).post(
        "/api/v1/chat/probe",
        headers={"Authorization": f"Bearer {_token()}"},
        json={"name": "Turno", "email": SECRET_VALUE},
    )
    error = _assert_error(response, 400, "VALIDATION_ERROR")
    assert error["details"] == {"field": "email"}
    assert SECRET_VALUE not in response.text


def test_campo_invalido_no_corpo_responde_400_sem_ecoar_o_valor(
    make_client: Callable[[Handler], TestClient],
) -> None:
    response = make_client(_permissions_ok).post(
        "/api/v1/chat/probe",
        headers={"Authorization": f"Bearer {_token()}"},
        json={"name": {"valor": SECRET_VALUE}},
    )
    error = _assert_error(response, 400, "VALIDATION_ERROR")
    assert error["details"] == {"field": "name"}
    assert SECRET_VALUE not in response.text


def test_parametro_desconhecido_responde_400_sem_ecoar_o_valor(
    make_client: Callable[[Handler], TestClient],
) -> None:
    response = make_client(_permissions_ok).get(
        f"/api/v1/chat/probe?email={SECRET_VALUE}",
        headers={"Authorization": f"Bearer {_token()}"},
    )
    error = _assert_error(response, 400, "VALIDATION_ERROR")
    assert error["details"] == {"field": "email"}
    assert SECRET_VALUE not in response.text


def test_parametro_invalido_ou_repetido_responde_400(
    make_client: Callable[[Handler], TestClient],
) -> None:
    client = make_client(_permissions_ok)
    headers = {"Authorization": f"Bearer {_token()}"}
    for query in (f"limit={SECRET_VALUE}", "limit=10&limit=20"):
        response = client.get(f"/api/v1/chat/probe?{query}", headers=headers)
        error = _assert_error(response, 400, "VALIDATION_ERROR")
        assert error["details"] == {"field": "limit"}
        assert SECRET_VALUE not in response.text


# Correlacao e rota inexistente


def test_correlacao_recebida_volta_na_resposta_e_segue_para_a_auth(
    make_client: Callable[[Handler], TestClient],
) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _permissions_ok(request)

    response = make_client(handler).get(
        "/api/v1/chat/probe",
        headers={"Authorization": f"Bearer {_token()}", "X-Correlation-ID": "corr-123"},
    )
    assert response.headers["X-Correlation-ID"] == "corr-123"
    assert seen[0].headers["X-Correlation-ID"] == "corr-123"


def test_correlacao_invalida_e_substituida(make_client: Callable[[Handler], TestClient]) -> None:
    response = make_client(_permissions_ok).get(
        "/api/v1/chat/probe",
        headers={"Authorization": f"Bearer {_token()}", "X-Correlation-ID": "a b<script>"},
    )
    assert response.headers["X-Correlation-ID"] not in ("a b<script>", "")


def test_rota_inexistente_responde_no_envelope(make_client: Callable[[Handler], TestClient]) -> None:
    response = make_client(_permissions_ok).get("/api/v1/chat/nao-existe")
    _assert_error(response, 404, "NOT_FOUND")


def test_health_check() -> None:
    response = TestClient(create_app()).get("/health")
    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"service": "chat-api", "status": "ok"}}


def test_falha_da_trilha_vai_ao_log_json_com_a_correlacao(
    make_client: Callable[[Handler], TestClient],
    audit: InMemoryAuditTrail,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A falha ao gravar o acesso negado sai em JSON, com a correlacao (revisao do #159)."""

    def falhar(event: object) -> None:
        raise RuntimeError("trilha fora do ar")

    monkeypatch.setattr(audit, "record", falhar)
    linhas: list[str] = []

    class Captura(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            linhas.append(record.getMessage())

    logger = logging.getLogger("teste.chat_api.access_audit")
    logger.handlers = [Captura()]
    logger.propagate = False
    logger.setLevel(logging.INFO)
    monkeypatch.setattr(access_audit, "audit_failure_logger", lambda: logger)

    response = make_client(_permissions_ok).get(
        "/api/v1/chat/probe", headers={"X-Correlation-ID": "corr-123"}
    )

    # A resposta da operacao nao muda.
    _assert_error(response, 401, "AUTH_ACCESS_TOKEN_FAILED")
    [linha] = linhas
    registro = json.loads(linha)
    assert registro["level"] == "WARNING"
    assert registro["service"] == "chat-api"
    assert registro["eventType"] == "audit_failure"
    assert registro["action"] == "AccessTokenValidationFailed"
    assert registro["errorType"] == "RuntimeError"
    assert registro["correlationId"] == "corr-123"
