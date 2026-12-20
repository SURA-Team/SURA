"""Expurgo das mensagens que passaram do prazo de guarda (SPEC-026, pesquisa R7; ADR-059).

Uma execucao:

1. le no banco o corte, `now() - make_interval(months => prazo)`, uma vez so: todos os
   lotes usam o mesmo corte (ADR-059, item 1: o prazo conta do envio, `created_at`);
2. repete, cada lote na sua transacao: escolhe ate `batch_size` mensagens anteriores ao
   corte, das mais antigas, com `FOR UPDATE SKIP LOCKED`; chama as extensoes registradas
   (`before_delete`) com os ids do lote; apaga com `DELETE`. Para quando nao sobra
   nenhuma livre;
3. devolve o resumo: corte, prazo, quantidade apagada, lotes e duracao, sem identificar
   mensagens nem conversas (ADR-059, item 7).

Uma falha num lote desfaz so aquele lote e encerra a execucao com falha; o que sobrou sai
na execucao seguinte. Conversas, periodos de participacao e historico funcional ficam, e o
`last_seq` da conversa nao volta.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime

from chat_api.application.ports.message_purge import MessagePurgeExtension
from chat_api.application.ports.repositories import UnitOfWork


@dataclass(frozen=True)
class PurgeReport:
    """Resumo da execucao, para a linha de log tecnico; nunca leva id de mensagem."""

    retention_months: int
    cutoff: datetime | None
    deleted: int
    batches: int
    duration_seconds: float
    # Nome do tipo da excecao que interrompeu a execucao; None quando terminou.
    failure: str | None = None

    @property
    def failed(self) -> bool:
        return self.failure is not None


class MessagePurge:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        retention_months: int,
        batch_size: int,
        extensions: Sequence[MessagePurgeExtension] = (),
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        if retention_months < 1:
            raise ValueError("O prazo de guarda deve ser de pelo menos 1 mes.")
        if batch_size < 1:
            raise ValueError("O lote do expurgo deve ter pelo menos 1 mensagem.")
        self._unit_of_work = unit_of_work
        self._retention_months = retention_months
        self._batch_size = batch_size
        self._extensions = tuple(extensions)
        self._monotonic = monotonic

    def run(self) -> PurgeReport:
        started = self._monotonic()
        cutoff: datetime | None = None
        deleted = 0
        batches = 0
        failure: str | None = None
        try:
            with self._unit_of_work() as repos:
                cutoff = repos.messages.retention_cutoff(self._retention_months)
            while True:
                with self._unit_of_work() as repos:
                    message_ids = repos.messages.lock_expired_batch(cutoff, self._batch_size)
                    if not message_ids:
                        break
                    # Na transacao do lote, antes do `DELETE`: a falha de uma extensao
                    # desfaz o lote inteiro (ADR-059, itens 3 e 4).
                    for extension in self._extensions:
                        extension.before_delete(repos, message_ids)
                    count = repos.messages.delete_messages(message_ids)
                deleted += count
                batches += 1
        # Qualquer falha encerra a execucao; o que sobrou sai na seguinte (pesquisa R7).
        except Exception as exc:  # noqa: BLE001
            failure = type(exc).__name__
        return PurgeReport(
            retention_months=self._retention_months,
            cutoff=cutoff,
            deleted=deleted,
            batches=batches,
            duration_seconds=self._monotonic() - started,
            failure=failure,
        )
