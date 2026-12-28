"""Apoio dos testes da moderacao (SPEC-031, historia 3; ADR-063, PR #210).

`requires_moderation` pula o teste enquanto a moderacao nao existe: a permissao
`chat.messages.moderate` no catalogo (T067), `canModerateMessages` no viewer (T068) e a
remocao pela moderacao no caso de uso, com `ChatMessageRemovedByModeration` (T069), que
esperam o merge do #210. O sinal e a permissao no catalogo ou a acao de auditoria da
remocao: quando qualquer uma entrar, os testes passam a rodar sem mudanca aqui (e falham
ate as tres tarefas estarem prontas).

`until_moderation` e o contrario: marca os testes do comportamento provisorio da Fase 4
(mensagem de outra pessoa responde 409 `CONVERSATION_ACTION_NOT_ALLOWED` em qualquer
conversa; plano, decisoes da Fase 4), que a T069 troca pela regra de quem modera e que
os testes da T063 a T065 cobrem dai em diante.
"""

from __future__ import annotations

import pytest

from chat_api.domain.audit import AuditAction
from chat_api.domain.permissions import PERMISSION_CATALOG

MESSAGES_MODERATE = "chat.messages.moderate"
MESSAGES_MODERATE_DESCRIPTION = "Remover mensagens de outras pessoas em grupos e canais do Chat"
REMOVED_BY_MODERATION_ACTION = "ChatMessageRemovedByModeration"


def moderation_available() -> bool:
    """A permissao no catalogo (T067) ou a auditoria da remocao (T069) ja existem."""

    return MESSAGES_MODERATE in PERMISSION_CATALOG or any(
        action.value == REMOVED_BY_MODERATION_ACTION for action in AuditAction
    )


requires_moderation = pytest.mark.skipif(
    not moderation_available(),
    reason=(
        "Espera a T067 a T069 (chat.messages.moderate no catalogo, canModerateMessages no "
        "viewer e a remocao pela moderacao), que esperam o merge do #210 (ADR-063)."
    ),
)

until_moderation = pytest.mark.skipif(
    moderation_available(),
    reason=(
        "Comportamento provisorio da Fase 4 (409 na mensagem de outra pessoa), trocado pela "
        "moderacao da T069 (ADR-063); coberto pelos testes da T063 a T065."
    ),
)
