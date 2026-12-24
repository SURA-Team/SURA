"""Nao ha exclusao em massa de mensagens a pedido (T051; cenario 3.3 e FR-005 da SPEC-026).

O colaborador nao encontra opcao de apagar todas as suas mensagens, as de um autor ou as
de uma conversa (DEC-007 q3): so a rotina de expurgo dos 5 anos apaga em lote (ADR-059,
PR #206), e ela nao e rota HTTP. A exclusao uma a uma e da SPEC-031.

O teste confere o Contrato OpenAPI de Chat e todas as rotas do `chat-api`, inclusive as
fora do esquema: nenhuma operacao apaga uma colecao ou a conversa inteira, e a colecao de
mensagens so aceita listar e enviar. Roda sem banco.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml
from sura_common.contract_testing import implemented_paths

from chat_api.main import create_app

CONTRACT = Path(__file__).resolve().parents[4] / "docs/04-contratos/openapi/chat.openapi.yaml"
PREFIX = "/api/v1"
HTTP_METHODS = {"get", "put", "post", "delete", "patch", "options", "head", "trace"}

# Unicas exclusoes permitidas: um item por vez. A remocao de participante nao apaga as
# mensagens dele (DEC-015 q3; ADR-042, item 6). A exclusao de uma mensagem pelo autor,
# quando a SPEC-031 chegar, cabe em `/messages/{messageId}`.
ALLOWED_DELETE = re.compile(
    r"^/chat/conversations/\{conversationId\}/(participants/\{userId\}|messages/\{messageId\})$"
    # A exclusao da solicitacao de uma conversa (SPEC-023) nao apaga mensagens.
    r"|^/chat/conversation-requests/\{conversationId\}$"
    # SPEC-034: desafixar e desfavoritar tiram a marcacao de uma mensagem; a exclusao da
    # categoria pessoal deixa as mensagens.
    # SPEC-030: a retirada da propria reacao, uma por pedido.
    r"|^/chat/conversations/\{conversationId\}/messages/\{messageId\}/(pin|favorite|reaction)$"
    r"|^/chat/categories/\{categoryId\}$"
    # SPEC-028: tirar o silencio da conversa (`unmuteConversation`) nao apaga mensagens.
    r"|^/chat/conversations/\{conversationId\}/mute$"
)
MESSAGES_COLLECTION = "/chat/conversations/{conversationId}/messages"
# Nomes que denunciariam uma exclusao em massa disfarcada de outro verbo.
BULK_NAME = re.compile(r"(?i)(purge|bulk|batch|clear|wipe|expurg|delete.*messages|messages.*delete)")


def _contract_operations() -> list[tuple[str, str, str]]:
    contract = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    return [
        (method, path, operation["operationId"])
        for path, item in implemented_paths(contract).items()
        for method, operation in item.items()
        if method in HTTP_METHODS
    ]


def _app_routes() -> list[tuple[str, str, str]]:
    """Todas as rotas HTTP do servico, com e sem `operationId`, dentro e fora do esquema."""

    routes = []
    for route in create_app().routes:
        # Desde o FastAPI 0.168, o roteador incluido vira um no proprio; as rotas dele
        # saem de `effective_route_contexts()`. O WebSocket vem sem metodo HTTP.
        if hasattr(route, "effective_route_contexts"):
            candidates = list(route.effective_route_contexts())
        else:
            candidates = [route]
        for candidate in candidates:
            path = (getattr(candidate, "path", "") or "").removeprefix(PREFIX)
            name = getattr(candidate, "operation_id", None) or getattr(candidate, "name", "")
            for method in getattr(candidate, "methods", None) or ():
                routes.append((method.lower(), path, name or ""))
    return routes


def _assert_no_bulk_delete(operations: list[tuple[str, str, str]]) -> None:
    for method, path, name in operations:
        if method == "delete":
            assert ALLOWED_DELETE.match(path), f"exclusao de colecao: {method} {path} ({name})"
        assert not BULK_NAME.search(name), f"operacao de exclusao em massa: {name}"
        if path == MESSAGES_COLLECTION:
            assert method in {"get", "post"}, f"{method} na colecao de mensagens ({name})"
        else:
            assert not path.startswith(f"{MESSAGES_COLLECTION}/") or method in {"get", "put", "patch", "delete"}, (
                f"{method} {path} ({name})"
            )


def test_o_contrato_nao_tem_exclusao_em_massa_de_mensagens() -> None:
    operations = _contract_operations()
    _assert_no_bulk_delete(operations)
    assert {(m, n) for m, p, n in operations if p == MESSAGES_COLLECTION} == {
        ("get", "listConversationMessages"),
        ("post", "sendMessage"),
    }
    # Exclusoes de um item so: participante, mensagem (SPEC-031), solicitacao (SPEC-023) e,
    # da SPEC-034, a categoria pessoal e as marcacoes de uma mensagem e, da SPEC-028, o
    # silencio da conversa.
    assert sorted(n for m, _, n in operations if m == "delete") == [
        "deleteConversationRequest",
        "deleteMessage",
        "deleteMessageCategory",
        "removeConversationParticipant",
        "removeMessageReaction",
        "unfavoriteMessage",
        "unmuteConversation",
        "unpinMessage",
    ]


def test_nenhuma_rota_do_servico_apaga_mensagens_em_massa() -> None:
    routes = [(m, p, n) for m, p, n in _app_routes() if p.startswith("/chat")]
    _assert_no_bulk_delete(routes)
    assert {(m, n) for m, p, n in routes if p == MESSAGES_COLLECTION} == {
        ("get", "listConversationMessages"),
        ("post", "sendMessage"),
    }
    # Exclusoes de um item so: participante, mensagem (SPEC-031), solicitacao (SPEC-023) e,
    # da SPEC-034, a categoria pessoal e as marcacoes de uma mensagem e, da SPEC-028, o
    # silencio da conversa.
    assert sorted(n for m, _, n in routes if m == "delete") == [
        "deleteConversationRequest",
        "deleteMessage",
        "deleteMessageCategory",
        "removeConversationParticipant",
        "removeMessageReaction",
        "unfavoriteMessage",
        "unmuteConversation",
        "unpinMessage",
    ]


def test_nenhuma_rota_fora_do_prefixo_do_chat_apaga_algo() -> None:
    # Saude, documentacao e afins: so leitura.
    others = [(m, p, n) for m, p, n in _app_routes() if not p.startswith("/chat")]
    assert all(m in {"get", "head"} for m, _, _ in others), others
