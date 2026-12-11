"""Rotina diaria de remocao dos arquivos orfaos (ADR-015)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from files_api.application.file_service import utc_now
from files_api.application.ports.file_repository import FileRepository
from files_api.application.ports.object_storage import ContentRemover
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
    """Remove o conteudo e marca como `removed` o arquivo orfao ha mais de 24 h.

    A regra e por finalidade (D1 da SPEC-001, revisao de 2026-12-09 do ADR-015;
    `FileRecord.is_orphan`):

    - foto da propriedade, foto de perfil e anexo do Chat: sem vinculo ha mais de 24
      horas, em qualquer situacao, inclusive quarentena; o conteudo e removido dos dois
      buckets. A janela comeca na criacao do registro ou na remocao do ultimo vinculo;
    - biblioteca (`general`): o arquivo nao depende de vinculo. So o registro em
      quarentena sem verificacao pedida e criado ha mais de 24 horas, cujo conteudo
      nunca chegou, e removido. O arquivo liberado nunca e orfao.

    A rotina e idempotente: o objeto e apagado antes de o registro mudar, e uma falha
    no meio do caminho e refeita na execucao seguinte, sem deixar registro `removed`
    com conteudo no armazenamento. Cada remocao acontece com o registro bloqueado no
    repositorio, para que um vinculo concorrente nao alcance um arquivo ja apagado.
    """

    def __init__(
        self,
        repository: FileRepository,
        storage: ContentRemover,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._repository = repository
        self._storage = storage
        self._clock = clock

    def run(self) -> OrphanCleanupReport:
        now = self._clock()
        removed: list[str] = []
        failures: list[OrphanRemovalFailure] = []

        cutoff = now - ORPHAN_WINDOW
        for record in self._repository.list_orphans(cutoff):
            try:
                # Um vinculo pode ter chegado depois da consulta: o repositorio confere
                # de novo com o registro bloqueado antes de apagar, porque a remocao e
                # definitiva.
                was_removed = self._repository.remove_orphan(
                    record.file_id,
                    cutoff,
                    now,
                    self._storage.delete,
                )
            # Uma falha nao interrompe a rotina: os demais orfaos continuam sendo
            # removidos, e o que falhou volta na proxima execucao.
            except Exception as exc:  # noqa: BLE001
                failures.append(OrphanRemovalFailure(record.file_id, type(exc).__name__))
                continue

            if was_removed:
                removed.append(record.file_id)

        return OrphanCleanupReport(removed=tuple(removed), failures=tuple(failures))
