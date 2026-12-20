"""Regra da presenca e validacao da assinatura (SPEC-027, T007; FR-001, FR-005, FR-005a).

A matriz cobre o estado visivel a quem recebe, inclusive a falha fechada do perfil
restrito, e a assinatura `presence.subscribe` fora do contrato.
"""

from __future__ import annotations

import pytest

from chat_api.domain.member import MemberStatus
from chat_api.domain.presence import PresenceStatus, parse_subscription, visible_status

ACTIVE = MemberStatus.ACTIVE


@pytest.mark.parametrize(
    ("member", "online", "restricted", "viewer", "expected"),
    [
        (ACTIVE, True, False, False, PresenceStatus.ONLINE),
        (ACTIVE, False, False, False, PresenceStatus.AWAY),
        (ACTIVE, True, False, True, PresenceStatus.ONLINE),
        # Perfil restrito: so quem tem `chat.restrictedProfiles.contact` ve (FR-005a).
        (ACTIVE, True, True, False, PresenceStatus.HIDDEN),
        (ACTIVE, False, True, False, PresenceStatus.HIDDEN),
        (ACTIVE, True, True, True, PresenceStatus.ONLINE),
        (ACTIVE, False, True, True, PresenceStatus.AWAY),
        # Marcacao que nao pode ser conferida: sem indicador (falha fechada).
        (ACTIVE, True, None, True, PresenceStatus.HIDDEN),
        (ACTIVE, True, None, False, PresenceStatus.HIDDEN),
        # Inativado e desconhecido: sem indicador (FR-005), mesmo com linha valida.
        (MemberStatus.INACTIVE, True, False, True, PresenceStatus.HIDDEN),
        (None, True, False, True, PresenceStatus.HIDDEN),
        (None, False, None, False, PresenceStatus.HIDDEN),
    ],
)
def test_estado_visivel(
    member: MemberStatus | None,
    online: bool,
    restricted: bool | None,
    viewer: bool,
    expected: PresenceStatus,
) -> None:
    assert (
        visible_status(
            member_status=member,
            has_valid_connection=online,
            restricted=restricted,
            viewer_can_contact_restricted=viewer,
        )
        is expected
    )


def test_so_tres_estados_sem_invisivel_nem_ocupado() -> None:
    assert {status.value for status in PresenceStatus} == {"online", "away", "hidden"}


def test_assinatura_valida_na_ordem_recebida() -> None:
    ids = [f"user-{i}" for i in range(100)]
    assert parse_subscription(
        {"action": "presence.subscribe", "userIds": ids}
    ) == tuple(ids)


def test_lista_vazia_cancela() -> None:
    assert parse_subscription({"action": "presence.subscribe", "userIds": []}) == ()


@pytest.mark.parametrize(
    "payload",
    [
        {"action": "presence.subscribe", "userIds": [f"u-{i}" for i in range(101)]},
        {"action": "presence.subscribe", "userIds": ["u-1", "u-1"]},
        {"action": "presence.subscribe", "userIds": [""]},
        {"action": "presence.subscribe", "userIds": ["x" * 65]},
        {"action": "presence.subscribe", "userIds": [1]},
        {"action": "presence.subscribe", "userIds": "u-1"},
        {"action": "presence.subscribe"},
        {"action": "presence.subscribe", "userIds": ["u-1"], "extra": True},
        {"action": "ping", "userIds": ["u-1"]},
    ],
)
def test_assinatura_fora_do_contrato_e_ignorada(payload: dict[str, object]) -> None:
    assert parse_subscription(payload) is None
