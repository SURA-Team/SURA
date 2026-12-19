"""Repositorio SQL de arquivos, exercitado em SQLite em memoria."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.pool import StaticPool

from files_api.application.ports.file_repository import FileSearch, FileSortBy
from files_api.domain.file import (
    FileContentType,
    FileLink,
    FilePurpose,
    FileRecord,
    FileStatus,
    NewFile,
)
from files_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from files_api.infrastructure.repositories import (
    InMemoryFileRepository,
    PostgresFileRepository,
)

NOW = datetime(2026, 10, 10, 12, 0, tzinfo=UTC)


def _repository() -> PostgresFileRepository:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return PostgresFileRepository(create_session_factory(engine))


def _record(
    file_id: str = "file-1",
    name: str | None = "fachada.jpg",
    purpose: FilePurpose = FilePurpose.PROPERTY_PHOTO,
) -> FileRecord:
    # A foto da propriedade e a finalidade vinculada a um recurso (SPEC-001, D1).
    return FileRecord.create(
        file_id=file_id,
        data=NewFile(
            content_type=FileContentType.JPEG,
            size_bytes=10_485_760,
            purpose=purpose,
            name=name,
        ),
        uploaded_by_id="user-1",
        now=NOW,
    )


def test_SalvaELeORegistroCompleto() -> None:
    repository = _repository()
    record = _record()

    repository.save(record)

    assert repository.get_by_id("file-1") == record
    assert repository.get_by_id("file-2") is None


def test_RegistroSemNomeVoltaSemNome() -> None:
    repository = _repository()

    repository.save(_record(name=None))

    assert repository.get_by_id("file-1").name is None


def test_SalvarDeNovoAtualizaSituacao() -> None:
    repository = _repository()
    record = _record()
    repository.save(record)
    later = datetime(2026, 10, 10, 12, 5, tzinfo=UTC)

    repository.save(replace(record, status=FileStatus.REMOVED, updated_at=later))

    saved = repository.get_by_id("file-1")
    assert saved.status is FileStatus.REMOVED
    assert saved.updated_at == later
    assert saved.uploaded_at == NOW


def test_RepositorioEmMemoriaTemOMesmoComportamento() -> None:
    record = _record()
    repository = InMemoryFileRepository([record])

    assert repository.get_by_id("file-1") == record
    assert repository.get_by_id("file-2") is None


def test_SalvarDeNovoGuardaAConversaoEAJanelaDoOrfao() -> None:
    repository = _repository()
    record = replace(_record(), content_type=FileContentType.HEIC)
    repository.save(record)
    later = datetime(2026, 10, 11, 8, 0, tzinfo=UTC)

    repository.save(record.reprocessed_and_sent_to_scan(123_456, later).unlinked(later))

    saved = repository.get_by_id("file-1")
    assert saved.content_type is FileContentType.JPEG
    assert saved.size_bytes == 123_456
    assert saved.unlinked_at == later
    assert saved.scan_requested_at == later


@pytest.fixture(params=["sql", "memoria"])
def any_repository(request: pytest.FixtureRequest):
    """Os dois repositorios precisam responder igual sobre vinculos e orfaos."""

    return _repository() if request.param == "sql" else InMemoryFileRepository()


def _link(file_id: str = "file-1", resource_id: str = "prop-1") -> FileLink:
    return FileLink(file_id, "property", resource_id, NOW)


def test_VinculoRepetidoNaoDuplica(any_repository) -> None:
    any_repository.save(_record())

    any_repository.add_link(_link())
    any_repository.add_link(_link())

    assert any_repository.has_links("file-1")
    assert any_repository.remove_link("file-1", "property", "prop-1", NOW) is True
    assert any_repository.has_links("file-1") is False
    assert any_repository.remove_link("file-1", "property", "prop-1", NOW) is False


def test_VinculosDeOutroArquivoNaoContam(any_repository) -> None:
    any_repository.save(_record("file-1"))
    any_repository.save(_record("file-2"))

    any_repository.add_link(_link("file-2"))

    assert any_repository.has_links("file-1") is False


def test_OrfaosSaoOsSemVinculoAntesDoLimiteENaoRemovidos(any_repository) -> None:
    recent = NOW + timedelta(hours=30)
    any_repository.save(_record("orfao"))
    any_repository.save(_record("vinculado"))
    any_repository.save(replace(_record("removido"), status=FileStatus.REMOVED))
    any_repository.save(replace(_record("recente"), unlinked_at=recent, uploaded_at=recent))
    any_repository.add_link(_link("vinculado"))

    orphans = any_repository.list_orphans(NOW + timedelta(hours=24, seconds=1))

    assert [record.file_id for record in orphans] == ["orfao"]


def test_OrfaosDaBibliotecaSaoSoOsSemConteudo(any_repository) -> None:
    # SPEC-001, D1: na biblioteca, so o registro cujo conteudo nunca chegou.
    general = FilePurpose.GENERAL
    any_repository.save(_record("sem-conteudo", purpose=general))
    any_repository.save(
        replace(_record("liberado", purpose=general), status=FileStatus.RELEASED)
    )
    any_repository.save(
        replace(_record("em-varredura", purpose=general), scan_requested_at=NOW)
    )
    later = NOW + timedelta(hours=30)
    any_repository.save(
        replace(_record("recente", purpose=general), uploaded_at=later, unlinked_at=later)
    )
    cutoff = NOW + timedelta(hours=24, seconds=1)

    orphans = any_repository.list_orphans(cutoff)

    assert [record.file_id for record in orphans] == ["sem-conteudo"]
    deleted: list[str] = []
    assert any_repository.remove_orphan("liberado", cutoff, later, deleted.append) is False
    assert any_repository.remove_orphan("sem-conteudo", cutoff, later, deleted.append) is True
    assert deleted == ["sem-conteudo"]


def test_LimiteDosOrfaosEExclusivo(any_repository) -> None:
    any_repository.save(_record())
    just_after = NOW + timedelta(microseconds=1)

    assert any_repository.list_orphans(NOW) == []
    assert [record.file_id for record in any_repository.list_orphans(just_after)] == ["file-1"]


def test_VincularArquivoInexistenteOuRemovidoNaoGrava(any_repository) -> None:
    any_repository.save(replace(_record("removido"), status=FileStatus.REMOVED))

    assert any_repository.add_link(_link("inexistente")) is False
    assert any_repository.add_link(_link("removido")) is False
    assert any_repository.has_links("inexistente") is False
    assert any_repository.has_links("removido") is False


def test_VincularArquivoEmQuarentenaGrava(any_repository) -> None:
    any_repository.save(_record())

    assert any_repository.add_link(_link()) is True
    assert any_repository.add_link(_link()) is True
    assert any_repository.has_links("file-1")


def test_DesvincularGravaSoAJanelaDoOrfao(any_repository) -> None:
    # Ponto 2 da revisao: a remocao do vinculo nao reescreve situacao, tipo e tamanho
    # a partir de uma leitura antiga.
    any_repository.save(_record())
    any_repository.add_link(_link())
    stale = any_repository.get_by_id("file-1")
    converted_at = NOW + timedelta(hours=1)
    any_repository.save(
        replace(
            stale.reprocessed_and_sent_to_scan(123_456, converted_at),
            status=FileStatus.RELEASED,
        )
    )
    later = NOW + timedelta(hours=2)

    assert any_repository.remove_link("file-1", "property", "prop-1", later) is True

    saved = any_repository.get_by_id("file-1")
    assert saved.unlinked_at == later
    assert saved.updated_at == later
    assert saved.status is FileStatus.RELEASED
    assert saved.size_bytes == 123_456


def test_DesvincularOQueNaoExisteNaoMudaAJanela(any_repository) -> None:
    any_repository.save(_record())

    assert any_repository.remove_link("file-1", "property", "prop-1", NOW + timedelta(hours=1)) is False
    assert any_repository.get_by_id("file-1").unlinked_at == NOW


def test_RemoverOrfaoApagaOConteudoEMarcaRemovido(any_repository) -> None:
    any_repository.save(_record())
    deleted: list[str] = []
    later = NOW + timedelta(hours=25)

    removed = any_repository.remove_orphan("file-1", NOW + timedelta(seconds=1), later, deleted.append)

    assert removed is True
    assert deleted == ["file-1"]
    saved = any_repository.get_by_id("file-1")
    assert saved.status is FileStatus.REMOVED
    assert saved.updated_at == later


@pytest.mark.parametrize("situacao", ["vinculado", "recente", "removido", "inexistente"])
def test_RemoverOrfaoConfereDeNovoAntesDeApagar(any_repository, situacao: str) -> None:
    # Ponto 3 da revisao: o que deixou de ser orfao depois da consulta nao e apagado.
    if situacao != "inexistente":
        any_repository.save(_record())
    if situacao == "vinculado":
        any_repository.add_link(_link())
    elif situacao == "recente":
        any_repository.save(replace(_record(), unlinked_at=NOW + timedelta(hours=2)))
    elif situacao == "removido":
        any_repository.save(replace(_record(), status=FileStatus.REMOVED))
    deleted: list[str] = []

    removed = any_repository.remove_orphan(
        "file-1", NOW + timedelta(seconds=1), NOW + timedelta(hours=25), deleted.append
    )

    assert removed is False
    assert deleted == []


def test_FalhaAoApagarOConteudoNaoMudaORegistro(any_repository) -> None:
    any_repository.save(_record())

    def fail(_: str) -> None:
        raise ConnectionError

    with pytest.raises(ConnectionError):
        any_repository.remove_orphan("file-1", NOW + timedelta(seconds=1), NOW, fail)

    assert any_repository.get_by_id("file-1").status is FileStatus.QUARANTINED
    # Depois da falha, o vinculo continua possivel: a transacao foi desfeita.
    assert any_repository.add_link(_link()) is True


def test_VincularDepoisDaRemocaoDoOrfaoERecusado(any_repository) -> None:
    any_repository.save(_record())
    any_repository.remove_orphan("file-1", NOW + timedelta(seconds=1), NOW, lambda _: None)

    assert any_repository.add_link(_link()) is False
    assert any_repository.has_links("file-1") is False


# Quarentena (TASK-ARQ-002): os dois repositorios listam e mudam igual.


def test_ListaQuemAguardaVerificacaoEQuemPassouDoPrazo(any_repository) -> None:
    waiting = _record("file-espera")
    scanned_old = _record("file-antigo").reprocessed_and_sent_to_scan(10, NOW)
    scanned_new = _record("file-novo").reprocessed_and_sent_to_scan(
        10, NOW + timedelta(minutes=10)
    )
    released = replace(_record("file-liberado"), status=FileStatus.RELEASED)
    for record in (waiting, scanned_old, scanned_new, released):
        any_repository.save(record)

    assert [r.file_id for r in any_repository.list_awaiting_verification()] == ["file-espera"]
    cutoff = NOW + timedelta(minutes=5)
    assert [r.file_id for r in any_repository.list_scan_expired(cutoff)] == ["file-antigo"]


def test_TransicaoParteDoRegistroAtualEGravaODecidido(any_repository) -> None:
    any_repository.save(_record())
    seen = []

    def decide(current: FileRecord) -> FileRecord:
        seen.append(current.status)
        return current.reprocessed_and_sent_to_scan(42, NOW)

    updated = any_repository.transition("file-1", decide)

    assert seen == [FileStatus.QUARANTINED]
    assert updated.scan_requested_at == NOW
    assert any_repository.get_by_id("file-1").scan_requested_at == NOW
    assert any_repository.get_by_id("file-1").size_bytes == 42


def test_TransicaoSemDecisaoOuComFalhaNaoMudaNada(any_repository) -> None:
    any_repository.save(_record())

    assert any_repository.transition("file-1", lambda current: None) is None
    assert any_repository.transition("file-inexistente", lambda current: current) is None

    def broken(current: FileRecord) -> FileRecord:
        raise ConnectionError("armazenamento indisponivel")

    with pytest.raises(ConnectionError):
        any_repository.transition("file-1", broken)
    assert any_repository.get_by_id("file-1").status is FileStatus.QUARANTINED


def _searchable(
    file_id: str,
    name: str | None = "fachada.jpg",
    *,
    minutes: int = 0,
    status: FileStatus = FileStatus.RELEASED,
    content_type: FileContentType = FileContentType.JPEG,
    purpose: FilePurpose = FilePurpose.GENERAL,
    uploaded_by_id: str = "user-1",
) -> FileRecord:
    record = FileRecord.create(
        file_id=file_id,
        data=NewFile(content_type=content_type, size_bytes=1000, purpose=purpose, name=name),
        uploaded_by_id=uploaded_by_id,
        now=NOW + timedelta(minutes=minutes),
    )
    return replace(record, status=status)


def _search(**overrides) -> FileSearch:
    values = {
        "status": FileStatus.RELEASED,
        "excluded_purposes": frozenset({FilePurpose.PROFILE_PHOTO}),
        "search_text": None,
        "content_type": None,
        "uploaded_by_id": None,
        "uploaded_from": None,
        "uploaded_to": None,
        "sort_by": FileSortBy.UPLOADED_AT,
        "descending": True,
        "offset": 0,
        "limit": 20,
    }
    values.update(overrides)
    return FileSearch(**values)


def _found(repository, **overrides) -> list[str]:
    return [record.file_id for record in repository.search(_search(**overrides)).items]


def test_BuscaSoDevolveASituacaoESemAsFinalidadesExcluidas(any_repository) -> None:
    any_repository.save(_searchable("liberado"))
    any_repository.save(_searchable("quarentena", status=FileStatus.QUARANTINED))
    any_repository.save(_searchable("removido", status=FileStatus.REMOVED))
    any_repository.save(_searchable("perfil", purpose=FilePurpose.PROFILE_PHOTO))

    assert _found(any_repository) == ["liberado"]


def test_BuscaPorTextoSemCaixaECuringasLiterais(any_repository) -> None:
    any_repository.save(_searchable("f-1", "Relatorio_100%.jpg"))
    any_repository.save(_searchable("f-2", "relatorio-1000.jpg"))
    any_repository.save(_searchable("f-3", None))

    # Mesmo instante de envio: o empate e desfeito pelo identificador, decrescente.
    assert _found(any_repository, search_text="RELATORIO") == ["f-2", "f-1"]
    assert _found(any_repository, search_text="_100%") == ["f-1"]
    assert _found(any_repository, search_text="o-1") == ["f-2"]


def test_FiltrosEPeriodoComInicioInclusivoEFimExclusivo(any_repository) -> None:
    any_repository.save(_searchable("f-0", minutes=0))
    any_repository.save(_searchable("f-1", minutes=10, content_type=FileContentType.PNG))
    any_repository.save(_searchable("f-2", minutes=20, uploaded_by_id="user-2"))
    any_repository.save(_searchable("f-3", minutes=30))

    assert _found(any_repository, content_type=FileContentType.PNG) == ["f-1"]
    assert _found(any_repository, uploaded_by_id="user-2") == ["f-2"]
    assert _found(
        any_repository,
        uploaded_from=NOW + timedelta(minutes=10),
        uploaded_to=NOW + timedelta(minutes=30),
    ) == ["f-2", "f-1"]


def test_OrdenacaoComEmpatePeloIdentificadorESemNomePorUltimo(any_repository) -> None:
    any_repository.save(_searchable("f-b", "beta.jpg"))
    any_repository.save(_searchable("f-sem", None))
    any_repository.save(_searchable("f-a2", "Alfa.jpg"))
    any_repository.save(_searchable("f-a1", "alfa.jpg"))

    assert _found(any_repository, sort_by=FileSortBy.NAME, descending=False) == [
        "f-a1",
        "f-a2",
        "f-b",
        "f-sem",
    ]
    assert _found(any_repository, sort_by=FileSortBy.NAME, descending=True) == [
        "f-b",
        "f-a2",
        "f-a1",
        "f-sem",
    ]
    # Mesmo instante de envio: o identificador desfaz o empate.
    assert _found(any_repository, descending=False) == ["f-a1", "f-a2", "f-b", "f-sem"]


def test_FatiaEOTotalDosQueAtendemAosFiltros(any_repository) -> None:
    for index in range(5):
        any_repository.save(_searchable(f"f-{index}", minutes=index))
    any_repository.save(_searchable("fora", status=FileStatus.QUARANTINED))

    page = any_repository.search(_search(offset=1, limit=2))

    assert [record.file_id for record in page.items] == ["f-3", "f-2"]
    assert page.total_items == 5


# SPEC-001: lote das URLs de leitura (R9) e quem enviou (R7).


def test_LoteDevolveOsEncontradosEOVinculoDoTipoPedido(any_repository) -> None:
    for file_id in ("perfil", "propriedade", "solto"):
        any_repository.save(_record(file_id))
    any_repository.add_link(FileLink("perfil", "userProfile", "user-1", NOW))
    any_repository.add_link(_link("propriedade"))

    batch = any_repository.get_batch(["solto", "perfil", "propriedade", "x"], "userProfile")

    assert {file_id: item.linked for file_id, item in batch.items()} == {
        "perfil": True,
        "propriedade": False,
        "solto": False,
    }
    assert batch["perfil"].record == any_repository.get_by_id("perfil")


def test_QuemEnviouUmaVezCadaDoMaisRecenteParaOMaisAntigo(any_repository) -> None:
    for file_id, user_id, minutes in (
        ("f-1", "ana", 0),
        ("f-2", "bia", 10),
        ("f-3", "ana", 20),
        ("f-4", "caio", 10),
    ):
        any_repository.save(_searchable(file_id, uploaded_by_id=user_id, minutes=minutes))
    any_repository.save(
        _searchable("f-5", uploaded_by_id="davi", status=FileStatus.QUARANTINED, minutes=30)
    )
    any_repository.save(
        _searchable("f-6", uploaded_by_id="eva", purpose=FilePurpose.PROFILE_PHOTO, minutes=30)
    )

    def page(offset: int, limit: int):
        return any_repository.list_uploaders(
            FileStatus.RELEASED, FilePurpose.GENERAL, offset, limit
        )

    # `bia` e `caio` empatam: decide o identificador.
    assert page(0, 10).user_ids == ("ana", "bia", "caio")
    assert page(1, 1).user_ids == ("bia",)
    assert page(1, 1).total_items == 3
