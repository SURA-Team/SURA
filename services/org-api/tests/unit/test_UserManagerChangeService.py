"""Casos de uso `check` e `apply` das operacoes internas (SPEC-013, T045; research D5).

Idempotencia pela chave: mesma chave e mesma operacao devolvem o resultado gravado, ainda
que `requestedBy` ou `primaryManagers` mudem, como na retomada de uma inativacao pendente;
mesma chave e outra operacao dao `OPERATION_ID_CONFLICT`.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest
from history_support import history_names, history_recorder, history_summary

from org_api.application.errors import DependencyUnavailableError
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.user_manager_change_service import (
    OperationIdConflictError,
    UserManagerChangeService,
)
from org_api.domain.audit import AuditAction
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.domain.property_sector_managers import SectorManager
from org_api.domain.user_manager_change import (
    PrimaryManagerReplacement,
    UserIsPrimaryPropertyManagerError,
    UserManagerChange,
    UserManagerChangeKind,
)
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.repositories import (
    InMemoryPropertyManagerChangeRepository,
    InMemoryPropertyRepository,
    InMemoryPropertySectorManagerRepository,
)

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
A, B = "user-a", "user-b"


def _prop(property_id: str, document: str, *managers: tuple[str, bool]) -> Property:
    return Property(
        property_id=property_id,
        code=f"PRO-{property_id}",
        data=PropertyData(
            name=f"Hotel {property_id}",
            document=document,
            type=PropertyType.HOTEL,
            status=PropertyStatus.ACTIVE,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Rua A, 1",
            managers=tuple(PropertyManagerAssignment(u, p, NOW) for u, p in managers),
        ),
        created_at=NOW,
        updated_at=NOW,
    )


class Context:
    def __init__(self) -> None:
        # As listas do setor ficam no armazenamento ligado as propriedades (SPEC-009, D3).
        self.sector_managers = InMemoryPropertySectorManagerRepository()
        self.properties = InMemoryPropertyRepository(
            [
                _prop("p1", "11111111000111", ("user-c", True)),
                _prop("p2", "22222222000122", (A, True), (B, False)),
            ],
            sector_managers=self.sector_managers,
        )
        self.changes = InMemoryPropertyManagerChangeRepository(self.properties)
        self.audit = InMemoryAuditTrail()
        self.service = UserManagerChangeService(
            properties=self.properties,
            changes=self.changes,
            audit_trail=self.audit,
            history_recorder=history_recorder(),
            clock=lambda: NOW,
            audit_event_id_factory=lambda: "audit-1",
            sector_managers=self.sector_managers,
        )

    def seed_sector(self, property_id: str, sector_id: str, *roles: tuple[str, bool]) -> None:
        self.sector_managers.replace(
            property_id,
            sector_id,
            tuple(
                SectorManager(user_id, primary, position, NOW, "admin-antigo")
                for position, (user_id, primary) in enumerate(roles)
            ),
            expected_version=self.sector_managers.get(property_id, sector_id).version, history=NO_HISTORY,
        )


@pytest.fixture
def ctx() -> Context:
    return Context()


def _transfer(user_id: str = B, **overrides: object) -> UserManagerChange:
    values: dict[str, object] = {
        "user_id": user_id,
        "kind": UserManagerChangeKind.TRANSFER,
        "requested_by": "user-admin",
        "origin_property_id": "p2",
        "destination_property_id": "p1",
    }
    values.update(overrides)
    return UserManagerChange(**values)  # type: ignore[arg-type]


def _roles(ctx: Context, property_id: str) -> list[tuple[str, bool]]:
    stored = ctx.properties.get_by_id(property_id)
    assert stored is not None
    return [(m.user_id, m.primary) for m in stored.data.managers]


def test_CheckCalculaSemGravar(ctx: Context) -> None:
    result = ctx.service.check(_transfer())

    assert [(e.property_id, e.change) for e in result.effects] == [("p2", "ended"), ("p1", "added")]
    assert _roles(ctx, "p2") == [(A, True), (B, False)]
    assert ctx.changes.get("t-1") is None
    assert ctx.audit.list_events() == []


def test_ApplyGravaAsPropriedadesIncrementaAVersaoEAudita(ctx: Context) -> None:
    result = ctx.service.apply("t-1", _transfer(), correlation_id="corr-5")

    assert _roles(ctx, "p2") == [(A, True)]
    assert _roles(ctx, "p1") == [("user-c", True), (B, False)]
    assert [ctx.properties.get_by_id(p).version for p in ("p1", "p2")] == [2, 2]  # type: ignore[union-attr]
    events = ctx.audit.list_events()
    assert [(e.action, e.resource_id, e.user_id) for e in events] == [
        (AuditAction.PROPERTY_MANAGERS_CHANGED, "p2", "user-admin"),
        (AuditAction.PROPERTY_MANAGERS_CHANGED, "p1", "user-admin"),
    ]
    assert events[0].metadata == {
        "origin": "transfer",
        "previousManagers": [{"userId": A, "primary": True}, {"userId": B, "primary": False}],
        "managers": [{"userId": A, "primary": True}],
        "operationId": "t-1",
    }
    assert events[0].correlation_id == "corr-5"
    assert ctx.changes.get("t-1").result == result.to_dict()  # type: ignore[union-attr]


def test_ApplyRepetidoComOMesmoCorpoDevolveOResultadoSemAplicarDeNovo(ctx: Context) -> None:
    first = ctx.service.apply("t-1", _transfer())
    events = len(ctx.audit.list_events())

    second = ctx.service.apply("t-1", _transfer())

    assert second == first
    assert len(ctx.audit.list_events()) == events
    assert ctx.properties.get_by_id("p2").version == 2  # type: ignore[union-attr]


def test_ApplyRepetidoComOutroCorpoEConflito(ctx: Context) -> None:
    ctx.service.apply("t-1", _transfer())

    with pytest.raises(OperationIdConflictError):
        ctx.service.apply("t-1", _transfer(destination_property_id="p2"))


def _inactivation(requested_by: str = "user-admin", **overrides: object) -> UserManagerChange:
    values: dict[str, object] = {
        "user_id": A,
        "kind": UserManagerChangeKind.INACTIVATION,
        "requested_by": requested_by,
        "primary_managers": (PrimaryManagerReplacement("p2", B),),
    }
    values.update(overrides)
    return UserManagerChange(**values)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "retry",
    [
        _inactivation("user-admin-2"),
        _inactivation(primary_managers=()),
        _inactivation("user-admin-2", primary_managers=()),
    ],
    ids=["outra-pessoa", "sem-primary-managers", "outra-pessoa-sem-primary-managers"],
)
def test_RetomadaDaInativacaoDevolveOResultadoGravado(ctx: Context, retry: UserManagerChange) -> None:
    # A primeira chamada aplicou, e a revogacao das sessoes falhou: a inativacao ficou
    # pendente. A retomada vem de outra pessoa ou sem a escolha do novo principal, porque
    # o usuario ja saiu da lista (research D5, revisao do QA no #150).
    first = ctx.service.apply("i-1", _inactivation())
    events = len(ctx.audit.list_events())

    second = ctx.service.apply("i-1", retry)

    assert second == first
    assert len(ctx.audit.list_events()) == events
    assert _roles(ctx, "p2") == [(B, True)]
    assert ctx.properties.get_by_id("p2").version == 2  # type: ignore[union-attr]


def test_ApplyComBloqueioNaoGravaNada(ctx: Context) -> None:
    with pytest.raises(UserIsPrimaryPropertyManagerError):
        ctx.service.apply("i-1", _transfer(A))

    assert ctx.changes.get("i-1") is None
    assert _roles(ctx, "p2") == [(A, True), (B, False)]


def test_ApplyDeInativacaoComONovoPrincipal(ctx: Context) -> None:
    change = UserManagerChange(
        user_id=A,
        kind=UserManagerChangeKind.INACTIVATION,
        requested_by="user-admin",
        primary_managers=(PrimaryManagerReplacement("p2", B),),
    )

    result = ctx.service.apply("i-1", change)

    assert result.effects[0].new_primary_user_id == B
    assert _roles(ctx, "p2") == [(B, True)]
    assert ctx.audit.list_events()[0].metadata["origin"] == "inactivation"


def test_EdicaoConcorrenteEntreALeituraEAGravacaoDa503SemGravar(ctx: Context) -> None:
    class RacingProperties(InMemoryPropertyRepository):
        def list_by_manager(self, user_id: str) -> tuple[Property, ...]:
            found = super().list_by_manager(user_id)
            # Outra escrita na propriedade depois da leitura (ADR-017).
            current = self.get_by_id("p2")
            assert current is not None
            self.save(current.with_data(replace(current.data, city="Londrina")), NO_HISTORY)
            return found

    properties = RacingProperties(
        [_prop("p1", "11111111000111", ("user-c", True)), _prop("p2", "22222222000122", (A, True), (B, False))]
    )
    service = UserManagerChangeService(
        properties=properties,
        changes=InMemoryPropertyManagerChangeRepository(properties),
        audit_trail=InMemoryAuditTrail(),
        history_recorder=history_recorder(),
        clock=lambda: NOW,
    )

    with pytest.raises(DependencyUnavailableError):
        service.apply("t-1", _transfer())

    stored = properties.get_by_id("p2")
    assert stored is not None
    assert [m.user_id for m in stored.data.managers] == [A, B]


def test_ApplySemEfeitoGravaAChaveParaARepeticao(ctx: Context) -> None:
    result = ctx.service.apply("t-1", _transfer("user-x"))

    assert result.effects == ()
    assert ctx.changes.get("t-1") is not None
    assert ctx.audit.list_events() == []


# Responsaveis do setor na propriedade (SPEC-009, T046, research D3)


def test_CheckTrazOsEfeitosNoSetorSemGravar(ctx: Context) -> None:
    ctx.seed_sector("p2", "s-1", (B, True), ("user-d", False))

    result = ctx.service.check(_transfer())

    assert [(e.property_id, e.sector_id, e.new_primary_user_id) for e in result.sector_effects] == [
        ("p2", "s-1", "user-d")
    ]
    assert ctx.sector_managers.get("p2", "s-1").version == 2
    assert ctx.audit.list_events() == []


def test_ApplyGravaAsListasNaMesmaGravacaoEAuditaOEncerramento(ctx: Context) -> None:
    ctx.seed_sector("p2", "s-1", (B, True), ("user-d", False))
    ctx.seed_sector("p1", "s-2", (B, True))

    result = ctx.service.apply("t-9", _transfer(destination_sector_id="s-2"), "corr-1")

    assert [(e.property_id, e.sector_id) for e in result.sector_effects] == [("p2", "s-1")]
    stored = ctx.sector_managers.get("p2", "s-1")
    assert ([(m.user_id, m.primary) for m in stored.managers], stored.version) == (
        [("user-d", True)],
        3,
    )
    assert ctx.sector_managers.get("p1", "s-2").version == 2
    ended = [
        e for e in ctx.audit.list_events() if e.action is AuditAction.PROPERTY_SECTOR_MANAGERS_ENDED
    ]
    assert [(e.resource_id, e.user_id, e.correlation_id) for e in ended] == [
        ("p2/s-1", "user-admin", "corr-1")
    ]
    assert (ended[0].metadata["reason"], ended[0].metadata["operationId"]) == (
        "userTransferred",
        "t-9",
    )
    # O resultado gravado tem os efeitos no setor, para a repeticao pela chave.
    assert ctx.service.apply("t-9", _transfer(destination_sector_id="s-2")) == result


def test_SemRepositorioDoSetorNaoHaEfeitoNoSetor() -> None:
    properties = InMemoryPropertyRepository([_prop("p2", "22222222000122", (A, True), (B, False))])
    service = UserManagerChangeService(
        properties=properties,
        changes=InMemoryPropertyManagerChangeRepository(properties),
        audit_trail=InMemoryAuditTrail(),
        history_recorder=history_recorder(),
        clock=lambda: NOW,
    )

    result = service.apply(
        "i-9", UserManagerChange(B, UserManagerChangeKind.INACTIVATION, "user-admin")
    )

    assert result.sector_effects == ()


# Historico (SPEC-012, T012; cenario 1.4)


def test_TransferenciaGravaOHistoricoDeCadaPropriedadeEDeCadaSetor(ctx: Context) -> None:
    ctx.seed_sector("p2", "s-1", (B, True), ("user-d", False))

    ctx.service.apply("t-1", _transfer())

    entries = ctx.properties.history.entries
    assert history_summary(entries) == [
        ("p2", "managersChanged", "userTransferred", {"managers": ([A, B], [A])}),
        ("p1", "managersChanged", "userTransferred", {"managers": (["user-c"], ["user-c", B])}),
        ("p2/s-1", "managersChanged", "userTransferred", {"managers": ([B, "user-d"], ["user-d"])}),
    ]
    assert {(item.actor.id, item.actor.name, item.occurred_at) for item in entries} == {
        ("user-admin", "Nome user-admin", NOW)
    }
    assert history_names(entries[2], "managers") == (
        ["Nome user-b", "Nome user-d"],
        ["Nome user-d"],
    )


def test_InativacaoGravaOHistoricoComAOrigem(ctx: Context) -> None:
    ctx.seed_sector("p1", "s-2", (B, True))

    ctx.service.apply("i-1", UserManagerChange(B, UserManagerChangeKind.INACTIVATION, "user-admin"))

    assert history_summary(ctx.properties.history.entries) == [
        ("p2", "managersChanged", "userInactivated", {"managers": ([A, B], [A])}),
        ("p1/s-2", "managersChanged", "userInactivated", {"managers": ([B], [])}),
    ]


def test_RepeticaoComAMesmaChaveNaoGravaItemNovo(ctx: Context) -> None:
    ctx.service.apply("t-1", _transfer())
    before = ctx.properties.history.entries

    ctx.service.apply("t-1", _transfer())

    assert ctx.properties.history.entries == before


def test_OperacaoSemEfeitoEOperacaoBloqueadaNaoGravamItem(ctx: Context) -> None:
    ctx.service.apply("t-1", _transfer("user-x"))
    with pytest.raises(UserIsPrimaryPropertyManagerError):
        ctx.service.apply("i-1", UserManagerChange(A, UserManagerChangeKind.INACTIVATION, "admin"))

    assert ctx.properties.history.entries == ()
