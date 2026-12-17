"""Perfil restrito no Chat (SPEC-023, DEC-015, ADR-045).

Regras puras, sem banco nem HTTP, conforme o modelo de dados da spec (Quem escreve na
conversa 1 pra 1; `conversation_participants.continuation_authorized_at`) e a pesquisa,
R7 e R8. A lotacao nao conta (DEC-015 q2).

As permissoes de quem age vem da Auth API; as do outro colaborador, de `chatPermissions`
do diretorio do Servico de Usuarios (R3).
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass

from chat_api.domain.permissions import (
    RESTRICTED_PROFILE_APPLY,
    RESTRICTED_PROFILES_CONTACT,
    Principal,
)


@dataclass(frozen=True, slots=True)
class ChatPermissionFlags:
    """As duas permissoes do perfil restrito de um colaborador, sem escopo."""

    restricted: bool
    can_contact_restricted: bool

    @classmethod
    def from_codes(cls, codes: Collection[str]) -> ChatPermissionFlags:
        """A partir dos codigos `chat.*` sem escopo (`chatPermissions` do diretorio)."""

        return cls(
            restricted=RESTRICTED_PROFILE_APPLY in codes,
            can_contact_restricted=RESTRICTED_PROFILES_CONTACT in codes,
        )


NO_RESTRICTION = ChatPermissionFlags(restricted=False, can_contact_restricted=False)


def flags_of(principal: Principal) -> ChatPermissionFlags:
    """As do colaborador autenticado, pela Auth API; a concessao com escopo nao conta."""

    return ChatPermissionFlags(
        restricted=principal.has_unrestricted(RESTRICTED_PROFILE_APPLY),
        can_contact_restricted=principal.has_unrestricted(RESTRICTED_PROFILES_CONTACT),
    )


def blocks_new_contact(actor: ChatPermissionFlags, colleague: ChatPermissionFlags) -> bool:
    """Se `actor` nao pode iniciar conversa nem pôr `colleague` num grupo
    ou canal manual (R7 e R9; ADR-064).

    Vale a restricao de quem recebe: o colega restrito so recebe de quem tem
    `chat.restrictedProfiles.contact`, inclusive de outra pessoa restrita (caso de borda).
    """

    return colleague.restricted and not actor.can_contact_restricted


def restricted_for(
    writer: ChatPermissionFlags,
    counterpart: ChatPermissionFlags,
    *,
    counterpart_authorized_continuation: bool,
) -> bool:
    """Se a conversa 1 pra 1 esta fechada para `writer` pelo perfil restrito (R7).

    Verdadeiro quando o colega tem `chat.restrictedProfile.apply`, `writer` nao tem
    `chat.restrictedProfiles.contact` e o colega nao autorizou a continuacao.
    """

    return (
        blocks_new_contact(writer, counterpart) and not counterpart_authorized_continuation
    )


def can_authorize_continuation(
    viewer: ChatPermissionFlags,
    counterpart: ChatPermissionFlags,
    *,
    viewer_authorized_continuation: bool,
) -> bool:
    """`viewer.canAuthorizeContinuation` (R8, frame 23.17).

    Verdadeiro para a pessoa restrita quando ela ainda nao autorizou e o outro lado nao
    tem `chat.restrictedProfiles.contact`.
    """

    return (
        viewer.restricted
        and not counterpart.can_contact_restricted
        and not viewer_authorized_continuation
    )


def records_continuation(actor: ChatPermissionFlags, *, already_authorized: bool) -> bool:
    """Se a acao da pessoa grava a autorizacao de continuacao na participacao dela (R8).

    Enviar mensagem, aceitar a solicitacao ou autorizar, feitos por quem tem
    `chat.restrictedProfile.apply` naquele momento. Uma vez gravada, nao volta a ficar vazia.
    """

    return actor.restricted and not already_authorized
