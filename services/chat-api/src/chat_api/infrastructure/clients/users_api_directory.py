"""Diretorio de colaboradores do Servico de Usuarios (contrato de Usuarios).

`listUserDirectory` (`GET /users/directory`) e `lookupUserDirectory`
(`GET /users/directory/lookup`) sao operacoes internas sem credencial de usuario: o
chamador e o Chat, com o token de servico para `usuarios` (ADR-031, T086), que
`InternalHttpCaller` envia. As respostas trazem so `id`, `name`, `status`,
`photoFileId`, `propertyId`, `jobTitleId` e, desde a SPEC-023, `chatPermissions`.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from chat_api.application.errors import DependencyUnavailableError
from chat_api.application.ports.directory import (
    LOOKUP_MAX_IDS,
    DirectoryEntry,
    DirectoryPage,
)
from chat_api.infrastructure.clients.internal_http import InternalHttpCaller

LIST_PATH = "users/directory"
LOOKUP_PATH = "users/directory/lookup"


class UsersApiDirectoryClient:
    """Implementa a porta `UserDirectory` sobre o Servico de Usuarios."""

    def __init__(self, caller: InternalHttpCaller) -> None:
        self._caller = caller

    def list_active(
        self,
        *,
        search: str | None,
        page: int,
        page_size: int,
        correlation_id: str | None,
        exclude_chat_permission: str | None = None,
    ) -> DirectoryPage:
        params: list[tuple[str, str | int]] = [("page", page), ("pageSize", page_size)]
        if search is not None:
            params.append(("search", search))
        if exclude_chat_permission is not None:
            params.append(("excludeChatPermission", exclude_chat_permission))
        response = self._caller.get(LIST_PATH, params=params, correlation_id=correlation_id)

        try:
            data = response.json()["data"]
            pagination = data["pagination"]
            result = DirectoryPage(
                items=tuple(_parse_entry(item) for item in data["items"]),
                page=_int(pagination["page"]),
                page_size=_int(pagination["pageSize"]),
                total_items=_int(pagination["totalItems"]),
                total_pages=_int(pagination["totalPages"]),
            )
        except (ValueError, KeyError, TypeError) as exc:
            self._caller.record_invalid_response(correlation_id, exc)
            raise DependencyUnavailableError(self._caller.dependency) from exc

        self._caller.record_success()
        return result

    def lookup(self, ids: Sequence[str], correlation_id: str | None) -> list[DirectoryEntry]:
        """Colaboradores em qualquer situacao; o identificador sem usuario fica de fora.

        Mais de 100 identificadores viram varias chamadas, na ordem recebida.
        """

        unique_ids = list(dict.fromkeys(ids))
        entries: list[DirectoryEntry] = []
        for start in range(0, len(unique_ids), LOOKUP_MAX_IDS):
            chunk = unique_ids[start : start + LOOKUP_MAX_IDS]
            response = self._caller.get(
                LOOKUP_PATH,
                params=[("id", user_id) for user_id in chunk],
                correlation_id=correlation_id,
            )
            try:
                items = response.json()["data"]["items"]
                if not isinstance(items, list):
                    raise TypeError("items deve ser uma lista.")
                entries.extend(_parse_entry(item) for item in items)
            except (ValueError, KeyError, TypeError) as exc:
                self._caller.record_invalid_response(correlation_id, exc)
                raise DependencyUnavailableError(self._caller.dependency) from exc
            self._caller.record_success()

        return entries


def _parse_entry(item: Any) -> DirectoryEntry:
    if not isinstance(item, dict):
        raise TypeError("Item do diretorio em formato invalido.")
    return DirectoryEntry(
        id=_str(item["id"]),
        status=_str(item["status"]),
        name=_optional_str(item.get("name")),
        photo_file_id=_optional_str(item.get("photoFileId")),
        property_id=_optional_str(item.get("propertyId")),
        job_title_id=_optional_str(item.get("jobTitleId")),
        chat_permissions=_chat_permissions(item.get("chatPermissions")),
    )


def _chat_permissions(value: Any) -> tuple[str, ...]:
    """`chatPermissions` e opcional no contrato: ausente, nenhuma permissao."""

    if value is None:
        return ()
    if not isinstance(value, list):
        raise TypeError("chatPermissions deve ser uma lista.")
    return tuple(_str(code) for code in value)


def _str(value: Any) -> str:
    if not isinstance(value, str):
        raise TypeError("Campo de texto em formato invalido.")
    return value


def _optional_str(value: Any) -> str | None:
    return None if value is None else _str(value)


def _int(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("Campo inteiro em formato invalido.")
    return value
