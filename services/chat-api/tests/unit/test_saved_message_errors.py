"""Respostas HTTP dos erros da SPEC-034 (T010): codigo, status e envelope, sem `details`."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from chat_api.api.errors import register_error_handlers
from chat_api.application.errors import (
    MessageCategoryLimitReachedError,
    MessageCategoryNameTakenError,
    MessageCategoryNotFoundError,
    MessageNotFoundError,
    PinnedMessagesLimitReachedError,
)
from chat_api.domain.saved_messages import CategoryNameProblem, InvalidCategoryNameError

CASES = [
    (MessageNotFoundError(), 404, "MESSAGE_NOT_FOUND", "Mensagem não encontrada."),
    (
        MessageCategoryNotFoundError(),
        404,
        "MESSAGE_CATEGORY_NOT_FOUND",
        "Categoria não encontrada.",
    ),
    (
        PinnedMessagesLimitReachedError(),
        409,
        "PINNED_MESSAGES_LIMIT_REACHED",
        "Já há 3 mensagens fixadas.",
    ),
    (
        MessageCategoryNameTakenError(),
        409,
        "MESSAGE_CATEGORY_NAME_TAKEN",
        "Já existe uma categoria com esse nome.",
    ),
    (
        MessageCategoryLimitReachedError(),
        409,
        "MESSAGE_CATEGORY_LIMIT_REACHED",
        "Você já tem 20 categorias.",
    ),
]


def _client(error: Exception) -> TestClient:
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/erro")
    def raise_error() -> None:
        raise error

    return TestClient(app)


@pytest.mark.parametrize(("error", "status_code", "code", "message"), CASES)
def test_erro_vira_a_resposta_do_contrato(
    error: Exception, status_code: int, code: str, message: str
) -> None:
    response = _client(error).get("/erro")

    assert response.status_code == status_code
    assert response.json() == {
        "success": False,
        "error": {"code": code, "message": message, "details": {}},
    }


def test_nome_de_categoria_invalido_aponta_o_campo_sem_o_valor() -> None:
    response = _client(InvalidCategoryNameError(CategoryNameProblem.CONTROL_CHARACTER)).get(
        "/erro"
    )

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["details"] == {"field": "name"}
