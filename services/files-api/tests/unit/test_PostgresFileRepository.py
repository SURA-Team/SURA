"""Repositorio SQL de arquivos, exercitado em SQLite em memoria."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.pool import StaticPool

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


def _record(file_id: str = "file-1", name: str | None = "fachada.jpg") -> FileRecord:
    return FileRecord.create(
        file_id=file_id,
        data=NewFile(
            content_type=FileContentType.JPEG,
            size_bytes=10_485_760,
            purpose=FilePurpose.GENERAL,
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

    repository.save(record.converted_to_jpeg(123_456, later).unlinked(later))

    saved = repository.get_by_id("file-1")
    assert saved.content_type is FileContentType.JPEG
    assert saved.size_bytes == 123_456
    assert saved.unlinked_at == later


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
            stale.converted_to_jpeg(123_456, converted_at),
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
