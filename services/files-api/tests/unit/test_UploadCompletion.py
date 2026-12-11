"""Confirmacao do fim do envio e verificacao imediata (SPEC-001, R1; T036 e T057)."""

from __future__ import annotations

import io
import json
import logging
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime

import pytest
from storage_fakes import InMemoryObjectStorage, file_record

from files_api.application.errors import (
    FileContentNotReceivedError,
    PermissionDeniedError,
    StoredFileNotFoundError,
)
from files_api.application.upload_completion import (
    ImmediateVerification,
    UploadCompletion,
)
from files_api.domain.file import FilePurpose, FileRecord, FileStatus
from files_api.domain.permissions import (
    FILES_CHAT_ATTACHMENTS_CREATE,
    FILES_CREATE,
    FILES_READ,
    GrantedPermission,
    Principal,
)
from files_api.infrastructure.repositories import InMemoryFileRepository
from files_api.infrastructure.upload_event_log import StructuredUploadEventLog

SENDER = "user-1"  # quem enviou, em `storage_fakes.file_record`
NOW = datetime(2026, 10, 10, 12, 30, tzinfo=UTC)


@dataclass
class RecordingEvents:
    completed: list[tuple[str, str]] = field(default_factory=list)
    failures: list[tuple[str, str, str]] = field(default_factory=list)

    def upload_completed(self, record: FileRecord, correlation_id: str) -> None:
        self.completed.append((record.file_id, correlation_id))

    def verification_failed(self, file_id: str, error_type: str, correlation_id: str) -> None:
        self.failures.append((file_id, error_type, correlation_id))


def _principal(user_id: str = SENDER, *codes: str) -> Principal:
    return Principal(
        user_id=user_id,
        permissions=tuple(GrantedPermission(code) for code in codes or (FILES_CREATE,)),
    )


def _setup(record: FileRecord | None = None, sent: bool = True):
    record = record or file_record()
    repository = InMemoryFileRepository([record])
    quarantine = InMemoryObjectStorage(
        objects={record.storage_key: (b"conteudo", "image/jpeg")} if sent else {}
    )
    events = RecordingEvents()
    return repository, events, UploadCompletion(repository, quarantine, events)


def test_ConteudoRecebidoPedeAVerificacaoERegistraOEvento() -> None:
    _, events, completion = _setup()

    result = completion.complete(_principal(), "file-1", "corr-1")

    assert result.verification_needed is True
    assert result.record.status is FileStatus.QUARANTINED
    assert events.completed == [("file-1", "corr-1")]


def test_SemOConteudoNoBucketDeQuarentenaRecusa() -> None:
    _, events, completion = _setup(sent=False)

    with pytest.raises(FileContentNotReceivedError):
        completion.complete(_principal(), "file-1", "corr-1")

    assert events.completed == []


def test_ArquivoInexistenteRecusaComoNaoEncontrado() -> None:
    _, _, completion = _setup()

    with pytest.raises(StoredFileNotFoundError):
        completion.complete(_principal(), "file-2", "corr-1")


def test_SoQuemCriouConfirma() -> None:
    _, events, completion = _setup()

    with pytest.raises(PermissionDeniedError) as error:
        completion.complete(_principal("user-2"), "file-1", "corr-1")

    assert error.value.required_permission == FILES_CREATE
    assert events.completed == []


def test_QuemCriouSemAPermissaoDaFinalidadeNaoConfirma() -> None:
    _, _, completion = _setup()

    with pytest.raises(PermissionDeniedError):
        completion.complete(_principal(SENDER, FILES_READ), "file-1", "corr-1")


def test_AnexoDoChatExigeAPermissaoDoAnexo() -> None:
    record = file_record(purpose=FilePurpose.CHAT_ATTACHMENT)
    _, _, completion = _setup(record)

    with pytest.raises(PermissionDeniedError) as error:
        completion.complete(_principal(), "file-1", "corr-1")

    assert error.value.required_permission == FILES_CHAT_ATTACHMENTS_CREATE
    result = completion.complete(
        _principal(SENDER, FILES_CHAT_ATTACHMENTS_CREATE), "file-1", "corr-1"
    )
    assert result.verification_needed is True


@pytest.mark.parametrize(
    "record",
    [
        replace(file_record(), scan_requested_at=NOW),
        file_record(status=FileStatus.RELEASED),
        file_record(status=FileStatus.REMOVED),
    ],
    ids=["em-varredura", "liberado", "removido"],
)
def test_RepetirDevolveASituacaoAtualSemNovaVerificacao(record: FileRecord) -> None:
    _, events, completion = _setup(record, sent=False)

    result = completion.complete(_principal(), "file-1", "corr-1")

    assert result.verification_needed is False
    assert result.record.status is record.status
    assert events.completed == []


@dataclass
class FakeVerifier:
    error: Exception | None = None
    calls: list[str] = field(default_factory=list)

    def verify(self, file_id: str):
        self.calls.append(file_id)
        if self.error:
            raise self.error


def test_VerificacaoImediataRodaAVerificacao() -> None:
    verifier, events = FakeVerifier(), RecordingEvents()

    ImmediateVerification(verifier, events).run("file-1", "corr-1")

    assert verifier.calls == ["file-1"]
    assert events.failures == []


@pytest.mark.parametrize("error", [FileContentNotReceivedError(), StoredFileNotFoundError()])
def test_ConteudoOuArquivoQueSumiuNaoEFalha(error: Exception) -> None:
    events = RecordingEvents()

    ImmediateVerification(FakeVerifier(error), events).run("file-1", "corr-1")

    assert events.failures == []


def test_FalhaInesperadaFicaNoLogParaARotinaDeContingencia() -> None:
    events = RecordingEvents()

    ImmediateVerification(FakeVerifier(ConnectionError("detalhe")), events).run(
        "file-1", "corr-1"
    )

    assert events.failures == [("file-1", "ConnectionError", "corr-1")]


def _capture() -> tuple[logging.Logger, io.StringIO]:
    stream = io.StringIO()
    logger = logging.getLogger("teste.upload_events")
    logger.handlers.clear()
    logger.propagate = False
    logger.setLevel(logging.INFO)
    logger.addHandler(logging.StreamHandler(stream))
    return logger, stream


def test_LogDoEnvioTemACorrelacaoESemONomeDoArquivo() -> None:
    logger, stream = _capture()
    record = replace(file_record(), name="Holerite de Fulana.pdf")

    StructuredUploadEventLog("test", logger).upload_completed(record, "corr-9")

    line = json.loads(stream.getvalue())
    assert line["eventType"] == "file_upload_completed"
    assert line["correlationId"] == "corr-9"
    assert line["fileId"] == "file-1"
    assert line["purpose"] == "general"
    assert line["contentType"] == "image/jpeg"
    assert "Fulana" not in stream.getvalue()
    assert record.storage_key not in {value for value in line.values() if value != "file-1"}
