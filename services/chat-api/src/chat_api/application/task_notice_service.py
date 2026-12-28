"""Aviso de tarefa criada e referencia a mensagem de origem (SPEC-030, T076; N9 e N10).

`publishTaskNotice`: depois de `createTask`, o aparelho pede o aviso. A repeticao para a
mesma tarefa devolve o aviso ja gravado, sem consultar de novo o Gerenciamento de Tarefas.
O pedido novo confere a tarefa em `getTaskSummary` (token de servico, ADR-031) e grava a
mensagem `kind: taskCreated` pelo mesmo caminho do envio (`MessageService.send_message`),
que confere a participacao e a publicacao (409 na conversa so leitura) e entrega o
`message.created`. O titulo e copiado uma vez e nunca vai a log (pesquisa R7 e R10).

`getMessageReference`: so se a mensagem existe para a pessoa e em que situacao, sem o
conteudo. A mensagem fora dos periodos dela (inclusive a de antes da entrada), de outra
conversa ou expurgada da 404 igual (ADR-019); quem saiu ve o que viu (ADR-042, item 6).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol

from chat_api.application.errors import (
    ConversationActionNotAllowedError,
    ConversationNotFoundError,
    MessageNotFoundError,
    PermissionDeniedError,
    TaskNotFoundError,
)
from chat_api.application.message_service import (
    MessageService,
    SendResult,
    TaskNoticeInput,
)
from chat_api.application.ports.repositories import UnitOfWork
from chat_api.application.ports.tasks_client import TasksClient
from chat_api.domain.participation import visible_ranges
from chat_api.domain.permissions import Principal
from chat_api.domain.task_notice import (
    ReferenceState,
    reference_state,
    task_notice_allowed,
    task_notice_client_message_id,
)


class TaskNoticeLogPort(Protocol):
    def task_notice(
        self,
        *,
        correlation_id: str | None,
        outcome: str,
        conversation_id: str,
        task_id: str,
        message_id: str | None = None,
    ) -> None: ...


@dataclass(frozen=True, slots=True)
class MessageReferenceView:
    conversation_id: str
    message_id: str
    seq: int
    state: ReferenceState


def _now() -> datetime:
    return datetime.now(UTC)


class TaskNoticeService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        messages: MessageService,
        tasks: TasksClient,
        log: TaskNoticeLogPort,
        clock: Callable[[], datetime] = _now,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._messages = messages
        self._tasks = tasks
        self._log = log
        self._clock = clock

    def publish(
        self,
        principal: Principal,
        conversation_id: str,
        task_id: str,
        *,
        access_token: str | None,
        correlation_id: str | None,
    ) -> SendResult:
        user_id = principal.user_id
        client_message_id = task_notice_client_message_id(conversation_id, task_id)
        with self._unit_of_work() as repos:
            if repos.conversations.get_current_participation(conversation_id, user_id) is None:
                raise ConversationNotFoundError
            repeated = repos.messages.find_by_client_id(user_id, client_message_id)

        if repeated is not None:
            # A repeticao devolve o aviso ja gravado (200), sem conferir a tarefa de novo.
            # O titulo e o ja gravado; a mensagem existente volta sem mudar.
            notice = TaskNoticeInput(task_id=task_id, title=repeated.task_title or "")
            result = self._send(
                principal, conversation_id, client_message_id, notice, access_token, correlation_id
            )
            self._log.task_notice(
                correlation_id=correlation_id,
                outcome="repeated",
                conversation_id=conversation_id,
                task_id=task_id,
                message_id=repeated.id,
            )
            return result

        summary = self._tasks.get_task_summary(task_id, correlation_id)
        if summary is None or not task_notice_allowed(
            requester_user_id=user_id,
            conversation_id=conversation_id,
            now=self._clock(),
            created_by_id=summary.created_by_id,
            created_at=summary.created_at,
            source_conversation_id=summary.source_conversation_id,
        ):
            self._log.task_notice(
                correlation_id=correlation_id,
                outcome="refused",
                conversation_id=conversation_id,
                task_id=task_id,
            )
            raise TaskNotFoundError

        result = self._send(
            principal,
            conversation_id,
            client_message_id,
            TaskNoticeInput(task_id=summary.id, title=summary.title),
            access_token,
            correlation_id,
        )
        self._log.task_notice(
            correlation_id=correlation_id,
            outcome="published" if result.created else "repeated",
            conversation_id=conversation_id,
            task_id=task_id,
            message_id=result.view.message.id,
        )
        return result

    def _send(
        self,
        principal: Principal,
        conversation_id: str,
        client_message_id: str,
        notice: TaskNoticeInput,
        access_token: str | None,
        correlation_id: str | None,
    ) -> SendResult:
        try:
            return self._messages.send_message(
                principal,
                conversation_id,
                client_message_id,
                None,
                access_token=access_token,
                correlation_id=correlation_id,
                task_notice=notice,
            )
        except PermissionDeniedError as exc:
            # No aviso, quem nao publica na conversa recebe 409, como na conversa so
            # leitura (contrato, `publishTaskNotice`); o envio comum responde 403.
            raise ConversationActionNotAllowedError from exc

    def get_message_reference(
        self, principal: Principal, conversation_id: str, message_id: str
    ) -> MessageReferenceView:
        user_id = principal.user_id
        with self._unit_of_work() as repos:
            periods = repos.conversations.list_user_participations(conversation_id, user_id)
            if not periods:
                raise ConversationNotFoundError
            message = repos.messages.get(message_id)
        ranges = visible_ranges(periods)
        if (
            message is None
            or message.conversation_id != conversation_id
            or not any(item.contains(message.seq) for item in ranges)
        ):
            raise MessageNotFoundError
        return MessageReferenceView(
            conversation_id=conversation_id,
            message_id=message.id,
            seq=message.seq,
            state=reference_state(message),
        )
