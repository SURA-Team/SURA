"""Registro do arquivo com o nome de quem enviou (SPEC-001, R6)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from files_api.application.ports.user_directory import UserDirectory
from files_api.domain.file import FileRecord


@dataclass(frozen=True, slots=True)
class FileView:
    """Arquivo e o nome de quem enviou, ausente quando Usuarios nao o informa."""

    record: FileRecord
    uploaded_by_name: str | None = None


def with_uploader_names(
    records: Sequence[FileRecord],
    users: UserDirectory,
    correlation_id: str | None,
) -> tuple[FileView, ...]:
    """Resolve os nomes com uma consulta por resposta; sem arquivos, nenhuma consulta."""

    if not records:
        return ()

    names = users.names_by_id(
        list(dict.fromkeys(record.uploaded_by_id for record in records)), correlation_id
    )
    return tuple(
        FileView(record=record, uploaded_by_name=names.get(record.uploaded_by_id))
        for record in records
    )
