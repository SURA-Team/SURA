"""Conferencia do `managerId` em `listPropertyManagerCandidates` no cadastro, na edicao e
na reativacao da propriedade (TASK-ORG-023)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

import pytest
from property_fixtures import (
    ADMIN,
    ServiceContext,
    build_context,
    inactivate_current,
    property_data,
    property_update,
)

from org_api.application.errors import (
    DependencyUnavailableError,
    PropertyManagerNotEligibleError,
)
from org_api.application.ports.property_manager_directory import (
    PropertyManager,
    PropertyManagerDirectoryUnavailableError,
)
from org_api.application.property_service import MANAGER_CANDIDATES_LIMIT
from org_api.domain.audit import AuditAction
from org_api.domain.property import PropertyNotInactiveError


@dataclass
class FakeManagerCandidates:
    candidate_ids: list[str] = field(default_factory=lambda: ["user-10", "user-20"])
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
        return tuple(PropertyManager(id=item, name=item) for item in self.candidate_ids[:limit])


@pytest.fixture
def managers() -> FakeManagerCandidates:
    return FakeManagerCandidates()


@pytest.fixture
def mctx(managers: FakeManagerCandidates) -> ServiceContext:
    return build_context(manager_directory=managers)


def _created(mctx: ServiceContext, manager_id: str = "user-10") -> str:
    return mctx.service.create(ADMIN, property_data(manager_id=manager_id)).property.property_id


def _update(mctx: ServiceContext, property_id: str, manager_id: str | None):
    current = mctx.repository.get_by_id(property_id)
    assert current is not None
    return mctx.service.update(
        ADMIN,
        property_id,
        property_update(manager_id=manager_id),
        expected_version=current.version,
    )


def _activate(mctx: ServiceContext, property_id: str, manager_id: str):
    current = mctx.repository.get_by_id(property_id)
    assert current is not None
    return mctx.service.activate(
        ADMIN, property_id, manager_id=manager_id, expected_version=current.version
    )


def test_CadastroComCandidatoConsultaAListaSemQueryComOLimiteMaximo(
    mctx: ServiceContext, managers: FakeManagerCandidates
) -> None:
    _created(mctx)

    assert managers.calls == [(None, MANAGER_CANDIDATES_LIMIT)]


def test_CadastroComQuemNaoECandidatoERecusadoSemGravar(mctx: ServiceContext) -> None:
    with pytest.raises(PropertyManagerNotEligibleError):
        _created(mctx, "user-99")

    assert mctx.repository.list_selectable() == ()
    assert mctx.audit.list_events() == []


def test_CadastroComUsuariosForaDoArEImpedido(
    mctx: ServiceContext, managers: FakeManagerCandidates
) -> None:
    managers.available = False

    with pytest.raises(DependencyUnavailableError):
        _created(mctx)

    assert mctx.repository.list_selectable() == ()


def test_ListaCheiaSemOManagerIdNaoEConclusivaEImpedeAEscrita(
    mctx: ServiceContext, managers: FakeManagerCandidates
) -> None:
    managers.candidate_ids = [f"user-{index}" for index in range(100, 100 + MANAGER_CANDIDATES_LIMIT)]

    with pytest.raises(DependencyUnavailableError):
        _created(mctx, "user-10")


def test_EdicaoQueTrocaOResponsavelConfereONovo(
    mctx: ServiceContext, managers: FakeManagerCandidates
) -> None:
    property_id = _created(mctx)

    view = _update(mctx, property_id, "user-20")

    assert view.property.data.manager_id == "user-20"
    assert len(managers.calls) == 2


def test_EdicaoQueTrocaParaQuemNaoECandidatoERecusada(mctx: ServiceContext) -> None:
    property_id = _created(mctx)

    with pytest.raises(PropertyManagerNotEligibleError):
        _update(mctx, property_id, "user-99")

    stored = mctx.repository.get_by_id(property_id)
    assert stored is not None
    assert (stored.data.manager_id, stored.version) == ("user-10", 1)


def test_EdicaoQueMantemOResponsavelNaoDependeDeUsuarios(
    mctx: ServiceContext, managers: FakeManagerCandidates
) -> None:
    property_id = _created(mctx)
    managers.available = False

    view = _update(mctx, property_id, "user-10")

    # A escrita nao confere o responsavel mantido; so o `managerName` da resposta
    # consulta a lista e, sem resposta, fica ausente (TASK-ORG-056).
    assert view.property.version == 2
    assert view.manager_name is None


def test_EscritaReaproveitaAListaDaConferenciaParaOManagerName(
    mctx: ServiceContext, managers: FakeManagerCandidates
) -> None:
    view = mctx.service.create(ADMIN, property_data(manager_id="user-20"))

    assert view.manager_name == "user-20"
    assert len(managers.calls) == 1


def test_ReativacaoComQuemNaoECandidatoERecusadaSemAlterar(mctx: ServiceContext) -> None:
    property_id = _created(mctx)
    inactivate_current(mctx, ADMIN, property_id)

    with pytest.raises(PropertyManagerNotEligibleError):
        _activate(mctx, property_id, "user-99")

    stored = mctx.repository.get_by_id(property_id)
    assert stored is not None
    assert stored.is_inactive is True
    assert mctx.audit.list_events()[-1].action is AuditAction.PROPERTY_INACTIVATED


def test_ReativacaoComUsuariosForaDoArEImpedida(
    mctx: ServiceContext, managers: FakeManagerCandidates
) -> None:
    property_id = _created(mctx)
    inactivate_current(mctx, ADMIN, property_id)
    managers.available = False

    with pytest.raises(DependencyUnavailableError):
        _activate(mctx, property_id, "user-20")

    stored = mctx.repository.get_by_id(property_id)
    assert stored is not None
    assert stored.is_inactive is True


def test_ReativacaoDePropriedadeAtivaRecusaAntesDeConsultarUsuarios(
    mctx: ServiceContext, managers: FakeManagerCandidates
) -> None:
    property_id = _created(mctx)

    with pytest.raises(PropertyNotInactiveError):
        _activate(mctx, property_id, "user-20")

    assert len(managers.calls) == 1


def test_CadastroConfereSemPropertyIdEEdicaoEReativacaoComOId(
    mctx: ServiceContext, managers: FakeManagerCandidates
) -> None:
    # SPEC-020, D7; DEC-016, q4: na propriedade nova, so os candidatos sem escopo.
    property_id = _created(mctx)
    _update(mctx, property_id, "user-20")
    mctx.service.inactivate(
        ADMIN, property_id, expected_version=mctx.repository.get_by_id(property_id).version
    )
    _activate(mctx, property_id, "user-10")

    assert managers.property_ids[0] is None
    assert managers.property_ids[1:] == [property_id] * (len(managers.property_ids) - 1)
