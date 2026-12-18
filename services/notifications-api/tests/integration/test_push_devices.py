"""Registro do aparelho no banco (SPEC-040, T038; D9 e ADR-060, itens 4 e 5).

Um registro por aparelho: o mesmo aparelho com outra pessoa e o mesmo token em outro
aparelho substituem o anterior; o registro e renovado por 7 dias a cada chamada; a
remocao so apaga o registro de quem pede. O identificador bruto do aparelho nao e gravado.
"""

from __future__ import annotations

import hashlib
from datetime import timedelta

from notification_seed import register_device
from notifications_app import NotificationsTestApp
from notifications_database import requires_postgres
from sqlalchemy import select
from stubs import user_token

from notifications_api.infrastructure.database import PushDeviceModel

pytestmark = requires_postgres

REMOVE = "/api/v1/notifications/push-device/remove"


def _devices(app: NotificationsTestApp) -> list[PushDeviceModel]:
    with app.session_factory() as session:
        return list(session.scalars(select(PushDeviceModel).order_by(PushDeviceModel.push_token)))


def _sha(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def test_registro_guarda_so_o_resumo_do_aparelho(notifications_app: NotificationsTestApp) -> None:
    register_device(notifications_app, "user-1", "aparelho-1", "token-1", "ios")

    [device] = _devices(notifications_app)
    assert device.user_id == "user-1"
    assert device.platform == "ios"
    assert device.device_key == _sha("aparelho-1")
    assert device.push_token == "token-1"
    assert device.push_token_hash == _sha("token-1")
    assert device.registered_at == notifications_app.clock.now
    assert device.expires_at == notifications_app.clock.now + timedelta(days=7)


def test_renovacao_estende_o_prazo_e_troca_o_token(notifications_app: NotificationsTestApp) -> None:
    register_device(notifications_app, "user-1", "aparelho-1", "token-1")
    notifications_app.clock.advance(days=3)

    register_device(notifications_app, "user-1", "aparelho-1", "token-novo")

    [device] = _devices(notifications_app)
    assert device.push_token == "token-novo"
    assert device.expires_at == notifications_app.clock.now + timedelta(days=7)


def test_mesmo_aparelho_com_outra_pessoa_substitui_o_registro(
    notifications_app: NotificationsTestApp,
) -> None:
    register_device(notifications_app, "user-1", "aparelho-1", "token-1")

    register_device(notifications_app, "user-2", "aparelho-1", "token-2")

    assert [(d.user_id, d.push_token) for d in _devices(notifications_app)] == [
        ("user-2", "token-2")
    ]


def test_mesmo_token_em_outro_aparelho_sai_de_onde_estava(
    notifications_app: NotificationsTestApp,
) -> None:
    register_device(notifications_app, "user-1", "aparelho-1", "token-1")
    register_device(notifications_app, "user-1", "aparelho-3", "token-3")

    register_device(notifications_app, "user-1", "aparelho-2", "token-1")

    assert [(d.device_key, d.push_token) for d in _devices(notifications_app)] == [
        (_sha("aparelho-2"), "token-1"),
        (_sha("aparelho-3"), "token-3"),
    ]


def test_remocao_apaga_so_o_registro_de_quem_pede(notifications_app: NotificationsTestApp) -> None:
    register_device(notifications_app, "user-1", "aparelho-1", "token-1")
    register_device(notifications_app, "user-2", "aparelho-2", "token-2")

    # O aparelho de outra pessoa fica como esta, e a resposta e a mesma.
    other = notifications_app.client.post(
        REMOVE, json={"deviceIdentifier": "aparelho-2"}, headers=user_token("user-1")
    )
    own = notifications_app.client.post(
        REMOVE, json={"deviceIdentifier": "aparelho-1"}, headers=user_token("user-1")
    )

    assert other.status_code == own.status_code == 204
    assert [d.user_id for d in _devices(notifications_app)] == ["user-2"]
