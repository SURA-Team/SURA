"""Tratadores de erro do tasks-api em um app de teste (SPEC-035, T005).

As rotas reais entram nas fases 3 e 4; aqui conta so a conversao para o envelope.
"""

from __future__ import annotations

from fastapi import FastAPI, Query
from fastapi.testclient import TestClient

from tasks_api.api.errors import register_error_handlers
from tasks_api.application.errors import (
    DependencyUnavailableError,
    InvalidFieldError,
    TaskNotFoundError,
)
from tasks_api.domain.task import normalize_title


def _client() -> TestClient:
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/limite")
    def limit(page_size: int = Query(alias="pageSize", le=100)) -> dict[str, int]:
        return {"pageSize": page_size}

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

    return TestClient(app)


def test_validacao_devolve_400_com_o_campo_sem_o_valor() -> None:
    response = _client().get("/limite", params={"pageSize": "valor-secreto"})

    assert response.status_code == 400
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["details"] == {"field": "pageSize"}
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
