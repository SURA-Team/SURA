"""Acoes e motivos do historico e permissoes do Chat (T014)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from chat_api.domain.history import (
    HistoryAction,
    HistoryEntry,
    HistoryReason,
    InvalidHistoryEntryError,
)
from chat_api.domain.permissions import (
    PERMISSION_ALLOWED_SCOPES,
    PERMISSION_CATALOG,
    PERMISSION_DESCRIPTIONS,
    GrantedPermission,
    Principal,
)

T0 = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)


def test_acoes_e_motivos_do_modelo_de_dados() -> None:
    assert {a.value for a in HistoryAction} == {
        "conversationCreated",
        "participantAdded",
        "participantRemoved",
        "participantLeft",
        "participantJoined",
        "participantDeparted",
        "ownerChanged",
        "publisherGranted",
        "publisherRevoked",
    }
    assert {r.value for r in HistoryReason} == {
        "activation",
        "transfer",
        "inactivation",
        "reactivation",
        "ownerLeft",
        "ownerInactivated",
    }


def test_criacao_com_autor_e_sem_afetado() -> None:
    HistoryEntry(HistoryAction.CONVERSATION_CREATED, T0, actor_user_id="u-1")
    with pytest.raises(InvalidHistoryEntryError):
        HistoryEntry(HistoryAction.CONVERSATION_CREATED, T0, subject_user_id="u-2")


def test_entrada_automatica_sem_autor_com_motivo_de_lotacao() -> None:
    HistoryEntry(
        HistoryAction.PARTICIPANT_JOINED, T0, subject_user_id="u-1", reason=HistoryReason.TRANSFER
    )
    with pytest.raises(InvalidHistoryEntryError):
        HistoryEntry(HistoryAction.PARTICIPANT_DEPARTED, T0, subject_user_id="u-1")
    with pytest.raises(InvalidHistoryEntryError):
        HistoryEntry(
            HistoryAction.PARTICIPANT_JOINED,
            T0,
            actor_user_id="u-9",
            subject_user_id="u-1",
            reason=HistoryReason.ACTIVATION,
        )
    with pytest.raises(InvalidHistoryEntryError):
        HistoryEntry(
            HistoryAction.PARTICIPANT_DEPARTED,
            T0,
            subject_user_id="u-1",
            reason=HistoryReason.OWNER_LEFT,
        )


def test_troca_de_dono_com_motivo_de_dono() -> None:
    HistoryEntry(
        HistoryAction.OWNER_CHANGED, T0, subject_user_id="u-2", reason=HistoryReason.OWNER_LEFT
    )
    with pytest.raises(InvalidHistoryEntryError):
        HistoryEntry(
            HistoryAction.OWNER_CHANGED, T0, subject_user_id="u-2", reason=HistoryReason.TRANSFER
        )


@pytest.mark.parametrize(
    "action",
    [
        HistoryAction.PARTICIPANT_ADDED,
        HistoryAction.PARTICIPANT_REMOVED,
        HistoryAction.PARTICIPANT_LEFT,
        HistoryAction.PUBLISHER_GRANTED,
        HistoryAction.PUBLISHER_REVOKED,
    ],
)
def test_acoes_manuais_com_autor_e_afetado_sem_motivo(action: HistoryAction) -> None:
    HistoryEntry(action, T0, actor_user_id="u-1", subject_user_id="u-2")
    with pytest.raises(InvalidHistoryEntryError):
        HistoryEntry(action, T0, subject_user_id="u-2")
    with pytest.raises(InvalidHistoryEntryError):
        HistoryEntry(
            action, T0, actor_user_id="u-1", subject_user_id="u-2", reason=HistoryReason.TRANSFER
        )


# Permissoes


def test_cinco_permissoes_sem_escopo_e_com_descricao() -> None:
    # As duas ultimas sao do perfil restrito (SPEC-023, T005).
    assert PERMISSION_CATALOG == (
        "chat.generalChannel.publish",
        "chat.channels.create",
        "chat.channels.manage",
        "chat.restrictedProfile.apply",
        "chat.restrictedProfiles.contact",
        # SPEC-031 (T067; ADR-063, item 1).
        "chat.messages.moderate",
    )
    assert all(PERMISSION_ALLOWED_SCOPES[code] == () for code in PERMISSION_CATALOG)
    assert set(PERMISSION_DESCRIPTIONS) == set(PERMISSION_CATALOG)


def test_permissao_condicional_nao_autoriza() -> None:
    principal = Principal(
        user_id="u-1",
        permissions=(
            GrantedPermission("chat.channels.create", scope="property"),
            GrantedPermission("chat.channels.manage"),
        ),
    )
    assert principal.has_unrestricted("chat.channels.manage")
    assert not principal.has_unrestricted("chat.channels.create")
