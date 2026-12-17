"""URLs de leitura em lote, pela regra de cada finalidade (SPEC-001, R9 e D2; T081)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from storage_fakes import RecordingReadSigner, file_record

from files_api.application.file_read_url_service import FileReadUrlService
from files_api.application.ports.file_repository import BatchFile
from files_api.domain.file import FileLink, FilePurpose, FileRecord, FileStatus
from files_api.domain.permissions import FILES_READ, GrantedPermission, Principal
from files_api.infrastructure.repositories import InMemoryFileRepository

NOW = datetime(2026, 12, 14, 9, 0, tzinfo=UTC)
# `file_record` cria o arquivo como enviado por "user-1".
SENDER = Principal(user_id="user-1", permissions=())
READER = Principal(user_id="reader-1", permissions=(GrantedPermission(FILES_READ),))
SESSION_ONLY = Principal(user_id="user-2", permissions=())


class CountingRepository(InMemoryFileRepository):
    def __init__(self, *records: FileRecord) -> None:
        super().__init__(list(records))
        self.batches: list[list[str]] = []

    def get_batch(self, file_ids: Sequence[str], link_type: str) -> dict[str, BatchFile]:
        self.batches.append(list(file_ids))
        return super().get_batch(file_ids, link_type)


def _released(file_id: str, purpose: FilePurpose = FilePurpose.GENERAL) -> FileRecord:
    return file_record(file_id=file_id, purpose=purpose, status=FileStatus.RELEASED)


def _ids(repository: InMemoryFileRepository, principal: Principal, *file_ids: str) -> list[str]:
    service = FileReadUrlService(repository, RecordingReadSigner(signed_at=NOW))
    return [item.file_id for item in service.issue_batch(principal, file_ids)]


def test_UmaConsultaPorLoteNaOrdemPedidaESemRepetir() -> None:
    repository = CountingRepository(_released("a"), _released("b"))
    signer = RecordingReadSigner(signed_at=NOW)

    items = FileReadUrlService(repository, signer).issue_batch(READER, ["b", "x", "a", "b"])

    assert [item.file_id for item in items] == ["b", "a"]
    assert repository.batches == [["b", "x", "a"]]
    assert signer.calls == ["b", "a"]
    assert all(item.signed.expires_at - NOW == timedelta(minutes=15) for item in items)


def test_BibliotecaExigeFilesReadSemEscopo() -> None:
    repository = InMemoryFileRepository([_released("a")])
    scoped = Principal("user-2", (GrantedPermission(FILES_READ, scope="self"),))

    assert _ids(repository, READER, "a") == ["a"]
    assert _ids(repository, scoped, "a") == []
    assert _ids(repository, SESSION_ONLY, "a") == []


@pytest.mark.parametrize("purpose", [FilePurpose.PROPERTY_PHOTO, FilePurpose.CHAT_ATTACHMENT])
def test_FotoDaPropriedadeEAnexoSoParaQuemEnviou(purpose: FilePurpose) -> None:
    repository = InMemoryFileRepository([_released("a", purpose)])

    assert _ids(repository, SENDER, "a") == ["a"]
    assert _ids(repository, READER, "a") == []


def test_FotoDePerfilSoComVinculoDePerfilVigente() -> None:
    photo = FilePurpose.PROFILE_PHOTO
    repository = InMemoryFileRepository([_released("atual", photo), _released("trocada", photo)])
    for file_id in ("atual", "trocada"):
        repository.add_link(FileLink(file_id, "userProfile", "user-1", NOW))
    # A troca da foto desfaz o vinculo da anterior.
    repository.remove_link("trocada", "userProfile", "user-1", NOW)

    assert _ids(repository, SESSION_ONLY, "atual", "trocada") == ["atual"]
    assert _ids(repository, SENDER, "atual", "trocada") == ["atual", "trocada"]


def test_VinculoDeOutroTipoNaoAbreAFotoDePerfil() -> None:
    repository = InMemoryFileRepository([_released("a", FilePurpose.PROFILE_PHOTO)])
    repository.add_link(FileLink("a", "property", "prop-1", NOW))

    assert _ids(repository, SESSION_ONLY, "a") == []


@pytest.mark.parametrize("status", [FileStatus.QUARANTINED, FileStatus.REMOVED])
def test_NaoLiberadoNaoEAssinadoNemParaQuemEnviou(status: FileStatus) -> None:
    record = replace(_released("a", FilePurpose.PROFILE_PHOTO), status=status)
    signer = RecordingReadSigner(signed_at=NOW)

    assert FileReadUrlService(InMemoryFileRepository([record]), signer).issue_batch(
        SENDER, ["a"]
    ) == []
    assert signer.calls == []
