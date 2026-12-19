"""Inspetor da retirada de setor do tipo pelo Servico de Usuarios (TASK-USER-012, ADR-017)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from itertools import count

import pytest

from org_api.application.ports.property_type_sector_inspector import (
    BlockedSector,
    BlockingProperty,
    SectorRemovalLinks,
)
from org_api.application.ports.sector_catalog import SectorRef
from org_api.application.ports.sector_link_counter import (
    SectorLinkCount,
    SectorLinkCountUnavailableError,
)
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.infrastructure.clients import UsersApiPropertyTypeSectorInspector
from org_api.infrastructure.repositories import (
    InMemoryPropertyRepository,
    InMemorySectorCatalog,
)

NOW = datetime(2026, 10, 22, tzinfo=UTC)
_DOCUMENTS = count(1)


def _property(
    property_id: str,
    name: str,
    property_type: PropertyType = PropertyType.HOTEL,
    status: PropertyStatus = PropertyStatus.ACTIVE,
) -> Property:
    return Property(
        property_id=property_id,
        code=f"PRO-{property_id}",
        data=PropertyData(
            name=name,
            document=f"1111111100{next(_DOCUMENTS):04d}",
            type=property_type,
            status=status,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Rua A, 1",
        ),
        created_at=NOW,
        updated_at=NOW,
    )


@dataclass
class FakeCounter:
    counts: dict[tuple[str, str], SectorLinkCount] = field(default_factory=dict)
    calls: list[tuple[tuple[str, ...], tuple[str, ...]]] = field(default_factory=list)
    unavailable: bool = False

    def count(self, sector_ids: Sequence[str], property_ids: Sequence[str]):  # type: ignore[no-untyped-def]
        self.calls.append((tuple(sector_ids), tuple(property_ids)))
        if self.unavailable:
            raise SectorLinkCountUnavailableError
        return {
            (s, p): self.counts.get((s, p), SectorLinkCount(0, 0))
            for s in sector_ids
            for p in property_ids
        }


def _inspector(counter: FakeCounter, *properties: Property) -> UsersApiPropertyTypeSectorInspector:
    return UsersApiPropertyTypeSectorInspector(
        properties=InMemoryPropertyRepository(list(properties)),
        sector_catalog=InMemorySectorCatalog(
            [SectorRef("s-rec", "Recepção"), SectorRef("s-kit", "Cozinha", active=False)]
        ),
        counter=counter,
    )


def test_InformaOsSetoresComUsuariosAsPropriedadesQueBloqueiamEOTotalDeConvites() -> None:
    """SPEC-010, cenario 1.5: so os usuarios bloqueiam; o total soma todos os convites."""

    counter = FakeCounter(
        {
            ("s-rec", "p-1"): SectorLinkCount(0, 4),
            ("s-rec", "p-2"): SectorLinkCount(12, 1),
            ("s-kit", "p-1"): SectorLinkCount(3, 0),
            ("s-livre", "p-1"): SectorLinkCount(0, 2),
        }
    )
    inspector = _inspector(counter, _property("p-1", "Hotel B"), _property("p-2", "Hotel A"))

    links = inspector.inspect_removal(PropertyType.HOTEL, ["s-rec", "s-kit", "s-livre"])

    assert links == SectorRemovalLinks(
        blocked=(
            BlockedSector("s-rec", "Recepção", (BlockingProperty("p-2", "Hotel A", 12, 1),)),
            # Setor inativo ainda tem nome; o bloqueio vale para ele tambem.
            BlockedSector("s-kit", "Cozinha", (BlockingProperty("p-1", "Hotel B", 3, 0),)),
        ),
        pending_invitations_count=7,
        # Alcance do cancelamento: todas as propriedades do tipo (SPEC-010, D3).
        property_ids=("p-2", "p-1"),
    )


def test_SoConvitesNaoBloqueiamARetirada() -> None:
    """SPEC-010, cenario 1.5 (ADR-052)."""

    counter = FakeCounter({("s-rec", "p-1"): SectorLinkCount(0, 2)})

    links = _inspector(counter, _property("p-1", "Hotel A")).inspect_removal(
        PropertyType.HOTEL, ["s-rec"]
    )

    assert links == SectorRemovalLinks(
        blocked=(), pending_invitations_count=2, property_ids=("p-1",)
    )


def test_ConsultaSoAsPropriedadesDoTipoInclusiveAsInativas() -> None:
    counter = FakeCounter()
    inspector = _inspector(
        counter,
        _property("p-1", "Hotel A"),
        _property("p-old", "Hotel Antigo", status=PropertyStatus.INACTIVE),
        _property("sede", "Sede", PropertyType.HEADQUARTERS),
    )

    links = inspector.inspect_removal(PropertyType.HOTEL, ["s-rec"])

    assert links == SectorRemovalLinks(property_ids=("p-1", "p-old"))
    assert counter.calls == [(("s-rec",), ("p-1", "p-old"))]


def test_TipoSemPropriedadesNaoConsultaOServico() -> None:
    counter = FakeCounter(unavailable=True)
    inspector = _inspector(counter, _property("sede", "Sede", PropertyType.HEADQUARTERS))

    assert inspector.inspect_removal(PropertyType.HOTEL, ["s-rec"]) == SectorRemovalLinks()
    assert counter.calls == []


def test_ServicoIndisponivelPropagaOErro() -> None:
    inspector = _inspector(FakeCounter(unavailable=True), _property("p-1", "Hotel A"))

    with pytest.raises(SectorLinkCountUnavailableError):
        inspector.inspect_removal(PropertyType.HOTEL, ["s-rec"])
