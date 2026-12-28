"""Cada rota do chat-api confere com o contrato de Chat (T076).

Os valores esperados ficam escritos no teste: uma mudanca no contrato ou nas rotas que
nao seja feita nos dois lados quebra este teste. A excecao e o contrato que chega antes do
codigo, com a marca `x-sura-status` (`sura_common.contract_testing`).
"""

from __future__ import annotations

from pathlib import Path

import yaml
from sura_common.contract_testing import (
    assert_matches_contract,
    implemented_paths,
    planned_operations,
)

from chat_api.api.internal_auth import INTERNAL_OPERATION_CONSUMERS
from chat_api.main import create_app

CONTRACT = Path(__file__).resolve().parents[4] / "docs/04-contratos/openapi/chat.openapi.yaml"
PREFIX = "/api/v1"

# operationId -> (metodo, caminho, codigos de resposta)
EXPECTED = {
    "listConversations": ("get", "/chat/conversations", {"200", "400", "401", "403", "503"}),
    "getConversation": (
        "get", "/chat/conversations/{conversationId}", {"200", "401", "403", "404", "503"}
    ),
    "openDirectConversation": (
        "post", "/chat/direct-conversations", {"200", "201", "400", "401", "403", "409", "503"}
    ),
    "createGroup": ("post", "/chat/groups", {"201", "400", "401", "403", "409", "503"}),
    "createChannel": ("post", "/chat/channels", {"201", "400", "401", "403", "409", "503"}),
    "listConversationParticipants": (
        "get",
        "/chat/conversations/{conversationId}/participants",
        {"200", "400", "401", "403", "404", "503"},
    ),
    "addConversationParticipants": (
        "post",
        "/chat/conversations/{conversationId}/participants",
        {"204", "400", "401", "403", "404", "409", "503"},
    ),
    "updateConversationParticipant": (
        "patch",
        "/chat/conversations/{conversationId}/participants/{userId}",
        {"204", "400", "401", "403", "404", "409", "503"},
    ),
    "removeConversationParticipant": (
        "delete",
        "/chat/conversations/{conversationId}/participants/{userId}",
        {"204", "401", "403", "404", "409", "503"},
    ),
    "leaveConversation": (
        "post",
        "/chat/conversations/{conversationId}/leave",
        {"204", "400", "401", "403", "404", "409", "503"},
    ),
    "listConversationHistory": (
        "get",
        "/chat/conversations/{conversationId}/history",
        {"200", "400", "401", "403", "404", "503"},
    ),
    # SPEC-024: mensagens e conexao em tempo real (T042). O WebSocket `/chat/realtime` fica
    # no Contrato WebSocket do Chat, fora do OpenAPI.
    "sendMessage": (
        "post",
        "/chat/conversations/{conversationId}/messages",
        {"200", "201", "400", "401", "403", "404", "409", "503"},
    ),
    "listConversationMessages": (
        "get",
        "/chat/conversations/{conversationId}/messages",
        {"200", "400", "401", "403", "404", "503"},
    ),
    "markConversationRead": (
        "post",
        "/chat/conversations/{conversationId}/read",
        {"204", "400", "401", "403", "404", "503"},
    ),
    "createRealtimeTicket": (
        "post", "/chat/realtime/tickets", {"201", "401", "403", "409", "503"}
    ),
    # SPEC-031: edicao (T039). A rota entra pela T038, depois do caso de uso da T037.
    "editMessage": (
        "patch",
        "/chat/conversations/{conversationId}/messages/{messageId}",
        {"200", "400", "401", "403", "404", "409", "503"},
    ),
    # SPEC-031: exclusao (T058), sem corpo e sem 400 no contrato.
    "deleteMessage": (
        "delete",
        "/chat/conversations/{conversationId}/messages/{messageId}",
        {"200", "400", "401", "403", "404", "409", "503"},
    ),
    # SPEC-025: informacoes da mensagem (T035), sem corpo e sem 400 no contrato.
    "getMessageInfo": (
        "get",
        "/chat/conversations/{conversationId}/messages/{messageId}/info",
        {"200", "401", "403", "404", "409", "503"},
    ),
        "searchChatDirectory": ("get", "/chat/directory", {"200", "400", "401", "403", "503"}),
    # SPEC-023: Solicitacoes (historia 1, T032) e autorizacao de continuacao (historia 4,
    # T059).
    "authorizeConversationContinuation": (
        "post",
        "/chat/conversations/{conversationId}/continuation",
        {"204", "401", "403", "404", "409", "503"},
    ),
    "listConversationRequests": (
        "get", "/chat/conversation-requests", {"200", "400", "401", "403", "503"}
    ),
    "getConversationRequestsSummary": (
        "get", "/chat/conversation-requests/summary", {"200", "401", "403", "503"}
    ),
    "acceptConversationRequest": (
        "post",
        "/chat/conversation-requests/{conversationId}/accept",
        {"204", "401", "403", "404", "409", "503"},
    ),
    "archiveConversationRequest": (
        "post",
        "/chat/conversation-requests/{conversationId}/archive",
        {"204", "401", "403", "404", "409", "503"},
    ),
    "deleteConversationRequest": (
        "delete",
        "/chat/conversation-requests/{conversationId}",
        {"204", "401", "403", "404", "409", "503"},
    ),
    # SPEC-032: previa de links (ADR-051). A rota no servico chega em T060.
    "createLinkPreview": (
        "post", "/chat/link-previews", {"200", "400", "401", "403", "409", "503"}
    ),
    "getLinkPreviewImage": (
        "get",
        "/chat/link-previews/{linkPreviewId}/image",
        {"200", "401", "403", "404", "503"},
    ),
    "syncChatMember": ("put", "/chat/members/{userId}", {"204", "400", "401", "403"}),
    # SPEC-034: mensagens fixadas, favoritas e categorias (T012).
    "pinMessage": (
        "put",
        "/chat/conversations/{conversationId}/messages/{messageId}/pin",
        {"200", "400", "401", "403", "404", "409", "503"},
    ),
    "unpinMessage": (
        "delete",
        "/chat/conversations/{conversationId}/messages/{messageId}/pin",
        {"204", "401", "403", "404", "409", "503"},
    ),
    "favoriteMessage": (
        "put",
        "/chat/conversations/{conversationId}/messages/{messageId}/favorite",
        {"204", "401", "403", "404", "503"},
    ),
    "unfavoriteMessage": (
        "delete",
        "/chat/conversations/{conversationId}/messages/{messageId}/favorite",
        {"204", "401", "403", "503"},
    ),
    "setMessageCategories": (
        "put",
        "/chat/conversations/{conversationId}/messages/{messageId}/categories",
        {"204", "400", "401", "403", "404", "503"},
    ),
    "listFavoriteMessages": ("get", "/chat/favorites", {"200", "400", "401", "403", "503"}),
    "listMessageCategories": ("get", "/chat/categories", {"200", "401", "403", "503"}),
    "createMessageCategory": (
        "post", "/chat/categories", {"201", "400", "401", "403", "409", "503"}
    ),
    "renameMessageCategory": (
        "patch",
        "/chat/categories/{categoryId}",
        {"200", "400", "401", "403", "404", "409", "503"},
    ),
    "deleteMessageCategory": (
        "delete", "/chat/categories/{categoryId}", {"204", "401", "403", "404", "503"}
    ),
    "listCategoryMessages": (
        "get",
        "/chat/categories/{categoryId}/messages",
        {"200", "400", "401", "403", "404", "503"},
    ),    # SPEC-033: busca no historico.
    "searchMessages": (
        "get", "/chat/search/messages", {"200", "400", "401", "403", "404", "503"}
    ),
    "listSearchPeople": ("get", "/chat/search/people", {"200", "400", "401", "403", "503"}),
    # SPEC-028: total de nao lidas e silencio das conversas (T006).
    # SPEC-029: acesso ao conteudo do anexo (T025).
    "getMessageAttachmentUrl": (
        "get",
        "/chat/conversations/{conversationId}/messages/{messageId}/attachments/{attachmentId}/url",
        {"200", "400", "401", "403", "404", "409", "503"},
    ),
    "getChatUnreadSummary": ("get", "/chat/unread-summary", {"200", "401", "403", "503"}),
    "muteConversation": (
        "put",
        "/chat/conversations/{conversationId}/mute",
        {"200", "400", "401", "403", "404", "503"},
    ),
    "unmuteConversation": (
        "delete",
        "/chat/conversations/{conversationId}/mute",
        {"204", "401", "403", "404", "503"},
    ),
    # SPEC-030: reacoes, thread, origem de tarefa e aviso de tarefa criada.
    "setMessageReaction": (
        "put",
        "/chat/conversations/{conversationId}/messages/{messageId}/reaction",
        {"200", "400", "401", "403", "404", "409", "503"},
    ),
    "removeMessageReaction": (
        "delete",
        "/chat/conversations/{conversationId}/messages/{messageId}/reaction",
        {"204", "401", "403", "404", "409", "503"},
    ),
    "listMessageReactions": (
        "get",
        "/chat/conversations/{conversationId}/messages/{messageId}/reactions",
        {"200", "400", "401", "403", "404", "503"},
    ),
    "listThreadMessages": (
        "get",
        "/chat/conversations/{conversationId}/messages/{messageId}/thread",
        {"200", "400", "401", "403", "404", "503"},
    ),
    "getMessageReference": (
        "get",
        "/chat/conversations/{conversationId}/messages/{messageId}/reference",
        {"200", "401", "403", "404", "503"},
    ),
    "publishTaskNotice": (
        "post",
        "/chat/conversations/{conversationId}/task-notices",
        {"200", "201", "400", "401", "403", "404", "409", "503"},
    ),
}


def _contract_operations() -> dict[str, tuple[str, str, set[str], dict]]:
    contract = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    operations = {}
    for path, item in implemented_paths(contract).items():
        for method, operation in item.items():
            if method == "parameters":
                continue
            operations[operation["operationId"]] = (
                method,
                path,
                set(operation["responses"]),
                operation,
            )
    return operations


def _app_operations() -> dict[str, tuple[str, str]]:
    schema = create_app().openapi()
    operations = {}
    for path, item in schema["paths"].items():
        for method, operation in item.items():
            if "operationId" in operation and path.startswith(f"{PREFIX}/chat"):
                operations[operation["operationId"]] = (method, path.removeprefix(PREFIX))
    return operations


def test_o_contrato_tem_exatamente_as_operacoes_esperadas() -> None:
    contract = _contract_operations()
    assert set(contract) == set(EXPECTED), "rota sem codigo: x-sura-status: APROVADO_NAO_IMPLEMENTADO"
    for operation_id, (method, path, codes) in EXPECTED.items():
        *address, declared, operation = contract[operation_id]
        assert address == [method, path], operation_id
        assert_matches_contract(codes, declared, operation, operation_id)


def test_operacao_marcada_como_nao_implementada_nao_tem_rota() -> None:
    contract = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    ready = planned_operations(contract) & set(_app_operations())
    assert not ready, f"rota pronta: mude a marca no contrato para IMPLEMENTADO: {ready}"


def test_cada_operacao_do_contrato_tem_rota_no_servico() -> None:
    app = _app_operations()
    assert set(app) == set(EXPECTED)
    for operation_id, (method, path, _) in EXPECTED.items():
        assert app[operation_id] == (method, path), operation_id


def test_consumidores_da_rota_interna_conferem_com_o_contrato() -> None:
    internal = {
        operation_id: operation
        for operation_id, (_, _, _, operation) in _contract_operations().items()
        if "Interno" in operation.get("tags", [])
    }
    assert INTERNAL_OPERATION_CONSUMERS == {"syncChatMember": frozenset({"usuarios"})}
    assert set(internal) == set(INTERNAL_OPERATION_CONSUMERS)
    for operation_id, consumers in INTERNAL_OPERATION_CONSUMERS.items():
        operation = internal[operation_id]
        assert_matches_contract(
            consumers, operation["x-sura-consumidor"], operation, operation_id
        )
