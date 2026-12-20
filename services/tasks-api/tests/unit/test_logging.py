"""Logs e chamadas internas do tasks-api (SPEC-035, T003).

Adaptado de `chat-api/tests/unit/test_logging.py` e `test_service_token.py`: o log tecnico
das dependencias nao grava token nem dado pessoal, leva o `correlationId` e o nome do
servico, e o `InternalHttpCaller` envia e renova o token de servico (ADR-031).
"""

from __future__ import annotations

import json
import logging
from typing import Any

import httpx
import pytest
from sura_common.logging import install_access_log_filter, redact_query_values
from sura_common.service_auth import ServiceTokenProvider, ServiceTokenUnavailableError

from tasks_api.application.errors import DependencyUnavailableError
from tasks_api.application.ports.search_log import SearchLogEntry
from tasks_api.application.ports.team_log import TeamLogEntry
from tasks_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from tasks_api.infrastructure.clients.dependency_failure_log import (
    HTTP_STATUS,
    NETWORK_ERROR,
    SERVICE_TOKEN_UNAVAILABLE,
    DependencyFailureLog,
)
from tasks_api.infrastructure.clients.internal_http import InternalHttpCaller
from tasks_api.infrastructure.json_logging import json_stdout_logger
from tasks_api.infrastructure.search_log import StructuredSearchLog
from tasks_api.infrastructure.team_log import StructuredTeamLog

TOKEN = "eyJhbGciOiJSUzI1NiJ9.segredo.assinatura"
NAME = "Ana Souza"
EMAIL = "ana@exemplo.com"
PHONE = "+5541999998888"
SECRET = "segredo-do-tasks-de-teste-com-mais-de-32-caracteres"
SERVICE_ID = "gerenciamento-de-tarefas"
AUDIENCE = "usuarios"


class Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.records: list[dict[str, Any]] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(json.loads(record.getMessage()))


class FakeTokens:
    """Auth API de mentira: emite `token-1`, `token-2`... e guarda os destinos pedidos."""

    def __init__(self) -> None:
        self.audiences: list[str] = []
        self.error: ServiceTokenUnavailableError | None = None

    def __call__(self, body: Any, correlation_id: str | None) -> Any:
        if self.error is not None:
            raise self.error
        self.audiences.append(body["audience"])
        return {
            "data": {"serviceToken": f"token-{len(self.audiences)}", "expiresIn": 900}
        }


def _provider(tokens: FakeTokens) -> ServiceTokenProvider:
    return ServiceTokenProvider(
        service_id=SERVICE_ID,
        service_secret=SECRET,
        request_token=tokens,
        failure_backoff_seconds=0,
    )


def _caller(
    handler: Any,
    *,
    capture: Capture | None = None,
    service_tokens: ServiceTokenProvider | None = None,
    max_retries: int = 0,
    circuit_breaker: CircuitBreaker | None = None,
) -> InternalHttpCaller:
    logger = logging.getLogger(f"tests.tasks.internal_http.{id(handler)}")
    logger.handlers = [capture or Capture()]
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return InternalHttpCaller(
        dependency="users-api",
        client=httpx.Client(
            base_url="http://users", transport=httpx.MockTransport(handler)
        ),
        circuit_breaker=circuit_breaker
        or CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        max_retries=max_retries,
        failure_log=DependencyFailureLog("users-api", env="test", logger=logger),
        service_tokens=service_tokens,
        audience=AUDIENCE if service_tokens is not None else None,
    )


# Log tecnico das dependencias


def test_falha_de_dependencia_nao_registra_dado_sensivel() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        # Mesmo que a dependencia devolva dados pessoais no erro, eles nao vao ao log.
        return httpx.Response(500, json={"name": NAME, "email": EMAIL, "phone": PHONE})

    capture = Capture()
    caller = _caller(handler, capture=capture, max_retries=1)

    with pytest.raises(DependencyUnavailableError) as exc_info:
        caller.get(
            "users/directory",
            params={"search": NAME},
            headers={"X-User-Token": TOKEN},
            correlation_id="corr-1",
        )

    assert exc_info.value.dependency == "users-api"
    [record] = capture.records
    assert record["service"] == "tasks-api"
    assert record["env"] == "test"
    assert record["dependency"] == "users-api"
    assert record["reason"] == HTTP_STATUS
    assert record["statusCode"] == 500
    assert record["correlationId"] == "corr-1"
    text = json.dumps(record, ensure_ascii=False)
    for secret in (TOKEN, NAME, EMAIL, PHONE):
        assert secret not in text


def test_falha_de_rede_registra_so_o_tipo_do_erro() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"falhou ao chamar {EMAIL}", request=request)

    capture = Capture()
    with pytest.raises(DependencyUnavailableError):
        _caller(handler, capture=capture).get(
            "users/directory", correlation_id="corr-2"
        )

    [record] = capture.records
    assert record["reason"] == NETWORK_ERROR
    assert record["errorType"] == "ConnectError"
    assert EMAIL not in json.dumps(record, ensure_ascii=False)


def test_logger_json_escreve_so_a_mensagem_e_nao_propaga() -> None:
    # Logger so deste teste: o `tasks_api.dependencies` ja pode ter sido criado por outro
    # teste, e o resultado dependia da ordem (revisao do PR #177).
    name = "tasks_api.test_json_stdout_logger"
    logging.getLogger(name).handlers.clear()
    logger = json_stdout_logger(name)

    assert logger.propagate is False
    assert logger.level == logging.INFO
    [handler] = logger.handlers
    assert handler.formatter is not None
    assert handler.formatter._fmt == "%(message)s"
    # Chamar de novo nao duplica o handler.
    assert json_stdout_logger(name).handlers == [handler]


def test_log_de_acesso_nao_grava_os_valores_da_query_string() -> None:
    install_access_log_filter()
    redacted = redact_query_values(f"/api/v1/tasks?search={NAME.replace(' ', '%20')}")
    assert "Ana" not in redacted


# Token de servico (ADR-031)


def test_com_provedor_o_token_do_destino_vai_em_authorization() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={})

    tokens = FakeTokens()
    caller = _caller(handler, service_tokens=_provider(tokens))
    caller.get("users/directory", correlation_id="corr-1")
    caller.get("users/directory", correlation_id="corr-2")

    assert [request.headers["Authorization"] for request in seen] == [
        "Bearer token-1"
    ] * 2
    assert [request.headers["X-Correlation-ID"] for request in seen] == [
        "corr-1",
        "corr-2",
    ]
    assert tokens.audiences == [AUDIENCE]


def test_sem_provedor_a_chamada_sai_sem_authorization() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={})

    _caller(handler).get("users/directory", correlation_id="corr-1")

    assert "Authorization" not in seen[0].headers


def test_token_recusado_pelo_destino_sai_do_cache() -> None:
    statuses = iter([401, 200])
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(next(statuses), json={})

    caller = _caller(handler, service_tokens=_provider(FakeTokens()))

    with pytest.raises(DependencyUnavailableError):
        caller.get("users/directory", correlation_id="corr-1")
    caller.get("users/directory", correlation_id="corr-2")

    assert [request.headers["Authorization"] for request in seen] == [
        "Bearer token-1",
        "Bearer token-2",
    ]


def test_falha_na_auth_api_vira_indisponibilidade_sem_chamar_o_destino() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={})

    tokens = FakeTokens()
    tokens.error = ServiceTokenUnavailableError(status_code=401)
    capture = Capture()
    circuit_breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    caller = _caller(
        handler,
        capture=capture,
        service_tokens=_provider(tokens),
        circuit_breaker=circuit_breaker,
    )

    with pytest.raises(DependencyUnavailableError):
        caller.get("users/directory", correlation_id="corr-1")

    assert seen == []
    [record] = capture.records
    assert record["reason"] == SERVICE_TOKEN_UNAVAILABLE
    assert record["statusCode"] == 401
    assert SECRET not in json.dumps(record)
    # A falha foi na Auth API: o circuito do destino continua fechado.
    tokens.error = None
    caller.get("users/directory", correlation_id="corr-2")
    assert len(seen) == 1


def test_provedor_sem_destino_e_recusado() -> None:
    with pytest.raises(ValueError):
        InternalHttpCaller(
            dependency="users-api",
            client=httpx.Client(base_url="http://users"),
            circuit_breaker=CircuitBreaker(
                failure_threshold=5, reset_timeout_seconds=30
            ),
            service_tokens=_provider(FakeTokens()),
        )


def test_identificador_do_servico_e_o_do_plano() -> None:
    from tasks_api.infrastructure.clients.service_token import (
        SERVICE_ID as TASKS_SERVICE_ID,
    )

    assert TASKS_SERVICE_ID == SERVICE_ID


# --- Avisos de tarefa (SPEC-037, T012; D17) ---------------------------------------------


def _notice_logger() -> tuple[logging.Logger, Capture]:
    capture = Capture()
    logger = logging.getLogger("tasks_api.tests.avisos")
    logger.handlers = [capture]
    logger.setLevel(logging.DEBUG)
    logger.propagate = False
    return logger, capture


def test_passagem_de_prazo_registra_so_contagens_e_correlacao() -> None:
    from datetime import UTC, date, datetime

    from memory_uow import MemoryUnitOfWork
    from stored_tasks import build_task

    from tasks_api.application.publish_deadline_notices import PublishDeadlineNotices
    from tasks_api.jobs.publish_deadline_notices import main

    uow = MemoryUnitOfWork()
    task = build_task(
        title=f"Tarefa de {NAME}",
        description=f"Ligar para {PHONE}",
        due_date=date(2026, 12, 10),
    )
    uow.tasks.rows[task.id] = task
    logger, capture = _notice_logger()
    deadline_notices = PublishDeadlineNotices(
        uow,
        time_zone="America/Sao_Paulo",
        now=lambda: datetime(2026, 12, 9, 12, 0, tzinfo=UTC),
    )

    assert main(deadline_notices, logger) == 0

    [record] = capture.records
    assert record["eventType"] == "tasks_deadline_notices_pass_finished"
    assert record["service"] == "tasks-api"
    assert record["checkedTasks"] == 1
    assert record["sentByType"] == {"tasks.dueEve": 1}
    assert record["skippedLateByType"] == {}
    assert isinstance(record["durationMs"], int)
    assert record["correlationId"]
    _assert_without_personal_data(record)


def test_pedido_que_falhou_registra_chave_tipo_e_codigo() -> None:
    from datetime import UTC, datetime

    from tasks_api.application.notification_outbox import (
        OutboxFailure,
        OutboxPassReport,
    )
    from tasks_api.infrastructure.notice_log import (
        log_immediate_failure,
        log_outbox_report,
    )

    retry_at = datetime(2026, 12, 9, 12, 0, 5, tzinfo=UTC)
    report = OutboxPassReport(
        published=["t-1:tasks.taskAssigned:1"],
        retried=[
            OutboxFailure(
                "t-2:tasks.taskCompleted:2",
                "tasks.taskCompleted",
                1,
                "network_error",
                None,
                retry_at,
            )
        ],
        rejected=[
            OutboxFailure(
                "t-3:tasks.taskReturned:2",
                "tasks.taskReturned",
                1,
                "validation_error",
                400,
                retry_at,
            )
        ],
    )
    logger, capture = _notice_logger()

    log_outbox_report(report, "test", correlation_id="c-1", logger=logger)
    log_immediate_failure("test", "c-2", "OperationalError", logger)

    rejected, retried, summary, immediate = capture.records
    assert (rejected["level"], rejected["eventType"], rejected["statusCode"]) == (
        "ERROR",
        "notification_outbox_rejected",
        400,
    )
    assert (retried["level"], retried["eventKey"], retried["errorCode"]) == (
        "WARNING",
        "t-2:tasks.taskCompleted:2",
        "network_error",
    )
    assert (
        summary["publishedCount"],
        summary["retriedCount"],
        summary["rejectedCount"],
    ) == (
        1,
        1,
        1,
    )
    assert {record["correlationId"] for record in capture.records} == {"c-1", "c-2"}
    assert immediate["errorType"] == "OperationalError"
    for record in capture.records:
        _assert_without_personal_data(record)


def _assert_without_personal_data(record: dict[str, Any]) -> None:
    text = json.dumps(record, ensure_ascii=False)
    for value in (NAME, PHONE, EMAIL, TOKEN, "Tarefa de", "Ligar para"):
        assert value not in text
    for field_name in ("title", "description", "name", "returnReason", "reason"):
        assert field_name not in record


# Log do Painel da equipe (SPEC-038, T019; D12)


def test_d12_o_log_do_painel_leva_contagens_e_latencias_sem_nomes() -> None:
    capture = Capture()
    logger = logging.getLogger("tests.tasks.team_log")
    logger.handlers = [capture]
    logger.setLevel(logging.INFO)
    logger.propagate = False

    StructuredTeamLog(env="test", logger=logger).record(
        TeamLogEntry(
            operation="getTeamPanel",
            units=2,
            members=7,
            correlation_id="corr-7",
            latencies_ms={"org-api": 12, "users-api": 30, "database": 4},
        )
    )

    (record,) = capture.records
    assert record["eventType"] == "tasks_team_panel"
    assert (record["units"], record["members"], record["correlationId"]) == (2, 7, "corr-7")
    assert record["latencyMs"] == {"org-api": 12, "users-api": 30, "database": 4}
    assert not {"name", "names", "title", "titles"} & set(record)



# Log da busca (SPEC-039, T013; D9)


def test_d9_o_log_da_busca_leva_contagens_e_correlacao_sem_texto_nem_nome() -> None:
    capture = Capture()
    logger = logging.getLogger("tests.tasks.search_log")
    logger.handlers = [capture]
    logger.setLevel(logging.INFO)
    logger.propagate = False

    StructuredSearchLog(env="test", logger=logger).record(
        SearchLogEntry(
            operation="searchTasks",
            scope="mine",
            filters=("q", "assigneeId"),
            results=3,
            latency_ms=12,
            correlation_id="corr-9",
        )
    )

    (record,) = capture.records
    assert record["eventType"] == "tasks_search"
    assert record["service"] == "tasks-api"
    assert record["correlationId"] == "corr-9"
    assert (record["operation"], record["scope"], record["filters"]) == (
        "searchTasks",
        "mine",
        ["q", "assigneeId"],
    )
    assert (record["results"], record["latencyMs"]) == (3, 12)
    # Sem campo para o texto, o titulo ou o nome: a entrada nem os recebe.
    assert not {"q", "query", "title", "name", "search"} & set(record)
