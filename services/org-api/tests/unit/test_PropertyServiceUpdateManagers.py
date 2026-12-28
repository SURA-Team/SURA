"""Edicao dos responsaveis da propriedade no caso de uso (SPEC-013, T027).

Cenarios 2.1 a 2.4 e 2.7 da historia 2: so o responsavel novo e conferido, a troca da
lista incrementa a versao, e o servidor nunca promove um adicional (`RN-ORG-36` a
`RN-ORG-39`, FR-011).
"""

from __future__ import annotations

import pytest
from property_fixtures import (
    ADMIN,
    C1,
    C2,
    C3,
    NC,
    P1_MANAGERS,
    P2_MANAGERS,
    P5_MANAGERS,
    FakeUserLookup,
    ServiceContext,
    build_context,
    managers_of,
    property_data,
    property_update,
    update_current,
)

from org_api.application.errors import DependencyUnavailableError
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


def _created(ctx: ServiceContext, managers: tuple[PropertyManagerAssignment, ...]) -> str:
    return ctx.service.create(ADMIN, property_data(managers=managers)).property.property_id


def _roles(ctx: ServiceContext, property_id: str) -> list[tuple[str, bool]]:
    stored = ctx.repository.get_by_id(property_id)
    assert stored is not None
    return [(manager.user_id, manager.primary) for manager in stored.data.managers]


def _update(ctx: ServiceContext, property_id: str, managers: tuple[PropertyManagerAssignment, ...]):
    return update_current(ctx, ADMIN, property_id, property_update(managers=managers))


def _refused(
    ctx: ServiceContext, property_id: str, managers: tuple[PropertyManagerAssignment, ...]
) -> str:
    before = ctx.repository.get_by_id(property_id)
    with pytest.raises(PropertyManagersInvalidError) as exc:
        _update(ctx, property_id, managers)

    assert ctx.repository.get_by_id(property_id) == before
    return exc.value.field


def test_Cenario2_1_AcrescentaAdicionalMantemOPrincipalEConfereSoONovo(
    lctx: ServiceContext, users: FakeUserLookup
) -> None:
    property_id = _created(lctx, P1_MANAGERS)
    users.calls.clear()

    view = _update(lctx, property_id, managers_of(C1, C2))

    assert _roles(lctx, property_id) == [(C1, True), (C2, False)]
    # So C2 e conferido, com o `propertyId` (SPEC-020); C1 ja era responsavel.
    assert users.calls[0] == ((C2,), property_id)
    assert view.property.version == 2


def test_Cenario2_2_TrocaOPrincipalEMantemOAnteriorComoAdicional(
    lctx: ServiceContext, users: FakeUserLookup
) -> None:
    property_id = _created(lctx, P2_MANAGERS)
    users.calls.clear()

    _update(lctx, property_id, managers_of(C1, C2, primary=C2))

    assert _roles(lctx, property_id) == [(C2, True), (C1, False)]
    # Ninguem novo: a conferencia nao chama o Servico de Usuarios; so os nomes da
    # resposta sao buscados.
    assert all(property_id_arg is None for _, property_id_arg in users.calls)


def test_ManterOsMesmosResponsaveisNaoConfereNinguem(
    lctx: ServiceContext, users: FakeUserLookup
) -> None:
    property_id = _created(lctx, P2_MANAGERS)
    users.calls.clear()
    users.candidates.discard(C2)

    _update(lctx, property_id, P2_MANAGERS)

    # C2 deixou de ser candidato, mas continua: quem ja era responsavel nao e conferido.
    assert _roles(lctx, property_id) == [(C1, True), (C2, False)]


def test_Cenario2_3_RetirarOPrincipalSemIndicarOutroERecusado(lctx: ServiceContext) -> None:
    property_id = _created(lctx, P2_MANAGERS)

    field = _refused(lctx, property_id, managers_of(C2, C3, primary="ninguem"))

    assert field == "managers"


def test_Cenario2_3_RetirarOPrincipalIndicandoOutroEAceito(lctx: ServiceContext) -> None:
    property_id = _created(lctx, P2_MANAGERS)

    _update(lctx, property_id, managers_of(C2, C3, primary=C2))

    assert _roles(lctx, property_id) == [(C2, True), (C3, False)]


def test_Cenario2_4_PropriedadeAtivaSemResponsaveisERecusada(lctx: ServiceContext) -> None:
    # Ausente ou vazia, a lista chega vazia ao caso de uso (schema `PropertyUpdateInput`).
    property_id = _created(lctx, P1_MANAGERS)

    assert _refused(lctx, property_id, ()) == "managers"


def test_Cenario2_7_SextoResponsavelERecusado(lctx: ServiceContext) -> None:
    property_id = _created(lctx, P5_MANAGERS)

    sixth = (PropertyManagerAssignment("user-60", primary=False),)

    field = _refused(lctx, property_id, P5_MANAGERS + sixth)

    assert field == "managers"


def test_NovoResponsavelQueNaoECandidatoERecusadoNoItem(lctx: ServiceContext) -> None:
    property_id = _created(lctx, P1_MANAGERS)

    assert _refused(lctx, property_id, managers_of(C1, NC)) == "managers[1].id"


def test_CandidatoSoComEscopoValeNaPropriaPropriedade(
    lctx: ServiceContext, users: FakeUserLookup
) -> None:
    # SPEC-020: quem tem `structures.properties.manage` so com escopo e candidato apenas na
    # propriedade do proprio vinculo, e isso vale para cada responsavel novo.
    property_id = _created(lctx, P1_MANAGERS)
    other_id = lctx.service.create(
        ADMIN, property_data(document="11222333000181", name="Sede")
    ).property.property_id
    users.scoped["user-escopo"] = property_id
    users.known.add("user-escopo")

    _update(lctx, property_id, managers_of(C1, "user-escopo"))
    with pytest.raises(PropertyManagersInvalidError) as exc:
        update_current(
            lctx,
            ADMIN,
            other_id,
            property_update(
                document="11222333000181", name="Sede", managers=managers_of(C1, "user-escopo")
            ),
        )
    assert exc.value.field == "managers[1].id"


def test_UsuariosForaDoArImpedemAEdicaoQueAcrescentaResponsavel(
    lctx: ServiceContext, users: FakeUserLookup
) -> None:
    property_id = _created(lctx, P1_MANAGERS)
    users.available = False

    with pytest.raises(DependencyUnavailableError):
        _update(lctx, property_id, managers_of(C1, C2))

    assert _roles(lctx, property_id) == [(C1, True)]


def test_TrocaDosResponsaveisIncrementaAVersao(lctx: ServiceContext) -> None:
    property_id = _created(lctx, P2_MANAGERS)

    view = _update(lctx, property_id, managers_of(C1, C2, primary=C2))

    assert view.property.version == 2
    assert lctx.repository.get_by_id(property_id).version == 2  # type: ignore[union-attr]


def test_QuemContinuaMantemOInicioDaResponsabilidade(lctx: ServiceContext) -> None:
    property_id = _created(lctx, P1_MANAGERS)
    before = lctx.repository.get_by_id(property_id)
    assert before is not None

    _update(lctx, property_id, managers_of(C1, C2))

    after = lctx.repository.get_by_id(property_id)
    assert after is not None
    assert after.data.managers[0].started_at == before.data.managers[0].started_at
