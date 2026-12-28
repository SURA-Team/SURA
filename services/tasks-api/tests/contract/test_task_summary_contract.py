"""Contrato de `getTaskSummary` (`GET /api/v1/tasks/{taskId}/summary`; SPEC-030, T065).

Operacao interna, so para o Servico de Chat, com o token de servico (ADR-031): o resumo
traz so o titulo, quem criou, quando e a origem (pesquisa R7 da SPEC-030). Fora de `local`
e `test`, sem token ou com token invalido, HTTP 401; com o token de outro servico, HTTP
403 sem `details.requiredPermission`. A tarefa vem da unidade de trabalho em memoria.
"""

from __future__ import annotations

import uuid
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

import pytest
import yaml
from contract_schema import CONTRACT, assert_error_example, assert_matches
from fastapi.testclient import TestClient
from memory_uow import MemoryUnitOfWork
from sura_common.contract_testing import assert_matches_contract
from sura_common.service_auth import ServiceTokenError

from tasks_api.api.dependencies import get_tasks_settings, get_unit_of_work
from tasks_api.api.internal_auth import (
    INTERNAL_OPERATION_CONSUMERS,
    get_service_token_verifier,
)
from tasks_api.domain.task import SourceType, TaskSource, new_task
from tasks_api.main import create_app
from tasks_api.settings import TasksSettings

URL = "/api/v1/tasks/{}/summary"
NOW = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)
SOURCE = TaskSource(SourceType.CHAT_MESSAGE, "conv-1", "msg-1")


class FakeVerifier:
    """Aceita `token-<servico>` e devolve o servico; o resto e token invalido."""

    def verify(self, token: str) -> str:
        if not token.startswith("token-"):
            raise ServiceTokenError("token invalido")
        return token.removeprefix("token-")


def _client(uow: MemoryUnitOfWork, sura_env: str = "test") -> TestClient:
    app = create_app()
    app.dependency_overrides[get_unit_of_work] = lambda: uow
    app.dependency_overrides[get_tasks_settings] = lambda: TasksSettings(
        sura_env=sura_env, service_client_secret="segredo"
    )
    app.dependency_overrides[get_service_token_verifier] = FakeVerifier
    return TestClient(app)


def _store(uow: MemoryUnitOfWork, **changes: Any) -> str:
    task = replace(
        new_task(
            task_id=str(uuid.uuid4()),
            title="Liberar late checkout do 304",
            created_by="u-12",
            idempotency_key=str(uuid.uuid4()),
            now=NOW,
            description="Texto que nao sai no resumo",
            assignee_id="u-57",
        ),
        **changes,
    )
    uow.tasks.add(task)
    return task.id


def test_resumo_com_a_origem_so_com_os_campos_do_contrato() -> None:
    uow = MemoryUnitOfWork()
    task_id = _store(uow, source=SOURCE)

    response = _client(uow).get(URL.format(task_id))

    assert response.status_code == 200, response.text
    assert_matches(response.json(), "TaskSummaryEnvelope")
    assert response.json()["data"] == {
        "id": task_id,
        "title": "Liberar late checkout do 304",
        "createdById": "u-12",
        "createdAt": "2026-12-18T12:00:00Z",
        "source": {"type": "chatMessage", "conversationId": "conv-1", "messageId": "msg-1"},
    }


def test_resumo_sem_origem_nao_traz_source() -> None:
    uow = MemoryUnitOfWork()
    task_id = _store(uow)

    response = _client(uow).get(URL.format(task_id))

    assert response.status_code == 200
    assert_matches(response.json(), "TaskSummaryEnvelope")
    assert "source" not in response.json()["data"]


@pytest.mark.parametrize("excluida", [False, True], ids=["inexistente", "lembrete-excluido"])
def test_tarefa_inexistente_ou_excluida_responde_404(excluida: bool) -> None:
    uow = MemoryUnitOfWork()
    task_id = _store(uow, deleted_at=NOW) if excluida else str(uuid.uuid4())

    response = _client(uow).get(URL.format(task_id))

    assert_error_example(response, 404, "TaskNotFound")


def test_lembrete_responde_404_porque_so_quem_criou_pode_ve_lo() -> None:
    # O aviso do Chat leva o titulo a todos da conversa (ADR-047, item 4).
    uow = MemoryUnitOfWork()
    task_id = _store(uow, assignee_id="u-12", source=SOURCE)

    response = _client(uow).get(URL.format(task_id))

    assert_error_example(response, 404, "TaskNotFound")
    assert "late checkout" not in response.text


def test_tarefa_devolvida_a_quem_criou_continua_com_resumo() -> None:
    # Sem responsavel, ela ainda e uma tarefa entre pessoas, e nao um lembrete.
    uow = MemoryUnitOfWork()
    task_id = _store(uow, assignee_id=None)

    response = _client(uow).get(URL.format(task_id))

    assert response.status_code == 200, response.text


@pytest.mark.parametrize(
    "headers",
    [{}, {"Authorization": "Bearer invalido"}, {"Authorization": "Basic token-chat"}],
    ids=["sem-token", "token-invalido", "outro-esquema"],
)
def test_fora_de_local_e_test_sem_token_valido_responde_401(headers: dict[str, str]) -> None:
    uow = MemoryUnitOfWork()
    task_id = _store(uow)

    response = _client(uow, sura_env="dev").get(URL.format(task_id), headers=headers)

    assert_error_example(response, 401, "ServiceTokenFailed")


def test_servico_que_nao_consome_responde_403_sem_permissao_no_detalhe() -> None:
    uow = MemoryUnitOfWork()
    task_id = _store(uow)

    response = _client(uow, sura_env="dev").get(
        URL.format(task_id), headers={"Authorization": "Bearer token-arquivos"}
    )

    assert_error_example(response, 403, "ServiceNotAllowed")
    assert "details" not in response.json()["error"] or not response.json()["error"]["details"]


def test_o_chat_com_o_token_de_servico_recebe_o_resumo() -> None:
    uow = MemoryUnitOfWork()
    task_id = _store(uow)

    response = _client(uow, sura_env="dev").get(
        URL.format(task_id), headers={"Authorization": "Bearer token-chat"}
    )

    assert response.status_code == 200
    assert_matches(response.json(), "TaskSummaryEnvelope")


def test_consumidores_iguais_ao_contrato() -> None:
    contract = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    operation = contract["paths"]["/tasks/{taskId}/summary"]["get"]

    assert operation["security"] == [{"serviceToken": []}]
    consumers = INTERNAL_OPERATION_CONSUMERS["getTaskSummary"]
    assert_matches_contract(consumers, operation["x-sura-consumidor"], operation)
