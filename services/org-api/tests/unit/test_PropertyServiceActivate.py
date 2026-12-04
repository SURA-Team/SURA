"""Reativacao de propriedade no caso de uso (`activateProperty`, TASK-ORG-023, ADR-017).

Com a SPEC-013 (T035), a reativacao recebe a lista de responsaveis, com as regras e as
recusas do cadastro (cenarios 3.1 a 3.3; `RN-ORG-21`, `RN-ORG-31` e `RN-ORG-40`).
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from property_fixtures import (
    ADMIN,
    C1,
    C2,
    C3,
    FIXED_NOW,
    NC,
    FakeUserLookup,
    ServiceContext,
    build_context,
    inactivate_current,
    managers_of,
    principal_with,
    property_data,
)

from org_api.application.errors import (
    DependencyUnavailableError,
    PermissionDeniedError,
    PreconditionFailedError,
    PreconditionRequiredError,
    PropertyNotFoundError,
)
from org_api.domain.audit import AuditAction
from org_api.domain.permissions import (
    PROPERTIES_CREATE,
    PROPERTIES_READ,
    PROPERTIES_UPDATE,
)
from org_api.domain.property import (
    Property,
    PropertyNotInactiveError,
    PropertyStatus,
)
from org_api.domain.property_managers import (
    PropertyManagerAssignment,
    PropertyManagersInvalidError,
)


@pytest.fixture
def users() -> FakeUserLookup:
    return FakeUserLookup()


@pytest.fixture
def lctx(users: FakeUserLookup) -> ServiceContext:
    return build_context(user_lookup=users)


def _inactive_property(ctx: ServiceContext, **overrides: object) -> str:
    """Cria e inativa uma propriedade; ela fica na versao 2."""

    property_id = ctx.service.create(ADMIN, property_data(**overrides)).property.property_id
    inactivate_current(ctx, ADMIN, property_id)
    return property_id


def _activate(ctx: ServiceContext, property_id: str, version: int | None = 2, **kwargs: object):
    return ctx.service.activate(
        kwargs.pop("principal", ADMIN),  # type: ignore[arg-type]
        property_id,
        managers=kwargs.pop("managers", managers_of(C2)),  # type: ignore[arg-type]
        expected_version=version,
        **kwargs,  # type: ignore[arg-type]
    )


def _ids(prop: Property) -> list[tuple[str, bool]]:
    return [(manager.user_id, manager.primary) for manager in prop.data.managers]


def test_DominioReativaComoAtivaComOsNovosResponsaveis() -> None:
    later = datetime(2026, 10, 23, 9, 0, tzinfo=UTC)
    inactive = Property(
        property_id="property-1",
        code="PRO-0001",
        data=property_data(status=PropertyStatus.INACTIVE, managers=()),
        created_at=FIXED_NOW,
        updated_at=FIXED_NOW,
        version=2,
    )
    managers = (PropertyManagerAssignment(C2, primary=True, started_at=later),)

    active = inactive.activate(managers, updated_at=later)

    assert (active.status, active.data.managers) == (PropertyStatus.ACTIVE, managers)
    assert (active.version, active.updated_at, active.code) == (3, later, "PRO-0001")


@pytest.mark.parametrize("status", [PropertyStatus.ACTIVE, PropertyStatus.IMPLEMENTATION])
def test_DominioRecusaReativarPropriedadeQueNaoEstaInativa(status: PropertyStatus) -> None:
    prop = Property(
        property_id="property-1",
        code="PRO-0001",
        data=property_data(status=status),
        created_at=FIXED_NOW,
        updated_at=FIXED_NOW,
    )

    with pytest.raises(PropertyNotInactiveError):
        prop.activate(managers_of(C2))


@pytest.mark.parametrize("status", [PropertyStatus.ACTIVE, PropertyStatus.IMPLEMENTATION])
def test_ActivateVoltaSempreComoAtivaGravaEAudita(
    ctx: ServiceContext, status: PropertyStatus
) -> None:
    # A propriedade inativada a partir de `implementation` tambem volta como `active`.
    property_id = _inactive_property(ctx, status=status)

    view = _activate(ctx, property_id, correlation_id="corr-7")

    assert view.property.status is PropertyStatus.ACTIVE
    assert _ids(view.property) == [(C2, True)]
    assert view.property.version == 3
    assert ctx.repository.get_by_id(property_id) == view.property
    [event] = [e for e in ctx.audit.list_events() if e.action is AuditAction.PROPERTY_ACTIVATED]
    assert (event.resource_type, event.resource_id) == ("property", property_id)
    assert (event.user_id, event.correlation_id, event.created_at) == (
        "user-1",
        "corr-7",
        FIXED_NOW,
    )


def test_Cenario3_1_ReativaComDoisResponsaveisEUmPrincipal(
    lctx: ServiceContext, users: FakeUserLookup
) -> None:
    property_id = _inactive_property(lctx)
    users.calls.clear()

    view = _activate(lctx, property_id, managers=managers_of(C2, C3, primary=C3))

    assert view.property.status is PropertyStatus.ACTIVE
    assert _ids(view.property) == [(C3, True), (C2, False)]
    # Todos conferidos numa so chamada, com o `propertyId` (SPEC-020); os nomes da
    # resposta reaproveitam a consulta.
    assert users.calls == [((C2, C3), property_id)]
    assert view.manager_names == {C2: f"Nome {C2}", C3: f"Nome {C3}"}


def test_ActivateRegistraATrocaDeResponsaveisNaAuditoria(ctx: ServiceContext) -> None:
    property_id = _inactive_property(ctx)

    _activate(ctx, property_id, managers=managers_of(C2, C3))

    event = ctx.audit.list_events()[-1]
    assert event.action is AuditAction.PROPERTY_MANAGERS_CHANGED
    assert event.metadata == {
        "origin": "activate",
        "previousManagers": [],
        "managers": [{"userId": C2, "primary": True}, {"userId": C3, "primary": False}],
    }


def test_ActivateNaoRestauraOResponsavelAnterior(ctx: ServiceContext) -> None:
    property_id = _inactive_property(ctx, managers=managers_of(C1))

    view = _activate(ctx, property_id, managers=managers_of(C3))

    assert _ids(view.property) == [(C3, True)]
    stored = ctx.repository.get_by_id(property_id)
    assert stored is not None
    assert _ids(stored) == [(C3, True)]


@pytest.mark.parametrize(
    ("managers", "field"),
    [
        ((), "managers"),
        (managers_of(C2, NC), "managers[1].id"),
        (managers_of(C2, C3, primary="ninguem"), "managers"),
    ],
    ids=["sem-responsaveis", "nao-candidato", "sem-principal"],
)
def test_Cenario3_2_ReativacaoRecusadaContinuaInativa(
    lctx: ServiceContext, managers: tuple[PropertyManagerAssignment, ...], field: str
) -> None:
    property_id = _inactive_property(lctx)

    with pytest.raises(PropertyManagersInvalidError) as exc:
        _activate(lctx, property_id, managers=managers)

    assert exc.value.field == field
    stored = lctx.repository.get_by_id(property_id)
    assert stored is not None
    assert (stored.is_inactive, stored.version, stored.data.managers) == (True, 2, ())


def test_ReativacaoComUsuariosForaDoArEImpedida(
    lctx: ServiceContext, users: FakeUserLookup
) -> None:
    property_id = _inactive_property(lctx)
    users.available = False

    with pytest.raises(DependencyUnavailableError):
        _activate(lctx, property_id)

    stored = lctx.repository.get_by_id(property_id)
    assert stored is not None
    assert stored.is_inactive is True


def test_ActivatePreservaOsDemaisDados(ctx: ServiceContext) -> None:
    property_id = _inactive_property(ctx)
    before = ctx.repository.get_by_id(property_id)
    assert before is not None

    view = _activate(ctx, property_id)

    assert view.property.data.name == before.data.name
    assert view.property.data.document == before.data.document
    assert view.property.data.type is before.data.type
    assert view.property.code == before.code


@pytest.mark.parametrize("status", [PropertyStatus.ACTIVE, PropertyStatus.IMPLEMENTATION])
def test_Cenario3_3_ActivateDePropriedadeNaoInativaLancaNotInactiveSemAlterar(
    lctx: ServiceContext, users: FakeUserLookup, status: PropertyStatus
) -> None:
    property_id = lctx.service.create(ADMIN, property_data(status=status)).property.property_id
    users.calls.clear()

    with pytest.raises(PropertyNotInactiveError):
        _activate(lctx, property_id, version=1)

    stored = lctx.repository.get_by_id(property_id)
    assert stored is not None
    assert (stored.status, stored.version, _ids(stored)) == (status, 1, [(C1, True)])
    assert lctx.audit.list_events()[-1].action is AuditAction.PROPERTY_CREATED
    # Recusa antes de consultar o Servico de Usuarios.
    assert users.calls == []


def test_ActivateExigePermissaoDeEdicao(ctx: ServiceContext) -> None:
    property_id = _inactive_property(ctx)

    with pytest.raises(PermissionDeniedError) as error:
        _activate(ctx, property_id, principal=principal_with(PROPERTIES_READ, PROPERTIES_CREATE))

    assert error.value.required_permission == PROPERTIES_UPDATE
    stored = ctx.repository.get_by_id(property_id)
    assert stored is not None
    assert stored.is_inactive is True


def test_ActivateDePropriedadeInexistenteLancaNotFound(ctx: ServiceContext) -> None:
    with pytest.raises(PropertyNotFoundError):
        _activate(ctx, "property-x", version=1)


def test_ActivateSemIfMatchOuComVersaoDesatualizada(ctx: ServiceContext) -> None:
    property_id = _inactive_property(ctx)

    with pytest.raises(PreconditionRequiredError):
        _activate(ctx, property_id, version=None)

    with pytest.raises(PreconditionFailedError):
        _activate(ctx, property_id, version=1)

    stored = ctx.repository.get_by_id(property_id)
    assert stored is not None
    assert (stored.is_inactive, stored.version) == (True, 2)


def test_PropertyReativadaVoltaAListagemPadrao(ctx: ServiceContext) -> None:
    property_id = _inactive_property(ctx)

    _activate(ctx, property_id)

    result = ctx.service.list(ADMIN, page=1, page_size=10)
    assert [view.property.property_id for view in result.items] == [property_id]
