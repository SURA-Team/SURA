"""Busca de colegas (`searchChatDirectory`; historia 1, cenario 1.1, DEC-003 q3).

Sobre `listUserDirectory`: so colaboradores ativos, pelo nome, sem diferenca de
maiusculas e acentos, ordenados pelo nome. Cada item e um `ChatProfile`, so com nome,
foto, cargo e propriedade (FR-003). O proprio colaborador nao aparece.

Cada item traz `contactRestricted` (SPEC-023, R9): verdadeiro quando o colega tem perfil
restrito e quem busca nao tem `chat.restrictedProfiles.contact`, pelo `chatPermissions`
da propria resposta de `listUserDirectory`.

Com `excludeRestricted` e sem a permissao, quem tem perfil restrito sai da busca antes da
paginacao, pelo `excludeChatPermission` de `listUserDirectory` (SPEC-023, R9); com a
permissao, o parametro nao muda nada.

A paginacao e a do Servico de Usuarios. Quando o proprio colaborador estaria na pagina
pedida, ele sai dela e do total; numa pagina em que ele nao aparece, o total ainda o conta
(diferenca de no maximo um item, sem segunda consulta a Usuarios).
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from chat_api.application.ports.directory import UserDirectory
from chat_api.application.profile_resolver import ChatProfile, ProfileResolver
from chat_api.domain.permissions import RESTRICTED_PROFILE_APPLY, Principal
from chat_api.domain.restricted_profile import (
    ChatPermissionFlags,
    blocks_new_contact,
    flags_of,
)


@dataclass(frozen=True, slots=True)
class DirectoryPageView:
    items: tuple[ChatProfile, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int


class DirectoryQueries:
    def __init__(self, users: UserDirectory, profiles: ProfileResolver) -> None:
        self._users = users
        self._profiles = profiles

    def search(
        self,
        principal: Principal,
        *,
        search: str | None,
        page: int,
        page_size: int,
        access_token: str | None,
        correlation_id: str | None,
        exclude_restricted: bool = False,
    ) -> DirectoryPageView:
        viewer = flags_of(principal)
        exclude = (
            RESTRICTED_PROFILE_APPLY
            if exclude_restricted and not viewer.can_contact_restricted
            else None
        )
        result = self._users.list_active(
            search=search,
            page=page,
            page_size=page_size,
            correlation_id=correlation_id,
            exclude_chat_permission=exclude,
        )
        self._profiles.remember(result.items)
        entries = [entry for entry in result.items if entry.id != principal.user_id]
        removed_self = len(entries) != len(result.items)
        profiles = self._profiles.profiles_for(
            entries, access_token=access_token, correlation_id=correlation_id
        )
        total_items = result.total_items - 1 if removed_self else result.total_items
        total_pages = -(-total_items // result.page_size) if total_items > 0 else 0
        return DirectoryPageView(
            items=tuple(
                replace(
                    profiles[entry.id],
                    contact_restricted=blocks_new_contact(
                        viewer, ChatPermissionFlags.from_codes(entry.chat_permissions)
                    ),
                )
                for entry in entries
            ),
            page=result.page,
            page_size=result.page_size,
            total_items=total_items,
            total_pages=total_pages,
        )
