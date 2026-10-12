"""Rotina diaria de remocao dos arquivos orfaos (ADR-015)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from files_api.application.file_service import utc_now
from files_api.application.ports.file_repository import FileRepository
from files_api.application.ports.object_storage import ObjectStorage
from files_api.domain.file import ORPHAN_WINDOW


@dataclass(frozen=True, slots=True)
class OrphanRemovalFailure:
    """Arquivo que a rotina nao conseguiu remover; fica para a proxima execucao."""

    file_id: str
    error_type: str


@dataclass(frozen=True, slots=True)
class OrphanCleanupReport:
    removed: tuple[str, ...]
    failures: tuple[OrphanRemovalFailure, ...]


class OrphanFileCleanup:
    """Remove o conteudo e marca como `removed` o arquivo sem vinculo ha mais de 24 h.

    A rotina e idempotente: o objeto e apagado antes de o registro mudar, e uma falha
    no meio do caminho e refeita na execucao seguinte, sem deixar registro `removed`
    com conteudo no armazenamento.
    """

    def __init__(
        self,
        repository: FileRepository,
        storage: ObjectStorage,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._repository = repository
        self._storage = storage
        self._clock = clock

    def run(self) -> OrphanCleanupReport:
        now = self._clock()
        removed: list[str] = []
        failures: list[OrphanRemovalFailure] = []

        for record in self._repository.list_orphans(now - ORPHAN_WINDOW):
            # Um vinculo pode ter chegado depois da consulta: confere de novo antes de
            # apagar, porque a remocao e definitiva.
            if self._repository.has_links(record.file_id):
                continue

            try:
                self._storage.delete(record.storage_key)
                self._repository.save(record.removed(now))
            # Uma falha nao interrompe a rotina: os demais orfaos continuam sendo
            # removidos, e o que falhou volta na proxima execucao.
            except Exception as exc:  # noqa: BLE001
                failures.append(OrphanRemovalFailure(record.file_id, type(exc).__name__))
                continue

            removed.append(record.file_id)

        return OrphanCleanupReport(removed=tuple(removed), failures=tuple(failures))
