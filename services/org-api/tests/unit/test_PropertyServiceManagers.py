"""Cadastro, consulta e lista com varios responsaveis no caso de uso (SPEC-013, T018).

Cenarios 1.1 a 1.5 da historia 1, FR-011 e a borda "sem nome na leitura" da tabela de
casos (contracts/casos-de-teste-dos-responsaveis.md).
"""

from __future__ import annotations

import pytest
from property_fixtures import (
    ADMIN,
    C1,
    C2,
    FIXED_NOW,
    NC,
    P2_MANAGERS,
    FakeUserLookup,
    ServiceContext,
    build_context,
    managers_of,
    property_data,
)

from org_api.application.errors import DependencyUnavailableError
from org_api.domain.audit import AuditAction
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


def _roles(managers: tuple[PropertyManagerAssignment, ...]) -> list[tuple[str, bool]]:
    return [(manager.user_id, manager.primary) for manager in managers]


def _create_refused(ctx: ServiceContext, managers: tuple[PropertyManagerAssignment, ...]) -> str:
    with pytest.raises(PropertyManagersInvalidError) as exc:
        ctx.service.create(ADMIN, property_data(managers=managers))

    assert ctx.repository.list_selectable() == ()
    assert ctx.audit.list_events() == []
    return exc.value.field


def test_Cenario1_1_CadastroComDoisResponsaveisEUmPrincipal(
    lctx: ServiceContext, users: FakeUserLookup
) -> None:
    view = lctx.service.create(ADMIN, property_data(managers=managers_of(C2, C1, primary=C1)))

    assert _roles(view.property.data.managers) == [(C1, True), (C2, False)]
    assert all(manager.started_at == FIXED_NOW for manager in view.property.data.managers)
    # Conferidos numa so chamada, sem `propertyId` no cadastro (SPEC-020), e a resposta
    # reaproveita os nomes, sem segunda consulta.
    assert users.calls == [((C2, C1), None)]
    assert view.manager_names == {C1: f"Nome {C1}", C2: f"Nome {C2}"}
    stored = lctx.repository.get_by_id(view.property.property_id)
    assert stored == view.property


def test_Cenario1_1_DetalheELista_TrazemTodosComOPrincipalPrimeiro(
    lctx: ServiceContext, users: FakeUserLookup
) -> None:
    property_id = lctx.service.create(
        ADMIN, property_data(managers=managers_of(C2, C1, primary=C1))
    ).property.property_id
    users.calls.clear()

    detail = lctx.service.get(ADMIN, property_id)
    listed = lctx.service.list(ADMIN, page=1, page_size=10).items[0]

    for view in (detail, listed):
        assert _roles(view.property.data.managers) == [(C1, True), (C2, False)]
        assert view.property.data.primary_manager_id == C1
        assert view.manager_names == {C1: f"Nome {C1}", C2: f"Nome {C2}"}
    # Uma consulta por requisicao, sem `propertyId` (research D4).
    assert users.calls == [((C1, C2), None), ((C1, C2), None)]


def test_ListaConsultaOsNomesDeTodaAPaginaNumaSoChamada(
    lctx: ServiceContext, users: FakeUserLookup
) -> None:
    lctx.service.create(ADMIN, property_data(managers=P2_MANAGERS))
    lctx.service.create(
        ADMIN, property_data(document="11222333000181", name="Sede", managers=managers_of("user-30"))
    )
    users.calls.clear()

    result = lctx.service.list(ADMIN, page=1, page_size=10)

    assert len(users.calls) == 1
    assert sorted(users.calls[0][0]) == [C1, C2, "user-30"]
    assert [view.manager_names for view in result.items] == [
        {C1: f"Nome {C1}", C2: f"Nome {C2}"},
        {"user-30": "Nome user-30"},
    ]


def test_Cenario1_2_ItemUnicoSemPrimaryEOPrincipal(lctx: ServiceContext) -> None:
    view = lctx.service.create(
        ADMIN, property_data(managers=(PropertyManagerAssignment(C1, primary=False),))
    )

    assert _roles(view.property.data.managers) == [(C1, True)]


@pytest.mark.parametrize(
    "managers",
    [
        managers_of(C1, C2, primary="ninguem"),
        (PropertyManagerAssignment(C1, True), PropertyManagerAssignment(C2, True)),
    ],
    ids=["sem-principal", "dois-principais"],
)
def test_Cenario1_3_SemPrincipalOuComDoisERecusadoSemGravar(
    lctx: ServiceContext, users: FakeUserLookup, managers: tuple[PropertyManagerAssignment, ...]
) -> None:
    assert _create_refused(lctx, managers) == "managers"
    # A lista e recusada antes de consultar o Servico de Usuarios.
    assert users.calls == []


def test_Cenario1_4_QuemNaoECandidatoERecusadoNoItemSemGravar(lctx: ServiceContext) -> None:
    assert _create_refused(lctx, managers_of(C1, NC)) == "managers[1].id"


def test_Cenario1_4_UsuarioInexistenteERecusadoNoItem(lctx: ServiceContext) -> None:
    assert _create_refused(lctx, managers_of("user-inexistente")) == "managers[0].id"


def test_Cenario1_4_IdRepetidoERecusadoNoItemSemGravar(lctx: ServiceContext) -> None:
    assert _create_refused(lctx, managers_of(C1, C2) + managers_of(C1)[:1]) == "managers[2].id"


def test_Cenario1_5_UsuariosForaDoArImpedemOCadastro(
    lctx: ServiceContext, users: FakeUserLookup
) -> None:
    users.available = False

    with pytest.raises(DependencyUnavailableError):
        lctx.service.create(ADMIN, property_data())

    assert lctx.repository.list_selectable() == ()


def test_FR011_SeisResponsaveisSaoRecusadosSemGravar(lctx: ServiceContext) -> None:
    six = managers_of(*(f"user-{n}0" for n in range(1, 7)))

    assert _create_refused(lctx, six) == "managers"


def test_SemResponsaveisERecusado(lctx: ServiceContext) -> None:
    assert _create_refused(lctx, ()) == "managers"


def test_Borda_SemRespostaNaLeituraOsResponsaveisSaemSemNome(
    lctx: ServiceContext, users: FakeUserLookup
) -> None:
    property_id = lctx.service.create(ADMIN, property_data(managers=P2_MANAGERS)).property.property_id
    users.available = False

    detail = lctx.service.get(ADMIN, property_id)
    listed = lctx.service.list(ADMIN, page=1, page_size=10)

    assert detail.manager_names == {}
    assert _roles(detail.property.data.managers) == [(C1, True), (C2, False)]
    assert listed.items[0].manager_names == {}


def test_UsuarioSemNomeSaiSemNome(lctx: ServiceContext, users: FakeUserLookup) -> None:
    property_id = lctx.service.create(ADMIN, property_data(managers=P2_MANAGERS)).property.property_id
    del users.names[C2]

    assert lctx.service.get(ADMIN, property_id).manager_names == {C1: f"Nome {C1}"}


def test_CadastroNaoGeraEventoDeTrocaDeResponsaveis(lctx: ServiceContext) -> None:
    lctx.service.create(ADMIN, property_data(managers=P2_MANAGERS))

    assert [event.action for event in lctx.audit.list_events()] == [AuditAction.PROPERTY_CREATED]
