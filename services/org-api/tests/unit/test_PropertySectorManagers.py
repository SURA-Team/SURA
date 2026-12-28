"""Regras da lista de responsaveis do setor na propriedade (SPEC-009, T011).

Tabelas "Troca", "Efeito da transferencia e da inativacao", "Encerramento automatico",
"Referencia" e "Situacao" do `data-model.md` da spec (casos US2-2 a US2-5, US2-9 e "Troca
sem mudanca").
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.domain.property_sector_managers import (
    LINK_WITH_COLLABORATORS,
    LINK_WITHOUT_COLLABORATORS,
    PropertySectorManagers,
    SectorManager,
    SectorManagerRequest,
    SectorManagersInvalidError,
    compute_sector_exit,
    entering_positions,
    link_status,
    remove_user,
    replacement_summary,
    resolve_sector_managers,
    same_sector_managers,
    sector_lists_to_leave,
    sector_reference,
)
from org_api.domain.user_manager_change import UserManagerChange, UserManagerChangeKind

BEFORE = datetime(2026, 11, 1, 9, 0, tzinfo=UTC)
NOW = datetime(2026, 12, 6, 15, 0, tzinfo=UTC)


def _manager(user_id: str, primary: bool = False, position: int = 0) -> SectorManager:
    return SectorManager(user_id, primary, position, BEFORE, "admin-antigo")


def _request(*items: tuple[str, bool]) -> tuple[SectorManagerRequest, ...]:
    return tuple(SectorManagerRequest(user_id, primary) for user_id, primary in items)


def _roles(managers) -> list[tuple[str, bool]]:
    return [(manager.user_id, manager.primary) for manager in managers]


# Troca


def test_ListaVaziaEValida() -> None:
    assert resolve_sector_managers((), (), "admin", NOW) == ()


@pytest.mark.parametrize("primary", [True, False])
def test_UmUnicoItemViraOPrincipal(primary: bool) -> None:
    [manager] = resolve_sector_managers(_request(("u-1", primary)), (), "admin", NOW)

    assert manager.primary is True


def test_DoisACincoComExatamenteUmPrincipalSaoValidosComPrincipalPrimeiro() -> None:
    requested = _request(("u-1", False), ("u-2", True), ("u-3", False), ("u-4", False), ("u-5", False))

    managers = resolve_sector_managers(requested, (), "admin", NOW)

    assert _roles(managers) == [
        ("u-2", True),
        ("u-1", False),
        ("u-3", False),
        ("u-4", False),
        ("u-5", False),
    ]
    # A posicao e a ordem enviada.
    assert [manager.position for manager in managers] == [1, 0, 2, 3, 4]


@pytest.mark.parametrize(
    "requested",
    [
        _request(("u-1", False), ("u-2", False)),
        _request(("u-1", True), ("u-2", True)),
    ],
    ids=["sem-principal", "dois-principais"],
)
def test_DoisOuMaisSemPrincipalOuComMaisDeUmSaoRecusadosNaLista(requested) -> None:
    with pytest.raises(SectorManagersInvalidError) as error:
        resolve_sector_managers(requested, (), "admin", NOW)

    assert error.value.field == "managers"


def test_UsuarioRepetidoERecusadoNaPosicaoDaRepeticao() -> None:
    requested = _request(("u-1", True), ("u-2", False), ("u-1", False))

    with pytest.raises(SectorManagersInvalidError) as error:
        resolve_sector_managers(requested, (), "admin", NOW)

    assert error.value.field == "managers[2].userId"


def test_MaisDeCincoERecusadoNaLista() -> None:
    requested = _request(*[(f"u-{i}", i == 0) for i in range(6)])

    with pytest.raises(SectorManagersInvalidError) as error:
        resolve_sector_managers(requested, (), "admin", NOW)

    assert error.value.field == "managers"


def test_QuemFicaMantemInicioEAutoriaEQuemEntraComecaAgora() -> None:
    current = (_manager("u-1", True), _manager("u-2", position=1))

    managers = resolve_sector_managers(
        _request(("u-3", True), ("u-1", False)), current, "admin-novo", NOW
    )

    by_user = {manager.user_id: manager for manager in managers}
    assert (by_user["u-1"].assigned_at, by_user["u-1"].assigned_by) == (BEFORE, "admin-antigo")
    assert (by_user["u-3"].assigned_at, by_user["u-3"].assigned_by) == (NOW, "admin-novo")


def test_SoQuemEntraNaListaEConferido() -> None:
    current = (_manager("u-1", True),)

    positions = entering_positions(_request(("u-2", False), ("u-1", True), ("u-3", False)), current)

    assert positions == ((0, "u-2"), (2, "u-3"))


def test_TrocaSemMudancaEMesmaListaComOMesmoPrincipal() -> None:
    current = (_manager("u-1", True), _manager("u-2", position=1))
    same = resolve_sector_managers(_request(("u-2", False), ("u-1", True)), current, "x", NOW)
    other_primary = resolve_sector_managers(
        _request(("u-1", False), ("u-2", True)), current, "x", NOW
    )

    assert same_sector_managers(current, same) is True
    assert same_sector_managers(current, other_primary) is False
    assert same_sector_managers(current, current[:1]) is False


def test_ResumoDaTrocaTrazIncluidosRetiradosEPrincipais() -> None:
    previous = (_manager("u-1", True), _manager("u-2", position=1))
    current = resolve_sector_managers(
        _request(("u-3", True), ("u-2", False)), previous, "admin", NOW
    )

    summary = replacement_summary(previous, current)

    assert summary.added_user_ids == ("u-3",)
    assert summary.removed_user_ids == ("u-1",)
    assert (summary.previous_primary_id, summary.new_primary_id) == ("u-1", "u-3")


# Efeito da transferencia e da inativacao (D3)

PAIRS = (("p-1", "s-1"), ("p-1", "s-2"), ("p-2", "s-1"))


def test_InativacaoSaiDeTodasAsListas() -> None:
    assert sector_lists_to_leave(UserManagerChangeKind.INACTIVATION, None, None, PAIRS) == PAIRS


def test_TransferenciaComSetorDeDestinoMantemSoOParDeDestino() -> None:
    assert sector_lists_to_leave(UserManagerChangeKind.TRANSFER, "p-1", "s-2", PAIRS) == (
        ("p-1", "s-1"),
        ("p-2", "s-1"),
    )


def test_TransferenciaSemSetorDeDestinoSaiDeTodas() -> None:
    assert sector_lists_to_leave(UserManagerChangeKind.TRANSFER, "p-1", None, PAIRS) == PAIRS


# Encerramento automatico (D3 e D7)


def test_PrincipalSaiERestaUmQueViraOPrincipal() -> None:
    managers = (_manager("u-1", True), _manager("u-2", position=1))

    assert _roles(remove_user(managers, "u-1")) == [("u-2", True)]


def test_PrincipalSaiERestamDoisOuMaisSemPrincipal() -> None:
    managers = (_manager("u-1", True), _manager("u-2", position=1), _manager("u-3", position=2))

    assert _roles(remove_user(managers, "u-1")) == [("u-2", False), ("u-3", False)]


def test_AdicionalSaiEOPrincipalContinua() -> None:
    managers = (_manager("u-1", True), _manager("u-2", position=1), _manager("u-3", position=2))

    assert _roles(remove_user(managers, "u-3")) == [("u-1", True), ("u-2", False)]


def test_UltimoSaiEAListaFicaVazia() -> None:
    assert remove_user((_manager("u-1", True),), "u-1") == ()


def test_QuemFicaNoEncerramentoMantemInicioEAutoria() -> None:
    managers = (_manager("u-1", True), _manager("u-2", position=1))

    [remaining] = remove_user(managers, "u-1")

    assert (remaining.assigned_at, remaining.assigned_by) == (BEFORE, "admin-antigo")


# Saida calculada para `sectorEffects` (D3, applyUserPropertyManagerChange)


def _exit_change(kind: UserManagerChangeKind, sector: str | None = None) -> UserManagerChange:
    transfer = kind is UserManagerChangeKind.TRANSFER
    return UserManagerChange(
        user_id="u-1",
        kind=kind,
        requested_by="admin",
        origin_property_id="p-1" if transfer else None,
        destination_property_id="p-2" if transfer else None,
        destination_sector_id=sector,
    )


EXIT_LISTS = (
    PropertySectorManagers("p-1", "s-1", (_manager("u-1", True), _manager("u-2", position=1)), 2),
    PropertySectorManagers(
        "p-1",
        "s-2",
        (_manager("u-1", True), _manager("u-2", position=1), _manager("u-3", position=2)),
        4,
    ),
    PropertySectorManagers("p-2", "s-1", (_manager("u-1", True),), 2),
    PropertySectorManagers("p-2", "s-3", (_manager("u-9", True), _manager("u-1", position=1)), 7),
)


def test_SaidaCalculaOsEfeitosEAsListasComAVersaoNova() -> None:
    computed = compute_sector_exit(_exit_change(UserManagerChangeKind.TRANSFER, "s-3"), EXIT_LISTS)

    assert [
        (e.property_id, e.sector_id, e.change, e.new_primary_user_id) for e in computed.effects
    ] == [
        ("p-1", "s-1", "ended", "u-2"),
        ("p-1", "s-2", "ended", None),
        ("p-2", "s-1", "ended", None),
    ]
    assert computed.previous == EXIT_LISTS[:3]
    assert [(_roles(item.managers), item.version) for item in computed.updated] == [
        ([("u-2", True)], 3),
        ([("u-2", False), ("u-3", False)], 5),
        ([], 3),
    ]


def test_SaidaDoAdicionalNaoTrazNovoPrincipal() -> None:
    computed = compute_sector_exit(_exit_change(UserManagerChangeKind.INACTIVATION), EXIT_LISTS)

    assert computed.effects[-1].sector_id == "s-3"
    assert computed.effects[-1].new_primary_user_id is None
    assert _roles(computed.updated[-1].managers) == [("u-9", True)]


def test_SemListaNaoHaSaida() -> None:
    computed = compute_sector_exit(_exit_change(UserManagerChangeKind.INACTIVATION), ())

    assert (computed.effects, computed.previous, computed.updated) == ((), (), ())


# Referencia


PROPERTY_MANAGERS = (
    PropertyManagerAssignment("dono", primary=True, started_at=BEFORE),
    PropertyManagerAssignment("adicional", primary=False, started_at=BEFORE),
)


def _list(*managers: SectorManager) -> PropertySectorManagers:
    return PropertySectorManagers("p-1", "s-1", managers, version=3)


def test_ComPrincipalDoSetorAReferenciaEODoSetor() -> None:
    reference = sector_reference(True, PROPERTY_MANAGERS, _list(_manager("u-1", True)).managers)

    assert (reference.source, reference.manager_id) == ("sector", "u-1")


@pytest.mark.parametrize(
    "managers",
    [(), (_manager("u-1"), _manager("u-2", position=1))],
    ids=["vazia", "sem-principal"],
)
def test_VaziaOuSemPrincipalAReferenciaEOPrincipalDaPropriedade(managers) -> None:
    reference = sector_reference(True, PROPERTY_MANAGERS, managers)

    assert (reference.source, reference.manager_id) == ("property", "dono")


def test_PropriedadeInativaNaoTemResponsavelNaReferencia() -> None:
    reference = sector_reference(False, (), ())

    assert (reference.source, reference.manager_id) == ("property", None)


def test_ListaGravadaComecaNaVersaoUm() -> None:
    assert PropertySectorManagers.empty("p-1", "s-1").version == 1
    assert PropertySectorManagers.empty("p-1", "s-1").managers == ()


# Situacao


@pytest.mark.parametrize(
    ("linked", "pending", "expected"),
    [
        (3, 0, LINK_WITH_COLLABORATORS),
        # Convite pendente sem colaborador ativo conta (US1-1).
        (0, 1, LINK_WITH_COLLABORATORS),
        (0, 0, LINK_WITHOUT_COLLABORATORS),
    ],
)
def test_SituacaoPeloColaboradorOuConvitePendente(linked, pending, expected) -> None:
    assert link_status(linked, pending) == expected


def test_SemContagemASituacaoENula() -> None:
    assert link_status(None, None) is None
