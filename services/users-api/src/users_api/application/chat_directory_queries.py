"""`listUserDirectory` e `lookupUserDirectory`: diretorio de colaboradores do Chat.

Com `chatPermissions` e `excludeChatPermission` da SPEC-023 (ADR-045).

Operacoes internas consumidas pelo Servico de Chat (SPEC-022, ADR-042, DEC-003 q3) e pelo
Servico de Gerenciamento de Tarefas (SPEC-035, ADR-047).
Nao confundir com a porta `UserDirectory`, do detalhe e da listagem de usuarios
(TASK-USER-006).

A busca, a ordem e o corte de `listUserDirectory` sao feitos aqui, e nao no banco, para
ignorar acento sem depender da extensao `unaccent` do PostgreSQL, como em
`listPropertyManagerCandidates`.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from users_api.application.ports.chat_directory import ChatDirectory
from users_api.application.property_manager_candidate_queries import (
    normalize_search_text,
)
from users_api.domain.user import UserDirectoryEntry


@dataclass(frozen=True, slots=True)
class ChatDirectoryPage:
    items: tuple[UserDirectoryEntry, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int


class ChatDirectoryQueries:
    def __init__(self, directory: ChatDirectory) -> None:
        self._directory = directory

    def list_active(
        self,
        search: str | None,
        page: int,
        page_size: int,
        property_id: str | None = None,
        exclude_chat_permission: str | None = None,
        sector_ids: tuple[str, ...] | None = None,
    ) -> ChatDirectoryPage:
        """Pagina dos usuarios `active`, ordenados pelo nome e, no empate, pelo `id`.

        `search` compara so com o nome, sem diferenca de maiusculas e acentos; o usuario
        sem nome nao corresponde a busca. Sem `search`, devolve todos os ativos, e quem
        ainda nao tem nome fica no fim. Pagina alem da ultima devolve a ultima, como o
        parametro `page` do contrato. Com `property_id`, so os ativos cujo vinculo oficial
        vigente e dessa propriedade; a propriedade sem colaboradores ou inexistente devolve
        a lista vazia (SPEC-035).

        `exclude_chat_permission` tira, antes da paginacao, quem tem aquele codigo `chat.*`
        sem escopo em `chat_permissions`, para as paginas ficarem cheias (SPEC-023, R9).
        O prefixo e conferido pela rota.

        `sector_ids`, so com `property_id` (conferido pela rota), deixa so os ativos cujo
        setor do vinculo oficial vigente e um dos informados (SPEC-038, D3).
        """

        entries = list(self._directory.list_active(property_id))
        if sector_ids is not None:
            wanted = frozenset(sector_ids)
            entries = [entry for entry in entries if entry.sector_id in wanted]
        if exclude_chat_permission is not None:
            entries = [
                entry
                for entry in entries
                if exclude_chat_permission not in entry.chat_permissions
            ]
        if search is not None:
            needle = normalize_search_text(search)
            entries = [
                entry
                for entry in entries
                if entry.name is not None and needle in normalize_search_text(entry.name)
            ]
        entries.sort(key=_name_order)

        total_items = len(entries)
        total_pages = math.ceil(total_items / page_size)
        effective_page = min(page, total_pages) if total_pages else page
        start = (effective_page - 1) * page_size

        return ChatDirectoryPage(
            items=tuple(entries[start : start + page_size]),
            page=effective_page,
            page_size=page_size,
            total_items=total_items,
            total_pages=total_pages,
        )

    def lookup(self, user_ids: Sequence[str]) -> tuple[UserDirectoryEntry, ...]:
        """Um item por identificador encontrado, em qualquer situacao, na ordem da primeira
        ocorrencia; o repetido volta uma vez so, e o inexistente fica de fora."""

        unique_ids = tuple(dict.fromkeys(user_ids))
        found = {entry.user_id: entry for entry in self._directory.find_by_ids(unique_ids)}

        return tuple(found[user_id] for user_id in unique_ids if user_id in found)


def _name_order(entry: UserDirectoryEntry) -> tuple[bool, str, str]:
    """Pelo nome sem acento e sem caixa; os sem nome por ultimo; desempate pelo `id`."""

    return (entry.name is None, normalize_search_text(entry.name or ""), entry.user_id)
