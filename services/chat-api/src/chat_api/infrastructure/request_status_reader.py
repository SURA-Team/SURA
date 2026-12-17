"""Situacao de Solicitacoes de um colaborador numa conversa (SPEC-025, T059; pesquisa R6).

Le `conversation_participants.request_status` (SPEC-023) do periodo vigente, pela porta
`repositories.conversations`, na transacao de quem chama (decisao D12). Grupo e canal nao
tem o estado (nulo) e contam como aceitos; sem periodo vigente, tambem: nada a esconder.
"""

from __future__ import annotations

from chat_api.application.ports.repositories import (
    REQUEST_STATUS_ACCEPTED,
    Repositories,
)


class ParticipationRequestStatusReader:
    """`RequestStatusReader` sobre o `request_status` da participacao vigente."""

    def request_status(
        self, repositories: Repositories, conversation_id: str, user_id: str
    ) -> str:
        participation = repositories.conversations.get_current_participation(
            conversation_id, user_id
        )
        if participation is None or participation.request_status is None:
            return REQUEST_STATUS_ACCEPTED
        return participation.request_status.value
