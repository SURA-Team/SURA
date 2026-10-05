"""Repositorio SQL de propriedades, exercitado em SQLite em memoria."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest
from sqlalchemy.pool import StaticPool

from org_api.application.errors import PropertyAlreadyExistsError
from org_api.domain.audit import AuditAction, AuditEvent
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.infrastructure.database import (
    Base,
    PropertyModel,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    PostgresAuditRepository,
    PostgresPropertyRepository,
    postgres_property_repository,
)

NOW = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)


def _repository() -> PostgresPropertyRepository:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return PostgresPropertyRepository(create_session_factory(engine))


def _property(
    property_id: str,
    name: str,
    document: str,
    status: PropertyStatus = PropertyStatus.ACTIVE,
) -> Property:
    return Property(
        property_id=property_id,
        data=PropertyData(
            name=name,
            document=document,
            type=PropertyType.HOTEL,
            status=status,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Rua A, 1",
            manager_id="user-10",
            email="contato@exemplo.com",
        ),
        created_at=NOW,
        updated_at=NOW,
    )


def test_PropertyModelMapeiaDominioParaModeloEModeloParaDominio() -> None:
    prop = _property("p-1", "Hotel A", "11111111000111")

    assert PropertyModel.create(prop).to_domain() == prop


def test_SaveEGetByIdPersistemAPropriedade() -> None:
    repository = _repository()
    prop = _property("p-1", "Hotel A", "11111111000111")

    repository.save(prop)

    assert repository.get_by_id("p-1") == prop
    assert repository.get_by_id("p-2") is None


def test_SaveDePropriedadeExistenteAtualizaOsDados() -> None:
    repository = _repository()
    prop = _property("p-1", "Hotel A", "11111111000111")
    repository.save(prop)

    updated = prop.with_data(replace(prop.data, city="Londrina"), updated_at=NOW)
    repository.save(updated)

    assert repository.get_by_id("p-1") == updated


def test_GetByDocumentEncontraPeloCnpj() -> None:
    repository = _repository()
    prop = _property("p-1", "Hotel A", "11111111000111")
    repository.save(prop)

    assert repository.get_by_document("11111111000111") == prop
    assert repository.get_by_document("22222222000122") is None


def test_SaveComCnpjRepetidoLancaPropertyAlreadyExists() -> None:
    repository = _repository()
    repository.save(_property("p-1", "Hotel A", "11111111000111"))

    with pytest.raises(PropertyAlreadyExistsError):
        repository.save(_property("p-2", "Hotel B", "11111111000111"))


def test_ListPageMostraInativasPorUltimoEOrdenaPorNome() -> None:
    repository = _repository()
    repository.save(_property("p-1", "Hotel C", "11111111000111"))
    repository.save(_property("p-2", "Hotel A", "22222222000122", PropertyStatus.INACTIVE))
    repository.save(_property("p-3", "hotel b", "33333333000133", PropertyStatus.IMPLEMENTATION))

    page = repository.list_page(offset=0, limit=2)

    assert [prop.property_id for prop in page.items] == ["p-3", "p-1"]
    assert page.total_items == 3


def test_ListSelectableOmiteInativas() -> None:
    repository = _repository()
    repository.save(_property("p-1", "Hotel A", "11111111000111"))
    repository.save(_property("p-2", "Hotel B", "22222222000122", PropertyStatus.INACTIVE))

    assert [prop.property_id for prop in repository.list_selectable()] == ["p-1"]


def _repository_and_audit() -> tuple[PostgresPropertyRepository, PostgresAuditRepository]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)
    return PostgresPropertyRepository(session_factory), PostgresAuditRepository(session_factory)


def _audit_event(event_id: str, resource_id: str) -> AuditEvent:
    return AuditEvent(
        event_id=event_id,
        action=AuditAction.PROPERTY_CREATED,
        resource_type="property",
        resource_id=resource_id,
        user_id="user-1",
        correlation_id="corr-1",
        created_at=NOW,
    )


def test_SaveGravaAPropriedadeEOEventoDeAuditoriaJuntos() -> None:
    repository, audit = _repository_and_audit()
    prop = _property("p-1", "Hotel A", "11111111000111")

    repository.save(prop, _audit_event("audit-1", "p-1"))

    assert repository.get_by_id("p-1") == prop
    assert [event.event_id for event in audit.list_events()] == ["audit-1"]


def test_FalhaAoGravarAAuditoriaDesfazAGravacaoDaPropriedade(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository, audit = _repository_and_audit()

    def falhar(event: AuditEvent) -> object:
        raise RuntimeError("falha simulada na gravacao da auditoria")

    monkeypatch.setattr(postgres_property_repository, "safe_audit_event_model", falhar)

    with pytest.raises(RuntimeError):
        repository.save(
            _property("p-1", "Hotel A", "11111111000111"),
            _audit_event("audit-1", "p-1"),
        )

    assert repository.get_by_id("p-1") is None
    assert audit.list_events() == []
