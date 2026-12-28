"""Anexos no expurgo e desvinculos pendentes (SPEC-029, T027; pesquisa R6; ADR-059,
item 4).

- `AttachmentPurgeExtension` e a `MessagePurgeExtension` dos anexos: na transacao de cada
  lote do expurgo, antes do `DELETE`, registra em `pending_file_unlinks` o vinculo de cada
  anexo do lote. A linha do anexo sai pela chave estrangeira (`ON DELETE CASCADE`); o
  registro pendente nao tem chave para `messages` e sobrevive a exclusao.
- `PendingUnlinks.run` desfaz os vinculos pendentes no Servico de Arquivos (`unlinkFile`),
  fora de qualquer transacao com chamada externa: o que der certo (204 ou 404) sai da
  tabela; o que falhar fica, com `attempts` somado, para a passagem seguinte. Roda depois
  do expurgo, na mesma rotina, e recolhe tambem as compensacoes do envio que nao
  conseguiram desfazer o vinculo na hora (R2, passo 6).

O arquivo sem vinculo vira orfao e sai em 24 horas no Servico de Arquivos (ADR-015).
"""

from __future__ import annotations

import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from chat_api.application.ports.file_links import FileLinks
from chat_api.application.ports.repositories import Repositories, UnitOfWork

DEFAULT_UNLINK_BATCH_SIZE = 200


class AttachmentPurgeExtension:
    """Registra o desvinculo dos anexos do lote que vai ser apagado."""

    def before_delete(self, repos: Repositories, message_ids: Sequence[str]) -> None:
        if message_ids:
            repos.attachments.queue_unlinks_for_messages(message_ids)


@dataclass(frozen=True, slots=True)
class UnlinkReport:
    """Resumo de uma passagem, sem identificar arquivos nem mensagens."""

    done: int
    pending: int
    duration_seconds: float
    failure: str | None = None

    @property
    def failed(self) -> bool:
        return self.failure is not None


class PendingUnlinks:
    """Uma passagem pelos desvinculos pendentes, em lotes, ate esvaziar ou falhar."""

    def __init__(
        self,
        unit_of_work: UnitOfWork,
        files: FileLinks,
        *,
        batch_size: int = DEFAULT_UNLINK_BATCH_SIZE,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        if batch_size < 1:
            raise ValueError("O lote dos desvinculos deve ter pelo menos 1 registro.")
        self._unit_of_work = unit_of_work
        self._files = files
        self._batch_size = batch_size
        self._monotonic = monotonic

    def run(self, correlation_id: str | None = None) -> UnlinkReport:
        started = self._monotonic()
        done = pending = 0
        failure: str | None = None
        try:
            # Um lote por vez; o que falha nesta passagem nao volta nela (`seen`).
            seen: set[tuple[str, str]] = set()
            while True:
                with self._unit_of_work() as repos:
                    batch = [
                        item
                        for item in repos.attachments.pending_unlinks(
                            self._batch_size + len(seen)
                        )
                        if (item.file_id, item.message_id) not in seen
                    ][: self._batch_size]
                if not batch:
                    break
                for item in batch:
                    seen.add((item.file_id, item.message_id))
                    try:
                        self._files.unlink(
                            item.file_id, item.message_id, correlation_id
                        )
                    except Exception:  # noqa: BLE001 - fica para a proxima passagem
                        pending += 1
                        with self._unit_of_work() as repos:
                            repos.attachments.record_unlink_failure(item)
                        continue
                    done += 1
                    with self._unit_of_work() as repos:
                        repos.attachments.remove_pending_unlink(item)
        except Exception as exc:  # noqa: BLE001 - so o log; a proxima passagem retoma
            failure = type(exc).__name__
        return UnlinkReport(
            done=done,
            pending=pending,
            duration_seconds=self._monotonic() - started,
            failure=failure,
        )
