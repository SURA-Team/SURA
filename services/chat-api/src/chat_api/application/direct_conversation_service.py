"""Abertura da conversa 1 pra 1 (`openDirectConversation`; historia 1, pesquisa R6).

- Existe no maximo uma conversa por par (FR-002): a chave do par tem indice unico, e o
  pedido simultaneo recebe a conversa criada pelo primeiro.
- O colaborador autenticado e o colega sao conferidos agora no Servico de Usuarios, sem
  o cache dos perfis: a regra e de quem esta ativo neste momento.
- Conversa existente e devolvida mesmo com o colega inativo, so leitura (DEC-007 q2).
- Sem conversa, colega inexistente, inativo ou ainda nao ativo: 409
  `CONVERSATION_USER_UNAVAILABLE`. Autenticado que nao esta ativo: 409
  `CONVERSATION_ACTION_NOT_ALLOWED`. Consigo mesmo: 400.
- Colega com perfil restrito, sem conversa existente e sem
  `chat.restrictedProfiles.contact`: 403, e nada e criado (SPEC-023, DEC-015 q1 e q2). A
  permissao do colega vem da mesma consulta sem cache (FR-013). Com conversa existente,
  ela e devolvida, com `viewer.publishRestriction`.
- A conversa aparece para o colega so depois da primeira mensagem (SPEC-024), e em
  Solicitacoes: quem abre fica com `accepted`, e o colega, com `pending` (SPEC-023,
  DEC-015 q3).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from chat_api.application.conversation_queries import (
    ConversationQueries,
    ConversationView,
)
from chat_api.application.errors import (
    ConversationActionNotAllowedError,
    ConversationUserUnavailableError,
    PermissionDeniedError,
)
from chat_api.application.member_sync_service import utc_now
from chat_api.application.ports.directory import UserDirectory
from chat_api.application.ports.repositories import UnitOfWork
from chat_api.domain.conversation import direct_key
from chat_api.domain.conversation_request import (
    COUNTERPART_INITIAL_STATUS,
    OPENER_INITIAL_STATUS,
)
from chat_api.domain.participation import open_period
from chat_api.domain.permissions import RESTRICTED_PROFILES_CONTACT, Principal
from chat_api.domain.restricted_profile import (
    ChatPermissionFlags,
    blocks_new_contact,
    flags_of,
)

ACTIVE = "active"


@dataclass(frozen=True, slots=True)
class DirectConversationResult:
    conversation: ConversationView
    created: bool


class DirectConversationService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        users: UserDirectory,
        queries: ConversationQueries,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._users = users
        self._queries = queries
        self._clock = clock

    def open(
        self,
        principal: Principal,
        colleague_id: str,
        *,
        access_token: str | None,
        correlation_id: str | None,
    ) -> DirectConversationResult:
        user_id = principal.user_id
        assert user_id is not None
        # Consigo mesmo: `SameParticipantDirectConversationError` (HTTP 400).
        key = direct_key(user_id, colleague_id)

        entries = {e.id: e for e in self._users.lookup([user_id, colleague_id], correlation_id)}
        me = entries.get(user_id)
        if me is None or me.status != ACTIVE:
            raise ConversationActionNotAllowedError

        with self._unit_of_work() as repos:
            existing = repos.conversations.get_direct(key)
        if existing is not None:
            created = False
        else:
            colleague = entries.get(colleague_id)
            if colleague is None or colleague.status != ACTIVE:
                raise ConversationUserUnavailableError([colleague_id])
            if blocks_new_contact(
                flags_of(principal), ChatPermissionFlags.from_codes(colleague.chat_permissions)
            ):
                raise PermissionDeniedError(RESTRICTED_PROFILES_CONTACT)
            at = self._clock()
            with self._unit_of_work() as repos:
                conversation, created = repos.conversations.create_direct(key, user_id, at)
                if created:
                    repos.conversations.lock_conversation(conversation.id)
                    repos.conversations.open_participation(
                        conversation.id,
                        open_period(user_id, at, request_status=OPENER_INITIAL_STATUS),
                    )
                    repos.conversations.open_participation(
                        conversation.id,
                        open_period(
                            colleague_id, at, request_status=COUNTERPART_INITIAL_STATUS
                        ),
                    )
            existing = conversation

        view = self._queries.get_conversation(
            principal, existing.id, access_token=access_token, correlation_id=correlation_id
        )
        return DirectConversationResult(conversation=view, created=created)
