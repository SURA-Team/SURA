"""Situacao de Solicitacoes de um colaborador numa conversa (SPEC-025, T014; pesquisa R6).

A coluna `conversation_participants.request_status` e da SPEC-023 (#160), ainda sem merge.
Ate la, `ProvisionalRequestStatusReader` responde `accepted` para todos: nenhuma leitura
fica escondida. Depois do merge, a T059 troca este adaptador pelo que le a coluna, na
transacao de quem chama.
"""

from __future__ import annotations

from chat_api.application.ports.repositories import (
    REQUEST_STATUS_ACCEPTED,
    Repositories,
)


class ProvisionalRequestStatusReader:
    """`RequestStatusReader` provisorio: toda conversa conta como aceita."""

    def request_status(
        self, repositories: Repositories, conversation_id: str, user_id: str
    ) -> str:
        return REQUEST_STATUS_ACCEPTED
