"""Opcoes do formulario e busca de responsaveis de propriedade (TASK-ORG-020)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

import pytest
from users_api_official_link_stub import OfficialLinkStub

from org_api.application.errors import DependencyUnavailableError, PermissionDeniedError
from org_api.application.ports.official_link import OfficialLink
from org_api.application.ports.property_manager_directory import (
    PropertyManager,
    PropertyManagerDirectoryUnavailableError,
)
from org_api.application.property_form_service import PropertyFormService
from org_api.domain.brazilian_states import list_states
from org_api.domain.permissions import (
    PROPERTIES_READ,
    PROPERTIES_UPDATE,
    GrantedPermission,
    Principal,
)
from org_api.domain.property_form_options import SelectOption, property_form_options

READER = Principal(user_id="u-1", permissions=(GrantedPermission(PROPERTIES_READ),))
SCOPED_READER = Principal(
    user_id="u-2", permissions=(GrantedPermission(PROPERTIES_READ, scope="property"),)
)
WITHOUT_READ = Principal(user_id="u-3", permissions=(GrantedPermission(PROPERTIES_UPDATE),))
LINK_P1 = OfficialLink("property-1", "sector-reception", "jt-1")


@dataclass
class FakeDirectory:
    managers: tuple[PropertyManager, ...] = ()
    available: bool = True
    calls: list[tuple[str | None, int]] = field(default_factory=list)
    # `propertyId` de cada busca (SPEC-020, D7).
    property_ids: list[str | None] = field(default_factory=list)

    def search(
        self, query: str | None, limit: int, property_id: str | None = None
    ) -> Sequence[PropertyManager]:
        self.calls.append((query, limit))
        self.property_ids.append(property_id)
        if not self.available:
            raise PropertyManagerDirectoryUnavailableError
        return list(self.managers)


def test_OpcoesTrazemOsTiposDoContrato() -> None:
    assert property_form_options().types == (
        SelectOption("Hotel", "hotel"),
        SelectOption("Sede", "headquarters"),
    )


def test_OpcoesTrazemSoAsSituacoesAceitasNoCadastro() -> None:
    assert property_form_options().statuses == (
        SelectOption("Ativa", "active"),
        SelectOption("Em implantação", "implementation"),
    )


def test_OpcoesTrazemAs27UfsComSiglaNoValorERotuloComNome() -> None:
    states = property_form_options().states

    assert len(states) == 27
    assert [state.value for state in states] == [state.code for state in list_states()]
    assert SelectOption("PR — Paraná", "PR") in states


def test_FormOptionsNaoConsultaOServicoDeUsuarios() -> None:
    directory = FakeDirectory()

    options = PropertyFormService(directory).form_options(READER)

    assert options == property_form_options()
    assert directory.calls == []


def test_FormOptionsSemLeituraRecusa() -> None:
    with pytest.raises(PermissionDeniedError) as error:
        PropertyFormService(FakeDirectory()).form_options(WITHOUT_READ)

    assert error.value.required_permission == PROPERTIES_READ


def test_FormOptionsComEscopoESemVinculoRecusa() -> None:
    # DEC-016, q5: as opcoes nao apontam para propriedade; sem vinculo, 403 (FR-011).
    with pytest.raises(PermissionDeniedError):
        PropertyFormService(FakeDirectory(), OfficialLinkStub()).form_options(SCOPED_READER)


def test_FormOptionsComEscopoEVinculoDevolveAsOpcoes() -> None:
    service = PropertyFormService(FakeDirectory(), OfficialLinkStub(links={"u-2": LINK_P1}))

    assert service.form_options(SCOPED_READER) == property_form_options()


def test_ListManagersComEscopoSemPropertyIdSegueSemPropriedade() -> None:
    # Cadastro de propriedade nova: so os candidatos sem escopo (DEC-016, q5).
    directory = FakeDirectory()
    service = PropertyFormService(directory, OfficialLinkStub(links={"u-2": LINK_P1}))

    service.list_managers(SCOPED_READER, query=None, limit=8)

    assert directory.property_ids == [None]


def test_ListManagersComEscopoSoNaPropriaPropriedade() -> None:
    directory = FakeDirectory()
    service = PropertyFormService(directory, OfficialLinkStub(links={"u-2": LINK_P1}))

    service.list_managers(SCOPED_READER, query=None, limit=8, property_id="property-1")
    with pytest.raises(PermissionDeniedError):
        service.list_managers(SCOPED_READER, query=None, limit=8, property_id="property-2")

    assert directory.property_ids == ["property-1"]


def test_ListManagersRepassaQueryELimitEDevolveNaMesmaOrdem() -> None:
    managers = (PropertyManager("user-2", "Bruno"), PropertyManager("user-1", "Ana"))
    directory = FakeDirectory(managers=managers)

    result = PropertyFormService(directory).list_managers(READER, query="a", limit=3)

    assert result == managers
    assert directory.calls == [("a", 3)]


def test_ListManagersSemLeituraRecusaSemConsultarOServico() -> None:
    directory = FakeDirectory()

    with pytest.raises(PermissionDeniedError):
        PropertyFormService(directory).list_managers(WITHOUT_READ, query=None, limit=8)

    assert directory.calls == []


def test_ListManagersComServicoIndisponivelViraDependenciaIndisponivel() -> None:
    with pytest.raises(DependencyUnavailableError):
        PropertyFormService(FakeDirectory(available=False)).list_managers(
            READER, query=None, limit=8
        )
