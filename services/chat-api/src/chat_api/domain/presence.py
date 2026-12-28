"""Presenca no Chat (SPEC-027; ADR-050; data-model.md, "Presenca de um colaborador").

Regras puras, sem banco nem HTTP:

- `visible_status`: o estado que quem recebe ve de um colega. `hidden` e "sem
  indicador" e cobre inativado, desconhecido, perfil restrito para quem nao tem a
  permissao e marcacao que nao pode ser conferida (falha fechada; decisao D2).
- `parse_subscription`: a assinatura `presence.subscribe` do Contrato WebSocket do Chat
  (`PresenceSubscribeMessage`): ate 100 identificadores, sem repeticao, de 1 a 64
  caracteres. A invalida vira `None` e e ignorada, sem resposta.

Nada aqui guarda nem calcula a ultima vez online (FR-002).
"""

from __future__ import annotations

from collections.abc import Mapping
from enum import StrEnum
from typing import Any

from chat_api.domain.member import MemberStatus

SUBSCRIBE_ACTION = "presence.subscribe"
MAX_SUBSCRIBED_USERS = 100
USER_ID_MAX_LENGTH = 64


class PresenceStatus(StrEnum):
    ONLINE = "online"
    AWAY = "away"
    HIDDEN = "hidden"


def visible_status(
    *,
    member_status: MemberStatus | None,
    has_valid_connection: bool,
    restricted: bool | None,
    viewer_can_contact_restricted: bool,
) -> PresenceStatus:
    """O estado de um colega para quem recebe.

    - `member_status`: o de `chat_members`; `None` quando o colega nao esta la.
    - `has_valid_connection`: existe linha de presenca com validade no futuro.
    - `restricted`: se o colega tem `chat.restrictedProfile.apply`; `None` quando a
      marcacao nao pode ser conferida.
    - `viewer_can_contact_restricted`: a permissao de quem recebe, da conexao (ADR-062).
    """

    if member_status is not MemberStatus.ACTIVE:
        return PresenceStatus.HIDDEN
    if restricted is None:
        return PresenceStatus.HIDDEN
    if restricted and not viewer_can_contact_restricted:
        return PresenceStatus.HIDDEN
    return PresenceStatus.ONLINE if has_valid_connection else PresenceStatus.AWAY


def parse_subscription(payload: Mapping[str, Any]) -> tuple[str, ...] | None:
    """Os colegas assinados, na ordem recebida; `None` quando fora do contrato."""

    if (
        set(payload) != {"action", "userIds"}
        or payload.get("action") != SUBSCRIBE_ACTION
    ):
        return None
    user_ids = payload.get("userIds")
    if not isinstance(user_ids, list) or len(user_ids) > MAX_SUBSCRIBED_USERS:
        return None
    if not all(
        isinstance(user_id, str) and 0 < len(user_id) <= USER_ID_MAX_LENGTH
        for user_id in user_ids
    ):
        return None
    if len(set(user_ids)) != len(user_ids):
        return None
    return tuple(user_ids)
