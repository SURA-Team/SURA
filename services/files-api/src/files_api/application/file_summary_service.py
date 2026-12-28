"""Resumo do arquivo para outro servico (`getFileSummary`, SPEC-029, R10).

O Servico de Chat confere a finalidade, o tipo, o tamanho, a situacao e quem enviou antes
de aceitar o arquivo como anexo, sem confiar no tipo declarado pelo aplicativo. Nao ha
verificacao de permissao de usuario: o consumidor autoriza o proprio recurso antes de
chamar, e o servico chamador e conferido pelo token de servico (ADR-031).
"""

from __future__ import annotations

from files_api.application.errors import StoredFileNotFoundError
from files_api.application.ports.file_repository import FileRepository
from files_api.domain.file import FileRecord


class FileSummaryService:
    """Atende o arquivo em qualquer situacao, inclusive `quarantined` e `removed`."""

    def __init__(self, repository: FileRepository) -> None:
        self._repository = repository

    def summary(self, file_id: str) -> FileRecord:
        record = self._repository.get_by_id(file_id)
        if record is None:
            raise StoredFileNotFoundError

        return record
