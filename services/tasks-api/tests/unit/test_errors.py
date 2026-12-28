"""Tratadores de erro do tasks-api em um app de teste (SPEC-035, T005; SPEC-036, T015).

Aqui conta so a conversao para o envelope; as rotas reais tem testes de contrato.
"""

from __future__ import annotations

import pytest
from contract_schema import contract_example
from fastapi import FastAPI, Query
from fastapi.testclient import TestClient

from tasks_api.api.errors import register_error_handlers
from tasks_api.api.validation import StrictModel
from tasks_api.application.errors import (
    DependencyUnavailableError,
    InvalidFieldError,
    PreconditionFailedError,
    PreconditionRequiredError,
    TaskActionNotAllowedError,
    TaskNotFoundError,
)
from tasks_api.domain.task import normalize_title


class Body(StrictModel):
    title: str


def _client() -> TestClient:
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/limite")
    def limit(page_size: int = Query(alias="pageSize", le=100)) -> dict[str, int]:
        return {"pageSize": page_size}

    @app.get("/obrigatorio")
    def required(search: str = Query()) -> dict[str, str]:
        return {"search": search}

    @app.post("/corpo")
    def body(payload: Body) -> dict[str, str]:
        return {"title": payload.title}

    @app.get("/fora")
    def unavailable() -> None:
        raise DependencyUnavailableError("users-api")

    @app.get("/responsavel")
    def not_eligible() -> None:
        raise InvalidFieldError("assigneeId", "assignee_not_eligible")

    @app.get("/titulo")
    def empty_title() -> None:
        normalize_title("   ")

    @app.get("/tarefa")
    def missing() -> None:
        raise TaskNotFoundError

    @app.get("/acao")
    def not_allowed() -> None:
        raise TaskActionNotAllowedError

    @app.get("/versao-antiga")
    def stale() -> None:
        raise PreconditionFailedError

    @app.get("/sem-versao")
    def missing_version() -> None:
        raise PreconditionRequiredError

    return TestClient(app)


def test_validacao_devolve_400_com_o_campo_sem_o_valor() -> None:
    response = _client().get("/limite", params={"pageSize": "valor-secreto"})

    assert response.status_code == 400
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["details"] == {"field": "pageSize", "reason": "invalid_format"}
    assert "valor-secreto" not in response.text


def test_campo_ausente_leva_o_motivo_required() -> None:
    response = _client().get("/obrigatorio")

    assert response.json()["error"]["details"] == {"field": "search", "reason": "required"}


def test_campo_desconhecido_vai_sem_motivo() -> None:
    response = _client().post("/corpo", json={"title": "x", "extra": "valor-secreto"})

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "extra"}
    assert "valor-secreto" not in response.text


def test_dependencia_fora_devolve_503() -> None:
    response = _client().get("/fora")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert "users-api" not in response.text


def test_erro_de_campo_leva_o_motivo() -> None:
    response = _client().get("/responsavel")

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {
        "field": "assigneeId",
        "reason": "assignee_not_eligible",
    }


def test_titulo_vazio_do_dominio_vira_400_required() -> None:
    response = _client().get("/titulo")

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "title", "reason": "required"}


def test_tarefa_nao_encontrada_devolve_404() -> None:
    response = _client().get("/tarefa")

    assert response.status_code == 404
    error = response.json()["error"]
    assert (error["code"], error["message"]) == ("TASK_NOT_FOUND", "Tarefa não encontrada.")


@pytest.mark.parametrize(
    ("path", "status_code", "response_name"),
    [
        ("/acao", 409, "TaskActionNotAllowed"),
        ("/versao-antiga", 412, "PreconditionFailed"),
        ("/sem-versao", 428, "PreconditionRequired"),
    ],
)
def test_erros_das_alteracoes_seguem_o_exemplo_do_contrato(
    path: str, status_code: int, response_name: str
) -> None:
    response = _client().get(path)

    assert response.status_code == status_code
    error, expected = response.json()["error"], contract_example(response_name)["error"]
    assert (error["code"], error["message"]) == (expected["code"], expected["message"])
