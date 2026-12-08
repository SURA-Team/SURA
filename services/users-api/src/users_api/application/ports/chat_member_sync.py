"""Port do aviso de situacao e lotacao ao Chat (`syncChatMember`, SPEC-022).

O aviso leva o **estado atual** do colaborador, e nao o evento: o Chat aplica o estado,
repetir nao muda nada, e um aviso com `effectiveAt` mais antigo que o ultimo aplicado e
ignorado (pesquisa da SPEC-022, R3). E feito depois do commit, como melhor esforco: uma
falha do Chat nao desfaz nem impede a operacao do Servico de Usuarios, e a correcao no
acesso e a reconciliacao do Chat fecham a diferenca.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Protocol

from users_api.domain.user import UserStatus
from users_api.domain.user_query import UserRecord


class ChatMemberStatus(StrEnum):
    """`MemberSyncInput.status` do contrato de Chat."""

    ACTIVE = "active"
    INACTIVE = "inactive"


@dataclass(frozen=True, slots=True)
class ChatMemberState:
    """`MemberSyncInput`: situacao, propriedade do vinculo vigente e momento da leitura.

    Com `inactive`, a propriedade e sempre nula, como exige o contrato.
    """

    user_id: str
    status: ChatMemberStatus
    property_id: str | None
    effective_at: datetime

    @classmethod
    def inactive(cls, user_id: str, effective_at: datetime) -> ChatMemberState:
        return cls(user_id, ChatMemberStatus.INACTIVE, None, effective_at)

    @classmethod
    def from_record(cls, record: UserRecord, effective_at: datetime) -> ChatMemberState | None:
        """Estado do usuario lido depois do commit; None quando nao e enviado ao Chat.

        So `active` e `inactive` sao enviados: o convite, o autocadastro pendente e o
        bloqueado ficam de fora (modelo de dados da SPEC-022, `chat_members`, e
        `x-sura-pendencias` do contrato de Chat). O ativo leva a propriedade do vinculo
        oficial vigente, ou nula sem vinculo, como o administrador inicial.
        """

        if record.status == UserStatus.ACTIVE:
            property_id = record.link.property_id if record.link is not None else None
            return cls(record.user_id, ChatMemberStatus.ACTIVE, property_id, effective_at)
        if record.status == UserStatus.INACTIVE:
            return cls.inactive(record.user_id, effective_at)

        return None


class ChatMemberSync(Protocol):
    def sync(self, state: ChatMemberState, correlation_id: str | None) -> None:
        """Envia o estado ao Chat. Nunca lanca: a falha so vai para o log
        (`chat_member_sync_failed`), com a correlacao e sem dado pessoal."""
        ...
