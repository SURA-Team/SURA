"""Erros de aplicacao do Servico de Chat.

Cada erro vira uma resposta do contrato de Chat em `api/errors.py`. A ordem das
conferencias em cada operacao e: autenticacao (401), conversa visivel (404), permissao
(403) e regra da conversa (409), conforme a pesquisa da SPEC-022 (R9) e a revisao de
2026-12-01 do ADR-019.
"""

from __future__ import annotations

from collections.abc import Iterable


class ConversationNotFoundError(Exception):
    """Conversa inexistente ou de que o colaborador nao participa hoje (HTTP 404).

    As duas situacoes tem a mesma resposta, para nao revelar que um grupo existe.
    """


class PermissionDeniedError(Exception):
    """Falta a permissao exigida pela operacao (HTTP 403 `FORBIDDEN`, ADR-019)."""

    def __init__(self, required_permission: str) -> None:
        super().__init__(required_permission)
        self.required_permission = required_permission


class ConversationActionNotAllowedError(Exception):
    """A conversa nao admite a acao para quem a pediu (HTTP 409).

    Ex.: sair do canal geral, gerenciar um grupo sem ser o dono ou criar conversa
    sem estar ativo.
    """


class KindNotEditableError(Exception):
    """Figurinha ou aviso de tarefa: o `kind` nao tem texto a editar (HTTP 409
    `KIND_NOT_EDITABLE`, SPEC-030, T062)."""


class ConversationUserUnavailableError(Exception):
    """Colega inexistente, inativo ou ainda nao ativo (HTTP 409).

    Os identificadores recusados vao em `details.unavailableUserIds`.
    """

    def __init__(self, user_ids: Iterable[str]) -> None:
        self.user_ids = tuple(dict.fromkeys(user_ids))
        super().__init__(f"{len(self.user_ids)} colega(s) indisponivel(is)")


class ConversationOwnerSuccessorRequiredError(Exception):
    """O dono saiu sem indicar um participante vigente como novo dono (HTTP 409)."""


class OwnerPromotionFailedError(Exception):
    """A promocao do novo dono nao encontrou o periodo vigente dele (FR-010b).

    Nao deve acontecer: a escolha e a promocao ficam sob a trava da conversa. Se
    acontecer, a transacao inteira e desfeita, para o grupo nunca ficar sem dono.
    """


class MessageClientIdConflictError(Exception):
    """O autor ja usou o `clientMessageId` em outra mensagem, com texto ou conversa
    diferente (HTTP 409 `MESSAGE_CLIENT_ID_CONFLICT`, pesquisa da SPEC-024, R4)."""


class MessageNotFoundError(Exception):
    """Mensagem inexistente, de outra conversa, expurgada ou anterior a entrada do
    colaborador no periodo vigente (HTTP 404 `MESSAGE_NOT_FOUND`, pesquisa da SPEC-031,
    R4 e R10). A conversa existe para ele; senao, `ConversationNotFoundError`."""


class MessageWindowExpiredError(Exception):
    """O autor pediu para editar ou excluir a propria mensagem depois do prazo, pelo
    relogio do banco (HTTP 409 `MESSAGE_WINDOW_EXPIRED`, SPEC-031, R3 e R10)."""


class InvalidFieldError(Exception):
    """Regra de entrada que o esquema nao expressa (HTTP 400 `VALIDATION_ERROR`).

    Ex.: grupo sem nenhum colega alem de quem cria, ou `canPublish` num grupo.
    """

    def __init__(self, field: str) -> None:
        super().__init__(field)
        self.field = field


class TaskNotFoundError(Exception):
    """A tarefa do aviso nao confere: inexistente, de outra pessoa, antiga ou de outra
    conversa (HTTP 404 `TASK_NOT_FOUND`; SPEC-030, N9). A resposta nao diz qual."""


class InvalidCursorError(Exception):
    """Cursor malformado ou de outro `limit` (HTTP 400 `VALIDATION_ERROR` em `cursor`)."""


class DependencyUnavailableError(Exception):
    """Um servico de que a operacao depende nao respondeu (HTTP 503, fail closed)."""

    def __init__(self, dependency: str) -> None:
        super().__init__(dependency)
        self.dependency = dependency


# SPEC-034: mensagens fixadas, favoritas e categorias. A mensagem que a pessoa nao ve, ou
# excluida, usa o `MessageNotFoundError` da SPEC-031 (uma copia so depois do merge).


class MessageCategoryNotFoundError(Exception):
    """Categoria inexistente ou de outra pessoa, com a mesma resposta nos dois casos
    (HTTP 404 `MESSAGE_CATEGORY_NOT_FOUND`)."""


class PinnedMessagesLimitReachedError(Exception):
    """A conversa ja tem 3 fixadas vigentes (HTTP 409 `PINNED_MESSAGES_LIMIT_REACHED`)."""


class MessageCategoryNameTakenError(Exception):
    """O colaborador ja tem uma categoria com esse nome (HTTP 409
    `MESSAGE_CATEGORY_NAME_TAKEN`)."""


class MessageCategoryLimitReachedError(Exception):
    """O colaborador ja tem 20 categorias (HTTP 409 `MESSAGE_CATEGORY_LIMIT_REACHED`)."""


class AttachmentInQuarantineError(Exception):
    """O anexo ainda esta em verificacao (HTTP 409 `FILE_IN_QUARANTINE`; SPEC-029, R5;
    ADR-023): nenhuma URL de leitura e emitida antes da liberacao."""
