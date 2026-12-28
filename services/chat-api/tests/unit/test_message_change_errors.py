"""Mapeamento HTTP dos erros novos da SPEC-031 (T014; pesquisa R10) e do `kind` recusado
(T009), no envelope `{ success, error }` do contrato de Chat."""

from __future__ import annotations

import pytest
from contract_schemas import assert_openapi_schema
from fastapi import FastAPI
from fastapi.testclient import TestClient

from chat_api.api.errors import register_error_handlers
from chat_api.application.errors import MessageNotFoundError, MessageWindowExpiredError
from chat_api.domain.message import InvalidMessageKindError


def _client(error: Exception) -> TestClient:
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/falha")
    def fail() -> None:
        raise error

    return TestClient(app)


@pytest.mark.parametrize(
    ("error", "status", "code", "message"),
    [
        (MessageNotFoundError(), 404, "MESSAGE_NOT_FOUND", "Mensagem não encontrada."),
        (
            MessageWindowExpiredError(),
            409,
            "MESSAGE_WINDOW_EXPIRED",
            "O prazo para editar ou excluir esta mensagem terminou.",
        ),
    ],
    ids=["mensagem-nao-encontrada", "prazo-vencido"],
)
def test_erros_da_mensagem_viram_a_resposta_do_contrato(
    error: Exception, status: int, code: str, message: str
) -> None:
    response = _client(error).get("/falha")

    assert response.status_code == status
    payload = response.json()
    assert payload["success"] is False
    assert (payload["error"]["code"], payload["error"]["message"]) == (code, message)
    assert_openapi_schema(payload, "Error")


def test_kind_desconhecido_vira_400_no_campo_kind() -> None:
    response = _client(InvalidMessageKindError("kind")).get("/falha")

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"] == {"field": "kind"}
