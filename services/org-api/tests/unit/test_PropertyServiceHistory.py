"""Historico da propriedade (SPEC-012, T010; cenarios 1.1, 1.3 e 1.4; research D3 e D5)."""

from __future__ import annotations

from collections.abc import Sequence

import pytest
from history_support import history_names, history_summary
from property_fixtures import (
    ADMIN,
    C1,
    C2,
    C3,
    FIXED_NOW,
    FakeUserLookup,
    ServiceContext,
    build_context,
    inactivate_current,
    managers_of,
    property_data,
    property_update,
    update_current,
)

from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.history import HistoryActor, HistoryEntry
from org_api.domain.property_sector_managers import SectorManager

P1 = "property-1"


def _created(ctx: ServiceContext, **overrides: object) -> str:
    return ctx.service.create(ADMIN, property_data(**overrides)).property.property_id


def _since(ctx: ServiceContext, start: int = 1) -> Sequence[HistoryEntry]:
    """Os itens depois do cadastro, que e o primeiro."""

    return ctx.history.entries[start:]


def _seed_sector(ctx: ServiceContext, sector_id: str, *user_ids: str) -> None:
    ctx.sector_managers.replace(
        P1,
        sector_id,
        tuple(
            SectorManager(user_id, position == 0, position, FIXED_NOW, "admin-antigo")
            for position, user_id in enumerate(user_ids)
        ),
        ctx.sector_managers.get(P1, sector_id).version,
        NO_HISTORY,
    )


def test_CadastroGravaCreatedComAutorEInstante(ctx: ServiceContext) -> None:
    _created(ctx)

    (entry,) = ctx.history.entries
    assert history_summary([entry]) == [(P1, "created", None, {})]
    assert (entry.actor, entry.occurred_at) == (HistoryActor("user-1", "Nome user-1"), FIXED_NOW)
    assert entry.reason is None


def test_EdicaoDeDadosGravaSoOsCamposMudados(ctx: ServiceContext) -> None:
    _created(ctx)

    update_current(ctx, ADMIN, P1, property_update(name="Hotel Novo", phone="41999990000"))

    assert history_summary(_since(ctx)) == [
        (
            P1,
            "updated",
            None,
            {"name": ("Rede Andrade Curitiba", "Hotel Novo"), "phone": (None, "41999990000")},
        )
    ]


def test_EdicaoDeDadosEResponsaveisGravaDoisItensNoMesmoInstante(ctx: ServiceContext) -> None:
    _created(ctx)

    update_current(
        ctx, ADMIN, P1, property_update(city="Londrina", managers=managers_of(C2, C1))
    )

    entries = _since(ctx)
    assert history_summary(entries) == [
        (P1, "updated", None, {"city": ("Curitiba", "Londrina")}),
        (P1, "managersChanged", None, {"managers": ([C1], [C2, C1])}),
    ]
    assert history_names(entries[1], "managers") == (
        ["Nome user-10"],
        ["Nome user-20", "Nome user-10"],
    )
    assert entries[0].occurred_at == entries[1].occurred_at


def test_EdicaoSemMudancaNaoGravaItemMasSobeAVersao(ctx: ServiceContext) -> None:
    _created(ctx)

    view = update_current(ctx, ADMIN, P1, property_update())

    assert view.property.version == 2
    assert _since(ctx) == ()


def test_EdicaoReaproveitaOsNomesConferidosEConsultaOsOutrosUmaVezSo() -> None:
    ctx = build_context(FakeUserLookup())
    _created(ctx)
    ctx.history_names.calls.clear()

    update_current(ctx, ADMIN, P1, property_update(managers=managers_of(C2, C3)))

    # C2 e C3 ja vieram da conferencia; faltam quem fez e quem saiu (research D3).
    assert ctx.history_names.calls == [("user-1", C1)]
    assert history_names(_since(ctx)[0], "managers") == (
        ["Nome user-10"],
        ["Nome user-20", "Nome user-30"],
    )


def test_InativacaoGravaAPropriedadeECadaSetorEncerrado(ctx: ServiceContext) -> None:
    _created(ctx, managers=managers_of(C1, C2))
    _seed_sector(ctx, "s-1", "user-40")
    _seed_sector(ctx, "s-2", "user-60", "user-50")
    _seed_sector(ctx, "s-vazio")

    inactivate_current(ctx, ADMIN, P1)

    entries = _since(ctx)
    assert history_summary(entries) == [
        (P1, "inactivated", None, {}),
        (P1, "managersChanged", "propertyInactivated", {"managers": ([C1, C2], [])}),
        (f"{P1}/s-1", "managersChanged", "propertyInactivated", {"managers": (["user-40"], [])}),
        (
            f"{P1}/s-2",
            "managersChanged",
            "propertyInactivated",
            {"managers": (["user-60", "user-50"], [])},
        ),
    ]
    assert history_names(entries[3], "managers") == (["Nome user-60", "Nome user-50"], [])
    assert {entry.occurred_at for entry in entries} == {FIXED_NOW}


def test_ListaQueSoApareceNaTransacaoFicaComONomeNulo(
    ctx: ServiceContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    _created(ctx)
    read_before = ctx.sector_managers.lists_of_property

    def read_then_change(property_id: str):  # type: ignore[no-untyped-def]
        found = read_before(property_id)
        # Outra pessoa define o responsavel do setor entre a leitura e a transacao.
        _seed_sector(ctx, "s-1", "user-atrasado")
        return found

    monkeypatch.setattr(ctx.sector_managers, "lists_of_property", read_then_change)

    inactivate_current(ctx, ADMIN, P1)

    last = ctx.history.entries[-1]
    assert history_summary([last]) == [
        (
            f"{P1}/s-1",
            "managersChanged",
            "propertyInactivated",
            {"managers": (["user-atrasado"], [])},
        )
    ]
    assert history_names(last, "managers") == ([None], [])


def test_ReativacaoGravaActivatedEManagersChanged(ctx: ServiceContext) -> None:
    _created(ctx)
    inactive = inactivate_current(ctx, ADMIN, P1)
    before = len(ctx.history.entries)

    ctx.service.activate(ADMIN, P1, managers_of(C3), expected_version=inactive.property.version)

    assert history_summary(_since(ctx, before)) == [
        (P1, "activated", None, {}),
        (P1, "managersChanged", None, {"managers": ([], [C3])}),
    ]


def test_ServicoDeUsuariosForaNaoImpedeAInativacaoEOsNomesFicamNulos(ctx: ServiceContext) -> None:
    _created(ctx)
    ctx.history_names.available = False

    inactivate_current(ctx, ADMIN, P1)

    inactivated, managers = _since(ctx)
    assert inactivated.actor == HistoryActor("user-1", None)
    assert history_names(managers, "managers") == ([None], [])
