"""Quarentena e verificacao de conteudo (TASK-ARQ-002, ADR-023).

Cada teste cita o criterio de aceite da Task que exercita. Os resultados obtidos contra
a varredura simulada nao satisfazem sozinhos um criterio que dependa do servico real
(ADR-021, limite de uso 3).
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from document_samples import m4a, ooxml, pdf
from image_samples import heic_with_gps, jpeg, open_image, png_with_alpha
from PIL import Image
from storage_fakes import InMemoryObjectStorage, RecordingReadSigner, file_record

from files_api.application.errors import (
    FileContentNotReceivedError,
    FileInQuarantineError,
    StoredFileNotFoundError,
)
from files_api.application.file_contents import FileContents, reprocessed_key
from files_api.application.file_read_url_service import FileReadUrlService
from files_api.application.orphan_cleanup import OrphanFileCleanup
from files_api.application.ports.content_validator import VerifiedContent
from files_api.application.ports.malware_scanner import ScanResult, ScanVerdict
from files_api.application.quarantine import QuarantineVerification, VerificationOutcome
from files_api.domain.file import (
    MAX_IMAGE_DIMENSION_PX,
    ContentFamily,
    FileContentType,
    FilePurpose,
    FileStatus,
    RejectionReason,
)
from files_api.domain.security_event import FileSecurityEvent
from files_api.infrastructure.content_validators import default_content_validators
from files_api.infrastructure.repositories import InMemoryFileRepository
from files_api.infrastructure.scanning import (
    SimulatedMalwareScanner,
    SimulatedScanResult,
    UnconfiguredMalwareScanner,
)

NOW = datetime(2026, 10, 14, 12, 0, tzinfo=UTC)


@dataclass
class Clock:
    now: datetime = NOW

    def __call__(self) -> datetime:
        return self.now

    def advance(self, delta: timedelta) -> None:
        self.now += delta


@dataclass
class RecordingSecurityEvents:
    events: list[FileSecurityEvent] = field(default_factory=list)

    def record(self, event: FileSecurityEvent) -> None:
        self.events.append(event)


@dataclass
class Quarantine:
    verification: QuarantineVerification
    repository: InMemoryFileRepository
    quarantine: InMemoryObjectStorage
    released: InMemoryObjectStorage
    events: RecordingSecurityEvents
    clock: Clock

    def upload(
        self,
        content: bytes,
        content_type: FileContentType = FileContentType.JPEG,
        file_id: str = "file-1",
        purpose: FilePurpose = FilePurpose.GENERAL,
    ) -> str:
        """Registro criado e envio concluido no bucket de quarentena, como pelo cliente."""

        self.repository.save(
            file_record(file_id, content_type, created_at=self.clock(), purpose=purpose)
        )
        self.quarantine.write(file_id, content, content_type.value)
        return file_id

    def status(self, file_id: str = "file-1") -> FileStatus:
        return self.repository.get_by_id(file_id).status

    def read_url(self, file_id: str = "file-1"):
        signer = RecordingReadSigner(signed_at=self.clock())
        return FileReadUrlService(self.repository, signer).issue(file_id)


def _quarantine(scanner=None) -> Quarantine:
    repository = InMemoryFileRepository()
    quarantine = InMemoryObjectStorage()
    released = InMemoryObjectStorage()
    events = RecordingSecurityEvents()
    clock = Clock()
    verification = QuarantineVerification(
        repository=repository,
        contents=FileContents(quarantine=quarantine, released=released),
        validators=default_content_validators(),
        scanner=scanner or SimulatedMalwareScanner(SimulatedScanResult.APPROVE),
        security_events=events,
        clock=clock,
    )
    return Quarantine(verification, repository, quarantine, released, events, clock)


def _simulated(result: SimulatedScanResult) -> Quarantine:
    return _quarantine(SimulatedMalwareScanner(result))


def _image(width: int, height: int, image_format: str = "JPEG") -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (width, height), (10, 10, 10)).save(output, format=image_format)
    return output.getvalue()


# Criterio: um arquivo recem-enviado nao recebe URL assinada de leitura enquanto
# estiver em quarentena.


def test_RecemEnviadoNaoRecebeUrlDeLeitura() -> None:
    q = _quarantine()
    q.upload(jpeg())

    with pytest.raises(FileInQuarantineError):
        q.read_url()


def test_AguardandoVarreduraNaoRecebeUrlDeLeitura() -> None:
    q = _simulated(SimulatedScanResult.NO_RESPONSE)
    q.upload(jpeg())

    report = q.verification.verify("file-1")

    assert report.outcome is VerificationOutcome.SCAN_REQUESTED
    assert q.status() is FileStatus.QUARANTINED
    with pytest.raises(FileInQuarantineError):
        q.read_url()
    # O conteudo nem esta no bucket de onde a leitura e servida.
    assert q.released.objects == {}


# Criterio: um arquivo renomeado para .jpg mas cujo conteudo nao e imagem e recusado.
# PENDENTE: a recusa e assincrona, depois do envio direto ao armazenamento, e o
# contrato ainda nao define como o motivo chega ao consumidor (HTTP 400 nao se aplica).


def test_ArquivoRenomeadoParaJpgSemSerImagemERemovido() -> None:
    q = _quarantine()
    q.upload(b"%PDF-1.7 isto nao e uma foto")

    report = q.verification.verify("file-1")

    assert report.outcome is VerificationOutcome.REJECTED
    assert report.reason is RejectionReason.CONTENT_MISMATCH
    assert q.status() is FileStatus.REMOVED
    assert q.quarantine.objects == {}
    # Conteudo invalido nao e evento de seguranca (ADR-023).
    assert q.events.events == []


def test_ImagemDeOutroTipoQueODeclaradoERemovida() -> None:
    q = _quarantine()
    q.upload(png_with_alpha(), FileContentType.JPEG)

    report = q.verification.verify("file-1")

    assert report.reason is RejectionReason.CONTENT_MISMATCH
    assert q.status() is FileStatus.REMOVED


def test_ImagemCorrompidaComCabecalhoValidoERemovidaComoNaoConvertivel() -> None:
    q = _quarantine()
    noise = Image.effect_noise((128, 128), 100).convert("RGB")
    output = io.BytesIO()
    noise.save(output, format="JPEG")
    whole = output.getvalue()
    # Cabecalho intacto, pixels cortados: o tipo confere, mas a imagem nao decodifica.
    q.upload(whole[: len(whole) * 2 // 3])

    report = q.verification.verify("file-1")

    assert report.reason is RejectionReason.NOT_CONVERTIBLE
    assert q.status() is FileStatus.REMOVED


# Criterio: uma imagem com dimensoes acima do limite e recusada.


@pytest.mark.parametrize(
    ("width", "height"),
    [(MAX_IMAGE_DIMENSION_PX + 1, 1), (1, MAX_IMAGE_DIMENSION_PX + 1)],
)
def test_ImagemAcimaDe8000PxERemovida(width: int, height: int) -> None:
    q = _quarantine()
    q.upload(_image(width, height, "PNG"), FileContentType.PNG)

    report = q.verification.verify("file-1")

    assert report.reason is RejectionReason.DIMENSIONS_EXCEEDED
    assert q.status() is FileStatus.REMOVED


def test_ImagemComExatamente8000PxEAceita() -> None:
    q = _quarantine()
    q.upload(_image(MAX_IMAGE_DIMENSION_PX, 1, "PNG"), FileContentType.PNG)

    report = q.verification.verify("file-1")

    assert report.released


def test_ConteudoAcimaDe10MbERemovido() -> None:
    q = _quarantine()
    q.upload(jpeg() + b"\0" * 10_485_760)

    report = q.verification.verify("file-1")

    assert report.reason is RejectionReason.SIZE_EXCEEDED


# Criterios: um HEIC valido e convertido para JPEG, e o arquivo servido nao contem
# metadados EXIF do original; o HEIC original nao permanece no bucket.


def test_HeicLiberadoEServidoComoJpegSemExif() -> None:
    q = _quarantine()
    q.upload(heic_with_gps(), FileContentType.HEIC)

    report = q.verification.verify("file-1")

    assert report.released
    served, content_type = q.released.objects["file-1"]
    assert content_type == "image/jpeg"
    image = open_image(served)
    assert image.format == "JPEG"
    assert len(image.getexif()) == 0
    assert "exif" not in image.info
    record = q.repository.get_by_id("file-1")
    assert record.content_type is FileContentType.JPEG
    assert record.size_bytes == len(served)


def test_HeicOriginalNaoPermaneceEmNenhumBucket() -> None:
    q = _quarantine()
    q.upload(heic_with_gps(), FileContentType.HEIC)

    q.verification.verify("file-1")

    assert q.quarantine.objects == {}
    assert list(q.released.objects) == ["file-1"]


def test_TodaImagemEReprocessadaSemMetadados() -> None:
    q = _quarantine()
    exif = Image.Exif()
    exif[0x010F] = "Fabricante"
    output = io.BytesIO()
    Image.new("RGB", (8, 8)).save(output, format="JPEG", exif=exif.tobytes())
    q.upload(output.getvalue())

    q.verification.verify("file-1")

    served = open_image(q.released.objects["file-1"][0])
    assert len(served.getexif()) == 0


# Criterio: com a varredura simulada aprovando, o arquivo passa a receber URL
# assinada de leitura.


def test_AprovadoNaVarreduraPassaAReceberUrlDeLeitura() -> None:
    q = _simulated(SimulatedScanResult.APPROVE)
    q.upload(jpeg())

    q.verification.verify("file-1")

    assert q.status() is FileStatus.RELEASED
    assert q.read_url().url == "https://s3/file-1?leitura"


def test_VarreduraRecebeOConteudoReprocessadoENaoOEnviado() -> None:
    requests = []

    class Recording:
        def request_scan(self, request, on_result) -> None:
            requests.append(request)

    q = _quarantine(Recording())
    q.upload(jpeg())

    q.verification.verify("file-1")

    assert [r.storage_key for r in requests] == [reprocessed_key("file-1")]


# Criterio: com a varredura simulada reprovando, o arquivo e removido e gera evento de
# seguranca com usuario e motivo.


def test_ReprovadoNaVarreduraERemovidoComEventoDeSeguranca() -> None:
    q = _simulated(SimulatedScanResult.REJECT)
    q.upload(jpeg())

    q.verification.verify("file-1")

    assert q.status() is FileStatus.REMOVED
    assert q.quarantine.objects == {}
    assert q.released.objects == {}
    assert q.events.events == [
        FileSecurityEvent(
            file_id="file-1",
            user_id="user-1",
            reason=RejectionReason.MALWARE_DETECTED,
            occurred_at=NOW,
        )
    ]
    with pytest.raises(StoredFileNotFoundError):
        q.read_url()


# Criterio: com a varredura simulada sem responder, o arquivo e removido apos 15
# minutos.


def test_SemRespostaContinuaEmQuarentenaAte15Minutos() -> None:
    q = _simulated(SimulatedScanResult.NO_RESPONSE)
    q.upload(jpeg())
    q.verification.verify("file-1")

    q.clock.advance(timedelta(minutes=15))

    assert q.verification.expire_pending_scans() == []
    assert q.status() is FileStatus.QUARANTINED


def test_SemRespostaERemovidoApos15MinutosComEventoDeSeguranca() -> None:
    q = _simulated(SimulatedScanResult.NO_RESPONSE)
    q.upload(jpeg())
    q.verification.verify("file-1")

    q.clock.advance(timedelta(minutes=15, seconds=1))

    assert q.verification.expire_pending_scans() == ["file-1"]
    assert q.status() is FileStatus.REMOVED
    assert q.quarantine.objects == {}
    assert [e.reason for e in q.events.events] == [RejectionReason.SCAN_TIMEOUT]


def test_AprovacaoQueChegaDepoisDe15MinutosNaoLibera() -> None:
    q = _simulated(SimulatedScanResult.NO_RESPONSE)
    q.upload(jpeg())
    q.verification.verify("file-1")
    q.clock.advance(timedelta(minutes=16))

    status = q.verification.apply_scan_result(ScanResult("file-1", ScanVerdict.APPROVED))

    assert status is FileStatus.REMOVED
    assert q.released.objects == {}
    assert [e.reason for e in q.events.events] == [RejectionReason.SCAN_TIMEOUT]


# Criterio: com a varredura simulada indisponivel, nenhum arquivo e liberado.


def test_VarreduraIndisponivelNaoLiberaENoPrazoRemove() -> None:
    q = _simulated(SimulatedScanResult.UNAVAILABLE)
    q.upload(jpeg())

    report = q.verification.verify("file-1")

    assert report.outcome is VerificationOutcome.SCANNER_UNAVAILABLE
    assert q.status() is FileStatus.QUARANTINED
    assert q.released.objects == {}

    q.clock.advance(timedelta(minutes=16))
    q.verification.expire_pending_scans()

    assert q.status() is FileStatus.REMOVED


def test_SemVarreduraConfiguradaNenhumArquivoELiberado() -> None:
    q = _quarantine(UnconfiguredMalwareScanner())
    q.upload(jpeg())

    report = q.verification.verify("file-1")

    assert report.outcome is VerificationOutcome.SCANNER_UNAVAILABLE
    assert q.status() is FileStatus.QUARANTINED
    assert q.released.objects == {}


def test_FalhaAoPublicarMantemEmQuarentena() -> None:
    q = _simulated(SimulatedScanResult.APPROVE)
    q.upload(jpeg())

    def broken_write(storage_key: str, content: bytes, content_type: str) -> None:
        raise ConnectionError("bucket de liberados indisponivel")

    q.released.write = broken_write

    with pytest.raises(ConnectionError):
        q.verification.verify("file-1")

    assert q.status() is FileStatus.QUARANTINED


# Comportamentos de apoio: idempotencia, envio pendente e resultados fora de hora.


def test_EnvioAindaNaoConcluidoFicaParaDepois() -> None:
    q = _quarantine()
    q.repository.save(file_record("file-1", FileContentType.JPEG, created_at=NOW))

    with pytest.raises(FileContentNotReceivedError):
        q.verification.verify("file-1")

    assert q.repository.get_by_id("file-1").awaiting_verification


def test_VerificarDeNovoNaoFazNada() -> None:
    calls = []

    class Counting:
        def request_scan(self, request, on_result) -> None:
            calls.append(request)

    q = _quarantine(Counting())
    q.upload(jpeg())

    q.verification.verify("file-1")
    second = q.verification.verify("file-1")

    assert second.outcome is VerificationOutcome.ALREADY_HANDLED
    assert len(calls) == 1


def test_ArquivoRemovidoOuInexistenteNaoEVerificado() -> None:
    q = _quarantine()

    with pytest.raises(StoredFileNotFoundError):
        q.verification.verify("file-inexistente")


def test_ResultadoParaArquivoQueNaoAguardaVarreduraEIgnorado() -> None:
    q = _simulated(SimulatedScanResult.APPROVE)
    q.upload(jpeg())
    q.verification.verify("file-1")

    status = q.verification.apply_scan_result(ScanResult("file-1", ScanVerdict.REJECTED))

    assert status is None
    assert q.status() is FileStatus.RELEASED
    assert q.events.events == []
    assert q.verification.apply_scan_result(ScanResult("file-x", ScanVerdict.APPROVED)) is None


def test_NovoEnvioPelaMesmaUrlNaoTrocaOConteudoServido() -> None:
    q = _simulated(SimulatedScanResult.NO_RESPONSE)
    q.upload(jpeg(16, 16))
    q.verification.verify("file-1")
    varrido = q.quarantine.objects[reprocessed_key("file-1")][0]

    # O cliente ainda tem a URL de escrita valida e grava outro conteudo.
    q.quarantine.write("file-1", b"conteudo trocado depois da varredura", "image/jpeg")
    q.verification.apply_scan_result(ScanResult("file-1", ScanVerdict.APPROVED))

    assert q.released.objects["file-1"][0] == varrido


def test_PngComTransparenciaEConvertidoParaJpeg() -> None:
    # PENDENTE: o "formato padronizado" do ADR-023 nao esta definido para PNG e WebP.
    # Esta implementacao usa JPEG para todos, e a transparencia se perde.
    q = _quarantine()
    q.upload(png_with_alpha(), FileContentType.PNG)

    q.verification.verify("file-1")

    assert open_image(q.released.objects["file-1"][0]).format == "JPEG"
    assert q.repository.get_by_id("file-1").content_type is FileContentType.JPEG


# Criterio: a rotina de limpeza de orfaos nao remove arquivo que esteja em quarentena
# ha menos de 24 horas.


def test_OrfaosNaoRemoveQuarentenaComMenosDe24Horas() -> None:
    q = _simulated(SimulatedScanResult.NO_RESPONSE)
    q.upload(jpeg())
    contents = FileContents(quarantine=q.quarantine, released=q.released)

    report = OrphanFileCleanup(
        q.repository, contents, clock=lambda: NOW + timedelta(hours=23, minutes=59)
    ).run()

    assert report.removed == ()
    assert q.status() is FileStatus.QUARANTINED
    assert "file-1" in q.quarantine.objects


def test_OrfaosRemoveDosDoisBucketsDepoisDe24Horas() -> None:
    # A foto da propriedade segue na rotina de orfaos; a biblioteca liberada nao (SPEC-001, D1).
    q = _simulated(SimulatedScanResult.APPROVE)
    q.upload(jpeg(), purpose=FilePurpose.PROPERTY_PHOTO)
    q.verification.verify("file-1")
    q.quarantine.write("file-1", b"reenvio que sobrou", "image/jpeg")
    contents = FileContents(quarantine=q.quarantine, released=q.released)

    report = OrphanFileCleanup(q.repository, contents, clock=lambda: NOW + timedelta(hours=25)).run()

    assert report.removed == ("file-1",)
    assert q.quarantine.objects == {}
    assert q.released.objects == {}


# Criterio: trocar a implementacao de varredura altera apenas a variavel de ambiente,
# sem mudanca no fluxo de quarentena.


def test_FluxoDaQuarentenaNaoConheceNenhumaImplementacaoDeVarredura() -> None:
    source = Path(__file__).resolve().parents[2] / "src/files_api/application/quarantine.py"
    imports = [
        line
        for line in source.read_text(encoding="utf-8").splitlines()
        if line.startswith(("from ", "import "))
    ]

    assert not [line for line in imports if "infrastructure" in line]
    assert any("ports.malware_scanner" in line for line in imports)


# SPEC-001 (T047): documento e audio passam pelo validador da familia do tipo e vao a
# varredura com os bytes aprovados, sem reescrita (ADR-053, itens 3 e 4). O motivo da
# recusa fica so no registro interno; o cliente ve `removed` (FR-012).


@pytest.mark.parametrize(
    ("content", "content_type"),
    [
        (pdf(), FileContentType.PDF),
        (ooxml("xlsx"), FileContentType.XLSX),
        (b"nome;cidade\n", FileContentType.CSV),
        (m4a(), FileContentType.AUDIO_MP4),
    ],
    ids=["pdf", "xlsx", "csv", "audio"],
)
def test_DocumentoEAudioAprovadosSaoLiberadosSemReescrita(
    content: bytes, content_type: FileContentType
) -> None:
    q = _simulated(SimulatedScanResult.APPROVE)
    q.upload(content, content_type)

    report = q.verification.verify("file-1")

    assert report.released
    assert q.released.objects["file-1"] == (content, content_type.value)
    record = q.repository.get_by_id("file-1")
    assert record.content_type is content_type
    assert record.size_bytes == len(content)


def test_VarreduraDoDocumentoRecebeACopiaVerificada() -> None:
    requests = []

    class Recording:
        def request_scan(self, request, on_result) -> None:
            requests.append(request)

    q = _quarantine(Recording())
    q.upload(pdf(), FileContentType.PDF)

    q.verification.verify("file-1")

    assert [r.storage_key for r in requests] == [reprocessed_key("file-1")]
    assert q.quarantine.objects[reprocessed_key("file-1")][0] == pdf()


@pytest.mark.parametrize(
    ("content", "content_type", "reason"),
    [
        (pdf(javascript=True), FileContentType.PDF, RejectionReason.DOCUMENT_NOT_ALLOWED),
        (
            ooxml(extra={"word/vbaProject.bin": b"m"}),
            FileContentType.DOCX,
            RejectionReason.DOCUMENT_NOT_ALLOWED,
        ),
        (m4a(seconds=301), FileContentType.AUDIO_MP4, RejectionReason.AUDIO_NOT_ALLOWED),
        # Conteudo diferente do tipo declarado (caso de borda da spec).
        (jpeg(), FileContentType.PDF, RejectionReason.CONTENT_MISMATCH),
        (pdf(), FileContentType.JPEG, RejectionReason.CONTENT_MISMATCH),
    ],
    ids=["pdf-javascript", "docx-macro", "audio-longo", "imagem-como-pdf", "pdf-como-jpeg"],
)
def test_ValidacaoRecusadaRemoveComOMotivoSoNoRegistroInterno(
    content: bytes, content_type: FileContentType, reason: RejectionReason
) -> None:
    q = _simulated(SimulatedScanResult.APPROVE)
    q.upload(content, content_type)

    report = q.verification.verify("file-1")

    assert report.reason is reason
    assert q.status() is FileStatus.REMOVED
    assert q.quarantine.objects == {}
    assert q.released.objects == {}
    with pytest.raises(StoredFileNotFoundError):
        q.read_url()


def test_DocumentoAcimaDe25MbERemovido() -> None:
    q = _quarantine()
    q.upload(b"a" * (26_214_400 + 1), FileContentType.TXT)

    report = q.verification.verify("file-1")

    assert report.reason is RejectionReason.SIZE_EXCEEDED


@pytest.mark.parametrize(
    "result", [SimulatedScanResult.REJECT, SimulatedScanResult.NO_RESPONSE]
)
def test_DocumentoReprovadoOuSemRespostaNuncaELiberado(result: SimulatedScanResult) -> None:
    q = _simulated(result)
    q.upload(pdf(), FileContentType.PDF)
    q.verification.verify("file-1")
    q.clock.advance(timedelta(minutes=16))

    q.verification.expire_pending_scans()

    assert q.status() is FileStatus.REMOVED
    assert q.released.objects == {}


# SPEC-001, revisao: duas verificacoes do mesmo arquivo ao mesmo tempo (a da confirmacao
# e a da rotina, ou duas confirmacoes) e o validador que falha sem decidir.


class _InterleavingValidator:
    """Aceita o PDF e, na primeira chamada, roda outra verificacao completa no meio.

    Reproduz a corrida: a verificacao B ja leu e esta validando o envio v2 quando a
    verificacao A, que leu o v1, termina e pede a varredura.
    """

    def __init__(self, quarantine: Quarantine, first_upload: bytes) -> None:
        self._quarantine = quarantine
        self._first_upload = first_upload
        self._interleaved = False
        self.verification: QuarantineVerification | None = None

    def validate(self, declared: FileContentType, content: bytes):
        if not self._interleaved:
            self._interleaved = True
            # A verificacao A leu o v1 antes do novo PUT.
            current = self._quarantine.quarantine.read("file-1")
            self._quarantine.quarantine.write("file-1", self._first_upload, declared.value)
            report = self.verification.verify("file-1")
            assert report.outcome is VerificationOutcome.SCAN_REQUESTED
            self._quarantine.quarantine.write("file-1", current, declared.value)
        return VerifiedContent(content=content, content_type=declared)


def test_VerificacaoQuePerdeACorridaNaoTrocaOConteudoVerificado() -> None:
    setup = _simulated(SimulatedScanResult.NO_RESPONSE)
    v1, v2 = pdf(pages=1), pdf(pages=2)
    setup.upload(v2, FileContentType.PDF)
    validator = _InterleavingValidator(setup, first_upload=v1)
    verification = QuarantineVerification(
        repository=setup.repository,
        contents=FileContents(quarantine=setup.quarantine, released=setup.released),
        validators={ContentFamily.DOCUMENT: validator},
        scanner=SimulatedMalwareScanner(SimulatedScanResult.NO_RESPONSE),
        security_events=setup.events,
        clock=setup.clock,
    )
    validator.verification = verification

    report = verification.verify("file-1")

    # B perdeu a transicao e nao gravou: o conteudo verificado continua o v1, que foi
    # o que A mandou varrer e e o que sera publicado.
    assert report.outcome is VerificationOutcome.ALREADY_HANDLED
    assert setup.quarantine.read(reprocessed_key("file-1")) == v1


def test_ValidadorQueFalhaSemDecidirRemoveOArquivo() -> None:
    class BrokenValidator:
        def validate(self, declared: FileContentType, content: bytes):
            raise RuntimeError("falha inesperada")

    setup = _quarantine()
    setup.upload(ooxml(), FileContentType.DOCX)
    verification = QuarantineVerification(
        repository=setup.repository,
        contents=FileContents(quarantine=setup.quarantine, released=setup.released),
        validators={ContentFamily.DOCUMENT: BrokenValidator()},
        scanner=SimulatedMalwareScanner(SimulatedScanResult.APPROVE),
        security_events=setup.events,
        clock=setup.clock,
    )

    report = verification.verify("file-1")

    assert report.outcome is VerificationOutcome.REJECTED
    assert report.reason is RejectionReason.DOCUMENT_NOT_ALLOWED
    assert setup.status() is FileStatus.REMOVED
