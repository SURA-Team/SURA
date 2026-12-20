"""O aviso do acesso de emergencia no PostgreSQL (SPEC-002, T101; SPEC-040, D3).

O pedido de envio e gravado na transacao da abertura: se ela e recusada, ele nao existe.
"""

from __future__ import annotations

import pytest
from folder_harness import ADMIN, CID, FolderHarness, principal
from sqlalchemy import select

from files_api.application.errors import EmergencyAccessAlreadyOpenError
from files_api.infrastructure.database.models import NotificationOutboxModel


def _pending(harness: FolderHarness) -> list[NotificationOutboxModel]:
    with harness.folders._session_factory() as session:
        return list(session.scalars(select(NotificationOutboxModel)))


def test_AberturaGravaOPedidoDeAvisoNaMesmaTransacao(harness: FolderHarness) -> None:
    folder = harness.create_folder("Contratos").folder
    owner = (folder.owner.property_id, folder.owner.sector_id)
    harness.organization.unit_managers[owner] = ("manager-1",)

    view = harness.emergency.open(principal(ADMIN), folder.folder_id, "Motivo", CID)

    (entry,) = _pending(harness)
    assert entry.event_key == f"{view.access.emergency_id}:opened"
    assert entry.event["type"] == "files.emergencyAccessOpened"

    with pytest.raises(EmergencyAccessAlreadyOpenError):
        harness.emergency.open(principal(ADMIN), folder.folder_id, "De novo", CID)

    assert len(_pending(harness)) == 1
