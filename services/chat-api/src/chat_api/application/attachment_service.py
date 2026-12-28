"""Anexos das mensagens (SPEC-029): envio, leitura e verificacao.

- **Envio (R2 e R3; A2).** `AttachmentLinker.prepare` confere o resumo de cada arquivo no
  Servico de Arquivos (`getFileSummary`) e o vincula a mensagem (`linkFile`, com o
  `messageId` gerado antes), sem transacao aberta, em paralelo. Uma recusa desfaz os
  vinculos ja feitos. `compensate` desfaz os vinculos quando a gravacao falha ou outro
  envio com o mesmo `clientMessageId` gravou primeiro; o que o Servico de Arquivos nao
  desfizer entra em `pending_file_unlinks` (R6).
- **Leitura (R5; A5).** `AttachmentService.attachment_url` confere os periodos de quem
  pede (SPEC-026), a mensagem nao excluida e o anexo dela, e so entao pede a URL
  (`issueFileReadUrl`). Mensagem fora dos periodos, excluida, anexo de outra mensagem ou
  reprovado: 404 `MESSAGE_NOT_FOUND`. Em verificacao: 409 `FILE_IN_QUARANTINE`. A leitura
  confere o estado por conta propria, no maximo uma vez por anexo a cada 5 segundos por
  instancia, e grava a mudanca com `message.updated`, como a rotina.
- **Verificacao (R4; A4).** `AttachmentVerifier.run` e uma passagem da rotina
  `verify_attachments`: le os `verifying` em lotes com `FOR UPDATE SKIP LOCKED`, consulta
  `issueFileReadUrl` (200 disponivel, 404 reprovado, 409 continua) e reprova o que passou
  de 30 minutos sem resposta, com alerta no log. A mensagem que mudou e redistribuida por
  `message.updated` (T2).

Nenhum log leva nome de arquivo, `fileId`, legenda ou URL (T014).
"""

from __future__ import annotations

import time
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from threading import Lock
from typing import Protocol

from chat_api.application.errors import (
    AttachmentInQuarantineError,
    ConversationNotFoundError,
    DependencyUnavailableError,
    MessageNotFoundError,
)
from chat_api.application.ports.file_links import (
    FileLinks,
    FileSummaries,
    ReadUrlResult,
)
from chat_api.application.ports.repositories import (
    PendingUnlink,
    Repositories,
    UnitOfWork,
)
from chat_api.domain.attachment import (
    DEFAULT_VERIFY_TIMEOUT,
    Attachment,
    AttachmentInput,
    AttachmentStatus,
    AttachmentType,
    FileSummary,
    InvalidAttachmentsError,
    NewAttachment,
    ReadUrlOutcome,
    next_status,
    validate_attachments,
)
from chat_api.domain.participation import visible_ranges
from chat_api.domain.permissions import Principal

# Paralelismo das chamadas ao Servico de Arquivos de um envio (plano, "Metas de
# desempenho"): uma por arquivo do album, ate 10.
MAX_PARALLEL_CALLS = 10
# A leitura nao consulta de novo o mesmo anexo em verificacao antes disto (R4).
DEFAULT_RECHECK_SECONDS = 5.0
DEFAULT_VERIFY_BATCH_SIZE = 50


class AttachmentLogPort(Protocol):
    def send(
        self,
        *,
        correlation_id: str | None,
        conversation_id: str,
        message_id: str | None,
        attachment_type: str,
        count: int,
        outcome: str,
    ) -> None: ...

    def status_changed(
        self,
        *,
        correlation_id: str | None,
        conversation_id: str,
        message_id: str,
        attachment_id: str,
        attachment_type: str,
        status: str,
        expired: bool,
    ) -> None: ...

    def url_issued(
        self,
        *,
        correlation_id: str | None,
        conversation_id: str,
        message_id: str,
        outcome: str,
    ) -> None: ...

    def unlinks(
        self, *, correlation_id: str | None, done: int, pending: int, origin: str
    ) -> None: ...


class AttachmentFiles(FileSummaries, FileLinks, Protocol):
    """O Servico de Arquivos inteiro, como o Chat o usa (resumo, URL e vinculo)."""


def run_parallel[T, R](fn: Callable[[T], R], items: Sequence[T]) -> list[R | Exception]:
    """`fn` para cada item, em paralelo, devolvendo o resultado ou a excecao de cada um,
    na ordem dos itens."""

    def safe(item: T) -> R | Exception:
        try:
            return fn(item)
        except Exception as exc:  # noqa: BLE001 - devolvida a quem chamou
            return exc

    if len(items) <= 1:
        return [safe(item) for item in items]
    with ThreadPoolExecutor(max_workers=min(len(items), MAX_PARALLEL_CALLS)) as pool:
        return list(pool.map(safe, items))


def _first_error(results: Sequence[object]) -> Exception | None:
    return next((item for item in results if isinstance(item, Exception)), None)


@dataclass(frozen=True, slots=True)
class PreparedAttachments:
    """Anexos conferidos e ja vinculados a `message_id`."""

    message_id: str
    type: AttachmentType
    items: tuple[NewAttachment, ...]


class AttachmentLinker:
    """Conferencia, vinculo e compensacao dos anexos do envio (R2, passos 3, 4 e 6)."""

    def __init__(
        self,
        unit_of_work: UnitOfWork,
        files: AttachmentFiles,
        log: AttachmentLogPort | None = None,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._files = files
        self._log = log

    def prepare(
        self,
        attachment_type: AttachmentType,
        inputs: Sequence[AttachmentInput],
        *,
        author_user_id: str,
        conversation_id: str,
        message_id: str,
        access_token: str | None,
        correlation_id: str | None,
    ) -> PreparedAttachments:
        """Confere e vincula. Recusa: `InvalidAttachmentsError` (400); sem o Servico de
        Arquivos: `DependencyUnavailableError` (503). Nos dois casos, nada fica vinculado
        (ou fica em `pending_file_unlinks`)."""

        file_ids = [item.file_id for item in inputs]
        try:
            summaries = run_parallel(
                lambda file_id: self._files.get_summary(
                    file_id, correlation_id, access_token=access_token
                ),
                file_ids,
            )
            error = _first_error(summaries)
            if error is not None:
                raise error
            items = validate_attachments(
                attachment_type,
                inputs,
                {
                    file_id: summary
                    for file_id, summary in zip(file_ids, summaries, strict=True)
                    if isinstance(summary, FileSummary) or summary is None
                },
                author_user_id=author_user_id,
            )
            results = run_parallel(
                lambda file_id: self._files.link(
                    file_id,
                    message_id,
                    author_user_id,
                    correlation_id,
                    access_token=access_token,
                ),
                file_ids,
            )
            linked = [
                file_id
                for file_id, result in zip(file_ids, results, strict=True)
                if result is True
            ]
            error = _first_error(results)
            if error is not None or len(linked) != len(file_ids):
                self.compensate(
                    linked,
                    message_id,
                    access_token=access_token,
                    correlation_id=correlation_id,
                )
                # O Servico de Arquivos fora do ar vale mais que a recusa: a nova
                # tentativa pode passar (R2, passo 7).
                raise error if error is not None else InvalidAttachmentsError()
        except InvalidAttachmentsError:
            self._log_send(
                conversation_id, attachment_type, len(inputs), "refused", correlation_id
            )
            raise
        except DependencyUnavailableError:
            self._log_send(
                conversation_id,
                attachment_type,
                len(inputs),
                "unavailable",
                correlation_id,
            )
            raise
        return PreparedAttachments(message_id, attachment_type, tuple(items))

    def compensate(
        self,
        file_ids: Sequence[str],
        message_id: str,
        *,
        access_token: str | None,
        correlation_id: str | None,
    ) -> None:
        """Desfaz os vinculos; o que falhar fica em `pending_file_unlinks` (R2, passo 6)."""

        if not file_ids:
            return
        results = run_parallel(
            lambda file_id: self._files.unlink(
                file_id, message_id, correlation_id, access_token=access_token
            ),
            list(file_ids),
        )
        pending = [
            PendingUnlink(file_id, message_id)
            for file_id, result in zip(file_ids, results, strict=True)
            if isinstance(result, Exception)
        ]
        if pending:
            # Sem o banco, fica so o log: o arquivo vira orfao em 24 horas (ADR-015).
            with suppress(Exception), self._unit_of_work() as repos:
                repos.attachments.queue_unlinks(pending)
        if self._log is not None:
            self._log.unlinks(
                correlation_id=correlation_id,
                done=len(file_ids) - len(pending),
                pending=len(pending),
                origin="sendMessage",
            )

    def log_sent(
        self,
        conversation_id: str,
        message_id: str,
        prepared: PreparedAttachments,
        outcome: str,
        correlation_id: str | None,
    ) -> None:
        if self._log is not None:
            self._log.send(
                correlation_id=correlation_id,
                conversation_id=conversation_id,
                message_id=message_id,
                attachment_type=prepared.type.value,
                count=len(prepared.items),
                outcome=outcome,
            )

    def _log_send(
        self,
        conversation_id: str,
        attachment_type: AttachmentType,
        count: int,
        outcome: str,
        correlation_id: str | None,
    ) -> None:
        if self._log is not None:
            self._log.send(
                correlation_id=correlation_id,
                conversation_id=conversation_id,
                message_id=None,
                attachment_type=attachment_type.value,
                count=count,
                outcome=outcome,
            )


@dataclass(frozen=True, slots=True)
class AttachmentUrl:
    url: str
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class _Target:
    """O anexo a conferir de novo: onde esta e desde quando esta em verificacao."""

    id: str
    message_id: str
    conversation_id: str
    file_id: str
    type: AttachmentType
    status_changed_at: datetime


def apply_verification(
    repos: Repositories,
    target: _Target | object,
    result: ReadUrlResult,
    *,
    now: datetime,
    timeout: timedelta,
    refreshed: FileSummary | None,
    log: AttachmentLogPort | None,
    correlation_id: str | None,
) -> AttachmentStatus:
    """Grava o estado novo do anexo `verifying`, se mudou, e avisa por `message.updated`
    (R4). Devolve o estado depois da consulta."""

    status = next_status(
        result.outcome,
        status_changed_at=target.status_changed_at,  # type: ignore[attr-defined]
        now=now,
        timeout=timeout,
    )
    if status is AttachmentStatus.VERIFYING:
        return status
    changed = repos.attachments.finish_verification(
        target.id,  # type: ignore[attr-defined]
        status,
        content_type=refreshed.content_type if refreshed is not None else None,
        size_bytes=refreshed.size_bytes if refreshed is not None else None,
    )
    if changed:
        repos.notifier.notify_message_updated(
            target.conversation_id,  # type: ignore[attr-defined]
            target.message_id,  # type: ignore[attr-defined]
            correlation_id,
        )
        if log is not None:
            log.status_changed(
                correlation_id=correlation_id,
                conversation_id=target.conversation_id,  # type: ignore[attr-defined]
                message_id=target.message_id,  # type: ignore[attr-defined]
                attachment_id=target.id,  # type: ignore[attr-defined]
                attachment_type=target.type.value,  # type: ignore[attr-defined]
                status=status.value,
                expired=result.outcome is ReadUrlOutcome.QUARANTINED,
            )
    return status


def refreshed_summary(
    files: FileSummaries,
    file_id: str,
    result: ReadUrlResult,
    *,
    access_token: str | None,
    correlation_id: str | None,
) -> FileSummary | None:
    """Na liberacao, o resumo novo (a HEIC vira JPEG; ADR-023). Sem ele, fica o antigo."""

    if result.outcome is not ReadUrlOutcome.RELEASED:
        return None
    try:
        summary = files.get_summary(file_id, correlation_id, access_token=access_token)
    except DependencyUnavailableError:
        return None
    return summary if summary is not None and summary.size_bytes > 0 else None


@dataclass
class _RecheckGate:
    """No maximo uma consulta por anexo em verificacao a cada `seconds`, por instancia."""

    seconds: float
    clock: Callable[[], float] = time.monotonic
    _last: dict[str, float] = field(default_factory=dict)
    _lock: Lock = field(default_factory=Lock)

    def allow(self, attachment_id: str) -> bool:
        now = self.clock()
        with self._lock:
            last = self._last.get(attachment_id)
            if last is not None and now - last < self.seconds:
                return False
            self._last[attachment_id] = now
            if len(self._last) > 10_000:
                cutoff = now - self.seconds
                self._last = {k: v for k, v in self._last.items() if v >= cutoff}
            return True


class AttachmentService:
    """`getMessageAttachmentUrl` (R5)."""

    def __init__(
        self,
        unit_of_work: UnitOfWork,
        files: FileSummaries,
        log: AttachmentLogPort | None = None,
        *,
        recheck_seconds: float = DEFAULT_RECHECK_SECONDS,
        verify_timeout: timedelta = DEFAULT_VERIFY_TIMEOUT,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._files = files
        self._log = log
        self._gate = _RecheckGate(recheck_seconds, clock)
        self._verify_timeout = verify_timeout

    def attachment_url(
        self,
        principal: Principal,
        conversation_id: str,
        message_id: str,
        attachment_id: str,
        *,
        access_token: str | None,
        correlation_id: str | None,
    ) -> AttachmentUrl:
        assert (
            principal.user_id is not None
        )  # `get_principal` recusa o token sem `sub`.
        user_id = principal.user_id
        with self._unit_of_work() as repos:
            conversation = repos.conversations.get(conversation_id)
            periods = (
                repos.conversations.list_user_participations(conversation_id, user_id)
                if conversation is not None
                else []
            )
            # Quem nunca participou: o 404 da conversa, como `listConversationMessages`.
            if not periods:
                raise ConversationNotFoundError
            message = repos.messages.get(message_id)
            ranges = visible_ranges(periods)
            if (
                message is None
                or message.conversation_id != conversation_id
                or message.is_deleted
                or not any(item.contains(message.seq) for item in ranges)
            ):
                raise MessageNotFoundError
        attachment = _find(message.attachments, attachment_id)
        # O reprovado nao tem conteudo a servir: 404 tambem para o autor, que ja o ve na
        # mensagem com `status: rejected`.
        if attachment is None or attachment.status is AttachmentStatus.REJECTED:
            self._log_url(conversation_id, message_id, "notFound", correlation_id)
            raise MessageNotFoundError
        if attachment.status is AttachmentStatus.VERIFYING and not self._gate.allow(
            attachment.id
        ):
            self._log_url(conversation_id, message_id, "quarantined", correlation_id)
            raise AttachmentInQuarantineError

        result = self._files.read_url(
            attachment.file_id, correlation_id, access_token=access_token
        )
        if attachment.status is AttachmentStatus.VERIFYING:
            self._record(
                message.conversation_id,
                message.id,
                attachment,
                result,
                access_token,
                correlation_id,
            )
        if result.outcome is ReadUrlOutcome.QUARANTINED:
            self._log_url(conversation_id, message_id, "quarantined", correlation_id)
            raise AttachmentInQuarantineError
        if result.outcome is ReadUrlOutcome.NOT_FOUND or result.url is None:
            self._log_url(conversation_id, message_id, "notFound", correlation_id)
            raise MessageNotFoundError
        assert result.expires_at is not None
        self._log_url(conversation_id, message_id, "issued", correlation_id)
        return AttachmentUrl(result.url, result.expires_at)

    def _record(
        self,
        conversation_id: str,
        message_id: str,
        attachment: Attachment,
        result: ReadUrlResult,
        access_token: str | None,
        correlation_id: str | None,
    ) -> None:
        refreshed = refreshed_summary(
            self._files,
            attachment.file_id,
            result,
            access_token=access_token,
            correlation_id=correlation_id,
        )
        with self._unit_of_work() as repos:
            now = repos.attachments.now()
            target = _Target(
                id=attachment.id,
                message_id=message_id,
                conversation_id=conversation_id,
                file_id=attachment.file_id,
                type=attachment.type,
                status_changed_at=attachment.status_changed_at or now,
            )
            apply_verification(
                repos,
                target,
                result,
                now=now,
                timeout=self._verify_timeout,
                refreshed=refreshed,
                log=self._log,
                correlation_id=correlation_id,
            )

    def _log_url(
        self,
        conversation_id: str,
        message_id: str,
        outcome: str,
        correlation_id: str | None,
    ) -> None:
        if self._log is not None:
            self._log.url_issued(
                correlation_id=correlation_id,
                conversation_id=conversation_id,
                message_id=message_id,
                outcome=outcome,
            )


def _find(attachments: Sequence[Attachment], attachment_id: str) -> Attachment | None:
    return next((item for item in attachments if item.id == attachment_id), None)


@dataclass(frozen=True, slots=True)
class VerifyReport:
    """Resumo de uma passagem da rotina, sem identificar mensagens nem arquivos."""

    checked: int
    available: int
    rejected: int
    unavailable: int
    duration_seconds: float
    failure: str | None = None

    @property
    def failed(self) -> bool:
        return self.failure is not None


class AttachmentVerifier:
    """Uma passagem da rotina `verify_attachments` (R4; A4)."""

    def __init__(
        self,
        unit_of_work: UnitOfWork,
        files: FileSummaries,
        log: AttachmentLogPort | None = None,
        *,
        batch_size: int = DEFAULT_VERIFY_BATCH_SIZE,
        timeout: timedelta = DEFAULT_VERIFY_TIMEOUT,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        if batch_size < 1:
            raise ValueError("O lote da verificacao deve ter pelo menos 1 anexo.")
        self._unit_of_work = unit_of_work
        self._files = files
        self._log = log
        self._batch_size = batch_size
        self._timeout = timeout
        self._monotonic = monotonic

    def run(self, correlation_id: str | None = None) -> VerifyReport:
        started = self._monotonic()
        checked = available = rejected = unavailable = 0
        failure: str | None = None
        after: tuple[datetime, str] | None = None
        try:
            while True:
                with self._unit_of_work() as repos:
                    now = repos.attachments.now()
                    batch = repos.attachments.lock_verifying_batch(
                        self._batch_size, after
                    )
                    for item in batch:
                        checked += 1
                        try:
                            result = self._files.read_url(item.file_id, correlation_id)
                        except DependencyUnavailableError:
                            # Sem o Servico de Arquivos, nada muda; a proxima passagem tenta.
                            unavailable += 1
                            continue
                        status = apply_verification(
                            repos,
                            item,
                            result,
                            now=now,
                            timeout=self._timeout,
                            refreshed=refreshed_summary(
                                self._files,
                                item.file_id,
                                result,
                                access_token=None,
                                correlation_id=correlation_id,
                            ),
                            log=self._log,
                            correlation_id=correlation_id,
                        )
                        available += status is AttachmentStatus.AVAILABLE
                        rejected += status is AttachmentStatus.REJECTED
                if len(batch) < self._batch_size:
                    break
                after = (batch[-1].status_changed_at, batch[-1].id)
        # Qualquer falha encerra a passagem; o que sobrou fica para a seguinte.
        except Exception as exc:  # noqa: BLE001
            failure = type(exc).__name__
        return VerifyReport(
            checked=checked,
            available=available,
            rejected=rejected,
            unavailable=unavailable,
            duration_seconds=self._monotonic() - started,
            failure=failure,
        )
