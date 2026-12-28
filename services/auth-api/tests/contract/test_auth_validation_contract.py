"""Validacao HTTP 400 segura e estrita (ADR-011, TASK-AUTH-025)."""

from __future__ import annotations

import logging
import re
from dataclasses import replace
from typing import Annotated

import pytest
from fastapi import Depends, FastAPI, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import PlainTextResponse
from fastapi.testclient import TestClient
from pydantic import BaseModel

from auth_api.api.dependencies import get_auth_settings
from auth_api.api.routes import auth_router, keys_router
from auth_api.api.validation import (
    StrictQueryRoute,
    has_strict_query_validation,
    register_validation_error_handler,
    reject_unknown_query_params,
    request_validation_exception_handler,
)
from auth_api.main import app, health_router

SENHA_SECRETA = "Senha-Secreta-Que-Nao-Pode-Vazar-123"
PARAMETRO_DESCONHECIDO = "parametroDesconhecido"


def _assert_validation_error(response, field: str | None = None) -> dict:
    assert response.status_code == 400
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["message"] == "Um ou mais campos são inválidos."

    if field is not None:
        assert body["error"]["details"]["field"] == field

    return body


def _operacoes_do_servico() -> list[tuple[str, str]]:
    operacoes = []

    for path, metodos in app.openapi()["paths"].items():
        for metodo in metodos:
            operacoes.append((metodo.upper(), re.sub(r"\{[^}]+\}", "user-001", path)))

    return operacoes


def test_corpo_invalido_retorna_400_com_validation_error_e_nao_422(auth_http_context) -> None:
    response = auth_http_context.Client.post("/api/v1/auth/login", json={"email": "a@b.com"})

    body = _assert_validation_error(response)
    assert response.status_code != 422
    assert body["error"]["details"] == {"field": "password"}


def test_resposta_identifica_o_campo_sem_devolver_o_valor(auth_http_context) -> None:
    email_invalido = "valor-recebido-sem-arroba"

    response = auth_http_context.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": email_invalido},
    )

    body = _assert_validation_error(response, field="email")
    assert body["error"]["details"] == {"field": "email"}
    assert email_invalido not in response.text
    assert "input" not in response.text
    assert auth_http_context.PasswordResetEmailSender.Emails == []


@pytest.mark.parametrize(
    "corpo",
    [
        # Sem deviceIdentifier: o 422 do FastAPI repetiria o corpo inteiro em `input`.
        {"email": "pessoa@example.com", "password": SENHA_SECRETA},
        {"email": "pessoa@example.com", "password": [SENHA_SECRETA], "deviceIdentifier": "d-1"},
        {"email": "pessoa@example.com", "password": {"valor": SENHA_SECRETA}, "deviceIdentifier": "d-1"},
    ],
    ids=["sem-dispositivo", "senha-em-lista", "senha-em-objeto"],
)
def test_login_com_senha_invalida_nao_devolve_a_senha_na_resposta_nem_no_log(
    auth_http_context, caplog, corpo: dict
) -> None:
    caplog.set_level(logging.DEBUG)

    response = auth_http_context.Client.post("/api/v1/auth/login", json=corpo)

    _assert_validation_error(response)
    assert SENHA_SECRETA not in response.text
    assert SENHA_SECRETA not in caplog.text
    assert SENHA_SECRETA not in repr(auth_http_context.AuditRepository.list_events())
    assert auth_http_context.PasswordService.VerificationCalls == 0


def test_campo_desconhecido_no_corpo_retorna_400_e_nao_processa(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        "/api/v1/auth/login",
        json={
            "email": auth_http_context.User.email,
            "password": "senha-segura",
            "deviceIdentifier": "dispositivo-teste",
            "campoDesconhecido": "qualquer",
        },
    )

    body = _assert_validation_error(response, field="campoDesconhecido")
    assert "reason" not in body["error"]["details"]
    assert "qualquer" not in response.text
    assert auth_http_context.PasswordService.VerificationCalls == 0
    assert auth_http_context.AuditRepository.list_events() == []


def test_parametro_de_consulta_desconhecido_retorna_400_e_nao_processa(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        f"/api/v1/auth/login?{PARAMETRO_DESCONHECIDO}=valor-da-consulta",
        json={
            "email": auth_http_context.User.email,
            "password": "senha-segura",
            "deviceIdentifier": "dispositivo-teste",
        },
    )

    body = _assert_validation_error(response, field=PARAMETRO_DESCONHECIDO)
    assert "reason" not in body["error"]["details"]
    assert "valor-da-consulta" not in response.text
    assert auth_http_context.PasswordService.VerificationCalls == 0
    assert auth_http_context.AuditRepository.list_events() == []


def test_erro_de_operacao_que_devolve_csv_usa_o_envelope_json() -> None:
    # O auth-api nao tem rota CSV; a rota abaixo exercita o mesmo handler e a mesma rota.
    app_csv = FastAPI()
    app_csv.router.route_class = StrictQueryRoute
    register_validation_error_handler(app_csv)

    @app_csv.get("/exportacao", response_class=PlainTextResponse)
    def exportar(limite: int = Query()) -> PlainTextResponse:
        return PlainTextResponse(f"linha\n{limite}\n", media_type="text/csv")

    client = TestClient(app_csv)

    assert client.get("/exportacao?limite=1").headers["content-type"].startswith("text/csv")
    _assert_validation_error(client.get("/exportacao?limite=texto"), field="limite")
    _assert_validation_error(client.get("/exportacao"), field="limite")
    _assert_validation_error(
        client.get(f"/exportacao?limite=1&{PARAMETRO_DESCONHECIDO}=1"),
        field=PARAMETRO_DESCONHECIDO,
    )


def test_handler_global_esta_registrado_no_app() -> None:
    assert app.exception_handlers[RequestValidationError] is request_validation_exception_handler


def test_toda_rota_do_servico_recusa_parametro_de_consulta_desconhecido_pela_rota() -> None:
    rotas_de_api = [*auth_router.routes, *health_router.routes, *keys_router.routes]

    assert rotas_de_api
    assert all(isinstance(route, StrictQueryRoute) for route in rotas_de_api)
    assert all(has_strict_query_validation(route) for route in rotas_de_api)
    assert len(_operacoes_do_servico()) == sum(len(route.methods) for route in rotas_de_api)


@pytest.mark.parametrize(("metodo", "caminho"), _operacoes_do_servico())
def test_nenhum_endpoint_escapa_do_handler_global(auth_http_context, metodo: str, caminho: str) -> None:
    response = auth_http_context.Client.request(
        metodo,
        caminho,
        params={PARAMETRO_DESCONHECIDO: "1"},
        headers={"Idempotency-Key": "chave-001"},
    )

    _assert_validation_error(response, field=PARAMETRO_DESCONHECIDO)


def test_todo_corpo_de_requisicao_do_contrato_recusa_campo_desconhecido() -> None:
    openapi = app.openapi()
    schemas = openapi["components"]["schemas"]
    corpos = [
        operacao["requestBody"]["content"]["application/json"]["schema"]["$ref"].rsplit("/", 1)[-1]
        for metodos in openapi["paths"].values()
        for operacao in metodos.values()
        if "requestBody" in operacao
    ]

    assert corpos
    assert all(schemas[nome].get("additionalProperties") is False for nome in corpos)


@pytest.mark.parametrize("ambiente", ["development", "production"])
def test_operacao_interna_sem_token_de_servico_recebe_401_antes_da_consulta_desconhecida(
    auth_http_context, ambiente: str
) -> None:
    # SPEC-004 (ADR-031): fora de local e test a rota existe e exige o token de servico; a
    # autenticacao do chamador vem antes da recusa dos parametros desconhecidos.
    settings = app.dependency_overrides[get_auth_settings]()
    app.dependency_overrides[get_auth_settings] = lambda: replace(settings, sura_env=ambiente)

    revogacao = auth_http_context.Client.post(
        f"/api/v1/auth/users/user-001/sessions/revoke?{PARAMETRO_DESCONHECIDO}=1",
        headers={"Idempotency-Key": "chave-001"},
    )
    invalidacao = auth_http_context.Client.post(
        f"/api/v1/auth/authorization-cache/invalidations?{PARAMETRO_DESCONHECIDO}=1",
        json={"campoDesconhecido": True},
    )

    assert revogacao.status_code == invalidacao.status_code == 401
    assert revogacao.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert invalidacao.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


class CorpoDeTeste(BaseModel):
    valor: int | str
    itens: list[int]


class FiltroDeTeste(BaseModel):
    limite: int


def _app_estrito() -> FastAPI:
    app_estrito = FastAPI()
    app_estrito.router.route_class = StrictQueryRoute
    register_validation_error_handler(app_estrito)

    return app_estrito


def test_campo_de_uniao_ou_lista_e_identificado_pelo_nome_do_campo() -> None:
    app_estrito = _app_estrito()

    @app_estrito.post("/corpo")
    def receber(corpo: CorpoDeTeste) -> dict:
        return {}

    client = TestClient(app_estrito)

    _assert_validation_error(client.post("/corpo", json={"valor": [1], "itens": [1]}), field="valor")
    _assert_validation_error(client.post("/corpo", json={"valor": 1, "itens": ["x"]}), field="itens")


def test_modelo_de_consulta_aceita_os_campos_declarados_e_recusa_os_demais() -> None:
    app_estrito = _app_estrito()

    @app_estrito.get("/lista")
    def listar(filtro: Annotated[FiltroDeTeste, Query()]) -> dict:
        return {"limite": filtro.limite}

    client = TestClient(app_estrito)

    assert client.get("/lista?limite=3").status_code == 200
    _assert_validation_error(
        client.get(f"/lista?limite=3&{PARAMETRO_DESCONHECIDO}=1"),
        field=PARAMETRO_DESCONHECIDO,
    )


def test_rota_recriada_com_a_verificacao_nao_a_duplica() -> None:
    def endpoint() -> dict:
        return {}

    route = StrictQueryRoute(
        "/x", endpoint, dependencies=[Depends(reject_unknown_query_params)]
    )

    assert sum(d.dependency is reject_unknown_query_params for d in route.dependencies) == 1


def test_nome_de_campo_desconhecido_longo_e_truncado(auth_http_context) -> None:
    nome_longo = "x" * 1000

    response = auth_http_context.Client.get(f"/api/v1/health?{nome_longo}=1")

    _assert_validation_error(response, field="x" * 128)
    assert nome_longo not in response.text
