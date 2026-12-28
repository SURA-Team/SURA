"""`collaboratorsCount` do setor pelo `countSectorUserLinks` (TASK-ORG-026, HLD 5.4).

Usa o cliente real do Servico de Usuarios com o transporte HTTP simulado: soma os
`linkedUsersCount` do setor em todas as propriedades, sem contar convites pendentes, e
aplica a retentativa e o circuit breaker do cliente.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from users_api_sector_stub import UsersApiSectorStub

from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.sector_collaborator_counter import (
    SectorCollaboratorCountUnavailableError,
)
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.infrastructure.clients import UsersApiSectorCollaboratorCounter
from org_api.infrastructure.repositories import InMemoryPropertyRepository

NOW = datetime(2026, 10, 22, tzinfo=UTC)


def _property(
    repository: InMemoryPropertyRepository,
    property_id: str,
    property_type: PropertyType,
    status: PropertyStatus = PropertyStatus.ACTIVE,
) -> None:
    repository.save(
        Property(
            property_id=property_id,
            code=f"PRO-{property_id}",
            data=PropertyData(
                name=f"Propriedade {property_id}",
                document=f"1111111100{len(repository.list_by_type(property_type)):04d}",
                type=property_type,
                status=status,
                state_code="PR",
                city="Curitiba",
                zip_code="80000100",
                address_line="Rua A, 1",
            ),
            created_at=NOW,
            updated_at=NOW,
        ), NO_HISTORY
    )


def _counter(
    stub: UsersApiSectorStub, repository: InMemoryPropertyRepository
) -> UsersApiSectorCollaboratorCounter:
    return UsersApiSectorCollaboratorCounter(
        properties=repository,
        counter=stub.client().sector_counter_for_request("token-usuario", "corr-1"),
    )


def test_SomaOsVinculosDoSetorEmTodasAsPropriedadesSemContarConvites() -> None:
    repository = InMemoryPropertyRepository()
    _property(repository, "hotel-1", PropertyType.HOTEL)
    _property(repository, "hotel-2", PropertyType.HOTEL, PropertyStatus.INACTIVE)
    _property(repository, "sede-1", PropertyType.HEADQUARTERS)
    stub = UsersApiSectorStub()
    stub.counts = {
        ("s-recepcao", "hotel-1"): (10, 4),
        ("s-recepcao", "hotel-2"): (1, 0),
        ("s-recepcao", "sede-1"): (2, 0),
        ("s-cozinha", "hotel-1"): (0, 3),
    }

    counts = _counter(stub, repository).count_by_sector(["s-recepcao", "s-cozinha", "s-vazio"])

    assert counts == {"s-recepcao": 13, "s-cozinha": 0, "s-vazio": 0}
    assert len(stub.requests) == 1
    request = stub.requests[0]
    assert request.headers["Authorization"] == "Bearer token-usuario"
    assert request.headers["X-Correlation-ID"] == "corr-1"
    assert sorted(request.url.params.get_list("propertyId")) == ["hotel-1", "hotel-2", "sede-1"]


def test_SemPropriedadesNaoConsultaOServicoEContaZero() -> None:
    stub = UsersApiSectorStub()

    counts = _counter(stub, InMemoryPropertyRepository()).count_by_sector(["s-1"])

    assert counts == {"s-1": 0}
    assert stub.requests == []


def test_SemSetorNaoConsultaOServico() -> None:
    repository = InMemoryPropertyRepository()
    _property(repository, "hotel-1", PropertyType.HOTEL)
    stub = UsersApiSectorStub()

    assert _counter(stub, repository).count_by_sector([]) == {}
    assert stub.requests == []


def test_MaisDeCemSetoresViramVariasChamadas() -> None:
    repository = InMemoryPropertyRepository()
    _property(repository, "hotel-1", PropertyType.HOTEL)
    stub = UsersApiSectorStub()
    sector_ids = [f"s-{index}" for index in range(150)]

    counts = _counter(stub, repository).count_by_sector(sector_ids)

    assert len(counts) == 150
    assert [len(request.url.params.get_list("sectorId")) for request in stub.requests] == [100, 50]


def test_ServicoForaDoArFicaIndisponivelEAbreOCircuito() -> None:
    repository = InMemoryPropertyRepository()
    _property(repository, "hotel-1", PropertyType.HOTEL)
    stub = UsersApiSectorStub()
    stub.down = True
    counter = _counter(stub, repository)

    for _ in range(2):
        with pytest.raises(SectorCollaboratorCountUnavailableError):
            counter.count_by_sector(["s-1"])
    # Uma tentativa e uma retentativa por chamada; depois de duas falhas, o circuito abre.
    assert len(stub.requests) == 4

    with pytest.raises(SectorCollaboratorCountUnavailableError):
        counter.count_by_sector(["s-1"])
    assert len(stub.requests) == 4
