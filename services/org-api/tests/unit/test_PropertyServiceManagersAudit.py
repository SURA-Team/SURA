"""Auditoria da troca de responsaveis da propriedade (SPEC-013, T029; FR-009, research D8).

A entrada `managersChanged` do historico da propriedade depende da SPEC-012 (T033) e
fica fora destes testes.
"""

from __future__ import annotations

from property_fixtures import (
    ADMIN,
    C1,
    C2,
    FIXED_NOW,
    P1_MANAGERS,
    P2_MANAGERS,
    ServiceContext,
    managers_of,
    property_data,
    property_update,
    update_current,
)

from org_api.domain.audit import AuditAction


def _created(ctx: ServiceContext, managers=P1_MANAGERS) -> str:  # type: ignore[no-untyped-def]
    return ctx.service.create(ADMIN, property_data(managers=managers)).property.property_id


def _managers_events(ctx: ServiceContext):  # type: ignore[no-untyped-def]
    return [
        event
        for event in ctx.audit.list_events()
        if event.action is AuditAction.PROPERTY_MANAGERS_CHANGED
    ]


def test_EdicaoQueTrocaOsResponsaveisGeraPropertyManagersChanged(ctx: ServiceContext) -> None:
    property_id = _created(ctx)

    update_current(
        ctx,
        ADMIN,
        property_id,
        property_update(managers=managers_of(C1, C2, primary=C2)),
        correlation_id="corr-9",
    )

    [event] = _managers_events(ctx)
    assert (event.resource_type, event.resource_id) == ("property", property_id)
    assert (event.user_id, event.correlation_id, event.created_at) == ("user-1", "corr-9", FIXED_NOW)
    assert event.metadata == {
        "origin": "update",
        "previousManagers": [{"userId": C1, "primary": True}],
        "managers": [{"userId": C2, "primary": True}, {"userId": C1, "primary": False}],
    }
    # O evento da edicao continua, antes do evento da troca.
    actions = [e.action for e in ctx.audit.list_events()]
    assert actions[-2:] == [AuditAction.PROPERTY_UPDATED, AuditAction.PROPERTY_MANAGERS_CHANGED]


def test_EdicaoSemTrocarOsResponsaveisNaoGeraOEvento(ctx: ServiceContext) -> None:
    property_id = _created(ctx, P2_MANAGERS)

    update_current(ctx, ADMIN, property_id, property_update(city="Londrina", managers=P2_MANAGERS))

    assert _managers_events(ctx) == []


def test_EventoNaoTrazNomeNemDadoPessoal(ctx: ServiceContext) -> None:
    property_id = _created(ctx)

    update_current(ctx, ADMIN, property_id, property_update(managers=managers_of(C1, C2)))

    [event] = _managers_events(ctx)
    for item in event.metadata["previousManagers"] + event.metadata["managers"]:
        assert set(item) == {"userId", "primary"}
