"""Ponto de extensao do expurgo das mensagens (SPEC-026, pesquisa R7; ADR-059, item 3).

O expurgo apaga as mensagens que passaram do prazo em lotes, cada lote numa transacao. O
que o Chat guarda no proprio banco ligado a uma mensagem sai pela chave estrangeira para
`messages.id` (`ON DELETE CASCADE`, ou `ON DELETE SET NULL` quando o dado fica sem a
citacao). O que precisa de acao fora do banco do Chat, como o desvinculo dos anexos no
Servico de Arquivos (ADR-059, item 4), registra uma `MessagePurgeExtension` na montagem
da rotina: ela recebe os ids do lote na mesma transacao, antes do `DELETE`, e uma falha
dela desfaz o lote inteiro. A selecao e a exclusao do lote ficam no repositorio das
mensagens (`MessageRepository.lock_expired_batch` e `delete_messages`).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from chat_api.application.ports.repositories import Repositories


class MessagePurgeExtension(Protocol):
    """Acao de outra spec sobre um lote de mensagens que vai ser apagado."""

    def before_delete(self, repos: Repositories, message_ids: Sequence[str]) -> None:
        """Chamado na transacao do lote, antes do `DELETE`; uma excecao desfaz o lote."""
        ...

